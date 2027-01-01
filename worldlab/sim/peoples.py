"""Two founding peoples on one island. Everything not written here is the base engine.

Assumptions (mechanisms and rates, never outcomes):
- Each people starts with its own language and seven customs. A child takes each one from either parent;
  adults slowly copy neighbours in their own village.
- Villages of the two peoples do not exist for each other until they meet; meeting depends on distance.
- After contact each pair of villages has a level of trust. It drifts towards how alike they are, rises with
  trade and falls after war. Trust opens the way for trade, moving, marriage, ideas and also disease,
  and it lowers the risk of war. Anger itself still comes only from crowding and missing wood.
"""
from dataclasses import dataclass
import numpy as np
from .engine import Rules, Settlement, Simulation, LOCI

CUSTOMS = ("language", "food", "dress", "burial", "music", "houses", "names", "feasts")


@dataclass
class PeopleRules(Rules):
    together: bool = False                     # control: the same two peoples land on one beach
    first_trust: float = .35
    food_per_person: float = 3.0


class TwoPeoples(Simulation):
    PER_AGENT = Simulation.PER_AGENT + ("anc", "cul")

    def _founders(self):
        super()._founders(); n = self.r.founders; h = n // 2; self.events.clear()
        self.anc = np.repeat([0.0, 1.0], [h, n - h]); self.cul = np.repeat(self.anc[:, None], len(CUSTOMS), 1).astype(np.int8)
        self.fem = np.arange(n) % 2 == 0; a = self.sett[0]; sites = [a]
        if not self.r.together:
            S = self.suit(); d = np.hypot(*(np.indices(S.shape) - np.array([a.y, a.x])[:, None, None])) * self.cell_km
            far = S * (d > .6 * d[self.land].max()); i = np.unravel_index(np.argmax(far), far.shape)
            b = Settlement(1, int(i[0]), int(i[1]), 0, -1, houses=n - h); a.houses = h; self.sett.append(b); self.home[h:] = 1; sites.append(b)
        self.trust, self.met, self.traded, self.cross_wars, self.cross_dead = {}, set(), 0, 0, 0
        if len(sites) == 2: self.apart = round(float(self.dist(*sites)), 1)
        for s in sites: self.log(0, "landing", 1, settlement=s.id, pop=int((self.home == s.id).sum()), y=s.y, x=s.x)
        self._profile()

    # ------------------------------------------------------------ who a village is
    def _profile(self):
        n = np.maximum(np.bincount(self.home, minlength=len(self.sett)), 1)
        self.vc = np.stack([np.bincount(self.home, self.cul[:, k], len(self.sett)) / n for k in range(len(CUSTOMS))], 1)
        self.va = np.bincount(self.home, self.anc, len(self.sett)) / n

    def alike(self, a, b): return 1 - float(np.abs(self.vc[a.id] - self.vc[b.id]).mean())
    def key(self, a, b): return (min(a.id, b.id), max(a.id, b.id))
    def link(self, a, b): return self.trust.get(self.key(a, b), 0.0)
    def anger(self, a, b): k = self.key(a, b); return 2.2 - 1.6 * self.trust[k] if k in self.trust else 0.0
    def cross(self, a, b): return (self.va[a.id] < .5) != (self.va[b.id] < .5)

    def _inherit(self, mum, dad):
        g = self.rng; k = len(mum); pick = g.random((k, len(CUSTOMS))) < .5
        self.births = getattr(self, "births", 0) + k; self.mixed_births = getattr(self, "mixed_births", 0) + int((np.abs(self.anc[mum] - self.anc[dad]) > .5).sum())
        self.cul = np.concatenate([self.cul, np.where(pick, self.cul[mum], self.cul[dad])]); self.anc = np.concatenate([self.anc, (self.anc[mum] + self.anc[dad]) / 2])

    def _new_village(self, new, parent):
        for (a, b), v in list(self.trust.items()):
            if parent.id in (a, b): self.trust[(b if a == parent.id else a, new.id)] = v
        self.trust[(parent.id, new.id)] = .9; self.vc = np.vstack([self.vc, self.vc[parent.id]]); self.va = np.append(self.va, self.va[parent.id])

    def _war_done(self, t, a, b, killed):
        k = self.key(a, b); self.trust[k] = max(0, self.trust[k] - .4); self.events[-1]["cross"] = bool(self.cross(a, b))
        if self.cross(a, b): self.cross_wars += 1; self.cross_dead += killed

    def _conflict(self, t, crowd):
        self._contact(t); super()._conflict(t, crowd)

    def _contact(self, t):
        g = self.rng; self._profile(); live = self.live()
        # customs: a few adults a year copy somebody in their own village
        who = np.where((g.random(len(self.age)) < .02) & (self.age > 5))[0]; tr = g.integers(0, len(CUSTOMS), len(who))
        self.cul[who, tr] = g.random(len(who)) < self.vc[self.home[who], tr]
        for i, a in enumerate(live):
            for b in live[i + 1:]:
                k = self.key(a, b); d = self.dist(a, b)
                if k not in self.trust:
                    if g.random() >= .06 * np.exp(-d / 2.5): continue
                    self.trust[k] = self.r.first_trust if self.cross(a, b) else .8
                    if self.cross(a, b) and not self.met: self.log(t, "contact", 1, a=a.id, b=b.id, km=round(float(d), 1))
                    if self.cross(a, b): self.met.add(k)
                near = np.exp(-d / (4 * (1 + a.fx("trade"))))
                if g.random() < .5 * near * self.trust[k]:
                    self.trust[k] = min(1, self.trust[k] + .03 * (1 - self.trust[k])); a.timber_short *= .97; b.timber_short *= .97
                    if self.cross(a, b):
                        self.traded += 1
                        if self.traded == 1: self.log(t, "first_trade", .8, a=a.id, b=b.id)
                self.trust[k] += .03 * near * (self.alike(a, b) - self.trust[k])

    def _bookkeeping(self, t):
        super()._bookkeeping(t); x = self.stats[-1]
        if not len(self.age): return
        self._profile(); live = self.live(); pr = [(a, b) for i, a in enumerate(live) for b in live[i + 1:] if self.key(a, b) in self.trust and self.cross(a, b)]
        mix = (self.anc > .1) & (self.anc < .9)
        x.update(a=int((self.anc <= .1).sum()), b=int((self.anc >= .9).sum()), mixed=int(mix.sum()), anc=round(float(self.anc.mean()), 3), language=round(float(self.cul[:, 0].mean()), 3), customs=[round(float(v), 3) for v in self.cul.mean(0)],
                 villages_a=sum(self.va[s.id] < .5 for s in live), villages_b=sum(self.va[s.id] >= .5 for s in live), trust=round(float(np.mean([self.trust[self.key(*p)] for p in pr])), 3) if pr else None, trades=self.traded, cross_wars=self.cross_wars, cross_dead=self.cross_dead, mixed_births=getattr(self, "mixed_births", 0))
        x["villages_a"], x["villages_b"] = int(x["villages_a"]), int(x["villages_b"])
        if t % 5 == 0: x["share_b"] = {str(v.id): round(float(self.va[v.id]), 3) for v in live}      # ancestry of every village, for the map colours
        if x["mixed_births"] and "mixb" not in self.flags: self.flags["mixb"] = t; self.log(t, "first_mixed_child", .9)
        for q in (.1, .5, .9):
            if x["mixed"] / x["pop"] > q and ("mx", q) not in self.flags: self.flags[("mx", q)] = t; self.log(t, "mixed", .6, share=q)
        for q, w in ((0, "b"), (1, "a")):
            if x["language"] == q and "lang" not in self.flags: self.flags["lang"] = t; self.log(t, "language_lost", 1, people=w)


def summary(s):
    e = s.events; y = lambda k: next((x["year"] for x in e if x["kind"] == k), None); z = s.stats[-1]; w = [x for x in e if x["kind"] == "war"]
    return dict(seed=s.r.seed, together=s.r.together, apart=getattr(s, "apart", 0), pop=z["pop"], villages=z["settlements"], contact=y("contact"), trade=y("first_trade"), child=y("first_mixed_child"), half_mixed=next((x["year"] for x in e if x["kind"] == "mixed" and x["share"] == .5), None),
                wars=len(w), cross=s.cross_wars, first_war=w[0]["year"] if w else None, first_cross=next((x["year"] for x in w if x["cross"]), None), dead=sum(x["killed"] for x in w), lang=z.get("language"), lang_lost=y("language_lost"), mixed=round(z.get("mixed", 0) / max(z["pop"], 1), 3), anc=z.get("anc"), trust=z.get("trust"), cross_dead=s.cross_dead, a=z.get("a"), b=z.get("b"), customs=z.get("customs"),
                sites=[(int(v.y), int(v.x)) for v in s.sett[:1 if s.r.together else 2]],
                gone={p: next((x["year"] for x in s.stats if x.get(p) == 0), None) for p in "ab"})


def one(seed, together, base):
    s = TwoPeoples(PeopleRules(**{**base, "seed": seed, "together": together})).run(); return summary(s)


if __name__ == "__main__":                     # python -m worldlab.sim.peoples two_civilizations: the recorded island, 16 islands, 16 controls
    import json, sys
    from concurrent.futures import ProcessPoolExecutor
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]; ep = sys.argv[1]; out = root / "runs" / ep / "sim"; base = json.loads((root / "experiments" / ep / "rules.json").read_text())
    with ProcessPoolExecutor() as ex:
        jobs = [ex.submit(one, n, t, base) for t in (False, True) for n in range(1, 17)]
        TwoPeoples(PeopleRules(**base)).run().save(out); (out / "ensemble.json").write_text(json.dumps([j.result() for j in jobs], indent=1))
