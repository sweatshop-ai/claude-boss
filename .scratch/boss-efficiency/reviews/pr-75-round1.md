# PR 75 review, round 1: ticket 40, concierge role in the pane title

Branch `feat/40-role-label` (one commit, 529e9df) against `origin/main`, worktree
`/home/tiroir/Projects/boss-plugin-wt/40`. Diff: `mirror_name` in
`skills/boss/boss-lifecycle.sh`, plus two tests in `test_boss_lifecycle.py` and one in `test_fleet.py`.

## Verdict

Approve. No class a findings. The label goes only into `@custom_title`, and nothing in the repo
reads `@custom_title`. One class b display finding and a few class d notes, none blocking.

## Findings

### 1. Who reads `@custom_title`: nobody in the repo. VERIFIED
`grep -rn custom_title` over the worktree, excluding `.git`, finds only the writer
(`boss-lifecycle.sh:168`), the new tests and the ticket file in `.scratch`. The only reader is
`~/.tmux.conf:54` (`pane-border-format`), outside the repo. It is display only: it prints
`@worker_name`, then ` — `, then `@custom_title`. So the border reads `Wanda — Wanda [concierge] — dir`.
The doubled name was already there before this PR (`Wanda — Wanda — dir`). Class d.

### 2. The label cannot reach `@worker_name` or a name resolver. VERIFIED
- `@worker_name` is set from `$n` (the bare `agent_name`), and `$shown` is used only in the
  `@custom_title` line (`boss-lifecycle.sh:164-168`).
- `mirror_name` prints `$n`, not `$shown`, so its callers `cmd_spawn` (line 311), `cmd_claim`
  (line 322) and `settle_name` get the bare name.
- Readers of the name: `fleet.py` FORMAT (`@worker_name`, `@worker_role` only, line 68-70),
  `routines/boss-workers-watch.sh:59` (`#{@worker_name}`), and `agent_name`, which goes through
  `boss-panes.py` and never through tmux titles. `grep pane_title` finds no reader in the repo.

### 3. Shell: `[[ ... ]] && shown=...` under `set -euo pipefail` is safe. VERIFIED
A failing command on the left of `&&` does not trigger errexit. The line is not the last one in
the function, so it does not set the function's return status either. Checked with a small
`set -euo pipefail` function, run both as a plain call and inside `$(...)`: both print the
unchanged default and carry on. The `pane_prop ... 2>/dev/null || true` inside the substitution
keeps a tmux failure from aborting the function. Every expansion is quoted. The two `set-option`
calls stay plain commands, so a failed set still stops `settle_name` (the existing
`test_a_mirror_that_fails_fails_the_restart` passes, inside the 70 tests in that file; only the
`-k title` subset was run here: 2 passed).

### 4. Order: the role is set before the mirror on every path. VERIFIED
`cmd_spawn` sets `@worker_role` at line 296 and calls `mirror_name` at line 311. `cmd_restart`
and `cmd_move` re-set the role (lines 529, 553) after `cmd_retire` and before `settle_name`.

### 5. Class b (display only): a retired pane that is kept keeps the `[concierge]` title. VERIFIED (read)
`cmd_retire` without `--kill` unsets `@worker_role` (line 515), but neither `@custom_title` nor
`@worker_name` is cleared. The kept pane goes on showing `Name [concierge] — dir` after it has
stopped being a concierge, until the next `mirror_name` (a claim or a spawn into it) rewrites it.
The stale `@worker_name` was already there before this PR; the stale role label is new. Nothing
reads it except the border, so it is a display issue only. A fix, if wanted: on retire, also unset
`@custom_title`, or rewrite it without the label.

### 6. The tests prove it. VERIFIED (ran; mutation reasoning from reading the stub, not run)
- `test_a_concierge_title_carries_its_role_but_its_address_stays_bare`: the stub tmux answers
  `#{@worker_role}` from the `role` file, keyed on the exact format string. So renaming the
  option in `mirror_name` would fail the `[concierge]` assertion. Writing `$shown` into
  `@worker_name` would pass `assertIn("... @worker_name Wanda")` (a substring match), but the
  `assertNotIn("[concierge]", ...)` over the `@worker_name` calls catches it. Exactly one title
  write is asserted.
- `test_a_plain_worker_title_is_its_bare_name`: checks only that no `[` appears. That is weak
  but enough for the bare case. Class d.
- `test_fleet.py::test_the_pane_listing_reads_the_address_not_the_title`: a static guard on
  `fleet.FORMAT`. It keeps a future change from reading the title, but proves nothing at run time.
  Class d.
- Both tests run on restart only. Spawn and claim reach the same `mirror_name`, so one path
  covers the function. Class d.

Runs (load 6.44, under 8): `pytest -q skills/boss/test_boss_lifecycle.py -k title`: 2 passed;
`pytest -q skills/boss/test_fleet.py`: 19 passed.

## Classes

| # | Finding | Class |
|---|---|---|
| 5 | A kept retired pane keeps the `[concierge]` title | b (display only) |
| 1 | The border shows the name twice (it already did before this PR) | d |
| 6 | The plain-worker test and the fleet FORMAT test are weak or static | d |
| 6 | Only the restart path is tested | d |

NOT FOUND: any reader of `@custom_title` inside the repo; any path from `$shown` to
`@worker_name`, to stdout or to a resolver; any set -e abort.
