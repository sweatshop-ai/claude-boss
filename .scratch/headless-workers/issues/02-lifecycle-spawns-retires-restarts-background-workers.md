# 02: The lifecycle spawns, retires and restarts background workers

**Claimed by:** Piotr 2026-12-01 19:05

**Status:** in-progress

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

- [ ] Spawn, restart and retire of a `bg` worker pass in `test_boss_lifecycle.py` with a fake
      `claude` on PATH
- [ ] An untrusted dir is refused with the message naming the dir
- [ ] Checked live once with a Haiku worker: spawn, message round trip, restart, retire
