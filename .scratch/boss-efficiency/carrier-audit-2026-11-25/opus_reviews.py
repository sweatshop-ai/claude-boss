#!/usr/bin/env python3
"""Cost of Opus reviews (Codex fallback) vs everything, 2026-11-04..now, laptop-wide.

Cost units as boss_efficiency_core.cost (input 1, cache write 1.25, cache read 0.1, output 5).
Path 1: subagents (Agent tool) whose description reads as review; model per message.
Path 2: top-level sessions started by `claude -p` (reviewer_chain fallback) whose first prompt is a review.
"""
import sys, os, re, json, glob, collections, datetime as dt, pickle
sys.path.insert(0, "/home/tiroir/Projects/boss-plugin/routines")
import boss_efficiency_core as core

SINCE = dt.datetime(2026, 11, 4).timestamp()
CUT = dt.datetime(2026, 11, 16).timestamp()
REV = core.REV_AGENT
FALLBACK = re.compile(r"opus|fallback|codex", re.I)


def scan(path):
    """-> list of (T, model, cost) per unique message, first user text, entrypoint."""
    seen, first, entry = {}, None, None
    for line in open(path, errors="replace"):
        try: d = json.loads(line)
        except ValueError: continue
        if entry is None and d.get("entrypoint"): entry = d["entrypoint"]
        t = d.get("timestamp")
        if not t: continue
        m = d.get("message") or {}
        if d.get("type") == "user" and first is None and not d.get("isSidechain"):
            c = m.get("content")
            first = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c or [] if isinstance(b, dict))
        if d.get("type") == "assistant" and m.get("id"):
            seen[m["id"]] = (core.ts(t), m.get("model"), core.cost(core.usage(m.get("usage") or {})))
    return list(seen.values()), (first or "")[:600], entry


rows = []          # (kind, T, model, cost, label)
for p in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")):
    try:
        if os.stat(p).st_mtime < SINCE: continue
    except OSError: continue
    msgs, first, entry = scan(p)
    rev = bool(re.search(r"review|bug hunt|GO or NO-GO|\[P1\]", first[:600], re.I))
    kind = "cli-review" if entry in ("sdk-cli", "sdk-py", "sdk-ts") and rev else "main"
    for T, mod, c in msgs:
        if T >= SINCE: rows.append((kind, T, mod, c, entry))
    sub = p[:-6] + "/subagents"
    if os.path.isdir(sub):
        for j in glob.glob(sub + "/*.jsonl"):
            meta = {}
            try: meta = json.load(open(j[:-6] + ".meta.json"))
            except Exception: pass
            desc = (meta.get("description") or "") + " " + (meta.get("agentType") or meta.get("subagent_type") or "")
            sm, _, _ = scan(j)
            r = bool(REV.search(desc))
            k = ("sub-review-fallback" if FALLBACK.search(desc) else "sub-review") if r else "sub-other"
            for T, mod, c in sm:
                if T >= SINCE: rows.append((k, T, mod, c, desc[:80]))
pickle.dump(rows, open(sys.argv[1], "wb"))

for lab, f in (("11-04..11-15", lambda T: T < CUT), ("11-16..now", lambda T: T >= CUT)):
    R = [r for r in rows if f(r[1])]
    tot = sum(r[3] for r in R)
    print("==", lab, "total %.0fM" % (tot / 1e6))
    agg = collections.Counter()
    for k, T, mod, c, _ in R:
        fam = "opus" if mod and "opus" in mod else "sonnet" if mod and "sonnet" in mod else "haiku" if mod and "haiku" in mod else "fable" if mod and "fable" in mod else str(mod)
        agg[(k, fam)] += c
    for (k, fam), c in sorted(agg.items(), key=lambda x: -x[1]):
        if c / tot >= 0.002: print("  %-22s %-8s %8.0fM %5.1f%%" % (k, fam, c / 1e6, 100 * c / tot))
