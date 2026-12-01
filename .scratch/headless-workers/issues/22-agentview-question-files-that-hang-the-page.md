# 22: agentview: a question folder that hangs an answer or the poll

**Claimed by:** Lennart 2026-12-01 22:54

**Status:** done (agentview PR 63, merge 12ef57a)

**Blocked by:** 11

## What it does

For agentview (thinkingtoo/agentview), from ticket 11, review round 1 of PR 59. Far-fetched: each
needs something in the config's question folder that neither `boss-ask` nor FleetView writes.

## Done when

- [x] `questions.answer` opens `<track>/.lock` without blocking on a FIFO (a test with a FIFO named `.lock` answers, or refuses, at once).
- [x] `questions.waiting` reads a question file with a deadline or only after `lines.regular`, so a stalled read cannot hold the roster's shared poll lock (test).
- [x] A question file whose `asked_at` is a JSON integer too large for a float (`10**309`) is no card, not a crash of every roster request: `questions._read` also catches `OverflowError` (test).
- [x] A poll that snapshots a question before its answer and returns after the click does not repaint the answered card (the page keeps a set of answered keys until the roster no longer lists them).
