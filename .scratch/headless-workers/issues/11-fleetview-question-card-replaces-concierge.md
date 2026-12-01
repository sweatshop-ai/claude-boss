# 11: A FleetView question card replaces the concierge session

**Claimed by:** Otilia 2026-12-01 19:32

**Status:** in-progress

**Blocked by:** none

## What it does

The owner's answer to q4 (2026-12-01): questions to the owner go through plain code, not a model
session. Today a boss sends `ASK <id>:` to its concierge (a Sonnet session) which opens
`AskUserQuestion`, so the chime rings and the boss's turn goes on. The concierge only carries
text, and a model can carry it wrong (ticket 41 of boss-efficiency: Haiku invented
"(Recommended)" and stalled after Escape). It also cannot serve background workers, which have
no dialog of their own.

New path:

- The boss (and later a worker) writes the question to a file: id, asker session, track,
  question text, options with labels and descriptions, which one is recommended (only if the
  asker says so), multi-select or not. A small CLI in the boss plugin writes it
  (`boss-ask <track> <id> ...`), never a hand-written file.
- FleetView (agentview, public repo `thinkingtoo/agentview`) shows each open question as a
  card, like a merge-desk item: the text, the option buttons, a free-text box, and "no answer".
  An open card sets the asker's row to `waiting` in `flags`, so the chime rings as it does for a
  Codex row that asks.
- A click writes the answer file beside the question (the chosen label(s), the typed text, or
  `NO ANSWER`) and closes the card.
- The boss waits on the answer with `Monitor` (or the pulse picks it up) and receives it as
  `ANSWER <id>: ...`, the same words the concierge sends today, so the boss's own handling
  does not change.

## Done when

- [ ] The question and answer file format is written down once (README of the boss plugin
      and agentview), with the `boss-ask` CLI writing it (tests)
- [ ] FleetView shows an open question as a card with options, free text and "no answer";
      a click writes the answer file; the card closes (tests in agentview, no browser test
      on the laptop)
- [ ] An open card rings the waiting chime for the asking session (test on `flags`)
- [ ] The boss gets the answer without the owner doing anything else: a `Monitor` line or a
      pulse line, tested with a fixture answer
- [ ] Recommended appears only when the asker set it (test)
- [ ] One live round trip on this machine: a boss asks, the owner clicks, the boss reads the
      answer (owner's click needed; done after the code is merged)
- [ ] SKILL.md and references/concierge.md say how to ask; the concierge spawn stays until the
      live round trip passes, then a follow-up ticket retires it
