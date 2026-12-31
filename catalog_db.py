#!/usr/bin/env python3
"""The channel's memory: 30 planned episodes, their cuts, and what state each is in.

    python catalog_db.py list
    python catalog_db.py set pilot_island full ready

planned -> preparing -> ready -> producing -> produced -> published      (failed -> ready after a fix)
Stored as JSON in git, so every change is versioned and survives any machine.
"""
import json, re, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent; DB = ROOT / "catalog/episodes.json"
FLOW = {"planned": {"preparing"}, "preparing": {"ready", "planned"}, "ready": {"producing", "preparing"}, "producing": {"produced", "failed", "producing"}, "failed": {"ready", "preparing", "producing"}, "produced": {"published", "preparing"}, "published": set()}
DONE = {"produced", "published"}


def load(p=DB): return json.loads(Path(p).read_text())
def save(d, p=DB): validate(d); Path(p).write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
def words(s): return set(re.findall(r"[a-z]{4,}", s.lower())) - set("simulated simulation years with that when what does have same civilization world from gave people humans".split())


def validate(d):
    E = d["episodes"]; seen = {}
    for k in ("slug", "no", "order", "title", "question", "rule_change"):
        v = [e[k] for e in E]
        if len(set(v)) != len(v): raise ValueError(f"duplicate {k}: every episode must be a different experiment")
    for i, a in enumerate(E):
        for b in E[:i]:
            x, y = words(a["title"] + a["rule_change"]), words(b["title"] + b["rule_change"])
            if len(x & y) / len(x | y) > .5: raise ValueError(f"{a['slug']} repeats {b['slug']}")
        if sum(c["kind"] == "short" for c in a["cuts"]) != 2 or sum(c["kind"] == "long" for c in a["cuts"]) != 1: raise ValueError(f"{a['slug']}: needs 1 long video and 2 shorts")
        if any(c["status"] not in FLOW for c in a["cuts"]): raise ValueError(f"{a['slug']}: unknown status")
        a["status"] = episode_status(a)


def episode_status(e):
    s = [c["status"] for c in e["cuts"]]
    for x in ("failed", "producing"):
        if x in s: return x
    if all(x == "published" for x in s): return "published"
    if all(x in DONE for x in s): return "produced"
    return "producing" if any(x in DONE for x in s) else "ready" if "ready" in s else "preparing" if "preparing" in s else "planned"


def find(d, slug, cut):
    e = next(e for e in d["episodes"] if e["slug"] == slug); return e, next(c for c in e["cuts"] if c["id"] == cut)


def set_status(d, slug, cut, status, youtube_id=None, now=None):
    e, c = find(d, slug, cut)
    if status not in FLOW[c["status"]]: raise ValueError(f"{slug}/{cut}: {c['status']} -> {status} is not allowed")
    if status == "ready":
        for f in (f"{cut}.json", "shots.py", "rules.json"):
            if not (ROOT / "experiments" / slug / f).exists(): raise ValueError(f"{slug}/{cut} is not ready: {f} is missing")
    if status == "published" and not (youtube_id or c["youtube_id"]): raise ValueError("published needs a YouTube id")
    c["status"] = status; c["youtube_id"] = youtube_id or c["youtube_id"]; e["history"].append([(now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"), cut, status]); return d


def next_cut(d):
    """Strictly in plan order. An unprepared episode is never skipped and nothing is ever made twice."""
    for e in sorted(d["episodes"], key=lambda e: e["order"]):
        for c in e["cuts"]:
            if c["status"] in DONE: continue
            return (e, c) if c["status"] in ("ready", "producing", "failed") else (None, f"{e['slug']}/{c['id']} is next but is still '{c['status']}'")
    return None, "all episodes are done"


def main(a):
    d = load()
    if a[:1] == ["set"]: set_status(d, *a[1:]); save(d); print("ok")
    else:
        for e in sorted(d["episodes"], key=lambda e: e["order"]): print(f"{e['order']:>2} {episode_status(e):<10} {e['category']:<13} {e['title']}")


if __name__ == "__main__": main(sys.argv[1:])
