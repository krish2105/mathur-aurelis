"""The finished exterior as clickable components with hinges, seals and inner panels."""
import numpy as np
from . import wheels as W
from .car import AXLES, ARCH_R, B_X, TRACK, WHEEL_Z, Car
from .meshops import (Mesh, add_hem, bead, extrude, fillet, join, loft, outward, rbox, resample, revolve, sweep, unit)
from .registry import Component

M_SHAPE = np.array([(.66, 0), (.66, 1), (.47, 1), (0, .40), (-.47, 1), (-.66, 1), (-.66, 0), (-.46, 0),
                    (-.46, .62), (0, .06), (.46, .62), (.46, 0)]) - [0, .5]
SUN = np.array([(0, 1.02), (.17, .80), (0, .58), (-.17, .80)]) - [0, .5]


def emblem(size, at, normal, up=(0, 0, 1.), depth=.005):
    n = unit(normal); u = unit(np.asarray(up, float) - n * (np.asarray(up, float) @ n)); r = np.cross(u, n)
    o = np.asarray(at, float) - n * .001
    return (extrude(M_SHAPE * size, depth, o, r, u, .0010), 'chrome', 20), (extrude(SUN * size, depth + .001, o, r, u, .0010), 'champagne', 20)


def lettering(text, size, at, normal, spacing=1.6, depth=.0022):
    """Raised letters as a mesh, reading left to right when seen from outside."""
    import bpy
    cu = bpy.data.curves.new('t', 'FONT'); cu.body, cu.size, cu.extrude, cu.space_character = text, size, depth / 2, spacing
    cu.align_x, cu.align_y, cu.resolution_u = 'CENTER', 'CENTER', 3
    ob = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(ob)
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    V = np.array([v.co[:] for v in me.vertices]); F = [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    n = unit(normal); u = unit(np.array([0, 0, 1.]) - n * n[2]); r = np.cross(u, n)
    return Mesh(np.asarray(at) + V[:, :1] * r + V[:, 1:2] * u + (V[:, 2:] + depth / 2) * n, F)


class Exterior(Car):
    def __init__(self):
        super().__init__('executive', .031)
        self.c.LEVELS, self.c.SEG, self.c.BAND, self.c.CORNERS = 1, 2, .04, 2
        self.c.thin_ends()
        self.build()

    def half(self, f, side=1, **k):
        m = self.c.cut(f, **k)
        return m if side > 0 else m.mirrored()

    def full(self, f, **k):
        return self.c.cut(f, **k).whole()

    def walls(self, f, depth, full=False):
        """Only the inward-facing sides of an opening."""
        m = self.c.cut(f, hem=None); n = len(m.F); h = add_hem(m, .0005, depth, 1)
        w = Mesh(h.P, [q[::-1] for q in h.F[n:]], -h.N)
        used, inv = np.unique([i for q in w.F for i in q], return_inverse=True)
        out, k = [], 0
        for q in w.F: out.append(tuple(inv[k:k + len(q)])); k += len(q)
        w = Mesh(w.P[used], out, w.N[used])
        return w.whole() if full else w

    def part(self, name, mat=None):
        m, old, _, ang = self.parts[name]
        return m, mat or {'paint': 'paint_body', 'dark_chrome': 'chrome_dark', 'lamp_black': 'lamp_housing', 'lens': 'lamp_lens',
                          'light_white': 'light_drl', 'light_red': 'light_tail', 'red_glass': 'glass_red', 'gold': 'champagne',
                          'lamp_red_dark': 'lamp_housing', 'lamp_glass': 'glass_clear', 'plate': 'plate'}.get(old, old), ang

    def many(self, prefix, side='', mat=None):
        return [self.part(n, mat) for n in self.parts if n.startswith(prefix) and n.endswith(side)]


def components():
    E = Exterior(); R, F = E.regions, E.f
    A_ = np.maximum
    both = lambda *fs: (lambda A: np.maximum.reduce([f(A) for f in fs]))
    any_ = lambda *fs: (lambda A: np.minimum.reduce([f(A) for f in fs]))
    off = lambda f, g: (lambda A: f(A) + g)
    inv = lambda f, g=0.: (lambda A: -f(A) + g)
    above = lambda z: (lambda A: z - A['z'])
    below = lambda z: (lambda A: A['z'] - z)
    out = []

    def add(*a, **k): out.append(Component(*a, **k)); return out[-1]
    sides = (('left', 1, '_L'), ('right', -1, '_R'))
    flip = np.array([1, -1, 1.])

    # ------------------------------------------------------------ closures
    ring = lambda f, a, b: both(off(f, a), inv(off(f, b)))
    add('bonnet', 'Bonnet', 'body',
        [E.part('bonnet'), (E.full(off(R['bonnet'], .016), offset=-.026, hem=None, levels=1), 'body_inner', None),
         (E.full(ring(R['bonnet'], .022, .115), offset=-.044, hem=(.004, .014), levels=1), 'body_inner', None)],
        'A single pressed aluminium panel with two soft lines that run from the grille peaks to the windscreen pillars.',
        'Covers the engine bay and directs air over the windscreen.', 'Aluminium skin bonded to a pressed inner frame',
        {'Opening angle': '52 degrees', 'Hinge': 'Rear, gas strut assisted'}, pivot=(1.10, 0, .975),
        motion=dict(kind='hinge', axis=(0, 1, 0), amount=-52), explode=(.25, 0, 1.15))
    add('boot_lid', 'Boot lid', 'rear',
        [E.part('boot_lid'), E.part('boot_trim'), (E.full(both(off(R['boot_lid'], .014), inv(R['tail'], .016), inv(R['cuts'][-1], .012)), offset=-.026, hem=None, levels=1), 'body_inner', None),
         (E.full(both(ring(R['boot_lid'], .020, .085), inv(R['tail'], .020)), offset=-.042, hem=(.004, .012), levels=1), 'body_inner', None)],
        'The rear closure, folded once below the lettering so the tail reads low and wide.',
        'Opens the luggage area.', 'Aluminium skin with a composite inner panel', {'Opening angle': '68 degrees', 'Drive': 'Electric, soft close'},
        pivot=(-2.03, 0, 1.035), motion=dict(kind='hinge', axis=(0, 1, 0), amount=68), explode=(-.95, 0, .75))
    p, n = E.word
    add('badge_mathur', 'Mathur lettering', 'brand', [(lettering('MATHUR', .050, p, n, 1.9), 'chrome_dark', 25)],
        'The maker\'s name in wide-set capitals, fixed to the boot lid.', 'Identifies the car from behind.', 'Dark chromed metal',
        {'Letter height': '35 mm'}, parent='boot_lid', explode=(-.10, 0, 0))
    q, nq = E.loc(('qr', 'z'), [(.30, .700)], E.rear)
    add('badge_aurelis', 'Aurelis model badge', 'brand', [(lettering('AURELIS', .026, q[0], nq[0], 1.7, .0018), 'chrome_dark', 25)],
        'The model name, set small at the left of the boot lid.', 'Identifies the model.', 'Dark chromed metal', {'Letter height': '18 mm'},
        parent='boot_lid', explode=(-.10, 0, 0))

    # ------------------------------------------------------------ doors
    xq = E.xq
    split = {'front': lambda A: B_X + .0021 - A['x'], 'rear': lambda A: np.maximum(A['x'] - B_X + .0021, xq(A['z']) + .0021 - A['x'])}
    dlo = resample(E.dlo, .018, closed=True)
    glass_in = dict(hem=(.0012, .004), offset=-.0008)
    post = lambda A: np.minimum(np.abs(A['x'] - B_X) - .036, np.abs(A['x'] - xq(A['z'])) - .011)

    def surround(keep):
        """The bright window outline, cut into the runs that belong to one door or to the body."""
        k = keep(dlo); at = np.nonzero(~k)[0][0]; pts, k, runs, cur = np.roll(dlo, -at, 0), np.roll(k, -at), [], []
        for p_, on in zip(pts, k):
            if on: cur.append(p_)
            elif cur: runs.append(cur); cur = []
        if cur: runs.append(cur)
        return join([sweep(*E.loc('xz', np.array(r), E.gl), bead(.0115, .0038, 7), ring=False) for r in runs if len(r) > 2])
    for pos, hinge, ang in (('front', (.875, .895), -62), ('rear', (-.235, .905), -64)):
        fld, keep = R['door_' + pos], split[pos]
        inner = E.half(both(off(fld, .010), inv(R['side_glass'], -.004), below(.985)), offset=-.045, hem=None, levels=1)
        rail = E.half(both(off(fld, .004), inv(R['side_glass'], -.004), above(.985)), offset=-.026, hem=None, levels=1)
        pil = E.half(both(off(R['side_glass'], .0015), off(post, .0008), keep), **glass_in)
        # the bright window surround travels with each door, so it is split at the centre pillar
        trim = surround((lambda p: p[:, 0] > B_X + .003) if pos == 'front' else (lambda p: (p[:, 0] < B_X - .003) & (p[:, 0] > xq(p[:, 1]) + .003)))
        for sd, sg, tag in sides:
            m = (lambda x: x if sg > 0 else x.mirrored())
            did = f'door_{pos}_{sd}'
            add(did, f'{pos.title()} {sd} door', 'doors',
                [E.part(f'door_{pos}{tag}'), (m(inner), 'body_inner', None), (m(rail), 'trim_black', None), (m(pil), 'trim_black', None), (m(trim), 'chrome', 40)],
                {'front': 'A frameless-looking door with a slim bright surround and a low sweep that catches light above the sill.',
                 'rear': 'A long rear door, sized so passengers can step in without turning sideways.'}[pos],
                'Gives access to the cabin and forms part of the side impact structure.', 'Aluminium skin over a steel intrusion beam',
                {'Opening angle': f'{-ang} degrees', 'Closing': 'Power assisted'}, pivot=(hinge[0], hinge[1] * sg, .60),
                motion=dict(kind='hinge', axis=(0, 0, 1), amount=ang * sg), explode=(.10 if pos == 'front' else -.10, 1.05 * sg, .05))
            g = [E.part(f'window_{pos}{tag}')]
            add(f'window_{pos}_{sd}', f'{pos.title()} {sd} window', 'glass', [(x, 'glass' if pos == 'front' else 'glass_dark', a) for x, _, a in g],
                'Acoustic laminated glass that sits level with the door surround.' if pos == 'front' else 'Privacy-tinted acoustic glass for the rear seats.',
                'Keeps out wind noise and weather while giving a clear view.', 'Laminated glass with an acoustic layer', {'Thickness': '5.2 mm'},
                parent=did, explode=(0, .28 * sg, .18))
            add(f'handle_{pos}_{sd}', f'{pos.title()} {sd} door handle', 'doors', [E.part(f'handle_{pos}{tag}')],
                'A handle that lies level with the door and moves out when the car is unlocked.', 'Opens the door from outside.',
                'Painted cast aluminium', {'Length': '235 mm', 'Travel': '38 mm'}, parent=did, explode=(0, .16 * sg, 0))
    behind = lambda A: A['x'] - xq(A['z']) + .0021
    qpil = E.half(both(off(R['side_glass'], .0015), off(post, .0008), behind), **glass_in)
    qtrim = surround(lambda p: p[:, 0] < xq(p[:, 1]) - .003)
    near = dlo[np.abs(dlo[:, 0] - xq(dlo[:, 1])) < .03]     # a solid seal behind the thin post, so no light shows between door glass and quarter glass
    zs = np.linspace(near[:, 1].min() - .008, near[:, 1].max() + .008, 14)
    SP_, SN_ = E.loc('xz', np.stack([xq(zs), zs], -1), E.gl)
    qseal = sweep(SP_ - SN_ * .011, SN_, rbox(.050, .004, .001))
    for sd, sg, tag in sides:
        m = (lambda v: v if sg > 0 else v.mirrored())
        add(f'window_quarter_{sd}', f'{sd.title()} rear quarter window', 'glass', [(E.part('window_quarter' + tag)[0], 'glass_dark', None), (m(qpil), 'trim_black', None), (m(qseal), 'trim_black', 40), (m(qtrim), 'chrome', 40)],
            'A fixed pane that carries the side glass on behind the rear door.', 'Brings light to the rear seats and shortens the look of the roof pillar.', 'Laminated privacy glass', {'Thickness': '5.2 mm'}, explode=(-.15, .85 * sg, .30))
    # mirrors: painted cap above, black base below
    hm = E.parts['mirror_housing_L'][0]
    zc = np.array([hm.P[list(f)].mean(0)[2] for f in hm.F]); cut_z = np.percentile(hm.P[:, 2], 30)
    cap, base = [Mesh(hm.P, [f for f, z in zip(hm.F, zc) if (z > cut_z) == t]) for t in (True, False)]
    o = hm.P.mean(0); P = np.stack([np.linspace(0, 1, 8), np.zeros(8)], -1)
    fr = hm.P[hm.P[:, 0] > np.percentile(hm.P[:, 0], 80)]
    y = np.linspace(o[1] - .02, o[1] + .085, 10)
    x = np.array([hm.P[np.abs(hm.P[:, 1] - v) < .03][:, 0].max() for v in y]); x = np.convolve(np.pad(x, 2, 'edge'), np.ones(5) / 5, 'valid')
    ind = sweep(np.stack([x - .004, y, np.full(10, o[2] - .018)], -1), np.tile([1., 0, 0], (10, 1)), rbox(.006, .008, .002))
    for sd, sg, tag in sides:
        m = (lambda v: v if sg > 0 else v.mirrored())
        a = E.parts['mirror_arm_L'][0].P[:12].mean(0)
        add(f'mirror_{sd}', f'{sd.title()} door mirror', 'doors',
            [(m(cap), 'paint_mirror', 60), (m(base), 'trim_black', 60), (m(ind), 'light_indicator', 40), E.part('mirror_arm' + tag), (E.part('mirror_glass' + tag)[0], 'mirror', 30)],
            'A slim mirror on its own arm, with a painted cap, a dark base and a turn signal.', 'Shows traffic beside and behind the car.',
            'Painted polymer cap, electrochromic glass', {'Folding angle': '55 degrees', 'Glass': 'Heated, self-dimming'},
            pivot=tuple(a * [1, sg, 1]), motion=dict(kind='hinge', axis=(0, 0, 1), amount=55 * sg), parent=f'door_front_{sd}', explode=(.05, .30 * sg, .10))

    # ------------------------------------------------------------ fixed panels
    lower = lambda f, keep: both(off(f, .0021), keep, *[inv(g, .0012) for g in R['cuts']])
    prior = [R[k] for k in ('bonnet', 'cowl', 'boot_lid', 'roof', 'door_front', 'door_rear')]
    for key, nm, grp, ex, desc in (('bumper_front', 'Front bumper', 'front', (.85, 0, -.05), 'The painted nose panel around the grille, lamps and air openings, with a crisp lower lip.'),
                                   ('bumper_rear', 'Rear bumper', 'rear', (-.95, 0, -.05), 'A calm one-piece rear panel that carries the number plate and frames the exhaust outlets.')):
        base_f = both(off(R[key], .0021), *[inv(g, .0021) for g in prior], *[inv(g, .0012) for g in R['cuts']])
        add(key, nm, grp, [(E.full(both(base_f, above(.3012))), 'paint_body', None), (E.full(both(base_f, below(.2988))), 'paint_accent', None)],
            desc, 'Absorbs low-speed impacts and guides air.', 'Injection-moulded polymer over an aluminium beam', {'Parking sensors': '4'}, explode=ex)
    for sd, sg, tag in sides:
        add(f'fender_front_{sd}', f'Front {sd} wing', 'body', [E.part('fender_front' + tag)], 'The panel over the front wheel, with a gently flared arch.',
            'Encloses the front wheel and joins the nose to the doors.', 'Pressed aluminium', {'Thickness': '1.1 mm'}, explode=(.45, .75 * sg, .15))
        sf = E.part('side_frame' + tag)
        if sd == 'right':        # the fuel flap is only on the right
            flap = E.region('xz', [(-2.005, .725), (-1.855, .725), (-1.855, .875), (-2.005, .875)], .035, lambda A: (A['u'] > 15) & (A['v'] < 9))
            sf = (E.half(both(R['rest'], inv(flap, .0014)), -1), 'paint_body', None)
            add('fuel_door', 'Fuel flap', 'body', [(E.half(off(flap, .0014), -1), 'paint_body', None), (E.half(off(flap, 0), -1, offset=-.030, hem=None, levels=1), 'void', None)],
                'A soft-square flap that follows the curve of the rear quarter.', 'Covers the fuel filler.', 'Painted polymer', {'Tank': '82 litres (concept)'}, explode=(0, -.95, .15))
        add(f'side_frame_{sd}', f'{sd.title()} body side frame', 'body', [sf], 'One continuous panel: windscreen pillar, roof rail, rear pillar and rear quarter.',
            'Ties the roof to the body and frames both doors.', 'Hot-stamped steel pillars with an aluminium outer skin', {'Main joint': 'Laser-brazed roof seam'}, explode=(-.25, .62 * sg, .30))
        add(f'sill_{sd}', f'{sd.title()} sill', 'body', [E.part('sill' + tag, 'paint_accent'), E.part('sill_trim' + tag)],
            'The lowest body line, finished with a thin bright strip.', 'Protects the body edge and stiffens the side of the car.', 'Aluminium extrusion with a bright trim', {'Length': '2.4 m'}, explode=(0, .55 * sg, -.25))
        jamb = join([E.walls(any_(R['door_front'], R['door_rear']), .045)])
        bp = E.half(both(lambda A: np.abs(A['x'] - B_X) - .060, above(.290), lambda A: (A['v'] - 16.32) * A['lv'], lambda A: 6 - A['u']), offset=-.062, hem=(.008, .030), levels=2)
        m = (lambda v: v if sg > 0 else v.mirrored())
        add(f'door_frame_{sd}', f'{sd.title()} door frame', 'body', [(m(jamb), 'body_inner', None), (m(bp), 'body_inner', None)],
            'The painted opening behind the doors, including the centre pillar cover.', 'Seals against the doors and carries the locks and seat belts.', 'Painted steel with rubber seals', {'Seals': 'Three per door'}, explode=(0, .30 * sg, .30))
        for fr_, ax in zip(('front', 'rear'), AXLES):
            add(f'arch_liner_{fr_}_{sd}', f'{fr_.title()} {sd} wheel-arch liner', 'body', [(E.parts[f'arch_liner_{fr_}{tag}'][0], 'plastic_dark', 60)],
                'A textile-faced liner inside the wheel arch.', 'Quietens road spray and keeps dirt off the body.', 'Recycled PET felt', {'Purpose': 'Noise and stone protection'}, explode=(0, .35 * sg, .12))
    # wipers rest just above the cowl
    wip = []
    for sg in (1, -1):
        u = np.linspace(.5, 5.4, 16); P, N, _, _ = E.s.frame(u, np.full(16, 13.62) - .10 * np.linspace(0, 1, 16)); P = P * [1, sg, 1]; N = N * [1, sg, 1]
        wip.append((sweep(P + N * .012, N, rbox(.010, .016, .003)), 'trim_black', 40))
        a = E.s.pos(4.9, 12.95) * [1, sg, 1] + [0, 0, .010]; b = P[7] + N[7] * .024
        wip.append((sweep(np.linspace(a, b, 6), np.tile(N[7], (6, 1)), rbox(.016, .008, .003)), 'trim_black', 40))
    add('cowl', 'Windscreen cowl', 'body', [E.part('cowl')], 'The dark panel between bonnet and windscreen.', 'Drains water and feeds air to the cabin.', 'Moulded polymer', {'Air intake': 'Cabin ventilation'}, explode=(.30, 0, .75))
    add('wipers', 'Windscreen wipers', 'body', wip, 'Two flat blades that rest below the bonnet line.', 'Clear the windscreen.', 'Steel arms with rubber blades', {'Blades': '2', 'Heating': 'Yes'}, explode=(.30, 0, .95))
    add('roof', 'Roof panel', 'body', [E.part('roof', 'paint_roof'), (E.walls(R['pano'], .045, True), 'trim_black', None)], 'A crowned roof skin around the panoramic glass.',
        'Closes the cabin and carries the glass roof.', 'Aluminium, bonded and laser-brazed', {'Highest point': '1,515 mm above ground'}, explode=(0, 0, 1.55))
    fin = [np.array([-1.31, 0, 1.0])]
    zt = E.loc('xy', [(-1.33, 0.)], lambda A: A['v'] > 17.2)[0][0]
    rings = [np.stack([.088 * (1 - .80 * t ** 1.3) * np.cos(a) - .060 * t, .021 * (1 - t * .84) * np.sin(a), np.full(16, .044 * np.sin(t * 1.5708) - .006)], -1) + zt
             for t in (0, .2, .42, .66, .88, 1.) for a in [np.linspace(0, 2 * np.pi, 17)[:-1]]]
    add('antenna', 'Roof antenna', 'body', [(loft(rings), 'paint_roof', 50)], 'A small fin behind the glass roof.', 'Receives navigation, radio and mobile signals.', 'Painted polymer', {'Bands': 'GNSS, 5G, DAB'}, parent='roof', explode=(-.05, 0, .20))

    # ------------------------------------------------------------ glass
    frit = lambda f, w: (E.full(both(off(f, .0015), inv(off(f, w))), offset=-.006, hem=None, levels=1), 'trim_black', None)
    add('windscreen', 'Windscreen', 'glass', [E.part('windscreen'), frit(R['ws'], .034)], 'A steeply raked screen with a dark printed border.', 'Protects the cabin and supports the head-up display.',
        'Laminated acoustic glass, infrared reflecting', {'Rake': 'About 27 degrees'}, explode=(.45, 0, 1.05))
    add('rear_screen', 'Rear screen', 'glass', [(E.parts['rear_screen'][0], 'glass_dark', None), frit(R['bl'], .034)], 'The heated rear window, flush with the pillars.', 'Gives the view behind and carries antenna lines.',
        'Tempered glass', {'Heating': 'Printed elements'}, explode=(-.60, 0, 1.05))
    x0, x1 = E.pano_x; mid = x0 + (x1 - x0) * .48
    g = dict(hem=(.0012, .005), offset=-.0008)
    add('sunroof', 'Sliding glass roof', 'glass', [(E.full(both(off(R['pano'], .0025), lambda A: mid + .002 - A['x']), **g), 'glass_dark', None)], 'The front half of the panoramic roof.',
        'Tilts and slides back over the rear pane.', 'Laminated tinted glass', {'Opening': '420 mm'}, motion=dict(kind='slide', axis=(-.997, 0, .075), amount=.42), explode=(.05, 0, 2.0))
    add('roof_glass_rear', 'Fixed rear roof glass', 'glass', [(E.full(both(off(R['pano'], .0025), lambda A: A['x'] - mid + .002), **g), 'glass_dark', None)], 'The rear half of the panoramic roof, above the rear seats.',
        'Brings daylight to rear passengers.', 'Laminated tinted glass with a low-heat coating', {'Heat rejection': 'High (concept target)'}, explode=(-.05, 0, 2.0))

    # ------------------------------------------------------------ front
    add('grille_frame', 'Grille frame', 'front', [E.part('grille_frame')], 'A slim bright surround whose top edge rises to two peaks, like the Mathur M.', 'Frames and stiffens the grille.', 'Polished aluminium', {'Width': '860 mm'}, explode=(1.15, 0, .05))
    add('grille', 'Grille bars', 'front', [E.part('grille_vanes'), E.part('grille_wall'), E.part('grille_back')], 'Nine horizontal bars that repeat the twin peaks and soften towards the bottom.',
        'Lets cooling air reach the radiators.', 'Polished aluminium bars in a dark frame', {'Bars': '9'}, explode=(1.0, 0, .05))
    P, N = E.loc('yz', [(0., F['emblem'][1])], lambda A: (A['u'] < 3) & (A['v'] < 12))
    add('emblem_front', 'Front emblem', 'brand', list(emblem(.050, P[0], N[0])), 'The Mathur emblem: two peaks with a rising sun between them.', 'Marks the front of the car.', 'Chromed metal with a champagne insert',
        {'Width': '66 mm'}, parent='bonnet', explode=(.12, 0, .10))
    fins = [E.part(n) for n in E.parts if n.startswith('intake_fin')]
    add('lower_intake', 'Lower air intake', 'front', [E.part('intake_wall'), E.part('intake_back')] + fins, 'A low, wide opening with two dark blades.', 'Feeds the charge-air radiator.', 'Polymer with dark chrome blades', {'Shutters': 'Active'}, explode=(1.0, 0, -.12))
    for sd, sg, tag in sides:
        add(f'side_intake_{sd}', f'{sd.title()} side intake', 'front', [E.part('side_intake' + s_ + tag) for s_ in ('_wall', '_back', '_blade')], 'A small corner intake with one bright blade.',
            'Sends air past the front wheel to calm turbulence.', 'Polymer with a polished blade', {'Air curtain': 'Yes'}, explode=(.95, .18 * sg, -.10))
    pn = [E.loc('qz', [(q, z)], E.front) for q, z in ((.0, .338),)][0]
    n0 = unit(pn[1][0] * [1, 0, 1]); up = unit(np.array([0, 0, 1.]) - n0 * n0[2])
    plq = extrude(fillet([(-.165, -.024), (.165, -.024), (.165, .024), (-.165, .024)], .007), .006, pn[0][0] - n0 * .001, np.cross(up, n0), up, .0015)
    add('front_plate', 'Front plate mount', 'front', [(plq, 'trim_black', 30), (lettering('AURELIS', .026, pn[0][0] + n0 * .005, n0, 1.9, .0010), 'champagne', 25)],
        'A slim plaque below the grille, sized to take a number-plate bracket.', 'Holds the front number plate.', 'Gloss polymer', {'Width': '330 mm'}, explode=(1.05, 0, -.03))

    def dots(key, pts, where, r=.0085):
        P, N = E.loc(key, pts, where); ms = []
        for p_, n_ in zip(P, N):
            d = revolve([(0, .0012), (r * .8, .0012), (r, .0002), (r, -.002)], 12); ms.append(E._orient(d, p_, n_))
        return join(ms)
    s4 = lambda a, z: [(-a[1], z), (-a[0], z), (a[0], z), (a[1], z)]
    add('sensors_front', 'Front parking sensors', 'front', [(dots('qz', s4((.52, .93), .455), E.front), 'chrome_dark', 40)], 'Four small round ultrasonic sensors set into the bumper.', 'Measure distance when parking.', 'Painted polymer', {'Range': '0.2 to 2 m (concept)'}, explode=(.98, 0, 0))
    add('sensors_rear', 'Rear parking sensors', 'rear', [(dots(('qr', 'z'), s4((.40, .92), .470), E.rear), 'chrome_dark', 40)], 'Four small round ultrasonic sensors in the rear bumper.', 'Measure distance when reversing.', 'Painted polymer', {'Range': '0.2 to 2 m (concept)'}, explode=(-1.08, 0, 0))
    P, N = E.loc('yz', [(0., .425)], E.front); Pr, Nr = E.loc(('qr', 'z'), [(0., .652)], E.rear)
    cam = lambda p_, n_, s_: [(E._orient(revolve([(0, .010), (.6 * s_, .009), (s_, .004), (s_, -.014)], 20), p_, n_), 'trim_black', 40), (E._orient(revolve([(0, .0125), (.35 * s_, .0105), (.5 * s_, .009)], 16), p_, n_), 'lamp_housing', 60)]
    add('camera_front', 'Front camera', 'front', cam(P[0], np.array([1., 0, 0]), .015), 'A wide-angle camera low in the grille.', 'Supplies the surround view.', 'Sealed glass lens', {'Field of view': '180 degrees (concept)'}, explode=(1.22, 0, 0))
    add('camera_rear', 'Rear camera', 'rear', cam(Pr[0], np.array([-.95, 0, -.3]), .012), 'A small camera above the number plate.', 'Shows the area behind when reversing.', 'Sealed glass lens', {'Field of view': '170 degrees (concept)'}, explode=(-1.12, 0, .04))

    # ------------------------------------------------------------ lamps
    for sd, sg, tag in sides:
        m = (lambda v: v if sg > 0 else v.mirrored())
        P, N = E._path('qz', [(.545, .7055), (.830, .7180), (1.050, .7560)], E.front, .02, offset=-.008)
        ind = sweep(P, N, rbox(.0055, .006, .002))
        parts = [E.part('headlamp_back' + tag), E.part('headlamp_wall' + tag)] + [E.part(f'{k}_{i}{tag}') for i in range(3) for k in ('drl', 'projector_bezel', 'projector_lens')]
        add(f'headlamp_{sd}', f'{sd.title()} front headlight', 'lighting', parts + [(m(ind), 'light_indicator', 40), E.part('headlamp_glass' + tag)],
            'Three upright blades of light with a square projector beside each, behind one clear cover.', 'Lights the road, marks the car by day and signals turns.',
            'Polycarbonate cover, aluminium reflectors, LED modules', {'Projectors': '3 matrix LED modules', 'Daytime light': '3 vertical light guides', 'Indicator': 'Sweeping amber line'}, illustrative=True, explode=(.98, .28 * sg, .10))
        P, N = E._path(('qr', 'z'), [(.440, .8495), (.890, .8500), (1.030, .8515)], E.rear, .02, offset=-.010)
        brk = sweep(P, N, rbox(.016, .006, .003))
        P, N = E._path(('qr', 'z'), [(.900, .8035), (1.045, .8190)], E.rear, .02, offset=-.008)
        ind = sweep(P, N, rbox(.006, .005, .002))
        add(f'tail_lamp_{sd}', f'{sd.title()} tail light', 'lighting', [E.part('tail_back' + tag), E.part('tail_wall' + tag), E.part('tail_light_0' + tag), E.part('tail_light_1' + tag),
            (m(brk), 'light_brake', 40), (m(ind), 'light_indicator', 40), E.part('tail_glass' + tag)],
            'Two fine red lines with a broad brake light between them.', 'Shows the car at night and signals braking and turning.', 'Red polycarbonate cover with LED light guides',
            {'Tail light': '2 light guides', 'Brake light': 'Centre bar'}, illustrative=True, explode=(-1.05, .28 * sg, .10))
    un = float(E.s.nu); P, N, _, _ = E.s.frame(np.linspace(un - .75, un, 9), np.full(9, 16.42)); P = P - N * .014
    P = np.concatenate([P, (P * flip)[::-1][1:]]); N = np.concatenate([N, (N * flip)[::-1][1:]])
    add('brake_light_high', 'High-level brake light', 'lighting', [(sweep(P, N, rbox(.009, .006, .002)), 'light_brake', 40)], 'A thin red line at the top of the rear screen.', 'Makes braking visible over other traffic.', 'LED light guide', {'Width': '320 mm'}, explode=(-.60, 0, 1.10))

    # ------------------------------------------------------------ rear details
    pt, pnr = E.plate_text
    add('number_plate', 'Rear number plate', 'rear', [E.part('plate'), E.part('plate_recess_wall', 'paint_body'), E.part('plate_recess_back', 'paint_body'), (lettering('AURELIS', .066, pt - pnr * .0004, pnr, 1.25, .0009), 'trim_black', 25)],
        'A recessed plate that carries the model name on the concept.', 'Holds the registration number.', 'Aluminium plate in a painted recess', {'Size': '520 x 112 mm'}, explode=(-1.05, 0, -.02))
    add('diffuser', 'Rear diffuser', 'rear', [E.part('diffuser_wall'), E.part('diffuser_back')] + [E.part(n) for n in E.parts if n.startswith('diffuser_fin')], 'A dark lower panel with five upright fins.',
        'Slows and straightens the air leaving the underbody.', 'Carbon-reinforced polymer', {'Fins': '5'}, explode=(-1.0, 0, -.18))
    for sd, sg, tag in sides:
        add(f'exhaust_tip_{sd}', f'{sd.title()} exhaust outlet', 'rear', [E.part('exhaust_tip' + tag)], 'A rectangular bright outlet set into the diffuser.', 'Releases exhaust gas behind the car.', 'Polished stainless steel', {'Size': '150 x 58 mm'}, explode=(-1.18, .05 * sg, -.18))

    # ------------------------------------------------------------ hidden trim (not clickable)
    shell = both(lambda A: -R['arch'](A) + .004, lambda A: A['v'] - 12.9, *[inv(R[k], -.004) for k in ('door_front', 'door_rear', 'bonnet', 'boot_lid', 'cowl')], *[inv(f, .02) for f in [R['lamp'], R['tail']] + R['opens']])
    add('inner_shell', 'Inner shell', 'body', [(E.full(shell, levels=1, hem=None, offset=-.034), 'void', None)], selectable=False)
    return out


def wheel_components():
    """Wheel designs, tyres and brakes at the origin, axle on Y; the site places them at each corner."""
    out = []
    text = {'wheel_multispoke_19': 'Thirty slender spokes in fifteen pairs. The most formal of the four designs.',
            'wheel_precision_20': 'Ten crisp twin spokes that keep the face light and open.',
            'wheel_turbine_21': 'Twenty-four fine blades that sweep like a turbine.',
            'wheel_disc_21': 'A nearly closed disc with eight slim windows, smooth and quiet.'}
    for key, (label, inch, _) in W.DESIGNS.items():
        rm, sp, hb, ty = W.customer_wheel(key)
        cap = [(m, a, s) for m, a, s in emblem(.030, (0, .0985, 0), (0, 1, 0), depth=.0022)]
        out.append(Component(key, label, 'wheels', [(rm, 'wheel', 32), (sp, 'wheel', 32), (hb, 'wheel', 32)] + cap, text[key], 'Carries the tyre and lets air reach the brakes.',
                             'Forged aluminium', {'Diameter': f'{inch} inch', 'Width': '9.0 J (concept)'}, pivot=(0, 0, 0)))
        out.append(Component(key.replace('wheel_', 'tyre_'), f'Tyre, {inch} inch', 'wheels', [(ty, 'rubber', 40)], 'A low-noise tyre with four wide water channels.', 'Grips the road and absorbs small bumps.',
                             'Silica rubber compound with an acoustic foam liner', {'Outer diameter': '747 mm', 'Width': '258 mm'}, pivot=(0, 0, 0)))
    disc, cal = W.brake()
    a = np.linspace(0, 2 * np.pi, 13)[:-1]
    bell = revolve([(.0, .052), (.060, .052), (.072, .046), (.078, .031), (.078, .016)], 48)
    out.append(Component('brake_disc', 'Brake disc', 'brakes', [(disc, 'disc', 30), (bell, 'alu_machined', 30)], 'A large ventilated disc with an aluminium centre.', 'Turns motion into heat to slow the car.', 'Carbon-ceramic ring on an aluminium bell',
                         {'Diameter': '404 mm'}, pivot=(0, 0, 0)))
    c = cal.P.mean(0); n = unit(c * [1, 0, 1])
    r = np.cross([0, 1., 0], n)
    txt = lettering('MATHUR', .019, (c * [1, 0, 1]) + [0, .0592, 0], (0, 1, .0001), 1.3, .0010)
    out.append(Component('brake_caliper', 'Brake caliper', 'brakes', [(cal, 'caliper', 40)], 'A fixed multi-piston caliper.', 'Presses the pads against the disc.', 'Painted forged aluminium', {'Pistons': '6 front, 4 rear'}, pivot=(0, 0, 0)))
    return out
