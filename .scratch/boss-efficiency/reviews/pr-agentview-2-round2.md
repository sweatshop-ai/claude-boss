# agentview ticket 40 (concierge chip), round 2 review

Repo `/home/tiroir/Projects/agentview-wt/40`, branch `feat/40-role-label`, `git diff origin/dev...HEAD`
(commits b9a20e7, 2b5f160). Reviewed 2026-11-05.

## Verdict

No a or b findings. The fix matches the recorded form; the round 1 finding is closed.

## Checks

- **Recorded form matches: VERIFIED.** Of 24 records in `~/.claude/sessions/*.json`, 17 have a `tmux`
  field of the form `session:@window_id.%pane_id` (e.g. `10:@4.%4`, `boss-boss-efficiency:@10.%44`),
  7 have none. `is_concierge` takes `rpartition(".")[2]` -> `%44`, which is what
  `list-panes -F '#{pane_id}'` prints. Session names containing a dot do not break it (rpartition
  takes the last dot, and the pane id has none).
- **Live concierge found: VERIFIED.** `tmux list-panes -a` shows `%29 concierge`; `show-options -p -t %29`
  returns it, `show-options -w` says invalid: it is a pane option, as claude-boss stamps it
  (`set-option -p`, asserted in `skills/boss/test_boss_lifecycle.py:660`). `#{@worker_role}` therefore
  matches only that pane, not its window siblings.
- **Name stays the bare address: VERIFIED.** The diff only adds to `tags`; `name` is untouched, and
  `test_no_tag_reaches_the_name_the_page_sends_messages_to` checks the member row.
- **Tests use the recorded form: VERIFIED.** `main:@1.%2`, `main:@9.%2` (moved window), `main:@1.%3`,
  and the RealTmux case builds the target from `#{session_name}:#{window_id}.#{pane_id}` on a private
  server (own `TMUX_TMPDIR`, `TMUX` unset, socket path asserted inside tmp).
- **Module state reset: VERIFIED.** `Tag` restores `fleet._pane_roles` via addCleanup; `RealTmux`
  restores `_ROLES` and `os.environ`, and kills its private server with an explicit `env=`.
  Cleanup order (LIFO) is safe.
- **Tests run: VERIFIED.** Load 6.54; `pytest -q tests/test_concierge_tag.py`: 6 passed in 0.24 s.

## Findings

1. **c - 5 s stale answer.** A pane stamped right after a `list-panes` shows no chip for up to 5 s, and an
   unstamped one keeps it as long. Display only, self-heals on the next refresh: acceptable.
   The same holds for a tmux call that times out (2 s): the empty answer is cached for 5 s.
2. **d - other tests now call live tmux.** Every `tile_of` in the rest of the suite runs the real
   `_pane_roles`, i.e. `tmux list-panes -a` against Thierry's live server. Tests in
   `tests/test_projects.py` use targets like `boss-docs:@1.%2` and `@3.%5`; if the live server ever
   has a concierge on `%2` or `%5`, a tile there gains the tag. NOT FOUND as a current failure: the
   exact-tag assertions (`test_columns.py:127,131`, `test_codex_runs.py`) use sessions without a
   `tmux` field, and today the live concierge is `%29`. Suggest stubbing `_pane_roles` (or setting
   `_ROLES["at"]` far ahead) in `test_columns.Base.setUp` so the suite never reads the live server.
3. **d - `_ROLES` is shared across threads without a lock.** Worst case two threads both run
   `list-panes` in the same instant; the write is a single dict assignment of a frozenset. Harmless.
