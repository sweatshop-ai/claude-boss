#!/usr/bin/env python3
"""The fleet view: which seat runs which Claude session, and who owns it.

A seat is a tmux pane, or a background worker (`claude --bg`), which has none.

One module answers this for boss-pulse, boss-panes and boss-lifecycle, so they
cannot disagree. Two rules live here and nowhere else:

  which session   the live session whose registry record names the pane
                  (`tmux: "<session>:@<window>.%<pane>"`, written by Claude Code)
  who owns it     the pane's `@boss_pane` stamp, set by the boss that claimed it

A record names its pane `session:@window.%N`; a pane takes a record only when the whole
address matches, so a second tmux server on the same config directory is told apart
unless it repeats the session name, window id and pane id alike. A server that does
not answer is an unknown fleet, background workers included, on purpose: a list of
them alone would read as the whole fleet, and a park on a pane worker's name would
count that worker as ended.

For a background worker, the ledger `pm/<track>.bg-workers` replaces both: its
session is the live `kind: "bg"` record with the row's sid, and its owner is the
pane of the boss marked with that track.

tmux sits behind an adapter: `Tmux` talks to the real server, `MemoryTmux`
holds panes in a list for tests. A background worker never goes through it: its seat comes
from the ledger, and the watch reads its screen with `claude logs`.
"""
import subprocess
import time
from dataclasses import dataclass, field

import boss_store


@dataclass
class Pane:
    id: str
    coord: str = ""
    owner: str = ""
    command: str = ""
    path: str = ""
    mirror: str = ""
    role: str = ""
    key: str = ""       # "<session>:@<window>.%<pane>", the address a session record holds
    pid: int = 0        # the pane's own process; a session of the pane runs under it


@dataclass
class Seat:
    """One pane and the session running in it, if any.

    A background worker's seat has a `job` (its jobId, empty when the ledger's is
    not a plain word: then `refused` holds the ledger lines to put right) and a pane with no id
    and no coordinate; the pane only holds what the ledger says of it. With no
    live record the session is None and the pane's command reads "gone".

    `others` holds further live sessions that name the same pane, youngest
    last. A claude started from inside a pane (a tool call, a nested shell)
    inherits its TMUX_PANE, so its record names that pane too. The oldest is
    the pane's own session; the rest are flagged, never silently dropped.
    """
    pane: Pane
    session: dict = None
    others: list = field(default_factory=list)
    job: str = ""
    refused: tuple = ()
    track: str = ""         # the ledger of a background worker

    def flags(self):
        return (["refused-id"] if self.refused else []) + (["shared-pane"] if self.others else [])

    def explain(self):
        """Why this seat is flagged, in words a boss can act on; "" if it is not."""
        if self.refused:
            return ("refused-id: the job id on ledger line %s is not a plain word, so this worker is "
                    "listed, counted and reached by its name, but no command or park takes its id."
                    % ", ".join(map(str, self.refused)))
        if not self.others:
            return ""
        also = "; ".join(_who(r) for r in self.others)
        return ("shared-pane: %d live sessions name pane %s. This row is %s, the oldest, "
                "which is the pane's own session. Also there: %s, started from inside it. "
                "A headless `claude -p` from a tool call leaves the keyboard to %s; an "
                "interactive claude in a nested shell takes it, and then keystrokes "
                "(retire, restart) reach the youngest. Look at the pane before sending "
                "keys; SendMessage reaches each by name."
                % (1 + len(self.others), self.pane.id, _who(self.session), also,
                   _name(self.session)))


def _opt(name):
    # `IFS=$'\t' read` in bash collapses runs of tabs, and an empty field would
    # shift every later one left, so an unset option prints "-" instead.
    return "#{?%s,#{%s},-}" % (name, name)


# The one tmux format. Field order matches Pane.
FORMAT = "\t".join(["#{pane_id}", "#{session_name}:#{window_index}.#{pane_index}",
                     _opt("@boss_pane"), "#{pane_current_command}", "#{pane_current_path}",
                     _opt("@worker_name"), _opt("@worker_role"),
                     "#{session_name}:#{window_id}.#{pane_id}", "#{pane_pid}"])

STAMP = "@boss_pane"
CONCIERGE = "concierge"      # a role tmux kept across the upgrade that retired it: no new pane gets it


class TmuxUnavailable(Exception):
    """tmux did not answer: no server, a timeout, or no binary. Not an empty fleet."""


class Tmux:
    """The real tmux server."""

    def __init__(self, timeout=3):
        self.timeout = timeout

    def _run(self, args):
        try:
            r = subprocess.run(["tmux"] + args, capture_output=True, text=True, timeout=self.timeout)
        except (OSError, subprocess.SubprocessError):
            return None
        return r.stdout if r.returncode == 0 else None

    def panes(self):
        raw = self._run(["list-panes", "-a", "-F", FORMAT])
        if raw is None:
            raise TmuxUnavailable("tmux list-panes failed")
        out = []
        for line in raw.splitlines():
            f = line.split("\t")
            if len(f) not in (7, 8, 9) or not f[0].startswith("%"):
                continue
            out.append(Pane(*["" if v == "-" else v for v in f[:8]],
                            pid=int(f[8]) if len(f) == 9 and f[8].isdigit() else 0))
        return out

    def stamp(self, pane, boss):
        """True when tmux took the stamp."""
        return self._run(["set-option", "-p", "-t", pane, STAMP, boss]) is not None


class MemoryTmux:
    def __init__(self, panes):
        self._panes = list(panes)

    def panes(self):
        return list(self._panes)

    def stamp(self, pane, boss):
        for p in self._panes:
            if p.id == pane:
                p.owner = boss
                return True
        return False


def pane_of(rec):
    """The `%N` pane id a session record names, or ""."""
    tm = (rec or {}).get("tmux") or ""
    return tm.rsplit(".", 1)[-1] if "%" in tm else ""


def _name(r):
    return r.get("name") or r.get("sessionId") or "?"


def _who(r):
    started = r.get("startedAt")
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime(started / 1000)) if started else "?"
    return "%s (%s, started %s)" % (_name(r), r.get("sessionId") or "-", when)


def _boss_panes(by_pane, cfg):
    """{track: [(startedAt, pane)]} for every pane that runs a boss."""
    boss_panes = {}
    for pane, here in by_pane.items():
        for r in here:
            track = boss_store.track_of(r.get("sessionId") or "", cfg)
            if track:
                boss_panes.setdefault(track, []).append((r.get("startedAt") or 0, pane))
    return boss_panes


def _background(rows, sessions, by_pane, cfg):
    """One seat for each ledger row `(track, row)`."""
    if not rows:
        return []
    live = {r.get("sessionId"): r for r in sessions if r.get("kind") == "bg"}
    # Youngest last, so it wins: a boss that took a track over from one still running.
    boss_panes = _boss_panes(by_pane, cfg)
    seats = []
    for track, row in rows:
        name = str(row.get("name") or "")
        rec = live.get(row["sid"])
        if rec and name and not rec.get("name"):
            rec = dict(rec, name=name)
        pane = Pane("", owner=max(boss_panes.get(track, [(0, "")]))[1],
                    command="bg" if rec else "gone", path=str(row.get("cwd") or ""),
                    mirror=name, role=str(row.get("role") or ""))
        seats.append(Seat(pane, rec, job=row["jobId"], refused=tuple(row.get("lines") or ()), track=track))
    return seats


def _under(pid, root):
    """True when process `pid` is `root` or runs below it."""
    for _ in range(64):
        if pid == root:
            return True
        if pid <= 1:
            return False
        try:
            with open("/proc/%d/stat" % pid) as fh:
                pid = int(fh.read().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            return False
    return False


def _by_pane(sessions, panes=()):
    """{pane id: records}, a record counting for a pane when it names one of the pane's
    addresses (a window linked into two sessions lists one pane twice) or runs below the pane's
    process (a renamed session or a moved window changes the address, not the process)."""
    keys, pids = {}, {}
    for p in panes:
        if p.key:
            keys.setdefault(p.id, set()).add(p.key)
            pids.setdefault(p.id, set()).add(p.pid)
    by_pane = {}
    for r in sessions:
        # A background session has no pane, but can inherit TMUX_PANE from whatever
        # started its daemon.
        p = "" if r.get("kind") == "bg" else pane_of(r)
        if p and (p not in keys or r.get("tmux") in keys[p]
                  or any(q and _under(r.get("pid") or 0, q) for q in pids[p])):
            by_pane.setdefault(p, []).append(r)
    return by_pane


def track_boss(tmux, sessions, track, cfg=None):
    """The pane of the youngest boss on a track, "" when none runs: the one the fleet gives its workers to."""
    sessions = list(sessions)
    panes = tmux.panes()
    by_pane = _by_pane(sessions, panes)
    there = {p.id: by_pane[p.id] for p in panes if p.id in by_pane}
    return max(_boss_panes(there, cfg).get(track, [(0, "")]))[1]


def view(tmux, sessions, cfg=None):
    """Every pane with the session running in it, then every background worker."""
    sessions = list(sessions)
    panes = tmux.panes()
    by_pane = _by_pane(sessions, panes)
    seats = []
    for p in panes:
        here = sorted(by_pane.get(p.id, []), key=lambda r: r.get("startedAt") or 0)
        seats.append(Seat(p, here[0] if here else None, here[1:]))
    there = {p.id: by_pane[p.id] for p in panes if p.id in by_pane}
    return seats + _background(boss_store.bg_workers(cfg), sessions, there, cfg)


def owned(seats, boss_pane):
    """The seats a boss stamped, its own pane left out."""
    if not boss_pane:
        return []
    return [s for s in seats if s.pane.owner == boss_pane and s.pane.id != boss_pane]


def workers(seats, boss_pane):
    """The seats a boss dispatches tickets to: all it owns but a pane that still carries the retired concierge role."""
    return [s for s in owned(seats, boss_pane) if s.pane.role != CONCIERGE]


def seat_of(seats, pane=None, sid=None):
    """The seat of a pane id or of a session id, or None."""
    for s in seats:
        if pane and s.pane.id == pane:
            return s
        if sid is not None and any(r.get("sessionId") == sid for r in [s.session or {}] + s.others):
            return s
    return None
