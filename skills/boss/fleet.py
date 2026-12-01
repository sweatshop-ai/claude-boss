#!/usr/bin/env python3
"""The fleet view: which seat runs which Claude session, and who owns it.

A seat is a tmux pane, or a background worker (`claude --bg`), which has none.

One module answers this for boss-pulse, boss-panes and boss-lifecycle, so they
cannot disagree. Two rules live here and nowhere else:

  which session   the live session whose registry record names the pane
                  (`tmux: "<session>:@<window>.%<pane>"`, written by Claude Code)
  who owns it     the pane's `@boss_pane` stamp, set by the boss that claimed it

Both assume one tmux server for each config directory: a record names its pane by
`%N` alone. A server that does not answer is an unknown fleet, background workers
included.

For a background worker, the ledger `pm/<track>.bg-workers` replaces both: its
session is the live `kind: "bg"` record with the row's sid, and its owner is the
pane of the boss marked with that track.

tmux sits behind an adapter: `Tmux` talks to the real server, `MemoryTmux`
holds panes in a list for tests.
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
                     _opt("@worker_name"), _opt("@worker_role")])

STAMP = "@boss_pane"
CONCIERGE = "concierge"
QUESTION = "input needed"    # what the registry's waitingFor says for a question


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
            if len(f) != 7 or not f[0].startswith("%"):
                continue
            out.append(Pane(*["" if v == "-" else v for v in f]))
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


def _by_pane(sessions):
    by_pane = {}
    for r in sessions:
        # A background session has no pane, but can inherit TMUX_PANE from whatever
        # started its daemon.
        p = "" if r.get("kind") == "bg" else pane_of(r)
        if p:
            by_pane.setdefault(p, []).append(r)
    return by_pane


def track_boss(tmux, sessions, track, cfg=None):
    """The pane of the youngest boss on a track, "" when none runs: the one the fleet gives its workers to."""
    sessions = list(sessions)
    by_pane = _by_pane(sessions)
    there = {p.id: by_pane[p.id] for p in tmux.panes() if p.id in by_pane}
    return max(_boss_panes(there, cfg).get(track, [(0, "")]))[1]


def view(tmux, sessions, cfg=None):
    """Every pane with the session running in it, then every background worker."""
    sessions = list(sessions)
    by_pane = _by_pane(sessions)
    seats = []
    panes = tmux.panes()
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
    """The seats a boss dispatches tickets to: all it owns but its concierge."""
    return [s for s in owned(seats, boss_pane) if s.pane.role != CONCIERGE]


def concierge_of(seats, boss_pane, blocked=False):
    """The seat of the live session holding this boss's questions, or None.

    A concierge on a permission or trust prompt holds nothing and hears nothing,
    so the guard and the pulse skip it. `blocked=True` counts it anyway, for the
    one caller that asks whether a concierge exists: spawn must not start a second.
    """
    for s in owned(seats, boss_pane):
        if s.pane.role != CONCIERGE or not s.session:
            continue
        if blocked or (s.session.get("waitingFor") or QUESTION) == QUESTION:
            return s
    return None


def seat_of(seats, pane=None, sid=None):
    """The seat of a pane id or of a session id, or None."""
    for s in seats:
        if pane and s.pane.id == pane:
            return s
        if sid is not None and any(r.get("sessionId") == sid for r in [s.session or {}] + s.others):
            return s
    return None
