# Review: agentview feat/40-role-label, round 1 (concierge chip on the FleetView tile)

Repo `/home/tiroir/Projects/agentview-wt/40`, commit b9a20e7 against origin/dev. Files: `fleet.py`, `index.html`, `tests/test_concierge_tag.py`.

## Verdict

**Changes requested.** The chip never shows up on a real machine: the pane format FleetView asks tmux for is not the format Claude Code records (finding 1, class a). Everything else is sound or minor.

## Findings

### 1. (a) The pane key format does not match what is recorded, so the chip never matches: VERIFIED

- `m["tmux"]` comes from `rec.get("tmux")` in `providers/claude.py:1075`. `rec` is a record in `~/.claude/sessions/<pid>.json`, which Claude Code writes itself. Neither `providers/registry.py` nor `cc-agent-names/scripts/registry.py` builds this field; `cc-agent-names/scripts/roster.py:23` only reads it back.
- The live records have the form `session:@window_id.%pane_id`, for example `10:@1.%29` and `boss-boss-efficiency:@10.%44`. The codex provider's docstring says the same thing (`providers/codex.py:735`, "`session:@window.%pane`").
- `_pane_roles` builds its keys as `#{session_name}:#{window_index}.#{pane_index}`, for example `10:10.1`. The two sets never overlap.
- Checked live: pane `%29` carries `@worker_role=concierge` and is listed as `10:10.1`, while its session's record says `10:@1.%29`. So `is_concierge` is False for the one real concierge.
- The recorded window id is stale too. tmux now reports `%29` as `10:@4.%29`, because the pane moved windows after the session started. Matching on the whole `session:@window.%pane` string would also miss it.
- Fix: key on the pane id alone. Use `-F "#{pane_id}\t#{@worker_role}"` and compare it with `m["tmux"].rpartition(".")[2]`. Pane ids are unique per server and survive window moves and renames.

### 2. (d) The real-tmux test proves the wrong contract: VERIFIED

`RealTmux.test_the_pane_target_the_registry_records_is_the_one_the_tag_reads` asserts `frozenset({"t:0.0"})`. That is FleetView's own format, never a value the registry records. This is how finding 1 passed: the test compares `_pane_roles` with itself. It should build a recorded-style value (`#{session_name}:#{window_id}.#{pane_id}`, as Claude Code writes it) and assert that `is_concierge` is True for a row carrying that value.

### 3. (d) The test leaves stale module state behind: VERIFIED

The test calls `fleet._pane_roles(now=1e9 + 100)`, which sets `_ROLES["at"] = 1e9+100`. Every later real call in the same process uses `time.monotonic()`, which is far below that number. `now - at` is then negative and below 5, so it returns `{"t:0.0"}` from a dead test server for the rest of the run. No current test hits this (the `Tag` tests stub `_pane_roles`), but it is a trap. Reset `_ROLES` in a cleanup.

### 4. `tags` is not used for any logic other than display: VERIFIED none (no finding)

- `index.html:904` and `:907` pick the column's lead tile with `tags.includes("boss")`. They test only `"boss"`, so the new `"concierge"` value cannot change that choice.
- `index.html:948` and `:977` only render the tags as chips.
- `fleet.py:1073` (`pill_of`) copies `tags` onto the pill.
- No Python code reads `tags` for logic.
- `name` stays `m["name"]`: the tile and the member row keep the bare address, and the test asserts it.

### 5. (c) Thread safety of `_ROLES`: VERIFIED safe on the production path

`tile_of` runs only from `fleet.roster` → `columns_of` → `_column`, and `poll.round` holds `fleet.POLL` around all of it (`poll.py:30`). So `_ROLES` is never mutated by two threads at once. Without the lock, the worst case is two `list-panes` calls and one stale read, because `at` is set before the subprocess runs. Nothing gets corrupted.

### 6. (c) Cost per poll: VERIFIED small

`is_concierge` runs once per tile. Only the first call in a 5-second window starts a subprocess; the rest are a dict lookup and a frozenset membership test. That is one `tmux list-panes -a` per 5 s, against a poll every 3 s. If the tmux server hangs, the call is capped at `timeout=2`. That 2 s is spent inside the `POLL` lock and the 1.5 s "roster" timer, so a hung server would stall one round in two. That is far-fetched: `tmux list-panes` normally answers in milliseconds.

### 7. With no tmux, nothing breaks and no chip shows: VERIFIED

- No binary: `OSError`, caught, gives an empty set.
- No server: non-zero exit, gives an empty set.
- Hang: `TimeoutExpired`, a `SubprocessError`, gives an empty set.
- Each failure is cached for 5 s, so a missing tmux does not mean a fork on every call.

### 8. (d) Style

- The `tags` line in `tile_of` is now about 130 characters, longer than the lines around it.
- The `l.endswith("\tconcierge")` filter is correct for the current format. It becomes `split("\t")[1] == "concierge"` once the format changes.

## Tests run

Load was 6.08 when they ran. Ran only `tests/test_concierge_tag.py`: 5 passed in 0.39 s. They pass because of findings 2 and 3, not because the feature works.
