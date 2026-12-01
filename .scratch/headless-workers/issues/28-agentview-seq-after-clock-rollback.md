# 28: agentview: the roster seq after a clock rollback plus a restart

**Claimed by:** Amir 2026-12-02 00:10

**Status:** done (agentview PR 65, merge 12af1ae)

**Blocked by:** 27

**Far-fetched.**

## What it does

Left by the Codex round on agentview PR 64 (ticket 27). `poll.py` numbers roster snapshots from a counter
that starts at the wall clock in milliseconds. If the system clock goes backward and the server then
restarts, the new counter can start below the `seq` an open tab already drew. The tab then drops every
fresh roster (`staleRound`) until the counter catches up or the tab is reloaded by hand.

## Done when

- [x] A server restart can never make an open tab drop fresh rosters, whatever the clock did: the order comes from a server-instance identifier with a per-instance counter, or from a high-water mark kept across restarts (test).
