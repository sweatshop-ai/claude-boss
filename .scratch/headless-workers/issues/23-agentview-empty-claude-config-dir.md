# 23: agentview: an empty CLAUDE_CONFIG_DIR is the working directory

**Claimed by:** Ciro 2026-12-01 22:54

**Status:** done (agentview PR 61, merge 1be7563)

**Blocked by:** 11

## What it does

For agentview (thinkingtoo/agentview), from ticket 11, review round 1 of PR 59. `providers/claude.py`
`claude_dir()` reads `os.environ.get("CLAUDE_CONFIG_DIR", ...)`: an empty value gives the server's working
directory, while `boss-ask`, `boss_store` and `providers/registry.py` treat it as unset (`~/.claude`). FleetView then
misses every question and tracker. Existing behaviour, not from PR 59.

## Done when

- [x] An empty `CLAUDE_CONFIG_DIR` means `~/.claude` in `claude_dir()` (test).
