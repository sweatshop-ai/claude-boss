# boss-workers-watch — external watchdog for boss/worker Claude sessions

**Built 2026-08-10.** Anatomy: **body** = `boss-workers-watch.sh` (pure bash, no
LLM), **pulse** = `boss-workers-watch.timer` (systemd user timer, every minute),
**brain** = this file (design record only — the body never invokes Claude).

## Why it exists

The `/boss` skill's Phase D monitoring is deliberately **event-driven**: worker
messages and idle notifications re-invoke the boss; there is no polling loop.
That design has a blind spot: a worker that dies on an API error (e.g. after a
power/network blackout, 2026-08-10 incident) emits no message and no idle event
— nothing ever wakes the boss. Worse, the boss session is usually frozen on the
same API error. So the watchdog must live **outside every Claude session**, in
plain bash, with no dependency on the Claude API, Claude Code, or any MCP.

## What it checks (per tmux pane, last 40 visible lines, and per background worker)

| Condition | Signal | Alert after |
|---|---|---|
| `api-error` | error banner (API Error, overloaded, rate limit, timeout, connection failure, expired OAuth), not currently retrying | 2 consecutive minutes |
| `api-retrying` | `Retrying in Ns…` visible — auto-retry usually heals itself | 5 consecutive minutes |
| `permission-prompt` | a tool-permission dialog sitting unanswered (`Do you want to proceed/allow/…`, or an `❯ 1. Yes` option). The capture is read whole, wraps joined | 2 consecutive minutes |
| `frozen` | `esc to interrupt` shown but pane content hash identical across runs (a live TUI redraws its spinner constantly) | 3 consecutive minutes |
| `at-shell` | a pane with `@worker_name` set (spawned by `boss-lifecycle.sh`) back at a bare shell — crashed or retired | 2 consecutive minutes |
| `gone` | a background worker whose ledger line stands while its session does not. Retiring a worker removes the line, so this is a stop the boss did not make | 2 consecutive minutes |
| `unreadable` | a background worker whose `claude logs` was asked and gave nothing (no `claude` on the unit's PATH, a hang, a blank screen). A run that spent its time before asking does not count | 5 consecutive minutes |

Silent when healthy; no pane and no background worker → immediate silent exit, so
the timer costs nothing outside boss sessions.

## Background workers

A `claude --bg` worker has no pane. The watch lists them from `fleet.view()`, so
from the ledgers `pm/<track>.bg-workers`, with or without a tmux server, and
reads `claude logs <jobId>`. That output is the terminal stream, with words placed
by cursor moves, so `boss-bg-screen.py` draws it on a 50 by 200 grid and the
checks above read the drawn screen (it also replays insert and delete of lines and characters, scroll regions and double-width characters). Workers whose count is not yet alerted are read first, the rest in random order. A run where `claude logs` fails, hangs for 5
seconds or draws nothing, or comes after the run has spent 30 seconds, keeps an alerted condition and reports no
recovery; a condition not yet alerted starts its count over. `at-shell` does not apply; `gone` takes its place. The fixtures
`skills/boss/fixtures/watch/bg-*.raw` are a real stream (Claude Code 2.1.330).

**Limit, measured 2026-12-02 (Claude Code 2.1.331):** `claude logs` returns only the end of the
stream, 35 to 64 KB on six workers that had run an hour or more, beginning mid-frame. The TUI
redraws only what changed, so text drawn before that window is missing from the grid. A dialog
that stays still is whole when it alerts (two runs); one that sat unanswered long enough to
scroll out of the window while a timer redraws beside it may read as `none` and be reported
recovered. The watch cannot tell that from an answer.

## Alerting

- **One alert per pane+condition** (tracked in `state/boss-workers-watch.state`),
  aggregated into a single message per run; a **recovery note** when it clears.
- **`notify-send` first** (works with no internet — the blackout case), then
  **Slack #claude-ops** (creds `~/.config/tiroir/slack.env`), best-effort.
- Recovery = the boss/the owner acts on the alert; the watchdog is **read-only**,
  it never restarts panes or injects keys.

## Test hooks

```bash
DRY_RUN=1 FAKE_PANES=<tsv> FAKE_CAP_DIR=<dir> ~/.claude/routines/boss-workers-watch.sh
```

`FAKE_PANES` = `tmux list-panes` TSV (`pane_id  index  cmd  path  @worker_role-or-"-"  @worker_name`);
`FAKE_CAP_DIR` contains `<pane-id-without-%>.txt` captures. `DRY_RUN` prints
would-be notifications and leaves state untouched. Log:
`~/.claude/routines/logs/boss-workers-watch.log` (self-rotating at 512K).
Background workers are faked with a ledger and peer record under a throwaway
`CLAUDE_CONFIG_DIR` and a stub `claude` on `PATH`; `BOSS_WATCH_BG_BUDGET` sets
the seconds spent reading them.
