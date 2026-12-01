# 25: `who` cannot place a sender whose peer record is gone

**Claimed by:** Amaia 2026-12-01 22:28

**Status:** done (PR 204, merge ef666caf5991ae8b61ba3f83ecc1d441cdbaa0f2)

**Blocked by:** 05

Codex rounds 2 and 3 of the review of PR 199 found it; judged unusual and unverified, so left out of that PR.

`boss-lifecycle.sh who uds:<socket>` maps a socket to a worker through the peer records
(`$CLAUDE_CONFIG_DIR/sessions/<pid>.json`). The ledger row stores no socket address. If Claude removes the peer
record when a worker exits, a message that worker sent just before exiting cannot be placed, although its ledger row
still exists. Not seen live: the record was present while the worker ran, and nobody has checked what exit does to it.

## Done when

- [x] Check what a worker's exit does to its peer record (live, haiku, one session, stopped and removed)
- [x] If it is removed, the ledger row keeps the socket address and `who` falls back to it, with a test; if not, close here with the evidence

Evidence 2026-12-01 (claude 2.1.330, haiku, one `--bg` session): the record `sessions/<pid>.json` held `messagingSocketPath` while idle and was gone right after `claude stop`, before `claude rm`. Fix: `boss_bg.py add` stores `socket` in the row; `who` matches it.
