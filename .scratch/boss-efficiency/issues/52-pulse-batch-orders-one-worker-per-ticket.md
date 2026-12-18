# 52: the pulse orders one worker per ready ticket, even for a batch

**What to build:** `pulse.py` (lines 145 and 311-318 at 2026-12-18) asks for one worker per ready ticket. The batching rule (SKILL.md P6, PR 229) puts a track's few-line tickets in one PR for one worker, so three small tickets and one idle worker still trigger two spawns. Let the pulse count a batch (tickets claimed by the same worker, or marked as a batch) as one unit of work.

**Class:** c (found by Codex round 2 of PR 229, 2026-12-18).

**Blocked by:** None

**Status:** open

- [ ] Test first: three ready tickets of one batch and one idle worker order no spawn
- [ ] Pulse text and SKILL.md P6 say how a batch is marked
