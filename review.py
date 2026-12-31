#!/usr/bin/env python3
"""After every 5th published episode: read YouTube results, score themes and categories, re-order what is left.

    python review.py            # does nothing until 5 more episodes are public and YouTube access is configured
Needs YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (scopes: youtube.readonly, yt-analytics.readonly).
"""
import json, os, sys, urllib.parse, urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
import catalog_db as db

EVERY = 5; MIN_VIEWS = 200; MAX_SHIFT = 5; MIN_EFFECT = .10
W = dict(hook=.45, watched=.35, subs=.20)            # the first 30 seconds weigh most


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


def http(url, data=None, tok=None):
    q = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None, headers={"Authorization": f"Bearer {tok}"} if tok else {}); return json.load(urllib.request.urlopen(q, timeout=60))


def fetch(eps):
    tok = http("https://oauth2.googleapis.com/token", dict(client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"], refresh_token=os.environ["YT_REFRESH_TOKEN"], grant_type="refresh_token"))["access_token"]; out = {}
    rep = lambda **k: http("https://youtubeanalytics.googleapis.com/v2/reports?" + urllib.parse.urlencode(dict(ids="channel==MINE", startDate="2026-12-01", endDate=str(date.today() - timedelta(days=2)), **k)), tok=tok).get("rows") or []
    for e in eps:
        c = next(c for c in e["cuts"] if c["id"] == "full")
        if c["status"] != "published": continue
        f = f"video=={c['youtube_id']}"; m = rep(metrics="views,averageViewPercentage,averageViewDuration,subscribersGained", filters=f)
        if not m or not m[0][0]: continue
        v, pct, dur, sub = m[0]; length = dur / (pct / 100) if pct else 1; curve = rep(dimensions="elapsedVideoTimeRatio", metrics="audienceWatchRatio", filters=f); t30 = 30 / length
        hook = min(curve, key=lambda r: abs(r[0] - t30))[1] if curve else 0
        out[e["slug"]] = dict(views=v, hook=hook, watched=pct, subs=1000 * sub / v)
    return out


def main():
    d = db.load(); n = sum(next(c for c in e["cuts"] if c["id"] == "full")["status"] == "published" for e in d["episodes"])
    if n < d["next_review_at"]: print(f"{n} published, next review at {d['next_review_at']}"); return
    if not os.environ.get("YT_REFRESH_TOKEN"): print("review is due, but YouTube access is not configured"); return
    rows = fetch(d["episodes"]); sc = score(rows)
    if not sc: print("review is due, but there is not enough data yet"); return
    moved, aff = reorder(d, sc); d["reviews"].append(dict(date=datetime.now(timezone.utc).strftime("%Y-%m-%d"), published=n, results=rows, scores=sc, affinity=aff, moved=moved)); d["next_review_at"] = n - n % EVERY + EVERY; db.save(d); print("moved:", moved or "nothing, differences are too small")


if __name__ == "__main__": main()
