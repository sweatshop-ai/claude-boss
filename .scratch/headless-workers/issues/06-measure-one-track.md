# 06: One real track on background workers, measured against a pane track

**Claimed by:** Bilal 2026-12-01 22:28

**Status:** done

**Blocked by:** 02, 03, 04, 05

## What it does

Run one real ticket graph with `spawn --bg` only. Compare with a comparable pane track through
`routines/boss_efficiency_core.py`: cost per ticket, boss wake-ups per ticket, worker
compactions, owner interventions, wall time. Fix the attribution of a `bg` worker's first
dispatch (a plain prompt, not a cross-session message) before measuring.

## Done when

- [x] The attribution of a bg worker's first dispatch is fixed (PR 202, merge b8a4e2d, 0.38.7)
- [x] A one-page result (.scratch/headless-workers/06-result.md) with the numbers, and a decision for the owner: flip the default or not
