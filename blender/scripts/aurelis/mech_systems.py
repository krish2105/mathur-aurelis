"""Cooling, electrics, underbody panels and heat shields (car coordinates)."""
from .mech_parts import *
from .surface import smoothstep as ss


def slats(x0, x1, y0, y1, zs, t):
    """Horizontal tubes of a heat exchanger: top, front and underside of each only."""
    q = [np.array([(x0, y, z - t / 2), (x1, y, z - t / 2), (x1, y, z + t / 2), (x0, y, z + t / 2)]) for z in zs for y in (y0, y1)]
    F = [(8 * i + a, 8 * i + a + 1, 8 * i + a + 5, 8 * i + a + 4) for i in range(len(zs)) for a in range(3)]
    m = Mesh(np.concatenate(q), F); f = F[1]
    return m if (np.cross(m.P[f[1]] - m.P[f[0]], m.P[f[2]] - m.P[f[0]])[0] > 0) == (x1 > x0) else flipped(m)


def core(k, x0, x1, w, z0, z1, n, mat='alu_machined'):
    k.add('steel_dark', box(((x0 + x1) / 2, 0, (z0 + z1) / 2), (x1 - x0, 2 * w, z1 - z0)))
    zs = np.linspace(z0 + .008, z1 - .008, n)
    k.add(mat, slats(x1 - .001, x1 + .004, -w, w, zs, (z1 - z0) / n * .55))


def spigot(p, d, r):
    return turn([(r * 1.3, 0), (r * 1.3, .006), (r, .008), (r, .024), (r * 1.14, .025), (r * 1.14, .030), (r * .75, .030)], p, d, 14)


def radiator():
    k = Kit(); core(k, 2.186, 2.220, .352, .268, .722, 20)
    k.add('steel_dark', slats(2.187, 2.182, -.352, .352, np.linspace(.29, .70, 6), .010))
    for s in (-1, 1):                                                      # ribbed side tanks
        k.add('plastic_dark', skin([np.array([(2.203 + a * w, y, .495 + b * h) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) for y, w, h in ((s * .350, .026, .236), (s * .366, .026, .236), (s * .372, .022, .230), (s * .402, .019, .222), (s * .410, .013, .214))]), a=30)
        k.add('plastic_dark', *[box((2.203, s * .386, z), (.052, .034, .005)) for z in np.linspace(.300, .690, 7)])
        for z in (.268, .722): k.add('rubber', turn([(0, -.012), (.013, -.012), (.013, .012), (0, .012)], (2.203, s * .300, z + (.016 if z > .5 else -.016)), Z, 10))
    k.add('structure_alu', box((2.203, 0, .727), (.046, .704, .010), .002), box((2.203, 0, .263), (.046, .704, .010), .002))
    k.add('plastic_dark', spigot((2.182, -.385, .520), -X, .0165), spigot((2.182, .385, .330), -X, .0165), spigot((2.182, .385, .660), -X, .007))
    k.add('steel_bright', turn([(0, 0), (.007, 0), (.007, .010), (0, .010)], (2.182, .390, .285), -X, 6))
    return k


def cooling_fans():
    k = Kit(); yc, zc, R = .178, .495, .166
    fn = lambda u, v: np.stack([2.166 - .012 * ss(R + .030, R + .010, np.hypot(u - yc, v - zc)), u, v], -1)
    P = Press(fn, ticks(0, .362, step=.052), ticks(.270, .720, step=.050))
    m = P.cut(every(rect(-.2, .360, .272, .718, .030), hole(yc, zc, R)), levels=1, hem=None)
    m = m.whole(); k.add('plastic_dark', m if m.N[0, 0] < 0 else flipped(m))
    side = Kit(); c = np.array([0, yc, zc])
    side.add('plastic_dark', turn([(R, 2.125), (R + .005, 2.123), (R + .006, 2.155)], c, X, 26), turn([(R - .002, 2.156), (R - .002, 2.124)], c, X, 26))
    side.add('steel_dark', turn([(0, 2.104), (.036, 2.104), (.042, 2.109), (.042, 2.132), (0, 2.132)], c, X, 18)); side.add('cover_black', turn([(.050, 2.134), (.054, 2.138), (.054, 2.160), (0, 2.160)], c, X, 18))
    for t in np.linspace(.3, 2 * np.pi + .3, 5)[:-1]:                      # motor struts
        e = np.array([0, np.cos(t), np.sin(t)]); side.add('plastic_dark', rib(c + e * .038 + X * 2.118, c + e * (R + .004) + X * 2.122, .010, .012, -X))
    for t in np.linspace(0, 2 * np.pi, 8)[:-1]:                            # swept blades
        rg = []
        for r, a, w, tw in ((.050, 0, .048, .85), (.105, .10, .060, .55), (.160, .28, .066, .38)):
            e = np.array([0, np.cos(t + a), np.sin(t + a)]); g = np.array([0, -np.sin(t + a), np.cos(t + a)])
            u = g * np.cos(tw) + X * np.sin(tw); n = np.cross(e, u); o = c + X * 2.147 + e * r
            rg.append(np.array([o - u * w / 2, o + n * .0035, o + u * w / 2, o - n * .0008]))
        side.add('cover_black', skin(rg), a=60)
    k.merge(side).merge(side.mirrored())
    k.add('plastic_dark', box((2.138, .0, .320), (.030, .090, .054), .004), box((2.120, .030, .320), (.014, .030, .020), .002)); k.add('hose_black', *[tube([(2.130, s * .036, .336), (2.116, s * .080, .400), (2.108, s * (yc - .030), .474)], .004, 5, .03, 40) for s in (-1, 1)])
    k.add('steel_dark', *[hexbolt((2.160, s * .345, z), -X, .007) for s in (-1, 1) for z in (.300, .690)])
    return k


def condenser():
    k = Kit(); core(k, 2.238, 2.250, .350, .275, .715, 18, 'structure_alu')
    k.add('structure_alu', *[rod((2.244, s * .356, .272), (2.244, s * .356, .718), .010, 10, .002) for s in (-1, 1)], rod((2.246, -.386, .320), (2.246, -.386, .640), .015, 12, .004))
    k.add('structure_alu', *[box((2.246, -.371, z), (.014, .030, .016), .002) for z in (.36, .60)], *[box((2.232, s * .345, z), (.026, .020, .014)) for s in (-1, 1) for z in (.31, .68)])
    k.add('alu_machined', tube([(2.244, .366, .640), (2.244, .424, .640), (2.150, .424, .610), (2.060, .420, .556), (1.940, .405, .556), (1.860, .330, .500)], .008, 7, .03), tube([(2.244, .366, .350), (2.244, .424, .350), (2.150, .424, .300), (1.990, .398, .300), (1.930, .320, .330)], .006, 6, .03))
    return k


def charge_radiator():
    k = Kit(); core(k, 2.272, 2.294, .330, .330, .705, 18)
    for s in (-1, 1): k.add('alu_cast', bar([(2.283, s * .341, .322), (2.283, s * .341, .712)], crect(.026, .032, .006), X, R=0), *[box((2.262, s * .336, z), (.026, .020, .014)) for z in (.36, .67)])
    k.add('alu_machined', spigot((2.283, .341, .710), Z, .0095), spigot((2.283, -.341, .710), Z, .0095)); k.add('structure_alu', box((2.283, 0, .708), (.028, .660, .006)), box((2.283, 0, .327), (.028, .660, .006)))
    return k


def front_carrier():
    """Moulded frame that ties the cooling pack to the crash rails and carries the bonnet lock."""
    k = Kit(); h = Kit()
    k.add('plastic_dark', bar([(2.120, -.668, .690), (2.185, -.560, .752), (2.205, -.450, .752), (2.205, -.265, .752), (2.205, -.205, .796), (2.205, .205, .796), (2.205, .265, .752), (2.205, .450, .752), (2.185, .560, .752), (2.120, .668, .690)], [(-.036, -.014), (.036, -.014), (.036, -.006), (.012, .012), (-.012, .012), (-.036, -.006)], Z, R=.030, deg=25), a=40)
    k.add('plastic_dark', *[rib((2.176, y, .790), (2.234, y, .790), .014, .005) for y in (-.18, -.12, .12, .18)], bar([(2.205, -.445, .238), (2.205, .445, .238)], crect(.056, .030, .007), Z, R=0))
    h.add('plastic_dark', bar([(2.170, .455, .240), (2.170, .455, .425)], crect(.040, .034, .006), X, R=0), bar([(2.165, .470, .536), (2.170, .470, .744)], crect(.036, .032, .006), X, R=0))
    h.add('steel_dark', *bolts([(2.205, .150, .8085), (2.200, .490, .7645)], Z, .008)); k.merge(h).merge(h.mirrored())
    k.add('steel_dark', box((2.196, 0, .820), (.050, .086, .030), .004), *bolts([(2.196, s * .034, .835) for s in (-1, 1)], Z, .006)); k.add('steel_bright', tube([(2.208, -.016, .830), (2.208, -.016, .856), (2.208, .016, .856), (2.208, .016, .830)], .004, 6, .008))
    return k


def coolant_tank():
    k = Kit(); c = np.array([1.350, .464, .765])
    at = lambda z, g, x=0.: np.column_stack([rbox(.158 - 2 * g, .084 - 2 * g, .018, 2) + c[:2] + [x, 0], np.full(12, c[2] + z)])
    k.add('body_inner', skin([at(-.060, .010), at(-.052, .002), at(-.003, 0), at(0, -.004), at(.003, 0), at(.044, .002), at(.056, .014)]), a=50)
    k.add('body_inner', *[rib(c + [x, .0415, -.045], c + [x, .0415, .038], .004, .004, Y) for x in (-.050, -.017, .017, .050)], *[rib(c + [x, -.0415, -.045], c + [x, -.0415, .038], .004, .004, -Y) for x in (-.050, -.017, .017, .050)])
    k.add('plastic_dark', turn([(.024, .050), (.026, .058), (.026, .074), (.022, .078), (0, .078)], c + [.028, 0, 0], Z, 16), *[rib(c + [.028 - .020, y, .078], c + [.028 + .020, y, .078], .005, .006) for y in (-.007, .007)])
    k.add('body_inner', spigot(c + [-.055, 0, .052], Z, .006), spigot(c + [-.040, 0, -.060], -Z, .010)); k.add('plastic_dark', box(c + [.040, 0, -.066], (.024, .030, .012), .002))
    k.add('steel_dark', bar([c + [.066, .030, -.056], c + [.066, -.010, -.110], (1.416, .457, .537)], crect(.028, .004, .001), X, R=.02), bar([c + [-.066, .030, -.056], c + [-.066, -.010, -.110], (1.284, .457, .537)], crect(.028, .004, .001), X, R=.02), *bolts([(1.416, .457, .538), (1.284, .457, .538)], Z, .007))
    return k


def coolant_hoses():
    k = Kit()
    def hose(pts, r, R=.045, seg=12, ends=True):
        k.add('hose_black', tube(pts, r, seg, R, 30), a=50)
        P = [np.asarray(p, float) for p in pts]
        if ends:
            for a, b in ((P[0], P[1]), (P[-1], P[-2])): k.add('steel_bright', *clamp(a + unit(b - a) * .012, b - a, r, .008))
    o = ep(.2695, 0, .190)
    hose([o + [0, -.048, 0], o + [0, -.105, .002], (1.800, -.180, .600), (1.930, -.360, .525), (2.060, -.385, .520), (2.170, -.385, .520)], .0195)
    hose([o + [0, .048, 0], o + [0, .105, .002], (1.800, .170, .575), (1.900, .240, .420), (2.030, .380, .332), (2.170, .385, .330)], .0195)
    hose([(1.310, .464, .682), (1.310, .464, .600), (1.340, .472, .553), (2.105, .472, .553), (2.125, .440, .642), (2.140, .385, .660), (2.170, .385, .660)], .0085, .030, 8)
    hose([(1.295, .464, .840), (1.295, .464, .862), (1.345, .488, .866), (1.454, .486, .800), (1.456, .484, .600), (1.492, .476, .557)], .0060, .030, 6, False)
    e, d = ep(.474, .050, .306), ep(.474, -.050, .270)                     # low-temperature circuit for the charge air
    hose([e - X * .004, e + X * .050, (2.060, .120, .764), (2.200, .150, .764), (2.262, .220, .750), (2.283, .341, .750), (2.283, .341, .734)], .0115, .030, 8)
    hose([d - X * .004, d + X * .060, (2.040, -.120, .764), (2.200, -.150, .764), (2.262, -.220, .750), (2.283, -.341, .750), (2.283, -.341, .734)], .0115, .030, 8)
    k.add('plastic_dark', turn([(0, -.030), (.022, -.030), (.024, -.026), (.024, .020), (.018, .030), (0, .030)], (2.010, .085, .755), unit((.8, .55, 0)), 14), box((2.010, .085, .782), (.020, .018, .014), .002))   # auxiliary pump
    k.add('steel_dark', box((1.900, .472, .5415), (.016, .030, .012)), box((1.600, .472, .5415), (.016, .030, .012)))
    return k


# ------------------------------------------------------------------ electrics
def battery_case(k, c, size, ribs, mat):
    (w, d, h) = size
    at = lambda z, g: np.column_stack([rbox(w - 2 * g, d - 2 * g, .010, 1) + c[:2], np.full(8, c[2] + z)])
    k.add(mat, skin([at(-h / 2, .004), at(h * .26, 0), at(h * .27, -.003), at(h * .33, -.003), at(h * .34, 0), at(h / 2 - .003, 0), at(h / 2, .003)]), a=30)
    k.add(mat, *[rib(c + [w * t, s * d / 2, -h * .44], c + [w * t, s * d / 2, h * .22], .003, .005, (0, s, 0)) for t in np.linspace(-.40, .40, ribs) for s in (-1, 1)])


def battery_48v():
    k = Kit(); c = np.array([-2.025, .150, .2560]); battery_case(k, c, (.262, .218, .118), 6, 'cover_black')
    k.add('alu_cast', *[box(c + [0, y, .0605], (.216, .004, .007)) for y in np.linspace(-.085, .085, 11)])
    k.add('hv_orange', box(c + [.139, -.052, .020], (.026, .056, .034), .004), box(c + [.120, .070, .060], (.030, .024, .008)))
    k.add('steel_dark', *bolts([c + [a * .118, b * .096, .058] for a in (-1, 1) for b in (-1, 1)], Z, .006)); k.add('steel_bright', *[box(c + [a * .134, 0 if a < 0 else .062, -.044], (.012, .050, .016), .002) for a in (-1, 1)])
    return k


def battery_12v():
    k = Kit(); c = np.array([-2.025, -.172, .2540]); battery_case(k, c, (.250, .168, .112), 5, 'plastic_dark')
    for x, m in ((-.090, 'light_tail'), (.090, 'plastic_dark')): k.add('steel_bright', turn([(.010, 0), (.0085, .010), (0, .010)], c + [x, -.058, .055], Z, 10), box(c + [x, -.040, .060], (.022, .030, .008), .001))
    k.add('rubber', box(c + [0, .030, .058], (.170, .050, .004)), rod(c + [-.060, .066, .058], c + [.060, .066, .058], .005, 6)); k.add('steel_dark', bar([c + [0, -.092, -.040], c + [0, -.088, .058], c + [0, .088, .058], c + [0, .092, -.040]], crect(.024, .003, .0008), X, R=.008), hexbolt(c + [0, .0, .059], Z, .007))
    k.add('body_inner', flat(oval(.090, .036, 8, 8), [tuple(range(8))], c + [-.02, -.020, .0563], Y, -X))
    return k


def dc_dc():
    k = Kit(); c = np.array([-2.010, -.022, .235])
    k.add('alu_cast', box(c, (.200, .100, .060), .005), *[box(c + [0, y, .036], (.180, .0032, .016)) for y in np.linspace(-.040, .040, 9)]); k.add('steel_dark', *bolts([c + [a * .092, b * .042, .030] for a in (-1, 1) for b in (-1, 1)], Z, .005))
    k.add('hv_orange', box(c + [.108, .022, .004], (.022, .032, .026), .003)); k.add('plastic_dark', box(c + [.107, -.024, .004], (.018, .036, .022), .003))
    k.add('hv_orange', tube([c + [.119, .022, .004], c + [.128, .022, .010], c + [.140, .060, .024], c + [.140, .110, .040]], .006, 6, .015))
    return k


def power_box():
    k = Kit(); c = np.array([1.345, -.462, .735])
    at = lambda z, g: np.column_stack([rbox(.172 - 2 * g, .096 - 2 * g, .012, 2) + c[:2], np.full(12, c[2] + z)])
    k.add('plastic_dark', skin([at(-.040, .008), at(-.034, .002), at(.006, 0)], True, False), a=40); k.add('cover_black', skin([at(.004, -.003), at(.012, -.003), at(.034, .001), at(.042, .008)]), a=40)
    k.add('cover_black', *[rib(c + [x, -.034, .0415], c + [x, .034, .0415], .003, .005) for x in np.linspace(-.060, .060, 5)]); k.add('plastic_dark', *[box(c + [x, s * .052, .004], (.022, .008, .026), .002) for x in (-.050, .050) for s in (-1, 1)])
    k.add('hv_orange', box(c + [.096, .020, -.012], (.026, .030, .024), .003)); k.add('plastic_dark', *[box(c + [x, .0, -.050], (.036, .050, .022), .002) for x in (-.050, .0, .050)])
    k.add('steel_dark', *[bar([c + [x, -.020, -.040], (c[0] + x, -.474, .600), (c[0] + x, -.457, .537)], crect(.026, .004, .001), X, R=.02) for x in (-.072, .072)], *bolts([(c[0] + x, -.457, .538) for x in (-.072, .072)], Z, .007))
    return k


def ecu():
    k = Kit(); c = np.array([1.125, -.432, .790])
    k.add('alu_cast', box(c, (.130, .150, .026), .004), *[box(c + [0, y, .0165], (.112, .0035, .010)) for y in np.linspace(-.058, .058, 9)])
    k.add('plastic_dark', *[box(c + [.030, y, -.024], (.054, .058, .024), .003) for y in (-.036, .036)]); k.add('steel_dark', *bolts([c + [a * .058, b * .066, .013] for a in (-1, 1) for b in (-1, 1)], Z, .005))
    k.add('steel_dark', bar([c + [-.050, 0, -.013], c + [-.076, 0, -.016], (1.040, -.432, .735)], crect(.120, .004, .001), Z, R=.01), *[hexbolt((1.043, -.432 + a, .742), X, .007) for a in (-.045, .045)])
    return k


def washer_tank():
    k = Kit()
    at = lambda z, x0, x1, y0, y1: np.column_stack([rbox(x1 - x0, y1 - y0, .022, 2) + [(x0 + x1) / 2, (y0 + y1) / 2], np.full(12, z)])
    k.add('body_inner', skin([at(.280, 2.065, 2.180, -.655, -.545), at(.290, 2.050, 2.192, -.664, -.532), at(.400, 2.045, 2.195, -.668, -.528), at(.500, 2.045, 2.178, -.660, -.530), at(.522, 2.060, 2.150, -.645, -.548)]), a=50)
    k.add('body_inner', tube([(2.095, -.585, .515), (2.090, -.578, .600), (2.076, -.574, .700), (2.066, -.584, .800)], .015, 10, .05)); k.add('plastic_dark', turn([(.020, 0), (.023, .003), (.023, .016), (.016, .019), (0, .019)], (2.066, -.584, .798), Z, 14))
    k.add('steel_dark', turn([(0, 0), (.015, 0), (.015, .045), (0, .045)], (2.115, -.516, .300), Z, 12)); k.add('hose_black', tube([(2.115, -.516, .345), (2.115, -.510, .380), (2.020, -.505, .400), (1.850, -.505, .380)], .004, 5, .02)); k.add('steel_dark', box((2.120, -.514, .470), (.040, .036, .005)), hexbolt((2.120, -.500, .472), Z, .007))
    return k


def cables():
    k = Kit(); t = ep(.148, .318, .044)
    for i in (0, 1):
        d = .0165 * i
        pts = [(-1.873, .098 + d, .276), (-1.850, .098 + d, .300), (-1.740, .190 + d, .308), (-1.650, .286 + d, .310), (-1.500, .292 + d, .312), (-1.425, .330 + d, .330), (-1.395, .420 + d, .385), (-1.310, .500 + d, .385), (-1.255, .590 + d, .300), (-1.190, .622 + d, .218), (-1.060, .654 + d, .218),
               (.905, .654 + d, .226), (.985, .600 + d, .222), (1.080, .478 + d, .226), (1.240, .410 + d, .258), (1.400, .398 + d * .8, .300), (1.500, .392, .395 + d), (t[0], .362, t[2] + d - .006), (t[0], t[1], t[2] + d - .006)]
        k.add('hv_orange', tube(pts, .0070, 6, .040, 45), a=60)
    for x in (-.86, -.55, -.20, .15, .50, .84): k.add('plastic_dark', box((x, .662, .238), (.020, .046, .034)))
    k.add('hv_orange', tube([(-1.873, -.060, .262), (-1.862, -.080, .262), (-1.852, -.142, .256)], .0055, 6, .02))       # rear steering supply
    k.add('hv_orange', box((-1.868, .106, .272), (.016, .052, .030), .003))
    return k


def loom():
    k = Kit(); m = 'hose_black'
    run = lambda pts, r=.008, R=.035: k.add(m, tube(pts, r, 6, R, 40), a=60)
    trunk = [(1.150, -.396, .752), (1.078, -.360, .760), (1.060, -.300, .830), (1.052, -.100, .850), (1.052, .150, .850), (1.120, .200, .838), (1.138, .264, .820), (1.148, .292, .770), (1.165, .290, .724)]
    run(trunk, .0095); run([(1.052, -.240, .838), (1.090, -.250, .800), (1.165, -.272, .722)], .0075)
    run([(1.150, -.468, .752), (1.180, -.500, .720), (1.260, -.505, .705), (1.300, -.480, .690)], .0085)
    right = [(1.400, -.480, .690), (1.460, -.490, .700), (1.470, -.486, .700), (1.790, -.486, .700), (1.850, -.5055, .700), (1.900, -.5055, .700), (1.975, -.545, .705), (2.110, -.545, .736), (2.166, -.470, .738), (2.166, .470, .738), (2.166, .560, .730), (2.200, .600, .700)]
    run(right, .0085); run([(2.120, -.540, .736), (2.200, -.600, .700)], .0070)
    for p in ((2.206, .604, .694), (2.206, -.604, .694)): k.add('plastic_dark', box(p, (.030, .034, .026), .003))
    for p in ((1.167, .290, .718), (1.167, -.276, .718)): k.add('plastic_dark', box(p, (.024, .034, .022), .003))
    for p, d in (((1.056, -.200, .8415), Y), ((1.052, .040, .850), Y), ((1.560, -.486, .700), X), ((1.700, -.486, .700), X), ((2.166, -.200, .738), Y), ((2.166, .200, .738), Y)): k.add('plastic_dark', turn([(.0118, -.005), (.0118, .005)], p, d, 10))
    k.add('plastic_dark', *[box((1.043, y, .850), (.018, .020, .012)) for y in (-.12, .10)], *[box((1.63 + a, -.4985, .700), (.018, .010, .020)) for a in (-.07, .07)])
    return k


# ------------------------------------------------------------------ underbody
def undertray():
    k = Kit()
    def zf(x, y):
        z = np.interp(x, [1.02, 1.10, 2.05, 2.28], [.176, .160, .160, .196])
        for q in (.10, .28): z = z + .006 * (ss(q - .036, q - .022, y) - ss(q + .022, q + .036, y)) * (ss(1.11, 1.16, x) - ss(2.06, 2.11, x))
        return z
    fn = lambda u, v: np.stack([u, v, zf(u, v)], -1)
    P = Press(fn, ticks(1.02, 1.11, 1.16, 2.06, 2.11, 2.29, step=.18), np.array([0, .064, .078, .122, .136, .19, .244, .258, .302, .316, .44, .62]))
    arch = lambda A: np.maximum(.500 - A['v'], np.abs(A['u'] - 1.60) - .440)      # leave room for the lower arms
    m = P.cut(lambda A: np.maximum.reduce([rect(1.03, 2.275, -.7, .605, .05)(A), -arch(A), slot(1.50, 0, .070, .060)(A)]), levels=1, hem=None)
    k.add('plastic_dark', flipped(m.whole()))
    k.add('void', *[flat(oval(.024, .080, 10, 3), [tuple(range(10))], (x, s * .19, .1592), X, -Y) for x in (1.24, 1.30, 1.36) for s in (-1, 1)])      # drain slots
    side = Kit()
    prof = np.array([(.338, .262), (.352, .176), (.360, .170), (.440, .170), (.448, .164), (.500, .164), (.508, .170), (.600, .170), (.608, .164), (.660, .164), (.668, .170), (.735, .170), (.772, .196)])
    xs = np.array([.880, .860, -.420, -.440]); dz = np.array([.012, 0, 0, .012])
    V = np.stack([np.column_stack([np.full(13, x), prof + [0, 0]]) + [0, 0, 1] * np.array([[d]]) * (prof[:, 1:] < .2) for x, d in zip(xs, dz)])
    s = Mesh(V.reshape(-1, 3), [(i * 13 + j, i * 13 + j + 1, (i + 1) * 13 + j + 1, (i + 1) * 13 + j) for i in range(3) for j in range(12)])
    f = s.F[18]; s = s if np.cross(s.P[f[1]] - s.P[f[0]], s.P[f[2]] - s.P[f[0]])[2] < 0 else flipped(s); side.add('plastic_dark', s, a=50)
    side.add('steel_dark', *[turn([(.012, 0), (.010, .003), (0, .003)], (x, y, z), -Z, 8) for x, y, z in [(x, .700, .1698) for x in (.80, .45, .10, -.25, -.38)] + [(x, .400, .1698) for x in (.80, .20, -.38)] + [(1.075, .52, .1645), (1.150, .56, .1602), (2.18, .52, .180), (2.18, .20, .180), (1.075, .20, .1645), (1.60, .46, .1602)]])
    side.add('void', *[flat(np.array([(0, .010), (.110, .034), (.120, .034), (.120, -.034), (.110, -.034), (0, -.010)]) * [1, .8], [tuple(range(6))], (x, .554, .1634), -X, Y) for x in (.62, .02)])      # cooling ducts
    return k.merge(side).merge(side.mirrored())


def shields():
    k = Kit(); h = Kit()
    def sheet(line, xs, amp=.0022):
        """Corrugated foil that follows a (y, z) line along x."""
        q = np.asarray(line, float); n = len(q)
        V = np.concatenate([np.column_stack([np.full(n, x), q + [0, amp * (-1) ** i]]) for i, x in enumerate(xs)])
        return Mesh(V, [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(xs) - 1) for j in range(n - 1)])
    t = np.radians(np.linspace(205, -5, 8))
    h.add('structure_alu', sheet(np.stack([.244 + .046 * np.cos(t), .2115 + .046 * np.sin(t)], -1), np.linspace(.758, .540, 9)), a=60)
    h.add('structure_alu', sheet([(.150, .164), (.150, .330), (.140, .345)], np.linspace(-1.050, -1.355, 9), .0015), a=60)
    h.add('steel_dark', *bolts([(x, .244, .2585) for x in (.72, .57)], Z, .006), *bolts([(x, .1495, .300) for x in (-1.10, -1.30)], -Y, .006))
    k.merge(h).merge(h.mirrored())
    k.add('structure_alu', sheet([(-.212, .254), (-.190, .2645), (-.060, .2645), (0, .2665), (.060, .2645), (.190, .2645), (.212, .254)], np.linspace(-.170, -.800, 19)), a=60)
    k.add('steel_dark', *bolts([(x, s * .170, .2640) for x in (-.24, -.72) for s in (-1, 1)], -Z, .006))
    return k


def components():
    FACET['error'] = .0021
    out = []
    E = lambda id, name, kit, ex, *a, **k: out.append(part(id, name, 'electrical', kit, ex, *a, **k))
    C = lambda id, name, kit, ex, *a, **k: out.append(part(id, name, 'chassis', kit, ex, *a, **k))
    E('radiator', 'Engine radiator', radiator(), (.86, 0, .10), 'The main radiator behind the grille, with ribbed polymer tanks at each side.', 'Passes heat from the engine coolant to the air flowing through the grille.', 'Aluminium core, polymer side tanks', {'Position': 'Behind the condenser', 'Flow': 'Side to side'}, illustrative=True)
    E('cooling_fans', 'Twin cooling fans', cooling_fans(), (.66, 0, .22), 'Two electric fans in one shroud on the engine side of the radiator.', 'Pull air through the cooling pack at low speed and after the engine is switched off.', 'Glass-filled polymer blades and shroud', {'Fans': '2, stepless speed', 'Blades': '7 per fan'})
    E('ac_condenser', 'Air-conditioning condenser', condenser(), (1.02, 0, .06), 'A thin heat exchanger in front of the radiator, with a dryer bottle at its side.', 'Cools the refrigerant so the air conditioning can remove heat from the cabin.', 'Brazed aluminium', {'Position': 'Between charge radiator and engine radiator'}, illustrative=True)
    E('charge_radiator', 'Low-temperature charge radiator', charge_radiator(), (1.18, 0, .02), 'The front-most heat exchanger, first in line for fresh air from the grille.', 'Cools the separate water circuit that chills the compressed intake air.', 'Brazed aluminium', {'Circuit': 'Low-temperature, own electric pump'}, illustrative=True)
    E('front_end_carrier', 'Front-end carrier', front_carrier(), (.94, 0, .40), 'A moulded frame across the nose that holds the cooling pack and the bonnet lock.', 'Joins the front rails and keeps the radiators, lamps and bonnet lock in line.', 'Glass-filled polymer', {'Carries': 'Cooling pack, bonnet lock'})
    E('coolant_expansion_tank', 'Coolant expansion tank', coolant_tank(), (.05, .36, .74), 'The translucent coolant bottle on the left of the engine bay, with a pressure cap.', 'Gives the coolant room to expand and shows its level.', 'Polypropylene', {'Cap': 'Pressure relief'})
    E('coolant_hoses', 'Coolant hoses', coolant_hoses(), (.40, 0, .50), 'The hoses that link the engine, radiators, expansion tank and charge cooler, with a small electric pump.', 'Carry coolant round the main and low-temperature circuits.', 'Reinforced rubber with stainless steel clamps', {'Circuits': '2, main and low-temperature'})
    E('battery_48v', '48-volt battery', battery_48v(), (-.34, .16, .30), 'A compact lithium-ion battery in a well under the boot floor.', 'Stores recovered braking energy and feeds the starter generator, rear steering and suspension.', 'Lithium-ion cells in a sealed housing with an aluminium lid', {'Nominal voltage': '48 V', 'Energy': '1.0 kWh (concept figure)', 'Position': 'Under the boot floor'}, illustrative=True)
    E('battery_12v', '12-volt battery', battery_12v(), (-.34, -.16, .30), 'The conventional battery for lamps, locks and control units, held by a steel strap.', 'Powers everyday electronics and keeps the car awake when parked.', 'Absorbent glass mat lead battery in a polymer case', {'Nominal voltage': '12 V', 'Position': 'Under the boot floor'})
    E('dc_dc_converter', 'DC-DC converter', dc_dc(), (-.34, 0, .16), 'A finned electronic unit between the two batteries.', 'Steps 48 volts down to 12 volts so the car needs no separate alternator.', 'Cast aluminium housing', {'Conversion': '48 V to 12 V'}, illustrative=True)
    E('power_distribution_box', 'Power distribution box', power_box(), (.05, -.36, .74), 'The fuse and relay box on the right of the engine bay.', 'Shares electrical power between circuits and protects each one with a fuse.', 'Polymer case with copper busbars', {'Access': 'Clip-on lid'})
    E('cables_48v', '48-volt cables', cables(), (0, .22, -.30), 'A pair of orange cables that run along the left of the floor from the battery to the starter generator.', 'Carry power in both directions between the 48-volt battery and the electric machine.', 'Copper conductors in orange insulation', {'Voltage': '48 V', 'Colour': 'Orange, for easy recognition'})
    E('wiring_loom', 'Engine bay wiring loom', loom(), (.10, 0, 1.12), 'The main cable bundle of the engine bay, running from the control unit to the engine and headlamps.', 'Carries signals and 12-volt power to sensors, ignition coils and lamps.', 'Copper wire in woven sleeve', {'Joins': 'Control unit, engine, headlamps'}, illustrative=True)
    E('engine_control_unit', 'Engine control unit', ecu(), (-.10, -.36, .86), 'The computer that runs the engine, in a finned aluminium case on the right of the firewall.', 'Reads the sensors and sets fuel, spark, boost and valve timing many times per second.', 'Cast aluminium housing, sealed connectors', {'Connectors': '2, sealed'})
    E('washer_tank', 'Washer fluid tank', washer_tank(), (.42, -.40, .06), 'The screen-wash bottle ahead of the right front wheel, with its filler neck and pump.', 'Supplies the windscreen washers.', 'Polyethylene', {'Volume': '4.5 litres (concept figure)'})
    C('underbody_panels', 'Underbody aero panels', undertray(), (0, 0, -.80), 'Smooth covers under the engine and the cabin floor, with ducts and drain slots.', 'Let air slip under the car with less drag and noise, and shield the parts above from stones.', 'Fibre-reinforced polymer', {'Panels': '3', 'Fixing': 'Quarter-turn screws'})
    C('heat_shields', 'Exhaust heat shields', shields(), (0, 0, -.52), 'Thin corrugated aluminium sheets between the exhaust, the floor and the fuel tank.', 'Reflect heat back to the exhaust and keep the floor and tank cool.', 'Embossed aluminium foil', {'Position': 'Above the pipes and beside the tank'})
    return out
