"""Dashboard, displays, vents, steering wheel, stalks and pedals."""
import numpy as np
from .meshops import Mesh, unit
from .interior_kit import (Frame, Warp, Y, Z, bowl, circle, emblem, flipped, holed, patch, quad, rings, rounded, rrect,
                           sides, slab, smooth, spline, stitches, strip, table, tube)
from .interior_doors import y_in
from .registry import Component

_h = np.linspace(.42, 1.0, 40)
END = table(_h, y_in(np.full(40, .62), _h) - .0065)        # stop just short of the door panels
VENTS = dict(centre=(.2165, .112), outer=(.668, .112))


def peak(y):
    """The dashboard's upper line: two soft peaks with a dip between them."""
    a = np.abs(y)
    return .030 * np.exp(-((a - .385) / .175) ** 2) + .006 * smooth(.55, .75, a)


def shape(y, x, z):
    """Bend a flat dashboard section into plan and give it its twin-peaked line."""
    y, x, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(x, float), np.asarray(z, float))
    u = np.clip(np.abs(y) / .775, 0, .985)
    back = -.105 * (1 - (1 - u ** 3.0) ** .55) * smooth(.93, .62, x)          # ends sweep back to the doors
    front = -.085 * u ** 3.2 * smooth(.62, .95, x)
    lift = peak(y) * smooth(.775, .955, z) * smooth(.99, .72, x)
    return np.stack([x + back + front, y, z + lift], -1)


ETA = np.sort(np.concatenate([s * (1 - (1 - np.linspace(0, 1, 23)) ** 1.25) for s in (1, -1)]))
ETA = np.unique(np.round(ETA, 6))


def sheet(ctrl, t, eta=ETA, toward=(-.5, 0, .8), end=None):
    """Sweep a section across the car, stopping exactly at the door cards."""
    def fn(U, V):
        q = spline(ctrl, 0, V.ravel())[0].reshape(V.shape + (2,))
        y = U * (END(q[..., 1]) if end is None else end)
        return shape(y, q[..., 0], q[..., 1])
    return patch(fn, eta, t, toward=toward), fn


UPPER = [(.985, .885), (.984, .915), (.972, .934), (.930, .943), (.800, .947), (.680, .948), (.600, .944), (.562, .932),
         (.548, .914), (.550, .898), (.562, .890), (.585, .888)]
LOWER = [(.585, .806), (.553, .8065), (.530, .802), (.510, .784), (.500, .755), (.502, .722), (.520, .684), (.560, .645), (.630, .604), (.740, .565), (.860, .540)]
BAND = [(.572, .8845), (.556, .8842), (.5505, .8800), (.5475, .850), (.5455, .8195), (.549, .8155), (.566, .8150)]
BAND_T = np.array([0, .10, .145, .19, .33, .5, .67, .81, .855, .90, 1])


def line(y, x, z, n=None):
    """Points and outward normals along the dashboard at a constant section position."""
    y = np.asarray(y, float); P = shape(y, x, z)
    T = unit(np.gradient(P, axis=0)); N = np.cross(T, Z) if n is None else np.tile(np.asarray(n, float), (len(y), 1))
    if N[len(N) // 2, 0] > 0 and n is None: N = -N
    return P, unit(N)


def dashboard():
    t = np.concatenate([[0, .05, .10, .15], np.linspace(.22, .62, 6), [.68, .73, .77, .81, .84, .87, .90, .93, .96, 1]])
    up, fu = sheet(UPPER, t)
    lo, fl = sheet(LOWER, np.array([0, .06, .11, .16, .21, .27, .34, .42, .52, .64, .8, 1]), toward=(-1, 0, -.2))
    parts = [(up, 'leather_dash', None), (lo, 'leather_door', None)]
    n = len(t)                                            # one end panel each side, facing the door
    for a, b, sg in ((np.arange(n), np.arange(12), -1), (np.arange(len(up.P) - n, len(up.P)), np.arange(len(lo.P) - 12, len(lo.P)), 1)):
        P = np.vstack([up.P[a], lo.P[b], (up.P[a[0]] + lo.P[b[-1]]) / 2 + [.045, 0, 0]]); f = tuple(range(len(P)))
        area = np.sum(P[:, 0] * np.roll(P[:, 2], -1) - np.roll(P[:, 0], -1) * P[:, 2])       # > 0 faces -y
        parts.append((Mesh(P, [f if area * sg < 0 else f[::-1]], np.tile([0, sg, 0.], (len(P), 1))), 'leather_dash', None))
    for a, b, w in (((.5862, .8882), (.5718, .8843), (0, 0, 1.)), ((.5862, .8058), (.5655, .8152), (0, 0, -1.))):   # shadow gaps above and below the wood
        parts.append((sheet([a, b], [0, 1], ETA, w)[0], 'void', None))
    bk, _ = sheet([(.985, .886), (.975, .72), (.860, .541)], np.linspace(0, 1, 4), np.linspace(-1, 1, 15), (1, 0, 0))
    parts.append((bk, 'plastic_dark', None))
    # stitched seam that follows the twin-peaked brow
    e = np.linspace(-.975, .975, 90)
    for tt in (.705,):
        V = np.full(90, tt); P = fu(e, V)
        N = np.cross(fu(e + 1e-3, V) - fu(e - 1e-3, V), fu(e, V + 1e-3) - fu(e, V - 1e-3)); N = unit(N * np.sign(N[:, 2:]))
        parts.append((stitches(P, N), 'stitch', None))
    V = np.full(90, .245); P = fl(e, V)
    N = np.cross(fl(e + 1e-3, V) - fl(e - 1e-3, V), fl(e, V + 1e-3) - fl(e, V - 1e-3)); N = unit(N * -np.sign(N[:, :1]))
    parts.append((stitches(P, N), 'stitch', None))
    # demister outlet along the windscreen
    e = np.linspace(-.80, .80, 25); V = np.full(25, .135); P = fu(e, V)
    parts.append((strip(P, np.tile([-.1, 0, 1.], (25, 1)), .020, .0012, 4), 'plastic_dark', None))
    # glovebox shut line and its button
    o, _ = rounded([(-.60, .30), (-.24, .30), (-.24, .78), (-.60, .78)], [.05, .05, .02, .02], 3, step=.07)
    q = lambda y, v: fl(y / END(spline(LOWER, 0, v)[0][:, 1]), v)
    P = q(o[:, 0], o[:, 1]); N = np.cross(q(o[:, 0] + 1e-3, o[:, 1]) - P, q(o[:, 0], o[:, 1] + 1e-3) - P); N = unit(N * -np.sign(N[:, :1]))
    parts.append((strip(P, N, .0030, .0006, 3, closed=True), 'void', None))
    p = q(np.array([-.275]), np.array([.40]))[0]
    parts.append((slab(Frame(p, -Y, (-.45, 0, .9)), rrect(.034, .012, .005, 3), .004, .0015, 2), 'metal_satin', None))
    return parts


def band_runs():
    """The wood band, broken where the four vents sit."""
    cuts = []
    for c, w in VENTS.values(): cuts += [(c - w / 2, c + w / 2), (-c - w / 2, -c + w / 2)]
    cuts.sort(); edge = -.7405; runs = []
    for a, b in cuts: runs.append((edge, a)); edge = b
    runs.append((edge, .7405))
    return runs


def dash_trim():
    parts = []
    for a, b in band_runs():
        y = np.linspace(a - .001, b + .001, max(3, int((b - a) / .045) + 1))
        def fn(U, V):
            q = spline(BAND, 0, V.ravel())[0].reshape(V.shape + (2,)); return shape(U, q[..., 0], q[..., 1])
        parts.append((patch(fn, y, BAND_T, toward=(-1, 0, 0)), 'wood', None))
    q = np.vstack([spline(BAND, 0, BAND_T)[0], [(.600, .815), (.600, .8845)]]); n = len(q)
    for sg in (1, -1):                                    # end grain facing the doors
        P = shape(np.full(n, sg * .7415), q[:, 0], q[:, 1]); area = np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
        parts.append((Mesh(P, [tuple(range(n)) if area * sg < 0 else tuple(range(n))[::-1]], np.tile([0, sg, 0.], (n, 1))), 'wood', None))
    for c, w in VENTS.values():                           # the same surface with a hole for each vent
        for sg in (1, -1):
            for t in (BAND_T[:4], BAND_T[-4:]):
                parts.append((patch(fn, np.linspace(sg * c - w / 2, sg * c + w / 2, 4), t, toward=(-1, 0, 0)), 'wood', None))
            lo, hi = (spline(BAND, 0, [t])[0][0, 1] for t in (BAND_T[-4], BAND_T[3]))
            tt = np.linspace(BAND_T[3], BAND_T[-4], 40); q = spline(BAND, 0, tt)[0]
            pl = Warp(lambda Q, c=c * sg: shape(c - Q[..., 0], np.interp(Q[..., 1], q[::-1, 1], q[::-1, 0]) - Q[..., 2], Q[..., 1]))
            o = [(-w / 2, lo), (w / 2, lo), (w / 2, hi), (-w / 2, hi)]
            m = holed(pl, o, rrect(w - .012, .0545, .011, 4, cy=(lo + hi) / 2))
            parts.append((m if m.N[:, 0].mean() < 0 else flipped(m), 'wood', None))
    y = np.linspace(-.7405, .7405, 45)
    P, N = line(y, .5495, .8875)
    parts.append((strip(P, N, .0050, .0036, 5, taper=0), 'champagne', None))
    return parts


def face_frame(y, z, x=.5465, lean=.05):
    P, N = line(np.array([y - .02, y, y + .02]), x, z)
    n = N[1]; r = unit(np.cross(Z, n)); return Frame(P[1], r, unit(np.cross(n, r)) + np.array([lean, 0, 0]))


def vent(kind):
    c, w = VENTS[kind]
    f = face_frame(c, .8500); h = .0655
    o = rrect(w - .009, .0575, .0125, 4); i = rrect(w - .018, .0485, .008, 4)
    parts = [(bowl(f.at(0, 0, .002), i, .042, .002), 'plastic_dark', None)]
    prof = [(0, -.012, 0), (0, .0015, 0), (.0012, .0036, 45), (.0030, .0040, 90), (.0050, .0032, 125)]
    parts.append((rings(f, *o, prof, cap=False), 'champagne', None))
    for k, dz in enumerate((-.0140, 0, .0140)):
        s = f.at(0, dz, -.013); n = 7
        a = np.linspace(-1, 1, n) * (w / 2 - .0100)
        P = s.pt(np.column_stack([a, np.zeros(n), np.zeros(n)]))
        parts.append((tube(P, 1, N0=unit(s.vec(None, [0, 1., .35])), shape=rrect(.017, .0032, .0014, 1), caps=False), 'trim_black', None))
    g = f.at(0, 0, -.0045)
    parts.append((slab(g.at(.0, 0, -.004), rrect(.0095, .020, .003, 2), .0085, .002, 2), 'metal_satin', None))
    return parts


def display(f, w, h, T, arm):
    parts = [(slab(f.at(0, 0, -T), rrect(w, h, .012, 5), T - .0015, .0030, 3, base=True), 'metal_satin', None),
             (slab(f.at(0, 0, -.002), rrect(w - .005, h - .005, .010, 5), .0024, .0010, 1), 'trim_black', None),
             (quad(f, w - .018, h - .018, .0009), 'screen', None)]
    if arm is not None:
        parts.append((tube(arm, 1, N0=Z, shape=rrect(w * .42, h * .40, .02, 3)), 'plastic_dark', None))
    return parts


def cluster():
    f = Frame((.510, .385, .896), -Y, (.20, 0, 1))
    return display(f, .305, .120, .0125, [f.pt([0, 0, -.010]), f.pt([0, -.004, -.03]), f.pt([0, -.010, -.060])])


def infotainment():
    yaw = np.radians(5); f = Frame((.492, 0, .868), (np.sin(yaw), -np.cos(yaw), 0), (.17, 0, 1))
    return display(f, .312, .190, .0135, [f.pt([0, 0, -.010]), f.pt([0, -.004, -.03]), f.pt([0, -.010, -.070])])


# ---------------------------------------------------------------- steering wheel
HUB = np.array([.40, .385, .80]); TILT = np.radians(24)
AXIS = np.array([-np.cos(TILT), 0, np.sin(TILT)])
WHEEL = Frame(HUB, -Y, (np.sin(TILT), 0, np.cos(TILT)))
R_RIM = .1695


def steering_wheel():
    W = WHEEL; parts = []
    a = np.linspace(0, 2 * np.pi, 65)[:-1]
    path = np.stack([R_RIM * np.cos(a), R_RIM * np.sin(a) * .985, np.zeros(64)], -1)
    grip = 1 + .10 * np.exp(-((np.abs(np.angle(np.exp(1j * (a - np.pi / 2)))) - np.radians(62)) / .20) ** 2)   # thumb rests
    q = circle(.0168, 12, ry=.0150, p=2.2)
    out = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
    parts.append((tube(W.pt(path), 1, closed=True, N0=W.vec(None, out), shape=q, taper=grip), 'leather_wheel', None))
    k = .72; s = path - out * (.0150 * np.cos(k)) * grip[:, None] + np.array([0, 0, 1.]) * (.0168 * np.sin(k)) * grip[:, None]
    n = -out * np.cos(k) + np.array([0, 0, 1.]) * np.sin(k)
    parts.append((stitches(W.pt(s), W.vec(None, n), 0.0098, .0082, .0017, .0011, closed=True, tilt=32), 'stitch', None))
    # hub pad: its top edge carries the same dip between two peaks
    hub = rounded([(-.052, -.052), (.052, -.052), (.068, .012), (.060, .050), (.030, .054), (0, .044), (-.030, .054), (-.060, .050), (-.068, .012)],
                  [.022, .022, .02, .016, .02, .03, .02, .016, .02], 3)
    H = W.at(0, 0, -.034)
    back = (hub[0] * 1.02, hub[1])
    parts.append((slab(H.at(0, 0, -.026), back, .030, .010, 3, base=True), 'plastic_dark', None))
    parts.append((slab(H, hub, .016, .009, 4, dome=.009), 'leather_wheel', None))
    e, sun = emblem(H.at(0, .002, .0240), .030, .0026)
    parts += [(e, 'metal_satin', None), (sun, 'champagne', None)]
    # side spokes: a satin blade carrying a gloss pod
    for sg in (1, -1):
        P, _ = spline([(.040 * sg, .004, -.036), (.090 * sg, .006, -.022), (.135 * sg, .005, -.008), (.164 * sg, .004, -.002)], 9)
        tp = np.linspace(1.12, .78, 9)
        parts.append((tube(W.pt(P), 1, N0=W.vec(None, [0, 0, 1.]), shape=rrect(.058, .0125, .0055, 3), taper=tp), 'metal_satin', None))
        r = unit(np.array([.045, 0, .0135])); r = r * [1, 1, 1] if sg > 0 else r * [1, 1, -1]
        pod = Frame(W.pt([.1085 * sg, .0058, -.0100]), W.vec(None, r), W.vec(None, [0, 1., 0]))
        o = rounded([(-.031 * sg, -.0225), (.030 * sg, -.0175), (.030 * sg, .0175), (-.031 * sg, .0225)], .008, 3)
        parts.append((slab(pod, o, .0052, .0022, 2), 'trim_black', None))
        roll = pod.at(-.004 * sg, 0, .0050)
        ang = np.linspace(0, 2 * np.pi, 21)[:-1]; rr = .0072 * (1 + .05 * (np.arange(20) % 2))
        pr = np.stack([rr * np.cos(ang), rr * np.sin(ang)], -1); tg = np.stack([-np.sin(ang), np.cos(ang)], -1)
        parts.append((tube(roll.pt([[-.0055, 0, 0], [.0055, 0, 0]]), 1, N0=roll.vec(None, [0, 0, 1.]), shape=(pr, tg)), 'metal_satin', None))
        for bx, by, bw, bh in ((-.0205, .0095, .013, .011), (-.0205, -.0095, .013, .011), (.0170, .0085, .015, .0095), (.0170, -.0085, .015, .0095)):
            parts.append((slab(pod.at(bx * sg, by, .0046), rrect(bw, bh, .0028, 2), .0022, .0008, 1), 'chrome_dark', None))
        # shift paddle behind the spoke
        bl = rounded([(.074 * sg, -.012), (.128 * sg, .004), (.136 * sg, .046), (.118 * sg, .052), (.078 * sg, .024)], .010, 3)
        parts.append((slab(W.at(0, 0, -.052), bl, .0035, .0012, 1, base=True), 'metal_satin', None))
    # lower spoke: two slim legs, like the uprights of the M
    for sg in (1, -1):
        P, _ = spline([(.016 * sg, -.040, -.036), (.022 * sg, -.085, -.022), (.030 * sg, -.130, -.007), (.036 * sg, -.162, -.002)], 7)
        parts.append((tube(W.pt(P), 1, N0=W.vec(None, [0, 0, 1.]), shape=rrect(.0165, .010, .004, 2), taper=np.linspace(1.1, .9, 7)), 'metal_satin', None))
    return parts


def stalks():
    W = WHEEL; parts = []
    path = W.pt([[0, -.004, -.058], [0, -.006, -.075], [0, -.010, -.120], [0, -.014, -.175]])
    parts.append((tube(path, 1, N0=W.vec(None, [0, 1., 0]), shape=rrect(.112, .086, .026, 4), taper=[.90, 1.0, 1.06, 1.10]), 'plastic_dark', None))
    for sg, up in ((1, .012), (-1, .012)):
        P, _ = spline([(.045 * sg, up, -.086), (.090 * sg, up + .006, -.080), (.140 * sg, up + .014, -.068), (.168 * sg, up + .020, -.060)], 9)
        parts.append((tube(W.pt(P), 1, N0=W.vec(None, [0, 0, 1.]), shape=circle(.0085, 10, ry=.0060), taper=np.linspace(.85, 1.15, 9)), 'plastic_dark', None))
        P2, _ = spline([(.166 * sg, up + .0196, -.0605), (.180 * sg, up + .023, -.056)], 2)
        parts.append((tube(W.pt(P2), 1, N0=W.vec(None, [0, 0, 1.]), shape=circle(.0102, 12, ry=.0074)), 'metal_satin', None))
    return parts


# ---------------------------------------------------------------- pedals
def pedals():
    parts = []
    for y, w, h, o, lean in ((.445, .085, .062, (.800, .430), 38), (.300, .052, .150, (.825, .400), 32), (.590, .070, .170, (.845, .400), 38)):
        l = np.radians(lean); up = np.array([np.sin(l), 0, np.cos(l)])
        f = Frame((o[0], y, o[1]), -Y, up)
        parts.append((slab(f, rrect(w, h, .012, 4), .008, .003, 2, base=True), 'metal_satin', None))
        n = max(3, int(h / .032))
        for z in np.linspace(-h / 2 + .013, h / 2 - .013, n):
            parts.append((slab(f.at(0, z, .0075), rrect(w - .020, .0090, .0036, 1), .0022, .0010, 1), 'rubber', None))
        if y < .55:
            P, _ = spline([f.pt([0, 0, -.001]), f.pt([0, .06 if y > .4 else .02, -.035]), np.array([.93, y, .56])], 6)
            parts.append((tube(P, 1, N0=Y, shape=rrect(.010, .022, .003, 1)), 'steel_dark', None))
    return parts


def components():
    C = Component; I = 'interior'
    out = [
        C('dashboard', 'Dashboard', I, dashboard(),
          'A full-width dashboard wrapped in leather. Its upper line rises to two soft peaks and dips between them, like the M in the Mathur mark.',
          'Carries the displays, vents and airbags, and shields the glass from reflections.',
          'Espresso leather over a soft layer and a magnesium cross-car beam, with twin-needle stitching.',
          {'Width': '1.50 m', 'Upper line': 'Two peaks, 30 mm above the centre', 'Cross-car beam': 'Cast magnesium'}, explode=(.55, 0, .55), illustrative=True),
        C('dash_trim', 'Wood fascia band', I, dash_trim(),
          'A slim walnut band that runs from door to door, topped by a fine champagne metal inlay.',
          'Ties the vents and doors into one line across the cabin.',
          'Open-pore walnut veneer on a formed aluminium backing, anodised champagne inlay.',
          {'Band height': '69 mm', 'Veneer': '0.6 mm, book-matched from the centre'}, explode=(-.14, 0, .02), parent='dashboard'),
        C('instrument_cluster', 'Instrument display', I, cluster(),
          'A slim display that floats behind the steering wheel, clear of the dashboard.',
          'Shows speed, power flow, navigation and driver-assistance status in the driver\'s line of sight.',
          'Anti-reflective laminated glass in a satin aluminium case.',
          {'Size': '12.9 inch', 'Resolution': '2880 x 1080', 'Thickness': '12.5 mm'}, explode=(-.12, 0, .16), parent='dashboard'),
        C('infotainment_display', 'Centre display', I, infotainment(),
          'The main touchscreen, set in the dip between the two peaks and turned five degrees towards the driver.',
          'Controls navigation, media, climate and the car\'s settings by touch or voice.',
          'Laminated glass with a soft-touch coating, satin aluminium case.',
          {'Size': '14.4 inch', 'Resolution': '2560 x 1536', 'Angle': '5 degrees towards the driver'}, explode=(-.18, 0, .16), parent='dashboard'),
        C('steering_wheel', 'Steering wheel', I, steering_wheel(),
          'A leather-wrapped wheel with a twin-peaked hub, two slim lower legs and thumb controls on each spoke.',
          'Steers the car; the rollers and keys under the thumbs run media, calls and cruise control.',
          'Hand-stitched leather on a forged aluminium frame, satin metal spokes, gloss black control pods.',
          {'Diameter': '370 mm', 'Reach and rake': '60 mm and 50 mm, power adjusted', 'Rim heating': 'Full circumference', 'Shift paddles': 'Two, satin metal'},
          pivot=tuple(HUB), motion={'kind': 'spin', 'axis': tuple(AXIS), 'amount': 120}, explode=(.12, 0, .62), illustrative=True),
        C('steering_column_stalks', 'Steering column and stalks', I, stalks(),
          'The column shroud with one stalk on each side.',
          'The left stalk works the indicators and main beam, the right stalk the wipers and washers.',
          'Fine-grain polymer shroud, stalks with satin metal tips.',
          {'Stalks': '2', 'Column adjustment': 'Electric, with easy-entry retreat'}, explode=(-.16, 0, .10), parent='dashboard', illustrative=True),
        C('pedals', 'Pedals and footrest', I, pedals(),
          'Accelerator, brake and a wide footrest, faced in satin metal with rubber ribs.',
          'The brake pedal works a brake-by-wire unit with a hydraulic backup; the accelerator has an adjustable feel point.',
          'Machined aluminium faces, rubber ribs, steel arms.',
          {'Accelerator travel': '55 mm', 'Brake travel': '70 mm'}, explode=(.35, 0, .05), illustrative=True)]
    ex = dict(centre=(-.10, .02, .04), outer=(-.10, .10, .04))
    for kind, nm, fn in (('centre', 'centre', 'Sends air between the front seats; the satin tab aims it and closes the vent.'),
                         ('outer', 'outer', 'Sends air past the front occupant to the side window; the satin tab aims it and closes the vent.')):
        out += sides(f'air_vent_{kind}', '{Side} ' + nm + ' air vent', I, vent(kind),
                     description='A slim vent set flush in the wood band, with a champagne frame and three dark blades.', function=fn,
                     material_text='Anodised champagne frame, gloss black blades, satin metal tab.',
                     specs={'Opening': '97 x 51 mm', 'Blades': '3 horizontal'}, explode=ex[kind], parent='dashboard')
    return out
