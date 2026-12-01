# Incidents — why some rules in the core skill are stricter than they look

Each rule in the core skill that seems paranoid was bought. This is the receipt.
Nothing here needs reading unless you are wondering why a rule exists, or you are
about to relax one.

## 2026-08-11 — a shared tracker erased a whole track

One boss's entire track state (the acme A2 section) was silently erased by
another boss's wholesale rewrite of the shared `~/.claude/pm-tracker.md`. No
conflict, no warning, total loss.

**What it bought:** one tracker file per track, claimed at session start rather
than at first write. A conflict found in the first minute is a question; the same
conflict found in the sixtieth is a temptation. And: never regenerate a tracker
wholesale — read before write, always. The loss happened because a boss wrote its
own state without reading what was there.

## 2026-08-28 — a bare tmux format string reported the wrong pane

Three workers self-reported a wrong pane coordinate, two of them returning
`3:0.0` — the boss's own coordinate, not theirs.

Cause: `tmux display-message -p '<format>'` with no target does not resolve from
the caller. It resolves from client and focus state, so the worker reports
**whoever has focus**, which in a multi-boss tmux is routinely the boss's pane.
`$TMUX_PANE` is set by tmux per pane and is trustworthy.

**What it bought:** `-t "$TMUX_PANE"` is load-bearing in any pane self-report.
The bare form is not reliably wrong, which is what makes it dangerous — it
returns the right answer often enough to look correct.

**The general lesson, worth more than the command:** a reading that is wrong in a
plausible direction is worse than an error. An error gets investigated; a
plausible wrong answer gets acted on.

## 2026-08-28 — three names, one session (now structurally impossible)

`ListAgents` showed `Kian [a7c3ab]`; the same session self-reported as
`acme-link-quality-audit [a7c3ab]` and signed every message "Samir". Three names,
one session. A send to `acme-link-quality-audit` bounced while `Kian` succeeded —
the machine reported the collision an hour before the worker did, and it was read
as a lookup quirk.

**What it bought, historically:** reconcile a signature against the `ListAgents`
row before treating two names as two workers; the `[ref]` settles it. And: never
let a corroboration structure rest on names — two workers agreeing is evidence
only if two distinct `[ref]`s produced the figures, or the same session has been
asked twice and returned two answers that look independent and are not.

**Why this is now historical.** The cause was two naming systems: the
`claude-agent-names` plugin named the session, and `boss-lifecycle.sh` kept a
separate `@worker_name` invented from a spawn hint. Since 2026-08-30 the plugin is
the single store — `boss-lifecycle.sh` reads the name from it and mirrors it onto
the pane for the watchdog, and `spawn`/`claim` with a name write *through* the
plugin. The names cannot diverge, so the reconciliation dance is gone.

**The corroboration rule survives on its own merits.** Check the refs before you
call anything replicated, regardless of naming.

## 2026-08-30 — the token audit

15 boss sessions measured. 983 Bash calls of which 35 were the lifecycle script;
413 `cd`, 182 `cat`, 74 `python3`, 39 `npx`, 37 `grep`, 36 `sed`, 11 `git`; 238
Edits, 47 Writes, 64 Reads, of which only 136 file ops touched a tracker; edits to
real source (`example-course/src/lib/agente/i18n.ts`, `acme/scripts/a2-*.py`);
46 Chrome calls; 29 subagent spawns.

Three pages of bold FORBIDDEN prose, and the boss did the work anyway.

**What it bought:** the cardinal rule is now four lines plus a hook that warns and
logs (`boss-guard.py` → `~/.claude/pm/boss-guard.log`), instead of prose that was
long enough to read as background. And the skill was split so that rules which
must fire unprompted stay in the core, while procedure moved here.

The same audit measured the cost of session age: cost per turn rose 3.9× over the
boss's life and 4.7× over a worker's, priced. That is the recycling rule.

Full analysis: `~/.claude/plans/2026-08-30-boss-team-token-audit.md`.

## 2026-09-09 — the boss went quiet and the owner dispatched four workers by hand

At 10:16, `ListAgents` showed six sessions on track `memorizer-r8`: Anselm, Lina,
Tiago and Anika idle, Petra busy, Dmitri in a shell. In every one of the four idle
panes the last prompt was the owner's own, typed directly:
*"mergia la 18"*, *"add those two points to the PR body"*. The boss had merged
four PRs overnight and was still working. It had simply stopped being the thing
that fed the team.

Two causes, both structural, neither a lapse of judgement.

**The objective was not an object.** `boss-tracker init` takes `<track>` and
`<boss-name>`; the mission had been written into the *name* argument, so the
header read `_Boss: Dmitri (12:0.4), started ... Mission: land PR #36 ... , started
2026-09-08._` — with the date printed twice, because the template appended its own.
There was no definition of done anywhere, so nothing could be checked off, nothing
could be finished, and the priority order lived only in the boss's context.

**Nothing armed the events Phase D waited for.** The phase said "event-driven. No
polling loop" and listed *worker goes idle* as a row in its response table. But
`notify_when_idle` appeared **zero times** in the entire skill — the subscription
that produces that event was never armed. Workers reported when they remembered to;
when the owner spoke to the workers in their own panes, they answered the owner and the boss never
learned they were free.

**What it bought:** `boss-goal` — Outcome, Done when, Deliverables, Constraints,
Pause when, Next in priority order, in one 4 KB file per track that the compaction
hook restores and the pulse reads. `notify_when_idle: true` on every dispatch, plus
the reporting contract in the dispatch text. And `boss-pulse.py`, a `Stop` hook: at
the moment the boss would go quiet, if the objective is OPEN and one of its workers
is idle, it hands back the outcome, the unmet criteria and the names, and the turn
continues.

**The general lesson:** an event-driven design is only as good as whatever arms the
events. "No polling loop" was the right instinct and it was implemented as nothing
at all. Silence that is correct by the letter of the design, while four workers sit
idle, is still the failure the design existed to prevent.

## 2026-10-17 — the full suite crawled on the shared workstation while the CI sat free

A suite of about 4,900 tests was at 66% after 40 minutes, at load 32–37: other
tracks' test runs plus the worker's own reviewers, all on the one shared
workstation. On an idle machine the same suite takes 549 s. The CI, on
self-hosted runners, runs the same `pytest -q` on two Python versions in about 10
minutes, on exactly the tree that gets merged.

**What it bought:** P15. On a branch that deploys nothing the worker runs only the
test files its change touches and lets the CI run the full suite while the reviews
run, after four checks: same full command, runners not billed, nothing deploys, the
head contains main's tip. A duplicate `pull_request` run from `gh pr create` is
cancelled in favour of the push run. The merge gate is unchanged. And `uptime`
before any full local run: above the core count, the local run is the slowest path.

**The general lesson:** "run the whole suite before pushing" assumes the machine is
idle. On a shared one it can be the slowest path while the CI has the free
capacity. Where the capacity sits is a measurement, not a default: read the load
before choosing.

## 2026-11-02 — worktrees separate files, not what runs

Asked by a colleague how parallel workers test, so all transcripts from 2026-08-07
to 2026-11-02 were read for runs that reached a runtime they did not own. Only what
a worker noticed shows up; the search refound all four known incidents it was tried
on. Boss workers:

- **Green on the wrong code, four times.** A venv's editable install beat the
  worktree in a `src` layout (piano 2026-08-27, a gate that compared dev with dev and
  printed "safe to merge"; render-doc 2026-10-24 twice and 2026-10-31). None was
  merged on that run: CI or the worker caught it. A flat layout with
  `tests/__init__.py` (library-mcp) imports the worktree and does not have the trap.
- **Shared runtime, three times.** Two suites blocking on one Postgres (2026-08-29),
  a migration on the shared database after a typo in the override's name
  (2026-08-30), a check POSTing to another worker's server (2026-09-29). In the last
  four weeks the collisions read back were bind errors, which announce themselves.

**What it bought:** P17: the proof line in the dispatch and the Shared runtime table
in the brief. The two repos with the trap got a `conftest.py` that refuses a pytest
run on foreign code; scripts stay covered by the proof line alone.
**What it did not buy:** a slot in the pulse. Of the three only the first is one a
slot would have prevented, and the written turn covers that case. Build it on three
new cases of two workers on one resource that a written turn did not stop.

## 2026-11-02 — a progress watchdog was measured and not built

The workers watch sees crashes, not a live session making no progress, so 14 days
of transcripts (22 bosses, 312 workers) were replayed before building anything.
The bar was set first: at least 3 real episodes, across at least 2 sessions, each
over 30 minutes, that neither the boss nor the owner stepped into.

- **Workers: 30 minutes of working time with no commit, push or message.** CI
  waits, a running subagent and time at rest did not count. 2 hits in 2 sessions,
  both read by hand, both a worker fixing its own tests. None real.
- **Bosses: 3 pulses in a row with an idle worker and no dispatch.** 3 streaks over
  30 minutes in 2 sessions, read by hand: workers held for a merge order, for runs
  to count, or for the owner's upload. None real.
- **Waits of 60 minutes or more, outside the bar:** 48, of which 27 name CI; median
  108 minutes. 34 ended when the job finished, 14 on a peer's message.

**What it bought:** nothing built. The first version of the worker clock gave 44
hits, nearly all of them the clock running after a turn had ended, on a person, or
through a usage limit. Reading the hits is what told them apart.

**What it did not settle:** the boss rule misses the 2026-10-30 parked incident (CHANGELOG 0.18.1):
the longest streak that day was 4 pulses in 22 minutes, because any `SendMessage`
resets it. Counting only messages that name a dispatch gives 39 streaks over 30
minutes in 10 sessions, not read by hand. So this clears workers, and leaves bosses
open if the parked pattern comes back after 0.18.1.

## 2026-11-04 — an open question held the whole team

An audit of 30 tracks (`2026-11-04-audit-efficienza-boss.md` in the owner's notes)
looked for why projects run long, expecting reviews. Reviews and their fixes were
8% of project duration. For 21% no worker was active and a question to the owner was
open. `AskUserQuestion` stops the turn of the session that opens it: in 420 of 421
questions held over two minutes the boss produced nothing until the answer, and 762
worker messages queued. The skill told it to dispatch what did not depend on the
answer, which it could not do. The upper bound is not the time lost: how many of
those workers had a ticket ready is not known.

**What it bought:** the concierge, and the one deny in the guard. The concierge was retired on
2026-12-01 (headless-workers 16): the card (`boss-ask`) replaced it, and the guard now sends every
question but a `CONSENT:` one there.

**What it did not buy:** a filter on the questions. 226 of 601 past questions were not
the owner's, by a model's reading of their first lines, so the concierge was to send
those back. Measured before shipping on 87 of them, a second Sonnet sent back 14 of 50
of the owner's and let through 23 of 37 of the rest. One of the wrongly returned ones
asked to delete a key irreversibly. Either both readings are unreliable or the classes
are; either way it does not decide for the owner.

## 2026-11-20 — a summary after every worker report

A boss answered each worker message with 6 to 15 lines to the
owner: every merge with its sha, what each worker had done, what still waited, and "nothing is
open for you". There was no blocker, no decision and no question from the owner. All of it was
already on the FleetView card (`team-line`), the goal page and the ticket graph. In one case the
owner asked nothing, a worker reported six merges, and the boss wrote two paragraphs and a list.
The owner: "you should not explain everything every time, that is not efficient."

**What it bought:** the rule "What you say to the owner" in SKILL.md: a blocker, a decision or an
answer, and nothing else; routine progress goes to the tracker, the goal page and `team-line`.

**What it did not buy:** enforcement. The rule is prose in SKILL.md; no hook measures the length of a boss's messages to the owner. The 6 to 15 lines are from the owner's account of that session, not from a measured log.

**What was checked and needed no change:** the pulse text (`pulse.py`) and the compaction restore
(`boss-compact.py`) never ask the boss for a summary in the chat. What to check next: the length of
a boss's messages to the owner on a track that ran after this version.

