#!/usr/bin/env python3
"""Tests for ask.py and boss-ask: a question to the owner as a file, and the answer read back.

Run: python3 skills/boss/test_ask.py

Every case points the config directory at its own throwaway directory.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
BIN = HERE / "bin" / "boss-ask"
sys.path.insert(0, str(HERE))
import ask  # noqa: E402

SID = "11111111-2222-3333-4444-555555555555"


class AskCase(unittest.TestCase):
    def setUp(self):
        self.cfg = Path(tempfile.mkdtemp(prefix="boss-ask-"))
        self.addCleanup(shutil.rmtree, self.cfg, True)
        self.dir = self.cfg / "pm" / "questions" / "maple"
        self.env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.cfg), CLAUDE_CODE_SESSION_ID=SID)

    def run_ask(self, *args, text="", env=None):
        return subprocess.run([str(BIN), *args], input=text, env=env or self.env,
                              capture_output=True, text=True, timeout=20)

    def ask(self, id="q7", *args, text="Ship it today?"):
        return self.run_ask("maple", id, "--asker", "Ada", *args, text=text)

    def question(self, id="q7"):
        return json.loads((self.dir / (id + ".json")).read_text())

    def answer(self, id="q7", choices=(), text="", no_answer=False):
        (self.dir / (id + ".answer.json")).write_text(json.dumps(
            {"v": 1, "id": id, "answered_at": 1.0, "choices": list(choices), "text": text,
             "no_answer": no_answer}))


class Writing(AskCase):
    def test_a_question_is_written_with_who_asks_and_its_options(self):
        done = self.ask("q7", "--option", "Yes::ships at noon", "--option", "No")
        self.assertEqual(done.returncode, 0, done.stderr)
        got = self.question()
        self.assertIsInstance(got.pop("asked_at"), float)
        self.assertEqual(got, {"v": 1, "id": "q7", "track": "maple", "sid": SID, "asker": "Ada",
                               "text": "Ship it today?", "multi": False,
                               "options": [{"label": "Yes", "description": "ships at noon"},
                                           {"label": "No"}]})

    def test_recommended_appears_only_when_the_asker_set_it(self):
        self.ask("q1", "--option", "Yes (Recommended)", "--option", "No")
        self.assertEqual([o.get("recommended") for o in self.question("q1")["options"]], [None, None])
        self.ask("q2", "--option", "Yes", "--option", "No", "--recommend", "No")
        self.assertEqual([o.get("recommended") for o in self.question("q2")["options"]], [None, True])

    def test_multi_select_and_a_question_with_no_options(self):
        self.ask("q1", "--option", "a", "--option", "b", "--multi")
        self.assertIs(self.question("q1")["multi"], True)
        self.ask("q2")
        self.assertEqual(self.question("q2")["options"], [])

    def test_what_cannot_be_a_card_is_refused_and_nothing_is_written(self):
        cases = {
            "no text": dict(text="  \n"),
            "recommend names no option": dict(args=("--option", "Yes", "--recommend", "Maybe")),
            "two options with one label": dict(args=("--option", "Yes", "--option", "Yes::again")),
            "an empty label": dict(args=("--option", "::only words")),
            "multi without options": dict(args=("--multi",)),
            "a consent question": dict(text="CONSENT: delete the key?"),
            "a command with no Paste": dict(text="Run this: $ ./apply.sh"),
            "a command in an option with no Paste": dict(args=("--option", "Run::type $ sudo true")),
            "a command opening a description": dict(args=("--option", "Check::$ pwd")),
        }
        for name, case in cases.items():
            with self.subTest(name):
                done = self.ask("q7", *case.get("args", ()), text=case.get("text", "Ship?"))
                self.assertEqual(done.returncode, 2, done.stdout)
                self.assertTrue(done.stderr.startswith("boss-ask: "), done.stderr)
                self.assertFalse((self.dir / "q7.json").exists())

    def test_a_command_with_its_paste_named_is_taken(self):
        done = self.ask("q7", text="Paste: apply on my card. $ ./apply.sh")
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_a_track_or_id_that_is_not_a_plain_name_is_refused(self):
        for track, id in (("../x", "q1"), ("maple", "../q1"), ("maple", "q1.answer"), ("Ma ple", "q1")):
            with self.subTest(track=track, id=id):
                done = self.run_ask(track, id, "--asker", "Ada", text="?")
                self.assertEqual(done.returncode, 2)
        self.assertFalse((self.cfg / "pm").exists())

    def test_without_a_session_id_no_row_could_ring_so_it_is_refused(self):
        env = {k: v for k, v in self.env.items() if k != "CLAUDE_CODE_SESSION_ID"}
        done = self.run_ask("maple", "q7", "--asker", "Ada", text="?", env=env)
        self.assertEqual(done.returncode, 2)

    def test_an_id_already_used_is_refused_so_no_old_answer_is_picked_up(self):
        self.ask()
        self.assertEqual(self.ask().returncode, 2)
        (self.dir / "q7.json").unlink()
        self.answer(choices=["Yes"])
        self.assertEqual(self.ask().returncode, 2)


class Waiting(AskCase):
    def wait(self, id="q7"):
        return self.run_ask("maple", id, "--wait")

    def test_a_chosen_option_is_one_answer_line(self):
        self.ask("q7", "--option", "Yes", "--option", "No")
        self.answer(choices=["Yes"])
        done = self.wait()
        self.assertEqual((done.returncode, done.stdout), (0, "ANSWER q7: Yes\n"))

    def test_choices_and_typed_text_stay_on_one_line(self):
        self.ask()
        self.answer(choices=["a", "b"], text="but on Friday\nnot before noon")
        self.assertEqual(self.wait().stdout, "ANSWER q7: a, b. but on Friday / not before / noon\n")
        self.ask("q8")
        self.answer("q8", text="neither")
        self.assertEqual(self.wait("q8").stdout, "ANSWER q8: neither\n")

    def test_no_answer(self):
        self.ask()
        self.answer(no_answer=True)
        self.assertEqual(self.wait().stdout, "NO ANSWER q7: the owner pressed 'no answer'\n")
        self.ask("q8")
        self.answer("q8", text="later", no_answer=True)
        self.assertEqual(self.wait("q8").stdout,
                         "NO ANSWER q8: the owner pressed 'no answer'. later\n")

    def test_it_blocks_until_the_answer_file_appears(self):
        self.ask()
        proc = subprocess.Popen([str(BIN), "maple", "q7", "--wait"], env=self.env,
                                stdout=subprocess.PIPE, text=True)
        self.addCleanup(proc.kill)
        with self.assertRaises(subprocess.TimeoutExpired):
            proc.wait(timeout=1.5)
        self.answer(choices=["Yes"])
        out, _ = proc.communicate(timeout=10)
        self.assertEqual((proc.returncode, out), (0, "ANSWER q7: Yes\n"))

    def test_an_answer_that_was_read_is_marked_read(self):
        self.ask()
        self.answer(choices=["Yes"])
        self.assertFalse((self.dir / "q7.read").exists())
        self.wait()
        self.assertTrue((self.dir / "q7.read").exists())

    def test_waiting_on_a_question_never_asked_fails_at_once(self):
        done = self.wait("q9")
        self.assertEqual((done.returncode, done.stdout), (2, ""))


class Restart(AskCase):
    def test_a_restarted_boss_that_waits_is_the_one_whose_row_rings(self):
        self.ask()
        env = dict(self.env, CLAUDE_CODE_SESSION_ID="99999999-2222-3333-4444-555555555555")
        proc = subprocess.Popen([str(BIN), "maple", "q7", "--wait"], env=env, stdout=subprocess.PIPE, text=True)
        self.addCleanup(proc.kill)
        with self.assertRaises(subprocess.TimeoutExpired):
            proc.wait(timeout=1.5)
        self.assertEqual(self.question()["sid"], env["CLAUDE_CODE_SESSION_ID"])
        self.answer(choices=["Yes"])
        self.assertEqual(proc.communicate(timeout=10)[0], "ANSWER q7: Yes\n")


class Races(AskCase):
    """What happens between two steps, driven in process."""

    def setUp(self):
        super().setUp()
        patch = mock.patch.dict(os.environ, self.env)
        patch.start()
        self.addCleanup(patch.stop)

    def test_an_answer_that_lands_during_a_withdraw_keeps_the_question(self):
        self.ask()
        real = os.replace

        def replace(src, dst):
            real(src, dst)
            if str(dst).endswith(".withdrawn"):
                self.answer(choices=["Yes"])

        with mock.patch("os.replace", replace), self.assertRaises(ask.Refused):
            ask.withdraw("maple", "q7")
        self.assertEqual(ask.cards("maple"), {"q7": "answered"})

    def test_ids_are_q_and_a_number_so_a_word_of_a_blocker_never_is_one(self):
        for id in ("deploy", "q", "Q7", "q7b"):
            with self.subTest(id):
                self.assertEqual(self.ask(id).returncode, 2)

    def test_an_answer_that_is_not_words_is_unreadable_not_a_crash(self):
        self.ask("q1")
        self.ask("q2")
        self.answer("q1", choices=[None])
        done = self.run_ask("maple", "--list")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("q1 unreadable", done.stdout)
        self.assertIn("q2 open", done.stdout)
        self.assertEqual(self.run_ask("maple", "q1", "--wait").returncode, 2)


class Garbled(AskCase):
    def test_empty_values_of_the_wrong_type_are_no_answer_to_act_on(self):
        self.ask("q1")
        (self.dir / "q1.answer.json").write_text('{"choices": false, "text": 0}')
        done = self.run_ask("maple", "q1", "--wait")
        self.assertEqual((done.returncode, done.stdout), (2, ""))
        self.assertFalse((self.dir / "q1.read").exists())

    def test_an_answer_with_nothing_in_it_is_refused(self):
        self.ask("q1")
        (self.dir / "q1.answer.json").write_text("{}")
        done = self.run_ask("maple", "q1", "--wait")
        self.assertEqual((done.returncode, done.stdout), (2, ""))
        self.assertFalse((self.dir / "q1.read").exists())

    def test_an_unreadable_answer_is_not_a_card(self):
        self.ask("q1")
        self.answer("q1", choices=[None])
        with mock.patch.dict(os.environ, self.env):
            self.assertEqual(ask.cards("maple"), {})

    def test_cards_reads_the_answer_under_the_config_it_is_given(self):
        self.ask("q1")
        self.answer("q1", choices=["Yes"])
        other = Path(tempfile.mkdtemp(prefix="boss-ask-other-"))
        self.addCleanup(shutil.rmtree, other, True)
        env = dict(self.env, CLAUDE_CONFIG_DIR=str(other))
        with mock.patch.dict(os.environ, env):
            self.assertEqual(ask.cards("maple", self.cfg), {"q1": "answered"})


class WithdrawAndList(AskCase):
    def test_withdraw_takes_the_card_down(self):
        self.ask()
        self.assertEqual(self.run_ask("maple", "q7", "--withdraw").returncode, 0)
        self.assertFalse((self.dir / "q7.json").exists())
        self.assertEqual(self.ask().returncode, 2)          # the id stays taken
        done = self.run_ask("maple", "q7", "--wait")
        self.assertEqual((done.returncode, done.stdout), (0, "NO ANSWER q7: the question was withdrawn\n"))

    def test_one_unreadable_answer_does_not_hide_the_list(self):
        self.ask("q1")
        self.ask("q2")
        (self.dir / "q1.answer.json").write_text("{half")
        done = self.run_ask("maple", "--list")
        self.assertEqual(done.returncode, 0)
        self.assertIn("q1 unreadable", done.stdout)
        self.assertIn("q2 open", done.stdout)

    def test_an_answered_question_is_not_withdrawn(self):
        self.ask()
        self.answer(choices=["Yes"])
        self.assertEqual(self.run_ask("maple", "q7", "--withdraw").returncode, 2)
        self.assertTrue((self.dir / "q7.json").exists())

    def test_list_says_open_or_the_answer_and_marks_nothing_read(self):
        self.ask("q1")
        self.ask("q2")
        self.answer("q2", choices=["Yes"])
        done = self.run_ask("maple", "--list")
        self.assertEqual(done.stdout, "q1 open\nANSWER q2: Yes\n")
        self.assertFalse((self.dir / "q2.read").exists())


if __name__ == "__main__":
    unittest.main()
