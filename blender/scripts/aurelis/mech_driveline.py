"""Gearbox, transfer case, shafts, differentials, fuel tank and the whole exhaust (car coordinates)."""
from .mech_parts import *

ROOF = .425                                        # highest point the gearbox may reach under the tunnel


def whole(half):
    """Mirror a top-to-bottom half outline whose ends lie on the centreline."""
    h = np.asarray(half, float)
    return np.concatenate([h, (h * [-1, 1])[-2:0:-1]])


def round_half(up, dn, w=None):
    t = np.radians(np.linspace(90, -90, 11)); w = w or up
    return np.stack([np.cos(t) * w, np.where(np.sin(t) > 0, up, dn) * np.sin(t)], -1)


def case_half(x, wl, b, wu=.083):
    """Gearbox half section in engine coordinates: slim in the tunnel, wide below the floor."""
    lz = lambda z: ei(CRANK[0] + x, 0, z)[2]
    t, zf = lz(ROOF), lz(.270)
    return np.array([(0, t), (.044, t), (.070, t - .016), (wu, t - .046), (wu + .001, zf + .012), (wu + .014, zf - .002),
                     (wl - .006, zf - .008), (wl, zf - .020), (wl, b + .024), (wl - .026, b), (0, b)])


def transmission():
    k = Kit()
    at = lambda x, h: np.column_stack([np.full(20, x), whole(h)])
    k.add('alu_cast', skin([at(-.2372, round_half(.166, .152)), at(-.2520, round_half(.166, .152)), at(-.2522, round_half(.155, .143)), at(-.300, round_half(.150, .143)),
                            at(-.345, round_half(.132, .142, .143)), at(-.383, round_half(.094, .142, .134)), at(-.412, case_half(-.412, .130, -.142)), at(-.500, case_half(-.500, .126, -.142)),
                            at(-.700, case_half(-.700, .124, -.136)), at(-.880, case_half(-.880, .110, -.120)), at(-.905, case_half(-.905, .108, -.118))]), a=40)
    for i, t in enumerate(np.linspace(0, 2 * np.pi, 13)[:-1] + .26):       # bell-housing screws and webs
        e = np.array([0, np.cos(t), np.sin(t)]); r = .160 if e[2] > -.2 else .149
        k.add('steel_dark', hexbolt(np.array([-.2522, 0, 0]) + e * r, -X, .0085))
        if e[2] > -.7 and i % 2 == 0:
            k.add('alu_cast', rib(np.array([-.253, 0, 0]) + e * .148, np.array([-.350, 0, 0]) + e * np.array([0, .140, .128]), .012, .008, e, .003))
    for x in (-.440, -.540, -.640, -.740, -.840):            # case ribs
        h = case_half(x, .126 - .02 * max(0, (-x - .62) / .28), -.140 + .02 * max(0, (-x - .62) / .28))
        h = np.array([h[0], *(h[1:-1] + unit(h[1:-1] - [0, h[1:-1, 1].mean()]) * .0055), h[-1]]); h[:, 1] = np.minimum(h[:, 1], h[0, 1] + .003)
        k.add('alu_cast', slab(whole(h), .0065, (x, 0, 0), Y, Z))
    side = Kit()
    for z0, z1 in ((.022, .038), (-.040, -.020)):
        side.add('alu_cast', rib((-.415, .0835, z0), (-.900, .0835, z1), .007, .007, Y))
    side.add('alu_cast', turn([(.012, 0), (.012, .016), (0, .016)], (-.875, .102, -.100), Y, 8))
    k.merge(side).merge(side.mirrored())
    p0, p1 = np.array([-.465, 0, -.1425]), np.array([-.865, 0, -.1235]); d = unit(p1 - p0); n = unit(np.cross(d, Y)); n = n if n[2] < 0 else -n
    L = np.linalg.norm(p1 - p0); o = (p0 + p1) / 2
    k.add('alu_cast', slab(rbox(L, .232, .025, 2), .008, o - n * .002, d, np.cross(n, d), .001))
    k.add('plastic_dark', slab(rbox(L - .010, .222, .025, 2), .022, o + n * .006, d, np.cross(n, d), .005))
    c = np.cross(n, d)
    k.add('plastic_dark', *[rib(o + d * (a - .15) + n * .027 + c * -.085, o + d * (a - .15) + n * .027 + c * .085, .004, .006, n) for a in np.linspace(0, .30, 6)])
    k.add('steel_dark', *[hexbolt(o + d * a * L * .46 + c * b * .1085 + n * .0135, n, .0052) for a in np.linspace(-1, 1, 5) for b in (-1, 1)])
    k.add('steel_bright', hexbolt(o + d * .17 + n * .027, n, .009))
    # control unit plug, selector actuator and oil cooler ports on the sides
    k.add('plastic_dark', turn([(.024, 0), (.024, .012), (.020, .014), (.020, .030), (0, .030)], (-.560, -.120, -.112), -Y, 14))
    k.add('steel_bright', *clamp((-.560, -.142, -.112), Y, .020, .006))
    k.add('plastic_dark', box((-.700, -.128, -.110), (.075, .022, .040), .004)); k.add('steel_dark', *bolts([(-.700 + a, -.139, -.110) for a in (-.030, .030)], -Y, .005))
    k.add('steel_bright', *[tube([(x, -.100, z), (x, -.150, z), (x + .030, -.158, z), (-.385, -.158, z + .010)], .0065, 8, .016) for x, z in ((-.470, -.100), (-.450, -.122))])
    k.add('steel_bright', *[hexbolt((x, -.128, z), -Y, .011) for x, z in ((-.470, -.100), (-.450, -.122))])
    return k.map(eng)


FP = np.array([.170, 0])                           # front propshaft offset (y)
RD_X = -1.514                                      # rear differential centre, just ahead of the axle line so the boot wall clears it


def transfer_case():
    k = Kit(); x0, x1 = -.9065, -.985
    f = ei(.50, FP[0], .238); q = np.array([f[1], f[2]]); t = np.radians
    big = [(.081 * np.cos(a), .081 * np.sin(a)) for a in t(np.linspace(5, 246, 12))]
    small = [(q[0] + .037 * np.cos(a), q[1] + .037 * np.sin(a)) for a in t(np.linspace(246, 445, 9))]
    o = np.array(big + small + [(q[0] - .052, q[1] + .034), (q[0] - .068, q[1] + .062)])      # waisted so it clears the tunnel wall
    k.add('alu_cast', slab(o, .034, (x1 + .044, 0, 0), Y, Z, .002), slab(inset(ccw(o), .006), .046, (x1, 0, 0), Y, Z, .010, both=False), a=40)
    k.add('steel_dark', *[hexbolt((x1 + .044, *p), -X, .0055) for p in inset(ccw(o), .002)[::2]])
    k.add('alu_cast', *[rib((x1, *(q * .15 + s * np.array([.02, .03]))), (x1, *(q * .95 + s * np.array([.012, .02]))), .008, .007, -X) for s in (-1, 0, 1)])
    k.add('alu_cast', turn([(.066, 0), (.060, .012), (.047, .030), (.042, .062), (.038, .066), (0, .066)], (x1 + .002, 0, 0), -X, 20))
    k.add('alu_cast', *[rib((x1 - .002, .058 * np.cos(a), .058 * np.sin(a)), (x1 - .058, .041 * np.cos(a), .041 * np.sin(a)), .010, .006, (-.3, np.cos(a), np.sin(a)), .003) for a in t(np.arange(0, 360, 45))])
    k.add('steel_dark', turn([(.022, 0), (.022, .012), (.046, .014), (.046, .022), (.020, .022), (0, .022)], (x1 - .064, 0, 0), -X, 18))
    k.add('alu_cast', turn([(.034, 0), (.032, .012), (.028, .024), (0, .024)], (x1 + .078, *q), X, 16))
    k.add('steel_dark', turn([(.016, 0), (.016, .010), (.032, .012), (.032, .020), (0, .020)], (x1 + .100, *q), X, 16))
    k.add('plastic_dark', turn([(.026, 0), (.028, .003), (.028, .050), (.024, .055), (0, .055)], (x1 + .008, -.080, -.040), -X, 14)); k.add('plastic_dark', box((x1 - .030, -.100, -.052), (.030, .016, .020), .002))
    k.add('steel_bright', hexbolt((x1 + .06, q[0] - .01, q[1] - .036), -Z, .009))
    return k.map(eng)


def shaft(p0, p1, r, seg=14): return rod(p0, p1, r, seg)


def cross_joint(p, d, r):
    """Universal joint: two yokes and a cross."""
    a, b, n = basis(d); p = np.asarray(p, float); out = []
    for s, u, v in ((-1, a, b), (1, b, a)):
        out += [box(p + n * s * r * .55 + u * e * r * .78, (r * .34, r * .85, r * 1.5), .0, u, v) for e in (-1, 1)]
        out.append(turn([(r * .5, 0), (r * .92, r * .15), (r * .92, r * .45), (0, r * .45)], p + n * s * r * 1.15, n * s, 12))
    return out, [rod(p - u * r * .98, p + u * r * .98, r * .20, 8) for u in (a, b)]


def front_driveshaft():
    k = Kit(); a, b = ep(*(np.array([-.985 + .121, *ei(.50, FP[0], .238)[1:]]))), np.array([1.462, FP[0], .287])
    d = unit(b - a)
    k.add('alu_machined', turn([(0, 0), (.032, 0), (.032, .008), (.024, .012), (.024, .036), (.0185, .044)], a, d, 14), turn([(0, 0), (.032, 0), (.032, .008), (.024, .012), (.024, .036), (.0185, .044)], b, -d, 14))
    k.add('steel_dark', shaft(a + d * .040, b - d * .040, .0185, 12))
    k.add('hose_black', bellows(a + d * .036, a + d * .075, .026, .020, 3, 12))
    k.add('steel_bright', *bolts([a + d * .008 + basis(d)[0] * .026 * np.cos(t) + basis(d)[1] * .026 * np.sin(t) for t in np.linspace(0, 2 * np.pi, 5)[:-1]], d, .0045))
    k.add('steel_bright', box((a + b) / 2 + Z * .0185, (.022, .012, .003), 0, d))
    return k


def front_differential():
    k = Kit(); c = np.array([1.600, 0, .295])
    k.add('alu_cast', turn([(.040, .152), (.058, .156), (.058, .170), (.064, .172), (.064, .192), (.060, .196), (.052, .222), (.036, .238), (.030, .252), (.020, .252)], c, Y, 20))
    k.add('steel_dark', *bolts([c + [.0615 * np.cos(t), .192, .0615 * np.sin(t)] for t in np.linspace(0, 2 * np.pi, 9)[:-1]], Y, .005))
    d = unit(np.array([1.475, FP[0], .2875]) - (c + [0, FP[0], -.004]))
    k.add('alu_cast', turn([(.050, .020), (.046, .060), (.034, .098), (.030, .112), (.018, .112)], c + [0, FP[0], -.004], d, 16))
    k.add('alu_cast', *[rib(c + np.array([-.048, FP[0], s * .036]), c + np.array([-.108, FP[0], s * .026]), .008, .006, (0, 0, s), .004) for s in (-1, 1)], *[rib(c + [np.cos(t) * .050, .222, np.sin(t) * .050], c + [np.cos(t) * .034, .246, np.sin(t) * .034], .007, .005, (np.cos(t), .4, np.sin(t))) for t in np.linspace(.4, 2 * np.pi + .4, 7)[:-1]])
    k.add('steel_dark', turn([(.018, 0), (.030, .002), (.030, .010), (0, .010)], c + np.array([0, FP[0], -.004]) + d * .112, d, 14))
    k.add('steel_bright', hexbolt(c + [.02, .20, -.060], -Z, .008))
    return k


def rear_driveshaft():
    k = Kit(); a, b = ep(-.985 - .0865, 0, 0), np.array([RD_X + .148, 0, .360]); m = np.array([-.590, 0, .3445])
    d, e = unit(m - a), unit(b - m)
    k.add('rubber', turn([(.020, 0), (.052, 0), (.054, .004), (.054, .022), (.052, .026), (.020, .026)], a, d, 18))      # flexible disc coupling
    A, B, _ = basis(d)
    k.add('steel_bright', *[hexbolt(a + d * .026 + A * .040 * np.cos(t) + B * .040 * np.sin(t), d, .0075) for t in np.linspace(0, 2 * np.pi, 7)[:-1]])
    k.add('alu_machined', turn([(0, .024), (.050, .026), (.050, .034), (.034, .040), (.032, .060)], a, d, 18))
    k.add('steel_dark', rod(a + d * .058, m - d * .075, .032, 18), turn([(.034, -.012), (.0355, 0), (.034, .012)], a + d * .075, d, 18), turn([(.034, -.012), (.0355, 0), (.034, .012)], m - d * .090, d, 18))
    k.add('hose_black', bellows(m - d * .075, m - d * .025, .034, .024, 4, 14))
    k.add('alu_cast', turn([(.030, -.014), (.050, -.014), (.053, -.011), (.053, .011), (.050, .014), (.030, .014)], m, d, 20)); k.add('rubber', turn([(.020, -.0145), (.043, -.0145), (.043, .0145), (.020, .0145)], m, d, 18))
    for s in (-1, 1):                                                      # centre bearing bracket up to the floor
        k.add('alu_cast', rib(m + [0, s * .048, -.010], m + [0, s * .125, -.066], .010, .030, (0, 0, 1)), box((m[0], s * .134, .2745), (.050, .034, .010), .002)); k.add('steel_dark', hexbolt((m[0], s * .138, .2695), -Z, .008, True))
    k.add('steel_dark', rod(m + e * .018, b - e * .115, .032, 18), turn([(.034, -.012), (.0355, 0), (.034, .012)], m + e * .040, e, 18), turn([(.034, -.012), (.0355, 0), (.034, .012)], b - e * .125, e, 18))
    yk, cr = cross_joint(b - e * .066, e, .036); k.add('alu_machined', yk); k.add('steel_bright', cr)
    k.add('alu_machined', turn([(0, -.050), (.030, -.050), (.032, -.014), (.050, -.012), (.050, 0), (0, 0)], b, e, 18)); k.add('steel_bright', *[hexbolt(b - e * .012 + A * .042 * np.cos(t) + B * .042 * np.sin(t), -e, .0062) for t in np.linspace(.3, 2 * np.pi + .3, 7)[:-1]])
    k.add('steel_bright', box(m + e * .30 + Z * .032, (.030, .014, .004), 0, e), box(a + d * .35 - Z * .032, (.026, .014, .004), 0, d))      # balance weights
    return k


def rear_differential():
    k = Kit(); c = np.array([RD_X, 0, .360])
    k.add('alu_cast', turn([(.028, -.112), (.040, -.110), (.046, -.086), (.074, -.060), (.080, -.036), (.080, .036), (.074, .060), (.046, .086), (.040, .110), (.028, .112)], c, Y, 22))
    k.add('alu_cast', turn([(.076, .020), (.068, .062), (.050, .104), (.043, .128), (.030, .132)], c, X, 18))
    k.add('steel_dark', turn([(.024, .130), (.026, .138), (.050, .140), (.050, .148), (0, .148)], c, X, 18))
    o = np.array([(-.062, -.066), (.062, -.066), (.078, -.030), (.078, .036), (.052, .074), (-.052, .074), (-.078, .036), (-.078, -.030)])
    k.add('alu_cast', slab(o[::-1] * [-1, 1], .028, c + [-.034, 0, 0], -Y, Z, .010, both=False))
    k.add('steel_dark', *[hexbolt(c + [-.034, -p[0] * 1.06, p[1] * 1.06], -X, .0055) for p in inset(ccw(o), .001)])
    k.add('alu_cast', *[rib(c + [-.0615, y, -.048], c + [-.0615, y, .052], .006, .005, -X) for y in np.linspace(-.045, .045, 6)])      # cooling fins
    side = Kit()
    side.add('alu_cast', *[rib(c + [.040 * np.cos(t), .050, .066 * np.sin(t)], c + [.030 * np.cos(t), .100, .036 * np.sin(t)], .012, .007, (np.cos(t), .5, np.sin(t)), .004) for t in np.radians([20, 70, 110, 160, 230, 310])])
    # arms and rubber bushes that hang the case in the subframe
    side.add('alu_cast', bar([(-1.560, .040, .322), (-1.640, .076, .300), (-1.705, .106, .294)], crect(.036, .034, .008), Z, R=.08, deg=20, scale=[1.5, 1., .8]))
    side.add('rubber', turn([(.010, -.020), (.022, -.020), (.022, .020), (.010, .020)], (-1.708, .108, .294), Z, 12)); side.add('alu_machined', ring((-1.708, .108, .294), Z, .0215, .027, .028, 14)); side.add('steel_dark', rod((-1.708, .108, .270), (-1.708, .108, .318), .008, 6), hexbolt((-1.708, .108, .314), Z, .012, True))
    side.add('alu_machined', turn([(.034, 0), (.034, .006), (.024, .006)], c + [0, .110, 0], Y, 16))
    k.merge(side).merge(side.mirrored())
    k.add('plastic_dark', box(c + [.085, -.066, .020], (.075, .034, .040), .005), box(c + [.120, -.066, .046], (.022, .018, .014), .002))
    k.add('steel_bright', hexbolt(c + [-.030, .0, -.082], -Z, .010), tube([c + [.0, .030, .080], c + [.0, .030, .102], c + [-.030, .030, .110]], .004, 6, .010))
    return k


def half_shaft(front, s):
    k = Kit(); x = 1.60 if front else -1.60; xi = x if front else RD_X
    z0, z1 = (.2965, .3735) if front else (.360, .3735)
    y0 = .250 if front else .112
    a = np.array([xi, y0, z0])
    i1 = a + Y * .052; o0 = np.array([x, .718, z1]); d = unit(o0 - i1); L = np.linalg.norm(o0 - i1)
    if front and s < 0: k.add('steel_bright', rod((x, .184, z0), (x, .256, z0), .015, 12), turn([(.024, 0), (.024, .010), (.017, .014)], (x, .186, z0), Y, 14))
    k.add('steel_dark', turn([(0, 0), (.022, 0), (.036, .010), (.041, .014), (.041, .052), (.037, .054)], a, Y, 18), rod(i1 + d * .060, o0 - d * .060, .0135, 12))
    k.add('hose_black', bellows(i1 - d * .004, i1 + d * .078, .0405, .0190, 3, 12, .20), bellows(o0 + d * .004, o0 - d * .072, .0405, .0190, 3, 12, .20))
    for p, r in ((i1 + d * .002, .0405), (i1 + d * .074, .0180), (o0 - d * .002, .0405), (o0 - d * .068, .0180)): k.add('steel_bright', turn([(r + .0018, -.0035), (r + .0018, .0035)], p, d, 14))
    k.add('steel_dark', turn([(.037, .714), (.0425, .716), (.0425, .752), (.034, .764), (.0165, .768), (.0165, .806), (0, .806)], (x, 0, z1), Y, 18))
    k.add('alu_machined', turn([(.0415, .012), (.044, .014), (.044, .020), (.0415, .022)], a, Y, 18))
    return k if s > 0 else k.mirrored()


# ------------------------------------------------------------------ fuel
def fuel_tank():
    """Low chambers under the rear footwells, tall ones ahead of the axle, joined over the driveshaft."""
    k = Kit(); side = Kit()
    front = [(-.460, .172), (-.474, .158), (-1.046, .158), (-1.060, .172), (-1.060, .256), (-1.048, .267), (-.472, .267), (-.460, .255)]
    rear = [(-1.040, .158), (-1.346, .158), (-1.362, .174), (-1.362, .424), (-1.348, .434), (-1.270, .326), (-1.210, .278), (-1.140, .260), (-1.040, .260)]
    side.add('plastic_dark', slab(np.array(front) * [-1, 1], .398, (0, .216, 0), -X, Z, .013), slab(np.array(rear) * [-1, 1], .256, (0, .166, 0), -X, Z, .013), a=50)
    side.add('plastic_dark', *[slab(rbox(.130, .300, .025, 2), .006, (x, .415, .1585), X, -Y, .004, both=False) for x in (-.560, -.720, -.960)])
    for x in (-.640, -.850):                                               # steel straps
        q = np.array([(x, .2125, .206), (x, .2125, .1555), (x, .612, .1555), (x, .6165, .172), (x, .6165, .240), (x, .640, .262)])
        side.add('steel_bright', skin([np.array([p + X * a * .014 + unit(np.cross(X, t)) * b for a, b in ((-1, -.0012), (1, -.0012), (1, .0012), (-1, .0012))]) for p, t in zip(q, frames(q)[0])]))
        side.add('steel_dark', hexbolt((x, .630, .254), -Z, .007))
    k.merge(side).merge(side.mirrored())
    k.add('plastic_dark', slab(np.array([(-1.292, .408), (-1.344, .408), (-1.344, .434), (-1.316, .434)]) * [-1, 1], .360, (0, -.180, 0), -X, Z))
    p = np.array([-.780, -.415, .2665])                                    # fuel pump flange
    k.add('steel_bright', turn([(.064, 0), (.064, .005), (.054, .006), (.050, .003), (0, .003)], p, Z, 20)); k.add('plastic_dark', turn([(.034, .002), (.034, .0085), (0, .0085)], p, Z, 14))
    p = [(-1.040, -.600, .194), (-1.040, -.655, .194), (-1.128, -.738, .200), (-1.158, -.765, .300), (-1.152, -.770, .560)]      # filler pipe, under the rail and up behind the sill
    k.add('hose_black', tube(p, .022, 12, .05, 30)); k.add('steel_bright', *clamp((-1.040, -.632, .194), -Y, .022)); k.add('plastic_dark', turn([(.027, 0), (.030, .004), (.030, .018), (.022, .020), (0, .020)], p[-1], Z, 14))
    return k


def fuel_lines():
    k = Kit()
    for i, (y, r, m) in enumerate(((-.300, .0050, 'steel_bright'), (-.312, .0040, 'steel_bright'), (-.323, .0045, 'plastic_dark'))):
        pts = [(-.455, y, .232), (.930, y, .232), (1.060, y - .070, .330), (1.130, y - .075, .420 + .01 * i), (1.230, y - .015, .485 + .01 * i), (1.260, -.290 - .008 * i, .500 + .008 * i)]
        k.add(m, tube(pts, r, 5, .030, 45))
    for x in (-.10, .20, .56, .86): k.add('plastic_dark', box((x, -.312, .252), (.018, .044, .052)))
    c = np.array([-.265, -.300, .218])
    k.add('steel_bright', turn([(0, 0), (.018, .002), (.021, .008), (.021, .100), (.018, .106), (0, .108)], c, X, 14)); k.add('steel_dark', turn([(.0225, -.004), (.0225, .004)], c + X * .054, X, 14), rib(c + [.054, -.004, .020], c + [.054, .004, .020], .040, .014))
    k.add('steel_bright', tube([c, c - X * .016, c + [-.040, -.012, .014]], .005, 6, .01), tube([c + X * .106, c + X * .124, c + [.148, -.012, .014]], .005, 6, .01))
    return k


# ------------------------------------------------------------------ exhaust
PIPE = .030


def catalyst():
    k = Kit(); o = ep(-.150, .098, .360); d = unit(ep(-.2, .098, .36) - o)
    a, b = np.array([1.108, .140, .665]), np.array([1.100, .222, .500]); e = unit(b - a)
    k.add('steel_heat', turn([(.036, -.001), (.046, .002), (.046, .008), (.034, .012)], o, d, 18), tube([o + d * .006, o + d * .072, a - e * .086, a - e * .030], .032, 14, .050, 28), a=50)
    L = np.linalg.norm(b - a)
    k.add('steel_heat', turn([(.032, -.034), (.036, -.030), (.050, -.010), (.052, -.004), (.052, L + .004), (.050, L + .010), (.034, L + .034), (.030, L + .040)], a, e, 20), a=40)
    k.add('steel_bright', *[turn([(.052, q - .005), (.0545, q - .003), (.0545, q + .003), (.052, q + .005)], a, e, 20) for q in (.006, L * .5, L - .006)])
    A, B, _ = basis(e, (-1, 0, 0))
    s = (a + b) / 2 + B * .050
    for q, w in ((a - e * .022, 'steel_bright'), (b + e * .022, 'steel_bright')):      # oxygen sensors
        s = q + unit(B * .6 + A * -.8) * .036; n = unit(B * .6 + A * -.8)
        k.add(w, rod(s, s + n * .024, .0085, 8), hexbolt(s + n * .008, n, .011)); k.add('hose_black', tube([s + n * .022, s + n * .050, s + n * .060 + Z * .040], .0035, 6, .012))
    k.add('steel_heat', tube([b + e * .036, b + e * .075, (1.078, .262, .340), (1.028, .250, .240), (.965, .244, .2135)], PIPE, 12, .055, 28), a=50)
    k.add('steel_heat', turn([(PIPE, 0), (.044, .001), (.044, .009), (PIPE, .010)], (.968, .244, .2135), X, 16)); k.add('steel_dark', *[hexbolt((.968, .244 + .036 * np.cos(t), .2135 + .036 * np.sin(t)), -X, .0055) for t in (0.6, 2.6, 4.7)])
    k.add('steel_dark', box((1.150, .176, .600), (.012, .040, .070), .001, X, unit((0, 1, .3))), rib((1.150, .140, .620), (1.176, .120, .620), .020, .006))
    return k


def front_pipes():
    k = Kit(); h = Kit(); P = np.array([(.956, .244, .2135), (.880, .244, .212), (.300, .244, .210), (.060, .110, .208), (-.170, .110, .208)])
    h.add('steel_heat', turn([(PIPE, 0), (.044, .001), (.044, .009), (PIPE, .010)], P[0], X, 16))
    h.add('steel_bright', bellows((.930, .244, .213), (.800, .244, .212), .038, .038, 5, 12, .14)); h.add('steel_bright', *[turn([(.033, -.010), (.0395, -.006), (.0395, .006), (.033, .010)], (x, .244, .2125), X, 14) for x in (.932, .798)])
    h.add('steel_heat', tube(P, PIPE, 12, .09, 16), a=50)
    for x in (.779, .415):                                                  # hangers
        h.add('steel_dark', ring((x, .244, .2105), X, .030, .0345, .024, 14), rod((x, .275, .222), (x, .305, .250), .005, 6)); h.add('rubber', box((x, .312, .258), (.020, .026, .026), .005))
    # crossover joins both banks
    k.merge(h).merge(h.mirrored())
    k.add('steel_heat', rod((.385, -.244, .2105), (.385, .244, .2105), .021, 12), *[turn([(.021, -.004), (.0255, -.002), (.0255, .012), (.021, .016)], (.385, s * .212, .2105), (0, s, 0), 12) for s in (-1, 1)])
    return k


def silencer(x0, x1, y, z, w, h, r=.045, n=4):
    """Oval can with rolled seams and pressed ribs, axis along x."""
    o = rbox(w, h, r, 2); g = np.sign(x0 - x1); at = lambda x, d=0.: np.column_stack([np.full(len(o), x), o * (1 - 2 * d / np.array([w, h])) + [y, z]])
    m = [skin([at(x0 - g * .002, .006), at(x0, -.003), at(x0 - g * .005, -.003), at(x0 - g * .007), at(x1 + g * .007), at(x1 + g * .005, -.003), at(x1, -.003), at(x1 + g * .002, .006)])]
    for q in np.linspace(x0, x1, n + 2)[1:-1]: m.append(skin([at(q - .011), at(q - .004, -.003), at(q + .004, -.003), at(q + .011)], False, False))
    return m


def centre_silencer():
    k = Kit()
    k.add('steel_bright', silencer(-.180, -.790, 0, .207, .400, .106, .048, 4), a=40)
    h = Kit(); h.add('steel_heat', *[turn([(.0305, 0), (.036, .002), (.036, .010), (.0305, .014)], (x, .110, .208), (np.sign(x + .5), 0, 0), 14) for x in (-.180, -.790)])
    h.add('steel_bright', tube([(-.785, .110, .208), (-.880, .110, .206), (-1.000, .098, .204), (-1.345, .098, .202), (-1.375, .098, .202)], PIPE, 12, .12, 14), a=50)
    h.add('steel_bright', ring((-1.372, .098, .202), X, .030, .0345, .050, 14), box((-1.372, .098, .240), (.040, .016, .010)))
    h.add('steel_dark', *[rod((x, .200, .215), (x, .236, .236), .005, 6) for x in (-.230, -.420)]); h.add('rubber', *[box((x, .244, .250), (.020, .024, .038), .005) for x in (-.230, -.420)])
    return k.merge(h).merge(h.mirrored())


def rear_silencer(s):
    k = Kit()
    k.add('steel_bright', tube([(-1.375, .098, .202), (-1.450, .098, .200), (-1.610, .290, .187), (-1.895, .310, .187), (-2.045, .515, .232), (-2.135, .545, .257)], PIPE, 12, .075, 26), a=50)
    k.add('steel_dark', silencer(-2.130, -2.445, .580, .270, .258, .100, .046, 3), a=40)
    k.add('steel_bright', tube([(-2.440, .520, .264), (-2.505, .520, .264), (-2.565, .476, .290), (-2.628, .475, .294)], .033, 12, .05, 26, bore=.002), a=50)
    k.add('steel_dark', turn([(.0365, -.010), (.0365, .010)], (-2.592, .475, .2925), X, 14))
    k.add('plastic_dark', turn([(.016, 0), (.018, .002), (.018, .022), (0, .022)], (-2.482, .520, .302), Z, 10), box((-2.482, .545, .315), (.018, .018, .012), .002)); k.add('steel_dark', turn([(.037, -.012), (.037, .012)], (-2.482, .520, .264), X, 14), rod((-2.482, .520, .290), (-2.482, .520, .304), .006, 6))
    for x, d in ((-2.128, 1), (-2.447, -1)):                               # rubber hangers under the boot floor
        k.add('steel_dark', rod((x, .640 if d < 0 else .655, .285), (x + d * .030, .640 if d < 0 else .655, .285), .005, 6)); k.add('rubber', box((x + d * .024, .640 if d < 0 else .655, .300), (.018, .024, .044), .004)); k.add('steel_dark', box((x + d * .024, .636, .325), (.030, .060, .004)))
    return k if s > 0 else k.mirrored()


def components():
    FACET['error'] = .0023
    out = []
    T = lambda *a, **k: out.append(part(a[0], a[1], 'transmission', *a[2:], **k))
    C = lambda *a, **k: out.append(part(a[0], a[1], 'chassis', *a[2:], **k))
    LR = (('left', 1), ('right', -1))
    T('transmission', '9-speed automatic transmission', transmission(), (.05, 0, -.34),
      'The gearbox behind the engine. A torque converter sits in the wide bell housing, followed by four planetary gear sets and a control unit in the oil pan.',
      'Matches engine speed to road speed through nine forward gears and one reverse.', 'Ribbed cast aluminium case, polymer oil pan',
      {'Forward gears': '9', 'Coupling': 'Torque converter with lock-up', 'Torque rating': '1,000 Nm (concept figure)'}, illustrative=True)
    T('transfer_case', 'Transfer case', transfer_case(), (-.08, 0, -.42),
      'A clutch pack and gear drive on the rear of the gearbox, with a second output for the front axle.',
      'Sends most of the drive to the rear wheels and passes more to the front when grip is needed.', 'Cast aluminium case, steel gears and clutch plates',
      {'Drive': 'Rear-biased all-wheel drive', 'Control': 'Electronic multi-plate clutch'}, illustrative=True)
    T('front_driveshaft', 'Front driveshaft', front_driveshaft(), (.02, .20, -.50), 'A slim shaft that runs forward beside the gearbox.', 'Links the transfer case to the front differential.', 'Steel tube with constant-velocity joints', {'Length': 'About 0.9 m'})
    T('front_differential', 'Front differential', front_differential(), (.10, .34, -.40), 'A small bevel-gear unit bolted to the left side of the oil pan.', 'Splits drive between the two front wheels and lets them turn at different speeds in bends.', 'Cast aluminium case, hardened steel gears', {'Mounting': 'Bolted to the oil pan'}, illustrative=True)
    T('rear_driveshaft', 'Rear driveshaft', rear_driveshaft(), (0, 0, -.52), 'A two-piece shaft in the tunnel, with a flexible coupling at the front and a rubber-mounted bearing in the middle.', 'Carries drive from the transfer case to the rear axle.', 'Steel tube, rubber coupling, aluminium flanges', {'Sections': '2', 'Support': 'Rubber-mounted centre bearing'})
    T('rear_differential', 'Rear differential', rear_differential(), (-.05, 0, -.50), 'The final-drive unit between the rear wheels, with cooling fins on its rear cover and an electronically controlled lock.', 'Turns the drive through 90 degrees, reduces its speed and shares it between the rear wheels.', 'Cast aluminium case, hypoid steel gears', {'Final drive': '2.65 : 1 (concept figure)', 'Lock': 'Electronic, variable'}, illustrative=True)
    for f, F in (('front', 1), ('rear', 0)):
        for t, s in LR: T(f'half_shaft_{f}_{t}', f'{f.capitalize()} {t} half shaft', half_shaft(F, s), (0, s * .30, -.20), f'The shaft that drives the {f} {t} wheel, with a sealed joint at each end.', 'Turns the wheel while letting it move with the suspension' + (' and steer.' if F else '.'), 'Hardened steel bar, rubber joint boots', {'Joints': '2 constant-velocity'})
    for t, s in LR:
        C(f'catalyst_{t}', f'{t.capitalize()} downpipe and catalyst', catalyst().side(s), (-.10, s * .26, .42), f'The pipe from the {t} turbocharger and its catalytic converter, between the engine and the firewall.', 'Cleans the exhaust gas. Sitting close to the engine helps it reach working temperature sooner.', 'Stainless steel shell with a coated ceramic core', {'Sensors': '2 oxygen sensors', 'Position': 'Close-coupled'}, illustrative=True)
    C('front_pipes', 'Front exhaust pipes', front_pipes(), (0, 0, -.62), 'Twin pipes under the floor with flexible sections and a crossover that joins the two cylinder banks.', 'Lead exhaust rearwards. The crossover evens out the pulses and shapes the V8 sound.', 'Stainless steel, 60 mm diameter', {'Pipe diameter': '60 mm', 'Layout': 'Twin pipes with crossover'})
    C('centre_silencer', 'Centre silencer', centre_silencer(), (0, 0, -.66), 'A flat silencer under the tunnel that takes both pipes.', 'Removes high-frequency noise before the gas reaches the rear silencers.', 'Stainless steel with sound-absorbing wool', {'Pipes': '2 in, 2 out'})
    for t, s in LR: C(f'rear_silencer_{t}', f'{t.capitalize()} rear silencer', rear_silencer(s), (-.12, s * .16, -.62), f'The final silencer on the {t} side, with an electric valve ahead of the tailpipe.', 'Quietens the exhaust and opens its valve for a fuller sound at high load.', 'Stainless steel', {'Valve': 'Electric, stepless', 'Outlet': 'Behind the bumper trim'})
    C('fuel_tank', 'Fuel tank', fuel_tank(), (-.05, 0, -.56), 'A saddle-shaped tank under the rear seat that straddles the driveshaft and exhaust.', 'Stores petrol low in the car and between the axles, which helps weight balance.', 'Multi-layer polymer with steel straps', {'Capacity': '82 litres', 'Shape': 'Saddle, two linked chambers'})
    C('fuel_lines', 'Fuel lines and filter', fuel_lines(), (0, -.14, -.40), 'Supply and vapour lines clipped along the floor, with an in-line filter.', 'Bring filtered petrol to the high-pressure pump and return vapour to be burned.', 'Steel and polymer pipe', {'Lines': 'Supply, purge and vent'})
    return out
