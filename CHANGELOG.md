# Changelog

## Unreleased

- **Review rounds capped at two; small tickets go in one PR (the owner, 2026-12-18).** After PRs that ran 5, 7 and 9 Codex rounds: one full round per PR, a second only on the fix diff (`--since`) and only after a class a or b finding, never a third. A class a or b still open after round 2 means the PR is split or the guarded code goes back for a redesign (a ticket); the c and d findings left become tickets and the PR merges through `--rounds-out`, which needs one verdict round when every finding is class c or d (a or b is refused as before). Dispatch (P6) batches a track's few-line tickets into one PR with one round and one CI run, and cuts a ticket that will pass 500 added lines before a worker gets it. Tests: `test_boss_merge.py`.

## 0.41.0

- **`migrate_track.py` moves a track to the new goal page form.** `python3 skills/boss/migrate_track.py <track> [--now] [--dry-run]` does the mechanical part: the `Priority:` line, the `## State` section, the card id first on a blocker line with a ladder marker, and empty `## Pending` headings. A shape it cannot read is left as it is and reported as `skipped`. Test: `test_migrate_track.py`.
- **The goal page holds an effort's priority, next tickets and state.** `boss-goal init` writes `Priority: Next`, a `## Next, in priority order` list of ticket ids only and `## State`; `set` keeps the first and last when the new body has none. The new `boss-goal state <track>` overwrites `## State`, and wrap-up writes there, no longer a `- STATE LINE` under `## Open blockers` (`frontier.py --tracker` still reads that line in old trackers). A new tracker has no `## Pending / next up` section, and `boss-tracker archive` may move an old one: pending work is a ticket of the effort. Tests: `test_bin.py`, `test_boss_tracker_archive.py`, `test_boss_lifecycle.py`.
- **A blocker on the owner is a ticket first, and handoffs name the ticket.** The boss writes the `Party:` ticket, then one `## Open blockers` line opening with its number or a card id, with the ladder marker. The ladder (once, on Slack), the pulse and `boss-tracker show`/`check` report a line that names neither; the line shapes live in `tracker.py`, which `frontier.py` now reads too. The dispatch footer and the team skill ask a handoff for the ticket id, never a next step. Tests: `test_tracker.py`, `test_pulse.py`, `boss_ladder_core.py --selftest`.
- **A stray code fence no longer lets `boss-tracker archive` take the blockers.** With an unclosed fence in the moved section, no heading behind it was read, so the move carried a later `## Open blockers` section into the archive. The move now ends at the first `## ` line inside that fence, and while a fence stays open, a move that would still carry a kept heading is refused. Test: `test_tracker.py`.
- **`frontier.py --tracker` reads the wrap-up state line.** The boss skill now gives its opening, `- STATE LINE <date> <time> (<name>): …`, and the reader accepts that form and no other. Tests: `test_frontier.py`.
- **A ladder marker under a second `## Open blockers` heading is no longer silent.** The ladder still acts on the first section only; it reports an open marker found under a later heading once, through the malformed-marker alert, and never rewrites it. Test: `test_ladder_card.py`.
- **`frontier.py --json` is a complete work source, and blocker prose it cannot read is reported.** Each ticket carries `party`, `person`, `path` and `last_update`; `External` blockers are objects (`id`, `party`, `what`, `closed`); a ticket for a person reads `for-human` and is not ready for agents; `--tracker <pm/track.md>` checks every line under `## Open blockers`. Both the `Blocked by` field and that section are now a closed list of shapes (`frontier.py` docstring, hand-to-boss skill): any other line, among them prose, a code fence, a comment or a wrapped line, exits 2 with file and line, where it was dropped before. A folder with such a line stops pulse hand-out and claim until it is fixed. An issue marked `ready-for-human` reads `for-human` on a `gh:` source too. Pulse reads every `## Open blockers` section, not only the first, and no fence or comment hides a line in one; the goal graph counts tickets on a person and draws one node per named blocker. Tests: `test_frontier.py`, `test_tracker.py`, `test_goal_graph.py`.

## 0.40.1

- **`resolved` counts as done in a ticket folder (2026-12-10).** Wayfinder writes `Status: resolved` on its decision tickets, and `frontier.py` `is_done()` took only `done`, so a boss handed a folder holding a resolved map read those tickets as READY and would dispatch them again (seen on one map: five decision tickets listed as ready). `is_done()` now takes `done` or `resolved` as the leading word, in any case; `unresolved` stays open. `close_check.py` takes `resolved` as done too, so a worker's close of a decision ticket is not refused. Tests: `test_close_check.py` (`test_a_resolved_decision_ticket_passes_like_done`), `test_frontier.py` (`test_a_resolved_decision_ticket_is_done`).

## 0.40.0

- **A boss may finish a small ticket through a solo subagent, decided per job (2026-12-10).** The owner wants a boss to keep running until a track is done and to show progress step by step, while working as efficiently as a plain session. He rejected a per-track switch. `SKILL.md`: the Cardinal Rule now says work goes to a worker by default, and a ticket the boss judges cheaper to finish than to brief (one or two files, no design question, the ticket's own check is the test) may go to a background `general-purpose` subagent with no `name`. The subagent's context is fresh, so the boss's context does not grow with the edit. Before it starts, the boss claims the ticket as `solo-<name>` with `frontier.py claim`, so the ticket is not READY and the pulse asks for no worker for it. The change ends at an open PR; the review round is a worker's, dispatched by the boss as for any ticket, and the claim stays until the PR merges. On failure the boss deletes the whole `Claimed by` line. `boss-guard.py` logs such a call as `kind: solo-subagent` and does not warn; a foreground call, a named teammate and other types keep the warning. `frontier.py` now takes `unclaimed` as a placeholder next to `none`, `nobody` and `-`, so `Claimed by: unclaimed` no longer reads as a claim. The solo carrier applies only to tracks with a ticket graph: a NEXT.md item has no claim, so the pulse would still ask for a worker. Limit: the guard does not check that a `solo-*` claim is open, so the size rule is held by the text, not by the guard; each solo call and every call its subagent makes is logged. The guard takes a call that leaves `run_in_background` out as background, because the harness runs it so; only an explicit `false` is foreground. The solo subagent runs with `isolation: "worktree"`, and on a `gh:` source a failed job's `worker:solo-<name>` label is removed. `brief-template.md` lists `unclaimed` with the other placeholders. Tests: `test_boss_guard.py` (`SoloSubagent`), `test_frontier.py` (placeholder words).

## 0.39.11

- **The pulse kills the bare-shell panes of the boss's own tmux session (session-tidy 02, 2026-12-09).** A crash, a restore or an older `retire` left panes that run only an idle shell. On every Stop of a boss, `boss-pulse.py` now calls the new `pane_sweep.py`, which kills such a pane and writes one pulse-log line (`pane-killed`, with `pane=`, `session=`, `reason=`). The sweep kills a pane only when all of these hold: it is in the boss's own tmux session (one `list-panes -s -t <session id>`, never the whole server); it is not the boss's own pane; its command is a shell with no child process; it holds no `@worker_role` and no `@boss_pane` stamp (`retire --keep` leaves a claimed pane bare on purpose); its window is linked into no other session; it is not a dead pane; its shell is at least 60 s old (a pane another boss is still spawning is left alone); tmux lists it once; and a second look right before the kill agrees. It runs only when the boss's own live registry record names `TMUX_PANE`, so a test run or a nested shell that inherits the variable sweeps nothing. A tmux or `/proc` that cannot be read keeps the pane, and a failing kill or sweep never fails the hook. `BOSS_SWEEP_MIN_AGE` (seconds) replaces the 60 s floor, for tests. Tests: `test_pane_sweep.py` (kill, keep with a child, keep with a worker role, other session never listed, own pane, young shell, failing kill, inherited pane not confirmed by the registry).

## 0.39.10

- **`retire` kills the pane by default; `--keep` keeps it (session-tidy 01, 2026-12-09).** Retiring a pane worker left a bare shell behind, which the owner then closed by hand. `boss-lifecycle.sh retire <pane>` now ends the Claude session and kills the pane; `retire <pane> --keep` ends the session and keeps the pane, as `retire` did before. `--kill` is still accepted and means the new default, so no caller breaks; `--keep` with `--kill` is refused, and `--keep` outside `retire` is refused. `restart` and `move` retire internally with the pane kept and relaunch Claude in it, as before. `--require-idle`, `--force` and the other-boss guard are untouched. `SKILL.md` and the usage line say so. Tests: `test_boss_lifecycle.py` (default kill, `--keep`, `--kill`, refusals, restart keeps the pane).

## 0.39.9

- **`spawn` starts a background worker by default; `--pane` asks for a pane (headless-workers 34, 2026-12-02).** The owner decided on 2026-12-02, after the two fixes of the ticket 06 measurement (names not reissued, reported closes checked against main), to flip the default. `boss-lifecycle.sh spawn <dir>` now behaves as `spawn --bg` did; `--bg` still works and says the same. `spawn --pane <dir>` starts a pane worker as `spawn` did before, for work the owner wants to watch or steer. `--bg` with `--pane` is refused, `--pane` outside `spawn` is refused, and `--concierge` stays refused (it is not turned into a background spawn). `SKILL.md` (carrier table, lifecycle block) says so. Tests: `test_boss_lifecycle.py` (`Background`, the pane spawns now pass `--pane`), `test_skill_text.py` (`BackgroundWorkers`).

## 0.39.8

- **Limits of the workers watch for background workers (headless-workers 09, 2026-12-02).** A background worker whose `claude logs` gives nothing five runs in a row (claude missing, hung, a blank screen) now raises `unreadable`, once, with a recovery note when it reads again; a run that spent its time before asking counts for nothing. A tmux pane running a program named `worker-bg` or `worker-gone` is no longer taken for a ledger row. Workers with a count not yet alerted are read first, so a hung read ahead of one cannot delay its alert. `boss-bg-screen.py` replays insert and delete of lines and characters, scroll regions and double-width characters. The unit's description and timeout comment and `fleet.py` speak of background workers. Measured: `claude logs` keeps only the recent tail of the stream (35 to 64 KB across six workers that had run an hour or more, starting mid-stream), so a dialog that stays still is read whole at the two runs that alert it; the `routines/boss-workers-watch.md` limit says what a long-still screen can lose. The unit template changed: `boss-link` says to re-render it.

## 0.39.7

- **Handoff names carry the ticket; a brief's first line is never a ledger name (headless-workers 30, 2026-12-02).** The dispatch wording now tells a worker to write `handoff-<name>-<date>-<N>.md` and, if that file exists (tracked or not), never to write over it but to take `-b`, then `-c`. `spawn --bg` and `restart` no longer record the roster label Claude Code derives from the first line of the brief as the worker's name: the ledger holds the given name, or nothing. Tests: `test_skill_text.py` (`HandoffName`), `test_boss_lifecycle.py` (`brief_as_a_name`, `beats_the_brief_label`). The other half, `pick_name.py` never reissuing a name released the same day, belongs to cc-agent-names.

## 0.39.6

- **The pulse checks a worker's "ticket N done" report against the ticket on origin/main (headless-workers 31, 2026-12-02).** A cross-session message in the boss's transcript that says a ticket is done or closed and names a commit is read at the next Stop: the pulse fetches `origin/main` and looks at the ticket file there. If the Status is not `done`, a box is left unticked, or the commit does not touch that file (or is not on main), the pulse adds one `CLOSE:` line naming the ticket, the worker and the commit, with an action to read the ticket and send the worker back. A report that matches says nothing, and each report is judged once. It needs a folder under `## Tickets` in the goal file; a `gh:` graph is not checked. New: `skills/boss/close_check.py`; test: `test_close_check.py` and `ReportedCloses` in `test_boss_pulse.py`.

## 0.39.5

- **A pane takes a session only when the whole address matches (headless-workers 07, 2026-12-02).** A session record names its pane `session:@window.%N`; the fleet matched on `%N` alone, so a boss on a second tmux server with the same config directory, the same `%N` and the same track could be taken for the owner of this server's ledger rows. `fleet.FORMAT` now asks tmux for `session:window_id.pane_id` (`Pane.key`) and `view` and `track_boss` count a record for a pane only when it names that address (a pane with no key still matches on `%N`). A record also counts for a pane when the session's process runs under the pane's process (`#{pane_pid}`), so a renamed session or a moved window keeps its workers, and a window linked into two sessions accepts both of its addresses. The second limit, a background worker not listed while no tmux server answers, is closed on purpose: a list of background workers alone would read as the whole fleet, and a park on a pane worker's name would count it as ended; the fleet stays "unknown, not empty", now pinned by a test. Tests: `skills/boss/test_fleet.py`.

## 0.39.1

- **Cards count in the efficiency measure; a surviving concierge pane is kept out of the fleet (headless-workers 29, 2026-12-02).** `boss_efficiency_core` counts each `boss-ask <track> <id> ...` that succeeded as one question on its track; `--wait`, `--list`, `--withdraw`, a failed command and text that only names the command count nothing, so a track that asks only by card no longer reports zero questions. A pane that still carries `@worker_role=concierge` after the upgrade is left out of `fleet.workers()` (no ticket, no place against the cap), and `retire`/`restart` refuse it while it holds a question, as before ticket 16 (`--force` overrides); `boss-panes list` tags it `concierge`, so `--mine` leaves it out.

## 0.39.0

- **The concierge is retired; a question to the owner is a card (headless-workers 16, 2026-12-01).** The boss no longer starts a concierge session: `boss-lifecycle.sh spawn|claim --concierge` is refused and points at `boss-ask`; the concierge brief and `references/concierge.md` are gone, and their rules (whose question it is, one question per card, the `Codex down` answer, a merge goes to the desk) now sit in SKILL.md under P12. The `AskUserQuestion` guard denies every question but a `CONSENT:` one and names `boss-ask`; the pulse's ask wording names it too; `concierge_holding`, `fleet.concierge_of`, `boss-panes.py concierge` and the watchdog's concierge exemptions are removed. The efficiency measure still reads both refusal wordings, so older transcripts count as before.

## 0.38.10

- **Question card edge cases from the ticket 11 review (headless-workers 18, 2026-12-01).** `boss-ask --wait` refuses an answer file that says none of `choices`, `text` or `no_answer` (`{}`). `ask.cards(track, cfg)` reads the answer under `cfg`, not the default config. An unreadable answer no longer counts as a card, so its blocker is pressed again, with or without a `T+0`. The pulse takes a background command as a card wait only when it is exactly `boss-ask <track> <id> --wait` with a real track and a card id, so `boss-ask --wait;make` holds the pulse like any other work.
## 0.38.9

- **The ladder timer posts no rung for an answered, unread card (headless-workers 20, 2026-12-01).** `boss-pulse` already skipped a blocker whose question card the owner had answered; the `[ladder ...]` timer did not look at cards, so between the click and the boss's `boss-ask --wait` it could still post a rung for a decided blocker. It now skips a line that names an answered card nobody has read, and posts again if the line stays open after the answer was read. It reads the cards from its own track directory (`BOSS_LADDER_PM`) and rechecks the card just before each rung, so an answer that lands while an earlier rung posts is caught. `ask.cards`, `ids`, `paths` and `read_answer` take an optional `pm`. Test: `skills/boss/test_ladder_card.py`.

## 0.38.8

- **Eight lifecycle cases of a background worker closed (headless-workers 19, 2026-12-01).** `restart bg:<jobId>` now takes the spawn lock and checks the memory floor before it stops the old worker, as a spawn does (under `--wait-idle` the lock is taken once the old worker is gone, so the wait does not hold it), and a refusal leaves the old worker running. `spawn --bg` from a boss whose track a newer boss has taken over is refused, because the fleet would give the worker to the newer boss. A folder name with a tab or a newline is refused at `spawn --bg`, and a restart of an older row holding one refuses with the worker kept; this also closes the case of a refusal naming such a folder. A brief is read once when the arguments are parsed, so a file that grows during `--wait-idle` cannot pass the size check and then outgrow it. A caller with no pane (`TMUX_PANE` unset, whether or not `TMUX` is) no longer passes the ownership check of a `bg:` command (`--force` still does). Two cases are closed in the ticket with their reasons: the name hint, assigned after the start because `--bg` ignores `--session-id`, and the brief readable in the process list, because `claude --bg` takes its prompt only as an argument.

## 0.38.7

- **A background worker's spawn prompt counts as its track's first dispatch (headless-workers 06, 2026-12-01).** `spawn --bg` starts a worker on a plain prompt, not a cross-session message, so `boss_efficiency_core` never tied it to a track and its tokens went uncounted. A session whose first user text opens with `Boss dispatch from X, track T` for a known track now counts as T's first dispatch, under the pseudo-socket `spawn:<sid>`. A boss session that opens that way gets no wake-up from it.

## 0.38.6

- **`who` places a sender after claude removed the peer record (headless-workers 25, 2026-12-01).** Checked live on claude 2.1.330: `claude stop` deletes `sessions/<pid>.json` at once, so a message sent just before the worker ended could no longer be tied to its ledger row. `boss_bg.py add` now keeps the peer's `messagingSocketPath` as `socket` in the row, and `who uds:<socket>` falls back to it, after any live peer record has been tried. The socket is the one `spawn` saw in its own wait loop. Rows written before this have no `socket` and keep the old behaviour.

## 0.38.5

- **A nameless worker keeps the NEXT marks; a refused worker's lines are named whole (headless-workers 26, 2026-12-01).** A live worker with no name and a refused job id left the roster without a name for it, so a NEXT item marked with a name it once went by was read as unassigned and could be handed out twice. `team()` now says when a live worker is nameless and the pulse calls no mark gone then; unmarked items still dispatch and spawn. The repair notice cut the list of ledger lines at 12 even inside one worker, which left rows behind that kept the worker in the roster: it now names every line of each worker it lists.

## 0.38.4

- **`boss-alert` no longer reads the gate's stdin (headless-workers 21, 2026-12-01).** `boss_merge` started `boss-alert` with the stdin of the gate itself. A caller whose stdin is an open pipe (a worker session, `pytest -s`) made any alert that reads its input wait for the 20 s timeout, and the failure was said as a timeout instead of the alert's own exit code, which failed `test_an_alert_that_fails_is_said_and_the_exit_code_stands` for two workers. The alert now gets `/dev/null`, in `codex_blocker` and the ladder routine as well: each ran the alert with the caller's stdin.

## 0.38.3

- **A background worker opens in a window; its messages are placed by socket (headless-workers 05, 2026-12-01).** `boss-lifecycle.sh attach <bg:jobId|name>` opens a tmux window running `claude attach <jobId>` and prints that command, which is what a report to the owner names where a pane worker has a coordinate; it refuses a worker that is not running. `boss-lifecycle.sh who <from>` says which ledger worker a message came from, by its socket (`uds:`), session id or `bg:<jobId>`, never by `from-name`, which Claude Code fills with its own title for a background session. `skills/boss/SKILL.md` has a carrier row, the lifecycle lines and a "Background workers" section; `skills/team/SKILL.md` says to place a sender by `from`.

## 0.38.2

- **A worker with a refused job id keeps its seat (headless-workers 17, 2026-12-01).** 0.37.2 dropped a ledger row whose job id was not a plain word from the roster, so the worker left the team size and memory estimate, its parks woke as finished, a second concierge could be spawned, and `boss-lifecycle.sh list` said nothing. The row now stays: counted, listed with a `refused-id` flag and a `bg:-` coordinate, reached by its name; only the id is withheld from commands and park names. The workers watch reads ids over 40 characters again (any plain word is safe in `claude logs`). The pulse takes the refused lines from the same roster read as the team, names every line of the sid (removing only the last would bring an older row back) and says how many more than 12 there are; an unmarked NEXT item is no longer held back while a row is refused.

## 0.38.1

- **Two gaps of the merge gate closed (headless-workers 24, 2026-12-01).** A fix pass now picks the round at its `since` head before it holds that round to the record rules, so a latest round that is malformed, or has an unknown status, ends the chain instead of leaving an older NO-GO to answer for it. `--rounds-out` counts the PR's added lines from the compare against the pinned base, not from `gh pr view`, which follows a moving base; a compare that cannot be read refuses as `compare-failed` instead of leaving the limit of the PR's size.

## 0.38.0

- **Spawn, restart and retire a background worker (headless-workers 02, 2026-12-01).** `boss-lifecycle.sh spawn --bg <dir> [name-hint] [--model M] [--brief FILE]` starts a `claude --bg` worker, which has no pane, with `AskUserQuestion` disallowed and the brief as its prompt, and writes its row in `pm/<track>.bg-workers`. It must be run from the pane of the boss registered on the track. `retire bg:<jobId>` runs `claude stop` and `claude rm` and removes the row; `--require-idle` reads the session record's status instead of a pane. `restart bg:<jobId>` retires and spawns again in the same folder with the same name, model and autocompact. An untrusted folder is refused with Claude Code's own message, naming it; no trust setting is edited. Two traps of Claude Code 2.1.330: `--bg` ignores `--session-id`, so the session id is read after the start from `claude agents --json --all`; and `claude --bg --help` starts a session.

## 0.37.2

- **A job id of an unusual shape is refused and reported (headless-workers 10, 2026-12-01).** The ledger took any non-empty job id: one such as `j7.1` got no retire command of its own in the pulse's advice, and a nameless worker whose id held a colon or ran over 40 characters was called by a name `boss-park` refuses. A ledger row now counts only when its job id is letters, digits, `_` and `-`, at most 40, starting with a letter or digit. Such a worker is not listed, and the pulse says which line of `pm/<track>.bg-workers` to fix, without repeating the id.

## 0.37.1

- **Three follow-ups of the merge gate (headless-workers 12, 13, 14, 2026-12-01).** `--rounds-out` asked three rounds of a docs- or tests-only PR of 100 lines or more (or one called sensitive), which review-by-risk gives one pass: its limit is now 1, by the gate's own classification against the pinned base; a compare that cannot be read leaves the limit of its size. A chain of fix passes was checked one round back, so a file no full round had read could count two passes later: each pass is now checked down to a full round, for a GO and for `--rounds-out`. The PR's size is read from `gh pr view`, which follows a moving base: the base's tip is read again after it, and a moved base refuses (`base-moved`) before any comment, under `--dry-run` too.

## 0.37.0

- **A question to the owner as a card (headless-workers 11, 2026-12-01).** `boss-ask <track> <id>` writes a question as a file that FleetView shows as a card; the click writes the answer file and `boss-ask <track> <id> --wait` prints `ANSWER <id>: ...`, the concierge's words. The pulse does not press a blocker whose card is unread, names an answered card nobody has read, and a background `--wait` does not hold it. A card's answer is never consent. The concierge stays the default until the live round trip passes (ticket 16 retires it).

## 0.35.1

- **No more `team-line` (the owner, 2026-12-01).** The owner does not read the per-turn status line, and it cost 8.4–18.5% of all spend from 16 Nov to 1 Dec: the extra call each turn plus the paragraph AgentView's `turn_line.py` injected into every prompt. Those hooks are gone from the owner's settings; the boss skill no longer asks for the call or counts open items in it. The chime is unaffected: FleetView reads the waiting/ready flag from the transcript.

## 0.35.0

- **The gate merges a PR whose review rounds ran out (headless-workers 08, 2026-12-01).** The skill said such a PR merges with its open findings as tickets, while `boss_merge.py` refused any head without a GO, so one PR had to be merged by hand. `--rounds-out --sensitive yes|no --minor N:c|d=TICKET.md` merges a posted NO-GO on the live head only when the base is listed as non-deploying, CI is green, the PR has used the rounds its size allows (1 under 100 added lines and not sensitive, else 3), and every `FINDING:` line of that round is classed far-fetched or tests/docs/style and names a ticket file that exists. A finding classed a or b, a deploying base, rounds left or a missing ticket refuse, each by name. The class is the boss's judgement, not the reviewer's tag; it is recorded in `merges.jsonl` and in a PR comment posted before the merge. No GO round is written. A deploying branch still needs the owner, and `boss-run` still refuses `gh pr merge`.

## 0.34.0

- **The workers watch sees background workers (headless-workers 04, 2026-12-01).** A `claude --bg` worker has no pane, so a hung or erroring one raised nothing. `boss-workers-watch` now lists the workers of every `pm/<track>.bg-workers` ledger and reads each with `claude logs`, with or without a tmux server: `api-error`, `api-retrying`, `permission-prompt` and `frozen` as for panes, and `gone` (ledger line there, session not) in place of `at-shell`. New file `routines/boss-bg-screen.py`: `claude logs` prints the terminal stream, where words are placed by cursor moves, so deleting escape codes would glue them; it draws the stream on a grid. A run that cannot read a worker keeps an alerted condition and starts an unalerted count over.

## 0.33.1

- **The pulse names a background worker (headless-workers 03, 2026-12-01).** An idle `claude --bg` worker read as `Name ()` and the retire advice asked for a pane it does not have. It now reads `Name (bg:<jobId>)`, and the advice gives `boss-lifecycle.sh retire bg:<jobId>`, which ticket 02 builds. Parks on such a worker and the memory floor already counted it through the fleet view; tests now cover both.

## 0.33.0

- **The fleet sees background workers (headless-workers 01, 2026-12-01).** A `claude --bg` worker has no pane, so nothing that reads the fleet saw it. `fleet.view()` now also gives one seat per row of `pm/<track>.bg-workers` (one JSON line per worker: sid, jobId, name, cwd, model, role, spawned_at): the session is the live `kind: "bg"` record with that sid, the owner is the pane of the boss marked with that track, and the seat carries the jobId instead of a pane coordinate. A row with no such record reads as gone, never as idle. A `bg` session in no ledger is not owned. `boss-lifecycle.sh list` prints such a worker as `-` / `bg:<jobId>`. Nothing writes the ledger yet: `spawn --bg` is ticket 02.

## 0.32.3

- **A tracker over its cap comes back with one command (compact-restore 03, 2026-11-29).** `boss-tracker archive` appended stdin to the archive and removed nothing from the live file, so history left only through a hand edit that was never made: 6 of the 52 trackers written in the last 7 days were over the 15 KB cap (22 to 115 KB), the weight in whole history sections. `boss-tracker archive <track> --section "<title>"` now moves a section's body to `<track>.archive.md` under the tracker lock, with an `<!-- archived <time> from ## <heading> -->` line; the heading stays, empty, so writers that add to it keep working. The heading matches on its title at a word boundary, and a `## ` line inside a sheaf comment is not a heading. Roster, Open blockers, Provisional GO, Decisions in force and Pending are refused with the tool that reads them, and both files stay unchanged. Over the cap, `check` and the note of `show` list the three largest sections with the command for each movable one. On copies of the six trackers: two drop under the cap (23 to 10 KB, 31 to 12 KB), the largest drops from 115 to 63 KB; the other four stay over because their weight is in Provisional GO (21 to 38 KB) and Open blockers, which this ticket leaves in place.

## 0.32.2

- **The skill names what a compaction cut from it (compact-restore 02, 2026-11-29).** After an autocompact Claude Code re-attaches an invoked skill as its first 20,000 characters (measured on a boss transcript with 15 compactions); `SKILL.md` is 96 KB, so everything from `### 2. Broadcasts` on (Objective, Tracker, P6 to P17, the routing, Phases A to E, the safety rules) never came back, and the boss did not know what it was missing. A `## Contents` section right after the six startup steps, inside what survives, now names every `## ` and `### ` heading below it with the trigger for reading it, and the compaction restore points at it. `test_skill_text.py` checks that every heading is listed verbatim and that Contents ends inside the first 20,000 characters.

## 0.32.1

- **The compaction restore reaches the model (compact-restore 01, 2026-11-29).** `boss-compact.py` pasted the objective and the tracker whole, 24–26 KB; Claude Code saves an `additionalContext` over its limit (10.1 KB was refused) to a file and shows the model a 2 KB preview, so on 42 measured compactions the boss saw only the restore head and the top of the ticket graph, and never opened the saved file. The restore now carries inline the objective's Outcome, Done when and Pause when and the tracker's Roster and Open blockers, in that order and verbatim; it names both files with when to read them (the tracker before dispatching or answering about a ticket, the objective before choosing the next ticket) and says when the restore is done. Sections are read by the new `objective.excerpt` and `tracker.excerpt`, so a `## ` line inside a sheaf comment thread is not a heading and `## Outcome_old` is not the Outcome. A missing section is named as missing; an unreadable file keeps the old message. The whole injection stays under 6 KB, cut at a line with `[cut at 6 KB: read <path>]` when the inline set is bigger; a cut inside the objective also sends the boss to the tracker's Roster and Open blockers. On today's files: 3.6 to 4.8 KB.

## 0.32.0

- **A park no pulse reads is refused (tooling-defects 01, 2026-11-26).** A boss whose marker still named its previous, closed track parked three workers on PR merges of its new track; the pulse reads only the marker's track, so the parks were never checked and a worker sat idle for hours after its PR merged. `boss-park --until` now refuses (exit 2, nothing written) a park on a track no boss marker names, and says what to run: `boss-marker register <track>` (by this boss when its marker still names its previous track, else by the track's boss), then park again. A track another live boss is marked with is still accepted. `--list` warns on stderr.
- **A refused `--opus-direct` names the review to run instead (tooling-defects 02, 2026-11-26).** A content-only PR into a base with no deploy list was refused, and the worker ran a plain Opus agent whose review went unrecorded. The refusal still stands (the direct pass is for tests and narrow docs), but it now ends with the ordinary review of that PR, as a command that runs as printed (`python3 <path>/boss_review.py ... --track T`), which records a round, says whether Codex is skipped for its usage limit (the Opus fallback then runs at once) or asked first, and that a plain Opus agent leaves no record.
- **The merge gate refuses a head whose CI is not complete and green, on every path (merge-flow ticket 03, 2026-11-22).** Only the docs/tests-only rule read the check runs; a Codex GO, a provisional GO on a non-deploying base, `--test-only-since` and `--merged-base-since` merged without them, and two PRs merged while their only check was still queued. Now any queued, running or red run, no run, more runs than listed, a missing `required_checks` name or a failed read refuses with `ci-not-green` (exit 3), under `--dry-run` too. `SKILL.md`: on every pulse the boss runs the gate's `--dry-run` on every open PR of its track and merges those that pass, without waiting for the worker's message; the worker still reports, ticks and cleans up after the merge.

## 0.31.0

- **`spawn --autocompact <size>` gives one worker its own compaction window (the owner, 2026-11-20).** The owner's global `autoCompactWindow` went to 120k; a compaction leaves about 26k, so 90k of room. For a ticket that must hold many files at once the boss spawns its worker with `--autocompact 200k`. The size is stamped on the pane as `@worker_autocompact`, so `restart` and `move` keep it and a plain `retire` clears it. It is checked against `claude`'s own rule (`auto`, or 100k to 1M; a bare number under 1000 means thousands) before any pane is made: a value `claude` refuses would otherwise exit in the new pane and leave it behind after a 30 s wait. The option applies to `spawn` only.
- **Review minors of #177–#179 closed (2026-11-20).** A NEXT in prose starts a new item at a capital or digit and a placeholder with a reason (`Nothing queued; waiting on the owner.`) is no work; `settle` also ends once the new worker's tree stops growing; the spawn lock wait gives up after `BOSS_SPAWN_LOCK_WAIT` s (60) with a message, and without `XDG_RUNTIME_DIR` the lock sits in a private mode-0700 `claude-boss-<uid>` directory; tests cover `--boss` reaching `settle` and skip the unwritable-park test under root.
- **The memory floor check and the worker launch are one locked step (2026-11-20).** Two bosses could read the same MemAvailable, both pass, and together breach the floor; `spawn` now holds a per-user flock (`$XDG_RUNTIME_DIR/claude-boss-spawn-<uid>.lock`) from the check until the new worker has grown to the size the check estimated (30 s at most).
- **The pulse counts a NEXT written as plain prose.** `_entries()` dropped an unbulleted first line, so with every worker busy that entry never entered the unassigned list and `spawn-next` was not emitted. A NEXT with no bullet is now read as prose: a line joins the one above until a sentence ends, and each sentence is an item; where bullets exist, a line above the first is still an intro. Prose now also counts as work for the idle Stop block and for retiring. A placeholder (`none`, `nothing queued`, `n/a`, `-`, any case, optional final period) is no work and does not block a Stop. `boss-goal check`'s `next-count` uses the same reader, so both agree.
- **A park on an owner question obeys the two-hour limit and fails loudly (Codex NO-GO on #164).** An unreadable tracker no longer keeps an `owner:` park "waiting" past its age (the pulse), `boss-park --list` agrees with the pulse (unreadable is waiting, never over), and a park or clear that cannot be written exits 1 with the error instead of printing parked/cleared.

## 0.30.3

- **hand-to-boss also keeps private organisation names and private clone URLs out of a public repo (2026-11-20).** After 0.30.2 the same brief still carried a private org's name, in a clone URL and in a quoted guardrail.

## 0.30.2

- **hand-to-boss names a role, never a first name, in a public repo (2026-11-20).** A brief and three blocker lines written into the public sheaf repo carried the owner's first name; its public-tree guard then failed every open PR, while main's CI skipped the `.scratch`-only commits. `SKILL.md` now asks for the repo's visibility and, when it is public, for "the owner", "the client" or "the reviewer" in the brief and in any ticket line it writes.

## 0.30.1

- **A boss tells the owner only a blocker, a decision, or the answer to their question (the owner, 2026-11-20).** New section "What you say to the owner" in `SKILL.md`: routine progress (merges, workers waiting or done, tickets updated, parks) goes to the tracker, the goal page and `team-line`, with at most one line in the chat; an answer answers the question asked, without the state of the track; no closing "nothing is open for you", since `team-line --n 0` says it. The pulse text and the compaction restore were read and never asked for a summary, so they are unchanged. Incident: `references/incidents.md`.

## 0.30.0

- **The ticket graph shows what each worker is doing (the owner, 2026-11-19, goal-graph ticket 02).** A claimed ticket's worker carries the sign the session dashboard shows for it: 🔨 a turn in flight, 🧪 a job of its own open, 🔍 a review running; a worker at rest has none. The other states carry theirs too: `✅ done`, `○ ready`, `⏸ waiting`. The signs come from an optional activity feed: a URL in `pm/goal-graph.signs-url` that answers `{"signs": {track: {name: "busy"|"watching"|"reviewing"}}}` (agentview's `/api/signs`), read once per run with a 1 s timeout. No file, or no answer, draws the names without signs, as before. A change of sign is a change of the block, so the sweep redraws it within a minute and an open page reloads.

## 0.29.1

- **The ticket graph drops its `linkStyle default` line.** It was removed while a goal page with the graph would not finish loading in sheaf. A later check showed it was not the cause: in a clean headless Chrome the page loads with and without the line, and the earlier "frozen renderer" readings came from the browser extension used to test, which timed out on every page. Edges keep mermaid's own colour; the test that keeps `linkStyle` and `%%{init}%%` lines out stays.

## 0.29.0

- **The goal page carries its ticket graph, kept up to date (the owner, 2026-11-19, goal-graph ticket 01).** A goal with a `## Tickets` source gets a section `## Ticket graph` at the top, after the `# Objective` heading and its `_Status:` line, before `## Outcome`: a mermaid `flowchart TD` (top to bottom) that sheaf renders, drawn from `frontier.py`'s classification by fixed rules. One node per ticket (`<num> · <title>` cut at 48 characters, and the state: `ready`, the worker's name, `waiting`, `done`), one edge per Blocked by, an external blocker as a dashed red node, colours by state only (done green, claimed blue, ready amber, waiting grey), and one line `n tickets: d done, c in progress, r ready, w waiting · read HH:MM`. The new `skills/boss/goal_graph.py` writes only between the `ticket-graph` marker comments and only when the block changed (the read time aside), so an unchanged frontier never reloads the page; it swaps the block in the text it read, checks the file still holds that text just before the rename, and retries once, so an edit the owner makes in sheaf is never overwritten. A broken source keeps the last diagram and names the error on the summary line. Three callers: the pulse on every Stop of an open track (cache only for a GitHub graph), `frontier.py claim` after a claim it made, and the new `boss-goal-graph.timer` every minute (`goal_graph.py sweep`, silent). Run `install.sh` once to render and enable the timer; `bin/boss-link` names it as missing until then. The pulse and the graph share one reader and one writer of the GitHub frontier cache (`boss_store.cached_frontier`, `boss_store.refresh_frontier`).

## 0.28.0

- **The pulse cannot be silent unexplained: one log line per Stop (pulse-park ticket 01).** Every Stop of a boss session writes a line to `pm/.pulse/<sid>.silence.log` (rotated at 1 MB): the time, the track, and the gate that held the pulse back (`stop-hook-active`, `no-track`, `no-goal`, `objective-closed`, `background-tasks`, `rate-gate`, `open-question`, `nothing-to-say`, `memory-short`, `block-let-go`) or `blocked` / `fired`, with the idle workers and unassigned items when known. A session that is not a boss is not logged and a log that cannot be written never fails the hook. `boss-pulse.py why <track>` counts the last day's Stops per gate and gives the last firing.
- **The boss cannot end its turn while work lies around (pulse-park ticket 06).** When a worker is idle without a valid park and unassigned work exists (a READY ticket, or a NEXT item with no `(→ Name)` mark), the Stop hook blocks the Stop and its reason names each idle worker and the unassigned items; the ways out are a dispatch or a checked `boss-park`. A block holds one turn (the hook never stacks on its own block, and honours `stop_hook_active`); after 3 blocks in a row for the same idle set the pulse lets go with the ordinary text and logs `block-let-go`; a dispatch or a park, or an hour without a block, starts the count again. A worker idle with nothing left to hand out and no park gets "retire X", with no block. Nothing reaches the owner.
- **Below the memory floor, retire the longest-parked worker first (pulse-park ticket 07).** When the ready tickets ask for a spawn and `memfloor.refusal` says memory is short, the pulse no longer says "Spawn n": with parked workers (idle workers whose park still waits, plus expired parks) it names the one parked longest, with the refusal text, and tells the boss to retire it (`--require-idle --kill`), mark its park with the new `boss-park <track> <worker> --retire` (the event stays recorded; a new session of the same name does not inherit it; the park moves to the key `retired:<worker>`, so neither a dispatch to nor a new park of a new session with that name touches it; once the event has happened or 2 hours passed the pulse says to hand that work on and `boss-park <track> <worker> --clear --retired`; for 15 minutes after a retire no other worker is offered, so retires do not cascade; when nobody is parked the pulse text says `MEMORY: ... start nobody`), note it on its Tracker line, then retry the spawn once. Only a park that still holds can be retired: a worker whose park is over or expired is idle already and is dispatched. With nobody parked it starts nobody, does not block, and the Stop line is `memory-short` with `refusal=` (free memory, cost, floor). The pulse reads `/proc/meminfo` (`BOSS_MEMINFO` in tests) only when a spawn may follow.
- **A park on a PR merged or on CI finished, and the worker's own park (pulse-park ticket 04).** `boss-park <track> <worker> --until pr:<owner/repo#N>-merged` wakes when the PR is merged (or closed: it will not merge); `--until ci:<owner/repo#N>` wakes when every check run of the PR's head has concluded or the PR is no longer open (no check run yet holds). The pulse reads both with one `gh pr view --json state,statusCheckRollup` per PR, cached in `pm/.pulse/<track>.gh.json` for a minute (a failure too), inside a 3.5 s budget per pulse; a `gh` failure or unreadable answer keeps the park and writes a line to `pm/park-gh.log`. Where a worker's PR is recorded: nowhere before (free text in its report, `pm/reviews` keyed by repo and PR number). The record is now the worker's own park: the reporting contract tells a worker that reports an open PR it waits on to run `boss-park <track> <name> --until ci:<owner/repo>#<N>` first, so it stays out of IDLE NOW, keeps its PR, and READY tickets beside it are spawned for.
- **No worker limit, an 8 GB memory floor instead (the owner, 2026-11-19, pulse-park ticket 02).** The pulse asks for one spawn per ready ticket beyond the idle workers, with no `BOSS_SPAN` cap (removed from `policy.py`). `boss-lifecycle.sh spawn` runs `memfloor.py check` and refuses, with the free memory, the new worker's estimated cost (mean resident size of the boss's workers, at least 0.5 GB) and the floor, when less than `MEMORY_FLOOR_GB` (8) of `MemAvailable` would remain. A goal file may say `Workers: N - <reason>`: the pulse caps the spawn at N and shows the reason ("team 3 of 3: ..."); without a reason it ignores N and says so.
- **The pulse reads who works on which NEXT item on a track without a ticket graph (pulse-park ticket 05).** The boss marks an item `(→ Name)`; the pulse counts the items with no mark, or a mark naming a worker that is gone, as unassigned and says so (`UNASSIGNED in NEXT: n of m; marks naming a worker that is gone: ...`). Idle worker and unassigned item: dispatch; more unassigned items than idle workers: a new `spawn-next n` action asks for the difference, within the team's room. `refill-next` is no longer said while NEXT holds marked items. A mark naming an idle worker counts as unassigned too (that worker is not on it). A track with a graph still uses the graph and ignores the marks. `team()` in `boss-pulse.py` returns a third value, the names of all live workers (`None` when the roster cannot be read, and no mark is called gone then).
- **`boss-park`: an idle worker waits only on an event the pulse can check (pulse-park ticket 03).** `boss-park <track> <worker> --until <event>` records a park with its start time; `--list` shows the parks and `--clear` drops one. Three local events: `ticket:<id>` (the ticket graph reports it done), `worker:<name>` (that worker's session is idle or gone) and `owner:<question id>` (no open blocker names the question any more; the boss clears it on the concierge's `ANSWER`, and the id must stand on an Open blockers line when it parks). Another kind, a missing target or a clock time is refused with the allowed events (exit 2). A park lasts 2 hours. The pulse keeps a worker with a live park out of its idle list, says "X's wait is over (ticket 12 done): dispatch it" when the event happened and "X has waited 2 h on <event>: dispatch, re-park or retire" when the time ran out, and no longer accepts "parked on purpose" in words. A message from the boss to the parked worker (not an `ASK`) drops its park (`boss-guard.py`). Parks live in `pm/.pulse/<track>.parks.json`, under the store's lock.

## 0.27.0

- **`boss_review.py` skips Codex by itself while its usage limit holds (the owner, 2026-11-19, ticket 49).** A Codex attempt that fails with the usage-limit error line (`ERROR: You've hit your usage limit ... try again at <time>`, at the start of a line; a timeout, an auth or a network error never counts) writes the reset time to `pm/reviews/codex-limit.json`, with an explicit UTC offset: Codex names the time on the machine's clock without a zone, so it is read as local time and every comparison is between aware datetimes. A message with no usable time, or one more than 8 days off, skips for one hour. While that time is ahead, a review that may run the fallback (`--track`, `--allow-fallback`) does not start Codex: the labelled Opus fallback runs at once, as `--opus-direct` does. Round record: `codex_skipped` (`reason`, `until`, `parsed`); comment head: `Fallback review N (<model>, Codex skipped: usage limit until <UTC time>; ...)`, with `(no reset time in the message: skipped for one hour)` for a guessed hour. The file is one per machine, read by every track and repo (the limit is per account); one past its time is ignored and removed by the next review that reads it; there is no switch. A skipped round writes nothing to `attempts.jsonl`, so `codex_health.py` counts it as neither a failure nor an answer, and its GO is still listed for the Codex recheck. A review with no fallback allowed still asks Codex.

## 0.26.0

- **NO-GO only for a serious defect, and the reviewer starts from the diff (the owner, 2026-11-19, ticket 48).** `build_brief` carries the text measured on 2026-11-19 (25 rounds: 29% cheaper per review): each `FINDING:` is tagged `[SERIOUS]` (a wrong result, a crash, data loss, a security or privacy breach, a failed deploy) or `[MINOR]`, and the verdict is NO-GO only when one is SERIOUS. The reviewer reviews from the fenced diff and opens other files only for a specific concern, never a whole file over 300 lines. A GO with MINOR findings stays a GO: the worker fixes them in the same push and merges, with no new round. The tags reach the PR comment as written. SKILL.md, the `codex-review` skill and the global CLAUDE.md say the rule.
- **`boss_review.py --since SHA`: the round after a NO-GO reads only the fix diff (ticket 46).** The reviewer gets `git diff SHA..HEAD` and the findings of the round whose head was SHA, fenced as data; the comment says `Fix diff since: SHA` and the record keeps `since`. SHA must be the head of an earlier round with a verdict and an ancestor of the head, else exit 2 with nothing claimed. Every round record now also keeps `files` (the files its diff touches) and `findings` (how many `FINDING:` lines). The merge gate counts a fix-pass GO for the head only when the round at SHA was a NO-GO or a GO with findings and the fix diff touches no file outside the files that round reviewed; otherwise it refuses with `fix-diff-needs-full-round`. A round written before this release has no `files`, so a fix pass over it needs a full round.

## 0.25.0

- **The boss runs at effort `medium` (the owner, 2026-11-15; was `high`).** `bin/boss-start` defaults `BOSS_EFFORT` to `medium`; SKILL.md and `references/models.md` say so. This release also ships the 2026-11-15 change below: a boss started before it was installed ran on 0.24.1 with `--autocompact 450k`.

- **The boss costs less per turn: Opus 5.5, compaction at 200k, and no polling (2026-11-15).** Measured over 2026-11-13..15 on the owner's fleet: bosses were 25% of the spend, 67% of it cache reads at a 220-260k median context; review subagents were 29% (767 of 808 subagents). `bin/boss-start` now starts the boss on `opus` (Opus 5.5) with `--fallback-model sonnet` and `--autocompact 200k`, was `fable`, `opus` and `450k`: Opus 5.5 is cheaper than Fable on every price column, cache reads included ($0.20 against $0.25); a measured boss call costs $0.067 against $0.108. `policy.py` lowers the boss band to `BOSS_EVAL, BOSS_RESTART = 150_000, 250_000` (was 400k/500k). SKILL.md gains "4. Waiting": wait on one event instead of re-running `gh pr list` or `cat`, an idle notice after the report needs no tool call, `team-line` once per turn, batch tracker edits. The review dispatch text forbids workers' own review subagents beyond `boss_review.py` and `code-review` once, re-reads only the diff of fixes, and review lenses are no longer a burst example; the boss does not re-review a PR its worker had reviewed. `references/models.md` is rewritten with the 2026-11-15 prices. Bosses already running keep their old settings until restarted with `boss-start`.

## 0.24.1

- **The merge gate merges in a private repository on GitHub's free plan.** `queue_problem` read `repos/OWNER/REPO/rules/branches/BASE` and refused every PR (`gh-read-failed: merge queues are not supported and cannot be ruled out`) when GitHub answered HTTP 403 "Upgrade to GitHub Pro or make this repository public to enable this feature." (found on thinkingtoo/tt-tiroir). That answer means the plan has no rulesets, so no `merge_queue` rule can exist: rulesets are available in private repositories only on Pro, Team and Enterprise Cloud ([About rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)) and merge queues in private repositories only on Enterprise Cloud ([Managing a merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue)). Only that exact answer passes (a failed read, `(HTTP 403)` in gh's error, a JSON body with status "403" and that message); any other 403, a 404, a timeout or an unreadable body still refuses, exit 7. The GraphQL read of the queue and of the PR's auto-merge state still runs. Every `merges.jsonl` line that reached the queue check carries `queue_rules`: `read` (the rules were read) or `plan-has-no-rulesets`.

## 0.24.0

- **Every command the owner types is a Paste made by the boss, before it asks.** The docs said the concierge carries it "on its own card"; it did not, so the owner got commands with no Paste. SKILL.md, `escalation.md` and `concierge.md` now say the boss creates the Paste on its own card before every `ASK` or `AskUserQuestion` with an option that has the owner type something (consent questions too), names the title in the question, and makes the Paste first when an answer picks such an option. `concierge-brief.md`: the concierge creates it as a backstop when an `ASK` holds a `$ ` command and names none. `boss-guard.py` now also runs on `SendMessage`: a registered boss's `AskUserQuestion`, or `SendMessage` starting `ASK`, with a `$ ` command and no word "Paste" is denied with the way to make one. The check is on the text, so any "Paste" in it clears it; AgentView cannot say whether a Paste exists.

- **Bosses and concierges hand merges to the merge desk (merge-desk ticket 09).** A PR with its GO that waits only for the owner's merge goes to `desk ready OWNER/REPO N --what … --rec merge --why …` (AgentView's `hooks/desk`), not to a Paste and an `ASK` per PR; the ask stays for decisions that are not a merge. SKILL.md P13/P14 says how (pinned head, `desk status` must say `waiting`, no push after, deploy lines from `branch_deploys.py` in `--why` until the desk checks them), P12 and `references/escalation.md` point to it, a gate refusal is not handed over, the live head must be the one the GO was given on and CI green on it before `desk ready`, the concierge brief says merges never reach the concierge (it still judges nothing), and Phase E's state line and recap list the boss's desk items. Docs only.
- **`--merged-base-since` refuses a merge that may have resolved a conflict in a PR file (codex-down ticket 54).** A fourth compare, `SHA...base`, lists what the base changed since it left the GO'd head; any PR-owned file among them refuses (`pr-file-changed-on-base`). Before, a merge that kept the reviewed text of a file both sides had changed left that file out of `SHA...head` and in both ownership compares, so the gate merged and the base's change was thrown away. SKILL.md rule 4 says what the code does. Round 2 narrows the window in which the base moves: the gate records the base's tip, makes all its compares against that sha, re-reads the tip right before `gh pr merge` (moved: refused as `base-moved`), and after the merge alerts when the merge commit's first parent is not the recorded tip. Merge queues are not supported: before `gh pr merge` the gate refuses (`merge-queue-unsupported`) a base with a merge-queue ruleset or queue, or a PR with an auto-merge request or a queue entry, and refuses (`gh-read-failed`) when that cannot be read; it never passes `--auto`, so a merge that was made completed or failed. A PR that is not MERGED after `gh pr merge` is `merge-not-completed` (was `not-merged`), alerted "check by hand", with no undo.
- **`boss_review.py --opus-direct` runs the Opus pass straight away for a tests-only or docs-only PR (codex-down ticket 52).** Review by risk rule 2 no longer spends Codex quota on a PR whose every file is a test or narrow docs: the flag refuses (exit 5, the file named, nothing claimed) unless `boss_merge`'s own classification (`read_deploy`, `read_compare`, the new `files_problem`) passes, and any doubt (no deploy list or `test_paths`, a compare that failed, was cut short or lists no file) refuses too. Then the confined Opus reviewer runs alone (`reviewer_chain.py --skip-codex`, one attempt) and the round is the provisional one rule 2 accepts: bound to the head, reviewer `opus`, `review: "opus-direct"`, with no Codex attempt in `attempts.jsonl` (so it is no Codex failure), no tracker line and no health sync (so no Codex recheck is owed). The comment is headed `Direct Opus review N (model, review by risk, not a fallback; ...)` and says Codex was not asked. It takes no `--track`. A PR with any other file still goes the normal way.
- **The merge gate's review-by-risk rules, round-3 follow-ups (codex-down ticket 51).** (1) Fail-open closed: `--merged-base-since` refuses a PR that owns no file at either head (`pr-owns-nothing`), and the compare refuses an empty file list for `diverged` as it did for `ahead` (`compare-no-files`). (2) Rule 2 no longer reads "green" off the check runs that exist at that moment: the base's `.boss/deploy.json` lists `required_checks`, each must have succeeded on the head, and a repo without the key gets no rule 2 (invalid value: every branch deploying). (3) Rules 2 and 4 combine: a provisional GO on a deploying base, earned by a docs/tests-only PR that later merged main, passes `--merged-base-since` when the PR's files are docs and tests and the required checks have succeeded on the live head (`provisional-go-docs-tests-only-merged-base`); a waived GO still refuses. (4) A base with a slash (`release/1.0`) in the compare path is percent-encoded: checked against GitHub, `compare/feat%2F02-pr-review...main` answers like the unencoded form; a test pins it. (5) SKILL.md rules 2 and 4 say what the code does.
- **The merge gate learns review-by-risk rules 2 and 4 (codex-down ticket 50).** `boss_merge.py --merged-base-since SHA` passes a live head that is the last GO's head plus a merge of the base when none of the PR's own files differ (reads SHA...head, base...head and base...SHA from GitHub; refuses on a failed, truncated or unlisted compare, no merge commit, any PR file touched, or a different set of PR files at the two heads (a merge that undid a change of main); reason ends `-merged-base`). A provisional GO on a deploying base, which was exit 4, now merges when every file the PR changes is a test (`test_paths`) or narrow docs (`README.md`, `CHANGELOG.md`, `docs/*.md`, never `SKILL.md`, `AGENTS.md`, `CLAUDE.md` or an agent-instruction directory) and all check runs of the head are green; reason `provisional-go-docs-tests-only`; no round, a waived GO or a superseded GO still refuse. `boss_review.py` unchanged (follow-up in the ticket).
- **Review by risk (codex-down ticket 49, docs only).** The owner's decision of 2026-11-13 is in `skills/boss/SKILL.md` ("Review by risk", and the review dispatch text): Codex reviews once and only PRs that touch gates, security, deploys or data; tests-only or docs-only PRs merge on green CI with at most one Opus pass; a second round only after a class a or b finding; after main is merged into a branch there is no re-settle comment and no new review, the boss checks that `git diff <reviewed> <final> -- <files>` is empty; re-measure tokens, minutes and findings per PR on 2026-11-27. No code changed.
- **The goal readers skip sheaf-comment blocks (codex-down ticket 48).** `next_items`, `criteria` and `tick` read the lines inside a multi-line `<!-- sheaf-comment … -->` block as section content (a `- x` line in a thread became a NEXT item, a `- [ ] x` line a criterion), and the section-end scan stopped at a `## ` line inside a block. One masking step, built on ticket 47's block matcher, now hides every block from the readers and from the section-end scan; the writers still carry blocks byte for byte. Parked: CR/LF and U+2028 inside a block.
- **`boss-goal set` and `set-next` keep the owner's sheaf comments; a heading with a comment glued to it is still a section (codex-down ticket 47).** `with_body` and `set_next` dropped every `<!-- sheaf-comment … -->` block of the text they replaced, and the section lookups did not recognise `## Done when<!-- sheaf-comment … -->` (0 criteria found instead of 10). Blocks are now carried over as opaque spans, byte for byte; a glued block stays on its heading; an unclosed block, or a glued block whose heading the new body lacks, is refused with the file unchanged.
- **A preset is classified by its identity, not by full equality (ticket 45, class b).** `claude_launch` used `fb in PRESETS.values()`, so the Fallback `boss-goal` rebuilds (`--fallback-tools Read,Grep,Glob`) was not equal to `OPUS`, counted as custom and lost an activated checkout `.venv/bin` that MCP servers and hooks need (the ticket-21 failure, on the boss-goal path). `_is_preset` now takes a Fallback with a preset's name and model and no `extra_args` or `env_unset` of its own as that preset, whatever `allowed_tools`, timeout or `when` it carries; `boss_review.fallback_spec` (same name and model, its own confinement) stays custom and keeps the filtered PATH.
- **`codex_blocker.py TRACK` reports an unreadable attempts log, in one line, exit 2 (codex-down ticket 44, class b).** An `attempts.jsonl` that exists but cannot be read (a directory, mode 000) raised `OSError` inside the tracker update; `main()` caught only `ValueError`, so the command exited 1 with a traceback and the tracker stayed unsynced. It now prints `codex_blocker: cannot read <path>: <reason>` and exits 2, like `codex_health.py`. `boss_review` already caught the error and said it once; a test pins that.
- **An owner's choice does not clear a `Codex down` blocker (ticket 42).** `references/concierge.md` told the boss to clear a blocker on any `ANSWER`; for this one it now says to record the choice with `codex_blocker.py --choose` and leave it open, and SKILL.md says a recorded choice does not clear it. Only the sync clears it, when Codex answers, so a later failure is not asked again. A test pins both texts.
- **`--list` honours only a valid `cleared=`; an `Owner/Repo` entry is one entry (ticket 43, class b).** `boss_recheck.py --list` counted any `cleared=<text>` as cleared, `cleared=bogus` included, so it exited 0 with a merged-NO-GO blocker still open; it now clears only a marker `tracker.validate` accepts with a readable `cleared=`; anything else keeps the release stopped. `_entry_of` now lower-cases the repo of a `[prov]` line, so a hand-written `Owner/Repo` entry is rechecked, pruned and listed like any other (before, it was listed and never rechecked or pruned).
- **`boss-run` refuses `gh pr -Ro/r merge` (ticket 41, class a).** The hard rule `PR merge outside boss_merge` took a repo option between `pr` and `merge` only as `-R`/`--repo` plus whitespace or `=` and a non-empty value, so `gh pr -Ro/r merge 5` and `gh pr --repo= merge 5` reached the reviewer. It now takes every form `gh` accepts there (`--repo V`, `--repo=V`, `--repo=`, `-R V`, `-RV`, `-R=V`), in any number and mix, and an empty value too (an empty argument `--repo ''` reaches the rule as two spaces). Tests pin each form as a merge and the same forms before `view`, `checks` and `comment` as not a merge.
- **The unread-stub baseline shrinks by 40 (codex-down ticket 46).** The 35 `test_boss_review` and 5 `test_bin` tests that ticket 36 exempted now read the `codex` stub they install: each asserts from the call log how often the reviewer was asked (once per review that got as far as it; none when Codex is absent; two where a test runs two reviews, as the concurrent and retry tests do), and the `GoalReviewers` tests also that `claude` was called once where Opus or Fable answered. `assertLockIsFree` now asserts that the next review asks Codex exactly once. Their 40 lines are gone from `skills/boss/unread_stub_baseline.txt`, which holds 53 entries, all `test_reviewer_chain`. No existing assertion changed, and no test turned out to call a tool it should not.
- **The unread-stub baseline shrinks by 31 (ticket 40).** The 31 `test_boss_run` tests that ticket 36 exempted now read every stub they install. Where the reviewer is asked, the test asserts the Codex call count from the log (one per run; one per command, per answer or per case where a test loops) and, where Codex answered or never ran, that `claude` was not called, or called once where Opus answered; the `FailClosed` tests, whose chain is a `python3` stub, say in `tearDown` that the approving `codex` beside it is unused. Their 31 lines are gone from `skills/boss/unread_stub_baseline.txt`, which holds 93 entries. No existing assertion changed (the `HardRules` command list became a tuple, unchanged), and no test turned out to call a tool it should not.
- **The unread-stub baseline shrinks by 31 (ticket 39).** The 14 `test_waiver`, 12 `test_boss_review_track` and 5 `test_boss_review_brief` tests that ticket 36 exempted now read every stub they install: a test that posts or fails to post a waiver comment asserts the `gh` comments (one, or two for a second waiver), one that must not reach `gh` says `expect_unused("gh")`, and a test that runs a review through Codex asserts one `codex` call (two in the end-to-end test, whose stub comes after four absent runs). Their 31 lines are gone from `skills/boss/unread_stub_baseline.txt`, which holds 124 entries. No existing assertion changed.
- **The unread-stub baseline shrinks by 28 (ticket 38).** The 27 `test_boss_recheck` tests and the 1 `test_codex_health` test that ticket 36 exempted now read every stub they install: `codex_heads()` also asserts one `codex` call in the stub's log per head noted, a test that reviews a PR asserts the head, and a test that must start no review says `expect_unused("codex")`. Their 28 lines are gone from `skills/boss/unread_stub_baseline.txt`, which holds 155 entries. No existing assertion changed.
- **The pulse no longer tells the boss to ask again a blocker the owner has answered (ticket 37).** `render()` printed `BLOCKED, and you are ending your turn without asking` for every line under Open blockers, and `decide()` led with an `ask`, even after `codex_blocker.py --choose` had recorded `- [codex-choice <id>] <choice> - <ts>`; on the codex-down track it fired every turn and broke "never send a question twice". `boss-pulse.py` now reads the choice with `codex_blocker._state`: the entry whose marker carries the decided id leaves `facts.blockers` and is shown as `DECIDED by the owner, do not ask again: ... (owner chose X)`, with no `ask` action. A malformed choice, one for another id, one outside Decisions in force and several open Codex down lines decide nothing. A marked line already presses no pulse rung (the ladder owns it). A marker that does not parse (a line closed by hand) is skipped, not raised, and the lines are split the way `_state` splits them.
- **R25 enforced by the test harness (ticket 36).** `Sandbox.cleanup()` fails a test that installed a `codex`, `claude`, `gh` or `tmux` stub and never read its call log; `calls_of(name)` reads it and `expect_unused(name)` declares the tool must not be called (it fails if it was). 183 existing tests do not meet the rule yet, so they are listed in `skills/boss/unread_stub_baseline.txt` and exempt; a test outside the list fails, and a listed test that now reads every stub it installs fails until its line is deleted, so the list only shrinks.
- **A stray quote no longer hides a broken `Codex down` line (ticket 31, class c).** `_is_cd` strips quoted values with `"[^"]*"`, which pairs quotes left to right, so a hand-edited marker with an odd number of quotes (`[ladder t0=bad ask="say "hi" id=cd261112090000 next="x"]`) lost its `id=`, was not counted as a broken `cd` line, and the next down sync raised a second blocker beside it. An `id=` field before the first quote (where `render_marker` writes it) now decides alone, so a broken marker of another blocker that names a `cd` id in its prose is still not a `cd` line; without one, a line with an odd number of quotes is searched unstripped. Declined: `id=cd261112090000x` stays not-a-`cd`-line (a thirteenth character is not this marker's id; `Edges` pins the thirteenth-digit case), so a hand typo like it is a line the sync does not own. Class d: the symlink test and the `tracker.update` docstring now say the target is left as it was and the old code turned the link into a regular file; two `Edges` tests say in their docstrings that they pass on main too.
- **Codex health, second-generation edge cases (ticket 30).** Tests, a docstring and a ticket line only. The duplicate-key test now puts the duplicate line after a failure, so resolving to the last key (an answer) and skipping it give different results; the torn-write test no longer pins docstring wording; `codex_health.py` says a repeat at any depth is skipped and why that is left as it is; the 05b box names the exit-2 case of ticket 18.
- **`claude_launch` tests, precision (ticket 29).** Tests and a comment only. The sibling-name test now asserts the argv names the sibling's own `claude` (a bare `startswith(base)` made it pass by starting the stubs' one; checked by mutation: it fails); the refused-link test asserts no later entry's `claude` was started and that `claude_launch` itself returns None; a new test pins a relative `cwd` with a deleted process cwd as absent. The `except OSError` comment in `claude_launch` names all three causes (a deleted current directory, a `PermissionError` from `getcwd`, a relative `cwd` against a deleted process cwd), all failing closed.
- **Tracker writer, second-generation edge cases (ticket 28).** `insert_in_section` on a CRLF file with no final newline gives the last line its `\r` and leaves the new line bare, so the file no longer mixes endings. `tracker.update` re-raises an exception from `fn` without touching its `__cause__`. `add_line` uses one ASCII class for its word boundary and for the test that switches it on, so a non-ASCII edge of a tag gets no boundary. `boss_review.py` (`_listed`, `prune_provisional`) and `boss_ladder_core.py` (read and temp-file write) pin `encoding="utf-8"` like `tracker.update`, so a non-UTF-8 locale no longer makes the ladder rewrite a tracker in that encoding. Declined with tests that pin it: a bare tag in `add_line` still finds any line of the section, prose included, and a malformed marker holding the tag still counts as there; the docstring says so and `marker_tag(id)` is the id lookup that prose cannot match.
- **`--list`, the release stop and the recheck in SKILL.md (ticket 10b).** `boss_recheck.py --track T --list [--repo OWNER/REPO]` prunes the provisional list, reads each entry's state with `gh pr view`, prints `PROVISIONAL <repo>#<N> round <NN> state=<S> head=<sha>` for each entry that counts and exits 1 when there is one, else 0; it starts no review, no worktree and no `codex`, and needs no `--checkout`. An entry whose PR reads as `CLOSED` without a merge does not count (it stays until the owner deletes its `[prov]` line by hand); a state that cannot be read counts. SKILL.md tells the boss to run the recheck whenever a Codex review answers and at wrap-up, to dispatch the author or any free worker with the round file on a `DISPATCH` line, and to stop Phase E and any release request (version bump, tag, publish, reinstall) while `--list` exits 1 or fails. An open `Codex NO-GO on merged` blocker is printed as `BLOCKER <repo>#<N> round <NN>` and also holds the stop (its entry is gone); a crash in `--list` is exit 7, never 1. Ticket 10 is done.
- **The prune keeps the entry of a PR that merged at another head than the entry's (ticket 35, class a).** Rule 1 of `prune_provisional` removed an entry when a Codex GO sat on the entry's head; after a provisional GO on head A, a provisional GO on head B and a Codex GO on B, a PR merged at A lost its entry before the recheck saw it, and the merged code was never re-reviewed. For a merged PR rule 1 now applies only when the merged head is the entry's own; otherwise rule 4 decides (a Codex GO on the merged head removes). An open PR is unchanged.
- **Head binding, edge cases (ticket 27).** Tests only, plus the rule for an abandoned PR's entry: the owner deletes its `[prov]` line by hand (no age limit, so a reopened PR still finds it). `test_boss_review_head_binding.py` runs case A as it really happens (the entry goes on B and 04's `decide` refuses the force-push back to A with `superseded-go`), case B with two real provisional GOs, and case C through CLOSED, OPEN and MERGED; its `prune_and_count` also asserts no new `claude` call. `test_boss_merge.py` adds the rows for a later round on another base and a later `post-failed` GO.
- **The recheck: `boss_recheck.py` (ticket 10a).** `skills/boss/boss_recheck.py --track T --repo OWNER/REPO --checkout DIR [--author NAME]` has Codex review again each PR on the provisional list, Codex only (`allow_fallback=False`: it never starts `claude`). Each review runs in a detached temporary worktree outside `--checkout`, fetched from `refs/pull/<N>/head` and checked equal to the head `gh` read, so a deleted or advanced branch changes nothing and the shared checkout is never moved; an open PR is reviewed at its live head, a merged PR at its merged head, a PR closed without a merge not at all. `prune_provisional` runs at the start and after each review; no answer from Codex, a failed fetch or a failed `gh pr view` leaves the entry and the pass goes on. A Codex NO-GO on an open PR prints `NO-GO <repo>#<N> round <NN> author=<name>`; on a merged PR it writes an open blocker (id per round, ladder marker, `boss-alert 0` once), removes exactly the entry line it read, and prints `DISPATCH <repo>#<N> author=<name> round=<NN>`. A crash between the blocker and the removal is resumed from the round file (posted or post-failed NO-GO above the entry's round): no new review, no second blocker, no alert, also after the blocker was cleared. Exit 0, 2 usage or an unusable track ("no blocker can be rechecked"), 7 the tracker unreadable. Ticket 10 is split into 10a (this) and 10b (`--list`, the release stop, the SKILL.md text); One pass per repo runs at a time (an flock under `pm/reviews/`; a second says so and does nothing, so it cannot remove the first one's worktree as a leftover). The boss does not run the recheck until 10b.
- **The gate's test-only exception: `boss_merge.py --test-only-since SHA` (ticket 11b).** The owner's rule that fixes after the last GO which touch only tests need no new review is now executable. It is looked at only when the live head has no deciding round (`no-round`; any other answer for the live head stands, so it never overrides a NO-GO or a `superseded-go`). Then `SHA` must be 40 lowercase hex digits (anything else is exit 2 before `gh` is asked), the head of a posted GO that `decide` allows with `SHA` as the head (a provisional or waived GO on a deploying base is exit 4 `deploying-base`, one a later round supersedes is exit 3 `superseded-go`, a `codex` GO on `SHA` still qualifies), with no NO-GO on any head in a higher round (`no-go-after-since`), and every file of `gh api repos/R/compare/SHA...head`, a rename by both its names, must match an entry of the base branch's `test_paths` (`fnmatch.fnmatchcase` on the whole path, so `*` also crosses `/`). Refused with exit 3 and the reason in `merges.jsonl`: `no-test-paths` (no list, or an invalid `deploy.json`), `not-test-only`, `compare-failed` (the call failed, ran past the timeout or answered something that is not a comparison), `compare-not-ahead` (anything but `ahead` or `identical`, so `behind`, `diverged` and a force-push), `compare-truncated` (a page of 300 files, the API's limit), `compare-no-files` (`ahead` and no file listed). A merge under the exception ends its reason in `-test-only`, and every line of a run with the flag carries `since`. SKILL.md P14 loses "(arrives with ticket 11b)". This repo's own `.boss/deploy.json` lists `"test_paths": []`, so here the exception refuses every file until the owner lists some.
- **`boss-run` refuses a merge typed by hand, and the skill states what the merge gate does not cover (ticket 11a).** A built-in hard rule `PR merge outside boss_merge` refuses `gh pr merge` (a repo option before or after `pr`, a path to `gh`, any case), the REST `PUT` of `pulls/N/merge` and the `mergePullRequest` mutation, with exit 5 and no reviewer asked; `boss_merge.py`'s own command line, `gh pr view`, a comment that says "merge" and the GET `gh api repos/o/r/pulls/N/merge` are not refused, a `gh` after `;`, `&&`, `$(`, a backtick or a quote is found too, `enablePullRequestAutoMerge` is refused with the merge mutation, the REST path takes `$N` and `{n}` as well as a number, and a command that only names the words (`echo gh pr merge`) is, since the pattern sees command text. SKILL.md, in P14, names `boss_merge.py` with its exit codes and `--test-only-since` (the flag arrives with ticket 11b), says a refusal is an instruction to get the right review, and states three limits: a hand-typed merge is outside the gate and only branch protection closes it, a retargeted base is found after the fact, and a listed branch that later deploys is unseen. Ticket 11 is split into an index, 11a (this) and 11b (`--test-only-since`).
- **Three class b bugs from the Codex re-review (tickets 32, 33, 34).** The `Codex down` blocker clears only when the log shows `policy.CODEX_UP_AFTER` answered attempts in a row since the last down period (`codex_health.health()` returns `recovered`, so one failure landing after the recovery does not hold the clear back); a deleted or truncated `attempts.jsonl` used to read as `up` and cleared it on the next sync (32). A Codex stderr tail goes into the public comment as its five final physical lines, not the last five non-blank ones, so a sensitive line behind blank lines is no longer pulled in (33; a blank line is shown as an empty indented line). `TRACK_RE` and `SID_RE` end in `\Z` and every caller uses `fullmatch`, so a track or session id with a trailing newline is refused (34); the other validators were checked and are listed in the ticket.
- **The merge gate: `boss_merge.py` (ticket 04).** `skills/boss/boss_merge.py --repo OWNER/REPO --pr N [--dry-run]` reads the PR once (`gh pr view`, identity checked as `boss_review.py` does), walks its `round<NN>.json` files from the highest down and runs `gh pr merge --repo R N --merge --match-head-commit <head it read>` only when the first round that decides allows it. A `codex` GO on the live head and base allows on any branch; a `provisional` (08) or `waived` (09c) GO allows only when the base is listed in `.boss/deploy.json` on the base branch (`gh api repos/R/contents/.boss/deploy.json?ref=<base>`, exact names, never read from the PR's head). It fails closed: a round file it cannot read as one of this PR's, a missing or invalid deploy file, and a provisional or waived GO that any later round (of any status, any head) supersedes (`superseded-go`, ticket 22) all refuse. Exit 0 merged (or allowed under `--dry-run`), 2 usage or a PR that is not open, 3 refused, 4 a weak GO on a deploying branch, 5 the merge or the check after it failed (`gh pr merge` returning 0 with the PR not `MERGED`, or on another base, or unreadable, also calls `boss-alert 0`), 7 a `gh` read failed. Every decision is one `O_APPEND` line in `pm/reviews/merges.jsonl` (mode 0600); a merge writes a `merging` line first, and if that cannot be written nothing is merged. The gate holds the PR's lock from its read of the rounds to the return of `gh pr merge` (exit 7, `lock-failed`, when it cannot take it), and decodes `deploy.json` strictly, so a corrupted answer is `bad-content` and never an allowlist. This repo gets `.boss/deploy.json` listing `main`. The hand-typed merge is still outside it until ticket 11 (`boss-run` hard rule, the skill text).
- **Merge on tests alone, only through `--waive` and the owner's consent (ticket 09c).** `boss_review.py --waive --repo R --pr N --checkout DIR --author NAME --track T --test-cmd CMD` runs `CMD` (`/bin/sh -c`, in the checkout, within `policy.WAIVE_TEST_TIMEOUT`, 900 s) and, if the owner chose `tests-alone` for the open `Codex down` blocker, it passes on a clean checkout that stands on the PR head, and nothing moved while it ran (re-read under the PR's lock), records a `kind: waived` round (reviewer `tests`, verdict GO) and posts `Merge on tests alone (Codex unavailable): CMD passed on SHA`. Exit 5 is a refusal that records nothing; 6 is a head, base or checkout that moved or turned dirty (a `head-moved` round, nothing posted). `codex_blocker.py --choose T tests-alone --test-cmd CMD` joins `wait` and `accept-fallback`, and the owner is asked again, in the boss's own turn, with a `CONSENT:` question that names the track and the command. The guard gains a PostToolUse hook on `AskUserQuestion`: a yes to exactly one such question writes `pm/consent/<session_id>.json` (mode 0600, ten minutes), any later Ask deletes it, and both commands refuse without a valid one. The token is a guardrail against a session that runs the command unasked; forging it as the same user is a residual the owner accepted (coverage R26). Real `AskUserQuestion` payloads (yes, no, free text) and a subagent's hook payload are fixtures under `skills/boss/fixtures/askuser`: a subagent reports its parent's `session_id`.
- **Owner's choice record, edge cases (ticket 26).** `codex_blocker.usable_tracker` takes a `verb`: `--choice` on a tracker that is not a regular file of yours says "no blocker can be read", `--choose` says "no blocker can be answered", and a raise still says "no blocker can be raised", so the first stderr line no longer contradicts the command. Tests: every `--choose`/`--choice` command run in `class Choice` asserts the `boss-alert` stub's call log did not grow (one helper, not one assert per test); `same_blockers` compares the Codex down entry with `tracker.set_ask(before, "Codex down; owner chose <v>")`, so only `ask=` is shown to change; a symlinked tracker and a tracker of another owner (`os.getuid` patched, since a test cannot chown), each with a blocker open so a write would show, are malformed for both commands and nothing is written.
- **Prune of the provisional list, edge cases (ticket 25).** `_codex_rounds` catches the `RecursionError` that a round file nested too deep gives the JSON parser, so that PR keeps its entries and the prune goes on with the next. An empty round file with a later round above it is a dead claim (rounds are claimed under the PR's lock) and is skipped, so a round left empty by a failed write no longer keeps its PR's entry for good; the newest round empty still keeps it. New tests for both, for a CRLF tracker, for two identical lines of one entry and for rule 2's boundary; two tests that proved less than they said now see the `gh` timeout and the tracker-lock wait fire, and the lock test closes its descriptor. The over-4300-digit round name is declined: a file name is at most 255 bytes.
- **Hand-clear hold edge cases (ticket 24).** `codex_blocker.sync` and `choose` take a `now` as having a UTC offset only when `now.utcoffset()` is not None; a `tzinfo` whose `utcoffset()` returns None or raises `TypeError`/`ValueError` is the same `ValueError` as a naive `now`, before anything is written, instead of a `TypeError` from the future-clear comparison aborting the sync. The two-outages test also asserts both raises reached `boss-alert 0`.
- **Provisional list edge cases (ticket 23).** `review()` resolves `--track` once, so an unusable track says "no blocker can be raised" once, not again from the health sync (which is skipped for it). A line under `## Provisional GO` is an entry only in the exact form the writer produces: `owner/repo`, a 7 to 40 character head, a round of at least two digits (`%02d` writes `100` from round 100), an ISO 8601 `at=`; a hand-edited line off that form is left alone, never replaced. A test pins that an unreadable PR after the list write ends `post-failed`, exit 7, with the entry kept and nothing posted.
- **Reviewer presets' `claude` resolution, edge cases (ticket 21).** `--fallback opus|fable` looks `claude` up on a PATH without empty, relative and checkout-local entries (ticket 15), and starts it by absolute path. Only that lookup is filtered: the preset's child gets our PATH minus its empty and relative entries, so an MCP server or hook found through an activated checkout `.venv/bin` still starts. The confined fallback's child keeps the fully filtered PATH. With no `--cwd` (boss-run, boss-goal) a preset keeps absolute entries under the current directory and links into it: there is no checkout to keep out; a test pins it.
- **`claude_launch` edge cases (ticket 17).** With no `cwd` and a deleted current directory the confined fallback is "absent" instead of raising `FileNotFoundError`; a `cwd` of `/` now keeps every PATH entry out (the prefix was `//`); the docstring says a refused link is final, "absent", with no later PATH entry tried. Tests cover a relative link straight into the checkout.
- **A hand-cleared Codex down blocker stays cleared until a later failure is logged (ticket 09a).** `codex_health.health()` also returns `last_ts`, the `ts` of the newest failure; `codex_blocker.sync` raises over no open line only when `last_ts` is missing or at or after the minute start of the newest `cleared=` in the section. Type `cleared=<ISO-8601 time with UTC offset>` to close a blocker; deleting the line raises it again. A `cleared=` more than 60 s after `now` is ignored as invalid and said on stderr. The order is by `ts`, an approximation: a writer that logged a failure with a `ts` from before the clear can be read as old.
- **A dead Codex becomes an open blocker (ticket 05c).** `boss_review.py` takes `--track T` (and `review(..., track=)`): once its attempts are logged it calls `skills/boss/codex_blocker.py`, which, inside one tracker lock, adds a `Codex down` line with a ladder marker after 3 failed Codex attempts in a row (`boss-alert 0`; the ladder escalates it from rung 5 without a boss turn) and sets `cleared=` on it after 2 answered ones (`boss-alert clear`, once). A track name that is not plain is exit 2; a tracker that is not a regular file of yours, or a sync that fails, is said on stderr and the review's exit code stands. Without `--track` nothing is written to a tracker.
- **Codex health is derived from the attempts log (ticket 05b).** `skills/boss/codex_health.py` reads `pm/reviews/attempts.jsonl` in one scan and says `down` after `policy.CODEX_DOWN_AFTER` (3) failed Codex attempts in a row, `up` again after `policy.CODEX_UP_AFTER` (2) answered ones. It stores no counter and writes nothing; the blocker that uses it is ticket 05c.
- **A Done when line names its local tickets as `<feature>/<NN>`, or a range `<feature>/<NN> to <MM>`.** SKILL.md,
  `references/objective.md` and the hand-to-boss brief template say so. FleetView (agentview PR 33) shows each Done when
  line as a row on the track's card, worked on, waiting, planned or done, and finds the line's tickets by that name
  only; a goal that says "ticket 26" or "every ticket in the folder" shows every open line as planned.

## 0.23.0 — 2026-11-11

- **`/boss wrap-up` saves the state, then closes every pane the boss owns (ticket 01).** Phase E checks git itself
  for each worktree, writes one line under `## Open blockers` naming every open item (unanswered owner question,
  open PRs, unwatched CI runs, the brief to resume from), sets the objective to `paused` or `met`, and only then closes
  the panes, the concierge included even with a question open. A worker waiting on CI is closed anyway when git shows
  nothing at risk; one with uncommitted code or a commit on no remote is named and left open. The boss's own pane stays
  for the owner to close.
- **A concierge keeps its role through a reboot (ticket 43).** `claim <pane> --concierge` puts
  `@worker_role` back on a pane, and so the `[concierge]` label and the guard that protects a held question, but only
  when a process in the pane's tree started with `--append-system-prompt-file .../references/concierge-brief.md`, the
  argument `launch_claude` gives a concierge and no worker. Any other pane is refused and left unmarked, so the flag alone never gives a
  worker `AskUserQuestion`. `--concierge` on `retire`, `restart`, `move` is still refused.
- **`test_bin` removes the directories its `Tools` tests make (ticket 44).** A run left 40 `boss-bin-*` directories in `$TMPDIR`; it now leaves none.

## 0.22.0 — 2026-11-05

- **The efficiency scan takes a worker's own session ref only from a `ListAgents` result (ticket 38).** A worker that
  read a file holding a "This session is NAME [ref]" line no longer records that ref as its own, so a send to
  its real ref keeps its attribution.
- **A question through the concierge names its boss, and holds one question (ticket 39).** The boss opens
  each `ASK` with its own name and track, which the concierge cannot know; a question without them is still
  asked, with `From <name>, the boss that sent this question.` in front and the rest unchanged. One `ASK`, one question: if
  several arrive, the concierge asks them one at a time and answers each, numbered `q7.1`, `q7.2`.

- **`boss-unask` survives a torn record, and its example cannot end early (ticket 37).** `read` decodes per
  line, so an interrupted multi-byte append skips that line instead of failing `list` and the weekly
  routine; the `record` example in SKILL.md ends on `END_OF_OWNER_REPORT_8c41f7`, not `EOF`, so a line
  of the owner's words reading `EOF` no longer runs the rest as shell.
- **The owner can say a kind of question should not reach them (ticket 06).** In plain words, any
  language, after an answer or later, also through the concierge. `bin/boss-unask record <track> <kind>`
  (stdin: the question, a `--- owner ---` line, their words) writes one line to the private
  `pm/unwanted-questions.jsonl` (mode 600, never the repo); `list <track>` reads it back at session
  start, and the boss stops bringing that kind in that track. The weekly efficiency routine counts
  reports by kind and proposes a rule when a kind recurs; it prints kinds and counts, never the words,
  and filters nothing. Replaces the Jev filter the ticket first planned: the owner's 20 labels held
  two clear cases, too few to measure a threshold.

- **`restart --require-idle` re-checks the owner before `/exit`, refuses a dialog it cannot compare, and ends its wait on time (ticket 32, part 1).**
  Codex found on the merged PR 50 that pane ownership was read once, before the `--wait-idle` loop, so a
  boss that claimed or `--force`d the pane during the wait was sent `/exit` by the stale command; the owner
  is now read again just before `/exit`. With no transcript both pins read `-`, "no change" held between two
  blanks and a turn in the gap went unseen: that case now closes the exit dialog with one Escape and leaves
  the worker running (refuse on doubt). The last sleep of a wait is the time left, not the whole interval.
  The boss and team skills now define a turn as one model message, matching `ctx_over_measure.py`, and the
  self-contained dispatch says `code-review` runs once per PR.

- **Efficiency routine: the five open lines of the Codex pass on PR 49 (ticket 32, part 3).**
  `bin/boss-link` now also names a unit template with no installed unit (a timer added since
  `install.sh` last ran), but only when another boss unit is installed. The three service
  templates carry `Environment=CLAUDE_CONFIG_DIR=@CFG@` (the ladder had the same gap as the
  efficiency measure and the watchdog), and the comparison reads that line back, so a session
  under another config dir stays quiet. An alert Slack did not take is kept and resent with the
  next run instead of being lost with the baseline; a lock wait of two hours or a scan killed
  at its cap now posts an alert, and exits 3 with `ALERT NOT SENT` in the log when Slack is out
  too. Stale socket ties are not changed: a collision needs the same pid and costs the new boss's
  first two dispatches.

- **The guard no longer waves through three commands, and the version check no longer counts an orphan (ticket 33).**
  `sed -i 's/a/b/;e cmd;s/x/y/'` passed as a plain substitution, `wc --files0-from=-` passed as a plain filter, and
  `cd <owned>/missing && ...; <anything>` kept the owned directory past the `;`. All three were already so before
  PR 56. `boss-guard.py` now keeps the delimiter and newlines out of the substitution, allows only short flags per
  filter, and checks every `cd` of an `&&` chain when the chain ends. `version_gap.py` read no entrypoint from the
  real `.in_use` markers (pid and procStart only), so its orphan check never ran; it now takes the entrypoint from
  `sessions/<pid>.json` when that record's start time is the marker's, and without a record it judges on pid and
  start time alone. Comment fixes: the `.service.in` headers, `install.sh` and `bin/boss-link`.

- **A worker's report to the boss's name that fails is retried, not left in the pane (ticket 29).** Cause
  found by reproduction: the `from-name` on a boss's message (a session title) is not the name in the
  session registry, so a send to the `from-name` fails with "No agent named ... is reachable" while the
  registry name and the `from` socket address are delivered. The registry belongs to Claude Code, not
  this repo; why the two names differ (a `/remote-control` rename is one candidate) is not shown. The
  reporting contract now tells the worker to retry on the `from` address and to wait without a `pgrep`
  loop; Phase A says what `shell` means.

- **Reviews graded by risk and size (ticket 02, owner's decision of 2026-11-05).** P6 no longer
  says "every PR, up to three rounds". Under 100 added lines and not sensitive: one Codex round,
  another only for a defect of class a or b. 100 to 500 and not sensitive, or sensitive: up to
  three. Over 500: split before review. Findings that are only tests, docs, style or far-fetched
  cases become tickets and the PR closes. The standards review runs once per PR. The boss decides
  "sensitive" and records it on the PR; the worker may raise it, never lower it. The dispatch
  carries a short text of the rules.

- **Codex findings on PRs 43, 44, 45, 47 and 53 (ticket 25).** Guard classifier: a `sed` program
  other than a plain `s/…/…/` substitution, a heredoc marker in a comment or in quotes, `cat` reading a
  file beside a tracker write, a pipe filter with a file operand or `<`, and a `cd` that fails after
  `;` now count as work; `cat <<EOF >> pm/x` is read as a heredoc. Where the text cannot be read with
  certainty the call counts as work: the guard warns and logs, it is no boundary. `spawn --concierge`
  finds a concierge waiting on a permission prompt and starts no second one. The update-gap check
  counts a session live by `registry.is_live`'s rules and treats a cache dated far ahead as stale.
  The P17 proof asks for the resolved path of what runs, not only an import. `bin/boss-link` compares the
  installed systemd units with the current templates (taking `@ROOT@` and `@CFG@` from the installed unit's
  own lines) and prints one line naming a unit that differs and the command `install.sh`; it writes
  nothing and never fails a session start. `install.sh` is the one upgrade path (so `MemoryMax=1G` reaches
  installs that predate it): it copies a differing unit to `<unit>.bak-<YYYY-MM-DD-HHMMSS>` first and
  prints the path, and a template that does not render writes no unit. Old copies are not pruned. The
  first run after this release replaces each service unit once, because its header changed. A deliberate
  edit belongs in a drop-in (`<unit>.d/override.conf`), which is left alone.

- **A rule for a worker past 250k (ticket 03).** `CTX-OVER` no longer reads "overdue, ask for the
  boundary now". The owner's two tests apply: never restart a worker waiting on CI or merging with its
  PR open; otherwise ask how many turns are left and restart at the next boundary if more than about
  35, review fixes included (the estimate wins over the list). Nothing enforces the flag, it only
  shows in `list`, so the boss has to ask. New `routines/ctx_over_measure.py` reads that, per worker, into a private file
  under `<config>/pm/`.

- **The P17 dispatch text no longer asks for the database URL.** A URL can carry `user:pass@`, and the
  worker's report is copied into the boss's messages and transcripts. The worker now reports the
  database's host, port and name, never the URL as a whole and never a password or token. Found by
  Codex on PR 44.

- **`restart --require-idle` follow-ups (ticket 22).** `--wait-idle 08` is decimal, not octal (it used
  to skip the wait and refuse); `BOSS_RETRY_EVERY` must be a number (an `ERROR:` line, nothing typed)
  and is floored at 1 s; `--wait-idle` with `--expect-last` now refuses with "ran a turn during the
  wait" and SKILL.md says to leave the pin off. `shell` (background work running) stays
  refused by default, turn over or not, and `--wait-idle` keeps waiting on it: a finished turn is not a
  finished task (a worker waiting on CI with a Monitor armed reads so). The refusal tells a turn in
  flight from "turn over, background work still running" and gives the kinds and counts in the pane
  footer ("2 shells", "1 monitor"), read without typing; the jobs themselves are listed only by the
  exit dialog. New `--stop-shells` (with `--require-idle`; `--force` does not imply it) lets a `shell`
  with the turn over go through: it says so, prints each job and confirms the dialog. Look at the pane
  or ask the worker before using it. `self_register` stamps the calling pane only when the
  session in it is a boss (`boss-panes.py stamp-self`), so a worker that runs the script is no longer
  marked as a boss pane; stamps the old script left on worker panes stay until the pane is reused
  (no cleanup). `boss-panes.py --state` has a fifth field, `1`/`0` for the turn being over.

- **The watchdog reads a concierge's permission dialog on a narrow pane.** Measured on real
  renders at 74, 31 and 25 columns (`skills/boss/fixtures/watch/`): an Edit dialog at 25
  columns went unseen (header and `Tab to amend` both wrapped), and a concierge question
  worded like a dialog ("Do you want to proceed ...?" with a "Yes, and always ..." option)
  alerted at every width, because the 15-line window reaches it from 8 lines up. Now wraps are
  joined and blank rows dropped before matching; the header and option wording is read in the
  last 7 lines, the footer `Tab to amend` and the trust prompt in the last 15, and the real
  option `Yes, and switch to ...` is matched (the Edit dialog's real option 2 reads "Yes, and
  switch to accept edits", not the recalled "allow all edits"). Miss side, joined: `Tab to amend`
  is 1-2 lines from the bottom of every captured dialog, the header up to 13 lines at 25
  columns, so at 25 columns only the footer window catches the Edit dialog. Known residuals: a
  boss-written option "Yes, and always|switch to ..." in the last 7 lines of a concierge's
  question, and a captured width of 25 as the narrowest.

## 0.21.3 — 2026-11-04

- **`restart --require-idle` no longer refuses an idle worker.** With the "Background
  work is running" dialog up the session's status reads `waiting`, and the check
  after `/exit` demanded `idle`, so a worker with a leftover background task was
  refused as "a turn started" and `/exit` stayed typed in its pane. The check now
  accepts `idle`, `waiting` and `shell` there; the same session on the same input
  (the past-exit pin) is what says no turn started. `shell` stays "not idle" before
  `/exit`: it is also read mid-turn (measured), so it is retried, never typed at.
- **A refused restart is retried on a timer.** `--wait-idle <seconds>` reads the status
  every `BOSS_RETRY_EVERY` seconds (default 20) while the worker is busy, waiting or running a shell,
  types nothing meanwhile, and restarts when a read says idle. Still busy at the end
  is a refusal. The boss no longer depends on an idle notice that may never come.

## 0.21.2 — 2026-11-04

- **A weekly routine measures where the time and tokens go** (`boss-efficiency`): per
  track, wall time by state, tokens by phase, questions per day, CI waits and the
  share of the token budget, with workers found through the boss's socket. It speaks on
  Slack only when a track's own spending changes against the week before, or when the
  measuring failed; the fleet share and the coverage are in the report and never
  trigger. Reports and state stay under the config dir. See `routines/boss-efficiency.md`.

## 0.21.1 — 2026-11-04

- **A boss says when the plugin on this machine is behind.** On 2026-11-04 the
  installed plugin was 0.19.2 while 0.19.3 and 0.20.0 had been released two days
  earlier, and nothing said so. Cause: a marketplace install of a third-party
  repo is not refreshed by itself, so the version moves only when someone runs
  `marketplace update` and `plugin update`; and a live session keeps the version it
  started on, with that version's `bin/` ahead on PATH. `boss-version-gap` (the boss runs it at
  session start, SKILL.md step 1) compares installed, released (`plugin.json` on main) and running
  (live pids in the plugin cache's `.in_use` markers) and prints a line per gap, nothing
  when they agree.

## 0.21.0 — 2026-11-04

- **A question to the owner no longer stops the boss.** A new session, the
  concierge (`boss-lifecycle.sh spawn <dir> --concierge`), holds the
  `AskUserQuestion`, and the boss goes on dispatching. While one lives, the guard
  refuses the boss's own question; with none, a dead one, or no answer from tmux,
  the question goes through as before, and the same on a concierge stuck on a
  prompt. It reads its instructions from a file at every start, so a restart loses
  nothing; `restart` and `retire` refuse while it holds a question; the pulse does not
  press a boss to ask again while it has work in hand. Measured on 36 boss sessions: in 420 of 421
  questions over two minutes the boss did nothing until the answer, with 762 worker
  messages queued. See `references/concierge.md`.
- **Consent stays first-hand.** A peer message is never the owner's consent, so a
  question starting `CONSENT:` still opens in the boss's own turn.
- **It does not filter questions.** A filter was built into its brief and measured
  first: on 87 labelled past questions it sent back 14 of 50 that were the owner's and
  let through 23 of 37 that were not. It was taken out. Whether a question is the
  owner's stays the boss's judgement, and the concierge asks whatever it gets.

## 0.20.0 — 2026-11-02

- **A worker proves its run hits its own copy.** A worktree separates files, not
  what runs. Every dispatch that runs tests, a script or the app now asks for the proof: the
  path of the import, and where used the database URL and the pid on the port (P17).
- **The brief names the shared runtime.** `/hand-to-boss` writes one line per repo:
  what is shared and how a worker gets its own copy. With no own copy, workers run
  on it one at a time, on a turn the boss gives. This is a written rule; the pulse
  does not count it. The evidence, and why no slot was built, is in
  `references/incidents.md`.

## 0.19.3 — 2026-11-02

- **The guard stops flagging a boss for keeping its own tracker.** An Edit under
  `pm/` was never flagged; the same line appended from the shell was, and so was
  `export PATH=…; boss-lifecycle.sh`. A Bash call now passes when every statement
  in it is coordination: the boss's own tools, a `$(date)` stamp, or a write to
  `pm/` by `echo`, `printf`, `cat` or `sed -i`. A script is never coordination,
  even one run from `pm/`, because its reach cannot be read from its text. The
  older shortcut stands: a call whose head, after a `cd` or `VAR=` prefix, matches
  an allowed tool's name is still not read further. Replayed on the 4,968 flagged calls of 22 boss
  sessions over 14 days that could be matched to their full command, 964 no
  longer count and 4,004 still do. Those include reads of `pm/` and tracker edits
  by script, so that number is not a count of implementation work.

## 0.19.2 — 2026-11-01

- **`boss-link` never moves the stable link to an older version.** Every session
  runs it as a SessionStart hook from its own plugin version, so on 2026-11-01 a
  boss started on 0.19.0 compacted and pointed `routines/claude-boss` back from
  0.19.1: the timers ran the old rules. It now compares the `plugin.json`
  versions (`sort -V`) and prints `kept` instead. A missing or dangling link, or
  a root without a version, is still set; so is a root passed to it by
  `install.sh`, which is how a deliberate rollback moves it back.

## 0.19.1 — 2026-11-01

- **A command for the owner's hand also goes on the boss's session card.** On
  2026-11-01 a boss put three `gh run cancel` lines only in an `AskUserQuestion`,
  and the owner found nothing on the card. The rule (`references/escalation.md`,
  pointed to from P12): the question, a Paste on the card, and `$ ` in the
  team-line ask.

## 0.19.0 — 2026-10-30

- **Workers cannot ask the owner.** `boss-lifecycle.sh` starts every worker
  (spawn, restart, move) with `--disallowedTools AskUserQuestion`, so a choice
  a worker cannot make goes to the boss by SendMessage. Only the boss asks.
  The reporting contract a dispatch ends with says so. A boss started with
  `boss-start` keeps the tool.

## 0.18.1 — 2026-10-30

- **READY none no longer reads as an empty backlog.** With a ticket graph whose
  open tickets all waited on a person, the pulse said `READY NOW: none`, hid
  NEXT and offered no action, only the escape "the idle worker is deliberately
  parked". On 2026-10-30 a boss took that escape 174 times in 155 pulses while
  four side tickets in its own NEXT sat unstaffed, until the owner asked why
  one worker was busy. The pulse now shows NEXT and hands it out when nothing
  in the graph is READY, and "parked" has to name, per idle worker, the ticket
  or event it waits on.

## 0.18.0 — 2026-10-28

- **The systemd units survive a plugin upgrade.** `install.sh` wrote the
  plugin's cache directory into `ExecStart`, and a marketplace upgrade lands in
  a new one (`plugins/cache/<marketplace>/claude-boss/<version>/`), so the
  ladder and the watchdog failed on every tick from the next upgrade on.
  Measured on the author's machine: five days of `No such file or directory`,
  one tick a minute, including the morning a worker pane froze unseen. The
  units now run through `$CLAUDE_CONFIG_DIR/routines/claude-boss`, a symlink
  to the plugin root; `bin/boss-link` sets it from `install.sh` and, as a
  SessionStart hook, moves it to the new root on the first session after an
  upgrade. A real file or directory at the link path is never replaced.
  `uninstall.sh` removes the link. Five tests in `test_bin.py`.
- `install.sh` and `uninstall.sh` read an empty `CLAUDE_CONFIG_DIR` as unset,
  like the hooks since 0.17.0.

## 0.17.0 — 2026-10-27

- **An empty `CLAUDE_CONFIG_DIR` no longer breaks the hooks** (architecture
  review, candidate 1). `CLAUDE_CONFIG_DIR=""` was read as a path, not as unset,
  so the guard never fired and reap, compact and the ladder resolved `pm/` to
  `./pm` in whatever directory they ran from. An empty value now means
  `~/.claude`, in every hook.
- **The track store owns `pm/`.** `skills/boss/boss_store.py` is the one module
  that knows where things live and how they are read: the config and `pm/`
  paths, the objective and tracker reads (the pulse reads the tracker once per
  run), per-session state with a locked atomic update (one stable lock file,
  `pm/.pulse/.state.lock`, never a reap candidate), the reap candidates, the
  frontier cache path and key, and `open_tracks`. `boss-guard`, `boss-pulse`,
  `boss-compact`, `boss-reap`, `routines/boss_ladder_core.py` and `boss-panes`
  now ask it at call time; their own path constants are gone.
  `BOSS_LADDER_PM` and `BOSS_LADDER_STATE` still win in the ladder.
- **A bash agreement test.** `test_bash_agreement.py` lifts the path and cache
  key lines out of `boss-goal` and `boss-tracker`, runs them in bash and
  compares the result with the store, so the shell scripts cannot drift from it.
- `registry.py` stays a vendored copy, held equal to its original by a test;
  it and `hermetic.py` are the two documented exceptions to the store.

## 0.16.0 — 2026-10-26

- **The pulse decides as data, then words it** (architecture review,
  candidate 4). `boss-pulse.py`'s `main()` gathered the facts, decided what to
  tell the boss, built the numbered text and marked the fired rungs, all in
  one 140-line function, and its tests could only look for substrings in the
  text. `skills/boss/pulse.py` now holds `decide(facts)`, which returns the
  ordered actions, the due rungs it names and the fired marks (or nothing), and
  `render(facts, decision)`, which words them. The fired marks are part of the
  decision; the text no longer sets them as it is built. `boss-pulse.py` keeps
  the gathering, the gate and the state file. The text is byte-identical: the
  full output of 1152 situations matched `main` before the change.

## 0.15.0 — 2026-10-25

- **One owner for the objective file** (architecture review, candidate 3).
  `pm/<track>.goal.md` had one format and three readers: `tracker.goal_status`
  took the first `_Status:` line, `boss-goal check`/`list` took line 2 with
  `sed`, and the pulse parsed the sections with its own regex. `boss-goal
  status` overwrote line 2 whatever it held, so a note above the status line
  was lost and the status left untouched. `skills/boss/objective.py` now reads
  and writes the format, and `boss-goal` goes through its command line. All 44
  objectives on the author's machine had the status on line 2, so nothing read
  differently before; the gap was in hand-edited files. The only format the
  script still writes itself is the `init` template.
- `boss-goal status` rewrites the first status line (or inserts one under the
  heading, and refuses a note with a newline in it, which would have written a
  status that reads as nothing). `set` keeps the heading and that status line.
  `next` replaces only its own section: it used to cut every section after
  `## Next` too. Every write goes through a temp file and keeps the file's mode.
- The criteria are the boxes under `## Done when`, for `check` and `verify`
  as for the pulse. `check` and `verify` took every `- [ ]` line in the file.
  One live objective (`tiroir-groups`, paused) keeps its boxes under a bold
  `**Done when:**` instead of a heading: the pulse never saw them, and now
  `check` says so.
- `boss-goal` finds its neighbours (`objective.py`, `reviewer_chain.py`, the
  prompt templates, `frontier.py`) through its real path. Run through the
  `install.sh BIN=1` symlink in `~/.local/bin`, `review` and `premortem` looked
  for them under `~/.local` (found by the Codex review).
- `boss-goal check` counts the items of `## Next` only (a numbered or bulleted
  line at the margin; a wrapped line belongs to its item). It counted numbered
  lines up to the end of the file, so a numbered list in a later section was
  queued too and a bulleted Next was empty. Same counts as before on all 44
  live objectives.
- `tracker.goal_status`/`goal_open` moved to `objective.status`/`is_open`; the
  ladder and the pulse import them from there.
- Not in this release: the GitHub frontier cache (`boss-goal check` and the
  pulse share its file name through a comment). No objective uses a `gh:`
  ticket source today.
- Tests: `test_objective.py` (the rules and the command line); `test_bin.py`
  gained the line-3 status cases for `status`, `list`, `check` and `set`.

## 0.14.0 — 2026-10-25

- **One fleet view** (architecture review, candidate 2). Which pane runs which
  session was worked out twice: `boss-panes.py` walked `/proc` ancestry,
  `boss-pulse.py` sliced the registry's `tmux` field, and the tmux format string
  and the `@boss_pane` stamp were spelled in three files. `skills/boss/fleet.py`
  now owns both rules, behind a tmux adapter and an in-memory one for tests.
  The rule is the registry's `tmux` field (on the live fleet it matched the
  `/proc` walk on 15 of 15 panes, without the walk).
- **`shared-pane`**: when two live sessions name one pane (a claude started
  inside another inherits its pane), the oldest wins, the row is flagged, and
  `list` prints a line under it naming the others, and which of them a
  keystroke reaches in each case.
- `boss-lifecycle.sh` asks `boss-panes.py get <pane> <field>...` for fields by
  name instead of cutting TSV columns by position, and `list` and the stamp go
  through `boss-panes.py list` / `stamp`. Output of `list` is unchanged (27 of
  27 rows identical on the live fleet).
- The cross-boss guard fails closed: when the owner of a pane cannot be read
  (tmux not answering, boss-panes failing), `retire`/`restart`/`move`/`claim`
  refuse instead of treating the pane as unowned. A stamp tmux refuses fails
  the claim instead of passing silently.
- When tmux does not answer, `list` says so and exits 1 instead of printing an
  empty fleet (found by the Codex review).
- Tests: `test_fleet.py` (rules and the tmux adapter); `test_boss_lifecycle.py`
  gained the bash side (`get`, `list`, `claim`).

## 0.13.0 — 2026-10-25

- **Jev is gone** (the owner, 2026-10-25). The `UserPromptSubmit` hook
  `boss-jev.py` was meant to keep the boss asleep for worker events that need
  nothing. It ran in `advisory` mode with egress off, so on every boss prompt it
  spawned a process, logged `pass: egress off` and decided nothing. Removed: the
  hook, `tools/boss-event-jev.py`, the redact list example, `references/boss-jev.md`
  and the handoff footer (`boss-jev.py footer --task N`), whose only reader was
  Jev's restart gate. A dispatch still names `Task #<N>` and still asks for a
  handoff file.
- Kept: `boss-lifecycle.sh retire|restart --require-idle` and `boss-panes.py
  --state`. Their tests moved from `test_boss_jev.py` to `test_boss_lifecycle.py`.
- **Your old Jev files stay where they are.** Nothing deletes them. To clean up:
  `rm -f ~/.claude/pm/.pulse/jev.* ~/.claude/pm/.pulse/jev-*.json ~/.claude/pm/.pulse/jev-*.lock ~/.claude/pm/*.jev-archive.md`
  (and `boss-redact.json` / `typesafe.env` if nothing else uses them).
  `unwire-legacy-hooks.py` still removes a hand-written `boss-jev.py` hook.

## 0.12.0 — 2026-10-25

- **One reviewer chain** (architecture review, the owner, 2026-10-25). `boss-goal
  review` and `premortem` carried a second copy of the chain in bash: it counted
  prose mentions of `VERDICT:` as an answer, ignored Codex's exit status and kept no
  attempt record. Both now call `reviewer_chain.py` like `boss-run`, and when nobody
  answers they print each reviewer's reason (`codex: timeout, opus: absent`). The
  chain grew what they needed: a second acceptance rule (`--lines RISK --min-lines 8
  --max-lines 25`: enough labelled lines, returned stripped), `--cwd` (Codex `-C`,
  the fallback run in that directory), fallback presets (`--fallback opus|fable`,
  the only place the model ids are written; `boss-run` lost its copy), and a
  fallback timeout that defaults to twice Codex's, as every caller set it.
- **Premortem falls back to Fable** (`claude-fable-5-1`), the strongest model, for
  the widest risk sweep; `review` and `boss-run` stay on Opus. Codex is still asked
  first everywhere.
- Tests: `review` and `premortem` had none; they now run hermetically in
  `test_bin.py` through the sandbox's `codex`/`claude` stubs.

## 0.11.6 — 2026-10-22

- **P16: on a small shared runner pool, push only gate-ready heads** (owner,
  2026-10-22). Three self-hosted runners and a three-job matrix meant one suite at a
  time while four waited, one branch having started six runs in 14 minutes. Every
  dispatch that pushes now carries three rules: push once, when the head is the one
  to gate; cancel only your own superseded queued runs before a re-run; never re-run
  a queued job. The boss checks `gh run list --status queued` before adding parallel
  PR work.

## 0.11.5 — 2026-10-22

- **The reviewer fallback is Opus, not Haiku** (Thierry, 2026-10-22). When Codex is
  absent, silent or at its usage limit, `boss-run`, `reviewer_chain.py` and
  `boss-goal review` / `premortem` ask `claude-opus-5-5`. The log's `reviewer` field
  reads `opus` instead of `haiku`. Opus answers slower, so in `boss-run` and
  `boss-goal` the fallback gets twice Codex's time (`reviewer_chain.py`'s own
  `--fallback-timeout` default is still 120 s): `boss-run` uses `BOSS_RUN_REVIEW_FALLBACK_TIMEOUT` (default 2 x
  `BOSS_RUN_REVIEW_TIMEOUT`), `boss-goal` 240 s (600 s when it reads code). Also fixed: `boss-goal premortem
  <track> <repo-dir>` passed `--allowedTools` after `-p`, which swallowed the prompt, so
  the fallback never answered for that form.

## 0.11.4 — 2026-10-21

- **A worker that left background work running can be retired again.** Its `/exit`
  opens "Background work is running"; `retire --require-idle` read that as a turn
  started in the gap, closed it with Escape and gave up, and the plain retire looped
  on it, so a restart waited for someone to press Enter in the pane (Sinead
  2026-09-22, a sleep watcher; Tobias 2026-10-21, an orphaned curl), which the
  classifier forbids the boss. Now, when the worker is still idle on the same input
  as before `/exit` and the dialog shows `❯ 1. Exit and stop tasks`, the retire
  confirms it and prints what it stopped. "Same input" leaves out the three user
  records `/exit` writes itself (`transcript.pin(past_exit=True)`, a 4th field of
  `boss-panes.py --state`). A confirmed exit still shutting down is left alone. A changed state or any other dialog
  keeps the old refusal. Claude Code has no setting or flag to skip this dialog.
- **The dispatch asks the worker to stop its background tasks before the handoff.**

## 0.11.3 — 2026-10-21

- **`ci_state` returns `head_sha`**, the commit the run is for (null when unknown),
  so agentview shows "waiting on CI" only when the run is for the session's own
  HEAD, not for a commit someone else pushed to the same branch (Tarek).

## 0.11.2 — 2026-10-21

- **`ci_state` hardened** (Codex review 3 of PR 21): a cache file of another shape
  reads as `unknown` instead of raising on the caller's poll path; a re-run's wait
  counts from its own attempt (`run_started_at`), not the first attempt's
  `created_at`; a `waiting` run reports no wait, since no timestamp says when it
  started waiting.

## 0.11.1 — 2026-10-21

- **`ci_state.py`**: `ci_state(repo, branch)` says whether a branch's latest Actions
  run is queued, running or done, how long it has waited or run, and an ETA (median
  of the workflow's last successful runs, minus elapsed; a queued run's ETA leaves the
  queue out). The caller never waits on the network: it reads a cache and starts a
  detached refresh; every failure reads as `unknown`. Written for agentview, which
  vendors it (Tarek, 2026-10-21), and for the boss pulse, which does not use it yet.
  On sweatshop-ai/render-doc a run takes 45-95 min and waited up to 2 h for a runner.

## 0.11.0 — 2026-10-21

The boss hands out the whole frontier, not the top item.

- **`## Tickets` in the objective** names a ticket graph: a folder of ticket
  files, or `gh:owner/repo#N`. With it, the pulse reads the frontier and lists
  every ready ticket, asks for one to each idle worker in the same turn, and
  asks for a spawn when ready tickets outnumber idle workers and the team is
  under `BOSS_SPAN`. A broken graph (a cycle, a missing Blocked by) is named and
  nothing is dispatched from it. `boss-goal check` reads the graph too.
  Before this the graph lived only in the hand-to-boss brief, and the pulse said
  "dispatch the top NEXT item": one worker per turn.
- **GitHub ticket graphs.** `frontier.py gh:owner/repo#N` reads the sub-issues
  of issue N and GitHub's native issue dependencies; a closed issue is done, a
  `worker:<name>` label is the claim (every worker writes as one account, so the
  assignee cannot say who), an open blocker outside the sub-issues is external.
  The claim re-reads the live graph and refuses a ticket that is blocked,
  claimed, done or not a sub-issue, and creates the label before adding it.
  Paginated sub-issues and blockers are joined across pages, and an issue is
  known by repo and number. The pulse's Stop hook has 5 s, so it keeps the last
  `frontier.py --json`, keyed by track and source, and reads GitHub again when
  it is older than 30 s, for 3 s at most (a bigger graph finishes in the
  background); `boss-goal check` saves the same cache. A failed read keeps the
  last good frontier.
- **Without a graph, Next works the same way**: one item per idle worker.
- **Span of control 5 → 12** (`policy.BOSS_SPAN`). The five had no measurement
  behind it. The limit the owner hits is the weekly usage cap (four times since
  10-10), not the five-hour one; the owner prefers finishing sooner.
- **Bursts: background subagents by default, 3 to start, at most 5**
  (`policy.BURST_START`, `BURST_MAX`). Agent-teams teammates only when the parts
  must talk. The old "at most three" misquoted Anthropic's guide, which says
  "Start with 3-5 teammates" and that three "often" beat five.
- **Codex: at most three rounds on one PR**, then the open findings become a
  ticket and the PR merges, unless one is about security or lost data. PR 11
  ran twelve.
- **Glossary:** *Ticket graph* and *Frontier*; *Burst* now covers subagents.

## 0.10.0 — 2026-10-05

A boss no longer leads agent-teams teammates by accident; a worker may lead
them on purpose.

- **`boss-start` turns agent teams off for the boss** with
  `--settings '{"env":{"CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS":"0"}}'`. With them
  on, any `Agent` call carrying a `name` starts a teammate inside the boss's
  process, without asking: no pane, no stamp, invisible to `list --mine`, the
  pulse and the workers watch, and gone when the boss exits. A shell export
  cannot do this (settings.json env wins); a `--settings` payload can.
  Checked: a control session wrote `~/.claude/teams/session-*` at startup, the
  overridden one did not. A second `--settings` replaces the first rather
  than merging (checked: two payloads, only the last one's env survived), so
  `boss-start` now refuses an owner's `--settings` with exit 2 and says why.
- **The guard watches `Agent`.** A named call (not a fork, not `isolation`) is
  said every time, outside the power-of-two throttle, because nothing else the
  boss runs will ever mention it. An unnamed call is counted like any other.
  Still warn-only. Seven tests in `test_boss_guard.py`.
- **Bursts.** Phase B's dispatch lets a worker run a ticket as a burst of at
  most three agent-teams teammates, when its parts need no talk and share no
  files. The worker decides; the burst spends its 150k. Criteria in
  `references/models.md`.
- **Glossary:** *Agent-teams teammate* and *Burst*; bare "teammate" and "team"
  are to be avoided — the first means four things here, the second is `/team`.

## 0.9.1 — 2026-10-03

The `boss` and `team` skill descriptions are shorter.

- **`boss` 241 → 147 characters, `team` 278 → 127.** Claude Code lists every
  skill's description in every session, so each character is paid on every turn.
  Each description now leads with its triggers, one per case. `boss`: "be the
  boss" / "you're /boss", "dispatch this", worker status or task-board report,
  wrap-up. `team`: "tell X…", "ask @y…", "tell everyone…" and a peer's
  cross-session message. "manage the team" is dropped as another way of saying
  "be the boss".
- Read against past model-started runs: 8 of 11 `boss` starts were a role
  assignment ("you're /boss now", "become /boss", "taking over as boss"), so
  that phrase is now named; `team` starts were "tell X", "pass it to X" and
  "ask the active workers", all still named.

## 0.9.0 — 2026-10-02

One module knows the formats of a track's files, and the ladder no longer
counts a closed track as open.

- **`skills/boss/tracker.py`** holds the ladder marker (`scan_marker`,
  `validate`, `render_marker`, `rewrite`), the `## Open blockers` section
  (`blockers_range`, `open_blockers`, `insert_in_section`), the shared lock
  path and the objective's status (`goal_status`, `goal_open`). boss-jev, the
  pulse and the ladder read it; each had its own copy, and the tests a third
  regex for the marker.
- **Fix: the ladder read `_Status: OPEN_` anywhere in the objective.** On
  2026-10-02 six of nineteen objectives carried their header twice, and three
  (ai-consultancy, example-fund, tray-indicator-state) said MET or PAUSED on
  line 2 and OPEN on line 4. The pulse read them as closed, the ladder as open,
  so a marker there would have kept escalating. Both now read the first status
  line. No rung went out from it: none of the three had a marker.
- **Fix: `boss-goal set` drops a header piped in on stdin.** That is how the
  duplicates came about: a body edited from `show` kept its header under the
  file's own, and `status` only ever rewrote line 2.
- **boss-jev's ladder acknowledgement parses the marker** instead of searching
  for `ask="(boss names it)"`. A marker the ladder cannot read now counts as not
  acted on, so the report keeps coming until the line is repaired.
- The Open blockers readers in the pulse and the ladder agreed on every real
  tracker; that part removes duplication and changes no output.
- The marker tests moved from the ladder's `--selftest` to `test_tracker.py`,
  which also runs `boss-tracker` and `boss-goal` and reads their output back.

## 0.8.0 — 2026-10-01

One module reads a transcript.

- **`skills/boss/transcript.py`** holds the tail read (last 4 MB), the token
  price weights and the pin. `tail`, `usage` and `pin` are its interface.
  boss-panes and boss-jev each had their own copy of all three.
- **boss-panes reads the last 4 MB**, not the whole file. On the six largest
  transcripts on the machine (20-33 MB) the context and cost came out identical
  and the read was 2-5x faster.
- **The `turns` column now counts the turns in that tail**, not the whole
  session. Nothing reads it; `boss-lifecycle.sh list` does not show it.
- `test_transcript.py` tests the module on JSONL fixtures. The test that only
  checked the two pin copies agreed is gone with the second copy.

## 0.7.0 — 2026-10-01

The steering numbers live in one module.

- **`skills/boss/policy.py`** holds the context bands (worker 150k/250k, boss
  400k/500k), the cost lines (60k/90k per turn) and the escalation rungs
  (5, 15, 30, 60, 120, then every 120, stop at 24 h). `flag_for`, `heavy`,
  `rung_for` and `next_rung` are its interface.
- **`boss-panes.py` prints the flags** as an eighth column, by role: a session
  with a boss marker gets the boss band, every other session the worker band.
  `boss-lifecycle.sh list` shows them and no longer codes any threshold. A
  second boss in the list now gets the boss band too (it got the worker one).
- **The pulse and the ladder share one rung schedule.** The pulse had its own
  (5…90…240) and could remind the boss of a rung the ladder never posts.
- **boss-jev's `heavy` gate uses the worker band** (150k), not the boss's 400k.
- **`test_policy.py` checks every prose quote** of these numbers in SKILL.md,
  team/SKILL.md, models.md, escalation.md, boss-ladder.md and boss-start.
  Change a number and it names each line to update.
- **The #76 Replay tests run again**: they looked for the sample next to the
  repo, a path left from the `~/.claude/skills` layout, and skipped silently.
- `escalation.md` and `boss-alert`'s usage now state the real rungs.

## 0.6.0 — 2026-10-01

One task, one session. A model gets worse as its context fills, well before
the window ends (Pocock's "smart zone", ~125–150k), so workers no longer carry
one task's dead ends into the next.

- **Every finished task is a restart.** Every dispatch asks for the handoff and
  the push; the boss restarts the worker before its next dispatch. boss-jev
  drops its 400k / 90k-per-turn gate and proposes the restart for any finished
  task that passes the other gates.
- **A task bigger than 150k gets split.** `list` flags workers `CTX-SPLIT` at
  150k and `CTX-OVER` at 250k (was `CTX-EVAL` 400k, `CTX-RESTART` 500k): the
  worker stops at its next boundary, hands off, and a fresh session continues.
- **The boss keeps its 400k/500k band** and its 450k autocompact; its state is
  the tracker.

## 0.5.0 — 2026-09-29

One rule for the boss files, and the tools write where the hooks read.

- **`boss-marker register [track]`** replaces the `touch` and `echo` SKILL.md
  told the model to run. It is on every session's PATH.
- **`boss_store.py`** is the one reader of the marker: guard, pulse, compact
  and jev each had their own. Pulse and compact turned an unchecked first line
  into a file name under `pm/`; a marker reading `../evil` made the pulse act
  on a goal file outside `pm/`.
- **`boss-tracker`, `boss-goal` and `boss-run` honour `CLAUDE_CONFIG_DIR`**, as
  the hooks always did. They wrote to `$HOME/.claude/pm`, so with another
  config dir the boss's tracker was one no hook read.
- **Track names are checked** before they become file names
  (`boss-tracker init ../x` wrote outside `pm/`).
- **`boss-tracker append` takes the tracker lock** boss-jev and the ladder
  routine rewrite under.
- **`boss-goal check` no longer says the pulse is NOT ARMED** under a plugin
  install; it reads `enabledPlugins`.

## 0.4.0 — 2026-09-29

- **`/hand-to-boss` starts a boss on an approved plan.** It is the last link of
  grill → plan → to-tickets → hand-to-boss: it checks the plan and its ticket
  graph, writes a brief from a fixed template (sources by path, the frontier
  and who holds each external blocker, staffing, guardrails quoted from the
  repo's and the owner's CLAUDE.md, time windows, report language), commits it
  beside the tickets, launches `boss-start` in a new tmux session and reports
  the boss's name from `ListAgents`. User-invoked only: it starts a team that
  spends for hours.
- **The brief travels as a path, not as text.** The first manual run passed
  the whole brief on the command line, where `ps` and shell history keep it.
- **A boss stuck on the trust prompt is caught.** The folder's trust is
  checked in `~/.claude.json` before launch, and the wait for the boss's name
  gives up after 90 seconds and reports what the pane shows.
- **A ticket has an owner.** The boss protocol assigns work but kept no owner
  on a ticket file, so two workers picking from one frontier could take the
  same ticket. The boss now claims it at dispatch with `frontier.py claim`,
  which refuses a ticket already claimed, done or blocked, and commits that
  one file by path.
- `skills/hand-to-boss/frontier.py` reads a to-tickets folder and prints the
  frontier. It exits 2 on a graph a boss cannot finish: a missing field, an
  unknown ticket, a self-block, a cycle, a file that is not UTF-8. 20 tests.
- **The boss no longer asks the owner what could go wrong.** It asked one
  blank-page question, *"What would make you say this went wrong?"*, and an
  owner who says yes to most suggestions gave thin answers. `boss-goal
  premortem <track> [repo-dir]` now has a second model (Codex, Haiku as
  fallback) list every concrete way the track could fail, reading the code in
  `repo-dir` when given. The owner strikes out the numbers that are not a
  problem; every risk left in gets a criterion, a constraint or a pause in
  the objective, and the full mapping goes to the tracker. An answer with
  fewer than 8 risks falls through to the next model; more than 25 is cut.
- `review` and `premortem` share one second-model path in `boss-goal`.

## 0.3.0 — 2026-09-26

- **A worker keeps the name the boss gave it.** `boss-panes.py --set-name`
  wrote the peer file itself, and cc-agent-names' hook took a name that was
  not on its roster for Claude Code's own label and replaced it on the next
  prompt; a roster name was lost on resume. It now calls `agent-name set`
  (cc-agent-names 0.7.0) when that is on PATH, and writes the peer file
  directly only when it is not.

## 0.2.0 — 2026-09-26

The boss reads Claude Code's session registry through one module, shared with
cc-agent-names and agentview, and agrees with them on which sessions are alive.

- **A live session is one rule everywhere.** Its pid exists with the start
  time the peer file records (`procStart`), it is not a zombie, and a terminal
  session still has its terminal. boss-pulse and boss-panes used "`/proc/<pid>`
  exists", which a reused pid or an orphaned worker passes; boss-reap used
  "the peer file exists", so a leftover file kept a dead boss's marker forever.
- **boss-reap sweeps markers whose session has gone**, even when Claude Code
  left the peer file behind.
- **A worker whose cwd moved has its transcript found**, so its context and
  cost no longer show as 0.
- `skills/boss/registry.py` is vendored from cc-agent-names
  (`scripts/registry.py`); `scripts/vendor-registry` refreshes it and
  `test_registry_sync.py` fails when it drifts.

## 0.1.0 — 2026-09-20

First release as a plugin. The boss had lived in `~/.claude/skills/boss/` with
its hooks typed into `settings.json` by hand, versioned only by a nightly
mechanical commit.

- Six hooks declared once in `hooks/hooks.json`, resolved through
  `${CLAUDE_PLUGIN_ROOT}`.
- Every path is an environment variable with a default. Code resolves from the
  script's own location; state stays under `CLAUDE_CONFIG_DIR`.
- `install.sh` / `uninstall.sh` for the state directories and the two systemd
  user timers. Neither touches `pm/`.
- `scripts/unwire-legacy-hooks.py` for the migration, so the six hooks do not
  fire twice.
- 119 tests, at each hook's real seam.

Behaviour changes carried in this release:

- **The guard says it once, then counts.** It repeated a 330-character sentence
  on every flagged call: 2,589 firings over 14 days, about 215,000 tokens.
  Replayed over that log, the new version spends 4,982. It also stopped
  scolding the boss for running `boss-goal`, `boss-start` and `team-line`, and
  for anything behind a `cd X &&` or `VAR=…` prefix — 32% of all firings.
- **A stuck boss is visibly stuck.** An open blocker at `Stop` now pushes the
  boss to ask with `AskUserQuestion`, which raises a notification and rings the
  dashboard, rather than ending the turn in silence. It checks the session
  registry for a pending dialog first, so it never talks over a question.
- **Silent by default.** Speech is opt-in through `pm/.pulse/boss.voice`.
- **Per-session state is reaped** at `SessionEnd`, and swept for the crashes
  that leave no `SessionEnd`.
