"""The middle of the rear bench: the fifth seat, its headrest and the armrest that folds out of it.

The armrest is drawn against the backrest first (folded up, underside flush with the fluting) and then
turned about its hinge into the resting position, so both ends of the movement fit exactly."""
import copy
import numpy as np
from .meshops import Mesh
from .interior_kit import (Frame, Warp, X, Y, Z, bowl, circle, holed, quad, rings, rounded, rrect, slab, stitches, strip, table)
from .interior_seats import (R_BACK, R_CUSH, RB_END, RB_HALF, RC_END, RC_HALF, RY, back_shell, fluted, headrest, upholster)
from .registry import Component


def centred(b):
    b = copy.copy(b); b.y0 = 0.; return b


def widen(place, half, roll, gap):
    """Stretch the side rolls so they always reach the armchair next to them."""
    def fn(Q):
        Q = np.array(Q, float); a = np.abs(Q[..., 0]); k = np.maximum((gap(Q[..., 1]) + .001 - half) / roll, 1)
        Q[..., 0] = np.sign(Q[..., 0]) * np.where(a > half, half + (a - half) * k, a)
        return place.pt(Q)
    return Warp(fn)


const = lambda w: lambda b: np.full(np.shape(b), float(w))
CUSH, BACK = centred(R_CUSH), centred(R_BACK)
MAIN, SECOND = 'leather_seat', 'leather_seat_2'

# armrest: hinge, length and heights
SEAM = .548                                               # same height as the seam on the armchairs
_b = np.linspace(.05, .25, 401); _q = BACK.pt(np.column_stack([0 * _b, _b, np.full(401, .010)]))
HB = float(np.interp(.580, _q[:, 2], _b))                 # where the hinge sits along the backrest
LEN, WIDE, NICHE = SEAM - .006 - HB, .095, .1015
DEEP, FLUTE = .058, .019                                  # body, and the fluting under it
PIVOT = BACK.pt([0, HB, .010])
_t = BACK.pt([0, HB + LEN, .010]) - PIVOT; TILT = np.arctan2(_t[2], _t[0])
_t = np.array([np.cos(TILT), 0, np.sin(TILT)]); _n = np.array([_t[2], 0, -_t[0]])


def fold_down(P):
    """Turn a point from the folded-up position to the resting one."""
    d = np.asarray(P, float) - PIVOT
    return PIVOT + np.stack([d @ _t, d[..., 1], -(d @ _n)], -1)


UNDER = Warp(lambda Q: fold_down(BACK.pt(Q)))             # the armrest's underside, in the resting position
_q = UNDER.pt(np.column_stack([np.zeros(60), HB + np.linspace(0, LEN, 60), np.full(60, -.009)])) - PIVOT


def _body(Q):
    a, b, h = Q[..., 0], Q[..., 1], Q[..., 2]; k = h / DEEP
    z = np.interp(b, _q[:, 0], _q[:, 2]) * (1 - k) + (FLUTE + DEEP) * k
    return np.stack([PIVOT[0] + b * (1 - .035 * k), -a, PIVOT[2] + z], -1)


BODY = Warp(_body)                                        # a = right as seen from the seat, b = forwards, h = up from the underside


def rear_seat_centre():
    m = (MAIN, SECOND)
    side = [(0, -.008), (.004, .008), (.012, .024), (.021, .031), (.030, .022), (.036, .004), (.038, -.030), (.038, -.090), (.036, -.140)]
    place = widen(CUSH, .086, .038, lambda b: RY - RC_HALF(b) - .094)
    parts, _ = upholster(place, const(.086), .385, .040, side, RC_END, table([0, .10, .25, .385], [.30, .60, 1, .80]), 5, FLUTE, m)
    side = [(0, -.008), (.003, .012), (.009, .027), (.0155, .033), (.022, .027), (.027, .010), (.028, -.016), (.027, -.045), (.025, -.066)]
    place = widen(BACK, NICHE, .028, lambda b: RY - RB_HALF(b) - .096)
    p, rim = upholster(place, const(NICHE), SEAM, .030, side, RB_END, table([0, .12, .32, .54], [.35, .85, 1, .65]), 5, FLUTE, m)
    del p[3]                                              # the armrest and its recess take the place of the centre panel
    parts += p + back_shell(place, rim, -.066, .066, 'carpet', 0, None, 4)
    parts.append((fluted(BACK, const(NICHE), 0., HB - .003, .004, 5, FLUTE, nv=2), MAIN, None))
    # recess for the armrest, with its own fluted back
    o = rounded([(-NICHE, HB - .003), (NICHE, HB - .003), (NICHE, SEAM), (-NICHE, SEAM)], [.004, .004, .030, .030], 6, step=.085)
    def deeper(Q):                                        # the two ends open slightly with depth, to clear the armrest's square corners
        t = np.clip((Q[..., 1] - HB) / LEN, 0, 1)
        return BACK.pt(np.stack([Q[..., 0], Q[..., 1] - Q[..., 2] * (.150 * t - .095), Q[..., 2] - .006], -1))
    parts.append((bowl(Warp(deeper), o, .111, .002, floor=False), SECOND, None))
    parts.append((fluted(BACK, const(NICHE), HB - .045, SEAM + .004, .030, 5, .010, base=-.117), MAIN, None))
    # valance between the two armchair bases, down to the floor on both sides of the tunnel
    base = Frame((-.985, 0, .300), X, Y)
    parts.append((rings(base, *rounded([(.208, -.150), (.208, .150), (-.200, .150), (-.200, -.150)], .010, 2), [(0, 0, 0), (0, .135, 0)], cap=False), SECOND, None))
    return parts


def plate(place, outline):
    """One flat polygon."""
    Q = np.column_stack([outline, np.zeros(len(outline))]); n = np.tile([0, 0, 1.], (len(Q), 1))
    return Mesh(place.pt(Q), [tuple(range(len(Q)))], place.vec(Q, n))


def rear_armrest():
    parts = [(fluted(UNDER, const(.0868), HB + .006, HB + LEN - .008, .022, 5, FLUTE), MAIN, None)]
    o = rounded([(-WIDE, 0), (WIDE, 0), (WIDE, LEN), (-WIDE, LEN)], [.018, .018, .026, .026], 5, step=.085)
    parts.append((rings(BODY, *o, [(.0088, 0, -90), (.0030, .0015, -55), (0, .0070, 0), (0, DEEP - .0100, 0), (.0030, DEEP - .0025, 50), (.0095, DEEP, 90), (.0125, DEEP, 90)],
                        cap=False), SECOND, None))
    # walnut deck: controller in front, two cup holders behind it
    F = Frame(PIVOT + [0, 0, FLUTE + DEEP], -Y, X); w = WIDE - .0118; front = LEN * .965 - .0118
    c1 = front - .100; c0 = c1 - .084; mid = (c0 + c1) / 2
    d, _ = rounded([(-w, c1), (w, c1), (w, front), (-w, front)], [0, 0, .016, .016], 5)
    parts.append((plate(F, d), 'wood', None))
    parts.append((plate(F, np.array([(-w, c0 - .020), (w, c0 - .020), (w, c0), (-w, c0)])), 'wood', None))
    for s in (-1, 1):
        c = circle(.0325, 28, s * w / 2, mid)
        parts.append((holed(F, [(min(0, s * w), c0), (max(0, s * w), c0), (max(0, s * w), c1), (min(0, s * w), c1)], c), 'wood', None))
        parts.append((bowl(F, c, .050, .002, taper=.003), 'plastic_dark', None))
        parts.append((strip(F.pt(np.column_stack([c[0], np.zeros(28)])), np.tile(Z, (28, 1)), .0048, .0026, 4, closed=True), 'champagne', None))
    e, _ = rounded([(-w, c0 - .020), (-w, front), (w, front), (w, c0 - .020)], [0, .016, .016, 0], 5, closed=False, step=.09)
    parts.append((strip(F.pt(np.column_stack([e, np.zeros(len(e))])), np.tile(Z, (len(e), 1)), .0044, .0022, 4), 'champagne', None))
    t = Frame(F.pt([0, front - .0525, .0085]), -Y, (1, 0, .16))
    parts.append((slab(t.at(0, 0, -.004), rrect(.134, .080, .012, 4), .0110, .003, 2, base=True), 'metal_satin', None))
    parts.append((slab(t.at(0, 0, .0062), rrect(.129, .075, .010, 4), .0016, .0008, 1), 'trim_black', None))
    parts.append((quad(t, .118, .064, .0084), 'screen', None))
    # stitched pad for the elbow
    n = c0 - .010; A = F.at(0, .003 + n / 2, -.001)
    parts.append((slab(A, rrect(2 * WIDE - .006, n, .028, 5), .025, .013, 4, dome=.006), MAIN, None))
    q, _ = rrect(2 * WIDE - .052, n - .046, .018, 4, step=.05); k = np.linalg.norm(q / [WIDE - .003, n / 2], axis=1)
    parts.append((stitches(A.pt(np.column_stack([q, .0258 + .0045 * (1 - np.minimum(k, 1) ** 2)])), np.tile(Z, (len(q), 1)), closed=True), 'stitch', None))
    # finger pull on the front edge
    p = BODY.pt(np.array([0, LEN, DEEP * .52]))
    parts.append((slab(Frame(p - [.002, 0, 0], Y, (-.035 * LEN / DEEP, 0, 1)), rrect(.058, .010, .004, 3), .0075, .003, 2), 'champagne', None))
    return parts


def components():
    C = Component; I = 'interior'
    return [
        C('rear_seat_centre', 'Centre rear seat', I, rear_seat_centre(),
          'The fifth seat: a narrow fluted cushion and backrest that join the two rear armchairs into one bench.',
          'Seats a third passenger in the back when the armrest is folded up, with feet on either side of the tunnel.',
          'Semi-aniline leather over multi-density foam, contrast piping.',
          {'Cushion width': '250 mm', 'Rear places': '3 with the armrest up, 2 with it down'}, explode=(-.10, 0, .80), illustrative=True),
        C('rear_armrest', 'Rear armrest', I, rear_armrest(),
          'A folding armrest with a stitched pad, a walnut deck, two cup holders and a small touch controller. Its fluted underside becomes part of the backrest when it is up.',
          'Rests the arms and holds drinks and the controls for climate, seats, blinds and media; folds up into the backrest to free the centre seat.',
          'Semi-aniline leather over soft foam, open-pore walnut, champagne metal, laminated glass.',
          {'Size': f'{2 * WIDE * 1000:.0f} x {round(LEN * 200) * 5:.0f} mm', 'Touch controller': '5.3 inch', 'Cup holders': '2, 65 mm wide', 'Folding angle': f'{np.degrees(TILT):.0f} degrees'},
          pivot=tuple(float(v) for v in PIVOT), motion={'kind': 'hinge', 'axis': (0, 1, 0), 'amount': -round(float(np.degrees(TILT)), 2)},
          explode=(.28, 0, .16), parent='rear_seat_centre'),
        C('rear_headrest_centre', 'Centre rear headrest', I, headrest((-1.458, 0, 1.121), 14, .100, .056, .038, .016, .07),
          'A smaller headrest for the centre seat, with the Mathur mark in thread.', 'Supports the head of the middle passenger and sits low so the driver can see out of the rear window.',
          'Semi-aniline leather over soft foam, satin steel posts.', {'Width': '200 mm', 'Travel': '60 mm height'}, explode=(0, 0, .22), parent='rear_seat_centre')]
