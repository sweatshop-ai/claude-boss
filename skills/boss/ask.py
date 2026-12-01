#!/usr/bin/env python3
"""boss-ask: a question to the owner as a card in FleetView, and the answer read back.

    boss-ask <track> <id> --asker <name> [--option 'label::description']... [--recommend <label>]
             [--multi]                      ask; the question's text comes on stdin
    boss-ask <track> <id> --wait            block until answered, print one line, exit
    boss-ask <track> <id> --withdraw        take an unanswered card down
    boss-ask <track> --list                 each question: open, or its answer

The files, in `$CLAUDE_CONFIG_DIR/pm/questions/<track>/` (agentview reads and answers them):

    <id>.json         {"v": 1, "id", "track", "sid", "asker", "asked_at", "text", "multi",
                       "options": [{"label", "description"?, "recommended"?}]}
    <id>.answer.json  {"v": 1, "id", "answered_at", "choices": [label], "text", "no_answer"}
    <id>.read         empty: --wait has printed the answer
    <id>.withdrawn    the question, after --withdraw: the id stays taken

A question is open while it has no answer file. `sid` is the asking session, whose row rings.
An answer settles a choice and is never consent: any session of this machine can write the file.
"""
import argparse
import contextlib
import fcntl
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

import boss_store
from owner_command import needs_paste

# q and a number: a blocker line names its card by this word, so it cannot be one of prose
ID_RE = re.compile(r"q[0-9]{1,6}\Z")
ANSWER_KEYS = {"choices", "text", "no_answer"}     # an answer says at least one of them
TEXT_MAX = 4000
LABEL_MAX = 80
DESCRIPTION_MAX = 300
OPTIONS_MAX = 12
POLL_S = 1.0


class Refused(Exception):
    pass


def questions_dir(track, cfg=None, pm=None):
    """`pm`: the track directory itself, when a caller (the ladder timer) is pointed away from the default."""
    return (Path(pm) if pm else boss_store.pm_dir(cfg)) / "questions" / track


def paths(track, id, cfg=None, pm=None):
    """The question, answer and read-mark files of one question."""
    d = questions_dir(track, cfg, pm)
    return d / (id + ".json"), d / (id + ".answer.json"), d / (id + ".read")


def withdrawn_path(question):
    return question.with_suffix(".withdrawn")


def ids(track, cfg=None, pm=None):
    return sorted(p.stem for p in questions_dir(track, cfg, pm).glob("*.json") if ID_RE.match(p.stem))


def write_whole(path, body, new=False):
    """Written beside, then put in place: a reader never sees half a file. `new`: only where
    there is none (FileExistsError)."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".ask-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(body, fh)
        (os.link if new else os.replace)(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


@contextlib.contextmanager
def locked(track):
    """One writer of a track's question files at a time: ask, withdraw and a restart's re-ring."""
    d = questions_dir(track)
    d.mkdir(parents=True, exist_ok=True)
    with open(d / ".lock", "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)              # released on close
        yield


def one_line(text):
    return " / ".join(part.strip() for part in str(text).splitlines() if part.strip())


def answer_line(id, answer):
    """The words the concierge sends, so a boss handles both alike."""
    typed = one_line(answer.get("text") or "")
    if answer.get("no_answer"):
        head, said = "NO ANSWER", ["the owner pressed 'no answer'", typed]
    else:
        head, said = "ANSWER", [one_line(", ".join(answer.get("choices") or [])), typed]
    return "%s %s: %s" % (head, id, ". ".join(s for s in said if s))


def read_answer(track, id, cfg=None, pm=None):
    """The answer, or None while there is none."""
    path = paths(track, id, cfg, pm)[1]
    try:
        answer = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as e:
        raise Refused("%s cannot be read: %s" % (path, e))
    choices = answer.get("choices", []) if isinstance(answer, dict) else None
    if not (isinstance(answer, dict) and ANSWER_KEYS & answer.keys() and isinstance(choices, list) and all(isinstance(c, str) for c in choices)
            and isinstance(answer.get("text", ""), str)):
        raise Refused("%s is not an answer" % path)
    return answer


def options_of(specs, recommend):
    options = []
    for spec in specs:
        label, _, description = (part.strip() for part in spec.partition("::"))
        if not label or len(label) > LABEL_MAX or label.splitlines() != [label]:
            raise Refused("an option needs a label of one line, at most %d characters: %r" % (LABEL_MAX, spec))
        if len(description) > DESCRIPTION_MAX:
            raise Refused("a description is at most %d characters" % DESCRIPTION_MAX)
        if any(o["label"] == label for o in options):
            raise Refused("two options are labelled %r" % label)
        options.append(dict({"label": label}, **({"description": description} if description else {})))
    if len(options) > OPTIONS_MAX:
        raise Refused("at most %d options" % OPTIONS_MAX)
    if recommend is not None:
        named = [o for o in options if o["label"] == recommend]
        if not named:
            raise Refused("--recommend %r names no option" % recommend)
        named[0]["recommended"] = True
    return options


def ask(track, id, asker, text, specs=(), recommend=None, multi=False):
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    if not sid:
        raise Refused("CLAUDE_CODE_SESSION_ID is unset: no row could ring for the card")
    text = text.strip()
    if not text:
        raise Refused("the question's text comes on stdin, and there is none")
    if len(text) > TEXT_MAX:
        raise Refused("the text is at most %d characters" % TEXT_MAX)
    if text.startswith("CONSENT:"):
        raise Refused("consent is never a card: ask with AskUserQuestion in your own turn")
    options = options_of(specs, recommend)
    if multi and not options:
        raise Refused("--multi needs options")
    if needs_paste("\n".join([text, *(v for o in options for v in (o["label"], o.get("description", "")))])):
        raise Refused("the owner would type a command (after `$ `) and no Paste is named: make the "
                      "Paste on your own card first and name its title in the question")
    question, answer, read = paths(track, id)
    used = "%s was already used in this track: take a new id" % id
    body = {"v": 1, "id": id, "track": track, "sid": sid, "asker": asker, "asked_at": time.time(),
            "text": text, "multi": multi, "options": options}
    with locked(track):
        if answer.exists() or withdrawn_path(question).exists():
            raise Refused(used)
        try:
            write_whole(question, body, new=True)
        except FileExistsError:
            raise Refused(used)
        read.unlink(missing_ok=True)


def ring_for_me(question):
    """The session that waits is the one whose row must ring: a boss restarted since it asked."""
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    try:
        body = json.loads(question.read_text(encoding="utf-8"))
        if sid and body.get("sid") != sid:
            write_whole(question, dict(body, sid=sid))
    except (OSError, ValueError, AttributeError, TypeError):
        pass                                        # gone or not a question: `wait` says so


def wait(track, id):
    question, answer_file, read = paths(track, id)
    if not (question.exists() or answer_file.exists() or withdrawn_path(question).exists()):
        raise Refused("%s was never asked in track %s" % (id, track))
    if question.exists() and not answer_file.exists():
        with locked(track):                         # a withdrawn card is not written back
            ring_for_me(question)
    while True:
        there = question.exists()
        answer = read_answer(track, id)             # read after: an answered one is never "withdrawn"
        if answer is not None:
            print(answer_line(id, answer), flush=True)
            read.touch()
            return
        if not there:
            print("NO ANSWER %s: the question was withdrawn" % id, flush=True)
            return
        time.sleep(POLL_S)


def withdraw(track, id):
    question, answer = paths(track, id)[:2]
    answered = "%s is answered already: read it with --wait" % id
    with locked(track):
        if answer.exists():
            raise Refused(answered)
        try:
            os.replace(question, withdrawn_path(question))
        except FileNotFoundError:
            raise Refused("%s is not an open question of track %s" % (id, track))
        if answer.exists():                         # clicked meanwhile: the click wins
            os.replace(withdrawn_path(question), question)
            raise Refused(answered)


def cards(track, cfg=None, pm=None):
    """{id: "open" | "answered"} for the questions whose answer nobody has read yet."""
    out = {}
    for id in ids(track, cfg, pm):
        _, answer, read = paths(track, id, cfg, pm)
        if not read.exists():
            try:
                out[id] = "open" if read_answer(track, id, cfg, pm) is None else "answered"
            except Refused:
                pass                # one that cannot be read is no card: its blocker is pressed again
    return out


def listing(track):
    for id in ids(track):
        try:
            answer = read_answer(track, id)
        except Refused as e:
            yield "%s unreadable: %s" % (id, e)
            continue
        yield "%s open" % id if answer is None else answer_line(id, answer)


def main(argv):
    ap = argparse.ArgumentParser(prog="boss-ask", description=__doc__.splitlines()[0])
    ap.add_argument("track")
    ap.add_argument("id", nargs="?")
    ap.add_argument("--asker")
    ap.add_argument("--option", action="append", default=[], metavar="LABEL[::DESCRIPTION]")
    ap.add_argument("--recommend", metavar="LABEL")
    ap.add_argument("--multi", action="store_true")
    how = ap.add_mutually_exclusive_group()
    for flag in ("--wait", "--withdraw", "--list"):
        how.add_argument(flag, action="store_true")
    args = ap.parse_args(argv)
    try:
        if not boss_store.valid_track(args.track):
            raise Refused("not a track name: %r" % args.track)
        if args.list:
            for line in listing(args.track):
                print(line)
            return 0
        if not args.id or not ID_RE.match(args.id):
            raise Refused("an id is q and a number, as q7: %r" % args.id)
        if args.wait:
            wait(args.track, args.id)
        elif args.withdraw:
            withdraw(args.track, args.id)
        else:
            if not args.asker:
                raise Refused("--asker <your name> is needed: the card says who asks")
            ask(args.track, args.id, args.asker, sys.stdin.read(), args.option, args.recommend, args.multi)
            print("asked %s: now run `boss-ask %s %s --wait` in the background" % (args.id, args.track, args.id))
        return 0
    except Refused as e:
        print("boss-ask: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
