"""One island where bodies stop at 25. Everything not written here is the base engine.

Assumptions (mechanisms and rates, never outcomes). All of them apply to the control island too:
- Without ageing the body grows to 25 and stays there. Accidents, sickness, storms, hunger and war kill as before.
- A village has a limited number of plots, one for every two people it can hold. A grown person without one waits; plots come free when the owner dies or leaves.
  People without a plot have fewer children, and they are the ones who leave to found new villages.
- A woman wants each further child less than the one before.
- A village is run by a council for life. An empty seat goes to somebody with long experience (with luck mixed in).
- Experience makes people better at solving problems for 60 years; openness to new ways halves about every 40 years
  but never falls below a fifth. A village only takes up a new idea as readily as its council is open.
  `stubborn: false` switches the loss of openness off, to see how much of a result hangs on it.
- Where many wait for a plot and no council seat has come free for long, the people outside may rise up.
"""
from dataclasses import dataclass
import numpy as np
from .engine import Rules, Simulation

CAUSES = ("age", "accident", "childhood", "sickness", "exposure", "hunger", "epidemic", "war", "storm", "uprising")


@dataclass
class AgelessRules(Rules):
    name: str = "nobody_ages"
    ageless: bool = True
    stubborn: bool = True
    food_per_person: float = 3.0
    base_fertility: float = .40             # set on the ageing control alone, so that it grows like the pilot island


class Ageless(Simulation):
    PER_AGENT = Simulation.PER_AGENT + ("pid", "yrs", "kids", "plot", "seat")

    def _founders(self):
        super()._founders(); n = self.r.founders
        self.pid = np.arange(n); self.next = n; self.yrs = self.age.astype(np.int32).copy(); self.kids = np.zeros(n, np.int32); self.plot = np.full(n, -1); self.seat = np.full(n, -1)     # village of the plot; year the council seat was taken
        self.why = "accident"; self.causes = {k: 0.0 for k in CAUSES}; self.adult_causes = {k: 0.0 for k in CAUSES}; self.lived = []; self.births = self.deaths = 0; self.calm = {0: 0}; self.risings = 0
        self.fate = {i: dict(id=i, woman=bool(self.fem[i]), age=int(self.age[i]), died=None, cause=None, children=0, seat_years=0) for i in range(n)}
        if self.r.ageless: self.age = np.minimum(self.age, 25).astype(np.int16)

    # ------------------------------------------------------------ who lives, who dies
    def kill(self, mask):
        d = np.where(mask)[0]; self.deaths += len(d)
        if len(d):
            if self.why != "year":
                self.causes[self.why] += len(d); self.adult_causes[self.why] += int((self.yrs[d] >= 18).sum())
            self.lived += [(self.now, int(y)) for y in self.yrs[d] if y >= 18]
            for i in d[self.pid[d] < self.r.founders]:
                f = self.fate[int(self.pid[i])]; f.update(died=self.now, lived=int(self.yrs[i]), children=int(self.kids[i])); f["cause"] = self.why if self.why != "year" else self.one_cause[i]
        super().kill(mask)

    def _died(self, dead, parts):
        d = np.where(dead)[0]; P = parts(); base = .0015 + .00009 * np.exp(.092 * 25); b = P.pop("body"); P = dict(age=np.maximum(b - base, 0), accident=np.minimum(b, base), **P); M = np.stack([np.broadcast_to(P[k], b.shape)[d] for k in P], 1); M = M / np.maximum(M.sum(1, keepdims=True), 1e-12); ad = self.yrs[d] >= 18
        for j, k in enumerate(P): self.causes[k] += float(M[:, j].sum()); self.adult_causes[k] += float(M[ad, j].sum())
        self.one_cause = {int(i): list(P)[int(np.argmax(M[q]))] for q, i in enumerate(d)}

    def step(self, t): self.now = t; self.why = "year"; super().step(t)
    def _epidemic(self, *a): self.why = "epidemic"; super()._epidemic(*a)
    def _conflict(self, t, crowd): self.why = "war"; super()._conflict(t, crowd); self.why = "uprising"; self._uprising(t)
    def _disaster(self, t): self.why = "storm"; super()._disaster(t)

    # ------------------------------------------------------------ families and land
    def wish(self, w): return 1 / (1 + (self.kids[w] / 5) ** 2) * np.where(self.plot[w] >= 0, 1, .4)
    def may_leave(self): return self.plot < 0

    def _inherit(self, mum, dad):
        k = len(mum); c = np.concatenate; self.births += k
        np.add.at(self.kids, mum, 1); np.add.at(self.kids, dad, 1)
        self.pid = c([self.pid, np.arange(self.next, self.next + k)]); self.next += k
        self.yrs, self.kids = c([self.yrs, np.zeros(k, np.int32)]), c([self.kids, np.zeros(k, np.int32)]); self.plot, self.seat = c([self.plot, np.full(k, -1)]), c([self.seat, np.full(k, -1)])

    def _village_life(self, t):
        g = self.rng; gone = (self.plot >= 0) & (self.plot != self.home); self.plot[gone] = -1; self.seat[gone] = -1; self.locked = {}
        for s in self.live():
            here = np.where(self.home == s.id)[0]; adult = here[self.yrs[here] >= 18]
            if not len(adult): continue
            free = int(.5 * self.capacity(s)) - int((self.plot[here] == s.id).sum()); wait = adult[self.plot[adult] < 0]; wait = wait[np.argsort(-self.yrs[wait], kind="stable")]
            if free > 0: self.plot[wait[:free]] = s.id
            self.locked[s.id] = max(len(wait) - max(free, 0), 0) / len(adult)
            if s.id not in self.calm: self.calm[s.id] = t
            seats = int(np.clip(len(here) // 60, 3, 15)); empty = seats - int((self.seat[here] >= 0).sum())
            if empty > 0:
                can = adult[(self.seat[adult] < 0) & (self.age[adult] < 75)]
                if len(can): self.seat[can[np.argsort(-(np.log(self.yrs[can] - 10.0) + g.normal(0, .5, len(can))), kind="stable")[:empty]]] = t; self.calm[s.id] = t

    def _uprising(self, t):
        g = self.rng; self._village_life(t)
        for s in self.live():
            q = self.locked.get(s.id, 0) * min((t - self.calm.get(s.id, t)) / 40, 2)
            if g.random() >= .03 * q * q: continue
            here = self.home == s.id; n = int(here.sum()); lords = here & (self.seat >= 0); dead = (lords & (g.random(len(here)) < .5)) | (here & (self.yrs >= 16) & (g.random(len(here)) < g.beta(1.5, 40)))
            if n < 30: continue
            self.risings += 1; old = self.yrs[lords].mean(); self.log(t, "uprising", min(1, .2 + dead.sum() / n), settlement=s.id, killed=int(dead.sum()), before=n, council_age=round(float(old)), founders=int((self.pid[lords] < self.r.founders).sum()), locked=round(self.locked[s.id], 3), first=self.risings == 1)
            out = lords & ~dead; self.seat[lords] = -1; self.plot[out] = -1
            new = np.where(here & ~dead & (self.plot < 0) & (self.yrs >= 18) & ~out)[0]; k = int(np.clip(n // 60, 3, 15)); self.seat[g.permutation(new)[:k]] = t; self.calm[s.id] = t; s.grievance *= .5; self.kill(dead)

    # ------------------------------------------------------------ ideas
    def openness(self): return np.maximum(.2, .5 ** (np.maximum(self.yrs - 25, 0) / 40)) if self.r.stubborn else np.ones(len(self.yrs))

    def _ideas(self, t, crowd):
        o = self.openness(); skill = 1 + np.clip(self.yrs - 15, 0, 60) / 60; keep = self.curio; ns = len(self.sett); lord = self.seat >= 0
        gate = np.bincount(self.home[lord], o[lord], ns) / np.maximum(np.bincount(self.home[lord], minlength=ns), 1); gate = np.where(gate == 0, 1, gate)
        self.curio = keep * np.sqrt(o * skill) * gate[self.home] ** .9; super()._ideas(t, crowd); self.curio = keep        # brains count with curiosity squared and a .55 power; .9 makes the council's share count once

    # ------------------------------------------------------------ the record
    def _bookkeeping(self, t):
        if t:
            self.yrs += 1
            if self.r.ageless: self.age = np.minimum(self.age, 25).astype(np.int16)
        else: self.now = 0; self._village_life(0)
        super()._bookkeeping(t); x = self.stats[-1]
        if not len(self.age): return
        ad = self.yrs >= 18; lord = self.seat >= 0; F = self.pid < self.r.founders; y = self.yrs
        for i in self.pid[F & lord]: self.fate[int(i)]["seat_years"] += 1
        for i, k in zip(self.pid[F], self.kids[F]): self.fate[int(i)]["children"] = int(k)
        rec = [v for q, v in self.lived if q > t - 50]
        x.update(adults=int(ad.sum()), children=int((~ad).sum()), births=self.births, deaths=self.deaths, mean_years=round(float(y[ad].mean()), 1) if ad.any() else 0, oldest=int(y.max()), founders=int(F.sum()), over100=int((y >= 100).sum()), over200=int((y >= 200).sum()), over500=int((y >= 500).sum()), waiting=round(float((ad & (self.plot < 0)).sum() / max(ad.sum(), 1)), 3),
                 seats=int(lord.sum()), founder_seats=int((lord & F).sum()), council_years=round(float(y[lord].mean()), 1) if lord.any() else 0, tenure=round(float(t - self.seat[lord].mean()), 1) if lord.any() else 0, landed_years=round(float(y[ad & (self.plot >= 0)].mean()), 1) if (ad & (self.plot >= 0)).any() else 0, waiting_years=round(float(y[ad & (self.plot < 0)].mean()), 1) if (ad & (self.plot < 0)).any() else 0, risings=self.risings, died_at=round(float(np.mean(rec)), 1) if rec else None,
                 causes={k: round(v) for k, v in self.causes.items()}, adult_causes={k: round(v) for k, v in self.adult_causes.items()})
        self.births = self.deaths = 0
        if t % 100 == 0 or t == self.r.years: x["ages"] = np.histogram(y, [0, 18, 50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1100])[0].tolist()
        if x["founders"] == 0 and "ff" not in self.flags: self.flags["ff"] = t; self.log(t, "last_founder", 1, **max((f for f in self.fate.values()), key=lambda f: f["died"]))


def summary(s):
    z = s.stats[-1]; e = s.events; w = [x for x in e if x["kind"] == "war"]; ep = [x for x in e if x["kind"] == "epidemic"]; at = lambda k: [s.stats[i].get(k) for i in range(0, len(s.stats), 100)]; u = [x for x in e if x["kind"] == "uprising"]
    return dict(seed=s.r.seed, ageless=s.r.ageless, stubborn=s.r.stubborn, **{k: at(k) for k in ("pop", "settlements", "techs", "founders", "founder_seats", "seats", "council_years", "tenure", "waiting", "oldest", "mean_years", "died_at", "children", "births", "deaths", "forest")}, tech={x["tech"]: x["year"] for x in e if x["kind"] == "discovery"}, last_founder=next((x["year"] for x in e if x["kind"] == "last_founder"), None),
                wars=len(w), war_dead=sum(x["killed"] for x in w), first_war=w[0]["year"] if w else None, plagues=len(ep), plague_dead=sum(x["killed"] for x in ep), risings=len(u), first_rising=u[0]["year"] if u else None, rising_dead=sum(x["killed"] for x in u), causes=z.get("causes"), adult_causes=z.get("adult_causes"), ages=z.get("ages"), top_child=max(f["children"] for f in s.fate.values()))


def one(seed, ageless, stubborn, base): return summary(Ageless(AgelessRules(**{**base, "seed": seed, "ageless": ageless, "stubborn": stubborn})).run())


if __name__ == "__main__":                     # python -m worldlab.sim.ageless nobody_ages
    import json, sys
    from concurrent.futures import ProcessPoolExecutor
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]; ep = sys.argv[1]; out = root / "runs" / ep / "sim"; base = json.loads((root / "experiments" / ep / "rules.json").read_text())
    def record(rules, name):
        s = Ageless(AgelessRules(**rules)).run()
        if name == "town": s.save(out); (out / "founders.json").write_text(json.dumps(list(s.fate.values())))
        else: (out / "control.json").write_text(json.dumps(dict(stats=s.stats, events=s.events, founders=list(s.fate.values()))))
    with ProcessPoolExecutor() as ex:
        jobs = [ex.submit(one, n, a, st, base) for a, st in ((True, True), (False, True), (True, False)) for n in range(1, 17)]
        record(base, "town"); record({**base, "ageless": False}, "control"); (out / "ensemble.json").write_text(json.dumps([j.result() for j in jobs]))
