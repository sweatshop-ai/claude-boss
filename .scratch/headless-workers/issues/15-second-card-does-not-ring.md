# 15: A second card from a waiting session does not ring again

**Claimed by:** Nuno 2026-12-01 22:54

**Status:** done (agentview PR 62 as 0225de1)

**Blocked by:** 11

## What it does

From ticket 11. FleetView's chime fires when a session's row turns `waiting`. A session that
already has an open card is `waiting`, so a second card from it appears without a sound.

## Done when

- [x] A new card rings once, also when its asker is already waiting (test).
