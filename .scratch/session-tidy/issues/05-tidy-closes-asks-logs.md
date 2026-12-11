# 05: /tidy closes finished sessions, asks the owner the rest, and keeps a log

**What to build:** `/tidy` acts on the table (decided with the owner, 2026-12-09):

- **Closes without asking:** a session with no running boss that says it can be closed and passes
  the git checks: tmux panes through the boss lifecycle `retire --require-idle` (killing the pane,
  ticket 01), background sessions through `claude stop`. A boss that says it is finished closes
  the same way.
- **Delegates:** a running boss is asked to retire its own finished workers; `/tidy` never
  closes another boss's worker.
- **Kills bare-shell tmux sessions:** sessions whose panes all run an idle shell. A pane running
  anything else (ssh) is kept and reported.
- **Never closes:** its own pane; a session outside tmux (reported, the owner closes the window).
- **Asks the owner, in one AskUserQuestion dialog at the end, one recommended answer each:**
  a session with a question pending to him (answer now / drop it and close / keep open, with the
  question quoted), a session in state waiting, a session with unpushed or uncommitted work of its
  own, a session with no answer, a pane attached to a tmux client.
- **Logs:** appends the run to `~/.claude/pm/tidy-log.md`, one block per run: session id, name,
  folder and its final table row, so `claude --resume <id>` brings any of them back.
- **Offers git housekeeping:** when worktrees or branches were left behind, the run ends by
  offering a git housekeeping run (`reporting-unmerged-branches` today; a dedicated housekeeping
  skill is a separate follow-up).

Closed rows keep their open next step and say who carries it now (the owner, another session, or
"nobody: finished").

**Blocked by:** 01: The boss kills the pane when it retires a worker; 04: /tidy asks idle sessions and fills in the table; 07: The owner's live /tidy run

**Claimed by:** Signe 2026-12-09 16:51

**Status:** in-progress

- [x] A finished, unowned, checked session is closed (background) and its row says closed
  2026-12-09 owner-present run: 2 background sessions stopped through `claude stop`, rows "closed (stopped)", logged in `~/.claude/pm/tidy-log.md` (run 23:13). Both closed on the owner's answer (`--owner-close`); the run had no close without a question.
- [ ] The same for tmux
  Open: the 2026-12-09 run closed no tmux session. Fixture tests cover the decision, the guards and the row (`skills/tidy/test_tidy_close.py`, Closes, FreshChecks, FinalRows).
- [x] A running boss's workers are only retired by that boss
  `test_tidy_close.py` Boss: a worker of a running boss becomes a message to that boss, a busy boss keeps the worker, no close argv is built.
- [ ] Bare-shell tmux sessions are killed; a pane with a running process is kept and reported
  Open: the 2026-12-09 run killed no bare-shell tmux session. Fixtures: BareShellsAndOthers, and Guards (a pane or a background job running now keeps the session).
- [x] The /tidy session's own pane and sessions outside tmux are never closed
  `test_tidy_close.py` Self and BareShellsAndOthers, with `act --execute` refusing when /tidy is unidentified; the run reads the live sessions again before each close.
- [ ] All questions for the owner come in one dialog at the end, each with a recommendation
  Open: on 2026-12-09 `/tidy` ran in a boss session, where `AskUserQuestion` is refused, so the questions went out as separate cards. `decide` builds the questions (recommended option first, at most 4 per dialog, the rest deferred and shown as kept); the dialog itself is the skill's step 9.
- [x] Each run appends a block with resume ids to `~/.claude/pm/tidy-log.md`
  `test_tidy_close.py` Log runs the CLI end to end against a temporary config directory: one block per run with `claude --resume <id>` lines; a dry run writes nothing.
- [x] Leftover worktrees or branches lead to the git housekeeping offer
  Step 12 of the skill; the plan-only run on the live survey reported the offer true.

## Notes

- 2026-12-09, after the first live run: a worker of a running boss no longer reaches the owner as a question (it is kept and reported; the owner check now runs before the question), and every owner question leads with project and task and carries a preview (branch, task, last request and reply, owner, last activity, context size, files at stake, why it is asked, what each choice does); the skill prints a plan table before the dialog.
