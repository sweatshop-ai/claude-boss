#!/usr/bin/env python3
"""The mechanical part of moving a track to the new goal page form. Run once per track.

    migrate_track.py TRACK [--pm DIR] [--dry-run]

It does four things and sorts no prose:

- adds `Priority: Next` under the goal page's status, if the page has no `Priority:`;
- moves the tracker's newest `- STATE ...` wrap-up line into the goal page's `## State`;
- puts the q id first on an open blocker line that has a ladder marker and one q id further in;
- removes `## Pending ...` headings with nothing under them.

Only a goal page whose status is OPEN or PAUSED is touched. A second run changes nothing.
Every line it leaves for a person is printed as `left: ...`.
"""
import argparse
import difflib
import re
import sys
import time
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "hand-to-boss"))
import frontier  # noqa: E402  what an accepted blocker line is lives there
import tracker  # noqa: E402

STATUS = re.compile(r"^_?\**Status:\**[ \t]*([A-Za-z]+)")
PRIORITY = re.compile(r"(?m)^_?\**Priority:")
STATE_LINE = re.compile(r"^[-*] +\**STATE\b")
DATE = re.compile(r"\d{4}-\d\d-\d\d")
QID = re.compile(r"\bq\d+\b")
WAIT_SECONDS = 10


class Refused(Exception):
    pass


def status_index(lines):
    for i, line in enumerate(lines):
        if STATUS.match(line):
            return i
    return None


def check_open(text, name):
    lines = text.splitlines()
    i = status_index(lines)
    if i is None:
        raise Refused(f"{name}: no Status line")
    word = STATUS.match(lines[i])[1].upper()
    if word not in ("OPEN", "PAUSED"):
        raise Refused(f"{name}: status is {word}, not OPEN or PAUSED")


def state_block(lines):
    """(start, end) of the newest state line and its indented lines, or None. Newest is the
    latest date on the line, then the later line. A line with a ladder marker stays: the
    ladder reads it where it is."""
    found = [i for i, line in enumerate(lines)
             if STATE_LINE.match(line) and not tracker.has_marker(line)]
    if not found:
        return None

    def when(i):
        m = DATE.search(lines[i])
        return (m[0] if m else "", i)

    start = max(found, key=when)
    end = start + 1
    while end < len(lines) and lines[end].startswith((" ", "\t")) and lines[end].strip():
        end += 1
    return start, end


def lead_with_qid(line):
    """The blocker line with its q id first, or the line as it was."""
    bullet = frontier.BLOCKER_BULLET.match(line)
    if not bullet or not tracker.has_marker(line):
        return line
    rest = bullet[1]
    if frontier.OPENING_REF.match(rest) or frontier.WRITTEN.match(rest) or frontier.cleared(line):
        return line
    ids = set(QID.findall(line))
    if len(ids) != 1:
        return line
    return f"{line[:bullet.start(1)]}{ids.pop()} {rest}"


def drop_empty_pending(lines):
    heads = [i for i, _ in tracker._headings("\n".join(lines))]
    gone = set()
    for i in heads:
        if not re.match(r"##\s+Pending\b", lines[i]):
            continue
        end = next((h for h in heads if h > i), len(lines))
        if not any(line.strip() for line in lines[i + 1:end]):
            gone.update(range(i, end))
    return [line for i, line in enumerate(lines) if i not in gone]


def has_state(goal):
    lines = goal.splitlines()
    heads = [i for i, _ in tracker._headings("\n".join(lines))]
    head = next((i for i in heads if re.match(r"##\s+State\s*$", lines[i])), None)
    if head is None:
        return False
    end = next((h for h in heads if h > head), len(lines))
    return any(STATE_LINE.match(line) for line in lines[head + 1:end])


def new_tracker(text, goal):
    """(the new tracker, the state lines taken out of it). A goal page that already has a state
    line takes no other: only a line already on it, after a run that stopped halfway, goes."""
    lines = text.splitlines()
    block = state_block(lines)
    state = []
    if block and (not has_state(goal) or "\n".join(lines[block[0]:block[1]]) in "\n".join(goal.splitlines())):
        state = lines[block[0]:block[1]]
        del lines[block[0]:block[1]]
    for i in tracker.blocker_indices(lines):
        lines[i] = lead_with_qid(lines[i])
    lines = drop_empty_pending(lines)
    return _join(lines, text), state


def new_goal(text, state, today):
    lines = text.splitlines()
    if not PRIORITY.search(text):
        i = status_index(lines) + 1
        while i < len(lines) and lines[i].strip() and not lines[i].startswith("#"):
            i += 1
        lines[i:i] = ["", "Priority: Next"]

    heads = [i for i, _ in tracker._headings("\n".join(lines))]
    head = next((i for i in heads if re.match(r"##\s+State\s*$", lines[i])), None)
    if head is None:
        while lines and not lines[-1].strip():
            lines.pop()
        lines += ["", "## State", ""]
        lines += state or [f"- STATE LINE {today} No wrap-up line to start from."]
    elif state and "\n".join(state) not in "\n".join(lines):
        end = next((h for h in heads if h > head), len(lines))
        while end > head + 1 and not lines[end - 1].strip():
            end -= 1
        lines[end:end] = state
    return _join(lines, text)


def _join(lines, was):
    end = "\r\n" if "\r\n" in was else "\n"
    return end.join(lines) + (end if was.endswith("\n") else "")


def read(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def left_over(text):
    """What the new tracker still holds for a person to sort."""
    lines = text.splitlines()
    out = []
    for i in tracker.blocker_indices(lines):
        line = lines[i]
        bullet = frontier.BLOCKER_BULLET.match(line)
        if bullet and not (frontier.OPENING_REF.match(bullet[1]) or frontier.WRITTEN.match(bullet[1])
                           or frontier.cleared(line) or frontier.NO_BLOCKER.match(bullet[1])):
            out.append(f"left: tracker line {i + 1}: {line[:100]}")
    out += [f"left: tracker line {i + 1}: {line[:100]}" for i, line in enumerate(lines)
            if re.match(r"##\s+Pending\b", line)]
    return out


def migrate(pm, name, dry_run, today):
    """Returns (diff, notes). Writes unless `dry_run`."""
    if ".archive" in name or "/" in name:
        raise Refused(f"{name}: not a live track name")
    goal, track = pm / f"{name}.goal.md", pm / f"{name}.md"
    if not goal.is_file():
        raise Refused(f"{name}: no goal page")
    old_goal = read(goal)
    check_open(old_goal, name)
    old_track = read(track) if track.is_file() else None
    new_track, state = new_tracker(old_track, old_goal) if old_track is not None else (None, [])
    page = new_goal(old_goal, state, today)

    diff = []
    for path, old, new in ((goal, old_goal, page), (track, old_track, new_track)):
        if old is not None and old != new:
            diff += difflib.unified_diff(old.splitlines(), new.splitlines(),
                                         str(path), str(path), lineterm="")
    notes = left_over(new_track) if new_track is not None else ["left: no tracker file"]
    if dry_run:
        return diff, notes

    # The goal page first: the state line is on it before it leaves the tracker.
    _write(goal, lambda text: new_goal(text, state, today), old_goal)
    if old_track is not None and new_track != old_track:
        _write(track, lambda text: new_tracker(text, page)[0], old_track)
    return diff, notes


def _write(path, change, seen):
    """Write `change(text)`, only over the text this run read."""
    def fn(text):
        if text != seen:
            raise Refused(f"{path.name}: changed while this ran; run it again")
        new = change(text)
        return None if new == text else new

    result = tracker.update(path, fn, time.monotonic() + WAIT_SECONDS)
    if not result.startswith("done"):
        raise Refused(f"{path.name}: {result}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("track")
    parser.add_argument("--pm", type=Path, default=Path.home() / ".claude" / "pm")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        diff, notes = migrate(args.pm, args.track, args.dry_run, date.today().isoformat())
    except (Refused, OSError, UnicodeDecodeError) as error:
        print(error, file=sys.stderr)
        return 1
    print("\n".join(diff) if diff else "no change")
    for note in notes:
        print(note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
