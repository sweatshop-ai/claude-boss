#!/usr/bin/env python3
"""What boss-lifecycle.sh asks about a background worker (`claude --bg`), and its ledger writes.

    track PANE                      the track of the boss session in PANE
    get JOB                         sid, track, owner, name, cwd, model, autocompact; exit 3 if no row
    state JOB                       sid, status ("gone" with no live record), pin, past-exit pin, turn over
    live SID                        pid and name of the live background session; exit 1 if there is none.
                                    The name is "-" while it is still Claude Code's own label
    sid JOB                         the session id of a job, from `claude agents --json --all` on stdin
    pid JOB                         its pid or "-", from the same list; exit 1 if the list cannot be read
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
        print(track)
    elif cmd == "get":
        found = row_of(args[0])
        if not found:
            return 3
        track, row = found
        seat = next((s for s in seats() if s.job == args[0] and not s.pane.id), None)
        line(row["sid"], track, seat.pane.owner if seat else "", row.get("name"), row.get("cwd"),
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
        line(rec.get("pid"), "" if rec.get("nameSource") in MACHINE_SOURCES else rec.get("name"))
    elif cmd == "sid":
        found = next((a.get("sessionId") for a in json.load(sys.stdin) if a.get("id") == args[0]), None)
        if not found:
            return 1
        print(found)
    elif cmd == "pid":
        line(next((a.get("pid") for a in json.load(sys.stdin) if a.get("id") == args[0]), None))
    elif cmd == "add":
        track, sid, job, name, cwd, model, autocompact = args
        row = {"sid": sid, "jobId": job, "name": name, "cwd": cwd, "model": model, "role": "worker",
               "spawned_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        if autocompact:
            row["autocompact"] = autocompact
        boss_store.bg_add(track, row)
    elif cmd == "remove":
        boss_store.bg_remove(args[0], args[1])
    else:
        print("usage: boss_bg.py track|get|state|live|sid|pid|add|remove ...", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
