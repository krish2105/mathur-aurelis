"""The Aurelis exterior as one smooth surface.

Coordinates (metres): +X is the front of the car, +Y its left side, +Z up.
The left half is modelled and mirrored. Parameters: u runs from the front
centreline round the left side to the rear centreline; v runs from the sill,
over the shoulder, up the glasshouse to the roof centreline.
"""
import numpy as np

# Control columns along the body side; the arcs at each end are added to these.
SIDE_X = np.array([1.80, 1.60, 1.40, 1.15, 0.90, 0.60, 0.25, -0.10,
                   -0.45, -0.80, -1.10, -1.40, -1.60, -1.80])
N_ARC = 7            # columns in each end arc, excluding the shared end column
ROW_BELT = 13        # row where the glasshouse starts
ROW_CANT = 17        # row at the roof edge


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bump(x, centre, width):
    return np.exp(-((np.asarray(x, float) - centre) / width) ** 2)


def curve(points):
    """Monotone cubic through (x, value) pairs; flat beyond the ends."""
    pts = np.array(sorted(points), float)
    X, Y = pts[:, 0], pts[:, 1]
    h, d = np.diff(X), np.diff(Y) / np.diff(X)
    m = np.empty_like(X)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(X) - 1):
        if d[i - 1] * d[i] <= 0:
            m[i] = 0
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(x):
        x = np.clip(np.asarray(x, float), X[0], X[-1])
        i = np.clip(np.searchsorted(X, x) - 1, 0, len(X) - 2)
        t = (x - X[i]) / h[i]
        return ((1 + 2 * t) * (1 - t) ** 2 * Y[i] + t * (1 - t) ** 2 * h[i] * m[i]
                + t * t * (3 - 2 * t) * Y[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])
    return f


def end_arc(xc, depth, w, n, fracs):
    """Superellipse from the centreline (xc+depth, 0) to the side (xc, w)."""
    a = np.linspace(0, np.pi / 2, 600)
    x = xc + depth * np.cos(a) ** (2 / n)
    y = w * np.sin(a) ** (2 / n)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    s /= s[-1]
    return np.interp(fracs, s, x), np.interp(fracs, s, y)


def build_net(d):
    """Turn a design's named curves into the control net [columns, rows, 3]."""
    ncol = N_ARC + 1 + len(SIDE_X) + 1 + N_ARC
    jf, jr = N_ARC, ncol - 1 - N_ARC
    xa, xr = d['nose_arc_x'], d['tail_arc_x']
    sx = np.concatenate([[xa], SIDE_X, [xr]])
    W, zs = curve(d['half_width']), curve(d['shoulder'])
    lower = len(d['inset'])
    net = np.zeros((ncol, 21, 3))
    farc = np.linspace(0, 1, N_ARC + 1)
    # --- rows 0-8: bumper, sill, doors, shoulder
    for r in range(lower):
        zc = d['side_z'][r]
        zside = (zs(sx) + zc[1]) if isinstance(zc, tuple) else np.full(len(sx), zc)
        net[jf:jr + 1, r, 0] = sx
        net[jf:jr + 1, r, 1] = W(sx) - d['inset'][r]
        net[jf:jr + 1, r, 2] = zside
        x, y = end_arc(xa, d['nose_x'][r] - xa, W(xa) - d['inset'][r], d['nose_n'], farc)
        net[:jf + 1, r, 0], net[:jf + 1, r, 1] = x, y
        k = smoothstep(0.35, 1.15, farc)
        net[:jf + 1, r, 2] = d['nose_z'][r] * (1 - k) + zside[0] * k
        x, y = end_arc(-xr, -d['tail_x'][r] + xr, W(xr) - d['inset'][r], d['tail_n'], farc)
        net[jr:, r, 0], net[jr:, r, 1] = -x[::-1], y[::-1]
        k = smoothstep(0.35, 1.15, farc)[::-1]
        net[jr:, r, 2] = d['tail_z'][r] * (1 - k) + zside[-1] * k
    # --- rows 13-17: glasshouse, as loops at rising heights
    ja, jc = d['col_a'], d['col_c']
    ff = np.array(d['ws_fracs'])
    fr = np.array(d['bl_fracs'])
    for r in range(ROW_BELT, ROW_CANT + 1):
        h = d['gh_h'][r - ROW_BELT]
        xf, xA = d['ws_x'](h), d['a_x'](h)
        xb, xC = d['bl_x'](h), d['c_x'](h)
        y = d['gh_y'](h)
        ax, ay = end_arc(xA, xf - xA, y, d['ws_n'], ff)
        bx, by = end_arc(-xC, -xb + xC, y * d['c_narrow'], d['bl_n'], fr)
        net[:ja + 1, r, 0], net[:ja + 1, r, 1] = ax, ay
        net[jc:, r, 0], net[jc:, r, 1] = -bx[::-1], by[::-1]
        t = (net[ja:jc + 1, 5, 0] - net[ja, 5, 0]) / (net[jc, 5, 0] - net[ja, 5, 0])
        net[ja:jc + 1, r, 0] = xA + (xC - xA) * t
        net[ja:jc + 1, r, 1] = y * (1 + (d['c_narrow'] - 1) * smoothstep(0.45, 1, t)
                                    + d['gh_bow'] * np.sin(np.pi * t))
        X = net[:, r, 0]
        yy = net[:, r, 1] / max(y, 1e-6)
        zb = d['belt_z'](X) - d['cowl_drop'] * yy ** 2 * smoothstep(0.3, 0.9, X)
        zh = d['cant_z'](X) - d['head_crown'] * yy ** 2
        net[:, r, 2] = zb + (zh - zb) * h
    # --- rows 9-12: bonnet, shoulder strip, boot deck
    j = np.arange(ncol)
    front = 1 - smoothstep(jf - 1, d['col_a'] + 0.5, j)
    rear = smoothstep(jr - 3, jr + 1, j)
    side = 1 - np.maximum(front, rear)
    for i, r in enumerate(range(9, 13)):
        f = (front * d['bonnet_f'][i] + rear * d['deck_f'][i] + side * d['strip_f'][i])
        P8, P13 = net[:, 8], net[:, 13]
        net[:, r, :2] = P8[:, :2] + (P13[:, :2] - P8[:, :2]) * f[:, None]
        lift = np.sin(np.pi * f) * (front * d['bonnet_bulge'] + rear * d['deck_bulge']
                                    + side * d['strip_bulge'])
        net[:, r, 2] = P8[:, 2] + (P13[:, 2] - P8[:, 2]) * f + lift
    # --- rows 18-20: roof
    P17 = net[:, 17]
    xm = 0.5 * (P17[0, 0] + P17[-1, 0])
    for r, (ky, kx, dz) in zip((18, 19, 20), d['roof_rows']):
        net[:, r, 1] = P17[:, 1] * ky
        net[:, r, 0] = xm + (P17[:, 0] - xm) * kx
        net[:, r, 2] = d['cant_z'](net[:, r, 0]) + dz
    net[0, :, 1] = net[-1, :, 1] = 0
    return net


def _basis(t):
    t2, t3 = t * t, t * t * t
    return np.stack([(1 - t) ** 3, 3 * t3 - 6 * t2 + 4, -3 * t3 + 3 * t2 + 3 * t + 1, t3], -1) / 6


class Surface:
    def __init__(self, net, displace=None):
        self.nu, self.nv = net.shape[0] - 1, net.shape[1] - 1
        flip = np.array([1, -1, 1.0])
        g = np.concatenate([net[1:2] * flip, net, net[-2:-1] * flip], 0)
        g = np.concatenate([2 * g[:, :1] - g[:, 1:2], g, g[:, -2:-1] * flip], 1)
        self.g, self.displace = g, displace
        self.poly = None
        self._fit_roof()
        u = np.linspace(0, self.nu, 2000)
        P = self.pos(u, np.full_like(u, 5.0))
        self._uq = u
        self._q = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))])
        self.q_total = self._q[-1]

    # -- evaluation
    def raw(self, u, v):
        u, v = np.clip(u, 0, self.nu), np.clip(v, 0, self.nv)
        iu = np.minimum(np.floor(u).astype(int), self.nu - 1)
        iv = np.minimum(np.floor(v).astype(int), self.nv - 1)
        bu, bv = _basis(u - iu), _basis(v - iv)
        out = np.zeros(np.shape(u) + (3,))
        for a in range(4):
            for b in range(4):
                out += (bu[..., a] * bv[..., b])[..., None] * self.g[iu + a, iv + b]
        return out

    def _roof_terms(self, x, y):
        x = x + 0.5
        t = [x ** i * y ** (2 * k) for i in range(5) for k in range(3) if i + 2 * k <= 6]
        dx = [(i * x ** (i - 1) if i else 0 * x) * y ** (2 * k)
              for i in range(5) for k in range(3) if i + 2 * k <= 6]
        dy = [x ** i * (2 * k * y ** (2 * k - 1) if k else 0 * y)
              for i in range(5) for k in range(3) if i + 2 * k <= 6]
        return np.stack(t, -1), np.stack(dx, -1), np.stack(dy, -1)

    def _fit_roof(self):
        """The roof rows collapse onto a line, so fit a smooth height field there."""
        u, v = np.meshgrid(np.linspace(0, self.nu, 200), np.linspace(17.9, 19.6, 24), indexing='ij')
        P = self.raw(u.ravel(), v.ravel())
        self.poly = np.linalg.lstsq(self._roof_terms(P[:, 0], P[:, 1])[0], P[:, 2], rcond=None)[0]

    def _roofed(self, u, v):
        P = self.raw(u, v)
        w = smoothstep(17.9, 19.0, v)
        if np.any(w > 0):
            z = self._roof_terms(P[..., 0], P[..., 1])[0] @ self.poly
            P[..., 2] = P[..., 2] * (1 - w) + z * w
        return P

    @staticmethod
    def _unit(n):
        return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)

    def _diff(self, fn, u, v, e=0.012):
        u0, u1 = np.maximum(u - e, 0), np.minimum(u + e, self.nu)
        v0, v1 = np.maximum(v - e, 0), np.minimum(v + e, self.nv)
        return ((fn(u1, v) - fn(u0, v)) / (u1 - u0)[..., None],
                (fn(u, v1) - fn(u, v0)) / (v1 - v0)[..., None])

    def pos(self, u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        P = self._roofed(u, v)
        if self.displace is not None:
            a, b = self._diff(self._roofed, u, v)
            P = P + self._unit(np.cross(a, b)) * self.displace(P, u, v)[..., None]
        return P

    def frame(self, u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        P = self.pos(u, v)
        a, b = self._diff(self.pos, u, v)
        N = self._unit(np.cross(a, b))
        w = smoothstep(18.3, 19.0, v)
        if np.any(w > 0):
            _, dx, dy = self._roof_terms(P[..., 0], P[..., 1])
            R = self._unit(np.stack([-dx @ self.poly, -dy @ self.poly, np.ones_like(u)], -1))
            N = self._unit(N * (1 - w[..., None]) + R * w[..., None])
        mid = np.abs(P[..., 1]) < 1e-5
        N[mid, 1] = 0
        return P, self._unit(N), np.linalg.norm(a, axis=-1), np.linalg.norm(b, axis=-1)

    def attrs(self, u, v):
        """Everything a cut can be defined by."""
        P, N, lu, lv = self.frame(u, v)
        q = np.interp(u, self._uq, self._q)
        return dict(P=P, N=N, x=P[..., 0], y=P[..., 1], z=P[..., 2], u=np.asarray(u, float),
                    v=np.asarray(v, float), lu=lu, lv=lv, q=q, qr=self.q_total - q)

    def locate(self, keys, pts, where=None, offset=0.0):
        """Find surface points from two known coordinates, e.g. ('x', 'z')."""
        pts = np.atleast_2d(np.asarray(pts, float))
        gu, gv = np.meshgrid(np.linspace(0, self.nu, 175), np.linspace(0, self.nv, 121), indexing='ij')
        A = self._grid_cache if hasattr(self, '_grid_cache') else self.attrs(gu.ravel(), gv.ravel())
        self._grid_cache = A
        ok = np.ones(len(A['x']), bool) if where is None else where(A)
        cand = np.stack([A[keys[0]][ok], A[keys[1]][ok]], -1)
        cu, cv = A['u'][ok], A['v'][ok]
        i = np.array([np.argmin(((cand - p) ** 2).sum(1)) for p in pts])
        u, v = cu[i].copy(), cv[i].copy()

        def get(u, v):
            P = self.pos(u, v)
            m = dict(x=P[:, 0], y=P[:, 1], z=P[:, 2], q=np.interp(u, self._uq, self._q))
            m['qr'] = self.q_total - m['q']
            return np.stack([m[keys[0]], m[keys[1]]], -1)
        for _ in range(12):
            e = 1e-3
            f = get(u, v)
            u2, v2 = np.where(u + e > self.nu, u - e, u + e), np.where(v + e > self.nv, v - e, v + e)
            Ju, Jv = (get(u2, v) - f) / (u2 - u)[:, None], (get(u, v2) - f) / (v2 - v)[:, None]
            r = pts - f
            det = Ju[:, 0] * Jv[:, 1] - Ju[:, 1] * Jv[:, 0]
            det = np.where(np.abs(det) < 1e-9, 1e-9, det)
            du = (r[:, 0] * Jv[:, 1] - r[:, 1] * Jv[:, 0]) / det
            dv = (Ju[:, 0] * r[:, 1] - Ju[:, 1] * r[:, 0]) / det
            u = np.clip(u + np.clip(du, -.4, .4), 0, self.nu)
            v = np.clip(v + np.clip(dv, -.4, .4), 0, self.nv)
        P, N, _, _ = self.frame(u, v)
        return P + N * offset, N, u, v
