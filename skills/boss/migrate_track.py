#!/usr/bin/env python3
"""The mechanical part of moving a track to the new goal page form. Run once per track.

    migrate_track.py TRACK [--pm DIR] [--dry-run]

It does four things and sorts no prose:

- adds `Priority: Next` under the goal page's status, if the page has no `Priority:`;
- if the goal page has no `## State`, adds one and moves the tracker's newest `- STATE ...`
  wrap-up line into it;
- puts the q id first on an open blocker line that has a ladder marker and one q id further in;
- removes `## Pending ...` headings with nothing under them.

It handles the plain shape only. Anything else is left as it is and reported as
`skipped <track>: <reason>`, for a person. A second run changes nothing. Every tracker line it
leaves to be sorted is printed as `left: ...`.
"""
import argparse
import contextlib
import difflib
import fcntl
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
QUOTED_BLOCKERS = re.compile(r"(?im)^\s*>.*open\s+blockers")
FENCE_LINE = re.compile(r"(?m)^\s*(```|~~~)")
WAIT_SECONDS = 10


class Refused(Exception):
    pass


def check_goal(text):
    """Refuses unless the status is plain to see and a line added at the end would show."""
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
    if HIDES.search(text):
        raise Refused("tracker: has a fence or a comment")
    if QUOTED_BLOCKERS.search(text):
        raise Refused("tracker: has a quoted Open blockers heading")


def state_block(lines):
    """(start, end) of the newest state line under `## Open blockers` and the indented lines
    under it, or None. Newest is the latest date on the line, then the later line. A ladder
    marker in the newest keeps it there, and no older one passes for the state."""
    inside = set(tracker.blocker_indices(lines))
    found = [i for i in sorted(inside) if STATE_LINE.match(lines[i])]
    if not found:
        return None

    def when(i):
        m = DATE.search(lines[i])
        return (m[0] if m else "", i)

    start = max(found, key=when)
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
        marker = tracker.scan_marker(line)
    except tracker.MarkerError:
        return line
    if not bullet or not marker:
        return line
    rest = bullet[1]
    if frontier.OPENING_REF.match(rest) or frontier.WRITTEN.match(rest) or frontier.cleared(line):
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


def new_goal(text, state, today):
    after_status = check_goal(text)
    lines = text.splitlines()
    if not any(map(STATE_HEAD.match, lines)):
        while lines and not lines[-1].strip():
            lines.pop()
        lines += ["", "## State", "",
                  *(state or [f"- STATE LINE {today} No wrap-up line to start from."])]
    if not any(map(PRIORITY.match, lines)):
        lines[after_status:after_status] = ["", "Priority: Next"]
    return _join(lines, text)


def check_lines(old_goal, goal, old_track, track, state, renamed, dropped):
    """Every input line is in the output or named as removed; a removed line is a blank, an
    empty Pending heading, or a state line that is on the goal page now."""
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
    end = "\r\n" if "\r\n" in was else "\n"
    return end.join(lines) + (end if was.endswith("\n") else "")


def read(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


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


def migrate(pm, name, dry_run, today):
    """Returns (diff, notes). Writes unless `dry_run`."""
    if ".archive" in name or "/" in name:
        raise Refused("not a live track name")
    goal, track = pm / f"{name}.goal.md", pm / f"{name}.md"
    if not goal.is_file():
        raise Refused("no goal page")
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
    page = new_goal(old_goal, state, today)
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


@contextlib.contextmanager
def _lock(path):
    """The lock `tracker.update` takes, for the goal page, held across both writes."""
    deadline = time.monotonic() + WAIT_SECONDS
    with open(tracker.lock_path(path), "a") as fh:
        while True:
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise Refused(f"{path.name}: lock held past the deadline") from None
                time.sleep(0.01)
        yield


def _put(path, text):
    """`text` into `path` by a temp file and a rename."""
    mode = path.stat().st_mode & 0o7777
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".boss-tracker-")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as fh:
            fh.write(text)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _apply(goal, old_goal, page, track, old_track, new_track):
    """Goal page first, then the tracker; if the tracker is not renamed into place, the goal
    page goes back to what it was."""
    written = []

    def write_goal():
        if read(goal) != old_goal:
            raise Refused(f"{goal.name}: changed while this ran; run it again")
        if page != old_goal:
            _put(goal, page)
            written.append(True)

    def checked(text):
        if text != old_track:
            raise Refused(f"{track.name}: changed while this ran; run it again")
        return new_track

    with _lock(goal):
        if old_track is None or new_track == old_track:
            write_goal()
            return
        result = None
        try:
            result = tracker.update(track, checked, time.monotonic() + WAIT_SECONDS,
                                    before_rename=write_goal)
        finally:
            if result != "done" and written:
                _put(goal, old_goal)
        if result != "done":
            raise Refused(f"{track.name}: {result}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("track")
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    parser.add_argument("--pm", type=Path, default=config / "pm")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        diff, notes = migrate(args.pm, args.track, args.dry_run, date.today().isoformat())
    except (Refused, OSError, UnicodeDecodeError) as error:
        print(f"skipped {args.track}: {error}")
        return 1
    print("\n".join(diff) if diff else "no change")
    for note in notes:
        print(note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
