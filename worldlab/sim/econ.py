"""A small town economy, person by person and month by month. Nobody sets the prices: firms react to stock and vacancies.

python -m worldlab.sim.econ million_each
Money is never created or destroyed after the gift; it only moves. What decides whether somebody works, saves or starts
a business is written in TownRules, so every assumption can be named in the video.
"""
import json, sys
from dataclasses import asdict, dataclass
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class TownRules:
    adults: int = 500
    old_money: float = 30_000.0      # average savings before the gift
    gift: float = 1_000_000.0        # everybody's savings after the gift, same for all
    settle_years: int = 25           # the town runs normally this long before the gift
    years: int = 100
    horizon: float = 300.0           # months over which people would like to spread their savings
    save: tuple = (.02, .28)         # share of income kept, differs from person to person
    effort: float = .55              # typical dislike of work: higher = quits earlier
    skill_sd: float = .35
    skill_kept: float = .5           # part of skill that children take from their parents
    food_per_worker: float = 3.8     # monthly meals one worker makes, in months of food for one person
    goods_per_worker: float = 2.6
    luck_sd: float = .05             # monthly random change in how well a firm works
    bad_harvest: float = .06         # chance per year
    share: float = 1.0               # part of the adults who receive the gift, drawn by lot
    equal: bool = True               # False = control: no gift, old savings stay as they are


def gini(x):
    x = np.sort(np.maximum(x, 0)); n = len(x); return float((2 * np.arange(1, n + 1) - n - 1) @ x / (n * x.sum() + 1e-9))


class Town:
    FOOD, GOODS = 0, 1

    def __init__(s, seed, rules=None):
        s.R = R = rules or TownRules(); s.seed = seed; s.r = r = np.random.default_rng(seed); n = R.adults; s.cap = 6000
        z = lambda v=0., t=float: np.full(s.cap, v, t); s.n = n
        s.alive = z(False, bool); s.age, s.cash, s.skill, s.thrift, s.taste, s.nerve = (z() for _ in range(6)); s.job = z(-1, int); s.mate = z(-1, int); s.pa = np.full((s.cap, 2), -1); s.house = z(0, int); s.wage = z(); s.hungry = z(); s.sick = z(0, int); s.line = z(-1, int); s.home_ok = z(True, bool); s.c = z(); s.income = z()
        i = np.arange(n); s.alive[i] = True; s.age[i] = r.uniform(18, 70, n); s.skill[i] = np.exp(r.normal(0, R.skill_sd, n)); s.thrift[i] = r.uniform(*R.save, n); s.taste[i] = np.exp(r.normal(np.log(R.effort), .3, n)); s.nerve[i] = r.random(n); s.cash[i] = R.old_money * np.exp(r.normal(-.5, 1, n)); s.house[i] = 1; s.line[i] = i
        f = 400; s.f_on = np.zeros(f, bool); s.f_sec = np.zeros(f, int); s.f_own = np.zeros(f, int); s.f_p = np.zeros(f); s.f_w = np.zeros(f); s.f_cash = np.zeros(f); s.f_inv = np.zeros(f); s.f_sale = np.zeros(f); s.f_q = np.ones(f); s.f_age = np.zeros(f, int); s.f_lack = np.zeros(f); s.f_born = np.zeros(f, int)
        s.month = -R.settle_years * 12
        for k, o in enumerate(r.choice(n, 30, replace=False)): s._open(o, k % 2, 1000., 1000 * (.9 if k % 2 == 0 else .9), 8000., 24.)
        s.rent, s.hprice = 200., 30000.; s.harvest = 1.; s.log, s.events = [], []; s.hist = []; s.born_rich = None; s.closed = s.opened = 0; s.kids = []
        s._start_families()

    def _start_families(s):
        r, A = s.r, np.arange(s.n); o = A[np.argsort(s.age[A] + r.normal(0, 3, s.n))]
        for a, b in zip(o[::2], o[1::2]):
            if r.random() < .75:
                s.mate[a], s.mate[b] = b, a
                for _ in range(r.poisson(1.9)):
                    born = s.age[a] - r.uniform(20, 42)
                    if 0 < born < 18: s.kids.append((s.month - int(born * 12), a, b))

    # ---- firms
    def _open(s, o, sec, w, p, cash, sale):
        k = int(np.argmin(s.f_on))
        if s.f_on[k]: return None
        s.f_on[k] = True; s.f_sec[k] = sec; s.f_own[k] = o; s.f_w[k] = w; s.f_p[k] = p; s.f_cash[k] = cash; s.cash[o] -= cash; s.f_inv[k] = 0; s.f_sale[k] = sale; s.f_q[k] = np.exp(s.r.normal(0, .18)); s.f_age[k] = 0; s.f_lack[k] = 0; s.f_born[k] = s.month
        return k

    def _close(s, k):
        s.f_on[k] = False; s.job[s.job == k] = -1; o = s.f_own[k]; s.cash[o] += s.f_cash[k]; s.f_cash[k] = 0.; s.closed += 1

    def level(s):
        """Price of one month of ordinary life: food for one and one unit of other goods."""
        v = [np.average(s.f_p[q], weights=s.f_sale[q] + .1) if (q := s.f_on & (s.f_sec == k)).any() else np.nan for k in (0, 1)]; return v

    def wealth(s):
        w = s.cash[:s.n].copy() + s.house[:s.n] * s.hprice; np.add.at(w, s.f_own[s.f_on], s.f_cash[s.f_on] + s.f_inv[s.f_on] * s.f_p[s.f_on]); return w

    # ---- one month
    def step(s):
        R, r, n = s.R, s.r, s.n; A = np.flatnonzero(s.alive[:n]); F = np.flatnonzero(s.f_on); m = s.month
        if m == 0 and R.equal:
            s.lot = np.zeros(s.cap, bool); s.lot[A if R.share >= 1 else r.choice(A, int(len(A) * R.share), replace=False)] = True
            s.before = s.wealth(); s.cash[s.lot] = R.gift
            if R.share >= 1: s.house[A] = 1
        if m % 12 == 0: s.harvest = r.uniform(.55, .8) if r.random() < R.bad_harvest else 1.
        pf, pg = s.level(); owner = np.zeros(n, bool); owner[s.f_own[F]] = True
        # what people would like to spend
        ns = (s.age[:n] < 68); inc = s.income[:n]
        c = np.maximum(s.cash[:n], 0) / R.horizon * (1 + np.clip(s.age[:n] - 60, 0, 30) / 15) + (1 - s.thrift[:n]) * inc; s.c[:n] = .7 * s.c[:n] + .3 * c if m > -R.settle_years * 12 else c
        # work: one more month of pay must be worth more than the free time
        kids = np.zeros(n)
        for b, a1, a2 in s.kids: kids[[a for a in (a1, a2) if a >= 0]] += .25
        s.sick[:n] = np.where(s.sick[:n] > 0, s.sick[:n] - 1, np.where(r.random(n) < .004, r.integers(1, 9, n), 0))
        drive = (1 + 1.5 * s.hungry[:n] + .3 * kids) / s.taste[:n]; res = s.c[:n] / drive; can = s.alive[:n] & ns & (s.sick[:n] == 0) & ~owner
        quit_ = (s.job[:n] >= 0) & (~can | (s.wage[:n] < res * .9)); s.job[:n][quit_] = -1
        # firms plan: sell what was sold, keep six weeks of stock
        prod = np.where(s.f_sec[F] == 0, s.R.food_per_worker * s.harvest, s.R.goods_per_worker) * s.f_q[F]; want = np.maximum(s.f_sale[F] * 2.5 - s.f_inv[F], 0) * .6 + s.f_sale[F] * .4; need = want / prod; have = np.bincount(s.job[A][s.job[A] >= 0], s.skill[A][s.job[A] >= 0], len(s.f_on))[F]; gap = need - have; cost = s.f_w[F] / prod
        for k, g in zip(F, gap):                                                                         # let people go, newest need last
            if g < -1:
                w = np.flatnonzero(s.job[:n] == k); w = r.permutation(w); cs = np.cumsum(s.skill[w]); s.job[w[cs <= -g - .5]] = -1
        seek = np.flatnonzero(can & ((s.job[:n] < 0) | (r.random(n) < .05))); seek = r.permutation(seek); left = np.maximum(gap, 0).copy(); pos = {k: i for i, k in enumerate(F)}
        if len(F):
            T = r.integers(0, len(F), (len(seek), 4))
            for p, t in zip(seek, T):
                t = t[left[t] > .3]
                if not len(t): continue
                b = t[np.argmax(s.f_w[F[t]])]; w = s.f_w[F[b]] * s.skill[p]; cur = s.f_w[s.job[p]] * s.skill[p] if s.job[p] >= 0 else 0
                if w >= res[p] and w > cur * 1.05: s.job[p] = F[b]; left[b] -= s.skill[p]
        hire = np.maximum(gap, 0); short = np.where(hire > .3, left / np.maximum(hire, .3), 0); s.f_lack[F] = .6 * s.f_lack[F] + .4 * short; margin = s.f_p[F] / np.maximum(cost, 1e-9)
        s.f_w[F] *= 1 + np.where(margin > 1.08, .10 * s.f_lack[F], 0) - .012 * (s.f_lack[F] < .05) - .03 * (margin < 1.02)
        # production and pay
        wk = A[s.job[A] >= 0]; pay = s.f_w[s.job[wk]] * s.skill[wk]; bill = np.bincount(s.job[wk], pay, len(s.f_on)); oc = s.f_own; lackc = np.maximum(bill - s.f_cash, 0) * s.f_on
        for k in np.flatnonzero(lackc > 0):
            g = min(lackc[k], max(s.cash[oc[k]] * .5, 0)); s.cash[oc[k]] -= g; s.f_cash[k] += g
        sh = np.where(bill > 0, np.minimum(1, s.f_cash / np.maximum(bill, 1e-9)), 1); got = pay * sh[s.job[wk]]; s.cash[wk] += got; s.f_cash -= bill * sh; s.wage[:n] = 0; s.wage[wk] = pay; s.income[:n] = .5 * s.income[:n]; s.income[wk] += .5 * got
        lab = np.bincount(s.job[wk], s.skill[wk], len(s.f_on)); s.f_inv[F] += (lab[F] + .8) * prod * sh[F] ** .5; s.f_inv[F] *= np.where(s.f_sec[F] == 0, .93, .99)
        # homes
        need_home = np.zeros(n, bool); need_home[A] = (s.house[A] == 0) & ((s.mate[A] < 0) | (s.house[np.maximum(s.mate[A], 0)] == 0)); free = np.maximum(s.house[:n] - 1, 0) * s.alive[:n]; ten = np.flatnonzero(need_home); vac = free.sum()
        pays = ten[s.cash[ten] > s.rent]; pays = pays[:int(vac)] if len(pays) > vac else pays
        if len(pays): s.cash[pays] -= s.rent; g = s.rent * len(pays) * free / max(vac, 1); s.cash[:n] += g; s.income[:n] += .5 * g
        s.home_ok[:n] = True; s.home_ok[ten] = False; s.home_ok[pays] = True; s.rent = max(s.rent * (1 + .04 * np.clip((len(ten) - vac) / 15, -1, 1)), .02 * (pf + pg)); s.rent = min(s.rent, .45 * np.median(s.wage[wk]) if len(wk) else s.rent)
        # shopping: food first, then everything else
        eat = np.zeros(n); eat[A] = 1 + kids[A]; bud = np.clip(s.c[:n], 0, np.maximum(s.cash[:n], 0) * .5) * s.alive[:n]; poor = np.minimum(np.maximum(s.cash[:n], 0), pf * eat); s.hungry[:n] *= .6
        want_f = np.where(s.alive[:n], np.minimum(np.maximum(bud * .6, poor) / max(pf, 1e-9), eat * 1.25), 0); gotf = s._shop(0, want_f); s.hungry[:n] += .4 * np.clip(1 - gotf / np.maximum(eat, 1e-9), 0, 1) * s.alive[:n]
        rest = np.maximum(bud - gotf * pf, 0); s._shop(1, rest / max(pg, 1e-9)); s.fish = float(np.minimum(gotf / np.maximum(eat, 1e-9), 1)[A].mean())
        # price tags follow the shelf
        cover = s.f_inv[F] / np.maximum(s.f_sale[F], .5); s.f_p[F] *= 1 + np.clip((1.1 - cover) * .09, -.03, .10); s.f_p[F] = np.maximum(s.f_p[F], cost * np.where(cover > 3, .8, 1.03))
        # owners take profit; luck moves on
        buf = bill[F] * 3 + .5 * s.f_p[F] * s.f_sale[F]; out = np.maximum(s.f_cash[F] - buf, 0) * .5; s.f_cash[F] -= out; np.add.at(s.cash, s.f_own[F], out); np.add.at(s.income, s.f_own[F], .5 * out); s.f_q[F] *= np.exp(r.normal(-.002, R.luck_sd, len(F))); s.f_q[F] = np.clip(s.f_q[F], .3, 2.2); s.f_age[F] += 1
        for k, b in zip(F, bill[F]):
            o = s.f_own[k]; broke = s.f_cash[k] < .3 * b and s.cash[o] < b
            if broke or (s.f_age[k] > 6 and s.f_sale[k] * s.f_p[k] < .35 * s.f_w[k]) or (s.f_age[k] > 12 and sh[k] < .8): s._close(k)
        # somebody tries a business when the shelves are empty or the margin is fat
        for sec in (0, 1):
            q = F[(s.f_sec[F] == sec) & s.f_on[F]]; st = s.f_inv[q].sum() / max(s.f_sale[q].sum(), 1); mg = np.median(s.f_p[q] / (s.f_w[q] / (2.4 * s.f_q[q]))) if len(q) else 2; w0 = np.median(s.f_w[F]); cap0 = w0 * 8
            chance = .25 * np.clip(mg - 1.15, 0, 1) + .5 * np.clip(.8 - st, 0, 1) + (.5 if len(q) < 4 else 0) + .03
            if r.random() < chance:
                x = A[(s.cash[A] > cap0 * 1.6) & ~owner[A] & (s.age[A] < 65) & (s.nerve[A] > .6)]
                if len(x): o = r.choice(x); s.job[o] = -1; s._open(o, sec, w0 * 1.02, pf if sec == 0 else pg, cap0, max(6, np.median(s.f_sale[q]) * .5 if len(q) else 10)); s.opened += 1
        s._homes_market(A, pf, pg)
        if m % 12 == 11: s._year()
        s._record(A, wk); s.month += 1

    def _shop(s, sec, want):
        """Shoppers prefer cheap shelves; when the shelves run short everybody gets the same part of what they asked for."""
        F = np.flatnonzero(s.f_on & (s.f_sec == sec)); got = np.zeros(len(want)); D = want.sum(); dem = np.zeros(len(F))
        if not len(F) or D <= 0: return got
        money = 0.; taken = np.zeros(len(F)); rest = D
        for _ in range(3):
            w = s.f_p[F] ** -5. * (s.f_inv[F] - taken > 1e-6)
            if w.sum() == 0 or rest < 1e-6: break
            ask = rest * w / w.sum(); dem += ask if _ == 0 else 0; t = np.minimum(ask, s.f_inv[F] - taken); taken += t; rest -= t.sum()
        q = taken.sum() / D; price = (taken @ s.f_p[F]) / max(taken.sum(), 1e-9); got = want * q; bill = got * price; short = np.maximum(bill - np.maximum(s.cash[:len(want)], 0), 0); got -= short / max(price, 1e-9); bill -= short; s.cash[:len(want)] -= bill
        k = bill.sum() / max(taken @ s.f_p[F], 1e-9); s.f_cash[F] += taken * s.f_p[F] * k; s.f_inv[F] -= taken * k; s.f_sale[F] = .75 * s.f_sale[F] + .25 * np.maximum(taken, .5 * dem + .5 * taken); return got

    def _homes_market(s, A, pf, pg):
        r, R = s.r, s.R; c = s.cash; y = s.rent * 12 / s.hprice; own = s.house[A]
        mate_has = np.where(s.mate[A] >= 0, s.house[np.maximum(s.mate[A], 0)] > 0, False)
        buy = A[((own == 0) & ~mate_has & (c[A] > s.hprice * 1.15)) | ((own >= 1) & (c[A] > s.hprice * 4) & (y > .05) & (s.nerve[A] > .4) & (r.random(len(A)) < .06))]
        broke = A[(own > 0) & (c[A] < pf * 1.5)]; spare = A[(own > 1) & (r.random(len(A)) < (.01 if y > .03 else .06))]; sell = np.unique(np.r_[broke, spare]); b, q = r.permutation(buy), r.permutation(sell); k = min(len(b), len(q))
        for x, z in zip(b[:k], q[:k]):
            if x == z: continue
            c[x] -= s.hprice; c[z] += s.hprice; s.house[x] += 1; s.house[z] -= 1
        s.hprice *= 1 + .03 * np.clip((len(b) - len(q)) / 6, -1, 1); w = np.median(s.f_w[s.f_on]) if s.f_on.any() else 1000
        s.hprice = max(s.hprice, w * 6)
        s.built = getattr(s, 'built', 0)
        if not len(b) > k and len(s_ten := A[(own == 0) & ~mate_has]) > 8 and s.rent * 12 > .07 * w * 26:            # empty purse of tenants, full purse of a landlord: he builds to let
            b = A[(c[A] > w * 60) & (s.nerve[A] > .4)]; b = r.permutation(b); k = 0
        if len(b) > k and (s.hprice > w * 26 or s.rent * 12 > .07 * w * 26):                                                            # building: two years of work, paid to the people who build
            x = b[k]; fee = w * 26
            if c[x] > fee: z = r.choice(A, 12, replace=False); c[x] -= fee; c[z] += fee / 12; s.house[x] += 1; s.built += 1

    def _year(s):
        r, n = s.r, s.n; A = np.flatnonzero(s.alive[:n]); s.age[A] += 1; y = s.month // 12
        die = A[r.random(len(A)) < 1 - np.exp(-.00022 * np.exp(.083 * np.maximum(s.age[A] - 18, 0)))]
        for d in die: s._die(d)
        A = np.flatnonzero(s.alive[:n]); one = r.permutation(A[(s.mate[A] < 0) & (s.age[A] < 45)]); one = one[np.argsort(s.age[one] + r.normal(0, 3, len(one)))]
        for a, b in zip(one[::2], one[1::2]):
            if r.random() < .25 and not (set(s.pa[a]) & set(s.pa[b]) - {-1}): s.mate[a], s.mate[b] = b, a
        young = s.R.adults * .5; rate = .115 * np.clip(1 + 2.2 * (1 - (len(A) + len(s.kids)) / (s.R.adults + young)), .25, 1.7)
        for a in A:
            b = s.mate[a]
            if b > a and 20 <= s.age[a] <= 42 and r.random() < rate: s.kids.append((s.month, a, b))
        grown = [k for k in s.kids if s.month - k[0] >= 18 * 12]; s.kids = [k for k in s.kids if s.month - k[0] < 18 * 12]
        for _, a, b in grown:
            i = s.n; s.n += 1; h = s.R.skill_kept; s.alive[i] = True; s.age[i] = 18; s.skill[i] = np.exp(h * np.log(s.skill[a] * s.skill[b]) / 2 + r.normal(0, s.R.skill_sd * np.sqrt(1 - h * h / 2))); s.thrift[i] = np.clip((s.thrift[a] + s.thrift[b]) / 4 + r.uniform(*s.R.save) / 2, *s.R.save); s.taste[i] = np.exp(r.normal(np.log(s.R.effort), .3)); s.nerve[i] = r.random(); s.pa[i] = a, b; s.line[i] = s.line[a] if r.random() < .5 else s.line[b]; s.job[i] = -1
            for p in (a, b):                                                                            # a start in life from living parents
                if s.alive[p]: g = .06 * max(s.cash[p], 0); s.cash[p] -= g; s.cash[i] += g

    def _die(s, d):
        s.alive[d] = False; s.job[d] = -1; n = s.n; ch = np.flatnonzero(s.alive[:n] & ((s.pa[:n] == d).any(1))); m = s.mate[d]
        if m >= 0: s.mate[m] = -1
        young = [k for k in s.kids if d in k[1:]]
        to = np.array([m]) if m >= 0 and s.alive[m] and (young or not len(ch)) else ch if len(ch) else np.flatnonzero(s.alive[:n])
        est = s.cash[d]; s.cash[to] += est / len(to); s.cash[d] = 0
        for j in range(s.house[d]): s.house[to[j % len(to)] if len(ch) or len(to) == 1 else s.r.choice(to)] += 1
        s.house[d] = 0
        for k in np.flatnonzero(s.f_on & (s.f_own == d)):
            h = to[np.argmax(s.nerve[to])]
            s.f_own[k] = h; s.job[h] = -1
        s.income[d] = s.c[d] = s.wage[d] = s.hungry[d] = 0

    def _record(s, A, wk):
        pf, pg = s.level(); w = s.wealth()[A]; o = np.sort(w)[::-1]; can = s.age[A] < 68; tot = o.sum(); i = A[np.argmax(w)]; k = len(A)
        s.log.append(dict(m=s.month, adults=k, work=float(len(wk) / max(can.sum(), 1)), firms=int(s.f_on.sum()), owners=int(len(np.unique(s.f_own[s.f_on]))), food=pf, goods=pg, wage=float(np.median(s.wage[wk])) if len(wk) else 0., rent=s.rent, house=s.hprice, gini=gini(w), top10=float(o[:k // 10].sum() / tot), top1=float(o[:max(k // 100, 1)].sum() / tot), bottom50=float(o[k // 2:].sum() / tot), rich=float(w.max()), rich_id=int(i), median=float(np.median(w)), poor=int((s.cash[A] < 2 * pf).sum()), tenants=int((~((s.house[A] > 0) | ((s.mate[A] >= 0) & (s.house[np.maximum(s.mate[A], 0)] > 0)))).sum()), landlords=int((s.house[A] > 1).sum()), hungry=float((s.hungry[A] > .15).mean()), money=float(s.cash[:s.n].sum() + s.f_cash.sum()), opened=s.opened, closed=s.closed, kids=len(s.kids), meals=s.fish, houses=int(s.house[A].sum())))
        if s.month % 12 == 0: s.hist.append((s.month // 12, A.copy(), w.copy()))

    def run(s):
        while s.month < s.R.years * 12 + 1: s.step()
        return s


def summary(T):
    """The numbers a script may quote. Month 0 is the month of the gift."""
    o = T.R.settle_years * 12; L = T.log; a = lambda m, k: L[m + o][k]; W = [l["work"] for l in L[o:]]; M = [l["meals"] for l in L[o:]]
    before = {k: float(np.mean([l[k] for l in L[o - 12:o]])) for k in ("work", "food", "goods", "wage", "rent", "gini", "top10", "bottom50", "meals", "poor", "house")}
    last = {k: float(np.mean([l[k] for l in L[-12:]])) for k in before}; low = int(np.argmin(W[:120])); years = lambda f: next((m / 12 for m, l in enumerate(L[o:]) if f(l)), None)
    h0 = {int(i): float(w) for i, w in zip(*T.hist[T.R.settle_years][1:])}; yr, ids, w = T.hist[-1]; top = ids[np.argsort(w)[::-1]]; rich_line = [int(T.line[i]) for i in top[:10]]
    return dict(seed=T.seed, equal=T.R.equal, adults=a(0, "adults"), before=before, last=last, work_low=W[low], work_low_month=low, back_to_work=years(lambda l: l["m"] > low and l["work"] >= .95 * before["work"]), meals_low=min(M[:120]), meals_low_month=int(np.argmin(M[:120])), hungry_months=int(sum(m < .8 for m in M[:120])),
                price_x={str(y): a(y * 12, "food") / before["food"] for y in (1, 2, 5, 10, 20, 50, 100)}, goods_x={str(y): a(y * 12, "goods") / before["goods"] for y in (1, 2, 5, 10, 20, 50, 100)}, wage_x={str(y): a(y * 12, "wage") / before["wage"] for y in (1, 2, 5, 10, 20, 50, 100)}, gini={str(y): a(y * 12, "gini") for y in (0, 1, 2, 5, 10, 20, 50, 100)},
                gap_back=years(lambda l: l["gini"] >= .9 * before["gini"]), first_poor=years(lambda l: l["m"] > 0 and l["poor"] > 0), half_below=years(lambda l: l["m"] > 0 and l["median"] < 1e6), opened=a(1200, "opened") - a(0, "opened"), closed=a(1200, "closed") - a(0, "closed"), richest=float(w.max()), richest_x_median=float(w.max() / np.median(w)), rich_lines=len(set(rich_line)), money_ok=abs(a(1200, "money") / a(0, "money") - 1) < .001)


def people(seed, share=1.0):
    """Who ended up where: follows the people who were adults on the day of the gift."""
    T = Town(seed, TownRules(share=share)); S = {}
    while T.month <= T.R.years * 12:
        m = T.month; n0 = S.get("n") or T.n; T.step(); f = lambda: np.isin(np.arange(n0), T.f_own[T.f_on])
        if m == 0: S.update(n=n0, own=f())
        if m == 2: S["job"] = T.job[:n0] >= 0; S["can"] = T.age[:n0] < 66; S["work2"] = [float(S["job"][T.alive[:n0] & S["can"] & ~S["own"] & q].mean()) if (T.alive[:n0] & q).any() else None for q in (T.lot[:n0], ~T.lot[:n0])]
        if m in (12, 60, 120, 240): S[m] = T.wealth()[:n0].copy(), T.alive[:n0].copy(), f()
    b = T.before[:S["n"]]; lot = T.lot[:S["n"]]; al = S[12][1]; out = dict(seed=seed, adults=S["n"])
    for m in (12, 60, 120, 240):
        w, a, o = S[m]; i = np.flatnonzero(a); k = len(i) // 10; old = set(i[np.argsort(-b[i])[:k]]); new = i[np.argsort(-w[i])[:k]]; poor = set(i[np.argsort(b[i])[:len(i) // 2]])
        out[str(m // 12)] = dict(rich_again=len(old & set(new)) / k, from_poor_half=len(poor & set(new)) / k, owners=float(o[new].mean()), thrift=float(T.thrift[new].mean() / T.thrift[i].mean()), skill=float(T.skill[new].mean() / T.skill[i].mean()), doubled=float((w[i] > 2e6).mean()), lost=float((w[i] < 2e5).mean()), max=float(w[i].max()),
                                 lot_median=float(np.median(w[a & lot])), rest_median=float(np.median(w[a & ~lot])) if (~lot[a]).any() else None)
    w, a, _ = S[60]; q = a & S["can"] & ~S["own"]; out.update(stayed=float(np.median(w[q & S["job"]])), quit=float(np.median(w[q & ~S["job"]])), stayed_n=int((q & S["job"]).sum()))
    yr, ids, w = T.hist[-1]; i = ids[np.argmax(w)]; out["richest"] = dict(age=int(T.age[i]), wealth=float(w.max()), firms=int((T.f_own[T.f_on] == i).sum()), houses=int(T.house[i]), parents=[float(w[ids == p][0]) if (ids == p).any() else None for p in T.pa[i]]); out["lines"] = len(set(T.line[ids])); out["work_lot"], out["work_rest"] = S["work2"]; out["wage5"] = T.log[T.R.settle_years * 12 + 60]["wage"]
    return out


def _for_the_cameras(out, cfg):
    """Files the renderer expects: the island, one town on it, one line of numbers per month, wealth of every twentieth of the adults."""
    import shutil
    src = ROOT / "runs/pilot_island/sim"; shutil.copy(src / "world.npz", out / "world.npz"); d = np.load(src / "snaps.npz"); town = np.array([[0, 74., 35., 2700., 2700., .1, 1.5, 0.]]); np.savez_compressed(out / "snaps.npz", years=np.array([0, 100]), F0=d["F300"], F100=d["F300"], S0=town, S100=town)
    L, parts = {}, {}
    for name, eq in (("town", True), ("control", False)):
        T = Town(cfg["seed"], TownRules(equal=eq)).run(); o = T.R.settle_years * 12; L[name] = T.log[o - 1:]; parts[name] = [[float(q.mean()) for q in np.array_split(np.sort(w), 20)] for y, _, w in T.hist if y >= 0]
    (out / "stats.json").write_text(json.dumps([{k: l[k] for k in ("m", "adults", "kids", "work", "food", "goods", "wage", "rent", "gini", "top10", "bottom50", "median", "meals", "firms", "landlords", "tenants", "poor")} for l in L["town"]])); (out / "parts.json").write_text(json.dumps(parts)); (out / "events.json").write_text("[]"); (out / "rules.json").write_text(json.dumps(dict(cfg, economy=True)))


def _who(q): return people(*q)


def _one(q): return summary(Town(q[0], TownRules(equal=q[1])).run())


def main(slug):
    from multiprocessing import Pool
    out = ROOT / "runs" / slug / "sim"; out.mkdir(parents=True, exist_ok=True); cfg = json.loads((ROOT / "experiments" / slug / "rules.json").read_text())
    for name, eq in (("town", True), ("control", False)):
        T = Town(cfg["seed"], TownRules(equal=eq)).run(); (out / f"{name}.json").write_text(json.dumps(dict(rules=asdict(T.R), summary=summary(T), months=T.log)))
    with Pool(4) as p: R = p.map(_one, [(s, e) for e in (True, False) for s in range(1, cfg["islands"] + 1)])
    Q = [(s, h) for h in (1.0, .5) for s in range(1, cfg["islands"] + 1)]; P = Pool(4).map(_who, Q)
    _for_the_cameras(out, cfg);
    (out / "ensemble.json").write_text(json.dumps(R)); (out / "people.json").write_text(json.dumps(dict(all=P[:len(P) // 2], half=P[len(P) // 2:]))); return R


if __name__ == "__main__": main(sys.argv[1])
