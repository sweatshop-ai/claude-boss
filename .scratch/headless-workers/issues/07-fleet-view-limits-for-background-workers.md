# 07: Limits of the fleet view for background workers

**Claimed by:** Wanda 2026-12-02 00:09

**Status:** done (PR 212, merge 1e067d2)

**Blocked by:** 06

## What it does

Two review findings of ticket 01, left until background workers are measured (06):

- A boss's pane is matched by `%N` alone, as every pane is. With two tmux servers on one config
  directory, a boss of the other server with the same `%N` and track would own the ledger rows.
- With no tmux server answering, the fleet is unknown, so a running background worker is not
  listed either.

## Done when

- [x] Each of the two is fixed with a test, or closed with the reason
