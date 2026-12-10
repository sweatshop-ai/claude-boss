# PR sheaf#195, mattpocock-skills:code-review on 8326d6a (before the push)

Reviewers: two fresh sub-agents, Standards and Spec. Repo documents no coding standards, so Standards judged against the surrounding code and the smell baseline.

## Standards
No hard breaches. Judgement calls: (1) SENT_BY name vague and Linux-only values unmarked; (2) `stopping` reads as a state; (4) test helper `watch` re-implemented the production predicate to end its loop; (5) tests repeated the SI_* literals instead of importing them.
Applied in 8d03fbc: renamed to SENDER_CODES with a "Linux values" comment; `watch` ends on its last answer; tests use `sender.SI_*`. (2) kept: name is used by tests and reads with `who`.

## Spec
(a) Twin test uses fake siginfo only. Answer: the existing real-hub tests `test_the_exit_row_of_a_signal_names_the_signal_and_who_sent_it[SIGTERM|SIGINT]` send real signals to a real hub; both pass. (b) No scope creep. (c) Garbage equal to an allowed code still stops the hub: stated in the PR as the residual. SENT_BY could miss SI_TIMER/MESGQ/ASYNCIO/SIGIO: applied in 8d03fbc, -2..-5 accepted. The "run that is green" and "tell Janusz" items are process steps outside the diff: Janusz was told by Anton; the green run follows the merge.

Verdict: no blocking finding. Next: Opus round on the merging head.
