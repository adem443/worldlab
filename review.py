#!/usr/bin/env python3
"""After every 5th published episode: score themes and categories from real results, re-order what is left.

    python review.py            # does nothing until 5 more episodes are public and their numbers are in catalog/performance.json
The owner publishes by hand, so numbers are typed in from YouTube Studio (screenshots are enough):
{"<slug>": {"views", "ctr" %, "hook" % still watching at 0:30, "watched" % viewed, "avg_seconds", "subs_gained", "comments": [notes], "shorts": {"short1": {"views", "watched"}}}}
"""
import json, sys
from collections import defaultdict
from datetime import datetime, timezone
import catalog_db as db

EVERY = 5; MIN_VIEWS = 200; MAX_SHIFT = 5; MIN_EFFECT = .10
W = dict(hook=.40, ctr=.20, watched=.25, subs=.15)     # the first 30 seconds weigh most


def score(rows):
    """Relative score per episode: 1.0 = channel average. Thinly watched videos are left out."""
    ok = {s: r for s, r in rows.items() if r["views"] >= MIN_VIEWS}
    if len(ok) < 3: return {}
    avg = {k: sum(r[k] for r in ok.values()) / len(ok) or 1 for k in W}
    return {s: sum(W[k] * r[k] / avg[k] for k in W) for s, r in ok.items()}


def affinity(eps, sc):
    """Theme and category scores, pulled towards average when there is little evidence."""
    acc = defaultdict(list)
    for e in eps:
        if e["slug"] in sc:
            for k in e["themes"] + [e["category"]]: acc[k].append(sc[e["slug"]])
    return {k: (sum(v) + 2) / (len(v) + 2) for k, v in acc.items()}


def reorder(d, sc):
    """Only untouched episodes move, at most MAX_SHIFT places, and only for a clear difference."""
    aff = affinity(d["episodes"], sc); rest = sorted((e for e in d["episodes"] if db.episode_status(e) == "planned"), key=lambda e: e["order"]); slots = [e["order"] for e in rest]
    val = {e["slug"]: sum(aff.get(k, 1) for k in e["themes"] + [e["category"]]) / (len(e["themes"]) + 1) for e in rest}
    if not val or max(val.values()) - min(val.values()) < MIN_EFFECT: return [], aff
    base = {e["slug"]: i for i, e in enumerate(rest)}; left, out = rest[:], []
    for i in range(len(rest)):
        due = [e for e in left if base[e["slug"]] + MAX_SHIFT <= i]; pool = due or [e for e in left if base[e["slug"]] - MAX_SHIFT <= i]
        p = min(pool, key=lambda e: base[e["slug"]]) if due else max(pool, key=lambda e: (round(val[e["slug"]], 3), -base[e["slug"]])); left.remove(p); out.append(p)
    moved = [(e["slug"], base[e["slug"]] + 1, i + 1) for i, e in enumerate(out) if base[e["slug"]] != i]
    for e, o in zip(out, slots): e["order"] = o
    return moved, aff


def numbers(d, raw):
    """Published episodes only; a missing number is reported, never guessed."""
    out, gaps = {}, []
    for e in d["episodes"]:
        if e["cuts"][0]["status"] not in db.PUBLIC: continue
        r = raw.get(e["slug"], {}); miss = [k for k in ("views", "ctr", "hook", "watched", "subs_gained") if r.get(k) is None]
        if miss: gaps.append(f"{e['slug']}: {', '.join(miss)}")
        elif r["views"]: out[e["slug"]] = dict(r, subs=1000 * r["subs_gained"] / r["views"])
    return out, gaps


def main():
    d = db.load(); n = sum(e["cuts"][0]["status"] in db.PUBLIC for e in d["episodes"]); f = db.ROOT / "catalog/performance.json"
    if n < d["next_review_at"]: print(f"{n} published, next review at {d['next_review_at']}"); return
    rows, gaps = numbers(d, json.loads(f.read_text()) if f.exists() else {})
    if gaps: print("review is due; numbers still needed:", *gaps, sep="\n  "); return
    sc = score(rows)
    if not sc: print("review is due, but there is not enough data yet"); return
    moved, aff = reorder(d, sc)
    for e in d["episodes"]:
        for c in e["cuts"]:
            if e["slug"] in rows and c["status"] == "published" and (c["id"] == "full" or c["id"] in rows[e["slug"]].get("shorts", {})): db.set_status(d, e["slug"], c["id"], "analysed")
    d["reviews"].append(dict(date=datetime.now(timezone.utc).strftime("%Y-%m-%d"), published=n, results=rows, scores=sc, affinity=aff, moved=moved)); d["next_review_at"] = n - n % EVERY + EVERY; db.save(d); print("moved:", moved or "nothing, differences are too small")


if __name__ == "__main__": main()
