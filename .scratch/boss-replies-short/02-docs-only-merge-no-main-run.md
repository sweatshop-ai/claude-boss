# 02: A docs-only merge starts no main run, so "main green" must not wait for one

**Status:** open
**Claimed by:**
**Blocked by:**

## Problem (from ticket 01, 2026-11-20)

A merge that changes only `.md`, `docs/**` or `.scratch/**` starts no main run in tt-tiroir (`paths-ignore` in `.github/workflows/tests.yml`). A merger and a stage worker waited about 20 minutes for "main green" on such a commit (0ce99243, `total_count` 0).

## Wanted

- Rule for the boss: "main green" means the last run on a commit that touched code. Docs-only PRs may merge one after another with no run between.
- Possibly in `skills/boss/boss_merge.py`: the dry-run says "docs-only, no main run expected" when every file of the merge matches the repo's paths-ignore.

## Done when

The dry-run output (or the SKILL.md rule) tells a merger not to wait on a run that will never start, with a test for the docs-only case.
