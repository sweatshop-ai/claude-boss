#!/usr/bin/env python3
"""The ladder timer posts no rung for a blocker whose question card is answered and unread.

Run: python3 skills/boss/test_ladder_card.py
"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
CORE = HERE.parent.parent / "routines" / "boss_ladder_core.py"
TZ = timezone(timedelta(hours=2))
LINE = ('- needs a choice, card q1 [ladder id=due1 t0=2026-09-18T10:00+02:00 last=0 '
        'next=2026-09-18T10:05+02:00 ask="answer card q1"]\n')


class LadderCardCase(unittest.TestCase):
    def setUp(self):
        self.cfg = Path(tempfile.mkdtemp(prefix="ladder-card-"))
        self.addCleanup(shutil.rmtree, self.cfg, True)
        self.pm = self.cfg / "pm"
        self.pm.mkdir()
        self.qdir = self.pm / "questions" / "maple"
        self.qdir.mkdir(parents=True)
        (self.pm / "maple.goal.md").write_text("# Objective — maple\n_Status: OPEN_\n")
        (self.pm / "maple.md").write_text("## Open blockers\n" + LINE)
        log = self.cfg / "posts.log"
        alert = self.cfg / "alert"
        alert.write_text('#!/usr/bin/env bash\nprintf "%s\\t%s\\n" "$1" "$2" >> ' + str(log) + "\n")
        alert.chmod(0o755)
        self.log = log
        self.env = {"CLAUDE_CONFIG_DIR": str(self.cfg), "BOSS_LADDER_PM": str(self.pm),
                    "BOSS_LADDER_STATE": str(self.cfg / "state.json"),
                    "BOSS_ALERT": str(alert)}
        saved = {k: os.environ.get(k) for k in self.env}
        os.environ.update(self.env)
        self.addCleanup(self._restore, saved)
        spec = importlib.util.spec_from_file_location("boss_ladder_core_t", CORE)
        self.core = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.core)
        self.core.DRY_RUN = False

    def _restore(self, saved):
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def _card(self, answered, read=False):
        (self.qdir / "q1.json").write_text("{}")
        if answered:
            (self.qdir / "q1.answer.json").write_text(json.dumps(
                {"v": 1, "id": "q1", "answered_at": "x", "choices": ["Yes"], "text": "",
                 "no_answer": False}))
        if read:
            (self.qdir / "q1.read").write_text("")

    def _run(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.core.run(datetime(2026, 9, 18, 10, 20, tzinfo=TZ))
        posts = self.log.read_text().splitlines() if self.log.exists() else []
        return posts, buf.getvalue()

    def test_answered_unread_card_gets_no_rung(self):
        self._card(answered=True)
        posts, out = self._run()
        self.assertEqual(posts, [])
        self.assertIn("answered", out)

    def test_open_card_still_gets_its_rung(self):
        self._card(answered=False)
        posts, _ = self._run()
        self.assertEqual(len(posts), 1)

    def test_read_card_with_line_still_open_gets_its_rung(self):
        self._card(answered=True, read=True)
        posts, _ = self._run()
        self.assertEqual(len(posts), 1)

    def test_line_without_a_card_gets_its_rung(self):
        posts, _ = self._run()
        self.assertEqual(len(posts), 1)

    LATER = "## Open blockers\n\n## Roster\n\n## Open blockers (more)\n"

    def test_a_marker_under_a_second_heading_is_reported_once(self):
        (self.pm / "maple.md").write_text(self.LATER + LINE)
        self._run()
        posts, _ = self._run()
        self.assertEqual(len(posts), 1)
        self.assertTrue(posts[0].startswith("0\t"), posts[0])
        self.assertIn("maple.md:6", posts[0])
        self.assertIn("later `## Open blockers` heading", posts[0])

    def test_a_marker_under_a_second_heading_is_never_rewritten(self):
        text = self.LATER + LINE + LINE.replace("due1", "due2").replace("last=0", "last=bad")
        (self.pm / "maple.md").write_text(text)
        posts, _ = self._run()
        self.assertEqual((self.pm / "maple.md").read_text(), text)
        self.assertEqual([p.split("\t")[0] for p in posts], ["0", "0"])

    def test_a_cleared_marker_under_a_second_heading_says_nothing(self):
        (self.pm / "maple.md").write_text(self.LATER + LINE.replace("last=0", "last=0 cleared=2026-09-18T10:10+02:00"))
        posts, _ = self._run()
        self.assertEqual(posts, [])

    def test_cards_are_read_from_the_ladders_own_directory(self):
        other = self.cfg / "elsewhere"
        shutil.copytree(self.pm, other, ignore=shutil.ignore_patterns("questions"))
        (other / "questions" / "maple").mkdir(parents=True)
        self.core.PM_DIR = other
        (other / "questions" / "maple" / "q1.json").write_text("{}")
        (other / "questions" / "maple" / "q1.answer.json").write_text(json.dumps(
            {"v": 1, "id": "q1", "answered_at": "x", "choices": ["Yes"], "text": "",
             "no_answer": False}))
        posts, _ = self._run()                    # config dir holds no card at all
        self.assertEqual(posts, [])

    def test_a_card_answered_while_an_earlier_rung_posts_gets_none(self):
        two = ('- 01: first [ladder id=aaa1 t0=2026-09-18T10:00+02:00 last=0 '
               'next=2026-09-18T10:05+02:00 ask="first"]\n' + LINE)
        (self.pm / "maple.md").write_text("## Open blockers\n" + two)
        (self.qdir / "q1.json").write_text("{}")
        answer = self.qdir / "q1.answer.json"
        alert = Path(self.env["BOSS_ALERT"])
        alert.write_text('#!/usr/bin/env bash\nprintf "%s\\t%s\\n" "$1" "$2" >> ' + str(self.log)
                         + "\necho '{\"v\":1,\"id\":\"q1\",\"answered_at\":\"x\",\"choices\":[\"Yes\"],"
                         + "\"text\":\"\",\"no_answer\":false}' > " + str(answer) + "\n")
        posts, _ = self._run()
        self.assertEqual(len(posts), 1)
        self.assertIn("first", posts[0])


if __name__ == "__main__":
    unittest.main()
