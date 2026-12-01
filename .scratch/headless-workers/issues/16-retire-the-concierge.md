# 16: Retire the concierge once the card's live round trip has passed

**Claimed by:** Sahar 2026-12-01 22:54

**Status:** done (PR 209, merge 74c7e97)

**Blocked by:** 11

## What it does

Ticket 11 added the question card (`boss-ask`, FleetView) and kept the concierge as the default
way to ask. Once the live round trip has passed, the card becomes the only way: no concierge
spawn at session start, the guard's `AskUserQuestion` deny and the pulse's wording point at
`boss-ask`, and the concierge's code, references and tests go.

## Done when

- [x] SKILL.md asks by card; the startup step spawns no concierge.
- [x] The guard and the pulse name `boss-ask`, not the concierge (tests).
- [x] The concierge spawn, brief and `concierge_holding` are removed (tests green in CI).
