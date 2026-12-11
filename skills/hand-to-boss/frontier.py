#!/usr/bin/env python3
"""Read a folder of tickets, say which ones a boss may hand out now, and claim one.

The tickets are the local-file format `to-tickets` writes: one `NN-slug.md`
per ticket, first line `# NN: title`, a `**Blocked by:**` field (inline, or a
bullet list under it), a `**Status:**` line and, once the boss has handed it
out, a `**Claimed by:**` line.

A blocker is either another ticket or something outside the team.

Accepted shapes. Any other line is reported with its number and the exit is 2:
a line read wrongly or passed over would make a blocked ticket read as ready.

The `**Blocked by:**` field is its own line and every line after it up to the
next `**Field:**` line, the next `#` heading or the end of the file. A file has
one. Inline, its value is a list of items separated by `,`, `;` or `and`. Under
it, only these:

  blank
  `- <item>`            at the left margin, before any checklist
  `- [ ] ...`           an acceptance checklist, and indented lines under it

An item is one of:

  `None` / `Nothing`    alone, with a `(note)`, or `- can start immediately`
  `<id>`                `05`, `#5`, `05a`, then nothing, a `.`, `(note)`s, or
                        `:` / a dash and a title (after a dash, not a digit)
  `External: <what>`    or `External <id>: <party>: <what>`; a trailing
                        `(closed YYYY-MM-DD)` closes it

An empty field is an error: write `None`.

Under a tracker's `## Open blockers` heading (with --tracker), only these:

  blank
  `- <ref> ...`         or `*`, at the left margin, after an optional date.
                        <ref> is `q6`, `[q6]`, `#12`, `ticket 12`, `12:` or
                        `**12**`; every number must be a ticket
  `- ... [ladder ... cleared=...]`, `- none`
  `- Codex down: ...`,  the marked lines codex_blocker.py and
  `- Codex NO-GO on merged ...`   boss_recheck.py write
  `- STATE LINE <date> <time> (<name>): ...`       an older boss's wrap-up line, one line: nothing under it
  indented lines        under such a bullet

No code fence and no comment anywhere in the section.

`**Party:**` and `**Person:**` say who holds a ticket; without a Party it is
`agent` when the Status is ready-for-agent or it is claimed. Ids are compared in one form, at least two digits
(`1`, `01` and `001` are the same ticket). A ticket split into parts has
lettered ids: `05a-slug.md` is ticket `05a`, distinct from `05`, and a lettered
id sorts after its number (05, 05a, 05b, 06). A ticket is:

  done      Status starts with the word done or resolved (wayfinder's decision tickets)
  claimed   a Claimed by line is present and it is not done
  ready     every ticket it waits on is done, nothing external is open
  for-human the same, but Status is ready-for-human or Party is not `agent`
  waiting   anything else

A source can also be `gh:owner/repo#N`: the sub-issues of issue N are the
tickets, GitHub's native issue dependencies are the Blocked by, a closed issue
is done, and a `worker:<name>` label is the claim (every worker writes as one
GitHub account, so the assignee cannot say who). An open blocker outside the
sub-issues is external.

Usage:
    frontier.py <issues-dir>                     the frontier as text, for the brief
    frontier.py --json <issues-dir>              the same, as JSON
    frontier.py [--json] --tracker <pm/track.md> <issues-dir>
                                                 also check its `## Open blockers` lines
    frontier.py claim <issues-dir> <NN> <name>   write the claim line, set in-progress
    frontier.py claim gh:owner/repo#N <issue> <name>   label the issue worker:<name>

Exit 2 when the input is not a ticket graph: no ticket files, a file that is
not UTF-8, a ticket with no Blocked by field, a reference to a ticket that
does not exist, a ticket that blocks itself, a cycle, or a line outside the
accepted shapes. A boss started on a broken graph works the wrong frontier, or
waits for ever.

`claim` exits 3 when the ticket is not ready: already claimed (the claimant is
named), done, or still blocked. It writes only that one file, under a lock,
and leaves committing it to the caller.
"""
import fcntl
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "boss"))
import tracker  # noqa: E402  the tracker's format lives there

FIELD = re.compile(r"^\*\*([A-Za-z ]+):\*\*\s*(.*)$")
TICKET_FILE = re.compile(r"^(\d{1,3}[a-z]?)-.*\.md$")
LEADING_ID = re.compile(r"^\s*#?(\d{1,3}[a-z]?)\b(?![.:/-]\d)")
ID = re.compile(r"^(\d+)([a-z]?)$")
NO_BLOCKER = re.compile(r"(?i)^(none|nothing)(\s*\([^()]*\)|\s*[-—–:]\s*(it )?can start immediately)?\s*\.?$")
CHECKBOX = re.compile(r"^- \[[ xX]\](\s|$)")
HEADING = re.compile(r"^ {0,3}#{1,6}(\s|$)")
INLINE_ID = re.compile(r"^#?\d{1,3}[a-z]?(\s*\((?:[^()]|\([^()]*\))*\))*(\s*(:|(—|–|-\s)(?!\s*#?\d)).*|\s*\.)?$")
EXTERNAL = re.compile(r"(?i)^external\b")
# `External <id>: <party>: <what>`; without a party the id needs a digit, or `External a call: x` would have one
NAMED_EXTERNAL = re.compile(r"(?i)^external\s+(?:([\w.-]+)\s*:\s*([^:]{1,40}):\s+|([\w.-]*\d[\w.-]*)\s*:\s*)(.*)$")
TWO_DIGIT_ID = re.compile(r"^#?\d{2,3}[a-z]?\b(?![.:/-]\d)")      # ticket ids are written 05, a count is not
CLOSED = re.compile(r"(?i)\s*\(closed\s+\d{4}-\d\d-\d\d\)\s*\.?$")


def tid(raw):
    """The one form a ticket id takes everywhere: at least two digits, then the
    part letter if there is one."""
    number, letter = ID.match(raw).groups()
    return str(int(number)).zfill(2) + letter


def id_order(num):
    """Sort key: by number, then letter (05 < 05a < 05b < 06)."""
    number, letter = ID.match(num).groups()
    return int(number), letter


class BadInput(Exception):
    pass


def split_inline(value):
    """The items of an inline Blocked by: split at `,` and `;` outside brackets, and
    at `and` before an id (never inside an External item, whose text is free)."""
    parts, seps, depth, buf = [], [""], 0, ""
    for c in value:
        depth += (c == "(") - (c == ")")
        if c in ",;" and depth <= 0:
            parts.append(buf)
            seps.append(c)
            buf = ""
        else:
            buf += c
    merged = []
    for sep, part in zip(seps, parts + [buf]):
        bare = re.sub(r"(?i)^and\s+", "", part.strip())
        if not bare:
            continue
        if sep == "," and merged and EXTERNAL.match(merged[-1]) and not (
                EXTERNAL.match(bare) or INLINE_ID.match(bare) or TWO_DIGIT_ID.match(bare)
                or NO_BLOCKER.match(bare)):
            merged[-1] += sep + part.rstrip()       # a comma inside the External item's text; `;` still separates
        else:
            merged.append(bare)
    items = []
    for part in merged:
        items += [part] if EXTERNAL.match(part) else re.split(r"\s+and\s+(?=#?\d{1,3}[a-z]?\s*(?:$|[(:—–&]|\.(?!\d)|-\s|and\b))(?![^()]*\))", part)
    return items


def status_word(status):
    word = re.match(r"[\W_]*([A-Za-z-]+)", status or "")
    return word.group(1).lower() if word else ""


def read_blocked(lines, at, value):
    """((line, item, inline) triples, index of the first line after the field) for the
    field on `lines[at]`. The shapes are the module docstring's; `inline` None is a line
    outside them."""
    if value.count("(") != value.count(")"):      # which commas separate would be a guess
        items = [(at + 1, value, None)]
    else:
        items = [(at + 1, s, True) for s in split_inline(value)]
    checklist, j = False, at + 1
    while j < len(lines):
        line, text = lines[j], lines[j].strip()
        if FIELD.match(text):
            break
        if not text or checklist and line[0] in " \t":
            pass
        elif HEADING.match(line):
            break
        elif CHECKBOX.match(line):
            if not items:                           # a checklist is no blocker list
                items.append((j + 1, text, None))
            checklist = True
        elif line.startswith("- ") and not checklist:
            items.append((j + 1, text[2:].strip(), False))
        else:
            items.append((j + 1, text, None))
        j += 1
    return items or [(at + 1, "(empty: write None)", None)], j


def parse(path):
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError as e:
        raise BadInput("%s: not UTF-8 (byte %d)" % (path.name, e.start))
    t = {"num": tid(TICKET_FILE.match(path.name).group(1)), "file": path.name,
         "path": path, "title": "", "status": "", "claimed_by": "", "party": None, "person": None,
         "blocked_raw": None}
    if lines and lines[0].startswith("# "):
        t["title"] = lines[0][2:].split(":", 1)[-1].strip()
    i = 0
    while i < len(lines):
        m = FIELD.match(lines[i].strip())
        if m:
            key, val = m.group(1).strip().lower(), m.group(2).strip()
            if key == "blocked by":
                items, j = read_blocked(lines, i, val)
                if t["blocked_raw"] is not None:
                    items.append((i + 1, "a second Blocked by field", None))
                t["blocked_raw"] = (t["blocked_raw"] or []) + items
                i = j
                continue
            if key == "status":
                t["status"] = val
            elif key in ("party", "person"):
                t[key] = val or None
            elif key == "claimed by":
                # a template placeholder is no claimant, and never hides a real one
                if val and val.lower() not in ("none", "nobody", "unclaimed", "-"):
                    t["claimed_by"] = val
        i += 1
    return t


# `resolved` is the Status wayfinder writes on a decision ticket: settled, nothing left to dispatch.
DONE_WORDS = {"done", "resolved"}


def is_done(status):
    return status_word(status) in DONE_WORDS


def external(item, num, count):
    """One `External` item as {id, party, what, closed}. Without an id of its own it
    is `<ticket>/x<n>`, and nobody is its party."""
    closed = bool(CLOSED.search(item))
    item = CLOSED.sub("", item)
    m = NAMED_EXTERNAL.match(item)
    if m:
        return {"id": m.group(1) or m.group(3), "party": m.group(2), "what": m.group(4), "closed": closed}
    return {"id": "%s/x%d" % (num, count), "party": None,
            "what": re.sub(r"(?i)^external\s*:?\s*", "", item), "closed": closed}


def split_blockers(items, num):
    """(ticket ids, externals, unread) from (line, item, inline) triples. `unread`
    holds what is neither: reported, since a dropped blocker reads as ready."""
    internal, outside, unread = [], [], []
    for line, item, inline in items:
        item = item.strip()
        if inline is None:
            unread.append((line, item))
        elif EXTERNAL.match(item):
            outside.append(external(item, num, len(outside) + 1))
        elif NO_BLOCKER.match(item):
            continue
        else:
            m = LEADING_ID.match(item)
            if m:
                internal.append(tid(m.group(1)))
            if not m or not INLINE_ID.match(item):
                unread.append((line, item))
    return internal, outside, unread


def find_cycle(edges):
    """One cycle in the blocked-by graph as a list of ids, or None."""
    WHITE, GREY, BLACK = 0, 1, 2
    colour = {n: WHITE for n in edges}
    stack = []

    def visit(n):
        colour[n] = GREY
        stack.append(n)
        for m in edges.get(n, []):
            if colour.get(m) == GREY:
                return stack[stack.index(m):] + [m]
            if colour.get(m) == WHITE:
                found = visit(m)
                if found:
                    return found
        stack.pop()
        colour[n] = BLACK
        return None

    for n in sorted(edges):
        if colour[n] == WHITE:
            found = visit(n)
            if found:
                return found
    return None


GH_SOURCE = re.compile(r"^gh:([\w.-]+/[\w.-]+)#(\d+)$")
WORKER_LABEL = "worker:"


def gh_api(*args):
    r = subprocess.run(["gh", "api", *args], capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        raise BadInput("gh api %s: %s" % (" ".join(args), (r.stderr or r.stdout).strip()[:200]))
    # --paginate prints one JSON document per page: read them all, join lists.
    docs, text, i = [], r.stdout.strip(), 0
    dec = json.JSONDecoder()
    while i < len(text):
        doc, i = dec.raw_decode(text, i)
        docs.append(doc)
        while i < len(text) and text[i].isspace():
            i += 1
    if len(docs) > 1 and all(isinstance(d, list) for d in docs):
        return [x for d in docs for x in d]
    return docs[0] if docs else None


def issue_url(repo, issue):
    return issue.get("html_url") or "https://github.com/%s/issues/%d" % (repo, issue["number"])


def gh_ticket(repo, issue, blockers, members):
    """One sub-issue as a ticket. The claim is a `worker:<name>` label: every
    worker writes as the same GitHub account, so the assignee cannot say who."""
    claimed = next((l["name"][len(WORKER_LABEL):] for l in issue.get("labels") or []
                    if l.get("name", "").startswith(WORKER_LABEL)), "")
    # An issue is known by repo and number: a blocker in another repo may share
    # a number with a sub-issue here.
    internal = [str(b["number"]) for b in blockers if issue_url(repo, b) in members]
    outside = []
    for b in blockers:
        url = issue_url(repo, b)
        if url not in members:
            ident = "/".join(url.split("/")[-4:-2]) + "#" + url.rsplit("/", 1)[-1]
            outside.append({"id": ident, "party": None, "what": url, "closed": b.get("state") != "open"})
    labels = [l.get("name", "") for l in issue.get("labels") or []]
    fields = {}
    for line in (issue.get("body") or "").splitlines():
        m = FIELD.match(line.strip())
        if m:
            fields[m.group(1).lower()] = m.group(2).strip() or None
    return {"num": str(issue["number"]), "file": "%s#%d" % (repo, issue["number"]),
            "path": issue_url(repo, issue), "title": issue.get("title", ""),
            "party": fields.get("party"), "person": fields.get("person"),
            "last_update": (issue.get("updated_at") or "")[:10] or None,
            "status": "done" if issue.get("state") == "closed" else "ready-for-human" if (
                "ready-for-human" in labels or status_word(fields.get("status")) == "ready-for-human") else "open",
            "claimed_by": claimed, "blocked_raw": [], "blocked_by": internal,
            "external": outside}


def load_github(repo, parent):
    """The sub-issues of issue `parent`, each blocked by GitHub's native issue
    dependencies (`issues/<n>/dependencies/blocked_by`)."""
    try:
        subs = gh_api("--paginate", "repos/%s/issues/%s/sub_issues" % (repo, parent))
        if not subs:
            return None, ["%s#%s has no sub-issues" % (repo, parent)]
        members = {issue_url(repo, s) for s in subs}
        tickets = [gh_ticket(repo, s, gh_api("--paginate", "repos/%s/issues/%d/dependencies/blocked_by"
                                             % (repo, s["number"])) or [], members)
                   for s in subs]
    except (BadInput, subprocess.SubprocessError, OSError, ValueError) as e:
        return None, [str(e)]
    edges = {t["num"]: t["blocked_by"] for t in tickets}
    cycle = find_cycle(edges)
    return tickets, ["cycle in blocked-by: %s" % " -> ".join(cycle)] if cycle else []


def claim_github(repo, parent, num, name):
    """Label sub-issue `num` worker:<name>, only when the live graph says it is ready."""
    tickets, errors = load_github(repo, parent)
    if tickets is None or errors:
        for e in errors:
            print("frontier: " + e, file=sys.stderr)
        return 2
    classify(tickets)
    num = str(int(num))
    t = next((t for t in tickets if t["num"] == num), None)
    if t is None:
        print("frontier: %s is not a sub-issue of %s#%s" % (num, repo, parent), file=sys.stderr)
        return 2
    if t["state"] == "claimed":
        print("frontier: %s is already claimed by %s" % (num, t["claimed_by"]), file=sys.stderr)
        return 3
    if t["state"] != "ready":
        why = "done" if t["state"] == "done" else "blocked by %s" % ", ".join(
            t["open_blockers"] + ["external: " + e["what"] for e in open_external(t)])
        if t["state"] == "for-human":
            why = "for a person, not an agent"
        print("frontier: %s is not ready (%s)" % (num, why), file=sys.stderr)
        return 3
    label = WORKER_LABEL + name
    try:
        # GitHub's docs do not say whether adding an unknown label creates it:
        # create it first, and an "already exists" refusal is fine.
        gh_api("-X", "POST", "repos/%s/labels" % repo, "-f", "name=" + label)
    except BadInput:
        pass
    try:
        gh_api("-X", "POST", "repos/%s/issues/%s/labels" % (repo, num), "-f", "labels[]=" + label)
    except (BadInput, subprocess.SubprocessError, OSError, ValueError) as e:
        print("frontier: %s" % e, file=sys.stderr)
        return 2
    print("https://github.com/%s/issues/%s" % (repo, num))
    return 0

# The opening wrap-up gave this line before the state moved to the goal page.
LADDER_TOKEN = re.compile(r"\[ladder[ \t\]]")     # as tracker.scan_marker finds it
STATE_LINE = re.compile(r"^- STATE LINE \d{4}-\d\d-\d\d \d\d:\d\d \([^)]+\):")

BLOCKER_BULLET = re.compile(r"^[-*] +(.*)$")
# The reference opens the line: nothing is searched for further in, so a PR link, a URL
# or a repository's name never counts as one.
OPENING_REF = re.compile(r"^(?:\d{4}-\d\d-\d\d +)?(?:\*\*)?(?:\[(q\d+)\]|(q\d+)\b|(?:#|[Tt]icket #?)(\d+[a-z]?)\b(?![.:/-]\d)"
                         r"|(\d+[a-z]?)(?=:(?!\d))|(?<=\*\*)(\d+[a-z]?)(?=\*\*))")
# What codex_blocker.py and boss_recheck.py write. Their own tests run their output through
# check_tracker, so a writer and this reader cannot drift apart unnoticed.
WRITTEN = re.compile(r"^Codex (?:down:|NO-GO on merged [^\s#]+#\d+ \(round \d+\)) .*\[ladder id=(?:cd|fx)[0-9a-f]+ ")
HIDING = re.compile(r"<!--|-->|```|~~~")
MISSPELLED = re.compile(r"(?i)^#{1,6}\s*open\s+blockers")


def cleared(line):
    try:
        marker = tracker.scan_marker(line)
    except tracker.MarkerError:
        return False
    return bool(marker and marker[1].get("cleared"))


def check_tracker(path, nums):
    """An error for every line under an `## Open blockers` heading that has not one of the
    accepted shapes, or names a ticket this graph has not. Every such section counts."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as e:
        return ["%s: %s" % (path, e)]
    nums = {tid(n) for n in nums}      # GitHub numbers are not zero-padded
    errors = ["%s:%d: write the heading `## Open blockers`" % (path, i + 1)
              for i, l in enumerate(lines) if MISSPELLED.match(l) and not tracker.BLOCKERS_RE.match(l)]
    under, previous = False, None
    for i in tracker.blocker_indices(lines):
        line = lines[i]
        if previous is None or i != previous + 1:
            under = False
        previous = i
        if not line.strip():
            continue
        m = BLOCKER_BULLET.match(line)
        if HIDING.search(line):
            ok = False
        elif line[0] in " \t":
            ok = under
        elif NO_BLOCKER.match(m.group(1) if m else line):
            ok = True
        elif m:
            ref = OPENING_REF.match(m.group(1))
            num = ref and (ref.group(3) or ref.group(4) or ref.group(5))
            ok = cleared(line) or bool(WRITTEN.match(m.group(1))) or (bool(STATE_LINE.match(line)) and not LADDER_TOKEN.search(line)) or bool(ref) and (not num or tid(num) in nums)
        else:
            ok = False
        under = ok and (under if line[0] in " \t" else bool(m) and not STATE_LINE.match(line))
        if not ok:
            errors.append("%s:%d: not an open blocker line (`- <q id or ticket> ...`): %s"
                          % (path, i + 1, line.strip()[:80]))
    return errors


def load(folder, tracker_file=None):
    """(tickets, errors). With `tracker_file`, its open blocker lines are checked too."""
    tickets, errors = load_tickets(folder)
    if tickets is not None and tracker_file:
        errors += check_tracker(tracker_file, {t["num"] for t in tickets})
    return tickets, errors


def load_tickets(folder):
    gh = GH_SOURCE.match(str(folder))
    if gh:
        return load_github(*gh.groups())
    files = sorted((p for p in Path(folder).glob("*.md") if TICKET_FILE.match(p.name)),
                   key=lambda p: (id_order(tid(TICKET_FILE.match(p.name).group(1))), p.name))
    if not files:
        return None, ["no ticket files (NN-slug.md) in %s" % folder]
    tickets, errors = [], []
    for p in files:
        try:
            tickets.append(parse(p))
        except BadInput as e:
            errors.append(str(e))
    seen = {}
    for t in tickets:
        if t["num"] in seen:
            errors.append("%s and %s: both are ticket %s" % (seen[t["num"]], t["file"], t["num"]))
        seen[t["num"]] = t["file"]
    for t in tickets:
        if t["blocked_raw"] is None:
            errors.append("%s: no **Blocked by:** field" % t["file"])
            t["blocked_by"], t["external"] = [], []
            continue
        t["blocked_by"], t["external"], unread = split_blockers(t["blocked_raw"], t["num"])
        errors += ["%s:%d: cannot read the Blocked by line %r (ticket id, None or External; see frontier.py)"
                   % (t["file"], line, item[:80]) for line, item in unread]
        for n in t["blocked_by"]:
            if n == t["num"]:
                errors.append("%s: ticket %s blocks itself" % (t["file"], n))
            elif n not in seen:
                errors.append("%s: blocked by %s, which has no ticket file" % (t["file"], n))
    edges = {t["num"]: [n for n in t["blocked_by"] if n in seen and n != t["num"]] for t in tickets}
    cycle = find_cycle(edges)
    if cycle:
        errors.append("cycle in Blocked by: %s" % " -> ".join(cycle))
    return tickets, errors


def last_updates(folder):
    """{file name: date of its last commit} for one ticket folder; empty outside git."""
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=off", "-C", str(folder), "log",
                            "--format=%x01%cs", "--name-only", "--relative", "--", "."],
                           capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return {}
    dates, date = {}, None
    for line in r.stdout.splitlines() if r.returncode == 0 else []:
        if line.startswith("\x01"):
            date = line[1:]
        elif line:
            dates.setdefault(line, date)
    return dates


def locate(tickets):
    """The absolute `path` and the `last_update` of local tickets (GitHub ones carry theirs)."""
    local = [t for t in tickets if isinstance(t["path"], Path)]
    if not local:
        return
    dates = last_updates(local[0]["path"].parent)
    for t in local:
        t["last_update"] = dates.get(t["file"]) or date.fromtimestamp(t["path"].stat().st_mtime).isoformat()
        t["path"] = str(t["path"].resolve())


def open_external(t):
    return [e for e in t["external"] if not e["closed"]]


def classify(tickets):
    by = {t["num"]: t for t in tickets}
    for t in tickets:
        t["open_blockers"] = [n for n in t["blocked_by"] if n in by and not is_done(by[n]["status"])]
        if is_done(t["status"]):
            t["state"] = "done"
        elif t["claimed_by"]:
            t["state"] = "claimed"
        elif open_external(t) or t["open_blockers"]:
            t["state"] = "waiting"
        elif status_word(t["status"]) == "ready-for-human" or (t["party"] or "agent").lower() != "agent":
            t["state"] = "for-human"
        else:
            t["state"] = "ready"
    for t in tickets:
        if not t["party"] and (t["claimed_by"] or status_word(t["status"]) == "ready-for-agent"):
            t["party"] = "agent"
    return {
        "tickets": [{k: str(t[k]) if k == "path" and t[k] else t.get(k) for k in ("num", "file", "path", "last_update", "title", "status", "state",
                                           "claimed_by", "party", "person", "blocked_by",
                                           "open_blockers", "external")} for t in tickets],
        "ready": [t["num"] for t in tickets if t["state"] == "ready"],
        "external": [dict(e, num=t["num"]) for t in tickets
                     if t["state"] != "done" for e in open_external(t)],
    }


def as_text(out):
    by = lambda s: [t for t in out["tickets"] if t["state"] == s]
    rows = ["Ready now: " + (", ".join(out["ready"]) or "none")]
    for t in by("ready"):
        rows.append("  %s  %s" % (t["num"], t["title"]))
    if by("for-human"):
        rows.append("On a person: " + ", ".join(
            t["num"] + (" (%s)" % t["party"] if t["party"] else "") for t in by("for-human")))
    claimed = by("claimed")
    if claimed:
        rows.append("Claimed: " + ", ".join("%s (%s)" % (t["num"], t["claimed_by"]) for t in claimed))
    waiting = [t for t in by("waiting") if t["open_blockers"]]
    if waiting:
        rows.append("Waiting on other tickets:")
        rows += ["  %s  after %s" % (t["num"], ", ".join(t["open_blockers"])) for t in waiting]
    if out["external"]:
        rows.append("External blockers:")
        rows += ["  %s: %s%s" % (e["num"], e["party"] + ": " if e["party"] else "", e["what"])
                 for e in out["external"]]
    rows.append("Done: " + (", ".join(t["num"] for t in by("done")) or "none"))
    return "\n".join(rows)


def claim(folder, num, name):
    gh = GH_SOURCE.match(folder)
    if gh:
        return claim_github(gh.group(1), gh.group(2), num, name)
    num = tid(num)
    # lock the folder itself, so no lock file is left in the owner's repo
    lock = os.open(folder, os.O_RDONLY)
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        tickets, errors = load(folder)
        if tickets is None or errors:
            for e in errors:
                print("frontier: " + e, file=sys.stderr)
            return 2
        classify(tickets)
        t = next((t for t in tickets if t["num"] == num), None)
        if t is None:
            print("frontier: no ticket %s" % num, file=sys.stderr)
            return 2
        if t["state"] == "claimed":
            print("frontier: %s is already claimed by %s" % (num, t["claimed_by"]), file=sys.stderr)
            return 3
        if t["state"] != "ready":
            why = "done" if t["state"] == "done" else "blocked by %s" % ", ".join(
                t["open_blockers"] + ["external: " + e["what"] for e in open_external(t)])
            if t["state"] == "for-human":
                why = "for a person, not an agent"
            print("frontier: %s is not ready (%s)" % (num, why), file=sys.stderr)
            return 3
        line = "**Claimed by:** %s %s" % (name, datetime.now().strftime("%Y-%m-%d %H:%M"))
        lines = t["path"].read_text(encoding="utf-8").splitlines()
        # one Claimed by line survives: parse keeps the last, so drop them all and write one
        def is_field(l, key):
            m = FIELD.match(l.strip())
            return bool(m) and m.group(1).lower() == key
        lines = [l for l in lines if not is_field(l, "claimed by")]
        at = next((i for i, l in enumerate(lines) if is_field(l, "status")), None)
        if at is None:
            lines += ["", line, "", "**Status:** in-progress"]
        else:
            lines[at:at + 1] = [line, "", "**Status:** in-progress"]
        fd, tmp = tempfile.mkstemp(dir=folder, prefix=".claim-")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        os.replace(tmp, t["path"])
        print(t["path"])
        return 0
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        os.close(lock)


GOAL_GRAPH_PY = Path(__file__).resolve().parent.parent / "boss" / "goal_graph.py"


def redraw(source):
    """Redraw the ticket graph of every open goal on this source, so the claim shows at once.
    Best effort: a claim made is never undone by a graph that could not be drawn. A
    folder is drawn before the claim returns; a GitHub graph takes a read of every
    ticket, so it is drawn in the background and the claim does not wait for it."""
    argv = [sys.executable, str(GOAL_GRAPH_PY), "source", source]
    quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if GH_SOURCE.match(source):
            subprocess.Popen(argv, start_new_session=True, **quiet)
        else:
            subprocess.run(argv, timeout=20, **quiet)
    except (subprocess.SubprocessError, OSError):
        pass


def main(argv):
    if argv[:1] == ["claim"]:
        if len(argv) != 4:
            print("usage: frontier.py claim <issues-dir> <NN> <name>", file=sys.stderr)
            return 1
        rc = claim(*argv[1:])
        if rc == 0:
            redraw(argv[1])
        return rc
    as_json = "--json" in argv
    args = [a for a in argv if a != "--json"]
    tracker_file = None
    if "--tracker" in args[:-1]:
        at = args.index("--tracker")
        tracker_file = args[at + 1]
        del args[at:at + 2]
    if len(args) != 1:
        print("usage: frontier.py [--json] [--tracker <track.md>] <issues-dir> | claim <issues-dir> <NN> <name>", file=sys.stderr)
        return 1
    tickets, errors = load(args[0], tracker_file)
    for e in errors:
        print("frontier: " + e, file=sys.stderr)
    if tickets is None or errors:
        return 2
    locate(tickets)
    out = classify(tickets)
    print(json.dumps(out, indent=2) if as_json else as_text(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
