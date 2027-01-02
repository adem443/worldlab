#!/usr/bin/env python3
"""The channel's memory: 30 planned episodes, their cuts, and what state each is in.

    python catalog_db.py list
    python catalog_db.py set pilot_island full ready
    python catalog_db.py set pilot_island full published <youtube id>

States and their Turkish names are in STAGES. Preparation moves forward one stage at a time and may step back to be redone;
"ready" is refused until every preparation file exists. From "ready" on, GitHub Actions moves the cut; the owner publishes by hand.
Stored as JSON in git, so every change is versioned and survives any machine.
"""
import json, re, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent; DB = ROOT / "catalog/episodes.json"
STAGES = dict(planned="Bekliyor", researching="Araştırılıyor", simulating="Simülasyon çalışıyor", scripting="Senaryo hazırlanıyor", visuals="Görseller üretiliyor", ready="Render sırasında", producing="Render alınıyor", editing="Montaj yapılıyor", qc="Kalite kontrolde", produced="Yayına hazır", scheduled="Planlandı", published="Yayımlandı", analysed="Performans analiz edildi", failed="Hata: düzeltilecek")
PREP = ["planned", "researching", "simulating", "scripting", "visuals", "ready"]; WORK = ["producing", "editing", "qc"]
FLOW = {s: {*PREP[:i], PREP[i + 1]} for i, s in enumerate(PREP[:-1])}
FLOW |= {"ready": {*PREP[1:-1], "producing"}, "failed": {*PREP[1:], "producing"}, "produced": {"scheduled", "published", "visuals"}, "scheduled": {"published", "produced"}, "published": {"analysed"}, "analysed": set()}
FLOW |= {s: {*WORK, "produced", "failed"} for s in WORK}
DONE = {"produced", "scheduled", "published", "analysed"}; PUBLIC = {"published", "analysed"}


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
        if [(c["id"], c["kind"]) for c in a["cuts"]] != [("full", "long")]: raise ValueError(f"{a['slug']}: exactly one long video per episode, the channel has no Shorts")
        if any(c["status"] not in FLOW for c in a["cuts"]): raise ValueError(f"{a['slug']}: unknown status")
        a["status"] = episode_status(a)


def episode_status(e):
    """The least finished cut decides, except that work in progress and errors show first."""
    s = [c["status"] for c in e["cuts"]]
    for x in ("failed", *WORK):
        if x in s: return x
    order = [*PREP, "produced", "scheduled", "published", "analysed"]; low = min(s, key=order.index); high = max(s, key=order.index)
    return low if low != "planned" else "planned" if high == "planned" else high if high in PREP else "visuals"


def needed(cut): return [f"{cut}.json", "shots.py", "rules.json", "research.json", f"{cut}.meta.json"] + ["thumb.json", "thumb.py"]


def find(d, slug, cut):
    e = next(e for e in d["episodes"] if e["slug"] == slug); return e, next(c for c in e["cuts"] if c["id"] == cut)


def set_status(d, slug, cut, status, youtube_id=None, now=None):
    e, c = find(d, slug, cut)
    if status not in FLOW[c["status"]]: raise ValueError(f"{slug}/{cut}: {c['status']} -> {status} is not allowed")
    if status == "ready":
        for f in needed(cut):
            if not (ROOT / "experiments" / slug / f).exists(): raise ValueError(f"{slug}/{cut} is not ready: {f} is missing")
    if status == "published" and not (youtube_id or c["youtube_id"]): raise ValueError("published needs a YouTube id")
    c["status"] = status; c["youtube_id"] = youtube_id or c["youtube_id"]
    if status == "published" and cut == "full": e["youtube_id"] = c["youtube_id"]
    e["history"].append([(now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"), cut, status]); return d


def next_cut(d):
    """Strictly in plan order. An unprepared episode is never skipped and nothing is ever made twice."""
    if d.get("hold"): return None, "production is on hold: " + d["hold"]        # only the owner's approval lifts this
    for e in sorted(d["episodes"], key=lambda e: e["order"]):
        for c in e["cuts"]:
            if c["status"] in DONE: continue
            return (e, c) if c["status"] in ("ready", "failed", *WORK) else (None, f"{e['slug']}/{c['id']} is next but is still '{c['status']}'")
    return None, "all episodes are done"


def main(a):
    d = load()
    if a[:1] == ["set"]: set_status(d, *a[1:]); save(d); print("ok")
    else:
        for e in sorted(d["episodes"], key=lambda e: e["order"]): print(f"{e['order']:>2} {STAGES[episode_status(e)]:<24} {e['title']}")


if __name__ == "__main__": main(sys.argv[1:])
