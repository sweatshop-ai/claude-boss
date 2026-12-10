# 04: /tidy asks idle sessions and fills in the table

**What to build:** `/tidy` asks every idle session, through SendMessage, five short lines:
project; what it is on and whether it is finished; what's next, who takes it and when; anything
unsaved or open (paths, branches, PRs, drafts, Pastes, questions pending to the owner); can it be
closed. Running bosses are also asked for their workers, which finds sessions the session list
does not show (a background worker of a running boss, 2026-12-09). Busy sessions are never messaged. A session silent after 5
minutes shows "no answer" with what the outside checks found.

Replies fill Project, What's next and When. "When" is a date or a condition, whichever the
session can state, and "no date" when neither exists; it is never blank. Every claim is checked
against git: "pushed" means nothing ahead of origin, "nothing uncommitted" means a clean status.
A claim that fails is shown in Status.

Leftovers (a pending question, a draft only the owner sends, a Paste, a named follow-up) appear as
What's next rows with the owner as the one who takes them, and are reported in chat. Where they go
beyond chat is a ticket of the owner's what-next wayfinder (a private repo; ask the owner);
its answer is recorded here when it resolves.

**Blocked by:** 03: /tidy survey: read-only report of all open sessions

**Claimed by:** Signe 2026-12-09 16:41

**Status:** done

- [x] Idle sessions get the five-line question; busy ones get nothing (fixture tests `Plan` (tidy_merge.py plan; ~/.claude bbd5dac). Not yet run live on the fleet)
- [x] Each running boss is asked for its workers; workers it names are added to the table (fixture tests `BossWorkers` and `Plan.test_idle_boss_is_asked_for_workers_others_are_not`)
- [x] After 5 minutes a silent session shows "no answer" with its outside checks (fixture tests `NoAnswer` (both edges of the 5 minutes))
- [x] Project, What's next and When are filled from the replies; When is never blank (fixture tests `Replies.test_reply_fills_project_next_and_when`, `test_when_is_never_blank`)
- [x] Claims about pushed and uncommitted work are checked against git; a mismatch shows in Status (fixture tests `Claims` against temp git repos, git read at merge time)
- [x] Leftovers appear as rows on the owner and in the chat summary (fixture tests `Leftovers` (owner_rows, chat_leftovers); where they go beyond chat stays with the owner's what-next wayfinder)

## Comments

- 2026-12-10, from the one-whats-next wayfinder (`thinkingtoo/tiroir-work`, `.scratch/one-whats-next/issues/10-closed-session-leftovers.md`, resolved with the owner): where leftovers go beyond chat.
  - **The session writes, `/tidy` checks.** Before it answers "can be closed", the session writes each follow-up into its owner and commits that file: a `Party:` ticket in the effort it served; the `next:` of the `NEXT.md` work item it served; a comment on a client task's GitHub issue; otherwise a new work item under general follow-up in its repo's `NEXT.md` (created if missing), or `~/.claude/NEXT.md` for a session outside `~/Projects`. `/tidy` verifies the commit like "pushed" and never writes a work item; a missing write is a failed claim and the session stays open.
  - **Pending question:** the owner's choice "drop it and close" splits into "drop it" and "keep it as a work item" (a follow-up with `party: thierry`, `next: Decide: <title>`, the question quoted in `summary`). Never a `boss-ask` card.
  - **Gmail draft only the owner sends:** a follow-up with `party: thierry`, `next: Send the draft to <who> in Gmail`, `links:` the `authuser=` link from `open-gmail-draft.py --print`.
  - **Paste:** stays in FleetView, nothing written; a step that goes with it is a follow-up naming the Paste's title.
  - **When:** a condition naming a work item becomes `blocked_by:`; a date goes into the step text; "no date" adds nothing.

- 2026-12-10: `~/.claude/NEXT.md` is live as an explicit next_md source in work.toml (one-whats-next/13)
