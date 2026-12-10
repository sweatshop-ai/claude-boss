You are reviewing a written specification, not code. Nothing in it has been built. Read files; do not run tests, do not run the commands the tickets describe, do not modify any file. Reading, listing and grep are the only commands you need.

Answer with GO or NO-GO alone on the first line. Then numbered findings, each with a file:line citation (repo-relative path and line number) so it can be checked. A finding says what is wrong or untestable and what text change would fix it. Say nothing about style. If something is fine, do not list it.

Repository: the current directory, a plugin for Claude Code called claude-boss. The work under review is a plan of six tickets that keeps a pull-request review gate working when the Codex reviewer is down.

UNDER REVIEW (read all of them in full):
- .scratch/codex-down/plan.md
- .scratch/codex-down/issues/02-pr-review-command.md
- .scratch/codex-down/issues/03-labelled-fallback-review.md
- .scratch/codex-down/issues/04-codex-rerun-before-deploy.md (the merge gate; the file name is historical)
- .scratch/codex-down/issues/05-dead-reviewer-blocker.md
- .scratch/codex-down/issues/06-provisional-recovery.md
- .scratch/codex-down/coverage.md (maps each premortem risk R1-R25 and each finding of review 1 to a ticket box)

CONTEXT (for facts; ticket 01 is under separate review by someone else and must not be criticised for its own content, only flag a conflict between a 03-06 text and a fact stated in 01):
- .scratch/codex-down/issues/01-one-reviewer-chain.md
- .scratch/codex-down/plan-review-codex-1.md (your own earlier review, findings 1-7; findings 4, 5 and 7 are the ones tickets 03-06 must answer)
- /home/tiroir/.claude/pm/codex-down.premortem.txt (R1-R25)
- /home/tiroir/.claude/pm/codex-down.goal.md (the objective)
- Code the tickets rely on: skills/boss/SKILL.md (the Codex section, the merge sentences), skills/boss/bin/boss-run (the hard rules), skills/boss/tracker.py, skills/boss/boss-jev.py (tracker_add), skills/boss/policy.py, skills/boss/test_policy.py, skills/boss/bin/boss-alert, skills/boss/bin/boss-tracker, routines/boss_ladder_core.py, skills/hand-to-boss/frontier.py

SETTLED, DO NOT REOPEN: the owner decided that the fallback reviewer is Claude Opus in read-only mode. Do not argue for another model.

WHAT TO CHECK
1. Every box in tickets 02-06 is objectively testable as written: it names a command, a file, an exit code, a flag or a test that someone can run and see pass or fail. Flag boxes that are vague, that two readers would build differently, or that cannot be tested hermetically (no real Codex, Claude or GitHub calls).
2. The tickets agree with each other and with the code. Check the interfaces across tickets: the round record fields and its `kind` values (codex, provisional, waived), the attempts log fields and reasons, exit codes of boss_review.py, boss_merge.py, boss_recheck.py, the `review()` function parameters, the tracker functions `update` and `add_line`, the marker format and the id rules in tracker.py, the ladder's behaviour in routines/boss_ladder_core.py (does a marker written as the tickets describe get picked up at rung 5?), the hard-rule format in boss-run, the `claude` flags in 03 (claude --help is available if you want to confirm them; do not run the model). Flag any statement about existing code that is false, and any contradiction between tickets.
3. The fail-closed claims hold. Read the decision table and the deploy-config rules in 04: find any input (missing file, malformed JSON, a branch not listed, a PR editing the config, a head that moved, a record of an unknown kind, a NO-GO after a GO) where a provisional or waived GO would still reach a branch that deploys.
4. The coverage table is true: for each R-number and each of findings 4, 5 and 7, the box it names does satisfy it. Name any that does not, and any premortem risk the table skips.
5. The build order holds: 01, 02, 03, then 05 (blocked by 02 and 03), then 04 and 06 side by side. Flag a dependency that is missing (a ticket uses something another ticket introduces but is not blocked by it) or one that is claimed but not needed.
6. Each ticket fits one fresh working session (about seven boxes, or fewer if they are large). Flag a ticket that is clearly too big and say where it would split.
7. The text contains no host names, IP addresses (other than the documentation address 198.51.100.7), client names, personal e-mail addresses or absolute home-directory paths in tickets 03-06 and plan.md.

Cite what you read. A citation to a line that does not hold the text you describe is worse than no finding.
