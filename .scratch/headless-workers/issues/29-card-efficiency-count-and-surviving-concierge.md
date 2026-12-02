# 29: efficiency counts no boss-ask cards; a surviving concierge pane counts as a worker

**Claimed by:** Otilia 2026-12-02 00:06

**Status:** done (PR 210, merge bf8744f)

**Blocked by:** 16

## What it does

Two minor findings left by the Codex round on PR 209 (ticket 16).

## Done when

- [ ] `routines/boss_efficiency_core.py` counts each successfully created `boss-ask` card once on its track, and not `--wait`, `--list`, `--withdraw` or a failed attempt, so a track that asks only by card no longer reports zero questions in the weekly rate (test).
- [ ] A pane still carrying `@worker_role=concierge` after an upgrade is kept out of `fleet.workers()` (not counted against the cap, not offered tickets), and `retire`/`restart` still refuse it while it waits on a question (test).
