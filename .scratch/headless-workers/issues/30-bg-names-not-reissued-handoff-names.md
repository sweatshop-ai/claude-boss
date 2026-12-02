# 30: bg names: a name retired today is never reissued; handoff names carry worker, date and ticket

**Claimed by:** Sigrid 2026-12-02 00:10

**Status:** in-progress (boss-plugin half done: PR 211, merge 392200e, 0.39.7; open only for the cc-agent-names box, owned by that repo)

**Blocked by:** none

## What it does

Found by the ticket 06 measurement (`.scratch/headless-workers/06-result.md`, findings 1 and 2). On 2026-12-01 the name Otilia went to a pane worker at 19:05 and 19:33, was retired, went to the ticket 27 bg worker at 23:01 and then to the ticket 29 worker. The ticket 27 worker's handoff file name (`handoff-<name>-<date>.md`, `skills/boss/SKILL.md` around line 1298) clashed with a handoff already tracked under that name and overwrote it briefly before it was restored. Ticket 25's worker first appeared on the roster under the first line of its brief instead of a name.

**Where it is fixed, in two places:**

- **boss-plugin** (`skills/boss/SKILL.md`, the dispatch wording that tells a worker its handoff name, and `skills/boss/boss-lifecycle.sh` spawn): the handoff file is `handoff-<worker>-<date>-<ticket>.md`, and a worker never writes over an existing tracked handoff (it picks the next free name instead).
- **cc-agent-names** (`scripts/pick_name.py`): the project stickiness hands a freed name back by design, so a name that a boss retired earlier today is not offered again to a new session of the same day. This part is a ticket on that repo; boss-plugin only records the ask.

## Done when

- [x] A handoff written by a worker whose name was used earlier the same day does not touch an existing handoff file (test on the name rule, boss-plugin).
- [x] The ledger line of a bg worker holds the worker's name, never the first line of its brief (test).
- [ ] cc-agent-names: a name released today is not picked for a new session until the next day, with the project preference kept for other days (test; the owner of that repo decides if the rule belongs there).
