You are reviewing a written specification, not code. Nothing in it has been built. Read files; do not run tests, do not run the commands the tickets describe, do not modify any file. Reading, listing and grep are the only commands you need.

Answer with GO or NO-GO alone on the first line. Then numbered findings, each with a file:line citation (repo-relative path and line number) so it can be checked. A finding says what is wrong or untestable and what text change would fix it. Say nothing about style. If something is fine, do not list it.

Repository: the current directory, a plugin for Claude Code called claude-boss. The work under review is a plan of eleven tickets (01 to 11) that keeps a pull-request review gate working when the Codex reviewer is down. Your round-3 review answered NO-GO with 23 findings; the tickets were then split from six into eleven and the findings fixed (record: .scratch/codex-down/plan-review-codex-3.md).

THIS IS ROUND 7. Rounds 4 (11 findings), 5 (3 findings) and 6 (8 findings) answered NO-GO; the records, with a disposition for each, are .scratch/codex-down/plan-review-codex-4.md, plan-review-codex-5.md and plan-review-codex-6.md, and the round-6 fixes are in commit 6d5b81c (the tree under review is HEAD, commit c03b83a, which also records the owner's decision on four residual risks). First check that each round-6 fix landed and holds: read the dispositions, then the text they point at. Do not repeat a finding that was fixed; say if a fix is wrong or incomplete, and look for what the fixes broke (a contradiction between ticket 02 and a later ticket, a coverage row whose cited box text changed, a box count that grew). R1 is pending on purpose: the goal file it names lives outside the repository and is the boss's to change; the row says the pause line must say 06. Judge only whether the row and plan.md say the same thing and are truthful about it, not whether the goal file has changed. R4, R8, R12 and R14 (its stale-configuration part) are residual rows that the owner accepted on 2026-10-04; R8 stays as written. R13 and R21 are "mitigated" with residual rows that are still pending the owner's answer. Judge only whether those rows are truthful about what remains, not whether a risk should have been accepted.

THIS ROUND HAS A NARROW SCOPE. Tickets 03 to 11 will each get their own Codex review just before they are built, so do NOT review their internal content (their individual boxes, wording, numbers). You review two things only:

(a) THE STRUCTURE
- .scratch/codex-down/plan.md (the build order is: 01, 02, {07, 03}, 08, 05, {09, 06}, {04, 10}, 11)
- the header lines of tickets 02 to 11 in .scratch/codex-down/issues/ (title, "Blocked by", "Status") and what each ticket says it introduces and uses; read the boxes of 03 to 11 only to answer the questions below
- .scratch/codex-down/coverage.md: the table maps each premortem risk R1 to R25 and each of review-1 findings 4, 5 and 7 to a ticket box; the closing "Residual risks" section lists risks that no box can fully close, which the owner is deciding whether to accept. Judge whether the table states them TRUTHFULLY, not whether they are zero.

(b) TICKET 02 IN FULL: .scratch/codex-down/issues/02-pr-review-command.md. It is the next ticket built after 01.

CONTEXT (for facts; ticket 01 is under separate review by someone else and must not be criticised for its own content, only flag a conflict between a text in 02 to 11 and a fact stated in 01):
- .scratch/codex-down/issues/01-one-reviewer-chain.md
- .scratch/codex-down/plan-review-codex-1.md and plan-review-codex-3.md (your earlier findings and the dispositions)
- /home/tiroir/.claude/pm/codex-down.premortem.txt (R1 to R25)
- /home/tiroir/.claude/pm/codex-down.goal.md (the objective)
- Code the tickets rely on: skills/boss/SKILL.md, skills/boss/bin/boss-run, skills/boss/tracker.py, skills/boss/boss-jev.py (tracker_add), skills/boss/boss_store.py, skills/boss/policy.py, skills/boss/test_policy.py, skills/boss/bin/boss-alert, skills/boss/bin/boss-tracker, routines/boss_ladder_core.py, skills/hand-to-boss/frontier.py
- Running frontier.py on the issues folder gives exactly: Ready now: none; Claimed: 01; 02 after 01; 03 after 02; 07 after 02; 08 after 03, 07; 05 after 02, 08; 06 after 05, 08; 09 after 05, 08; 04 after 08, 09; 10 after 06; 11 after 04. Confirm from the "Blocked by" lines and frontier.py's parser that this is what it prints, and that the graph has no cycle.

SETTLED, DO NOT REOPEN: the owner decided that the fallback reviewer is Claude Opus in read-only mode. Do not argue for another model. The split into eleven tickets is accepted; do not argue for more or fewer unless a ticket is clearly too big for one working session of about eight boxes.

WHAT TO CHECK
1. Ticket 02, box by box: each box names a command, a file, an exit code, a flag or a test that someone can run and see pass or fail; flag any that is vague, that two readers would build differently, or that cannot be tested hermetically (no real Codex, Claude or GitHub calls). Check its statements about existing code (gh's `pr view --json` fields, flock, O_EXCL, 01's `Result`, `Attempt`, closed reason set, `run_chain` parameters) against the code and ticket 01. Check the round-claiming order (review first; at the end of a run take a lock, re-read the head, claim a number, append attempts, write the output file, post, replace the claimed file) for a race or a state in which a number, a comment and a file disagree.
2. Interfaces owned by 02 and read by later tickets: the round record fields and the values of `kind` and `status`, the attempts log fields, the exit codes of boss_review.py, the `review()` signature that 05 and 10 extend. Flag any contradiction between 02 and a later ticket (03 to 11) about these, or a later ticket that reads a field 02 does not write.
3. Dependencies: a ticket that uses something another ticket introduces without being blocked by it (directly or through a chain), and a dependency claimed but not needed. Check in particular 05 (blocked by 02 and 08), 04 (blocked by 08 and 09), 10 (blocked by 06) and 11 (blocked by 04).
4. The coverage table: for each R-number and for findings 4, 5 and 7, the ticket and box it names exists in that ticket under those first words, and does what the Status column claims. Name any row where the named box does not satisfy the risk at the level claimed, any premortem risk the table skips, and any residual row whose text is not truthful about what remains.
5. Size: flag a ticket among 02 to 11 that is clearly too big for one fresh working session, and say where it would split.
6. The text of tickets 02 to 11 and plan.md contains no host names, IP addresses (other than the documentation address 198.51.100.7), client names, personal e-mail addresses or absolute home-directory paths.

Cite what you read. A citation to a line that does not hold the text you describe is worse than no finding.
