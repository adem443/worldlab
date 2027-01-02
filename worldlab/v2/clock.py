"""One clock for picture, counter and voice: which year a shot shows at any moment, tied to the words that are being spoken."""
import json, re
from functools import lru_cache
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator

ROOT = Path(__file__).resolve().parents[2]
clean = lambda w: re.sub(r"[^a-z0-9-]", "", w.lower())


def points(sp, shot, lines):
    """[(seconds into the shot, year)]. An anchor is 'start', 'end', a spoken word, or a word with an offset: 'left+0.3'."""
    L = shot["end"] - shot["start"]; W = [(clean(w[0]), w[1] - shot["start"], w[2] - shot["start"]) for l in lines if l["shot"] == shot["id"] for w in l["words"]]; out = []; last = -1
    for k, y in sp.get("at") or [["start", sp["years"][0]], ["end", sp["years"][-1]]]:
        k, _, off = k.partition("+"); off = float(off or 0)
        if k == "start": t = 0.0
        elif k == "end": t = L - .5
        else:
            i = next((i for i, w in enumerate(W) if w[0] == clean(k) and w[1] > last), None)
            if i is None: raise ValueError(f"{shot['id']}: the word '{k}' is not spoken")
            t = W[i][1]
        t += off
        if out and t <= out[-1][0]: raise ValueError(f"{shot['id']}: '{k}' comes before the anchor in front of it")
        out.append((t, float(y))); last = t
    return out


def curve(sp, shot, lines):
    P = points(sp, shot, lines); t, y = zip(*P)
    if len(P) < 2 or min(y) == max(y): return lambda u: y[0]
    f = PchipInterpolator(t, y); return lambda u: float(f(min(max(u, t[0]), t[-1])))


@lru_cache(None)
def _load(ep, cut): return json.loads((ROOT / "experiments" / ep / f"{cut}.json").read_text()), json.loads((ROOT / "runs" / ep / "audio/timeline.json").read_text())


def of(ep, cut, sid): s, tl = _load(ep, cut); return curve(s["edit"]["hud"][sid], next(x for x in tl["shots"] if x["id"] == sid), tl["lines"])


NUM = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())} | {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}


def number(ws):
    """Reads a spoken number from the front of a list of words; None if there is none."""
    tot = cur = 0; n = 0
    for w in ws:
        p = [q for q in w.split("-") if q]
        if p and all(q in NUM for q in p): cur += sum(NUM[q] for q in p)
        elif w == "hundred" and n: cur = max(cur, 1) * 100
        elif w == "thousand" and n: tot += max(cur, 1) * 1000; cur = 0
        elif not (w == "and" and n): break
        n += 1
    return tot + cur if n else None


def check(spec, tl):
    """Logic errors between voice and counter: time that runs backwards, and a spoken year the counter does not show."""
    bad = []; prev = None; H = spec["edit"]["hud"]
    for sh in tl["shots"]:
        if sh["id"] not in H: continue
        f = curve(H[sh["id"]], sh, tl["lines"]); L = sh["end"] - sh["start"]; ys = [f(u) for u in np.linspace(0, L, 60)]
        if (np.diff(ys) < -1e-6).any(): bad.append(f"{sh['id']}: the years run backwards")
        if prev is not None and ys[0] < prev - .5 and not H[sh["id"]].get("flashback"): bad.append(f"{sh['id']}: starts in year {ys[0]:.0f}, but the film is already in year {prev:.0f}")
        prev = ys[-1]
        for l in tl["lines"]:
            if l["shot"] != sh["id"]: continue
            W = [(clean(w[0]), w[2] - sh["start"], w[0]) for w in l["words"]]
            for i, w in enumerate(W):
                n = number([x[0] for x in W[i + 1:]]) if w[0] == "year" else None
                if n is not None and abs(f(W[i + 1][1]) - n) > 2: bad.append(f"{sh['id']}: the voice says year {n}, the counter shows {f(W[i + 1][1]):.0f}")
    return bad
