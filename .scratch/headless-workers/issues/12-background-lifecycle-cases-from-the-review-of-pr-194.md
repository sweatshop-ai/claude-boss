# 12: Background lifecycle cases from the review of PR 194

**Status:** open

**Blocked by:** 02

Round one of the review of PR 194 found these; they were judged unusual enough, or equal to what a pane worker
already does, to leave out of that PR.

- `restart bg:<jobId>` starts the replacement without the spawn lock or the memory floor, as `restart <pane>` does.
- A boss whose track a newer boss has taken over can still `spawn --bg` on it; the fleet then gives the worker to
  the newer boss.
- The name hint is assigned after the start (`--session-id` is ignored with `--bg`). A naming hook that runs first
  tells the worker another name than the one recorded. Not seen live.
- The brief travels as an argument of `claude`, so another local user can read it in the process list.
- A folder with a tab or a newline in its path is recorded with spaces by `boss_bg.py get`, so `restart` looks
  for another folder.

## Done when

- [ ] Each case is fixed with a test, or closed here with the reason
