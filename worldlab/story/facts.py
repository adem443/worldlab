"""Turns raw run output into a flat dict of checked facts. Scripts may only use numbers from here."""
import json
from pathlib import Path

W20 = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()


def two(n): return W20[n] if n < 20 else TENS[n // 10] + ("-" + W20[n % 10] if n % 10 else "")
def words(n):
    if n < 100: return two(n)
    if n < 1000: return W20[n // 100] + " hundred" + (" " + two(n % 100) if n % 100 else "")
    return words(n // 1000) + " thousand" + (" " + words(n % 1000) if n % 1000 else "")
def year_words(y): return W20[y // 100] + (" hundred" if y % 100 == 0 else (" oh-" + W20[y % 100] if y % 100 < 10 else " " + two(y % 100)))


def holds(claim, f): return bool(eval(claim, {"__builtins__": {}, "min": min, "max": max, "sum": sum, "len": len}, dict(f)))


def hook_problems(tl):
    """The first 30 seconds decide most of the audience: fast start, frequent new images, an early turn."""
    S, L = tl["shots"], tl["lines"]; out = []; T = min(30, tl["duration"])
    if L[0]["start"] > 1.0: out.append("first word later than 1 s")
    if (S[0]["end"] - S[0]["start"]) > 7: out.append("first image stays longer than 7 s")
    if sum(s["start"] < T for s in S) < T / 7: out.append("too few new images in the first 30 s")
    gaps = [b["start"] - a["end"] for a, b in zip(L, L[1:]) if a["end"] < T]
    if gaps and max(gaps) > 2.5: out.append("silence longer than 2.5 s")
    if not any(w in l["text"].lower() for l in L if l["start"] < T for w in ("then", "but", "not over", "until")): out.append("no turning point in the first 30 s")
    return out


def load(sim: Path):
    j = lambda n: json.loads((sim / n).read_text()); ev, st, ens = j("events.json"), j("stats.json"), j("ensemble.json")
    unl = [r for r in ens if r["food"] == "inf"]; wars = [e for e in ev if e["kind"] == "war"]; pl = max((e for e in ev if e["kind"] == "epidemic"), key=lambda e: e["killed"])
    f = dict(founders=st[0]["pop"], years=st[-1]["year"], final_pop=st[-1]["pop"], peak_pop=max(s["pop"] for s in st), villages_200=st[200]["settlements"],
             war_year=wars[0]["year"], war_dead=wars[0]["killed"], wars=len(wars), wars_dead=sum(w["killed"] for w in wars),
             forest_q_year=next(e["year"] for e in ev if e["kind"] == "forest" and e["remaining"] == .25), forest_min=min(s["forest"] for s in st),
             plague_year=pl["year"], plague_dead=pl["killed"], plague_share=pl["killed"] / pl["before"], islands=len(unl), islands_war=sum(r["wars"] > 0 for r in unl), islands_alive=sum(r["survived"] for r in unl))
    P = [x["pop"] for x in st]; ep = [e for e in ev if e["kind"] == "epidemic"]; kill = lambda k: sum(e["killed"] for e in ev if e["kind"] == k)
    import numpy as np
    from collections import Counter
    sn = np.load(sim / "snaps.npz"); inv = Counter(w[k] for w in wars for k in "ab")
    f.update(home_pop={int(y): round(float(sn[f"S{y}"][0][3])) for y in sn["years"]}, rivalry_max=max(Counter(tuple(sorted((w["a"], w["b"]))) for w in wars).values()), most_wars=max(inv.values()), world_techs=sorted(r["techs"] for r in unl))
    f.update(pop=P, villages=[x["settlements"] for x in st], forest=[x["forest"] for x in st], tech={e["tech"]: e["year"] for e in ev if e["kind"] == "discovery"}, tech_need={e["tech"]: e["need"] for e in ev if e["kind"] == "discovery"},
             generations=st[-1]["gen"], founder_lines=[x["founder_lines"] for x in st if x["founder_lines"]][-1], founder_lines_100=st[100]["founder_lines"], plagues=len(ep), plagues_dead=kill("epidemic"), storms_dead=kill("storm"),
             plague_years={e["year"]: (e["killed"], e["before"], e["towns"]) for e in ep}, war_years=[w["year"] for w in wars], fires=[e["year"] for e in ev if e["kind"] == "wildfire"], storms={e["year"]: e["killed"] for e in ev if e["kind"] == "storm"},
             first_founding=next(e for e in ev if e["kind"] == "founding"), last_founding=[e["year"] for e in ev if e["kind"] == "founding"][-1], founded_total=1 + sum(e["kind"] == "founding" for e in ev), forest_low_year=min(st, key=lambda x: x["forest"])["year"],
             world_final=sorted(r["final"] for r in unl), world_first_war=sorted(r["first_war"] for r in unl), war_villages=len({w[k] for w in wars for k in "ab"}), children0=next(e["children"] for e in ev if e["kind"] == "landing"))
    return f, ev, st, ens
