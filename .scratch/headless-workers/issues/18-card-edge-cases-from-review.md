# 18: Question card: edge cases left by the review

**Claimed by:** Nia 2026-12-01 22:54

**Status:** in-progress

**Blocked by:** 11

## What it does

From ticket 11, review round 3. Far-fetched cases: each needs a file or a command that neither
`boss-ask` nor FleetView writes.

## Done when

- [ ] An answer file with no `choices`, `text` or `no_answer` (`{}`) is refused by `--wait` (test).
- [ ] `ask.cards(track, cfg)` reads the answer under `cfg`, not under the default config (test; the only caller today passes no `cfg`).
- [ ] An unreadable answer does not count as a card: its blocker is pressed again, also without a `T+0` (test).
- [ ] `boss-ask --wait;make`, with no track or id, does not pass as a card wait (test).
- [ ] No action: an id such as `deploy` was accepted only by a build that was never merged.
