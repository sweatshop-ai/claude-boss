# Boss brief: headless-workers

Written 2026-12-01 by Otilia with `/hand-to-boss`. You are the boss for
track `headless-workers`. Read this file, then every source it names, before you dispatch
anything. This brief points; the sources hold the content.

## Sources

| What | Path |
|---|---|
| Plan (read first, in full) | `/home/tiroir/Projects/boss-plugin/.scratch/headless-workers/README.md` |
| Tickets, one file each, in dependency order | `/home/tiroir/Projects/boss-plugin/.scratch/headless-workers/issues/` |
| Handoffs | none |
| Research | the measurement and carrier tests are summarised in the plan's Context and Carrier sections; no separate note |
| Code | `/home/tiroir/Projects/boss-plugin` (branch `main`, remote `sweatshop-ai/claude-boss`, **public**) |

## Frontier

The frontier on 2026-12-01 17:40 CET, from `frontier.py /home/tiroir/Projects/boss-plugin/.scratch/headless-workers/issues`:

```
Ready now: 01
  01  The fleet sees background workers
Waiting on other tickets:
  02  after 01
  03  after 01
  04  after 01
  05  after 02
  06  after 02, 03, 04, 05
Done: none
```

Re-run `python3 /home/tiroir/.claude/plugins/cache/sweatshop-ai/claude-boss/0.32.3/skills/hand-to-boss/frontier.py /home/tiroir/Projects/boss-plugin/.scratch/headless-workers/issues`
after every ticket that closes; the output above is a snapshot.

External blockers — who holds each one, and what unblocks it:

| Ticket | Waiting on | Who | Asked |
|---|---|---|---|
| 06 | the choice of the real ticket graph to run on background workers, and the go to flip the default afterwards | the owner | not yet asked |

An external blocker is a person, not a task: nobody on the team works around it.
A blocker the owner holds goes into your tracker's Open blockers and up the
escalation ladder.

## Objective

Write it with `boss-goal` from this brief. **Done when**: every ticket not waiting
on an external blocker has Status `done` and its boxes ticked, written as one line
per ticket or per run of them, named `<feature>/<NN>` (`headless-workers/01 to 05 at Status
done`), so FleetView can show each line's state; the ones still waiting are listed
with who holds them. Give it a `## Tickets` section holding
`/home/tiroir/Projects/boss-plugin/.scratch/headless-workers/issues`, one line: the pulse then reads the frontier itself and hands you
every ready ticket each time a worker goes idle.

## Staffing

- You run on `opus`.
- Every worker runs on `sonnet`: `boss-lifecycle.sh spawn <dir> --model sonnet`.
  `BOSS_WORKER_MODEL` is set to the same in your environment, so a spawn without
  `--model` lands there too.
- One git worktree per worker, on its own branch, under `/home/tiroir/Projects/boss-plugin-wt/<worker>`.
  Two workers never share a branch or a worktree.
- At most 3 workers at once (no limit but 8 GB of free memory): as many as the
  frontier has ready tickets. 02, 03 and 04 open together after 01; that is the widest point.

## Claiming a ticket

The boss claims a ticket at dispatch, before the dispatch message goes out:

```bash
python3 /home/tiroir/.claude/plugins/cache/sweatshop-ai/claude-boss/0.32.3/skills/hand-to-boss/frontier.py claim /home/tiroir/Projects/boss-plugin/.scratch/headless-workers/issues <NN> <worker>
git -C /home/tiroir/Projects/boss-plugin commit -m "Claim <NN> for <worker>" -- <ticket file>
```

`claim` writes `**Claimed by:** <worker> <date time>` (replacing an existing
`Claimed by` line) and
sets `**Status:** in-progress`, under a lock, in the shared ticket file. It
refuses (exit 3, naming the claimant) a ticket that is already claimed, done or
still blocked; then nothing is dispatched. A ticket may carry `**Claimed by:**`
empty or with `none`, `nobody` or `-` (any case): all mean unclaimed. The commit names that one file by
path, so it carries nothing else in a tree other sessions share, and no edit is
left uncommitted. Both are coordination, not implementation: if the guard
remarks on them, say so in one line and carry on.

The worker never edits the claim. It reads the ticket at its path under
**Sources**, the shared file, never the copy inside its own worktree, and when
it finishes it ticks the boxes and sets Status there, committing that file by
path in the same way. To release a claim, the boss removes the line, sets
Status back to `ready-for-agent`, commits the file by path and notes it in the
tracker.

## Done means verified

A worker ticks an acceptance box only when it has the evidence: the command it ran
and what came back, the URL it read, the test that passed. It puts that evidence
in its report. Status becomes `done` only when every box is ticked. A box that
cannot be verified yet stays unticked with one line saying why.

## Guardrails

Quoted from the rules that bind this work. The source is named on each line; the
source wins where this summary is short.

- Shared tree: "Another session may share this checkout. Before a commit, `git status` and stage only your own paths by name; for more than a small edit, use a worktree." (`~/.claude/CLAUDE.md`)
- Public repo: "A role, never a first name, in a public repo" — tickets, commits, PR bodies and test fixtures name "the owner", never a person, a client or a private repo (`hand-to-boss` skill; the repo is public)
- Tests: "Locally, run only the test files your change touches. Never the full suite, never `pytest -n auto`/xdist, unless `uptime` shows load under 8." and "Kill your own test runs when you stop waiting on them" (`~/.claude/CLAUDE.md`)
- Live background sessions: ticket 02's live check starts real `claude --bg` sessions. Use `--model haiku`, one at a time, and `claude stop <id>` then `claude rm <id>` each one before the report; a leftover shows on every FleetView. (plan, Carrier section)
- Git: `branch_deploys.py` on `main` lists only `tests.yml` ("reads as tests only"), so "merge or push there yourself, no question" (`~/.claude/CLAUDE.md`, PRODUCTION rule 2). "After every push, check CI for that commit" (`~/.claude/CLAUDE.md`).
- Reviews: "A PR gets Matt's `code-review` plus `/codex-review` once. … After fixes, the second pass reads only the diff of the fixes" (`~/.claude/CLAUDE.md`, One review round per PR)
- Commits: "After creating a commit, run `git commit --amend` to remove the Claude Code footer" (`~/.claude/CLAUDE.md`)
- Admission: the plugin grows only from measured incidents; the incidents for this track are in the plan's Context. Nothing outside the tickets is built.

## Shared runtime

What a running worker shares beyond its files, one line per repo in Sources, and
how it gets its own copy.

| Repo | Shared when it runs | Own copy per worker |
|---|---|---|
| boss-plugin | the running bosses load the installed plugin from `~/.claude/plugins/cache/sweatshop-ai/claude-boss/<version>/`, not from this checkout; the unit tests use fixtures and fake binaries; ticket 02's live check spawns real `claude --bg` sessions on the shared peer registry | code and tests: nothing shared (worktree per worker); the live `claude --bg` check: none, one at a time |

A resource with no own copy goes one at a time: writing code stays parallel, and
you give one worker the turn to run on it, then the next.

## Time windows

None stated on 2026-12-01.

## Language

Report to the owner in English. Files, commits, tickets and PRs in English.

## Suggested skills

- `/claude-boss:boss` — you are running it.
- `mattpocock-skills:tdd` — every code ticket (01 to 05): fixture test first.
- `mattpocock-skills:code-review` then `/codex-review` — once per PR, before the merge.
- `mattpocock-skills:writing-for-agents` — ticket 05, the SKILL.md text.
- `mattpocock-skills:diagnosing-bugs` — if the live `claude --bg` check misbehaves.
