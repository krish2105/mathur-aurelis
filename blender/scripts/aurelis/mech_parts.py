"""Small engineering shapes shared by the mechanical modules.

Everything is plain numpy geometry in metres. Triangle counts are kept low on
purpose: one-segment bevels with area-weighted normals read as rounded edges.
"""
import numpy as np
from .meshops import Mesh, Cutter, join, unit, fillet, rbox

X, Y, Z = np.eye(3)
FACET = dict(error=.0009, trim=.0008)          # largest gap between a facet and the true circle, and between a lathe profile and its simplified copy


def facets(r, seg, least=6):
    """Fewest sides that keep a circle of radius r looking round, never more than seg."""
    n = np.pi / np.arccos(np.clip(1 - FACET['error'] / max(r, 1e-4), -1, 1 - 1e-6))
    return int(min(seg, max(least, 2 * np.ceil(n / 2))))


def basis(n, ref=None):
    """Right-handed frame (a, b, n) with b as close to ref as possible."""
    n = unit(n)
    if ref is None: ref = Z if abs(n[2]) < .9 else X
    a = unit(np.cross(ref, n))
    return a, np.cross(n, a), n


# ------------------------------------------------------------------ shading
def soft(m, deg=48):
    """Area-weighted normals, split where faces meet at more than deg."""
    if m.N is not None or not len(m.F): return m
    cnt = np.array([len(f) for f in m.F])
    idx = np.concatenate([np.array(f) for f in m.F])
    fid = np.repeat(np.arange(len(cnt)), cnt)
    first = np.cumsum(cnt) - cnt
    nxt = np.arange(len(idx)) + 1
    nxt[first + cnt - 1] = first
    p0 = m.P[idx[first]][fid]
    cr = np.cross(m.P[idx] - p0, m.P[idx[nxt]] - p0)
    A = np.stack([np.bincount(fid, cr[:, k], len(cnt)) for k in range(3)], -1)
    n = unit(A)
    order = np.argsort(idx, kind='stable')
    vs, f1 = idx[order], fid[order]
    num = np.bincount(vs, minlength=len(m.P))
    start = np.cumsum(num) - num
    k = num[vs]
    c1 = np.repeat(np.arange(len(vs)), k)
    off = np.arange(k.sum()) - np.repeat(np.cumsum(k) - k, k)
    c2 = np.repeat(start[vs], k) + off
    ok = (n[f1[c1]] * n[f1[c2]]).sum(1) > np.cos(np.radians(deg))
    c1, c2 = c1[ok], c2[ok]
    S = np.stack([np.bincount(c1, A[f1[c2], j], len(vs)) for j in range(3)], -1)
    S = unit(np.where(np.linalg.norm(S, axis=1, keepdims=True) > 1e-14, S, n[f1] + 1e-9))
    N = np.empty_like(S); N[order] = S
    key = np.concatenate([idx[:, None], np.round(N * 200).astype(int)], 1)
    _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel().tolist()
    F = [tuple(inv[a:a + c]) for a, c in zip(first.tolist(), cnt.tolist())]
    return Mesh(m.P[idx[i]], F, N[i])


class Kit:
    """Collects geometry by material, ready for a Component."""

    def __init__(self): self.d = {}

    def add(self, mat, *ms, a=48):
        for m in ms:
            if m is None: continue
            if isinstance(m, (list, tuple)): self.add(mat, *m, a=a); continue
            self.d.setdefault(mat, []).append(soft(m, a))
        return self

    def merge(self, other):
        for k, v in other.d.items(): self.d.setdefault(k, []).extend(v)
        return self

    def map(self, fn):
        for k in self.d: self.d[k] = [fn(m) for m in self.d[k]]
        return self

    def mirrored(self):
        k = Kit(); k.d = {a: [m.mirrored() for m in b] for a, b in self.d.items()}
        return k

    def side(self, s): return self if s > 0 else self.mirrored()

    def parts(self): return [(join(v), k, None) for k, v in self.d.items() if v]


def put(m, p, ax=X, ay=Y, az=Z):
    """Move a mesh modelled at the origin into the frame (ax, ay, az) at p."""
    R = np.stack([unit(ax), unit(ay), unit(az)])
    flip = np.linalg.det(R) < 0
    return Mesh(m.P @ R + np.asarray(p, float), [f[::-1] for f in m.F] if flip else m.F,
                None if m.N is None else m.N @ R)


def turned(m, deg, axis, p=(0, 0, 0)):
    """Rotate a mesh about an axis through p."""
    t, k = np.radians(deg), unit(axis)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R = (np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K).T
    p = np.asarray(p, float)
    return Mesh((m.P - p) @ R + p, m.F, None if m.N is None else m.N @ R)


def flipped(m): return Mesh(m.P, [f[::-1] for f in m.F], None if m.N is None else -m.N)


def trimmed(prof, tol):
    """Profile without the points that sit within tol of the line between their neighbours (Douglas-Peucker)."""
    q = np.asarray(prof, float)
    keep = np.zeros(len(q), bool); keep[[0, -1]] = True; todo = [(0, len(q) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        d, m = q[b] - q[a], q[a + 1:b] - q[a]; l = d @ d
        t = np.clip(m @ d / l, 0, 1) if l > 1e-16 else np.zeros(len(m))
        e = np.linalg.norm(m - t[:, None] * d, axis=1); i = int(np.argmax(e))
        if e[i] > tol: keep[a + 1 + i] = True; todo += [(a, a + 1 + i), (a + 1 + i, b)]
    return [prof[i] for i in np.flatnonzero(keep)]


# ------------------------------------------------------------------ solids
def turn(prof, p=(0, 0, 0), axis=X, seg=16, ref=None, arc=None):
    """Lathe (radius, height) points about axis. Go out, up, then in: faces point outwards."""
    a, b, n = basis(axis, ref); prof = list(prof)
    if len(prof) > 3: prof = trimmed(prof, min(FACET['trim'], .12 * max(r for r, _ in prof)))
    seg = facets(max(r for r, _ in prof), seg)
    if arc is not None: seg = max(4, int(np.ceil(seg * abs(arc[1] - arc[0]) / 360)))
    A = np.linspace(0, 2 * np.pi, seg + 1)[:-1] if arc is None else np.radians(np.linspace(arc[0], arc[1], seg + 1))
    C = np.cos(A)[:, None] * a + np.sin(A)[:, None] * b
    P, F, prev, k = [], [], None, 0
    q = len(A); step = [(j, (j + 1) % q) for j in range(q if arc is None else q - 1)]
    c0 = c1 = False
    if arc is None and len(prof) > 2:                                      # flat ends become one polygon
        c0 = prof[0][0] < 1e-7 and abs(prof[0][1] - prof[1][1]) < 1e-7
        c1 = prof[-1][0] < 1e-7 and abs(prof[-1][1] - prof[-2][1]) < 1e-7
        prof = prof[c0:len(prof) - c1]
    for r, h in prof:
        if r < 1e-7: P.append((n * h)[None]); cur = (k, 1); k += 1
        else: P.append(C * r + n * h); cur = (k, q); k += q
        if prev is not None:
            (i, m), (o, l) = prev, cur
            if m > 1 and l > 1: F += [(i + s, i + e, o + e, o + s) for s, e in step]
            elif m > 1: F += [(i + s, i + e, o) for s, e in step]
            elif l > 1: F += [(i, o + e, o + s) for s, e in step]
        prev = cur
    if c0: F.append(tuple(range(q))[::-1])
    if c1: F.append(tuple(range(k - q, k)))
    return Mesh(np.concatenate(P) + np.asarray(p, float), F)


def rod(p0, p1, r, seg=10, ch=0., r1=None, caps=True):
    """Cylinder between two points with chamfered ends."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L, r1 = np.linalg.norm(p1 - p0), r if r1 is None else r1
    pr = ([(0, 0)] if caps else []) + ([(r - ch, 0), (r, ch)] if ch else [(r, 0)])
    pr += ([(r1, L - ch), (r1 - ch, L)] if ch else [(r1, L)]) + ([(0, L)] if caps else [])
    return turn(pr, p0, p1 - p0, seg)


def ring(p, axis, r0, r1, w, seg=16, ch=0.):
    """Washer or bush: inner radius r0, outer r1, width w centred on p."""
    h = w / 2
    pr = [(r0, -h), (r1 - ch, -h), (r1, -h + ch), (r1, h - ch), (r1 - ch, h), (r0, h), (r0, -h)] if ch else \
         [(r0, -h), (r1, -h), (r1, h), (r0, h), (r0, -h)]
    return turn(pr, p, axis, seg)


def skin(rings, cap0=True, cap1=True, loop=False):
    """Loft closed rings; orientation is fixed automatically."""
    R = [np.asarray(r, float) for r in rings]
    k, n, F = len(R[0]), len(R), []
    for i in range(n if loop else n - 1):
        j = (i + 1) % n
        F += [(i * k + a, i * k + (a + 1) % k, j * k + (a + 1) % k, j * k + a) for a in range(k)]
    P = np.concatenate(R)
    c0, c1 = tuple(range(k))[::-1], tuple(range((n - 1) * k, n * k))
    vol, o = 0., P.mean(0)
    for f in F + ([] if loop else [c0, c1]):
        q = P[list(f)] - o
        vol += (np.cross(q[1:-1], q[2:]) @ q[0]).sum()
    if not loop: F += ([c0] if cap0 else []) + ([c1] if cap1 else [])
    return Mesh(P, F if vol > 0 else [f[::-1] for f in F])


def inset(poly, d):
    poly = np.asarray(poly, float)
    e = unit(np.roll(poly, -1, 0) - poly)
    nrm = np.stack([e[:, 1], -e[:, 0]], -1)
    m = nrm + np.roll(nrm, 1, 0)
    return poly - m / np.maximum((m * nrm).sum(1, keepdims=True), .35) * d


def ccw(poly):
    poly = np.asarray(poly, float)
    a = np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1])
    return poly if a > 0 else poly[::-1]


def slab(poly, t, p, ax, ay, ch=0., both=True, back=True):
    """Plate of thickness t from an outline in the (ax, ay) plane, rising along ax x ay."""
    poly = ccw(poly); ax, ay = unit(ax), unit(ay); n = np.cross(ax, ay)
    both = both and t > .010                         # thin plates only need their front edge softened
    f = lambda q, h: np.asarray(p, float) + q[:, :1] * ax + q[:, 1:] * ay + n * h
    if ch:
        s = inset(poly, ch)
        r = ([f(s, 0), f(poly, ch)] if both else [f(poly, 0)]) + [f(poly, t - ch), f(s, t)]
    else: r = [f(poly, 0), f(poly, t)]
    return skin(r, cap0=back)


def box(c, size, ch=0., ax=X, ay=Y):
    """Box centred on c. With ch the edges are chamfered; small boxes keep four plain corners."""
    (w, d, h), ax, ay = size, unit(ax), unit(ay)
    n = np.cross(ax, ay)
    q = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    if max(size) < .040: ch = 0
    if ch and sorted(size)[1] > .045: q = [(x + sx * ch, y + sy * ch) for (x, y), s in zip(q, (((0, 1), (1, 0)), ((-1, 0), (0, 1)), ((0, -1), (-1, 0)), ((1, 0), (0, -1)))) for sx, sy in s]
    return slab(q, h, np.asarray(c, float) - n * h / 2, ax, ay, ch * .9)


def hexbolt(p, n, s=.007, flange=False, h=None):
    """Hex head, 16 triangles; s is the head radius. A flange adds a shallow washer face."""
    h = h or s * .9
    m = turn([(s, -s * .3), (s, h * .85), (s * .8, h), (0, h)] if flange else [(s, -s * .3), (s, h), (0, h)], p, n, 6)
    return join([m, turn([(s * 1.55, 0), (s * 1.40, s * .32), (0, s * .32)], p, n, 8)]) if flange else m


def bolts(ps, n, s=.007, flange=False): return [hexbolt(p, n, s, flange) for p in ps]


def rib(p0, p1, h, t, up=Z, h1=None):
    """Tapered casting web standing on the line p0-p1."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d, up = unit(p1 - p0), unit(up)
    s, h1 = unit(np.cross(d, up)), h if h1 is None else h1
    rg = [np.array([p + s * t / 2, p + s * t * .28 + up * q, p - s * t * .28 + up * q, p - s * t / 2]) for p, q in ((p0, h), (p1, h1))]
    m = skin(rg)                                                           # the foot rests on another part, so it needs no faces
    return Mesh(m.P, [f for f in m.F if not {q % 4 for q in f} == {0, 3}])


# ------------------------------------------------------------------ paths
def bend(pts, R=.03, deg=22):
    """Turn the corners of a polyline into arcs of radius R."""
    pts = [np.asarray(p, float) for p in pts]
    R = np.broadcast_to(np.asarray(R, float), (len(pts),))
    L = [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p, a, b = pts[i], unit(pts[i - 1] - pts[i]), unit(pts[i + 1] - pts[i])
        t = np.pi - np.arccos(np.clip(a @ b, -1, 1))
        if t < .05 or R[i] <= 0: out.append(p); continue
        k = np.tan(t / 2)
        d = min(R[i] * k, L[i - 1] * (.96 if i == 1 else .49), L[i] * (.96 if i == len(pts) - 2 else .49))
        r = d / k
        c = p + unit(a + b) * r / np.cos(t / 2)
        u = p + a * d - c
        for q in np.linspace(0, t, max(2, int(np.ceil(np.degrees(t) / deg)) + 1)):
            out.append(c + u * np.cos(q) - a * r * np.sin(q))
    out.append(pts[-1])
    keep = [out[0]] + [q for p, q in zip(out, out[1:]) if np.linalg.norm(q - p) > 1e-5]
    return np.array(keep)


def frames(P, up=None, loop=False):
    """Tangents and a twist-free frame along a path (or one that follows up)."""
    P = np.asarray(P, float)
    if loop: T = unit(unit(np.roll(P, -1, 0) - P) + unit(P - np.roll(P, 1, 0)))
    else:
        s = unit(np.diff(P, axis=0))
        T = unit(np.concatenate([s[:1], s[:-1] + s[1:], s[-1:]]))
    if up is not None:
        A = unit(np.cross(np.broadcast_to(np.asarray(up, float), T.shape), T))
        return T, A, np.cross(T, A)
    a = basis(T[0])[0]; A = [a]
    for i in range(1, len(T)):
        c, d = np.cross(T[i - 1], T[i]), T[i - 1] @ T[i]
        a = a * d + np.cross(c, a) + c * (c @ a) / (1 + d)
        a = unit(a - T[i] * (a @ T[i])); A.append(a)
    A = np.array(A)
    return T, A, np.cross(T, A)


def tube(pts, r, seg=8, R=.03, deg=24, caps=True, bore=0., loop=False):
    """Bent pipe. r: one radius, or a list spread evenly along the length. bore: wall for open ends."""
    P = np.asarray(pts, float) if R is None else bend(pts, R, deg)
    T, A, B = frames(P, loop=loop)
    if np.ndim(r):
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s /= s[-1]
        rr = np.interp(s, np.linspace(0, 1, len(r)), r)
    else: rr = np.full(len(P), float(r))
    a = np.linspace(0, 2 * np.pi, facets(rr.max(), seg, 4 if rr.max() < .0046 else 5) + 1)[:-1]
    ca, sa = np.cos(a)[:, None], np.sin(a)[:, None]
    f = lambda i, q, d=0.: P[i] + T[i] * d + (A[i] * ca + B[i] * sa) * q
    rg = [f(i, rr[i]) for i in range(len(P))]
    if bore and caps:
        k0, k1 = rr[0] - bore, rr[-1] - bore
        rg = [f(0, k0, k0 * 1.4), f(0, k0)] + rg + [f(-1, k1), f(-1, k1, -k1 * 1.4)]
    return skin(rg, caps, caps, loop)


def bar(pts, prof, up=Z, R=.02, deg=24, scale=None, caps=True, loop=False):
    """Sweep a closed profile (across, up) along a bent path."""
    P = np.asarray(pts, float) if R is None else bend(pts, R, deg)
    T, A, B = frames(P, up, loop)
    prof = np.asarray(prof, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s /= s[-1]
    if scale is None: sc = np.ones((len(P), 2))
    else:
        q = np.asarray(scale, float).reshape(len(scale), -1) * np.ones((1, 2))
        sc = np.stack([np.interp(s, np.linspace(0, 1, len(q)), q[:, j]) for j in (0, 1)], -1)
    return skin([P[i] + A[i] * prof[:, :1] * sc[i, 0] + B[i] * prof[:, 1:] * sc[i, 1] for i in range(len(P))], caps, caps, loop)


def crect(w, h, c):
    """Rectangle with cut corners, for bars and beams."""
    return np.array([(w / 2, -h / 2 + c), (w / 2, h / 2 - c), (w / 2 - c, h / 2), (-w / 2 + c, h / 2),
                     (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c), (-w / 2 + c, -h / 2), (w / 2 - c, -h / 2)])


def oval(w, h, seg=12, n=2.4):
    a = np.linspace(0, 2 * np.pi, seg + 1)[:-1]
    c, s = np.cos(a), np.sin(a)
    k = (np.abs(c) ** n + np.abs(s) ** n) ** (-1 / n)
    return np.stack([c * k * w / 2, s * k * h / 2], -1)


def clamp(p, d, r, w=.009):
    """Worm-drive hose clamp: band and screw housing."""
    a, b, n = basis(d)
    s = np.asarray(p, float) + b * (r + .0035)
    return [turn([(r * .99, -w / 2), (r + .0018, -w * .32), (r + .0018, w * .32), (r * .99, w / 2)], p, d, 12),
            box(s, (.014, w * 1.05, .006), 0, a, n)]


def bellows(p0, p1, r0, r1, n=6, seg=12, depth=.22):
    """Convoluted boot or flexible joint from p0 (radius r0) to p1 (radius r1)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L, pr = np.linalg.norm(p1 - p0), []
    for i in range(2 * n + 1):
        t = i / (2 * n); r = r0 + (r1 - r0) * t
        pr.append((r * (1 if i % 2 else 1 - depth), L * t))
    return turn(pr, p0, p1 - p0, seg)


def gear(p, axis, r, teeth, w, hub=.3, depth=None, ref=None):
    """Toothed wheel, two outline points per tooth flank pair."""
    a, b, n = basis(axis, ref); d = depth or r * .12
    t = np.linspace(0, 2 * np.pi, teeth * 4 + 1)[:-1]
    rr = np.tile([r, r, r - d, r - d], teeth)
    poly = np.stack([np.cos(t) * rr, np.sin(t) * rr], -1)
    return slab(poly, w, np.asarray(p, float) - n * w / 2, a, b)


def cellhole(x0, x1, y0, y1, c, r, seg=20):
    """Flat rectangle with a round hole, as 2D points and quads."""
    a = np.linspace(0, 2 * np.pi, seg + 1)[:-1]
    for qx, qy in ((x1, y1), (x0, y1), (x0, y0), (x1, y0)):
        t = np.arctan2(qy - c[1], qx - c[0]) % (2 * np.pi)
        i = np.argmin(np.abs((a - t + np.pi) % (2 * np.pi) - np.pi)); a[i] = t
    d = np.stack([np.cos(a), np.sin(a)], -1)
    with np.errstate(divide='ignore', invalid='ignore'):
        tx = np.where(d[:, 0] > 0, (x1 - c[0]) / d[:, 0], (x0 - c[0]) / d[:, 0])
        ty = np.where(d[:, 1] > 0, (y1 - c[1]) / d[:, 1], (y0 - c[1]) / d[:, 1])
    o = np.asarray(c, float) + d * np.minimum(np.where(np.isfinite(tx), tx, 9), np.where(np.isfinite(ty), ty, 9))[:, None]
    P = np.concatenate([np.asarray(c, float) + d * r, o])
    return P, [(i, seg + i, seg + (i + 1) % seg, (i + 1) % seg) for i in range(seg)]


def flat(P2, F, p, ax, ay):
    return Mesh(np.asarray(p, float) + P2[:, :1] * unit(ax) + P2[:, 1:] * unit(ay), F)


def annulus(outer, inner, t, p, ax, ay, ch=0.):
    """Closed ring plate between two outlines with matching points."""
    o, i = np.asarray(outer, float), np.asarray(inner, float)
    ax, ay = unit(ax), unit(ay); n = np.cross(ax, ay)
    f = lambda q, h: np.asarray(p, float) + q[:, :1] * ax + q[:, 1:] * ay + n * h
    return skin([f(i, 0), f(o, 0), f(o, t - ch), f(o + (i - o) * min(1, ch / .02), t), f(i, t)], loop=True)


# ------------------------------------------------------------------ engine shapes
def volute(c, axis, ref, wheel, r0, r1, out, sense=1, seg=8, n=13, start=0., turns=.86):
    """Scroll housing growing from r0 to r1 round a wheel, with a straight outlet.
    Returns the mesh and the outlet end (point, direction, radius)."""
    a, b, x = basis(axis, ref); c = np.asarray(c, float)
    q = np.linspace(0, 2 * np.pi, seg + 1)[:-1]
    rings, th = [], np.radians(start) + sense * 2 * np.pi * np.linspace(0, turns, n)
    for i, t in enumerate(th):
        r = r0 + (r1 - r0) * i / (n - 1)
        e = a * np.cos(t) + b * np.sin(t)
        o = c + e * (wheel + r)
        rings.append(o + e * r * np.cos(q)[:, None] + x * r * np.sin(q)[:, None])
    d = (-a * np.sin(t) + b * np.cos(t)) * sense
    end = o + d * out
    rings.append(end + e * r1 * 1.02 * np.cos(q)[:, None] + x * r1 * 1.02 * np.sin(q)[:, None])
    return skin(rings), (end, d, r1)


def impeller(c, axis, r_in, r_out, h, blades=10, hub=.28, sweep_=.9):
    """Bladed wheel: hub plus curved blades (both faces)."""
    a, b, n = basis(axis); c = np.asarray(c, float)
    hubp = [(0, 0), (r_out, 0), (r_out, h * .06), (r_out * .55, h * .20), (r_in * hub * 1.4, h * .55), (r_in * hub, h * .98), (0, h * 1.08)]
    ms = [turn(hubp, c, axis, 14)]
    T = [(1., .06, .16, 0.), (.60, .19, .45, .35), (.36, .52, .80, .75), (.30, .95, .96, 1.)]
    P, F = [], []
    for i in range(blades):
        t0, k = 2 * np.pi * i / blades, len(P)
        for u, (rh, zh, zt, q) in enumerate(T):
            ang = t0 + sweep_ * q
            e = a * np.cos(ang) + b * np.sin(ang)
            tip = r_out + (r_in - r_out) * min(1, u / 2)
            P += [c + e * r_out * rh * .98 + n * h * zh, c + e * tip + n * h * zt]
        for u in range(3):
            f = (k + 2 * u, k + 2 * u + 1, k + 2 * u + 3, k + 2 * u + 2)
            F += [f, f[::-1]]
    ms.append(Mesh(np.array(P), F))
    return ms


def belt_path(wheels, deg=16):
    """Closed line round pulleys given as (y, z, radius, +1 inside / -1 backside)."""
    n, tang = len(wheels), []
    for i in range(n):
        (y0, z0, r0, s0), (y1, z1, r1, s1) = wheels[i], wheels[(i + 1) % n]
        L, al = np.hypot(y1 - y0, z1 - z0), np.arctan2(z1 - z0, y1 - y0)
        ph = al + np.arcsin((s0 * r0 - s1 * r1) / L)
        nr = np.array([np.sin(ph), -np.cos(ph)])
        tang.append((np.array([y0, z0]) + s0 * r0 * nr, np.array([y1, z1]) + s1 * r1 * nr))
    out = []
    for i in range(n):
        c, s = np.array(wheels[i][:2], float), wheels[i][3]
        p, q = tang[i - 1][1] - c, tang[i][0] - c
        a0, a1 = np.arctan2(p[1], p[0]), np.arctan2(q[1], q[0])
        d = ((a1 - a0) * s) % (2 * np.pi)
        k = max(1, int(np.ceil(np.degrees(d) / deg)))
        for t in np.linspace(0, d, k + 1): out.append(c + wheels[i][2] * np.array([np.cos(a0 + s * t), np.sin(a0 + s * t)]))
    return np.array(out)


def belt(wheels, x, w, t, deg=16, alt=None, step=None):
    """Flat belt or chain in the plane x. alt widens every other link to suggest a roller chain."""
    q = belt_path(wheels, deg)
    if step:
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([q, q[:1]]), axis=0), axis=1))])
        k = max(8, int(s[-1] / step) // 2 * 2); u = np.linspace(0, s[-1], k + 1)[:-1]
        q = np.stack([np.interp(u, s, np.append(q[:, j], q[0, j])) for j in (0, 1)], -1)
    d = unit(unit(np.roll(q, -1, 0) - q) + unit(q - np.roll(q, 1, 0)))
    nr = np.stack([d[:, 1], -d[:, 0]], -1)
    rg = []
    for i in range(len(q)):
        k = 1 if alt is None or i % 2 else alt
        a, b = q[i] - nr[i] * t * .5 * k, q[i] + nr[i] * t * .5 * k
        rg.append(np.array([(x - w / 2 * k, *a), (x + w / 2 * k, *a), (x + w / 2 * k, *b), (x - w / 2 * k, *b)]))
    return skin(rg, loop=True)


def pulley(p, axis, r, w, seg=24, grooves=3, hub=.35, web=.35):
    """Poly-V pulley with a dished web and centre bolt."""
    pr = [(0, -w / 2), (r * .94, -w / 2), (r, -w / 2 + .001)]
    for i in range(grooves):
        a = -w / 2 + w * (i + .5) / grooves
        pr += [(r * .955, a), (r, a + w * .4 / grooves)]
    pr += [(r, w / 2 - .001), (r * .86, w / 2), (r * .80, w / 2 - w * web), (r * (hub + .06), w / 2 - w * web), (r * hub, w / 2 + .002), (0, w / 2 + .002)]
    return [turn(pr, p, axis, seg), hexbolt(np.asarray(p, float) + unit(axis) * (w / 2 + .003), axis, r * hub * .55)]


# ------------------------------------------------------------------ pressed panels
class Sheet:
    """A height-mapped panel, evaluated like the body surface so Cutter can trim it."""

    def __init__(self, fn): self.fn = fn

    def attrs(self, U, V, e=.002):
        U, V = np.asarray(U, float), np.asarray(V, float)
        P = self.fn(U, V)
        a = (self.fn(U + e, V) - self.fn(U - e, V)) / (2 * e)
        b = (self.fn(U, V + e) - self.fn(U, V - e)) / (2 * e)
        N = unit(np.cross(a, b))
        return dict(P=P, N=N, x=P[:, 0], y=P[:, 1], z=P[:, 2], u=U, v=V, lu=np.linalg.norm(a, axis=1), lv=np.linalg.norm(b, axis=1))


class Press(Cutter):
    """Trim holes and outlines in a pressed panel. fn(u, v) -> points, u and v in metres."""

    def __init__(self, fn, us, vs):
        self.s = Sheet(fn); self.shape = (len(us), len(vs))
        U, V = np.meshgrid(us, vs, indexing='ij')
        self.A = self.s.attrs(U.ravel(), V.ravel())
        i = np.arange(U.size).reshape(U.shape)
        self.Q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)


def ticks(*stops, step=.08):
    """Grid lines through the given stops, no wider apart than step."""
    out = [stops[0]]
    for a, b in zip(stops, stops[1:]): out += list(np.linspace(a, b, max(1, int(np.ceil(abs(b - a) / step - 1e-6))) + 1)[1:])
    return np.array(out)


def lift(x, *pts):
    """Piecewise-linear height profile with softened knees."""
    q = np.array(pts, float); e = .004
    return (np.interp(x - e, q[:, 0], q[:, 1]) + 2 * np.interp(x, q[:, 0], q[:, 1]) + np.interp(x + e, q[:, 0], q[:, 1])) / 4


def hole(u, v, r): return lambda A: r - np.hypot(A['u'] - u, A['v'] - v)


def slot(u, v, w, h):
    """Rounded slot-shaped hole centred on (u, v)."""
    r = min(w, h) / 2
    return lambda A: r - np.hypot(np.maximum(np.abs(A['u'] - u) - (w / 2 - r), 0), np.maximum(np.abs(A['v'] - v) - (h / 2 - r), 0))


def rect(u0, u1, v0, v1, r=.0):
    """Region inside a rounded rectangle, negative inside."""
    cu, cv, a, b = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2 - r, (v1 - v0) / 2 - r

    def f(A):
        x, y = np.abs(A['u'] - cu) - a, np.abs(A['v'] - cv) - b
        return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - r
    return f


def every(*fs): return lambda A: np.maximum.reduce([f(A) for f in fs])


def spots(ps, n, r=.004):
    """Weld-spot dots: shallow six-sided dimples, 6 triangles each."""
    return [turn([(r, .0002), (0, .0012)], p, n, 6) for p in ps]


def along(p0, p1, n): return [np.asarray(p0, float) + (np.asarray(p1, float) - np.asarray(p0, float)) * t for t in np.linspace(0, 1, n)]


# ------------------------------------------------------------------ engine position
TILT, CRANK = 3.5, np.array([1.42, 0, .40])         # nose-up tilt keeps the gearbox under the tunnel


def eng(m): return turned(m, -TILT, Y).moved(CRANK)


def ep(*p):
    """Engine coordinates (from the crank centre) to car coordinates."""
    t = np.radians(TILT)
    return np.array([p[0] * np.cos(t) - p[2] * np.sin(t), p[1], p[0] * np.sin(t) + p[2] * np.cos(t)]) + CRANK


def ei(*p):
    """Car coordinates to engine coordinates."""
    q, t = np.asarray(p, float) - CRANK, np.radians(TILT)
    return np.array([q[0] * np.cos(t) + q[2] * np.sin(t), q[1], -q[0] * np.sin(t) + q[2] * np.cos(t)])


def part(id, name, group, kit, explode, description, function, material_text, specs, **k):
    from .registry import Component
    return Component(id, name, group, kit.parts(), description, function, material_text, specs, explode=tuple(explode), **k)
