#!/usr/bin/env python3
"""Tests for objective.py — the one reader and writer of pm/<track>.goal.md.

Run: python3 skills/boss/test_objective.py
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import objective  # noqa: E402


class Status(unittest.TestCase):
    def test_the_first_status_line_counts_wherever_it_sits(self):
        body = "# Objective — t\n\nsome note\n_Status: PAUSED — away_\n"
        self.assertEqual(objective.status(body), "PAUSED — away")
        self.assertFalse(objective.is_open(body))

    def test_a_stale_second_header_does_not_count(self):
        body = ("# Objective — t\n_Status: MET 2026-10-01 — done_\n"
                "# Objective — t\n_Status: OPEN_\n")
        self.assertEqual(objective.status(body), "MET 2026-10-01 — done")
        self.assertFalse(objective.is_open(body))

    def test_open_with_or_without_a_note_in_any_case(self):
        self.assertTrue(objective.is_open("# O\n_Status: OPEN_\n"))
        self.assertTrue(objective.is_open("# O\n_Status: open — reopened_\n"))

    def test_a_broken_first_status_is_not_rescued_by_a_stale_copy(self):
        # Codex on PR #10: matching the first *well-formed* line let line 4 win.
        body = "# O\n_Status: MET 2026-10-01 — done\n# O\n_Status: OPEN_\n"
        self.assertEqual(objective.status(body), "")
        self.assertFalse(objective.is_open(body))

    def test_prose_mentioning_the_status_is_not_one(self):
        self.assertFalse(objective.is_open("# O\n_Status: PAUSED — x_\nwrite `_Status: OPEN_` to resume\n"))
        self.assertEqual(objective.status("# O\nno status\n"), "")


class WorkersCap(unittest.TestCase):
    def test_a_workers_line_gives_the_number_and_the_reason(self):
        t = "# Objective\n\nWorkers: 3 \u2014 one change at a time on the production box\n"
        self.assertEqual(objective.workers_cap(t), (3, "one change at a time on the production box"))

    def test_a_hyphen_also_starts_the_reason(self):
        self.assertEqual(objective.workers_cap("Workers: 2 - shared DB\n"), (2, "shared DB"))

    def test_without_a_reason_the_reason_is_empty(self):
        self.assertEqual(objective.workers_cap("Workers: 3\n"), (3, ""))

    def test_a_number_followed_by_something_else_has_no_reason(self):
        self.assertEqual(objective.workers_cap("Workers: 3 (shared DB)\n"), (3, ""))

    def test_no_line_no_cap(self):
        self.assertIsNone(objective.workers_cap("# Objective\n\nWorkers are many.\n"))


class SetStatus(unittest.TestCase):
    def test_rewrites_the_first_status_line_and_nothing_else(self):
        body = "# Objective — t\nkept note\n_Status: OPEN_\n## Outcome\nx\n_Status: OPEN_\n"
        self.assertEqual(objective.set_status(body, "MET 2026-10-25 — proof"),
                         "# Objective — t\nkept note\n_Status: MET 2026-10-25 — proof_\n"
                         "## Outcome\nx\n_Status: OPEN_\n")

    def test_with_no_status_line_one_goes_under_the_heading(self):
        body = "# Objective — t\n## Outcome\nx\n"
        self.assertEqual(objective.set_status(body, "OPEN"),
                         "# Objective — t\n_Status: OPEN_\n## Outcome\nx\n")

    def test_the_heading_need_not_be_the_first_line(self):
        self.assertEqual(objective.set_status("\n# Objective — t\n## Outcome\n", "OPEN"),
                         "\n# Objective — t\n_Status: OPEN_\n## Outcome\n")

    def test_a_value_with_a_newline_is_refused(self):
        # It would write a status line that reads as "", and turn the pulse off.
        with self.assertRaises(ValueError):
            objective.set_status("# O\n_Status: OPEN_\n", "PAUSED — a\nb")

    def test_with_no_heading_either_it_goes_first(self):
        self.assertEqual(objective.set_status("## Outcome\nx\n", "OPEN"),
                         "_Status: OPEN_\n## Outcome\nx\n")


class WithBody(unittest.TestCase):
    def test_keeps_the_heading_and_the_status_wherever_it_was(self):
        old = "# Objective — t\nstray line\n_Status: PAUSED — away_\n## Outcome\nold\n"
        self.assertEqual(objective.with_body(old, "## Outcome\nnew\n"),
                         "# Objective — t\n_Status: PAUSED — away_\n## Outcome\nnew\n")

    def test_a_heading_below_the_status_is_kept_in_its_place(self):
        self.assertEqual(objective.with_body("_Status: OPEN_\n# Objective — x\n", "b"),
                         "_Status: OPEN_\n# Objective — x\nb\n")

    def test_the_header_of_a_body_from_show_is_dropped(self):
        # On 2026-10-02 six objectives had their header twice: `set` kept the one
        # that came along on stdin.
        new, dropped = objective.strip_header("\n# Objective — t\n_Status: OPEN_\n## Outcome\nx\n")
        self.assertEqual((new, dropped), ("## Outcome\nx\n", True))

    def test_a_body_heading_that_is_not_the_header_stays(self):
        self.assertEqual(objective.strip_header("# Objectives and constraints\nx\n"),
                         ("# Objectives and constraints\nx\n", False))

    def test_a_file_with_no_status_keeps_none(self):
        self.assertEqual(objective.with_body("# Objective — t\n## Outcome\nold\n", "## Outcome\nnew\n"),
                         "# Objective — t\n## Outcome\nnew\n")


GOAL = """# Objective — t
_Status: OPEN_

## Outcome
Ship it.

## Done when
- [x] built
- [ ] `gh pr view 3` says MERGED

## Tickets
`/w/.scratch/t/issues`

## Next, in priority order
1. first
- a bullet counts too

## Notes
3. not in Next
"""


class Sections(unittest.TestCase):
    def test_section_stops_at_the_next_heading(self):
        self.assertEqual(objective.section(GOAL, "Outcome"), "Ship it.")
        self.assertEqual(objective.section(GOAL, "Missing"), "")

    def test_the_ticket_source_is_the_first_line_without_backticks(self):
        self.assertEqual(objective.tickets_source(GOAL), "/w/.scratch/t/issues")
        self.assertEqual(objective.tickets_source("# O\n## Tickets\n\n## Next, in priority order\n1. x\n"), "")

    def test_next_is_every_line_of_its_own_section(self):
        self.assertEqual(objective.next_items(GOAL), ["1. first", "- a bullet counts too"])

    def test_the_queue_counts_items_not_their_continuation_lines(self):
        body = ("## Next, in priority order\n1. first,\n   wrapped\n- second\n"
                "  * nested detail\n2. third\n## Notes\n3. not in Next\n")
        self.assertEqual(objective.next_count(body), 3)
        self.assertEqual(objective.next_count(GOAL), 2)

    def test_an_indented_first_line_of_next_is_not_an_item(self):
        # Codex: section() strips, so `  - detail` lost its indent and counted.
        self.assertEqual(objective.next_count("## Next, in priority order\n  - detail\n1. real\n"), 1)

    def test_next_count_agrees_with_the_pulse_on_prose_and_placeholders(self):
        self.assertEqual(objective.next_count("## Next, in priority order\nFix it\nand test.\nShip.\n"), 2)
        self.assertEqual(objective.next_count("## Next, in priority order\nNone.\n"), 0)

    def test_unmet_is_the_unticked_criteria(self):
        self.assertEqual(objective.unmet(GOAL), ["`gh pr view 3` says MERGED"])

    def test_criteria_are_the_boxes_under_done_when_only(self):
        body = GOAL + "\n## Later\n- [ ] not a criterion\n"
        self.assertEqual(objective.criteria(body),
                         [(True, "built"), (False, "`gh pr view 3` says MERGED")])

    def test_tick_marks_criteria_done_and_nothing_outside_the_section(self):
        body = GOAL + "\n## Later\n- [ ] `gh pr view 3` says MERGED\n"
        new, n = objective.tick(body, ["`gh pr view 3` says MERGED", "no such"])
        self.assertEqual(n, 1)
        self.assertEqual(objective.criteria(new), [(True, "built"), (True, "`gh pr view 3` says MERGED")])
        self.assertTrue(new.endswith("## Later\n- [ ] `gh pr view 3` says MERGED\n"))

    def test_a_criterion_with_a_trailing_hard_break_can_be_ticked(self):
        # Codex: section() stripped the last line's two spaces, so tick missed it.
        body = "## Done when\n- [ ] `a.py` passes  \n"
        (c,) = objective.unmet(body)
        new, n = objective.tick(body, [c])
        self.assertEqual((n, objective.unmet(new)), (1, []))

    def test_set_next_replaces_its_section_and_keeps_the_ones_after(self):
        new = objective.set_next(GOAL, "1. only this\n")
        self.assertEqual(objective.next_items(new), ["1. only this"])
        self.assertEqual(objective.section(new, "Notes"), "3. not in Next")
        self.assertEqual(objective.section(new, "Tickets"), "`/w/.scratch/t/issues`")

    def test_set_next_adds_the_section_when_missing(self):
        self.assertEqual(objective.set_next("# O\n_Status: OPEN_\n", "1. a\n"),
                         "# O\n_Status: OPEN_\n\n## Next, in priority order\n1. a\n")


C1 = '<!-- sheaf-comment id=c1 by="Ada" at=2026-11-01T10:00 status=open quote="first"\nIs this still true?\n@Claude 2026-11-01T10:05 answer: Checked.\n-->'
C2 = '<!-- sheaf-comment id=c2 by="Ada" at=2026-11-01T11:00 status=open quote="Ship it."\nWhy now?\n-->'
C3 = '<!-- rd-comment id=c3 by="Ada" at=2026-11-01T12:00 status=resolved quote="x"\nOld marker.\n-->'


class SheafComments(unittest.TestCase):
    """A thread the owner wrote on the goal page survives every rewrite."""

    def goal(self):
        return (GOAL.replace("Ship it.", "Ship it." + C2 + " today.")
                    .replace("1. first", "1. first" + C1 + "\n   wrapped")
                + C3 + "\n")

    def test_blocks_are_matched_as_opaque_spans(self):
        self.assertEqual(objective.comment_blocks("a" + C1 + "b\n" + C3), [C1, C3])
        self.assertEqual(objective.comment_blocks("<!-- plain note -->"), [])

    def test_set_body_by_hand_keeps_every_block(self):
        new = objective.with_body(self.goal(), "## Outcome\nRewritten.\n")
        self.assertEqual(objective.comment_blocks(new), [C2, C1, C3])
        self.assertTrue(new.startswith("# Objective — t\n_Status: OPEN_\n## Outcome\nRewritten.\n"))

    def test_set_body_fed_with_show_does_not_double_a_block(self):
        text = self.goal()
        body, _ = objective.strip_header(text)
        new = objective.with_body(text, body)
        self.assertEqual(new, text)

    def test_set_next_keeps_a_block_inside_the_section(self):
        new = objective.set_next(self.goal(), "1. new\n2. newer\n")
        self.assertEqual(sorted(objective.comment_blocks(new)), sorted([C2, C1, C3]))
        self.assertEqual(objective.next_count(new), 2 + 0)
        self.assertLess(new.index(C1), new.index("## Notes"))
        self.assertGreater(new.index(C1), new.index("## Next"))

    def test_set_next_carries_the_block_to_the_end_of_its_section(self):
        new = objective.set_next(self.goal(), "1. new\n")
        self.assertIn("1. new\n\n" + C1 + "\n\n## Notes", new)

    def test_set_next_with_the_same_body_keeps_one_copy(self):
        text = self.goal()
        self.assertEqual(objective.comment_blocks(objective.set_next(text, objective.section(text, objective.NEXT))),
                         objective.comment_blocks(text))

    def test_status_and_tick_keep_the_blocks(self):
        text = self.goal()
        self.assertEqual(objective.comment_blocks(objective.set_status(text, "PAUSED — away")),
                         objective.comment_blocks(text))
        ticked, n = objective.tick(text, ["`gh pr view 3` says MERGED"])
        self.assertEqual(n, 1)
        self.assertEqual(objective.comment_blocks(ticked), objective.comment_blocks(text))

    def glued(self):
        return (GOAL.replace("## Done when", "## Done when" + C2.replace("\n", " "))
                    .replace("## Next, in priority order", "## Next, in priority order " + C1.replace("\n", " ")))

    SHEAF_ONE_LINE = ('<!-- sheaf-comment id=c4 by="Ada" at=2026-11-01T13:00 status=open quote="Done when" '
                      'Why two?<br>Check -&#45; please.<br>@Claude 2026-11-01T13:05 answer: Fixed. -->')

    def test_a_heading_comment_as_sheaf_writes_it_is_found_and_kept(self):
        text = GOAL.replace("## Done when", "## Done when" + self.SHEAF_ONE_LINE)
        self.assertEqual(len(objective.criteria(text)), 2)
        body, _ = objective.strip_header(text)
        self.assertEqual(objective.with_body(text, body), text)
        self.assertIn("## Done when" + self.SHEAF_ONE_LINE + "\n",
                      objective.with_body(text, "## Done when\n- [ ] x\n"))

    def test_a_comment_line_that_looks_like_a_heading_is_carried_whole(self):
        block = '<!-- sheaf-comment id=c5 by="Ada" at=2026-11-01T14:00 status=open quote="x"\n## quoted heading\n-->'
        new = objective.with_body("# Objective — t\n_Status: OPEN_\n## Outcome\nx" + block + "\n", "## Outcome\ny\n")
        self.assertEqual(objective.comment_blocks(new), [block])

    def test_a_glued_comment_that_runs_over_lines_is_refused_not_lost(self):
        text = GOAL.replace("## Done when", '## Done when<!-- sheaf-comment id=c6 by="Ada"\nmore\n-->')
        with self.assertRaises(ValueError):
            objective.with_body(text, "## Outcome\nz\n")

    def test_a_section_lookup_reads_a_heading_with_a_comment_glued_to_it(self):
        text = self.glued()
        self.assertEqual(len(objective.criteria(text)), 2)
        self.assertEqual(objective.next_count(text), 2)
        self.assertEqual(objective.section(text, "Done when"), objective.section(GOAL, "Done when"))
        ticked, n = objective.tick(text, ["`gh pr view 3` says MERGED"])
        self.assertEqual(n, 1)
        self.assertEqual(len(objective.unmet(ticked)), 0)

    def test_set_next_leaves_a_glued_heading_byte_for_byte(self):
        text = self.glued()
        new = objective.set_next(text, "1. new\n")
        self.assertIn("## Next, in priority order " + C1.replace("\n", " ") + "\n1. new\n", new)
        self.assertEqual(new.count("sheaf-comment"), 2)
        self.assertEqual(objective.next_items(new), ["1. new"])

    def test_set_body_from_show_keeps_a_glued_comment_on_its_heading(self):
        text = self.glued()
        body, _ = objective.strip_header(text)
        self.assertEqual(objective.with_body(text, body), text)

    def test_set_body_by_hand_reglues_to_the_same_heading_only(self):
        text = self.glued()
        new = objective.with_body(text, "## Done when\n- [ ] x\n## Next, in priority order\n1. y\n")
        self.assertIn("## Done when" + C2.replace("\n", " ") + "\n", new)
        self.assertIn("## Next, in priority order " + C1.replace("\n", " ") + "\n", new)

    def test_set_body_refuses_when_the_glued_heading_is_gone(self):
        with self.assertRaises(ValueError):
            objective.with_body(self.glued(), "## Outcome\nOnly this.\n")

    def test_an_unclosed_block_is_refused(self):
        bad = "# Objective — t\n_Status: OPEN_\n## Outcome\n<!-- sheaf-comment id=c9\nnever ends\n"
        with self.assertRaises(ValueError):
            objective.with_body(bad, "x")
        with self.assertRaises(ValueError):
            objective.set_next(bad.replace("Outcome", objective.NEXT), "x")

    def test_the_command_line_keeps_them_and_refuses_the_unclosed(self):
        d = Path(tempfile.mkdtemp(prefix="objective-sc-"))
        try:
            f = d / "t.goal.md"
            f.write_text(self.goal())
            r = subprocess.run([sys.executable, str(HERE / "objective.py"), "set-body", str(f)],
                               input="## Outcome\nNew.\n", capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(objective.comment_blocks(f.read_text()), [C2, C1, C3])
            f.write_text("# Objective — t\n_Status: OPEN_\n<!-- sheaf-comment id=c9\n")
            before = f.read_text()
            r = subprocess.run([sys.executable, str(HERE / "objective.py"), "set-body", str(f)],
                               input="## Outcome\nNew.\n", capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 1)
            self.assertIn("never closes", r.stderr)
            self.assertEqual(f.read_text(), before)
        finally:
            for p in d.iterdir():
                p.unlink()
            d.rmdir()


# Made-up threads whose lines look like the goal file's own syntax.
LISTY = ('<!-- sheaf-comment id=c4 by="Ada" at=2026-11-02T09:00 status=open quote="x"\n'
         '- looks like an item\n1. and a numbered one\n- [ ] looks like a box\n'
         '-->')
HEADY = ('<!-- sheaf-comment id=c5 by="Ada" at=2026-11-02T09:30 status=open quote="x"\n'
         'Quoting the file:\n## Notes\nand on.\n'
         '-->')


class ReadersSkipBlocks(unittest.TestCase):
    """What is inside a sheaf comment is the owner's talk, never goal content."""

    def test_a_block_in_next_adds_no_items(self):
        text = GOAL.replace("- a bullet counts too\n", "- a bullet counts too\n" + LISTY + "\n")
        self.assertEqual(objective.next_items(text), ["1. first", "- a bullet counts too"])
        self.assertEqual(objective.next_count(text), 2)

    def test_a_block_after_an_item_on_its_line_leaves_the_item(self):
        text = GOAL.replace("1. first", "1. first" + LISTY)
        self.assertEqual(objective.next_items(text), ["1. first", "- a bullet counts too"])

    def test_a_box_in_a_block_is_no_criterion_and_is_not_ticked(self):
        text = GOAL.replace("## Tickets", LISTY + "\n\n## Tickets")
        self.assertEqual(objective.criteria(text), objective.criteria(GOAL))
        new, n = objective.tick(text, ["looks like a box", "`gh pr view 3` says MERGED"])
        self.assertEqual(n, 1)
        self.assertIn("- [ ] looks like a box", new)
        self.assertIn("- [x] `gh pr view 3` says MERGED", new)

    def test_a_heading_line_in_a_block_neither_ends_the_section_nor_is_split(self):
        text = GOAL.replace("1. first", HEADY + "\n1. first")
        self.assertEqual(objective.next_items(text), ["1. first", "- a bullet counts too"])
        done = GOAL.replace("- [x] built", HEADY + "\n- [x] built")
        self.assertEqual(objective.criteria(done), objective.criteria(GOAL))
        new = objective.set_next(text, "1. new\n")
        self.assertEqual(objective.comment_blocks(new), [HEADY])
        self.assertIn("1. new\n\n" + HEADY + "\n\n## Notes", new)

    def test_a_criterion_with_a_block_on_its_line_ticks_and_keeps_the_block(self):
        text = GOAL.replace("- [ ] `gh pr view 3` says MERGED", "- [ ] shipped" + LISTY)
        self.assertIn((False, "shipped"), objective.criteria(text))
        new, n = objective.tick(text, ["shipped"])
        self.assertEqual(n, 1)
        self.assertIn("- [x] shipped" + LISTY, new)

    def test_an_item_after_a_block_at_the_line_start_is_still_an_item(self):
        text = GOAL.replace("1. first", LISTY + "1. first")
        self.assertEqual(objective.next_items(text), ["1. first", "- a bullet counts too"])
        self.assertEqual(objective.next_count(text), 2)

    def test_a_nested_item_after_a_block_keeps_its_indent(self):
        text = GOAL.replace("- a bullet counts too", LISTY + "  - nested")
        self.assertEqual(objective.next_items(text), ["1. first", "  - nested"])

    def test_set_next_refuses_a_multi_line_comment_glued_to_its_heading(self):
        text = GOAL.replace("## Next, in priority order", "## Next, in priority order" + HEADY)
        with self.assertRaises(ValueError):
            objective.set_next(text, "1. new\n")

    def test_the_section_reader_hides_a_block(self):
        text = GOAL.replace("Ship it.", "Ship it.\n" + HEADY)
        self.assertEqual(objective.section(text, "Outcome"), "Ship it.")
        self.assertEqual(objective.section(text, "Done when"), objective.section(GOAL, "Done when"))


class CommandLine(unittest.TestCase):
    """What bin/boss-goal calls instead of its own sed and awk."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="objective-cli-"))
        self.f = self.dir / "t.goal.md"
        self.f.write_text("# Objective — t\nstray\n_Status: OPEN_\n" + GOAL.split("\n", 2)[2])

    def tearDown(self):
        for p in self.dir.iterdir():
            p.unlink()
        self.dir.rmdir()

    def call(self, *args, stdin=""):
        return subprocess.run([sys.executable, str(HERE / "objective.py"), *args],
                              input=stdin, capture_output=True, text=True, timeout=30)

    def test_reads_print_one_value(self):
        self.assertEqual(self.call("status", str(self.f)).stdout, "OPEN\n")
        self.assertEqual(self.call("tickets", str(self.f)).stdout, "/w/.scratch/t/issues\n")
        self.assertEqual(self.call("next-count", str(self.f)).stdout, "2\n")

    def test_set_status_rewrites_the_status_line_not_line_two(self):
        r = self.call("set-status", str(self.f), "PAUSED — away")
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = self.f.read_text().splitlines()
        self.assertEqual(lines[1:3], ["stray", "_Status: PAUSED — away_"])
        self.assertEqual([p.name for p in self.dir.iterdir()], ["t.goal.md"])   # no temp file left

    def test_set_body_keeps_the_header_and_reads_stdin(self):
        r = self.call("set-body", str(self.f), stdin="## Outcome\nnew\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.f.read_text(), "# Objective — t\n_Status: OPEN_\n## Outcome\nnew\n")

    def test_set_body_says_when_it_drops_a_header_and_refuses_a_header_alone(self):
        r = self.call("set-body", str(self.f), stdin="# Objective — t\n_Status: MET x — y_\n## Outcome\nn\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("dropped the header", r.stderr)
        self.assertEqual(objective.status(self.f.read_text()), "OPEN")
        before = self.f.read_text()
        r = self.call("set-body", str(self.f), stdin="# Objective — t\n_Status: OPEN_\n")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.f.read_text(), before)

    def test_a_symlinked_objective_stays_a_symlink(self):
        real = self.dir / "real.goal.md"
        self.f.rename(real)
        self.f.symlink_to(real)
        self.assertEqual(self.call("set-status", str(self.f), "OPEN — again").returncode, 0)
        self.assertTrue(self.f.is_symlink())
        self.assertEqual(objective.status(real.read_text()), "OPEN — again")

    def test_a_write_keeps_the_file_mode(self):
        self.f.chmod(0o600)
        self.assertEqual(self.call("set-status", str(self.f), "OPEN — x").returncode, 0)
        self.assertEqual(self.f.stat().st_mode & 0o777, 0o600)

    def test_a_newline_in_the_status_is_a_bad_call(self):
        before = self.f.read_text()
        self.assertEqual(self.call("set-status", str(self.f), "PAUSED — a\nb").returncode, 2)
        self.assertEqual(self.call("set-status", str(self.f), "PAUSED — a\rb").returncode, 2)
        self.assertEqual(self.f.read_text(), before)

    def test_criteria_set_next_and_tick(self):
        self.assertEqual(self.call("criteria", str(self.f)).stdout,
                         "- [x] built\n- [ ] `gh pr view 3` says MERGED\n")
        r = self.call("tick", str(self.f), stdin="`gh pr view 3` says MERGED\n")
        self.assertEqual(r.stdout, "ticked 1\n")
        self.assertEqual(objective.unmet(self.f.read_text()), [])
        self.assertEqual(self.call("set-next", str(self.f), stdin="1. new\n").returncode, 0)
        self.assertEqual(objective.next_items(self.f.read_text()), ["1. new"])
        self.assertEqual(objective.section(self.f.read_text(), "Notes"), "3. not in Next")

    def test_a_missing_file_is_exit_one_and_a_bad_call_exit_two(self):
        r = self.call("status", str(self.dir / "nope.goal.md"))
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertIn("nope.goal.md", r.stderr)
        self.assertEqual(self.call("frobnicate", str(self.f)).returncode, 2)
        self.assertEqual(self.call("set-status", str(self.f)).returncode, 2)
        self.assertFalse((self.dir / "nope.goal.md").exists())


class FencesAndComments(unittest.TestCase):
    """What counts as a heading is the same for every reader and writer."""

    def test_a_state_with_an_unclosed_fence_is_refused(self):
        for write in (objective.set_state, objective.set_next):
            with self.subTest(write=write.__name__), self.assertRaises(ValueError):
                write("## State\nold\n\n## Done when\n- [ ] a\n", "```\nlog\n")

    def test_an_unclosed_fence_on_a_page_hides_no_heading(self):
        page = "## State\n```\nold\n\n## Done when\n- [ ] a\n"
        self.assertIn("## Done when\n- [ ] a", objective.set_state(page, "new"))

    def test_a_fence_marker_inside_a_comment_opens_no_fence(self):
        page = ("## State\n<!-- sheaf-comment id=c1\n```\n-->\nold\n\n"
                "## Done when\n- [ ] a\n```\nx\n```\n")
        self.assertIn("## Done when\n- [ ] a", objective.set_state(page, "new"))

    def test_a_fenced_example_is_not_read_as_a_section(self):
        page = ("## Outcome\n```\n## Next, in priority order\n1. demo/99\n## State\nexample\n```\n\n"
                "## Next, in priority order\n1. demo/01\n\n## State\nreal\n")
        self.assertEqual(objective.next_items(page), ["1. demo/01"])
        self.assertEqual(objective.section(page, "State"), "real")
        self.assertEqual(objective.excerpt(page, "State"), "## State\nreal\n")

    def test_a_rewrite_that_would_drop_a_heading_line_is_refused(self):
        page = ("## State\n```\nold\n\n## Done when\n- [ ] a\n\n"
                "## Notes\n```\nlog\n```\n")
        with self.assertRaises(ValueError):
            objective.set_state(page, "new")

    def test_a_comment_opener_inside_a_fence_opens_no_comment(self):
        page = ("## State\n```\n<!-- sheaf-comment\n```\nold\n\n## Done when\n- [ ] a\n"
                "<!-- sheaf-comment id=c2 -->\n")
        self.assertEqual(objective.unmet(page), ["a"])
        self.assertIn("## Done when\n- [ ] a", objective.set_state(page, "new"))

    def test_an_inline_code_span_of_three_backticks_opens_no_fence(self):
        page = "## Outcome\n```x``` is the flag\n\n## State\nreal\n\n## Log\n```\n"
        self.assertEqual(objective.excerpt(page, "State"), "## State\nreal\n\n")

    def test_fenced_examples_are_neither_next_items_nor_criteria(self):
        page = ("## Next, in priority order\n1. demo/01\n```\n1. demo/99\n```\n\n"
                "## Done when\n```\n- [ ] example\n```\n- [x] real\n")
        self.assertEqual(objective.next_items(page), ["1. demo/01"])
        self.assertEqual(objective.criteria(page), [(True, "real")])

    def test_a_priority_quoted_in_a_section_of_the_new_body_is_not_its_priority(self):
        page = "# Objective — demo\n_Status: OPEN_\nPriority: Now\n## Outcome\nx\n"
        body = "## Outcome\nPriority: Later\n"
        self.assertIn("\nPriority: Now\n", objective.with_body(page, body))

    def test_a_state_or_next_list_holds_no_code_fence(self):
        for write in (objective.set_state, objective.set_next):
            with self.subTest(write=write.__name__), self.assertRaises(ValueError):
                write("## State\nold\n", "```\n## Example\n```\n")

    def test_a_delimiter_indented_four_spaces_closes_no_fence(self):
        page = "## Done when\n```\n    ```\n- [ ] example\n```\n- [x] real\n"
        self.assertEqual(objective.criteria(page), [(True, "real")])

    def test_a_fenced_heading_with_a_comment_does_not_stop_set(self):
        page = ("# Objective — demo\n_Status: OPEN_\n## Outcome\n```\n"
                "## Demo <!-- sheaf-comment id=example -->\n```\n")
        body = "## Outcome\n```\n## Demo <!-- sheaf-comment id=example -->\n```\n"
        self.assertEqual(objective.with_body(page, body), page)
        self.assertNotIn("## Demo <!--", objective.with_body(page, "## Demo\nreal\n"))

    def test_only_the_graph_heading_itself_may_hold_the_priority(self):
        page = "# Objective — demo\n_Status: OPEN_\nPriority: Now\n## Outcome\nx\n"
        body = "## Ticket graph examples\nPriority: Later\n"
        self.assertIn("\nPriority: Now\n", objective.with_body(page, body))

    def test_a_priority_sample_on_the_old_page_is_not_promoted(self):
        page = "# Objective — demo\n_Status: OPEN_\n## Outcome\nPriority: Later\n"
        self.assertNotIn("Priority", objective.with_body(page, "## Outcome\ny\n"))

    def test_prose_that_opens_with_priority_is_not_the_priority(self):
        page = "# Objective — demo\n_Status: OPEN_\nPriority: Now\n## Outcome\nx\n"
        body = "## Outcome\nPriority: resolve the outstanding issue\n"
        self.assertIn("\nPriority: Now\n", objective.with_body(page, body))


if __name__ == "__main__":
    unittest.main()
