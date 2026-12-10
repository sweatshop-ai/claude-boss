# What our pull request review rounds actually find: a sample of 40 merged PRs

A count of every finding in every review round of 40 merged PRs since 2026-09-25, classified by round, reviewer, fate, origin and impact. It is here to test two suspicions: that reviews slow projects down, and that removing them would be worse. It measures what reviews found. It does not measure what they cost, or what no review would have let through.

## The result in numbers

- **Volume:** 738 findings in 160 rounds across 40 PRs.
- **(a)-class defects:** 33 in all, **18 found by round 1 and 15 in rounds 2+**. By exact round: round 1: 18, round 2: 3, round 3: 5, round 4: 3, round 6: 2, round 7: 1, round 11: 1.
- **Origin of the 15 later (a)s:** 7 in the original code, 1 an incomplete fix, 3 introduced by an earlier fix, 4 unknown. Only the 3 introduced ones would not exist without the review chain.
- **PRs that needed a later round to catch an (a):** 7 of 40 had an (a) in round 2+ that was not introduced by a fix. 12 of 40 had one in round 1.
- **Fix churn grows with the round:** 15% of round 2 findings, 41% of round 3 and 50% of rounds 4+ are in code a previous fix wrote.
- **False positives are few:** 38 of 738 (5%), judged by the author, who is not an independent judge.
- **Half of everything is (d):** 48% is test, docs or style. 67% of Matt's lines are (d), yet Matt's lines hold 17 of the 33 (a)s.

**What this supports.** Later rounds are not empty: rounds 2+ hold 129 of the 205 (a)+(b) findings (27 of those 129 introduced by a fix). Nor are they cheap in substance: from round 4 on, half the findings are about the review chain's own fixes. Rounds 4+ still found 7 (a)s in 52 rounds. The data does not support "remove reviews", and it does not support "more rounds are free". It cannot say whether the cost is worth it, because cost was not measured.

## What was sampled and how

- **Pool:** `prs_rev.json`, 1172 merged PRs since 2026-09-25: 704 with no review entry, 220 with one, 105 with two, 143 with three or more.
- **Draw:** `random.seed(42)`, shuffle each stratum, walk it, take 25 PRs with 3+ entries and 15 with exactly 2. A repo was skipped once it held 40% of a stratum (10 and 6 PRs) or 40% of the sample (16).
- **Repos:** tiroir-clients 9, tiroir-library-mcp 9, tiroir-mail-replies 7, render-doc 6, sheaf 3, claude-boss 3, tt-tiroir 1, company-repo 1, tt_website 1. Largest share 22.5%.
- **Read:** all issue comments, commits and PR bodies (first 500 characters and review-naming lines); `pulls/N/reviews` and inline comments were fetched and were empty for all 40. Review files named in comments were read for mail-replies#50, render-doc#149 and render-doc#154.
- **Definition of a round:** one review pass on one distinct head, numbered in time order, post-merge included. Two reviewers on one head are one round. So round numbers differ from the authors' "Codex review N" and from the count of entries in `rev`.
- **Coding:** 28 small PRs by this agent; the 12 largest by 5 subagents working from one written codebook.

## Aggregates by round

| Group | Findings | Rounds | Per round | Clean rounds | Accepted | False positive | Deferred | Introduced by fix | Incomplete fix | Pre-existing | Origin unknown | a | b | c | d | a count |
|---|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|
| Round 1 | 258 | 40 | 6.5 | 2 | 68% | 6% | 26% | 0% | 0% | 2% | 0% | 7% | 22% | 17% | 53% | 18 |
| Round 2 | 162 | 38 | 4.3 | 5 | 63% | 8% | 29% | 15% | 6% | 1% | 12% | 2% | 31% | 24% | 43% | 3 |
| Round 3 | 98 | 30 | 3.3 | 9 | 58% | 3% | 39% | 41% | 13% | 6% | 8% | 5% | 24% | 27% | 44% | 5 |
| Round 4+ | 220 | 52 | 4.2 | 6 | 46% | 3% | 50% | 50% | 11% | 5% | 12% | 3% | 18% | 31% | 48% | 7 |
| All | 738 | 160 | 4.6 | 22 | 59% | 5% | 36% | 24% | 6% | 3% | 7% | 4% | 23% | 24% | 48% | 33 |

Percentages are of the group's findings. Origin shares not shown are "original".

### The same, with the five largest PRs removed

tiroir-clients #15, #16, #18, #23 and #48 hold 356 of the 738 findings (48%) and 183 of the 220 findings at round 4+.

| Group | Findings | Rounds | Per round | Clean rounds | Accepted | False positive | Deferred | Introduced by fix | Incomplete fix | Pre-existing | Origin unknown | a | b | c | d | a count |
|---|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|
| Round 1, big five removed | 170 | 35 | 4.9 | 2 | 74% | 4% | 22% | 0% | 0% | 2% | 0% | 8% | 24% | 18% | 51% | 13 |
| Round 2, big five removed | 116 | 33 | 3.5 | 5 | 65% | 7% | 28% | 15% | 6% | 2% | 8% | 2% | 34% | 29% | 35% | 2 |
| Round 3, big five removed | 59 | 25 | 2.4 | 9 | 37% | 2% | 61% | 37% | 5% | 10% | 8% | 3% | 24% | 32% | 41% | 2 |
| Round 4+, big five removed | 37 | 25 | 1.5 | 6 | 43% | 3% | 54% | 32% | 11% | 8% | 27% | 11% | 16% | 59% | 14% | 4 |

Median findings per PR: 9. Maximum: 102 (tiroir-clients#18).

### By bug-hunt pass, because Matt often goes first

Round 2 is often the first real bug hunt: Matt's skill reads standards and spec, then Codex or Opus reads for bugs. This table counts only passes by Codex, Opus or another bug-hunting reader.

| Group | Findings | Rounds | Per round | Clean rounds | Accepted | False positive | Deferred | Introduced by fix | Incomplete fix | Pre-existing | Origin unknown | a | b | c | d | a count |
|---|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|
| Matt only, before any bug hunt | 147 | 20 | 7.3 | 0 | 71% | 7% | 21% | 2% | 1% | 1% | 6% | 6% | 16% | 11% | 67% | 9 |
| Bug-hunt pass 1 | 202 | 40 | 5.0 | 4 | 60% | 3% | 37% | 8% | 1% | 4% | 1% | 4% | 29% | 25% | 42% | 9 |
| Bug-hunt pass 2 | 133 | 36 | 3.7 | 8 | 65% | 9% | 26% | 23% | 9% | 1% | 10% | 4% | 30% | 23% | 43% | 5 |
| Bug-hunt pass 3 | 71 | 24 | 3.0 | 6 | 73% | 3% | 24% | 48% | 20% | 3% | 11% | 7% | 27% | 30% | 37% | 5 |
| Bug-hunt pass 4+ | 185 | 40 | 4.6 | 4 | 39% | 4% | 57% | 49% | 10% | 5% | 11% | 3% | 17% | 32% | 48% | 5 |

All 15 later (a)s were found after at least two bug-hunt passes had run, so Matt running first does not explain them away. A Matt-only round after a bug hunt counts its findings under the latest pass and is not counted in that pass's rounds.

## Aggregates by reviewer model

A finding raised by two reviewers counts for each, so the rows sum to more than 738. "Codex" means real Codex only; an "Opus fallback" under a Codex heading counts as Opus. Haiku and unnamed reviewers are "other".

| Group | Findings | Rounds | Per round | Clean rounds | Accepted | False positive | Deferred | Introduced by fix | Incomplete fix | Pre-existing | Origin unknown | a | b | c | d | a count |
|---|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|
| Codex | 112 | 68 | 1.6 | 10 | 75% | 3% | 22% | 10% | 14% | 3% | 4% | 10% | 41% | 40% | 9% | 11 |
| Opus | 186 | 61 | 3.0 | 9 | 67% | 1% | 32% | 31% | 12% | 6% | 9% | 4% | 34% | 42% | 20% | 7 |
| Matt | 445 | 55 | 8.1 | 0 | 53% | 7% | 40% | 26% | 4% | 2% | 7% | 4% | 16% | 13% | 67% | 17 |
| other | 29 | 12 | 2.4 | 3 | 62% | 14% | 24% | 7% | 3% | 0% | 0% | 0% | 28% | 21% | 52% | 0 |

Three things make this table unfit for ranking the models:

- **Order:** Matt mostly goes first, on the rawest code, and Opus mostly stands in when Codex is out of tokens, often at later rounds. Opus's higher introduced-by-fix share goes with that position and says nothing about Opus itself.
- **Itemisation:** Matt's comments list smells one by one; Codex lists few. Per-round volume reflects format as much as yield.
- **Haiku:** thin data, but three of its five P1s in library-mcp#62 were false positives.

## Aggregates by merge stage

| Group | Findings | Rounds | Per round | Clean rounds | Accepted | False positive | Deferred | Introduced by fix | Incomplete fix | Pre-existing | Origin unknown | a | b | c | d | a count |
|---|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|
| pre | 714 | 142 | 5.0 | 15 | 61% | 5% | 34% | 24% | 6% | 3% | 7% | 4% | 23% | 24% | 49% | 31 |
| post | 24 | 18 | 1.3 | 7 | 21% | 8% | 71% | 8% | 4% | 4% | 17% | 8% | 42% | 29% | 21% | 2 |

Post-merge rounds cannot block anything; most of their findings became tickets. They are also the only evidence here of what the pre-merge rounds missed.

## The most serious defects found only at round 2 or later

"Without that round" is a reading of the code path as the comments describe it. Nobody ran the counterfactual.

**In the original code, missed by earlier rounds**

| PR, round | Reviewer | Defect | Without that round |
|---|---|---|---|
| library-mcp#94 R2, post-merge | Codex P1 | `**Password:** x` passes the secret screen; reproduced end to end | It was already applied on a client's box. Round 2 is what surfaced it: a password in bold stays written in the clear in notes, with no known issue open |
| sheaf#16 R7, post-merge | Codex P1 | `ticked()` keeps the old record, so a changed issue answers with the previous assignees | Previous assignees keep owner-only access until the next poll, on a PR meant to fix stale assignees. Origin not established |
| company-repo#553 R3 | Codex P1 | Wrong delimiter or wrong CSV writes empty records and exits 0 | Silent loss of a whole address book on a client merge, with a success exit |
| company-repo#553 R4 | Codex P2 | A populated File As is dropped when a structured name exists | Contact names lost silently, against the stated rule |
| mail-replies#271 R6 | Opus P1 | A refused Tell on a held Plan appends Run it, read as a good Plan | No writer ever comes for that thread. Origin not established |
| mail-replies#271 R6 | Opus P2 | A result already read turns `lost` when the hub is down | A finished session's result is reported lost. Origin not established |
| tiroir-clients#15 R4 | Codex P1 | `password=s3cr3t!` in a box's stderr passes round 1's redaction into a committed report | A secret reaches a tracked file if a failing box prints one. Round 1's fix was not enough |
| tiroir-clients#18 R3 | Matt | Doors with no member appear nowhere in the report | The report omits those doors on every run |
| tiroir-clients#18 R3 | Matt | A door with a request and no tool call drops the request | Wrong "no tool call" line for that connector; reproduced with a real door |
| library-mcp#185 R2 | Opus P2 | A raw newline in a key forges a log line, the caller's words logged | Caller text reaches journald, on the PR meant to stop that. Origin not established; round 1 thought this case covered |

**Introduced by an earlier fix: these would not exist without the chain, but would have shipped without the next round**

| PR, round | Reviewer | Defect | Without that round |
|---|---|---|---|
| tiroir-clients#23 R3 | Matt+Opus | Round 2's rule, run before the cleaner, leaks camelCase keys and tokens; reproduced with seven inputs | Secrets in a committed report |
| library-mcp#159 R3 | Opus P1 | Round 2's 64-character bound splits a long token so its head goes unread | The credential net has a hole the fix opened |
| tiroir-clients#16 R6 | Matt+Opus P1 | Round 5's guard placement: a force-push dropping a commit is silently pushed back | The routine undoes a person's force-push on main |
| tiroir-clients#16 R7 | Opus P1 | Removing the pre-start pull: unimportable code on main ends monitoring with no message | Daily monitoring dies silently, every morning |
| mail-replies#50 R5, post-merge | Opus P2 | A lost create answer plus the round-2 refusal leaves a thread stuck for good | Shipped; ticket #63. The proposal never reaches a sheaf |

## Limitations and what could not be classified

**What the design cannot show**

- **No control group.** The 924 PRs with 0 or 1 review entries are outside the sample, so this says nothing about the defect rate of unreviewed PRs. Whether a defect would have been caught by CI, a test or use later is unknown.
- **Selection.** PRs with more rounds exist because earlier rounds said NO-GO, and they are larger (median additions: 113 at 0-1 pre-merge rounds, 1474 at 6+). Round number is confounded with PR size and risk.
- **Cost was not measured.** The `hours` field is creation to merge. Medians run 0.5 to 1.75 h with no trend across round counts, and some PRs are opened with review work already done (render-doc#154's review chain is on the PR from its first minute), so this field cannot test "reviews are slow". Tokens and elapsed session time are the measures needed.
- **Misses are invisible.** Reviews that passed a defect that surfaced later appear only if a later round found it. Examples of what reviews missed and CI caught: render-doc#154's `settle` rename broke 30 page tests after the review chain; sheaf#16's real test failure came from CI after three Codex rounds.

**How far to trust the labels**

- **"Accepted" is not independent proof.** Authors are agents working to a gate and nearly always accept, sometimes without a reproduction (render-doc#100: "the fix is made for the argument"). The 5% false-positive rate is a floor.
- **Impact is one reader's judgement of a comment's text,** not a test of the defect. No code was run. Literal use of (a) "normal path" puts small things there (tiroir-clients#15 R11, a slug shown instead of a display name) and spec gaps left on purpose (tiroir-clients#23 R1). Those sit mostly in rounds 1 and 2, so removing them would narrow round 1's lead.
- **Six coders, no inter-rater test.** The (a) share of non-(d) findings is 12% for this agent's 28 PRs and 0% to 9% for the subagents' batches (0% for render-doc#94 and tiroir-clients#48). PR mix and coder effect cannot be separated. As a spot check, five subagent lines at round 2+ were read against the source and held. One line was reset by hand, library-mcp#159 R3, from (b) to (a), matching library-mcp#185.
- **Counts depend on itemisation.** Lumped lists became one line for this agent (for example "five lumped") and several lines in subagent batches. The volume and (d) share lean on this. The (a) counts are less exposed.
- **Clustering.** Five PRs hold about half the findings and most of round 4+; 9 of the 40 PRs are tiroir-clients. Percentages at 4+ describe those PRs more than the portfolio. The table without them shows fix churn stays high (32% at 4+) but with only 37 findings.

**What could not be classified or was reconstructed**

- **Origin unknown:** 54 of 738 findings. Mostly lumped smell lists and defects whose lines were not traced. 4 of the later (a)s are in this group.
- **Introduced-by-fix rests on commit messages and comments for most lines;** compare checks were run for a subset. A share of "original-incomplete-fix" is a judgement that a finding is a sibling of an earlier one.
- **Reconstructed rounds:** render-doc#94 rounds 1-2 and mail-replies#255 round 4 come from commit messages, because the review text is not on the PR. library-mcp#62 round 4 was a review of stacked PR #63, counted because its finding was posted on #62. tiroir-clients#18 round 1 names a head that already contains its fixes.
- **Review files not read:** render-doc#130, #175 and #94, and the raw Codex outputs under `/tmp`. Their findings come from the comments.
- **Excluded:** tiroir-clients#53's post-merge Codex P1 and P2 on the Caddy redirect belong to #52, which fell in the same diff range. Reviewers' own extra probes (library-mcp#94's 56-input battery) are not counted as findings. Real-systemd rehearsals and CI results are not reviews.
- **Deferred mixes** real tickets, accepted risks, documented limits and open questions. A deferred item's later fate was not traced.
- **Author severities:** 473 of 738 findings have no stated severity, nearly all Matt's. Reviewer severities are kept as stated, including ones later downgraded.
- **Tool budget:** classification was split across subagents; each was limited to 12 calls, so origin checks were not exhaustive.

## Raw table: one line per finding

Columns: PR, round, stage, reviewer, severity as stated, real, origin, impact, summary. Sorted by PR and round.

| PR | Round | Stage | Model | Severity | Real | Origin | Impact | Summary |
|---|---|---|---|---|---|---|---|---|
| claude-boss#15 | 1 | pre | other | n/s | accepted | original | b | Owner --settings overrides the agent-teams disable |
| claude-boss#20 | 1 | pre | Codex | P1 | accepted | original | a | boss-goal check dies unbound count, kills status line |
| claude-boss#20 | 1 | pre | Codex | P1 | accepted | original | a | First pulse on gh graph is silent |
| claude-boss#20 | 1 | pre | Codex | P1 | accepted | original | b | Unknown label add may 422 |
| claude-boss#20 | 1 | pre | Codex | P1 | accepted | original | a | Claim ignores parent and dependencies |
| claude-boss#20 | 1 | pre | Codex | P2 | accepted | original | b | Cache not keyed by source |
| claude-boss#20 | 1 | pre | Codex | P2 | accepted | original | b | --paginate prints one JSON per page |
| claude-boss#20 | 1 | pre | Codex | P2 | accepted | original | d | One ticket per idle worker prose wrong |
| claude-boss#20 | 1 | pre | Codex | P2 | accepted | original | c | idle[:8] under a span of 12 |
| claude-boss#20 | 2 | pre | Codex | P1 | accepted | original | b | Stale cache used while detached refresh runs |
| claude-boss#20 | 2 | pre | Codex | P2 | accepted | original | b | Failed refresh replaces good cache with stderr |
| claude-boss#20 | 2 | pre | Codex | P2 | accepted | original | c | Blocker identity by number collides across repos |
| claude-boss#20 | 3 | pre | Codex | P1 | deferred | original | b | Cross-repo sub-issue read and labelled in parent's repo |
| claude-boss#20 | 3 | pre | Codex | P2 | deferred | original-incomplete-fix | b | First GitHub read over 3s stays silent |
| claude-boss#22 | 1 | pre | Codex | P2 | accepted | original | c | Median 1e309 parses infinite, int() raises OverflowError |
| claude-boss#22 | 1 | pre | Codex | P2 | accepted | original | c | Empty or unknown cache status passes through |
| claude-boss#22 | 2 | pre | Opus | P1 | accepted | original | c | Deep JSON cache raises RecursionError out of ci_state |
| claude-boss#22 | 2 | pre | Opus | P2 | accepted | original | b | Clock stepped back: future cache freezes refreshes |
| claude-boss#22 | 2 | pre | Opus | P2 | accepted | original | b | Waits negative when run start ahead of clock |
| claude-boss#22 | 2 | pre | Opus | P2 | accepted | original | c | Negative, zero or boolean medians give bad ETAs |
| claude-boss#22 | 2 | pre | Opus | P2 | accepted | original | d | Test coverage of the above missing |
| claude-boss#22 | 3 | pre | Codex | P2 | deferred | introduced | c | Future-dated cache served past STALE_S after rollback |
| library-mcp#143 | 1 | pre | Matt | n/s | accepted | original | c | suppress(OSError) hides failed fsync on successful run |
| library-mcp#143 | 1 | pre | Matt | n/s | accepted | original | d | Repeated open/fsync/close into _sync_folder helper |
| library-mcp#143 | 1 | pre | Matt | n/s | accepted | original | d | Mail test should match each refusal's message |
| library-mcp#145 | 1 | post | Codex | P2 | accepted | original | b | other_stage_processes flags the stage's own cd |
| library-mcp#145 | 1 | post | Codex | P2 | accepted | original | b | Rollback exits 0 after a failed probe |
| library-mcp#145 | 1 | post | Codex | P2 | accepted | original | b | Rerun rewrites restart-left.txt |
| library-mcp#145 | 1 | post | Codex | P2 | accepted | original | b | Apply can back up a PIN tree as OLD |
| library-mcp#148 | 2 | post | Codex | P2 | false positive | original | d | MANIFEST claim rests on verify's wrong JSON level |
| library-mcp#159 | 1 | pre | Matt | n/s | accepted | original | d | Pin hash of nets to the intake copy |
| library-mcp#159 | 2 | pre | Codex | P1 | accepted | original | b | Quadratic URL/address/domain scans, 13-31s per hostile line |
| library-mcp#159 | 3 | pre | Opus | P1 | accepted | original | b | Quadratic -u and eyJ scans, 2-7.5s per line |
| library-mcp#159 | 3 | pre | Opus | P1 | accepted | introduced | a | 64-char local-part bound splits token; credential head unread |
| library-mcp#159 | 4 | pre | Opus | P3 | deferred | introduced | c | eyJ body over 2048 chars passes prefix net |
| library-mcp#163 | 1 | pre | Opus | P3 | accepted | original | c | New file must be written first in apply |
| library-mcp#163 | 1 | pre | Opus | P3 | accepted | original | c | Died write leftover not removed on rollback |
| library-mcp#163 | 1 | pre | Opus | P3 | deferred | original | c | Rerun of finished rollback restarts the units |
| library-mcp#163 | 3 | post | Codex | P2 | deferred | original | c | Second apply/rollback from same folder passes preflight |
| library-mcp#163 | 3 | post | Codex | P3 | deferred | unknown | c | .new.<pid> leftovers remain |
| library-mcp#185 | 1 | pre | Opus | P2 | accepted | original | a | Caller-chosen dict key reaches the journald log |
| library-mcp#185 | 1 | pre | Opus | P3 | deferred | original | d | P3s outside #178, count not stated |
| library-mcp#185 | 2 | pre | Opus | P2 | accepted | unknown | a | Raw newline key forges a log line's words |
| library-mcp#185 | 2 | pre | Opus | P3 | accepted | introduced | c | Key equal to mcp field name kept |
| library-mcp#185 | 4 | pre | Opus | P3 | deferred | introduced | d | Tests-only P3s on fixed line, count unstated |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | c | PAGE_KEY.match accepts key with trailing newline |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | d | Stale and dangling comments |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | d | Production assert in page_text |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | d | Missing None return annotations, banner style |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | d | Dead fields on Placeholder and Inline |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | d | Unused parameters in test_page_repo |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | d | Test helpers duplicated, local imports |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | d | Id message repeated in page_hooks |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | d | Lang, KINDS, DOUBTS restated |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | d | Repeated type, per-call regex, shadowed builtin |
| library-mcp#58 | 1 | pre | Matt | n/s | deferred | original | d | _split duplicates page_write._split_page_file |
| library-mcp#58 | 1 | pre | Matt | n/s | false positive | original | d | lang_optional and staging_trailer speculative generality |
| library-mcp#58 | 1 | pre | Matt | n/s | deferred | original | d | Feature envy in _is_ours and commit |
| library-mcp#58 | 1 | pre | Matt | n/s | deferred | original | d | Shadowed token, overloaded kind, clumps, primitives |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | b | Brace in plain field makes words vanish |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | b | Non-string text field gives no segment or error |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | a | apply with mapper leaves featured_spaces unmapped |
| library-mcp#58 | 1 | pre | Matt | n/s | false positive | original | c | copy_of_en_counts skips heading equal to title |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | c | Markdown character in English allowed |
| library-mcp#58 | 1 | pre | Matt | n/s | deferred | original | c | gallery marked fixed, spec says mapped |
| library-mcp#58 | 1 | pre | Matt | n/s | accepted | original | b | body_is_empty treats any text equal to title |
| library-mcp#58 | 1 | pre | Matt | n/s | false positive | original | c | commit refuses unchanged file in multi-file edit |
| library-mcp#58 | 1 | pre | Matt | n/s | false positive | original | d | Public extras unused in this PR |
| library-mcp#58 | 1 | pre | Matt | n/s | false positive | original | c | Hook raising PageWriteRefused loses its message |
| library-mcp#58 | 2 | pre | Codex | P1 | accepted | original | c | _is_ours lets deleting or replacing commit pass |
| library-mcp#58 | 2 | pre | Codex | P1 | accepted | original | b | Push uses mutable HEAD, not validated sha |
| library-mcp#58 | 2 | pre | Codex | P1 | accepted | original | c | French or Dutch multi-file commit may hold en.md |
| library-mcp#58 | 2 | pre | Codex | P1 | accepted | original | c | Hook files iterated twice without a snapshot |
| library-mcp#58 | 2 | pre | Codex | P2 | accepted | introduced | c | Link object without title or url accepted |
| library-mcp#62 | 1 | pre | other | n/s | accepted | original | b | keep_links accepted items the call never met |
| library-mcp#62 | 1 | pre | other | n/s | accepted | original | b | Hook not told when composed h1 moves |
| library-mcp#62 | 1 | pre | other | n/s | accepted | original | d | Put-back message does not name keys restored |
| library-mcp#62 | 1 | pre | other | n/s | accepted | original | d | Comment on CommitShape.revisionless unclear |
| library-mcp#62 | 2 | pre | other | P1 | accepted | original | b | Revision lookup reads only newest 100 revisions |
| library-mcp#62 | 2 | pre | other | P1 | false positive | original | c | Hook can change en.md during a fill |
| library-mcp#62 | 2 | pre | other | P1 | false positive | original | c | CRLF header mishandled by header_with and set_file |
| library-mcp#62 | 2 | pre | other | P1 | accepted | original | c | CRLF body line loses its CR when replaced |
| library-mcp#62 | 2 | pre | Matt | n/s | accepted | original | d | Runbook wrong about hooks key in answers |
| library-mcp#62 | 2 | pre | Matt | n/s | accepted | original | d | Docs still say one tool writes |
| library-mcp#62 | 2 | pre | Matt | n/s | accepted | original | d | Docs say fill sends only content |
| library-mcp#62 | 2 | pre | Matt | n/s | accepted | original | d | Orphan comments in page_write |
| library-mcp#62 | 2 | pre | Matt | n/s | deferred | original | d | Smells: duplication, switches, envy, clumps, names |
| library-mcp#62 | 2 | pre | Matt | n/s | accepted | original | b | English page not checked against en.md url |
| library-mcp#62 | 2 | pre | Matt | n/s | deferred | original | c | page_text omits becomes and become fields |
| library-mcp#62 | 2 | pre | Matt | n/s | false positive | original | c | No named post-write file check |
| library-mcp#62 | 2 | pre | Matt | n/s | accepted | original | d | First-fill decision recorded nowhere |
| library-mcp#62 | 2 | pre | Matt | n/s | false positive | original | d | revisionless and Staging-modified have no shape |
| library-mcp#62 | 2 | pre | Matt | n/s | deferred | original | c | Staging-keys makes restore refuse title fills |
| library-mcp#62 | 2 | pre | Matt | n/s | false positive | original | d | base token in page_text beyond design |
| library-mcp#62 | 2 | pre | Matt | n/s | accepted | original | b | Fill drops translation equal to shell h1 from hook |
| library-mcp#62 | 2 | pre | Matt+other | n/s | accepted | original | b | Empty-diff write posts to site without commit |
| library-mcp#62 | 2 | pre | Matt | n/s | deferred | original | c | Q6 rule 2 matches whole lines only |
| library-mcp#62 | 2 | pre | Matt | n/s | false positive | original | c | Mapper used in fr and nl set against design |
| library-mcp#62 | 2 | pre | other | n/s | deferred | original | b | Put-back re-fires Polylang copy to other languages |
| library-mcp#62 | 2 | pre | other | n/s | accepted | original | c | Fill never checks every text reached payload |
| library-mcp#62 | 2 | pre | other | n/s | accepted | original-incomplete-fix | d | Slug refusal does not say slug stays changed |
| library-mcp#62 | 3 | pre | other | P1 | false positive | introduced | c | English page check compares by path only |
| library-mcp#62 | 4 | pre | other | n/s | accepted | original | b | Fill leaves English address on empty-title link |
| library-mcp#62 | 4 | pre | other | n/s | false positive | original | d | page_write answer always carries empty hooks |
| library-mcp#94 | 1 | pre | Codex | P1 | accepted | original | a | Password in curly single quotes passes the screen |
| library-mcp#94 | 1 | pre | Codex | P2 | deferred | original | b | Quoted phrase with year refused as credential |
| library-mcp#94 | 1 | pre | Codex | P2 | deferred | original | b | Unquoted plain word password accepted |
| library-mcp#94 | 1 | pre | Codex | P3 | deferred | original | c | JWT with empty signature segment refused |
| library-mcp#94 | 2 | post | Codex | P1 | deferred | original | a | **Password:** x accepted, written in clear |
| library-mcp#94 | 2 | post | Codex | P1 | deferred | original | b | Apostrophe inside quoted password defeats the screen |
| library-mcp#94 | 2 | post | Codex | P1 | deferred | original | b | NBSP or fullwidth colon defeats the screen |
| library-mcp#94 | 2 | post | Codex | P1 | false positive | original | c | Refused note text logged at DEBUG |
| library-mcp#94 | 2 | post | Codex | P2 | deferred | unknown | b | Unpaired quote runs on, refuses a clean sentence |
| mail-replies#155 | 1 | pre | Matt | P3 | accepted | original | b | PATCH landed, Status failed: Done never set |
| mail-replies#155 | 2 | pre | Opus | P3 | deferred | introduced | c | Person's same-reason close gets our Done Status |
| mail-replies#155 | 2 | pre | Opus | P3 | deferred | pre-existing | c | Deleted issue raises RecordError, dossier held |
| mail-replies#255 | 1 | pre | Matt | n/s | accepted | original | b | Plan missing at the tick not a reason |
| mail-replies#255 | 1 | pre | Matt | n/s | accepted | original | b | One failing signal holds back the others |
| mail-replies#255 | 1 | pre | Matt | n/s | accepted | original | a | Mail sheaf copy not marked data in prompt |
| mail-replies#255 | 2 | pre | Opus | HIGH | accepted | original | b | Don't run ticked after Run it stays invisible |
| mail-replies#255 | 2 | pre | Opus | MEDIUM | accepted | original | c | Session can delete Starter's sections after tick |
| mail-replies#255 | 2 | pre | Opus | MEDIUM | accepted | original | b | No Plan re-check at noted/starting |
| mail-replies#255 | 2 | pre | Opus | MEDIUM | accepted | original | b | Unknown sha raises on every pass |
| mail-replies#255 | 2 | pre | Opus | MEDIUM | accepted | original | b | Thread stuck at starting holds later ticks |
| mail-replies#255 | 2 | pre | Opus | LOW | deferred | original | c | Comment regex same as record routine's |
| mail-replies#255 | 2 | pre | Opus | LOW | accepted | original | d | Test case -x.md removed |
| mail-replies#255 | 2 | pre | Opus | LOW | accepted | original | c | head in now matched on raw lines |
| mail-replies#255 | 2 | pre | Opus | LOW | accepted | original | c | Reader can block; needs O_NONBLOCK, bounded read |
| mail-replies#255 | 3 | pre | Opus | n/s | accepted | introduced | b | Releasing tick at starting starts second Plan run |
| mail-replies#255 | 3 | pre | Opus | n/s | accepted | introduced | b | Re-read at start writes refusal during running run |
| mail-replies#255 | 3 | pre | Opus | n/s | accepted | unknown | b | Run it can start beside unfinished Plan writer |
| mail-replies#255 | 3 | pre | Opus | n/s | accepted | introduced | c | Released tick refused after the later run |
| mail-replies#255 | 4 | pre | Opus | n/s | accepted | unknown | b | Run that may have started must ask systemd |
| mail-replies#255 | 4 | pre | Opus | n/s | accepted | unknown | b | A ticked Run it must count |
| mail-replies#255 | 4 | pre | Opus | n/s | accepted | unknown | c | Held tick replaced only by a newer one |
| mail-replies#255 | 5 | pre | Opus | n/s | accepted | introduced | c | Retry mark set during retried start; second run possible |
| mail-replies#255 | 5 | pre | Opus | LOW | accepted | introduced | c | systemd errors not a StarterError |
| mail-replies#255 | 5 | pre | Opus | LOW | deferred | unknown | c | L1/L2 left, no invariant broken (two, unnamed) |
| mail-replies#255 | 6 | pre | Opus | MEDIUM | deferred | introduced | c | Retry set with old ExecStartPre status |
| mail-replies#255 | 6 | pre | Opus | LOW | deferred | introduced | c | Failed start after an InvocationID |
| mail-replies#269 | 1 | pre | Matt | n/s | accepted | original | d | Spec's list of other client readers missing |
| mail-replies#269 | 1 | pre | Matt | nit | deferred | original | d | Pin's commit hash not enforced |
| mail-replies#269 | 1 | pre | Matt | n/s | accepted | original | a | Plan goes under row slug, not sheaf folder |
| mail-replies#269 | 1 | pre | Matt | n/s | accepted | original | d | Constants repeated from sheaves without a pin |
| mail-replies#269 | 1 | pre | Matt | n/s | deferred | original | d | Duplicated helpers and shape in tests |
| mail-replies#269 | 1 | pre | Matt | n/s | deferred | original | d | plan_client None hides two meanings |
| mail-replies#269 | 1 | pre | Matt | n/s | deferred | original | d | plan_client envies sheaves, tests call privates |
| mail-replies#269 | 1 | pre | Matt | n/s | deferred | original | d | Stubs, unused outcome parameter, vague test name |
| mail-replies#269 | 2 | pre | Opus | P2 | accepted | original | b | Held Plan stuck after move to unsure |
| mail-replies#269 | 2 | pre | Opus | P2 | deferred | original | b | Issue path lag makes Plan under old client |
| mail-replies#269 | 2 | pre | Opus | P2 | accepted | original | d | hold() assertion proves nothing at cap 10 |
| mail-replies#269 | 2 | pre | Opus | P2 | accepted | original | d | No test for held-then-moved thread |
| mail-replies#269 | 2 | pre | Opus | n/s | deferred | original | d | credential-shape never tested alone after placeholder |
| mail-replies#269 | 2 | pre | Opus | n/s | deferred | original | d | No-record row missing from order pairs |
| mail-replies#271 | 1 | pre | Codex | P1 | accepted | original | d | Fake of Sessions.start lacks plan |
| mail-replies#271 | 1 | pre | Codex+Matt | P2 | accepted | original | a | Failed read of open closes it, result lost |
| mail-replies#271 | 1 | pre | Matt | n/s | accepted | original | b | Sweep in start can close item in flight |
| mail-replies#271 | 1 | pre | Matt | n/s | accepted | original | b | Stop James hides lost and not-closed |
| mail-replies#271 | 1 | pre | Matt | n/s | accepted | original | b | Plan writer ending on door gets no word |
| mail-replies#271 | 1 | pre | Matt | n/s | accepted | original | b | Start's failed close not said on Plan |
| mail-replies#271 | 1 | pre | Matt | n/s | deferred | original | c | swept=True while Plan's folder stays |
| mail-replies#271 | 1 | pre | Matt | n/s | accepted | original | d | _say writes section without kept digest |
| mail-replies#271 | 1 | pre | Matt | n/s | accepted | original | d | any_active cites wrong ADR |
| mail-replies#271 | 1 | pre | Matt | n/s | accepted | original | d | AGENTS.md line still says folders removed |
| mail-replies#271 | 1 | pre | Matt | n/s | false positive | original | b | Tell's drop goes on transient failure |
| mail-replies#271 | 1 | pre | Matt | n/s | accepted | original | d | Smells: SAID beside ENDED, repeated parsing |
| mail-replies#271 | 2 | pre | Codex | P2 | accepted | unknown | b | Unfinished close under floor dropped, item retried |
| mail-replies#271 | 4 | pre | Codex | P2 | accepted | original | c | Tick handled before reset; crash leaves units failed |
| mail-replies#271 | 4 | pre | Codex | P2 | accepted | original-incomplete-fix | b | Stop James reads stopped over closed open |
| mail-replies#271 | 5 | pre | Codex | P2 | accepted | unknown | b | Already-running session marked fresh; result lost |
| mail-replies#271 | 5 | pre | Codex | P2 | accepted | original | c | Failed reset of session-doors leaves no trace |
| mail-replies#271 | 6 | pre | Opus | P1 | accepted | unknown | a | Refused Tell on held Plan appends Run it |
| mail-replies#271 | 6 | pre | Opus | P2 | accepted | unknown | a | Read result turns lost when hub down |
| mail-replies#271 | 6 | pre | Opus | P2 | accepted | unknown | c | Lone surrogate in Tell raises every pass |
| mail-replies#271 | 6 | pre | Opus | P2 | deferred | pre-existing | c | DoorError and RecordError escape Queue.run |
| mail-replies#271 | 6 | pre | Opus | P2 | deferred | pre-existing | c | Writer ended before started save starts again |
| mail-replies#50 | 1 | pre | Matt+Opus | P1 | accepted | original | b | Issue opened, create failed, drop reads missing file |
| mail-replies#50 | 1 | pre | Matt+Opus | P2 | accepted | original | b | Pointer never retried after a DoorError |
| mail-replies#50 | 1 | pre | Opus | P2 | accepted | original | c | Retried create keeps old sheaf's hash |
| mail-replies#50 | 1 | pre | Opus | P2 | deferred | original | b | Comments do not follow to proposed sheaf |
| mail-replies#50 | 1 | pre | Matt | n/s | accepted | original | d | Rename, long line, comment, README wrap, helper (five lumped) |
| mail-replies#50 | 2 | pre | Opus | P2 | accepted | unknown | b | Lost proposed answer opens second issue |
| mail-replies#50 | 2 | pre | Opus | P2 | accepted | unknown | b | Open issue reused from stale registry |
| mail-replies#50 | 2 | pre | Opus | P2 | accepted | original-incomplete-fix | b | Refused pointer lost when new mail arrives |
| mail-replies#50 | 2 | pre | Opus | note | deferred | unknown | b | Answered elsewhere: open issue no sheaf names |
| mail-replies#50 | 3 | pre | Opus | P2 | accepted | pre-existing | b | New round reuses issue a person closed |
| mail-replies#50 | 3 | pre | Opus | P2 low | accepted | introduced | c | _issue_of reads front matter looser than hub |
| mail-replies#50 | 3 | pre | Opus | note | accepted | unknown | d | README says pending sheaf has no issue line |
| mail-replies#50 | 3 | pre | Opus | note | deferred | pre-existing | d | README Output omits exit 4 |
| mail-replies#50 | 4 | pre | Opus | P3 | deferred | introduced | c | _issue_of: front matter with no closing line |
| mail-replies#50 | 4 | pre | Opus | P3 | deferred | introduced | c | _issue_of: quoted value with trailing text |
| mail-replies#50 | 4 | pre | Opus | P3 | deferred | introduced | c | _issue_of: flow-list value |
| mail-replies#50 | 5 | post | Opus | P2 | deferred | introduced | b | Lost create answer leaves thread stuck at proposed |
| mail-replies#50 | 5 | post | Opus | P3 | deferred | unknown | c | Old-format entry meets same permanent Refused |
| mail-replies#50 | 5 | post | Opus | P3 | deferred | pre-existing | c | Issue closed by person before proposed reused closed |
| mail-replies#57 | 2 | post | Codex | P1 | deferred | original | d | Handoff re-upload checked only SHA256SUMS, not files |
| mail-replies#57 | 2 | post | Codex | P2 | deferred | original | c | RESULT written into checksummed MANIFEST on the box |
| mail-replies#71 | 1 | pre | Matt | n/s | accepted | original | d | AGENTS.md module map missing the new nets module |
| mail-replies#71 | 1 | pre | Matt | n/s | accepted | original | d | README wrap for the nets section |
| mail-replies#71 | 1 | pre | Matt | n/s | accepted | original | d | Pin the code hash to the door's copy |
| render-doc#100 | 1 | pre | Codex | P2 | accepted | original | c | page_of cache keyed by i not (i,html) |
| render-doc#130 | 1 | pre | Matt | n/s | accepted | original | d | Local spec note missing in refactor |
| render-doc#130 | 1 | pre | Matt | n/s | accepted | original | d | Typed check for skill result |
| render-doc#130 | 1 | pre | Matt | n/s | accepted | original | d | Product wording not pinned against detect table |
| render-doc#130 | 2 | pre | Opus | n/s | accepted | unknown | d | Two docstrings wrong after refactor |
| render-doc#149 | 1 | pre | Matt | n/s | accepted | original | d | Lookup through class and plainer tests, judgement calls |
| render-doc#149 | 1 | pre | Opus | n/s | accepted | original | c | Last-used stamp did not re-check the token row |
| render-doc#149 | 1 | pre | Opus | n/s | deferred | pre-existing | c | sheaf token list crashes on row without display |
| render-doc#154 | 1 | pre | Matt | n/s | accepted | original | d | Long line, repeated selectors, names, duplicated helper (five lumped) |
| render-doc#154 | 1 | pre | Matt | n/s | accepted | original | b | mouseDown can stick after mouseup outside page |
| render-doc#154 | 1 | pre | Matt | n/s | accepted | original | a | Collapse hides the button under the thumb |
| render-doc#154 | 1 | pre | Matt | n/s | accepted | original | b | Button placed below the visible foot |
| render-doc#154 | 1 | pre | Matt | n/s | accepted | original | d | Cell refusal untested |
| render-doc#154 | 1 | pre | Matt | n/s | accepted | original | d | SPEC says nothing changes; keyboard is affected |
| render-doc#154 | 1 | pre | Matt | n/s | deferred | original | c | Larger touch target, phone's own menu not done |
| render-doc#154 | 2 | pre | Codex | P2 | accepted | original | c | Late selectionchange rebuilds button over open form |
| render-doc#154 | 2 | pre | Codex | P2 | accepted | introduced | b | Cancelled tap leaves the button for good |
| render-doc#154 | 2 | pre | Codex | P2 | deferred | pre-existing | c | Select All outside main gets no button |
| render-doc#154 | 3 | post | Opus | P2 | deferred | original-incomplete-fix | b | Tap that never lands: stale button comments old passage |
| render-doc#175 | 1 | pre | Matt+Codex | P2 | accepted | original | b | Hub-stopped line latched on upgrade restart too |
| render-doc#175 | 1 | pre | Matt+Codex | P2 | accepted | original | d | Fixture may stop hub before index stream opens |
| render-doc#175 | 1 | pre | Matt | n/s | accepted | original | d | Test 3 writes its comment after the start |
| render-doc#175 | 1 | pre | Matt | n/s | accepted | original | d | ROW placement, note() rename, SPEC sentences |
| render-doc#175 | 2 | pre | Matt | n/s | accepted | unknown | d | Wording point in ticket text |
| render-doc#175 | 2 | pre | Matt | n/s | deferred | original | d | IndexTab repeats Tab of conftest |
| render-doc#94 | 1 | pre | Matt | n/s | accepted | original | d | SPEC 18 Handler row missing the pin |
| render-doc#94 | 1 | pre | Matt | n/s | accepted | original | d | Refused-pin page test flaky under load |
| render-doc#94 | 1 | pre | Matt | n/s | deferred | original | b | Kept reply unreachable when hub port changed |
| render-doc#94 | 1 | pre | Matt | n/s | accepted | original | d | Spec wordings not matching the code |
| render-doc#94 | 1 | pre | Matt | n/s | accepted | original | b | Open page ignored other page's send state |
| render-doc#94 | 1 | pre | Matt | n/s | accepted | pre-existing | b | Edited earlier block kept typed line, wrong note |
| render-doc#94 | 1 | pre | Matt | n/s | accepted | original | d | Standards smells fixed in merge and page code |
| render-doc#94 | 1 | pre | Matt | n/s | deferred | original | d | Smells left: closures, tuples, own/mine, max+1 |
| render-doc#94 | 1 | pre | Matt | n/s | false positive | original | d | Bounded-dict loops in live.py need a helper |
| render-doc#94 | 1 | pre | Matt | n/s | accepted | original | d | No test of reply, Ask, Tell after restart |
| render-doc#94 | 2 | pre | Matt | n/s | accepted | unknown | d | SPEC 18 Page row omits new page tests |
| render-doc#94 | 2 | pre | Matt | n/s | accepted | original | d | Stale SPEC 7.3 clause on put-back edits |
| render-doc#94 | 2 | pre | Matt | n/s | accepted | original | d | SPEC 18 Merge row omits disk pin behaviour |
| render-doc#94 | 2 | pre | Matt | n/s | accepted | original | d | GLOSSARY lacks an entry for Pin |
| render-doc#94 | 2 | pre | Matt | n/s | deferred | introduced | d | _Row.how clashes with plan modes |
| render-doc#94 | 3 | pre | Matt | LOW | deferred | original | d | Two SPEC table rows lack ticket cite |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | original | d | mine and span change meaning in _own_merge |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | introduced | d | Local said sits beside _said() |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | introduced | d | _Step.at is index, at elsewhere is time |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | introduced | d | KINDS.own clashes with other own meanings |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | original | d | keptSend and keptSendButtons send nothing |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | introduced | d | Code says keeping where GLOSSARY says Pin |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | original | d | Test says keep its version, row says pin |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | original | d | _PINS folder name beside count constants |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | original | d | BOTH_NOTE concatenation repeated three times |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | introduced | d | _rows called with _said lists twice |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | unknown | d | Trailing-newline fix written twice in statement |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | introduced | d | Test writes second_page out again |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | original | d | PINS constants repeat two-constant pattern |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | introduced | d | _Step built and unpacked by position |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | introduced | d | _apply_one takes any keyword, only _span used |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | introduced | d | kindOf falls back for unwritten kind |
| render-doc#94 | 3 | pre | Matt+Opus | P3 | deferred | introduced | b | Other open pages flash unsent line during send |
| render-doc#94 | 3 | pre | Matt | n/s | deferred | pre-existing | c | Typed line plus split: file deletes before, doubled |
| render-doc#94 | 3 | pre | Opus | P3 | deferred | pre-existing | c | Three-line split, middle deleted: last line twice |
| render-doc#94 | 3 | pre | Opus | P3 | deferred | pre-existing | c | File changes typed line: both kept, no note |
| render-doc#94 | 3 | pre | Opus | n/s | deferred | unknown | c | Agent comment on dropped split line moves, not orphaned |
| sheaf#145 | 1 | pre | Opus | P1 | accepted | original | d | Climbing-project test passes against raw-path mutant |
| sheaf#145 | 1 | pre | Opus | P2 | accepted | original | d | Non-UUID test red only through ValueError side effect |
| sheaf#145 | 1 | pre | Opus | P2 | accepted | original | d | Link comment credits O_NOFOLLOW instead of O_EXCL |
| sheaf#145 | 1 | pre | Opus | P3 | deferred | original | d | SimpleNamespace imported locally inside functions |
| sheaf#145 | 2 | pre | Opus | P1 | accepted | original-incomplete-fix | d | Climbing test still vacuous, work_dir does not exist |
| sheaf#16 | 1 | pre | Matt | n/s | accepted | original | a | Multi-line flow mapping visibility read as open |
| sheaf#16 | 1 | pre | Matt | n/s | accepted | original | b | List's owners not the file's current owners |
| sheaf#16 | 2 | pre | Codex | P2 | accepted | original | b | Deleted file after poll loses assignees for status |
| sheaf#16 | 2 | pre | Codex | P2 | accepted | introduced | b | Shown owner follows config order, not issue's first |
| sheaf#16 | 2 | pre | Codex | P2 | accepted | introduced | b | Plain-key check reads value; title containing owner closes |
| sheaf#16 | 3 | pre | Codex | P2 | accepted | original | c | Nested lines under skipped plain key fail closed |
| sheaf#16 | 3 | pre | Codex | P2 | accepted | original | b | Issue owner/repo compared case-sensitively |
| sheaf#16 | 4 | pre | Codex | P2 | accepted | original-incomplete-fix | c | Unindented list under skipped key fails closed |
| sheaf#16 | 7 | post | Codex | P1 | deferred | unknown | a | ticked() keeps old record; previous issue's assignees answer |
| sheaf#59 | 1 | pre | Opus | P2 | accepted | original | b | No box configured: junk sessions lines and false rows |
| sheaf#59 | 1 | pre | Opus | P2 | accepted | original | b | Stop James 500 after Tells deleted, no Stop dropped |
| sheaf#59 | 1 | pre | Opus | P3 | accepted | original | b | Id never in copy waits forever, no not-recorded row |
| sheaf#59 | 1 | pre | Opus | P3 | accepted | original | c | Pending map without lock, narrow stale-session race |
| sheaf#59 | 1 | pre | Opus | P3 | accepted | original | c | Stop reply trusts drop's sheaf field, no confinement |
| sheaf#59 | 1 | pre | Opus | P3 | accepted | original | c | FIFO drop file blocks the tick's request thread |
| sheaf#59 | 1 | pre | Opus | P3 | deferred | original | c | Session recorded with no visibility re-check under lock |
| sheaf#59 | 1 | pre | Opus | P3 | deferred | original | c | No-op resolve or update counts as a write |
| sheaf#59 | 1 | pre | Opus | P3 | accepted | original | d | SPEC says token name, code uses display name |
| sheaf#59 | 1 | pre | Opus | P3 | accepted | original | d | Commit-author test is vacuous |
| sheaf#59 | 1 | pre | Opus | P3 | accepted | original | d | No test for id from another project's folder |
| sheaf#59 | 1 | pre | Opus | P3 | accepted | original | d | Stop test never exercises the project filter |
| sheaf#59 | 1 | pre | Opus | P3 | accepted | original | d | No test for member None or failing reply |
| sheaf#59 | 1 | pre | Opus | n/s | deferred | original | b | Stale header could make an older session live |
| sheaf#59 | 1 | pre | Opus | n/s | deferred | original | c | STOPPED reply false if supervisor types before deleting |
| sheaf#59 | 2 | pre | Opus | P2 | accepted | introduced | b | First-pending rule makes older session live over newer |
| sheaf#59 | 2 | pre | Opus | P3 | accepted | original-incomplete-fix | b | 300 s clock restarts, repeat writer never reported |
| sheaf#59 | 2 | pre | Opus | P3 | accepted | introduced | d | SPEC retry sentence does not match same-sheaf behaviour |
| sheaf#59 | 2 | pre | Opus | P3 | accepted | introduced | d | Foreign-sheaf test passes by construction |
| sheaf#59 | 2 | pre | Opus | P3 | accepted | introduced | d | Failing-reply test asserts only said not written |
| sheaf#59 | 2 | pre | Opus | P3 | accepted | introduced | b | Project guard uses ticked root, closes threads silently |
| sheaf#59 | 2 | pre | Opus | P3 | deferred | introduced | d | Except in _of_project is dead code |
| sheaf#59 | 2 | pre | Opus | P3 | accepted | original-incomplete-fix | c | RecursionError from drop file still aborts Stop James |
| sheaf#59 | 2 | pre | Opus | P3 | accepted | original-incomplete-fix | c | Stop reply still has no may_open check |
| sheaf#59 | 2 | pre | Opus | P3 | accepted | introduced | c | Concurrent age-outs write duplicate not-recorded row |
| sheaf#59 | 3 | pre | Opus | P2 | accepted | introduced | b | Unrewritable sessions list writes row on every call |
| sheaf#59 | 3 | pre | Opus | P3 | accepted | original | c | One bad waiting entry blocks other sheaves' recording |
| sheaf#59 | 3 | pre | Opus | P3 | deferred | introduced | d | _latest guard under file lock has no test |
| sheaf#59 | 3 | pre | Opus | P3 | deferred | introduced | c | _session_seqs map never shrinks |
| sheaf#59 | 3 | pre | Opus | P3 | deferred | original | c | Waiting entry stays if James makes no later call |
| sheaf#59 | 3 | pre | Opus | P3 | deferred | introduced | d | SPEC first-write wording is loose |
| sheaf#59 | 3 | pre | Opus | P3 | deferred | introduced | c | Stop reply checks visibility outside the file lock |
| sheaf#59 | 4 | pre | Opus | P3 | deferred | original | c | Post-rewrite failure loses session-recorded row |
| company-repo#553 | 1 | pre | Matt | n/s | accepted | original | d | README omits accent stripping in name compare |
| company-repo#553 | 1 | pre | Matt | n/s | deferred | original | d | Smells: plain dicts, long main, hard-coded 2 |
| company-repo#553 | 1 | pre | Matt | n/s | deferred | original | b | No professionista type; no P.IVA match on Google |
| company-repo#553 | 1 | pre | Matt | n/s | deferred | original | c | Keyless ids depend on row order |
| company-repo#553 | 2 | pre | Codex | P1 | accepted | original | b | 0039 stripped unchecked; can falsely merge personal records |
| company-repo#553 | 2 | pre | Codex | P2 | accepted | original | c | Underscores kept in name normalisation |
| company-repo#553 | 2 | pre | Codex | P2 | accepted | original | c | Record files not forced 0600 under umask |
| company-repo#553 | 3 | pre | Codex | P1 | accepted | original | a | Wrong CSV/delimiter: silent total data loss, exit 0 |
| company-repo#553 | 3 | pre | Codex | P1 | accepted | original | b | IT-prefixed placeholder VAT emitted as value |
| company-repo#553 | 3 | pre | Codex | P2 | accepted | original | b | Nameless rows defeat shared-key safety threshold |
| company-repo#553 | 3 | pre | Codex | P2 | accepted | original | b | Imported values stay active Markdown/HTML |
| company-repo#553 | 4 | pre | Codex | P1 | accepted | original-incomplete-fix | c | Headerless one-row CSV skips the guard |
| company-repo#553 | 4 | pre | Codex | P2 | accepted | original | a | Populated File As discarded when structured name exists |
| company-repo#553 | 5 | pre | Codex | P2 | deferred | original-incomplete-fix | c | File As differing only in order still dropped |
| tiroir-clients#15 | 1 | pre | Matt | n/s | accepted | original | b | Non-JSON answer or hung ssh gives no report |
| tiroir-clients#15 | 1 | pre | Matt | n/s | accepted | original | c | Flag line repeats key, dict parse loses flags |
| tiroir-clients#15 | 1 | pre | Matt | n/s | deferred | original | d | Report bodies keep raw registry-diff identifiers |
| tiroir-clients#15 | 1 | pre | Matt | n/s | false positive | original | c | Bang case flagged as a registry difference |
| tiroir-clients#15 | 1 | pre | Matt | n/s | deferred | original | a | All well shown with six sections uncollected |
| tiroir-clients#15 | 1 | pre | Matt | n/s | accepted | original | d | Advice text does not name Sweatshop operator |
| tiroir-clients#15 | 1 | pre | Matt | n/s | accepted | original | a | Box stderr reaches a committed report unchecked |
| tiroir-clients#15 | 1 | pre | Matt | n/s | accepted | original | d | Key registry-difference breaks underscore naming |
| tiroir-clients#15 | 1 | pre | Matt | n/s | accepted | original | d | status.py mixes rendering, CLI and clock |
| tiroir-clients#15 | 1 | pre | Matt | n/s | accepted | original | d | Docstrings stale after the prefactor |
| tiroir-clients#15 | 1 | pre | Matt | n/s | accepted | original | d | Test style pins implementation details |
| tiroir-clients#15 | 1 | pre | Matt | n/s | accepted | original | d | Duplicated test helpers, shadowing SECTIONS, helpers mid-file |
| tiroir-clients#15 | 1 | pre | Matt | n/s | accepted | original | d | Facts list duplicated in two renderers |
| tiroir-clients#15 | 1 | pre | Matt | n/s | false positive | original | d | DIFF_WORDS re-keys diff.py markers, repeated switch |
| tiroir-clients#15 | 1 | pre | Matt | n/s | accepted | original | d | Mysterious names, collect vs collection and others |
| tiroir-clients#15 | 2 | pre | Codex | P2 | accepted | original | c | Unchecked device name writes outside report directory |
| tiroir-clients#15 | 2 | pre | Codex | P2 | accepted | original | b | ssh spawn failure gives a traceback |
| tiroir-clients#15 | 3 | pre | Codex | P2 | accepted | original-incomplete-fix | c | Trailing newline passes device-name regex |
| tiroir-clients#15 | 4 | pre | Codex | P1 | accepted | original-incomplete-fix | a | Short secret in stderr bypasses redaction into report |
| tiroir-clients#15 | 5 | pre | Codex | P2 | false positive | original | d | Snapshot mode skips devices.yaml check |
| tiroir-clients#15 | 6 | pre | Codex | P2 | accepted | original | c | Delimiter or newline in names corrupts flag lines |
| tiroir-clients#15 | 7 | pre | Codex | P2 | accepted | original-incomplete-fix | c | Unicode line separators pass the one-line cleaner |
| tiroir-clients#15 | 8 | pre | Codex | P2 | accepted | original-incomplete-fix | c | Adjacent slash separators survive the replacement |
| tiroir-clients#15 | 8 | pre | Codex | P2 | accepted | original | b | Undecodable ssh output gives traceback, no report |
| tiroir-clients#15 | 9 | pre | Codex | P2 | accepted | original-incomplete-fix | c | Newline in org forges a second summary block |
| tiroir-clients#15 | 10 | pre | Codex | P2 | accepted | original-incomplete-fix | c | Printable markup in names renders as Markdown or HTML |
| tiroir-clients#15 | 10 | pre | Codex | P2 | deferred | pre-existing | b | registry-diff exits 1 when collection fails |
| tiroir-clients#15 | 11 | pre | Codex | P2 | accepted | original | a | Report shows slug instead of display_name |
| tiroir-clients#15 | 11 | pre | Codex | P2 | accepted | original-incomplete-fix | c | Non-object JSON from ssh crashes the renderer |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | original | d | Ticket says key/value flags, block has three fields |
| tiroir-clients#15 | 12 | pre | Matt | n/s | false positive | introduced | c | registry-diff gains timeout, messages, UTF-8 decoding |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | original | d | Health helpers and slots have no caller yet |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | pre-existing | b | Missing or malformed inputs give traceback, exit 1 |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | original | b | Wrong-device snapshot can overwrite that device's report |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | original | d | Ticket evidence overstates tests, one client file only |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | original | d | README links a SPEC absent from the branch |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | introduced | d | README shows old Organisation line |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | original | d | README no-data wordings do not match the code |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | original | d | README says module only, a test must change too |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | original | d | Skill step 3 miscites line, step 4 lacks exit 2 |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | introduced | d | Imports inside tests instead of at the top |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | original | d | Body built by slicing d.line prefix |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | original | d | Helper _d is a mysterious name, repeats subject |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | introduced | d | Device-name check duplicated in command and renderer |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | original | c | _render does not drop duplicates within one section |
| tiroir-clients#15 | 12 | pre | Matt | n/s | deferred | original | d | README and SPEC differ on error text in reports |
| tiroir-clients#15 | 12 | pre | Matt | n/s | false positive | unknown | c | Snapshot of another device reports from device-0's data |
| tiroir-clients#15 | 12 | pre | Matt | n/s | false positive | unknown | d | import pytest at test_status.py:11 is unused |
| tiroir-clients#16 | 1 | pre | Matt | n/s | accepted | original | b | Slack text kept email addresses and mailto links |
| tiroir-clients#16 | 1 | pre | Matt | n/s | accepted | original | d | Test docstring named Thierry instead of the actor |
| tiroir-clients#16 | 1 | pre | Matt | n/s | accepted | original | d | Mid-file imports, Slack not separate, private import used |
| tiroir-clients#16 | 1 | pre | Matt | n/s | accepted | original | d | Failing git step found by searching exception text |
| tiroir-clients#16 | 1 | pre | Matt | n/s | accepted | original | d | git -C command built four times |
| tiroir-clients#16 | 1 | pre | Matt | n/s | deferred | original | d | Duplicate device load, test-only parameters, data clumps, pseudo-device |
| tiroir-clients#16 | 1 | pre | Matt | n/s | deferred | original | d | Hand-commit warning repeated across four documents |
| tiroir-clients#16 | 1 | pre | Matt | n/s | accepted | original | d | Committed report date is last change, not last read |
| tiroir-clients#16 | 1 | pre | Matt | n/s | accepted | original | b | Missing or corrupt state re-announces every flag as new |
| tiroir-clients#16 | 1 | pre | Matt | n/s | accepted | original | b | Renderer exception on one box crashes the whole run |
| tiroir-clients#16 | 1 | pre | Matt | n/s | accepted | original | b | Manual dry run holds lock so morning run exits 75 |
| tiroir-clients#16 | 1 | pre | Matt | n/s | accepted | original | b | ExecStartPre pull runs outside lock, can leave mid-rebase |
| tiroir-clients#16 | 1 | pre | Matt | n/s | accepted | original | d | Test named push origin rejects never saw a rejection |
| tiroir-clients#16 | 1 | pre | Matt | n/s | false positive | original | d | Routine notices and scratch flags go beyond the spec |
| tiroir-clients#16 | 2 | pre | Codex | P2 | accepted | introduced | b | Lost state rebuilds baseline from an outage report |
| tiroir-clients#16 | 2 | pre | Codex | P2 | accepted | original | b | Stale file-keyed error suppresses a later new incident |
| tiroir-clients#16 | 2 | pre | Codex | P2 | accepted | original | b | In-process rebase leaves run on stale program code |
| tiroir-clients#16 | 3 | pre | Matt | n/s | accepted | introduced | d | Date note added after the one_line rule |
| tiroir-clients#16 | 3 | pre | Matt | n/s | accepted | introduced | d | Shape doc omits the committed copy's extra line |
| tiroir-clients#16 | 3 | pre | Matt | n/s | accepted | introduced | d | README wording until someone looks breaks actor rule |
| tiroir-clients#16 | 3 | pre | Matt+Codex | P2 | accepted | original | b | Unusable checkout exits 0 so the unit shows success |
| tiroir-clients#16 | 3 | pre | Matt | n/s | accepted | unknown | d | Unexplained -n 60, imports in tests, stale section comment |
| tiroir-clients#16 | 3 | pre | Matt | n/s | deferred | unknown | d | Repeated loop, bool-keyed table, three-way union, long _run |
| tiroir-clients#16 | 3 | pre | Matt | n/s | accepted | introduced | d | Date note explains header only though all times frozen |
| tiroir-clients#16 | 3 | pre | Matt+Codex | P2 | accepted | original | b | Failed sync still scans devices, commits and pushes |
| tiroir-clients#16 | 3 | pre | Matt | n/s | accepted | original | d | git log history promise false on mornings that cannot run |
| tiroir-clients#16 | 3 | pre | Matt | n/s | false positive | original | d | New AGENTS and SKILL line is not in the spec |
| tiroir-clients#16 | 3 | pre | Codex | P2 | accepted | original | b | Untracked registry file read as if main had it |
| tiroir-clients#16 | 3 | pre | Codex | P2 | accepted | introduced | c | Bounded history misses good report after 60 outages |
| tiroir-clients#16 | 4 | pre | Matt | n/s | accepted | introduced | b | Mornings without key or clean checkout left no journal line |
| tiroir-clients#16 | 4 | pre | Matt | n/s | accepted | introduced | d | Exit-1 list in README omits a failed Slack post |
| tiroir-clients#16 | 4 | pre | Matt | n/s | accepted | introduced | b | Dirt check blocks on any clients file, not only yaml |
| tiroir-clients#16 | 4 | pre | Matt | n/s | accepted | unknown | d | Dead assignment, misnamed helper, slow test, stale test name |
| tiroir-clients#16 | 4 | pre | Matt | n/s | accepted | introduced | d | PR body still says no shared code changed |
| tiroir-clients#16 | 4 | pre | Matt | n/s | deferred | unknown | d | Repeated subject test in message function |
| tiroir-clients#16 | 4 | pre | Matt | n/s | accepted | original | b | Failed sync after failed push never said, same code |
| tiroir-clients#16 | 4 | pre | Matt | n/s | accepted | original | d | README silent that boot-time catch-up runs before key |
| tiroir-clients#16 | 4 | pre | Codex | P1 | accepted | original | b | Malformed or missing devices.yaml crashes with no Slack |
| tiroir-clients#16 | 4 | pre | Codex | P2 | accepted | introduced | c | Boolean restart guard allows mixed code on second change |
| tiroir-clients#16 | 4 | pre | Codex | P2 | accepted | original | b | --repo uses collector bound to a different checkout |
| tiroir-clients#16 | 4 | pre | Codex | P2 | accepted | original-incomplete-fix | b | Flagged device removed from registry never retired |
| tiroir-clients#16 | 5 | pre | Matt+Opus | P2 | accepted | introduced | b | New read-nothing mornings print nothing in the journal |
| tiroir-clients#16 | 5 | pre | Matt | n/s | accepted | introduced | c | Restart limit wrongly says could not bring in main |
| tiroir-clients#16 | 5 | pre | Matt | n/s | accepted | original | d | README claims seeded report is read; nothing reads it |
| tiroir-clients#16 | 5 | pre | Matt | n/s | accepted | unknown | d | README overstates journal naming on lost state file |
| tiroir-clients#16 | 5 | pre | Matt | n/s | accepted | introduced | d | Env name, leaking test, Plan tuple, routine wording |
| tiroir-clients#16 | 5 | pre | Matt | n/s | deferred | unknown | d | Tests below seam, readerless seed, spread notice codes |
| tiroir-clients#16 | 5 | pre | Matt+Opus | P1 | accepted | introduced | b | Device removed and re-added never reported again |
| tiroir-clients#16 | 5 | pre | Matt | n/s | accepted | original-incomplete-fix | c | Wrong devices shape gives per-device messages |
| tiroir-clients#16 | 5 | pre | Opus | P2 | accepted | original | b | Unreviewed local commit in clone is pushed to main |
| tiroir-clients#16 | 5 | pre | Opus | P2 | accepted | unknown | d | Test assertion could never fail, wrong JSON level |
| tiroir-clients#16 | 6 | pre | Matt | n/s | accepted | introduced | d | README actor words a person and anyone |
| tiroir-clients#16 | 6 | pre | Matt | n/s | accepted | introduced | d | README and docstring overstate retired device, exit list |
| tiroir-clients#16 | 6 | pre | Matt | n/s | accepted | introduced | d | RESTARTS name, misleading comment, quotes, stale test name |
| tiroir-clients#16 | 6 | pre | Matt | n/s | deferred | unknown | d | Plan.unreadable, tuple problems, _plan placement |
| tiroir-clients#16 | 6 | pre | Matt+Opus | P1 | accepted | introduced | b | Force-push dropping a commit gets silently pushed back |
| tiroir-clients#16 | 6 | pre | Matt | n/s | deferred | original | c | Future count sections will commit on quiet mornings |
| tiroir-clients#16 | 6 | pre | Opus | P2 | accepted | introduced | c | Force-push plus code change stops routine, wrong reason |
| tiroir-clients#16 | 6 | pre | Opus | P2 | accepted | introduced | c | Own commits cancelling each other pass the check |
| tiroir-clients#16 | 6 | pre | Opus | P2 | accepted | original-incomplete-fix | b | devices.yaml with no device mapping gives many messages |
| tiroir-clients#16 | 6 | pre | Opus | P2 | accepted | original | b | Stalled git fetch or push has no time limit |
| tiroir-clients#16 | 7 | pre | Matt | n/s | accepted | introduced | d | Own-commit refusal uses a sentence as git step |
| tiroir-clients#16 | 7 | pre | Matt | n/s | accepted | original-incomplete-fix | b | Stalled rev-parse or show read as absent repo or report |
| tiroir-clients#16 | 7 | pre | Matt | n/s | accepted | original | d | README does not name exit 75 |
| tiroir-clients#16 | 7 | pre | Matt | n/s | accepted | unknown | d | Literal env name in tests, actor words in comments |
| tiroir-clients#16 | 7 | pre | Matt | n/s | deferred | introduced | d | Shape rule only in plan_devices, other readers differ |
| tiroir-clients#16 | 7 | pre | Matt | n/s | accepted | introduced | b | Amended main message makes routine refuse every morning |
| tiroir-clients#16 | 7 | pre | Matt | n/s | accepted | introduced | b | Operator stop not posted after a passing failure |
| tiroir-clients#16 | 7 | pre | Matt | n/s | deferred | original | b | Squashing report commits on main sticks the clone |
| tiroir-clients#16 | 7 | pre | Opus | P1 | accepted | introduced | b | Unimportable code on main ends monitoring with no message |
| tiroir-clients#16 | 7 | pre | Opus | P2 | deferred | introduced | c | Timed-out commit leaves index.lock, wrong later cause |
| tiroir-clients#16 | 8 | pre | Matt+Opus | P2 | accepted | introduced | b | Failure unit pull has no limit while holding lock |
| tiroir-clients#16 | 8 | pre | Matt | n/s | accepted | introduced | d | README says failure line once, OnFailure repeats it |
| tiroir-clients#16 | 8 | pre | Matt | n/s | accepted | introduced | b | Stalled report look-up reuses wrong git_failed notice |
| tiroir-clients#16 | 8 | pre | Matt | n/s | accepted | unknown | d | --only written three times, lock path in three places |
| tiroir-clients#16 | 8 | pre | Matt | n/s | deferred | unknown | d | Output params, two env readers, text tests, untested 3.11 |
| tiroir-clients#16 | 8 | pre | Matt | n/s | accepted | introduced | d | README overclaims next-morning fix from failure pull |
| tiroir-clients#16 | 8 | pre | Matt | n/s | accepted | introduced | d | README says stalled commit or push reads no box |
| tiroir-clients#16 | 8 | pre | Opus | P2 | accepted | original-incomplete-fix | c | Merge in clone hides side commits from own-commit check |
| tiroir-clients#16 | 8 | pre | Opus | P3 | accepted | introduced | c | cherry-pick with pathspec differs from rebase comparison |
| tiroir-clients#16 | 8 | pre | Opus | n/s | accepted | original | c | Empty commit with message could be pushed to main |
| tiroir-clients#16 | 9 | pre | Matt | n/s | deferred | introduced | d | README overstates refusal of merge side commits |
| tiroir-clients#16 | 9 | pre | Matt | n/s | deferred | introduced | d | README stall words differ from fetch and rebase notices |
| tiroir-clients#16 | 9 | pre | Matt | n/s | deferred | introduced | d | Test docstring denies a start timeout the unit has |
| tiroir-clients#16 | 9 | pre | Matt | n/s | deferred | introduced | d | Fifth place classifies notice codes, ambiguous variable |
| tiroir-clients#16 | 9 | pre | Matt | n/s | deferred | unknown | d | Known list says two text-reading tests, it is three |
| tiroir-clients#16 | 9 | pre | Matt | n/s | deferred | unknown | d | Test comments actor word, tuple statements, string flag |
| tiroir-clients#16 | 9 | pre | Matt | n/s | deferred | original | b | OSError in _commit ends run with a traceback |
| tiroir-clients#16 | 9 | pre | Matt | n/s | deferred | introduced | d | Box tests do not pin unreachable morning exit 0 |
| tiroir-clients#16 | 9 | pre | Matt | n/s | deferred | introduced | c | Unpushed report commit plus broken import blocks fix |
| tiroir-clients#16 | 9 | pre | Opus | P3 | deferred | introduced | c | Failure pull moves a checkout refused as in use |
| tiroir-clients#16 | 10 | post | Codex | P2 | deferred | original | b | Failed post loses a transient flag for good |
| tiroir-clients#16 | 10 | post | Codex | P2 | deferred | introduced | c | Failing git log read as no history, false first report |
| tiroir-clients#18 | 1 | pre | Matt | n/s | accepted | original | b | Opening WAL without shm creates the shm file |
| tiroir-clients#18 | 1 | pre | Matt | n/s | accepted | original | b | Listener stored systemctl raw text in snapshot |
| tiroir-clients#18 | 1 | pre | Matt | n/s | deferred | original | d | Shared-code edits mixed with section code in commit |
| tiroir-clients#18 | 1 | pre | Matt | n/s | accepted | original | d | collect.py docstring omitted the new reads |
| tiroir-clients#18 | 1 | pre | Matt | n/s | deferred | original | d | Strict shape check lives in sibling test file |
| tiroir-clients#18 | 1 | pre | Matt | n/s | deferred | original | d | Per-line wordings differ from section-level ones |
| tiroir-clients#18 | 1 | pre | Matt | n/s | accepted | original | c | Literal chat empty object produced no line |
| tiroir-clients#18 | 1 | pre | Matt | n/s | accepted | original | c | Door names and principals unvalidated at collection |
| tiroir-clients#18 | 1 | pre | Matt | n/s | accepted | original | c | Report crashes on part of another shape |
| tiroir-clients#18 | 1 | pre | Matt | n/s | accepted | original | d | Smells: unused args, poor names, mid-file imports |
| tiroir-clients#18 | 1 | pre | Matt | n/s | deferred | original | d | Smells: duplicated helpers, unit name, data clump, mirror table |
| tiroir-clients#18 | 1 | pre | Matt | n/s | accepted | original | d | No test ties tool table to library-mcp |
| tiroir-clients#18 | 1 | pre | Matt | n/s | deferred | original | d | Unmapped chat users count not asked for |
| tiroir-clients#18 | 1 | pre | Matt | n/s | deferred | original | d | last_request and journal_since extras not asked for |
| tiroir-clients#18 | 1 | pre | Matt | n/s | false positive | original | d | Ticket 03 content present in the diff |
| tiroir-clients#18 | 1 | pre | Matt | n/s | false positive | original | c | Collector reads whole config files with author emails |
| tiroir-clients#18 | 1 | pre | Matt | n/s | false positive | original | d | Collected principals the report never shows |
| tiroir-clients#18 | 1 | pre | Matt | n/s | false positive | original | d | Fixture names carry -t04 suffix |
| tiroir-clients#18 | 1 | pre | Matt | n/s | accepted | original | d | Wording bound to no member misstates count |
| tiroir-clients#18 | 1 | pre | Matt | n/s | deferred | original | b | Tools inferred from unit, not the running door |
| tiroir-clients#18 | 1 | pre | Matt | n/s | accepted | original | b | Relative PAGE_WRITE_CONFIG resolved against wrong directory |
| tiroir-clients#18 | 1 | pre | Codex | P2 | accepted | original | b | Member without door loses chat status line |
| tiroir-clients#18 | 1 | pre | Codex | P2 | accepted | original | c | Malformed chat principals accepted into snapshot |
| tiroir-clients#18 | 1 | pre | Codex | P2 | accepted | original | d | Test helper asserts one registry file per device |
| tiroir-clients#18 | 2 | pre | Codex | P2 | accepted | original | b | Hung journal reads exceed collection timeout, lose snapshot |
| tiroir-clients#18 | 2 | pre | Codex | P2 | accepted | introduced | c | Collector pattern drops schema-valid long principals |
| tiroir-clients#18 | 2 | pre | Matt | n/s | deferred | original | a | Legacy listeners unread, member reads less active |
| tiroir-clients#18 | 2 | pre | Matt | n/s | accepted | original | b | Unreadable bindings or database printed as facts |
| tiroir-clients#18 | 2 | pre | Matt | n/s | deferred | original | b | Thierry 09-18 call may not be his use |
| tiroir-clients#18 | 2 | pre | Matt | n/s | deferred | original | b | Operator request through door reads as member use |
| tiroir-clients#18 | 2 | pre | Matt | n/s | deferred | original | c | Live read moves wal and shm ctime against spec |
| tiroir-clients#18 | 2 | pre | Matt | n/s | accepted | original | d | Stale writes-nothing claims in remote.py, skill, test name |
| tiroir-clients#18 | 2 | pre | Matt | n/s | accepted | unknown | d | README null-chat cases listed incompletely |
| tiroir-clients#18 | 2 | pre | Matt | n/s | accepted | original | d | Value kinds named differently across docstring, README, tests |
| tiroir-clients#18 | 2 | pre | Matt | n/s | accepted | original | d | Actor words a person, someone in docs |
| tiroir-clients#18 | 2 | pre | Matt | n/s | accepted | original | b | Only journal_time had a timeout among reads |
| tiroir-clients#18 | 2 | pre | Matt | n/s | accepted | original | d | unit used as a divisor in epoch_time |
| tiroir-clients#18 | 2 | pre | Matt | n/s | accepted | introduced | d | if door tested twice in who_uses_it |
| tiroir-clients#18 | 2 | pre | Matt | n/s | accepted | unknown | d | Time-bound facts in docstring and README |
| tiroir-clients#18 | 2 | pre | Matt | n/s | false positive | original | d | Strict allow-list not called from secret_looking |
| tiroir-clients#18 | 2 | pre | Matt | n/s | false positive | original | d | Shared collect.py lines ride in section commits |
| tiroir-clients#18 | 2 | pre | Matt | n/s | false positive | unknown | d | Smells: users gt 1 thrice, names keys, webui, json_object |
| tiroir-clients#18 | 3 | pre | Opus | P2 | accepted | original | b | Collector creates empty webui.db when none exists |
| tiroir-clients#18 | 3 | pre | Matt+Opus | P2 | accepted | original-incomplete-fix | b | Failed journal read reported as no tool call |
| tiroir-clients#18 | 3 | pre | Matt+Opus | P2 | accepted | original-incomplete-fix | b | Unknown listener state reported as serving nothing |
| tiroir-clients#18 | 3 | pre | Matt+Opus | P2 | accepted | original-incomplete-fix | b | Failed systemctl show makes door lose principal |
| tiroir-clients#18 | 3 | pre | Opus | P2 | accepted | introduced | c | ask() lets UnicodeDecodeError end the snapshot |
| tiroir-clients#18 | 3 | pre | Matt+Opus | P2 | accepted | original-incomplete-fix | c | Empty bindings.json contradicts docstring, reads no profile |
| tiroir-clients#18 | 3 | pre | Opus | P2 | accepted | introduced | b | Chat user bound to shared reads no principal |
| tiroir-clients#18 | 3 | pre | Matt+Opus | n/s | accepted | original-incomplete-fix | b | README never-no-snapshot false: door_names has no timeout |
| tiroir-clients#18 | 3 | pre | Matt | n/s | accepted | original | a | Doors with no member shown nowhere in report |
| tiroir-clients#18 | 3 | pre | Matt | n/s | accepted | original | a | Door with request and no call drops request |
| tiroir-clients#18 | 3 | pre | Matt | n/s | accepted | introduced | d | README says operator, rules say Sweatshop operator |
| tiroir-clients#18 | 3 | pre | Matt | n/s | false positive | introduced | d | Chat line wording against not found on this box |
| tiroir-clients#18 | 3 | pre | Matt | n/s | accepted | original-incomplete-fix | d | PRINCIPAL defined three times with nothing tying them |
| tiroir-clients#18 | 3 | pre | Matt | n/s | accepted | original-incomplete-fix | d | Test DOOR_NAME still capped while NAME is not |
| tiroir-clients#18 | 3 | pre | Matt | n/s | accepted | introduced | d | journal_time catches AttributeError to cover None |
| tiroir-clients#18 | 3 | pre | Matt | n/s | accepted | introduced | d | chat_bindings tests isinstance dict twice |
| tiroir-clients#18 | 3 | pre | Matt | n/s | accepted | introduced | d | health_budget lowercase class, not re-entrant |
| tiroir-clients#18 | 3 | pre | Matt | n/s | accepted | introduced | d | 196-character line in tiroir-client SKILL.md |
| tiroir-clients#18 | 3 | pre | Matt | n/s | accepted | introduced | b | Chat read last, hung journals spend budget first |
| tiroir-clients#18 | 4 | pre | Matt+Opus | n/s | accepted | original-incomplete-fix | b | Two-door merge loses journal not-read marker |
| tiroir-clients#18 | 4 | pre | Opus | n/s | accepted | original | b | journal_since is newest entry on old systemd |
| tiroir-clients#18 | 4 | pre | Opus | n/s | accepted | original | c | Unquoted path in SQLite URI loses mode=ro |
| tiroir-clients#18 | 4 | pre | Matt+Opus | n/s | accepted | original | b | Crash-left wal and shm: read rebuilds shm |
| tiroir-clients#18 | 4 | pre | Matt | n/s | accepted | original | d | Read-only docs say only ctime; shm bytes change |
| tiroir-clients#18 | 4 | pre | Matt | n/s | accepted | introduced | a | Fixture principal u2 labelled not in registry |
| tiroir-clients#18 | 4 | pre | Matt | LOW | accepted | introduced | d | README lists door names under shared budget |
| tiroir-clients#18 | 4 | pre | Matt | LOW | deferred | pre-existing | c | Failed list-units silently drops systemd-only door |
| tiroir-clients#18 | 5 | pre | Matt+Opus | n/s | deferred | introduced | d | README says own timeout; ticket 01 reads have none |
| tiroir-clients#18 | 5 | pre | Matt | n/s | deferred | original | d | README: only timestamp returned, bookkeeping fields also |
| tiroir-clients#18 | 5 | pre | Matt | n/s | accepted | introduced | d | README omits blind /proc cause of chat null |
| tiroir-clients#18 | 5 | pre | Matt | n/s | deferred | original | d | Comment omits pages condition for seo_approve |
| tiroir-clients#18 | 5 | pre | Matt | n/s | accepted | introduced | d | PR body shared-code list incomplete |
| tiroir-clients#18 | 5 | pre | Matt | n/s | deferred | original | d | Tools not found also said when tree unread |
| tiroir-clients#18 | 5 | pre | Matt | n/s | deferred | unknown | d | Smells: special cases, names, module global, blank lines |
| tiroir-clients#18 | 5 | pre | Matt | n/s | deferred | introduced | d | Commit message says fixtures from final collector, stale |
| tiroir-clients#18 | 5 | pre | Matt | n/s | deferred | unknown | d | Fixture file name uses local date |
| tiroir-clients#18 | 5 | pre | Opus | P2 | accepted | original-incomplete-fix | c | holds_open accepts any process, not the service |
| tiroir-clients#18 | 5 | pre | Opus | P2 | accepted | original | b | Call asked before request misreports race as other kind |
| tiroir-clients#18 | 5 | pre | Opus | n/s | deferred | introduced | c | holds_open stat blocks on hung NFS or FUSE |
| tiroir-clients#18 | 5 | pre | Opus | n/s | deferred | original-incomplete-fix | b | Read door call unhedged when another door unread |
| tiroir-clients#18 | 5 | pre | Opus | n/s | deferred | introduced | c | Two microsecond races around holds_open and connect |
| tiroir-clients#18 | 5 | pre | Opus | n/s | deferred | introduced | b | Old systemd door wrongly reads journal not read |
| tiroir-clients#18 | 6 | pre | Matt | n/s | deferred | introduced | d | Docstring live-service definition omits container running |
| tiroir-clients#18 | 6 | pre | Matt | n/s | deferred | introduced | d | README budget list omits new docker inspect |
| tiroir-clients#18 | 6 | pre | Matt | n/s | deferred | introduced | d | Two docker inspect calls on same container |
| tiroir-clients#18 | 6 | pre | Matt | n/s | deferred | introduced | d | Comment split across two lines |
| tiroir-clients#18 | 6 | pre | Matt | n/s | deferred | introduced | c | Paused container reads service stopped |
| tiroir-clients#18 | 6 | pre | Matt+Codex | P1 | accepted | original-incomplete-fix | c | Holder not established as Open WebUI process |
| tiroir-clients#18 | 6 | pre | Codex | P2 | deferred | pre-existing | c | Truthy non-object health crashes report builders |
| tiroir-clients#18 | 7 | pre | Matt | n/s | deferred | introduced | d | Docstring vs code on unreadable cgroup blinding |
| tiroir-clients#18 | 7 | pre | Matt | n/s | deferred | original-incomplete-fix | d | Three README lines say read-only unqualified |
| tiroir-clients#18 | 7 | pre | Matt | n/s | deferred | introduced | d | Generic null-chat line omits docker and /proc causes |
| tiroir-clients#18 | 7 | pre | Matt | n/s | deferred | introduced | d | Smells: bool member, try ladder, tuple, unclosed handle |
| tiroir-clients#18 | 7 | pre | Matt | n/s | deferred | introduced | c | docker exec sqlite3 shell counts as holder |
| tiroir-clients#18 | 7 | pre | Codex | P2 | accepted | introduced | c | Cgroup membership is unrestricted substring match |
| tiroir-clients#18 | 7 | pre | Codex | P2 | deferred | original | c | Immutable open of held rollback-journal database races |
| tiroir-clients#18 | 8 | pre | Matt | n/s | deferred | introduced | d | Test repeats the code's cgroup parsing |
| tiroir-clients#18 | 8 | pre | Matt | n/s | deferred | introduced | d | Real-/proc test reads only cgroup line 0 |
| tiroir-clients#18 | 8 | pre | Matt | n/s | deferred | introduced | d | Style: __import__, ofs, 255-character README line, repeated comment |
| tiroir-clients#18 | 8 | pre | Matt | n/s | deferred | introduced | d | holds_open tests sit below the snapshot seam |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | d | Movements commit also edits earlier tickets' tests |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | d | to_do imports versions constant, README nothing else false |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | c | Some movements values reach code() without cleaning |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | pre-existing | d | Two report texts disagree on who decides only_on_box |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | d | Duplicated code in mounts, documents_entered, gate, time parse |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | d | Mysterious names, _stage_date defined twice differently |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | d | since and since_text travel together |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | d | Test KNOWN list is a hand copy of LINES |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | d | Literal seven days beside MOVEMENTS_DAYS |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | d | NOT_FOUND built one way, siblings hardcoded, mixed formats |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | d | Commit subjects of 513 to 862 characters |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | a | Registry commits older than seven days show none |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | a | Stages older than the window only counted, not listed |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | b | Catalog rows of instances dropped from config never shown |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | b | Stage shown as applied though date is when prepared |
| tiroir-clients#23 | 1 | pre | Matt | n/s | deferred | original | c | Git author and subject reach committed report |
| tiroir-clients#23 | 1 | pre | Opus | n/s | accepted | original | b | Catalog read unbounded could turn into box unreachable flag |
| tiroir-clients#23 | 1 | pre | Opus | n/s | accepted | original | a | Long id or key run reaches the committed report |
| tiroir-clients#23 | 1 | pre | Opus | n/s | accepted | original | b | Spent health budget reported as no Memorizer config |
| tiroir-clients#23 | 1 | pre | Opus | n/s | false positive | original | c | Sliding window causes a daily report commit |
| tiroir-clients#23 | 1 | pre | Opus | n/s | accepted | original | b | Re-rendered old snapshot lists commits made after read |
| tiroir-clients#23 | 2 | pre | Matt+Opus | n/s | accepted | original-incomplete-fix | b | Cut after long-run rule leaves part of a secret |
| tiroir-clients#23 | 2 | pre | Matt+Opus | n/s | accepted | original-incomplete-fix | b | Docker daemon down still reads no Memorizer config |
| tiroir-clients#23 | 2 | pre | Matt+Opus | n/s | accepted | introduced | c | Commit window ends seconds early, unreadable time dropped |
| tiroir-clients#23 | 2 | pre | Matt+Opus | n/s | accepted | introduced | d | Docs and docstrings overstate the cleaning and stability |
| tiroir-clients#23 | 2 | pre | Matt+Opus | n/s | deferred | introduced | d | Private-function tests, rule written six places, awkward names |
| tiroir-clients#23 | 3 | pre | Matt+Opus | n/s | accepted | introduced | a | Rule before cleaner leaks camelCase keys and tokens |
| tiroir-clients#23 | 3 | pre | Matt+Opus | n/s | accepted | original-incomplete-fix | c | Read cut with no ellipsis lets 40-hex piece pass |
| tiroir-clients#23 | 3 | pre | Matt+Opus | n/s | accepted | introduced | c | Window end raises OverflowError near datetime.max |
| tiroir-clients#23 | 3 | pre | Matt | n/s | accepted | introduced | d | README says guard holds snapshots to same rule, inexact |
| tiroir-clients#23 | 3 | pre | Matt | n/s | accepted | introduced | d | Fix commit deleted an existing test by mistake |
| tiroir-clients#23 | 3 | pre | Matt | n/s | deferred | unknown | d | Clumps, unreachable branch, repeated calls, odd names |
| tiroir-clients#23 | 4 | pre | Matt | n/s | accepted | introduced | d | Shared cleaner change mixed in and not named in PR |
| tiroir-clients#23 | 4 | pre | Matt | n/s | deferred | introduced | d | LEAKS tuple duplicated in two test files |
| tiroir-clients#23 | 4 | pre | Matt | n/s | deferred | introduced | d | Cut shape and overflow blocks duplicated in production |
| tiroir-clients#23 | 4 | pre | Matt | n/s | deferred | introduced | d | _clean_text name hides that limit is the difference |
| tiroir-clients#23 | 4 | pre | Matt | n/s | deferred | introduced | d | README parenthesis about twelve lines, unwrapped lines |
| tiroir-clients#23 | 4 | pre | Matt | n/s | false positive | introduced | d | Collector tests use five of seven inputs |
| tiroir-clients#23 | 4 | pre | Matt | n/s | deferred | introduced | d | Commit message overclaims what its test covers |
| tiroir-clients#23 | 4 | pre | Matt | n/s | false positive | introduced | d | Code requires limit where the brief gave a default |
| tiroir-clients#23 | 4 | pre | Matt | n/s | deferred | pre-existing | c | Word glued before Authorization or Bearer hides the key |
| tiroir-clients#23 | 4 | pre | Matt | n/s | deferred | unknown | c | Second clean_label pass can change text cosmetically |
| tiroir-clients#23 | 4 | pre | Opus | n/s | accepted | introduced | c | Stand-in splits long hex run, 40-hex piece shown |
| tiroir-clients#23 | 4 | pre | Matt+Opus | n/s | accepted | original-incomplete-fix | c | Multi-byte cut puts U+FFFD before ellipsis, hex passes |
| tiroir-clients#23 | 4 | pre | Opus | n/s | deferred | pre-existing | b | Key glued after a value leaves second value bare |
| tiroir-clients#23 | 5 | pre | Matt | n/s | deferred | introduced | d | README states the parenthesis rule too widely |
| tiroir-clients#23 | 5 | pre | Matt | n/s | deferred | introduced | d | New blank line at end of test file |
| tiroir-clients#23 | 5 | pre | Matt | n/s | deferred | introduced | d | HEX_RUN and PIECES copied in two test files |
| tiroir-clients#23 | 5 | pre | Matt | n/s | deferred | introduced | d | PIECES_NO_SLASH, stage_with_bytes, left and label names |
| tiroir-clients#23 | 5 | pre | Matt+Opus | n/s | deferred | original | d | Fixture guard still accepts hex next to a stand-in |
| tiroir-clients#23 | 5 | pre | Matt+Opus | n/s | deferred | introduced | c | Real sha followed by parenthesis gets cut |
| tiroir-clients#23 | 5 | pre | Matt | n/s | deferred | pre-existing | c | Whole 40-hex word after a token shape stays shown |
| tiroir-clients#23 | 5 | pre | Matt | n/s | deferred | introduced | d | Commit message overstates which inputs tests cover |
| tiroir-clients#23 | 5 | pre | Matt | n/s | deferred | original | d | Commit messages cite pre-rebase ids |
| tiroir-clients#23 | 5 | pre | Opus | n/s | accepted | introduced | c | Deleted markup joins hex runs into a shown commit |
| tiroir-clients#23 | 5 | pre | Opus | n/s | deferred | introduced | c | Surrogate bytes held back, edge-of-character docstring inexact |
| tiroir-clients#23 | 5 | pre | Opus | n/s | deferred | original | c | CR-only manifest shows later lines as first line |
| tiroir-clients#23 | 6 | pre | Matt | n/s | deferred | introduced | d | Comments write backslash doubled against README |
| tiroir-clients#23 | 6 | pre | Matt | n/s | deferred | introduced | d | cut_label whole default lets a caller forget the set |
| tiroir-clients#23 | 6 | pre | Matt | n/s | deferred | introduced | d | JOIN_K and JOINS copied in two test files |
| tiroir-clients#23 | 6 | pre | Matt | n/s | deferred | introduced | c | Sha between underscores gets cut |
| tiroir-clients#23 | 6 | pre | Matt+Codex | P1 | deferred | original-incomplete-fix | c | Whole-hash allow-list matches by value, not occurrence |
| tiroir-clients#33 | 1 | pre | Codex | P2 | accepted | original | c | Non-string root copied into snapshot verbatim |
| tiroir-clients#33 | 1 | pre | Matt | n/s | deferred | pre-existing | c | type, owner, repo, folder_id copied unchecked |
| tiroir-clients#33 | 1 | pre | Matt | n/s | deferred | original | c | Other readers treat non-list connectors differently |
| tiroir-clients#33 | 1 | pre | Matt | n/s | deferred | original | d | Messages say not found for malformed config |
| tiroir-clients#33 | 1 | pre | Matt | n/s | deferred | original | d | Test docstring seam stale, empty-list side unpinned |
| tiroir-clients#33 | 1 | pre | Matt | n/s | deferred | original | d | One commit mixes shared code, README, tests |
| tiroir-clients#33 | 1 | pre | Matt | n/s | deferred | original | d | Stanza filter written a third time |
| tiroir-clients#33 | 1 | pre | Matt | n/s | deferred | original | d | Fake box fixture duplicated across test files |
| tiroir-clients#33 | 1 | pre | Matt | n/s | deferred | original | d | Unclear names memorizer, the_box, entry |
| tiroir-clients#33 | 1 | pre | Matt | n/s | deferred | original | d | Redundant import inside a test |
| tiroir-clients#33 | 1 | pre | Matt | n/s | deferred | original | d | README contract buried in long parenthetical |
| tiroir-clients#33 | 2 | pre | Matt | n/s | deferred | introduced | d | Two root tests share inputs, one implied |
| tiroir-clients#33 | 2 | pre | Matt | n/s | deferred | original | d | Six connector key names repeated in three places |
| tiroir-clients#33 | 2 | pre | Matt | n/s | deferred | original | d | toml_of does not say what it builds |
| tiroir-clients#33 | 2 | pre | Matt | n/s | deferred | introduced | d | Long inline comment and README lines |
| tiroir-clients#48 | 1 | pre | Matt | n/s | accepted | original | b | Case or trailing-wildcard sheaf route passes as WARN |
| tiroir-clients#48 | 1 | pre | Matt | n/s | accepted | original | c | /*/_/* route classed as the door's |
| tiroir-clients#48 | 1 | pre | Matt | n/s | accepted | original | b | Missing or garbage FRONT_URL not handled |
| tiroir-clients#48 | 1 | pre | Matt | n/s | accepted | original | d | lookup_srv upstream mislabelled |
| tiroir-clients#48 | 1 | pre | Matt | n/s | deferred | original | c | Path-scoped route elsewhere is door's by design |
| tiroir-clients#48 | 1 | pre | Matt | n/s | deferred | original | c | Door route without path matcher judged as front's |
| tiroir-clients#48 | 1 | pre | Matt | n/s | accepted | original | d | Stale "one line" comment |
| tiroir-clients#48 | 1 | pre | Matt | n/s | accepted | original | d | Person's name used as provenance |
| tiroir-clients#48 | 1 | pre | Matt | n/s | accepted | original | d | Speculative HOST-START-only form |
| tiroir-clients#48 | 1 | pre | Matt | n/s | accepted | original | d | Needless lambda |
| tiroir-clients#48 | 1 | pre | Matt | n/s | accepted | original | d | Names to improve |
| tiroir-clients#48 | 1 | pre | Matt | n/s | accepted | original | d | Id-test regex omits warn |
| tiroir-clients#48 | 1 | pre | Matt | n/s | accepted | original | d | README bullet too long |
| tiroir-clients#48 | 1 | pre | Matt | n/s | accepted | original | d | module.yaml mixes check: and why: |
| tiroir-clients#48 | 2 | pre | Matt | n/s | accepted | original-incomplete-fix | b | Middle star or literal tail passes as WARN |
| tiroir-clients#48 | 2 | pre | Matt | n/s | accepted | unknown | d | SPEC-gap report missing, PR body claimed opposite |
| tiroir-clients#48 | 2 | pre | Matt | n/s | accepted | introduced | d | PR body stale after CLI change |
| tiroir-clients#48 | 2 | pre | Matt | n/s | accepted | introduced | c | ? read as wildcard in prefix pattern |
| tiroir-clients#48 | 2 | pre | Matt | n/s | deferred | unknown | d | Unasked scope: rehearsal steps, required args, FAIL reasons |
| tiroir-clients#48 | 2 | pre | Matt | n/s | accepted | original | d | FRONT_URL_880 repeats FRONT_URL; ROOTS placed late |
| tiroir-clients#48 | 2 | pre | Matt | n/s | accepted | original | d | FIXTURE declared mid-file |
| tiroir-clients#48 | 2 | pre | Matt | n/s | false positive | original | d | site_of rebuilds the shape adapted builds |
| tiroir-clients#48 | 2 | pre | Matt | n/s | deferred | original | d | Bundle tests at end of file |
| tiroir-clients#48 | 2 | pre | Matt | n/s | deferred | unknown | d | Section header is three lines |
| tiroir-clients#48 | 2 | pre | Matt | n/s | deferred | unknown | d | Names _sheafs, _upstreams, HOP, ours, front |
| tiroir-clients#48 | 2 | pre | Matt | n/s | deferred | unknown | d | front_url and roots travel together; string kinds |
| tiroir-clients#48 | 2 | pre | Matt | n/s | deferred | original | d | judge and other_upstreams repeat preamble; parses twice |
| tiroir-clients#48 | 2 | pre | Matt | n/s | false positive | original | d | _front_address defaults ports; LOOPBACK has ::1 |
| tiroir-clients#48 | 2 | pre | Matt | n/s | deferred | unknown | d | One line is 127 characters |
| tiroir-clients#48 | 2 | pre | Matt | n/s | deferred | unknown | d | Usage entry wraps |
| tiroir-clients#48 | 2 | pre | Matt | n/s | deferred | original | d | origin_upstreams copies read -ra mr; sed vs head |
| tiroir-clients#48 | 2 | pre | Matt | n/s | accepted | unknown | d | module.yaml prerequisites comment never says WARN |
| tiroir-clients#48 | 3 | pre | Codex | P1 | accepted | original-incomplete-fix | c | Percent-escaped pattern passes as WARN |
| tiroir-clients#48 | 4 | pre | Matt | n/s | accepted | introduced | d | Docstring list omits backslash, descriptions disagree |
| tiroir-clients#48 | 4 | pre | Matt | n/s | accepted | introduced | d | Docstring cites fixture holding no % row |
| tiroir-clients#48 | 4 | pre | Matt | n/s | accepted | introduced | d | Wording "an escape, and a %" redundant |
| tiroir-clients#48 | 4 | pre | Matt | n/s | accepted | introduced | d | /%2A test comment gives wrong reason |
| tiroir-clients#48 | 4 | pre | Matt | n/s | accepted | original-incomplete-fix | c | Double-slash pattern passes as WARN |
| tiroir-clients#48 | 4 | pre | Matt | n/s | accepted | introduced | d | Prose overstates how Caddy reads a % |
| tiroir-clients#48 | 4 | pre | Matt | n/s | accepted | introduced | d | README omits cost of failing closed on % |
| tiroir-clients#48 | 5 | pre | Matt | n/s | accepted | introduced | d | // test comment wrong for two of four |
| tiroir-clients#48 | 5 | pre | Matt | n/s | accepted | introduced | d | Docstring attaches fixture to spellings it lacks |
| tiroir-clients#48 | 5 | pre | Matt | n/s | accepted | introduced | d | README "two exceptions" names only % and // |
| tiroir-clients#48 | 5 | pre | Matt | n/s | accepted | introduced | d | New fixture test duplicates loading code |
| tiroir-clients#48 | 5 | pre | Matt | n/s | accepted | original-incomplete-fix | c | U+0130 pattern passes as WARN |
| tiroir-clients#48 | 5 | pre | Matt | n/s | deferred | introduced | c | FAIL line omits that route failed closed |
| tiroir-clients#48 | 6 | pre | Matt | n/s | accepted | introduced | d | U+0130 row comment says takes /wiki/x wrongly |
| tiroir-clients#48 | 6 | pre | Matt | n/s | accepted | introduced | d | Fixture test docstring stale |
| tiroir-clients#48 | 6 | pre | Matt | n/s | accepted | introduced | d | "Letter beyond ASCII" but check is any character |
| tiroir-clients#48 | 6 | pre | Matt | n/s | accepted | introduced | d | U+0130 row unclear, comment misaligned |
| tiroir-clients#48 | 6 | pre | Matt | n/s | deferred | original | b | Site-level rewrite sends hub path to door route |
| tiroir-clients#53 | 1 | pre | other | n/s | accepted | original | d | Imports on top, comment wrap, redundant assert |
| tiroir-clients#53 | 2 | pre | Opus | nit | deferred | original | d | Marker test proves only test_cleaner_glue |
| tiroir-clients#53 | 3 | post | Codex | P2 | accepted | original | d | Marker-registration test does not prove registration |
| tiroir-clients#53 | 4 | post | Codex | P2 | deferred | original | d | Workflow test is text search; line move passes |
| tiroir-clients#53 | 4 | post | Codex | P2 | deferred | original | d | Marker test pins count, not which sixteen tests |
| tiroir-clients#63 | 1 | pre | Matt | n/s | accepted | original | d | Two renames of list variables |
| tiroir-clients#63 | 1 | pre | Matt | n/s | accepted | original | c | diag_rows_since fails on unreadable row time |
| tiroir-clients#63 | 2 | pre | Opus | P2 | accepted | original | b | verify Host omits non-443 port, hub answers 403 |
| tiroir-clients#63 | 2 | pre | Opus | P2 | accepted | original | b | printf piped to grep -q false-fails under pipefail |
| tiroir-clients#63 | 2 | pre | Opus | P2 | accepted | original | b | diag_rows_since ignores rotated file and non-row lines |
| tiroir-clients#63 | 3 | pre | Opus | P2 | accepted | original | c | Folder in DIAG's place reports hub refused list |
| tiroir-clients#63 | 3 | pre | Opus | note | deferred | pre-existing | c | sheaf diag crashes on corrupt byte (other repo) |
| tiroir-clients#63 | 4 | pre | Opus | nit | deferred | introduced | d | Comment says missing file after OSError change |
| tiroir-clients#64 | 1 | pre | Matt | n/s | accepted | original | a | ProtectSystem leaves /run read-only; every drop fails |
| tiroir-clients#64 | 1 | pre | Matt | n/s | accepted | original | a | config-keys CARRIED lacks list.stop_dir |
| tiroir-clients#64 | 1 | pre | Matt | n/s | accepted | original | b | Preflight never asks whether account writes folder |
| tiroir-clients#64 | 2 | pre | Opus | P2 | accepted | original | b | Render accepts stop_dir the unit's sandbox hides |
| tiroir-clients#64 | 2 | pre | Opus | P2 | accepted | original | c | Group write grant needs hub restart, WARN silent |
| tiroir-clients#64 | 2 | pre | Opus | P2 | accepted | original-incomplete-fix | b | Folder made after hub start stays read-only |
| tiroir-clients#64 | 3 | pre | Opus | P3 | accepted | original | d | Merge dropped stop_dir test's skipif |
| tiroir-clients#64 | 3 | pre | Opus | P3 | accepted | original-incomplete-fix | c | /var/run/user spelling slips past UNIT_HIDES |
| tiroir-clients#64 | 3 | pre | Opus | P3 | accepted | original | c | stop_dir under RuntimeDirectory accepted, wiped on stop |
| tiroir-clients#64 | 4 | pre | Opus | P3 | deferred | introduced | c | Refusals assume system unit; user form refused wrongly |
| tt-tiroir#518 | 1 | pre | Matt | n/s | accepted | original | d | Policy page out of step with main-green rule |
| tt-tiroir#518 | 1 | pre | Matt | n/s | accepted | original | d | split(' at ') re-parses a display string |
| tt-tiroir#518 | 1 | pre | Matt | n/s | accepted | original | d | Dead assert proc.poll after new wait |
| tt-tiroir#518 | 1 | pre | Matt | n/s | accepted | original | d | Cryptic assert in test_ci_main_green |
| tt-tiroir#518 | 1 | pre | Matt | n/s | accepted | original | d | test_fleet helper still waits for socket file |
| tt-tiroir#518 | 1 | pre | Matt | n/s | accepted | original | b | Stage folder not checked at the covering sha |
| tt-tiroir#518 | 1 | pre | Matt | n/s | accepted | original | d | gmail max-connections test had no stderr pipe |
| tt-tiroir#518 | 2 | pre | Opus | P2 | accepted | original | d | Session-name assert passes on any start failure |
| tt-tiroir#518 | 3 | pre | Opus | P2 | deferred | original | d | os.open before try leaves s unclosed |
| tt_website#22 | 1 | pre | other | n/s | accepted | original | d | Job title translated as professional qualification |
| tt_website#22 | 1 | pre | other | n/s | accepted | original | d | Italian adds dei dati to enrichment tools |
| tt_website#22 | 1 | pre | other | n/s | accepted | original | d | elaborare used instead of data-protection term trattare |
| tt_website#22 | 1 | pre | other | n/s | accepted | original | d | garante di reads as the Italian authority |
| tt_website#22 | 1 | pre | other | n/s | accepted | original | d | garantisce promises more than makes sure |
| tt_website#22 | 2 | pre | other | low | deferred | original | d | risponde dei dati carries a note of liability |
| tt_website#22 | 2 | pre | other | low | accepted | original | d | Official Italian is clausole contrattuali tipo |
| tt_website#22 | 2 | pre | other | very low | deferred | original | d | Heading expands EEA with added words |
| tt_website#22 | 2 | pre | other | very low | deferred | introduced | d | in grado di garantire states capability |
| tt_website#22 | 2 | pre | other | very low | deferred | original | d | partita IVA instead of EU VAT term |
| tt_website#22 | 2 | pre | other | n/s | deferred | original | c | Notice omits Garante for Italian recipients |
| tt_website#22 | 2 | pre | other | n/s | deferred | original | b | English chrome under html lang it |

## Rounds with no finding

These rounds are counted in the tables and have no line above.

claude-boss#15 R2 (other, pre), library-mcp#143 R2 (Codex, pre), library-mcp#143 R3 (Opus, post), library-mcp#143 R4 (Codex, post), library-mcp#148 R1 (Opus, post), library-mcp#159 R5 (Codex, post), library-mcp#163 R2 (Opus, pre), library-mcp#185 R3 (Opus, pre), library-mcp#58 R3 (other, pre), mail-replies#269 R3 (Codex, post), mail-replies#271 R3 (Codex, pre), mail-replies#271 R7 (Opus, pre), mail-replies#57 R1 (Opus, post), mail-replies#71 R2 (Codex, pre), mail-replies#71 R3 (Opus, pre), mail-replies#71 R4 (Codex, post), render-doc#100 R2 (Codex, pre), render-doc#130 R3 (Opus, pre), sheaf#145 R3 (Opus, pre), sheaf#16 R5 (Codex, pre), sheaf#16 R6 (Codex, pre), tt_website#22 R3 (other, pre)
