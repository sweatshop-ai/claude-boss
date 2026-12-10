#!/usr/bin/env python3
"""Tests for close_check.py: a worker's "ticket N done" report, read against the ticket on origin/main.

Run: python3 skills/boss/test_close_check.py
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import close_check  # noqa: E402

DIR = "tickets"


def msg(text, name="Wren"):
    return {"type": "user", "uuid": "u-" + str(abs(hash(text)) % 10**8),
            "message": {"role": "user", "content":
                        '<cross-session-message from="uds:/x.sock" from-name="%s">\n%s\n</cross-session-message>'
                        % (name, text)}}


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True,
                          env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                                "GIT_COMMITTER_EMAIL": "t@t", "PATH": "/usr/bin:/bin"}).stdout.strip()


class Reports(unittest.TestCase):
    def test_a_done_report_with_a_ticket_and_a_commit_is_read(self):
        got = close_check.reports([msg("Ticket 27 done, pushed 18f9a1e.")])
        self.assertEqual([(r.ticket, r.sha, r.worker) for r in got], [(27, "18f9a1e", "Wren")])

    def test_an_all_digit_sha_is_read_after_the_word_that_names_it(self):
        self.assertEqual([r.sha for r in close_check.reports([msg("Ticket 27 done, pushed 1234567.")])], ["1234567"])
        self.assertEqual(close_check.reports([msg("Ticket 27 done on 20261202.")]), [])

    def test_a_message_without_a_commit_is_not_a_close(self):
        self.assertEqual(close_check.reports([msg("Ticket 27 done.")]), [])

    def test_a_message_that_does_not_say_done_is_not_a_close(self):
        self.assertEqual(close_check.reports([msg("Ticket 27: I started, last commit 18f9a1e.")]), [])

    def test_a_plain_user_prompt_is_not_a_report(self):
        rec = {"type": "user", "uuid": "p", "message": {"role": "user", "content": "ticket 27 done 18f9a1e"}}
        self.assertEqual(close_check.reports([rec]), [])

    def test_content_in_blocks_is_read_too(self):
        rec = msg("x")
        rec["message"]["content"] = [{"type": "text", "text": rec["message"]["content"].replace(
            "x", "Ticket #4 closed, commit abc1234def")}]
        self.assertEqual([r.ticket for r in close_check.reports([rec])], [4])


class AgainstMain(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="close-check-"))
        self.origin, self.work = self.tmp / "origin.git", self.tmp / "work"
        git(self.tmp, "init", "-q", "--bare", "-b", "main", str(self.origin))
        git(self.tmp, "clone", "-q", str(self.origin), str(self.work))
        (self.work / DIR).mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def ticket(self, num, status, name="x"):
        p = self.work / DIR / ("%02d-%s.md" % (num, name))
        p.write_text("# %d\n\n**Status:** %s\n" % (num, status))
        return p

    def push(self, text="c"):
        git(self.work, "add", "-A")
        git(self.work, "commit", "-q", "-m", text)
        git(self.work, "push", "-q", "origin", "HEAD:main")
        return git(self.work, "rev-parse", "--short", "HEAD")

    def check(self, text):
        reps = close_check.reports([msg(text)])
        return close_check.check(self.work, DIR, reps, fetch=True)

    def test_a_close_that_matches_is_silent(self):
        self.ticket(27, "done")
        sha = self.push()
        self.assertEqual(self.check("Ticket 27 done, pushed %s" % sha), [])

    def test_a_commit_that_adds_a_different_ticket_is_said_with_ticket_and_commit(self):
        self.ticket(27, "ready-for-agent")
        self.push()
        self.ticket(28, "ready-for-agent")
        sha = self.push("adds 28")
        out = self.check("Ticket 27 done, pushed %s" % sha)
        self.assertEqual(len(out), 1)
        self.assertIn("27", out[0])
        self.assertIn(sha, out[0])
        self.assertIn("does not touch", out[0])
        self.assertIn("ready-for-agent", out[0])

    def test_a_ticket_whose_status_is_not_done_is_said_even_when_the_commit_touches_it(self):
        self.ticket(27, "in-progress")
        sha = self.push()
        out = self.check("Ticket 27 done, pushed %s" % sha)
        self.assertEqual(len(out), 1)
        self.assertIn("Status is `in-progress`", out[0])
        self.assertNotIn("does not touch", out[0])

    def test_a_resolved_decision_ticket_passes_like_done(self):
        self.ticket(27, "resolved")
        sha = self.push()
        self.assertEqual(self.check("Ticket 27 done, pushed %s" % sha), [])

    def test_a_commit_that_is_not_on_origin_main_is_said(self):
        self.ticket(27, "done")
        self.push()
        out = self.check("Ticket 27 done, pushed deadbeef1")
        self.assertEqual(len(out), 1)
        self.assertIn("deadbeef1", out[0])

    def test_main_that_cannot_be_read_judges_nothing(self):
        reps = close_check.reports([msg("Ticket 27 done, pushed abc1234")])
        self.assertIsNone(close_check.check(self.work, DIR, reps))      # no origin/main yet

    def test_a_status_in_backticks_is_done(self):
        self.ticket(27, "`done`")
        sha = self.push()
        self.assertEqual(self.check("Ticket 27 done, pushed %s" % sha), [])

    def test_a_deadline_that_has_passed_judges_nothing(self):
        self.ticket(27, "done")
        sha = self.push()
        reps = close_check.reports([msg("Ticket 27 done, pushed %s" % sha)])
        self.assertIsNone(close_check.check(self.work, DIR, reps, deadline=0))

    def test_a_failed_fetch_judges_nothing(self):
        self.ticket(27, "done")
        sha = self.push()
        git(self.work, "remote", "set-url", "origin", str(self.tmp / "gone.git"))
        reps = close_check.reports([msg("Ticket 27 done, pushed %s" % sha)])
        self.assertIsNone(close_check.check(self.work, DIR, reps, fetch=True))

    def test_a_capitalised_bold_status_is_done_and_a_merge_commit_is_read_against_its_first_parent(self):
        (self.work / "base.txt").write_text("b")
        self.push("base")
        git(self.work, "checkout", "-q", "-b", "side")
        p = self.ticket(27, "**Done** - verified")
        git(self.work, "add", "-A")
        git(self.work, "commit", "-q", "-m", "side")
        git(self.work, "checkout", "-q", "-")
        (self.work / "other.txt").write_text("x")
        self.push("other")
        git(self.work, "merge", "-q", "--no-ff", "-m", "merge", "side")
        git(self.work, "push", "-q", "origin", "HEAD:main")
        sha = git(self.work, "rev-parse", "--short", "HEAD")
        self.assertTrue(p.exists())
        self.assertEqual(self.check("Ticket 27 done, pushed %s" % sha), [])

    def test_not_done_is_not_a_close(self):
        self.assertEqual(close_check.reports([msg("Ticket 27 not done yet, last commit abc1234")]), [])

    def test_a_ticket_with_no_file_is_said(self):
        self.ticket(27, "done")
        sha = self.push()
        out = self.check("Ticket 99 done, pushed %s" % sha)
        self.assertEqual(len(out), 1)
        self.assertIn("99", out[0])

    def test_unticked_boxes_are_said(self):
        p = self.ticket(27, "done")
        p.write_text(p.read_text() + "\n- [x] a\n- [ ] b\n")
        sha = self.push()
        out = self.check("Ticket 27 done, pushed %s" % sha)
        self.assertEqual(len(out), 1)
        self.assertIn("1 unticked", out[0])


if __name__ == "__main__":
    unittest.main()
