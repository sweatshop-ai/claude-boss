# 08: The merge gate merges a non-deploying PR after its review rounds run out

**Claimed by:** Janusz 2026-12-01 19:10

**Status:** in-progress

**Blocked by:** none

## What it does

The owner's answer to q2 (2026-12-01): on a branch that deploys nothing, a PR merges when its
review rounds have run out, CI is green on the head, and the boss has recorded every open
finding as minor (far-fetched, tests, docs, style), each filed as a ticket. A serious finding
(wrong result, crash, data loss, security or privacy breach) still refuses the merge and goes
back to the worker. Branches that deploy still need the owner.

Today `skills/boss/boss_merge.py` refuses any head without a GO (PR 189 was refused on a NO-GO
over two minor limits and had to be merged by hand), while `skills/boss/SKILL.md` already says
"when the rounds run out, what is still open becomes a ticket and the PR merges, unless an open
finding is of class a". The gate gets that path, so no boss needs `gh pr merge` by hand.

## Done when

- [ ] `boss_merge.py` has a flag (e.g. `--rounds-out --minor <ticket refs>`) that merges a PR whose
      latest round is a NO-GO only when: the base is non-deploying (the same check the gate
      already uses), CI is green on the head, the PR's round count is at its size limit, and
      every open finding names a ticket; each refusal says which condition failed (tests)
- [ ] A deploying base, red or missing CI, rounds left, or a finding without a ticket still
      refuses (tests)
- [ ] The merge and the boss's class call are recorded where the gate records a waiver today
- [ ] SKILL.md merge rule and the dispatch text say the boss uses this flag, never `gh pr merge`
- [ ] `boss-run`'s hard rule against `gh pr merge` stays
