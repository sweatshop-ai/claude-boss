# 22: agentview: a question folder that hangs an answer or the poll

**Status:** open

**Blocked by:** 11

## What it does

For agentview (thinkingtoo/agentview), from ticket 11, review round 1 of PR 59. Far-fetched: each
needs something in the config's question folder that neither `boss-ask` nor FleetView writes.

## Done when

- [ ] `questions.answer` opens `<track>/.lock` without blocking on a FIFO (a test with a FIFO named `.lock` answers, or refuses, at once).
- [ ] `questions.waiting` reads a question file with a deadline or only after `lines.regular`, so a stalled read cannot hold the roster's shared poll lock (test).
