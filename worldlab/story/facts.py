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


def holds(claim, f): return bool(eval(claim, {"__builtins__": {}, "min": min, "max": max, "sum": sum, "len": len, "round": round, "abs": abs}, dict(f)))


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
    if (sim / "rules.json").exists() and json.loads((sim / "rules.json").read_text()).get("economy"): return load_economy(sim)
    if (sim / "rules.json").exists() and "ageless" in json.loads((sim / "rules.json").read_text()): return load_ageless(sim)
    if (sim / "rules.json").exists() and "together" in json.loads((sim / "rules.json").read_text()): return load_peoples(sim)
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


def load_peoples(sim: Path):
    """Episode with two founding peoples (worldlab/sim/peoples.py). A = first landing, B = second."""
    j = lambda n: json.loads((sim / n).read_text()); ev, st, ens = j("events.json"), j("stats.json"), j("ensemble.json"); col = lambda k: [x.get(k) for x in st]
    first = lambda k: next(e for e in ev if e["kind"] == k); wars = [e for e in ev if e["kind"] == "war"]; cross = [e for e in wars if e["cross"]]; ep = [e for e in ev if e["kind"] == "epidemic"]; two_, one_ = ([r for r in ens if r["together"] is t] for t in (False, True))
    gone = [r for r in two_ if r["gone"]["a"] or r["gone"]["b"]]; low = min(st, key=lambda x: x["forest"])
    f = dict(years=st[-1]["year"], pop=col("pop"), a=col("a"), b=col("b"), mixed=col("mixed"), villages=col("settlements"), forest=col("forest"), trust=col("trust"), trades=col("trades"), language=col("language"), customs_end=st[-1]["customs"],
             landings=[e["pop"] for e in ev if e["kind"] == "landing"], km=first("contact")["km"], contact=first("contact")["year"], trade=first("first_trade")["year"], child=first("first_mixed_child")["year"], mixed_year={e["share"]: e["year"] for e in ev if e["kind"] == "mixed"}, gone_a=next(x["year"] for x in st if x["a"] == 0),
             foundings=[(e["year"], e["settlers"]) for e in ev if e["kind"] == "founding"], wars=len(wars), war_list=[(e["year"], e["killed"], e["cross"]) for e in wars], cross_list=[(e["year"], e["killed"]) for e in cross], dead=sum(e["killed"] for e in wars), cross_dead=sum(e["killed"] for e in cross),
             plagues=[(e["year"], e["killed"], e["before"], e["towns"]) for e in ep], plague_dead=sum(e["killed"] for e in ep), storms={e["year"]: e["killed"] for e in ev if e["kind"] == "storm"}, tech={e["tech"]: e["year"] for e in ev if e["kind"] == "discovery"}, tech_need={e["tech"]: e["need"] for e in ev if e["kind"] == "discovery"}, forest_low=low["forest"], forest_low_year=low["year"], generations=st[-1]["gen"],
             mixed_all=min(r["mixed"] for r in two_), islands=len(two_), islands_gone=len(gone), both_gone=sum(bool(r["gone"]["a"] and r["gone"]["b"]) for r in two_), gone_years=sorted(r["gone"]["a"] or r["gone"]["b"] for r in gone), gone_which=[sum(bool(r["gone"][k]) for r in two_) for k in "ab"], language_least=min(min(r["lang"], 1 - r["lang"]) for r in two_), languages_lost=sum(r["lang_lost"] is not None for r in two_),
             cross_islands=sum(r["cross"] > 0 for r in two_), child_first=sum(r["child"] < (r["first_cross"] or 9999) for r in two_), wars_all=sum(r["wars"] for r in two_), cross_all=sum(r["cross"] for r in two_), wars_together=sum(r["wars"] for r in one_), controls=len(one_), half_together=sorted(r["half_mixed"] for r in one_), half_apart=sorted(r["half_mixed"] or 9999 for r in two_), contacts=sorted(r["contact"] for r in two_), finals=sorted(r["pop"] for r in two_), first_wars_together=sorted(r["first_war"] for r in one_), first_wars=sorted(r["first_war"] for r in two_))
    return f, ev, st, ens


def load_economy(sim: Path):
    """Town economy (worldlab/sim/econ.py). Month lists are indexed by month after the gift; `old` is the average of the year before it."""
    from statistics import median
    j = lambda n: json.loads((sim / n).read_text()); town, ens, who = j("town.json"), j("ensemble.json"), j("people.json"); S = town["summary"]; o = len(town["months"]) - town["rules"]["years"] * 12 - 1; L = town["months"][o:]; C = j("control.json")["months"][o:]
    G, N = [r for r in ens if r["equal"]], [r for r in ens if not r["equal"]]; f = {k: [l[k] for l in L] for k in ("adults", "kids", "work", "food", "goods", "wage", "rent", "house", "gini", "top10", "bottom50", "median", "meals", "poor", "firms", "landlords", "tenants", "opened", "closed", "rich")}
    f.update(old=S["before"], end=S["last"], low=S["work_low"], low_month=S["work_low_month"], back=S["back_to_work"], hungry_months=S["hungry_months"], opened_all=S["opened"], closed_all=S["closed"], ctrl={k: [l[k] for l in C] for k in ("gini", "food", "wage", "work", "meals", "top10", "bottom50")}, towns=len(G), controls=len(N),
             lows=sorted(r["work_low"] for r in G), backs=sorted(r["back_to_work"] for r in G), gini_end=median(r["last"]["gini"] for r in G), gini_end_control=median(r["last"]["gini"] for r in N), real_wage=median(g["last"]["wage"] / (g["last"]["food"] + g["last"]["goods"]) / (n["last"]["wage"] / (n["last"]["food"] + n["last"]["goods"])) for g, n in zip(G, N)), price_end=sorted(r["price_x"]["100"] for r in G), more_equal=sum(g["last"]["gini"] < n["last"]["gini"] for g, n in zip(G, N)), food_end=(median(g["last"]["food"] for g in G), median(n["last"]["food"] for n in N)), wage_end=(median(g["last"]["wage"] for g in G), median(n["last"]["wage"] for n in N)), gini5=sorted(r["gini"]["5"] for r in G), money_ok=all(r["money_ok"] for r in ens), meals_lows=sorted(r["meals_low"] for r in G),
             who=who["all"][0], stayed_won=sum(r["stayed"] > r["quit"] for r in who["all"]), rich_again={y: sorted(r[y]["rich_again"] for r in who["all"]) for y in ("5", "10", "20")}, half={y: sorted(r[y]["lot_median"] / r[y]["rest_median"] for r in who["half"]) for y in ("1", "5", "10", "20")}, half_rest={y: median(r[y]["rest_median"] for r in who["half"]) for y in ("1", "5", "10", "20")}, half_lot={y: median(r[y]["lot_median"] for r in who["half"]) for y in ("1", "5", "10", "20")}, half_towns=len(who["half"]))
    f.update(half_below=S["half_below"], low_latest=max(r["work_low_month"] for r in G), half_work=(who["half"][0]["work_lot"], who["half"][0]["work_rest"]), half_wage=who["half"][0]["wage5"] / S["before"]["wage"]); f["half_mid"] = {y: median(v) for y, v in f["half"].items()}; f["again_mid"] = {y: median(v) for y, v in f["rich_again"].items()}
    return f, [], j("stats.json"), ens


def load_ageless(sim: Path):
    """Episode where bodies stop at 25 (worldlab/sim/ageless.py). Plain names = the recorded island, ctrl = its ageing twin, w = 16 islands, c = 16 twins, o = 16 islands whose people stay open to new ways."""
    from statistics import median
    j = lambda n: json.loads((sim / n).read_text()); st, ev, ens, F, C = j("stats.json"), j("events.json"), j("ensemble.json"), j("founders.json"), j("control.json")
    keys = ("pop", "settlements", "techs", "founders", "founder_seats", "seats", "council_years", "tenure", "waiting", "oldest", "mean_years", "died_at", "births", "deaths", "children", "adults", "forest", "over100", "over200", "over500", "waiting_years", "landed_years", "gen")
    def run(S, E):
        pick = lambda k: [e for e in E if e["kind"] == k]; tot = sum(S[-1]["adult_causes"].values()); w, p, u = pick("war"), pick("epidemic"), pick("uprising")
        return dict({k: [x.get(k) for x in S] for k in keys}, share={k: v / tot for k, v in S[-1]["adult_causes"].items()}, adult_deaths=tot, ages=S[-1]["ages"], wars=len(w), war_years=[e["year"] for e in w], war_dead=sum(e["killed"] for e in w), plagues=[(e["year"], e["killed"], e["before"]) for e in p], plague_dead=sum(e["killed"] for e in p), risings=[(e["year"], e["killed"], e["before"], e["council_age"]) for e in u], tech={e["tech"]: e["year"] for e in E if e["kind"] == "discovery"})
    f = run(st, ev); f["ctrl"] = run(C["stats"], C["events"]); f["first"] = sorted(F, key=lambda x: -x["died"]); f["fate"] = {x["id"]: x for x in F}; f["ctrl_last"] = max(x["died"] for x in C["founders"]); f["ctrl_children"] = max(x["children"] for x in C["founders"]); f["causes100"] = {k: sum(x["cause"] == k for x in F) for k in {x["cause"] for x in F}}
    def group(a, s):
        R = [r for r in ens if r["ageless"] == a and r["stubborn"] == s]; t = sum(sum(r["adult_causes"].values()) for r in R); m = lambda k: [median((r[k][i] if i < len(r[k]) else 0) or 0 for r in R) for i in range(11)]
        return dict(n=len(R), **{k: m(k) for k in ("pop", "techs", "council_years", "tenure", "waiting", "oldest", "died_at", "founders")}, share={k: sum(r["adult_causes"][k] for r in R) / t for k in R[0]["adult_causes"]}, last=sorted(r["last_founder"] for r in R), wars=sorted(r["wars"] for r in R), risings=sorted(r["risings"] for r in R), techs_end=sorted(r["techs"][-1] for r in R), finals=sorted(r["pop"][-1] for r in R), died=sorted(r["died_at"][-1] for r in R), councils=sorted(r["council_years"][-1] for r in R), waits=sorted(r["waiting"][-1] for r in R), oldest_end=sorted(r["oldest"][-1] for r in R), writing=sorted(r["tech"].get("writing", 9999) for r in R))
    f.update(w=group(True, True), c=group(False, True), o=group(True, False)); return f, ev, st, ens
