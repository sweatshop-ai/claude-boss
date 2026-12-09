# 03: /tidy survey: read-only report of all open sessions

**What to build:** The owner types `/tidy` and sees every open session on the laptop in one table,
with nothing asked and nothing closed. A personal skill in `~/.claude/skills/tidy/` (may move
into claude-boss later) runs a script that prints JSON; the skill renders it.

Sessions covered: Claude in tmux panes, background sessions (`claude agents --json`), Claude in a
terminal outside tmux, and tmux panes holding only an idle shell. Cloud sessions are out of scope.

Outside checks per session: idle time (FleetView's Finished rule, 120 minutes, from
`agentview/GLOSSARY.md`), working folder and worktree, branch, uncommitted files, commits ahead of
origin, owning boss (from the pane's worker role; for a background worker, from its boss's
ledger `pm/<track>.bg-workers`, see CONTEXT.md).

The table, grouped by project (projects with something on the owner first; within a project: kept,
then question, then closed), with these columns:

| Column | Contents |
|---|---|
| Who | session name, its boss if a worker, idle time |
| Repo | repository and branch (worktree when used) |
| Project | client or track; in this ticket: boss track name, else folder name |
| Status | in this ticket: what the outside checks say (busy, idle, finished, bare shell) |
| What's next | empty in this ticket (filled by 04) |
| When | empty in this ticket (filled by 04) |

Under the table: unowned files (uncommitted files in a shared folder, with their age; listed,
never touched) and worktrees or branches left behind.

**Blocked by:** None (can start immediately)

**Claimed by:** Signe 2026-12-09 16:31

**Status:** in-progress

- [ ] The script lists tmux Claude panes, background sessions, Claude outside tmux and bare-shell panes, as JSON
- [ ] Each entry carries idle time, folder, branch, uncommitted count, ahead count and owning boss when known
- [ ] The script changes nothing (no message, no kill, no git write)
- [ ] `/tidy` renders the table grouped and ordered as above, with the unowned-files and worktrees lists
- [ ] Tests run the script against a fixture of panes and folders
