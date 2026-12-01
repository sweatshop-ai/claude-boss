# 02: The lifecycle spawns, retires and restarts background workers

**Claimed by:** Piotr 2026-12-01 19:05

**Status:** done (PR 194, merged as 0218dcb, 0.38.0)

**Blocked by:** 01

## What it does

- `boss-lifecycle.sh spawn --bg <dir> [--model m]`: preassign the name, then
  `claude --bg --session-id <sid> --model <m> --effort <e> --disallowedTools AskUserQuestion`
  from `<dir>` with `TMUX` and `TMUX_PANE` unset, and the brief as the prompt; write the ledger row.
- Refuses an untrusted `<dir>` before launching, with the reason (never edits trust config).
- `retire`: `claude stop <id>` then `claude rm <id>`, ledger row closed. `--require-idle` reads
  the peer record's status instead of the pane.
- `restart`: retire, then spawn in the same cwd with a fresh sid and the same name.
- Runs from a boss that is in tmux, but needs no pane for the worker.

## Done when

- [x] Spawn, restart and retire of a `bg` worker pass in `test_boss_lifecycle.py` with a fake
      `claude` on PATH
- [x] An untrusted dir is refused with the message naming the dir
- [x] Checked live once with a Haiku worker: spawn, message round trip, restart, retire

## Evidence

- Spawn, restart and retire in `test_boss_lifecycle.py` with a fake `claude`: 117 tests OK on the merged head b2880f5; CI green on that head.
- Untrusted dir: `test_boss_lifecycle.py` checks the refusal names the dir. Live: exit 1, ledger empty, nothing started.
- Live, `--model haiku`, one worker at a time: spawn (row with sid, job id, name, cwd, model), message round trip ("pong from Pavel-probe"), restart (same name, fresh sid), retire `--require-idle`; `claude agents` listed 0 test jobs afterwards.
- Two traps, in the PR body: `claude --bg` ignores `--session-id` (the sid is read from `claude agents --json --all`); `claude --bg --help` starts a session.
- Rarer cases from the review: ticket 19.
