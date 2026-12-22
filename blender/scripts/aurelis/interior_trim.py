"""Headliner, pillars, floor, lamps, and the boot lining."""
import numpy as np
from .meshops import join, unit
from .car import Car, B_X
from .interior_kit import (Frame, X, Y, Z, bowl, circle, emblem, grid, mir, patch, rings, rounded, rrect, sides, slab,
                           smooth, spline, stitches, strip, table, tube)
from .interior_doors import BOW, CAP, REAR_X, SURF, sect, y_in
from .interior_dash import END, shape
from .registry import Component

PANO = [(.030, -.452), (.030, .452), (-1.190, .432), (-1.190, -.432)]


class Shell:
    """Finds points on the body surface so that linings follow it exactly, a fixed distance inside."""

    def __init__(self):
        c = self.car = Car('executive', .30); self.s = c.s
        self.ea, self.eb, self.ec, self.ed = c.pillar(30, False), c.pillar(74, False), c.pillar(30, True), c.pillar(72, True)
        self.gap = c.f['dlo_rear']

    def roof(self, xy, depth):
        xy = np.asarray(xy, float)
        q = xy.reshape(-1, 2); sg = np.where(q[:, 1:] < 0, -1., 1.) * [[0, 1, 0]] + [[1, 0, 1]]
        P, N = self.car.loc('xy', np.abs(q * [0, 1]) + q * [1, 0], lambda A: A['v'] > 15.5, -depth)
        P, N = P * sg, N * sg
        return P.reshape(xy.shape[:-1] + (3,)), -N.reshape(xy.shape[:-1] + (3,))

    def skin(self, u0, u1, vs, nu, depth=.031, fold=.014):
        """Lining between two edges u0(v), u1(v), with its borders folded towards the body."""
        vs = np.asarray(vs, float)
        def at(U, V):
            u = u0(V) + (u1(V) - u0(V)) * U; P, N, _, _ = self.s.frame(u.ravel(), np.asarray(V, float).ravel())
            return P.reshape(U.shape + (3,)), N.reshape(U.shape + (3,))
        U, V = np.meshgrid(np.linspace(0, 1, nu), vs, indexing='ij')
        P, N = at(U, V); m = [grid(P - N * depth, N=-N)]
        c = (P - N * depth).reshape(-1, 3).mean(0)
        for e, w in ((np.s_[0, :], np.s_[1, :]), (np.s_[-1, :], np.s_[-2, :]), (np.s_[:, 0], np.s_[:, 1]), (np.s_[:, -1], np.s_[:, -2])):
            A = P[e] - N[e] * depth; out = unit(P[e] - P[w])
            B = A + out * .003 + N[e] * .003; D = B + N[e] * fold
            m.append(grid(np.stack([A, B, D]), N=np.stack([unit(out - N[e] * .6), out, out])))
        return join(m)


def ring(S, inner, outer, ks, depth):
    """Lining between two loops of (x, y) points."""
    K = np.asarray(ks, float)[:, None, None]
    return S.roof(inner[None] * (1 - K) + outer[None] * K, depth)


def headliner(S):
    q, _ = rounded(PANO, .07, 7, step=.17)
    c = np.array([-.60, 0]); a = np.arctan2(q[:, 1] / .45, (q[:, 0] - c[0]) / .62)
    u = np.linspace(0, S.s.nu, 700); E = S.s.pos(u, np.full(700, 16.82))[:, :2]; E = np.vstack([E, (E * [1, -1])[::-1]])
    b = np.arctan2(E[:, 1] / .60, (E[:, 0] - c[0]) / .72); o = np.argsort(b)
    out = np.stack([np.interp(a, b[o], E[o, i], period=2 * np.pi) for i in (0, 1)], -1)
    ks = [0, .03, .30, .65, .97, 1]
    P, N = ring(S, q, out, ks, .036)
    P[0] -= N[0] * .005; P[-1] -= N[-1] * .005            # roll both edges up towards the roof
    away = unit(P[0] - P[2]); N[0] = unit(N[0] + away * 1.2); N[-1] = unit(N[-1] - unit(P[2] - P[-1]) * 1.2)
    lip = np.stack([P[0], P[0] - (N[2]) * .016]); rim = np.stack([P[-1] - N[2] * .010, P[-1]])
    m = [grid(P, N=N, cj=True), grid(lip, N=np.stack([away, away]), cj=True), grid(rim, N=np.stack([unit(P[-1] - P[2])] * 2), cj=True)]
    top, Nt = ring(S, q, out, [0, .5, 1], .022)
    m.append(grid(top, N=-Nt, cj=True))
    return [(join(m), 'headliner', None), (cove(S), 'light_ambient', None)]


def cove(S, depth=.0370, inset=.016):
    o, _ = rounded(PANO, .07, 7, step=.17); c = o.mean(0)
    P, N = S.roof(c + (o - c) * (1 + inset / np.array([.61, .445])), depth)
    return strip(P, N, .0050, .0026, 4, closed=True)


def pillars(S):
    arc = lambda t, r: r - np.sqrt(np.clip(r * r - (r - np.clip(t, 0, r)) ** 2, 0, None))
    d = .10                                                # glass margin in surface units
    def flare(v): return 1.1 * (arc(16.22 - v, .34) + arc(v - 13.32, .30))
    vp = np.concatenate([[13.02, 13.18, 13.32, 13.38, 13.48, 13.62], np.linspace(13.9, 15.7, 5), [15.88, 16.02, 16.12, 16.18, 16.22]])
    wsl = lambda v: S.ea(v) + .22
    front = S.skin(wsl, lambda v: S.eb(v) - d + flare(v), vp, 4)
    rear = S.skin(lambda v: S.ed(v) - S.gap + d - flare(v), lambda v: S.ec(v) - .22, vp, 5)
    rail = S.skin(wsl, lambda v: S.ec(v) - .22, [16.22, 16.45, 16.70, 16.90], 24)
    # the slim post between the doors, above the belt
    z = np.linspace(.985, 1.415, 8); xs = B_X + np.array([-.044, -.041, -.030, 0, .030, .041, .044])
    X_, Z_ = np.meshgrid(xs, z, indexing='ij')
    P, N = S.car.loc('xz', np.stack([X_.ravel(), Z_.ravel()], -1), lambda A: (A['u'] > 8) & (A['u'] < 24) & (A['v'] > 12.6) & (A['v'] < 17.3), 0)
    dep = np.repeat([.014, .030, .036, .038, .036, .030, .014], 8)
    dep = dep + .010 * np.tile(smooth(1.05, .985, z), 7)
    Q = (P - N * dep[:, None]).reshape(7, 8, 3)
    post = grid(Q, toward=(0, -1, 0))
    parts = [(join([front, rear, rail, post]), 'headliner', None)]
    # lower half of the B-pillar, between the door panels
    z = np.array([.302, .36, .45, .55, .65, .75, .82, .88, .93, .958, .974])
    a = np.array([-.0405, -.0395, -.034, -.012, .012, .034, .0395, .0405]); k = np.array([.022, .005, 0, 0, 0, 0, .005, .022])
    def fn(U, V):
        y = y_in(B_X, V) + .004 + np.interp(U, a, k); return np.stack([B_X + U, y, V], -1)
    parts.append((patch(fn, a, z, toward=(0, -1, 0)), 'leather_dash', None))
    return parts


def quarter():
    """Trim over the rear wheel arch: carries the door's lines on to the seat back."""
    def at(x, x0, z, dy=0.):
        k = smooth(.0, .062, x0 - x) * (1 - smooth(.782, .806, z))
        return np.stack([x, y_in(x0, z) * (1 - k) + .570 * k - dy, z], -1)
    fx, fz = np.array(FLOOR[:7][::-1]).T
    def fn(U, V):
        z = V                                             # the lower edge climbs with the bulkhead, so nothing hangs in the wheel arch
        for _ in range(4):
            x0 = REAR_X(z) - .007; x = x0 + (-1.500 - x0) * U
            lo = np.clip(np.interp(-x, -fx, fz) - .030, .302, .755)
            z = np.where(V < .782, .782 - (.782 - V) * (.782 - lo) / .480, V)
        return at(x, x0, z)
    u = np.array([0, .03, .06, .09, .12, .155, .19, .35, .7, 1])
    low = patch(fn, u, [.302, .40, .52, .64, .72, .765, .782, .788, .794, .800, .8065], toward=(0, -1, 0))
    cap = sect(CAP, lambda z: REAR_X(z) - .007, -1.500, [0, .10, .20, .29, .38, .47, .56, .68, .80, .87, .93, 1], 4, (0, -1, 1))[0]
    wood = patch(lambda U, V: np.stack([REAR_X(.85) - .007 + (-1.500 - REAR_X(.85) + .007) * U, np.interp(V, SURF[0], SURF[1]) + BOW(REAR_X(.85)), V], -1),
                 [0, .5, 1], [.8152, .8165, .8195, .835, .850, .865, .880, .8838], toward=(0, -1, 0))
    parts = [(low, 'leather_door', None), (cap, 'leather_dash', None), (wood, 'wood', None)]
    x = np.linspace(REAR_X(.85) - .007, -1.500, 5)
    for y, z, w, h, mat in ((.7515, .8875, .0050, .0036, 'champagne'), (.7560, .8107, .0056, .0034, 'light_ambient')):
        P = np.column_stack([x, np.full(5, y + float(BOW(REAR_X(.85)))), np.full(5, z)])
        parts.append((strip(P, np.tile([0, -1., 0], (5, 1)), w, h, 4), mat, None))
    return parts


# ---------------------------------------------------------------- floor
FLOOR = [(-1.475, .955), (-1.415, .80), (-1.345, .64), (-1.285, .50), (-1.235, .40), (-1.185, .330), (-1.11, .300), (-.90, .298), (0, .298), (.62, .298), (.74, .304), (.85, .350), (.945, .455), (.990, .60), (1.000, .74)]


def carpets():
    def fn(U, V):
        q, _ = spline(FLOOR, 0, U.ravel()); q = q.reshape(U.shape + (2,)); y = V; a = np.abs(y)
        k = (1 - smooth(.70, 1.0, q[..., 0])) * smooth(-1.42, -1.15, q[..., 0])
        hump = .155 * (1 - smooth(.080, .135, a)) * k
        w = 1 - .10 * smooth(.80, 1.0, q[..., 0]) - .335 * smooth(-1.12, -1.20, q[..., 0])
        return np.stack([q[..., 0], y * w, q[..., 1] + hump - .004 * smooth(.80, .845, a)], -1)
    u = np.concatenate([np.linspace(0, .27, 9), np.linspace(.40, .76, 4), np.linspace(.80, 1, 8)])
    y = np.array([0, .07, .085, .10, .115, .13, .15, .30, .5, .70, .80, .845]); y = np.concatenate([-y[:0:-1], y])
    parts = [(patch(fn, u, y, toward=Z), 'carpet', None)]
    def mat(x0, x1, y0, y1, name):
        o = rrect(x1 - x0, y1 - y0, .035, 4, (x0 + x1) / 2, (y0 + y1) / 2); f = Frame((0, 0, .2975), X, Y)
        out = [(slab(f, o, .0100, .003, 1), 'carpet', None)]
        q = o[0]
        out.append((strip(f.pt(np.column_stack([q, np.full(len(q), .0085)])), np.tile(Z, (len(q), 1)), .011, .0042, 4, closed=True), 'leather_seat_2', None))
        e, sun = emblem(Frame((name, (y0 + y1) / 2, .3075), -Y, X), .030, .0018)
        return out + [(e, 'metal_satin', None), (sun, 'champagne', None)]
    side = mat(.205, .695, .165, .625, .60) + mat(-.745, -.470, .160, .620, -.54)
    for a, b in ((.78, .10), (-.34, -.94)):               # sill plates in the door openings
        f = Frame(((a + b) / 2, .876, .286), X, Y)
        side.append((slab(f, rrect(abs(a - b), .044, .006, 2), .005, .0015, 1), 'metal_satin', None))
    # kick panels close the footwell ahead of the front doors
    def kick(U, V):
        y0 = y_in(.930, V) + .020
        return np.stack([.934 + .072 * np.sin(U * np.pi / 2), y0 + (.730 - y0) * (1 - np.cos(U * np.pi / 2)), V], -1)
    side.append((patch(kick, np.linspace(0, 1, 7), [.285, .42, .56, .70, .84], toward=(-1, -1, 0)), 'carpet', None))
    return parts + side + mir(side)


# ---------------------------------------------------------------- overhead
def roof_frame(S, x, y, depth, right=(0, -1, 0)):
    P, N = S.roof([(x, y)], depth)
    n = N[0]; r = unit(np.asarray(right, float) - n * (np.asarray(right, float) @ n))
    return Frame(P[0], r, np.cross(n, r))


def shade(S):
    x = np.array([-.560, -.568, -.70, -.85, -1.0, -1.10, -1.180]); y = np.array([-1, -.98, -.6, -.2, .2, .6, .98, 1.])
    w = table([-1.19, -.56], [.424, .440])
    q = np.stack([np.repeat(x[:, None], 8, 1), y[None] * w(x)[:, None]], -1)
    P, N = S.roof(q, .024); T, _ = S.roof(q, .018)
    m = join([grid(P, N=N), grid(T, N=-N)])
    yy = np.linspace(-.436, .436, 9); B, N = S.roof(np.column_stack([np.full(9, -.562), yy]), .024)
    return [(m, 'headliner', None), (tube(B, 1, N0=N, shape=rrect(.020, .013, .004, 2)), 'champagne', None)]


def visor_frame(S): return roof_frame(S, .104, .375, .062)


def visor(S):
    f = visor_frame(S)                                    # hinged along the windscreen edge, pull tab at the rear
    o = rrect(.340, .122, .030, 5)
    parts = [(slab(f, o, .0130, .006, 3, base=True), 'headliner', None)]
    q, t = rrect(.316, .098, .022, 5, step=.06)
    parts.append((stitches(f.pt(np.column_stack([q, np.full(len(q), .0130)])), np.tile(f.M[2], (len(q), 1)), .0125, closed=True), 'stitch', None))
    parts.append((tube(f.pt([[.174, -.050, .004], [-.174, -.050, .004]]), .0052, 8), 'metal_satin', None))
    parts.append((tube([f.pt([-.172, -.050, .004]), f.pt([-.176, -.052, -.020])], .0062, 8), 'metal_satin', None))
    parts.append((slab(f.at(0, .052, .0115), rrect(.050, .009, .003, 2), .004, .0015, 1), 'champagne', None))
    return parts


def mirror():
    n = unit(np.array([-1, .20, -.13])); f = Frame((.232, 0, 1.262), np.cross(Z, n), Z)
    o = rounded([(-.112, -.029), (.112, -.029), (.122, .030), (-.122, .030)], .022, 5)
    parts = [(rings(f.at(0, 0, -.034), *o, [(.020, 0, 0), (.0195, .0003, -70), (.009, .006, -45), (.003, .016, -20), (0, .028, 0), (.0008, .0335, 45), (.003, .034, 90)], cap=False, base=True), 'plastic_dark', None),
             (slab(f.at(0, 0, -.0025), (o[0] * .975, o[1]), .0022, .0008, 1), 'mirror', None)]
    P, _ = spline([(.262, 0, 1.262), (.276, 0, 1.300), (.285, 0, 1.335)], 6)
    parts.append((tube(P, 1, N0=X, shape=rrect(.024, .013, .005, 2), taper=[.8, .8, .9, 1.1, 1.4, 1.7]), 'plastic_dark', None))
    return parts


def grabs(S):
    parts = []
    for x in (.075, -.78):
        xs = np.array([x + .100, x + .094, x + .070, x + .030, x - .030, x - .070, x - .094, x - .100])
        lift = np.array([.0, .018, .034, .040, .040, .034, .018, .0])
        P, N = S.car.loc('xz', np.column_stack([xs, np.full(8, 1.372)]), lambda A: (A['v'] > 13.2) & (A['v'] < 17.6) & (A['u'] > 8) & (A['u'] < 24), -.030)
        Q = P - N * lift[:, None] - Z * (lift * .3)[:, None]
        q, _ = spline(Q, 11)
        parts.append((tube(q, 1, N0=-N[3], shape=rrect(.021, .012, .005, 1)), 'leather_dash', None))
        for i in (0, 7):
            f = Frame(P[i] + N[i] * .002, X, np.cross(-N[i], X)); parts.append((slab(f, rrect(.034, .026, .008, 2), .010, .004, 2), 'metal_satin', None))
    return parts + mir(parts)


def lamps(S):
    f = roof_frame(S, .090, 0, .0385); parts = []
    parts.append((slab(f.at(0, 0, -.004), rrect(.190, .086, .022, 5), .015, .006, 3), 'headliner', None))
    parts.append((slab(f.at(0, 0, .0095), rrect(.160, .058, .014, 4), .0028, .0012, 1), 'trim_black', None))
    for sg in (1, -1):
        parts.append((slab(f.at(.052 * sg, 0, .0115), rrect(.038, .036, .009, 4), .0026, .0012, 1), 'light_cabin', None))
        parts.append((slab(f.at(.014 * sg, .012, .0115), rrect(.018, .012, .003, 2), .0030, .0012, 1), 'metal_satin', None))
        parts.append((slab(f.at(.014 * sg, -.010, .0115), rrect(.018, .012, .003, 2), .0030, .0012, 1), 'metal_satin', None))
        g = roof_frame(S, -1.265, .330 * sg, .0365)
        parts.append((slab(g.at(0, 0, -.002), rrect(.120, .036, .017, 5), .0055, .002, 2), 'champagne', None))
        parts.append((slab(g.at(0, 0, .0030), rrect(.108, .024, .0115, 5), .0025, .001, 1), 'light_cabin', None))
    return parts


# ---------------------------------------------------------------- light
def ambient():
    e = np.linspace(-.992, .992, 41); y = e * END(.811)
    P = shape(y, .5555, .8112); T = unit(np.gradient(P, axis=0)); N = np.cross(T, Z); N *= -np.sign(N[:, :1])
    return [(strip(P, N, .0056, .0040, 4), 'light_ambient', None)]


def footwell():
    parts = []
    for y in (.385, -.385):
        f = Frame((.700, y, .5745), (0, 1, 0), (.93, 0, -.36))
        f = f if f.M[2][2] < 0 else Frame((.700, y, .5745), (0, -1, 0), (.93, 0, -.36))
        parts.append((slab(f.at(0, 0, -.004), rrect(.150, .030, .010, 3), .007, .002, 1), 'plastic_dark', None))
        parts.append((slab(f.at(0, 0, .0025), rrect(.134, .016, .006, 3), .002, .0008, 1), 'light_ambient', None))
        g = Frame((-.348, y, .372), (0, -1, 0), Z)
        parts.append((slab(g, rrect(.120, .010, .004, 3), .003, .0012, 1), 'light_ambient', None))
    return parts


# ---------------------------------------------------------------- boot and shelf
def shelf():
    def fn(U, V):
        y = U * .742; back = -1.600 - .355 * (1 - np.abs(U) ** 3.6) ** (1 / 3.6)
        t = np.clip(V, 0, 1); x = -1.425 + (back + 1.425) * t
        z = .962 + .020 * t - .030 * np.clip(1 - t / .05, 0, 1) ** 2
        return np.stack([x, y, z], -1)
    u = np.sin(np.linspace(-1, 1, 17) * np.pi / 2)
    parts = [(patch(fn, u, [0, .02, .05, .12, .35, .65, .9, 1], toward=Z), 'leather_dash', None)]
    for y in (.40, -.40):
        f = Frame((-1.690, y, .9735), -Y, (1, 0, -.045))
        o = circle(.105, 32, ry=.062, p=2.8)
        parts.append((slab(f, o, .0040, .0015, 1), 'champagne', None))
        parts.append((slab(f.at(0, 0, .0030), circle(.099, 32, ry=.056, p=2.8), .0016, .0006, 1), 'void', None))
        for a in np.linspace(-.084, .084, 13):
            h = .054 * (1 - abs(a / .099) ** 2.8) ** (1 / 2.8)
            parts.append((strip(f.pt([[a, -h, .0044], [a, h, .0044]]), np.tile(f.M[2], (2, 1)), .0050, .0014, 3, base=0), 'metal_satin', None))
    P = fn(np.linspace(-.82, .82, 21), np.full(21, .955))
    parts.append((strip(P, np.tile(Z, (21, 1)), .016, .0016, 4), 'plastic_dark', None))
    return parts


def boot():
    half = [(-1.625, .545), (-2.02, .545), (-2.10, .618), (-2.545, .618)]
    o = rounded(half + [(x, -y) for x, y in half[::-1]], [.05, .06, .06, .11, .11, .06, .06, .05], 5)
    top = Frame((0, 0, .920), X, Y)
    p, t = o
    parts = [(bowl(top, (p, t), .575, .016, floor=False), 'carpet', None)]
    # load floor, a separate panel with a pull ring
    f = Frame((0, 0, .340), X, Y); c = p.mean(0)
    parts.append((slab(f, (c + (p - c) * .985, t), .010, .003, 1), 'carpet', None))
    for y in (-.36, -.12, .12, .36):
        P = f.pt([[-1.70, y, .010], [-2.47, y, .010]]); parts.append((strip(P, np.tile(Z, (2, 1)), .012, .0035, 5), 'metal_satin', None))
    parts.append((slab(f.at(-2.36, 0, .009), rrect(.030, .090, .012, 4), .004, .0015, 1), 'metal_satin', None))
    parts.append((slab(f.at(-2.36, 0, .012), rrect(.016, .070, .007, 3), .0020, .0008, 1), 'void', None))
    # lashing eyes and side lamps
    for sg in (1, -1):
        for x in (-1.72, -2.46):
            f2 = Frame((x, .50 * sg if x > -2 else .54 * sg, .350), X, Y)
            a = np.linspace(0, 2 * np.pi, 15)[:-1]
            parts.append((tube(f2.pt(np.stack([.018 * np.cos(a), .018 * np.sin(a), .006 + 0 * a], -1)), .0030, 6, closed=True, N0=Z), 'metal_satin', None))
        g = Frame((-2.32, .6165 * sg, .760), (sg, 0, 0), Z)
        parts.append((slab(g, rrect(.110, .034, .012, 4), .004, .0015, 1), 'plastic_dark', None))
        parts.append((slab(g.at(0, 0, .003), rrect(.096, .020, .008, 4), .003, .001, 1), 'light_cabin', None))
        q = np.array([(-1.68, .5435), (-1.99, .5435)]); z = .72
        P = np.column_stack([q[:, 0], q[:, 1] * sg, np.full(2, z)]); parts.append((strip(P, np.tile([0, -sg, 0.], (2, 1)), .0060, .0030, 4), 'champagne', None))
    # bright guard over the loading lip
    n = 13; y = np.linspace(-.47, .47, n)
    sec = [(-2.500, .921), (-2.520, .9285), (-2.545, .9290), (-2.572, .9275), (-2.584, .919)]
    q, t2 = spline(sec, 8)
    parts.append((grid(np.stack([np.column_stack([q[:, 0], np.full(8, a), q[:, 1]]) for a in y]), toward=Z), 'metal_satin', None))
    for a in np.linspace(-.40, .40, 9):
        parts.append((strip(np.array([(-2.528, a - .035, .9292), (-2.528, a + .035, .9292)]), np.tile(Z, (2, 1)), .005, .0016, 3), 'rubber', None))
    return parts


def components():
    S = Shell(); C = Component; I = 'interior'
    out = [
        C('headliner', 'Headliner', I, headliner(S),
          'A one-piece roof lining that frames the panoramic glass, with a fine light line around the opening.', 'Softens sound, hides the curtain airbags and finishes the inside of the roof.',
          'Ivory microfibre on a moulded composite board.', {'Thickness': '12 mm', 'Glass opening': '1.22 x 0.90 m'}, explode=(0, 0, 1.6), illustrative=True),
        C('sunroof_shade', 'Panoramic roof shade', I, shade(S),
          'A roller shade in headliner fabric with a champagne pull bar, shown half open.', 'Slides forward under the roof glass to block the sun.',
          'Microfibre fabric, anodised aluminium bar.', {'Travel': '0.56 m', 'Drive': 'Electric, one touch'},
          motion={'kind': 'slide', 'axis': (1, 0, 0), 'amount': .56}, explode=(0, 0, 1.42), illustrative=True),
        C('carpets', 'Carpets and mats', I, carpets(),
          'Moulded carpet with four bound mats and a satin metal plate in each door opening.', 'Quietens the floor and lifts out for cleaning.',
          'Wool-blend pile, leather-bound edges, satin metal sill plates.', {'Mats': '4, each with a metal Mathur mark', 'Pile height': '10 mm'}, explode=(0, 0, -.22)),
        C('ambient_lighting', 'Ambient lighting', I, ambient(),
          'A fine light line under the wood band. It continues along the doors, down the console and around the glass roof.', 'Gives the cabin a soft glow after dark and signals warnings and greetings.',
          'Side-lit polymer light guides.', {'Colours': '64', 'Zones': '6', 'Total length': '7 m'}, explode=(-.10, 0, -.12), parent='dashboard', illustrative=True),
        C('footwell_lights', 'Footwell lights', I, footwell(), 'Slim lamps under the dashboard and the front seats.', 'Light the floor when a door opens and dim once the car moves off.',
          'Frosted polymer lenses, LEDs.', {'Lamps': '4'}, explode=(.10, 0, -.12), illustrative=True),
        C('rear_view_mirror', 'Rear-view mirror', I, mirror(), 'A slim frameless mirror on the windscreen, turned towards the driver.', 'Shows the road behind and dims itself against headlamp glare.',
          'Electrochromic mirror glass in a dark polymer housing.', {'Width': '244 mm', 'Dimming': 'Automatic'}, pivot=(.255, 0, 1.285), explode=(.12, 0, .95)),
        C('grab_handles', 'Grab handles', I, grabs(S), 'Four leather-wrapped handles above the doors.', 'Give a steady hold when getting in and out.',
          'Leather over an aluminium core, satin metal mounts.', {'Count': '4', 'Return': 'Damped spring'}, explode=(0, 0, 1.30)),
        C('cabin_lamps', 'Cabin lamps', I, lamps(S), 'A front overhead lamp unit and two rear reading lamps.', 'Light the cabin softly and give each passenger a reading light.',
          'Frosted lenses, gloss black panel, champagne metal bezels.', {'Lamps': '4', 'Colour temperature': '2,700 to 4,000 K'}, explode=(0, 0, 1.36)),
        C('boot_interior', 'Boot lining', I, boot(), 'A fully carpeted boot with metal runners, lashing eyes and a guard over the loading lip.', 'Protects luggage and bodywork and hides the storage under the floor.',
          'Wool-blend carpet, satin metal runners and guard.', {'Volume': '520 litres', 'Floor length': '0.92 m'}, explode=(-.55, 0, .55), illustrative=True),
        C('parcel_shelf', 'Parcel shelf', I, shelf(), 'A leather-covered shelf behind the rear seats with two speakers and the slot for the rear sunblind.', 'Separates the cabin from the boot and carries the rear surround speakers.',
          'Espresso leather over a composite panel, satin metal grilles.', {'Speakers': '2 x 150 mm', 'Sunblind': 'Electric'}, explode=(-.35, 0, 1.0), illustrative=True)]
    out += sides('pillar_trim', '{Side} pillar trims', I, pillars(S),
                 description='Lining for the windscreen, centre and rear pillars and the roof rail on the {side} side.',
                 function='Covers the body structure and the curtain airbag, and guides the front seat belt.',
                 material_text='Microfibre above the windows, espresso leather below.', specs={'Pieces': '4'}, explode=(0, .22, 1.10), illustrative=True)
    out += sides('rear_quarter_trim', '{Side} rear quarter trim', I, quarter(),
                 description='A leather-covered panel that runs from the {side} rear door over the wheel arch to the seat.',
                 function='Hides the wheel arch and seals the side of the rear seat from road noise.',
                 material_text='Ivory and espresso leather, open-pore walnut, champagne inlay, over a moulded panel with sound insulation.', specs={'Insulation': '18 mm felt'}, explode=(-.12, .30, .35), illustrative=True)
    out += sides('sun_visor', '{Side} sun visor', I, visor(S),
                 description='A slim stitched visor folded flat against the roof.', function='Swings down or to the side to shade the eyes, with a lit mirror inside.',
                 material_text='Microfibre with contrast stitching, satin metal rod.', specs={'Size': '340 x 122 mm'},
                 pivot=tuple(visor_frame(S).pt([0, -.050, .004])), motion={'kind': 'hinge', 'axis': (0, 1, 0), 'amount': -95}, explode=(.10, 0, 1.25))
    return out
