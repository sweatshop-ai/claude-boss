#!/usr/bin/env python3
"""The boss's own tmux session, tidied: kill the panes that hold only an idle shell.

A crash, a restore or an older `retire` leaves panes behind that run nothing but a
shell prompt. The pulse (boss-pulse.py) calls `sweep` on every Stop of a boss and
kills those panes, so the owner never closes them by hand.

The safety rules are the whole point of this module, and every one is checked:

  * only the boss's OWN tmux session is read: one `list-panes -s -t <own session id>`,
    never `-a`; a pane of another session is never listed, so it cannot be killed;
  * the boss's own pane (TMUX_PANE) is never a candidate, and without TMUX_PANE
    nothing is swept at all;
  * a pane is killed only when it runs a bare shell (`pane_current_command` is a
    shell), the shell has no child process, the pane holds no `@worker_role`,
    it carries no `@boss_pane` stamp (a claimed worker's pane, which `retire --keep`
    leaves bare on purpose), its window is linked into no other session, it is not a dead pane, and the shell is at least MIN_AGE_S old (a pane another
    boss is still spawning is not touched);
  * a pane that tmux lists more than once is kept;
  * the pane is checked a second time right before its kill;
  * anything that cannot be read (tmux, /proc) keeps the pane;
  * nothing here ever raises: a failing kill is skipped, and so is a failing sweep.

BOSS_SWEEP_MIN_AGE (seconds) replaces MIN_AGE_S; the tests set it to 0. A value that
is not a number is ignored.
"""
import os
import subprocess
import time

SHELLS = frozenset(("bash", "zsh", "sh", "dash", "fish", "ksh"))
MIN_AGE_S = 60
FORMAT = "\t".join(["#{pane_id}", "#{pane_pid}", "#{pane_current_command}", "#{pane_dead}",
                     "#{session_id}", "#{?@worker_role,#{@worker_role},-}",
                     "#{?@boss_pane,#{@boss_pane},-}", "#{window_linked_sessions}"])


def min_age():
    try:
        return max(0.0, float(os.environ.get("BOSS_SWEEP_MIN_AGE", MIN_AGE_S)))
    except ValueError:
        return float(MIN_AGE_S)


class Tmux:
    """The real tmux server. `run` gives stdout, or None on any failure."""

    def __init__(self, timeout=2):
        self.timeout = timeout

    def run(self, args):
        try:
            r = subprocess.run(["tmux"] + args, capture_output=True, text=True, timeout=self.timeout)
        except (OSError, subprocess.SubprocessError):
            return None
        return r.stdout if r.returncode == 0 else None


class Proc:
    """What /proc says about a pane's shell. None / True answers mean "unknown": the pane stays."""

    def age(self, pid):
        """Seconds since process `pid` started, or None."""
        try:
            with open("/proc/%d/stat" % pid) as fh:
                start = int(fh.read().rsplit(")", 1)[1].split()[19])
            with open("/proc/stat") as fh:
                btime = next(int(l.split()[1]) for l in fh if l.startswith("btime "))
            return time.time() - (btime + start / os.sysconf("SC_CLK_TCK"))
        except (OSError, ValueError, IndexError, StopIteration):
            return None

    def has_child(self, pid):
        """True when a process has `pid` as its parent; True too when /proc cannot be read."""
        try:
            names = os.listdir("/proc")
        except OSError:
            return True
        for name in names:
            if not name.isdigit():
                continue
            try:
                with open("/proc/%s/stat" % name) as fh:
                    if int(fh.read().rsplit(")", 1)[1].split()[1]) == pid:
                        return True
            except (OSError, ValueError, IndexError):
                continue          # it ended while we looked
        return False


def _panes(tmux, session):
    raw = tmux.run(["list-panes", "-s", "-t", session, "-F", FORMAT])
    if raw is None:
        return None
    out = []
    for line in raw.splitlines():
        f = line.split("\t")
        if len(f) == 8 and f[0].startswith("%") and f[1].isdigit():
            out.append({"id": f[0], "pid": int(f[1]), "cmd": f[2], "dead": f[3] == "1",
                        "session": f[4], "role": "" if f[5] == "-" else f[5], "owner": "" if f[6] == "-" else f[6],
                        "linked": f[7]})
    return out


def _bare(panes, own_pane, proc, age_floor):
    """The panes of `panes` that run only an idle shell and hold no worker."""
    count = {}
    for p in panes:
        count[p["id"]] = count.get(p["id"], 0) + 1
    out = []
    for p in panes:
        if p["id"] == own_pane or count[p["id"]] != 1 or p["dead"] or p["role"]:
            continue
        if p["owner"] or p["linked"] != "1":           # a claimed worker's pane, or a window shared with another session
            continue
        if p["cmd"] not in SHELLS or p["pid"] <= 1:
            continue
        age = proc.age(p["pid"])
        if age is None or age < age_floor or proc.has_child(p["pid"]):
            continue
        out.append(p)
    return out


def sweep(tmux, own_pane, proc=None, age_floor=None):
    """Kill the bare-shell panes of the session `own_pane` is in; [(pane, session, reason)] killed."""
    proc = proc or Proc()
    age_floor = min_age() if age_floor is None else age_floor
    killed = []
    try:
        if not own_pane or not own_pane.startswith("%"):
            return killed
        session = (tmux.run(["display-message", "-p", "-t", own_pane, "#{session_id}"]) or "").strip()
        if not session.startswith("$"):
            return killed
        panes = _panes(tmux, session)
        if panes is None:
            return killed
        for p in _bare(panes, own_pane, proc, age_floor):
            again = _panes(tmux, session)                      # a second look, right before the kill
            if again is None or not _bare([q for q in again if q["id"] == p["id"]], own_pane, proc, age_floor):
                continue
            if tmux.run(["kill-pane", "-t", p["id"]]) is not None:
                killed.append((p["id"], session, "bare shell, no child process, no worker role"))
    except Exception:                  # a sweep never fails the hook
        pass
    return killed
