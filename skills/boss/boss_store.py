#!/usr/bin/env python3
"""The track store: the one module that owns `pm/` and the boss marker.

It names the config and `pm/` directories (an empty CLAUDE_CONFIG_DIR means
~/.claude), reads the background-worker ledgers, the objective and tracker files, updates per-session state
under a lock, lists the files reap may remove and keeps the frontier cache path.
The marker is the part described below.

The boss marker, and the one rule for reading it.

`$CLAUDE_CONFIG_DIR/pm/.boss-sessions/<session_id>` says a session is a boss.
Its first line, once the boss has claimed one, is the track: the name of its
tracker `pm/<track>.md` and objective `pm/<track>.goal.md`.

    boss-marker register [track]   mark this session a boss (CLAUDE_CODE_SESSION_ID)
    boss-marker track              print this session's track, or exit 1
    boss-marker is-boss            exit 0 when this session is a boss

Every hook reads the marker through `is_boss()` and `track_of()`, and the boss
writes it through `boss-marker register`. A marker is a regular file of this
user, never a symlink or a directory. A track is a plain name, because it
becomes a file name under pm/; a marker holding anything else has no track.
"""
import fcntl
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import time
import tempfile
from pathlib import Path

SID_RE = re.compile(r"[\w-]{1,80}\Z")   # `$` would let a trailing newline through
TRACK_RE = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}\Z")
UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}"
                  r"-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")

# Per-session state under pm/.pulse/: kind -> file name suffix. The names are the
# ones the hooks have always written, so a state file survives the upgrade.
STATE_KINDS = {"guard": ".guard.json", "pulse": ".json", "silence": ".silence.log"}
LOCK_NAME = ".state.lock"


def config_dir(cfg=None):
    """The config directory: `cfg` when given, else `$CLAUDE_CONFIG_DIR`, else `~/.claude`.

    An empty variable is unset. It is read on every call, so a test that sets it
    (or passes `cfg`) is heard, and a hook never holds a stale copy.
    """
    if cfg is not None:
        return Path(cfg)
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def pm_dir(cfg=None):
    return config_dir(cfg) / "pm"


def markers_dir(cfg=None):
    return pm_dir(cfg) / ".boss-sessions"


def state_dir(cfg=None):
    return pm_dir(cfg) / ".pulse"


def frontier_cache(track, source, cfg=None):
    """Where the last `frontier.py --json` of this track's GitHub graph is kept.

    Keyed by the source too, so a track moved to another graph never reads the
    old one's tickets. `boss-goal check` writes the same file with bash (a
    `sha1sum` of the source's bytes); test_bash_agreement.py keeps the two equal.
    """
    key = hashlib.sha1(source.encode("utf-8")).hexdigest()[:10]
    return state_dir(cfg) / ("%s.%s.frontier.json" % (track, key))


def cached_frontier(track, source, cfg=None):
    """(frontier output, error, age in seconds) from this graph's cache.

    (None, None, None) when nothing was read yet; (None, its text, age) when the
    cache holds an error instead of a frontier."""
    cache = frontier_cache(track, source, cfg)
    try:
        age = time.time() - cache.stat().st_mtime
        text = cache.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None, None, None
    try:
        out = json.loads(text)
        out["tickets"]
        return out, None, age
    except (ValueError, KeyError, TypeError):
        return None, text.strip()[:300] or "empty frontier cache", age


def refresh_frontier(track, source, frontier_py, timeout, cfg=None):
    """Read a GitHub graph again into its cache; None, or the error of a failed read.

    A failed read never replaces a good frontier: GitHub down for a minute must
    not turn the graph "broken". With no cache at all, the error is written: it
    is what the boss needs to see. A read slower than `timeout` raises
    subprocess.TimeoutExpired and writes nothing."""
    cache = frontier_cache(track, source, cfg)
    r = subprocess.run([sys.executable, str(frontier_py), "--json", source],
                       capture_output=True, text=True, timeout=timeout)
    if r.returncode == 0 or not cache.exists():
        state_dir(cfg).mkdir(parents=True, exist_ok=True)
        tmp = cache.with_suffix(".tmp%d" % os.getpid())
        tmp.write_text(r.stdout if r.returncode == 0 else r.stderr, encoding="utf-8")
        os.replace(tmp, cache)
    if r.returncode == 0:
        return None
    return (r.stderr or r.stdout).strip()[:300] or "frontier.py exit %d" % r.returncode


def parks_path(track, cfg=None):
    """Where this track's parks are kept: `pm/.pulse/<track>.parks.json` (park.py owns the format)."""
    return state_dir(cfg) / (track + ".parks.json") if valid_track(track) else None


def gh_cache_path(track, cfg=None):
    """Where park.py keeps the last `gh pr view` of each PR a park waits on."""
    return state_dir(cfg) / (track + ".gh.json") if valid_track(track) else None


def version_gap_cache(cfg=None):
    """Where version_gap.py keeps the released version it last read from GitHub."""
    return state_dir(cfg) / "version-gap.json"


def bg_workers_path(track, cfg=None):
    """`pm/<track>.bg-workers`: the ledger of the track's background workers, or None.

    One JSON object per line: sid, jobId, name, cwd, model, role, spawned_at[, autocompact][, socket].
    A retired worker's line is removed: every line left stands for a worker (`bg_workers` says which it takes)."""
    return pm_dir(cfg) / (track + ".bg-workers") if valid_track(track) else None


# A job id reaches commands as an argument (`claude logs <jobId>`): a plain word, never an
# option. `claude --bg` gives 8 hex characters. What a park takes as a name is `park.py`'s call.
JOB_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


def _bg_lines(path):
    """`(line number, row)` for every line of a ledger that is a JSON object with a sid and a
    jobId. Any other line is skipped, so a half-written line loses only itself."""
    try:
        # Bytes, line by line: a write cut inside a character must lose that line only.
        lines = path.read_bytes().splitlines()
    except OSError:
        return
    for number, line in enumerate(lines, 1):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and all(isinstance(row.get(k), str) and row[k] for k in ("sid", "jobId")):
            yield number, row


def _bg_rows(path):
    """{sid: (the sid's line numbers, its last row)} of a ledger."""
    found = {}
    for number, row in _bg_lines(path):
        found[row["sid"]] = (found.get(row["sid"], ((),))[0] + (number,), row)
    return found


def bg_workers(cfg=None):
    """`(track, row)` for every background worker in every ledger, one row per sid of a ledger,
    the last one.

    A row whose job id is not a plain word keeps its place: the row comes back with `jobId`
    empty (the id is not to be repeated where it could be copied into a command) and `lines`,
    the ledger lines of its sid, which the owner has to put right. Every other row has no `lines`."""
    found = []
    for path in sorted(pm_dir(cfg).glob("*.bg-workers")):
        track = path.name[:-len(".bg-workers")]
        if not valid_track(track):
            continue
        for lines, row in _bg_rows(path).values():
            row = {k: v for k, v in row.items() if k != "lines"}    # ours to set, never the file's
            if not JOB_RE.fullmatch(row["jobId"]):
                row = dict(row, jobId="", lines=lines)
            found.append((track, row))
    return found


def _bg_rewrite(track, change, cfg):
    """Replace the track's ledger by `change(lines)`, under a lock shared by every ledger.
    Lines stay raw bytes, so one that cannot be read survives a write of another."""
    path = bg_workers_path(track, cfg)
    if path is None:
        raise ValueError("not a track name: %r" % track)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.parent / ".bg-ledger.lock", "a") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            lines = path.read_bytes().splitlines()
        except FileNotFoundError:
            lines = []
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".bg-", suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(b"".join(x + b"\n" for x in change(lines)))
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)


def bg_add(track, row, cfg=None):
    _bg_rewrite(track, lambda lines: lines + [json.dumps(row).encode()], cfg)


def bg_remove(track, sid, cfg=None):
    def other(line):
        try:
            return json.loads(line).get("sid") != sid
        except (ValueError, AttributeError):
            return True
    _bg_rewrite(track, lambda lines: [x for x in lines if other(x)], cfg)


def valid_track(track):
    return bool(track) and bool(TRACK_RE.fullmatch(track)) and ".." not in track


def objective_path(track, cfg=None):
    """`pm/<track>.goal.md`, or None when `track` is not a plain track name."""
    return pm_dir(cfg) / (track + ".goal.md") if valid_track(track) else None


def tracker_path(track, cfg=None):
    """`pm/<track>.md`, or None when `track` is not a plain track name."""
    return pm_dir(cfg) / (track + ".md") if valid_track(track) else None


def _read(path):
    if path is None:
        return None
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def read_objective(track, cfg=None):
    """The objective's text, or None when it is missing, unreadable or the track is invalid."""
    return _read(objective_path(track, cfg))


def read_tracker(track, cfg=None):
    """The tracker's text, or None when it is missing, unreadable or the track is invalid."""
    return _read(tracker_path(track, cfg))


def open_tracks(cfg=None, pm=None):
    """`(track, tracker_path, objective_text_or_None, reason)` for every tracker in `pm/`.

    Objectives (`.goal.md`), archives (`.archive.md`) and dot files are not
    tracks. `reason` is None when the objective was read, "no goal file" when
    there is none, "goal unreadable: <why>" when it cannot be read. Whether the
    objective says OPEN is the caller's to judge: the store keeps no format.
    `pm` names the directory outright (the ladder's `BOSS_LADDER_PM`); the
    listing is in sorted path order, and a name is a track whatever it looks
    like, as it always was. The objective is read with replacement, so a stray
    byte in it does not hide the track.
    """
    pm = Path(pm) if pm is not None else pm_dir(cfg)
    for md in sorted(pm.glob("*.md")):
        name = md.name
        if name.startswith(".") or name.endswith((".goal.md", ".archive.md")):
            continue
        track = name[:-3]
        goal = pm / f"{track}.goal.md"
        if not goal.exists():
            yield track, md, None, "no goal file"
            continue
        try:
            text = goal.read_text(errors="replace")
        except OSError as exc:
            yield track, md, None, f"goal unreadable: {exc}"
            continue
        yield track, md, text, None


def _marker(sid, cfg):
    if not sid or not SID_RE.fullmatch(sid):
        return None
    return markers_dir(cfg) / sid


def is_boss(sid, cfg=None):
    """True when this session has a marker: a regular file of this user."""
    path = _marker(sid, cfg)
    if path is None:
        return False
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid()


def track_of(sid, cfg=None):
    """The track in this session's marker, or "" when it has none or a bad one."""
    if not is_boss(sid, cfg):
        return ""
    try:
        lines = _marker(sid, cfg).read_text(encoding="utf-8").strip().splitlines()
    except (OSError, ValueError):
        return ""
    track = lines[0].strip() if lines else ""
    return track if valid_track(track) else ""


def marked_tracks(cfg=None):
    """The tracks named in the boss markers: the only tracks whose parks a pulse reads."""
    try:
        names = os.listdir(markers_dir(cfg))
    except OSError:
        return set()
    return {t for t in (track_of(n, cfg) for n in names if SID_RE.fullmatch(n)) if t}


def register(sid, track="", cfg=None):
    """Mark the session a boss, with its track when it has one. Atomic."""
    path = _marker(sid, cfg)
    if path is None:
        raise ValueError("not a session id: %r" % sid)
    if track and not valid_track(track):
        raise ValueError("not a track name: %r (lowercase letters, digits, . _ -)" % track)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".marker-")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(track + "\n" if track else "")
    os.replace(tmp, path)


def state_path(sid, kind, cfg=None):
    """Where this session's state of this kind lives: `pm/.pulse/<sid><suffix>`."""
    if not sid or not SID_RE.fullmatch(sid):
        raise ValueError("not a session id: %r" % sid)
    if kind not in STATE_KINDS:
        raise ValueError("not a state kind: %r (%s)" % (kind, ", ".join(sorted(STATE_KINDS))))
    return state_dir(cfg) / (sid + STATE_KINDS[kind])


def read_state(sid, kind, cfg=None):
    """The state as it is now, `{}` when the file is missing, unreadable or not an object."""
    return read_json(state_path(sid, kind, cfg))


def update_state(sid, kind, fn, cfg=None):
    """Read the state, let `fn` change it, write it back. Returns the new state.

    `fn(state)` changes the dict in place or returns a new one. The whole round
    trip holds `flock` on one lock file beside the state files, so two hooks of
    one session never lose each other's update. The lock is its own file with no
    UUID in its name, never the state file: reap deletes state files, and a lock
    taken on a deleted inode would let a second process lock a new file at once.
    The new JSON goes to a temp file in the same directory and replaces the old
    one, so a `fn` that raises, or a crash, leaves the old file as it was.

    A directory that cannot be written is not an error: the hook still has to
    exit 0, so `fn` runs on whatever could be read and its result is returned.
    A lock that cannot be taken is the same: the update is still written, unlocked.
    Dropping it would freeze the counter for good, which is worse than the rare
    lost count of a race.
    """
    return update_json(state_path(sid, kind, cfg), fn)


def read_json(f):
    """The object in this file, `{}` when it is missing, unreadable or not an object."""
    try:
        st = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return st if isinstance(st, dict) else {}


def update_json(f, fn, strict=False):
    """`update_state`'s round trip on any JSON object file under `pm/.pulse/`: same lock, same atomic write.

    A failed write is swallowed (the state is a cache) unless `strict`, which raises the OSError."""
    lock = None
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        lock = open(f.parent / LOCK_NAME, "a")
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
    except OSError:
        if lock is not None:
            lock.close()
        lock = None
    try:
        state = read_json(f)
        new = fn(state)
        if not isinstance(new, dict):
            new = state
        tmp = None
        try:
            fd, tmp = tempfile.mkstemp(dir=f.parent, prefix=".state-", suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(json.dumps(new))
            os.replace(tmp, f)
        except OSError:
            if tmp:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
            if strict:
                raise
        return new
    finally:
        if lock is not None:
            lock.close()


def reap_candidates(cfg=None):
    """`(path, session_id)` for every file in the boss-file and `.pulse/` directories
    whose name holds a session UUID, the id lower-cased.

    A name with no UUID is never returned: that is what keeps files such as
    `jev.log` out of reap's reach. A UUID anywhere in the name counts, as it
    always has; symlinks and directories do not.
    """
    for d in (markers_dir(cfg), state_dir(cfg)):
        if not d.is_dir():
            continue
        for p in d.iterdir():
            if p.is_symlink() or not p.is_file():
                continue
            m = UUID.search(p.name)
            if m:
                yield p, m.group(0).lower()


def main(argv):
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    cmd = argv[0] if argv else ""
    if cmd == "register" and len(argv) <= 2:
        try:
            register(sid, argv[1] if len(argv) == 2 else "")
        except (ValueError, OSError) as exc:
            print("boss-marker: %s" % exc, file=sys.stderr)
            return 1
        return 0
    if cmd == "track" and len(argv) == 1:
        track = track_of(sid)
        if not track:
            return 1
        print(track)
        return 0
    if cmd == "is-boss" and len(argv) == 1:
        return 0 if is_boss(sid) else 1
    print(next(p for p in __doc__.split("\n\n") if "boss-marker register" in p), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
