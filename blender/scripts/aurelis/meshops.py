"""Mesh tools: cut panels from the body surface, sweep trims, revolve wheels."""
from collections import defaultdict
import numpy as np

UP = np.array([0, 0, 1.0])


def unit(a):
    a = np.asarray(a, float)
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


class Mesh:
    """Vertices, polygons and optional exact normals."""

    def __init__(self, P, F, N=None, M=None):
        self.M = M                      # optional material slot per face
        self.P = np.asarray(P, float).reshape(-1, 3)
        self.F = [tuple(int(i) for i in f) for f in F]
        self.N = None if N is None else np.asarray(N, float).reshape(-1, 3)

    def mirrored(self):
        m = np.array([1, -1, 1.0])
        return Mesh(self.P * m, [f[::-1] for f in self.F], None if self.N is None else self.N * m, self.M)

    def moved(self, d):
        return Mesh(self.P + np.asarray(d), self.F, self.N, self.M)

    def whole(self):
        """Join with the mirror image, sharing the vertices on the centreline."""
        n, on = len(self.P), np.abs(self.P[:, 1]) < 1e-4
        self.P[on, 1] = 0
        remap = np.where(on, np.arange(n), np.cumsum(~on) - 1 + n)
        m = self.mirrored()
        N = None if self.N is None else np.concatenate([self.N, m.N[~on]])
        return Mesh(np.concatenate([self.P, m.P[~on]]), self.F + [tuple(remap[i] for i in f) for f in m.F], N,
                    None if self.M is None else self.M * 2)

    def tris(self):
        return sum(len(f) - 2 for f in self.F)


def join(ms):
    ms = [m for m in ms if m is not None and len(m.F)]
    P, F, N, k = [], [], [], 0
    exact = all(m.N is not None for m in ms)
    for m in ms:
        P.append(m.P); F += [tuple(i + k for i in f) for f in m.F]; k += len(m.P)
        if exact: N.append(m.N)
    return Mesh(np.concatenate(P), F, np.concatenate(N) if exact else None)


# ---------------------------------------------------------------- 2D outlines
def fillet(poly, radius, seg=7):
    """Round polygon corners. radius: one number or one per corner."""
    poly = np.asarray(poly, float)
    n = len(poly)
    R = np.broadcast_to(np.asarray(radius, float), (n,))
    out = []
    for i in range(n):
        p, a, b = poly[i], poly[i - 1] - poly[i], poly[(i + 1) % n] - poly[i]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        ang = np.arccos(np.clip(a @ b, -1, 1))
        if R[i] <= 0 or ang > np.pi - .02:
            out.append(p); continue
        t = min(R[i] / np.tan(ang / 2), .49 * la, .49 * lb)
        s, e = p + a * t, p + b * t
        for k in np.linspace(0, 1, seg):     # quadratic blend: softer than an arc
            out.append((1 - k) ** 2 * s + 2 * k * (1 - k) * p + k * k * e)
    return np.array(out)


def sdf(poly, X, Y):
    """Signed distance to a polygon, negative inside."""
    poly = np.asarray(poly, float)
    p = np.stack([np.ravel(X), np.ravel(Y)], -1)
    # far away the exact value does not matter: use the distance to the bounding box
    box = np.linalg.norm(np.maximum(np.maximum(poly.min(0) - p, p - poly.max(0)), 0), axis=1)
    close = box < .10
    if not close.all():
        out = box.copy()
        if close.any(): out[close] = sdf(poly, p[close, 0], p[close, 1])
        return out.reshape(np.shape(X))
    a, b = poly, np.roll(poly, -1, 0)
    best, inside = np.full(len(p), 1e9), np.zeros(len(p), bool)
    for s, e in zip(a, b):
        d = e - s
        w = p - s
        t = np.clip((w @ d) / max(d @ d, 1e-12), 0, 1)
        best = np.minimum(best, ((w - t[:, None] * d) ** 2).sum(1))
        c = (s[1] > p[:, 1]) != (e[1] > p[:, 1])
        with np.errstate(divide='ignore', invalid='ignore'):
            inside ^= c & (p[:, 0] < d[0] * (p[:, 1] - s[1]) / d[1] + s[0])
    return (np.where(inside, -1, 1) * np.sqrt(best)).reshape(np.shape(X))


# ---------------------------------------------------------------- panel cutting
class Cutter:
    LEVELS, SEG = 2, 3            # default edge refinement and rounding steps
    BAND = .7                     # how far from a cut the mesh is refined, in cell diagonals
    CORNERS = 0                   # extra refinement only where a cut turns a corner

    def __init__(self, surf, size=0.03):
        self.s = surf
        us = self._ticks(lambda t: surf.pos(t, np.full_like(t, 6.0)), surf.nu, size)
        vs = self._ticks(lambda t: surf.pos(np.full_like(t, 14.0), t), surf.nv, size)
        self.shape = (len(us), len(vs))
        U, V = np.meshgrid(us, vs, indexing='ij')
        self.A = surf.attrs(U.ravel(), V.ravel())
        i = np.arange(U.size).reshape(U.shape)
        self.Q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)

    @staticmethod
    def _ticks(fn, n, size):
        out = []
        for k in range(n):
            t = np.linspace(k, k + 1, 20)
            L = np.linalg.norm(np.diff(fn(t), axis=0), axis=1).sum()
            out.append(np.linspace(k, k + 1, max(1, int(np.ceil(L / size))) + 1)[:-1])
        return np.append(np.concatenate(out), n)

    def thin_ends(self):
        """Columns crowd together towards the roof centreline; merge the ones that are needlessly close."""
        nu, nv = self.shape
        i = np.arange(nu * nv).reshape(nu, nv)
        roof = np.searchsorted(self.A['v'].reshape(nu, nv)[0], 17.2)
        P = self.A['P'].reshape(nu, nv, 3)[:, -4]
        keep, last = [0], P[0]
        for k in range(1, nu):
            if np.linalg.norm(P[k] - last) > .055 or k == nu - 1: keep.append(k); last = P[k]
        q = self.Q.reshape(nu - 1, nv - 1, 4)
        low = [tuple(f) for f in q[:, :roof].reshape(-1, 4).tolist()]
        top = []
        for a, b in zip(keep[:-1], keep[1:]):
            top += [(i[a, j], i[b, j], i[b, j + 1], i[a, j + 1]) for j in range(roof, nv - 1)]
        self.Q = np.array(low + top)

    def cut(self, field, levels=None, hem=(.0022, .014), offset=0.0, seg=None):
        """Keep the part of the surface where field < 0, with crisp, rolled edges."""
        levels = self.LEVELS if levels is None else levels
        seg = self.SEG if seg is None else seg
        A, Q = self.A, self.Q
        f = field(A)
        P = A['P']
        diag = np.linalg.norm(P[Q[:, 0]] - P[Q[:, 2]], axis=1)
        Q = Q[f[Q].min(1) < .6 * diag]
        used, inv = np.unique(Q, return_inverse=True)
        Q = inv.reshape(-1, 4)
        A = {k: a[used] for k, a in A.items()}
        f = f[used]
        U, V = list(A['u']), list(A['v'])
        mids = {}
        for level in range(levels + (self.CORNERS if levels == self.LEVELS else 0)):
            P = A['P']
            diag = np.linalg.norm(P[Q[:, 0]] - P[Q[:, 2]], axis=1)
            fq = f[Q]
            near = (fq.min(1) < 0) & (fq.max(1) > 0)
            if level < levels: near |= np.abs(fq).min(1) < self.BAND * diag
            else:                                      # a straight cut is already exact, a corner is not
                i = np.nonzero(near & (np.abs(fq).max(1) < .05))[0]; near[:] = False
                if len(i):
                    uv = [np.array(w)[Q[i]].mean(1) for w in (U, V)]
                    near[i] = np.abs(field(self.s.attrs(*uv)) - fq[i].mean(1)) > .0011
            new, nu0 = [], len(U)

            def mid(a, b):
                k = (a, b) if a < b else (b, a)
                if k not in mids:
                    mids[k] = len(U); U.append((U[a] + U[b]) / 2); V.append((V[a] + V[b]) / 2)
                return mids[k]
            for a, b, c, d in Q[near].tolist():
                ab, bc, cd, da = mid(a, b), mid(b, c), mid(c, d), mid(d, a)
                m = len(U); U.append((U[a] + U[c]) / 2); V.append((V[a] + V[c]) / 2)
                new += [(a, ab, m, da), (ab, b, bc, m), (m, bc, c, cd), (da, m, cd, d)]
            if not new: break
            Q = np.concatenate([Q[~near], np.array(new)])
            B = self.s.attrs(np.array(U[nu0:]), np.array(V[nu0:]))
            f = np.concatenate([f, field(B)])
            A = {k: np.concatenate([A[k], B[k]]) for k in A}

        def edge(a, b):
            k = (a, b) if a < b else (b, a)
            m = mids.get(k)
            return [a] if m is None else edge(a, m) + edge(m, b)
        polys, cache, cu, cv, base = [], {}, [], [], len(U)
        keep = f <= 0
        for q in Q.tolist():
            poly = edge(q[0], q[1]) + edge(q[1], q[2]) + edge(q[2], q[3]) + edge(q[3], q[0])
            k = [keep[i] for i in poly]
            if all(k): polys.append(poly); continue
            if not any(k): continue
            out = []
            for i, a in enumerate(poly):
                b = poly[(i + 1) % len(poly)]
                if keep[a]: out.append(a)
                if keep[a] != keep[b]:
                    key = (a, b) if a < b else (b, a)
                    if key not in cache:
                        t = f[key[0]] / (f[key[0]] - f[key[1]])
                        cache[key] = base + len(cu)
                        cu.append(U[key[0]] + (U[key[1]] - U[key[0]]) * t)
                        cv.append(V[key[0]] + (V[key[1]] - V[key[0]]) * t)
                    out.append(cache[key])
            if len(out) > 2: polys.append(out)
        if cu:
            B = self.s.attrs(np.array(cu), np.array(cv))
            A = {k: np.concatenate([A[k], B[k]]) for k in A}
        if not polys: return None
        used, inv = np.unique(np.concatenate([np.array(p) for p in polys]), return_inverse=True)
        out, k = [], 0
        for p in polys:
            out.append(tuple(inv[k:k + len(p)])); k += len(p)
        m = Mesh(A['P'][used] + A['N'][used] * offset, out, A['N'][used])
        m.uv = np.stack([A['u'][used], A['v'][used]], -1)
        return add_hem(m, *hem, seg=seg) if hem else m


def boundary(m):
    """Directed boundary edges, ignoring the centreline where halves join."""
    e = {}
    for f in m.F:
        for a, b in zip(f, f[1:] + f[:1]): e[(a, b)] = 1
    on = np.abs(m.P[:, 1]) < 1e-4
    return [(a, b) for a, b in e if (b, a) not in e and not (on[a] and on[b])]


def add_hem(m, r, depth, seg=3):
    """Roll the panel edge over a small radius and fold it inwards."""
    E = boundary(m)
    if not E: return m
    acc = defaultdict(lambda: np.zeros(3))
    for a, b in E:
        t = unit(m.P[b] - m.P[a])
        for i in (a, b): acc[i] += np.cross(t, m.N[i])
    ids = list(acc)
    B = np.array([acc[i] for i in ids])
    N, P0 = m.N[ids], m.P[ids]
    B -= (B * N).sum(1, keepdims=True) * N
    B[np.abs(P0[:, 1]) < 1e-4, 1] = 0
    B = unit(B)
    idx = {v: i for i, v in enumerate(ids)}
    P, NN, F = [m.P], [m.N], list(m.F)
    prev = lambda i: ids[i]
    n0, n = len(m.P), len(ids)
    ang = list(np.linspace(0, np.pi / 2, seg + 1)[1:])
    for k, a in enumerate(ang + [None]):
        if a is None:
            P.append(P0 + B * r - N * (r + depth)); NN.append(B)
        else:
            P.append(P0 + B * r * np.sin(a) - N * r * (1 - np.cos(a))); NN.append(N * np.cos(a) + B * np.sin(a))
        cur = n0 + k * n
        for a_, b_ in E:
            i, j = idx[a_], idx[b_]
            F.append((prev(j), prev(i), cur + i, cur + j))
        prev = lambda i, c=cur: c + i
    return Mesh(np.concatenate(P), F, np.concatenate(NN), [0] * (len(F) - len(E)) + [1] * len(E))


# ---------------------------------------------------------------- sweeps
def resample(P, step, closed=False, N=None):
    P = np.asarray(P, float)
    Q = np.vstack([P, P[:1]]) if closed else P
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    n = max(2, int(np.ceil(s[-1] / step)) + 1)
    t = np.linspace(0, s[-1], n)
    if closed: t = t[:-1]
    out = np.stack([np.interp(t, s, Q[:, k]) for k in range(Q.shape[1])], -1)
    if N is None: return out
    M = np.vstack([N, N[:1]]) if closed else N
    return out, unit(np.stack([np.interp(t, s, M[:, k]) for k in range(3)], -1))


def bead(w, h, k=10, base=-.004):
    """Half-round trim profile, width w and proud height h."""
    a = np.linspace(np.pi, 0, k)
    return np.vstack([[-w / 2, base], np.stack([w / 2 * np.cos(a), h * np.sin(a)], -1), [w / 2, base]])


def rbox(w, h, r, k=3):
    """Rounded rectangle profile centred on the path."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for a in np.radians(np.linspace(a0, a0 + 90, k + 1)):
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    return np.array(pts)


def sweep(P, N, profile, closed=False, ring=True, scale=None, caps=True):
    """Sweep profile (across, outward) along a path with known outward normals."""
    P, N, prof = np.asarray(P, float), unit(N), np.asarray(profile, float)
    T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0)
    T = unit(T)
    N = unit(N - (N * T).sum(1, keepdims=True) * T)
    B = np.cross(N, T)
    n, k = len(P), len(prof)
    sc = np.ones((n, 2)) if scale is None else np.asarray(scale, float).reshape(n, -1) * np.ones((1, 2))
    V = P[:, None] + B[:, None] * (prof[None, :, :1] * sc[:, None, :1]) + N[:, None] * (prof[None, :, 1:] * sc[:, None, 1:])
    F, segs = [], range(n if closed else n - 1)
    for i in segs:
        i2 = (i + 1) % n
        for a in range(k if ring else k - 1):
            b = (a + 1) % k
            F.append((i * k + a, i2 * k + a, i2 * k + b, i * k + b))
    if caps and not closed and ring:
        F += [tuple(range(k)), tuple(range((n - 1) * k, n * k))[::-1]]
    m = Mesh(V.reshape(-1, 3), F)
    return outward(m)


def outward(m):
    """Flip a closed mesh if its faces point inwards."""
    vol = 0.
    for f in m.F:
        a = m.P[f[0]]
        for i in range(1, len(f) - 1): vol += a @ np.cross(m.P[f[i]], m.P[f[i + 1]])
    if vol < 0: m.F = [f[::-1] for f in m.F]
    return m


def revolve(profile, seg=96, a0=0., a1=2 * np.pi):
    """Revolve (radius, y) points about the Y axis."""
    pr = np.asarray(profile, float)
    full = abs(a1 - a0 - 2 * np.pi) < 1e-6
    A = np.linspace(a0, a1, seg + 1)[:-1] if full else np.linspace(a0, a1, seg + 1)
    V = np.stack([np.cos(A)[:, None] * pr[:, 0], np.tile(pr[:, 1], (len(A), 1)), np.sin(A)[:, None] * pr[:, 0]], -1)
    k, F = len(pr), []
    for i in range(len(A) if full else len(A) - 1):
        j = (i + 1) % len(A)
        F += [(i * k + a, i * k + a + 1, j * k + a + 1, j * k + a) for a in range(k - 1)]
    return Mesh(V.reshape(-1, 3), F)


def extrude(poly, depth, origin, right, up, bevel=.0):
    """Solid from a flat outline; the front face points along right x up."""
    poly = np.asarray(poly, float)
    area = np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1])
    if area < 0: poly = poly[::-1]
    right, up = unit(right), unit(up)
    n = np.cross(right, up)
    e = unit(np.roll(poly, -1, 0) - poly)
    nrm = np.stack([e[:, 1], -e[:, 0]], -1)
    m = nrm + np.roll(nrm, 1, 0)
    m = m / np.maximum((m * nrm).sum(1, keepdims=True), .35)
    rings = [(poly, 0.), (poly, depth - bevel), (poly - m * bevel, depth)] if bevel else [(poly, 0.), (poly, depth)]
    V, k = [], len(poly)
    for pts, h in rings: V.append(origin + pts[:, :1] * right + pts[:, 1:] * up + n * h)
    F = [tuple(range((len(rings) - 1) * k, len(rings) * k)), tuple(range(k))[::-1]]
    for r in range(len(rings) - 1):
        F += [(r * k + i, r * k + (i + 1) % k, (r + 1) * k + (i + 1) % k, (r + 1) * k + i) for i in range(k)]
    return Mesh(np.concatenate(V), F)


def loft(rings, caps=True):
    """Skin a list of equal-length closed rings."""
    k, F = len(rings[0]), []
    for i in range(len(rings) - 1):
        F += [(i * k + a, i * k + (a + 1) % k, (i + 1) * k + (a + 1) % k, (i + 1) * k + a) for a in range(k)]
    if caps: F += [tuple(range(k))[::-1], tuple(range((len(rings) - 1) * k, len(rings) * k))]
    return outward(Mesh(np.concatenate(rings), F))
