# Handoff: Piotr, headless-workers 05 (2026-12-01)

Ticket 05 is done: PR 199 merged as 23edee9 (0.38.3); the ticket says done with evidence. Branch, worktree and
background tasks are gone.

## What exists now

- `boss-lifecycle.sh attach <bg:job|name>`: opens a tmux window running `claude attach <jobId>`; matches the name `list` shows, then the ledger name; refuses another boss's worker without `--force` (also when the session has no pane).
- `boss-lifecycle.sh who <from>`: places a sender by `uds:` socket, sid or `bg:<job>`, never by `from-name`; works outside tmux.
- `boss_bg.py`: `job NAME` and `who FROM`. SKILL.md (boss, team) and `references/escalation.md` name `claude attach <jobId>`.
- No code writes a "go answer here" line, so no tracker-writing code was added.

## Open

- Ticket 25: `who` fails if Claude removes the peer record when a worker exits (unverified; check live first).
- Codex used its three rounds (all NO-GO, last one accepted by the boss on the fix diff). Judgement calls left: `bg:` parse helper and `job`/`who` matching duplicated in `boss_bg.py`; phrase-pinned skill-text tests.
