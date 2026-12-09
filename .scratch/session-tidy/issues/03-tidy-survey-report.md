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

**Status:** done

- [x] The script lists tmux Claude panes, background sessions, Claude outside tmux and bare-shell panes, as JSON (evidence: `python3 -I skills/tidy/tidy_survey.py` on the live laptop: kinds tmux, background, terminal in the output; fixture test `test_lists_every_kind` covers bare-shell and pane-other)
- [x] Each entry carries idle time, folder, branch, uncommitted count, ahead count and owning boss when known (evidence: fixture tests `test_idle_and_state`, `test_git_checks`, `test_owning_boss`, `test_local_only_branch_counts_unpushed_commits`: 25 passed)
- [x] The script changes nothing (no message, no kill, no git write) (evidence: `test_changes_nothing` (cfg, repo and index mtimes equal before/after), `test_script_never_names_a_write_command`; git runs with GIT_OPTIONAL_LOCKS=0 and core.fsmonitor=false; tmux gets only `list-panes`)
- [x] `/tidy` renders the table grouped and ordered as above, with the unowned-files and worktrees lists (evidence: `skills/tidy/SKILL.md` (table columns, order, unowned-files and left-behind lists))
- [x] Tests run the script against a fixture of panes and folders (evidence: `python3 -m pytest -q skills/tidy/test_tidy_survey.py` in `~/.claude` (script resolved to `/home/tiroir/.claude/skills/tidy/tidy_survey.py`): 25 passed)
