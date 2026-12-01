# 21: Flaky test: an alert that fails is said and the exit code stands

**Claimed by:** Janusz 2026-12-01 21:25

**Status:** done (PR 201, merge 472b27b, 0.38.4)

**Blocked by:** none

## What it does

`test_boss_merge.py::...test_an_alert_that_fails_is_said_and_the_exit_code_stands` failed once for each of two workers
under load and passes when run alone. Find the cause (first suspect: wall-clock timing; the rule is
`time.process_time()` with gc off, never `monotonic`) and fix it.

## Done when

- [x] The test passes with an open-pipe stdin, with the cause named: `boss_merge._alert` started `boss-alert` with the gate's own stdin, and the stub's `cat` waited for the 20 s timeout
