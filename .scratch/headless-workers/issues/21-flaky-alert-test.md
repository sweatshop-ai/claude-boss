# 21: Flaky test: an alert that fails is said and the exit code stands

**Claimed by:** Janusz 2026-12-01 21:25

**Status:** in-progress

**Blocked by:** none

## What it does

`test_boss_merge.py::...test_an_alert_that_fails_is_said_and_the_exit_code_stands` failed once for each of two workers
under load and passes when run alone. Find the cause (first suspect: wall-clock timing; the rule is
`time.process_time()` with gc off, never `monotonic`) and fix it.

## Done when

- [ ] The test passes under parallel load on t-compute, with the cause named
