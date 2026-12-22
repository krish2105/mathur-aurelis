"""Wheels, tyres and brakes. The axle lies on Y; +Y is the outer face."""
import numpy as np
from .meshops import Mesh, revolve, join, loft, rbox, fillet, extrude

TYRE_R, WIDTH = .3735, .258


def tyre(rim_r, seg=128):
    h, r = WIDTH / 2, rim_r + .013
    side = [(r - .004, .100), (r + .010, .116), (r + .030, .1245), (r + .055, .1275), (r + .078, .1245),
            (TYRE_R - .012, .117), (TYRE_R - .004, .108), (TYRE_R - .0010, .098)]
    tread = []
    for c in (.066, .024, -.024, -.066):      # four main grooves
        tread += [(TYRE_R, c + .0055), (TYRE_R - .007, c + .0045), (TYRE_R - .007, c - .0045), (TYRE_R, c - .0055)]
    return revolve(side + tread + [(a, -b) for a, b in side[::-1]], seg)


def rim(rim_r, seg=128):
    r = rim_r
    outer = [(r - .030, .060), (r - .022, .098), (r - .006, .113), (r + .012, .119), (r + .017, .1175),
             (r + .018, .112), (r + .006, .104)]
    barrel = [(r - .008, .090), (r - .020, .050), (r - .022, -.080), (r - .006, -.100), (r + .008, -.116),
              (r + .002, -.120), (r - .014, -.104), (r - .030, -.080), (r - .030, .060)]
    return revolve(outer + barrel, seg)


def spokes(spec, rim_r):
    """spec: count, width(t), depth(t), face(t), angle(t) for t from hub (0) to rim (1)."""
    r0, r1, out = spec.get('r0', .050), rim_r - .004, []
    ts = np.linspace(0, 1, spec.get('steps', 13))
    for i in range(spec['count']):
        for ang in spec['angles']:
            a0, rings = 2 * np.pi * i / spec['count'], []
            for t in ts:
                r = r0 + (r1 - r0) * t
                w, d, y = spec['width'](t), spec['depth'](t), spec['face'](t)
                th = a0 + ang(t)
                e = np.array([np.cos(th), 0, np.sin(th)]); s = np.array([-np.sin(th), 0, np.cos(th)])
                b = min(w, d) * .22
                prof = np.array([(-w / 2, -b), (-w / 2 + b, 0), (0, spec.get('crown', .0012)), (w / 2 - b, 0),
                                 (w / 2, -b), (w * .30, -d), (-w * .30, -d)])
                rings.append(e * r + s * prof[:, :1] + np.array([0, 1, 0]) * (y + prof[:, 1:]))
            out.append(loft(rings))
    return join(out)


def hub():
    return revolve([(.0, .098), (.030, .098), (.034, .095), (.036, .088), (.052, .084), (.062, .074),
                    (.066, .050), (.066, .020), (.0, .020)], 64)


def brake():
    disc = revolve([(.070, .030), (.200, .030), (.202, .028), (.202, .004), (.200, .002), (.070, .002), (.070, .030)], 96)
    a = np.radians(np.linspace(150, 208, 14))
    P = np.stack([np.cos(a) * .178, np.full_like(a, .020), np.sin(a) * .178], -1)
    rings = []
    for k, p in enumerate(P):
        e = np.array([np.cos(a[k]), 0, np.sin(a[k])])
        q = rbox(.066, .078, .012)
        sc = .80 if k in (0, len(P) - 1) else 1.
        rings.append(p + e * q[:, :1] * sc + np.array([0, 1, 0]) * q[:, 1:] * sc)
    return disc, loft(rings)


def spec_executive():
    # ten slim twin spokes, precise and upright
    return dict(count=10, angles=[lambda t: .085 + .070 * t, lambda t: -.085 - .070 * t],
                width=lambda t: .0165 + .003 * abs(t - .5), depth=lambda t: .034 - .012 * t,
                face=lambda t: .088 - .012 * np.sin(np.pi * t) + .018 * t, r0=.046)


def spec_futuristic():
    # nine broad aero blades with narrow openings between them
    return dict(count=9, angles=[lambda t: .16 * t * t], width=lambda t: .034 + .112 * t ** 1.05,
                depth=lambda t: .022 - .008 * t, face=lambda t: .092 + .006 * t + .006 * np.sin(np.pi * t),
                crown=.004, r0=.046)


def spec_timeless():
    # twenty-four fine blades sweeping like a turbine
    return dict(count=24, angles=[lambda t: .20 * np.sin(t * np.pi / 2)], width=lambda t: .0095 + .0065 * t,
                depth=lambda t: .036 - .014 * t, face=lambda t: .090 - .010 * np.sin(np.pi * t) + .016 * t, r0=.052)


def spec_multispoke():
    # thirty slender spokes, classic and formal
    return dict(count=15, angles=[lambda t: .055 + .045 * t, lambda t: -.055 - .045 * t],
                width=lambda t: .0115 + .002 * t, depth=lambda t: .034 - .014 * t,
                face=lambda t: .090 - .016 * np.sin(np.pi * t) + .016 * t, r0=.050)


def spec_disc():
    # a nearly closed forged disc opened by eight slim windows
    return dict(count=8, angles=[lambda t: 0.], width=lambda t: .036 + .150 * t, depth=lambda t: .020 - .007 * t,
                face=lambda t: .094 + .010 * np.sin(np.pi * t), crown=.006, r0=.046)


# the four customer designs: id -> (label, rim inches, spoke spec)
DESIGNS = {
    'wheel_multispoke_19': ('Regent multi-spoke, 19 inch', 19, spec_multispoke),
    'wheel_precision_20': ('Meridian twin-spoke, 20 inch', 20, spec_executive),
    'wheel_turbine_21': ('Solstice forged turbine, 21 inch', 21, spec_timeless),
    'wheel_disc_21': ('Monolith executive disc, 21 inch', 21, spec_disc),
}


def customer_wheel(key, seg=72, steps=8):
    label, inch, spec = DESIGNS[key]
    r, sp = inch * .0127, dict(spec(), steps=steps)
    return rim(r, seg), spokes(sp, r), hub(), tyre(r, seg)


SPECS = dict(executive=spec_executive, futuristic=spec_futuristic, timeless=spec_timeless)


def wheel(style, rim_r=.267):
    disc, cal = brake()
    return dict(tyre=tyre(rim_r), rim=rim(rim_r), spokes=join([spokes(SPECS[style](), rim_r), hub()]),
                disc=disc, caliper=cal)
