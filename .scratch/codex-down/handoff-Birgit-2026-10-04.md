# Handoff: Birgit, task #100 (amend tickets 02-05 and the plan, run Codex to GO)

Written 2026-10-04 at the boss's request (context 154k, past CTX-SPLIT). Checkout: `/home/tiroir/Projects/boss-plugin`, branch `main`, shared with other sessions. Not committed, as asked.

## State

| Item | State |
|---|---|
| Ticket 02 | DONE and committed: `b63a391`. Re-read it before writing 03 to 05; it defines the round record, the attempts log and the exit codes the others use |
| Ticket 03 | NOT written. Design below |
| Ticket 04 | NOT written. Design below |
| Ticket 05 | NOT written. Design below |
| plan.md | NOT edited. Edits below |
| Codex gate | NOT run. No `plan-review-codex-3.md` yet (Anouk's ticket-01 reviews are `-2`, and `-3b`, `-4b`... for her reruns; mine are `-3`, `-4`... and stay mine) |
| Ticket 01 / Anouk's worktree | untouched; ticket 01 (commit `50af3d3`) read for its interface |

Do not touch the `Claimed by` or `Status` lines of any ticket. Commit by path only, message only (no Co-Authored-By, no Generated-with line), never push main, never `git checkout`/`stash`/`reset`/`add -A` in the shared checkout. Identity is already the noreply address. No host names, IPs, client names or personal data in any file (RFC 5737 `198.51.100.7` is fine as a test string). Use repo-relative paths in ticket text, no `/home/...`.

## The interface 03 to 05 call (from ticket 01, as committed)

`reviewer_chain.py`: optional fallback; `Result(reviewer, output, parsed, attempts)`; attempt reasons `answered | absent | timeout | error | noverdict`; verdict words are a parameter; strict flag turns conflicting VERDICT lines into `noverdict`; the fallback is a spec (name, exact model id, optional tool restriction) the caller passes in; per-reviewer timeouts; hermetic stub harness with a PATH guard.

## What ticket 02 now defines (so the others can refer to it)

- Command `skills/boss/boss_review.py --repo OWNER/REPO --pr N --checkout DIR --author NAME`; function `boss_review.review(...)` that the CLI wraps. Exit 0 GO posted, 3 NO-GO posted, 4 no verdict, 6 head moved, 2 usage or identity mismatch.
- Round record: `$CLAUDE_CONFIG_DIR/pm/reviews/<owner>/<repo>/pr<N>/round<NN>.json` (repo, pr, round, head_sha, reviewer, model, `kind`, verdict, `status` = posted/head-moved/no-verdict, author, ts, attempts) plus `round<NN>.out`. 0700/0600. `kind` is `codex` in 02; 03 adds `provisional`; 05 adds `waived`.
- Attempts log: `pm/reviews/attempts.jsonl`, one `O_APPEND` line per attempt: ts, repo, pr, round, reviewer, reason, exit (for `error`), no output text.
- Comment: header, SHA, verdict, `FINDING:` lines only (max 20 x 300 chars), redacted (IPv4, token shapes, e-mail, home paths, site hard-rules patterns). Fence with a per-run random delimiter. Verdict from the reviewer's last message only.
- 02 stays Codex-only; its tests keep the `claude` stub's call log empty.

## Evidence I gathered (verified, not assumed)

1. `claude --help` (v2.1.288) has `--tools <tools...>` (allowlist of built-in tools), `--strict-mcp-config`, `--disable-slash-commands`, `--permission-mode` (choices include `dontAsk`, `plan`), `--allowedTools`/`--disallowedTools`, `--restricted`, `--bare`, `--safe-mode`. (The Bash tool truncates `claude --help` around line 120; redirect it to a file first.)
2. Probe 2026-10-04: `claude -p --model claude-haiku-4-5-20251001 --tools "Read,Grep,Glob" --strict-mcp-config --disable-slash-commands --permission-mode dontAsk --output-format stream-json --verbose ...` gave an init event with `tools: ['Glob','Grep','Read']`, `mcp_servers: []`, `slash_commands: []`, `skills: []`, `permissionMode: dontAsk`.
3. Same with `--model claude-opus-5-5`: init event `model: claude-opus-5-5`, same tool list, no MCP. (The run then hit my own $0.10 budget cap; irrelevant to the init check.)
4. Without `--strict-mcp-config`, `--tools "Read,Grep,Glob"` alone left **511 tools in the init event: 508 MCP tools** (Gmail drafts, Drive writes among them). So `--strict-mcp-config` is part of the read-only mechanism, not decoration. This is the justification for the exact flag set in 03.
5. Ladder facts: journal key is `{track}/{id}` (`routines/boss_ladder_core.py:192`), so a constant id per tracker is fine; but a cleared marker is skipped forever and `add_line` dedupes on the tag, so a second outage needs a NEW id (use `cd` + `%y%m%d%H%M`, 12 chars, valid for `[a-z0-9]{4,16}`). `python3 routines/boss_ladder_core.py --now <iso+offset>` with env `BOSS_ALERT` pointing at a stub is the existing way to test the ladder. `tracker.insert_in_section(body, title, line)` is generic; `tracker_add` in `boss-jev.py` (~line 1271) is the locked writer to extract. `boss-alert` posts rung 0 itself for boss-jev; the ladder never posts rung 0. `tracker.py` convention: whoever sets `cleared=` posts `boss-alert clear`.
6. Merge rule is stated in four places in `skills/boss/SKILL.md`: ~513 ("merges after Codex GO where nothing deploys"), ~518-519 ("every PR gets a Codex review on the head that merges"), ~528 ("No PR merges without a GO on record"; Codex cited 525, the real line is 528), ~629 ("no merge order is given on a GO that exists only in a message", still true). Nothing else in the repo states it (grep done).
7. `boss-run` hard rules are a heredoc at `skills/boss/bin/boss-run:84-92`, name<TAB>regex, matched against FLAT; exit 5.

## Ticket 03 design (write it; same file layout as 02: What to build, Scope, Blocked by 02, Status line untouched)

Covers Codex finding 3 (tool restriction named and tested) and finding 4 (replace, not add), R10, R12, R13.

Boxes:
- Fallback spec passed to 01's chain: `claude -p --model claude-opus-5-5 --tools "Read,Grep,Glob" --strict-mcp-config --disable-slash-commands --permission-mode dontAsk`, run with cwd = `--checkout`. Model id and flags are `policy.py` constants (`REVIEW_FALLBACK_MODEL`, ...). Put the evidence (points 2-4 above) in the ticket in one or two lines.
- Test: the `claude` stub records argv; the test asserts each flag and value, the exact `--tools` value `Read,Grep,Glob`, and that `--dangerously-skip-permissions`, `--allowedTools` and any other permission mode are absent.
- `boss_review.py --check-fallback`: starts the real fallback with those flags in stream-json mode and a one-word prompt; exit 0 only if the init event lists exactly `Glob`, `Grep`, `Read`, no MCP servers and the model id. Not run by the suite (it calls Claude); the author runs it once and pastes the output in the PR.
- Fallback runs when Codex's attempt is `absent`, `timeout` or `error`. On Codex `noverdict`, Codex answered: no fallback, exit 4 (R12). Label, round record and comment carry the reason and, for `error`, the exit code and a redacted stderr tail, so a misconfigured Codex (auth, quota) is not mistaken for an outage. Rationale to state: to the gate they are the same outage, but the label tells them apart.
- The label's model name comes from 01's `Result` (the id the fallback actually ran with), never a constant string. A `claude` stub that rejects the model id gives no verdict and no "Opus" text anywhere in the comment (R13).
- Verdict: fallback GO is `kind: provisional` in the round file; comment first line "Fallback review (Codex unavailable: <reason>) - provisional GO" (or NO-GO, which blocks). Never printed as "Codex review". Same brief, fence, findings format, redaction and code path as the Codex run (one path). The comment ends with one line: same model family as the workers, Codex re-reviews before any deploy (R10). Exit codes 0/3 as in 02.
- Both reviewers fail: exit 4, nothing posted, both attempts logged.
- **SKILL.md rewrite (finding 4):** the sentences "every PR gets a Codex review on the head that merges, before you merge it" and "No PR merges without a GO on record" are replaced by one three-case rule: Codex GO on the merging head: may merge; provisional GO on the merging head: may merge only on a branch the repo marks non-deploying (04's gate decides); anything else: no merge. Check and, where they state the old rule, reword the ~513 sentence; leave ~629. A test fails if the string `No PR merges without a GO on record` is still in the skill and checks the new wording appears exactly once.
- Tests: Codex down + fallback GO, + fallback NO-GO, both down, Codex `noverdict` (claude stub log empty), model rejected, argv assertion; each asserts stub call logs; PATH guard (R25).
- R3 (stall) belongs to 01 per the goal file. For 03 only: Codex and fallback timeouts are separate `policy.py` constants and a test shows a Codex stub sleeping past a 1 s test timeout moves on to the fallback.

## Ticket 04 design (heaviest: ~14 boxes; flag it to the boss; a split into 04 gate + 06 recovery is the boss's call because the goal file says "Done: 01 02 03 04 05")

**Blocked by: 03 and 05** (reason: 04 reuses 05's `tracker.update`/`add_line` writer and 05's blocker writer; if both ran in parallel they would both extract the same helper and conflict). This is my addition beyond the boss's "05 blocked by 02 AND 03"; say so in the report, and offer the swap.

Covers Codex finding 5, R14, R15, R16, R17, R18, R19, R20.

**Enforcement point (my proposal, justify it in the report):** `skills/boss/boss_merge.py --repo OWNER/REPO --pr N --checkout DIR [--dry-run] [--test-only-since SHA]` is the one merge path the skill names. It reads the live PR (`gh pr view`: head SHA, base branch, state OPEN), the PR's latest `status: posted` round record (02's directory, a local file a PR author cannot write), and the repo's deploy config; decides; only then runs `gh pr merge --repo R N --merge --match-head-commit <live head>` (repo history uses merge commits). Exit 0 merged (or allowed under `--dry-run`), 2 usage/repo mismatch, 3 refused: no GO on the live head (none, NO-GO, older head), 4 refused: provisional or waived GO on a branch not marked non-deploying, 5 `gh pr merge` failed (including head moved after the check). Every decision appends a line to `pm/reviews/merges.jsonl`.
Why this and not a hook: `boss-guard.py` warns and never denies (by design, its docstring), and hooks only fire for registered boss sessions; boss-run's hard rules know nothing of review state. A command that does the check and the merge in one step, plus a hard rule that closes the boss's own other door, is testable end to end.
- Decision table as a pure function, one test per row: Codex GO on the live head: allowed on any base; provisional or waived: allowed only if the base is listed non-deploying; NO-GO, no record, record for another head: refused. "Any record kind other than a Codex GO is refused on a deploying branch" (fail closed by construction; 05 adds `waived` and inherits it).
- Deploy config (R14), repo-local: `.boss/deploy.json`, read from the **base branch as committed** (`git -C DIR fetch origin <base>` then `git show origin/<base>:.boss/deploy.json`), never from the PR head or the working tree. Schema `{"version": 1, "non_deploying": ["main"], "test_paths": [...optional...]}`; exact branch names, no globs. **A branch is non-deploying only if listed** (an allowlist of safe branches, so a new `release` branch deploys by default; a config that "names only main as deploying" cannot fail open). Fail closed: file missing, not JSON, wrong version, `non_deploying` not a list of strings, fetch failure: every branch counts as deploying; the reason goes in the log line. Tests: each failure mode; a PR that edits `.boss/deploy.json` on its own head does not change its own verdict. This repo gets `.boss/deploy.json` listing `main` (the repo has no deploy workflow; do not name the owner's private script in the ticket).
- boss-run gains a built-in hard rule, name "PR merge outside boss_merge", regex `gh[[:space:]]+pr[[:space:]]+merge|pulls/[0-9]+/merge`. Test: `boss-run --dry-run -- gh pr merge 5 --merge` exits 5; same for `gh api -X PUT repos/o/r/pulls/5/merge`; the `boss_merge.py` command line is not refused by it; existing hard-rule tests pass unchanged (R15).
- SKILL.md: merge orders name `boss_merge.py`. State the limit plainly: a `gh pr merge` typed by hand in a worker's or the owner's own shell is outside the gate; only branch protection on the repo closes that and the plugin cannot set it. Text test.
- The existing test-only exception (fixes after the last GO that touch only tests) is kept but made executable: `--test-only-since SHA` allowed only when every path changed since SHA matches `test_paths`; without `test_paths` the flag is refused. Without this the gate would silently break the owner's standing rule.
- Provisional list (R19): the tracker file holds a `## Provisional GO` section, one line per PR written by `boss_review.py --track T` when it records a provisional GO, through 05's `tracker.add_line`, deduped on `[prov owner/repo#N]`: `- [prov owner/repo#N] head=<sha> round=<NN> base=<branch> at=<iso>`. No state in session memory; test writes in one process and reads in another. An entry is removed only when the latest posted round for that PR is a Codex GO on that head, checked by recheck at the start of each run.
- Recovery (R17, R18, R20): `skills/boss/boss_recheck.py --track T --repo OWNER/REPO --checkout DIR` handles each listed entry of that repo independently using `boss_review.review` (Codex only, no fallback). Unmerged PR: review its current head. Merged PR: review the recorded `head` SHA in a detached temporary worktree (`git fetch origin <sha>`, `git worktree add --detach`, HEAD verified equal to the SHA, removed after; the shared checkout is never moved). Codex GO: entry removed. Codex NO-GO on an unmerged PR: entry stays, author fixes. Codex NO-GO on a merged PR: an Open blocker with a marker (id `fx` + 8 hex of sha1 of `repo#pr`, ask names the PR and the round file, dedupe by that id), written first; only then is the entry removed (idempotent if it crashes in between). The blocker is the guaranteed minimum, so the ladder keeps raising it even if no author session exists; the skill says the boss dispatches the author or any free worker and sets `cleared=` after. No Codex answer: the entry stays, the loop goes on (one failure never aborts the pass or removes another entry). Tests: three entries, the middle one times out: the other two are handled, the middle stays; branch advanced or deleted after the record: the stub's cwd HEAD equals the recorded SHA; NO-GO on merged PR yields a blocker the ladder test picks up.
- Trigger and release stop (R16): SKILL.md says to run `boss_recheck.py` for each repo in the list whenever a Codex review answers and at wrap-up; `boss_recheck.py --track T --list` exits 0 when the list is empty, 1 when not; wrap-up (Phase E) and any release request stop while it is non-empty. Text test.
- Tests use real `git` in throwaway repos with a local bare origin, stubs for `codex`, `claude`, `gh`, `boss-alert`, `HOME` and `CLAUDE_CONFIG_DIR` in a temp dir, PATH guard, stub call logs asserted (R25).

## Ticket 05 design (write it)

**Blocked by: 02 and 03** (finding 7: the owner option "accept the fallback review" needs 03). Covers finding 7, R21, R22, R23, R24.

Boxes:
- `policy.py`: `CODEX_DOWN_AFTER = 3` (failed Codex attempts in a row) and `CODEX_UP_AFTER = 2` (answered Codex attempts in a row). **R22 rule (my proposal):** clearing needs M consecutive answered attempts, M >= 2, so one success amid failures never clears; 2 is the minimum that satisfies R22 and 04's recheck passes supply the second answer quickly, whereas a larger M would leave a recovered outage on the ladder for hours (alert wallpaper). SKILL.md quotes both; `test_policy.py` QUOTES gain them.
- `skills/boss/codex_health.py` derives state from `pm/reviews/attempts.jsonl`, stores no counter. Codex attempts only; `absent`, `timeout`, `error` fail; `answered` succeeds; `noverdict` counts as neither. **A fallback answering does not turn the Codex attempt before it into a success** (finding 7: counted even when the fallback answered). Scope: one Codex service per config dir, so all repos count together and any answered attempt anywhere ends a failure streak (R21). Torn or malformed lines skipped and reported. Table tests: F,F,F down; F,F,ok,F not down; F,F,F each followed by a fallback answer: down; down then ok,F,ok: still down; down then ok,ok: up; noverdict between failures changes nothing; two separate processes each appending one failure reach N.
- `tracker.py` gains `update(path, fn, deadline)` and `add_line(path, title, line, tag, deadline)`: the body of `tracker_add` in `boss-jev.py` (sibling lock `tracker.lock_path`, flock, up to 3 retries on stat change, temp file + rename, mode kept). `boss-jev.py`'s `tracker_add` keeps its two path checks (`in_pm`, `regular_mine`) and calls them; `test_boss_jev.py` passes unchanged. Eight concurrent processes calling `add_line` with one tag give one line (R23). 04 reuses these.
- `boss_review.py --track T` (the track from the dispatch header; omitted: stderr says no blocker can be raised) runs `codex_health` after logging attempts. Down and no open `Codex down` blocker (a line in the first `## Open blockers` whose marker id starts `cd` and has no `cleared=`, checked inside the locked update): add one line `- Codex down: N failed Codex attempts in a row (last: <repo>#<pr> <reason>; K PRs affected) - T+0 <ts> [ladder id=cd<yymmddHHMM> t0=... last=0 next=... ask="..."]` built with `tracker.render_marker`, then `boss-alert 0` (env `BOSS_ALERT`, stubbed in tests). A new outage after a cleared one gets a new id. After the write the test runs `tracker.scan_marker` + `tracker.validate` on the line and asserts it lies within `tracker.blockers_range` (R24).
- Ladder pickup test: `routines/boss_ladder_core.py --now <t0+6min>` against the throwaway config dir with `BOSS_ALERT` stubbed: the stub is called with rung 5, `last=`/`next=` updated, no boss turn (R24).
- Clear: when `codex_health` says up and a `Codex down` blocker is open, set `cleared=<ts>` through `tracker.update` and post `boss-alert clear` once (a second sync posts nothing).
- Owner question: skill text says that when a `Codex down` blocker is open and the owner has not been asked, ask once through `AskUserQuestion` (never prose, because the chime reads the session flag) with three options: wait; accept the fallback review (provisional GOs merge only where nothing deploys); merge on tests alone (only where nothing deploys, only through `--waive`). Text test.
- "Merge on tests alone" scoped (finding 7): `boss_review.py --waive --repo R --pr N --checkout DIR --track T --test-cmd "<cmd>"` writes a `kind: waived` round (verdict GO, `tests: {cmd, exit: 0}`) only when a `Codex down` blocker is open in T's tracker and `<cmd>` exits 0 in the checkout at the PR head; otherwise it records nothing. 04's gate treats `waived` like `provisional`: never on a deploying branch (the decision-table row is tested in 04, because 04 comes after 05). Tests: no open blocker: refused; failing tests: refused; both conditions met: record written.
- Tests: stubs `codex`, `claude`, `gh`, `boss-alert`; throwaway `CLAUDE_CONFIG_DIR`; PATH guard; call logs asserted (R25).

## plan.md edits (small, keep the owner's settled decision "fallback = Claude Opus read-only" untouched)

- Decision 2: a NO-GO on a merged PR becomes a dispatched fix, "or an open blocker when no author session can take it".
- Decision 3 is now wrong: "After N consecutive failed reviews" becomes "After N consecutive failed Codex attempts (counted from the attempts log, even when the fallback answered)"; "It clears on the next successful Codex answer" becomes "It clears after M consecutive Codex answers (M >= 2)"; add "merge on tests alone" is "never on a branch that deploys".
- New decision 4: one merge path. `boss_merge.py` checks the review record and the repo's `.boss/deploy.json` (read from the base branch, fails closed) and refuses a provisional or waived GO on any branch not listed non-deploying.
- Approach: add the order `01, 02, 03, 05, 04` (04 reuses 05's tracker writer).

## Premortem coverage

| Risk | Where |
|---|---|
| R1 | boss pause rule, not a ticket box |
| R2, R3, R11, R12, R13 | 01 (Anouk); R12 and R13 also in 03, R3 also in 03 (separate timeouts) |
| R4, R5, R6, R7, R8, R9 | 02, DONE |
| R10 | 03 (comment line, one code path), design only |
| R14, R15 | 04, design only |
| R16 | 04 (recheck `--list`, wrap-up and release stop), design only |
| R17, R18, R19, R20 | 04, design only |
| R21, R22, R23, R24 | 05, design only |
| R25 | 02 done; boxes in 03, 04, 05 design only |
| Codex finding 1 | 02, DONE (Codex only, no fallback) |
| Codex finding 3 | 03, design only |
| Codex finding 4 | 03, design only |
| Codex finding 5 | 04, design only |
| Codex finding 7 | 05 + 04 (waived row), design only |

Findings I have rejected: none yet (no review of the amended spec has been run).

## Next step

1. Write tickets 03, 04, 05 and the plan.md edits from the designs above (re-read 02 first). Keep boxes short and checkable.
2. Commit each by path.
3. Run the Codex gate: `codex exec -s read-only --skip-git-repo-check ... < /dev/null` on plan.md and tickets 02-05, with ticket 01 and `plan-review-codex-1.md` for context; briefed to read and not execute, answer GO or NO-GO first, cite `file:line`. Check output in the first minute. If Codex does not answer: tell the boss at once and stop.
4. Write `plan-review-codex-3.md` with each citation marked VERIFIED / NOT FOUND, as `plan-review-codex-1.md` does (strip the checkout path prefix). Fix real findings, rerun as `-4`, `-5`... until GO. A finding judged wrong: say why in the file.
5. Report to the boss (Otilia, `boss-plugin-f2`): final GO file, commit SHAs, two-line summary per ticket, rejected findings. Mention the two things the boss may want to overrule: 04 blocked by 05, and 04's size (split option).

Commits so far: `b63a391` (ticket 02).

<!-- boss-handoff: session=48634113-3ee9-4345-9f43-5c428a67cf45 task=100 repos=/home/tiroir/Projects/boss-plugin unsaved=none -->
