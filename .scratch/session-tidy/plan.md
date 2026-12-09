# Session tidy: plan

Decided with the owner on 2026-12-09 in a grilling session (questions Q1 to Q24), after a manual
tidy of the laptop's open Claude sessions. The tickets in `issues/` cut this plan.

## Part A: a boss keeps its own panes tidy (claude-boss)

Tidying a boss's panes is part of the boss's normal work, never something `/tidy` triggers.

- `retire` kills the pane by default; `--keep` keeps it. `restart` keeps relaunching in the same pane.
- On every pulse the boss kills the bare-shell panes in its **own** tmux session that hold no
  worker. It never touches another tmux session, nor a pane running anything (ssh, an editor).

## Part B: `/tidy`, a skill the owner types

A personal skill in `~/.claude/skills/tidy/` (it may move into claude-boss once it proves
generic). Run only when the owner types it; no schedule.

**Scope.** On this laptop: Claude sessions in tmux, background sessions, Claude in a terminal
outside tmux, tmux panes holding only an idle shell. Cloud sessions later.

**Reading state.** A script runs the outside checks and prints JSON (panes, background sessions
and their boss's ledger, idle time by FleetView's Finished rule of 120 minutes, git status and
commits ahead of origin per folder and worktree, bare shells). Then the skill asks the idle
sessions five lines: project; what it is on and whether it is finished; what's next, who takes it
and when; anything unsaved or open; can it be closed. Busy sessions are never messaged. Claims are
checked against git. Running bosses are asked for their workers, which finds sessions the
session list misses.

**Closing.**
- Closed without asking: a session with no running boss that says yes and passes the checks;
  bare-shell tmux sessions; a boss that says it is finished.
- A running boss retires its own workers; `/tidy` never closes another boss's worker.
- Kept and reported: a pane running anything other than an idle shell; a session outside tmux
  (the owner closes the window).
- Never closed: the session running `/tidy`.

**Questions for the owner**, in one dialog at the end, each with a recommended answer: a session
with a question pending to the owner (answer now / drop it and close / keep it open, the question
quoted), a session in state waiting, a session with unpushed or uncommitted work of its own, a
session with no answer after 5 minutes, a pane attached to a tmux client.

**The report.** One table grouped by project, projects with something on the owner first; within
a project, kept, then question, then closed. Columns: Who (name, boss, idle time), Repo (repo and
branch or worktree), Project (from the session's reply, else the boss track, else the folder),
Status (closed / kept with the reason / question), What's next (next step and who takes it),
When (a date, a condition, or "no date": never blank). Closed rows keep their open next step and
say who carries it now. Under the table: unowned files (listed with their age, never touched) and
worktrees or branches left behind, with the offer of a git housekeeping run.

**Leftovers** (a pending question, a draft only the owner sends, a Paste, a named follow-up) are
reported in chat. Where they go beyond chat is decided by the owner's separate what-next
wayfinder (a private repo; ask the owner); its answer will be recorded on ticket 04.

**Log.** Each run appends a block to `~/.claude/pm/tidy-log.md`: session id, name, folder and the
final row, so `claude --resume <id>` brings any closed session back.

## Out of scope (follow-ups)

- A git housekeeping skill for worktrees, branches and stashes (`/tidy` only offers to run one).
- Running `/tidy` on a schedule.
- Cloud sessions.
