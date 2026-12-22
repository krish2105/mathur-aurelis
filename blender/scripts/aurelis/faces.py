"""Front, rear and trim graphics for each design study.

Outlines are given for the left half or across the centreline, in metres.
q = distance round the nose from the centreline, qr = the same from the tail.
"""


def sym(pts):
    """Mirror a left-half outline (starting and ending near y=0) across the centreline."""
    return pts + [(-a, b) for a, b in pts[::-1] if a > 1e-9]


FACES = {
    'executive': dict(
        # wide formal grille whose bars repeat the twin peaks of the Mathur M
        grille=sym([(.0, .752), (.165, .798), (.430, .778), (.385, .410), (.0, .392)]), grille_r=[.05, .06, .035, .035, 0, .035, .035, .06],
        vanes=dict(kind='crest', count=9, w=.0075, d=.034, back=-.020), frame=(.019, .013),
        lamp=[(.480, .690), (.500, .778), (.860, .806), (1.130, .822), (1.075, .742), (.830, .706)], lamp_r=.018,
        drl=[[(.575, .712), (.590, .772)], [(.720, .714), (.735, .784)], [(.865, .726), (.880, .794)]],
        drl_w=.013, jewels=[(.650, .744), (.798, .756), (.950, .772)], jewel=.026,
        intake=sym([(.0, .285), (.500, .290), (.470, .222), (.0, .216)]), intake_r=.020,
        side_intake=[(.560, .330), (.800, .385), (.790, .275), (.590, .255)], side_r=.022,
        emblem=(.0, .858, .050), boot_edge=[(.60, .475), (.72, .465), (.80, .470), (.885, .476), (.925, .515), (.965, .630), (1.05, .70)],
        tail=[(.400, .800), (.410, .895), (.900, .905), (1.080, .890), (1.055, .815), (.880, .790)], tail_r=.018,
        tail_lines=[[(.430, .872), (.900, .880), (1.050, .868)], [(.430, .826), (.880, .820), (1.030, .834)]], tail_w=.010,
        tail_bar=.848, rear_word=.900, dlo_rear=.0, handle_z=.838, sill_chrome=True,
        plate_z=.560, creases=dict(tail_fold=.760, shoulder=.0085, lower=.016, bonnet=.0060), exhaust='square'),
    'futuristic': dict(
        # no grille: a closed nose crossed by one fine line of light that turns down at the corners
        grille=None, vanes=None, frame=None,
        lamp=[(.540, .592), (.540, .628), (.900, .672), (1.120, .705), (1.060, .650), (.905, .600), (.880, .440), (.835, .440), (.830, .592)],
        lamp_r=.012, drl=[[(.560, .610), (.860, .640), (1.070, .686)], [(.866, .622), (.862, .455)]], drl_w=.009,
        jewels=[(.690, .612), (.770, .619)], jewel=.011,
        nose_line=[(.075, .604), (.300, .606), (.525, .611)],
        intake=sym([(.0, .352), (.560, .362), (.640, .300), (.600, .225), (.0, .215)]), intake_r=.030,
        side_intake=None, side_r=0, emblem=(.0, .612, .040),
        tail=sym([(.0, .912), (.700, .916), (1.120, .925), (1.090, .885), (.985, .872), (.955, .700), (.905, .700), (.905, .866), (.0, .880)]),
        tail_r=.010, tail_lines=[sym([(.0, .897), (.700, .899), (1.080, .906)]), [(.932, .880), (.930, .715)]], tail_w=.007,
        tail_bar=None, rear_word=.800, dlo_rear=.35, handle_z=.815, sill_chrome=False,
        plate_z=.540, creases=dict(tail_fold=.690, shoulder=.0045, lower=.022, bonnet=.0030), exhaust=None),
    'timeless': dict(
        # an arched keystone with bars fanning out like a sunrise, flanked by leaf-shaped lamps
        grille=sym([(.0, .822), (.170, .812), (.262, .770), (.330, .420), (.290, .345), (.0, .335)]), grille_r=.050,
        vanes=dict(kind='sunray', count=27, origin=.05, w=.0055, d=.028, back=-.016), frame=(.017, .015),
        lamp=[(.470, .655), (.520, .752), (.760, .806), (1.140, .838), (.960, .706), (.700, .640)], lamp_r=.035,
        drl=[[(.505, .668), (.535, .735), (.760, .786), (1.075, .820)]], drl_w=.0085,
        jewels=[(.640, .702), (.770, .728), (.885, .752)], jewel=.024,
        intake=sym([(.0, .270), (.460, .276), (.430, .214), (.0, .208)]), intake_r=.022,
        side_intake=[(.560, .292), (.860, .392), (.850, .345), (.600, .240)], side_r=.016,
        emblem=(.0, .860, .046),
        tail=[(.560, .690), (.590, .850), (.760, .900), (1.080, .912), (.960, .790), (.760, .680)], tail_r=.040,
        tail_lines=[[(.600, .705), (.625, .835), (.770, .876), (1.020, .894)], [(.700, .720), (.780, .800), (.930, .850)]], tail_w=.008,
        tail_bar=.770, rear_word=.835, dlo_rear=.2, handle_z=.830, sill_chrome=True,
        plate_z=.540, creases=dict(tail_fold=.700, shoulder=.0100, lower=.012, bonnet=.0070), exhaust='oval'),
}
