"""What people do at eye level. Each act poses one person for time t; hands go where the work is."""
import math
import numpy as np
from .body import rotx, rotz
from .person import sm, mix

E = lambda x: 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, x)))


def stand(p, t, seed=0, look=0.0, talk=0.0):
    k = p.w.k; a = math.sin(t * .55 + seed); b = math.sin(t * 1.9 + seed * 2); g = talk * (.5 + .5 * math.sin(t * .8 + seed * 3)); an = .045 * p.w.H; hx = p.w.hw
    hands = None
    if talk: hands = {"R": np.array([-.20 * k, -.28 * k - .05 * b * g, p.w.hipz + (.14 + .10 * g) * k])}
    return p.pose(hip=(.022 * a * k, .0, -.008 - .005 * abs(a)), pel=(.01, .05 * a, .03 * a), bend=(.03 + .008 * math.sin(t * 1.6 + seed), -.06 * a, -.05 * a), head=(.02 + .05 * b * talk, look + .12 * math.sin(t * .37 + seed), .03 * a), hang=(.05 + .02 * b, .02), hands=hands, feet={"R": ((-hx * 1.15, -.03, an), 0, -.12), "L": ((hx * 1.15, .03, an), 0, .12)})


def carry(p, dist, v=1.05, kind="arms"):
    """Walking with a load: held in both arms, or on the right shoulder with one hand up."""
    k = p.w.k; w = p.w
    if kind == "arms": z = w.hipz + .17 * k; return p.walk(dist, v, hands={"R": np.array([-.185 * k, -.27 * k, z]), "L": np.array([.185 * k, -.27 * k, z])}, lean=.02, elbows=((-.7, .6, -.5), (.7, .6, -.5)), palms=((.8, 0, .6), (-.8, 0, .6)))
    return p.walk(dist, v, hands={"R": np.array([-.25 * k, -.22 * k, w.shz + .01 * k])}, lean=.06, head=(0, .10, .07), elbows=((-.7, -.6, -.5), None))


def reap(p, t, seed=0, period=2.1):
    """Left hand gathers stalks, right hand draws the sickle through, then both lay the bunch aside."""
    k = p.w.k; u = ((t + seed * .7) % period) / period; an = .045 * p.w.H; reach = E(u / .25) * (1 - E((u - .62) / .30)); cut = E((u - .28) / .30) * (1 - E((u - .70) / .28)); rise = E((u - .55) / .2) * (1 - E((u - .82) / .18))
    L = np.array([.16, -.42, .78]) * k + np.array([.02, -.24, -.10]) * k * reach + np.array([.16, .18, .06]) * k * rise; R = np.array([-.30, -.42, .55]) * k + np.array([.0, -.28, -.10]) * k * reach + np.array([.42, .10, .02]) * k * cut
    return p.pose(hip=(.02 * math.sin(u * 6.28) * k, .10 * k, -.10 * k), pel=(.50 + .05 * reach - .08 * rise, .06 * cut, 0), bend=(.55 + .06 * reach - .12 * rise, .14 * cut - .06, 0), head=(-.32, -.05, 0), hands={"R": R, "L": L}, feet={"R": ((-.15 * k, .16 * k, an), .0, -.2), "L": ((.14 * k, -.20 * k, an), 0, .1)}, elbows=((-.8, .5, .1), (.8, .5, .1)))


def throw(p, t, seat, pot, r, h, lean=.34):
    """Sitting at the wheel: wet hands hold the wall of the turning pot and draw it up."""
    k = p.w.k; u = .5 - .5 * math.cos(t * .75); z = pot[2] + mix(.35, .86, u) * h; d = .006 * math.sin(t * 2.3); w = p.w; an = .045 * w.H; hipd = seat - w.hipz + .07 * k; q = r + .030
    return p.pose(hip=(0, .0, hipd), pel=(-.05, 0, 0), bend=(lean + .05 + .012 * math.sin(t * 1.4), .0, .01 * math.sin(t * .6)), head=(.44 + .03 * math.sin(t * .5), .05 * math.sin(t * .33), .05), hands={"R": np.array([pot[0] - q * .93, pot[1] + .135 * k, z + .05 + d]), "L": np.array([pot[0] + q * .93, pot[1] + .135 * k, z + .065 - d])}, feet={"R": ((-.33 * k, -.40 * k, an), 0, -.35), "L": ((.33 * k, -.40 * k, an), 0, .35)}, knees=((-.9, -.9, .5), (.9, -.9, .5)), elbows=((-.8, .2, -.7), (.8, .2, -.7)), palms=((.95, -.2, -.1), (-.95, -.2, -.1)), gaze=(.38, 0))


def strike(p, t, target, seed=0, period=1.35, side="R", up=.62):
    """Hammering: slow lift over the shoulder, fast fall, a short rebound. Returns (pose, phase of the blow)."""
    k = p.w.k; u = ((t + seed) % period) / period; a = E(u / .52) if u < .52 else 1 - min(1, (u - .52) / .13) ** 2.2 if u < .65 else .05 * math.sin(min(1, (u - .65) / .2) * math.pi); p.swing = float(np.clip(a, 0, 1)); tg = np.asarray(target, float); hi = np.array([-.46 * k, -.14 * k, p.w.shz + .20 * k]); H = mix(tg, hi, a) + np.array([-.07 * k * math.sin(a * math.pi), -.16 * k * math.sin(a * math.pi), 0]); an = .045 * p.w.H
    return p.pose(hip=(.0, .03 * k, -.035 * k), pel=(.10 - .06 * a, -.10 * a, 0), bend=(.26 - .24 * a, -.28 * a + .10, 0), head=(.16 + .06 * a, .12 * a, 0), hands={"R": H, "L": np.array([.16 * k, -.34 * k, tg[2] + .02])}, feet={"R": ((-.15 * k, .15 * k, an), 0, -.25), "L": ((.13 * k, -.16 * k, an), 0, .1)}, elbows=((-.45, .2, -.9), (.7, .6, -.6))), (1 if .62 < u < .70 else 0)


def swing_tool(o, p, back=1.75, out=.45, grip=0.0):
    """A hammer in the right fist: level and pointing forward when it lands, tipped back and away from the head when it is raised."""
    from mathutils import Matrix
    a = p.swing; f = back * a; d = np.array([-out * math.sin(min(f, 1.57)), -math.cos(f), math.sin(f)]); d /= np.linalg.norm(d); y = np.array([0, math.sin(f), math.cos(f)]); y = y - d * (y @ d); y /= np.linalg.norm(y); R = rotz(p.yaw) @ np.stack([np.cross(y, d), y, d], 1); h = p.hand("R")[0] - R[:, 2] * grip; M = Matrix.Identity(4)
    for i in range(3):
        for j in range(3): M[i][j] = float(R[i, j])
        M[i][3] = float(h[i])
    o.matrix_world = M; return h + R[:, 2] * .33


def lift(p, t, z0, z1, T=3.0, x=.16):
    """Raising a beam with both hands from the knees to over the head."""
    k = p.w.k; u = E(t / T); z = mix(z0, z1, u); cr = max(0, (.75 * p.w.hipz - z) / p.w.hipz) + .0; an = .045 * p.w.H; y = -.36 * k + .14 * k * sm(p.w.hipz, p.w.shz + .2, z)
    return p.pose(hip=(0, .12 * k * cr, -.36 * k * cr - .02), pel=(.45 * cr + .04, 0, 0), bend=(.30 * cr - .10 * u, 0, 0), head=(-.25 * u - .1 * cr, 0, 0), hands={"R": np.array([-x * k, y, z]), "L": np.array([x * k, y, z])}, feet={"R": ((-.14 * k, .06, an), 0, -.2), "L": ((.14 * k, -.08, an), 0, .2)}, elbows=((-.8, -.1, -.6), (.8, -.1, -.6)))
