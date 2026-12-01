#!/usr/bin/env python3
"""Tests for boss-pulse.py, the Stop hook that keeps a boss working.

Run: python3 skills/boss/test_boss_pulse.py

The hook runs the way the harness runs it — as a process, JSON on stdin —
against a throwaway CLAUDE_CONFIG_DIR with no tmux and no live peers, so
`idle_workers()` returns empty without shelling out.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

PULSE = Path(__file__).resolve().parent / "boss-pulse.py"
sys.path.insert(0, str(PULSE.parent))
import registry  # noqa: E402
TRACK = "demo"


def spoken(text):
    """What the boss reads: the context of a pulse, or the reason of a Stop block."""
    if not text:
        return ""
    out = json.loads(text)
    return out["reason"] if out.get("decision") == "block" else out["hookSpecificOutput"]["additionalContext"]


class PulseCase(unittest.TestCase):

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="boss-pulse-test-"))
        for d in ("pm/.boss-sessions", "pm/.pulse", "sessions"):
            (self.tmp / d).mkdir(parents=True)
        self.sid = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
        (self.tmp / "pm/.boss-sessions" / self.sid).write_text(TRACK + "\n")
        self.goal(open_=True)
        self.tracker(blockers="")
        self.meminfo = self.tmp / "meminfo"
        self.meminfo.write_text("MemAvailable:   67108864 kB\n")     # 64 GB free: the floor holds

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def goal(self, open_=True, next_="- do a thing"):
        (self.tmp / "pm" / (TRACK + ".goal.md")).write_text(
            "# Objective\n\n_Status: %s_\n\n## Outcome\nShip the thing.\n\n"
            "## Done when\n- [ ] it ships\n\n## Next, in priority order\n%s\n"
            % ("OPEN" if open_ else "MET", next_), encoding="utf-8")

    def tracker(self, blockers=""):
        (self.tmp / "pm" / (TRACK + ".md")).write_text(
            "# Tracker\n\n## Roster\n| none |\n\n## Open blockers\n%s\n\n## Decisions\n- d\n"
            % blockers, encoding="utf-8")

    def register(self, status="busy", waiting_for=None):
        """This boss's own record in Claude Code's session registry."""
        rec = {"pid": os.getpid(), "sessionId": self.sid, "tmux": "9:@1.%901",
               "name": "Boss", "status": status, "cwd": str(self.tmp)}
        if waiting_for is not None:
            rec["waitingFor"] = waiting_for
        (self.tmp / "sessions" / (self.sid + ".json")).write_text(json.dumps(rec))

    def stop(self, sid=None):
        payload = {"session_id": sid or self.sid, "hook_event_name": "Stop",
                   "stop_hook_active": False}
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.tmp), BOSS_MEMINFO=str(self.meminfo))
        res = subprocess.run([sys.executable, str(PULSE)], input=json.dumps(payload),
                             capture_output=True, text=True, env=env, timeout=20)
        self.assertEqual(res.returncode, 0, res.stderr)
        out = res.stdout.strip()
        return spoken(out)


class StuckBoss(PulseCase):
    """The failure to kill: the boss ends its turn while blocked, saying nothing."""

    def test_an_open_blocker_at_stop_makes_the_boss_ask(self):
        self.tracker(blockers="- waiting on the owner to pick the org")
        out = self.stop()
        self.assertIn("boss-ask", out)
        self.assertNotIn("concierge", out.lower())
        self.assertIn("pick the org", out)

    def test_no_blocker_no_pulse(self):
        self.goal(next_="- do a thing (→ Ada)")     # all of NEXT is being worked
        self.assertEqual(self.stop(), "",
                         "a boss with nothing open must stay silent")

    def test_a_boss_already_asking_is_not_pushed(self):
        """It is visibly waiting. Pushing it again would stack on the dialog."""
        self.tracker(blockers="- waiting on the owner to pick the org")
        self.register(status="waiting", waiting_for="input needed")
        self.assertEqual(self.stop(), "")

    def test_a_permission_prompt_also_counts_as_asking(self):
        self.tracker(blockers="- waiting on the owner to pick the org")
        self.register(status="busy", waiting_for="permission prompt")
        self.assertEqual(self.stop(), "")

    def test_three_blockers_still_produce_one_question(self):
        self.tracker(blockers="- pick the org\n- approve the spend\n- confirm the deploy")
        out = self.stop()
        self.assertIn("One question", out)
        self.assertIn("hold the rest", out)

    def test_a_met_objective_ends_the_pulse(self):
        self.tracker(blockers="- pick the org")
        self.goal(open_=False)
        self.assertEqual(self.stop(), "",
                         "a finished objective must not keep nagging")

    def test_a_stop_hook_already_blocking_is_left_alone(self):
        self.tracker(blockers="- pick the org")
        payload = {"session_id": self.sid, "hook_event_name": "Stop",
                   "stop_hook_active": True}
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.tmp))
        res = subprocess.run([sys.executable, str(PULSE)], input=json.dumps(payload),
                             capture_output=True, text=True, env=env, timeout=20)
        self.assertEqual(res.stdout.strip(), "")

    def test_background_work_still_running_is_not_a_stuck_boss(self):
        self.tracker(blockers="- pick the org")
        payload = {"session_id": self.sid, "hook_event_name": "Stop",
                   "stop_hook_active": False,
                   "background_tasks": [{"status": "running"}]}
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.tmp))
        res = subprocess.run([sys.executable, str(PULSE)], input=json.dumps(payload),
                             capture_output=True, text=True, env=env, timeout=20)
        self.assertEqual(res.stdout.strip(), "")

    def test_a_blocker_whose_card_has_an_unreadable_answer_is_pressed_again(self):
        import importlib.util
        qdir = self.tmp / "pm" / "questions" / TRACK
        qdir.mkdir(parents=True)
        (qdir / "q1.json").write_text("{}")
        body = "## Open blockers\n- q1: pick the org\n\n## Next\n"
        spec = importlib.util.spec_from_file_location("pulse_u_%d" % time.monotonic_ns(), str(PULSE))
        mod = importlib.util.module_from_spec(spec)
        old = os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.tmp)
        try:
            spec.loader.exec_module(mod)
            for answer, listed in (('{"choices": [1]}', True), ('{"choices": ["Yes"]}', False)):
                (qdir / "q1.answer.json").write_text(answer)
                cards = mod.ask.cards(TRACK)
                with self.subTest(answer=answer):
                    self.assertEqual(mod.open_blockers(body, cards) != [], listed)
        finally:
            if old is None:
                os.environ.pop("CLAUDE_CONFIG_DIR", None)
            else:
                os.environ["CLAUDE_CONFIG_DIR"] = old

    def test_waiting_on_a_card_does_not_hold_the_pulse(self):
        self.tracker(blockers="- pick the org")
        wait = {"status": "running", "type": "shell",
                "command": "/opt/p/skills/boss/bin/boss-ask demo q7 --wait"}
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.tmp))
        quoted = dict(wait, command='boss-ask "demo" q7 --wait        # in the background')
        for tasks, speaks in (([wait], True), ([quoted], True), ([wait, {"status": "running"}], False),
                              ([dict(wait, command=wait["command"] + "\nmake test")], False),
                              ([dict(wait, command=wait["command"] + "# x;make test")], False),
                              ([dict(wait, command=wait["command"] + "; make test")], False),
                              ([dict(wait, command="boss-ask --wait demo q7;make")], False),
                              ([dict(wait, command="boss-ask --wait demo q7&&make")], False),
                              ([dict(wait, command="boss-ask --wait;make")], False),
                              ([dict(wait, command="boss-ask demo deploy --wait")], False)):
            with self.subTest(tasks=tasks):
                (self.tmp / "pm/.pulse" / (self.sid + ".json")).unlink(missing_ok=True)
                payload = {"session_id": self.sid, "hook_event_name": "Stop",
                           "stop_hook_active": False, "background_tasks": tasks}
                res = subprocess.run([sys.executable, str(PULSE)], input=json.dumps(payload),
                                     capture_output=True, text=True, env=env, timeout=20)
                self.assertEqual(bool(res.stdout.strip()), speaks, res.stderr)


def ticket(num, title, blocked="None (can start immediately)", status="ready-for-agent",
           claimed=None):
    lines = ["# %s: %s" % (num, title), "", "**Blocked by:** " + blocked, ""]
    if claimed:
        lines += ["**Claimed by:** " + claimed, ""]
    return "\n".join(lines + ["**Status:** " + status, ""])


class Frontier(PulseCase):
    """A goal that names a ticket graph: the pulse hands out the whole frontier."""

    def setUp(self):
        super().setUp()
        self.issues = self.tmp / "issues"
        self.issues.mkdir()

    def goal_with_tickets(self, source):
        (self.tmp / "pm" / (TRACK + ".goal.md")).write_text(
            "# Objective\n\n_Status: OPEN_\n\n## Outcome\nShip the thing.\n\n"
            "## Tickets\n%s\n\n## Next, in priority order\n- do a thing\n" % source,
            encoding="utf-8")

    def test_ready_tickets_beyond_the_team_ask_for_a_spawn(self):
        """Nobody idle, nobody busy, two tickets ready: the team is too small."""
        (self.issues / "01-api.md").write_text(ticket("01", "API"))
        (self.issues / "02-ui.md").write_text(ticket("02", "UI"))
        (self.issues / "03-docs.md").write_text(ticket("03", "Docs", blocked="01, 02"))
        self.goal_with_tickets(self.issues)
        out = self.stop()
        self.assertIn("READY NOW: 01 API; 02 UI", out)
        self.assertNotIn("03 Docs", out.split("READY NOW")[1].splitlines()[0])
        self.assertIn("Spawn 2", out)

    def test_nothing_ready_and_nobody_idle_stays_silent(self):
        (self.issues / "01-api.md").write_text(ticket("01", "API", claimed="Ada 2026-10-21 10:00",
                                                       status="in-progress"))
        (self.issues / "02-ui.md").write_text(ticket("02", "UI", blocked="01"))
        self.goal_with_tickets(self.issues)
        self.assertEqual(self.stop(), "")

    def test_a_broken_graph_is_named_and_nothing_is_dispatched(self):
        (self.issues / "01-api.md").write_text(ticket("01", "API", blocked="02"))
        (self.issues / "02-ui.md").write_text(ticket("02", "UI", blocked="01"))
        self.goal_with_tickets(self.issues)
        out = self.stop()
        self.assertIn("TICKET GRAPH BROKEN", out)
        self.assertIn("cycle", out)
        self.assertNotIn("Spawn", out)


    def cache(self, source):
        import hashlib
        return self.tmp / "pm/.pulse" / ("%s.%s.frontier.json" % (
            TRACK, hashlib.sha1(source.encode()).hexdigest()[:10]))

    def pulse_with_team(self, idle, size, names=None, statuses=None, memshort=""):
        """Run main() in-process with a stand-in for the tmux roster."""
        import contextlib
        import importlib.util
        import io
        old = os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.tmp)
        try:
            spec = importlib.util.spec_from_file_location("pulse_%d" % time.monotonic_ns(), str(PULSE))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.team = lambda sid: (idle, size, [n for n, _ in idle] if names is None else names, (), False)
            mod.worker_statuses = lambda sid: dict(statuses or {})
            mod.memory_short = lambda sid: memshort
            payload = {"session_id": self.sid, "hook_event_name": "Stop", "stop_hook_active": False}
            out, stdin = io.StringIO(), sys.stdin
            sys.stdin = io.StringIO(json.dumps(payload))
            try:
                with contextlib.redirect_stdout(out):
                    mod.main()
            finally:
                sys.stdin = stdin
        finally:
            if old is None:
                os.environ.pop("CLAUDE_CONFIG_DIR", None)
            else:
                os.environ["CLAUDE_CONFIG_DIR"] = old
        text = out.getvalue().strip()
        return spoken(text)

    def park(self, worker, event, age_s=60):
        import park
        park.set_park(TRACK, worker, event, now=time.time() - age_s, cfg=self.tmp)

    def graph_one_done_one_open(self):
        (self.issues / "11-api.md").write_text(ticket("11", "API", status="done"))
        (self.issues / "12-ui.md").write_text(ticket("12", "UI", claimed="Bea 2026-11-19 10:00",
                                                      status="in-progress"))
        self.goal_with_tickets(self.issues)

    def test_a_worker_parked_on_an_open_ticket_is_not_idle(self):
        self.graph_one_done_one_open()
        self.park("Ada", "ticket:12")
        self.assertEqual(self.pulse_with_team([("Ada", "w:1.0")], 2), "")

    def test_a_park_on_a_ticket_wakes_when_the_frontier_reports_it_done(self):
        self.graph_one_done_one_open()
        self.park("Ada", "ticket:11")
        out = self.pulse_with_team([("Ada", "w:1.0")], 2)
        self.assertIn("Ada's wait is over (ticket 11 done): dispatch it", out)

    def test_a_park_on_a_worker_wakes_when_that_worker_goes_idle(self):
        self.graph_one_done_one_open()
        self.park("Ada", "worker:Bea")
        self.assertEqual(self.pulse_with_team([("Ada", "w:1.0")], 2, statuses={"Bea": "busy"}), "")
        out = self.pulse_with_team([("Ada", "w:1.0"), ("Bea", "w:1.1")], 2,
                                   statuses={"Bea": "idle", "Ada": "idle"})
        self.assertIn("Ada's wait is over (Bea finished)", out)

    def test_a_park_on_the_owner_wakes_when_the_blocker_is_cleared(self):
        self.graph_one_done_one_open()
        self.tracker(blockers="- the org name q7")
        self.park("Ada", "owner:q7")
        self.card("q7")
        self.assertEqual(self.pulse_with_team([("Ada", "w:1.0")], 2), "")
        self.tracker(blockers="")
        out = self.pulse_with_team([("Ada", "w:1.0")], 2)
        self.assertIn("Ada's wait is over (q7 answered)", out)

    def test_an_unreadable_tracker_does_not_wake_an_owner_park(self):
        self.graph_one_done_one_open()
        self.park("Ada", "owner:q7")
        (self.tmp / "pm" / (TRACK + ".md")).unlink()
        self.assertEqual(self.pulse_with_team([("Ada", "w:1.0")], 2), "")

    def test_an_unreadable_tracker_still_expires_an_owner_park_after_two_hours(self):
        self.graph_one_done_one_open()
        self.park("Ada", "owner:q7", age_s=2 * 3600 + 60)
        (self.tmp / "pm" / (TRACK + ".md")).unlink()
        out = self.pulse_with_team([("Ada", "w:1.0")], 2)
        self.assertIn("Ada has waited 2 h on owner:q7: dispatch, re-park or retire", out)

    def test_a_park_older_than_two_hours_is_reported_expired(self):
        self.graph_one_done_one_open()
        self.park("Ada", "ticket:12", age_s=2 * 3600 + 60)
        out = self.pulse_with_team([("Ada", "w:1.0")], 2)
        self.assertIn("Ada has waited 2 h on ticket:12: dispatch, re-park or retire", out)

    SHORT = ("not spawning: 6.0 GB free, a new worker costs about 1.0 GB, and the 8 GB floor "
             "would not hold (5.0 GB left)")

    def one_ready_one_busy(self):
        (self.issues / "12-ui.md").write_text(ticket("12", "UI", claimed="Cy 2026-11-19 10:00",
                                                      status="in-progress"))
        (self.issues / "13-docs.md").write_text(ticket("13", "Docs"))
        self.goal_with_tickets(self.issues)

    def reopen_gate(self):
        """Let the next pulse speak: forget the last one (the 60 s rate gate)."""
        import boss_store
        boss_store.state_path(self.sid, "pulse", self.tmp).unlink(missing_ok=True)

    def silence_lines(self):
        return (self.tmp / "pm/.pulse" / (self.sid + ".silence.log")).read_text().splitlines()

    def test_a_refused_spawn_with_two_parked_workers_names_the_one_parked_longest(self):
        self.one_ready_one_busy()
        self.park("Ada", "ticket:12", age_s=20 * 60)
        self.park("Bea", "ticket:12", age_s=95 * 60)
        out = self.pulse_with_team([("Ada", "w:1.0"), ("Bea", "w:1.1")], 3, memshort=self.SHORT)
        self.assertIn("Retire Bea (parked 1 h 35 min on ticket:12)", out)
        self.assertNotIn("Retire Ada", out)
        self.assertIn(self.SHORT, out)
        self.assertNotIn("Spawn 1", out)

    def test_a_refused_spawn_with_nobody_parked_is_silent_and_logs_free_memory_and_floor(self):
        self.one_ready_one_busy()
        out = self.pulse_with_team([], 1, memshort=self.SHORT)
        self.assertEqual(out, "")
        line = self.silence_lines()[-1].split("\t")
        self.assertEqual(line[2], "memory-short")
        self.assertIn("6.0 GB free", line[-1])
        self.assertIn("8 GB floor", line[-1])

    def test_enough_memory_spawns_as_before(self):
        self.one_ready_one_busy()
        self.park("Bea", "ticket:12", age_s=95 * 60)
        out = self.pulse_with_team([("Bea", "w:1.1")], 2)
        self.assertIn("Spawn 1", out)
        self.assertNotIn("Retire", out)

    def test_a_retired_workers_park_stays_recorded_and_wakes_when_its_event_happens(self):
        import park
        self.one_ready_one_busy()
        self.park("Bea", "ticket:12", age_s=95 * 60)
        self.assertTrue(park.retire(TRACK, "Bea", self.tmp))
        # Bea is gone from the roster and her park holds: recorded, silent
        out = self.pulse_with_team([], 1, memshort=self.SHORT)
        self.assertEqual(out, "")
        self.assertEqual(park.read_parks(TRACK, self.tmp)["retired:Bea"].event, "ticket:12")
        # the ticket she waited on is done: the pulse says to hand her work on
        (self.issues / "12-ui.md").write_text(ticket("12", "UI", status="done"))
        out = self.pulse_with_team([], 1)
        self.assertIn("Bea was retired for memory and its wait on ticket:12 has ended", out)

    def test_a_new_worker_with_a_retired_workers_name_does_not_inherit_its_park(self):
        import park
        self.one_ready_one_busy()
        self.park("Bea", "ticket:12", age_s=95 * 60)
        park.retire(TRACK, "Bea", self.tmp)
        out = self.pulse_with_team([("Bea", "w:1.1")], 2)
        self.assertIn("IDLE NOW, yours: Bea", out)
        # her event happens while a new Bea is idle: the retired park is still reported
        self.reopen_gate()
        (self.issues / "12-ui.md").write_text(ticket("12", "UI", status="done"))
        out = self.pulse_with_team([("Bea", "w:1.1")], 2)
        self.assertIn("Bea was retired for memory and its wait on ticket:12 has ended", out)

    def test_a_worker_whose_name_has_a_kept_retired_park_is_not_offered_to_retire(self):
        import park
        self.one_ready_one_busy()
        self.park("Bea", "ticket:12", age_s=95 * 60)
        park.retire(TRACK, "Bea", self.tmp, now=time.time() - 3600)      # past the 15 min gap
        self.park("Bea", "ticket:12", age_s=30 * 60)                     # a new Bea, parked
        out = self.pulse_with_team([("Bea", "w:1.1")], 2, memshort=self.SHORT)
        self.assertNotIn("Retire Bea", out)

    def test_right_after_a_retire_nobody_else_is_offered_to_be_retired(self):
        import park
        self.one_ready_one_busy()
        self.park("Ada", "ticket:12", age_s=20 * 60)
        self.park("Bea", "ticket:12", age_s=95 * 60)
        out = self.pulse_with_team([("Ada", "w:1.0"), ("Bea", "w:1.1")], 3, memshort=self.SHORT)
        self.assertIn("Retire Bea", out)
        park.retire(TRACK, "Bea", self.tmp)
        self.reopen_gate()
        out = self.pulse_with_team([("Ada", "w:1.0")], 2, memshort=self.SHORT)
        self.assertEqual(out, "")                        # silent: nobody is offered to retire
        self.assertEqual(self.silence_lines()[-1].split("\t")[2], "memory-short")

    def test_an_expired_park_is_dispatched_not_retired_when_memory_is_short(self):
        self.one_ready_one_busy()
        self.park("Bea", "ticket:12", age_s=2 * 3600 + 60)
        out = self.pulse_with_team([("Bea", "w:1.1")], 2, memshort=self.SHORT)
        self.assertNotIn("Retire Bea", out)
        self.assertIn("Bea has waited 2 h on ticket:12", out)

    def test_an_idle_worker_without_a_park_is_still_named_beside_a_parked_one(self):
        self.graph_one_done_one_open()
        self.park("Ada", "ticket:12")
        out = self.pulse_with_team([("Ada", "w:1.0"), ("Cy", "w:1.2")], 3)
        self.assertIn("IDLE NOW, yours: Cy (w:1.2)", out)
        self.assertNotIn("Ada", out.split("IDLE NOW")[1].splitlines()[0])

    def with_gh(self, answer):
        import park
        old, park.gh_run = park.gh_run, lambda args, timeout: answer
        self.addCleanup(setattr, park, "gh_run", old)

    def test_a_worker_parked_on_the_ci_of_its_pr_is_not_idle_until_ci_ends(self):
        self.graph_one_done_one_open()
        self.park("Ada", "ci:acme/app#5")
        self.with_gh(json.dumps({"state": "OPEN", "statusCheckRollup": [
            {"__typename": "CheckRun", "status": "IN_PROGRESS"}]}))
        self.assertEqual(self.pulse_with_team([("Ada", "w:1.0")], 2), "")

    def test_a_park_on_ci_wakes_when_the_checks_have_concluded(self):
        self.graph_one_done_one_open()
        self.park("Ada", "ci:acme/app#5")
        self.with_gh(json.dumps({"state": "OPEN", "statusCheckRollup": [
            {"__typename": "CheckRun", "status": "COMPLETED"}]}))
        out = self.pulse_with_team([("Ada", "w:1.0")], 2)
        self.assertIn("Ada's wait is over (CI of acme/app#5 finished, or the PR is no longer open): dispatch it", out)

    def test_a_park_on_a_merge_wakes_when_the_pr_is_merged(self):
        self.graph_one_done_one_open()
        self.park("Ada", "pr:acme/app#5-merged")
        self.with_gh(json.dumps({"state": "MERGED", "statusCheckRollup": []}))
        out = self.pulse_with_team([("Ada", "w:1.0")], 2)
        self.assertIn("Ada's wait is over (acme/app#5 merged or closed): dispatch it", out)

    def test_a_gh_failure_leaves_the_park_holding(self):
        self.graph_one_done_one_open()
        self.park("Ada", "ci:acme/app#5")
        self.with_gh("not json")
        self.assertEqual(self.pulse_with_team([("Ada", "w:1.0")], 2), "")

    def test_ready_work_beside_a_worker_waiting_on_its_pr_is_spawned_not_given_to_it(self):
        for n in ("01", "02"):
            (self.issues / ("%s-x.md" % n)).write_text(ticket(n, "T" + n))
        self.goal_with_tickets(self.issues)
        self.park("Ada", "ci:acme/app#5")
        self.with_gh(json.dumps({"state": "OPEN", "statusCheckRollup": [
            {"__typename": "CheckRun", "status": "QUEUED"}]}))
        out = self.pulse_with_team([("Ada", "w:1.0")], size=1)
        self.assertIn("Spawn 2 more workers", out)
        self.assertNotIn("IDLE NOW", out)

    def test_every_idle_worker_gets_a_ready_ticket(self):
        for n, name in (("01", "API"), ("02", "UI"), ("03", "Docs")):
            (self.issues / ("%s-x.md" % n)).write_text(ticket(n, name))
        self.goal_with_tickets(self.issues)
        out = self.pulse_with_team([("Ada", "w:1.0"), ("Bo", "w:1.1")], size=2)
        self.assertIn("one ticket per idle worker until the READY list runs out", out)
        self.assertIn("Spawn 1 more worker (team 2 now, no worker limit", out)

    def test_a_large_team_is_still_asked_to_grow(self):
        # no worker limit (2026-11-19): 12 running and 3 ready with one idle still spawns
        for n in range(1, 4):
            (self.issues / ("%02d-x.md" % n)).write_text(ticket("%02d" % n, "T%d" % n))
        self.goal_with_tickets(self.issues)
        out = self.pulse_with_team([("Ada", "w:1.0")], size=12)
        self.assertIn("Dispatch the READY tickets", out)
        self.assertIn("Spawn 2 more workers (team 12 now, no worker limit", out)

    def test_without_tickets_each_idle_worker_gets_a_next_item(self):
        out = self.pulse_with_team([("Ada", "w:1.0"), ("Bo", "w:1.1")], size=2)
        self.assertIn("one each, top first", out)

    def test_marks_in_next_tell_the_busy_workers_from_the_unassigned_items(self):
        (self.tmp / "pm" / (TRACK + ".goal.md")).write_text(
            "# Objective\n\n_Status: OPEN_\n\n## Outcome\nShip the thing.\n\n"
            "## Next, in priority order\n- a (→ Ada)\n- b (→ Zed)\n- c\n- d\n",
            encoding="utf-8")
        out = self.pulse_with_team([], size=1, names=["Ada"])
        self.assertIn("UNASSIGNED in NEXT: 3 of 4; marks naming a worker that is gone: Zed", out)
        self.assertIn("Spawn up to 3 more workers (team 1 now, no worker limit; the spawn refuses below 8 GB free memory) and dispatch the unassigned NEXT items", out)

    def test_a_github_graph_is_read_from_its_cache(self):
        """GitHub is too slow for a 5 s Stop hook: the pulse reads the last
        `frontier.py --json` it saved, and refreshes it in the background."""
        cache = self.cache("gh:acme/app#10")
        cache.write_text(json.dumps({"tickets": [
            {"num": "11", "title": "API", "state": "ready"},
            {"num": "12", "title": "UI", "state": "claimed"}]}))
        self.goal_with_tickets("gh:acme/app#10")
        out = self.stop()
        self.assertIn("READY NOW: 11 API", out)
        self.assertNotIn("12 UI", out)

    def test_the_first_pulse_on_a_github_graph_reads_it(self):
        fake = self.tmp / "bin"
        fake.mkdir()
        (fake / "gh").write_text("#!/bin/sh\necho '[]'\n")
        (fake / "gh").chmod(0o755)
        self.goal_with_tickets("gh:acme/app#10")
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.tmp),
                   PATH="%s:%s" % (fake, os.environ["PATH"]))
        payload = {"session_id": self.sid, "hook_event_name": "Stop", "stop_hook_active": False}
        res = subprocess.run([sys.executable, str(PULSE)], input=json.dumps(payload),
                             capture_output=True, text=True, env=env, timeout=20)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("no sub-issues", self.cache("gh:acme/app#10").read_text())
        out = json.loads(res.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("TICKET GRAPH BROKEN", out, "the first pulse reads GitHub itself")

    def fake_gh(self, script):
        fake = self.tmp / "bin"
        fake.mkdir(exist_ok=True)
        (fake / "gh").write_text(script)
        (fake / "gh").chmod(0o755)
        return fake

    def pulse_with_path(self, fake, idle=(), size=0):
        path = os.environ["PATH"]
        os.environ["PATH"] = "%s:%s" % (fake, path)
        try:
            return self.pulse_with_team(list(idle), size)
        finally:
            os.environ["PATH"] = path

    def stale_cache(self, source, ready):
        cache = self.cache(source)
        cache.write_text(json.dumps({"tickets": [
            {"num": n, "title": t, "state": "ready"} for n, t in ready]}))
        old = time.time() - 3600
        os.utime(cache, (old, old))
        return cache

    def test_a_stale_cache_is_refreshed_before_it_is_used(self):
        """A worker just closed a blocker: the old cache says nothing is ready."""
        self.stale_cache("gh:acme/app#10", [])
        sub = {"number": 12, "title": "UI", "state": "open", "labels": []}
        fake = self.fake_gh("#!/bin/sh\ncase \"$*\" in *sub_issues*) echo '%s';; *) echo '[]';; esac\n"
                            % json.dumps([sub]))
        self.goal_with_tickets("gh:acme/app#10")
        self.assertIn("READY NOW: 12 UI", self.pulse_with_path(fake))

    def test_a_failed_refresh_keeps_the_last_good_frontier(self):
        cache = self.stale_cache("gh:acme/app#10", [("11", "API")])
        fake = self.fake_gh("#!/bin/sh\necho 'HTTP 502' >&2\nexit 1\n")
        self.goal_with_tickets("gh:acme/app#10")
        out = self.pulse_with_path(fake)
        self.assertIn("READY NOW: 11 API", out)
        self.assertNotIn("BROKEN", out)
        time.sleep(1.5)                       # let any background refresh finish
        self.assertIn('"11"', cache.read_text())

    def test_a_cache_belongs_to_one_source(self):
        self.cache("gh:acme/app#10").write_text(json.dumps({"tickets": [
            {"num": "11", "title": "API", "state": "ready"}]}))
        self.goal_with_tickets("gh:acme/other#5")
        fake = self.tmp / "bin"
        fake.mkdir()
        (fake / "gh").write_text("#!/bin/sh\necho '[]'\n")
        (fake / "gh").chmod(0o755)
        path = os.environ["PATH"]
        os.environ["PATH"] = "%s:%s" % (fake, path)
        try:
            out = self.pulse_with_team([], size=0)
        finally:
            os.environ["PATH"] = path
        self.assertNotIn("11 API", out)
        self.assertIn("acme/other#5 has no sub-issues", out)

    def card(self, id, answered=False):
        d = self.tmp / "pm" / "questions" / TRACK
        d.mkdir(parents=True, exist_ok=True)
        (d / (id + ".json")).write_text(json.dumps({"v": 1, "id": id}))
        if answered:
            (d / (id + ".answer.json")).write_text(json.dumps({"v": 1, "id": id, "choices": ["Yes"]}))

    def test_a_blocker_with_an_open_card_is_not_asked_again(self):
        self.tracker(blockers="- q7 waiting on the owner to pick the org")
        self.card("q7")
        self.goal(next_="- do a thing (→ Ada)")
        self.assertEqual(self.pulse_with_team([], 2, names=["Ada", "Bo"]), "")

    def test_a_card_for_another_question_does_not_silence_a_blocker(self):
        self.tracker(blockers="- q70 waiting on the owner to pick the org")
        self.card("q7")
        self.assertIn("without asking", self.pulse_with_team([], 2, names=["Ada", "Bo"]))

    def test_an_answered_card_whose_blocker_is_still_open_says_how_to_read_it(self):
        self.tracker(blockers="- q7 waiting on the owner to pick the org")
        self.card("q7", answered=True)
        self.goal(next_="- do a thing (→ Ada)")
        out = self.pulse_with_team([], 2, names=["Ada", "Bo"])
        self.assertIn("ANSWERED q7: `boss-ask %s q7 --wait`" % TRACK, out)
        self.assertNotIn("without asking", out)

    def test_an_answered_card_has_no_rung_to_post(self):
        t0 = time.strftime("%Y-%m-%d %H:%M", time.localtime(time.time() - 3600))
        self.tracker(blockers="- q7 pick the org T+0 %s" % t0)
        self.card("q7", answered=True)
        out = self.pulse_with_team([], 2, names=["Ada", "Bo"])
        self.assertIn("ANSWERED q7", out)
        self.assertNotIn("boss-alert", out)

    def test_an_answer_already_read_is_not_announced_again(self):
        self.tracker(blockers="- q7 waiting on the owner to pick the org")
        self.card("q7", answered=True)
        (self.tmp / "pm" / "questions" / TRACK / "q7.read").touch()
        self.goal(next_="- do a thing (→ Ada)")
        out = self.pulse_with_team([], 2, names=["Ada", "Bo"])
        self.assertIn("without asking", out)       # read, and the blocker line was left open

    def test_idle_workers_still_get_work_while_a_card_is_open(self):
        self.tracker(blockers="- q7 waiting on the owner to pick the org")
        self.card("q7")
        out = self.pulse_with_team([("Wanda", "w:1.1")], 2)
        self.assertIn("Wanda", out)
        self.assertNotIn("without asking", out)

    def test_more_idle_workers_than_tickets_stops_at_the_frontier(self):
        (self.issues / "01-x.md").write_text(ticket("01", "API"))
        self.goal_with_tickets(self.issues)
        out = self.pulse_with_team([("Ada", "w:1.0"), ("Bo", "w:1.1")], size=2)
        self.assertIn("one ticket per idle worker until the READY list runs out", out)

    def test_a_workers_line_with_a_reason_caps_the_spawn_in_the_pulse_text(self):
        for n in range(1, 6):
            (self.issues / ("%02d-x.md" % n)).write_text(ticket("%02d" % n, "T%d" % n))
        self.goal_with_tickets(self.issues)
        path = self.tmp / "pm" / (TRACK + ".goal.md")
        path.write_text(path.read_text() + "\nWorkers: 3 - one at a time on the production box\n")
        out = self.pulse_with_team([], size=1)
        self.assertIn("Spawn 2 more workers (team 3 of 3: one at a time on the production box)", out)

    def test_a_workers_line_without_a_reason_is_ignored_and_says_so(self):
        for n in range(1, 6):
            (self.issues / ("%02d-x.md" % n)).write_text(ticket("%02d" % n, "T%d" % n))
        self.goal_with_tickets(self.issues)
        path = self.tmp / "pm" / (TRACK + ".goal.md")
        path.write_text(path.read_text() + "\nWorkers: 3\n")
        out = self.pulse_with_team([], size=1)
        self.assertIn("Spawn 5 more workers", out)
        self.assertIn("`Workers: 3` in the goal file is ignored", out)

    def test_every_idle_worker_up_to_the_list_limit_is_named(self):
        idle = [("W%d" % i, "w:1.%d" % i) for i in range(12)]
        out = self.pulse_with_team(idle, size=12)
        self.assertIn("W11 (w:1.11)", out)


class BackgroundWorkers(PulseCase):
    """A `claude --bg` worker has no pane: the hook finds it through the track's ledger."""

    def setUp(self):
        super().setUp()
        (self.tmp / "bin").mkdir()
        (self.tmp / "panes").write_text("%901\tb:0.0\t%901\tclaude\t/w\t-\t-\n")
        stub = self.tmp / "bin/tmux"
        stub.write_text('#!/bin/sh\n[ "$1" = list-panes ] && cat "%s"\nexit 0\n' % (self.tmp / "panes"))
        stub.chmod(0o755)
        self.goal(next_="- do a thing")
        self.register()
        self.ledger = []

    def bg(self, name, status, job):
        """A live background worker: a real process, its peer record and its ledger row."""
        proc = subprocess.Popen(["sleep", "60"])
        self.addCleanup(lambda: (proc.kill(), proc.wait()))
        sid = "s-" + name
        rec = {"pid": proc.pid, "procStart": registry._stat(proc.pid, "/proc")[19], "sessionId": sid,
               "kind": "bg", "jobId": job, "tmux": None, "name": name, "status": status, "startedAt": 1}
        (self.tmp / "sessions" / (sid + ".json")).write_text(json.dumps(rec))
        (self.tmp / "pm/.pulse" / (self.sid + ".pulse")).unlink(missing_ok=True)
        self.ledger.append({"sid": sid, "jobId": job, "name": name, "cwd": str(self.tmp)})
        (self.tmp / "pm" / (TRACK + ".bg-workers")).write_text(
            "".join(json.dumps(r) + "\n" for r in self.ledger))

    def register(self, status="busy", waiting_for=None):
        super().register(status, waiting_for)
        path = self.tmp / "sessions" / (self.sid + ".json")
        rec = json.loads(path.read_text())
        rec["procStart"] = registry._stat(os.getpid(), "/proc")[19]
        path.write_text(json.dumps(rec))

    def stop(self):
        path = os.environ["PATH"]
        os.environ["PATH"] = "%s:%s" % (self.tmp / "bin", path)
        try:
            return super().stop()
        finally:
            os.environ["PATH"] = path

    def test_an_idle_background_worker_gets_the_idle_nudge(self):
        self.bg("Bo", "idle", "j7")
        out = self.stop()
        self.assertIn("IDLE NOW, yours: Bo (bg:j7)", out)

    def test_a_nameless_background_worker_goes_by_a_name_boss_park_accepts(self):
        self.bg("", "idle", "j7")
        self.assertIn("IDLE NOW, yours: j7 (bg:j7)", self.stop())

    def ledger_text(self):
        return (self.tmp / "pm" / (TRACK + ".bg-workers")).read_text()

    def test_a_job_id_of_an_unusual_shape_is_reported_and_reaches_no_command_or_name(self):
        self.goal(next_="- none")
        self.bg("Bo", "idle", "j7.1")
        self.bg("Cy", "idle", "j:8")
        out = self.stop()
        self.assertIn("pm/%s.bg-workers`, lines 1, 2" % TRACK, out)
        self.assertNotIn("j7.1", out)
        self.assertNotIn("j:8", out)

    def test_a_refused_worker_stays_in_the_roster_by_its_name(self):
        self.goal(next_="- do a thing")
        self.bg("Bo", "idle", "j7.1")
        out = self.stop()
        self.assertIn("IDLE NOW, yours: Bo", out)
        self.assertIn("Dispatch NEXT", out)
        self.assertNotIn("j7.1", out)

    def test_a_refused_nameless_worker_is_counted_but_never_named(self):
        self.goal(next_="- none")
        self.bg("", "idle", "j7.1")
        out = self.stop()
        self.assertNotIn("IDLE NOW", out)
        self.assertIn("pm/%s.bg-workers`, line 1" % TRACK, out)

    def test_with_a_refused_row_a_marked_item_is_not_handed_out_again(self):
        self.goal(next_="- do a thing (\u2192 Bo)")
        self.bg("Bo", "busy", "j7.1")
        self.bg("Ada", "idle", "j1")
        out = self.stop()
        self.assertIn("pm/%s.bg-workers`, line 1" % TRACK, out)
        self.assertNotIn("Dispatch NEXT", out)
        self.assertNotIn("Spawn", out)

    def test_with_a_refused_row_an_unmarked_item_still_goes_to_an_idle_worker(self):
        self.goal(next_="- do a thing")
        self.bg("Bo", "busy", "j7.1")
        self.bg("Ada", "idle", "j1")
        out = self.stop()
        self.assertIn("Dispatch NEXT", out)
        self.assertIn("Ada", out)

    def test_with_a_refused_row_an_unmarked_item_still_gets_a_spawn(self):
        self.goal(next_="- one\n- two")
        self.bg("Bo", "busy", "j7.1")
        self.assertIn("Spawn", self.stop())

    def test_a_refused_worker_counts_against_the_team_cap(self):
        self.goal(next_="- one\n- two")
        path = self.tmp / "pm" / (TRACK + ".goal.md")
        path.write_text(path.read_text() + "\nWorkers: 1 - one at a time\n")
        self.bg("Bo", "busy", "j7.1")
        self.assertNotIn("Spawn", self.stop())

    def test_a_park_on_a_refused_worker_waits_while_it_runs(self):
        import park
        self.goal(next_="- none")
        self.bg("Bo", "busy", "j7.1")
        self.bg("Ada", "idle", "j1")
        park.set_park(TRACK, "Ada", "worker:Bo", now=time.time() - 60, cfg=self.tmp)
        self.assertNotIn("wait is over", self.stop())

    def test_only_the_first_twelve_lines_are_named_and_the_rest_counted(self):
        self.goal(next_="- none")
        for i in range(15):
            self.bg("W%d" % i, "busy", "j.%d" % i)
        out = self.stop()
        self.assertIn("lines 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12 and 3 more", out)

    def test_every_line_of_a_refused_sid_is_named_so_removing_one_brings_no_old_row_back(self):
        self.goal(next_="- none")
        self.bg("Bo", "busy", "old")
        self.ledger.append(dict(self.ledger[0], jobId="j.1"))
        (self.tmp / "pm" / (TRACK + ".bg-workers")).write_text(
            "".join(json.dumps(r) + "\n" for r in self.ledger))
        out = self.stop()
        self.assertIn("lines 1, 2", out)
        self.assertIn("remove every line named here", out)

    def test_with_a_nameless_refused_worker_a_mark_on_an_absent_name_is_kept(self):
        # The nameless worker may be the one that went by "Bo": the roster is not complete.
        self.goal(next_="- do a thing (\u2192 Bo)")
        self.bg("", "busy", "j7.1")
        out = self.stop()
        self.assertIn("pm/%s.bg-workers`, line 1" % TRACK, out)
        self.assertNotIn("Dispatch NEXT", out)
        self.assertNotIn("Spawn", out)

    def test_with_a_nameless_refused_worker_an_unmarked_item_still_gets_a_spawn(self):
        self.goal(next_="- one\n- two")
        self.bg("", "busy", "j7.1")
        self.assertIn("Spawn", self.stop())

    def test_a_worker_with_more_lines_than_the_list_holds_is_named_whole(self):
        self.goal(next_="- none")
        self.bg("Bo", "busy", "old")
        for i in range(14):
            self.ledger.append(dict(self.ledger[0], jobId="j.%d" % i))
        (self.tmp / "pm" / (TRACK + ".bg-workers")).write_text(
            "".join(json.dumps(r) + "\n" for r in self.ledger))
        out = self.stop()
        self.assertIn("lines 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15", out)

    def test_a_busy_background_worker_is_not_nudged(self):
        self.goal(next_="- do a thing (\u2192 Bo)")
        self.bg("Bo", "busy", "j7")
        self.assertEqual(self.stop(), "")

    def test_a_park_on_a_busy_background_worker_holds(self):
        import park
        self.goal(next_="- do a thing (\u2192 Bo)")
        self.bg("Ada", "idle", "j1")
        self.bg("Bo", "busy", "j7")
        park.set_park(TRACK, "Ada", "worker:Bo", cfg=self.tmp)
        self.assertEqual(self.stop(), "")
        self.bg("Bo", "idle", "j8")                     # the control: the park was really read
        self.assertIn("Ada's wait is over (Bo finished)", self.stop())


class Marker(PulseCase):
    """The track in the marker becomes a file name. Only a plain name is one."""

    def test_a_track_that_climbs_out_of_pm_is_no_track(self):
        # A goal and tracker planted one level above pm/, reachable as ../evil.
        (self.tmp / "evil.goal.md").write_text(
            "# Objective\n\n_Status: OPEN_\n\n## Next, in priority order\n- x\n", encoding="utf-8")
        (self.tmp / "evil.md").write_text(
            "# Tracker\n\n## Open blockers\n- planted blocker\n", encoding="utf-8")
        (self.tmp / "pm/.boss-sessions" / self.sid).write_text("../evil\n")
        self.assertEqual(self.stop(), "")


class OneTrackerRead(PulseCase):
    """One Stop reads the tracker once, and both consumers see that snapshot."""

    def test_the_tracker_is_read_once_per_stop(self):
        import importlib.util
        import io
        from unittest import mock
        self.tracker(blockers="- Ottilie blocked on OWNER")
        spec = importlib.util.spec_from_file_location("pulse_%d" % time.monotonic_ns(), str(PULSE))
        mod = importlib.util.module_from_spec(spec)
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.tmp)}):
            spec.loader.exec_module(mod)
            reads = []
            real = mod.boss_store.read_tracker

            def counting(*a, **kw):
                reads.append(a)
                return real(*a, **kw)

            payload = json.dumps({"session_id": self.sid, "hook_event_name": "Stop",
                                  "stop_hook_active": False})
            out = io.StringIO()
            with mock.patch.object(mod.boss_store, "read_tracker", counting), \
                    mock.patch.object(sys, "stdin", io.StringIO(payload)), \
                    mock.patch.object(sys, "stdout", out):
                self.assertEqual(mod.main(), 0)
        self.assertIn("Ottilie blocked on OWNER", out.getvalue())   # the blocker reached the text
        self.assertEqual(len(reads), 1)


class DueRungs(unittest.TestCase):
    """due_rungs() directly: which rung is due, and what counts as already said."""

    def setUp(self):
        import importlib.util
        self.tmp = Path(tempfile.mkdtemp(prefix="boss-pulse-rungs-"))
        (self.tmp / "pm").mkdir()
        # The hook resolves its paths when a function runs, so the variable
        # stays set until tearDown.
        self._old = os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.tmp)
        spec = importlib.util.spec_from_file_location("pulse_%d" % time.monotonic_ns(), str(PULSE))
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)

    def tearDown(self):
        if self._old is None:
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
        else:
            os.environ["CLAUDE_CONFIG_DIR"] = self._old
        shutil.rmtree(self.tmp, ignore_errors=True)

    def due(self, minutes_ago, fired):
        t0 = time.localtime(time.time() - minutes_ago * 60)
        line = "- Ottilie blocked on OWNER — T+0 %s" % time.strftime("%Y-%m-%d %H:%M", t0)
        (self.tmp / "pm" / (TRACK + ".md")).write_text(
            "# Tracker\n\n## Open blockers\n%s\n\n## Decisions\n" % line, encoding="utf-8")
        return self.mod.due_rungs(TRACK, fired)

    def test_rung_follows_policy(self):
        (key, rung, _, _), = self.due(100, {})
        self.assertEqual(rung, 60)
        self.assertEqual(self.due(130, {})[0][1], 120)

    def test_a_later_rung_already_fired_holds(self):
        # A state file from the old schedule (5…90…240) holds 90 at T+100,
        # where the policy now says 60: no step back down, no repeat.
        (key, _, _, _), = self.due(100, {})
        self.assertEqual(self.due(100, {key: 90}), [])
        self.assertEqual(self.due(100, {key: 60}), [])
        self.assertEqual(self.due(130, {key: 90})[0][1], 120)



class ReportedCloses(PulseCase):
    """Ticket 31: a worker's "done" report is read against the ticket on origin/main."""

    def setUp(self):
        super().setUp()
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
               "GIT_COMMITTER_EMAIL": "t@t", "PATH": os.environ["PATH"]}
        self.git = lambda *a: subprocess.run(["git", "-C", str(self.repo), *a], check=True, env=env,
                                             capture_output=True, text=True).stdout.strip()
        origin, self.repo = self.tmp / "origin.git", self.tmp / "repo"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
        subprocess.run(["git", "clone", "-q", str(origin), str(self.repo)], check=True, capture_output=True)
        self.issues = self.repo / "issues"
        self.issues.mkdir()
        (self.tmp / "pm" / (TRACK + ".goal.md")).write_text(
            "# Objective\n\n_Status: OPEN_\n\n## Outcome\nShip.\n\n## Tickets\n%s\n\n"
            "## Next, in priority order\n- x\n" % self.issues, encoding="utf-8")
        self.transcript = self.tmp / "boss.jsonl"

    def push(self, msg):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)
        self.git("push", "-q", "origin", "HEAD:main")
        return self.git("rev-parse", "--short", "HEAD")

    def report(self, text, uuid="u1"):
        rec = {"type": "user", "uuid": uuid, "message": {"role": "user", "content":
               '<cross-session-message from="uds:/x.sock" from-name="Wren">\n%s\n</cross-session-message>' % text}}
        with open(self.transcript, "a") as fh:
            fh.write(json.dumps(rec) + "\n")

    def stop_here(self):
        payload = {"session_id": self.sid, "hook_event_name": "Stop", "stop_hook_active": False,
                   "transcript_path": str(self.transcript), "cwd": str(self.repo)}
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.tmp), BOSS_MEMINFO=str(self.meminfo))
        res = subprocess.run([sys.executable, str(PULSE)], input=json.dumps(payload),
                             capture_output=True, text=True, env=env, timeout=20)
        self.assertEqual(res.returncode, 0, res.stderr)
        return spoken(res.stdout.strip())

    def test_a_commit_that_adds_a_different_ticket_is_said_to_the_boss(self):
        (self.issues / "27-a.md").write_text(ticket("27", "A"))
        self.push("one")
        (self.issues / "28-b.md").write_text(ticket("28", "B"))
        sha = self.push("adds 28")
        self.report("Ticket 27 done, pushed %s" % sha)
        out = self.stop_here()
        self.assertIn("close of ticket 27", out)
        self.assertIn(sha, out)

    def test_a_close_that_matches_is_silent(self):
        (self.issues / "27-a.md").write_text(ticket("27", "A", status="done"))
        sha = self.push("closes 27")
        self.report("Ticket 27 done, pushed %s" % sha)
        self.assertEqual(self.stop_here(), "")

    def test_a_mismatch_is_said_once(self):
        (self.issues / "27-a.md").write_text(ticket("27", "A"))
        sha = self.push("one")
        self.report("Ticket 27 done, pushed %s" % sha)
        self.assertIn("close of ticket 27", self.stop_here())
        for f in (self.tmp / "pm/.pulse").glob(self.sid + ".json"):
            st = json.loads(f.read_text())
            st["last"] = 0
            f.write_text(json.dumps(st))
        self.assertNotIn("close of ticket 27", self.stop_here())


if __name__ == "__main__":
    unittest.main(verbosity=2)
