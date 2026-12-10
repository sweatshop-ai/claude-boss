#!/usr/bin/env python3
"""Which boss worker segments could have been a subagent, and where boss tokens go.

Reuses routines/boss_efficiency_core.py to tie worker sessions to tracks (socket + name).
Per worker segment (session, start, end): what the worker did inside it.
Writes a pickle of per-segment rows and per-boss-turn rows for later analysis.
"""
import sys, re, json, pickle, collections, datetime as dt
from pathlib import Path
sys.path.insert(0, "/home/tiroir/Projects/boss-plugin/routines")
import boss_efficiency_core as core

CFG = Path.home() / ".claude"
SINCE = dt.datetime(2026, 11, 4).timestamp()
OUT = sys.argv[1]

WRITE_BASH = re.compile(r"\bgit\s+(?:-C\s+\S+\s+)?(commit|push|merge|rebase|cherry-pick|tag)\b|\bgh\s+pr\s+(create|merge|edit|comment|ready)\b|"
                        r"\bgh\s+(issue\s+(create|comment|close)|release)\b|\bgh\s+api\b[^\n]*-X\s*(POST|PATCH|PUT|DELETE)|"
                        r"\bapply\.sh\b|\bsystemctl\s+(--user\s+)?(restart|start|enable|stop)|\bscp\b|\brsync\b")
SSH = re.compile(r"\bssh\b")
SCRATCH = re.compile(r"/\.scratch/|/pm/|/tmp/|scratchpad|handoff-|/\.claude/projects/.*/memory/")


def tool_events(path):
    """Every top-level tool_use with time, plus usage per message (context size)."""
    ev, msgs = [], {}
    for line in open(path, errors="replace"):
        if '"tool_use"' not in line and '"usage"' not in line and 'cross-session' not in line and 'stop_hook' not in line and 'task-notification' not in line:
            continue
        try: d = json.loads(line)
        except ValueError: continue
        t = d.get("timestamp")
        if not t or d.get("isSidechain"): continue
        T = core.ts(t)
        m = d.get("message") or {}
        if d.get("type") == "assistant":
            if m.get("id"):
                u = m.get("usage") or {}
                msgs[m["id"]] = (T, core.usage(u), m.get("model"))
            for b in m.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    ev.append((T, b["name"], b.get("input") or {}))
    return ev, msgs


def classify(evs):
    edits_real = edits_scratch = writes = ssh = asks = agents = 0
    for T, name, inp in evs:
        if name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            fp = inp.get("file_path") or ""
            if SCRATCH.search(fp): edits_scratch += 1
            else: edits_real += 1
        elif name == "Bash":
            c = inp.get("command") or ""
            if WRITE_BASH.search(c): writes += 1
            if SSH.search(c): ssh += 1
        elif name == "AskUserQuestion": asks += 1
        elif name in ("Agent", "Task"): agents += 1
    if edits_real or writes: kind = "writes"
    elif ssh: kind = "remote-read"
    else: kind = "read-only"
    return dict(kind=kind, edits_real=edits_real, edits_scratch=edits_scratch, writes=writes, ssh=ssh, asks=asks,
                agents=agents, ntools=len(evs))


def main():
    st_path = CFG / "routines" / "state" / "boss-efficiency.json"
    state = json.loads(st_path.read_text()) if st_path.exists() else {}
    known = sorted(set(core.known_tracks(CFG, state)) | set(core.markers(CFG).values()))
    sessions = []
    paths = core.discover(CFG, SINCE)
    for i, p in enumerate(paths):
        try: r = core.scan_session(p, known)
        except OSError: continue
        if r:
            r["path"] = str(p)
            sessions.append(r)
    socks = core.resolve_sockets(sessions, state.get("socks"))
    idx = core.Index(sessions, core.markers(CFG), socks)
    {s["sid"]: s for s in sessions}
    cache = {}

    def evs_of(s):
        if s["sid"] not in cache: cache[s["sid"]] = tool_events(s["path"])
        return cache[s["sid"]]

    rows = []
    for tr, segs in idx.workers.items():
        for s, a, b in segs:
            if b < SINCE: continue
            ev, msgs = evs_of(s)
            inside = [e for e in ev if a <= e[0] < b]
            mm = [(T, u, mod) for T, u, mod in msgs.values() if a <= T < b]
            c = classify(inside)
            cost_main = sum(core.cost(u) for _, u, _ in mm)
            sub = sum(x["cost"] for x in s["subs"] if x["s"] and a <= x["s"] < b)
            ctx = [u["cr"] + u["cw"] + u["i"] for _, u, _ in mm]
            models = collections.Counter(mod for _, _, mod in mm)
            # first-turn context: what the worker loads before doing anything
            first_ctx = ctx[0] if ctx else 0
            rows.append(dict(track=tr, sid=s["sid"], name=s.get("name"), a=a, b=b, dur=b - a, cost=cost_main, sub=sub,
                             nmsg=len(mm), first_ctx=first_ctx, max_ctx=max(ctx) if ctx else 0,
                             model=models.most_common(1)[0][0] if models else None,
                             cw=sum(u["cw"] for _, u, _ in mm), cr=sum(u["cr"] for _, u, _ in mm),
                             o=sum(u["o"] for _, u, _ in mm), **c))
    boss = []
    for tr, segs in idx.bosses.items():
        for s, a, b in segs:
            if b < SINCE: continue
            ev, msgs = evs_of(s)
            mm = sorted((T, u, mod) for T, u, mod in msgs.values() if a <= T < b)
            tools = collections.Counter(n for T, n, _ in ev if a <= T < b)
            bash = collections.Counter()
            for T, n, inp in ev:
                if a <= T < b and n == "Bash":
                    c = (inp.get("command") or "").strip()
                    k = re.findall(r"(boss-[a-z-]+|team-line|paste|gh|git|tmux|sleep|cat|ls|grep|sed|python3|frontier\.py|ci_state)", c[:200])
                    bash[k[0] if k else "other"] += 1
            boss.append(dict(track=tr, sid=s["sid"], a=a, b=b, nmsg=len(mm), cost=sum(core.cost(u) for _, u, _ in mm),
                             cw=sum(u["cw"] for _, u, _ in mm), cr=sum(u["cr"] for _, u, _ in mm),
                             o=sum(u["o"] for _, u, _ in mm), i=sum(u["i"] for _, u, _ in mm),
                             ctx=[u["cr"] + u["cw"] + u["i"] for _, u, _ in mm],
                             models=collections.Counter(mod for _, _, mod in mm), tools=tools, bash=bash,
                             asks=sum(1 for T in s["asks"] if a <= T < b),
                             subs=sum(x["cost"] for x in s["subs"] if x["s"] and a <= x["s"] < b)))
    pickle.dump(dict(rows=rows, boss=boss, nsessions=len(sessions)), open(OUT, "wb"))
    print("sessions", len(sessions), "worker segments", len(rows), "boss windows", len(boss))


main()
