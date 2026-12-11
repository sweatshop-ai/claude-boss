#!/usr/bin/env python3
"""`boss-tracker archive <track> --section <title>` and the over-cap report (compact-restore 03).

Run: python3 skills/boss/test_boss_tracker_archive.py

Tracks and text are made up: the shapes copy today's over-cap trackers (a large
history section between the sections the tooling reads), not their content.
"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIN = HERE / "bin"

HEAD = """# PM Tracker — alpha
_Boss: Tester, started 2026-11-01._
_Live state only. History lives in alpha.archive.md and is not read on startup._

## Roster
| Name | Pane | Project | Branch | Current task |
|---|---|---|---|---|
| w1 | %1 | demo | main | ticket 04 |

## Open blockers
- b1: waiting on the owner

"""
HISTORY = "".join(f"- 2026-11-{d:02d} item {d}: resolved, merged, nothing left open\n" for d in range(1, 29))
TAIL = """
## Decisions in force
- squash never, merge commits only
"""


class Archive(unittest.TestCase):

    def setUp(self):
        self.cfg = Path(tempfile.mkdtemp(prefix="boss-arch-cfg-"))
        self.home = Path(tempfile.mkdtemp(prefix="boss-arch-home-"))
        for d in (self.cfg, self.home):
            self.addCleanup(lambda d=d: subprocess.run(["rm", "-rf", str(d)]))
        self.env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.cfg), HOME=str(self.home))
        self.pm = self.cfg / "pm"
        self.pm.mkdir()
        self.live = self.pm / "alpha.md"
        self.arch = self.pm / "alpha.archive.md"

    def write(self, text):
        self.live.write_text(text, encoding="utf-8")

    def tool(self, *args, stdin=""):
        return subprocess.run([str(BIN / "boss-tracker"), *args], input=stdin, env=self.env,
                              capture_output=True, text=True, timeout=20)

    def test_a_section_moves_whole_and_its_heading_stays(self):
        self.write(HEAD + "## Resolved blockers\n" + HISTORY + TAIL)
        r = self.tool("archive", "alpha", "--section", "Resolved blockers")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.live.read_text(), HEAD + "## Resolved blockers\n" + TAIL)
        archived = self.arch.read_text()
        self.assertIn("<!-- archived ", archived)
        self.assertIn(" from ## Resolved blockers -->\n", archived)
        self.assertTrue(archived.endswith(HISTORY), archived[-200:])

    def test_a_title_ending_in_punctuation_moves(self):
        self.write(HEAD + "## Log (older)\n" + HISTORY + TAIL)
        r = self.tool("archive", "alpha", "--section", "Log (older)")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.live.read_text(), HEAD + "## Log (older)\n" + TAIL)

    def test_a_heading_equal_to_the_title_wins_over_a_longer_one(self):
        self.write(HEAD + "## Log (older)\n- small\n\n## Log\n" + HISTORY + TAIL)
        r = self.tool("archive", "alpha", "--section", "Log")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.live.read_text(), HEAD + "## Log (older)\n- small\n\n## Log\n" + TAIL)

    def test_two_longer_headings_are_ambiguous_and_nothing_moves(self):
        text = HEAD + "## Log (older)\n- a\n\n## Log (2026)\n- b\n" + TAIL
        self.write(text)
        r = self.tool("archive", "alpha", "--section", "Log")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ambiguous", r.stderr)
        self.assertEqual(self.live.read_text(), text)

    def test_a_heading_that_starts_with_a_kept_name_is_kept(self):
        text = HEAD + "## Open blockers_urgent\n- b2\n" + TAIL
        self.write(text)
        r = self.tool("archive", "alpha", "--section", "Open blockers_urgent")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ladder", r.stderr)
        self.assertEqual(self.live.read_text(), text)

    def test_a_heading_inside_a_code_block_does_not_end_the_section(self):
        body = "- one\n```\n## Example\n```\n- two\n"
        self.write(HEAD + "## Log\n" + body + TAIL)
        r = self.tool("archive", "alpha", "--section", "Log")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.live.read_text(), HEAD + "## Log\n" + TAIL)
        self.assertTrue(self.arch.read_text().endswith(body))

    def test_the_command_check_prints_for_a_commented_heading_works(self):
        self.write(HEAD + '## Log<!-- sheaf-comment id=c3 status=open -->\n' + HISTORY * 20 + TAIL)
        out = self.tool("check", "alpha").stdout
        cmd = next(ln for ln in out.splitlines() if "## Log" in ln).split("->  ")[1]
        self.assertEqual(cmd, "boss-tracker archive alpha --section Log")
        r = self.tool("archive", "alpha", "--section", "Log")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_a_redone_pass_appends_to_the_archive_once(self):
        import sys
        sys.path.insert(0, str(HERE))
        import tracker
        self.write(HEAD + "## Log\n" + HISTORY + TAIL)
        real = tracker._headings
        calls = []

        def edit_once(text):
            # The boss's Edit tool, which takes no lock, lands during the first pass.
            if not calls:
                self.live.write_text(text + "- edited\n", encoding="utf-8")
            calls.append(1)
            return real(text)

        tracker._headings = edit_once
        try:
            got = tracker.move_section(self.live, self.arch, "Log", __import__("time").monotonic() + 5)
        finally:
            tracker._headings = real
        self.assertTrue(got.startswith("done"), got)
        self.assertEqual(len(calls), 2)
        self.assertEqual(self.arch.read_text().count("item 1:"), 1)
        self.assertEqual(self.live.read_text(), HEAD + "## Log\n" + TAIL + "- edited\n")

    def test_a_heading_that_only_shares_a_prefix_is_not_moved(self):
        text = HEAD + "## Resolved blockers_old\n- kept\n\n## Resolved blockersX\n- kept too\n" + TAIL
        self.write(text)
        r = self.tool("archive", "alpha", "--section", "Resolved blockers")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.live.read_text(), text)
        self.assertFalse(self.arch.exists())

    def test_a_heading_inside_a_sheaf_comment_does_not_end_the_section(self):
        thread = ('<!-- sheaf-comment id=c1 by="owner" at=2026-11-24T10:20 status=open\n'
                  '## Decisions in force\n-->\n')
        self.write(HEAD + "## Log\n- one\n" + thread + "- two\n" + TAIL)
        r = self.tool("archive", "alpha", "--section", "Log")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.live.read_text(), HEAD + "## Log\n" + TAIL)
        self.assertIn("- one\n" + thread + "- two\n", self.arch.read_text())

    def test_a_section_the_tooling_reads_is_refused_with_its_reader(self):
        text = HEAD + "## Provisional GO\n" + HISTORY + "\n## Pending / next up\n- t5\n" + TAIL
        for title, reader in (("Roster", "boss-lifecycle"), ("Open blockers", "ladder"),
                              ("Provisional GO", "boss_recheck.py"), ("Decisions in force", "codex_blocker.py")):
            with self.subTest(title=title):
                self.write(text)
                r = self.tool("archive", "alpha", "--section", title)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn(reader, r.stderr)
                self.assertEqual(self.live.read_text(), text)
                self.assertFalse(self.arch.exists())

    def test_a_pending_section_left_by_an_old_tracker_can_be_archived(self):
        # Pending is retired: its items are tickets of the effort, so nothing reads the section.
        self.write(HEAD + "## Pending / next up\n- t5\n" + TAIL)
        r = self.tool("archive", "alpha", "--section", "Pending")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.live.read_text(), HEAD + "## Pending / next up\n" + TAIL)

    def test_an_append_under_the_lock_is_not_lost(self):
        self.write(HEAD + "## Resolved blockers\n" + HISTORY + TAIL)
        lock = self.pm / ".alpha.md.lock"
        holder = subprocess.Popen(
            ["flock", str(lock), "sh", "-c", 'sleep 0.5; printf -- "- appended\\n" >> "$1"', "_", str(self.live)])
        try:
            r = self.tool("archive", "alpha", "--section", "Resolved blockers")
        finally:
            holder.wait(timeout=10)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.live.read_text(), HEAD + "## Resolved blockers\n" + TAIL + "- appended\n")

    def test_stdin_archive_works_as_before(self):
        self.write(HEAD + TAIL)
        r = self.tool("archive", "alpha", stdin="- an old line\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.live.read_text(), HEAD + TAIL)
        self.assertTrue(self.arch.read_text().endswith("- an old line\n"))

    def test_check_over_the_cap_names_the_largest_sections_and_the_commands(self):
        big = HISTORY * 12
        self.write(HEAD + "## Resolved blockers\n" + big + "\n## Provisional GO\n" + HISTORY
                   + "\n## Log (older)\n" + HISTORY * 3 + TAIL)
        r = self.tool("check", "alpha")
        self.assertEqual(r.returncode, 1)
        lines = r.stdout.splitlines()
        at = next(i for i, ln in enumerate(lines) if ln.startswith("largest sections"))
        top = lines[at + 1:at + 4]
        self.assertIn("## Resolved blockers", top[0])
        self.assertIn("boss-tracker archive alpha --section 'Resolved blockers'", top[0])
        self.assertIn("## Log (older)", top[1])
        self.assertIn("boss-tracker archive alpha --section 'Log (older)'", top[1])
        self.assertIn("## Provisional GO", top[2])
        self.assertIn("boss_recheck.py", top[2])
        self.assertNotIn("--section", top[2])

    def test_check_within_the_cap_lists_nothing(self):
        self.write(HEAD + TAIL)
        r = self.tool("check", "alpha")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("largest sections", r.stdout)


if __name__ == "__main__":
    unittest.main()
