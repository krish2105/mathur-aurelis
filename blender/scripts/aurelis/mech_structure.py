"""Body-in-white: floor, rails, towers, pillars and crash beams (car coordinates).

Pillars and roof rails are cut from the real body surface and pushed inwards,
so they always sit exactly under the skin and outside the cabin trim.
"""
from .mech_parts import *
from .surface import smoothstep as ss

B_X = -.205

# height of the sheet metal under the cabin carpet, from the boot front wall to the firewall
FLOOR = [(-1.500, .960), (-1.440, .790), (-1.368, .622), (-1.310, .482), (-1.262, .382), (-1.205, .308), (-1.130, .277), (.740, .277), (.858, .326), (.957, .436), (1.004, .590), (1.018, .700)]


def floor_line(s):
    """Point on the floor profile at arc length s (metres), counted forward from the seat back."""
    q = np.array(FLOOR); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    e = .012                                                               # rounded folds
    f = lambda t, j: np.interp(t, d, q[:, j])
    return [(f(s - e, j) + 2 * f(s, j) + f(s + e, j)) / 4 for j in (0, 1)]


def floor_s(x):
    q = np.array(FLOOR); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    return float(np.interp(x, q[:, 0], d)), d


def hump(x, a):
    """Height of the centre tunnel above the floor line at distance a from the centre."""
    return lift(a, (0, .163), (.074, .163), (.094, .128), (.111, .044), (.127, 0), (.9, 0)) * (1 - ss(.72, 1.0, x)) * ss(-1.40, -1.15, x)


def floor_pan():
    k = Kit(); _, d = floor_s(0)
    beads = ((.330, .034), (.540, .034))

    def fn(u, v):
        x, z = floor_line(u); a = np.abs(v)
        z = z + hump(x, a)
        run = ss(-1.02, -.99, x) * (1 - ss(.66, .69, x))                   # pressed stiffening beads
        for y, w in beads: z = z + .009 * run * (ss(y - w - .008, y - w, a) - ss(y + w, y + w + .008, a))
        return np.stack([x, v, z], -1)
    xs = [-1.085, -1.02, -.99, .66, .69, .80]
    us = np.unique(np.round(np.concatenate([d[5:], [floor_s(x)[0] for x in xs], [floor_s(-.68)[0], floor_s(0)[0]]]), 4))
    vs = np.array([0, .074, .094, .111, .127, .186] + [q for y, w in beads for q in (y - w - .008, y - w, y + w, y + w + .008)] + [.700, .791, .860])
    P = Press(fn, us, vs)
    m = P.cut(lambda A: np.maximum.reduce([A['v'] - np.where(A['x'] > .80, .859, .7905), np.where(A['x'] > .795, .1865 - A['v'], -9.), np.where(A['x'] < -1.08, A['v'] - .566, -9.), (A['x'] > .99) * (A['z'] - .625) - (A['x'] <= .99) * 9.]), levels=0, hem=None)
    k.add('structure_steel', m.whole())
    side = Kit()
    for x, y in ((-.340, .222), (.320, .150)): side.add('structure_steel', bar([(x, y, .254), (x, .775, .254)], [(-.040, .018), (-.032, .018), (-.024, -.008), (.024, -.008), (.032, .018), (.040, .018)], Z, R=0))   # crossmembers
    side.add('structure_steel', bar([(-.98, .700, .254), (.80, .700, .254), (1.000, .640, .300)], [(-.034, .018), (-.027, .018), (-.020, -.014), (.020, -.014), (.027, .018), (.034, .018)], Z, R=.2))
    sill = [(.776, .206), (.776, .262), (.790, .278), (.880, .278), (.900, .262), (.898, .236), (.874, .204), (.866, .190), (.790, .190)]
    side.add('structure_steel', slab(np.array(sill)[::-1], 2.250, (-1.130, 0, 0), Y, Z, .003), a=40)
    side.add('void', *[flat(oval(.040, .040, 10, 2), [tuple(range(10))], (x, .640, .2762), X, -Y) for x in (-.78, -.10, .52)])      # drain plugs
    side.add('structure_alu', *spots([(x, .753, .2768) for x in np.linspace(-.92, .66, 12)], -Z, .006), *spots([(x, y, .2768) for x in (-.340 - .036, .320 - .036) for y in np.linspace(.2, .66, 5)], -Z, .006))
    side.add('structure_steel', *[rib((x, .127, .276), (x, .094, .404), .004, .030, (0, .95, .3)) for x in (-.05, -.30, -.55)])
    return k.merge(side).merge(side.mirrored())


def tub(front):
    """Wheel housing: a flat inner wall that meets a rolled arch, in one pressing pair."""
    k = Kit(); x0 = 1.600 if front else -1.600; w = .522 if front else .577; r = .424; c = .3735
    zb = (lambda x: np.full_like(x, .425)) if front else (lambda x: np.where(x > -1.610, .497, .333))
    fn = lambda u, v: np.stack([u, np.full_like(u, w) + (.006 if front else 0) * (ss(r - .055, r - .045, np.hypot(u - x0, v - c)) - ss(r - .025, r - .015, np.hypot(u - x0, v - c))), v], -1)
    P = Press(fn, ticks(x0 - r - .01, x0 + r + .01, step=.0868), ticks(.32, .80, step=.08))
    m = P.cut(lambda A: np.maximum(np.hypot(A['u'] - x0, A['v'] - c) - r, zb(A['u']) - A['v']), levels=1, hem=None)
    a0, a1 = (np.degrees(np.arcsin((q - c) / r)) for q in ((.425, .425) if front else (.497, .333)))
    a = np.radians(np.linspace(a0, 180 - a1, 19))
    ys = np.array([w - .012, w, w + .030, w + .036, w + .062, w + .068, .690]); d = np.array([-.012, 0, 0, .006, .006, 0, 0])
    V = np.stack([np.stack([x0 + np.cos(a) * (r + e), np.full_like(a, y), c + np.sin(a) * (r + e)], -1) for y, e in zip(ys, d)], 1)
    n, q = len(a), len(ys)
    tx = 1.602 if front else -1.688
    F = [(i * q + j, i * q + j + 1, (i + 1) * q + j + 1, (i + 1) * q + j) for i in range(n - 1) for j in range(q - 1)
         if j < 1 or np.abs((V[i, j, 0] + V[i + 1, j, 0]) / 2 - tx) > .088]
    s = Mesh(V.reshape(-1, 3), F); s = s if (np.cross(V[1, 1] - V[0, 1], V[0, 3] - V[0, 1]) @ (V[0, 1] - [x0, V[0, 1, 1], c])) < 0 else flipped(s)
    k.add('structure_steel', m, s, a=35)
    k.add('structure_alu', *spots([(x0 + (r - .008) * np.cos(t), w + .0005, c + (r - .008) * np.sin(t)) for t in a[1:-1:2]], -Y, .005))
    return k


def tower(front):
    """Cast damper tower with ribs, sitting over the wheel housing."""
    k = Kit(); x, y = (1.602, .596) if front else (-1.688, .634); zt = .822; lo = .508 if front else .571; hi = .700 if front else .716
    def ring_(z, ax, ya, yb, rr): return np.column_stack([rbox(2 * ax, yb - ya, rr, 2) + [x, (ya + yb) / 2], np.full(12, z)])
    o = np.array([(np.cos(t), np.sin(t)) for t in np.radians([15, 45, 75, 105, 135, 165, 195, 225, 255, 285, 315, 345])])
    top = lambda z, r: np.column_stack([o * r + [x, y], np.full(12, z)])
    k.add('alu_cast', skin([ring_(.640, .122, lo, hi, .030), ring_(.655, .118, lo + .003, hi - .002, .030), ring_(.770, .096, lo + .006, hi - .008, .034), top(zt - .008, .078), top(zt, .074), top(zt, .046), top(zt - .010, .044)], False, False), a=42)
    k.add('alu_cast', *[rib((x + .073 * np.cos(t), y + .073 * np.sin(t), zt - .003), (x + .046 * np.cos(t), y + .046 * np.sin(t), zt - .003), .006, .006) for t in np.radians([0, 60, 120, 180, 240, 300])])
    for s in (-1, 0, 1): k.add('alu_cast', rib((x + s * .092, lo + .004, .650), (x + s * .058, lo + .010, .798), .013, .007, -Y, .005), rib((x + s * .100, hi - .003, .648), (x + s * .066, hi - .012, .775), .012, .007, Y, .005))
    n = unit(np.array([0, .115, .006])); k.add('void', *[flat(np.array([(-.034, -.046), (.034, -.046), (.024, .044), (-.024, .044)]), [(0, 1, 2, 3)], (x + s * .047 - s * .004, hi - .0045, .708), -X, unit(np.cross(n, -X))) for s in (-1, 1)])
    k.add('steel_dark', *[hexbolt((x + .034 * np.cos(t), y + .034 * np.sin(t), .8135), Z, .0085) for t in np.radians([90, 210, 330])])
    if front:                                                              # cast shoe that lands on the crash rail
        k.add('alu_cast', skin([np.array([(x + a, yy, z) for a, z in q]) for yy, q in ((lo - .011, ((-.170, .536), (.170, .536), (.126, .660), (-.126, .660))), (lo - .003, ((-.170, .536), (.170, .536), (.126, .660), (-.126, .660))))]))
        k.add('void', *[flat(oval(.052, .040, 12, 2.4), [tuple(range(12))], (x + d, lo - .0114, .594), X, Z) for d in (-.095, 0, .095)])
        k.add('steel_dark', *[hexbolt((x + d, lo - .011, z), -Y, .007) for d, z in ((-.150, .552), (-.048, .552), (.048, .552), (.150, .552))])
    return k


def front_rail():
    k = Kit(); pr = crect(.070, .112, .012)
    k.add('structure_alu', bar([(.880, .600, .254), (.980, .545, .300), (1.110, .457, .480), (1.300, .457, .480), (2.200, .457, .480)], pr, Z, R=.16, deg=14, scale=[.62, .86, 1, 1, 1, 1, 1, 1, 1, 1]), a=40)
    for x in np.linspace(1.76, 2.14, 5): k.add('structure_alu', skin([np.column_stack([np.full(8, x + d), pr * q + [.457, .480]]) for d, q in ((-.010, 1), (0, 1.06), (.010, 1))], False, False))      # crush beads
    k.add('void', *[flat(oval(.056, .034, 12, 2.4), [tuple(range(12))], (x, .4215, .480), X, Z) for x in (1.225, 1.315, 1.405, 1.495, 1.70)])
    for x in (2.203, 2.213): k.add('structure_alu', slab(fillet([(.400, .405), (.514, .405), (.514, .555), (.400, .555)], .014, 3), .008, (x, 0, 0), Y, Z))
    k.add('steel_dark', *[hexbolt((2.221, .457 + a * .046, .480 + b * .062), X, .008) for a in (-1, 1) for b in (-1, 1)])
    k.add('structure_alu', skin([np.column_stack([np.full(8, x), crect(.076, .100, .014) * q + [.457, .477]]) for x, q in ((2.221, 1), (2.244, 1), (2.250, 1.07), (2.262, 1.07), (2.268, 1), (2.292, 1), (2.298, 1.07), (2.310, 1.07), (2.316, 1), (2.342, 1))]), a=30)    # crash box
    k.add('structure_alu', bar([(1.010, .735, .800), (1.180, .742, .836), (1.700, .722, .842), (1.990, .704, .795), (2.140, .610, .655), (2.186, .505, .535)], crect(.044, .056, .010), Z, R=.20, deg=11), a=32)          # upper wing rail
    k.add('void', *[flat(oval(.050, .026, 10, 2.4), [tuple(range(10))], (x, .7205 - .011 * (x - 1.18) / .52 - .0004, .840), X, Z) for x in (1.24, 1.36, 1.84)])
    k.add('structure_alu', *spots([(x, .457, .5365) for x in np.linspace(1.16, 2.16, 12)], Z, .0055))
    return k


def firewall():
    k = Kit()
    def fn(u, v):
        a = np.abs(u)
        x = 1.022 + .008 * (ss(.255, .267, a) - ss(.575, .587, a)) * (ss(.640, .652, v) - ss(.850, .862, v)) + .006 * (ss(.700, .712, v) - ss(.760, .772, v)) * (1 - ss(.205, .217, a))
        return np.stack([x - .05 * ss(.60, .72, a), u, v], -1)
    P = Press(fn, np.array([0, .10, .205, .217, .255, .267, .36, .47, .575, .587, .66, .72]), np.array([.40, .49, .57, .640, .652, .700, .712, .760, .772, .850, .862, .935]))
    m = P.cut(every(rect(-.5, .715, .46, .930, .03), hole(.372, .600, .040), lambda A: .176 - np.hypot(A['u'], np.maximum(A['v'] - .385, 0))), levels=1, hem=None)
    k.add('structure_steel', m.whole())
    k.add('rubber', turn([(.034, -.006), (.045, -.004), (.045, .005), (.030, .012), (.018, .013), (.018, .030), (0, .030)], (1.022, -.372, .600), X, 16))
    k.add('structure_alu', bar([(.985, -.700, .940), (1.012, -.30, .950), (1.012, .30, .950), (.985, .700, .940)], crect(.050, .046, .010), Z, R=.3, deg=10), a=40)       # cowl crossbeam
    k.add('void', *[flat(oval(.070, .024, 12, 2.4), [tuple(range(12))], (1.0374, y, .950), Y, Z) for y in np.linspace(-.24, .24, 5)])
    k.add('structure_alu', *spots([(1.0235, y * s, .925) for s in (-1, 1) for y in (.06, .20, .31, .43, .55)], X, .005))
    # heat and sound pad behind the engine
    pad = Press(lambda u, v: np.stack([1.036 + .003 * np.cos(u * 70) * np.cos(v * 70), u, v], -1), ticks(0, .24, step=.040), ticks(.575, .690, step=.040))
    q = pad.cut(rect(-.3, .235, .580, .688, .02), levels=0, hem=(.003, .008), seg=1); k.add('plastic_dark', q.whole())
    return k


def rear_floor():
    """Deck over the rear axle, boot floor with the battery well, and the seat-back bulkhead."""
    k = Kit(); _, d = floor_s(0)
    prof = np.array([(-1.318, .499), (-1.576, .499), (-1.598, .480), (-1.602, .345), (-1.618, .330), (-2.560, .330)])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]); X0 = lambda x: float(np.interp(-x, -prof[:, 0], L))
    def fn(u, v):
        x, z = np.interp(u, L, prof[:, 0]), np.interp(u, L, prof[:, 1]); a = np.abs(v)
        for y in (.34, .44): z = z + .007 * (ss(y - .026, y - .018, a) - ss(y + .018, y + .026, a)) * (1 - ss(-1.72, -1.70, x)) * ss(-2.54, -2.52, x)
        z = z + .007 * (1 - ss(.10, .11, a)) * (ss(-2.52, -2.51, x) - ss(-2.24, -2.23, x))
        return np.stack([x, v, z], -1)
    us = np.unique(np.concatenate([L, [X0(x) for x in (-1.46, -1.70, -1.72, -1.885, -2.03, -2.165, -2.23, -2.24, -2.38, -2.51, -2.52, -2.54)]]))
    P = Press(fn, us, np.array([0, .10, .11, .20, .314, .322, .358, .366, .414, .422, .458, .466, .572, .640]))
    m = P.cut(lambda A: np.maximum(np.where(A['x'] > -2.03, A['v'] - .572, A['v'] - .632), -np.maximum(np.maximum(A['x'] + 1.880, -2.170 - A['x']), A['v'] - .268)), levels=0, hem=None)
    k.add('structure_steel', m.whole())
    # battery well
    ring_ = lambda z, g: np.column_stack([rbox(.294 - 2 * g, .540 - 2 * g, .030, 2) + [-2.025, 0], np.full(12, z)])
    k.add('structure_steel', skin([ring_(.332, -.010), ring_(.330, 0), ring_(.196, .006), ring_(.188, .014)], False, True))
    k.add('structure_steel', *[rib((-2.140, y, .1885), (-1.910, y, .1885), .006, .024, -Z) for y in (-.18, -.06, .06, .18)])
    # seat-back bulkhead follows the cabin side of the same line
    def bf(u, v):
        x, z = floor_line(u); a = np.abs(v); f = ss(.52, .53, z) * (1 - ss(.90, .91, z))
        z = z + hump(x, a)
        return np.stack([x - .010 * f * (ss(.055, .065, a) - ss(.215, .225, a) + ss(.275, .285, a) - ss(.485, .495, a)), v, z], -1)
    b = Press(bf, np.unique(np.concatenate([d[:6], [d[2] - .13, d[2] - .02, d[0] + .055]])), np.array([0, .055, .070, .094, .111, .127, .215, .225, .275, .285, .485, .495, .564]))
    q = b.cut(lambda A: np.maximum(A['v'] - .564, .012 - A['u']), levels=0, hem=None)
    k.add('structure_steel', q.whole())
    n = unit(np.array([.168, 0, .072])); t = np.cross(n, Y)                # load-through and lightening openings
    for y, w in ((.38, .150), (.14, .100)): k.add('void', *[flat(oval(w, .130, 12, 3), [tuple(range(12))], np.array([-1.368 - .098 * .4286 - .010, a * y, .720]) + n * e, Y, t) for a in (-1, 1) for e in (-.0015, .0015)])
    k.add('structure_alu', *spots([(x, s * .552, .4995) for s in (-1, 1) for x in np.linspace(-1.36, -1.58, 5)], Z, .005), *spots([(x, s * .610, .3305) for s in (-1, 1) for x in np.linspace(-2.08, -2.54, 6)], Z, .005))
    k.add('structure_steel', bar([(-1.505, -.755, .940), (-1.505, .755, .940)], crect(.036, .030, .007), Z, R=0))                 # shelf crossbar
    return k


def rear_rail():
    k = Kit(); pr = crect(.064, .060, .010)
    k.add('structure_steel', bar([(-.960, .745, .244), (-1.075, .690, .270), (-1.200, .467, .297), (-1.960, .467, .297), (-2.130, .372, .297), (-2.560, .372, .297)], pr, Z, R=.10, deg=18), a=40)
    k.add('void', *[flat(oval(.050, .026, 12, 2.4), [tuple(range(12))], (x, .4346, .297), X, Z) for x in (-1.33, -1.52, -1.62, -1.78)])
    k.add('structure_steel', slab(fillet([(.332, .258), (.412, .258), (.420, .400), (.408, .545), (.336, .545), (.324, .400)], .012, 3), .008, (-2.568, 0, 0), Y, Z), slab(fillet([(.326, .420), (.418, .420), (.418, .540), (.326, .540)], .012, 3), .007, (-2.580, 0, 0), Y, Z))
    k.add('steel_dark', *[hexbolt((-2.580, .372 + a * .036, .480 + b * .048), -X, .008) for a in (-1, 1) for b in (-1, 1)])
    k.add('structure_alu', *spots([(x, .467, .3275) for x in np.linspace(-1.24, -1.92, 8)], Z, .005))
    return k


# ------------------------------------------------------------------ parts that follow the body skin
class Skin:
    """Cuts from the real body surface, pushed inwards by a depth that may vary with height."""

    def __init__(self):
        from .car import Car
        self.car = Car('executive', .085); c = self.car
        self.ea, self.eb, self.ec, self.ed = c.pillar(30, False), c.pillar(74, False), c.pillar(30, True), c.pillar(72, True)

    @staticmethod
    def pressing(P, N, depth, lip=.0065):
        """Channel section from rows of skin points: pushed in by depth, long edges folded inwards by lip."""
        Q = P - N * np.broadcast_to(np.asarray(depth, float).reshape(-1, 1, 1), N.shape[:2] + (1,))
        out = lambda i, j: unit(Q[:, i] - Q[:, j]) * .0015
        G = np.concatenate([(Q[:, :1] - N[:, :1] * lip + out(0, 1)[:, None]), Q, (Q[:, -1:] - N[:, -1:] * lip + out(-1, -2)[:, None])], 1)
        n, q = G.shape[:2]
        F = [(i * q + j, i * q + j + 1, (i + 1) * q + j + 1, (i + 1) * q + j) for i in range(n - 1) for j in range(q - 1)]
        m = Mesh(G.reshape(-1, 3), F); f = F[(q - 1) * (n // 2) + q // 2]
        d = np.cross(m.P[f[1]] - m.P[f[0]], m.P[f[2]] - m.P[f[0]])
        return m if d @ N[n // 2, N.shape[1] // 2] > 0 else flipped(m)

    def uv(self, u0, u1, vs, cols):
        """Skin points between two edges u0(v) and u1(v)."""
        vs = np.asarray(vs, float); t = np.linspace(0, 1, cols)
        U = u0(vs)[:, None] * (1 - t) + u1(vs)[:, None] * t
        P, N, _, _ = self.car.s.frame(U.ravel(), np.repeat(vs, cols))
        return P.reshape(-1, cols, 3), N.reshape(-1, cols, 3)

    def xz(self, x0, x1, zs, cols, where):
        t = np.linspace(0, 1, cols); zs = np.asarray(zs, float)
        X_ = np.asarray(x0)[:, None] * (1 - t) + np.asarray(x1)[:, None] * t
        P, N = self.car.loc('xz', np.stack([X_.ravel(), np.repeat(zs, cols)], -1), where, 0)
        return P.reshape(-1, cols, 3), N.reshape(-1, cols, 3)

    def dots(self, pts, where, depth, r, seg=12):
        """Dark openings lying on a pressing."""
        P, N = self.car.loc('xz', pts, where, 0); out = []
        for p, n, d in zip(P, N, np.broadcast_to(depth, (len(P),))):
            a, b, _ = basis(n); out.append(flat(oval(2 * r, 2 * r, seg, 2), [tuple(range(seg))], p - n * (d - .0005), a, b))
        return out

    def side_frame(self):
        """A-pillar, cant rail and C-pillar as one pressing, with the hinge pillar below."""
        k = Kit(); D = .0205; e = .30
        P0, N0 = self.uv(lambda v: self.ea(v) + e, lambda v: self.eb(v) - .12, [12.92, 13.12, 13.5, 14.1, 14.8, 15.5, 16.0, 16.30, 16.44], 4)
        P1, N1 = self.uv(lambda v: self.ed(v) + .12, lambda v: self.ec(v) - e, [12.62, 12.95, 13.3, 13.9, 14.6, 15.4, 16.0, 16.30, 16.44], 5)
        k.add('structure_steel', self.pressing(P0, N0, D), self.pressing(P1, N1, D), a=60)
        vs = np.array([16.44, 16.70, 16.94, 17.12]); t = np.linspace(0, 1, 27)
        U = (self.ea(vs) + e)[None] * (1 - t[:, None]) + (self.ec(vs) - e)[None] * t[:, None]
        P, N, _, _ = self.car.s.frame(U.ravel(), np.tile(vs, 27))
        k.add('structure_steel', self.pressing(P.reshape(27, 4, 3), N.reshape(27, 4, 3), D), a=60)
        glass = lambda A: (A['v'] > 13) & (A['v'] < 16.4)
        k.add('void', self.dots([(-1.735, 1.118), (-1.655, 1.178), (-1.570, 1.236), (-1.485, 1.290)], glass, D, .016))
        z = np.array([.212, .300, .420, .540, .660, .760, .840, .905])
        x0 = np.interp(z, [.21, .60, .80, .90], [1.000, .985, .955, .938]); x1 = np.interp(z, [.21, .60, .80, .90], [1.112, 1.110, 1.085, 1.040])
        k.add('structure_steel', self.pressing(*self.xz(x0, x1, z, 5, self.car.sidem), .052, .034), a=60)
        A = P0[0] - N0[0] * D; H = self.xz(x0[-1:], x1[-1:], z[-1:], 4, self.car.sidem); H = (H[0] - H[1] * .052)[0]      # gusset from the windscreen pillar foot to the hinge pillar
        H = H[np.argsort(H[:, 0])]; A = A[np.argsort(A[:, 0])]
        k.add('structure_steel', Mesh(np.concatenate([H, H * .45 + A * .55 + [0, .012, 0], A]), [(i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4) for i in range(2) for j in range(3)]), a=60)
        C = P1[0] - N1[0] * D; xs = np.linspace(-1.440, -1.955, 9)              # inner quarter panel: wheel housing to pillar foot
        ar = .3735 + np.sqrt(.424 ** 2 - (xs + 1.6) ** 2); f = lambda y, z: np.column_stack([xs, np.full(9, y), z])
        Q = np.concatenate([f(.689, ar), f(.722, ar + .014), f(.746, ar * .4 + .925 * .6), f(.754, np.full(9, .925))]); F = [(i * 9 + j, i * 9 + j + 1, i * 9 + j + 10, i * 9 + j + 9) for i in range(3) for j in range(8)]
        k.add('structure_steel', Mesh(np.concatenate([Q, C[np.argsort(-C[:, 0])]]), F + [(27 + 4 + j, 27 + 5 + j, 37 + j, 36 + j) for j in range(4)]), a=60)
        k.add('void', *[flat(oval(w, .062, 10, 3), [tuple(range(10))], (x, .7515, .868), -X, unit((0, .012, .1))) for x, w in ((-1.500, .070), (-1.690, .110), (-1.850, .110))])
        k.add('void', self.dots([(1.055, .32), (1.055, .47), (1.052, .58), (1.040, .66), (1.020, .80)], self.car.sidem, .052, .022))
        for z in (.390, .735):                                             # door hinges
            p, n = self.car.loc('xz', [(1.010, z)], self.car.sidem, -.047); t = np.cross(n[0], Z); g = unit(t) * np.sign(t[0]) * .030
            k.add('steel_dark', box(p[0], (.050, .040, .010), .002, unit(t), Z), rod(p[0] + n[0] * .010 - g - Z * .024, p[0] + n[0] * .010 - g + Z * .024, .007, 8), *[hexbolt(p[0] + n[0] * .004 + Z * q * .010, n[0], .006) for q in (-1, 1)])
        q, n = self.car.loc('xz', [(1.098, .25), (1.098, .37), (1.098, .49), (1.092, .61), (1.075, .74)], self.car.sidem, -.0515)
        k.add('structure_alu', *[turn([(.0055, .0002), (0, .0012)], a, b, 6) for a, b in zip(q, n)])
        return k

    def b_pillar(self):
        z = np.array([.215, .255, .300, .360, .420, .540, .700, .850, .910, .950, .985, 1.015, 1.060, 1.150, 1.240, 1.310, 1.350, 1.385])
        w = np.interp(z, [.215, .30, .42, .92, 1.02, 1.32, 1.385], [.115, .092, .056, .052, .027, .027, .052])
        dep = .050 - .0295 * ss(.900, .985, z); where = lambda A: (A['u'] > 8) & (A['u'] < 24) & (A['v'] < 17.0)
        k = Kit(); k.add('structure_steel', self.pressing(*self.xz(B_X - w, B_X + w, z, 5, where), dep), a=60)
        k.add('void', self.dots([(B_X, q) for q in np.linspace(.44, .88, 6)], self.car.sidem, .050, .017))
        i = slice(1, 8)                                                    # inner closing plate for the lower half
        P, N = self.xz(B_X - w[i] * .9, B_X + w[i] * .9, z[i], 3, self.car.sidem); k.add('structure_alu', flipped(self.pressing(P, N, .080, -.018)), a=60)
        for q, d in ((.36, -.049), (.955, -.030)):                         # belt reel and seat-belt anchor
            p, n = self.car.loc('xz', [(B_X, q)], where, d); k.add('steel_dark', hexbolt(p[0], n[0], .009))
        for q in (.40, .74):                                               # rear door hinges
            p, n = self.car.loc('xz', [(B_X - .040, q)], self.car.sidem, -.045); t = unit(np.cross(n[0], Z)); t = t * np.sign(-t[0])
            k.add('steel_dark', box(p[0], (.036, .040, .010), .002, t, Z), rod(p[0] + n[0] * .010 + t * .022 - Z * .022, p[0] + n[0] * .010 + t * .022 + Z * .022, .0065, 8))
        return k

    def roof_bows(self):
        k = Kit(); where = lambda A: A['v'] > 16.8; y = np.array([-1, -.94, -.82, -.62, -.40, -.18, .18, .40, .62, .82, .94, 1.])
        for x, w, half, dep in ((.060, .030, .560, .0145), (-1.262, .030, .545, .0145)):
            G = np.stack(np.meshgrid(y * half, x + np.array([-1, -.45, .45, 1.]) * w, indexing='ij')[::-1], -1).reshape(-1, 2)
            P, N, _, _ = self.car.s.locate(('x', 'y'), np.abs(G) * [np.sign(x), 1], where)
            m = np.sign(G[:, 1:2]) * [0, 1, 0] + [1, 0, 1]; P, N = (P * m).reshape(12, 4, 3), (N * m).reshape(12, 4, 3)
            P[:, 1:3] -= N[:, 1:3] * .004                                  # pressed centre channel
            k.add('structure_steel', self.pressing(P, N, dep, .0045), a=60)
            P0, N0, _, _ = self.car.s.locate(('x', 'y'), [(x, q * half) for q in (.10, .30, .51, .72)], where)
            for p, n in zip(P0, N0):
                for g in ([1, 1, 1], [1, -1, 1]): k.add('void', flat(oval(.052, .017, 10, 2.4), [tuple(range(10))], (p - n * (dep + .0035)) * g, Y, unit(np.cross(n * g, Y))))
        return k

    def beam(self, front):
        k = Kit(); c = self.car
        if front:
            y = np.linspace(-.565, .565, 13); P, N = c.loc('yz', np.column_stack([y, np.full(13, .477)]), c.front, 0); off, w, h = .092, .044, .098
        else:
            y = np.linspace(-.640, .640, 13); P, N = c.loc(('qr', 'z'), np.column_stack([y, np.full(13, .480)]), c.rear, 0); off, w, h = .118, .040, .100
        N = unit(N * [1, 1, 0]); C = P - N * off; C[:, 2] = P[:, 2]
        pr = [(-w / 2, -h / 2), (w / 2, -h / 2 + .006), (w / 2, -h * .20), (w / 2 - .012, -h * .12), (w / 2 - .012, h * .12), (w / 2, h * .20), (w / 2, h / 2 - .006), (-w / 2, h / 2)]
        rings = [C[i] + N[i] * np.array(pr)[:, :1] + Z * np.array(pr)[:, 1:] for i in range(13)]
        k.add('structure_alu', skin(rings), a=40)
        k.add('void', *[flat(oval(.052, .036, 12, 2.4), [tuple(range(12))], C[i] - N[i] * (w / 2 + .0004), np.cross(Z, -N[i]), Z) for i in range(1, 12) if abs(abs(C[i][1]) - (.457 if front else .372)) > .075])
        k.add('structure_alu', *spots([C[i] + N[i] * (w / 2) + Z * q for i in range(1, 12) for q in (-.036, .036)], N[6], .006))
        yb = .457 if front else .372
        for sg in (-1, 1):
            i = np.argmin(np.abs(C[:, 1] - sg * yb))
            if front: k.add('structure_alu', box((2.3465, sg * yb, .477), (.012, .110, .110), .002))
            else: k.add('structure_alu', skin([np.array([(xx, sg * yb + a * .042, .480 + b * .046) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) for xx in (-2.5805, C[i][0] + .012)]))
        if front: k.add('steel_bright', turn([(.016, 0), (.019, .003), (.019, .050), (.012, .050), (.012, .010)], C[9] - N[9] * .010, N[9], 12))      # towing eye socket
        return k

    def hinge(self):
        k = Kit(); P, _ = self.car.loc('xy', [(1.120, .660), (1.330, .640)], lambda A: A['v'] < 13, 0)
        a, b = P[0] - [0, 0, .040], P[1] - [0, 0, .034]
        base = np.array([1.085, .7125, .868])
        k.add('structure_steel', box(base + [0, 0, 0], (.090, .010, .050), .002), box(base + [0, .012, -.020], (.090, .030, .006), .001))
        for s, (p, q) in enumerate(((base + [-.030, -.010, .012], a + [-.010, .024, -.006]), (base + [.030, -.010, -.004], a + [.056, .022, -.014]))):
            k.add('steel_bright', bar([p, (p + q) / 2 + [0, 0, .010], q], crect(.0055, .016, .0015), Z, R=.05)); k.add('steel_dark', *[turn([(0, -.009), (.009, -.009), (.009, .009), (0, .009)], e, Y, 10) for e in (p, q)])
        k.add('steel_bright', bar([a + [-.022, .014, .000], a + [.080, .014, -.004], b + [0, .020, 0]], crect(.020, .012, .002), Z, R=.05)); k.add('steel_dark', *[hexbolt(b + [-x, .020, .005], Z, .007) for x in (.012, .052)])
        k.add('steel_dark', rod(base + [.050, -.004, -.020], b + [-.040, .014, -.010], .0085, 10), rod((base + [.050, -.004, -.020]) * .45 + (b + [-.040, .014, -.010]) * .55, b + [-.040, .014, -.010], .0045, 6))       # gas strut
        return k


def components():
    FACET['error'] = .0018
    out = []; S = Skin()
    A = lambda id, name, kit, ex, *a, **k: out.append(part(id, name, 'chassis', kit, ex, *a, **k))
    A('body_shell_floor', 'Floor pan, tunnel and sills', floor_pan(), (0, 0, -.18), 'The pressed steel floor of the cabin with its centre tunnel, crossmembers and two strong side sills.', 'Forms the backbone of the body, carries the seats and protects the cabin from side impacts.', 'High-strength and hot-formed steel, spot-welded', {'Sills': 'Closed sections, full door length', 'Tunnel': 'Covers gearbox and driveshaft'})
    A('rear_floor', 'Rear floor and seat-back bulkhead', rear_floor(), (-.10, 0, -.06), 'The panel over the rear axle, the boot floor with its battery well and the bulkhead behind the rear seats.', 'Closes the cabin at the back, stiffens the body and carries both batteries low down.', 'High-strength steel', {'Battery well': 'Holds the 48 V and 12 V batteries'})
    A('firewall', 'Firewall and cowl beam', firewall(), (.10, 0, .10), 'The steel wall between the engine bay and the cabin, topped by an aluminium cowl beam.', 'Keeps heat, noise and fumes out of the cabin and supports the brake booster and steering shaft.', 'Steel panel, aluminium beam, sound-absorbing pad', {'Openings': 'Sealed with rubber grommets'})
    for t, s in (('left', 1), ('right', -1)):
        T = t.capitalize()
        A(f'front_crash_rail_{t}', f'{T} front crash rail', front_rail().side(s), (.16, s * .16, 0), f'The main {t} beam of the front structure, with a bolt-on crash box at its tip and a second rail above the wheel.', 'Folds in a controlled way in a frontal impact and leads the force around the cabin.', 'Extruded aluminium', {'Crash box': 'Bolt-on, replaceable', 'Load paths': '2 per side'})
        for f, F in (('front', 1), ('rear', 0)):
            A(f'strut_tower_{f}_{t}', f'{f.capitalize()} {t} strut tower', tower(F).side(s), (0, s * .24, .40), f'A ribbed casting that holds the top of the {f} {t} air spring.', 'Feeds suspension loads into the body with very little flex.', 'Die-cast aluminium', {'Fixing': '3 top nuts'})
            A(f'wheel_tub_{f}_{t}', f'{f.capitalize()} {t} inner wheel tub', tub(F).side(s), (0, s * .30, .12), f'The pressed housing around the inside of the {f} {t} wheel.', 'Closes off the ' + ('engine bay' if F else 'boot and cabin') + ' from water and stones and braces the strut tower.', 'High-strength steel', {'Joining': 'Spot welds and adhesive'})
        A(f'rear_rail_{t}', f'{T} rear rail', rear_rail().side(s), (-.16, s * .16, -.02), f'The {t} beam that runs from the sill, past the rear axle, to the rear crash beam.', 'Carries the rear subframe and absorbs energy in a rear impact.', 'High-strength steel', {'Section': 'Closed box, pressed and welded'})
        A(f'roof_structure_{t}', f'{T} A-pillar, cant rail and C-pillar', S.side_frame().side(s), (0, s * .30, .24), f'The {t} side of the roof structure in one piece: windscreen pillar, roof rail and rear pillar, with the front door hinge post below.', 'Keeps the roof up in a rollover and carries crash loads over the doors.', 'Hot-formed boron steel', {'Position': 'Directly under the outer skin', 'Door hinges': '2'})
        A(f'b_pillar_{t}', f'{T} B-pillar reinforcement', S.b_pillar().side(s), (0, s * .36, .04), f'The {t} centre post between the doors, with a wide foot on the sill and holes that save weight.', 'Resists side impacts and carries the rear door hinges and front seat belt.', 'Hot-formed boron steel with an aluminium inner plate', {'Height': 'Sill to roof rail'})
        A(f'bonnet_hinge_{t}', f'{T} bonnet hinge', S.hinge().side(s), (.04, s * .12, .62), f'A four-bar hinge and gas strut at the {t} rear corner of the bonnet.', 'Guides the bonnet up and holds it open.', 'Pressed steel, gas strut', {'Links': '4-bar', 'Support': 'Gas strut'})
    A('front_crash_beam', 'Front crash beam', S.beam(True), (.52, 0, .02), 'A curved aluminium beam behind the front bumper.', 'Spreads the force of a frontal impact across both crash rails.', 'Extruded aluminium', {'Shape': 'Follows the bumper curve'})
    A('rear_crash_beam', 'Rear crash beam', S.beam(False), (-.52, 0, .02), 'A curved aluminium beam behind the rear bumper.', 'Shares rear impact loads between the two rear rails and protects the boot in small knocks.', 'Extruded aluminium', {'Shape': 'Follows the bumper curve'})
    A('roof_bows', 'Roof bows', S.roof_bows(), (0, 0, .46), 'Two slim cross-members under the roof, one above the windscreen and one above the rear window. The space between them is left open for the panoramic glass.', 'Tie the two roof rails together and support the glass roof.', 'High-strength steel', {'Count': '2'})
    return out
