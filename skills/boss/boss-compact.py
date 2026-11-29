#!/usr/bin/env python3
"""Compaction hooks for boss sessions — the boss compacts, so make it survivable.

A boss runs with --autocompact 200k (bin/boss-start). Compaction summarises;
what the summary drops is gone. Two events let us steer that:

  PreCompact               Nothing useful to say. This hook used to emit an
                           additionalContext hint; PreCompact does not accept
                           hookSpecificOutput at all, so every compaction failed
                           validation with "expected one of PreToolUse |
                           UserPromptSubmit | ...". It now stays silent. Only
                           the top-level fields (continue, suppressOutput,
                           stopReason, decision, reason, systemMessage) are
                           legal here, and none of them carry context.
  SessionStart (compact)   Fires after the compaction, and its output is
                           injected into the fresh context. This is the one we
                           rely on.

The files on disk are the source of truth; the injection is a cache of what the
boss needs before its first tool call. Claude Code does not deliver a large
`additionalContext`: one over its limit (10.1 KB was refused) is saved under the
transcript's `tool-results/` and the model gets a 2 KB preview, which on 42 real
compactions (2026-11-29) was the restore head and the top of the ticket graph.
So the injection carries inline what every branch needs (Outcome, Done when,
Pause when; Roster, Open blockers), points at both files for the rest, and stays
under BOUND, cut at a line with a pointer when the inline set is bigger.

Active only for sessions registered as a boss, with a track name in the marker:
    ~/.claude/pm/.boss-sessions/<session_id>   contains <track>
(SKILL.md session start, step 2, writes it.) Any other session: silent exit 0.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import boss_store  # noqa: E402

BOUND = 6 * 1024   # whole additionalContext, in bytes. Claude Code persisted a
                   # 10.1 KB one to a file and showed the model a 2 KB preview
                   # (measured 2026-11-29); the exact threshold was not measured.

GOAL_INLINE = ("## Outcome", "## Done when", "## Pause when")
TRACKER_INLINE = ("## Roster", "## Open blockers")

RESTORE_HEAD = (
    "You are the /boss of track `{track}`, just compacted. The compaction "
    "summary is lossy; the objective and tracker files on disk are the "
    "authority. Below is what you need before your first tool call; the rest "
    "stays in the files.\n\n"
    "The restore is done when you have run `boss-lifecycle.sh list --mine` "
    "(then plain `list` for anything unowned), read Open blockers below, and "
    "read the parts of the files your next action needs.\n\n"
    "- Work in flight stays with its worker: `list --mine` shows it, and its "
    "report arrives by message.\n"
    "- An open blocker's escalation ladder resumes from the T+0 recorded in "
    "the tracker.\n\n"
    "Read `{tracker}` before dispatching or answering about a ticket "
    "(decisions in force, in flight, pending, provisional GO).\n"
    "Read `{goal}` before choosing the next ticket "
    "(ticket graph, next in priority order, constraints, deliverables).\n\n"
)

GOAL_HEAD = "--- {name}: the objective, excerpt ---\n"
LIVE_HEAD = "\n--- {name}: live state, excerpt ---\n"


def sections(text):
    """`[(heading_line, section_text)]` for each `## ` heading outside a code fence."""
    out, cur, fence = [], None, False
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and line.startswith("## "):
            cur = [line.rstrip("\n"), line]
            out.append(cur)
        elif cur is not None:
            cur[1] += line
    return [(h, body) for h, body in out]


def pick(text, path, names):
    """The sections whose heading starts with each of `names`, in that order.

    A heading matches on its prefix (`## Roster (2026-11-22 17:15)` is the
    Roster), as long as the next character does not extend the word. A section
    that is not there is named as missing, never dropped in silence.
    """
    found = sections(text)
    parts = []
    for name in names:
        body = next((b for h, b in found
                     if h.startswith(name)
                     and not h[len(name):len(name) + 1].isalnum()), None)
        if body is None:
            body = f"{name}\n(missing: {path} has no `{name}` section)\n\n"
        elif not body.endswith("\n"):
            body += "\n"
        parts.append(body)
    return "".join(parts)


def bound(out, cut_at, goal_path, tracker_path):
    """`out` whole when under BOUND, else cut at a line boundary with a pointer.

    `cut_at` is where the tracker part starts: a cut before it names the goal file.
    """
    if len(out.encode("utf-8")) < BOUND:
        return out
    marker = "\n[cut at 6 KB: read {path}]\n"
    room = BOUND - len(marker.format(path=max(str(goal_path), str(tracker_path),
                                              key=len)).encode("utf-8")) - 1
    head = out.encode("utf-8")[:room].decode("utf-8", "ignore")
    if "\n" in head:
        head = head[:head.rindex("\n") + 1]
    path = goal_path if len(head) < cut_at else tracker_path
    return head + marker.format(path=path)


def track_for(sid):
    return boss_store.track_of(sid) or None


def main():
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0

    track = track_for(payload.get("session_id") or "")
    if not track:
        return 0                               # not a boss, or no track claimed yet

    event = payload.get("hook_event_name") or ""

    if event == "PreCompact":
        # Silent by design. PreCompact accepts no hookSpecificOutput, so the
        # hint this used to print was rejected on every compaction and steered
        # nothing. The SessionStart branch below is what actually restores the
        # boss, and it runs after the summary rather than trying to shape it.
        return 0

    if event == "SessionStart":
        # The field is `source` — verified against the hooks reference, where
        # SessionStart matches on startup|resume|clear|compact|fork. This read
        # `trigger` before, which is never present, so the condition was always
        # false and nothing was injected after a compaction: a silent failure
        # that looked exactly like a hook that had run and found nothing to do.
        # `trigger` is still accepted in case the name ever moves back. When
        # neither key is present we proceed, because settings.json gates this
        # hook with matcher "compact" already.
        why = payload.get("source") or payload.get("trigger") or ""
        if why and why != "compact":
            return 0
        goal_path = boss_store.objective_path(track)
        tracker_path = boss_store.tracker_path(track)

        # The objective first. A compaction summary reliably keeps the recent
        # tactical thread and drops the standing outcome, which is the wrong way
        # round: the thread can be rebuilt from the tracker, the outcome cannot.
        goal = boss_store.read_objective(track)
        if goal is None:
            goal = (f"(no objective file for {track} — run `boss-goal init {track}` "
                    f"and fill it in before dispatching anything else)\n")
        else:
            goal = pick(goal, goal_path, GOAL_INLINE)

        body = boss_store.read_tracker(track)
        if body is None:
            body = (f"(tracker {tracker_path} could not be read"
                    f" — run boss-tracker show {track})\n")
        else:
            body = pick(body, tracker_path, TRACKER_INLINE)

        head = (RESTORE_HEAD.format(track=track, goal=goal_path, tracker=tracker_path)
                + GOAL_HEAD.format(name=goal_path.name) + goal)
        out = head + LIVE_HEAD.format(name=tracker_path.name) + body
        out = bound(out, len(head), goal_path, tracker_path)
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": out,
        }}))
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
