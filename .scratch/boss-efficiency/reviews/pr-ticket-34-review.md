# Ticket 34 review

Standards (mattpocock code-review): no documented-standard violations. Smells, all class d, not fixed: duplicated field lookup in claim, inline placeholder tuple, test readability.
Spec: nothing missing; scope additions: claim keeps one Claimed by line, unused `out` removed.

## Codex
Not run: out of tokens until 09:41 (runner message). **Codex owed.**

## Opus fallback (Codex unavailable, retry after 09:41): NO-GO on f7ea25f
- [P1, a] Tickets 27 and 28 (`Status: waiting`, blocker "time") now list as Ready; classify ignores Status. VERIFIED (listing printed `Ready now: 27, 28, ...`). Not fixed in code: behaviour change outside ticket 34. Decision for Anton: rewrite their blockers as `External: time ...` (data), or a ticket making `waiting` not ready.
- [P1, b] Two Claimed by lines: claim replaced the first, parse keeps the last, so a second claim succeeded. VERIFIED by new test (failed before). FIXED in 10b61f7: claim drops all Claimed by lines and writes one.
- [P2, b] `**none**`, `none.`, `n/a`, em dash still read as a claimant. NOT FOUND in spec (ticket lists four words); rejected.

## Rounds 2-4 (fresh Opus each, Codex still owed)
- Round 2, head fe97bbc, NO-GO: [P2, b] trailing `none`/`nobody` hid a real claimant, second claim succeeded. VERIFIED by test (failed before). FIXED in 3bfdf75. [P2, c] claim rewrites fields inside a code fence, same on main. NOT FIXED, class c.
- Round 3, head 3bfdf75, NO-GO: [P1, b] a trailing EMPTY `Claimed by:` line hid a real claimant (the template default). VERIFIED by test (failed before). FIXED in 6e28ee7b26f8fb3f74daf562cd1190ad3118bfa7.
- Round 4, head 6e28ee7b26f8fb3f74daf562cd1190ad3118bfa7, GO: 27,376-case matrix (1-3 Claimed by lines x 8 values x placement x Status x blocked), 0 failures: claim refuses exactly when claimed/done/blocked, refusal leaves the file byte-identical, success leaves one Claimed by line. VERIFIED by running test_frontier (34 OK). Class c, not fixed: `**Claimed by :**` with a space before the colon survives claim (frontier.py:353 vs :77); claim replaces the first Status line while parse reads the last (frontier.py:355). Neither claims the wrong ticket or loses a claimant.
- Real issues dir: Ready = 34 only; 27 and 28 under External blockers. VERIFIED.
