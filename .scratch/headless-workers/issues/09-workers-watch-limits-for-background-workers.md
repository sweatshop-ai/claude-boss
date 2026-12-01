# 09: Limits of the workers watch for background workers

**Status:** blocked

**Blocked by:** 06

## What it does

Review findings of ticket 04, left until background workers are measured (06):

- A live worker whose `claude logs` never reads (or `claude` missing from the unit's PATH) keeps
  its last condition and raises nothing of its own.
- Only the permission dialog and a mid-turn screen come from a real stream; the API error and
  retry screens in the tests are drawn by hand. Whether `claude logs` keeps only the end of a long
  stream, so that a still dialog could scroll out of it, is not measured.
- The renderer ignores insert, delete and scroll-region sequences and gives a wide character one cell.
- The unit's description and timeout comment, and the `fleet.py` text on `MemoryTmux`, still
  speak of tmux only.

## Done when

- [ ] Each is fixed with a test, or closed with the reason
