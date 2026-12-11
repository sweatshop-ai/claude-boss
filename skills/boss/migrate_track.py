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
import os
import re
import sys
import time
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
STATE_HEAD = re.compile(r"##\s+State\s*(<!--.*)?$")
PRIORITY = re.compile(r"^_?\**Priority:")
STATE_LINE = re.compile(r"^[-*] +\**STATE\b")
DATE = re.compile(r"\d{4}-\d\d-\d\d")
QID = re.compile(r"\bq\d+\b")
WAIT_SECONDS = 10


class Refused(Exception):
    pass


def visible(lines):
    """The lines with every line of a code fence or a comment blanked: an example is never an
    entry, so all detection reads these. Output is built from the real lines."""
    out, fence, comment = [], None, False
    for line in lines:
        was = fence
        fence, boundary = tracker._fence_step(fence, line)
        if was or fence or boundary:
            out.append("")
            continue
        shown = "" if comment or line.lstrip().startswith("<!--") else line
        bare = re.sub(r"`[^`]*`", "", line)
        opened, closed = bare.rfind("<!--"), bare.rfind("-->")
        if opened > closed:
            comment = True
            shown = shown[:max(shown.rfind("<!--"), 0)]  # so a second pass reads it the same
        elif closed >= 0:
            comment = False
        out.append(shown)
    return out


def status_index(lines):
    """The first status line. It decides, also when it cannot be read."""
    return next((i for i, line in enumerate(visible(lines)) if ANY_STATUS.match(line)), None)


def check_open(text, name):
    lines = text.splitlines()
    i = status_index(lines)
    found = None if i is None else STATUS.match(lines[i])
    if not found:
        raise Refused(f"{name}: no readable Status line")
    if found[1].upper() not in ("OPEN", "PAUSED"):
        raise Refused(f"{name}: status is {found[1]}, not OPEN or PAUSED")


def state_block(lines):
    """(start, end) of the newest state line under `## Open blockers` and the indented lines
    under it, or None. Newest is the latest date on the line, then the later line. A block with
    a ladder marker anywhere in it stays: the ladder reads it where it is."""
    seen = visible(lines)
    inside = set(tracker.blocker_indices(seen))

    def end_of(start):
        end = i = start + 1
        while i in inside and (not lines[i].strip() or lines[i].startswith((" ", "\t"))):
            i += 1
            if lines[i - 1].strip():
                end = i
        return end

    def movable(start):
        """No marker in it, and no fence or comment opening or closing in it."""
        block = lines[start:end_of(start)]
        return not any(map(tracker.has_marker, block)) and not any(map(frontier.HIDING.search, block))

    found = [i for i in sorted(inside) if STATE_LINE.match(seen[i]) and movable(i)]
    if not found:
        return None

    def when(i):
        m = DATE.search(lines[i])
        return (m[0] if m else "", i)

    start = max(found, key=when)
    return start, end_of(start)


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


def drop_empty_pending(lines):
    heads = [i for i, _ in tracker._headings("\n".join(lines))]
    gone = set()
    for i in heads:
        if not re.match(r"##\s+Pending\b", lines[i]) or "<!--" in lines[i]:
            continue
        end = next((h for h in heads if h > i), len(lines))
        if not any(line.strip() for line in lines[i + 1:end]):
            gone.update(range(i, end))
    return [line for i, line in enumerate(lines) if i not in gone]


def state_section(lines):
    """(head, end) of the goal page's `## State`, or None."""
    seen = visible(lines)
    heads = [i for i, _ in tracker._headings("\n".join(lines))]
    head = next((i for i in heads if STATE_HEAD.match(seen[i])), None)
    if head is None:
        return None
    return head, next((h for h in heads if h > head), len(lines))


def state_body(goal):
    lines = visible(goal.splitlines())
    found = state_section(lines)
    return lines[found[0] + 1:found[1]] if found else []


def on_page(goal, block):
    """Are these very lines, whole and together, in the goal page's `## State`?"""
    body = state_body(goal)
    return any(body[i:i + len(block)] == block for i in range(len(body) - len(block) + 1))


def new_tracker(text, goal):
    """(the new tracker, the state lines taken out of it). A goal page that already has a state
    line takes no other: only a block already on it, after a run that stopped halfway, goes."""
    lines = text.splitlines()
    block = state_block(lines)
    state = []
    if block:
        found = lines[block[0]:block[1]]
        if on_page(goal, found) or not any(map(STATE_LINE.match, state_body(goal))):
            state = found
            del lines[block[0]:block[1]]
    for i in tracker.blocker_indices(visible(lines)):
        if visible(lines)[i]:
            lines[i] = lead_with_qid(lines[i])
    lines = drop_empty_pending(lines)
    return _join(lines, text), state


def new_goal(text, state, today):
    lines = text.splitlines()
    if not any(map(PRIORITY.match, visible(lines))):
        i = status_index(lines) + 1
        while i < len(lines) and lines[i].strip() and not lines[i].startswith("#"):
            i += 1
        lines[i:i] = ["", "Priority: Next"]

    placeholder = [f"- STATE LINE {today} No wrap-up line to start from."]
    found = state_section(lines)
    if found is None:
        while lines and not lines[-1].strip():
            lines.pop()
        lines += ["", "## State", "", *(state or placeholder)]
    else:
        head, end = found
        blank = not any(line.strip() for line in lines[head + 1:end])
        if blank:
            lines[head + 1:end] = ["", *(state or placeholder)] + ([""] if end < len(lines) else [])
        elif state and not on_page("\n".join(lines), state):
            while not lines[end - 1].strip():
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
    seen = visible(lines)
    out, under, previous = [], False, None
    for i in tracker.blocker_indices(seen):
        if previous != i - 1:
            under = False
        previous = i
        line = seen[i]
        if not line.strip() or (under and line.startswith((" ", "\t"))):
            continue
        bullet = frontier.BLOCKER_BULLET.match(line)
        under = bool(bullet) and bool(
            frontier.OPENING_REF.match(bullet[1]) or frontier.WRITTEN.match(bullet[1])
            or frontier.cleared(line) or frontier.NO_BLOCKER.match(bullet[1]))
        if not under:
            out.append(f"left: tracker line {i + 1}: {line.strip()[:100]}")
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
    for path in (goal, track):
        if path.is_symlink():
            raise Refused(f"{path.name}: is a symbolic link")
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
        def while_the_goal_page_is_locked(text):
            if state and not on_page(text, state):
                raise Refused(f"{goal.name}: changed while this ran; run it again")
            _write(track, lambda old: new_tracker(old, page)[0], old_track)

        _locked(goal, while_the_goal_page_is_locked)
    return diff, notes


def _write(path, change, seen):
    """Write `change(text)`, only over the text this run read."""
    def fn(text):
        if text != seen:
            raise Refused(f"{path.name}: changed while this ran; run it again")
        new = change(text)
        return None if new == text else new

    _locked(path, fn)


def _locked(path, fn):
    """`tracker.update`: the new text of `path`, or None, from `fn` while its lock is held."""
    result = tracker.update(path, fn, time.monotonic() + WAIT_SECONDS)
    if not result.startswith("done"):
        raise Refused(f"{path.name}: {result}")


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
        print(error, file=sys.stderr)
        return 1
    print("\n".join(diff) if diff else "no change")
    for note in notes:
        print(note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
