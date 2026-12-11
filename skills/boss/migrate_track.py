#!/usr/bin/env python3
"""The mechanical part of moving a track to the new goal page form. Run once per track.

    migrate_track.py TRACK [--now] [--pm DIR] [--dry-run]

Adds `Priority: Next` (`Now` with --now) under the status; adds `## State` with the tracker's newest `- STATE ...`
wrap-up line, if the page has none; puts the q id first on a blocker line with a ladder marker;
removes empty `## Pending ...` headings. It handles the plain shape only: anything else is left
as it is and reported as `skipped <track>: <reason>`. Tracker lines still to sort print `left:`.
"""
import argparse
import difflib
import hashlib
import os
import re
import sys
import tempfile
import time
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "hand-to-boss"))
sys.dont_write_bytecode = True  # a dry run leaves nothing behind
import frontier  # noqa: E402  what an accepted blocker line is lives there
import tracker  # noqa: E402

STATUS = re.compile(r"^_?\**Status:\**[ \t]*([A-Za-z]+)")
ANY_STATUS = re.compile(r"^[\W_]*Status(?![A-Za-z])", re.IGNORECASE)
PRIORITY = re.compile(r"^_?\**Priority:")
STATE_HEAD = re.compile(r"##\s+State\b")
STATE_LINE = re.compile(r"^[-*] +\**STATE\b")
DATE = re.compile(r"\d{4}-\d\d-\d\d")
QID = re.compile(r"\bq\d+\b")
HIDES = re.compile(r"<!--|```|~~~")
ODD = re.compile(r"````|~~~|[\r\v\f\x1c-\x1e\x85\u2028\u2029]|\A---[ \t]*\n")  # shapes no rule below reads right
QUOTED_BLOCKERS = re.compile(r"(?im)^\s*>.*open\s+blockers")
FENCE_LINE = re.compile(r"(?m)^\s*(```|~~~)")
WAIT_SECONDS = 10


class Refused(Exception):
    pass


def check_goal(text):
    """Refuses unless the status is plain to see and a line added at the end would show."""
    if ODD.search(text):
        raise Refused("goal page: a long or ~~~ fence, front matter or a carriage return")
    lines = text.splitlines()
    i = next((i for i, line in enumerate(lines) if ANY_STATUS.match(line)), None)
    found = None if i is None else STATUS.match(lines[i])
    if not found:
        raise Refused("no readable Status line")
    if found[1].upper() not in ("OPEN", "PAUSED"):
        raise Refused(f"status is {found[1]}, not OPEN or PAUSED")
    end = i + 1
    while end < len(lines) and lines[end].strip() and not lines[end].startswith("#"):
        end += 1
    if any(map(HIDES.search, lines[:end])):
        raise Refused("a comment or a fence at or above the status")
    if len(FENCE_LINE.findall(text)) % 2 or text.rfind("<!--") > text.rfind("-->"):
        raise Refused("goal page: a fence or a comment is never closed")
    return end


def check_tracker(text):
    if ODD.search(text) or HIDES.search(text):
        raise Refused("tracker: has a fence, a comment, front matter or a carriage return")
    if QUOTED_BLOCKERS.search(text):
        raise Refused("tracker: has a quoted Open blockers heading")


def state_block(lines):
    """(start, end) of the newest `- STATE` block under `## Open blockers` (latest date, then
    later line), or None. A ladder marker in the newest keeps it, and no older one moves."""
    inside = set(tracker.blocker_indices(lines))
    found = [i for i in sorted(inside) if STATE_LINE.match(lines[i])]
    if not found:
        return None

    start = max(found, key=lambda i: ((DATE.findall(lines[i]) or [""])[0], i))
    end = i = start + 1
    while i in inside and (not lines[i].strip() or lines[i].startswith((" ", "\t"))):
        i += 1
        if lines[i - 1].strip():
            end = i
    return None if any(map(tracker.has_marker, lines[start:end])) else (start, end)


def lead_with_qid(line):
    """The blocker line with its q id first, or the line as it was."""
    bullet = frontier.BLOCKER_BULLET.match(line)
    try:
        marker = bullet and tracker.scan_marker(line)
    except tracker.MarkerError:
        return line
    rest = bullet and bullet[1]
    if not marker or frontier.OPENING_REF.match(rest) or frontier.WRITTEN.match(rest) or frontier.cleared(line):
        return line
    ids = set(QID.findall(line.replace(marker[0], "")))
    if len(ids) != 1:
        return line
    return f"{line[:bullet.start(1)]}{ids.pop()} {rest}"


def empty_pending(lines):
    """The indices of the `## Pending` headings with nothing under them, and their blanks."""
    heads = [i for i, _ in tracker._headings("\n".join(lines))]
    gone = set()
    for i in heads:
        end = next((h for h in heads if h > i), len(lines))
        if re.match(r"##\s+Pending\b", lines[i]) and not any(x.strip() for x in lines[i + 1:end]):
            gone.update(range(i, end))
    return gone


def new_tracker(text, take_state):
    """(new text, state lines taken out, {line as it is now: as it was}, lines removed)."""
    lines = text.splitlines()
    block = state_block(lines) if take_state else None
    state = lines[block[0]:block[1]] if block else []
    if block:
        del lines[block[0]:block[1]]
    renamed = {}
    for i in tracker.blocker_indices(lines):
        new = lead_with_qid(lines[i])
        if new != lines[i]:
            renamed[new] = lines[i]
            lines[i] = new
    gone = empty_pending(lines)
    dropped = [lines[i] for i in sorted(gone)]
    lines = [line for i, line in enumerate(lines) if i not in gone]
    return _join(lines, text), state, renamed, dropped


def new_goal(text, state, today, priority):
    after_status = check_goal(text)
    lines = text.splitlines()
    if not any(map(STATE_HEAD.match, lines)):
        while lines and not lines[-1].strip():
            lines.pop()
        lines += ["", "## State", "",
                  *(state or [f"- STATE LINE {today} No wrap-up line to start from."])]
    if not any(map(PRIORITY.match, lines)):
        lines[after_status:after_status] = ["", f"Priority: {priority}"]
    return _join(lines, text)


def check_lines(old_goal, goal, old_track, track, state, renamed, dropped):
    """Every input line is in the output or removed: a blank, an empty Pending, a moved state."""
    added = Counter(goal.splitlines()) - Counter(old_goal.splitlines())
    lost = Counter(old_goal.splitlines()) - Counter(goal.splitlines())
    if lost or Counter(state) - added:
        raise Refused("line check: the goal page would lose a line")
    kept = Counter(renamed.get(line, line) for line in track.splitlines())
    if kept + Counter(state) + Counter(dropped) != Counter(old_track.splitlines()):
        raise Refused("line check: the tracker would lose or gain a line")
    if any(line.strip() and not re.match(r"##\s+Pending\b", line) for line in dropped):
        raise Refused("line check: a line that is not an empty Pending heading would go")


def _join(lines, was):
    return "\n".join(lines) + ("\n" if was.endswith("\n") else "")


def read(path):
    return path.read_bytes().decode()


def left_over(text):
    """What the new tracker still holds for a person to sort."""
    lines = text.splitlines()
    out, under, previous = [], False, None
    for i in tracker.blocker_indices(lines):
        if previous != i - 1:
            under = False
        previous = i
        line = lines[i]
        if not line.strip() or (under and line.startswith((" ", "\t"))):
            continue
        bullet = frontier.BLOCKER_BULLET.match(line)
        if frontier.NO_BLOCKER.match(bullet[1] if bullet else line):
            under = True
            continue
        under = bool(bullet) and bool(
            frontier.OPENING_REF.match(bullet[1]) or frontier.WRITTEN.match(bullet[1])
            or frontier.cleared(line))
        if not under:
            out.append(f"left: tracker line {i + 1}: {line.strip()[:100]}")
    out += [f"left: tracker line {i + 1}: {line[:100]}" for i, line in enumerate(lines)
            if re.match(r"##\s+Pending\b", line)]
    return out


def migrate(pm, name, dry_run, today, priority="Next"):
    """Returns (diff, notes). Writes unless `dry_run`."""
    goal, track = pm / f"{name}.goal.md", pm / f"{name}.md"
    if ".archive" in name or "/" in name or not goal.is_file():
        raise Refused("no goal page of a live track")
    for path in (goal, track):
        if path.is_symlink():
            raise Refused(f"{path.name}: is a symbolic link")
    old_goal = read(goal)
    check_goal(old_goal)
    old_track = read(track) if track.is_file() else None

    state, renamed, dropped, new_track = [], {}, [], None
    if old_track is not None:
        check_tracker(old_track)
        has_state = any(map(STATE_HEAD.match, old_goal.splitlines()))
        new_track, state, renamed, dropped = new_tracker(old_track, not has_state)
    page = new_goal(old_goal, state, today, priority)
    check_lines(old_goal, page, old_track or "", new_track or "", state, renamed, dropped)

    diff = []
    for path, old, new in ((goal, old_goal, page), (track, old_track, new_track)):
        if old is not None and old != new:
            diff += difflib.unified_diff(old.splitlines(), new.splitlines(),
                                         str(path), str(path), lineterm="")
    notes = left_over(new_track) if new_track is not None else ["left: no tracker file"]
    if not dry_run:
        _apply(goal, old_goal, page, track, old_track, new_track)
    return diff, notes


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _recheck(path, sha):
    if _sha(path.read_bytes()) != sha:
        raise Refused(f"changed during migration: {path.name}")


def _put(path, text, sha):
    """`text` into `path` by a temp file and a rename, if `path` still has `sha`."""
    mode = path.stat().st_mode & 0o7777
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".boss-tracker-")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as fh:
            fh.write(text)
        os.chmod(tmp, mode)
        _recheck(path, sha)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _apply(goal, old_goal, page, track, old_track, new_track):
    """Goal page, then tracker, each rechecked before its rename; the goal page goes back
    if the tracker is not renamed."""
    was = _sha(old_goal.encode())
    written = []

    def write_goal():
        if page == old_goal:
            return _recheck(goal, was)
        _put(goal, page, was)
        written.append(True)

    if old_track is None or new_track == old_track:
        write_goal()
        return
    sha = _sha(old_track.encode())

    def before_rename():
        write_goal()
        _recheck(track, sha)

    def checked(_):
        _recheck(track, sha)
        return new_track

    result = None
    try:
        result = tracker.update(track, checked, time.monotonic() + WAIT_SECONDS,
                                before_rename=before_rename)
    finally:
        if result != "done" and written:
            _put(goal, old_goal, _sha(page.encode()))
    if result != "done":
        raise Refused(f"{track.name}: {result}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("track")
    parser.add_argument("--now", action="store_true")
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    parser.add_argument("--pm", type=Path, default=config / "pm")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        diff, notes = migrate(args.pm, args.track, args.dry_run, date.today().isoformat(),
                              "Now" if args.now else "Next")
    except (Refused, OSError, UnicodeDecodeError) as error:
        print(f"skipped {args.track}: {error}")
        return 1
    print("\n".join([*(diff or ["no change"]), *notes]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
