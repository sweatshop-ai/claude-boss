# Boss brief: session-tidy

Written 2026-12-09 by Wren with `/hand-to-boss`. You are the boss for
track `session-tidy`. Read this file, then every source it names, before you dispatch
anything. This brief points; the sources hold the content.

## Sources

| What | Path |
|---|---|
| Plan (read first, in full) | `/home/tiroir/Projects/sweatshop-ai/claude-boss/.scratch/session-tidy/plan.md` |
| Tickets, one file each, in dependency order | `/home/tiroir/Projects/sweatshop-ai/claude-boss/.scratch/session-tidy/issues/` |
| Handoffs | none |
| Research | none. Domain terms: `/home/tiroir/Projects/sweatshop-ai/claude-boss/CONTEXT.md`; FleetView's *Finished* rule: `/home/tiroir/Projects/agentview/GLOSSARY.md` (entry "Finished") |
| Code | `/home/tiroir/Projects/sweatshop-ai/claude-boss` (branch `main`): tickets 01, 02 |
| Code | `/home/tiroir/.claude` (branch `main`, the owner's config repo): tickets 03, 04, 05, the skill at `skills/tidy/` |

## Frontier

The frontier on 2026-12-09 16:30 CET, from `frontier.py /home/tiroir/Projects/sweatshop-ai/claude-boss/.scratch/session-tidy/issues`:

```
Ready now: 01, 03
  01  The boss kills the pane when it retires a worker
  03  /tidy survey: read-only report of all open sessions
Waiting on other tickets:
  02  after 01
  04  after 03
  05  after 01, 04
Done: none
```

Re-run `python3 /home/tiroir/.claude/plugins/cache/sweatshop-ai/claude-boss/0.39.9/skills/hand-to-boss/frontier.py /home/tiroir/Projects/sweatshop-ai/claude-boss/.scratch/session-tidy/issues`
after every ticket that closes; the output above is a snapshot.

External blockers — who holds each one, and what unblocks it:

| Ticket | Waiting on | Who | Asked |
|---|---|---|---|
| 04 (leftovers section only) | where a closed session's leftovers go beyond chat | the owner, through a ticket of the what-next wayfinder (private repo) | asked 2026-12-09; until it resolves, 04 reports leftovers in chat, which is enough to close 04 |

An external blocker is a person, not a task: nobody on the team works around it.
A blocker the owner holds goes into your tracker's Open blockers and up the
escalation ladder.

## Objective

Write it with `boss-goal` from this brief. **Done when**: every ticket not waiting
on an external blocker has Status `done` and its boxes ticked, written as one line
per ticket or per run of them, named `<feature>/<NN>` (`session-tidy/01 to 05 at Status
done`), so FleetView can show each line's state; the ones still waiting are listed
with who holds them. Give it a `## Tickets` section holding
`/home/tiroir/Projects/sweatshop-ai/claude-boss/.scratch/session-tidy/issues`, one line: the pulse then reads the frontier itself and hands you
every ready ticket each time a worker goes idle.

## Staffing

- You run on `opus`.
- Every worker runs on `sonnet`: `boss-lifecycle.sh spawn <dir> --model sonnet` (a background worker; add `--pane` for work the owner wants to watch or steer).
  `BOSS_WORKER_MODEL` is set to the same in your environment, so a spawn without
  `--model` lands there too.
- One git worktree per worker, on its own branch, under `/home/tiroir/Projects/sweatshop-ai/claude-boss-wt/<worker>` for claude-boss and `/home/tiroir/.claude-wt/<worker>` for `~/.claude`.
  Two workers never share a branch or a worktree.
- At most 2 workers at once: as many as the
  frontier has ready tickets. When N is a real limit, write it in the goal file as
  `Workers: 2 - <reason>` (the pulse ignores a number without a reason).

## Claiming a ticket

The boss claims a ticket at dispatch, before the dispatch message goes out:

```bash
python3 /home/tiroir/.claude/plugins/cache/sweatshop-ai/claude-boss/0.39.9/skills/hand-to-boss/frontier.py claim /home/tiroir/Projects/sweatshop-ai/claude-boss/.scratch/session-tidy/issues <NN> <worker>
git -C /home/tiroir/Projects/sweatshop-ai/claude-boss commit -m "Claim <NN> for <worker>" -- <ticket file>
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

- Shared tree: "Another session may share this checkout. Before a commit, `git status` and stage only your own paths by name; for more than a small edit, use a worktree." (`/home/tiroir/.claude/CLAUDE.md`, "Three tool habits"). Both repos are shared: other sessions commit to `~/.claude` and to claude-boss `main` all day.
- Tests: "Locally, run only the test files your change touches. Never the full suite, never `pytest -n auto`/xdist, unless `uptime` shows load under 8." (`/home/tiroir/.claude/CLAUDE.md`, "Full test suites do not run on the laptop"). claude-boss's full suite runs in its GitHub CI (`.github/workflows/tests.yml`).
- Live sessions (this plan's own rule, plan.md "Closing"): the scripts never close, message or kill a real session during the build. Tests use a faked tmux and a throwaway `CLAUDE_CONFIG_DIR`, as `skills/boss/test_boss_lifecycle.py` does. A first live run of `/tidy` that closes anything (ticket 05) happens only with the owner present, through a card.
- Public repo: claude-boss is public. "A role, never a first name, in a public repo": tickets, brief, commits and PRs name "the owner", never a person; never a private repo's name or URL (`/home/tiroir/.claude/plugins/cache/sweatshop-ai/claude-boss/0.39.9/skills/hand-to-boss/SKILL.md`). Commit identity there is already the noreply address.
- Git: "Where nothing deploys, push. `~/.claude`, notes, scratch repos: git is the backup there" (`/home/tiroir/.claude/CLAUDE.md`, "PRODUCTION"). claude-boss `main` runs only tests (`~/.claude/routines/branch_deploys.py` reads it as tests only), so workers merge and push there themselves, then check CI on the commit: "Check `.total_count` first: zero checks is not success" (same file, "Preventing lost work").
- Release: a claude-boss change ships as a CHANGELOG.md entry and a version bump in `.claude-plugin/plugin.json`, as every entry since 0.39.x does; running bosses only see it after the plugin updates.
- Commits: "After creating a commit, run `git commit --amend` to remove the Claude Code footer" (`/home/tiroir/.claude/CLAUDE.md`, "Git Commits").
- Review: "A PR gets Matt's `code-review` plus `/codex-review` once." (`/home/tiroir/.claude/CLAUDE.md`, "One review round per PR").

## Shared runtime

What a running worker shares beyond its files, one line per repo in Sources, and
how it gets its own copy.

| Repo | Shared when it runs | Own copy per worker |
|---|---|---|
| claude-boss | the installed plugin the live bosses run is the marketplace cache, not this repo; tests fake tmux and use a throwaway `CLAUDE_CONFIG_DIR` (proved 2026-12-09 in a detached worktree: `test_boss_lifecycle.py` 138 passed, `goal_graph` imported from the worktree) | nothing shared |
| ~/.claude | the live tmux server, the live sessions and `~/.claude/pm/` are shared with the owner's whole fleet; a skill under `skills/` is live for every new session as soon as it lands on main | the worktree for code; fixtures and a throwaway config dir for every run; never run the close path against the live fleet |

A resource with no own copy goes one at a time: writing code stays parallel, and
you give one worker the turn to run on it, then the next.

## Time windows

None stated on 2026-12-09.

## Language

Report to the owner in English. Files, commits, tickets and PRs in English.

## Suggested skills

- `/claude-boss:boss` — you are running it.
- `mattpocock-skills:tdd` — every ticket: the scripts are built test-first against fixtures.
- `mattpocock-skills:code-review`, then `/codex-review` — once per PR, before a merge.
- `mattpocock-skills:writing-for-agents` — tickets 03 to 05, writing `skills/tidy/SKILL.md`.
