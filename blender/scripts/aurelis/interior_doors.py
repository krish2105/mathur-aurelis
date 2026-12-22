"""The four door cards. Built for the left side and mirrored.

Local coordinates on a card: a = car x, b = car z, c = into the cabin."""
import numpy as np
from .meshops import Mesh, join, unit
from .interior_kit import (Frame, Warp, Z, bowl, circle, flipped, grid, holed, lathe, mir, patch, rrect, slab, smooth,
                           spline, stitches, strip, table, tube)
from .registry import Component

# section at the middle of the car: (y, z), from the window slot down
CAP = [(.808, .950), (.8075, .966), (.800, .979), (.782, .9835), (.766, .975), (.7565, .955), (.751, .925), (.7505, .902), (.756, .8915), (.768, .889)]
WOOD = [(.768, .8845), (.7545, .8842), (.7495, .8800), (.7480, .850), (.7495, .8195), (.7535, .8155), (.768, .8150)]
WOOD_T = np.array([0, .10, .145, .19, .33, .5, .67, .81, .855, .90, 1])
MAIN = [(.768, .8065), (.758, .8055), (.7530, .798), (.7567, .775), (.7643, .732), (.7705, .692), (.776, .625), (.782, .550), (.793, .480), (.808, .410),
        (.822, .350), (.831, .312), (.842, .3015)]
_z = np.concatenate([spline(c, 60)[0][8:-6] for c in (MAIN, WOOD, CAP)]); _z = _z[np.argsort(_z[:, 1])]
_keep = np.concatenate([[True], np.diff(np.maximum.accumulate(_z[:, 1])) > 1e-5])
SURF = (_z[_keep, 1], _z[_keep, 0])
BOW = table([-1.12, -.85, -.4, 0, .5, .7, .93], [-.014, -.006, 0, 0, -.001, -.003, -.007])
LIP = table([-1.12, 0, .5, .8, .93], [.800, .794, .786, .778, .764])       # outer edge of the cap, clear of the window glass
REAR_X = table([.30, .54, .68, .84, .98], [-1.117, -1.110, -1.067, -1.012, -1.022])


def y_in(x, z):
    return np.interp(z, *SURF) + BOW(x)


CARD = Warp(lambda Q: np.stack([Q[..., 0], y_in(Q[..., 0], Q[..., 1]) - Q[..., 2], Q[..., 1]], -1))


def on(x, z, c=0., tilt=0.):
    """Flat frame on the card, seen from the cabin."""
    e = .012
    n = np.cross(CARD.pt([x + e, z, 0]) - CARD.pt([x - e, z, 0]), CARD.pt([x, z + e, 0]) - CARD.pt([x, z - e, 0]))
    n = unit(n) if n[1] < 0 else -unit(n)
    return Frame(CARD.pt([x, z, 0]) + n * c, np.cross(Z, n), np.cross(n, np.cross(Z, n)))


def sect(ctrl, x0, x1, t, n, toward=(0, -1, 0)):
    """Sweep a section between two edges; x0 and x1 may depend on height."""
    def fn(U, V):
        q = spline(ctrl, 0, V.ravel())[0].reshape(V.shape + (2,)); z = q[..., 1]
        a, b = (e(z) if callable(e) else e for e in (x0, x1))
        x = a + (b - a) * U
        y = q[..., 0] + BOW(x); hi = y > .757                 # squeeze the top roll in where the glass leans in
        y = np.where(hi & (z > .92), .757 + (y - .757) * (LIP(x) - .757) / .051, y)
        return np.stack([x, y, z], -1)
    return patch(fn, np.linspace(0, 1, n), t, toward=toward), fn


def returns(m, n, nv, start=0, out_y=.858):
    """Fold the front and rear edges of a swept panel outwards, so it has thickness."""
    out = []
    for ids, sg in ((np.arange(nv), 1), (np.arange((n - 1) * nv, n * nv), -1)):
        P = m.P[ids[start:]]; Q = np.stack([P, np.column_stack([P[:, 0], np.maximum(P[:, 1] + .001, LIP(P[:, 0]) if out_y is None else out_y), P[:, 2]])])
        g = grid(Q, N=np.tile([float(sg), 0, 0], (2, nv - start, 1))); out.append(g)
    return join(out)


def flutes(x0, x1, z0, z1, n, amp=.0085):
    """Upright channels that match the seats and end just under the light line."""
    u = .5 - .5 * np.cos(np.linspace(0, np.pi, 5)); H = z1 - z0; out = []
    v = np.array([z0, z0 + .48 * H, z1 - .021, z1 - .006, z1 - .0022, z1])
    for k in range(n):
        def fn(U, B, k=k):
            a = x0 + (x1 - x0) * (k + U) / n + .10 * (B - z1)            # lean with the armrest line
            e = np.sqrt(np.clip(1 - np.abs(2 * U - 1) ** 2.4, 0, 1)); d = np.sqrt(np.clip(1 - np.clip((B - z1 + .006) / .006, 0, 1) ** 2, 0, 1))
            return np.stack([a, y_in(a, np.minimum(B, .785)) - .0020 - amp * e * d, B], -1)
        out.append(patch(fn, u, v, toward=(0, -1, 0)))
    return join(out)


def armrest(xs, y_reach, top, bot, mat='leather_door'):
    """A shelf that grows out of the card, carries the forearm and sweeps up at the front."""
    r, zt, zb = (table(xs, v) for v in (y_reach, top, bot))
    th = np.radians([-90, -72, -52, -30, -8, 14, 34, 52, 66, 78, 90]); p = 3.4
    def fn(U, V):
        c, s = np.clip(np.cos(V), 0, 1), np.sin(V); k = (c ** p + np.abs(s) ** p) ** (-1 / p)
        t, b = zt(U), zb(U)
        e = np.sqrt(np.clip(1 - np.clip(1 - np.abs(U - xs[-1]) / .024, 0, 1) ** 2, 0, 1))      # rounded rear end
        z = (t + b) / 2 + (t - b) / 2 * s * k * (.55 + .45 * e)
        return np.stack([U, .800 - (.800 - r(U)) * c * k * (.12 + .88 * e), z], -1)
    q = np.sign(xs[0] - xs[-1])
    x = np.concatenate([np.linspace(xs[0], xs[-1] + .030 * q, 19), xs[-1] + q * np.array([.020, .012, .006, .002, 0])])
    return patch(fn, x, th, toward=(0, -1, .3)), fn


def speaker(x, z, r):
    """Round grille drawn as a rising sun: slats fan out from a low centre."""
    f = on(x, z, .002); parts = []
    parts.append((lathe(f, [(r + .007, -.006), (r + .0072, .0010), (r + .0055, .0040), (r + .0020, .0050), (r, .0030), (r - .0008, -.002)], 40), 'champagne', None))
    parts.append((lathe(f, [(r, -.0012), (0, -.0012)], 28), 'void', None))
    o = np.array([0, -.62 * r]); bars = []
    for a in np.radians(np.linspace(-88, 88, 23)):
        d = np.array([np.sin(a), np.cos(a)]); b = o @ d; far = -b + np.sqrt(b * b - o @ o + r * r) - .0005
        near = .20 * r if abs(np.degrees(a)) < 85 else .20 * r
        s = np.array([-d[1], d[0]]) * .00115
        A, B = o + d * near, o + d * far
        Q = [(*(A - s), 0), (*(B - s * 1.6), 0), (*(B + s * 1.6), 0), (*(A + s), 0), (*A, .0020), (*B, .0024)]
        bars.append(Mesh(f.pt(Q), [(0, 1, 5, 4), (4, 5, 2, 3)], unit(f.vec(None, [(*(-s / .00115 * .5), 1.), (*(-s / .00115 * .5), 1.), (*(s / .00115 * .5), 1.), (*(s / .00115 * .5), 1.), (0, 0, 1.), (0, 0, 1.)]))))
    m = join(bars); fn = np.cross(m.P[1] - m.P[0], m.P[5] - m.P[0])
    if fn[1] > 0: m = flipped(Mesh(m.P, m.F, -m.N))
    parts.append((m, 'metal_satin', None))
    parts.append((slab(f.at(*o), circle(.20 * r, 16), .0036, .0014, 2), 'champagne', None))
    a = np.linspace(np.pi + .25, 2 * np.pi - .25, 14); low = np.stack([np.cos(a), np.sin(a)], -1) * (r - .0010)
    # filled horizon below the sun
    k = low[low[:, 1] < -.62 * r + .001]
    parts.append((slab(f, (np.vstack([k]), unit(np.gradient(k, axis=0))), .0024, .0008, 1), 'metal_satin', None))
    return parts


def handle(x, w=.128):
    """Release lever in a recess in the wood band. Returns the parts and the slot it needs."""
    f = on(x, .8498); parts = []
    i = rrect(w - .018, .0470, .0200, 5, cx=x, cy=.8498)
    parts.append((bowl(CARD, i, .026, .0025, taper=.004), 'plastic_dark', None))
    q, t = rrect(w - .016, .0490, .0210, 5, cx=x, cy=.8498)
    parts.append((strip(CARD.pt(np.column_stack([q, np.zeros(len(q))])), np.tile([0, -1., 0], (len(q), 1)), .0044, .0030, 4, closed=True), 'champagne', None))
    P, _ = spline([(.044, 0, -.012), (.020, .001, -.002), (-.012, .001, .0055), (-.040, 0, .0030)], 9)
    parts.append((tube(f.pt(P), 1, N0=f.M[2], shape=rrect(.024, .0068, .003, 2), taper=[.80, .92, 1, 1, 1, 1, .98, .92, .80]), 'metal_satin', None))
    parts.append((lathe(f.at(.0455, 0, -.020), [(.0085, 0), (.0085, .0175), (.0070, .0190), (.0070, .0190), (0, .0195)], 14), 'metal_satin', None))
    return parts, (x - w / 2, x + w / 2)


def wood_band(x0, x1, slot):
    parts = []
    for a, b in ((x0, slot[1] - .001), (slot[0] + .001, x1)):
        a, b = (e if callable(e) else (lambda z, e=e: np.full(np.shape(z), float(e))) for e in (a, b))
        n = max(2, int(abs(a(.85) - b(.85)) / .07) + 1)
        parts.append(sect(WOOD, a, b, WOOD_T, n)[0])
    for t in (WOOD_T[:4], WOOD_T[-4:]): parts.append(sect(WOOD, slot[0], slot[1], t, 4)[0])
    lo, hi = (spline(WOOD, 0, [t])[0][0, 1] for t in (WOOD_T[-4], WOOD_T[3]))
    c = (slot[0] + slot[1]) / 2
    m = holed(CARD, [(slot[0], lo), (slot[1], lo), (slot[1], hi), (slot[0], hi)], rrect(slot[1] - slot[0] - .018, .0470, .0200, 5, cx=c, cy=.8498))
    parts.append(m if m.N[:, 1].mean() < 0 else flipped(m))
    return join(parts)


def pocket(x0, x1, z0, z1, reach=.045):
    """Storage bin along the bottom of the door."""
    cx, hx = (x0 + x1) / 2, abs(x1 - x0) / 2
    zt = lambda x: z1 - .030 * smooth(.2, 1, np.abs((x - cx) / hx))
    env = lambda x: reach * np.sqrt(np.clip(1 - np.abs((x - cx) / hx) ** 5, 0, 1))
    def fn(U, V):
        t = zt(U); z = z0 + (t - z0) * V
        return CARD.pt(np.stack([U, z, -.004 + env(U) * np.sin(np.clip(V, 0, 1) * np.pi / 2) ** .8], -1))
    xs = cx + hx * np.sin(np.linspace(-np.pi / 2, np.pi / 2, 17))
    parts = [(patch(fn, xs, [0, .06, .15, .3, .5, .75, 1], toward=(0, -1, 0)), 'leather_door', None)]
    lip = fn(xs, np.ones(17)); back = CARD.pt(np.column_stack([xs, zt(xs) - .012, np.full(17, .0005)]))
    parts.append((grid(np.stack([lip, back])[:, 1:-1], toward=(0, 0, 1.)), 'void', None))
    parts.append((strip(lip[1:-1], np.tile([0, -.5, .9], (15, 1)), .0050, .0026, 4), 'champagne', None))
    return parts


def switches(fn, xs, driver):
    """Window switches and mirror control on the armrest, on a gloss plate that follows it."""
    th = np.radians(np.linspace(90, 5, 120))
    def P(x, y):                                          # point on the top of the armrest at a given y
        q = fn(np.full(120, x), th); return q[np.argmin(np.abs(q[:, 1] - y))]
    x = np.mean(xs); y = .7285; a, b = P(x, y + .012), P(x, y - .012); f0, f1 = P(xs[0], y), P(xs[1], y)
    up = unit(f0 - f1); r = unit(b - a); n = unit(np.cross(r, up)); n = n if n[2] > 0 else -n
    L = abs(xs[1] - xs[0]); f = Frame((f0 + f1) / 2 + n * .0004, np.cross(up, n), up)
    parts = [(slab(f.at(0, 0, -.006), rrect(.0350, L, .0125, 4), .0082, .0022, 2), 'trim_black', None)]
    keys = np.linspace(-L / 2 + .022, L / 2 - .047, 4) if driver else [-L / 2 + .024]
    for v in keys:
        k = f.at(0, v, .0018)
        Q, _ = spline([(0, -.0115, .000), (0, -.004, .0022), (0, .006, .0030), (0, .0120, .0052)], 5)
        parts.append((tube(k.pt(Q), 1, N0=k.M[2], shape=rrect(.0235, .0044, .0016, 1)), 'metal_satin', None))
    k = f.at(0, L / 2 - .017, .0018)
    parts.append((lathe(k, [(.0098, 0), (.0093, .0065), (.0078, .0077), (.0078, .0077), (0, .0073)], 18), 'metal_satin', None))
    return parts


def door_card(front, driver):
    x0, x1 = (.914, -.163) if front else (-.247, REAR_X)
    nx = 13; parts = []
    cap, fc = sect(CAP, x0, x1, np.array([0, .10, .20, .29, .38, .47, .56, .68, .80, .87, .93, 1]), nx, (0, -1, 1))
    t_main = np.array([0, .025, .05, .09, .16, .25, .36, .50, .64, .78]); t_low = np.array([.78, .86, .93, .965, 1])
    main, fm = sect(MAIN, x0, x1, t_main, nx); low, _ = sect(MAIN, x0, x1, t_low, nx)
    parts += [(join([cap, returns(cap, nx, 12, 3, None)]), 'leather_dash', None), (join([main, returns(main, nx, 10)]), 'leather_door', None),
              (join([low, returns(low, nx, 5)]), 'carpet', None)]
    hx = .395 if front else -.420
    h, slot = handle(hx); parts += h
    w = wood_band(x0, x1, slot); parts.append((w, 'wood', None))
    # inlay above the wood, light line below it
    ends = lambda z: (x0 - .002, (x1(z) if callable(x1) else x1) + .002)
    def row(z, c, n=14):
        xs = np.linspace(*ends(z), n); return CARD.pt(np.column_stack([xs, np.full(n, z), np.full(n, c)])), np.tile([0, -1., 0], (n, 1))
    parts.append((strip(*[np.asarray(q) for q in (lambda P, N: (np.column_stack([P[:, 0], BOW(P[:, 0]) + .7515, P[:, 2]]), N))(*row(.8875, 0))], .0050, .0036, 5), 'champagne', None))
    parts.append((strip(*[np.asarray(q) for q in (lambda P, N: (np.column_stack([P[:, 0], BOW(P[:, 0]) + .7560, P[:, 2]]), N))(*row(.8107, 0))], .0056, .0034, 4), 'light_ambient', None))
    # stitched seam on the cap
    u = np.linspace(.01, .99, 60); V = np.full(60, .60); P = fc(u, V)
    parts.append((stitches(P, np.tile([0, -1., .12], (60, 1)), .0130), 'stitch', None))
    # armrest
    if front:
        xs = [.500, .440, .340, .200, .000, -.110, -.163]
        arm, fa = armrest(xs, [.752, .738, .712, .692, .690, .698, .716], [.772, .748, .712, .692, .688, .688, .688], [.752, .712, .662, .632, .626, .628, .634])
        sw = (.340, .170) if driver else (.300, .225); pk = (.440, -.150); sp = (.640, .485, .088); fl = (.395, -.150)
    else:
        xs = [-.330, -.390, -.480, -.600, -.800, -.950, -1.030]
        arm, fa = armrest(xs, [.752, .738, .712, .694, .692, .702, .738], [.772, .748, .712, .694, .690, .690, .690], [.752, .712, .662, .634, .628, .632, .646])
        sw = (-.490, -.565); pk = (-.700, -1.075); sp = (-.480, .480, .080); fl = (-.420, -1.030)
    parts.append((arm, 'leather_door', None))
    n = 46; x = np.linspace(xs[1], xs[-2] if front else xs[-2], n)
    for d, mat in ((-34, 'champagne'),):
        V = np.full(16, np.radians(d)); xx = np.linspace(xs[0], xs[-1], 16); P = fa(xx, V)
        parts.append((strip(P, np.tile([0, -1., -.25], (16, 1)), .0055, .0026, 4), mat, None))
    V = np.full(n, np.radians(17.)); P = fa(x, V); N = np.cross(fa(x + 1e-3, V) - P, fa(x, V + 1e-3) - P); N = unit(N * -np.sign(N[:, 1:2]))
    parts.append((stitches(P, N, .0130), 'stitch', None))
    parts += switches(fa, sw, driver)
    parts.append((flutes(fl[0], fl[1], .668, .8060, 22 if front else 24), 'leather_door', None))
    parts += speaker(*sp) + pocket(*pk, .335, .520)
    return parts


def components():
    out = []
    for front in (True, False):
        for tag, sg in (('left', 1), ('right', -1)):
            where = ('front' if front else 'rear') + ' ' + tag
            parts = door_card(front, front and sg > 0)
            out.append(Component(f"door_card_{'front' if front else 'rear'}_{tag}", where.capitalize() + ' door panel', 'interior',
                                 parts if sg > 0 else mir(parts),
                                 'The inner face of the door: a stitched leather cap, the walnut band carried over from the dashboard, fluted leather and a padded armrest.',
                                 ('Holds four window switches and the mirror control' if front and sg > 0 else 'Holds the window switch') +
                                 ', the release handle, a storage bin and a woofer behind a sunburst grille.',
                                 'Leather, open-pore walnut, champagne inlay, satin metal, wool carpet along the lower edge.',
                                 {'Speaker': '200 mm woofer' if front else '165 mm woofer', 'Release': 'Electric, with a mechanical backup', 'Ambient light': 'One continuous line, 64 colours'},
                                 explode=(0, -.16 * sg, 0), parent=f"door_{'front' if front else 'rear'}_{tag}", illustrative=True))
    return out
