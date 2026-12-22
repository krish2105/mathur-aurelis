"""Assemble one Aurelis study from its body curves and face graphics."""
import numpy as np
from .surface import build_net, Surface, smoothstep, bump, curve
from .meshops import (Mesh, Cutter, add_hem, bead, boundary, extrude, fillet, join, loft, outward,
                      rbox, resample, revolve, sdf, sweep, unit)
from .designs import DESIGNS
from .faces import FACES
from .wheels import wheel, TYRE_R

AXLES, WHEEL_Z, ARCH_R, TRACK = (1.60, -1.60), .3715, .402, .835
B_X = -.205                      # shutline between front and rear doors
GAP = .0021                      # half the visible panel gap


def smax(a, b, k=.012):
    h = np.clip(.5 + .5 * (a - b) / k, 0, 1)
    return b + (a - b) * h + k * h * (1 - h)


class Car:
    def __init__(self, name, size=.03):
        self.name, self.d, self.f = name, DESIGNS[name], FACES[name]
        self.zs = curve(self.d['shoulder'])
        self.s = Surface(build_net(self.d), self.displace)
        self.c = Cutter(self.s, size)
        self.parts = {}

    # ---- sculpture added to the base surface
    def displace(self, P, u, v):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        c = self.f['creases']
        side = smoothstep(6.0, 8.5, u) * (1 - smoothstep(20.5, 23.5, u)) * (1 - smoothstep(8.2, 9.0, v))
        d = np.zeros_like(x)
        for ax in AXLES:                                  # wheel-arch flares
            r = np.hypot(x - ax, z - WHEEL_Z)
            d += .010 * np.exp(-((r - ARCH_R) / .060) ** 2) * side * smoothstep(.20, .40, z)
        t = z - (self.zs(x) - .072)                       # shoulder line: a fine, soft ridge
        d += side * c['shoulder'] * (np.exp(-np.sqrt(t * t + 1.6e-5) / .034) - .75 * bump(t, -.085, .060))
        lo = .345 + .045 * (1 - smoothstep(-1.1, 1.0, x))
        win = smoothstep(-1.22, -.90, x) * (1 - smoothstep(.92, 1.20, x))
        t = z - lo                                        # lower door sweep that catches light
        d += side * win * c['lower'] * (.55 * np.exp(-np.sqrt(t * t + 2.5e-5) / .035) - bump(t, .085, .070))
        back = smoothstep(20.8, 23.0, u) * (1 - smoothstep(8.2, 9.0, v))
        t = z - c['tail_fold']                            # horizontal fold across the tail
        d += back * (.012 * np.exp(-np.sqrt(t * t + 2e-5) / .045) - .016 * bump(t, -.095, .075))
        nose = (1 - smoothstep(6.0, 8.0, u)) * (1 - smoothstep(6.5, 7.5, v))
        t = z - .335                                      # chin: a crisp lower lip under the lamps
        d += nose * (.008 * np.exp(-np.sqrt(t * t + 2e-5) / .035) - .007 * bump(t, .085, .055))
        yb = .335 + .20 * (1 - smoothstep(.9, 2.35, x))   # two bonnet lines running to the pillars
        t = np.abs(y) - yb
        top = smoothstep(7.8, 9.2, v) * (1 - smoothstep(12.0, 12.8, v)) * (1 - smoothstep(9, 11, u))
        d += top * c['bonnet'] * np.exp(-np.sqrt(t * t + 3e-5) / .055)
        return d

    # ---- region helpers: each returns a function, negative inside
    def region(self, keys, poly, r=0, mask=None, grow=0.):
        poly = fillet(poly, r) if np.any(np.asarray(r) > 0) else np.asarray(poly, float)

        base, memo = self.c.A['P'], {}

        def f(A):
            if A['P'] is base and 'd' in memo: return memo['d']
            if mask is None: d = sdf(poly, A[keys[0]], A[keys[1]]) - grow
            else:
                m = mask(A); d = np.full(len(m), .2)
                if m.any(): d[m] = sdf(poly, A[keys[0]][m], A[keys[1]][m]) - grow
            if A['P'] is base: memo['d'] = d
            return d
        f.poly = poly
        return f

    def loc(self, keys, pts, where, offset=0.):
        """Like Surface.locate, but accepts points on both sides of the centreline."""
        pts = np.asarray(pts, float)
        sg = np.where(pts[:, 0] < 0, -1., 1.) if keys[0] in ('q', 'qr', 'y') else np.ones(len(pts))
        P, N, _, _ = self.s.locate(keys, np.stack([pts[:, 0] * sg, pts[:, 1]], -1), where, offset)
        P[:, 1] *= sg; N[:, 1] *= sg
        return P, N

    front = staticmethod(lambda A: (A['u'] < 11) & (A['v'] < 9.6))
    rear = staticmethod(lambda A: (A['u'] > 19.5) & (A['v'] < 9.6))
    sidem = staticmethod(lambda A: (A['u'] > 6) & (A['u'] < 24) & (A['v'] < 12.95))

    def pillar(self, deg, back, vs=np.linspace(13.1, 16.9, 9)):
        """Where the glasshouse turns past a heading: gives natural pillar edges."""
        us = np.linspace(14, self.s.nu, 260) if back else np.linspace(0, 15, 260)
        out = []
        for v in vs:
            N = self.s.frame(us, np.full_like(us, v))[1]
            a = np.degrees(np.arctan2(N[:, 1], -N[:, 0] if back else N[:, 0]))
            ok = np.nonzero(a < deg)[0] if back else np.nonzero(a > deg)[0]
            out.append(us[ok[0]] if len(ok) else (us[0] if back else us[-1]))
        k = np.polyfit(vs, out, 2)
        return lambda v: np.polyval(k, v)

    def add(self, name, mesh, mat, group, smooth=None, both=False):
        if mesh is None or not mesh.F: return
        if both:
            self.parts[name + '_L'] = (mesh, mat, group, smooth)
            self.parts[name + '_R'] = (mesh.mirrored(), mat, group, smooth)
        else:
            self.parts[name] = (mesh, mat, group, smooth)

    # ---- build
    def build(self):
        c, F = self.c, self.f
        half = lambda f, **k: c.cut(f, **k)
        full = lambda f, **k: (lambda m: m and m.whole())(c.cut(f, **k))
        off = lambda f, g: (lambda A: f(A) + g)
        inv = lambda f, g=GAP: (lambda A: -f(A) + g)
        both_ = lambda *fs: (lambda A: np.maximum.reduce([f(A) for f in fs]))
        any_ = lambda *fs: (lambda A: np.minimum.reduce([f(A) for f in fs]))

        # openings and lamps
        arch = lambda A: np.where(A['v'] < 9, np.minimum.reduce(
            [np.hypot(A['x'] - a, A['z'] - WHEEL_Z) - ARCH_R for a in AXLES]), 1.)
        holes = [arch]
        lamp = self.region('qz', F['lamp'], F['lamp_r'], self.front); lamp_g = lamp
        tail = self.region(('qr', 'z'), F['tail'], F['tail_r'], self.rear)
        grille = self.region('yz', F['grille'], F['grille_r'], self.front) if F['grille'] else None
        intake = self.region('qz', F['intake'], F['intake_r'], self.front)
        sidein = self.region('qz', F['side_intake'], F['side_r'], self.front) if F['side_intake'] else None
        diff = self.region(('qr', 'z'), [(-.60, .235), (-.66, .355), (.66, .355), (.60, .235)], .03, self.rear)
        pz = F['plate_z']
        plate = self.region(('qr', 'z'), [(-.285, pz - .068), (.285, pz - .068), (.268, pz + .068), (-.268, pz + .068)], .022, self.rear)
        opens = [f for f in (grille, intake, sidein, diff, plate) if f]
        cuts = holes + [lamp, tail] + opens

        # glass
        ea, eb = self.pillar(30, False), self.pillar(74, False)
        ec, ed = self.pillar(30, True), self.pillar(72, True)
        line = lambda uf, vs: self.s.pos(uf(vs), vs)
        vs = np.linspace(13.22, 16.75, 14)
        def screen(edge, u_end, mask):
            e = line(edge, vs)
            ub = np.linspace(0 if u_end == 0 else self.s.nu, edge(vs[0]), 14)[:-1]
            ut = np.linspace(edge(vs[-1]), 0 if u_end == 0 else self.s.nu, 14)[1:]
            L = np.concatenate([self.s.pos(ub, np.full(13, vs[0])), e, self.s.pos(ut, np.full(13, vs[-1]))])[:, 1:]
            L = np.concatenate([L, (L * [-1, 1])[::-1][1:-1]])
            return self.region('yz', L, .0, mask)
        ws = screen(ea, 0, lambda A: (A['u'] < 10.5) & (A['v'] > 12.9) & (A['v'] < 17.7))
        bl = screen(ec, 1, lambda A: (A['u'] > 18) & (A['v'] > 12.9) & (A['v'] < 17.7))
        vd = np.linspace(13.30, 16.25, 14)
        ff, rr = line(eb, vd), line(lambda v: ed(v) - F['dlo_rear'], vd)
        tu = np.linspace(eb(vd[-1]), ed(vd[-1]) - F['dlo_rear'], 24)[1:-1]
        bu = np.linspace(ed(vd[0]) - F['dlo_rear'], eb(vd[0]), 24)[1:-1]
        poly = np.concatenate([ff, self.s.pos(tu, np.full(22, vd[-1])), rr[::-1], self.s.pos(bu, np.full(22, vd[0]))])[:, [0, 2]]
        dlo = self.round_poly(poly, .028)
        gl = lambda A: (A['u'] > 5.5) & (A['u'] < 23.5) & (A['v'] > 12.7) & (A['v'] < 17.3)
        side_glass = self.region('xz', dlo, 0, gl)
        frame = self.region('xz', dlo, 0, gl, grow=.021)
        x0, x1 = self.s.pos(0., 17.6)[0] - .10, self.s.pos(float(self.s.nu), 17.6)[0] + .14
        pano = self.region('xy', [(x0, -.44), (x0, .44), (x1, .42), (x1, -.42)], .07, lambda A: A['v'] > 17.3)

        # panels, each excluding what is already taken
        yh = curve([(.8, .760), (1.6, .742), (2.05, .700), (2.4, .640)])
        bonnet = lambda A: np.where((A['u'] < 13) & (A['v'] > 7) & (A['v'] < 14), smax(smax(
            (8.02 - A['v']) * A['lv'], A['y'] - yh(A['x'])), (A['v'] - 12.72) * A['lv']), .3)
        cowl = lambda A: np.where((A['u'] < 10) & (A['v'] > 12) & (A['v'] < 14), np.maximum.reduce(
            [(12.72 - A['v']) * A['lv'], (A['v'] - 13.22) * A['lv'], (A['u'] - 7.6) * A['lu']]), .3)
        yl = curve(F.get('boot_edge', [(.60, .545), (.80, .575), (.96, .66), (1.05, .70)]))
        boot = lambda A: np.where((A['u'] > 18) & (A['v'] < 13.4) & (A['v'] > 2.5), smax(smax(
            A['y'] - yl(A['z']), .655 - A['z']), (A['v'] - 12.85) * A['lv']), .3)
        xf = curve([(.25, .985), (.60, .955), (.95, .925), (1.2, .80)])
        rd = [(B_X, .275), (B_X, 1.6), (-1.9, 1.6), (-1.04, 1.02), (-1.03, .84), (-1.085, .68), (-1.128, .54), (-1.135, .275)]
        door_f = any_(both_(lambda A: np.where(self.sidem(A), np.maximum.reduce(
            [A['x'] - xf(A['z']), B_X - A['x'], .275 - A['z']]), .3)), both_(frame, lambda A: B_X - A['x']))
        low = self.region('xz', rd, [0, 0, 0, 0, .05, .05, .05, .02], self.sidem)
        xq = curve([(1.0, -1.085), (1.4, -1.00)])                  # rear edge of the rear door glass
        door_r = any_(low, both_(frame, lambda A: A['x'] - B_X, lambda A: xq(A['z']) - A['x']))
        roof = lambda A: (17.42 - A['v']) * A['lv']
        bumper_f = lambda A: np.where((A['u'] < 10) & (A['v'] < 8.6), np.minimum(
            np.maximum((A['v'] - 8.35) * A['lv'], A['q'] - F['lamp'][0][0] - .30), np.maximum(A['z'] - .600, 1.6 - A['x'])), .3)
        bumper_r = lambda A: np.where((A['u'] > 20) & (A['v'] < 8.6), np.minimum(
            np.maximum(A['z'] - .655, A['x'] + 1.6), .3), .3)
        sill = lambda A: np.where(self.sidem(A) & (A['v'] < 5), np.maximum(A['z'] - .275, np.abs(A['x']) - 1.6), .3)
        fender = lambda A: np.where((A['u'] < 14) & (A['v'] < 12.95), xf(A['z']) - A['x'], .3)

        order = [('bonnet', bonnet, 1), ('cowl', cowl, 1), ('boot_lid', boot, 1), ('roof', roof, 1), ('door_front', door_f, 0),
                 ('door_rear', door_r, 0), ('bumper_front', bumper_f, 1), ('bumper_rear', bumper_r, 1), ('sill', sill, 0),
                 ('fender_front', fender, 0)]
        glass = [ws, bl, side_glass, pano]
        hz = F['handle_z']
        hx = [(-.135, .100), (-.965, -.730)]
        handles = [self.region('xz', [(a, hz - .013), (b, hz - .013), (b, hz + .013), (a, hz + .013)], .012, self.sidem) for a, b in hx]
        self.regions = dict(door_front=door_f, door_rear=door_r, bonnet=bonnet, boot_lid=boot, side_glass=side_glass, roof=roof, arch=arch,
                            ws=ws, bl=bl, pano=pano, lamp=lamp, tail=tail, frame=frame, opens=opens, cuts=cuts, handles=handles,
                            bumper_front=bumper_f, bumper_rear=bumper_r, sill=sill, fender=fender, cowl=cowl)
        self.dlo, self.gl, self.pano_x, self.xq = dlo, gl, (x0, x1), xq
        done = []
        for n, f, cen in order:
            field = both_(off(f, GAP), *[inv(g) for g in done], *[inv(g, .0012) for g in cuts + glass + handles])
            mat = 'trim_black' if n == 'cowl' else 'paint'
            if cen: self.add(n, full(field), mat, 'body')
            else: self.add(n, half(field), mat, 'body', both=True)
            done.append(f)
        rest = both_(*[inv(g) for g in done], *[inv(g, .0012) for g in cuts + glass])
        self.regions['rest'] = rest
        self.add('side_frame', half(rest), 'paint', 'body', both=True)
        for n, f in zip(('handle_front', 'handle_rear'), handles):
            self.add(n, half(off(f, .0012), hem=(.003, .010), offset=.0035), 'paint', 'body', both=True)

        # glass panes, flush with the body
        g = dict(hem=(.0012, .004), offset=-.0008)
        self.add('windscreen', full(off(ws, .0015), **g), 'glass', 'glass')
        self.add('rear_screen', full(off(bl, .0015), **g), 'glass', 'glass')
        self.add('roof_glass', full(off(pano, .0015), **g), 'glass', 'glass')
        post = lambda A: np.abs(A['x'] - B_X) - .036
        post2 = lambda A: np.abs(A['x'] - xq(A['z'])) - .011
        self.add('window_front', half(both_(off(side_glass, .0015), lambda A: B_X - A['x'], inv(post, .0008)), **g), 'glass', 'glass', both=True)
        self.add('window_rear', half(both_(off(side_glass, .0015), lambda A: A['x'] - B_X, inv(post, .0008), inv(post2, .0008),
                 lambda A: xq(A['z']) - A['x']), **g), 'glass', 'glass', both=True)
        self.add('window_quarter', half(both_(off(side_glass, .0015), inv(post2, .0008), lambda A: A['x'] - xq(A['z'])), **g), 'glass', 'glass', both=True)
        self.add('b_pillar', half(both_(off(side_glass, .0015), off(any_(post, post2), .0008)), **g), 'trim_black', 'body', both=True)

        # inner shell so gaps and openings read as dark depth
        shell = both_(lambda A: -arch(A) + .004, *[inv(f, .02) for f in [lamp, tail] + opens])
        self.add('inner_shell', full(shell, levels=0, hem=None, offset=-.034), 'void', 'structure')

        self._trims(dlo, gl); self._face(lamp, tail, grille, intake, sidein, diff, full, half)
        self._plate(plate, pz); self._wheels(); self._mirrors()
        self.add('floor', Mesh([(2.10, .70, .215), (-2.20, .70, .215), (-2.20, -.70, .215), (2.10, -.70, .215)], [(3, 2, 1, 0)]), 'void', 'structure')
        return self

    @staticmethod
    def round_poly(poly, r):
        """Shrink then grow a dense outline by r: rounds its corners evenly."""
        p = resample(poly, .012, closed=True)
        for _ in range(int(r / .004)):
            p = .5 * p + .25 * (np.roll(p, 1, 0) + np.roll(p, -1, 0))
        return p

    def _path(self, keys, pts, where, step=.02, closed=False, offset=0.):
        p = resample(np.asarray(pts, float), step, closed)
        return self.loc(keys, p, where, offset)

    def _trims(self, dlo, gl):
        P, N = self._path('xz', dlo, gl, .018, True)
        self.add('window_surround', sweep(P, N, bead(.0115, .0038), closed=True, ring=False), 'chrome', 'trim', 40, both=True)
        if self.f['sill_chrome']:
            x = np.linspace(1.165, -1.165, 60)
            P, N = self.loc('xz', np.stack([x, np.full(60, .300)], -1), self.sidem, .001)
            tip = np.clip(np.minimum(np.arange(60), 59 - np.arange(60)) / 6, .15, 1)
            self.add('sill_trim', sweep(P, N, bead(.013, .005), ring=False, scale=np.stack([tip, tip], -1)), 'chrome', 'trim', 40, both=True)

    def _orient(self, m, origin, fwd, up=(0, 0, 1)):
        """Place a mesh modelled along +Y so it faces fwd."""
        f = unit(fwd); r = unit(np.cross(f, up)); u = np.cross(r, f)
        return outward(Mesh(origin + m.P[:, :1] * r + m.P[:, 1:2] * f + m.P[:, 2:] * u, m.F))

    def _jewel(self, p, fwd, size):
        """A projector module: rounded-square bezel around a glass lens."""
        s = size
        bez = revolve([(s * .78, .002), (s * .86, .010), (s * 1.0, .010), (s * 1.06, .002), (s * 1.06, -.030)], 4 * 14)
        a = np.arctan2(bez.P[:, 2], bez.P[:, 0])          # squash the circle towards a rounded square
        k = 1 / (np.abs(np.cos(a)) ** 5 + np.abs(np.sin(a)) ** 5) ** .2
        bez.P[:, 0] *= k; bez.P[:, 2] *= k
        lens = revolve([(s * .80 * np.sin(t), -.006 + s * .42 * np.cos(t)) for t in np.linspace(0, np.pi / 2, 9)], 32)
        lens.P[:, 0] *= 1.02
        return self._orient(bez, p, fwd), self._orient(lens, p, fwd)

    def _cavity(self, name, f, depth, full_, mat_back='lamp_black', mat_wall='lamp_black'):
        cut = lambda m: m.whole() if full_ else m
        self.add(name + '_back', cut(self.c.cut(f, levels=1, hem=None, offset=-depth)), mat_back, 'face', both=not full_)
        m = self.c.cut(f, hem=None)
        n = len(m.F); w = add_hem(m, .0005, depth, 1)
        w = Mesh(w.P, [q[::-1] for q in w.F[n:]], -w.N)
        self.add(name + '_wall', cut(w), mat_wall, 'face', both=not full_)

    def _face(self, lamp, tail, grille, intake, sidein, diff, full, half):
        F = self.f
        near = lambda f, d: (lambda A: f(A) + d)
        cover = dict(hem=(.0015, .005), offset=-.0004)
        # headlamps
        self._cavity('headlamp', near(lamp, .001), .052, False)
        self.add('headlamp_glass', half(near(lamp, .0014), **cover), 'lamp_glass', 'face', both=True)
        for i, L in enumerate(F['drl']):
            P, N = self._path('qz', L, self.front, .012, offset=-.012)
            self.add(f'drl_{i}', sweep(P, N, rbox(F['drl_w'], .010, .0035)), 'light_white', 'face', 40, both=True)
        P, N = self.loc('qz', F['jewels'], self.front, -.026)
        for i, (p, n) in enumerate(zip(P, N)):
            bez, lens = self._jewel(p, unit(n * [1, 1, 0] * .55 + np.array([.45, 0, 0])), F['jewel'])
            self.add(f'projector_bezel_{i}', bez, 'dark_chrome', 'face', 40, both=True)
            self.add(f'projector_lens_{i}', lens, 'lens', 'face', 60, both=True)
        if F.get('nose_line'):
            P, N = self._path('qz', F['nose_line'], self.front, .02, offset=.0004)
            self.add('nose_light', sweep(P, N, rbox(.0055, .004, .0015)), 'light_white', 'face', 40, both=True)
        # grille
        if grille:
            self._cavity('grille', near(grille, .001), .075, True, 'void', 'trim_black')
            P, N = self._path('yz', grille.poly, self.front, .010, True)
            self.add('grille_frame', sweep(P, N, bead(F['frame'][0], F['frame'][1], 12, -.012), closed=True, ring=False), 'chrome', 'face', 50)
            V, vanes = F['vanes'], []
            G = grille.poly
            inside = lambda y, z: sdf(G, y, z) < -.002
            if V['kind'] == 'crest':                      # bars that echo the twin-peaked top edge
                top = G[np.argsort(G[:, 0])]; top = top[top[:, 1] > .74]
                ref = lambda y: np.interp(np.abs(y), top[top[:, 0] >= 0][:, 0], top[top[:, 0] >= 0][:, 1])
                zlo = G[:, 1].min()
                y = np.linspace(0, .5, 420)
                for k in range(1, V['count'] + 1):
                    t = k / (V['count'] + 1)
                    z = ref(y) * (1 - t) + (zlo + (ref(y) - ref(.25)) * .55) * t
                    ok = inside(y, z)
                    if ok.sum() < 20: continue
                    yy, zz = y[ok], z[ok]
                    pts = resample(np.stack([yy, zz], -1), .018)
                    P, N = self.loc('yz', pts, self.front, V['back'])
                    P = np.concatenate([(P * [1, -1, 1])[::-1][:-1], P])
                    vanes.append(sweep(P, np.tile([1., 0, 0], (len(P), 1)), rbox(V['w'], V['d'], .0025)))
                self.add('grille_vanes', join(vanes), 'chrome', 'face', 40)
            else:                                         # bars that fan out from a low sun
                r = np.linspace(.05, 1.2, 1600)
                for a in np.linspace(0, .62, V['count'] // 2 + 1):
                    y, z = r * np.sin(a), V['origin'] + r * np.cos(a)
                    ok = inside(y, z)
                    if ok.sum() < 60: continue
                    i, j = np.nonzero(ok)[0][[0, -1]]
                    P, N = self.loc('yz', np.stack([np.linspace(y[i], y[j], 16), np.linspace(z[i], z[j], 16)], -1), self.front, V['back'])
                    m = sweep(P, np.tile([1., 0, 0], (16, 1)), rbox(V['w'], V['d'], .002))
                    vanes += [m] if a == 0 else [m, m.mirrored()]
                self.add('grille_vanes', join(vanes), 'chrome', 'face', 40)
        # lower intakes
        self._cavity('intake', near(intake, .001), .070, True, 'void', 'trim_black')
        zi = np.array(F['intake'])[:, 1]
        for i, z in enumerate(np.linspace(zi.min(), zi.max(), 5 if F['grille'] is None else 4)[1:-1]):
            q = np.linspace(-.75, .75, 300); q = q[sdf(intake.poly, q, np.full(300, z)) < -.003]
            P, N = self._path('qz', np.stack([[q[0], q[-1]], [z, z]], -1), self.front, .03, offset=-.030)
            self.add(f'intake_fin_{i}', sweep(P, N, rbox(.007, .030, .003)), 'dark_chrome', 'face', 40)
        if sidein:
            self._cavity('side_intake', near(sidein, .001), .055, False, 'void', 'trim_black')
            low = np.array(F['side_intake']); a, b = (low[0] + low[-1]) / 2, (low[1] + low[2]) / 2
            P, N = self._path('qz', [a + (b - a) * .06, b - (b - a) * .06], self.front, .02, offset=-.012)
            self.add('side_intake_blade', sweep(P, N, rbox(.010, .022, .004)), 'chrome', 'face', 40, both=True)
        # emblem: two peaks with a rising sun between them
        y, z, s = F['emblem']
        w = (lambda A: (A['u'] < 3) & (A['v'] < 12))
        P, N = self.loc('yz', [(y, z)], w)
        p, n = P[0], N[0]
        up = unit(np.array([0, 0, 1.]) - n * n[2]); right = np.cross(up, n)
        M = np.array([(.66, 0), (.66, 1), (.47, 1), (0, .40), (-.47, 1), (-.66, 1), (-.66, 0), (-.46, 0),
                      (-.46, .62), (0, .06), (.46, .62), (.46, 0)]) - [0, .5]
        sun = np.array([(0, 1.02), (.17, .80), (0, .58), (-.17, .80)]) - [0, .5]
        self.add('emblem', extrude(M * s, .005, p - n * .001, right, up, .0012), 'chrome', 'brand', 20)
        self.add('emblem_sun', extrude(sun * s, .006, p - n * .001, right, up, .0014), 'gold', 'brand', 20)
        # tail lamps
        whole = min(q for q, _ in F['tail']) < 0
        self._cavity('tail', near(tail, .001), .040, whole, 'lamp_red_dark', 'lamp_red_dark')
        g = (full if whole else half)(near(tail, .0014), **cover)
        self.add('tail_glass', g, 'red_glass', 'face', both=not whole)
        for i, L in enumerate(F['tail_lines']):
            P, N = self._path(('qr', 'z'), L, self.rear, .014, offset=-.010)
            cen = L[0][0] * L[-1][0] < 0
            self.add(f'tail_light_{i}', sweep(P, N, rbox(F['tail_w'], .008, .003)), 'light_red', 'face', 40, both=not cen)
        if F['tail_bar']:
            q = min(q for q, _ in F['tail']) - .012
            P, N = self._path(('qr', 'z'), [(-q, F['tail_bar']), (q, F['tail_bar'])], self.rear, .03)
            tip = np.clip(np.minimum(np.arange(len(P)), np.arange(len(P))[::-1]) / 3, .2, 1)
            self.add('boot_trim', sweep(P, N, bead(.012, .0045), ring=False, scale=np.stack([tip, tip], -1)), 'chrome', 'trim', 40)
        P, N = self.loc(('qr', 'z'), [(0., F['rear_word'])], self.rear)
        self.word = (P[0], N[0])
        # diffuser and exhausts
        self._cavity('diffuser', near(diff, .001), .060, True, 'void', 'trim_black')
        for i, q in enumerate(np.linspace(-.30, .30, 5)):
            P, N = self._path(('qr', 'z'), [(q, .238), (q, .350)], self.rear, .02, offset=-.022)
            self.add(f'diffuser_fin_{i}', sweep(P, N, rbox(.006, .044, .002)), 'trim_black', 'face', 40)
        if F['exhaust']:
            P, N = self.loc(('qr', 'z'), [(.475, .296)], self.rear, -.004)
            o = rbox(.150, .058, .012 if F['exhaust'] == 'square' else .0285, 6)
            rings = [np.stack([np.zeros(len(o)), o[:, 0] * k, o[:, 1] * k2], -1) + [dx, 0, 0]
                     for k, k2, dx in ((1, 1, .09), (1, 1, .002), (.985, .965, -.002), (.955, .90, -.002), (.95, .885, .002), (.95, .885, .085))]
            t = loft(rings, caps=False); t.P += P[0] + [.004, 0, 0]
            self.add('exhaust_tip', t, 'chrome', 'face', 30, both=True)

    def _plate(self, region, z):
        self._cavity('plate_recess', lambda A: region(A) + .0008, .020, True, 'paint', 'paint')
        P, N = self.loc(('qr', 'z'), [(0., z)], self.rear, -.012)
        n = unit(N[0] * [1, 0, 1]); up = unit(np.array([0, 0, 1.]) - n * n[2])
        self.add('plate', extrude(fillet([(-.26, -.056), (.26, -.056), (.26, .056), (-.26, .056)], .010), .004,
                                  P[0], np.cross(up, n), up, .001), 'plate', 'face', 30)
        self.plate_text = (P[0] + n * .0045, n)

    def _wheels(self):
        W = wheel(self.name)
        mats = dict(tyre='rubber', rim='wheel', spokes='wheel', disc='disc', caliper='caliper')
        for tag, x in zip(('front', 'rear'), AXLES):
            for k, m in W.items():
                q = Mesh(m.P * ([1, 1, 1] if tag == 'front' or k != 'caliper' else [-1, 1, 1]), m.F)
                if k in ('spokes', 'caliper'): outward(q)
                self.add(f'{k}_{tag}', q.moved([x, TRACK, TYRE_R]), mats[k], 'wheels', 32, both=True)
            a = np.linspace(-.18, np.pi + .18, 60)
            ring = np.stack([x + np.cos(a) * (ARCH_R + .012), WHEEL_Z + np.sin(a) * (ARCH_R + .012)], -1)
            lip = self.loc('xz', ring, self.sidem)[0][:, 1] - .010          # just inside the wing, all the way round
            lip = np.clip(np.where(np.isfinite(lip), lip, .9), .80, 1.0)
            V = np.concatenate([np.stack([ring[:, 0], y, ring[:, 1]], -1) for y in (lip, np.full(60, .58))])
            self.arch_lip = lip
            # faces look at the wheel; the inner wall stops above the suspension arms
            up = np.linspace(.12, np.pi - .12, 40); r1, r0 = ARCH_R + .012, .16
            W2 = np.concatenate([np.stack([x + np.cos(up) * r, np.full(40, .58), WHEEL_Z + np.sin(up) * r], -1) for r in (r1, r0)])
            F = [(60 + i, 61 + i, i + 1, i) for i in range(59)] + [(120 + i, 121 + i, 161 + i, 160 + i) for i in range(39)]
            self.add(f'arch_liner_{tag}', Mesh(np.concatenate([V, W2]), F), 'void', 'structure', 60, both=True)

    def _mirrors(self):
        P, N = self.loc('xz', [(.60, 1.000)], lambda A: (A['u'] > 9) & (A['u'] < 20) & (A['v'] > 9) & (A['v'] < 14))
        base = P[0]
        a = np.linspace(0, 2 * np.pi, 41)[:-1]
        ca, sa = np.cos(a), np.sin(a)
        rx = np.where(ca > 0, .098, .030)
        n = np.where(ca > 0, 2.1, 5.)
        k = (np.abs(ca) ** n + np.abs(sa) ** n) ** (-1 / n)
        shape = np.stack([ca * k * rx, np.zeros(40), sa * k * .067], -1)
        t = np.array([0, .04, .12, .30, .55, .78, .91, .975, 1.])
        sz = np.array([.42, .66, .86, .985, 1., .955, .82, .60, .30])
        o = np.array([base[0] + .035, base[1] + .105, base[2] + .088])
        rings = [shape * [s, 1, s] + o + [-.030 * q ** 2, .215 * q, -.004 + .012 * q] for q, s in zip(t, sz)]
        self.add('mirror_housing', loft(rings), 'paint', 'body', 60, both=True)
        g = fillet([(.018, -.052), (.198, -.046), (.202, .062), (.014, .056)], .026)
        gl = extrude(g, .003, o + [-.0335, 0, 0], [0, 1, 0], [0, 0, 1], .001)
        gl.P[:, 0] = 2 * (o[0] - .0335) - gl.P[:, 0] - .004 - .028 * ((gl.P[:, 1] - o[1]) / .215) ** 2
        self.add('mirror_glass', outward(gl), 'mirror', 'glass', 30, both=True)
        path = np.array([base + [.0, -.012, -.010], base + [.015, .045, .022], o + [.004, .020, -.040], o + [.002, .060, -.030]])
        path = np.stack([np.interp(np.linspace(0, 3, 12), range(4), path[:, i]) for i in range(3)], -1)
        for _ in range(3): path[1:-1] = .5 * path[1:-1] + .25 * (path[2:] + path[:-2])
        self.add('mirror_arm', sweep(path, np.tile([0, 0, 1.], (12, 1)), rbox(.085, .020, .009)), 'trim_black', 'body', 40, both=True)
