#!/usr/bin/env python3
"""Tests for boss-panes.py --state and boss-lifecycle.sh retire --require-idle.

Run: python3 skills/boss/test_boss_lifecycle.py

Every test runs against a throwaway CLAUDE_CONFIG_DIR. tmux and boss-panes.py
are stubs; no test changes a real pane.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import boss_store  # noqa: E402
import registry  # noqa: E402


class PanesState(unittest.TestCase):
    def load_panes(self, cfg):
        os.environ["CLAUDE_CONFIG_DIR"] = str(cfg)
        try:
            spec = importlib.util.spec_from_file_location("bp%d" % time.monotonic_ns(), str(HERE / "boss-panes.py"))
            bp = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(bp)
        finally:
            os.environ.pop("CLAUDE_CONFIG_DIR")
        return bp

    def test_state_refuses_a_record_without_a_matching_procstart(self):
        tmp = Path(tempfile.mkdtemp())
        kid = subprocess.Popen(["sleep", "30"])
        try:
            (tmp / "sessions").mkdir()
            bp = self.load_panes(tmp)
            os.environ["CLAUDE_CONFIG_DIR"] = str(tmp)
            bp.TMUX = bp.fleet.MemoryTmux([bp.fleet.Pane("%7")])   # tmux, the one thing faked
            stat = Path("/proc/%d/stat" % kid.pid).read_text()
            real = stat[stat.rindex(")") + 2:].split()[19]
            outs = []
            for ps in (None, "1", real):
                rec = {"pid": kid.pid, "sessionId": "s1", "status": "idle", "cwd": str(tmp),
                       "tmux": "w:@1.%7"}
                if ps is not None:
                    rec["procStart"] = ps
                (tmp / "sessions" / ("%d.json" % kid.pid)).write_text(json.dumps(rec))
                import io, contextlib
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    old = sys.argv
                    sys.argv = ["boss-panes.py", "--state", "%7"]
                    try:
                        bp.main()
                    finally:
                        sys.argv = old
                outs.append(buf.getvalue().split("\t")[0])
            self.assertEqual(outs, ["-", "-", "s1"])
        finally:
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
            kid.kill()
            kid.wait()
            shutil.rmtree(tmp)

    def test_state_reads_the_turn_over_field_from_the_transcript_on_disk(self):
        tmp = Path(tempfile.mkdtemp())
        kid = subprocess.Popen(["sleep", "30"])
        try:
            (tmp / "sessions").mkdir()
            (tmp / "projects" / "p1").mkdir(parents=True)
            stat = Path("/proc/%d/stat" % kid.pid).read_text()
            (tmp / "sessions" / ("%d.json" % kid.pid)).write_text(json.dumps(
                {"pid": kid.pid, "sessionId": "s1", "status": "shell", "cwd": str(tmp), "tmux": "w:@1.%7",
                 "procStart": stat[stat.rindex(")") + 2:].split()[19]}))
            bp = self.load_panes(tmp)
            os.environ["CLAUDE_CONFIG_DIR"] = str(tmp)
            bp.TMUX = bp.fleet.MemoryTmux([bp.fleet.Pane("%7")])
            done = [{"type": "assistant", "uuid": "a1"}, {"type": "system", "subtype": "turn_duration"}]
            fields = {}
            for name, recs in (("over", done), ("running", done + [{"type": "user", "uuid": "u2"}]), ("none", [])):
                (tmp / "projects" / "p1" / "s1.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
                import io, contextlib
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    old = sys.argv
                    sys.argv = ["boss-panes.py", "--state", "%7"]
                    try:
                        bp.main()
                    finally:
                        sys.argv = old
                fields[name] = buf.getvalue().rstrip("\n").split("\t")[4]
            self.assertEqual(fields, {"over": "1", "running": "0", "none": "0"})
        finally:
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
            kid.kill()
            kid.wait()
            shutil.rmtree(tmp)

    def set_name(self, with_agent_name):
        """Run --set-name for pane %7 against a live peer; returns (peer name, agent-name calls)."""
        tmp = Path(tempfile.mkdtemp())
        kid = subprocess.Popen(["sleep", "30"])
        old_path, old_argv = os.environ.get("PATH", ""), sys.argv
        try:
            (tmp / "sessions").mkdir()
            stat = Path("/proc/%d/stat" % kid.pid).read_text()
            (tmp / "sessions" / ("%d.json" % kid.pid)).write_text(json.dumps(
                {"pid": kid.pid, "sessionId": "s1", "cwd": str(tmp), "name": "derived", "tmux": "w:@1.%7",
                 "nameSource": "derived", "procStart": stat[stat.rindex(")") + 2:].split()[19]}))
            bindir = tmp / "bin"
            bindir.mkdir()
            calls = tmp / "calls"
            if with_agent_name:
                fake = bindir / "agent-name"
                fake.write_text("#!/bin/sh\necho \"$@\" >> %s\necho \"$3\"\n" % calls)
                fake.chmod(0o755)
            os.environ["PATH"] = str(bindir) + os.pathsep + "/usr/bin:/bin"
            bp = self.load_panes(tmp)
            os.environ["CLAUDE_CONFIG_DIR"] = str(tmp)  # panes reads it at call time
            bp.TMUX = bp.fleet.MemoryTmux([bp.fleet.Pane("%7")])
            import io, contextlib
            with contextlib.redirect_stdout(io.StringIO()):
                sys.argv = ["boss-panes.py", "--set-name", "%7", "reviewer-1"]
                bp.main()
            name = json.loads((tmp / "sessions" / ("%d.json" % kid.pid)).read_text())["name"]
            return name, calls.read_text().split("\n")[0] if calls.exists() else None
        finally:
            os.environ["PATH"], sys.argv = old_path, old_argv
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
            kid.kill()
            kid.wait()
            shutil.rmtree(tmp)

    def test_set_name_goes_through_agent_name_when_it_is_installed(self):
        # cc-agent-names keeps an assigned name across the next prompt and a
        # resume only when it is told; a direct write is undone by its hook.
        name, call = self.set_name(with_agent_name=True)
        self.assertEqual(call, "set s1 reviewer-1")
        self.assertEqual(name, "derived")              # the fake wrote nothing itself

    def test_set_name_writes_the_peer_file_without_agent_names(self):
        name, call = self.set_name(with_agent_name=False)
        self.assertIsNone(call)
        self.assertEqual(name, "reviewer-1")


# ------------------------------------------------- boss-lifecycle --require-idle

STUB_TMUX = r'''#!/usr/bin/env bash
# records every call; answers display-message from $STUB_DIR
echo "$*" >> "$STUB_DIR/calls"
case "$1" in
  display-message)
    fmt="${@: -1}"
    case "$fmt" in
      '#{pane_id}') echo '%5' ;;
      '#{@boss_pane}') echo '' ;;
      '#{pane_current_command}') cat "$STUB_DIR/cmd" ;;
      '#{@worker_role}') cat "$STUB_DIR/role" 2>/dev/null ;;
      '#{@worker_autocompact}') cat "$STUB_DIR/autocompact" 2>/dev/null ;;
      '#{pane_pid}') cat "$STUB_DIR/panepid" 2>/dev/null ;;
      *) echo '' ;;
    esac ;;
  send-keys)
    if [[ "$*" == *"/exit"* && -f "$STUB_DIR/exits" ]]; then echo bash > "$STUB_DIR/cmd"; fi
    if [[ "$*" == *" --model "* ]]; then echo claude > "$STUB_DIR/cmd"; touch "$STUB_DIR/launched"; fi
    # Enter on the exit dialog: "Exit and stop tasks" is what it confirms.
    if [[ "$*" == "send-keys -t %5 Enter" && -f "$STUB_DIR/dialog" && ! -f "$STUB_DIR/slow" ]]; then
      echo bash > "$STUB_DIR/cmd"; fi ;;
  set-option)
    if [[ -f "$STUB_DIR/set-fails" ]]; then exit 1; fi ;;
  split-window) echo %5 ;;
  capture-pane)
    if [[ -s "$STUB_DIR/dialog" ]]; then cat "$STUB_DIR/dialog"
    elif [[ -f "$STUB_DIR/dialog" ]]; then
      printf '%s\n' "   Background work is running" "   The following will stop when you exit:" \
        "   shell · curl -s https://example.org/slow …" "   ❯ 1. Exit and stop tasks" "     2. Stay" \
        "   Enter to confirm · Esc to cancel"
    else echo '$ '; fi ;;
esac
exit 0
'''

STUB_PANES = r'''#!/usr/bin/env python3
import os, sys
if sys.argv[1:2] == ["--state"]:
    d = os.environ["STUB_DIR"]
    seen, later = os.path.join(d, "stated"), os.path.join(d, "row2")
    seq, count = os.path.join(d, "rows"), os.path.join(d, "reads")
    if os.path.exists(seq):                        # one row per read, the last one repeats
        rows = open(seq).read().splitlines()
        n = int(open(count).read()) if os.path.exists(count) else 0
        open(count, "w").write(str(n + 1))
        print(rows[min(n, len(rows) - 1)])
    elif os.path.exists(seen) and os.path.exists(later):
        print(open(later).read().strip("\n"))      # what a second read sees
    else:
        open(seen, "w").close()
        print(os.environ["STUB_ROW"])
elif sys.argv[1:2] == ["--set-name"]:
    with open(os.path.join(os.environ["STUB_DIR"], "calls"), "a") as fh:
        fh.write("set-name " + " ".join(sys.argv[2:]) + "\n")
elif sys.argv[1:2] == ["stamp"]:
    if os.path.exists(os.path.join(os.environ["STUB_DIR"], "stamp-fails")):
        sys.exit(1)
elif sys.argv[1:2] == ["get"]:
    if os.path.exists(os.path.join(os.environ["STUB_DIR"], "get-fails")):
        sys.exit(1)                                   # a crash: no output at all
    row = os.environ["STUB_ROW"].split("\t")
    d = os.environ["STUB_DIR"]
    after = os.path.join(d, "name-after")
    name = (open(after).read().strip() if os.path.exists(os.path.join(d, "launched"))
            and os.path.exists(after) else "Wanda")
    owner = "-"
    oseq, ocount = os.path.join(d, "owners"), os.path.join(d, "owner-reads")
    if os.path.exists(oseq):                       # one owner per read, the last one repeats
        orows = open(oseq).read().splitlines()
        n = int(open(ocount).read()) if os.path.exists(ocount) else 0
        open(ocount, "w").write(str(n + 1))
        owner = orows[min(n, len(orows) - 1)]
    known = {"name": name, "session": "w-sid", "owner": owner,
             "waiting_for": os.environ.get("STUB_WAITING", "-"),
             "status": row[1] if len(row) > 1 else "-"}
    print("\t".join(known.get(f, "-") for f in sys.argv[3:]))
'''


class RequireIdle(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for mod in ("boss-lifecycle.sh", "memfloor.py", "policy.py", "boss_store.py", "fleet.py", "registry.py"):
            shutil.copy(HERE / mod, self.tmp / mod)
        (self.tmp / "boss-panes.py").write_text(STUB_PANES)
        bindir = self.tmp / "bin"
        bindir.mkdir()
        (bindir / "tmux").write_text(STUB_TMUX)
        os.chmod(bindir / "tmux", 0o755)
        (self.tmp / "cmd").write_text("claude\n")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_retire(self, row, *extra, exits=True, dialog=False, require_idle=True, extra_env=None, cmd="retire"):
        if exits:
            (self.tmp / "exits").touch()
        if dialog:
            (self.tmp / "dialog").write_text("" if dialog is True else dialog)
        env = dict(os.environ, PATH="%s:%s" % (self.tmp / "bin", os.environ["PATH"]), TMUX="stub",
                   TMUX_PANE="%1", STUB_DIR=str(self.tmp), STUB_ROW=row, BOSS_EXIT_WAIT="2",
                   **(extra_env or {}))
        r = subprocess.run(["bash", str(self.tmp / "boss-lifecycle.sh"), cmd, "%5"]
                           + (["--require-idle"] if require_idle else []) + list(extra),
                           env=env, capture_output=True, text=True, timeout=60)
        calls = (self.tmp / "calls").read_text() if (self.tmp / "calls").exists() else ""
        keys = [l for l in calls.splitlines() if l.startswith("send-keys")]
        return r, keys

    def test_an_unreadable_owner_refuses_instead_of_reading_as_unowned(self):
        # An empty owner means "unowned", which the cross-boss guard lets through.
        (self.tmp / "get-fails").touch()
        r, keys = self.run_retire("w-sid\tidle\tpin1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("cannot read the owner of %5", r.stderr)
        self.assertEqual(keys, [])

    def test_idle_exits_with_no_escape(self):
        r, keys = self.run_retire("w-sid\tidle\tpin1", "--expect-session", "w-sid", "--expect-last", "pin1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter"])

    def test_refusals_send_no_keys(self):
        for row, extra, words in (
                ("w-sid\tbusy\tpin1", (), "not idle"),
                ("w-sid\twaiting\tpin1", (), "not idle"),
                ("-\t-\t-", (), "not idle"),
                ("other\tidle\tpin1", ("--expect-session", "w-sid"), "not w-sid"),
                ("w-sid\tidle\tpin2", ("--expect-last", "pin1"), "new input"),
                ("w-sid\tidle\t-", ("--expect-last", "-"), "no pin to compare")):
            (self.tmp / "calls").unlink(missing_ok=True)
            r, keys = self.run_retire(row, *extra)
            self.assertEqual(r.returncode, 1, row)
            self.assertIn(words, r.stderr, row)
            self.assertEqual(keys, [], row)

    def test_leftover_background_work_on_an_idle_worker_is_stopped(self):
        """Idle, same input as before /exit: the dialog is about an orphaned
        background task (a curl, a watcher), not a turn. Confirm 'Exit and stop tasks'."""
        r, keys = self.run_retire("w-sid\tidle\tpin1\tpin1", exits=False, dialog=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter", "send-keys -t %5 Enter"])
        self.assertIn("curl -s https://example.org/slow", r.stdout + r.stderr)

    def test_the_exit_records_do_not_count_as_a_turn(self):
        """/exit writes its own user records before the dialog: the plain pin
        moves, the past-exit pin (4th field) does not."""
        (self.tmp / "row2").write_text("w-sid\tidle\tpin-exit\tpin1\n")
        r, keys = self.run_retire("w-sid\tidle\tpin1\tpin1", exits=False, dialog=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(keys[-1], "send-keys -t %5 Enter")

    def test_the_exit_dialog_itself_reads_as_waiting_not_as_a_turn(self):
        """Measured on Claude Code 2.1.311: with the "Background work is running"
        dialog up the session's status is `waiting`, whatever the worker was doing
        before. Same session, same input past /exit: still no turn."""
        (self.tmp / "row2").write_text("w-sid\twaiting\tpin-exit\tpin1\n")
        r, keys = self.run_retire("w-sid\tidle\tpin1\tpin1", exits=False, dialog=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter", "send-keys -t %5 Enter"])

    def test_a_turn_that_asks_something_in_the_gap_is_still_a_turn(self):
        (self.tmp / "row2").write_text("w-sid\twaiting\tpin2\tpin2\n")
        r, keys = self.run_retire("w-sid\tidle\tpin1\tpin1", exits=False, dialog=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("a turn started", r.stderr)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter", "send-keys -t %5 Escape"])

    def run_waiting(self, rows, *extra, extra_env=None, wait="2", **kw):
        (self.tmp / "rows").write_text("\n".join(rows) + "\n")
        return self.run_retire(rows[-1], "--wait-idle", wait, *extra,
                               extra_env={"BOSS_RETRY_EVERY": "1", **(extra_env or {})}, **kw)

    # The wait is a wall-clock budget: a test that must see several busy reads
    # before an idle one fails when a slow runner spends the budget on the reads
    # themselves. These tests get room and still end after the two one-second
    # retries they need.
    ROOM = "30"

    def test_a_busy_worker_is_retried_until_its_turn_ends_and_nothing_is_typed_before(self):
        r, keys = self.run_waiting(["w-sid\tbusy\tp1\tp1"] * 2 + ["w-sid\tidle\tp2\tp2"], wait=self.ROOM)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter"])
        self.assertIn("retrying every", r.stderr)

    def test_a_worker_that_stays_busy_is_refused_when_the_wait_runs_out(self):
        r, keys = self.run_waiting(["w-sid\tbusy\tp1\tp1"])
        self.assertEqual(r.returncode, 1)
        self.assertIn("still busy after 2 s", r.stderr)
        self.assertEqual(keys, [])

    def test_the_wait_does_not_forgive_a_changed_session_or_input(self):
        r, keys = self.run_waiting(["other\tbusy\tp1\tp1", "other\tidle\tp1\tp1"], "--expect-session", "w-sid")
        self.assertEqual(r.returncode, 1)
        self.assertIn("not w-sid", r.stderr)
        self.assertEqual(keys, [])

    def test_shell_is_not_idle_because_it_is_read_mid_turn_too(self):
        """Measured on Claude Code 2.1.311: `shell` (a background shell running)
        is read while a turn is still in flight, so it must not pass as idle."""
        r, keys = self.run_retire("w-sid\tshell\tpin1\tpin1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("a turn is in flight", r.stderr)
        self.assertEqual(keys, [])

    def test_shell_and_waiting_are_retried_and_the_wait_can_end_in_a_refusal(self):
        r, keys = self.run_waiting(["w-sid\tshell\tp1\tp1", "w-sid\twaiting\tp1\tp1"])
        self.assertEqual(r.returncode, 1)
        self.assertIn("still waiting after 2 s", r.stderr)
        self.assertEqual(keys, [])
        (self.tmp / "reads").unlink()
        r, keys = self.run_waiting(["w-sid\tshell\tp1\tp1"] * 2 + ["w-sid\tidle\tp1\tp1"], wait=self.ROOM)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter"])

    def test_a_dialog_read_as_shell_after_exit_is_still_no_turn(self):
        (self.tmp / "row2").write_text("w-sid\tshell\tpin-exit\tpin1\n")
        r, keys = self.run_retire("w-sid\tidle\tpin1\tpin1", exits=False, dialog=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter", "send-keys -t %5 Enter"])

    def test_restart_waits_too_and_types_nothing_at_a_worker_that_stays_busy(self):
        (self.tmp / "rows").write_text("w-sid\tbusy\tp1\tp1\n")
        r, keys = self.run_retire("w-sid\tbusy\tp1\tp1", "--wait-idle", "1", cmd="restart",
                                  extra_env={"BOSS_RETRY_EVERY": "0.1"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("still busy after 1 s", r.stderr)
        self.assertEqual(keys, [])

    def test_a_wait_written_with_a_leading_zero_is_read_as_decimal(self):
        # "08" is not octal: the loop used to be skipped and the restart died
        # "still busy" without waiting.
        r, keys = self.run_waiting(["w-sid\tbusy\tp1\tp1", "w-sid\tidle\tp2\tp2"], wait="08")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("value too great", r.stderr)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter"])
        (self.tmp / "calls").unlink()
        (self.tmp / "cmd").write_text("claude\n")
        (self.tmp / "reads").unlink()
        r, keys = self.run_waiting(["w-sid\tbusy\tp1\tp1"], wait="09")
        self.assertEqual(r.returncode, 1)
        self.assertIn("still busy after 9 s", r.stderr)
        self.assertNotIn("value too great", r.stderr)

    def test_a_retry_interval_that_is_not_a_number_stops_with_an_error_line(self):
        for bad in ("abc", "1x", "-2", "1.2.3"):
            (self.tmp / "calls").unlink(missing_ok=True)
            r, keys = self.run_retire("w-sid\tbusy\tp1\tp1", "--wait-idle", "5", extra_env={"BOSS_RETRY_EVERY": bad})
            self.assertEqual(r.returncode, 1, bad)
            self.assertIn("ERROR: BOSS_RETRY_EVERY", r.stderr, bad)
            self.assertEqual(keys, [], bad)

    def test_a_retry_interval_below_one_second_is_raised_to_one(self):
        # 0 used to busy-loop a python status read for the whole wait.
        for tiny in ("0", "0.01"):
            (self.tmp / "reads").unlink(missing_ok=True)
            (self.tmp / "calls").unlink(missing_ok=True)
            r, keys = self.run_waiting(["w-sid\tbusy\tp1\tp1"], extra_env={"BOSS_RETRY_EVERY": tiny})
            self.assertEqual(r.returncode, 1, tiny)
            self.assertIn("retrying every 1 s", r.stderr, tiny)
            self.assertLessEqual(int((self.tmp / "reads").read_text()), 4, tiny)    # 1 + 2 s / 1 s

    def test_a_wait_that_is_not_a_whole_number_is_refused_before_anything_is_typed(self):
        for bad in ("abc", "1.5", "-1", "5s"):
            (self.tmp / "calls").unlink(missing_ok=True)
            r, keys = self.run_retire("w-sid\tidle\tp1\tp1", "--wait-idle", bad)
            self.assertEqual(r.returncode, 1, bad)
            self.assertIn("--wait-idle takes a number of seconds", r.stderr, bad)
            self.assertEqual(keys, [], bad)

    def test_wait_idle_takes_force_as_its_value_and_so_is_refused(self):
        # `--wait-idle --force` must not read as a wait of --force with the
        # force switch on: the number check refuses it and nothing is typed.
        r, keys = self.run_retire("w-sid\tbusy\tp1\tp1", "--wait-idle", "--force")
        self.assertEqual(r.returncode, 1)
        self.assertIn("--wait-idle takes a number of seconds", r.stderr)
        self.assertEqual(keys, [])
        r, keys = self.run_retire("w-sid\tbusy\tp1\tp1", "--force", "--wait-idle", "1",
                                  extra_env={"BOSS_RETRY_EVERY": "1"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("still busy after 1 s", r.stderr)          # --force does not relax --require-idle
        self.assertEqual(keys, [])

    def test_a_pane_claimed_by_another_boss_during_the_wait_gets_no_exit(self):
        """resolve_pane reads the owner before the wait; the wait reads it again
        before every status read. Another boss may claim the pane while this one
        waits; /exit would then stop a session that is no longer ours."""
        (self.tmp / "owners").write_text("%1\n%1\n%9\n")
        r, keys = self.run_waiting(["w-sid\tbusy\tp1\tp1", "w-sid\tidle\tp2\tp2"], wait=self.ROOM,
                                   extra_env={"BOSS_RETRY_EVERY": "1"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("changed owner", r.stderr)
        self.assertEqual(keys, [])

    def test_a_claim_between_resolve_pane_and_the_first_owner_read_is_still_refused(self):
        (self.tmp / "owners").write_text("%1\n%9\n")
        r, keys = self.run_retire("w-sid\tidle\tpin1\tpin1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("belongs to another boss", r.stderr)
        self.assertEqual(keys, [])

    def test_a_pane_that_keeps_its_owner_through_the_wait_is_retired(self):
        (self.tmp / "owners").write_text("%1\n")
        r, keys = self.run_waiting(["w-sid\tbusy\tp1\tp1", "w-sid\tidle\tp2\tp2"], wait=self.ROOM)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter"])

    def test_with_no_transcript_pin_after_the_dialog_opens_the_turn_cannot_be_ruled_out(self):
        """--state prints `-` for both pins when the transcript is missing, so
        `$past2 == $past` held and a turn started in the gap went unseen. Doubt
        refuses: the dialog is closed with one Escape and nothing is confirmed."""
        r, keys = self.run_retire("w-sid\tidle\t-\t-", exits=False, dialog=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("no transcript pin", r.stderr)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter", "send-keys -t %5 Escape"])

    def test_the_last_sleep_of_a_wait_is_the_time_left_not_the_whole_interval(self):
        import time
        t0 = time.monotonic()
        r, keys = self.run_retire("w-sid\tbusy\tp1\tp1", "--wait-idle", "1",
                                  extra_env={"BOSS_RETRY_EVERY": "20"})
        self.assertEqual(r.returncode, 1)
        self.assertLess(time.monotonic() - t0, 10)
        self.assertEqual(keys, [])

    def test_a_pin_cannot_hold_across_a_wait_and_the_refusal_says_so(self):
        r, keys = self.run_waiting(["w-sid\tbusy\tp1\tp1", "w-sid\tidle\tp2\tp2"], "--expect-last", "p1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("during the wait", r.stderr)
        self.assertEqual(keys, [])

    FOOTER = ["  Cooked for 10s · done 11:22 PM · 2 shells still running", "  ⏵⏵ auto mode on · 2 shells · 1 monitor · ← 4 agents"]

    def test_shell_with_the_turn_over_is_refused_by_default_and_says_what_it_knows(self):
        """A finished turn is not a finished task: a worker waiting on CI with a
        Monitor armed reads like this. The footer's counts are read without a
        keystroke; the job list only exists once /exit opens the dialog."""
        r, keys = self.run_retire("w-sid\tshell\tp1\tp1\t1", exits=False, dialog="\n".join(self.FOOTER))
        self.assertEqual(r.returncode, 1)
        self.assertIn("turn over, background work still running (1 monitor, 2 shells)", r.stderr)
        self.assertIn("--stop-shells", r.stderr)
        self.assertNotIn("curl -s", r.stderr)
        self.assertEqual(keys, [])

    def test_shell_with_the_turn_over_goes_through_with_stop_shells_and_the_stop_is_said_first(self):
        r, keys = self.run_retire("w-sid\tshell\tp1\tp1\t1", "--stop-shells", exits=False, dialog=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter", "send-keys -t %5 Enter"])
        self.assertIn("turn is over", r.stderr)
        self.assertIn("will be stopped", r.stderr)
        self.assertIn("curl -s https://example.org/slow", r.stderr)

    def test_force_does_not_imply_stop_shells(self):
        r, keys = self.run_retire("w-sid\tshell\tp1\tp1\t1", "--force", exits=False, dialog=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("turn over, background work still running", r.stderr)
        self.assertEqual(keys, [])

    def test_shell_with_a_turn_in_flight_or_unknown_stays_refused_even_with_stop_shells(self):
        for row in ("w-sid\tshell\tp1\tp1\t0", "w-sid\tshell\tp1\tp1\t-", "w-sid\tshell\tp1\tp1"):
            for flag in ((), ("--stop-shells",)):
                (self.tmp / "calls").unlink(missing_ok=True)
                r, keys = self.run_retire(row, *flag, exits=False, dialog=True)
                self.assertEqual(r.returncode, 1, (row, flag))
                self.assertIn("a turn is in flight", r.stderr, (row, flag))
                self.assertEqual(keys, [], (row, flag))

    def test_the_wait_keeps_waiting_on_a_shell_with_the_turn_over_unless_stop_shells(self):
        rows = ["w-sid\tshell\tp1\tp1\t0", "w-sid\tshell\tp1\tp1\t1"]
        r, keys = self.run_waiting(rows, exits=False, dialog=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("turn over, background work still running", r.stderr)
        self.assertIn("after 2 s", r.stderr)
        self.assertEqual(keys, [])
        (self.tmp / "reads").unlink()
        r, keys = self.run_waiting(rows, "--stop-shells", exits=False, dialog=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter", "send-keys -t %5 Enter"])

    def test_stop_shells_needs_require_idle(self):
        r, keys = self.run_retire("x", "--stop-shells", require_idle=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("only apply with --require-idle", r.stderr)

    def test_wait_idle_needs_require_idle(self):
        r, keys = self.run_retire("x", "--wait-idle", "5", require_idle=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("only apply with --require-idle", r.stderr)

    def test_a_confirmed_exit_that_is_slow_gets_no_escape(self):
        (self.tmp / "slow").touch()
        r, keys = self.run_retire("w-sid\tidle\tpin1\tpin1", exits=False, dialog=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("still shutting down", r.stderr)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter", "send-keys -t %5 Enter"])

    def test_an_unfamiliar_dialog_is_not_confirmed(self):
        r, keys = self.run_retire("w-sid\tidle\tpin1", exits=False,
                                  dialog="   Background work is running\n   ❯ 1. Stay\n")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter", "send-keys -t %5 Escape"])

    def test_the_default_retire_also_stops_leftover_background_work(self):
        r, keys = self.run_retire("w-sid\tidle\tpin1", exits=False, dialog=True, require_idle=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(keys[-1], "send-keys -t %5 Enter")
        self.assertEqual(keys.count("send-keys -t %5 /exit Enter"), 1)

    def test_a_turn_in_the_gap_gets_one_escape_for_the_dialog(self):
        (self.tmp / "row2").write_text("w-sid\tbusy\tpin2\tpin2\n")
        r, keys = self.run_retire("w-sid\tidle\tpin1\tpin1", exits=False, dialog=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("a turn started", r.stderr)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter", "send-keys -t %5 Escape"])

    def test_no_dialog_no_escape(self):
        r, keys = self.run_retire("w-sid\tidle\tpin1", exits=False)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(keys, ["send-keys -t %5 /exit Enter"])

    def test_expect_flags_need_require_idle(self):
        env = dict(os.environ, PATH="%s:%s" % (self.tmp / "bin", os.environ["PATH"]), TMUX="stub",
                   TMUX_PANE="%1", STUB_DIR=str(self.tmp), STUB_ROW="x")
        r = subprocess.run(["bash", str(self.tmp / "boss-lifecycle.sh"), "retire", "%5", "--expect-last", "p"],
                           env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 1)
        self.assertIn("only apply with --require-idle", r.stderr)


# ------------------------------------------- list and fields, through fleet.py

# Answers list-panes from $STUB_DIR/panes (in fleet.FORMAT's field order),
# display-message with the target itself, and logs everything else.
STUB_TMUX_FLEET = r'''#!/usr/bin/env bash
printf '%s\n' "$*" >> "$STUB_DIR/calls"
case "$1" in
  list-panes) [[ -f "$STUB_DIR/tmux-fails" ]] && exit 1; cat "$STUB_DIR/panes" ;;
  set-option) [[ -f "$STUB_DIR/tmux-fails" ]] && exit 1 ;;
  display-message) echo "$4" ;;
esac
exit 0
'''


STUB_AGENT_NAME = r'''#!/usr/bin/env bash
echo "agent-name $*" >> "$STUB_DIR/calls"
echo "${@: -1}"
'''


class RestartKeepsName(unittest.TestCase):
    """A restarted worker starts under its name (cc-agent-names#5).

    Setting the name after the new session started was too late: the hook had
    already told the session another name, and it signed its messages so. The
    name is now set for a session id chosen first, and claude starts under it.
    """

    setUp, tearDown = RequireIdle.setUp, RequireIdle.tearDown

    def run_restart(self, with_agent_name=True):
        (self.tmp / "exits").touch()
        if with_agent_name:
            (self.tmp / "bin" / "agent-name").write_text(STUB_AGENT_NAME)
            os.chmod(self.tmp / "bin" / "agent-name", 0o755)
            path = "%s:%s" % (self.tmp / "bin", os.environ["PATH"])
        else:
            path = "%s:/usr/bin:/bin" % (self.tmp / "bin")
        env = dict(os.environ, PATH=path, TMUX="stub", TMUX_PANE="%1", STUB_DIR=str(self.tmp),
                   STUB_ROW="w-sid\tidle\tpin1", BOSS_EXIT_WAIT="2")
        r = subprocess.run(["bash", str(self.tmp / "boss-lifecycle.sh"), "restart", "%5"],
                           env=env, capture_output=True, text=True, timeout=60)
        return r, (self.tmp / "calls").read_text().splitlines()

    def test_the_name_is_set_for_the_new_session_before_it_starts(self):
        r, calls = self.run_restart()
        self.assertEqual(r.returncode, 0, r.stderr)
        sets = [i for i, c in enumerate(calls) if c.startswith("agent-name set ")]
        self.assertEqual(len(sets), 1, calls)
        sid, name = calls[sets[0]].split()[2:]
        self.assertEqual(name, "Wanda")
        launch = [i for i, c in enumerate(calls) if c.startswith("send-keys") and " --model " in c]
        self.assertEqual(len(launch), 1, calls)
        self.assertIn("--session-id '%s'" % sid, calls[launch[0]])
        self.assertLess(sets[0], launch[0])
        self.assertFalse([c for c in calls if c.startswith("set-name")], calls)

    def test_a_worker_starts_without_ask_user_question(self):
        # Only the boss asks the owner; a worker's question rings the chime for
        # a pane nobody watches and stalls the ticket (Thierry, 2026-10-30).
        r, calls = self.run_restart()
        self.assertEqual(r.returncode, 0, r.stderr)
        launch = [c for c in calls if c.startswith("send-keys") and " --model " in c]
        self.assertEqual(len(launch), 1, calls)
        self.assertIn("--disallowedTools AskUserQuestion", launch[0])

    def launches(self):
        return [c for c in (self.tmp / "calls").read_text().splitlines()
                if c.startswith("send-keys") and " --model " in c]

    def test_a_concierge_keeps_ask_user_question_and_runs_on_sonnet(self):
        # It holds the owner's questions; everyone else sends theirs to it.
        (self.tmp / "cmd").write_text("bash\n")
        env = dict(os.environ, PATH="%s:%s" % (self.tmp / "bin", os.environ["PATH"]), TMUX="stub",
                   TMUX_PANE="%1", STUB_DIR=str(self.tmp), STUB_ROW="w-sid\tidle\tpin1",
                   BOSS_MEMINFO=self.meminfo(1))
        r = subprocess.run(["bash", str(self.tmp / "boss-lifecycle.sh"), "spawn", str(self.tmp), "--concierge"],
                           env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        launch = self.launches()
        self.assertEqual(len(launch), 1)
        self.assertNotIn("--disallowedTools", launch[0])
        self.assertIn("--model 'sonnet'", launch[0])
        self.assertIn("set-option -p -t %5 @worker_role concierge",
                      (self.tmp / "calls").read_text())

    def meminfo(self, gb):
        f = self.tmp / "meminfo"
        f.write_text("MemAvailable:   %d kB\n" % int(gb * 1024 * 1024))
        return str(f)

    def test_a_spawn_under_the_memory_floor_is_refused_before_a_pane_is_made(self):
        (self.tmp / "cmd").write_text("bash\n")
        env = dict(os.environ, PATH="%s:%s" % (self.tmp / "bin", os.environ["PATH"]), TMUX="stub",
                   TMUX_PANE="%1", STUB_DIR=str(self.tmp), STUB_ROW="w-sid\tidle\tpin1",
                   BOSS_MEMINFO=self.meminfo(8), CLAUDE_CONFIG_DIR=str(self.tmp))
        r = subprocess.run(["bash", str(self.tmp / "boss-lifecycle.sh"), "spawn", str(self.tmp)],
                           env=env, capture_output=True, text=True, timeout=60)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("8.0 GB free", r.stderr)
        self.assertIn("8 GB floor", r.stderr)
        calls = (self.tmp / "calls").read_text() if (self.tmp / "calls").exists() else ""
        self.assertNotIn("split-window", calls)

    def test_two_concurrent_spawns_serialise_on_the_memory_floor(self):
        # Room for one worker above the floor. Without a lock both bosses read the
        # same MemAvailable and both pass; held from check to launch, the second
        # reads what the first's worker took and is refused (Codex, #163 round 5). The stub takes
        # the memory at launch; that the lock outlasts the worker's growth is Settling in test_memfloor.
        (self.tmp / "cmd").write_text("bash\n")
        meminfo = Path(self.meminfo(8.5))
        tmux = self.tmp / "bin" / "tmux"
        launch = 'if [[ "$*" == *" --model "* ]]; then'
        tmux.write_text(tmux.read_text().replace(
            launch, launch + ' echo "MemAvailable: 8388608 kB" > "%s";' % meminfo))
        env = dict(os.environ, PATH="%s:%s" % (self.tmp / "bin", os.environ["PATH"]), TMUX="stub",
                   TMUX_PANE="%1", STUB_DIR=str(self.tmp), STUB_ROW="w-sid\tidle\tpin1",
                   BOSS_MEMINFO=str(meminfo), CLAUDE_CONFIG_DIR=str(self.tmp),
                   BOSS_SPAWN_LOCK=str(self.tmp / "spawn.lock"))
        cmd = ["bash", str(self.tmp / "boss-lifecycle.sh"), "spawn", str(self.tmp)]
        procs = [subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                 for _ in range(2)]
        done = [p.communicate(timeout=60) + (p.returncode,) for p in procs]
        self.assertEqual(len(self.launches()), 1, done)
        self.assertEqual(sorted(d[2] == 0 for d in done), [False, True], done)

    def spawn_env(self, **extra):
        (self.tmp / "cmd").write_text("bash\n")
        env = dict(os.environ, PATH="%s:%s" % (self.tmp / "bin", os.environ["PATH"]), TMUX="stub",
                   TMUX_PANE="%1", STUB_DIR=str(self.tmp), STUB_ROW="w-sid\tidle\tpin1",
                   BOSS_MEMINFO=self.meminfo(40), CLAUDE_CONFIG_DIR=str(self.tmp))
        env.update(extra)
        return env

    def run_spawn(self, env, timeout=60):
        return subprocess.run(["bash", str(self.tmp / "boss-lifecycle.sh"), "spawn", str(self.tmp)],
                              env=env, capture_output=True, text=True, timeout=timeout)

    def test_spawn_passes_its_boss_pane_to_settle(self):
        # settle reads the boss's own worker costs; without --boss it measures the wrong fleet.
        (self.tmp / "memfloor.py").write_text(
            "import sys\nopen(%r, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n" % str(self.tmp / "memfloor-args"))
        r = self.run_spawn(self.spawn_env(BOSS_SPAWN_LOCK=str(self.tmp / "spawn.lock")))
        self.assertEqual(r.returncode, 0, r.stderr)
        calls = (self.tmp / "memfloor-args").read_text().splitlines()
        settle = [c for c in calls if c.startswith("settle ")]
        self.assertEqual(len(settle), 1, calls)
        self.assertIn("--boss %1 ", settle[0] + " ")

    def test_a_spawn_queued_behind_another_boss_gives_up_with_a_message(self):
        import fcntl
        lock = self.tmp / "spawn.lock"
        with open(lock, "w") as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            r = self.run_spawn(self.spawn_env(BOSS_SPAWN_LOCK=str(lock), BOSS_SPAWN_LOCK_WAIT="1"), timeout=20)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("another boss is spawning", r.stderr)
        self.assertIn("waited 1 s", r.stderr)
        calls = (self.tmp / "calls").read_text() if (self.tmp / "calls").exists() else ""
        self.assertNotIn("split-window", calls)

    def test_without_a_runtime_dir_the_lock_sits_in_a_private_per_user_directory(self):
        tmpdir = self.tmp / "tmpdir"
        tmpdir.mkdir()
        env = self.spawn_env(TMPDIR=str(tmpdir))
        env.pop("XDG_RUNTIME_DIR", None)
        env.pop("BOSS_SPAWN_LOCK", None)
        r = self.run_spawn(env)
        self.assertEqual(r.returncode, 0, r.stderr)
        made = list(tmpdir.iterdir())
        self.assertEqual([m.name for m in made], ["claude-boss-%d" % os.getuid()], made)
        self.assertEqual(made[0].stat().st_mode & 0o777, 0o700)
        self.assertEqual(made[0].stat().st_uid, os.getuid())
        self.assertEqual([f.name for f in made[0].iterdir()], [f"claude-boss-spawn-{os.getuid()}.lock"])

    def test_a_lock_directory_open_to_others_is_refused(self):
        tmpdir = self.tmp / "tmpdir"
        (tmpdir / ("claude-boss-%d" % os.getuid())).mkdir(parents=True, mode=0o755)
        os.chmod(tmpdir / ("claude-boss-%d" % os.getuid()), 0o755)
        env = self.spawn_env(TMPDIR=str(tmpdir))
        env.pop("XDG_RUNTIME_DIR", None)
        env.pop("BOSS_SPAWN_LOCK", None)
        r = self.run_spawn(env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not private", r.stderr)

    def spawn_with(self, *extra):
        (self.tmp / "cmd").write_text("bash\n")
        env = dict(os.environ, PATH="%s:%s" % (self.tmp / "bin", os.environ["PATH"]), TMUX="stub",
                   TMUX_PANE="%1", STUB_DIR=str(self.tmp), STUB_ROW="w-sid\tidle\tpin1",
                   BOSS_MEMINFO=self.meminfo(64), CLAUDE_CONFIG_DIR=str(self.tmp))
        return subprocess.run(["bash", str(self.tmp / "boss-lifecycle.sh"), "spawn", str(self.tmp)] + list(extra),
                              env=env, capture_output=True, text=True, timeout=60)

    def test_a_worker_spawned_with_autocompact_starts_with_it_and_keeps_it(self):
        # A large ticket gets a later compaction than the owner's global window.
        r = self.spawn_with("--autocompact", "200k")
        self.assertEqual(r.returncode, 0, r.stderr)
        launch = self.launches()
        self.assertEqual(len(launch), 1)
        self.assertIn("--autocompact '200k'", launch[0])
        self.assertIn("set-option -p -t %5 @worker_autocompact 200k",
                      (self.tmp / "calls").read_text())

    def test_a_worker_spawned_without_autocompact_follows_the_global_window(self):
        r = self.spawn_with()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("--autocompact", self.launches()[0])

    def test_an_autocompact_claude_would_refuse_is_refused_before_a_pane_is_made(self):
        # claude takes 100k..1M or auto; anything else made it exit in the new pane,
        # and spawn waited 30 s and left the pane behind.
        for bad in ("lots", "0", "50k", "99", "5m", "2000k", "1000001"):
            r = self.spawn_with("--autocompact", bad)
            self.assertNotEqual(r.returncode, 0, bad)
            self.assertIn("--autocompact", r.stderr)
            calls = (self.tmp / "calls").read_text() if (self.tmp / "calls").exists() else ""
            self.assertNotIn("split-window", calls, bad)

    def test_autocompact_takes_what_claude_takes(self):
        for good, sent in (("--autocompact=200k", "200k"), ("100k", "100k"), ("1M", "1m"),
                           ("200", "200"), ("150000", "150000"), ("auto", "auto"),
                           ("AUTO", "auto"), ("0100K", "100k")):
            (self.tmp / "calls").unlink(missing_ok=True)
            args = [good] if good.startswith("--") else ["--autocompact", good]
            r = self.spawn_with(*args)
            self.assertEqual(r.returncode, 0, (good, r.stderr))
            self.assertIn("--autocompact '%s'" % sent, self.launches()[0])

    def test_autocompact_only_applies_to_spawn(self):
        # restart and move would launch with it but keep the old stamp.
        for args in (["restart", "%5"], ["move", "%5", str(self.tmp)], ["retire", "%5"]):
            r = self.run_lifecycle(*args, "--autocompact", "200k")
            self.assertNotEqual(r.returncode, 0, args)
            self.assertIn("--autocompact only applies to spawn", r.stderr)

    def test_a_retired_pane_loses_its_autocompact(self):
        r = self.run_lifecycle("retire", "%5", row="w-sid\tidle\tpin1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("set-option -pu -t %5 @worker_autocompact", (self.tmp / "calls").read_text())

    def test_a_restarted_worker_keeps_its_autocompact(self):
        (self.tmp / "autocompact").write_text("200k\n")
        r, calls = self.run_restart()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("--autocompact '200k'", self.launches()[0])
        # restart retires first, and retire clears the stamp: it must be put back.
        unset = calls.index("set-option -pu -t %5 @worker_autocompact")
        self.assertIn("set-option -p -t %5 @worker_autocompact 200k", calls[unset:])

    def test_a_restarted_concierge_is_still_a_concierge(self):
        (self.tmp / "role").write_text("concierge\n")
        r, _ = self.run_restart()
        self.assertEqual(r.returncode, 0, r.stderr)
        launch = self.launches()
        self.assertNotIn("--disallowedTools", launch[0])
        self.assertIn("--model 'sonnet'", launch[0])

    def run_lifecycle(self, *args, row="w-sid\twaiting\tpin1"):
        (self.tmp / "exits").touch()
        env = dict(os.environ, PATH="%s:%s" % (self.tmp / "bin", os.environ["PATH"]), TMUX="stub",
                   TMUX_PANE="%1", STUB_DIR=str(self.tmp), STUB_ROW=row, BOSS_EXIT_WAIT="2")
        return subprocess.run(["bash", str(self.tmp / "boss-lifecycle.sh")] + list(args),
                              env=env, capture_output=True, text=True, timeout=60)

    def test_a_concierge_holding_a_question_cannot_be_stopped(self):
        # Escape, Escape, /exit would erase the question and those queued behind it.
        (self.tmp / "role").write_text("concierge\n")
        for args in (["retire", "%5"], ["restart", "%5"], ["move", "%5", str(self.tmp)]):
            r = self.run_lifecycle(*args)
            self.assertNotEqual(r.returncode, 0, args)
            self.assertIn("question", r.stderr)
        self.assertFalse(self.launches() if (self.tmp / "calls").exists() else [])

    def test_a_concierge_stuck_on_a_prompt_can_be_stopped(self):
        # No question is on screen, so "wait for the answer" would wait for ever.
        (self.tmp / "role").write_text("concierge\n")
        os.environ["STUB_WAITING"] = "permission prompt"
        self.addCleanup(os.environ.pop, "STUB_WAITING", None)
        self.assertEqual(self.run_lifecycle("retire", "%5").returncode, 0)

    def test_a_worker_waiting_on_a_prompt_can_still_be_retired(self):
        self.assertEqual(self.run_lifecycle("retire", "%5").returncode, 0)

    def test_a_concierge_gets_its_brief_from_a_file_so_a_restart_keeps_it(self):
        (self.tmp / "role").write_text("concierge\n")
        r, _ = self.run_restart()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("--append-system-prompt-file", self.launches()[0])
        self.assertIn("concierge-brief.md", self.launches()[0])

    def test_a_retired_pane_is_no_concierge_any_more(self):
        (self.tmp / "role").write_text("concierge\n")
        r = self.run_lifecycle("retire", "%5", row="w-sid\tidle\tpin1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("set-option -pu -t %5 @worker_role", (self.tmp / "calls").read_text())
        self.assertIn("set-option -pu -t %5 @custom_title", (self.tmp / "calls").read_text())

    def test_the_concierge_flag_means_spawn_and_claim_only(self):
        for cmd in ("restart", "retire", "move"):
            r = self.run_lifecycle(cmd, "%5", "--concierge", row="w-sid\tidle\tpin1")
            self.assertNotEqual(r.returncode, 0, cmd)
            self.assertIn("only applies to spawn and claim", r.stderr, cmd)
        self.assertFalse(self.launches() if (self.tmp / "calls").exists() else [])

    def claim_concierge(self, argv):
        """claim --concierge on a pane whose process tree is `argv` (a reboot-shaped case:
        no @worker_role on the pane, the session started with or without the brief)."""
        # pane_pid is the pane's shell and the session is its child, the normal shape
        kid = subprocess.Popen(["bash", "-c", 'python3 -c "import time; time.sleep(30)" "$@"; true', "sh"] + argv,
                               start_new_session=True)
        try:
            (self.tmp / "panepid").write_text("%d\n" % kid.pid)
            env = dict(os.environ, PATH="%s:%s" % (self.tmp / "bin", os.environ["PATH"]), TMUX="stub",
                       TMUX_PANE="%1", STUB_DIR=str(self.tmp), STUB_ROW="w-sid\tidle\tpin1")
            r = subprocess.run(["bash", str(self.tmp / "boss-lifecycle.sh"), "claim", "%5", "--concierge"],
                               env=env, capture_output=True, text=True, timeout=60)
        finally:
            os.killpg(kid.pid, 9)       # the shell and its child, not the shell alone
            kid.wait()
        return r, (self.tmp / "calls").read_text()

    def test_claim_concierge_marks_a_pane_whose_session_runs_the_brief(self):
        r, calls = self.claim_concierge(["--append-system-prompt-file", "/x/references/concierge-brief.md"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("set-option -p -t %5 @worker_role concierge", calls)

    def test_claim_concierge_refuses_a_pane_that_only_mentions_the_brief(self):
        # An editor or a grep on the file is not the flag a concierge starts with.
        r, calls = self.claim_concierge(["/x/references/concierge-brief.md"])
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("@worker_role", calls)

    def test_claim_concierge_stamps_nothing_when_the_claim_fails(self):
        (self.tmp / "stamp-fails").touch()
        r, calls = self.claim_concierge(["--append-system-prompt-file", "/x/references/concierge-brief.md"])
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("@worker_role", calls)

    def test_claim_concierge_refuses_a_worker(self):
        # A flag alone must not give a worker AskUserQuestion.
        r, calls = self.claim_concierge(["--disallowedTools", "AskUserQuestion"])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("does not run with the concierge brief", r.stderr)
        self.assertNotIn("@worker_role", calls)
        self.assertNotIn("@boss_pane", calls)

    def test_a_name_held_elsewhere_is_reported_not_claimed(self):
        # Another live session holds Wanda, so the hook names the new one Greta.
        (self.tmp / "name-after").write_text("Greta\n")
        r, calls = self.run_restart()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("as Greta", r.stdout)
        self.assertIn("not Wanda", r.stderr)
        self.assertIn("set-option -p -t %5 @worker_name Greta", calls)

    def test_a_concierge_title_carries_its_role_but_its_address_stays_bare(self):
        # Ticket 40: the owner reads the title; the watchdog and fleet.py match @worker_name.
        (self.tmp / "role").write_text("concierge\n")
        r, calls = self.run_restart()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("set-option -p -t %5 @worker_name Wanda", calls)
        titles = [c for c in calls if " @custom_title " in c]
        self.assertEqual(len(titles), 1, calls)
        self.assertIn("@custom_title Wanda [concierge] — ", titles[0])
        self.assertNotIn("[concierge]", " ".join(c for c in calls if " @worker_name " in c))

    def test_a_plain_worker_title_is_its_bare_name(self):
        r, calls = self.run_restart()
        self.assertEqual(r.returncode, 0, r.stderr)
        titles = [c for c in calls if " @custom_title " in c]
        self.assertTrue(titles and "[" not in titles[0], calls)

    def test_a_mirror_that_fails_fails_the_restart(self):
        # The watchdog only sees panes carrying @worker_name (Codex on #35).
        (self.tmp / "set-fails").touch()
        r, calls = self.run_restart()
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertNotIn("restarted", r.stdout)

    def test_without_agent_names_the_name_is_set_after_the_start_as_before(self):
        r, calls = self.run_restart(with_agent_name=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        launch = [c for c in calls if c.startswith("send-keys") and " --model " in c]
        self.assertEqual(len(launch), 1, calls)
        self.assertNotIn("--session-id", launch[0])
        self.assertIn("set-name %5 Wanda", calls)


class ListAndFields(unittest.TestCase):
    """boss-lifecycle.sh and boss-panes.py with real fleet.py, a stub tmux and
    live peer files: the sessions are `sleep` children with a matching procStart."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "sessions").mkdir()
        bindir = self.tmp / "bin"
        bindir.mkdir()
        (bindir / "tmux").write_text(STUB_TMUX_FLEET)
        os.chmod(bindir / "tmux", 0o755)
        self.kids = []
        self.env = dict(os.environ, PATH="%s:%s" % (bindir, os.environ["PATH"]), TMUX="stub",
                        TMUX_PANE="%1", STUB_DIR=str(self.tmp), CLAUDE_CONFIG_DIR=str(self.tmp))
        (self.tmp / "panes").write_text(
            "%1\tboss:0.0\t%1\tclaude\t/w/boss\t-\t-\n"
            "%5\tboss:0.1\t%1\tclaude\t/w/api\tWanda\t-\n"
            "%6\tmail:1.0\t-\tbash\t/w/mail\tGone\t-\n")

    def tearDown(self):
        for k in self.kids:
            k.kill()
            k.wait()
        shutil.rmtree(self.tmp)

    def session(self, sid, pane, name, started, status="idle", waiting_for=None):
        kid = subprocess.Popen(["sleep", "60"])
        self.kids.append(kid)
        stat = Path("/proc/%d/stat" % kid.pid).read_text()
        (self.tmp / "sessions" / ("%d.json" % kid.pid)).write_text(json.dumps(
            {"pid": kid.pid, "sessionId": sid, "name": name, "status": status,
             "startedAt": started, "tmux": "boss:@1.%s" % pane, "entrypoint": "sdk-cli",
             "cwd": str(self.tmp), "procStart": stat[stat.rindex(")") + 2:].split()[19],
             **({"waitingFor": waiting_for} if waiting_for else {})}))

    def call(self, *args, script="boss-lifecycle.sh"):
        cmd = ["bash", str(HERE / script)] if script.endswith(".sh") else [sys.executable, str(HERE / script)]
        return subprocess.run(cmd + list(args), env=self.env, capture_output=True, text=True, timeout=60)

    def test_fields_are_asked_for_by_name(self):
        self.session("s-wanda", "%5", "Wanda", 1000, status="busy")
        r = self.call("get", "%5", "status", "name", "owner", "session", script="boss-panes.py")
        self.assertEqual(r.stdout, "busy\tWanda\t%1\ts-wanda\n")
        r = self.call("get", "%6", "name", "owner", script="boss-panes.py")
        self.assertEqual(r.stdout, "-\t-\n")

    def test_spawn_finds_a_concierge_stuck_on_a_permission_prompt(self):
        # The guard skips it (it holds no question); spawn must still see it,
        # or a second concierge starts beside the first.
        with open(self.tmp / "panes", "a") as f:
            f.write("%7\tboss:0.2\t%1\tclaude\t/w/boss\tOdile\tconcierge\n")
        self.session("s-odile", "%7", "Odile", 1500, status="waiting", waiting_for="permission prompt")
        r = self.call("concierge", "--boss", "%1", script="boss-panes.py")
        self.assertEqual(r.stdout, "%7\tOdile\n", r.stderr)

    def test_list_shows_a_background_worker_with_no_empty_column(self):
        # bash reads the rows with IFS=tab, which collapses an empty field.
        (self.tmp / "pm" / ".boss-sessions").mkdir(parents=True)
        (self.tmp / "pm" / ".boss-sessions" / "s-boss").write_text("alpha\n")
        (self.tmp / "pm" / "alpha.bg-workers").write_text(
            json.dumps({"sid": "s-bo", "jobId": "j7", "name": "Bo", "cwd": "/w/bo"}) + "\n")
        self.session("s-boss", "%1", "Lucas", 1000)
        r = self.call("list", "--boss", "%1", "--mine", script="boss-panes.py")
        row = [line.split("\t") for line in r.stdout.splitlines() if "\tBo\t" in line]
        self.assertEqual(row, [["-", "bg:j7", "Bo", "gone", "-k", "-k", "mine", "/w/bo"]], r.stdout + r.stderr)

    def test_list_keeps_a_worker_whose_job_id_is_refused_and_says_so(self):
        (self.tmp / "pm" / ".boss-sessions").mkdir(parents=True)
        (self.tmp / "pm" / ".boss-sessions" / "s-boss").write_text("alpha\n")
        (self.tmp / "pm" / "alpha.bg-workers").write_text(
            json.dumps({"sid": "s-bo", "jobId": "j7; true", "name": "Bo", "cwd": "/w/bo"}) + "\n")
        self.session("s-boss", "%1", "Lucas", 1000)
        r = self.call("list", "--boss", "%1", "--mine", script="boss-panes.py")
        row = [line.split("\t") for line in r.stdout.splitlines() if "\tBo\t" in line]
        self.assertEqual(row, [["-", "bg:-", "Bo", "gone", "-k", "-k refused-id", "mine", "/w/bo"]],
                         r.stdout + r.stderr)
        self.assertIn("ledger line 1", r.stdout)
        self.assertNotIn("j7", r.stdout)

    def test_the_default_listing_names_a_background_worker_by_its_job(self):
        (self.tmp / "pm").mkdir()
        (self.tmp / "pm" / "alpha.bg-workers").write_text(
            json.dumps({"sid": "s-bo", "jobId": "j7", "name": "Bo"}) + "\n")
        self.session("s-bo", "%9", "Bo", 1000)
        for path in (self.tmp / "sessions").glob("*.json"):
            path.write_text(json.dumps(dict(json.loads(path.read_text()), kind="bg", tmux=None)))
        r = self.call(script="boss-panes.py")
        self.assertEqual([line.split("\t")[:3] for line in r.stdout.splitlines()],
                         [["bg:j7", "Bo", "s-bo"]], r.stderr)
        one = self.call("bg:j7", script="boss-panes.py")
        self.assertEqual(one.stdout, r.stdout, one.stderr)

    def test_an_unknown_field_is_an_error_not_a_dash(self):
        r = self.call("get", "%5", "nmae", script="boss-panes.py")
        self.assertEqual(r.returncode, 2)
        self.assertIn("nmae", r.stderr)

    def test_list_reads_names_from_sessions_and_explains_a_shared_pane(self):
        self.session("s-lucas", "%1", "Lucas", 500)
        self.session("s-wanda", "%5", "Wanda", 1000)
        self.session("s-casimir", "%5", "Casimir", 2000, status="busy")
        r = self.call("list")
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.splitlines()
        rows = {ln.split("\t")[0]: ln.split("\t") for ln in lines if ln.startswith("%")}
        self.assertEqual(rows["%5"][1:4], ["boss:0.1", "Wanda", "idle"])
        self.assertIn("shared-pane", rows["%5"][5])
        self.assertEqual(rows["%5"][6], "mine")
        # a pane with no live session keeps its mirrored name and shows its command
        self.assertEqual(rows["%6"][2:4], ["Gone", "bash"])
        self.assertEqual(rows["%1"][6], "self")
        why = lines[lines.index("\t".join(rows["%5"])) + 1]
        self.assertTrue(why.startswith("  shared-pane: 2 live sessions name pane %5"), why)
        self.assertIn("Casimir (s-casimir", why)

    def test_a_second_concierge_spawn_returns_the_one_that_lives(self):
        self.session("c-sid", "%7", "Odile", 1000)
        with (self.tmp / "panes").open("a") as fh:
            fh.write("%7\tboss:0.2\t%1\tclaude\t/w/pm\tOdile\tconcierge\n")
        r = self.call("spawn", str(self.tmp), "--concierge")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "%7\tOdile")
        self.assertNotIn("split-window", (self.tmp / "calls").read_text())

    def test_list_mine_keeps_only_the_boss_and_its_panes(self):
        r = self.call("list", "--mine")
        self.assertEqual([ln.split("\t")[0] for ln in r.stdout.splitlines()[1:]], ["%1", "%5"])

    def test_an_owner_tmux_cannot_list_refuses_instead_of_reading_as_unowned(self):
        self.session("s-wanda", "%5", "Wanda", 1000)
        (self.tmp / "tmux-fails").touch()
        r = self.call("retire", "%5")
        self.assertEqual(r.returncode, 1)
        self.assertIn("cannot read the owner of %5", r.stderr)
        self.assertNotIn("send-keys", (self.tmp / "calls").read_text())

    def test_list_says_so_when_tmux_does_not_answer(self):
        (self.tmp / "tmux-fails").touch()
        r = self.call("list")
        self.assertEqual(r.returncode, 1)
        self.assertIn("tmux", r.stderr)

    def test_a_stamp_that_fails_fails_the_claim(self):
        self.session("s-x", "%6", "Xavi", 1000)
        (self.tmp / "panes").write_text("%6\tmail:1.0\t-\tclaude\t/w/mail\t-\t-\n")
        r = self.call("stamp", "%6", "%1", script="boss-panes.py")
        self.assertEqual(r.returncode, 0)
        (self.tmp / "tmux-fails").touch()
        r = self.call("stamp", "%6", "%1", script="boss-panes.py")
        self.assertEqual(r.returncode, 1)
        r = self.call("stamp", "%6", script="boss-panes.py")
        self.assertEqual((r.returncode, "Traceback" in r.stderr), (2, False))

    def test_a_worker_that_runs_the_script_is_not_stamped_a_boss_but_a_boss_is(self):
        # self_register used to stamp the calling pane on every invocation, so a
        # worker that ran the script became a boss pane.
        self.session("s-lucas", "%1", "Lucas", 500)
        stamp_self = "set-option -p -t %1 @boss_pane %1"
        r = self.call("list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn(stamp_self, (self.tmp / "calls").read_text())
        (self.tmp / "calls").unlink()
        boss_store.register("s-lucas", cfg=self.tmp)
        r = self.call("list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(stamp_self, (self.tmp / "calls").read_text())

    def test_a_pane_with_no_session_is_not_stamped_either(self):
        stamp_self = "set-option -p -t %1 @boss_pane %1"
        r = self.call("list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn(stamp_self, (self.tmp / "calls").read_text())

    def test_claim_stamps_through_the_fleet(self):
        self.session("s-x", "%6", "Xavi", 1000)
        self.call("claim", "%6")
        self.assertIn("set-option -p -t %6 @boss_pane %1", (self.tmp / "calls").read_text())


# ------------------------------------------------------ background workers

# `claude --bg`, `stop` and `rm` as far as the lifecycle needs them: a session is a
# `sleep` process with a peer record of kind "bg". Every call is logged with the
# folder it ran in and the tmux variables it saw.
FAKE_CLAUDE = r'''#!/usr/bin/env python3
import json, os, signal, subprocess, sys, uuid
from pathlib import Path
d = Path(os.environ["STUB_DIR"])
args = sys.argv[1:]
with open(d / "claude-calls", "a") as fh:
    fh.write(json.dumps({"argv": args, "cwd": os.getcwd(),
                         "tmux": [os.environ.get("TMUX"), os.environ.get("TMUX_PANE")],
                         "sid_env": os.environ.get("CLAUDE_CODE_SESSION_ID")}) + "\n")
recs = {p: json.loads(p.read_text()) for p in (d / "sessions").glob("*.json")}
def of(job):
    return [(p, r) for p, r in recs.items() if r.get("jobId") == job]
if "--bg" in args:
    if (d / "echoes").exists():
        sys.exit("cannot start in /tmp/backgrounded-cafecafe: no such profile")
    if (d / "untrusted").exists():
        sys.exit("Workspace not trusted. Run `claude` in %s once and accept the trust prompt, then retry." % os.getcwd())
    sid = str(uuid.uuid4())              # as 2.1.330: --session-id is ignored with --bg
    kid = subprocess.Popen(["sleep", "60"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, start_new_session=True)
    stat = Path("/proc/%d/stat" % kid.pid).read_text()
    (d / ("job-" + sid[:8])).write_text("%d %s" % (kid.pid, sid))
    record = d / "sessions" / ("%d.json" % kid.pid)
    record.write_text(json.dumps(
        {"pid": kid.pid, "sessionId": sid, "jobId": sid[:8], "kind": "bg", "status": "idle", "tmux": None,
         "name": "Hooked", "cwd": os.getcwd(), "messagingSocketPath": "/run/cc-socks/%d.sock" % kid.pid,
         "entrypoint": "sdk-cli", "procStart": stat[stat.rindex(")") + 2:].split()[19]}))
    if (d / "no-name").exists():         # nothing ever names it: claude's own label stays
        record.write_text(json.dumps(dict(json.loads(record.read_text()), name="work-label", nameSource="auto")))
    if (d / "slow-hook").exists():       # the naming hook runs after the record appears
        record.write_text(json.dumps(dict(json.loads(record.read_text()), name="work-label", nameSource="auto")))
        subprocess.Popen([sys.executable, "-c", """if 1:
            import json, sys, time
            from pathlib import Path
            time.sleep(1.5)
            d, record = Path(sys.argv[1]), Path(sys.argv[2])
            rec = json.loads(record.read_text())
            rec.pop("nameSource", None)
            assigned = d / ("name-" + rec["sessionId"])   # an assigned name wins, as in the real hook
            if not assigned.exists():
                assigned.write_text("Hooked")
            record.write_text(json.dumps(dict(rec, name=assigned.read_text())))
        """, str(d), str(record)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, start_new_session=True)
    print("Starting background service…\n\x1b[2mbackgrounded · %s\x1b[0m\n  claude attach %s    open in this terminal"
          % (sid[:8], sid[:8]))
elif args[:1] == ["agents"]:
    jobs = []
    for f in d.glob("job-*"):
        pid, sid = f.read_text().split()
        entry = {"id": f.name[4:], "sessionId": sid, "kind": "background"}
        try:
            stat = Path("/proc/%s/stat" % pid).read_text()
            if stat[stat.rindex(")") + 2] != "Z":
                entry["pid"] = int(pid)
        except OSError:
            pass
        jobs.append(entry)
    print(json.dumps([] if (d / "agents-empty").exists() else jobs))
elif args[:1] == ["stop"]:
    if (d / "stop-fails").exists():
        sys.exit("could not stop")
    for p, r in of(args[1]):
        os.kill(r["pid"], signal.SIGKILL)
        p.unlink()
    print("stopped " + args[1])
elif args[:1] == ["rm"]:
    if (d / "rm-fails").exists():
        sys.exit("not removing: the worktree has unpushed commits")
    if (d / ("job-" + args[1])).exists():
        (d / ("job-" + args[1])).unlink()
    print("removed " + args[1])
'''

FAKE_AGENT_NAME = r'''#!/usr/bin/env bash
case "$1" in
  set) printf '%s' "$3" > "$STUB_DIR/name-$2"
       for f in "$STUB_DIR"/sessions/*.json; do
         grep -q "\"sessionId\": \"$2\"" "$f" && sed -i "s/\"name\": \"[^\"]*\"/\"name\": \"$3\"/" "$f"
       done
       echo "$3" ;;
  get) cat "$STUB_DIR/name-$2" 2>/dev/null ;;
  forget) rm -f "$STUB_DIR/name-$2" ;;
esac
'''


class Background(unittest.TestCase):
    "boss-lifecycle.sh with real boss-panes and fleet, a stub tmux and a fake claude on PATH."

    session = ListAndFields.session

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.kids = []
        (self.tmp / "sessions").mkdir()
        self.work = self.tmp / "work"
        self.work.mkdir()
        bindir = self.tmp / "bin"
        bindir.mkdir()
        for name, body in (("tmux", STUB_TMUX_FLEET), ("claude", FAKE_CLAUDE), ("agent-name", FAKE_AGENT_NAME)):
            (bindir / name).write_text(body)
            os.chmod(bindir / name, 0o755)
        (self.tmp / "panes").write_text("%1\tboss:0.0\t%1\tclaude\t/w/boss\t-\t-\n"
                                        "%2\tboss:0.1\t%2\tclaude\t/w/other\t-\t-\n")
        (self.tmp / "meminfo").write_text("MemAvailable:   %d kB\n" % (64 * 1024 * 1024))
        self.env = dict(os.environ, PATH="%s:%s" % (bindir, os.environ["PATH"]), TMUX="stub", TMUX_PANE="%1",
                        STUB_DIR=str(self.tmp), CLAUDE_CONFIG_DIR=str(self.tmp), CLAUDE_CODE_SESSION_ID="s-boss",
                        BOSS_MEMINFO=str(self.tmp / "meminfo"), BOSS_SPAWN_LOCK=str(self.tmp / "spawn.lock"),
                        BOSS_SPAWN_SETTLE="0", BOSS_EXIT_WAIT="3", BOSS_RETRY_EVERY="1")
        self.env.pop("BOSS_CLAUDE_CMD", None)
        self.env.pop("BOSS_WORKER_MODEL", None)
        self.env.pop("BOSS_WORKER_EFFORT", None)
        boss_store.register("s-boss", "alpha", cfg=self.tmp)
        self.session("s-boss", "%1", "Lucas", 1000)
        self.ledger = self.tmp / "pm" / "alpha.bg-workers"

    def tearDown(self):
        for path in (self.tmp / "sessions").glob("*.json"):
            rec = json.loads(path.read_text())
            if rec.get("kind") == "bg":
                try:
                    os.kill(rec["pid"], 9)
                except ProcessLookupError:
                    pass
        for k in self.kids:
            k.kill()
            k.wait()
        shutil.rmtree(self.tmp)

    def run_it(self, *args, **env):
        return subprocess.run(["bash", str(HERE / "boss-lifecycle.sh")] + list(args),
                              env=dict(self.env, **env), capture_output=True, text=True, timeout=60)

    def calls(self, verb=None):
        f = self.tmp / "claude-calls"
        out = [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []
        return [c for c in out if verb is None or (verb in c["argv"] if verb == "--bg" else c["argv"][:1] == [verb])]

    def rows(self):
        return [json.loads(l) for l in self.ledger.read_text().splitlines()] if self.ledger.exists() else []

    def live(self):
        return [r for r in registry.live(self.tmp) if r.get("kind") == "bg"]

    def spawn(self, *args):
        r = self.run_it("spawn", "--bg", str(self.work), *args)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r, self.rows()[-1]

    def set_status(self, status):
        for path in (self.tmp / "sessions").glob("*.json"):
            rec = json.loads(path.read_text())
            if rec.get("kind") == "bg":
                path.write_text(json.dumps(dict(rec, status=status)))

    def test_spawn_starts_a_named_worker_with_no_pane_and_writes_its_row(self):
        brief = self.tmp / "brief.md"
        brief.write_text("-- take ticket 7\nand report\n")
        r, row = self.spawn("Wanda", "--brief", str(brief))
        call, = self.calls("--bg")
        argv = call["argv"]
        self.assertEqual(call["cwd"], str(self.work))
        self.assertEqual(call["tmux"], [None, None])
        self.assertIsNone(call["sid_env"])                       # the boss's own id is not handed down
        self.assertEqual(argv[argv.index("--model") + 1], "opus")
        self.assertEqual(argv[argv.index("--effort") + 1], "medium")
        self.assertIn("--disallowedTools=AskUserQuestion", argv)  # one word: the flag would eat the prompt
        self.assertEqual(argv[-2:], ["--", "-- take ticket 7\nand report"])
        self.assertNotIn("--session-id", argv)
        self.assertEqual(argv[argv.index("--name") + 1], "Wanda")
        sid = self.live()[0]["sessionId"]                        # the id claude chose
        self.assertEqual(self.live()[0]["name"], "Wanda")
        self.assertEqual((row["sid"], row["jobId"], row["name"], row["cwd"], row["model"], row["role"]),
                         (sid, sid[:8], "Wanda", str(self.work), "opus", "worker"))
        self.assertTrue(row["spawned_at"])
        self.assertEqual(r.stdout.strip(), "bg:%s\tWanda" % sid[:8])
        self.assertNotIn("split-window", (self.tmp / "calls").read_text())

    def test_spawn_takes_a_model_and_without_a_hint_the_hook_names_the_worker(self):
        r, row = self.spawn("--model", "haiku")
        argv = self.calls("--bg")[0]["argv"]
        self.assertEqual(argv[argv.index("--model") + 1], "haiku")
        self.assertNotIn("--", argv)                             # no brief, no prompt
        self.assertEqual((row["model"], row["name"]), ("haiku", "Hooked"))

    def test_a_hint_outlasts_a_naming_hook_that_runs_late(self):
        (self.tmp / "slow-hook").touch()
        r, row = self.spawn("Wanda")
        self.assertEqual((row["name"], self.live()[0]["name"]), ("Wanda", "Wanda"))
        self.assertNotIn("WARN", r.stderr)

    def test_without_a_hint_the_late_hooks_name_is_the_one_recorded(self):
        (self.tmp / "slow-hook").touch()
        _, row = self.spawn()
        self.assertEqual(row["name"], "Hooked")

    def test_a_worker_nothing_named_is_restarted_without_a_made_up_name(self):
        (self.tmp / "no-name").write_text("")
        r = self.run_it("spawn", "--bg", str(self.work), BOSS_BG_TRIES="1")
        self.assertEqual(r.returncode, 0, r.stderr)
        row = self.rows()[-1]
        self.assertEqual(row["name"], "")
        again = self.run_it("restart", "bg:" + row["jobId"], BOSS_BG_TRIES="1")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertNotIn("--name", self.calls("--bg")[-1]["argv"])
        self.assertEqual(self.rows()[-1]["name"], "")

    def test_require_idle_refuses_a_worker_that_cannot_be_read_idle(self):
        r, row = self.spawn("Wanda")
        for path in (self.tmp / "sessions").glob("*.json"):
            if json.loads(path.read_text()).get("kind") == "bg":
                self.kids_by_hand = json.loads(path.read_text())["pid"]
                path.unlink()                      # alive, its record not there yet
        refused = self.run_it("retire", "bg:" + row["jobId"], "--require-idle")
        forced = self.run_it("retire", "bg:" + row["jobId"], "--require-idle", "--force")
        os.kill(self.kids_by_hand, 9)
        self.assertNotEqual(forced.returncode, 0, "--force never turns --require-idle off")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("no session record", refused.stderr)      # and claude still shows its process
        self.assertEqual((self.calls("stop"), len(self.rows())), ([], 1))
        self.assertEqual(self.run_it("retire", "bg:" + row["jobId"], "--require-idle").returncode, 0)   # now dead
        self.assertEqual(self.rows(), [])

    def test_a_failed_cleanup_is_not_reported_as_a_stop(self):
        (self.tmp / "agents-empty").write_text("")
        (self.tmp / "rm-fails").write_text("")
        r = self.run_it("spawn", "--bg", str(self.work), BOSS_BG_TRIES="1")
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("it was stopped again", r.stderr)
        self.assertRegex(r.stderr, r"claude rm [0-9a-f]{8}")

    def test_only_claudes_own_started_line_names_a_job(self):
        (self.tmp / "echoes").write_text("")
        r = self.run_it("spawn", "--bg", str(self.work))
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual((self.calls("stop"), self.calls("rm")), ([], []))

    def test_a_brief_too_long_for_one_argument_is_refused_before_the_old_worker_goes(self):
        r, row = self.spawn("Wanda")
        brief = self.tmp / "long.md"
        brief.write_text("x" * 140000)
        again = self.run_it("restart", "bg:" + row["jobId"], "--brief", str(brief))
        self.assertNotEqual(again.returncode, 0)
        self.assertIn("too long", again.stderr)
        self.assertEqual((self.calls("stop"), len(self.rows())), ([], 1))

    def test_an_untrusted_dir_is_refused_naming_it_and_nothing_is_left(self):
        (self.tmp / "untrusted").touch()
        r = self.run_it("spawn", "--bg", str(self.work), "Wanda")
        self.assertEqual(r.returncode, 1)
        self.assertIn(str(self.work), r.stderr)
        self.assertIn("Workspace not trusted", r.stderr)
        self.assertEqual(self.rows(), [])
        self.assertEqual(list(self.tmp.glob("name-*")), [])

    def test_a_job_whose_session_cannot_be_read_is_stopped_again(self):
        (self.tmp / "agents-empty").touch()
        r = self.run_it("spawn", "--bg", str(self.work), "Wanda", BOSS_BG_TRIES="1")
        self.assertEqual(r.returncode, 1)
        self.assertEqual([c["argv"][0] for c in self.calls()][-2:], ["stop", "rm"])
        self.assertEqual((self.rows(), self.live()), ([], []))

    def test_a_boss_with_no_track_starts_nothing(self):
        boss_store.register("s-boss", cfg=self.tmp)
        (self.tmp / "pm" / ".boss-sessions" / "s-boss").write_text("")
        r = self.run_it("spawn", "--bg", str(self.work))
        self.assertEqual(r.returncode, 1)
        self.assertIn("track", r.stderr)
        self.assertEqual(self.calls(), [])

    def test_the_memory_floor_holds_for_a_background_worker(self):
        (self.tmp / "meminfo").write_text("MemAvailable:   %d kB\n" % (8 * 1024 * 1024))
        r = self.run_it("spawn", "--bg", str(self.work))
        self.assertEqual(r.returncode, 1)
        self.assertIn("memory floor", r.stderr)
        self.assertEqual(self.calls(), [])

    def test_bg_is_for_spawn_and_never_for_a_concierge(self):
        for args in (("spawn", "--bg", str(self.work), "--concierge"), ("list", "--bg")):
            r = self.run_it(*args)
            self.assertEqual(r.returncode, 1, args)
            self.assertIn("--bg", r.stderr)
        self.assertEqual(self.calls(), [])

    def test_a_ledger_that_cannot_be_written_leaves_no_session_behind(self):
        self.ledger.mkdir()
        r = self.run_it("spawn", "--bg", str(self.work), "Wanda")
        self.assertEqual(r.returncode, 1)
        self.assertEqual([c["argv"][0] for c in self.calls()][-2:], ["stop", "rm"])
        self.assertEqual(self.live(), [])

    def test_retire_stops_removes_and_drops_only_its_own_row(self):
        _, a = self.spawn("Wanda")
        _, b = self.spawn("Casimir")
        r = self.run_it("retire", "bg:" + a["jobId"], "--require-idle", "--kill")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([c["argv"] for c in self.calls()][-2:], [["stop", a["jobId"]], ["rm", a["jobId"]]])
        self.assertEqual([x["sid"] for x in self.rows()], [b["sid"]])
        self.assertEqual([x["sessionId"] for x in self.live()], [b["sid"]])

    def test_a_busy_worker_is_not_retired_without_force(self):
        _, row = self.spawn("Wanda")
        for status, flags in (("busy", []), ("busy", ["--require-idle"]), ("waiting", ["--require-idle"]),
                              ("shell", ["--require-idle"])):
            self.set_status(status)
            r = self.run_it("retire", "bg:" + row["jobId"], *flags)
            self.assertEqual(r.returncode, 1, (status, flags, r.stdout))
        self.assertEqual(self.calls("stop"), [])
        self.assertEqual(len(self.rows()), 1)
        self.set_status("busy")
        r = self.run_it("retire", "bg:" + row["jobId"], "--force")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.rows(), [])

    def test_a_pin_or_session_that_does_not_match_refuses(self):
        _, row = self.spawn("Wanda")
        for flags in (["--expect-session", "another"], ["--expect-last", "u9"]):
            r = self.run_it("retire", "bg:" + row["jobId"], "--require-idle", *flags)
            self.assertEqual(r.returncode, 1, flags)
        self.assertEqual(self.calls("stop"), [])
        r = self.run_it("retire", "bg:" + row["jobId"], "--require-idle", "--expect-session", row["sid"])
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_a_wait_for_idle_ends_in_a_refusal_while_the_worker_stays_busy(self):
        _, row = self.spawn("Wanda")
        self.set_status("busy")
        r = self.run_it("retire", "bg:" + row["jobId"], "--require-idle", "--wait-idle", "1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("after 1 s", r.stderr)
        self.assertEqual(self.calls("stop"), [])

    def test_another_bosses_worker_is_left_alone(self):
        _, row = self.spawn("Wanda")
        r = self.run_it("retire", "bg:" + row["jobId"], TMUX_PANE="%2")
        self.assertEqual(r.returncode, 1)
        self.assertIn("another boss", r.stderr)
        self.assertEqual(self.calls("stop"), [])
        self.assertEqual(len(self.rows()), 1)

    def test_restart_holds_the_memory_floor_and_keeps_the_old_worker_when_it_refuses(self):
        _, row = self.spawn("Wanda")
        (self.tmp / "meminfo").write_text("MemAvailable:   %d kB\n" % (8 * 1024 * 1024))
        r = self.run_it("restart", "bg:" + row["jobId"])
        self.assertEqual(r.returncode, 1)
        self.assertIn("memory floor", r.stderr)
        self.assertEqual((self.calls("stop"), len(self.rows())), ([], 1))

    def test_restart_waits_for_the_spawn_lock_like_a_spawn(self):
        _, row = self.spawn("Wanda")
        lock = subprocess.Popen(["flock", str(self.tmp / "spawn.lock"), "sleep", "30"])
        self.kids.append(lock)
        time.sleep(0.5)
        r = self.run_it("restart", "bg:" + row["jobId"], BOSS_SPAWN_LOCK_WAIT="1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("spawn lock", r.stderr)
        self.assertEqual((self.calls("stop"), len(self.rows())), ([], 1))

    def wait_for_retry(self, proc):
        "Block until a waiting restart has said it is retrying, i.e. it is inside the wait."
        for line in proc.stderr:
            if "retrying every" in line:
                return
        self.fail("the restart never entered the idle wait")

    def test_a_wait_for_idle_does_not_hold_the_spawn_lock_while_it_waits(self):
        _, row = self.spawn("Wanda")
        self.set_status("busy")
        proc = subprocess.Popen(["bash", str(HERE / "boss-lifecycle.sh"), "restart", "bg:" + row["jobId"],
                                 "--require-idle", "--wait-idle", "20"],
                                env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.wait_for_retry(proc)
        got = subprocess.run(["flock", "-n", str(self.tmp / "spawn.lock"), "true"])
        self.set_status("idle")
        proc.communicate(timeout=60)
        self.assertEqual((got.returncode, proc.returncode), (0, 0))

    def test_a_restart_of_a_row_whose_folder_holds_a_tab_is_refused_with_the_worker_kept(self):
        _, row = self.spawn("Wanda")
        self.ledger.write_text(json.dumps(dict(row, cwd=str(self.work) + "\tx")) + "\n")
        r = self.run_it("restart", "bg:" + row["jobId"])
        self.assertEqual(r.returncode, 1)
        self.assertIn("holds a tab or a newline", r.stderr)
        self.assertEqual(self.calls("stop"), [])

    def test_a_boss_whose_track_a_newer_boss_took_over_starts_nothing(self):
        boss_store.register("s-new", "alpha", cfg=self.tmp)
        self.session("s-new", "%2", "Newer", 2000)
        r = self.run_it("spawn", "--bg", str(self.work), "Wanda")
        self.assertEqual(r.returncode, 1)
        self.assertIn("newer boss", r.stderr)
        self.assertEqual(self.calls(), [])
        newer = self.run_it("spawn", "--bg", str(self.work), "Wanda", TMUX_PANE="%2")
        self.assertEqual(newer.returncode, 0, newer.stderr)

    def test_a_folder_with_a_tab_or_newline_in_its_name_is_refused_before_claude_runs(self):
        for bad in ("tab\there", "line\nbreak"):
            odd = self.tmp / bad
            odd.mkdir()
            r = self.run_it("spawn", "--bg", str(odd), "Wanda")
            self.assertEqual(r.returncode, 1, bad)
            self.assertIn("tab or a newline", r.stderr)
        self.assertEqual((self.calls(), self.rows()), ([], []))

    def test_a_trailing_newline_does_not_name_the_sibling_folder(self):
        odd = Path(str(self.work) + "\n")
        odd.mkdir()
        r = self.run_it("spawn", "--bg", str(odd), "Wanda")
        self.assertEqual(r.returncode, 1)
        self.assertIn("tab or a newline", r.stderr)
        self.assertEqual(self.calls(), [])

    def test_a_brief_is_read_once_so_it_cannot_grow_during_the_wait(self):
        _, row = self.spawn("Wanda")
        brief = self.tmp / "grow.md"
        brief.write_text("short")
        self.set_status("busy")
        proc = subprocess.Popen(["bash", str(HERE / "boss-lifecycle.sh"), "restart", "bg:" + row["jobId"],
                                 "--brief", str(brief), "--require-idle", "--wait-idle", "20"],
                                env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.wait_for_retry(proc)
        brief.write_text("x" * 140000)
        self.set_status("idle")
        out, err = proc.communicate(timeout=60)
        self.assertEqual(proc.returncode, 0, err)
        self.assertEqual(self.calls("--bg")[-1]["argv"][-1], "short")

    def test_a_session_with_tmux_set_and_no_pane_does_not_pass_for_the_owner(self):
        _, row = self.spawn("Wanda")
        r = self.run_it("retire", "bg:" + row["jobId"], TMUX_PANE="")
        self.assertEqual(r.returncode, 1)
        self.assertIn("another boss", r.stderr)
        self.assertEqual((self.calls("stop"), len(self.rows())), ([], 1))
        forced = self.run_it("retire", "bg:" + row["jobId"], "--force", TMUX_PANE="")
        self.assertEqual(forced.returncode, 0, forced.stderr)

    def test_a_gone_worker_is_cleared(self):
        _, row = self.spawn("Wanda")
        for path in (self.tmp / "sessions").glob("*.json"):
            rec = json.loads(path.read_text())
            if rec.get("kind") == "bg":
                os.kill(rec["pid"], 9)
                path.unlink()
        r = self.run_it("retire", "bg:" + row["jobId"], "--require-idle")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.rows(), [])

    def test_a_failed_stop_or_rm_keeps_the_row(self):
        _, row = self.spawn("Wanda")
        (self.tmp / "stop-fails").touch()
        r = self.run_it("retire", "bg:" + row["jobId"])
        self.assertEqual(r.returncode, 1)
        self.assertEqual((len(self.rows()), self.calls("rm")), (1, []))
        (self.tmp / "stop-fails").unlink()
        (self.tmp / "rm-fails").touch()
        r = self.run_it("retire", "bg:" + row["jobId"])
        self.assertEqual(r.returncode, 1)
        self.assertIn("unpushed commits", r.stderr)
        self.assertEqual(len(self.rows()), 1)

    def test_an_unknown_job_is_an_error_and_claim_and_move_refuse_one(self):
        for args in (("retire", "bg:nope"), ("restart", "bg:nope"), ("claim", "bg:nope"),
                     ("move", "bg:nope", str(self.work))):
            r = self.run_it(*args)
            self.assertEqual(r.returncode, 1, args)
            self.assertIn("bg:nope", r.stderr)
        self.assertEqual(self.calls(), [])

    def test_restart_gives_a_fresh_session_the_same_name_folder_and_model(self):
        _, old = self.spawn("Wanda", "--model", "haiku", "--autocompact", "200k")
        r = self.run_it("restart", "bg:" + old["jobId"], "--require-idle")
        self.assertEqual(r.returncode, 0, r.stderr)
        new, = self.rows()
        self.assertNotEqual(new["sid"], old["sid"])
        self.assertEqual((new["name"], new["cwd"], new["model"]), ("Wanda", str(self.work), "haiku"))
        argv = self.calls("--bg")[-1]["argv"]
        self.assertEqual(argv[argv.index("--autocompact") + 1], "200k")
        self.assertEqual([x["sessionId"] for x in self.live()], [new["sid"]])
        self.assertIn("bg:" + new["jobId"], r.stdout)
        self.assertIn("Wanda", r.stdout)

    def test_a_busy_worker_is_not_restarted_and_nor_is_one_whose_folder_is_gone(self):
        _, row = self.spawn("Wanda")
        self.set_status("busy")
        r = self.run_it("restart", "bg:" + row["jobId"])
        self.assertEqual(r.returncode, 1)
        self.set_status("idle")
        shutil.rmtree(self.work)
        r = self.run_it("restart", "bg:" + row["jobId"])
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.calls("stop"), [])
        self.assertEqual(len(self.rows()), 1)


    # --- ticket 05: a window on demand, and who a message came from

    def tmux_calls(self):
        return [l for l in (self.tmp / "calls").read_text().splitlines() if l.startswith("new-window")]

    def test_attach_opens_a_window_running_claude_attach_and_says_the_command(self):
        _, row = self.spawn("Wanda")
        for arg in ("bg:" + row["jobId"], "Wanda"):
            (self.tmp / "calls").write_text("")
            r = self.run_it("attach", arg)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.splitlines()[0], "claude attach %s" % row["jobId"])
            win, = self.tmux_calls()
            self.assertIn("-n Wanda", win)
            self.assertTrue(win.endswith("claude attach %s" % row["jobId"]), win)
        self.assertEqual(self.calls("attach"), [])               # the fake claude is never run by the script itself

    def test_attach_takes_the_name_the_roster_shows_even_when_it_is_a_made_up_title(self):
        _, row = self.spawn("Wanda")
        for path in (self.tmp / "sessions").glob("*.json"):
            rec = json.loads(path.read_text())
            if rec.get("kind") == "bg":
                path.write_text(json.dumps(dict(rec, name="Fix the thing", nameSource="auto")))
        for name in ("Fix the thing", "Wanda"):
            r = self.run_it("attach", name)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.splitlines()[0], "claude attach %s" % row["jobId"])

    def test_the_window_of_a_worker_with_a_made_up_title_carries_the_ledger_name(self):
        _, row = self.spawn("Wanda")
        for path in (self.tmp / "sessions").glob("*.json"):
            rec = json.loads(path.read_text())
            if rec.get("kind") == "bg":
                path.write_text(json.dumps(dict(rec, name="Fix the thing", nameSource="auto")))
        (self.tmp / "calls").write_text("")
        r = self.run_it("attach", "bg:" + row["jobId"])
        self.assertEqual(r.returncode, 0, r.stderr)
        win, = self.tmux_calls()
        self.assertIn("-n Wanda", win)

    def test_attach_refuses_what_it_cannot_open(self):
        _, row = self.spawn("Wanda")
        r = self.run_it("attach", "bg:feedbeef")
        self.assertEqual(r.returncode, 1)
        r = self.run_it("attach", "Nobody")
        self.assertEqual(r.returncode, 1)
        self.set_status("idle")
        for path in (self.tmp / "sessions").glob("*.json"):       # the worker has ended: nothing to attach to
            rec = json.loads(path.read_text())
            if rec.get("kind") == "bg":
                os.kill(rec["pid"], 9)
                path.unlink()
        r = self.run_it("attach", "bg:" + row["jobId"])
        self.assertEqual(r.returncode, 1)
        self.assertIn("no live session record", r.stderr)
        self.assertNotIn("restart bg", r.stderr)
        self.assertEqual(self.tmux_calls(), [])

    def test_attach_finds_a_worker_by_the_name_its_session_shows_now(self):
        _, row = self.spawn("Wanda")
        for path in (self.tmp / "sessions").glob("*.json"):
            rec = json.loads(path.read_text())
            if rec.get("kind") == "bg":
                path.write_text(json.dumps(dict(rec, name="Renamed")))
        r = self.run_it("attach", "Renamed")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines()[0], "claude attach %s" % row["jobId"])

    def test_a_numeric_name_in_a_row_does_not_break_lookup_by_name(self):
        _, row = self.spawn("Wanda")
        other = dict(row, sid="x-1", jobId="abcd1234", name=7)
        boss_store.bg_add("alpha", other, cfg=self.tmp)
        r = self.run_it("attach", "Wanda")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_attach_leaves_another_boss_s_worker_alone_without_force(self):
        _, row = self.spawn("Wanda")
        r = self.run_it("attach", "bg:" + row["jobId"], TMUX_PANE="%2")
        self.assertEqual(r.returncode, 1)
        self.assertIn("another boss", r.stderr)
        self.assertEqual(self.tmux_calls(), [])

    def test_who_works_outside_tmux_and_after_the_worker_has_ended(self):
        _, row = self.spawn("Wanda")
        sock = None
        for path in (self.tmp / "sessions").glob("*.json"):
            rec = json.loads(path.read_text())
            if rec.get("kind") == "bg":
                sock = "/run/cc-socks/%d.sock" % rec["pid"]
                path.write_text(json.dumps(dict(rec, messagingSocketPath=sock)))
                os.kill(rec["pid"], 9)
        env = {k: v for k, v in self.env.items() if k not in ("TMUX", "TMUX_PANE")}
        r = subprocess.run(["bash", str(HERE / "boss-lifecycle.sh"), "who", "uds:" + sock], env=env,
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "%s\tWanda\talpha\n" % row["jobId"])

    def test_who_places_a_sender_after_claude_removed_the_peer_record(self):
        # Live, claude 2.1.330: claude stop deletes sessions/<pid>.json at once. The row keeps the socket.
        _, row = self.spawn("Wanda")
        sock = "uds:" + self.live()[0]["messagingSocketPath"]
        self.assertEqual(row["socket"], self.live()[0]["messagingSocketPath"])
        for path in (self.tmp / "sessions").glob("*.json"):   # the worker exits and claude drops its record
            os.kill(json.loads(path.read_text())["pid"], 9)
            path.unlink()
        self.assertEqual(list((self.tmp / "sessions").glob("*.json")), [])
        r = self.run_it("who", sock)
        self.assertEqual((r.returncode, r.stdout), (0, "%s\tWanda\talpha\n" % row["jobId"]), r.stderr)

    def test_a_live_peer_record_wins_over_an_older_row_that_saved_the_same_socket(self):
        _, old = self.spawn("Wanda")
        for path in (self.tmp / "sessions").glob("*.json"):   # the old worker is gone, its row stays
            rec = json.loads(path.read_text())
            if rec.get("kind") == "bg":
                os.kill(rec["pid"], 9)
                path.unlink()
        _, new = self.spawn("Mei")
        sock = "uds:" + self.live()[0]["messagingSocketPath"]
        rows = self.rows()                                   # pid reuse: the old row holds the same socket
        rows[0]["socket"] = rows[1]["socket"]
        self.ledger.write_text("".join(json.dumps(r) + "\n" for r in rows))
        r = self.run_it("who", sock)
        self.assertEqual((r.returncode, r.stdout), (0, "%s\tMei\talpha\n" % new["jobId"]), r.stderr)

    def test_a_name_taken_after_a_rename_is_not_ambiguous(self):
        _, first = self.spawn("Wanda")
        for path in (self.tmp / "sessions").glob("*.json"):
            rec = json.loads(path.read_text())
            if rec.get("kind") == "bg" and rec.get("sessionId") == first["sid"]:
                path.write_text(json.dumps(dict(rec, name="Mei")))
        _, second = self.spawn("Wanda")
        r = self.run_it("attach", "Wanda")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines()[0], "claude attach %s" % second["jobId"])

    def test_attach_needs_a_pane_to_compare_with_another_boss_s_worker(self):
        _, row = self.spawn("Wanda")
        env = {k: v for k, v in self.env.items() if k != "TMUX_PANE"}
        r = subprocess.run(["bash", str(HERE / "boss-lifecycle.sh"), "attach", "bg:" + row["jobId"]], env=env,
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 1)
        self.assertIn("another boss", r.stderr)

    def test_a_message_is_placed_by_its_socket_or_session_not_by_the_name_it_carries(self):
        _, row = self.spawn("Wanda")
        for path in (self.tmp / "sessions").glob("*.json"):
            rec = json.loads(path.read_text())
            if rec.get("kind") == "bg":                           # claude's own title rides in from-name
                path.write_text(json.dumps(dict(rec, messagingSocketPath="/run/cc-socks/%d.sock" % rec["pid"])))
                sock = "uds:/run/cc-socks/%d.sock" % rec["pid"]
        for sender in (sock, row["sid"], "bg:" + row["jobId"]):
            r = self.run_it("who", sender)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout, "%s\tWanda\talpha\n" % row["jobId"])
        self.assertEqual(self.run_it("who", "uds:/run/cc-socks/1.sock").returncode, 1)
        self.assertEqual(self.run_it("who", "Hooked").returncode, 1)     # a name is not an address


class ConciergeTexts(unittest.TestCase):
    """The owner read a boss's question as a lesser worker's: nothing on it said who wrote it."""

    def text(self, *rel):
        return " ".join(Path(__file__).resolve().parent.joinpath(*rel).read_text().split())

    def test_the_texts_make_a_question_name_its_boss_and_hold_one_question(self):
        brief = self.text("references", "concierge-brief.md")
        self.assertIn("naming the boss that wrote it and its track", brief)
        self.assertIn("From <the sender's name>, the boss that sent this question.", brief)
        self.assertNotIn("from address>.", brief)           # a socket path tells the owner nothing
        self.assertIn("NO ANSWER <id>.<n>:", brief)
        self.assertIn("(`<id>.<n>` for a numbered question)", brief)
        self.assertIn("one question per call", brief)
        self.assertIn("ask them one at a time", brief)
        self.assertIn("ANSWER <id>.1:", brief)
        self.assertIn("never send the message back", brief)
        self.assertIn("Open with who you are", self.text("references", "concierge.md"))
        self.assertIn("One question per `ASK`", self.text("references", "concierge.md"))
        self.assertIn("Each `ASK` opens with your own name and your track", self.text("SKILL.md"))
        self.assertIn("clears only when every `q7.<n>` has an `ANSWER`", self.text("references", "concierge.md"))
        self.assertIn("one question per `ASK`", self.text("references", "escalation.md"))


    def test_a_merge_for_the_owner_goes_to_the_desk_not_to_an_ask(self):
        skill = self.text("SKILL.md")
        p14 = skill[skill.rindex("### P13/P14."):skill.rindex("### P15.")]
        self.assertIn("desk ready OWNER/REPO N --what", p14)
        self.assertIn("--rec merge", p14)
        self.assertIn("desk status OWNER/REPO N", p14)
        self.assertIn("hooks/desk", p14)
        self.assertIn("branch_deploys.py", p14)             # a deploying branch says so in --why until the desk checks it
        self.assertIn("not to a Paste and an `ASK` per PR", p14)
        self.assertIn("its pinned sha must be the GO head", p14)   # `waiting` alone proves nothing
        self.assertIn("A gate refusal is not handed over", p14)
        self.assertIn("goes to the desk", self.text("references", "escalation.md"))
        self.assertIn("desk ready", self.text("references", "concierge.md"))
        self.assertIn("desk ready", self.text("references", "concierge-brief.md"))

    def test_wrap_up_lists_the_desk_items_in_the_state_line(self):
        skill = self.text("SKILL.md")
        phase = skill[skill.rindex("## Phase E: Wrap-up"):skill.rindex("## Safety rules")]
        state = phase[phase.index("Write the state line"):phase.index("Close the panes")]
        self.assertIn("desk status", state)
        self.assertIn("desk item", state)

    def test_wrap_up_saves_the_state_before_it_closes_a_pane(self):
        skill = self.text("SKILL.md")
        phase = skill[skill.rindex("## Phase E: Wrap-up"):skill.rindex("## Safety rules")]
        self.assertIn("the state line before closing", phase)
        self.assertLess(phase.index("Write the state line"), phase.index("Close the panes"))
        self.assertLess(phase.index("boss-goal verify <track> --tick"), phase.index("Close the panes"))
        self.assertIn("boss-marker is-boss", phase)
        self.assertIn("even with a question open", phase)
        self.assertIn("is not closed", phase)                   # uncommitted or unpushed work stops the wrap-up
        self.assertIn("Never your own pane", phase)
        self.assertNotIn("Retire your concierge once no question is open", skill)
        self.assertNotIn("Retire it at wrap-up", self.text("references", "concierge.md"))


if __name__ == "__main__":
    unittest.main()
