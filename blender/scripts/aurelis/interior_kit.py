"""Shared shapes for the cabin: soft surfaces with exact normals, slabs, stitches.

Everything here returns meshops.Mesh. Local coordinates are always
(a = across, b = along or up, c = out of the surface) and a Place turns them
into car coordinates.
"""
import numpy as np
from .meshops import Mesh, join, unit
from .registry import Component

X, Y, Z = np.eye(3)


# ---------------------------------------------------------------- curves
def spline(ctrl, n, t=None):
    """Smooth curve through control points. Returns points and exact unit tangents.

    n: number of samples, or pass t (values 0..1 of chord length)."""
    P = np.asarray(ctrl, float)
    s = np.concatenate([[0], np.cumsum(np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=1), 1e-9))])
    k = len(P)
    if k == 2:
        t = np.linspace(0, 1, n) if t is None else np.asarray(t, float)
        return P[0] + (P[1] - P[0]) * t[:, None], np.tile(unit(P[1] - P[0]), (len(t), 1))
    h = np.diff(s)
    d = np.diff(P, axis=0) / h[:, None]
    m = np.empty_like(P)                                  # finite-difference slopes, weighted by spacing
    m[1:-1] = (d[:-1] * h[1:, None] + d[1:] * h[:-1, None]) / (h[:-1] + h[1:])[:, None]
    m[0], m[-1] = 1.5 * d[0] - .5 * m[1], 1.5 * d[-1] - .5 * m[-2]
    q = (np.linspace(0, 1, n) if t is None else np.asarray(t, float)) * s[-1]
    i = np.clip(np.searchsorted(s, q, side='right') - 1, 0, k - 2)
    H, u = h[i][:, None], ((q - s[i]) / h[i])[:, None]
    a, b, ma, mb = P[i], P[i + 1], m[i] * H, m[i + 1] * H
    pos = (2 * u ** 3 - 3 * u ** 2 + 1) * a + (u ** 3 - 2 * u ** 2 + u) * ma + (3 * u ** 2 - 2 * u ** 3) * b + (u ** 3 - u ** 2) * mb
    tan = (6 * u ** 2 - 6 * u) * a + (3 * u ** 2 - 4 * u + 1) * ma + (6 * u - 6 * u ** 2) * b + (3 * u ** 2 - 2 * u) * mb
    return pos, unit(tan)


def rounded(poly, r, seg=4, closed=True, step=None):
    """Polygon with rounded corners. Returns points and exact tangents.

    step: also subdivide the straight runs so no segment is longer than this."""
    P = np.asarray(poly, float); n = len(P)
    R = np.broadcast_to(np.asarray(r, float), (n,))
    out, tan = [], []

    def add(p, t):
        if step and out:
            g = np.linalg.norm(p - out[-1])
            if g > step * 1.01 and unit(p - out[-1]) @ t > .999:
                k = int(np.ceil(g / step)); a = out[-1]
                for i in range(1, k): out.append(a + (p - a) * i / k); tan.append(t)
        out.append(p); tan.append(t)
    for i in range(n):
        p = P[i]
        if not closed and i in (0, n - 1):
            q = P[1] - p if i == 0 else p - P[-2]
            add(p, unit(q)); continue
        a, b = P[i - 1] - p, P[(i + 1) % n] - p
        la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb
        ang = np.arccos(np.clip(a @ b, -1, 1))
        if R[i] <= 0 or ang > np.pi - .02:
            add(p, unit(b - a)); continue
        t = min(R[i] / np.tan(ang / 2), .495 * la, .495 * lb)
        s, e = p + a * t, p + b * t
        for k in np.linspace(0, 1, seg + 1):
            add((1 - k) ** 2 * s + 2 * k * (1 - k) * p + k * k * e, unit((1 - k) * (p - s) + k * (e - p)))
    if closed and step:                                   # last straight run back to the start
        add(out[0], tan[0]); out.pop(); tan.pop()
    return np.array(out), np.array(tan)


def rrect(w, h, r, seg=4, cx=0., cy=0., step=None):
    return rounded([(cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2), (cx - w / 2, cy - h / 2)], r, seg, step=step)


def circle(r, n=24, cx=0., cy=0., ry=None, p=2.):
    """Circle, ellipse or superellipse (p > 2), counter-clockwise."""
    a = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    c, s = np.cos(a), np.sin(a); ry = r if ry is None else ry
    k = (np.abs(c) ** p + np.abs(s) ** p) ** (-1 / p)
    P = np.stack([r * c * k, ry * s * k], -1)
    g = np.stack([np.sign(c) * np.abs(P[:, 0] / r) ** (p - 1) / r, np.sign(s) * np.abs(P[:, 1] / ry) ** (p - 1) / ry], -1)
    g = unit(g)
    return P + [cx, cy], np.stack([-g[:, 1], g[:, 0]], -1)


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def table(xs, ys):
    """Smooth 1D function through a few values."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    if xs[0] > xs[-1]: xs, ys = xs[::-1], ys[::-1]
    d = np.diff(ys) / np.diff(xs); m = np.empty_like(ys)
    m[1:-1] = np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / np.where(d[:-1] + d[1:] == 0, 1, d[:-1] + d[1:]), 0)
    m[0], m[-1] = d[0], d[-1]

    def f(x):
        x = np.clip(np.asarray(x, float), xs[0], xs[-1])
        i = np.clip(np.searchsorted(xs, x, side='right') - 1, 0, len(xs) - 2)
        h = xs[i + 1] - xs[i]; u = (x - xs[i]) / h
        return ((2 * u ** 3 - 3 * u ** 2 + 1) * ys[i] + (u ** 3 - 2 * u ** 2 + u) * h * m[i]
                + (3 * u ** 2 - 2 * u ** 3) * ys[i + 1] + (u ** 3 - u ** 2) * h * m[i + 1])
    return f


# ---------------------------------------------------------------- places
class Frame:
    """Flat placement: right and up as seen by whoever looks at the part; c points at them."""

    def __init__(self, o, right, up):
        r = unit(right); u = unit(np.asarray(up, float) - r * (np.asarray(up, float) @ r))
        self.o, self.M = np.asarray(o, float), np.stack([r, u, np.cross(r, u)])

    def pt(self, Q): return self.o + np.asarray(Q, float) @ self.M

    def vec(self, Q, V): return np.asarray(V, float) @ self.M

    def at(self, a, b, c=0., turn=0.):
        """A frame at a point of this one, optionally turned in its own plane (degrees)."""
        t = np.radians(turn); r, u = self.M[0], self.M[1]
        return Frame(self.pt([a, b, c]), r * np.cos(t) + u * np.sin(t), u * np.cos(t) - r * np.sin(t))


class Bend:
    """Placement along a side-view curve: a across (+y), b along the curve, c out of it."""

    def __init__(self, xz, y0=0., flip=False):
        d, _ = spline(xz, 240)
        self.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(d, axis=0), axis=1))])
        self.d, self.y0, self.k, self.L = d, y0, -1. if flip else 1., self.s[-1]
        self.t = unit(np.gradient(d, axis=0))

    def pt(self, Q):
        Q = np.asarray(Q, float); a, b, c = Q[..., 0], Q[..., 1], Q[..., 2]
        q = np.clip(b, 0, self.L)
        P = np.stack([np.interp(q, self.s, self.d[:, i]) for i in (0, 1)], -1)
        T = unit(np.stack([np.interp(q, self.s, self.t[:, i]) for i in (0, 1)], -1))
        P = P + T * (b - q)[..., None]
        n = np.stack([-T[..., 1], T[..., 0]], -1) * self.k
        P = P + n * c[..., None]
        return np.stack([P[..., 0], self.y0 + a, P[..., 1]], -1)

    def vec(self, Q, V, e=2e-4):
        Q, V = np.asarray(Q, float), np.asarray(V, float)
        return unit(self.pt(Q + V * e) - self.pt(Q - V * e))


class Warp:
    """Placement through any function (a, b, c) -> car coordinates."""

    def __init__(self, fn): self.fn = fn

    def pt(self, Q): return self.fn(np.asarray(Q, float))

    def vec(self, Q, V, e=2e-4):
        Q, V = np.asarray(Q, float), np.asarray(V, float)
        return unit(self.fn(Q + V * e) - self.fn(Q - V * e))


WORLD = Frame((0, 0, 0), (1, 0, 0), (0, 1, 0))


# ---------------------------------------------------------------- surfaces
def flipped(m):
    return Mesh(m.P, [f[::-1] for f in m.F], None if m.N is None else -m.N, m.M)


def grid(P, N=None, Ti=None, Tj=None, ci=False, cj=False, toward=None, away=None, si=None):
    """Quad grid [i, j, 3] with normals from its two tangent directions.

    toward: a direction the surface should face; away: a point it should face away from.
    si: positions of the i stations when they are unevenly spaced."""
    P = np.asarray(P, float); ni, nj = P.shape[:2]

    def diff(A, ax, closed):
        if closed: return np.roll(A, -1, ax) - np.roll(A, 1, ax)
        return np.gradient(A, axis=ax)
    if N is None:
        if Ti is None: Ti = diff(P, 0, ci) if si is None else np.gradient(P, si, axis=0)
        Tj = diff(P, 1, cj) if Tj is None else Tj
        N = np.cross(unit(Ti), unit(Tj)); L = np.linalg.norm(N, axis=-1)
        N = unit(N)
        for _ in range(3):                                # poles: borrow the neighbour's normal
            bad = L < 1e-4
            if not bad.any(): break
            for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
                M, K = np.roll(N, s, ax), np.roll(L, s, ax); use = (L < 1e-4) & (K >= 1e-4)
                N[use], L[use] = M[use], K[use]
    idx = np.arange(ni * nj).reshape(ni, nj)
    a = idx if ci else idx[:-1]; b = np.roll(idx, -1, 0) if ci else idx[1:]
    j2 = lambda q: (q, np.roll(q, -1, 1)) if cj else (q[:, :-1], q[:, 1:])
    (a0, a1), (b0, b1) = j2(a), j2(b)
    F = np.stack([a0, b0, b1, a1], -1).reshape(-1, 4)
    p, nn = P.reshape(-1, 3), N.reshape(-1, 3)
    fn = np.cross(p[F[:, 2]] - p[F[:, 0]], p[F[:, 3]] - p[F[:, 1]])
    if (fn * nn[F].mean(1)).sum() < 0: F = F[:, ::-1]     # winding follows the normals
    area = np.linalg.norm(fn, axis=1)
    sign = 1
    if toward is not None: sign = np.sign((nn[F].mean(1) @ np.asarray(toward, float) * area).sum())
    if away is not None: sign = np.sign((((p[F].mean(1) - away) * nn[F].mean(1)).sum(1) * area).sum())
    if sign < 0: F, nn = F[:, ::-1], -nn
    faces = []
    for f in F.tolist():                                  # drop collapsed corners
        q = [v for k, v in enumerate(f) if np.abs(p[v] - p[f[k - 1]]).max() > 1e-7]
        if len(q) > 2: faces.append(tuple(q))
    return Mesh(p, faces, nn)


def patch(fn, us, vs, toward=None, away=None, e=1e-4):
    """Surface from fn(U, V) -> points, with exact one-sided normals at the borders."""
    us, vs = np.asarray(us, float), np.asarray(vs, float)
    U, V = np.meshgrid(us, vs, indexing='ij')
    lo, hi = lambda q, r: np.maximum(q - e * (r[-1] - r[0]), min(r[0], r[-1])), lambda q, r: np.minimum(q + e * (r[-1] - r[0]), max(r[0], r[-1]))
    if us[0] > us[-1]: us = us[::-1]; U = U[::-1]
    if vs[0] > vs[-1]: vs = vs[::-1]; V = V[:, ::-1]
    Tu = fn(hi(U, us), V) - fn(lo(U, us), V)
    Tv = fn(U, hi(V, vs)) - fn(U, lo(V, vs))
    return grid(fn(U, V), Ti=Tu, Tj=Tv, toward=toward, away=away)


def rings(place, outline, tangent, profile, cap=True, base=False, centre=None, scale=False):
    """Skin an outline through profile steps (inset, height, normal angle in degrees).

    angle 0 points sideways, 90 straight out. With scale=True inset is a factor towards the centre."""
    p, t = np.asarray(outline, float), np.asarray(tangent, float)
    if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) < 0: p, t = p[::-1], -t[::-1]
    m = np.stack([t[:, 1], -t[:, 0]], -1)
    c = p.mean(0) if centre is None else np.asarray(centre, float)
    k, Q, V = len(p), [], []
    for ins, h, ang in profile:
        q = c + (p - c) * ins if scale else p - m * ins
        a = np.radians(ang)
        Q.append(np.column_stack([q, np.full(k, h)])); V.append(np.column_stack([m * np.cos(a), np.full(k, np.sin(a))]))
    F = []
    for r in range(len(profile) - 1):
        F += [(r * k + i, r * k + (i + 1) % k, (r + 1) * k + (i + 1) % k, (r + 1) * k + i) for i in range(k)]
    if cap: F.append(tuple(range((len(profile) - 1) * k, len(profile) * k)))
    if base: F.append(tuple(range(k))[::-1])
    Q, V = np.concatenate(Q), np.concatenate(V)
    if abs(profile[0][2]) < 1e-9 and base:                # flat underside needs its own normals
        n0 = len(Q); Q = np.concatenate([Q, Q[:k]]); V = np.concatenate([V, np.tile([0, 0, -1.], (k, 1))])
        F[-1] = tuple(range(n0, n0 + k))[::-1]
    return Mesh(place.pt(Q), F, unit(place.vec(Q, V)))


def slab(place, outline, T, r=.002, seg=3, base=False, dome=0., cap=True):
    """Plate with softly rounded edges. outline = (points, tangents)."""
    p, t = outline
    a = np.linspace(0, 90, seg + 1)
    prof = [(0., 0., 0.)] + [(r * (1 - np.cos(np.radians(q))), T - r + r * np.sin(np.radians(q)), q) for q in a]
    m = rings(place, p, t, prof, cap=cap and not dome, base=base)
    if dome:                                              # a few extra rings swelling towards the middle
        inner = np.asarray(p) - np.stack([t[:, 1], -t[:, 0]], -1) * r * (1 if _ccw(p) else -1)
        c = inner.mean(0); R = np.linalg.norm(inner - c, axis=1).mean()
        ks = (1, .82, .60, .35, .12)
        pr = [(k, T + dome * (1 - k * k), 90 - np.degrees(np.arctan(2 * dome * k / R))) for k in ks]
        m = join([m, rings(place, inner, t, pr, cap=True, centre=c, scale=True)])
    return m


def _ccw(p):
    p = np.asarray(p); return np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) > 0


def bowl(place, outline, depth, r=.003, floor=True, taper=0.):
    """Recess: rolled rim, wall and floor, seen from outside."""
    p, t = np.asarray(outline[0], float), np.asarray(outline[1], float)
    if not _ccw(p): p, t = p[::-1], -t[::-1]
    m = np.stack([t[:, 1], -t[:, 0]], -1); k = len(p); Q, V = [], []
    #        inset, height, normal (outwards, up)
    prof = [(-r, 0, 0, 1), (-r * .3, -r * .3, -.7, .7), (0, -r, -1, 0), (taper, -depth + r, -1, 0),
            (taper + r * .3, -depth + r * .3, -.7, .7), (taper + r, -depth, 0, 1)]
    for ins, h, nx, nz in prof:
        Q.append(np.column_stack([p - m * ins, np.full(k, h)])); V.append(np.column_stack([m * nx, np.full(k, nz)]))
    F = []
    for q in range(len(prof) - 1):
        F += [(q * k + i, q * k + (i + 1) % k, (q + 1) * k + (i + 1) % k, (q + 1) * k + i) for i in range(k)]
    if floor: F.append(tuple(range((len(prof) - 1) * k, len(prof) * k)))
    Q, V = np.concatenate(Q), np.concatenate(V)
    return Mesh(place.pt(Q), F, unit(place.vec(Q, V)))


def holed(place, outer, inner):
    """Flat plate between an outer outline and a hole; both sampled by angle from the hole's centre."""
    p, _ = inner; p = np.asarray(p, float)
    if not _ccw(p): p = p[::-1]
    c = p.mean(0); o = np.asarray(outer, float); n = len(o)
    P2, k = [], len(p)
    ang = np.arctan2(p[:, 1] - c[1], p[:, 0] - c[0])
    ca = np.arctan2(o[:, 1] - c[1], o[:, 0] - c[0])       # use the outer corners exactly
    ray = ang.copy()
    for a in ca: ray[np.argmin(np.abs(np.angle(np.exp(1j * (ray - a)))))] = a
    for a in ray:
        d = np.array([np.cos(a), np.sin(a)]); best = 1e9
        for i in range(n):
            q, e = o[i] - c, o[(i + 1) % n] - o[i]
            det = d[0] * -e[1] + d[1] * e[0]
            if abs(det) < 1e-12: continue
            s = (q[0] * -e[1] + q[1] * e[0]) / det; u = (d[0] * q[1] - d[1] * q[0]) / det
            if s > 0 and -1e-6 <= u <= 1 + 1e-6: best = min(best, s)
        P2.append(c + d * best)
    Q = np.concatenate([np.column_stack([p, np.zeros(k)]), np.column_stack([np.array(P2), np.zeros(k)])])
    F = [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)]
    n = np.cross(place.vec(Q, np.tile([1., 0, 0], (2 * k, 1))), place.vec(Q, np.tile([0, 1., 0], (2 * k, 1))))
    return Mesh(place.pt(Q), F, unit(n))


def quad(place, w, h, c=0., cx=0., cy=0.):
    """One clean rectangle facing the viewer, corners in reading order: used for live screens."""
    Q = np.array([(cx - w / 2, cy - h / 2, c), (cx + w / 2, cy - h / 2, c), (cx + w / 2, cy + h / 2, c), (cx - w / 2, cy + h / 2, c)])
    return Mesh(place.pt(Q), [(0, 1, 2, 3)], place.vec(Q, np.tile([0, 0, 1.], (4, 1))))


def pillow(place, rx, ry, rz, p=2.6, q=2.6, nu=20, nv=12, bend=None):
    """Superellipsoid cushion centred on the place. bend(Q) may reshape local points."""
    def fn(U, V):
        cu, su, cv, sv = np.cos(U), np.sin(U), np.cos(V), np.sin(V)
        ku = (np.abs(cu) ** p + np.abs(su) ** p) ** (-1 / p); kv = (np.abs(cv) ** q + np.abs(sv) ** q) ** (-1 / q)
        Q = np.stack([rx * cu * ku * cv * kv, ry * su * ku * cv * kv, rz * sv * kv], -1)
        return place.pt(Q if bend is None else bend(Q))
    v = np.linspace(-np.pi / 2, np.pi / 2, nv + 1)
    u = np.linspace(0, 2 * np.pi, nu + 1)
    U, V = np.meshgrid(u[:-1], v, indexing='ij'); e = 1e-3
    P = fn(U, V)
    N = np.cross(fn(U + e, V) - fn(U - e, V), fn(U, np.minimum(V + e, np.pi / 2)) - fn(U, np.maximum(V - e, -np.pi / 2)))
    N = unit(N)
    ax = place.vec(np.zeros((1, 3)) if bend is None else np.zeros((1, 3)), [[0, 0, 1.]])[0]
    N[:, 0], N[:, -1] = -ax, ax
    return grid(P, N=N, ci=True, away=P.reshape(-1, 3).mean(0))


# ---------------------------------------------------------------- lines
def tube(P, r, k=8, closed=False, N0=None, oval=1., caps=True, taper=None, shape=None):
    """Round bar along a path, exact normals, no twist. shape: optional (points, tangents) section."""
    P = np.asarray(P, float)
    T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0))
    if N0 is None:                                        # parallel transport
        n = np.cross(T[0], X if abs(T[0][0]) < .8 else Z); n = unit(n); Nn = [n]
        for i in range(1, len(P)): n = unit(n - T[i] * (n @ T[i])); Nn.append(n)
        Nn = np.array(Nn)
    else:
        Nn = np.broadcast_to(np.asarray(N0, float), P.shape); Nn = unit(Nn - T * (Nn * T).sum(1, keepdims=True))
    B = np.cross(Nn, T)
    if shape is None: q, tq = circle(r, k, ry=r * oval)
    else: q, tq = shape
    m = np.stack([tq[:, 1], -tq[:, 0]], -1) * (1 if _ccw(q) else -1)
    s = np.ones(len(P)) if taper is None else np.asarray(taper, float)
    V = P[:, None] + s[:, None, None] * (B[:, None] * q[None, :, :1] + Nn[:, None] * q[None, :, 1:])
    N = unit(B[:, None] * m[None, :, :1] + Nn[:, None] * m[None, :, 1:]) * np.ones((len(P), 1, 1))
    g = grid(V, N=N, ci=closed, cj=True)
    if caps and not closed:
        k = len(q); n0 = len(g.P)
        A, Bc = V[0], V[-1]
        fa, fb = list(range(n0, n0 + k)), list(range(n0 + k, n0 + 2 * k))
        nrm = np.cross(A[1] - A[0], A[2] - A[1])
        if nrm @ T[0] > 0: fa = fa[::-1]
        nrm = np.cross(Bc[1] - Bc[0], Bc[2] - Bc[1])
        if nrm @ T[-1] < 0: fb = fb[::-1]
        g = Mesh(np.concatenate([g.P, A, Bc]), g.F + [tuple(fa), tuple(fb)],
                 np.concatenate([g.N, np.tile(-T[0], (k, 1)), np.tile(T[-1], (k, 1))]))
    return g


def strip(P, N, w, h, k=5, base=-.002, closed=False, ends=True, taper=0):
    """Half-round bead lying on a surface along a path: piping, inlays, light lines."""
    P, N = np.asarray(P, float), unit(N)
    T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0))
    N = unit(N - (N * T).sum(1, keepdims=True) * T); B = np.cross(N, T)
    a = np.linspace(np.pi, 0, k)
    q = np.stack([w / 2 * np.cos(a), h * np.sin(a)], -1); m = unit(np.stack([np.cos(a) * h, np.sin(a) * w / 2], -1))
    if base: q = np.vstack([[-w / 2, base], q, [w / 2, base]]); m = np.vstack([[-1, 0], m, [1, 0]])
    s = np.ones(len(P))
    if taper and not closed: i = np.arange(len(P)); s = np.clip((np.minimum(i, i[::-1]) + .35) / taper, 0, 1) ** .6
    V = P[:, None] + s[:, None, None] * (B[:, None] * q[None, :, :1] + N[:, None] * q[None, :, 1:])
    return grid(V, N=unit(B[:, None] * m[None, :, :1] + N[:, None] * m[None, :, 1:]), ci=closed)


def stitches(P, N, pitch=.0125, length=.0084, w=.0017, h=.0011, closed=False, tilt=0.):
    """Raised thread dashes along a path that lies on a surface; four triangles each."""
    P, N = np.asarray(P, float), np.asarray(N, float)
    if closed: P, N = np.vstack([P, P[:1]]), np.vstack([N, N[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = max(1, int(s[-1] / pitch)); c = (np.arange(n) + .5) * s[-1] / n
    at = lambda q, A: np.stack([np.interp(q, s, A[:, i]) for i in range(3)], -1)
    a, b, nn = at(np.maximum(c - length / 2, 0), P), at(np.minimum(c + length / 2, s[-1]), P), unit(at(c, N))
    t = unit(b - a); B = np.cross(nn, t)
    if tilt: d = B * np.tan(np.radians(tilt)) * length / 2; a, b = a - d, b + d
    e = t * length * .10; lo = nn * .0003
    V = np.stack([a - B * w / 2 - lo, a + B * w / 2 - lo, b + B * w / 2 - lo, b - B * w / 2 - lo, a + e + nn * h, b - e + nn * h], 1)
    M = np.stack([-B - t * .5, B - t * .5, B + t * .5, -B + t * .5, nn, nn], 1)
    F = []
    for i in range(n):
        k = 6 * i; F += [(k + 1, k + 2, k + 5, k + 4), (k + 3, k + 0, k + 4, k + 5)]
    m = Mesh(V.reshape(-1, 3), F, unit(M.reshape(-1, 3)))
    f = m.F[0]; fn = np.cross(m.P[f[1]] - m.P[f[0]], m.P[f[2]] - m.P[f[0]])
    return m if fn @ (m.N[1] + m.N[4]) > 0 else Mesh(m.P, [q[::-1] for q in m.F], m.N)


def lathe(place, prof, n=24):
    """Turned part about the place's c axis. prof: (radius, height) with sharp corners where a point repeats."""
    p = np.asarray(prof, float); a = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    out = []
    start = 0
    cuts = [i for i in range(1, len(p)) if np.allclose(p[i], p[i - 1])] + [len(p)]
    for e in cuts:
        q = p[start:e]; start = e
        if len(q) < 2: continue
        t = unit(np.gradient(q, axis=0)); m = np.stack([t[:, 1], -t[:, 0]], -1)
        c, s = np.cos(a)[:, None], np.sin(a)[:, None]
        Q = np.stack([c * q[:, 0], s * q[:, 0], np.ones((n, 1)) * q[:, 1]], -1)
        V = np.stack([c * m[:, 0], s * m[:, 0], np.ones((n, 1)) * m[:, 1]], -1)
        out.append(grid(place.pt(Q), N=unit(place.vec(Q, V)), ci=True))
    return join(out)


M_OUT = np.array([(.66, 0), (.66, 1), (.47, 1), (0, .40), (-.47, 1), (-.66, 1), (-.66, 0), (-.46, 0),
                  (-.46, .62), (0, .06), (.46, .62), (.46, 0)]) - [0, .5]
SUN = np.array([(0, 1.02), (.17, .80), (0, .58), (-.17, .80)]) - [0, .5]


def emblem(place, s, T=.002):
    """The Mathur mark: twin peaks with the rising sun between them. Returns (peaks, sun)."""
    def solid(poly):
        p = poly * s
        if not _ccw(p): p = p[::-1]
        k = len(p); e = np.roll(p, -1, 0) - p
        P, N, F = [], [], [tuple(range(k))]
        P.append(np.column_stack([p, np.full(k, T)])); N.append(np.tile([0, 0, 1.], (k, 1)))
        for i in range(k):
            n = unit(np.array([e[i][1], -e[i][0], 0])); b = k + 4 * i; j = (i + 1) % k
            P.append([(*p[i], -.0006), (*p[j], -.0006), (*p[j], T), (*p[i], T)]); N.append(np.tile(n, (4, 1)))
            F.append((b, b + 1, b + 2, b + 3))
        Q = np.concatenate(P)
        return Mesh(place.pt(Q), F, unit(place.vec(Q, np.concatenate(N))))
    return solid(M_OUT), solid(SUN)


# ---------------------------------------------------------------- components
def mir(parts):
    return [(m.mirrored(), mat, a) for m, mat, a in parts]


def sides(cid, name, group, build, seat_side=True, **kw):
    """Left and right components from one left-hand build. Text may use {side} and {who}."""
    parts = build() if callable(build) else build
    out = []
    for tag, s, who in (('left', 1, "driver's"), ('right', -1, "front passenger's")):
        k = {}
        for key, v in kw.items():
            if isinstance(v, str): v = v.format(side=tag, who=who)
            elif key == 'specs': v = dict(v)
            elif key in ('pivot', 'explode') and v is not None: v = (v[0], v[1] * s, v[2])
            elif key == 'motion' and v is not None:
                a = v['axis']; v = dict(v, axis=(a[0], a[1] * s, a[2]))
                if v['kind'] != 'slide' and s < 0: v['axis'] = (-a[0], a[1], -a[2])
            k[key] = v
        out.append(Component(f'{cid}_{tag}', name.format(side=tag, Side=tag.capitalize(), who=who), group,
                             parts if s > 0 else mir(parts), **k))
    return out
