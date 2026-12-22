"""Subframes, control arms, uprights, air springs, steering and brake lines (car coordinates)."""
from .mech_parts import *

HUB_Z = .3735


def ibeam(w, h, t):
    """I-section for forged arms: width across, height up, web and flange thickness t."""
    a, b, c = w / 2, h / 2, t / 2
    return np.array([(a, -b), (a, b), (a - t, b), (a - t, c), (-a + t, c), (-a + t, b), (-a, b), (-a, -b), (-a + t, -b), (-a + t, -c), (a - t, -c), (a - t, -b)])


def bush(p, axis, r=.021, w=.040):
    """Rubber-bonded pivot: outer sleeve, two dished rubber faces and the bolt heads."""
    p = np.asarray(p, float); n = unit(axis)
    return dict(alu_cast=[turn([(r, -w * .40), (r, w * .40)], p, n, 10)],
                rubber=[turn([(r, w * .40), (r * .36, w * .50)], p, q, 10) for q in (n, -n)],
                steel_bright=[hexbolt(p + n * w * .52, n, r * .52), hexbolt(p - n * w * .52, -n, r * .52)])


def ball(p, up, r=.017):
    """Ball joint: housing, rubber boot and castle nut."""
    p = np.asarray(p, float); u = unit(up)
    return dict(alu_cast=[turn([(0, -r * .85), (r * .95, -r * .85), (r * 1.15, -r * .2), (r * 1.15, r * .55)], p, u, 10)],
                rubber=[turn([(r * 1.12, r * .55), (r * .45, r * 1.5)], p, u, 10)],
                steel_bright=[hexbolt(p + u * r * 1.9, u, r * .62, h=r * .9)])


def adds(k, d):
    for m, v in d.items(): k.add(m, v)


# ------------------------------------------------------------------ subframes
def lug(k, p, w=.046, y0=.346, mat='alu_cast'):
    """Two-plate bracket that holds a pivot bush on the subframe rail."""
    for s in (-1, 1): k.add(mat, slab(fillet([(y0, p[2] - .026), (p[1] + .004, p[2] - .024), (p[1] + .024, p[2]), (p[1] + .004, p[2] + .024), (y0, p[2] + .030)], .010, 1), .005, (p[0] + s * w / 2 - .0025, 0, 0), Y, Z))


F_LOW = [np.array([1.475, .398, .226]), np.array([1.735, .398, .226])]
F_UP = [np.array([1.500, .550, .578]), np.array([1.700, .550, .578])]
R_LOW = [np.array([-1.480, .396, .238]), np.array([-1.730, .396, .238])]
R_UP = [np.array([-1.455, .604, .584]), np.array([-1.610, .604, .584])]


def front_subframe():
    k = Kit(); h = Kit()
    h.add('alu_cast', bar([(1.100, .392, .262), (1.200, .358, .206), (1.300, .345, .200), (1.780, .345, .200), (1.900, .360, .214), (1.985, .400, .245)], crect(.066, .050, .010), Z, R=.10, deg=16, scale=[.9, 1, 1, 1, 1, .9]), a=50)
    for x, y, z in ((1.110, .422, .262), (1.975, .428, .246)):            # body mounts up to the crash rails
        h.add('alu_cast', turn([(.024, -.026), (.036, -.022), (.036, .022), (.024, .026)], (x, y - .010, z), Z, 16)); h.add('rubber', turn([(.030, .022), (.031, .034), (.024, .040), (.012, .040)], (x, y - .010, z), Z, 14))
        h.add('steel_dark', rod((x, y - .010, z + .030), (x, y + .010, .425 if x > 1.2 else .345), .013, 10), hexbolt((x, y - .010, z - .026), -Z, .014, True))
    for p in F_LOW: lug(h, p)
    for x0, x1 in ((1.33, 1.44), (1.52, 1.68)): h.add('alu_cast', rib((x0, .345, .224), (x1, .345, .224), .008, .040), rib((x0, .3135, .200), (x1, .3135, .200), .006, .022, -Y))
    h.add('void', *[flat(oval(.050, .026, 12, 2.4), [tuple(range(12))], (x, .3121, .200), -X, Z) for x in (1.36, 1.44, 1.56, 1.64)])
    h.add('steel_dark', *bolts([(1.905 + a, .352, .2395) for a in (-.026, .026)], Z, .007), box((1.905, .352, .262), (.028, .034, .040), .008))   # anti-roll bar clamp
    k.merge(h).merge(h.mirrored())
    k.add('alu_cast', bar([(1.838, -.345, .196), (1.838, .345, .196)], crect(.086, .044, .010), Z, R=0), bar([(1.180, -.345, .197), (1.180, .345, .197)], crect(.054, .036, .008), Z, R=0))
    k.add('alu_cast', *[rib((1.838, y, .217), (1.838, y + .10, .217), .008, .060) for y in (-.26, -.10, .06)])
    for y in (-.215, .185): k.add('alu_cast', box((1.806, y, .232), (.040, .040, .034), .005))                       # rack mounts
    k.add('steel_dark', *[bar([(1.200, s * .330, .178), (1.330, s * .290, .178), (1.800, s * .120, .178)], crect(.034, .008, .002), Z, R=.05) for s in (-1, 1)])
    return k


def rear_subframe():
    k = Kit(); h = Kit()
    h.add('alu_cast', bar([(-1.392, .440, .232), (-1.440, .374, .262), (-1.520, .352, .270), (-1.740, .352, .270), (-1.830, .368, .256), (-1.905, .440, .232)], crect(.056, .056, .010), Z, R=.08, deg=20, scale=[.9, 1, 1, 1, 1, .9]), a=50)
    for x in (-1.392, -1.905):                                             # body mounts under the rear rails
        h.add('alu_cast', turn([(.030, -.024), (.038, -.020), (.038, .012), (.028, .016)], (x, .455, .226), Z, 16)); h.add('rubber', turn([(.032, .014), (.033, .026), (.024, .034), (.014, .040)], (x, .455, .226), Z, 14))
        h.add('steel_dark', rod((x, .455, .240), (x, .455, .270), .013, 8), hexbolt((x, .455, .202), -Z, .014, True))
    for p in R_LOW: lug(h, p, y0=.352)
    h.add('void', *[flat(oval(.050, .026, 12, 2.4), [tuple(range(12))], (x, .3234, .270), -X, Z) for x in (-1.545, -1.625, -1.705)])
    h.add('alu_cast', *[rib((x, .352, .297), (x + .05, .352, .297), .007, .040) for x in (-1.57, -1.67)])
    # posts for the anti-roll bar and arms for the steering actuator
    h.add('alu_cast', skin([np.array([(x + a * w, y + b * d, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) for x, y, z, w, d in ((-1.425, .262, .300, .024, .034), (-1.440, .256, .380, .015, .024), (-1.450, .250, .452, .017, .024))]))
    h.add('steel_dark', box((-1.450, .250, .472), (.030, .034, .034), .008), *bolts([(-1.450, .250 + a, .458) for a in (-.027, .027)], Z, .006))
    h.add('alu_cast', skin([np.array([(x, y + a * w, z + b * d) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) for x, y, z, w, d in ((-1.725, .172, .268, .024, .016), (-1.770, .168, .262, .014, .012), (-1.806, .165, .258, .014, .012))]))
    k.merge(h).merge(h.mirrored())
    k.add('alu_cast', bar([(-1.425, -.385, .283), (-1.425, .385, .283)], crect(.054, .040, .010), Z, R=0), bar([(-1.705, -.365, .264), (-1.705, .365, .264)], crect(.056, .040, .010), Z, R=0))
    k.add('alu_cast', *[rib((-1.425, y, .302), (-1.425, y + .09, .302), .006, .036) for y in (-.32, -.17, .08, .21)])
    k.add('void', *[flat(oval(.040, .022, 12, 2.4), [tuple(range(12))], (-1.7332, y, .264), -Y, Z) for y in (-.28, -.22, -.09, 0, .09, .22, .28)])
    return k


# ------------------------------------------------------------------ arms
def lower_arm(front):
    k = Kit(); (a, b), e = (F_LOW, np.array([1.605, .738, .207])) if front else (R_LOW, np.array([-1.595, .738, .210]))
    m = (a + b) / 2
    pr = ibeam(.040, .030, .0065)
    for p in (a, b):
        q = p + (e - p) * .52 + np.array([np.sign(p[0] - m[0]) * .012, 0, -.006])
        k.add('alu_cast', bar([p + unit(e - p) * .014, q, e - unit(e - q) * .008], pr, Z, R=.25, deg=12, scale=[1.0, 1.1, 1.25, .95]), a=50); adds(k, bush(p, X))
    t = .47; c0, c1 = a + (e - a) * t, b + (e - b) * t                    # cross web that carries the damper
    if front:
        k.add('alu_cast', box((1.602, .602, .216), (.098, .046, .020), .006)); k.add('alu_cast', *[slab(fillet([(-.020, 0), (.020, 0), (.016, .034), (-.016, .034)], .010, 3), .008, (1.602 + s * .0235 - .004, .600, .224), Y, Z) for s in (-1, 1)])
        k.add('steel_bright', rod((1.560, .600, .243), (1.644, .600, .243), .0065, 8), hexbolt((1.644, .600, .243), X, .010), hexbolt((1.560, .600, .243), -X, .010))
    else:
        k.add('alu_cast', skin([np.column_stack([rbox(.158, .086, .030, 2) * s + [-1.658, .628], np.full(12, z)]) for s, z in ((.94, .212), (1, .217), (1, .230), (.95, .234))]))
        k.add('alu_cast', turn([(.034, 0), (.032, .010), (.022, .010)], (-1.688, .638, .234), Z, 16)); k.add('steel_bright', rod((-1.720, .638, .254), (-1.656, .638, .254), .0065, 8), hexbolt((-1.720, .638, .254), -X, .010))
        k.add('alu_cast', *[box((-1.688 + s * .021, .638, .250), (.008, .030, .036), .003) for s in (-1, 1)])
    adds(k, ball(e, Z))
    return k


def upper_arm(front):
    k = Kit(); (a, b), e = (F_UP, np.array([1.602, .742, .572])) if front else (R_UP, np.array([-1.592, .742, .574]))
    w = .522 if front else .577
    for p in (a, b):
        k.add('alu_machined', bar([p + unit(e - p) * .012, p + (e - p) * .5 + [0, 0, .008], e - unit(e - p) * .006], ibeam(.024, .020, .005), Z, R=0, scale=[1.05, .95, 1.05]), a=50); adds(k, bush(p, X, .017, .034))
        k.add('alu_cast', *[slab(fillet([(w, p[2] - .024), (w + .034, p[2] - .018), (w + .046, p[2]), (w + .034, p[2] + .018), (w, p[2] + .024)], .008, 1), .004, (p[0] + s * .021 - .002, 0, 0), Y, Z) for s in (-1, 1)], slab(fillet([(-.036, -.032), (.036, -.032), (.036, .032), (-.036, .032)], .012, 3), .005, (p[0], w - .001, p[2]), -X, Z))
    adds(k, ball(e, -Z, .014))
    return k


def upright(front):
    k = Kit(); x = 1.600 if front else -1.600; f = 1 if front else -1; c = np.array([x, 0, HUB_Z])
    k.add('alu_cast', turn([(.0465, .752), (.060, .754), (.066, .760), (.070, .782), (.070, .794), (.064, .799), (.0465, .799)], c, Y, 24))
    top, low = (np.array([1.602, .744, .546]), np.array([1.605, .742, .246])) if front else (np.array([-1.592, .744, .548]), np.array([-1.595, .742, .250]))
    sec = lambda p, w, d: np.array([p + X * a * w / 2 + Y * b * d / 2 for a, b in ((-1, -.55), (-.55, -1), (.55, -1), (1, -.55), (1, .55), (.55, 1), (-.55, 1), (-1, .55))])
    k.add('alu_cast', skin([sec(np.array([x, .776, HUB_Z + .056]), .100, .040), sec(np.array([x, .770, HUB_Z + .095]), .058, .034), sec(np.array([(x + top[0]) / 2, .756, HUB_Z + .135]), .042, .030), sec(top - Z * .014, .040, .034), sec(top, .036, .030)]), a=50)
    k.add('alu_cast', skin([sec(np.array([x, .776, HUB_Z - .056]), .100, .040), sec(np.array([x, .768, HUB_Z - .088]), .060, .034), sec(low + Z * .012, .044, .036), sec(low, .040, .034)]), a=50)
    # tie-rod arm, brake caliper ears
    t = np.array([x + f * .145 if front else -1.745, .738, .283 if front else .275]); g = np.sign(t[0] - x)
    q = lambda p, h, d: np.array([np.asarray(p) + Z * a * h / 2 + Y * b * d / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    k.add('alu_cast', skin([q((x + g * .050, .776, HUB_Z - .030), .060, .030), q((x + g * .095, .760, HUB_Z - .070), .036, .026), q((t[0] - g * .010, .742, t[2] + .016), .022, .026), q((t[0] + g * .012, .740, t[2] + .014), .018, .024)]))
    for z in (-.062, .062):
        p = np.array([x - f * .128, .786, HUB_Z + z])
        k.add('alu_cast', skin([np.array([v + [0, a, b] for a, b in ((-.012, -.014), (.010, -.014), (.010, .014), (-.012, .014))]) for v in (np.array([x - f * .052, .782, HUB_Z + z * .62]), p)]), turn([(.015, -.014), (.015, .012), (0, .012)], p, Y, 12), turn([(0, -.014), (.015, -.014)], p, Y, 12)); k.add('steel_dark', hexbolt(p - Y * .014, -Y, .009))
    k.add('alu_cast', *[rib(c + [.030 * s, .7575, .055], c + [.014 * s, .742, .150], .010, .007, -Y, .006) for s in (-1, 1)])
    # hub flange with wheel studs, bearing seal and wheel-speed sensor
    k.add('steel_bright', turn([(.0175, .795), (.050, .797), (.050, .806), (.066, .808), (.068, .811), (.068, .825), (.066, .828), (.030, .829), (.030, .806)], c, Y, 20), hexbolt(c + Y * .806, Y, .018))
    k.add('steel_dark', *bolts([c + [.054 * np.cos(a), .753, .054 * np.sin(a)] for a in np.radians([45, 135, 225, 315])], -Y, .0075))
    k.add('structure_alu', turn([(.072, .801), (.194, .801), (.199, .807)], c, Y, 26, ref=Z, arc=(50, 310) if front else (230, 490)))
    k.add('plastic_dark', box(c + [-f * .010, .760, .074], (.016, .030, .018), .003)); k.add('hose_black', tube([c + [-f * .010, .748, .076], c + [-f * .010, .720, .080], c + [-f * .055, .690, .150], c + [-f * .075, .640, .215]], .0035, 5, .03, 30))
    return k


def air_strut(front):
    k = Kit(); x, y = (1.602, .600) if front else (-1.688, .638); b = .243 if front else .254
    if front:                                                              # fork that straddles the drive shaft
        for s in (-1, 1):
            q = lambda z, dx, w, d: np.array([(x + s * dx + a * w / 2, y + c_ * d / 2, z) for a, c_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            k.add('alu_cast', skin([q(b - .016, .0125, .013, .030), q(b + .016, .0125, .013, .032), q(b + .050, .034, .014, .034), q(.392, .034, .015, .038), q(.424, .020, .024, .044)]))
        k.add('alu_cast', turn([(.027, .412), (.036, .418), (.036, .452), (.028, .456)], (x, y, 0), Z, 16)); k.add('steel_dark', hexbolt((x + .0355, y + .010, .436), X, .008)); z0 = .424
    else: adds(k, bush((x, y, b), X, .019, .032)); z0 = b + .014
    k.add('steel_bright', turn([(0, z0), (.0255, z0), (.0255, .575), (.0180, .580)], (x, y, 0), Z, 16))
    k.add('steel_dark', turn([(.0262, z0 + .040), (.030, z0 + .042), (.030, z0 + .090), (.0262, z0 + .092)], (x, y, 0), Z, 16))
    e = -Y if front else -X; o = np.array([x, y, z0])                      # adaptive damping valve and its lead
    k.add('plastic_dark', turn([(.013, 0), (.015, .003), (.015, .040), (.010, .044), (0, .044)], o + e * .024 + Z * .066, e, 12), box(o + e * .060 + Z * .084, (.014, .018, .014)))
    k.add('hose_black', tube([o + e * .066 + Z * .090, o + e * .070 + Z * .140, [x, y, .640] + e * .064 + X * .008, [x, y, .780] + e * .070 + X * .010], .0032, 5, .03, 30))
    k.add('alu_machined', turn([(.024, .578), (.040, .580), (.043, .586), (.043, .628), (.038, .640)], (x, y, 0), Z, 20))
    k.add('rubber', turn([(.0405, .632), (.0480, .612), (.0535, .618), (.0560, .640), (.0565, .700), (.0540, .742), (.0480, .752)], (x, y, 0), Z, 22), a=60)
    k.add('steel_bright', turn([(.0572, .728), (.0572, .741)], (x, y, 0), Z, 22), turn([(.0455, .606), (.0445, .618)], (x, y, 0), Z, 20))
    k.add('alu_cast', turn([(.0540, .744), (.0585, .748), (.0600, .756), (.0600, .782), (.0540, .794), (.0420, .800), (.0420, .813), (0, .813)], (x, y, 0), Z, 22))
    k.add('alu_cast', *[rib((x + .058 * np.cos(t), y + .058 * np.sin(t), .756), (x + .058 * np.cos(t), y + .058 * np.sin(t), .786), .005, .006, (np.cos(t), np.sin(t), 0)) for t in np.linspace(0, 2 * np.pi, 7)[:-1]])
    k.add('steel_bright', *[rod((x + .034 * np.cos(t), y + .034 * np.sin(t), .810), (x + .034 * np.cos(t), y + .034 * np.sin(t), .856), .0045, 6) for t in np.radians([90, 210, 330])])
    k.add('steel_bright', turn([(.008, 0), (.008, .010), (.005, .012), (.005, .020), (0, .020)], (x - .030, y - .050, .772), (-.5, -.85, 0), 8)); k.add('plastic_dark', tube([(x - .040, y - .067, .772), (x - .046, y - .080, .780), (x - .060, y - .080, .800)], .003, 5, .01, 30))
    return k


def anti_roll_bar(front):
    k = Kit(); h = Kit()
    if front:
        q = [(1.905, 0, .262), (1.905, .420, .262), (1.850, .515, .247), (1.720, .572, .247), (1.690, .574, .247)]; j = np.array([1.676, .576, .248]); u = np.array([1.660, .600, .452]); g = (1.632, .600, .452)
    else:
        q = [(-1.450, 0, .472), (-1.450, .500, .472), (-1.480, .578, .470), (-1.590, .604, .456), (-1.612, .606, .453)]; j = np.array([-1.622, .608, .452]); u = np.array([-1.618, .622, .252]); g = (-1.640, .628, .236)
    P = np.array(q); P = np.concatenate([(P * [1, -1, 1])[::-1][:-1], P])
    k.add('steel_dark', tube(np.delete(P, len(q) - 1, 0), .0125, 8, .060, 30), a=50)
    h.add('steel_dark', turn([(.013, -.009), (.013, .009)], j, X, 10), box(j, (.012, .026, .026), .004))
    d = unit(u - j)                                                        # drop link
    h.add('steel_bright', rod(j + X * .014 * np.sign(-j[0]) * -1 + d * .008, u + d * -.008, .0055, 8)); h.add('steel_dark', turn([(0, -.011), (.012, -.009), (.012, .009), (0, .011)], j + X * .014 * np.sign(j[0]), X, 12), turn([(0, -.011), (.012, -.009), (.012, .009), (0, .011)], u, X, 12), rod(u, g, .006, 8))
    h.add('rubber', turn([(.013, -.013), (.0205, -.012), (.0205, .012), (.013, .013)], (q[0][0], .352 if front else .250, q[0][2]), Y, 12))
    return k.merge(h).merge(h.mirrored())


# ------------------------------------------------------------------ steering
RACK = np.array([1.800, 0, .275])


def steering_rack():
    k = Kit(); o = RACK
    k.add('alu_cast', turn([(.022, -.318), (.026, -.314), (.026, -.050), (.029, -.045), (.029, .180), (.034, .190), (.034, .255), (.026, .262), (.026, .314), (.022, .318)], o, Y, 16))
    k.add('alu_cast', *[ring(o + [0, y, 0], Y, .024, .033, .030, 16, .003) for y in (-.215, .185)])
    k.add('steel_dark', *[hexbolt(o + [a, y, -.022], Z, .008) for y in (-.215, .185) for a in (-.030, .030)])
    m = o + np.array([.052, -.200, .036])                                  # electric assistance motor beside the rack
    k.add('steel_dark', turn([(0, 0), (.033, 0), (.036, .004), (.036, .108), (.030, .112), (0, .112)], m, Y, 20)); k.add('alu_machined', *[ring(m + [0, y, 0], Y, .035, .0385, .005, 20) for y in (.020, .092)])
    k.add('alu_cast', box(o + [.028, -.074, .018], (.120, .026, .086), .012))
    k.add('plastic_dark', box(m + [0, -.028, .004], (.076, .054, .076), .008)); k.add('alu_cast', *[box(m + [0, -.028 + a, .044], (.070, .004, .008)) for a in (-.018, -.006, .006, .018)]); k.add('plastic_dark', box(m + [.020, -.062, .006], (.026, .018, .022), .003))
    top = np.array([1.762, .278, .322]); low = o + [0, .225, 0]; d = unit(top - low)      # pinion tower
    k.add('alu_cast', turn([(.026, 0), (.024, .026), (.020, .030), (.020, .050), (.016, .052), (0, .052)], low, d, 14)); k.add('steel_bright', rod(low + d * .050, top, .009, 8))
    h = Kit(); h.add('hose_black', bellows(o + Y * .312, o + Y * .400, .0275, .0140, 5, 12, .20)); h.add('steel_bright', turn([(.0245, -.004), (.0275, -.003), (.0275, .003), (.0245, .004)], o + Y * .314, Y, 14), rod(o + Y * .395, o + Y * .412, .009, 8))
    return k.merge(h).merge(h.mirrored())


def tie_rod(front):
    k = Kit()
    a = RACK + Y * .405 if front else np.array([-1.800, .352, .242]); b = np.array([1.745, .738, .270]) if front else np.array([-1.745, .738, .262])
    d = unit(b - a)
    k.add('steel_bright', rod(a, b - d * .012, .0085, 10)); k.add('steel_dark', turn([(.013, 0), (.015, .002), (.015, .014), (.013, .016)], b - d * .100, d, 6), turn([(.009, -.030), (.013, -.028), (.013, .024), (.010, .030)], b - d * .046, d, 10)); adds(k, ball(b, Z, .0145))
    if not front: adds(k, ball(a, X, .0140))
    return k


def rear_steer():
    k = Kit(); o = np.array([-1.800, 0, .242])
    k.add('alu_cast', turn([(.016, -.300), (.0185, -.296), (.0185, -.110), (.026, -.104), (.026, .104), (.0185, .110), (.0185, .296), (.016, .300)], o, Y, 14))
    k.add('alu_cast', *[ring(o + [0, s * .165, 0], Y, .018, .024, .024, 14) for s in (-1, 1)])
    m = o + np.array([-.040, -.070, .010]); k.add('steel_dark', turn([(0, 0), (.026, 0), (.028, .003), (.028, .100), (0, .102)], m, Y, 18)); k.add('alu_cast', *[ring(m + [0, y, 0], Y, .027, .0305, .005, 18) for y in (.02, .05, .08)])
    k.add('alu_cast', box(o + [-.020, .048, 0], (.074, .026, .058), .010)); k.add('plastic_dark', box(m + [0, -.022, 0], (.056, .042, .056), .006), box(m + [-.012, -.050, .004], (.022, .018, .018), .002))
    h = Kit(); h.add('hose_black', bellows(o + Y * .296, o + Y * .336, .0185, .010, 4, 10, .20)); h.add('steel_bright', rod(o + Y * .330, o + Y * .356, .008, 8), turn([(.0195, -.003), (.0195, .003)], o + Y * .299, Y, 12))
    return k.merge(h).merge(h.mirrored())


def column():
    k = Kit(); a, u1, u2, b = np.array([1.012, .372, .600]), np.array([1.150, .384, .496]), np.array([1.728, .294, .3445]), np.array([1.762, .278, .322])
    d = unit(u2 - u1); e = unit(u1 - a)
    from .mech_driveline import cross_joint
    for p, q in ((u1, d), (u2, d)):
        yk, cr = cross_joint(p, q, .0155); k.add('steel_dark', yk); k.add('steel_bright', cr)
    k.add('steel_dark', rod(a, u1 - e * .014, .0105, 10)); k.add('steel_bright', rod(u1 + d * .018, u1 + d * .30, .0095, 10)); k.add('steel_dark', rod(u1 + d * .26, u2 - d * .018, .0125, 12), turn([(.010, 0), (.016, .002), (.016, .012), (.0125, .014)], u1 + d * .26, d, 12), rod(u2 + d * .014, b, .011, 8))
    k.add('rubber', bellows(a - e * .002, a + e * .050, .036, .014, 3, 14, .16)); k.add('steel_dark', turn([(.034, 0), (.050, 0), (.050, .004), (.034, .006)], a - e * .002, e, 16))
    return k


# ------------------------------------------------------------------ brakes
def brake_lines():
    k = Kit(); h = Kit(); r = .0030
    b = np.array([1.158, -.445, .640])                                     # stability-control block on the right
    k.add('alu_machined', box(b, (.100, .060, .076), .004)); k.add('plastic_dark', box(b + [0, .046, .0], (.096, .036, .086), .005)); k.add('steel_dark', turn([(0, 0), (.034, 0), (.036, .003), (.036, .060), (.030, .064), (0, .064)], b - Y * .030, -Y, 18))
    k.add('steel_dark', box(b + [0, 0, -.052], (.110, .070, .006), .001), *[box(b + [s * .040, -.004, -.078], (.012, .050, .050)) for s in (-1, 1)])
    k.add('steel_bright', *[hexbolt(b + [-.036 + i * .0145, -.010, .038], Z, .0055) for i in range(6)])
    ends = [np.array(b + [-.036 + i * .0145, -.010, .043]) for i in range(6)]
    k.add('steel_bright', tube([ends[5], ends[5] + Z * .024, (1.112, -.345, .712), (1.072, -.300, .800), (1.072, .225, .800), (1.150, .246, .788), (1.225, .350, .770)], r, 5, .02, 40), tube([ends[4], ends[4] + Z * .030, (1.104, -.350, .720), (1.064, -.300, .808), (1.064, .228, .808), (1.144, .254, .794), (1.205, .350, .772)], r, 5, .02, 40))
    k.add('steel_bright', tube([ends[3], ends[3] + Z * .024, (1.260, -.505, .675), (1.440, -.505, .640), (1.452, -.545, .500)], r, 5, .02, 40),
          tube([ends[2], ends[2] + Z * .042, (1.096, -.355, .728), (1.056, -.300, .816), (1.056, .215, .816), (1.050, .270, .868), (1.056, .490, .868), (1.090, .512, .800), (1.120, .509, .640), (1.440, .509, .640), (1.452, .545, .500)], r, 5, .02, 40))
    for i, y in ((0, -.652), (1, -.660)):                                   # two lines to the rear axle
        pts = [ends[i], ends[i] + Z * .018, (1.088 - .008 * i, -.500, .690), (1.066 - .008 * i, -.560, .640), (1.058 - .008 * i, -.590, .420), (.960, y, .290), (.900, y, .230), (-.985, y, .230), (-1.078, -.612 - .007 * i, .232), (-1.096, -.545 - .007 * i, .256), (-1.142, -.470 - .007 * i, .262), (-1.205, -.428, .264 + .008 * i)]
        pts += [(-1.350, -.428, .300 + .008 * i)] + ([(-1.390, -.430, .345), (-1.400, -.530, .350), (-1.420, -.560, .505)] if i == 0 else [(-1.372, -.420, .455), (-1.380, .420, .455), (-1.400, .530, .455), (-1.420, .560, .505)])
        k.add('steel_bright', tube(pts, r, 5, .025, 60))
    k.add('plastic_dark', *[box((x, -.656, .250), (.016, .030, .050)) for x in (-.85, -.50, -.15, .20, .60)])
    for f, (x, g) in enumerate(((1.452, -1), (-1.420, 1))):                 # flexible hoses to the calipers
        p = (x, .545, .500) if f == 0 else (x, .600, .512); q = (1.600 - .165, .800, .455) if f == 0 else (-1.600 + .165, .800, .455)
        h.add('rubber', tube([p, (p[0], p[1] + .040, p[2] - .020), (q[0], .700, .420), (q[0], .765, .440), q], .0055, 7, .05, 24)); h.add('steel_bright', hexbolt(np.array(p) - Y * .010, Y, .008), rod(np.array(p) - Y * .012, np.array(p) + Y * .012, .0055, 6))
        h.add('steel_dark', box((p[0], p[1] - .017, p[2]), (.030, .014, .026), .002))
    return k.merge(h).merge(h.mirrored())


def booster():
    k = Kit(); o = np.array([1.026, .372, .735])
    k.add('steel_dark', turn([(0, 0), (.070, 0), (.092, .012), (.104, .034), (.106, .044), (.110, .046), (.110, .054), (.104, .056), (.092, .078), (.060, .094), (.034, .098), (.034, .106), (0, .106)], o, X, 26), a=40)
    k.add('steel_bright', *[rod(o + [-.004, a, b], o + [.014, a, b], .005, 6) for a in (-.04, .04) for b in (-.04, .04)])
    k.add('alu_cast', turn([(.030, .104), (.030, .114), (.0195, .118), (.0195, .222), (.017, .226), (0, .226)], o, X, 16), box(o + [.108, 0, 0], (.010, .078, .030), .003))
    k.add('steel_bright', *[hexbolt(o + [.113, s * .030, 0], X, .008) for s in (-1, 1)], *[hexbolt(o + [x, -.0195, .0], -Y, .007) for x in (.150, .200)])
    r = o + np.array([.160, 0, .052])                                      # fluid reservoir
    k.add('plastic_dark', turn([(.026, .008), (.028, .010), (.028, .026), (.024, .028), (0, .028)], r + [.018, 0, .014], Z, 14)); k.add('body_inner', box(r + [-.002, 0, 0], (.110, .052, .044), .010)); k.add('hose_black', *[rod(r + [x, 0, -.040], r + [x, 0, -.020], .009, 8) for x in (-.020, .032)])
    k.add('plastic_dark', box(o + [.066, -.062, .058], (.034, .030, .022), .002, X, unit((0, .7, .7))))      # position sensor plug
    return k


def parking_motor():
    k = Kit(); c = np.array([-1.427, .764, .3735])
    k.add('plastic_dark', turn([(0, 0), (.021, 0), (.023, .003), (.023, .040), (.020, .044)], c, Y, 16), box(c + [.016, .020, -.034], (.040, .034, .044), .006), box(c + [.030, .012, -.062], (.020, .016, .016), .002))
    k.add('alu_cast', turn([(.027, .042), (.027, .052), (0, .052)], c, Y, 16)); k.add('steel_dark', *[hexbolt(c + [.022 * np.cos(t), .042, .022 * np.sin(t)], -Y, .0045) for t in (.6, 2.7, 4.7)]); k.add('hose_black', tube([c + [.030, .008, -.066], c + [.032, -.020, -.070], c + [.010, -.070, .010], c + [.004, -.120, .110], c + [.0, -.170, .140]], .0038, 5, .03, 30))
    return k


def components():
    FACET['error'] = .0022
    out = []
    def A(g, id, name, *a, **k): out.append(part(id, name, g, *a, **k))
    S, B, C = 'suspension', 'brakes', 'chassis'
    A(C, 'front_subframe', 'Front subframe', front_subframe(), (.06, 0, -.62), 'A cast and welded aluminium frame under the engine that carries the lower arms, steering rack and engine mounts.', 'Gives the front suspension a stiff base and keeps road noise away from the cabin through four rubber mounts.', 'Cast and extruded aluminium', {'Body mounts': '4, rubber', 'Carries': 'Engine, steering, lower arms'})
    A(C, 'rear_subframe', 'Rear subframe', rear_subframe(), (-.06, 0, -.40), 'The frame between the rear wheels that holds the differential, the lower arms and the rear steering actuator.', 'Isolates the rear axle from the body and keeps the wheels precisely located.', 'Cast and extruded aluminium', {'Body mounts': '4, rubber', 'Carries': 'Differential, lower arms, rear steering'})
    for f, F in (('front', 1), ('rear', 0)):
        T = f.capitalize()
        for t, s in (('left', 1), ('right', -1)):
            A(S, f'lower_control_arm_{f}_{t}', f'{T} {t} lower control arm', lower_arm(F).side(s), (0, s * .55, -.30), f'The lower arm that links the {f} {t} wheel carrier to the subframe through two rubber bushes and a ball joint.', 'Guides the wheel up and down and carries ' + ('the damper fork.' if F else 'the air spring.'), 'Forged aluminium', {'Section': 'I-beam forging', 'Joints': '2 bushes, 1 ball joint'})
            A(S, f'upper_control_arm_{f}_{t}', f'{T} {t} upper control arm', upper_arm(F).side(s), (0, s * .55, .22), f'A slim forged arm above the {f} {t} half shaft.', 'Works with the lower arm to keep the tyre flat on the road when the body leans.', 'Forged aluminium', {'Layout': 'Double wishbone', 'Joints': '2 bushes, 1 ball joint'})
            A(S, f'upright_{f}_{t}', f'{T} {t} upright and hub', upright(F).side(s), (0, s * .78, 0), f'The casting that holds the {f} {t} wheel bearing, hub, brake caliper and splash shield.', 'Joins the wheel to the suspension arms' + (' and turns it when you steer.' if F else ' and lets it steer by up to 5 degrees.'), 'Cast aluminium, steel hub', {'Bearing': 'Sealed double-row', 'Sensor': 'Wheel speed'})
            A(S, f'air_spring_damper_{f}_{t}', f'{T} {t} air spring and damper', air_strut(F).side(s), (0, s * .55, .62), f'A rubber air spring wrapped round an adjustable damper at the {f} {t} wheel.', 'Holds the car level under any load and changes damping within milliseconds to suit the road.', 'Aluminium piston and top mount, reinforced rubber bellows, steel damper tube', {'Spring': 'Air, height adjustable', 'Damping': 'Electronic, continuously adaptive'}, illustrative=True)
        A(S, f'anti_roll_bar_{f}', f'{T} anti-roll bar', anti_roll_bar(F), ((.42, 0, -.40) if F else (-.42, 0, -.18)), f'A spring-steel bar that links the left and right {f} wheels.', 'Twists when the body leans in a bend and pushes back to keep the car flatter.', 'Tubular spring steel', {'Diameter': '25 mm', 'Links': '2 drop links'})
    A(S, 'steering_rack', 'Electric steering rack', steering_rack(), (.40, 0, -.22), 'The steering gear across the front subframe, with its electric motor and control unit alongside.', 'Turns the steering wheel movement into sideways movement of the tie rods, with electric help.', 'Cast aluminium housing, steel rack', {'Assistance': 'Electric, speed dependent', 'Position': 'Ahead of the front axle'}, illustrative=True)
    A(S, 'rear_steering_actuator', 'Rear steering actuator', rear_steer(), (-.42, 0, -.34), 'A small electric steering unit on the rear subframe.', 'Turns the rear wheels against the fronts at low speed for easier parking, and with them at high speed for stability.', 'Cast aluminium housing with electric motor', {'Rear steering angle': 'Up to 5 degrees', 'Supply': '48 V'}, illustrative=True)
    for t, s in (('left', 1), ('right', -1)):
        A(S, f'tie_rod_front_{t}', f'Front {t} tie rod', tie_rod(1).side(s), (.20, s * .52, -.16), f'The adjustable rod between the steering rack and the front {t} upright.', 'Pushes and pulls the upright to steer the wheel.', 'Forged steel', {'Adjustment': 'Threaded, for toe angle'})
        A(S, f'toe_link_rear_{t}', f'Rear {t} toe link', tie_rod(0).side(s), (-.24, s * .52, -.18), f'The rod between the rear steering actuator and the rear {t} upright.', 'Sets the direction of the rear wheel and steers it when the actuator moves.', 'Forged steel', {'Adjustment': 'Threaded, for toe angle'})
    A(S, 'steering_column_shaft', 'Lower steering shaft', column(), (-.06, .46, .20), 'A telescopic shaft with two universal joints that runs from the firewall, past the engine, to the steering rack.', 'Carries the driver\'s steering input to the rack and folds up in a frontal impact.', 'Steel, with a rubber firewall seal', {'Joints': '2 universal joints', 'Safety': 'Collapsible section'})
    A(B, 'brake_booster', 'Brake booster and master cylinder', booster(), (-.10, .34, .62), 'The round vacuum booster on the firewall with the master cylinder and fluid reservoir in front of it.', 'Multiplies the driver\'s pedal effort and turns it into hydraulic pressure for all four brakes.', 'Pressed steel shell, aluminium cylinder, polymer reservoir', {'Circuits': '2, separate', 'Position': 'Driver side of the firewall'})
    A(B, 'brake_lines', 'Brake lines and stability control unit', brake_lines(), (0, -.10, -.30), 'The network of pipes and flexible hoses to the four calipers, fed by the valve block of the stability control system.', 'Carries brake pressure to each wheel. The valve block can brake any wheel on its own to prevent skids.', 'Copper-nickel pipe, reinforced rubber hoses, aluminium valve block', {'Brake circuits': '2', 'Functions': 'Anti-lock, stability and traction control'})
    for t, s in (('left', 1), ('right', -1)):
        A(B, f'parking_brake_motor_{t}', f'{t.capitalize()} electric parking brake motor', parking_motor().side(s), (.10, s * .66, .10), f'A small geared motor on the back of the rear {t} caliper.', 'Clamps the brake pads when you press the parking brake switch.', 'Polymer housing, steel gears', {'Operation': 'Automatic when the car is parked'})
    return out
