# 53: fixes made after the last review round

**What to build:** the round cap (PR 229) leaves open what happens to fixes made after the last round. The rule: they get one `--since` pass on the fix diff only, counted as part of that round, never a full round and never a new round number against the cap. SKILL.md "How many rounds" says it; the gate already reads a fix-diff round as part of its round.

**Class:** d (found by the boss, 2026-12-18).

**Blocked by:** None

**Status:** open, the SKILL.md sentence merged with PR 229

**Round 5 of PR 229 (2026-12-18):** a `--since` pass after a GO with no findings is refused by the gate (`boss_merge.py:225-228`), so the rule "fixes after the last round get a `--since` pass" cannot be followed there: the gate needs a full round. Make the text and the gate agree.

- [ ] Decide whether the gate should enforce it (a head newer than the last round's with no fix-diff round) or the text is enough
