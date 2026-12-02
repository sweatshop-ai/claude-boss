# 34: spawn defaults to --bg

**Status:** in-progress (Otilia)

**Blocked by:** 30, 31

## What it does

The owner decided on 2026-12-02 (recorded in `.scratch/headless-workers/06-result.md`) to flip the default after the two fixes of the ticket 06 measurement: ticket 30 (PR 211, names not reissued) and ticket 31 (PR 213, reported closes checked against main). `boss-lifecycle.sh spawn` then starts a background worker unless told otherwise.

## Done when

- [ ] `spawn` without a flag starts a background worker, as `spawn --bg` does today (test).
- [ ] A new `--pane` flag starts a pane worker as `spawn` does today (test).
- [ ] `--concierge` stays refused, as since 0.39.0 (the concierge is retired); it is not turned into a bg spawn by the flip (test).
- [ ] `skills/boss/SKILL.md` and its text tests say that bg is the default, and when to give `--pane` (work the owner wants to watch or steer).
- [ ] The CHANGELOG entry and the plugin version are bumped, the version asked of the boss.
