#!/usr/bin/env python3
"""Tests for pane_sweep.py and its call in boss-pulse.py (session-tidy 02).

Run: python3 skills/boss/test_pane_sweep.py

No real tmux pane is ever touched. The module tests use a faked tmux; the hook tests run
boss-pulse.py as a process with a fake `tmux` executable first on PATH and a throwaway
CLAUDE_CONFIG_DIR. The first test proves the modules under test are the ones in this tree.
"""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pane_sweep  # noqa: E402
import registry  # noqa: E402

PULSE = HERE / "boss-pulse.py"
OWN = "%1"
SESSION = "$7"


def pane(pid_, cmd="bash", role="", dead=False, session=SESSION, pid=1000, owner="", linked="1"):
    return {"id": pid_, "pid": pid, "cmd": cmd, "role": role, "dead": dead, "session": session, "owner": owner, "linked": linked}


class FakeTmux:
    """A tmux holding panes per session; records every call it gets."""

    def __init__(self, panes, own_session=SESSION):
        self.panes = list(panes)
        self.own_session = own_session
        self.calls = []
        self.fail_kill = False
        self.list_fails = False

    def run(self, args):
        self.calls.append(list(args))
        if args[0] == "display-message":
            return self.own_session + "\n"
        if args[0] == "list-panes":
            if self.list_fails:
                return None
            assert args[1:3] == ["-s", "-t"], "only the own session may be listed: %r" % args
            target = args[3]
            return "".join("\t".join([p["id"], str(p["pid"]), p["cmd"], "1" if p["dead"] else "0",
                                       p["session"], p["role"] or "-", p["owner"] or "-", p["linked"]]) + "\n"
                           for p in self.panes if p["session"] == target)
        if args[0] == "kill-pane":
            if self.fail_kill:
                return None
            self.panes = [p for p in self.panes if p["id"] != args[2]]
            return ""
        raise AssertionError("unexpected tmux call %r" % args)

    def killed_targets(self):
        return [c[2] for c in self.calls if c[0] == "kill-pane"]


class FakeProc:
    def __init__(self, age=3600, children=()):
        self._age, self.children = age, set(children)

    def age(self, pid):
        return self._age

    def has_child(self, pid):
        return pid in self.children


class ItIsMyCopy(unittest.TestCase):
    def test_the_module_under_test_is_in_this_tree(self):
        print("pane_sweep resolved to:", Path(pane_sweep.__file__).resolve())
        self.assertEqual(Path(pane_sweep.__file__).resolve(), HERE / "pane_sweep.py")


class Sweep(unittest.TestCase):

    def test_a_bare_shell_in_the_own_session_is_killed(self):
        t = FakeTmux([pane(OWN, "claude"), pane("%2")])
        out = pane_sweep.sweep(t, OWN, FakeProc())
        self.assertEqual([k[:2] for k in out], [("%2", SESSION)])
        self.assertIn("bare shell", out[0][2])
        self.assertEqual(t.killed_targets(), ["%2"])

    def test_every_shell_name_counts_and_a_program_does_not(self):
        t = FakeTmux([pane(OWN, "claude"), pane("%2", "zsh"), pane("%3", "ssh"), pane("%4", "vim"),
                      pane("%5", "claude"), pane("%6", "node"), pane("%7", "python3")])
        pane_sweep.sweep(t, OWN, FakeProc())
        self.assertEqual(t.killed_targets(), ["%2"])

    def test_a_shell_with_a_child_process_is_kept(self):
        t = FakeTmux([pane(OWN, "claude"), pane("%2", pid=2000)])
        pane_sweep.sweep(t, OWN, FakeProc(children=[2000]))
        self.assertEqual(t.killed_targets(), [])

    def test_a_pane_with_a_worker_role_is_kept(self):
        t = FakeTmux([pane(OWN, "claude"), pane("%2", role="worker"), pane("%3", role="concierge")])
        pane_sweep.sweep(t, OWN, FakeProc())
        self.assertEqual(t.killed_targets(), [])

    def test_a_stamped_pane_is_kept_whoever_stamped_it(self):
        """`retire --keep` leaves a bare shell stamped by this boss on purpose; another boss's is not ours."""
        t = FakeTmux([pane(OWN, "claude"), pane("%2", owner="%9"), pane("%3", owner=OWN)])
        pane_sweep.sweep(t, OWN, FakeProc())
        self.assertEqual(t.killed_targets(), [])

    def test_a_window_linked_into_another_session_is_kept(self):
        t = FakeTmux([pane(OWN, "claude"), pane("%2", linked="2")])
        pane_sweep.sweep(t, OWN, FakeProc())
        self.assertEqual(t.killed_targets(), [])

    def test_the_boss_own_pane_is_never_killed_even_when_it_looks_bare(self):
        t = FakeTmux([pane(OWN, "bash")])
        pane_sweep.sweep(t, OWN, FakeProc())
        self.assertEqual(t.killed_targets(), [])

    def test_another_session_is_never_listed_nor_killed(self):
        t = FakeTmux([pane(OWN, "claude"), pane("%2", session="$9"), pane("%3", session="$9")])
        pane_sweep.sweep(t, OWN, FakeProc())
        self.assertEqual(t.killed_targets(), [])
        for c in t.calls:
            self.assertNotIn("-a", c, "a sweep must never read the whole server")
            if c[0] == "list-panes":
                self.assertEqual(c[3], SESSION)

    def test_a_pane_listed_in_two_sessions_is_kept(self):
        t = FakeTmux([pane(OWN, "claude"), pane("%2"), pane("%2", session="$9")])
        t.panes[2]["session"] = SESSION       # a linked window lists the pane twice in the own session
        pane_sweep.sweep(t, OWN, FakeProc())
        self.assertEqual(t.killed_targets(), [])

    def test_a_young_shell_is_kept(self):
        t = FakeTmux([pane(OWN, "claude"), pane("%2")])
        pane_sweep.sweep(t, OWN, FakeProc(age=5))
        self.assertEqual(t.killed_targets(), [])

    def test_an_unreadable_age_or_dead_pane_is_kept(self):
        t = FakeTmux([pane(OWN, "claude"), pane("%2"), pane("%3", dead=True)])
        proc = FakeProc()
        proc.age = lambda pid: None if pid == 1000 else 3600
        pane_sweep.sweep(t, OWN, proc)
        self.assertEqual(t.killed_targets(), [])

    def test_without_a_pane_of_its_own_nothing_is_swept(self):
        for own in ("", None, "1", "$3"):
            t = FakeTmux([pane("%2")])
            self.assertEqual(pane_sweep.sweep(t, own, FakeProc()), [])
            self.assertEqual(t.calls, [])

    def test_a_failing_list_or_kill_never_raises(self):
        t = FakeTmux([pane(OWN, "claude"), pane("%2"), pane("%3")])
        t.fail_kill = True
        self.assertEqual(pane_sweep.sweep(t, OWN, FakeProc()), [])
        self.assertEqual(len(t.killed_targets()), 2, "a failed kill does not stop the next")
        t.list_fails = True
        self.assertEqual(pane_sweep.sweep(t, OWN, FakeProc()), [])

    def test_a_broken_adapter_never_raises(self):
        class Boom:
            def run(self, args):
                raise RuntimeError("tmux exploded")
        self.assertEqual(pane_sweep.sweep(Boom(), OWN, FakeProc()), [])

    def test_a_pane_that_changed_before_the_kill_is_kept(self):
        t = FakeTmux([pane(OWN, "claude"), pane("%2")])
        real = t.run
        seen = []

        def run(args):
            out = real(args)
            if args[0] == "list-panes":
                seen.append(1)
                if len(seen) == 1:                  # after the first look, a program starts there
                    t.panes[1]["cmd"] = "vim"
            return out
        t.run = run
        pane_sweep.sweep(t, OWN, FakeProc())
        self.assertEqual(t.killed_targets(), [])

    def test_the_real_proc_reads_a_live_process_and_its_children(self):
        proc = pane_sweep.Proc()
        age = proc.age(os.getpid())
        self.assertIsNotNone(age)
        self.assertGreater(age, 0)
        self.assertIsNone(proc.age(2 ** 22 + 12345))
        kid = subprocess.Popen(["sleep", "30"])
        try:
            self.assertTrue(proc.has_child(os.getpid()))
        finally:
            kid.kill()
            kid.wait()
        kid_pid = kid.pid
        self.assertFalse(proc.has_child(kid_pid))


FAKE_TMUX = r'''#!/usr/bin/env python3
import json, os, sys
st = os.environ["FAKE_TMUX_STATE"]
args = sys.argv[1:]
with open(st + ".calls", "a") as f:
    f.write(json.dumps(args) + "\n")
data = json.load(open(st))
if args[0] == "display-message":
    print(data["own_session"])
elif args[0] == "list-panes":
    if "-a" in args:
        print("fake tmux: whole-server listing is not allowed here", file=sys.stderr); sys.exit(9)
    target = args[args.index("-t") + 1]
    for p in data["panes"]:
        if p["session"] == target:
            print("\t".join([p["id"], str(p["pid"]), p["cmd"], "0", p["session"], p["role"] or "-", p.get("owner") or "-", "1"]))
elif args[0] == "kill-pane":
    if data.get("fail_kill"):
        sys.exit(1)
    data["panes"] = [p for p in data["panes"] if p["id"] != args[2]]
    json.dump(data, open(st, "w"))
sys.exit(0)
'''


class Hook(unittest.TestCase):
    """boss-pulse.py as the harness runs it, against a fake tmux."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="pane-sweep-test-"))
        for d in ("pm/.boss-sessions", "pm/.pulse", "sessions", "bin"):
            (self.tmp / d).mkdir(parents=True)
        self.sid = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
        (self.tmp / "pm/.boss-sessions" / self.sid).write_text("demo\n")
        exe = self.tmp / "bin" / "tmux"
        exe.write_text(FAKE_TMUX)
        exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
        self.state = self.tmp / "tmux.json"
        self.register(OWN)
        self.shell = subprocess.Popen(["sleep", "300"])      # a stand-in shell pid: alive, no child
        self.addCleanup(lambda: (self.shell.kill(), self.shell.wait()))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def register(self, pane_id):
        """The boss's own record in Claude Code's session registry, naming its pane."""
        rec = {"pid": os.getpid(), "procStart": registry.process(os.getpid())["start"], "sessionId": self.sid, "tmux": "dev:@3.%%%s" % pane_id.lstrip("%"),
               "name": "Boss", "status": "busy", "cwd": str(self.tmp)}
        (self.tmp / "sessions" / (self.sid + ".json")).write_text(json.dumps(rec))

    def set_panes(self, panes, fail_kill=False):
        self.state.write_text(json.dumps({"own_session": SESSION, "panes": panes, "fail_kill": fail_kill}))

    def stop(self, sid=None, env_pane=OWN, hook="Stop"):
        payload = {"session_id": sid or self.sid, "hook_event_name": hook, "stop_hook_active": False}
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.tmp), PATH="%s:%s" % (self.tmp / "bin", os.environ["PATH"]),
                   FAKE_TMUX_STATE=str(self.state), BOSS_SWEEP_MIN_AGE="0")
        env.pop("TMUX_PANE", None)
        if env_pane:
            env["TMUX_PANE"] = env_pane
        res = subprocess.run([sys.executable, str(PULSE)], input=json.dumps(payload),
                             capture_output=True, text=True, env=env, timeout=20)
        self.assertEqual(res.returncode, 0, res.stderr)
        return res

    def left(self):
        return [p["id"] for p in json.loads(self.state.read_text())["panes"]]

    def log(self):
        p = self.tmp / "pm/.pulse" / (self.sid + ".silence.log")
        return p.read_text() if p.exists() else ""

    def panes(self, **kw):
        return [pane(OWN, "claude"), pane("%2", pid=self.shell.pid, **kw)]

    def test_the_pulse_kills_a_bare_shell_and_logs_one_line(self):
        self.set_panes(self.panes())
        self.stop()
        self.assertEqual(self.left(), [OWN])
        lines = [l for l in self.log().splitlines() if "\tpane-killed\t" in l]
        self.assertEqual(len(lines), 1, self.log())
        for part in ("pane=%2", "session=" + SESSION, "reason="):
            self.assertIn(part, lines[0])
        self.assertIn("\tdemo\t", lines[0])

    def test_it_runs_with_no_goal_and_a_silent_pulse(self):
        self.set_panes(self.panes())
        self.stop()
        self.assertIn("no-goal", self.log())
        self.assertEqual(self.left(), [OWN])

    def test_a_worker_role_or_a_child_keeps_the_pane(self):
        self.set_panes(self.panes(role="worker"))
        self.stop()
        self.assertEqual(self.left(), [OWN, "%2"])
        kid = subprocess.Popen(["sleep", "30"])
        self.addCleanup(lambda: (kid.kill(), kid.wait()))
        sh = subprocess.Popen(["bash", "-c", "sleep 30 & wait"])
        self.addCleanup(lambda: (sh.kill(), sh.wait()))
        import time
        time.sleep(0.3)
        self.set_panes([pane(OWN, "claude"), pane("%2", pid=sh.pid)])
        self.stop()
        self.assertEqual(self.left(), [OWN, "%2"])

    def test_another_session_is_untouched_and_never_listed(self):
        self.set_panes(self.panes() + [pane("%8", session="$9", pid=self.shell.pid)])
        self.stop()
        self.assertEqual(self.left(), [OWN, "%8"])
        calls = [json.loads(l) for l in (Path(str(self.state) + ".calls")).read_text().splitlines()]
        self.assertTrue(all("-a" not in c for c in calls), calls)

    def test_no_tmux_pane_in_the_environment_means_no_sweep(self):
        self.set_panes(self.panes())
        self.stop(env_pane=None)
        self.assertEqual(self.left(), [OWN, "%2"])

    def test_an_inherited_pane_the_registry_does_not_confirm_sweeps_nothing(self):
        """A test run or a nested shell inherits TMUX_PANE: the boss's own record must name it."""
        self.set_panes(self.panes())
        self.register("%5")
        self.stop()
        self.assertEqual(self.left(), [OWN, "%2"])
        (self.tmp / "sessions" / (self.sid + ".json")).unlink()
        self.stop()
        self.assertEqual(self.left(), [OWN, "%2"])
        self.assertFalse(Path(str(self.state) + ".calls").exists(), "tmux must not even be asked")

    def test_a_non_boss_session_sweeps_nothing(self):
        self.set_panes(self.panes())
        self.stop(sid="bbbbbbbb-bbbb-cccc-dddd-eeeeeeeeeeee")
        self.assertEqual(self.left(), [OWN, "%2"])

    def test_a_failing_kill_does_not_fail_the_hook(self):
        self.set_panes(self.panes(), fail_kill=True)
        self.stop()
        self.assertEqual(self.left(), [OWN, "%2"])
        self.assertNotIn("pane-killed", self.log())

    def test_no_tmux_at_all_does_not_fail_the_hook(self):
        (self.tmp / "bin" / "tmux").write_text("#!/bin/sh\nexit 1\n")
        self.set_panes(self.panes())
        self.stop()

    def test_the_default_age_floor_keeps_a_shell_that_just_started(self):
        self.set_panes(self.panes())
        payload = {"session_id": self.sid, "hook_event_name": "Stop", "stop_hook_active": False}
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.tmp), PATH="%s:%s" % (self.tmp / "bin", os.environ["PATH"]),
                   FAKE_TMUX_STATE=str(self.state), TMUX_PANE=OWN)
        env.pop("BOSS_SWEEP_MIN_AGE", None)
        subprocess.run([sys.executable, str(PULSE)], input=json.dumps(payload), capture_output=True,
                       text=True, env=env, timeout=20, check=True)
        self.assertEqual(self.left(), [OWN, "%2"])


if __name__ == "__main__":
    unittest.main()
