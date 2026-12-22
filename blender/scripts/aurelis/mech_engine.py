"""The hot-vee twin-turbo V8. Engine coordinates: x forward, y left, z up from the crank centre."""
from .mech_parts import *
from .meshops import resample

S = np.sqrt(.5)
PITCH = .0935
CYL = (np.arange(4) - 1.5) * PITCH
DX = .010                                   # bank offset so two rods share each crankpin
DECK, STROKE, ROD, COMP = .213, .0901, .138, .030
L0, L1 = -.2225, .2225                      # rear and front faces of the block
BELT_X = .300
EX_CAM, IN_CAM = (-.042, .335), (.024, .335)


def bank(m): return put(m, (DX, 0, 0), X, (0, S, -S), (0, S, S))        # (x, outboard, along bore) -> engine


def bp(x, u, w): return np.array([x + DX, S * (u + w), S * (w - u)])


def bn(u, w): return unit(np.array([0, S * (u + w), S * (w - u)]))


def lr(kit, s, shift=True):
    """The left-hand kit, or its mirror image on the right bank, placed in the car."""
    if s < 0:
        kit = kit.mirrored()
        if shift: kit.map(lambda m: m.moved((-2 * DX, 0, 0)))
    return kit.map(eng)


def sheet_walls(line, x0, x1):
    """Open wall following a (y, z) polyline from x0 to x1."""
    q = np.asarray(line, float); n = len(q)
    P = [np.column_stack([np.full(n, x), q]) for x in (x0, x1)]
    return Mesh(np.concatenate(P), [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)])


# ------------------------------------------------------------------ bottom end
def block():
    k = Kit()
    outer = [(.2058, .0955), (.199, .076), (.152, .022), (.139, .000), (.136, -.046), (.155, -.050), (.155, -.065)]
    inner = [(0, .128), (.046, .134), (.071, .165), (.0955, .2058)]
    mir = lambda q: [(-y, z) for y, z in q[::-1]]
    left = sheet_walls(outer, L0, L1)
    k.add('alu_cast', left, left.mirrored(), sheet_walls(mir(inner)[:-1] + inner, L0, L1), a=40)
    sec = np.array(inner + outer + mir(outer) + mir(inner)[:-1])
    for x, s in ((L0, 1), (L1, -1)):
        m = Mesh(np.column_stack([np.full(len(sec), x), sec]), [tuple(range(len(sec)))])
        k.add('alu_cast', m if s > 0 else flipped(m))
    # decks with open bores, liners, water and bolt passages
    for side in (1, -1):
        d = Kit()
        for i, c in enumerate(CYL):
            a = L0 - DX if i == 0 else c - PITCH / 2
            b = L1 - DX if i == 3 else c + PITCH / 2
            d.add('alu_machined', put(flat(*cellhole(a, b, -.078, .078, (c, 0), .0425, 24), (0, 0, DECK), X, Y), (0, 0, 0)))
            d.add('steel_bright', turn([(.0465, 0), (.0460, .0009), (.0422, .0009), (.0420, -.002), (.0420, -.115)], (c, 0, DECK), Z, 24))
            q = np.radians([20, 70, 110, 160, 200, 250, 290, 340])
            for t in q:
                e = np.array([np.cos(t), np.sin(t)]) * .0545
                if abs(e[0]) < PITCH / 2 - .004: d.add('void', flat(oval(.011, .006, 6, 2), [tuple(range(6))], (c + e[0], e[1], DECK + .0004), X, Y))
        for c in np.append(CYL - PITCH / 2, CYL[-1] + PITCH / 2):
            for u in (-.066, .066): d.add('void', flat(oval(.012, .012, 6, 2), [tuple(range(6))], (c, u, DECK + .0004), X, Y))
        d.map(bank)
        k.merge(d if side > 0 else d.mirrored().map(lambda m: m.moved((-2 * DX, 0, 0))))
    # main bearing walls
    arc = [(.036 * np.cos(t), .036 * np.sin(t)) for t in np.linspace(np.pi, 0, 9)]
    web = [(.134, -.060), (.136, .0), (.105, .070), (-.105, .070), (-.136, .0), (-.134, -.060), (-.036, -.060)] + arc + [(.036, -.060)]
    for i in range(5):
        x = (i - 2) * PITCH
        k.add('alu_cast', slab(web, .016, (x - .008, 0, 0), Y, Z))
    side = Kit()
    wn = unit((0, .753, -.657))
    for x in np.linspace(-.187, .187, 5):                                  # skirt and bank ribs
        side.add('alu_cast', rib((x, .1365, -.046), (x, .1395, .000), .013, .010, Y, .011), rib((x, .139, .000), (x, .1985, .073), .010, .010, wn, .004))
    side.add('alu_cast', rib((L0 + .01, .1385, -.020), (L1 - .01, .1385, -.020), .008, .008, Y))
    for x in CYL:                                                         # core plugs
        side.add('steel_bright', turn([(.020, -.004), (.020, .003), (.017, .003), (.015, .000), (0, .000)], (x, .1755, .049), wn, 14))
    side.add('alu_cast', box((0, .150, -.030), (.090, .034, .050), .006))   # mount boss
    side.add('alu_cast', *[turn([(.011, 0), (.011, .014), (0, .014)], (x, .1355, -.052), Y, 8) for x in (-.14, .14)])
    k.merge(side).merge(side.mirrored())
    # valley: oil separator plate, knock sensors, feed pipe
    k.add('alu_machined', slab(fillet([(-.165, -.036), (.165, -.036), (.165, .036), (-.165, .036)], .014, 4), .007, (0, 0, .134), X, Y, .0015))
    k.add('alu_cast', *[rib((x, -.028, .141), (x, .028, .141), .004, .006) for x in np.linspace(-.13, .13, 7)])
    k.add('steel_dark', *bolts([(x, y, .141) for x in (-.155, -.05, .05, .155) for y in (-.029, .029)], Z, .0052))
    # rear flange for the gearbox
    t = np.linspace(0, 2 * np.pi, 33)[:-1]
    o = np.stack([np.cos(t), np.sin(t)], -1); r = np.where(np.sin(t) < -.35, .158, .168)[:, None]
    k.add('alu_cast', annulus(o * r, o * .128, .014, (L0 - .0142, 0, 0), Y, Z, .002))
    return k


def crank():
    k = Kit()
    r = STROKE / 2
    throws = np.radians([0, 90, 270, 180])                                 # cross-plane crank
    k.add('steel_bright', *[turn([(.028, -.0145), (.032, -.0125), (.032, .0125), (.028, .0145)], ((i - 2) * PITCH, 0, 0), X, 16) for i in range(5)])
    k.add('steel_dark', turn([(0, 0), (.022, 0), (.022, .055), (.018, .058), (.018, .085), (0, .085)], (.196, 0, 0), X, 14),
          turn([(0, 0), (.040, 0), (.040, .030), (0, .030)], (-.228, 0, 0), X, 16))
    fan = np.radians(np.linspace(200, 340, 9))
    web = np.array([(.030, -.012), (.031, .040), (.024, .062), (0, .072), (-.024, .062), (-.031, .040), (-.030, -.012)]
                   + [(.076 * np.cos(t), .076 * np.sin(t)) for t in fan])
    th0 = np.radians(35)                                                   # crank angle shown
    for i, q in enumerate(throws):
        x = CYL[i]; a = q + th0
        e, f = np.array([0, np.sin(a), np.cos(a)]), np.array([0, np.cos(a), -np.sin(a)])
        c = np.array([x, 0, 0]) + e * r
        k.add('steel_bright', turn([(.0265, -.021), (.0265, .021)], c, X, 14))
        for s in (-1, 1):
            k.add('steel_dark', slab(web, .0115, (x + s * .0265 - .00575, 0, 0), f, e, .0015, both=False))
        for s, dx in ((1, DX), (-1, -DX)):                                 # one rod and piston per bank
            ax = np.array([0, s * S, S])
            ct = e @ ax
            d = r * ct + np.sqrt(ROD ** 2 - r * r * (1 - ct * ct))
            pin = np.array([x + dx, 0, 0]) + ax * d
            big = np.array([x + dx, 0, 0]) + e * r
            u = unit(pin - big); v = np.cross(u, X)
            k.add('steel_dark', turn([(.0268, -.0088), (.0365, -.0088), (.0365, .0088), (.0268, .0088)], big, X, 12), turn([(.0105, -.0095), (.0165, -.0095), (.0165, .0095), (.0105, .0095)], pin, X, 8))
            m = np.array([(-.0125, .033), (.0125, .033), (.0085, .124), (-.0085, .124)])
            k.add('steel_dark', slab(m, .013, big - X * .0065, v, u, .0012), box(big - u * .034, (.017, .044, .012), .002, X, v))
            k.add('steel_bright', *[hexbolt(big - u * .040 + v * y, -u, .0045) for y in (-.024, .024)])
            pr = [(0, .010), (.0375, -.028), (.0408, -.028)]
            pr += [(.0412, .0110), (.0384, .0135), (.0384, .0175), (.0412, .0200)]            # ring belt
            pr += [(.0412, COMP), (.031, COMP), (.027, COMP - .004), (0, COMP - .004)]
            k.add('alu_machined', turn(pr, pin, ax, 14), a=40)
    # flexplate with ring gear and torque converter bolts
    k.add('steel_dark', gear((-.243, 0, 0), X, 0.146, 28, .009, depth=.005))
    k.add('steel_bright', turn([(.060, 0), (.112, .001), (.116, .004)], (-.2375, 0, 0), X, 24),
          *bolts([(-.2385, .045 * np.cos(t), .045 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 9)[:-1]], X, .0065))
    k.add('void', *[flat(oval(.026, .026, 10, 2), [tuple(range(10))], (-.2378, .088 * np.cos(t), .088 * np.sin(t)), Y, Z) for t in np.linspace(0, 2 * np.pi, 7)[:-1]])
    return k


def oil_pan():
    k = Kit()
    rg = lambda x0, x1, y, z, r: np.column_stack([rbox(x1 - x0, 2 * y, r, 2) + [(x0 + x1) / 2, 0], np.full(12, z)])
    k.add('alu_cast', skin([rg(-.2225, .262, .156, -.0655, .016), rg(-.2225, .262, .156, -.0755, .016), rg(-.214, .254, .144, -.079, .016),
                            rg(-.205, .246, .138, -.125, .030), rg(-.150, .238, .124, -.150, .034), rg(-.120, .228, .112, -.198, .030),
                            rg(-.112, .220, .104, -.205, .026)], cap0=False), a=40)
    k.add('alu_cast', *[rib((-.10, y, -.204), (.208, y, -.204), .007, .005, -Z) for y in np.linspace(-.085, .085, 7)])
    side = Kit()
    for x in np.linspace(-.19, .10, 6): side.add('alu_cast', rib((x, .1435, -.079), (x, .137, -.126), .010, .007, Y, .003))
    side.add('steel_dark', *bolts([(x, .1505, -.0757) for x in np.linspace(-.208, .248, 8)], -Z, .0058))
    k.merge(side).merge(side.mirrored())
    x, _, z = ei(1.60, 0, .295)                                            # tube that carries the right front drive shaft through the sump
    k.add('alu_cast', rod((x, -.178, z), (x, .150, z), .036, 16, .003))
    k.add('alu_machined', ring((x, -.180, z), Y, .018, .034, .012, 16, .002))
    k.add('alu_cast', *[rib((x + .034 * a, -.176, z + .034 * b), (x + .034 * a, -.125, z + .034 * b), .012, .007, (a, 0, b), .020) for a, b in ((1, 0), (-1, 0), (0, 1))])
    k.add('steel_bright', turn([(.013, 0), (.013, .004), (.008, .004), (.008, .010), (0, .010)], (.08, .0, -.205), -Z, 10))
    k.add('plastic_dark', turn([(.022, 0), (.022, .008), (.012, .010), (.012, .024), (0, .024)], (-.03, -.107, -.175), (0, -1, -.2), 12))
    return k


def filter_housing():
    k = Kit(); c = np.array([-.165, -.208, 0])
    k.add('alu_cast', turn([(0, -.055), (.030, -.055), (.034, -.050), (.034, .030), (.038, .032), (.038, .044), (0, .044)], c, Z, 18))
    k.add('alu_cast', *[rib(c + [.033 * np.cos(t), .033 * np.sin(t), -.046], c + [.033 * np.cos(t), .033 * np.sin(t), .032], .004, .005, (np.cos(t), np.sin(t), 0)) for t in np.radians([200, 240, 280, 320, 0])])
    k.add('plastic_dark', turn([(.036, .044), (.036, .056), (.030, .062), (.016, .062), (.016, .070), (0, .070)], c, Z, 18), hexbolt(c + [0, 0, .070], Z, .012))
    k.add('alu_cast', box(c + [.006, .034, .004], (.060, .050, .060), .008))
    o = np.array([-.086, -.186, .002])                                     # plate-type oil cooler
    k.add('alu_machined', *[slab(rbox(.058, .078, .012, 2), .0042, o + [0, -.020 - i * .0062, 0], X, Z, .0012) for i in range(7)])
    k.add('alu_cast', slab(rbox(.052, .070, .010, 2), .060, o + [0, .024, 0], X, Z), box((-.125, -.184, .004), (.040, .036, .044), .005))
    k.add('alu_machined', *[turn([(.011, 0), (.011, .014), (.013, .015), (.013, .019), (.008, .019)], o + [0, -.063, z], -Y, 12) for z in (-.022, .022)])
    k.add('steel_dark', *bolts([c + [.030 * a, .012, z] for a in (-1, 1) for z in (-.018, .028)], -Y, .0055))
    return k


# ------------------------------------------------------------------ heads
def head():
    k = Kit()
    sec = [(.078, .2135), (.098, .243), (.098, .262), (.062, .335), (.053, .335), (.049, .319), (-.066, .319), (-.080, .335), (-.090, .335), (-.084, .300), (-.080, .245), (-.078, .2135)]
    k.add('alu_cast', slab(sec, .430, (-.215, 0, 0), Y, Z, .003), a=40)
    for x in (-.215, .201): k.add('alu_cast', slab([(.053, .318), (.053, .335), (-.080, .335), (-.080, .318)], .014, (x, 0, 0), Y, Z))
    lobe = np.array([(.0150, .002), (.0070, .0225), (-.0070, .0225), (-.0150, .002), (-.0095, -.0125), (.0095, -.0125)])
    for j, (u, w) in enumerate((EX_CAM, IN_CAM)):                          # camshafts
        k.add('steel_bright', rod((-.212, u, w), (.232, u, w), .0115, 10))
        for i, c in enumerate(CYL):
            t = np.radians([40, 130, 310, 220][i] + 110 * j)
            f, g = np.array([0, np.cos(t), np.sin(t)]), np.array([0, -np.sin(t), np.cos(t)])
            k.add('alu_machined', *[slab(lobe, .0115, (c + d, u, w), f, g) for d in (-.026, .014)])
        k.add('alu_cast', *[box((x, u, w + .010), (.016, .040, .017), .003) for x in CYL])
        k.add('steel_dark', *bolts([(x, u + d, w + .0185) for x in CYL for d in (-.015, .015)], Z, .0042))
    pn = unit((0, .9, .44)); pt = np.cross(pn, X)                          # intake face
    pc = np.array([0, .0803, .2985])
    k.add('alu_machined', slab(rbox(.408, .050, .010, 2), .004, pc - pn * .001, -X, pt, .001))
    for c in CYL:
        k.add('void', *[flat(oval(.022, .030, 10, 3), [tuple(range(10))], pc + pn * .0033 + [c + d, 0, 0], -X, pt) for d in (-.0135, .0135)])
        o = np.array([c, -.0815, .272])                                    # exhaust ports
        k.add('alu_machined', slab(oval(.058, .044, 14, 3), .0075, o, X, Z, .001))
        k.add('void', flat(oval(.040, .026, 12, 2.6), [tuple(range(12))], o + [0, -.0078, 0], X, Z))
        k.add('steel_dark', *[rod(o + [d, -.006, e], o + [d, -.022, e], .0035, 6) for d, e in ((-.026, .017), (.026, -.017))])
        w0 = .2133                                                         # combustion face: chamber, four valves, spark plug
        k.add('alu_machined', turn([(.0425, 0), (.041, -.001), (.040, -.0035), (0, -.0035)], (c, 0, w0), -Z, 18))
        for u, r in ((-.018, .0140), (.019, .0163)):
            k.add('steel_heat' if u < 0 else 'steel_bright', *[turn([(r, 0), (r * .9, .0016), (0, .0010)], (c + d, u, w0 + .0028), -Z, 12) for d in (-.0172, .0172)])
        k.add('steel_dark', turn([(.0065, 0), (.0065, .002), (.002, .003), (0, .006)], (c, 0, w0 + .003), -Z, 8))
        k.add('steel_dark', *[hexbolt((c + PITCH / 2, -.0835, .240), -Y, .005)])
    for x in CYL[:-1] + PITCH / 2:                          # outer ribs
        k.add('alu_cast', rib((x, .080, .2165), (x, .098, .245), .008, .008, (0, .85, -.5)), rib((x, -.079, .222), (x, -.084, .300), .008, .008, -Y))
    # high-pressure fuel rail and injector heads
    k.add('steel_bright', tube([(-.165, .108, .234), (.175, .108, .234), (.200, .112, .250)], .0072, 8, .012))
    for c in CYL:
        k.add('steel_bright', rod((c, .092, .247), (c, .109, .233), .0085, 8, .001))
        k.add('plastic_dark', box((c + .016, .104, .246), (.014, .012, .014), .002))
    k.add('steel_dark', *[box((x, .101, .240), (.012, .012, .012)) for x in (CYL[:-1] + PITCH / 2)])
    k.add('steel_bright', turn([(.020, 0), (.020, .003), (.016, .003), (.014, .001), (0, .001)], (-.215, .030, .272), -X, 14))      # core plug
    return k.map(bank)


def cam_cover(left):
    k = Kit()
    sec = [(.066, .3355), (.073, .337), (.073, .344), (.061, .348), (.056, .371), (.045, .384), (.020, .386), (.014, .380), (-.034, .380), (-.040, .386), (-.066, .386), (-.081, .374), (-.086, .348), (-.097, .344), (-.097, .337), (-.090, .3355)]
    k.add('alu_cast', slab(sec, .432, (-.216, 0, 0), Y, Z, .0035), a=40)
    for x in np.linspace(-.200, .200, 5):                                  # screw bosses
        for u in (-.0905, .0665):
            k.add('alu_cast', turn([(.0085, .336), (.0085, .3505), (0, .3505)], (x, u, 0), Z, 8)); k.add('steel_dark', hexbolt((x, u, .3505), Z, .0056))
    for x in np.append(CYL[:-1] + PITCH / 2, [-.200, .200]):
        k.add('alu_cast', rib((x, -.076, .377), (x, -.040, .385), .005, .006), rib((x, .020, .385), (x, .052, .376), .005, .006))
    k.add('alu_cast', rib((-.205, -.053, .3855), (.205, -.053, .3855), .004, .007), rib((-.205, .032, .3848), (.205, .032, .3848), .004, .007))
    for c in CYL:                                                          # coil packs
        o = np.array([c, -.010, .380])
        k.add('plastic_dark', turn([(.0165, 0), (.0165, .004), (.013, .007)], o, Z, 12), slab(fillet([(-.018, -.022), (.018, -.022), (.018, .016), (.010, .026), (-.010, .026), (-.018, .016)], .005, 2), .019, o + [0, 0, .005], X, Y, .0025, both=False),
              box(o + [0, .029, .013], (.019, .012, .013), .002))
        k.add('steel_bright', turn([(.0055, 0), (.0055, .020), (0, .020)], o + [.0, -.018, .0065], Z, 8)); k.add('steel_dark', hexbolt(o + [0, -.018, .0265], Z, .0048))
        k.add('hose_black', tube([o + [0, .034, .014], o + [.004, .046, .016], o + [.014, .050, .014]], .004, 6, .008))
    k.add('hose_black', tube([(-.185, .040, .394), (.175, .040, .394), (.200, .034, .392)], .0065, 8, .014))
    k.add('plastic_dark', *[box((x, .040, .390), (.010, .020, .012)) for x in (-.165, -.02, .10)])
    if left:                                                               # oil filler
        q = np.array([.168, -.052, .385])
        k.add('alu_cast', turn([(.024, 0), (.022, .008), (0, .008)], q, Z, 14)); k.add('plastic_dark', gear(q + [0, 0, .016], Z, .0235, 10, .016, depth=.0018), turn([(.018, .024), (.016, .027), (0, .027)], q, Z, 14))
    else:                                                                  # crankcase breather
        q = np.array([.150, -.056, .384])
        k.add('plastic_dark', box(q + [0, 0, .010], (.060, .034, .020), .005)); k.add('hose_black', tube([q + [.026, 0, .012], q + [.052, 0, .012], q + [.066, -.030, -.006]], .008, 8, .02))
    return k.map(bank)


# ------------------------------------------------------------------ gas exchange
TC = np.array([0, .098, .360])                                             # turbocharger axis (left)


def turbo():
    k = Kit(); c = TC
    v, (o, d, r) = volute(c + [.060, 0, 0], X, Z, .031, .008, .020, .036, 1, 10, 16, 180 - 360 * .86)
    k.add('alu_cast', v, a=60)
    b = c + [.066, 0, 0]
    k.add('alu_machined', turn([(.045, -.004), (.043, .010), (.032, .018), (.0305, .046), (.0345, .049), (.0345, .056), (.0310, .058), (.0275, .058), (.0258, .020), (.0258, .004)], b, X, 20))
    k.add('alu_machined', *impeller(c + [.050, 0, 0], X, .0245, .034, .032, 9), a=50)
    k.add('alu_cast', turn([(0, .034), (.030, .034), (.050, .037), (.052, .040), (.052, .047), (.044, .049)], c, X, 20))
    k.add('steel_dark', *bolts([c + [.0345, .046 * np.cos(t), .046 * np.sin(t)] for t in np.linspace(0, 2 * np.pi, 7)[:-1]], -X, .0045))
    k.add('alu_cast', turn([(.026, -.052), (.026, -.040), (.020, -.034), (.0185, -.006), (.0185, .014), (.022, .022), (.030, .034)], c, X, 16))
    k.add('steel_dark', box(c + [-.004, 0, .020], (.030, .024, .012), .003), box(c + [-.004, 0, -.020], (.030, .026, .012), .003))
    v, (o2, d2, r2) = volute(c + [-.085, 0, 0], X, Z, .028, .009, .020, .038, 1, 10, 16, 180 - 360 * .86)
    k.add('steel_heat', v, a=60)
    k.add('steel_heat', turn([(.030, -.050), (.044, -.052), (.046, -.056), (.046, -.062), (.040, -.066)][::-1], c, X, 20),
          turn([(.026, 0), (.029, 0), (.031, .003), (.031, .030), (.041, .042), (.041, .062)], c + [-.150, 0, 0], X, 20),
          turn([(.026, .034), (.026, 0)], c + [-.150, 0, 0], X, 20))
    k.add('steel_dark', *impeller(c + [-.092, 0, 0], -X, .0235, .025, .026, 9), a=50)
    for x, rr in ((-.056, .047), (-.147, .034)):                           # V-band clamps
        k.add('steel_bright', turn([(rr, -.006), (rr + .0035, -.004), (rr + .0035, .004), (rr, .006)], c + [x, 0, 0], X, 20), box(c + [x, .012, rr + .007], (.010, .022, .009), .001), rod(c + [x, -.006, rr + .007], c + [x, .034, rr + .007], .0025, 6))
    k.add('steel_heat', slab(fillet([(-.030, -.028), (.030, -.028), (.030, .028), (-.030, .028)], .009, 3), .008, o2 - [0, 0, .008], X, Y, .001))
    k.add('steel_dark', *bolts([o2 + [a * .023, b_ * .021, 0] for a in (-1, 1) for b_ in (-1, 1)], Z, .005))
    w = c + [.004, .062, .036]                                             # electric wastegate actuator, rod and lever
    k.add('plastic_dark', turn([(0, 0), (.017, 0), (.019, .003), (.019, .034), (.015, .040), (0, .040)], w, X, 14), box(w + [.018, .0, .020], (.022, .016, .012), .002))
    k.add('steel_bright', rod(w, w + [-.066, -.006, -.006], .003, 6)); k.add('steel_heat', rib(w + [-.066, -.002, -.006], c + [-.070, .036, .014], .004, .012, X), rod(c + [-.060, .036, .014], c + [-.082, .036, .014], .007, 8))
    k.add('steel_dark', rib(c + [.040, .046, .018], w + [.020, -.012, -.010], .004, .018, X))
    k.add('steel_bright', tube([c + [-.002, 0, .027], c + [-.002, -.010, .046], c + [-.030, -.062, .040], (c[0] - .030, .020, .290), (-.030, .020, .150)], .0038, 6, .012))
    k.add('steel_bright', tube([c + [-.006, .004, -.026], (-.006, .096, .300), (-.006, .040, .235), (-.006, .030, .150)], .0075, 8, .016), hexbolt(c + [-.002, 0, .025], Z, .007))
    k.add('steel_bright', tube([c + [.004, .012, -.020], (.012, .118, .312), (.016, .060, .250), (.020, .052, .150)], .0045, 6, .012))
    return k


def ex_manifold():
    k = Kit(); y0, z0 = .070, .206
    k.add('steel_heat', tube([(-.128, y0, z0), (.128, y0, z0)], [.0165, .019, .019, .017], 10, R=.02), a=60)
    for x in (-.128, .128): k.add('steel_heat', turn([(.0172, 0), (.014, .010), (0, .014)], (x, y0, z0), (np.sign(x), 0, 0), 10), a=70)
    for c in CYL:
        p = bp(c, -.0892, .272); n = np.array([0, -S, S])
        k.add('steel_heat', tube([p, p + n * .030, (c + DX * .5, y0 + .012, z0 + .012), (c + DX * .5, y0, z0)], .0155, 10, .024, 28), a=60)
        k.add('steel_dark', slab(oval(.062, .048, 14, 3), .0070, p, X, np.cross(n, X), .001))
        k.add('steel_bright', *[hexbolt(p + n * .0068 + X * a + np.cross(n, X) * b, n, .0055) for a, b in ((-.026, .017), (.026, -.017))])
    e = np.array([-.085, .049, .3155])
    k.add('steel_heat', tube([(-.085, y0, z0 + .006), (-.085, y0 - .001, z0 + .040), e + [0, 0, -.030], e - [0, 0, .001]], .0175, 10, .03, 24), a=60)
    k.add('steel_heat', slab(fillet([(-.030, -.028), (.030, -.028), (.030, .028), (-.030, .028)], .009, 3), .007, e - [0, 0, .008], X, Y, .001))
    k.add('steel_heat', *[turn([(.0205, -.004), (.0215, 0), (.0205, .004)], (x, y0, z0), X, 12) for x in (-.047, .0, .047)])   # weld beads
    return k


PL = np.array([.374, .192])                                                # plenum centre line (y, z)


def intake():
    k = Kit(); y, z = PL
    pf = rbox(.074, .090, .030, 3)
    k.add('cover_black', skin([np.column_stack([np.full(len(pf), x), pf * s + [y, z]]) for x, s in ((-.200, .62), (-.196, .80), (-.182, .97), (-.172, 1.), (.165, 1.), (.182, .96), (.198, .80), (.216, .78))]), a=50)
    for x in np.linspace(-.140, .140, 6):                                  # moulded bands
        k.add('cover_black', skin([np.column_stack([np.full(len(pf), x + d), pf * q + [y, z]]) for d, q in ((-.0036, .99), (0, 1.05), (.0036, .99))], False, False))
    pn = np.array([0, *(S * np.array([.9 + .44, .44 - .9]))]); pn = unit(pn)
    for c in CYL:
        p = bp(c, .0803, .2985) + pn * .003
        o = oval(.050, .036, 10, 3)
        rings = []
        path = bend([p, p + pn * .022, (c + DX, .322, .150), (c + DX, y - .010, z - .012)], .030, 30)
        T, A, B = frames(path, up=np.array([1., 0, 0]))
        for i in range(len(path)): rings.append(path[i] + X * o[:, :1] + unit(np.cross(T[i], X)) * o[:, 1:])
        k.add('cover_black', skin(rings), a=60)
    p0 = bp(0, .0803, .2985) + pn * .0032
    up = unit(np.cross(X, pn)); up = up if up[2] > 0 else -up
    ax = np.cross(up, pn)
    k.add('cover_black', slab(rbox(.410, .054, .010, 2), .008, p0, ax, up, .0015))
    k.add('steel_bright', *[hexbolt(p0 + X * x + up * b + pn * .008, pn, .0060) for x in np.append(CYL - PITCH / 2, .187) for b in (.021,)])
    k.add('steel_dark', *[box((x, y + .0385, z + .012), (.012, .006, .040), .001) for x in (-.10, .10)])
    k.add('plastic_dark', box((-.060, y - .004, z + .052), (.038, .026, .016), .004), box((-.060, y - .004, z + .064), (.018, .016, .012), .002))
    k.add('steel_bright', *[hexbolt((-.060 + a, y - .004, z + .0605), Z, .0042) for a in (-.0145, .0145)])
    k.add('hose_black', tube([(.06, y - .012, z + .042), (.06, y - .02, z + .066), (.10, y - .055, z + .070)], .006, 8, .015))
    k.add('cover_black', *[rib((-.150, y + d, z + .0445), (.150, y + d, z + .0445), .004, .005) for d in (-.014, .014)])
    return k


def throttle():
    k = Kit(); y, z = PL; o = np.array([.216, y, z])
    k.add('alu_cast', turn([(.034, .0), (.034, .012), (.036, .014), (.036, .040), (.034, .042), (.034, .054)], o, X, 20))
    sq = fillet([(-.040, -.040), (.040, -.040), (.040, .040), (-.040, .040)], .012, 3)
    k.add('alu_machined', slab(sq, .009, o, Y, Z, .001), slab(sq * .96, .008, o + [.046, 0, 0], Y, Z, .001))
    k.add('steel_dark', *[hexbolt(o + [.054, a * .031, b * .031], X, .0055) for a in (-1, 1) for b in (-1, 1)])
    k.add('alu_cast', rod(o + [.028, 0, -.030], o + [.028, 0, -.064], .017, 14, .002)); k.add('plastic_dark', slab(fillet([(-.022, -.048), (.022, -.048), (.022, .026), (-.022, .026)], .010, 3), .018, o + [.027, .054, 0], X, Z, .003))
    k.add('plastic_dark', box(o + [.028, .034, -.052], (.020, .016, .014)))
    k.add('steel_bright', ring(o + [.054, 0, 0], X, .029, .034, .004, 18))
    # boost pipe from the charge cooler
    k.add('alu_cast', tube([o + [.054, 0, 0], o + [.112, 0, .002], (.372, .285, .288), (.372, .162, .288)], .029, 12, .050, 20), a=50)
    k.add('hose_black', turn([(.031, 0), (.0335, .003), (.0335, .027), (.031, .030)], o + [.058, 0, 0], X, 14), turn([(.031, 0), (.0335, .003), (.0335, .027), (.031, .030)], (.372, .196, .288), -Y, 14))
    for p, d in ((o + [.065, 0, 0], X), (o + [.082, 0, 0], X), (np.array([.372, .190, .288]), Y), (np.array([.372, .172, .288]), Y)): k.add('steel_bright', *clamp(p, d, .0335, .007))
    return k


def charge_cooler():
    k = Kit(); c = np.array([.372, 0, .288])
    k.add('alu_cast', box(c, (.146, .200, .100), .006))
    k.add('alu_machined', *[box(c + [0, y, 0], (.150, .0035, .104), 0) for y in np.linspace(-.088, .088, 15)])
    for s in (-1, 1):                                                      # end tanks
        r = [np.column_stack([rbox(a, b, .014, 2)[:, 0] + c[0], np.full(12, s * y), rbox(a, b, .014, 2)[:, 1] + c[2]]) for a, b, y in ((.152, .108, .098), (.152, .108, .106), (.130, .092, .124), (.072, .068, .144), (.064, .064, .156))]
        k.add('alu_cast', skin(r), a=40)
        k.add('steel_dark', *bolts([(c[0] + a, s * .1065, c[2] + b) for a in (-.068, .068) for b in (-.030, .030)], (0, s, 0), .0042))
        # charge air from the compressor
        k.add('alu_cast', tube([(.060, .047 * s, .3245), (.060, .047 * s, .286), (.302, .047 * s, .286)], .0195, 12, .030, 20), a=50)
        k.add('hose_black', turn([(.021, 0), (.0235, .002), (.0235, .026), (.021, .028)], (.200, .047 * s, .286), X, 12))
        for x in (.206, .222): k.add('steel_bright', *clamp((x, .047 * s, .286), X, .0235, .006))
        k.add('alu_machined', turn([(.028, 0), (.028, .006), (.020, .008)], (.300, .047 * s, .286), -X, 14))
    for y in (-.05, .05):                                                  # low-temperature coolant ports
        k.add('alu_machined', turn([(.013, 0), (.013, .004), (.0095, .006), (.0095, .022), (.0115, .023), (.0115, .027), (.007, .027)], c + [.073, y, .018 if y > 0 else -.018], X, 12))
    k.add('alu_cast', *[box((.292, y, .222), (.030, .022, .034), .003) for y in (-.030, .030)])     # feet on the timing cover
    k.add('steel_dark', *bolts([(.300, y, .238) for y in (-.030, .030)], Z, .006))
    k.add('alu_cast', rib(c + [-.070, 0, .050], c + [.070, 0, .050], .006, .010), rib(c + [-.070, 0, -.050], c + [.070, 0, -.050], .006, .010, -Z))
    return k


# ------------------------------------------------------------------ front end
def timing_outline():
    a = lambda u, w: (S * (u + w), S * (w - u))
    left = [(0, .218), (.045, .214), (.098, .226), a(-.088, .372), a(-.066, .382), a(.045, .382), a(.068, .368), a(.066, .330), (.214, .092), (.152, .010), (.140, -.050), (.156, -.052), (.156, -.065)]
    return np.array(left + [(-y, z) for y, z in left[:0:-1]])


def timing_cover():
    k = Kit(); o = timing_outline()
    k.add('alu_cast', slab(o, .034, (L1 + .0005, 0, 0), Y, Z, .004), a=40)
    f = L1 + .0345
    side = Kit()
    for u, w in (EX_CAM, IN_CAM):                                          # cam phaser caps with solenoids
        q = np.array([f, S * (u + w), S * (w - u)])
        side.add('alu_cast', turn([(.031, -.002), (.030, .008), (.026, .011), (0, .011)], q, X, 16)); side.add('plastic_dark', turn([(.013, .010), (.013, .022), (.010, .025), (0, .025)], q, X, 12), box(q + [.016, 0, .014], (.010, .012, .014), .001))
    pts = [(.140, .300), (.095, .232), (.155, .316), (.243, .302), (.300, .235), (.262, .160), (.216, .106), (.166, .040), (.146, -.020), (.146, -.057)]
    side.add('steel_dark', *bolts([(f, y * .985, z) for y, z in pts], X, .0055))
    side.add('alu_cast', rib((f, .052, .052), (f, .175, .175), .006, .007, X), rib((f, .074, .010), (f, .205, .125), .006, .007, X), rib((f, .030, .072), (f, .120, .215), .006, .007, X), rib((f, .060, -.040), (f, .140, -.040), .006, .007, X))
    k.merge(side).merge(side.mirrored())
    k.add('alu_machined', turn([(.052, -.001), (.050, .006), (.040, .008), (.036, .004), (.024, .004)], (f, 0, 0), X, 22))
    k.add('steel_dark', *bolts([(f, .063 * np.cos(t), .063 * np.sin(t)) for t in np.linspace(.4, np.pi - .4, 4)], X, .005))
    return k


def timing_drive():
    k = Kit()
    a = lambda c: (S * (c[0] + c[1]), S * (c[1] - c[0]))
    for s, x in ((1, .2335), (-1, .2455)):
        (y1, z1), (y2, z2) = a(IN_CAM), a(EX_CAM)
        w = [(0, 0, .024, 1), (y1, z1, .031, 1), (y2, z2, .031, 1)] if s > 0 else [(0, 0, .024, 1), (-y2, z2, .031, 1), (-y1, z1, .031, 1)]
        k.add('steel_dark', belt(w, x, .0075, .0065, alt=.62, step=.0165))
        for y, z, r, _ in w[1:]:
            k.add('alu_machined', gear((x, y, z), X, .0305, 14, .006, depth=.003))
            k.add('steel_dark', turn([(0, -.014), (.022, -.014), (.022, .010), (.018, .012), (.010, .012), (.010, .016), (0, .016)], (x, y, z), X, 14))
            k.add('steel_bright', *bolts([(x + .012, y + .015 * np.cos(t), z + .015 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 6)[:-1]], X, .0028))
        p = np.array([(.040, .010), (.120, .092), (.200, .158)]) if s > 0 else np.array([(-.040, .010), (-.120, .092), (-.200, .158)])      # chain guides
        g = [(x, y, z) for y, z in p]
        k.add('plastic_dark', bar([np.array(q) + [0, s * .010, -.008] for q in g], crect(.012, .009, .002), (0, -s * .6, .8), R=.3, deg=5))
        g = np.array([(.020, .048), (.082, .152), (.150, .238)]) * [s, 1]
        k.add('plastic_dark', bar([(x, y - s * .012, z + .008) for y, z in g], crect(.012, .009, .002), (0, -s * .8, .6), R=.3, deg=5))
        t = np.array([x, s * .052, .160])
        k.add('alu_cast', box(t, (.016, .022, .044), .003, X, unit((0, s * .85, -.5)))); k.add('steel_bright', rod(t + [0, s * .008, 0], t + np.array([0, s * .022, -.006]), .006, 8))
    k.add('steel_dark', gear((.2395, 0, 0), X, .0245, 16, .022, depth=.003))
    return k


def accessory():
    k = Kit(); x = BELT_X
    W = [(0, 0, .074, 1), (.245, .030, .028, 1), (.104, .092, .031, -1), (0, .146, .050, 1), (-.104, .092, .031, -1), (-.245, .030, .046, 1)]
    k.add('rubber', belt([(y, z, r + .002, s) for y, z, r, s in W], x, .024, .0045))
    k.add('steel_dark', *pulley((x, 0, 0), X, .074, .030, 24, 3, .30, .45), *pulley((x, 0, .146), X, .050, .026, 20, 2))
    k.add('alu_machined', turn([(.050, .0045), (.050, .0075), (.030, .0075), (.030, .0045)], (x, 0, 0), X, 20), turn([(.033, .002), (.033, .005), (.022, .005), (.022, .002)], (x, 0, .146), X, 16))
    k.add('alu_machined', *[turn([(0, -.014), (.029, -.014), (.031, -.013), (.031, .013), (.029, .014), (.026, .014), (.024, .008), (.014, .008), (.012, .015), (0, .015)], (x, y, .092), X, 22) for y in (-.104, .104)])
    k.add('steel_dark', *[hexbolt((x + .015, y, .092), X, .008) for y in (-.104, .104)])
    # tensioner arms and coolant pump housing
    f = L1 + .034
    for s in (-1, 1):
        k.add('alu_cast', turn([(.020, 0), (.020, .018), (.016, .020), (0, .020)], (f, s * .118, .056), X, 14),
              rib((f + .012, s * .118, .056), (f + .012, s * .104, .092), .012, .022, X), rod((f, s * .104, .092), (x - .012, s * .104, .092), .010, 10))
    v, (o, d, r) = volute((f + .013, 0, .146), X, Z, .026, .009, .018, .022, 1, 8, 12, -219.6)
    k.add('alu_cast', v, a=60); k.add('alu_cast', turn([(.034, 0), (.034, .006), (.026, .010), (.018, .012), (.018, .032), (0, .032)], (f + .013, 0, .146), X, 18), rod((f - .004, 0, .146), (f + .013, 0, .146), .040, 18))
    k.add('alu_cast', turn([(.021, 0), (.021, .006), (.0165, .008), (.0165, .024)], o, d, 14), rod((f + .013, .010, .190), (f + .013, .060, .190), .0175, 14))
    # air-conditioning compressor
    c = np.array([0, -.245, .030])
    k.add('alu_cast', turn([(0, .122), (.044, .122), (.050, .128), (.050, .176), (.053, .178), (.053, .190), (.050, .192), (.050, .258), (.042, .264), (.026, .268), (.026, .286)], c, X, 20))
    k.add('alu_cast', *[rib(c + [.196, .049 * np.cos(t), .049 * np.sin(t)], c + [.256, .049 * np.cos(t), .049 * np.sin(t)], .005, .005, (0, np.cos(t), np.sin(t))) for t in np.linspace(0, 2 * np.pi, 13)[:-1]])
    k.add('steel_dark', *pulley((x, -.245, .030), X, .046, .026, 20, 2), *bolts([c + [.1795, .0515 * np.cos(t), .0515 * np.sin(t)] for t in np.linspace(.3, 2 * np.pi + .3, 7)[:-1]], -X, .0045))
    k.add('alu_cast', *[box(c + [q, .040, .052], (.022, .060, .020), .003, X, unit((0, .8, .6))) for q in (.150, .236)])
    k.add('alu_machined', *[turn([(.012, 0), (.012, .010), (.008, .012), (.008, .018), (0, .018)], c + [q, -.030, .042], (0, -.5, .85), 10) for q in (.145, .168)])
    return k


def bsg():
    k = Kit(); c = np.array([0, .245, .030]); x = BELT_X
    k.add('alu_cast', turn([(.030, .148), (.056, .150), (.058, .154), (.058, .178)], c, X, 24), turn([(.058, .238), (.058, .262), (.050, .270), (.026, .274), (.026, .286), (0, .286)], c, X, 24))
    k.add('steel_dark', turn([(.0545, .178), (.0545, .238)], c, X, 24))
    k.add('copper', turn([(.050, .170), (.0565, .173), (.0565, .176), (.050, .179)], c, X, 24), turn([(.050, .237), (.0565, .240), (.0565, .243), (.050, .246)], c, X, 24))
    for t in np.linspace(0, 2 * np.pi, 17)[:-1]:
        e = np.array([0, np.cos(t), np.sin(t)])
        k.add('alu_cast', rib(c + e * .054 + [.176, 0, 0], c + e * .054 + [.240, 0, 0], .0065, .0055, e))
    k.add('void', *[box(c + [.268, .037 * np.cos(t), .037 * np.sin(t)], (.004, .013, .006), 0, X, (0, np.cos(t), np.sin(t))) for t in np.linspace(0, 2 * np.pi, 9)[:-1]])
    k.add('steel_dark', *pulley((x, .245, .030), X, .028, .028, 16, 2, .40))
    k.add('alu_machined', slab(rbox(.092, .092, .020, 3), .034, c + [.114, 0, 0], Y, Z, .003))                                            # inverter on the rear face
    k.add('alu_cast', *[box(c + [.112, 0, q], (.006, .080, .004), 0) for q in np.linspace(-.032, .032, 7)])
    k.add('hv_orange', box(c + [.130, .052, .012], (.030, .020, .030), .004)); k.add('steel_dark', *bolts([c + [.1135, a * .039, b * .039] for a in (-1, 1) for b in (-1, 1)], -X, .0042))
    k.add('alu_cast', box(c + [.166, -.040, .050], (.024, .056, .022), .003, X, unit((0, .75, -.66))), box(c + [.252, -.040, .050], (.022, .056, .022), .003, X, unit((0, .75, -.66))), box(c + [.252, -.052, -.036], (.022, .060, .020), .003, X, unit((0, .9, .3))))
    k.add('steel_dark', *[hexbolt(c + [q, -.022, .064], unit((0, .66, .75)), .007) for q in (.166, .252)])
    return k


def mounts(s):
    k = Kit()
    k.add('alu_cast', skin([np.array([(1.42 + a * w, y, z + b * h) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) for y, z, w, h in ((.150, .366, .040, .028), (.200, .372, .030, .022), (.262, .366, .026, .017), (.300, .355, .030, .012), (.338, .352, .030, .010))]), a=40)
    k.add('alu_cast', rib((1.42, .165, .392), (1.42, .325, .360), .012, .010))
    k.add('steel_dark', *bolts([(1.42 + a, .172, .366 + b) for a, b in ((-.028, .034), (.028, .034))], (0, .2, 1), .008))
    c = np.array([1.42, .318, 0])
    k.add('rubber', turn([(.030, .270), (.038, .290), (.036, .312), (.026, .330), (.016, .340), (0, .340)], c, Z, 18)); k.add('steel_dark', turn([(.034, .244), (.041, .246), (.041, .284), (.044, .286), (.044, .290), (.038, .290)], c, Z, 18), rod(c + [0, 0, .330], c + [0, 0, .366], .009, 8), hexbolt(c + [0, 0, .363], Z, .011, True))
    k.add('steel_dark', slab(fillet([(-.055, -.030), (.055, -.030), (.055, .030), (-.055, .030)], .015, 3), .006, c + [0, .014, .240], X, Y, .001), *bolts([c + [a, .014, .246] for a in (-.046, .046)], Z, .007))
    return k if s > 0 else k.mirrored()


# ------------------------------------------------------------------ air intake and cover (car coordinates)
def airbox(s):
    k = Kit(); q = np.array([(1.865, .298), (1.900, .270), (2.060, .270), (2.080, .296), (2.080, .456), (2.045, .493), (1.900, .493), (1.865, .460)])
    f = lambda p, z, g=0.: np.column_stack([inset(ccw(p), g), np.full(len(p), z) if np.isscalar(z) else z])
    o = fillet(q, .022, 2)
    top = lambda p: .842 - .10 * np.maximum(p[:, 0] - 1.88, 0) - .10 * np.maximum(p[:, 1] - .36, 0)
    P = lambda g, z: np.column_stack([inset(ccw(o), g), z(inset(ccw(o), g)) if callable(z) else np.full(len(o), z)])
    k.add('plastic_dark', skin([P(.024, .575), P(.010, .585), P(.003, .690), P(.003, .708)]), a=40)
    k.add('cover_black', skin([P(-.004, .708), P(-.004, .718), P(.003, .721), P(.006, lambda p: top(p) - .016), P(.022, top)]), a=40)
    for y in np.linspace(.312, .450, 6): k.add('cover_black', rib((1.905, y, top(np.array([[1.905, y]]))[0] - .001), (2.045, y, top(np.array([[2.045, y]]))[0] - .001), .006, .006))
    for x, y in ((1.862, .38), (1.97, .267), (1.98, .497), (2.084, .38)):    # spring clips
        d = np.array([x - 1.972, y - .382, 0]); d = np.round(d / np.abs(d).max()); k.add('steel_bright', box((x + d[0] * .002, y + d[1] * .002, .706), (.005 if d[0] else .022, .005 if d[1] else .022, .034), .001))
    # snorkel towards the grille
    n = rbox(.150, .046, .015, 2)
    k.add('plastic_dark', skin([np.column_stack([np.full(12, x), n * [a, b] + [y, z]]) for x, y, z, a, b in ((2.070, .372, .778, .9, .9), (2.110, .368, .787, 1, .9), (2.200, .350, .792, 1.05, .80), (2.300, .330, .782, 1.10, .72))]), a=50)
    k.add('void', flat(n * [1.02, .60], [tuple(range(12))], (2.3006, .330, .782), Y, Z))
    k.add('steel_dark', *[box((x, .440, .558), (.030, .030, .044)) for x in (1.90, 2.04)])
    # clean-air hose to the compressor, with the air-mass sensor
    e = ep(.066 + .056, .098, .360); dx = ep(.2, .098, .36) - e; dx = unit(dx)
    pts = [e - dx * .004, e + dx * .055, (1.715, .215, .792), (1.800, .345, .785), (1.868, .350, .780)]
    k.add('hose_black', tube(pts, [.0365, .0365, .038, .040, .040], 14, .070, 15), a=50)
    P_ = bend(pts, .070, 15); T, A, B = frames(P_)
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))])
    for t in (.150, .165, .180, .195):                                     # convolutions
        c = np.array([np.interp(t, s_, P_[:, j]) for j in range(3)]); i = np.argmin(np.abs(s_ - t))
        k.add('hose_black', turn([(.036, -.005), (.0425, -.001), (.0425, .001), (.036, .005)], c, T[i], 14))
    k.add('steel_bright', *clamp(e + dx * .010, dx, .0365, .009), *clamp((1.856, .3495, .7815), P_[-1] - P_[-2], .040, .009))
    c = np.array([np.interp(.270, s_, P_[:, j]) for j in range(3)])
    k.add('plastic_dark', box(c + [0, .004, .044], (.036, .026, .018), .003), box(c + [0, .004, .058], (.018, .016, .014), .002))
    return k if s > 0 else k.mirrored()


def cover_z(x, y):
    """Top surface of the engine cover."""
    from .surface import smoothstep as ss
    y = np.abs(y)
    z = .888 - .055 * (x - 1.17) - .022 * (y / .28) ** 2
    z = z - .118 * ss(.205, .292, y) * (1 - .62 * ss(1.44, 1.60, x))
    z = z - .036 * (1 - ss(1.160, 1.205, x)) - .020 * ss(1.585, 1.630, x)
    z = z - .010 * (1 - ss(.060, .070, y)) * ss(1.185, 1.200, x) * (1 - ss(1.590, 1.604, x))                       # sunken spine
    return z


def engine_cover():
    k = Kit(); fn = lambda u, v: np.stack([u, v, cover_z(u, v)], -1)
    us, vs = ticks(1.150, 1.205, 1.44, 1.59, 1.632, step=.08), np.concatenate([[0, .058, .064, .071], ticks(.205, .30, step=.032)])
    vs = np.sort(np.append(vs, [.115, .16]))
    c = Press(fn, us, vs)
    m = c.cut(rect(1.165, 1.620, -.30, .286, .050), levels=1, hem=(.003, .022), seg=1)
    k.add('cover_black', m.whole())
    side = Kit()
    for i, y in enumerate((.092, .112, .132, .152, .172)):                  # fine ribs that repeat the grille bars
        x = np.linspace(1.225 + .010 * i, 1.560 - .014 * i, 8)
        P = np.stack([x, np.full(8, y), cover_z(x, np.full(8, y)) + .0004], -1)
        side.add('cover_black', bar(P, [(-.0038, -.003), (.0038, -.003), (.0022, .0042), (-.0022, .0042)], Z, R=None))
    x = np.linspace(1.195, 1.596, 9)
    side.add('metal_satin', bar(np.stack([x, np.full(9, .0745), cover_z(x, np.full(9, .0745)) + .0005], -1), [(-.0024, -.003), (.0024, -.003), (.0016, .0026), (-.0016, .0026)], Z, R=None))
    # posts that clip onto the cam covers
    for q in (1.235, 1.480):
        z = cover_z(np.array([q]), np.array([.262]))[0]
        side.add('plastic_dark', rod((q, .262, .690 + .02 * (q - 1.235)), (q, .262, z + .0006), .010, 10)); side.add('steel_dark', turn([(.0125, 0), (.0110, .0030), (.005, .0030), (.004, .0010), (0, .0010)], (q, .262, z + .0002), unit((0, .8, 1)), 12))
    k.merge(side).merge(side.mirrored())
    # emblem and lettering read from the front of the car
    n = unit(np.array([.055, 0, 1.])); up = unit(np.cross(n, Y)); up = up if up[0] < 0 else -up; right = np.cross(up, n)
    at = lambda x: np.array([x, 0, cover_z(np.array([x]), np.array([0.]))[0] - .0004])
    M = np.array([(.66, 0), (.66, 1), (.47, 1), (0, .40), (-.47, 1), (-.66, 1), (-.66, 0), (-.46, 0), (-.46, .62), (0, .06), (.46, .62), (.46, 0)]) - [0, .5]
    sun = np.array([(0, 1.02), (.17, .80), (0, .58), (-.17, .80)]) - [0, .5]
    k.add('chrome', slab(M * .062, .006, at(1.330), right, up, .0011, both=False)); k.add('champagne', slab(sun * .062, .007, at(1.330), right, up, .0012, both=False))
    h, o = .058, at(1.500)
    V = np.array([(-.52, 1), (-.29, 1), (0, .30), (.29, 1), (.52, 1), (.13, 0), (-.13, 0)])
    k.add('chrome', slab((V - [.62, .5]) * h, .006, o, right, up, .0011, both=False))
    for cy, a, b in ((.735, .56, .53), (.27, .66, .54)):
        e = oval(a, b, 18, 2.5) + [.60, cy - .5]; i = oval(a - .36, b - .32, 18, 2.2) + [.60, cy - .5]
        k.add('chrome', annulus(e * h, i * h, .006 if cy < .5 else .0058, o, right, up, .0011))
    return k


def components():
    FACET['error'] = .0018
    out = []
    A = lambda *a, **k: out.append(part(a[0], a[1], 'engine', *a[2:], **k))
    LR = (('left', 1), ('right', -1))
    A('engine_cover', 'Engine cover', engine_cover(), (.10, 0, 1.62),
      'The removable top cover of the V8, with the Mathur emblem and V8 lettering in the centre and fine ribs that repeat the grille bars.',
      'Hides the hot vee, calms the sound of the turbochargers and keeps hands away from hot parts.', 'Glass-filled polymer with satin metal trim and plated lettering',
      {'Fixing': 'Four push-fit posts', 'Removal': 'Lifts straight up, no tools'})
    A('engine_block', 'Engine block', block().map(eng), (.10, 0, .16),
      'The 90-degree V8 crankcase. It holds eight cylinder bores, the crankshaft bearings and the oil and coolant passages.',
      'Carries the combustion loads and gives every other engine part something rigid to bolt to.', 'Cast aluminium alloy with thin iron-coated bores',
      {'Displacement': '3,996 cc', 'Bore x stroke': '84.0 x 90.1 mm', 'Layout': '90-degree V8', 'Bore spacing': '93.5 mm'})
    A('crankshaft_and_pistons', 'Crankshaft and pistons', crank().map(eng), (.95, 0, -.08),
      'The moving parts of the bottom end: a cross-plane crankshaft, eight forged connecting rods and eight pistons with their rings.',
      'Turns the straight push of each piston into the rotation that drives the gearbox.', 'Forged steel crankshaft and rods, forged aluminium pistons',
      {'Stroke': '90.1 mm', 'Crank type': 'Cross-plane, 5 main bearings', 'Peak torque': '800 Nm (concept figure)'}, illustrative=True, parent=None)
    for t, s in LR:
        T, y = t.capitalize(), s
        A(f'cylinder_head_{t}', f'{T} cylinder head', lr(head(), s), (.10, y * .30, .46),
          f'The {t} cylinder head closes four cylinders. It holds two camshafts, sixteen valves, the direct fuel injectors and the spark plugs.',
          'Controls when air enters and exhaust leaves. Exhaust ports face the middle of the vee, intake ports face outwards.', 'Cast aluminium with steel valves and camshafts',
          {'Valves': '4 per cylinder', 'Camshafts': '2, variable timing', 'Injection': 'Direct, high-pressure rail'}, illustrative=True)
        A(f'cam_cover_{t}', f'{T} cam cover and coil packs', lr(cam_cover(s > 0), s), (.10, y * .47, .66),
          f'The lid of the {t} cylinder head, with four plug-top ignition coils in a row and ' + ('the oil filler cap.' if s > 0 else 'the crankcase breather.'),
          'Seals the camshafts and their oil in, and holds one ignition coil above each spark plug.', 'Cast aluminium cover, polymer-cased coils',
          {'Ignition coils': '4 per bank', 'Screws': '10 per cover'})
        A(f'turbocharger_{t}', f'{T} turbocharger', lr(turbo(), s, False), (.12, y * .10, .98),
          f'The {t} of two turbochargers that sit side by side between the cylinder banks, close to the exhaust ports.',
          'Exhaust gas spins the turbine at the rear, which drives the compressor at the front and packs more air into the cylinders.', 'Heat-resistant cast steel turbine housing, cast aluminium compressor housing',
          {'Position': 'Inside the vee', 'Wastegate': 'Electric actuator', 'Compressor wheel': 'About 68 mm'}, illustrative=True)
        A(f'exhaust_manifold_{t}', f'{T} exhaust manifold', lr(ex_manifold(), s, False), (.10, y * .12, .74),
          f'A short four-into-one manifold on the inner side of the {t} cylinder head.',
          'Collects exhaust from four cylinders and leads it a few centimetres upwards into the turbocharger, so little heat energy is lost.', 'Heat-resistant stainless steel, welded',
          {'Runners': '4 into 1', 'Location': 'Inside the vee'})
        A(f'intake_manifold_{t}', f'{T} intake manifold', lr(intake(), s, False), (.12, y * .82, .50),
          f'The air chamber on the outside of the {t} cylinder head, with four short runners.',
          'Shares cooled, compressed air evenly between four cylinders.', 'Glass-filled polyamide with ribbed walls',
          {'Runners': '4', 'Location': 'Outside the vee'})
        A(f'throttle_body_{t}', f'{T} throttle body and boost pipe', lr(throttle(), s, False), (.48, y * .62, .56),
          f'An electric throttle valve at the front of the {t} intake manifold, with the pipe that brings air from the charge cooler.',
          'Sets how much air the engine receives when the driver presses the accelerator.', 'Machined aluminium body, aluminium pipe, silicone couplings',
          {'Control': 'Electronic', 'Valves per engine': '2, one per bank'})
        A(f'airbox_{t}', f'{T} air filter box and intake hose', airbox(s), (.62, y * .42, .82),
          f'The air filter housing in the {t} front corner of the engine bay, with its inlet duct behind the grille and the hose to the turbocharger.',
          'Draws in cool outside air, cleans it and measures its flow on the way to the turbocharger.', 'Polymer housing, reinforced rubber hose',
          {'Filter': 'Replaceable panel', 'Inlet': 'Behind the grille'})
        A(f'engine_mount_{t}', f'{T} engine mount', mounts(s), (0, y * .30, -.22),
          f'The {t} engine support: a cast arm on the block that rests on a fluid-filled rubber mount.',
          'Carries the engine on the front subframe and filters out vibration.', 'Cast aluminium arm, rubber and steel mount', {'Type': 'Hydraulic, switchable stiffness'})
    A('charge_cooler', 'Water-to-air charge cooler', charge_cooler().map(eng), (.44, 0, .98),
      'A compact cooler ahead of the vee that chills the compressed air with its own low-temperature water circuit.',
      'Cooler air is denser, so the engine can burn more fuel cleanly and respond faster.', 'Brazed aluminium core with cast end tanks',
      {'Cooling medium': 'Low-temperature coolant', 'Air path': 'Both turbochargers in, both throttles out'}, illustrative=True)
    A('timing_cover', 'Timing cover', timing_cover().map(eng), (.52, 0, .34),
      'The cast cover on the front of the engine, with four camshaft phaser caps and the front crankshaft seal.',
      'Protects the timing chains, keeps their oil inside and carries the coolant pump.', 'Cast aluminium', {'Fixing': '20 perimeter screws'})
    A('timing_drive', 'Timing chains', timing_drive().map(eng), (.32, 0, .25),
      'Two chains that link the crankshaft to the four camshafts, with their guides, tensioners and variable-timing phasers.',
      'Keeps the valves in step with the pistons and shifts the camshafts to suit speed and load.', 'Steel chains and sprockets, polymer guide rails',
      {'Chains': '2, one per bank', 'Camshaft phasers': '4'}, illustrative=True)
    A('front_accessory_drive', 'Front accessory drive', accessory().map(eng), (.74, 0, .14),
      'The belt, pulleys and tensioners on the front of the engine, together with the coolant pump and the air-conditioning compressor.',
      'One ribbed belt links the crankshaft, coolant pump, compressor and 48-volt starter generator.', 'Reinforced rubber belt, steel and aluminium pulleys',
      {'Belt': 'Single poly-V, dual tensioners', 'Driven units': 'Coolant pump, A/C compressor, starter generator'})
    A('belt_starter_generator', '48-volt belt starter generator', bsg().map(eng), (.60, .52, .02),
      'An electric machine on the front left of the engine, joined to the crankshaft by the accessory belt. Its inverter is mounted on the rear face.',
      'Restarts the engine smoothly, adds drive when pulling away and recovers energy when slowing down.', 'Aluminium housing, copper windings, steel laminations',
      {'System voltage': '48 V', 'Added power': 'Up to 17 kW', 'Added torque': 'Up to 200 Nm'}, illustrative=True)
    A('oil_pan', 'Oil pan', oil_pan().map(eng), (.08, 0, -.42),
      'The cast sump under the engine. A tube through its side lets the right front drive shaft pass to the wheel.',
      'Stores and cools the engine oil and stiffens the bottom of the block.', 'Cast aluminium with cooling fins', {'Oil volume': 'About 9 litres (concept figure)', 'Drain': 'Single magnetic plug'})
    A('oil_filter_housing', 'Oil filter housing and cooler', filter_housing().map(eng), (-.12, -.48, .04),
      'A cartridge filter housing on the right side of the block, with a plate-type oil cooler beside it.',
      'Cleans the oil and passes its heat into the coolant.', 'Cast aluminium housing, polymer cap, brazed cooler plates', {'Filter': 'Replaceable cartridge', 'Cooler': '7-plate, water-cooled'})
    return out
