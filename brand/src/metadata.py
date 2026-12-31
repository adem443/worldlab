"""Upload text for one cut, from the plan, the script and the voice timeline.  python -m brand.src.metadata <episode> <cut>
Needs experiments/<episode>/<cut>.meta.json: {"title", "hook", "purpose", "conditions": [...], "chapters": [[shot, label], ...], "sources": [...], "tags": [...]}"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOTE = "About this video: this is a computer simulation built on simplified models and the assumptions listed above. It shows what happened in this model. It is not a prediction about real people, places or events. All images are generated from code, and the narration voice is synthetic."


def stamp(s): return f"{int(s) // 60}:{int(s) % 60:02d}"


def build(ep, cut):
    ch = json.loads((ROOT / "brand/channel.json").read_text()); m = json.loads((ROOT / f"experiments/{ep}/{cut}.meta.json").read_text()); cat = json.loads((ROOT / "catalog/episodes.json").read_text())["episodes"]; e = next(x for x in cat if x["slug"] == ep)
    out = [m["hook"], "THE EXPERIMENT\n" + m["purpose"], "CONDITIONS\n" + "\n".join("• " + c for c in m["conditions"])]
    if m.get("chapters"):
        t = {s["id"]: s["start"] for s in json.loads((ROOT / f"runs/{ep}/audio/timeline.json").read_text())["shots"]}; c = [(0 if i == 0 else t[s], l) for i, (s, l) in enumerate(m["chapters"])]
        if len(c) < 3 or any(b[0] - a[0] < 10 for a, b in zip(c, c[1:])): raise SystemExit("chapters need at least 3 entries of 10 s or more")
        out.append("CHAPTERS\n" + "\n".join(f"{stamp(s)} {l}" for s, l in c))
    if m.get("sources"): out.append("SOURCES\n" + "\n".join("• " + s for s in m["sources"]))
    done = [x for x in cat if x.get("youtube_id") and x["slug"] != ep]; same = [x for x in done if x["category"] == e["category"]] or done
    if same: out.append("WATCH NEXT\n" + "\n".join(f"{x['title']}\nhttps://youtu.be/{x['youtube_id']}" for x in same[-2:]))
    out += [NOTE, f"Subscribe to {ch['name']} for the next world."]; d = "\n\n".join(out); used = {x["title"] for x in cat if x["slug"] != ep}
    for ok, why in ((len(m["title"]) <= 100, "title over 100 characters"), (len(d.encode()) <= 5000, "description over 5000 bytes"), (m["title"] not in used, "title already used"), (not set("<>") & set(d + m["title"]), "angle brackets"), (sum(len(x) + 2 for x in m["tags"]) <= 480, "tags too long")):
        if not ok: raise SystemExit("metadata refused: " + why)
    u = ch["upload_defaults"]; return {"snippet": {"title": m["title"], "description": d, "tags": m["tags"], "categoryId": ch["category"]["id"], "defaultLanguage": "en", "defaultAudioLanguage": "en"}, "status": {"privacyStatus": u["privacy"], "license": "youtube", "embeddable": True, "publicStatsViewable": True, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": False}}


if __name__ == "__main__":
    r = build(*sys.argv[1:3]); p = ROOT / f"runs/{sys.argv[1]}/{sys.argv[2]}.upload.json"; p.write_text(json.dumps(r, indent=1, ensure_ascii=False)); print(r["snippet"]["title"], "\n\n" + r["snippet"]["description"])
