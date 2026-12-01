#!/usr/bin/env python3
"""What boss-lifecycle.sh asks about a background worker (`claude --bg`), and its ledger writes.

    track PANE                      the track of the boss session in PANE; exit 5 (and the pane) when a
                                    newer boss on that track has taken it over
    get JOB                         sid, track, owner, name, cwd, model, autocompact; exit 3 if no row
    state JOB                       sid, status ("gone" with no live record), pin, past-exit pin, turn over
    live SID                        pid and name of the live background session; exit 1 if there is none.
                                    The name is "-" while it is still Claude Code's own label
    sid JOB                         the session id of a job, from `claude agents --json --all` on stdin
    pid JOB                         its pid or "-", from the same list; exit 1 if the list cannot be read
    job NAME                        the job id of the ledger worker with that name; exit 3 if none, 4 if several
    who FROM                        job, name and track of the ledger worker a message came from. FROM is the
                                    `from` of the message (uds:<socket>), a session id or bg:<jobId>; never the
                                    `from-name`, which can be Claude Code's own label. Exit 3 if no worker
    add TRACK SID JOB NAME CWD MODEL AUTOCOMPACT
    remove TRACK SID

Output is one tab-separated line, "-" for an empty field. Which session a row stands for and who
owns it are fleet.py's rules; the ledger's place is boss_store's.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import boss_store  # noqa: E402
import fleet  # noqa: E402
import registry  # noqa: E402
import transcript  # noqa: E402


# The nameSource of a label Claude Code made up. "peer" (a `--name`) and "user" are names.
MACHINE_SOURCES = ("derived", "auto", "collision")


def sessions():
    return registry.live(boss_store.config_dir())


def seats():
    return fleet.view(fleet.Tmux(timeout=10), sessions())


def live(sid):
    return next((r for r in sessions() if r.get("kind") == "bg" and r.get("sessionId") == sid), None)


def row_of(job):
    return next(((t, r) for t, r in boss_store.bg_workers() if job and r["jobId"] == job), None)


def line(*fields):
    print("\t".join(str(f or "-").replace("\t", " ").replace("\n", " ") for f in fields))


def main(argv):
    cmd, args = argv[0], argv[1:]
    if cmd == "track":
        seat = fleet.seat_of(seats(), pane=args[0])
        track = boss_store.track_of((seat and seat.session or {}).get("sessionId") or "")
        if not track:
            return 1
        newest = fleet.track_boss(fleet.Tmux(timeout=10), sessions(), track)
        if newest and newest != args[0]:
            print(newest)
            return 5
        print(track)
    elif cmd == "get":
        found = row_of(args[0])
        if not found:
            return 3
        track, row = found
        seat = next((s for s in seats() if s.job == args[0] and not s.pane.id), None)
        cwd = row.get("cwd")
        if any(c in str(cwd) for c in "\t\n"):
            cwd = ""     # one line cannot carry it: the caller refuses, never looks for another folder
        line(row["sid"], track, seat.pane.owner if seat else "", row.get("name"), cwd,
             row.get("model"), row.get("autocompact"))
    elif cmd == "state":
        found = row_of(args[0])
        if not found:
            return 3
        sid = found[1]["sid"]
        rec = live(sid)
        t = registry.transcript_of(rec, boss_store.config_dir()) if rec else None
        recs = transcript.tail(t) if t else []
        line(sid, (rec.get("status") or "unknown") if rec else "gone", transcript.pin(recs),
             transcript.pin(recs, past_exit=True), "1" if transcript.turn_over(recs) else "0")
    elif cmd == "live":
        rec = live(args[0])
        if not rec:
            return 1
        line(rec.get("pid"), "" if rec.get("nameSource") in MACHINE_SOURCES else rec.get("name"),
             rec.get("messagingSocketPath"))
    elif cmd == "sid":
        found = next((a.get("sessionId") for a in json.load(sys.stdin) if a.get("id") == args[0]), None)
        if not found:
            return 1
        print(found)
    elif cmd == "pid":
        line(next((a.get("pid") for a in json.load(sys.stdin) if a.get("id") == args[0]), None))
    elif cmd == "job":
        want = args[0].casefold()
        # The roster shows the live name, whatever made it, else the one saved at spawn: type what it shows.
        # The saved name still finds a worker when no roster name matches.
        shown = {r.get("sessionId"): r.get("name") for r in sessions() if r.get("kind") == "bg"}   # one scan
        rows = [r for _, r in boss_store.bg_workers()]
        named = [r["jobId"] for r in rows if str(shown.get(r["sid"]) or r.get("name") or "").casefold() == want]
        if not named:
            named = [r["jobId"] for r in rows if str(r.get("name") or "").casefold() == want]
        if not named:
            return 3
        if len(named) > 1:
            return 4
        print(named[0])
    elif cmd == "who":
        sender = args[0]
        sock = sender[len("uds:"):] if sender.startswith("uds:") else None
        # Every peer record, ended sessions too: a worker may send and exit before the boss reads it. Claude
        # deletes the record when the worker stops (2.1.330), so the row keeps the socket from spawn.
        sid_by_socket = next((r.get("sessionId") for r in registry.records(boss_store.config_dir())
                              if r.get("kind") == "bg" and sock and r.get("messagingSocketPath") == sock), None)
        rows = boss_store.bg_workers()
        found = next(((t, r) for t, r in rows
                      if sender in (r["sid"], "bg:" + r["jobId"]) or sid_by_socket == r["sid"]), None)
        if not found and sock:      # no peer record names the sender: the socket saved at spawn, last
            found = next(((t, r) for t, r in rows if r.get("socket") == sock), None)
        if not found:
            return 3
        line(found[1]["jobId"], found[1].get("name"), found[0])
    elif cmd == "add":
        track, sid, job, name, cwd, model, autocompact = args[:7]
        socket = args[7] if len(args) > 7 and args[7] != "-" else ""
        row = {"sid": sid, "jobId": job, "name": name, "cwd": cwd, "model": model, "role": "worker",
               "spawned_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        if autocompact:
            row["autocompact"] = autocompact
        if socket:
            row["socket"] = socket
        boss_store.bg_add(track, row)
    elif cmd == "remove":
        boss_store.bg_remove(args[0], args[1])
    else:
        print("usage: boss_bg.py track|get|state|live|sid|pid|job|who|add|remove ...", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
