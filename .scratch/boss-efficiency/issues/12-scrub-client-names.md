# 12: Client names out of the public repo, history included

**What to build:** first a dry run, on a throwaway mirror, with nothing pushed. Then, only after the owner's explicit consent, the rewrite and the force-push. Asked by the owner on 2026-11-04: scrub and rewrite history in `sweatshop-ai/claude-boss`.

The dry run answers, with the commands and what came back:

- which names occur, case-insensitively, in every ref of the history: file contents, file paths, commit messages, tags. The list starts from the tracker `~/.claude/pm/boss-efficiency.md` and from the client folders on this machine, and is extended as found. The list and its hits stay outside the repo, under `~/.claude/pm/`.
- the replacement for each name, and the commits and tags a rewrite would change.
- what git cannot reach: PR and issue comments and bodies on GitHub, `refs/pull/*`, commits served by SHA, and whether purging them needs GitHub Support.
- what the new SHAs break: the marketplace source and the installed plugin, tags, open PRs, every clone and worktree on this machine, other boss sessions, SHAs cited in tickets, the changelog and PR comments.
- the order of the cutover, a backup and how to roll back, and how the mirror's result was checked.

**Why:** names and source paths of clients are in the public history, from before this track.

**Blocked by:**
- External: the owner's GitHub Support request for the refs/pull refs

**Claimed by:**

**Status:** ready-for-human

**Party:** thierry

- [x] The dry-run report exists under `~/.claude/pm/`, outside the repo, with the commands and results above (reports: `~/.claude/pm/boss-efficiency.scrub-dryrun.md`, `~/.claude/pm/boss-efficiency.scrub-dryrun-2.md`)
- [x] The owner has given consent in the boss's own question, on that report (the owner ran the force-push themselves on 2026-11-05)
- [x] A fresh clone returns no hit for any name in the list, across all branches and tags, in contents, paths and messages (also for the personal and work addresses and the gateway IP; the only match left is a common word the list flags as ambiguous). The 69 `refs/pull/*` refs still carry the old history: see the next item
- [ ] What git cannot reach is listed, each item done or handed to the owner. Done: PR 10 and issue 10 body edited, PRs 12, 13, 14 closed, comments and releases without hit. **Owner's:** the GitHub Support request for the 69 `refs/pull/*` refs (repo `sweatshop-ai/claude-boss`, first changed commit `33a28d2b3dedc77981a36e4cab7aafa992a59cbc`); the Paste is on the boss's card
- [x] The plugin still installs and updates from its marketplace source after the rewrite. Install proven from the rewritten repo in a temporary config (0.21.3 at the new main); the update on this machine was done by the owner on 2026-11-05, from 0.21.0 to 0.22.0 from the marketplace

**Result (2026-11-05):** all 6 branches and both tags rewritten (482 commits, 80 refs); main `ca83c5e`, v0.4.0 `a2a7c6a`, v0.5.0 `5f9394f`. CI on `ca83c5e`: 1 check, `pytest`, success. Backup (mirror and bundle) and old tips are under `~/.claude/pm/scrub3/`.

**Stay on purpose, locally:** worktree `03-fallback-confined` (uncommitted edits in 4 files) and worktree `merge` (detached at a local merge commit that was never pushed and is not in the backup). The shared checkout, the second clone and worktrees 02 and 07 are moved or removed.

**Stale references:** old commit ids cited in tickets and verdict comments no longer exist on the branches; `scrub3/rewrite.git/filter-repo/commit-map` maps old to new. They are not rewritten.

2026-12-11 (Boris): the request was sent (GitHub Support ticket 4964229). Support asked on 3 December which option: delete the pull requests, or delete only their references. No answer went out and the ticket was closed on 9 December; a reply within 7 days (about 16 December) reopens it. Asked to the owner by the boss as q15.
