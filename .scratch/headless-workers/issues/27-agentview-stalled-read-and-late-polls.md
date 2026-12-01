# 27: agentview: a stalled question read drops an open card; polls landing out of order

**Claimed by:** Otilia 2026-12-01 23:01

**Status:** done (agentview PR 64, merge bc1e4c9)

**Blocked by:** 22

## What it does

Far-fetched findings left by the Codex round on agentview PR 63 (ticket 22).

## Done when

- [ ] A question file whose read times out (`lines.read_bounded` returns None) is not taken for an answered or withdrawn question: the roster keeps the open card it had, so a half-typed answer is not lost (test).
- [ ] Two overlapping roster polls that reach the server out of order cannot draw an older snapshot over a newer one: the order comes from a server-side snapshot sequence assigned under the poll lock, not from the browser's start order (test).
