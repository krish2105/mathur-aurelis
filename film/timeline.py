"""One plan for picture, titles, voice and sound. Times are film frames at 30 a second. Cuts fall on a beat of 21 frames, or half of one."""
FPS, BEAT = 30, 21

def lay(shots):
    """shots: (clip, first frame used, beats or None for the rest)"""
    out, at = [], 0.
    for clip, first, beats in shots:
        out.append(dict(clip=clip, first=first, start=round(at), end=round(at + beats * BEAT))); at += beats * BEAT
    return out

# what happens inside each clip, in that clip's own frames: used for the sounds
EVENTS = {
    'tap_light': [(14, 'tap'), (16, 'glide')], 'tap_wheel': [(9, 'tap'), (11, 'glide')], 'tap_door': [(7, 'tap'), (22, 'tap'), (23, 'latch')], 'tap_dash': [(12, 'tap'), (14, 'glide')],
    'doors': [(4, 'latch'), (6, 'glide')], 'engine': [(3, 'latch'), (6, 'engine')], 'explode': [(8, 'apart')],
    'paint': [(18, 'colour'), (46, 'colour'), (74, 'colour'), (102, 'colour'), (130, 'colour'), (158, 'tap'), *[(174 + 4 * k, 'key') for k in range(6)], (196, 'colour')],
    'teaser': [(0, 'rise'), (2, 'engine')], 'xray': [(0, 'glide')], 'hero': [],
}
MAIN = dict(name='main', frames=1800,
    shots=lay([('teaser', 0, 4), ('reveal', 0, 7), ('grille', 2, 2), ('lamp', 2, 2), ('shoulder', 2, 2), ('wheel', 2, 2), ('tail', 4, 2), ('tap_light', 0, 4), ('tap_wheel', 0, 2.5), ('tap_door', 0, 2.5), ('tap_dash', 0, 2.5),
        ('doors', 0, 2.5), ('cabin', 0, 2.5), ('seats', 0, 2), ('rear', 0, 2), ('paint', 0, 11), ('engine', 0, 2.5), ('explode', 0, 5.5), ('scroll_a', 0, 4), ('scroll_b', 0, 1.5), ('scroll_c', 0, 2.5), ('xray', 0, 8), ('hero', 0, 9.3)]),
    titles=[('vision', 30, 80), ('brand', 104, 226), ('explore', 452, 542), ('journey', 748, 868), ('colour', 880, 1094), ('surface', 1112, 1262), ('world', 1277, 1336), ('numbers', 1446, 1602), ('end', 1640, 1800)],
    voice=[('introducing', 92), ('every', 268), ('explored', 448), ('journey', 700), ('choose', 878), ('create', 1016), ('beneath', 1106), ('world', 1284), ('realtime', 1448), ('experience', 1622), ('created', 1712)],
    chapters=[84, 231, 441, 683, 872, 1103, 1271, 1439, 1607], pulse=(441, 1439))
CUT = dict(name='cut30', frames=900,
    shots=lay([('teaser', 24, 2.5), ('reveal', 10, 5.5), ('grille', 6, 1.5), ('lamp', 6, 1.5), ('wheel', 6, 1.5), ('tail', 10, 1.5), ('tap_light', 0, 3.5), ('doors', 4, 2), ('cabin', 4, 2), ('paint', 6, 7), ('explode', 0, 4.5), ('xray', 0, 4), ('hero', 24, 5.9)]),
    titles=[('vision', 10, 50), ('brand', 64, 166), ('explore', 300, 366), ('journey', 384, 448), ('colour', 460, 596), ('surface', 612, 692), ('numbers', 700, 772), ('end', 794, 900)],
    voice=[('introducing', 56), ('explored', 300), ('choose', 458), ('beneath', 606), ('experience', 782)],
    chapters=[53, 168, 294, 368, 452, 599, 693, 777], pulse=(168, 777))
LINES = dict(introducing='Introducing... Mathur Aurelis. An original vision of modern luxury.', every='Every curve. Every surface. Every detail.', explored='Designed to be explored.', journey='Crafted around every journey.',
    choose='Choose a colour.', create='Or create your own.', beneath='Look beneath the surface.', world='One vehicle. An entire interactive world.', realtime='Rendered in real time. Built to explore.',
    experience='This is the Mathur experience.', created='Created by Krishna Mathur.')
if __name__ == '__main__':
    import json, sys
    json.dump(dict(main=MAIN, cut30=CUT, lines=LINES, events=EVENTS), sys.stdout, indent=1)
