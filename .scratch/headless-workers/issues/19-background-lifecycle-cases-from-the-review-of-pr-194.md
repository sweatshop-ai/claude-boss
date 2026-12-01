# 19: Background lifecycle cases from the review of PR 194

**Claimed by:** Bodhi 2026-12-01 22:28

**Status:** done (PR 205, merge 9235d3c, 0.38.8)

**Blocked by:** 02

Rounds one and two of the review of PR 194 found these; they were judged unusual enough, or equal to what a pane worker
already does, to leave out of that PR.

- `restart bg:<jobId>` starts the replacement without the spawn lock or the memory floor, as `restart <pane>` does.
- A boss whose track a newer boss has taken over can still `spawn --bg` on it; the fleet then gives the worker to
  the newer boss.
- The name hint is assigned after the start (`--session-id` is ignored with `--bg`). A naming hook that runs first
  tells the worker another name than the one recorded. Not seen live.
- The brief travels as an argument of `claude`, so another local user can read it in the process list.
- A folder with a tab or a newline in its path is recorded with spaces by `boss_bg.py get`, so `restart` looks
  for another folder.
- A claude refusal that prints a folder name holding a newline can put a `backgrounded <id>` line at the start
  of a line, and the id would then be discarded.
- A brief that grows during `restart --wait-idle`, after its size was checked, can still be too long.
- With `TMUX` set and `TMUX_PANE` unset the ownership check passes, as for a pane worker.

## Outcome

| Case | Result |
|---|---|
| `restart bg:` without spawn lock or floor | Fixed: it takes the lock and checks the floor before the old worker is touched, and settles after (tests: memory floor, spawn lock). Under `--wait-idle` only the floor is checked up front and the lock is taken after the old worker is gone, so the wait does not starve other bosses (test). Known limit, accepted: there a lock timeout (60 s) or a floor that drops during the wait leaves the old worker already stopped; a spawn lock is held for seconds, so this is rare, and the refusal names the restart as failed |
| Boss whose track a newer boss took over | Fixed: `boss_bg.py track` exits 5 and `spawn --bg` refuses (test). `restart bg:` needs nothing: the fleet owner of the worker is the newer boss, so the ownership check already refuses |
| Name hint assigned after the start | Closed, cannot be fixed here: `--bg` ignores `--session-id`, so the hint can only be set once the job exists, and a hook that runs in between cannot be ruled out. `agent-name set` runs at once to keep the window short; not seen live |
| Brief readable in the process list | Closed: `claude --bg` takes its prompt only as an argument (its stdin is the daemon's); the pane launch types it on a command line as well. Accepted risk: a brief names files and tickets, no secrets, by rule |
| Folder with a tab or newline | Fixed: `spawn --bg` refuses such a folder (test), and `restart bg:` of an older row that holds one refuses with the worker kept instead of looking for another folder (test) |
| Refusal printing a folder with a newline | Closed by the same refusals: claude never runs on such a folder, new or from a row (tests) |
| Brief growing during `--wait-idle` | Fixed: the brief is read once at argument parsing and that text is sent (test) |
| `TMUX` set, `TMUX_PANE` unset | Fixed for `bg:` commands: a caller with no pane no longer passes the ownership check; `--force` still does (test). Pane workers keep their rule |

## Done when

- [x] Each case is fixed with a test, or closed here with the reason
