#!/usr/bin/env python3
"""A worker's "ticket N done" report, read against the ticket file on origin/main (headless-workers 31).

    reports(records)                         -> [Report] the done-with-a-commit messages in a boss transcript
    check(repo, source, reports, fetch)      -> [line] one line per report that the ticket on origin/main does not bear out

A report is a cross-session message that says a ticket is done (done, closed) and names a ticket and a commit.
It is checked against `origin/main:<source>/NN-*.md`: the Status must be `done`, no box in it may be left
unticked, and the commit must touch that file. A mismatch is one line naming the ticket and the commit; a
report that matches says nothing. Standard library only.
"""
import re
import subprocess
import time
from collections import namedtuple
from pathlib import Path

Report = namedtuple("Report", "key worker ticket sha")

MESSAGE = re.compile(r"<cross-session-message\b([^>]*)>(.*?)</cross-session-message>", re.S)
FROM_NAME = re.compile(r'\bfrom-name="([^"]*)"')
TICKET = re.compile(r"\bticket\s*#?(\d+)\b", re.I)
DONE = re.compile(r"(?<!not )(?<!un)\b(?:done|closed|closes)\b", re.I)
SHA = re.compile(r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b")
SHA_DIGITS = re.compile(r"\b(?:commit|pushed|push|sha)\s+`?([0-9]{7,40})\b", re.I)   # an all-digit sha, only after a word that says it is one
GIT_TIMEOUT = 3


def _text(record):
    content = (record.get("message") or {}).get("content")
    if isinstance(content, list):
        content = "\n".join(b.get("text", "") for b in content if isinstance(b, dict))
    return content if isinstance(content, str) else ""


def reports(records):
    out = []
    for d in records:
        if d.get("type") != "user":
            continue
        m = MESSAGE.search(_text(d))
        if not m:
            continue
        body, name = m.group(2), FROM_NAME.search(m.group(1))
        ticket, sha = TICKET.search(body), SHA.search(body) or SHA_DIGITS.search(body)
        if ticket and sha and DONE.search(body):
            out.append(Report("%s:%s" % (d.get("uuid") or "", ticket.group(1)), name.group(1) if name else "a worker",
                              int(ticket.group(1)), sha.group(sha.lastindex or 0)))
    return out


class OutOfTime(Exception):
    """The caller's deadline has passed: nothing was judged."""


def _git(repo, *args, deadline=None):
    timeout = GIT_TIMEOUT
    if deadline is not None:
        timeout = min(GIT_TIMEOUT, deadline - time.monotonic())
        if timeout <= 0.05:
            raise OutOfTime()
    res = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=timeout)
    return res.stdout if res.returncode == 0 else None


def _ticket_path(repo, source, num, deadline=None):
    names = _git(repo, "ls-tree", "--name-only", "origin/main", source.rstrip("/") + "/", deadline=deadline)
    if names is None:
        raise OSError("origin/main cannot be listed")
    for line in names.splitlines():
        stem = Path(line).name.split("-", 1)[0]
        if stem.isdigit() and int(stem) == num and line.endswith(".md"):
            return line
    return None


def _line(r, why):
    return "close of ticket %d reported by %s with commit %s does not match origin/main: %s" % (
        r.ticket, r.worker, r.sha, "; ".join(why))


def check(repo, source, found, fetch=False, deadline=None):
    """One line per report that origin/main does not bear out; `source` is the ticket folder relative to `repo`.
    None when main could not be read (no origin/main, a failed fetch or git call, `deadline` (time.monotonic())
    passed): nothing was judged, so ask again later."""
    if not found:
        return []
    try:
        if fetch:
            if _git(repo, "fetch", "-q", "origin", "main", deadline=deadline) is None:
                return None                # a stale ref would judge a close pushed since the last fetch
        if _git(repo, "rev-parse", "--verify", "-q", "origin/main", deadline=deadline) is None:
            return None
        lines = []
        for r in found:
            path = _ticket_path(repo, source, r.ticket, deadline)
            if path is None:
                lines.append(_line(r, ["no ticket file %02d-*.md under %s" % (r.ticket, source)]))
                continue
            why = []
            body = _git(repo, "show", "origin/main:" + path, deadline=deadline)
            if body is None:
                return None
            m = re.search(r"^\*\*Status:\*\*[ \t]*(\S*)", body, re.M)
            status = m.group(1).strip("`.,;*_").lower() if m else ""
            if status not in ("done", "resolved"):   # resolved: a wayfinder decision ticket, as frontier.py
                why.append("Status is `%s`" % status)
            open_boxes = len(re.findall(r"^\s*[-*] \[ \]", body, re.M))
            if open_boxes:
                why.append("%d unticked box%s" % (open_boxes, "" if open_boxes == 1 else "es"))
            # against the first parent, so a merge commit is read by what it brought onto main
            touched = _git(repo, "diff", "--no-renames", "--name-only", r.sha + "^1", r.sha, deadline=deadline)
            if touched is None:
                touched = _git(repo, "show", "--no-renames", "--name-only", "--format=", r.sha, deadline=deadline)
            if touched is None or _git(repo, "merge-base", "--is-ancestor", r.sha, "origin/main",
                                       deadline=deadline) is None:
                why.append("commit %s is not on origin/main" % r.sha)
            elif path not in touched.splitlines():
                why.append("the commit does not touch %s" % path)
            if why:
                lines.append(_line(r, why))
        return lines
    except (subprocess.SubprocessError, OSError, OutOfTime):
        return None
