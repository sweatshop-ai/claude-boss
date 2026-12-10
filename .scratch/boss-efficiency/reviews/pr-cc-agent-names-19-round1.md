# Review: cc-agent-names ticket 40, role label on the status line (round 1)

Branch `feat/40-role-label` (6cdae31) against `origin/main`, worktree
`/home/tiroir/Projects/cc-agent-names-wt/40`. Files: `scripts/statusline.py`,
`tests/test_role_label.py`, `CHANGELOG.md`.

## Verdict

Approve with two small fixes recommended (both class c). No class a or b finding. The label is
display-only, the marker lookup is safe against traversal and symlinks, the tmux call cannot hang
the line beyond 1 s and costs about 6 ms per render. Two inputs blank the whole status line, label
and body both, because they raise an exception type the code does not catch.

## Findings

| # | Class | Finding | Status |
|---|---|---|---|
| 1 | c | A NUL byte in `session_id` makes `Path.lstat()` raise `ValueError`, which `except OSError` does not catch. The top-level `except Exception: sys.exit(0)` swallows it, so the status line prints **nothing** (body included). On `origin/main` the same input prints `Fatima`. Claude Code sends UUIDs, so this is not a realistic path. Fix: `except (OSError, ValueError)`. | VERIFIED (ran both versions with `{"session_id":"ab\u0000cd"}`: new prints empty, rc 0; old prints `Fatima`) |
| 2 | c | `subprocess.run(..., text=True)` decodes tmux output strictly; invalid UTF-8 in `@worker_role` raises `UnicodeDecodeError` (a `ValueError`), not covered by `(OSError, SubprocessError)`. Same result: blank status line. Requires someone to set a non-UTF-8 pane option. Fix: add `errors="replace"` or catch `ValueError`. | VERIFIED (tmux stub printing `\377\376`: empty output, rc 0) |
| 3 | d | `test_a_label_never_reaches_the_peer_record` sets `CLAUDE_CODE_SESSION_NAME`, so `session_name()` returns at the env line and never reads the peer file or calls `adopt()`. The test cannot fail. The property itself holds by construction (see "Checked and fine"), but the test does not prove it. A meaningful version: no env name, `nameSource: "derived"`, marker present, assert the adopted name in the peer file has no `[`. | VERIFIED (code read: `session_name` lines 211-213 return before `peer_record`) |
| 4 | d | `test_the_label_is_built_after_the_name_is_resolved` pops `CLAUDE_CONFIG_DIR` and `CLAUDE_CODE_SESSION_NAME` in `finally` instead of restoring prior values; if the runner had either set, later tests in the same process lose it. Harmless today (other tests use subprocess envs built from a copy). | VERIFIED (code read) |
| 5 | d | The private tmux server lives under `tempfile.mkdtemp()`. With a long `TMPDIR` the socket path exceeds the 108-byte limit and the tmux test fails with "File name too long" instead of skipping. Passed here because `TMPDIR` is short. | VERIFIED (same setup under the session scratchpad: tmux refused with "File name too long") |
| 6 | c | `config_dir()` uses `os.environ.get("CLAUDE_CONFIG_DIR", default)`, so an empty `CLAUDE_CONFIG_DIR` resolves to `.`; `boss_store.config_dir` treats empty as `~/.claude`. A boss started with an empty variable would read bare, and the lookup is relative to the cwd. Pre-existing in `config_dir()`, now also used for the marker. | VERIFIED (`config_dir()` with `CLAUDE_CONFIG_DIR=""` returns `PosixPath('.')`; `boss_store.py:53` uses `or`) |
| 7 | none | No hidden tmux timeout gap: `TimeoutExpired` subclasses `SubprocessError`, `run()` kills the child, missing binary is `FileNotFoundError` (OSError). | VERIFIED (hung stub: 1.08 s, prints `Fatima`, no leftover `sleep`; `PATH=/nonexistent`: prints `Fatima`) |

## Checked and fine

- **Traversal:** `sid` with `/`, `.` or `..` is rejected before the path is built; a too-long name
  raises `OSError` (caught). VERIFIED (code read).
- **Symlink and owner:** `lstat()` on the final component, `S_ISREG` and `st_uid == getuid()`.
  A symlinked marker reads bare. Intermediate directories (`pm`, `.boss-sessions`) are followed if
  they are symlinks, but they sit in the user's own config dir. VERIFIED (test
  `test_a_marker_that_is_a_symlink_is_no_boss` passes; code read).
- **Display only:** `role_of()` is called in `main()` after `session_name()`; `adopt()` writes
  `chosen` from `pick_name.py`, never the label; `session_name()` is unchanged; nothing stores
  `shown`. VERIFIED (diff and code read).
- **Private tmux in the test:** `env()` strips `TMUX` and `TMUX_PANE`, sets `TMUX_TMPDIR`, every
  call has `-t`, `#{socket_path}` is asserted to start with the temp dir, `kill-server` cleanup runs
  with the same env and before the dir is removed (LIFO). VERIFIED (code read; my own probe run of
  the same setup with a too-long path failed to connect rather than reaching the live server).
- **Cost:** about 3 ms per `tmux display-message`; whole render 61 ms new vs 54 ms old, averaged
  over 10 runs on a private server. Non-tmux sessions and bosses skip the call. VERIFIED (measured).
- **Tests:** `python3 tests/test_role_label.py`: 7 tests, OK (load 6.56). VERIFIED.
