# 32: efficiency card count: track credit, per-call success, quoted --wait

**Status:** open (far-fetched)

**Blocked by:** 29

## What it does

Three far-fetched leftovers from the Codex round on PR 210 (ticket 29), in `routines/boss_efficiency_core.py`.

## Done when

- [ ] A card is credited to the track named in `boss-ask <track> ...`, not the track the session registered on (test: a session on `alpha-x` that asks on `beta-y`).
- [ ] Success is judged per `boss-ask` invocation, not per Bash call, so two cards in one command where the first fails on a taken id count once (test).
- [ ] A creation command whose option text contains `--wait`, `--list` or `--withdraw` inside quotes still counts as a card (test).
