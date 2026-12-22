"""Everything between the front seats: the console and its fittings."""
import numpy as np
from .meshops import unit
from .interior_kit import (Frame, Warp, X, Y, Z, bowl, circle, emblem, flipped, holed, lathe, patch, pillow, quad, rings,
                           rounded, rrect, slab, spline, stitches, strip, table)
from .registry import Component


class Deck:
    """A long console top: height and half width along x, with inserts mapped onto its surface.

    Local coordinates: a = to the right as seen from behind (-y), b = car x, c = up."""

    def __init__(self, z, w, crown=.003):
        self.z, self.w, self.k = z, w, crown
        self.place = Warp(lambda Q: np.stack([Q[..., 1], -Q[..., 0], self.h(Q[..., 1], Q[..., 0]) + Q[..., 2]], -1))

    def h(self, x, y): return self.z(x) + self.k * (1 - (y / .10) ** 2)

    def top(self, x0, x1, n=None):
        """Plain deck between two x positions."""
        n = n or max(2, int(abs(x1 - x0) / .03) + 1)
        fn = lambda U, V: np.stack([U, V * self.w(U), self.h(U, V * self.w(U))], -1)
        e = .0015 * np.sign(x1 - x0)
        return patch(fn, np.linspace(x0 - e, x1 + e, n), np.linspace(-1, 1, 5), toward=Z)

    def cell(self, x0, x1, inner, a0=-1, a1=1):
        """Deck patch with a hole in it. a0, a1 pick a share of the width."""
        w, v = float(self.w(x0)), float(self.w(x1))
        o = [(a0 * w, x0), (a1 * w, x0), (a1 * v, x1), (a0 * v, x1)]
        m = holed(self.place, o, inner)
        return m if m.N[:, 2].mean() > 0 else flipped(m)

    def flat(self, x, y=0., c=0.):
        """A flat frame resting on the deck, seen from behind."""
        s = (self.h(x + .005, y) - self.h(x - .005, y)) / .01
        up = unit(np.array([1, 0, s])); n = unit(np.array([-s, 0, 1]))
        return Frame(np.array([x, y, self.h(x, y)]) + n * c, -Y, up)


FRONT = Deck(table([-.45, -.10, .10, .24, .32, .38, .44, .50, .56], [.598, .600, .602, .611, .629, .660, .706, .757, .806]),
             lambda x: table([-.45, .22, .36, .50, .56], [.0885, .0885, .098, .120, .128])(x))
LIP = .0295


def console_side(D, x, lo, sg):
    """Leather flank that rolls over the top edge and tucks into the deck."""
    def fn(U, V):
        w = D.w(U) + LIP; t = D.h(U, w - .03); b = np.broadcast_to(lo(U) if callable(lo) else np.asarray(float(lo)), U.shape)
        k = [(.0, None), (.0055, .5), (.003, -.050), (-.001, -.022), (-.008, -.006), (-.018, .0005), (-.026, -.0008), (-.0295, -.0075)]
        d = np.array([q[0] for q in k]); out = np.empty(U.shape + (3,))
        # same spline for every station, stretched to the floor below z - .05
        c = np.array([(q[0], -.20 if q[1] is None else -.12 if q[1] == .5 else q[1]) for q in k])
        q = spline(c, 0, V.ravel())[0].reshape(U.shape + (2,))
        z = np.where(q[..., 1] < -.05, t - .05 + (q[..., 1] + .05) / .15 * (t - .05 - b), t + q[..., 1])
        out[..., 0], out[..., 1], out[..., 2] = U, sg * (w + q[..., 0]), z
        return out
    m = patch(fn, x, [0, .30, .55, .71, .78, .835, .87, .905, .935, .965, 1], toward=(0, sg, .6))
    return m, fn


def centre_console():
    D = FRONT; parts = []
    x = np.concatenate([np.linspace(.555, .34, 9), np.linspace(.30, -.445, 11)])
    for sg in (1, -1):
        m, fn = console_side(D, x, .395, sg)
        parts.append((m, 'leather_dash', None))
        xs = np.linspace(.50, -.44, 60); V = np.full(60, .845); P = fn(xs, V)
        n = unit(np.cross(fn(xs + 1e-3, V) - P, fn(xs, V + 1e-3) - P)); n = n * np.sign(n[:, 2:])
        parts.append((stitches(P, n), 'stitch', None))
        xs = np.linspace(.54, -.445, 24); V = np.full(24, .985); P = fn(xs, V) + [0, 0, .006]
        parts.append((strip(P, np.tile([0, -sg * .2, 1.], (24, 1)), .0048, .0026, 4), 'champagne', None))
        xs = np.linspace(.46, -.44, 16); w = D.w(xs) + LIP + .0035
        parts.append((strip(np.column_stack([xs, sg * w, D.h(xs, w - .03) - .062]), np.tile([0, sg, 0.], (16, 1)), .0042, .0026, 4, taper=1.2), 'light_ambient', None))
        xs = np.linspace(.42, -.44, 14); V = np.full(14, .20)
        parts.append((strip(fn(xs, V), np.tile([0, sg, 0.], (14, 1)), .0060, .0026, 4), 'champagne', None))
    for a, b in ((.555, .505), (.415, .3935), (.247, .0985), (-.0035, -.058)):
        parts.append((D.top(a, b), 'wood', None))
    parts.append((D.top(-.412, -.4465), 'leather_dash', None))
    # rear face with two outlets and a small climate display for the back seats
    f = Frame((-.446, 0, .505), -Y, (.03, 0, 1))
    o = rounded([(-.1245, -.112), (.1245, -.112), (.1240, .0980), (-.1240, .0980)], [.008, .008, .020, .020], 4)
    parts.append((rings(f, *o, [(0, -.012, 0), (0, 0, 0), (.0015, .0045, 40), (.0050, .0072, 75), (.008, .0075, 90)]), 'leather_dash', None))
    parts.append((slab(f.at(0, .010, .006), rrect(.186, .112, .014, 4), .0035, .0015, 2), 'trim_black', None))
    for sg in (1, -1):
        g = f.at(.047 * sg, .034, .0095)
        parts.append((rings(g, *rrect(.080, .040, .009, 3), [(0, 0, 0), (0, .0016, 30), (.0014, .0026, 90), (.0034, .0012, 130)], cap=False), 'champagne', None))
        for b in (-.010, 0, .010):
            parts.append((slab(g.at(0, b, -.001), rrect(.072, .0040, .0016, 1), .0022, .0008, 1), 'chrome_dark', None))
    parts.append((quad(f.at(0, -.022, 0), .094, .036, .0102), 'screen', None))
    for sg in (1, -1):
        parts.append((lathe(f.at(.070 * sg, -.022, .0094), [(.0145, 0), (.0145, .009), (.0128, .011), (.0128, .011), (0, .0115)], 18), 'metal_satin', None))
    return parts


def climate_controls():
    D = FRONT; f = D.flat(.459, 0, 0)
    parts = [(patch(lambda U, V: np.stack([U, V * D.w(U), D.h(U, V * D.w(U)) - .0005], -1), np.linspace(.505, .415, 5), np.linspace(-1, 1, 5), toward=Z), 'trim_black', None)]
    for sg in (1, -1):                                    # knurled temperature dials
        g = f.at(.078 * sg, 0, .001); n = 40
        ang = np.linspace(0, 2 * np.pi, n + 1)[:-1]; r = .0205 + .0006 * np.where(np.arange(n) % 2, 1, -1)
        o = (np.stack([r * np.cos(ang), r * np.sin(ang)], -1), np.stack([-np.sin(ang), np.cos(ang)], -1))
        parts.append((lathe(g, [(.0265, -.002), (.0265, .0012), (.0240, .0028), (.0215, .0022)], 28), 'champagne', None))
        parts.append((rings(g, *o, [(0, 0, 0), (0, .0165, 0), (.0022, .0185, 60)], cap=False), 'metal_satin', None))
        parts.append((lathe(g, [(.0190, .0180), (.0170, .0188), (.0170, .0188), (.0160, .0176), (0, .0170)], 24), 'trim_black', None))
    for i, a in enumerate((-.036, -.012, .012, .036)):    # four metal toggles under a small read-out
        parts.append((slab(f.at(a, -.013, .0005), rrect(.0205, .017, .003, 2), .0052, .0018, 2), 'metal_satin', None))
    parts.append((quad(f, .090, .024, .0030, cy=.016), 'screen', None))
    return parts


def charge_tray():
    D = FRONT; x0, x1 = .247, .3935
    o = rrect(.150, .118, .016, 5, cy=(x0 + x1) / 2)
    parts = [(D.cell(x0, x1, o), 'wood', None), (bowl(D.place, o, .016, .003, floor=False), 'rubber', None),
             (patch(lambda U, V: D.place.pt(np.stack([U, V, np.full(U.shape, -.0155)], -1)), [-.076, 0, .076], np.linspace(.260, .381, 6), toward=Z), 'rubber', None)]
    p, t = o
    parts.append((strip(D.place.pt(np.column_stack([p, np.zeros(len(p))])), np.tile(Z, (len(p), 1)), .0042, .0022, 4, closed=True), 'champagne', None))
    for a in (-.058, -.044, .044, .058):
        parts.append((strip(D.place.pt(np.column_stack([np.full(4, a), np.linspace(.272, .369, 4), np.full(4, -.0155)])), np.tile(Z, (4, 1)),   .0050, .0020, 4), 'plastic_dark', None))
    e, sun = emblem(D.flat(.3205, 0, -.0140), .024, .0010)
    return parts + [(e, 'metal_satin', None), (sun, 'champagne', None)]


def cup_holders():
    D = FRONT; x0, x1 = -.0035, .0985; parts = []
    for a0, a1 in ((-1, 0), (0, 1)):
        c = circle(.0355, 32, (a0 + a1) / 2 * D.w(0.), (x0 + x1) / 2)
        parts.append((D.cell(x0, x1, c, a0, a1), 'wood', None))
        parts.append((bowl(D.place, c, .062, .002, taper=.003), 'plastic_dark', None))
        q = c[0]
        parts.append((strip(D.place.pt(np.column_stack([q, np.zeros(32)])), np.tile(Z, (32, 1)), .0050, .0026, 4, closed=True), 'champagne', None))
        f = D.flat((x0 + x1) / 2, -q[:, 0].mean(), -.0615)
        parts.append((lathe(f, [(.029, 0), (.029, .0022), (.027, .003), (0, .003)], 20), 'rubber', None))
    return parts


def gear_selector():
    D = FRONT; f = D.flat(.170, 0, .0)
    parts = [(slab(f, circle(.031, 32, ry=.052, p=2.6), .0040, .0016, 2), 'trim_black', None)]
    q = circle(.0318, 32, ry=.0528, p=2.6)
    parts.append((strip(f.pt(np.column_stack([q[0], np.zeros(32)])), np.tile(Z, (32, 1)), .0040, .0030, 4, closed=True), 'champagne', None))
    lean = Frame(f.pt([0, -.006, .003]), -Y, (.96, 0, .28))
    parts.append((lathe(lean, [(.0175, 0), (.0150, .004), (.0105, .012), (.0095, .022), (.0125, .031), (.0165, .036)], 24), 'metal_satin', None))
    k = lean.at(0, .004, .050)
    b = lambda Q: np.stack([Q[..., 0] * (1 - 3.2 * Q[..., 1]), Q[..., 1], Q[..., 2] - 5.5 * Q[..., 1] ** 2], -1)
    parts.append((pillow(k, .0205, .0350, .0165, 2.5, 2.4, 24, 10, b), 'leather_wheel', None))
    ring = circle(.0207, 24, ry=.0352, p=2.5)[0]; Q = b(np.column_stack([ring, np.full(24, 0.)]))
    parts.append((strip(k.pt(Q), unit(k.pt(Q) - k.pt(Q * [.8, .8, 1])), .0042, .0016, 4, closed=True), 'champagne', None))
    e, sun = emblem(k.at(0, -.002, .0160), .0135, .0012)
    parts += [(e, 'metal_satin', None), (sun, 'champagne', None)]
    for a, r in ((.058, .0115), (-.058, .0115)):          # start and park buttons
        g = D.flat(.185, -a, 0)
        parts.append((lathe(g, [(r + .003, -.001), (r + .003, .0018), (r + .0012, .0030), (r, .0020)], 22), 'champagne', None))
        parts.append((lathe(g, [(r - .0008, 0), (r - .0008, .0034), (r - .0022, .0044), (0, .0040)], 22), 'trim_black', None))
    return parts


ARM = Frame((-.245, 0, .600), -Y, X)


def storage_box():
    o = rrect(.236, .366, .044, 6)
    parts = [(slab(ARM.at(0, 0, .006), o, .046, .021, 5, base=True, dome=.007), 'leather_seat', None)]
    q, t = rrect(.236 - .058, .366 - .058, .026, 5, step=.05); n = len(q)
    c = np.linalg.norm(q / [.118, .183], axis=1)
    P = ARM.pt(np.column_stack([q, np.full(n, .0535) + .0045 * (1 - np.minimum(c, 1) ** 2)]))
    parts.append((stitches(P, np.tile(Z, (n, 1)), closed=True), 'stitch', None))
    e, sun = emblem(ARM.at(0, -.120, .0555), .026, .0014)
    parts += [(e, 'stitch', None), (sun, 'stitch', None)]
    q, t = rrect(.238, .368, .045, 6)
    parts.append((strip(ARM.pt(np.column_stack([q, np.full(len(q), .011)])), ARM.vec(None, np.column_stack([t[:, 1], -t[:, 0], 0 * t[:, 0]])),
                        .0045, .0020, 4, closed=True), 'champagne', None))
    parts.append((slab(ARM.at(0, .178, .016), rrect(.046, .020, .006, 3), .010, .003, 2), 'metal_satin', None))
    return parts


def storage_bin():
    i = rrect(.168, .300, .020, 4)
    return [(holed(ARM.at(0, 0, .003), rrect(.226, .356, .040, 2)[0], i), 'plastic_dark', None),
            (bowl(ARM.at(0, 0, .003), i, .150, .003), 'carpet', None)]


def components():
    C = Component; I = 'interior'
    return [
        C('centre_console', 'Centre console', I, centre_console(),
          'A leather-sided console that flows down from the dashboard, topped with walnut, edged in champagne metal and lit by a fine line on each side.',
          'Holds the gear selector, cup holders and charging tray, and sends air to the rear seats.',
          'Espresso leather, open-pore walnut, anodised champagne inlay.',
          {'Width': '236 mm', 'Rear outlets': '2, with their own climate display'}, explode=(.10, 0, .95), illustrative=True),
        C('climate_controls', 'Climate controls', I, climate_controls(),
          'Two knurled dials and four metal toggles below the centre display.',
          'Set temperature, airflow, seat heating and demisting without looking away from the road.',
          'Machined satin metal on gloss black glass.', {'Zones': '4', 'Dials': '2, with 1-degree steps'}, explode=(-.06, 0, .18), parent='centre_console'),
        C('wireless_charge_tray', 'Wireless charging tray', I, charge_tray(),
          'A ribbed, rubber-lined tray sunk into the wood ahead of the gear selector.',
          'Charges a phone laid flat on it and holds it still in corners.',
          'Soft rubber mat, champagne metal surround.', {'Charging power': '15 W', 'Fits': 'Phones up to 170 mm long'}, explode=(0, 0, .13), parent='centre_console'),
        C('gear_selector', 'Gear selector', I, gear_selector(),
          'A short lever with a leather palm rest, set between the start and park buttons.',
          'Selects reverse, neutral and drive electronically, then springs back to the middle.',
          'Leather, satin metal stem, champagne collar.', {'Type': 'Shift by wire', 'Positions': 'R, N, D, with a separate P button'}, explode=(0, 0, .22), parent='centre_console'),
        C('cup_holders', 'Front cup holders', I, cup_holders(),
          'Two round holders side by side in the walnut deck.', 'Keep drinks upright, and warm or cool them.',
          'Polymer cups, rubber base pads, champagne metal rims.', {'Diameter': '71 mm', 'Temperature range': '5 to 55 C'}, explode=(0, 0, .13), parent='centre_console'),
        C('front_armrest', 'Front armrest and storage lid', I, storage_box(),
          'A padded armrest shared by both front seats, stitched around its edge and marked with the Mathur emblem.',
          'Supports the forearms and lifts to open the storage box below.',
          'Semi-aniline leather over soft foam, champagne metal edge.', {'Size': '236 x 366 mm', 'Opening angle': '70 degrees'},
          pivot=(-.425, 0, .610), motion={'kind': 'hinge', 'axis': (0, 1, 0), 'amount': -70}, explode=(0, 0, .30), parent='centre_console'),
        C('front_storage_box', 'Front storage box', I, storage_bin(),
          'A carpet-lined box under the front armrest.', 'Keeps valuables out of sight and has two USB-C sockets.',
          'Wool-blend lining, textured polymer rim.', {'Volume': '7 litres', 'Sockets': '2 x USB-C'}, explode=(0, 0, .16), parent='centre_console', illustrative=True)]
