# Headless workers: boss workers as `claude --bg` sessions

**Decided:** 2026-12-01, the owner (headless spawn, pane only on demand, measured on one track).

## Context

Measured 2026-12-01 over all boss tracks since 2026-11-16 (4,377 worker segments):

- Coordination is about 10.5% of spend on both sides: short message turns 7.2% (worker on boss
  message 2.9%, worker on peer 1.8%, boss on worker 2.5%), boss handling worker messages in
  longer turns 3.3%. The ceiling, counting every 4-15-call worker turn after a boss message, is
  about 25%.
- Worker sessions auto-compacted 721 times in two weeks: workers outlive "one task, one session".
- The owner typed about 330 prompts into worker panes; a worker still needs a window on demand.

## Carrier

`claude --bg` (Claude Code 2.1.330), tested 2026-12-01:

- full interactive session with no pane: stays alive between turns, takes `SendMessage` and
  replies, runs in auto mode, gets its name from the agent-names hook;
- listed in `ListAgents` as `bg`; peer record `kind: "bg"`, `jobId`, `tmux: null`, a pty, so
  `registry.is_live` is true;
- `claude attach <id>` opens it in a terminal; `claude logs <id>` prints its screen;
  `claude stop`, `claude respawn`, `claude rm` manage it;
- traps: refuses an untrusted folder ("Workspace not trusted"); its messages carried
  `from-name` = an auto title, not the agent name.

`claude -p` was tested too (receives `SendMessage` mid-task) and rejected: it exits after its
result, is absent from `ListAgents`, and a permission denial has nowhere to go.

## Scope

`spawn --bg` beside the pane spawn. The default flips only after ticket 06 measures it. The
concierge keeps its pane (its job is `AskUserQuestion`). Dependency map of what reads panes:
`fleet.view()` in `skills/boss/fleet.py` is the root; see the tickets.

## Tickets

- 01 The fleet sees background workers
- 02 The lifecycle spawns, retires and restarts background workers (blocked by 01)
- 03 Pulse, parks and memory floor count background workers (blocked by 01)
- 04 The workers watch reads background workers through `claude logs` (blocked by 01)
- 05 A background worker opens in a window on demand; skill text (blocked by 02)
- 06 One real track on background workers, measured against a pane track (blocked by 02-05)
