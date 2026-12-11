#!/usr/bin/env python3
"""The objective of a track, pm/<track>.goal.md: its one reader and writer.

    # Objective — <track>
    _Status: OPEN_            or `PAUSED — <why> (since …)`, `MET <date> — <proof>`
    Priority: Next            Now, Next or Later; Next when absent
    ## Outcome … ## Done when … ## Tickets … ## Next, in priority order …
    ## State                  where the effort stands, rewritten at each wrap-up

The status is the first `_Status:` line, wherever it sits; reading and writing
agree on that one line. On 2026-10-02 six of nineteen objectives had their
header twice, and three of them said MET or PAUSED on line 2 and OPEN on
line 4: the pulse took the first, `boss-goal list` took line 2, and the writer
overwrote line 2 whatever it held. The criteria are the boxes under
`## Done when`, for the pulse, `check` and `verify` alike.

Who uses it:

  boss-pulse.py        status, the sections it injects, the ticket source
  boss_ladder_core.py  is_open
  bin/boss-goal        through the command line below (bash)

    status(text)                the status as written, "" when unreadable
    is_open(text)
    set_status(text, value)     the first status line rewritten, or one inserted
    strip_header(body)          (body without a leading header, whether it had one)
    with_body(text, body)       `body` under the heading and the status line;
                                `Priority:` and `## State` stay unless `body` has its own,
                                the sheaf comments it drops are kept at the end
    section(text, title)        the body of `## <title>`
    tickets_source(text)        the first line under `## Tickets`
    next_items(text)            the lines of `## Next, in priority order`
    next_count(text)            how many items those lines hold
    set_next(text, body)        that section replaced, the ones after it kept
    set_state(text, body)       `## State` replaced the same way
    criteria(text)              (ticked, text) for each box under `## Done when`
    unmet(text)                 the unticked ones
    tick(text, criteria)        (text with those boxes ticked, how many)

Command line, for bash (exit 1 when the file cannot be read or written, 2 on a
bad call):

    objective.py status|tickets|next-count|criteria FILE   print
    objective.py set-status FILE VALUE                     rewrite the status line
    objective.py set-body|set-next|set-state FILE < body   replace that part
    objective.py tick FILE < criteria                      tick them, print how many
"""
import os
import re
import sys
from pathlib import Path

STATUS_RE = re.compile(r"^_Status:\s*(.+?)_\s*$")
HEADING = "# Objective — "
NEXT = "Next, in priority order"
STATE = "State"
PRIORITY_RE = re.compile(r"^_?\**Priority:\**\s*(?:Now|Next|Later)[\s*_.]*$", re.I)


def status(text: str) -> str:
    """The first `_Status:` line's value. A first status line that does not
    read is "", which is not open: a stale copy further down never stands in."""
    line = next((ln for ln in text.splitlines() if ln.startswith("_Status:")), "")
    m = STATUS_RE.match(line)
    return m.group(1).strip() if m else ""


def is_open(text: str) -> bool:
    return status(text).upper().startswith("OPEN")


def _heading_at(lines) -> int:
    """The index of the `# ` heading above the first `## `, or -1."""
    for i, ln in enumerate(lines):
        if ln.startswith("## "):
            break
        if ln.startswith("# "):
            return i
    return -1


def top_at(lines) -> int:
    """Where a section that leads the page goes: after the `# ` heading and its
    `_Status:` line, before the first `## `; at the very top with no heading."""
    h = _heading_at(lines)
    if h < 0:
        return 0
    j = h + 1
    while j < len(lines) and not lines[j].strip():
        j += 1
    return j + 1 if j < len(lines) and lines[j].startswith("_Status:") else h + 1


def set_status(text: str, value: str) -> str:
    """`text` with its first `_Status:` line saying `value`. With none, the line
    goes under the `# ` heading, or first when there is no heading either."""
    if "\n" in value or "\r" in value:
        raise ValueError("a status is one line")
    lines = text.split("\n")
    new = "_Status: %s_" % value
    at = next((i for i, ln in enumerate(lines) if ln.startswith("_Status:")), None)
    if at is not None:
        lines[at] = new
    else:
        lines.insert(_heading_at(lines) + 1, new)
    return "\n".join(lines)


def strip_header(body: str):
    """(`body` without the header `boss-goal show` prints, whether it had one).

    Only that header: blank lines, `# Objective — <track>`, then a `_Status:`
    line. A body that keeps it gets a second status line nothing rewrites; a
    body heading like `# Objectives` stays."""
    lines = body.split("\n")
    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    start = i
    if i < len(lines) and lines[i].startswith(HEADING):
        i += 1
    if i < len(lines) and lines[i].startswith("_Status:"):
        i += 1
    if i == start:
        return body, False
    return "\n".join(lines[i:]), True


COMMENT_OPEN_RE = re.compile(r"<!--\s*(?:sheaf|rd)-comment\b")
# What sheaf glues to the end of a heading line: whole comments, on that one line.
HEAD_TAIL = r"(?:<!--\s*(?:sheaf|rd)-comment\b[^\n]*?-->)*"


def _block_spans(text: str, strict: bool = True) -> list:
    """(start, end) of every sheaf comment in `text`: from `<!-- sheaf-comment` (or
    the older `rd-comment`) to the first `-->`. sheaf writes a `--` inside a
    comment as `-&#45;`, so that is its end. A block that never closes is a
    ValueError when `strict`, else the scan stops there."""
    out, at = [], 0
    fences = _scan(text)[2]
    while True:
        m = COMMENT_OPEN_RE.search(text, at)
        if not m:
            return out
        if any(a <= m.start() < b for a, b in fences):
            at = m.end()
            continue
        end = text.find("-->", m.end())
        if end < 0:
            if not strict:
                return out
            raise ValueError("a sheaf comment opens and never closes (`<!-- sheaf-comment` "
                             "without `-->`); close it by hand before rewriting this goal")
        out.append((m.start(), end + 3))
        at = end + 3


def comment_blocks(text: str) -> list:
    """Every sheaf comment in `text`, byte for byte. The contents are not read."""
    return [text[a:b] for a, b in _block_spans(text)]


def _masked(text: str, fill: str = " ") -> str:
    """`text` with every sheaf comment blanked to `fill`, newlines kept: the same
    lines at the same indices, so a reader never sees inside a block (a `- x`,
    `- [ ] x` or `## X` line in a thread) and a writer indexes the original by it."""
    out, at = [], 0
    for a, b in _block_spans(text, strict=False):
        out.append(text[at:a])
        out.append(re.sub(r"[^\n]", fill, text[a:b]))
        at = b
    out.append(text[at:])
    return "".join(out)


def _read(ln: str, gone: str) -> str:
    """The line `ln` as a reader sees it, `gone` being its form with the block
    characters as NUL: the block cut out, the rest as written, trailing blanks off."""
    return ln if gone == ln else gone.replace("\0", "").rstrip()


def lost_comments(dropped: str, kept: str) -> list:
    """The comment blocks of `dropped` that `kept` does not already hold, as many
    times over as they stand in `dropped`. A body from `boss-goal show` holds its
    blocks, so they are not carried twice."""
    have = comment_blocks(kept)
    lost = []
    for b in comment_blocks(dropped):
        if b in have:
            have.remove(b)
        else:
            lost.append(b)
    return lost


HEADING_LINE_RE = re.compile(r"^#{2,6}\s")


def _reglue(old_lines, body: str) -> str:
    """`body` with the comments glued to a heading of `old_lines` glued to the
    same heading of `body`, byte for byte. A comment on a heading line that
    `body` does not have again, or has with another comment already glued to it,
    cannot stay where it was and is not moved elsewhere: a ValueError."""
    new, new_seen = body.split("\n"), _seen(body)
    for ln, seen in zip(old_lines, _seen("\n".join(old_lines))):
        if not HEADING_LINE_RE.match(seen) or not COMMENT_OPEN_RE.search(ln):
            continue
        try:
            blocks = comment_blocks(ln)
        except ValueError:
            raise ValueError("a sheaf comment glued to the heading %r runs over more than one "
                             "line (sheaf writes it on one); put it on one line by hand before "
                             "rewriting this goal" % ln.split("<!--", 1)[0].strip()) from None
        if not lost_comments(ln, body):
            continue
        text = ln.split("<!--", 1)[0].rstrip()
        tail = ln[len(text):]
        rest = tail
        for b in blocks:
            rest = rest.replace(b, "", 1)
        at = [i for i, b in enumerate(new) if b.rstrip() == text and new_seen[i].strip()]
        if rest.strip() or len(at) != 1:
            raise ValueError("a sheaf comment is glued to the heading %r, which the new body "
                             "does not have exactly once; keep that heading line (as `boss-goal "
                             "show` prints it) or move the comment by hand" % text)
        new[at[0]] = text + tail
    return "\n".join(new)


def _priority_line(text: str):
    """The page's `Priority:` line, or None: above its first section, or under
    `## Ticket graph`, which is drawn above the header's line."""
    heading = ""
    for ln, seen in zip(text.split("\n"), _seen(text)):
        if seen.startswith("## "):
            heading = seen.rstrip()
        elif PRIORITY_RE.match(seen) and heading in ("", "## Ticket graph"):
            return ln
    return None


def _carried(text: str, body: str) -> str:
    """`body` with what only `text` has of the `Priority:` line and `## State`."""
    lines = text.split("\n")
    priority = _priority_line(text)
    if priority and not _priority_line(body):
        body = "\n%s\n\n%s" % (priority, body.lstrip("\n"))
    span = _section_span(lines, STATE)
    if span and _section_span(body.split("\n"), STATE) is None:
        state = "\n".join(lines[span[0] - 1:span[1]]).rstrip("\n")
        body = "%s\n\n%s" % (body.rstrip("\n"), state)
    return body


def with_body(text: str, body: str) -> str:
    """`body` under the header of `text`: its `# ` heading and its status line,
    in the order they stand. The status stays as it was; only `set_status`
    changes it. Its `Priority:` line and its `## State` stay when `body` has none.
    The sheaf comments of the lines it drops go at the end."""
    body = _carried(text, body)
    lines = text.splitlines()
    keep = {_heading_at(lines)}
    keep.add(next((i for i, ln in enumerate(lines) if ln.startswith("_Status:")), -1))
    head = [lines[i] for i in sorted(keep) if i >= 0]
    rest = [ln for i, ln in enumerate(lines) if i not in keep]
    body = _reglue(rest, body)
    dropped = "\n".join(rest)
    lost = lost_comments(dropped, "\n".join(head + [body]))
    return "\n".join(head + [body.rstrip("\n")] + ([""] + lost if lost else [])) + "\n"


# --------------------------------------------------------------- sections

def section(text: str, title: str) -> str:
    """The body of `## <title>`, up to the next `## `, stripped."""
    span = _section_span(text.split("\n"), title)
    return "\n".join(_masked(text).split("\n")[slice(*span)]).strip() if span else ""


def excerpt(text: str, title: str):
    """`## <title>` with its body as written, up to the next `## `, or None.

    The heading matches on its prefix up to a word boundary (`## Done when<!-- … -->`,
    `## Pause when (owner)`); a `## ` line inside a sheaf comment or a code fence
    is not a heading."""
    lines, seen = text.split("\n"), _seen(text)
    head = re.compile(r"^##\s+%s\b" % re.escape(title))
    at = next((i for i, ln in enumerate(seen) if head.match(ln)), None)
    if at is None:
        return None
    end = next((i for i in range(at + 1, len(seen)) if re.match(r"^##\s", seen[i])), len(seen))
    return "\n".join(lines[at:end]) + ("\n" if end < len(lines) else "")


# A line that opens a code fence; three backticks with another backtick after them are inline code.
FENCE_RE = re.compile(r"^ {0,3}(`{3,}(?=[^`\n]*$)|~{3,})", re.M)


def _scan(text: str) -> tuple:
    """(`text` with sheaf comments and code fences blanked, newlines kept; whether a
    fence opens and never closes; the (start, end) of each fence). Whichever opens first holds the other, and an
    opener that never closes blanks nothing: it must not hide what follows."""
    out, done, at, unclosed, fences = [], 0, 0, False, []
    while True:
        found = [m for m in (COMMENT_OPEN_RE.search(text, at), FENCE_RE.search(text, at)) if m]
        if not found:
            return "".join(out) + text[done:], unclosed, fences
        m = min(found, key=lambda m: m.start())
        if m.re is FENCE_RE:
            close = re.compile(r"^ {0,3}%s{%d,}[ \t]*$" % (m.group(1)[0], len(m.group(1))), re.M)
            eol = text.find("\n", m.end())
            end = close.search(text, eol + 1) if eol >= 0 else None
            end = end.end() if end else None
            unclosed = unclosed or end is None
        else:
            end = text.find("-->", m.end())
            end = end + 3 if end >= 0 else None
        if end is None:
            at = m.end()
            continue
        if m.re is FENCE_RE:
            fences.append((m.start(), end))
        out += [text[done:m.start()], re.sub(r"[^\n]", " ", text[m.start():end])]
        done = at = end


def _seen(text: str) -> list:
    """The lines of `text` as headings, boxes and items are looked for."""
    return _scan(text)[0].split("\n")


def _section_span(lines, title):
    """(first, end) line indices of `## <title>`'s body, or None."""
    head = re.compile(r"^##\s+%s\s*%s\s*$" % (re.escape(title), HEAD_TAIL))
    seen = _seen("\n".join(lines))
    at = next((i for i, ln in enumerate(seen) if head.match(ln)), None)
    if at is None:
        return None
    end = next((i for i in range(at + 1, len(seen)) if re.match(r"^##\s", seen[i])), len(seen))
    return at + 1, end


def tickets_source(text: str) -> str:
    """The first line under `## Tickets`: a folder of ticket files or `gh:…`, or ""."""
    for line in section(text, "Tickets").splitlines():
        line = line.strip().strip("`").strip()
        if line:
            return line
    return ""


WORKERS_RE = re.compile(r"^Workers:[ \t]*(\d+)\b(.*)$", re.M)
REASON_RE = re.compile(r"^[ \t]*[-\u2013\u2014]+[ \t]*(.*?)[ \t]*$")


def workers_cap(text: str):
    """A track's `Workers: N - <reason>` line as (N, reason), or None without the line.
    The reason is "" when none is written; the pulse then ignores N."""
    m = WORKERS_RE.search(_masked(text))
    if not m:
        return None
    reason = REASON_RE.match(m.group(2))
    return int(m.group(1)), reason.group(1) if reason else ""


def next_items(text: str) -> list:
    """Every non-blank line of `## Next, in priority order`, indent kept: what the
    pulse hands an idle worker when there is no ticket graph."""
    lines = text.splitlines()
    span = _section_span(lines, NEXT)
    if not span:
        return []
    gone = _masked("\n".join(lines), "\0").split("\n")
    seen = _seen("\n".join(lines))
    return [_read(ln, g) for ln, g, s in zip(*(x[slice(*span)] for x in (lines, gone, seen)))
            if s.strip()]


ITEM_RE = re.compile(r"^(\d+[.)]|[-*+])\s")


# A placeholder may carry a reason after a punctuation mark ("Nothing queued; waiting on the owner.");
# "None of the tickets are done" has no mark after the word and stays work.
PLACEHOLDER_RE = re.compile(r"^(?:(?:none|nothing queued|n/a)(?:[.;:,]\s*.*|\s+[—–-]\s.*)?|-\.?)$", re.I)
NEW_ITEM_RE = re.compile(r"^[A-Z0-9]")      # in prose a line opening so starts an item, a lowercase one continues
SENTENCE_END_RE = re.compile(r"[.!?]$")
OWNER_MARK_RE = re.compile(r"\((?:→|->)[^)]*\)\s*$")


def entries(items) -> list:
    """The NEXT work items, each with its wrapped and nested lines joined on.

    With bullets, a line above the first one is an intro and a line below
    one belongs to it. A NEXT with no bullet is plain prose: a line goes
    on the one above until that ends a sentence (. ! ?) or carries a worker mark. A placeholder
    ("none", "nothing queued", "n/a", "-") is no work."""
    items = list(items)
    bulleted = any(ITEM_RE.match(ln) for ln in items)
    found = []
    for ln in items:
        if not ln.strip():
            continue
        if bulleted:
            starts = bool(ITEM_RE.match(ln))
        else:
            last = found[-1].rstrip() if found else ""
            starts = (not found or bool(OWNER_MARK_RE.search(last) or SENTENCE_END_RE.search(last)
                                         or NEW_ITEM_RE.match(ln.lstrip())))
        if starts:
            found.append(ln)
        elif found:
            found[-1] += " " + ln.strip()
    return [e for e in found
            if not PLACEHOLDER_RE.match(ITEM_RE.sub("", e, count=1).strip())]


def next_count(text: str) -> int:
    """How many items `## Next` queues, counted as the pulse counts them."""
    return len(entries(next_items(text)))


def _set_section(text: str, title: str, body: str) -> str:
    """`text` with `## <title>` holding `body`; the sections after
    it stay. A file without the section gets it at the end. The sheaf comments of
    the lines it replaces stay at the end of the section."""
    lines = text.split("\n")
    if any(FENCE_RE.match(ln) for ln in _masked(body).split("\n")):
        raise ValueError("`## %s` cannot hold a code fence" % title)
    span = _section_span(lines, title)
    new = body.rstrip("\n").split("\n")
    if span is None:
        return text.rstrip("\n") + "\n\n## %s\n%s\n" % (title, "\n".join(new))
    first, end = span
    heading = lines[first - 1]
    try:
        comment_blocks(heading)
    except ValueError:
        raise ValueError("a sheaf comment glued to the heading %r runs over more than one "
                         "line (sheaf writes it on one); put it on one line by hand before "
                         "rewriting this goal" % heading.split("<!--", 1)[0].strip()) from None
    tail = lines[end:]
    if any(re.match(r"##\s", ln) for ln in _masked("\n".join(lines[first:end])).split("\n")):
        # However the fences pair up, a rewrite never takes a heading with it.
        raise ValueError("`## %s` holds a `## ` line in a code block or after an unclosed "
                         "fence; fix it by hand before rewriting this goal" % title)
    lost = lost_comments("\n".join(lines[first:end]), body)
    return "\n".join(lines[:first] + new + ([""] + lost if lost else [])
                     + ([""] + tail if tail else [""]))


def set_next(text: str, body: str) -> str:
    return _set_section(text, NEXT, body)


def set_state(text: str, body: str) -> str:
    """`## State` is rewritten whole, so it cannot hold a `## ` line of its own: the
    next rewrite would stop there and leave the rest behind."""
    if any(re.match(r"##\s", ln) for ln in _seen(body)):
        raise ValueError("the state cannot hold a `## ` heading")
    return _set_section(text, STATE, body)


BOX_RE = re.compile(r"^- \[([ x])\] (.*)$")


def criteria(text: str) -> list:
    """(ticked, text) for each `- [ ]` / `- [x]` line under `## Done when`."""
    lines = text.splitlines()
    span = _section_span(lines, "Done when")
    seen = _seen("\n".join(lines))
    return [(m.group(1) == "x", m.group(2).rstrip())
            for m in map(BOX_RE.match, seen[slice(*span)] if span else []) if m]


def unmet(text: str) -> list:
    """The unticked criteria, without the box."""
    return [c for done, c in criteria(text) if not done]


def tick(text: str, done) -> tuple:
    """(`text` with the criteria in `done` ticked, how many). A literal match on
    the whole criterion, inside `## Done when` only."""
    lines = text.split("\n")
    span = _section_span(lines, "Done when")
    seen = _seen(text)
    n = 0
    for c in done:
        for i in range(*span) if span else ():
            if seen[i].rstrip() == "- [ ] " + c:
                lines[i] = "- [x] " + lines[i][6:]
                n += 1
                break
    return "\n".join(lines), n


# ----------------------------------------------------------- command line

USAGE = ("usage: objective.py {status|tickets|next-count|criteria|set-body|set-next|set-state|tick} FILE"
         " | set-status FILE VALUE")


def _write(path: Path, text: str) -> None:
    """Through a temp file beside the target, with its mode; a symlink stays one."""
    path = path.resolve()
    tmp = path.with_name(".%s.tmp%d" % (path.name, os.getpid()))
    try:
        tmp.write_text(text, encoding="utf-8")
        os.chmod(tmp, path.stat().st_mode & 0o7777)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main(argv) -> int:
    reads = {"status": status, "tickets": tickets_source, "next-count": next_count,
             "criteria": lambda t: "\n".join("- [%s] %s" % ("x" if d else " ", c)
                                             for d, c in criteria(t))}
    stdin_cmds = ("set-body", "set-next", "set-state", "tick")
    cmd, args = (argv[0], argv[1:]) if argv else ("", [])
    if not ((cmd in reads or cmd in stdin_cmds) and len(args) == 1
            or cmd == "set-status" and len(args) == 2 and not set(args[1]) & {"\n", "\r"}):
        print(USAGE, file=sys.stderr)
        return 2
    path = Path(args[0])
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as e:
        print("objective: cannot read %s: %s" % (path, e.strerror), file=sys.stderr)
        return 1
    if cmd in reads:
        out = str(reads[cmd](text))
        if out:
            print(out)
        return 0
    if cmd == "set-status":
        new = set_status(text, args[1])
    elif cmd == "tick":
        new, n = tick(text, [ln for ln in sys.stdin.read().splitlines() if ln])
        print("ticked %d" % n)
    else:
        body = sys.stdin.read()
        if cmd == "set-body":
            body, dropped = strip_header(body)
            if dropped:
                print("dropped the header from stdin; the status stays as it was "
                      "(boss-goal status to change it)", file=sys.stderr)
            if not body.strip():
                print("objective: nothing on stdin but a header", file=sys.stderr)
                return 1
        try:
            write = {"set-body": with_body, "set-next": set_next, "set-state": set_state}[cmd]
            new = write(text, body)
        except ValueError as e:
            print("objective: %s: %s" % (path, e), file=sys.stderr)
            return 1
    try:
        _write(path, new)
    except OSError as e:
        print("objective: cannot write %s: %s" % (path, e.strerror), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
