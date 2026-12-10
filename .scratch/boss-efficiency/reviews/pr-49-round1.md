# Codex review 1 (run by Bilal) — Opus fallback, PR 49, head d0e78a3

Codex was out (back 23:38), so a fresh Opus agent reviewed the diff only (no transcripts). **Codex follow-up is owed on the head that merges.** Every citation checked mechanically with `grep -F` against the head: all VERIFIED. Fixes are in 46b43e5 (not yet pushed; the classifier refuses my pushes, Anton pushes).

| # | Finding | Citation | Check | Answer |
|---|---|---|---|---|
| P1-1 | A session's last message loses its tokens: half-open window ends at the last record | `core:198` `out["start"], out["end"] = recs[0][0], recs[-1][0]`; `:310` `ev[i + 1][0] if i + 1 < len(ev) else s["end"]`; `:357` and `:371` `if a <= T < b:` | VERIFIED | Fixed: `session_end()` adds 1 s. Test `test_the_last_message_of_a_session_is_counted` fails with the slack at 0 and passes at 1. |
| P1-2 | One malformed line crashes the run, no alert | `core:149` `try: d = json.loads(line)` (only json guarded); `:158` `m.get("id")`; `:161` `b.get("type") != "tool_use"`; `ts(t)`; `p.stat().st_mtime >= since` | VERIFIED | Fixed: per-line body guarded, counted in `skipped`; unreadable file counted; stat race guarded. Test `test_malformed_lines_are_skipped_not_fatal`. |
| P1-3 | uninstall.sh leaves the timer enabled behind a dangling link | `uninstall.sh:16` `boss-ladder.timer boss-workers-watch.timer`; `:17` `boss-workers-watch.{service,timer}` | VERIFIED | Fixed; test `test_uninstall_removes_the_timer_too`. |
| P2-1 | `DRY_RUN=0` is a real run but bypasses the log | `sh:29` `[ -z "${DRY_RUN:-}" ] && exec >> "$LOG" 2>&1`; `core` `os.environ.get("DRY_RUN") == "1"` | VERIFIED | Fixed: the body redirects unless `DRY_RUN=1`. Test added. |
| P2-2 | A late or extra run silences the next comparison | `core:465` `abs(previous["end"] - week["start"]) > 86400` | VERIFIED | Fixed: `pick_previous` takes the nearest earlier week, tolerance 3 days. Test added. |
| P2-3 | Review-only session books everything after its first review as fix | `core` `if fe is None: return fr` | VERIFIED | Not changed: it is the audit's own definition, kept so before and after compare. Noted. |
| P2-4 | Unit timeout (3h) equals worst case of the body | `service:TimeoutStartSec=3h`; `sh:flock -w` | VERIFIED | Fixed: 4h. |
| P2-5 | Slack env parser stricter than `source` (export, quotes) | `core` `creds = dict(l.strip().split("=", 1)` | VERIFIED | Fixed; test with a local HTTP server checks Bearer, channel, no "blocked". |
| T-1 | Test "votes replace a saved tie" cast no votes | `test:130-132` `resolve_sockets(sessions, {"uds:/q.sock": "alpha-x"})` | VERIFIED | Fixed: second half seeds votes for another track. |

Checked and correct per the reviewer: the refusal to write inside the plugin, the lock fd and `set -u`, division by zero, `_states` priority, the coverage merge, failed weeks kept out of history.

After the fixes: `nice -n 19 python3 -m pytest -q skills/boss/test_boss_efficiency.py` 31 passed from /home/tiroir/Projects/boss-plugin-wt/Bilal/routines/boss_efficiency_core.py.
Round 1 of at most 3. The earlier Standards and Spec code-review (Matt) ran before the PR.
