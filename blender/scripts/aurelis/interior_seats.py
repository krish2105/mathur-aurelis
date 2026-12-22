"""Seats, headrests, belts and the screens behind the front seats."""
import copy
import numpy as np
from .meshops import Mesh, join, unit
from .interior_kit import (Bend, Frame, X, Y, Z, emblem, flipped, grid, lathe, mir, patch, pillow, quad, rings, rounded,
                           rrect, sides, slab, smooth, spline, stitches, strip, table, tube)
from .registry import Component

T_SEC = np.array([0, .04, .11, .21, .32, .43, .53, .62, .72, .85, 1.])


def fluted(place, half, b0, seam_b, r, flutes, amp, base=-.009, nv=6, across=6):
    """A field of rounded flutes. r: corner radius at the far end."""
    L = seam_b - b0
    v = np.unique(np.concatenate([[0, .004, .012, .028], np.linspace(.055, L - .055, nv), [L - .028, L - .012, L - .004, L]])) + b0
    u = .5 - .5 * np.cos(np.linspace(0, np.pi, across))
    strips = []
    for k in range(flutes):
        def fn(U, B, k=k):
            s_ = -1 + 2 * (k + U) / flutes; w = half(np.full(B.shape, seam_b))
            t = np.clip((np.abs(s_) * w - w + r) / r, 0, 1)                   # follow the rounded corners of the seam
            top = seam_b - .55 * r * (1 - np.sqrt(np.clip(1 - t * t, 0, 1)))
            B = b0 + (B - b0) * (top - b0) / L; a = half(B) * s_
            d = np.clip(np.minimum(B - b0, top - B) / .030, 0, 1)
            e = np.sqrt(np.clip(1 - np.abs(2 * U - 1) ** 2.4, 0, 1)) * np.sqrt(np.clip(1 - (1 - d) ** 2, 0, 1))
            return place.pt(np.stack([a, B, base + amp * e], -1))
        strips.append(patch(fn, u, v))
    m = join(strips)
    return flipped(m) if (m.N.mean(0) @ place.vec([0, (b0 + seam_b) / 2, 0], [0, 0, 1.])) < 0 else m


def upholster(place, half, seam_b, r, side, end, lift, flutes, amp, mats, pipe='leather_seat_2', b0=0., step=.085, tsec=T_SEC, seg=9, nv=6):
    """One seat surface: fluted centre panel, and a bolster that wraps round three of its edges.

    half(b): half width of the centre panel; seam_b: where the panel ends; side/end: bolster sections as
    (outwards, height); lift(b): bolster height factor. Returns parts and the outer rim (local points)."""
    seat, second = mats
    parts = []
    # seam line, down one side, round the end and back
    bs = np.linspace(b0, seam_b, 5)
    poly = [(-half(b), b) for b in bs] + [(half(b), b) for b in bs[::-1]]
    R = [0] * 4 + [r, r] + [0] * 4
    C, Tn = rounded(poly, R, seg, closed=False, step=step)
    n = np.stack([-Tn[:, 1], Tn[:, 0]], -1)
    mid = np.array([0, (b0 + seam_b) / 2])
    if ((C - mid) * n).sum() < 0: n = -n
    f = smooth(.05, .97, n[:, 1])
    side, end = np.asarray(side, float), np.asarray(end, float)
    Q, V = [], []
    for c, m, k in zip(C, n, f):
        sec = side * (1 - k) + end * k
        g = lift(c[1]) * (1 - k) + k
        sec = np.column_stack([sec[:, 0], np.where(sec[:, 1] > 0, sec[:, 1] * g, sec[:, 1])])
        p, t = spline(sec, 0, tsec)
        Q.append(np.column_stack([c + m * p[:, :1], p[:, 1]])); V.append(np.column_stack([m * t[:, :1], t[:, 1]]))
    Q, V = np.array(Q), np.array(V)
    P = place.pt(Q)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    bol = grid(P, Tj=place.vec(Q, V), si=s)
    N = bol.N.reshape(P.shape)
    top = Q[len(Q) // 4, :, 2].argmax()                   # the crest of the roll must face out of the seat
    if (N[len(Q) // 4, top] @ place.vec(Q[len(Q) // 4, top], [0, 0, 1.])) < 0: bol = flipped(bol); N = -N
    parts.append((bol, seat, None))
    for i in (0, -1):                                     # close the two open ends of the bolster
        q = np.vstack([Q[i], [[C[i, 0], C[i, 1], Q[i, -1, 2]]]]); R = place.pt(q); d = -place.vec(q[:1], [[0, 1., 0]])[0]
        A = np.cross(R - R.mean(0), np.roll(R - R.mean(0), -1, 0)).sum(0) @ d; f = tuple(range(len(q)))
        parts.append((Mesh(R, [f if A > 0 else f[::-1]], np.tile(d, (len(q), 1))), seat, None))
    # centre panel: rounded flutes that fan out with the panel
    m = fluted(place, half, b0, seam_b, r, flutes, amp, nv=nv)
    parts.append((m, seat, None))
    up = place.vec(np.column_stack([C, np.zeros(len(C))]), np.tile([0, 0, 1.], (len(C), 1)))
    parts.append((tube(place.pt(np.column_stack([C, np.full(len(C), .0015)])), .0034, 6, N0=up, caps=False), pipe, None))
    # twin-needle seam a finger's width up the bolster
    j = 3
    parts.append((stitches(P[:, j], N[:, j]), 'stitch', None))
    j = 6
    parts.append((strip(P[:, j], N[:, j], .0062, .0030, 4), pipe, None))
    return parts, Q[:, -1]


def back_shell(place, rim, c0, depth, mat, hollow=0., trim='champagne', k=8):
    """Hard shell that closes the back of a seat."""
    a, b = rim[:, 0], rim[:, 1]
    n = 7                                                 # close along the bottom
    low = np.stack([np.linspace(a[-1], a[0], n + 2)[1:-1], np.full(n, min(b[0], b[-1]))], -1)
    O = np.vstack([rim[:, :2], low]); mid = np.array([0, .5 * (O[:, 1].min() + O[:, 1].max())])
    sec, t = spline([(1., 0), (1.0, -.14), (.985, -.42), (.95, -.68), (.88, -.86), (.70, -.96), (.42, -.995), (.12, -1.)], k + 1)

    def fn(U, S):
        i = np.clip(U.astype(int), 0, len(O) - 1); w = (U - i)[..., None]
        o = O[i] * (1 - w) + O[(i + 1) % len(O)] * w
        s = np.interp(S, np.linspace(0, 1, k + 1), sec[:, 0]); c = np.interp(S, np.linspace(0, 1, k + 1), sec[:, 1])
        q = mid + (o - mid) * s[..., None]
        h = hollow * np.exp(-((q[..., 1] - .22) / .13) ** 2 - (q[..., 0] / .16) ** 2) * smooth(.98, .6, s)
        return place.pt(np.stack([q[..., 0], q[..., 1], c0 + c * depth + h], -1))
    U, S = np.meshgrid(np.arange(len(O)).astype(float), np.linspace(0, 1, k + 1), indexing='ij')
    P = fn(U, S)
    m = grid(P, ci=True, away=place.pt([0, mid[1], c0 + .02]))
    ring = [i * (k + 1) + k for i in range(len(O))]
    nn = m.N[ring].mean(0)
    R = m.P[ring] - m.P[ring].mean(0)
    cap = ring if np.cross(R, np.roll(R, -1, 0)).sum(0) @ nn > 0 else ring[::-1]
    m = Mesh(m.P, m.F + [tuple(cap)], m.N)
    parts = [(m, mat, None)]
    if trim:
        Q = np.column_stack([rim[:, :2], np.full(len(rim), c0 - .004)])
        out = place.pt(np.column_stack([mid + (rim[:, :2] - mid) * 1.02, Q[:, 2]])) - place.pt(Q)
        parts.append((strip(place.pt(Q), out, .0075, .0028, 4), trim, None))
    return parts


# ---------------------------------------------------------------- front seats
FY = .385
F_CUSH = Bend([(-.345, .520), (-.20, .533), (-.05, .551), (.10, .568), (.20, .576)], FY)
F_BACK = Bend([(-.268, .47), (-.306, .56), (-.364, .70), (-.440, .86), (-.532, 1.02), (-.606, 1.13)], FY, flip=True)
C_SIDE = [(0, -.008), (.005, .010), (.022, .034), (.050, .046), (.076, .038), (.094, .012), (.102, -.030), (.101, -.080), (.093, -.122)]
C_END = [(0, -.008), (.005, .005), (.022, .013), (.050, .012), (.074, .002), (.091, -.018), (.098, -.048), (.095, -.090), (.084, -.125)]
B_SIDE = [(0, -.008), (.005, .012), (.022, .042), (.050, .058), (.078, .048), (.097, .018), (.104, -.022), (.101, -.058), (.093, -.085)]
B_END = [(0, -.008), (.005, .004), (.024, .012), (.056, .013), (.088, .004), (.112, -.014), (.124, -.040), (.120, -.066), (.107, -.085)]


def front_seat():
    m = ('leather_seat', 'leather_seat_2')
    parts, _ = upholster(F_CUSH, table([0, .25, .45], [.140, .150, .146]), .445, .050, C_SIDE, C_END,
                         table([0, .10, .28, .44], [.35, .75, 1, .72]), 9, .017, m)
    p, rim = upholster(F_BACK, table([0, .15, .35, .58], [.128, .142, .152, .132]), .575, .055, B_SIDE, B_END,
                       table([0, .12, .32, .57], [.35, .85, 1, .55]), 9, .017, m)
    parts += p + back_shell(F_BACK, rim, -.085, .042, 'leather_seat_2', .024)
    # map pocket on the shell, below the screen
    def pk(U, V):
        a, b = U * (.150 + .012 * V), .125 + .205 * V
        base = -.1285 + .024 * np.exp(-((b - .22) / .13) ** 2 - (a / .16) ** 2)
        e = np.sqrt(np.clip(1 - np.abs(U) ** 6, 0, 1)) * np.sin(np.clip(V / .85, 0, 1) * np.pi / 2) ** .7
        return F_BACK.pt(np.stack([a, b - .018 * U ** 2, base - .0155 * e + .0015], -1))
    u = np.sin(np.linspace(-1, 1, 15) * np.pi / 2)
    parts.append((patch(pk, u, [0, .03, .10, .25, .5, .8, 1], toward=(-1, 0, 0)), 'leather_seat_2', None))
    lip = pk(u, np.ones(15)); inn = F_BACK.pt(np.column_stack([u * .160, .322 - .018 * u ** 2, -.1265 + .024 * np.exp(-(.102 / .13) ** 2 - (u) ** 2)]))
    parts.append((grid(np.stack([lip, inn]), toward=Z), 'void', None))
    parts.append((strip(lip[1:-1], np.tile([-.6, 0, .8], (13, 1)), .0050, .0026, 4), 'champagne', None))
    x = np.linspace(-.93, .93, 30); P = pk(x, np.full(30, .90))
    parts.append((stitches(P, np.tile([-.94, 0, -.34], (30, 1))), 'stitch', None))
    # base: valance, rails and a slim bright line
    base = Frame((-.090, FY, .350), (1, 0, 0), (0, 1, 0))
    o = rrect(.50, .455, .050, 4)
    parts.append((rings(base, *o, [(.020, 0, -25), (.004, .035, -14), (0, .060, 0), (0, .105, 0)], cap=False), 'leather_seat_2', None))
    s, t = rrect(.50, .455, .050, 4, step=.12)
    parts.append((strip(base.pt(np.column_stack([s, np.full(len(s), .062)])), base.vec(None, np.column_stack([t[:, 1], -t[:, 0], 0 * t[:, 0]])),
                        .0055, .0026, 4, closed=True), 'champagne', None))
    for y in (-.165, .165):
        rail = Frame((-.095, FY + y, .302), (1, 0, 0), (0, 1, 0))
        parts.append((slab(rail, rrect(.60, .046, .010, 2), .020, .004, 1), 'metal_satin', None))
        for x in (-.18, .18):
            parts.append((slab(rail.at(x, 0, .018), rrect(.05, .030, .006, 2), .040, .003, 1), 'plastic_dark', None))
    return parts


def wing(depth, rx):
    def f(Q):
        Q = Q.copy(); k = np.abs(Q[..., 0]) / rx
        Q[..., 2] += depth * k ** 2.6 * (1 + .25 * Q[..., 1] / .08) - .012 * (1 - k ** 2)
        return Q
    return f


def headrest(o, lean, rx, ry, rz, deep, post):
    l = np.radians(lean)
    fr = Frame(o, Y, (-np.sin(l), 0, np.cos(l)))          # faces forward
    w = wing(deep, rx)
    parts = [(pillow(fr, rx, ry, rz, 3.4, 2.5, 34, 12, w), 'leather_seat', None)]
    # piping loop around the face
    a = np.linspace(0, 2 * np.pi, 41)[:-1]
    c, s = np.cos(a), np.sin(a); k = (np.abs(c) ** 3.4 + np.abs(s) ** 3.4) ** (-1 / 3.4)
    v = .42; cv, sv = np.cos(v), np.sin(v); kv = (cv ** 2.5 + sv ** 2.5) ** (-1 / 2.5)
    Q = np.stack([rx * c * k * cv * kv, ry * s * k * cv * kv, np.full(40, rz * sv * kv)], -1)
    P = fr.pt(w(Q)); out = unit(P - fr.pt(w(Q * [.8, .8, .3])))
    parts.append((strip(P, out, .0062, .0032, 4, closed=True), 'leather_seat_2', None))
    f = fr.at(0, 0, rz - .0125)
    e, sun = emblem(f, .036, .0016)
    parts += [(e, 'stitch', None), (sun, 'stitch', None)]
    d = np.array([-np.sin(l), 0, np.cos(l)])
    for y in (-.052, .052):
        b = np.asarray(o) + [0, y, 0] - d * (ry - .02)
        parts.append((tube([b, b - d * post], .0062, 8), 'metal_satin', None))
    return parts


def seat_controls():
    """Switches shaped like the seat itself, on the outer valance."""
    fr = Frame((-.075, FY + .2275, .402), (-1, 0, 0), (0, 0, 1))
    parts = [(slab(fr, rounded([(-.105, -.026), (.105, -.026), (.105, .026), (-.105, .026)], .024, 5), .004, .002, 2), 'trim_black', None)]
    cush = rounded([(-.076, -.012), (-.004, -.012), (-.004, .003), (-.070, .008)], .006, 3)
    back = rounded([(.012, -.016), (.030, -.016), (.044, .020), (.028, .020)], .006, 3)
    parts.append((slab(fr, cush, .012, .003, 2), 'metal_satin', None))
    parts.append((slab(fr, back, .012, .003, 2), 'metal_satin', None))
    parts.append((lathe(fr.at(.074, 0), [(.0125, 0), (.0125, .0085), (.0105, .0105), (.0105, .0105), (0, .0115)], 16), 'metal_satin', None))
    return parts


def rear_screen():
    fr = Frame((-.712, FY, .915), -Y, (.13, 0, 1))
    o = rrect(.292, .180, .013, 4)
    parts = [(slab(fr.at(0, 0, -.011), o, .0105, .003, 2, base=True), 'metal_satin', None),
             (slab(fr.at(0, 0, -.001), rrect(.286, .174, .011, 4), .0022, .001, 1), 'trim_black', None),
             (quad(fr, .272, .158, .0016), 'screen', None)]
    arm = [fr.pt([0, .01, -.010]), fr.pt([0, .00, -.040]), fr.pt([0, -.010, -.085])]
    parts.append((tube(arm, .5, N0=Z, shape=rrect(.085, .055, .018, 3)), 'plastic_dark', None))
    return parts


# ---------------------------------------------------------------- rear seats
RY = .375
R_CUSH = Bend([(-1.215, .515), (-1.08, .522), (-.95, .537), (-.82, .553), (-.72, .560)], RY)
R_BACK = Bend([(-1.135, .455), (-1.165, .55), (-1.208, .68), (-1.262, .82), (-1.330, .97), (-1.385, 1.085)], RY, flip=True)
RC_SIDE = [(0, -.008), (.005, .010), (.020, .032), (.046, .042), (.070, .034), (.086, .010), (.094, -.030), (.094, -.090), (.090, -.140)]
RC_END = [(0, -.008), (.005, .006), (.024, .016), (.056, .016), (.084, .005), (.103, -.018), (.111, -.052), (.106, -.100), (.094, -.140)]
RB_SIDE = [(0, -.008), (.005, .014), (.022, .046), (.048, .062), (.074, .050), (.090, .020), (.096, -.016), (.094, -.045), (.088, -.066)]
RB_END = [(0, -.008), (.005, .006), (.024, .018), (.056, .020), (.088, .008), (.112, -.014), (.122, -.038), (.118, -.056), (.108, -.068)]


RC_HALF = table([0, .10, .25, .40], [.107, .128, .156, .154])      # half widths of the fluted panels
RB_HALF = table([0, .20, .40, .56], [.100, .116, .150, .138])


def rear_seat():
    m = ('leather_seat', 'leather_seat_2')
    parts, _ = upholster(R_CUSH, RC_HALF, .385, .052, RC_SIDE, RC_END,
                         table([0, .10, .25, .385], [.30, .60, 1, .80]), 9, .019, m)
    p, rim = upholster(R_BACK, RB_HALF, .548, .058, RB_SIDE, RB_END,
                       table([0, .12, .32, .54], [.35, .85, 1, .65]), 9, .019, m)
    parts += p + back_shell(R_BACK, rim, -.066, .030, 'carpet', 0, None, 4)
    base = Frame((-.985, RY, .315), (1, 0, 0), (0, 1, 0))
    o = rounded([(.215, -.225), (.215, .225), (-.205, .200), (-.205, -.200)], .045, 4)
    parts.append((rings(base, *o, [(.012, 0, -30), (0, .02, 0), (0, .120, 0)], cap=False), 'leather_seat_2', None))
    s, t = rounded([(.215, -.225), (.215, .225), (-.205, .200), (-.205, -.200)], .045, 4, step=.12)
    parts.append((strip(base.pt(np.column_stack([s, np.full(len(s), .070)])), base.vec(None, np.column_stack([t[:, 1], -t[:, 0], 0 * t[:, 0]])),
                        .0055, .0026, 4, closed=True), 'champagne', None))
    return parts


# ---------------------------------------------------------------- belts
def ribbon(P, N, w=.047, th=.0014):
    return tube(P, 1, N0=N, shape=rrect(w, th, th * .45, 1))


def strap(P, N, guide, i):
    """Webbing with its guide, and the tongue parked at station i."""
    parts = [(ribbon(P, N), 'belt', None)]
    parts.append((slab(guide.at(0, 0, -.004), rrect(.072, .034, .010, 3), .009, .003, 2, base=True), 'plastic_dark', None))
    parts.append((slab(guide.at(0, .004, .0045), rrect(.052, .009, .003, 2), .002, .0008, 1), 'metal_satin', None))
    tf = Frame(P[i] + unit(N[i]) * .002, np.cross(unit(P[i - 1] - P[i]), unit(N[i])), P[i - 1] - P[i])
    parts.append((slab(tf, rrect(.054, .030, .006, 2), .006, .002, 1, base=True), 'plastic_dark', None))
    parts.append((slab(tf.at(0, -.027, .001), rrect(.024, .030, .003, 2), .003, .001, 1, base=True), 'metal_satin', None))
    return parts


def buckle(stalk, bk):
    return [(tube(stalk, 1, N0=bk.M[2], shape=rrect(.026, .006, .002, 1)), 'plastic_dark', None),
            (slab(bk.at(0, 0, -.007), rrect(.034, .060, .008, 3), .014, .004, 2, base=True), 'plastic_dark', None),
            (slab(bk.at(0, .0185, .0062), rrect(.022, .012, .003, 2), .002, .0008, 1), 'metal_satin', None)]


def belts(rear):
    if not rear:
        x0 = -.205
        P, _ = spline([(x0, .738, 1.090), (x0, .741, .99), (x0, .737, .90), (x0, .738, .80), (x0, .760, .62), (x0, .772, .50), (x0, .805, .33)], 14)
        N = np.tile([0, -1., .1], (14, 1))
        guide = Frame((x0, .7365, 1.092), X, (0, -.10, 1))
        stalk = [np.array([-.175, .118, .44]), np.array([-.165, .1215, .53])]
        bk = Frame((-.165, .1215, .560), -X, (.15, 0, 1))
    else:
        x0 = -1.455
        P, _ = spline([(-1.52, .560, 1.030), (-1.462, .560, 1.036), (-1.415, .570, 1.020), (-1.375, .585, .95), (-1.33, .600, .82), (-1.255, .605, .63)], 16)
        N, _ = spline([(0, 0, 1), (.2, 0, 1), (.7, 0, .7), (.95, 0, .3), (.95, 0, .3), (.9, 0, .4)], 16)
        guide = Frame((-1.475, .560, 1.036), Y, X)
        stalk = [np.array([-1.175, .170, .53]), np.array([-1.150, .170, .590])]
        bk = Frame((-1.142, .170, .612), (0, -1, .1), (.35, 0, 1))
    return strap(P, N, guide, 9 if rear else 5) + buckle(stalk, bk)


def centre_belt():
    """Detachable belt: the webbing parks short, over the top of the backrest, and clips in on both sides of the seat."""
    B = copy.copy(R_BACK); B.y0 = 0.
    Q = np.array([(.118, .652, -.090), (.118, .673, -.066), (.118, .678, -.040), (.118, .667, -.010), (.118, .640, .014), (.118, .602, .0265), (.118, .560, .0350), (.118, .520, .0375)])
    V = np.array([(0, .6, -.8), (0, 1, -.35), (0, 1, .1), (0, .8, .6), (0, .45, .9), (0, .2, 1), (0, .12, 1), (0, .05, 1)])
    P, _ = spline(B.pt(Q), 14); N, _ = spline(B.vec(Q, V), 14)
    n = B.vec(Q[2], [0, 1., 0]); guide = Frame(B.pt(Q[2] + [0, .001, 0]), Y, np.cross(n, Y))
    latch = buckle([np.array([-1.175, .126, .53]), np.array([-1.150, .126, .590])], Frame((-1.142, .126, .612), (0, -1, .1), (.35, 0, 1)))
    return strap(P, N, guide, 12) + latch + mir(latch)


def components():
    out = []
    out += sides('front_seat', '{Side} front seat', 'interior', front_seat,
                 description="The {who} seat: a fluted centre panel between two raised bolsters, on a leather-wrapped shell.",
                 function='Supports the occupant from knee to shoulder and adjusts in 18 directions, with heating, cooling and massage.',
                 material_text='Semi-aniline leather over layered foam, aluminium frame, leather-wrapped composite shell, champagne metal beading.',
                 specs={'Adjustment': '18-way power, 3 memory positions', 'Massage': '10 air cells, 5 programmes', 'Frame': 'Cast aluminium and steel', 'Mass': '27 kg'},
                 explode=(.05, .45, .75), illustrative=True)
    out += sides('front_headrest', '{Side} front headrest', 'interior',
                 lambda: headrest((-.735, FY, 1.170), 14, .138, .078, .046, .030, .10),
                 description='A winged headrest with the Mathur mark embroidered in its face.',
                 function='Holds the head close to the seat in an impact and moves with the memory settings.',
                 material_text='Semi-aniline leather over moulded foam, satin steel posts.',
                 specs={'Travel': '80 mm height, 40 mm fore and aft', 'Wings': 'Fold in by hand'}, explode=(0, 0, .22), parent='front_seat_{side}')
    out += sides('seat_controls', '{Side} seat controls', 'interior', seat_controls,
                 description='Switches shaped like the seat, set into the outer edge of the base.',
                 function='Push the cushion or backrest shape in the direction the seat should move; the round switch sets the lumbar support.',
                 material_text='Satin metal keys on a gloss black plate.',
                 specs={'Switches': '3', 'Lumbar': '4-way'}, explode=(0, .14, 0), parent='front_seat_{side}')
    out += sides('rear_screen', '{Side} rear entertainment screen', 'interior', rear_screen,
                 description='A slim display that floats off the back of the front seat.',
                 function='Shows films, the route and climate settings to the passenger behind, and tilts to suit their eye line.',
                 material_text='Laminated display glass in a satin metal case.',
                 specs={'Size': '12.6 inch', 'Resolution': '2560 x 1440', 'Tilt': '15 degrees'}, explode=(-.22, 0, .05), parent='front_seat_{side}')
    out[-1].parts = [(m.moved([0, -2 * FY, 0]), mat, a) for m, mat, a in out[-2].parts]      # moved, not mirrored, so the picture reads correctly
    out += sides('rear_seat', '{Side} rear seat', 'interior', rear_seat,
                 description='An individual rear armchair with a deep fluted cushion and wrapped shoulders.',
                 function='Reclines, heats, cools and massages, so the car can be enjoyed from the back seat.',
                 material_text='Semi-aniline leather over multi-density foam, contrast piping, champagne metal beading.',
                 specs={'Recline': '24 to 40 degrees', 'Adjustment': '14-way power', 'Massage': '10 air cells'}, explode=(-.10, .40, .70), illustrative=True)
    out += sides('rear_headrest', '{Side} rear headrest', 'interior',
                 lambda: headrest((-1.464, RY, 1.145), 14, .146, .080, .046, .040, .10),
                 description='A deeper winged headrest for the rear armchair, with the Mathur mark in thread.',
                 function='Supports the head when the seat is reclined and lowers when the seat is empty to clear the view behind.',
                 material_text='Semi-aniline leather over soft foam, satin steel posts.',
                 specs={'Travel': '70 mm height', 'Wings': 'Fold in by hand'}, explode=(0, 0, .22), parent='rear_seat_{side}')
    fb, rb = belts(False), belts(True)
    for cid, name, parts, ex, who in (('front_seat_belts', 'Front seat belts', fb + mir(fb), (0, 0, .35), 'two front'),
                                      ('rear_seat_belts', 'Rear seat belts', rb + mir(rb) + centre_belt(), (-.25, 0, .55), 'three rear')):
        out.append(Component(cid, name, 'interior', parts,
                             f'Three-point belts for the {who} seats, with woven webbing in espresso.',
                             'Lock and tension in a crash, then let out a little webbing to soften the load on the chest.',
                             'Woven polyester webbing, steel tongues, polymer guides.',
                             {'Webbing width': '47 mm', 'Pretensioners': 'Shoulder and lap'}, explode=ex, illustrative=True))
    return out
