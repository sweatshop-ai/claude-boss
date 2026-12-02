# Background workers against pane workers: measurement on track headless-workers, 1–2 December 2026

This page reports ticket 06: ten follow-up tickets run on `spawn --bg` workers, compared with six comparable follow-up tickets run by pane workers on the same track, the same day. It ends with a recommendation on whether to make background workers the default.

## Summary

| Measure | Pane workers (6 tickets) | Background workers (10 tickets) |
|---|---|---|
| Cost per ticket, in cost units | 847,522 | 905,516 (+7%) |
| Elapsed time per ticket, track start to last close | 19.2 min (115 min for 6) | 9.8 min (98 min for 10) |
| Messages to the boss per ticket | 2.8 | 3.3 |
| Worker compactions | 0 in 4 sessions | 2, in 1 of 10 sessions (ticket 16) |
| Context at the start of a session | 46.5k to 46.9k tokens | 56.1k to 59.3k tokens |
| Owner questions tied to the tickets | 0 | 1 (the agentview merge, 23:00) |

**Recommendation: flip the default to background workers for ticket-sized work, with two conditions** (see "Recommendation"). Cost and boss attention are equal within the noise of the sample; elapsed time per ticket halves because the tickets run in parallel.

## Method

- **Source:** the Claude transcripts of the boss (Kian) and of every worker session, read through `routines/boss_efficiency_core.py` (`scan_session`). Cost is the routine's unit: input 1, cache write 1.25, cache read 0.1, output 5, plus the worker's subagent transcripts. It is a token weighting, not money.
- **Attribution fix first:** a background worker starts on a plain prompt, not a cross-session message, so the routine could not tie it to a track. PR 202 (merge b8a4e2d, 0.38.7) counts a session whose first text opens with `Boss dispatch from X, track T` as T's first dispatch. Without it the ten background sessions were uncounted.
- **Models:** every session on both sides ran on Sonnet 5.5, so cost units compare directly.
- **Pane side:** tickets 12, 13 and 14 (PR 197, one session), 24 (PR 198), 17 (PR 200) and 21 (PR 201). Each was a fresh session, claimed and closed by one worker.
- **Background side:** tickets 19 (PR 205), 25 (204), 26 (203), 20 (207), 18 (208), 16 (209) in claude-boss, and 15 (agentview 62), 22 (63), 23 (61) and 27 (64) in agentview. Ticket 29 was running during the measurement and is left out.
- **Wake-ups:** distinct cross-session messages the boss received from the worker during its session. Counted from the boss transcript, deduplicated by sender and opening text.

### Limit of the comparison

The comparison is inside one track, on the same day, with a different mix of tickets on each side. The two sides are comparable in kind (small fixes left by reviews, same repository, same boss, same ticket template, same review rules) and in size: pane PRs added 60 to 222 lines, background PRs 33 to 196 lines. It is not a controlled test. Ten and six tickets are too few to separate a 7% difference in cost from noise.

## Cost per ticket

| Ticket | Side | Worker | Cost units | Of which subagents | Session length | Messages to boss |
|---|---|---|---|---|---|---|
| 12–14 (3 tickets) | pane | Janusz | 1,574,758 | 237,714 | 27 min | 4 |
| 24 | pane | Janusz | 912,578 | 0 | 44 min | 5 |
| 17 | pane | Bilal | 1,532,482 | 207,028 | 50 min | 3 |
| 21 | pane | Janusz | 1,065,316 | 350,824 | 43 min | 5 |
| 19 | background | Bodhi | 1,134,427 | 105,959 | 57 min | 4 |
| 25 | background | Amaia | 933,096 | 162,684 | 32 min | 4 |
| 26 | background | Paloma | 806,158 | 218,966 | 16 min | 3 |
| 15 | background | Nuno | 738,438 | 93,858 | 7 min | 3 |
| 16 | background | Sahar | 1,982,820 | 316,181 | 72 min | 5 |
| 18 | background | Nia | 810,867 | 173,134 | 56 min | 4 |
| 20 | background | Noor | 892,254 | 221,105 | 44 min | 4 |
| 22 | background | Lennart | 588,310 | 167,307 | 6 min | 2 |
| 23 | background | Ciro | 224,625 | 0 | 2 min | 2 |
| 27 | background | Otilia | 944,163 | 203,129 | 10 min | 2 |

- The mean per ticket is 847,522 (pane) against 905,516 (background). Ticket 16 deleted 808 lines across 28 files and cost 1,982,820 units; without it the background mean is 785,815.
- Two sessions show no subagent cost (pane 24, background 23). Either they ran no review subagents or their transcripts were not found; the table does not say which.

## Boss attention

- **Messages to the boss:** 2.8 per ticket on the pane side, 3.3 on the background side. Most are the same events on both sides: a version-number request, a PR ready, main merged in, ticket closed.
- **Placement by `who`:** the boss ran `boss-lifecycle.sh who` once in the measured window (22:29, for Paloma's message). Background senders reach the boss under a made-up title, for example `background-worker-ticket-26` or `headless-workers-ticket-16`. Pane workers also arrive under titles that differ from their roster names (Oskar, Frida, Rafael and Elif for Janusz and Bilal), so the title alone places neither side.
- **Owner interventions:** one during the background tickets, the 23:00 question on merging the three FleetView fixes (15, 22, 23) into agentview, which deploys. None tied to the pane tickets.

## Context and compactions

- **Context at the start:** the first request of a pane session carried 46.5k to 46.9k tokens, of a background session 56.1k to 59.3k, about 9.6k more. The measurement shows the difference; it does not show its cause.
- **Carried context:** the four pane sessions measured here each started fresh, with no earlier task in them. An earlier pane track (tickets 02, 03, 05) did compact twice per session; it is not part of this comparison.
- **Compactions:** none on the pane side. On the background side only ticket 16 compacted, twice, in the session that also cost the most.

## Findings on running background workers

1. **Names are reused.** A background worker received the name Otilia on the day another worker of that name had been retired; the name was then issued a third time to the ticket-29 worker. Its handoff file name clashed with a tracked handoff and overwrote it briefly before it was restored.
2. **A roster name taken from the brief.** Ticket 25's worker first appeared on the roster under the first line of its brief ("Boss dispatch from Kian, track `headless-workers`. Ticket 25, …"), not under a name. Ticket 25 (`who` after the peer record is gone) addresses the same naming problem.
3. **The socket can change while a worker is idle.** Noor's session (ticket 20) lost `761856.sock`; `ListAgents` showed it as started 13 minutes ago against 44 for the others. A send to the old `uds:` address failed with ENOENT; addressing it by name worked. A boss must address background workers by name, not by the socket of their first message.
4. **A reported close that was not committed.** On ticket 27 the worker reported "pushed 18f9a1e", but that commit adds only ticket 28; the ticket was closed correctly later. A "done" report needs a check against the ticket file on `main`.

## Recommendation

Make background workers the default for ticket-sized work on Sonnet, on two conditions:

1. **Unique names:** a name retired during the day is not issued again, and a handoff file name carries the worker, the date and the ticket, so a new worker cannot overwrite a tracked file (findings 1 and 2).
2. **Address by name, verify closes:** the boss sends to a background worker by name, and checks every reported close against the ticket file on `main` before accepting it (findings 3 and 4).

**Reasons.** Cost per ticket and boss attention are within noise of the pane side. Elapsed time per ticket halves (9.8 against 19.2 minutes) because ten workers ran at the same time, and the boss handled 33 messages in 98 minutes without an owner question about any ticket's content.

**Not shown by this sample.** Long tickets, workers that need the owner at a keyboard, and the cost of the extra 9.6k tokens of starting context over many sessions. Keep pane workers for work the owner wants to watch or steer.

**Decision for the owner:** flip the default, or keep pane workers and use background workers on request. Conditions 1 and 2 would become two tickets; they are not filed.

## Owner decision

Owner decision, 2026-12-02: "Flip after the two fixes." Background workers become the default spawn once tickets 30 (PR 211) and 31 (PR 213) are merged. Ticket 34 does the flip.
