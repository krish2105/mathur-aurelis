"""Original music and sound for the film. Everything is worked out here from sine waves and noise: no samples, no recordings, nothing to license.
.venv/bin/python film/score.py <main|cut30> <voice folder> <out folder>
"""
import os, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import MAIN, CUT, EVENTS, FPS, BEAT

T = dict(main=MAIN, cut30=CUT)[sys.argv[1]]; VOICE, OUT = sys.argv[2], sys.argv[3]; R = 48000; N = int(T['frames'] / FPS * R); rng = np.random.default_rng(7)
os.makedirs(os.path.join(OUT, 'sound_effects'), exist_ok=True)
at = lambda frame: int(frame / FPS * R)
def tt(sec): return np.arange(int(sec * R)) / R
def band(x, lo=0, hi=1e9, slope=2):
    """Smooth band filter, one channel at a time."""
    assert np.ndim(x) == 1, 'one channel at a time: two would need tens of gigabytes'
    n = len(x); F = np.fft.rfft(x, 2 * n); f = np.fft.rfftfreq(2 * n, 1 / R); g = np.ones_like(f)
    if lo: g *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * slope))
    if hi < R / 2: g *= 1 / np.sqrt(1 + (f / hi) ** (2 * slope))
    return np.fft.irfft(F * g)[:n]
def noise(sec): return rng.standard_normal(int(sec * R))
def shape(n, a, r, curve=2.):
    """Rise over a seconds, fall over r seconds."""
    e = np.ones(n); A, B = min(n, int(a * R)), min(n, int(r * R))
    if A: e[:A] = np.linspace(0, 1, A) ** curve
    if B: e[n - B:] *= np.linspace(1, 0, B) ** curve
    return e
class Track:
    def __init__(s): s.x = np.zeros((N + 6 * R, 2))
    def add(s, y, when, gain=1., pan=0.):
        when = int(when); y = np.asarray(y)
        if y.ndim == 1: y = np.stack([y * np.cos((pan + 1) * np.pi / 4), y * np.sin((pan + 1) * np.pi / 4)], 1) * 1.414
        a, b = max(0, when), min(len(s.x), when + len(y))
        if b > a: s.x[a:b] += y[a - when:b - when] * gain
def reverb(x, sec=2.8, dark=5200, wet=1.):
    n = int(sec * R); env = np.exp(-6.2 * np.arange(n) / n); out = np.zeros_like(x)
    for c in (0, 1):
        ir = band(rng.standard_normal(n) * env, 180, dark, 1); ir[:int(.012 * R)] *= .2; ir /= np.sqrt((ir ** 2).sum())
        m = 2 ** int(np.ceil(np.log2(len(x) + n))); out[:, c] = np.fft.irfft(np.fft.rfft(x[:, c], m) * np.fft.rfft(ir, m))[:len(x)]
    return out * wet
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

# ---------------------------------------------------------------- instruments
def pad(notes, sec):
    """Slow strings: a few detuned partials per note, each drifting a little."""
    t = tt(sec); L, Q = np.zeros(len(t)), np.zeros(len(t))
    for m in notes:
        for k in range(5):
            d = rng.uniform(-.07, .07); ph = rng.uniform(0, 6.28, 6); f = hz(m + d) * (1 + .0012 * np.sin(2 * np.pi * rng.uniform(.08, .3) * t + ph[0]))
            p = 2 * np.pi * np.cumsum(f) / R; y = sum(np.sin(h * p + ph[h % 6]) / h ** 1.35 for h in range(1, 10)); g = rng.uniform(.2, .8); L += y * g; Q += y * (1 - g)
    return np.stack([L, Q], 1) * shape(len(t), 1.5, 1.9, 1.4)[:, None] / (len(notes) * 3)
def felt(m, sec=3.2, v=1.):
    """A soft piano note with felt on the hammer."""
    t = tt(sec); f = hz(m); y = np.zeros(len(t))
    for h in range(1, 9): y += np.sin(2 * np.pi * f * h * np.sqrt(1 + .0004 * h * h) * t) * np.exp(-t * (1.15 + .85 * h) * (f / 260) ** .35) / h ** (1.75 - .35 * v)
    k = band(noise(.05), 300, 1800) * np.exp(-tt(.05) * 90) * .10; y[:len(k)] += k
    return y * np.minimum(1, t / .006) * shape(len(t), 0, .3) * v
def low(m, sec):
    t = tt(sec); f = hz(m); return (np.sin(2 * np.pi * f * t) + .55 * np.sin(4 * np.pi * f * t) + .22 * np.sin(6 * np.pi * f * t) + .1 * np.sin(10 * np.pi * f * t)) * shape(len(t), .05, .4) * np.exp(-t * .35)
def thump(sec=.5, top=118, end=46):
    t = tt(sec); return np.sin(2 * np.pi * np.cumsum(end + (top - end) * np.exp(-t * 34)) / R) * np.exp(-t * 8.5) * np.minimum(1, t / .002)
def tick(sec=.07, lo=5200): return band(noise(sec), lo, 12500) * np.exp(-tt(sec) * 75)

music, room, fx, fxroom = Track(), Track(), Track(), Track(); files = {}
def save(name, y): files.setdefault(name, y)

# ---------------------------------------------------------------- music: slow D minor, opening to D major at the end
beat = BEAT / FPS; CH = [([50, 57, 60, 64, 65], 38), ([46, 53, 57, 60, 62], 34), ([43, 50, 58, 62, 65], 31), ([45, 52, 55, 60, 64], 33), ([41, 53, 57, 60, 64], 29), ([46, 53, 58, 62, 65], 34), ([43, 55, 58, 62, 69], 31), ([45, 52, 57, 62, 64], 33)]
END = ([50, 57, 62, 66, 69, 76], 38); bars = T['frames'] / FPS / (8 * beat); last = T['shots'][-1]['start']; pulse = T['pulse']
i, b0 = 0, 0.
while b0 * beat < T['frames'] / FPS:
    s = b0 * beat; final = s * FPS >= last - 8
    notes, root = END if final else CH[i % len(CH)]; span = (T['frames'] / FPS - s) if final else 8 * beat
    if not final and (s + span) * FPS > last - 8: span = last / FPS - s
    quiet = .5 if s * FPS < T['chapters'][0] else 1.
    p = pad(notes, span + 1.9); music.add(p, s * R - .35 * R, .165 * quiet); room.add(p, s * R - .35 * R, .06)
    q = pad([n + 12 for n in notes[1:]], span + 1.9); q = np.stack([band(q[:, c], 320, 5200, 1) for c in (0, 1)], 1); music.add(q, s * R - .35 * R, .15 * quiet); room.add(q, s * R - .35 * R, .12 * quiet)   # high strings, so the music also lives on a phone's small speaker
    if s * FPS >= T['chapters'][0] - 4 or final: music.add(low(root + (12 if root < 33 else 0), span), s * R, .16)
    steps = [(0, 4), (1.5, 2), (2, 3), (3.5, 1), (4, 4), (5.5, 3), (6, 2), (7, 1)]
    if s * FPS >= T['chapters'][0] - 30:
        for k, (q, n) in enumerate(steps):
            if q * beat >= span: break
            y = felt(notes[min(n, len(notes) - 1)] + 12, 3.6, .75 + .25 * rng.random()); music.add(y, (s + q * beat) * R + rng.integers(-180, 180), .15, rng.uniform(-.35, .35)); room.add(y, (s + q * beat) * R, .10)
    b0 += span / beat if not final else 1e9; i += 1
k = pulse[0]
n = 0
while k < pulse[1]:                                        # a soft heartbeat and a brushed tick under the middle of the film
    if n % 2 == 0: music.add(thump(), at(k), .34)
    if n % 4 == 2: y = band(noise(.22), 900, 5200) * np.exp(-tt(.22) * 24); music.add(y, at(k), .020, .1); room.add(y, at(k), .03)
    for h in (0, .5): music.add(tick(), at(k + h * BEAT), .015 if h else .022, .35 if h else -.3)
    k += BEAT; n += 1

# ---------------------------------------------------------------- sound effects
def impact(big=1.):
    t = tt(2.6); y = np.sin(2 * np.pi * np.cumsum(38 + 74 * np.exp(-t * 17)) / R) * np.exp(-t * 2.5) + .5 * np.sin(2 * np.pi * np.cumsum(76 + 110 * np.exp(-t * 20)) / R) * np.exp(-t * 4.2)
    return (y + band(noise(2.6), 90, 700) * np.exp(-t * 7) * .55) * np.minimum(1, t / .002) * big
def whoosh(sec=.9, top=3400):
    n = int(sec * R); a = band(noise(sec), 250, 900) * .8; b = band(noise(sec), 900, top); e = np.sin(np.linspace(0, np.pi, n)) ** 2.2; m = np.linspace(0, 1, n); return (a * (1 - m) + b * m) * e * .55
def riser(sec):
    n = int(sec * R); m = np.linspace(0, 1, n); y = band(noise(sec), 300, 2600) * m ** 3 * .5; f = 110 * 2 ** (m * 1.0); return y + np.sin(2 * np.pi * np.cumsum(f) / R) * m ** 2.4 * .16 + np.sin(2 * np.pi * np.cumsum(f * 1.5) / R) * m ** 2.8 * .10
def tap():
    t = tt(.16); return np.sin(2 * np.pi * 1320 * t) * np.exp(-t * 58) * .5 + np.sin(2 * np.pi * 2640 * t) * np.exp(-t * 90) * .16 + band(noise(.16), 1500, 7000) * np.exp(-t * 210) * .5
def keyed(): t = tt(.06); return band(noise(.06), 1800, 8000) * np.exp(-t * 170) * .7 + np.sin(2 * np.pi * 900 * t) * np.exp(-t * 140) * .25
def latch():
    t = tt(.5); y = band(noise(.5), 350, 3600) * (np.exp(-t * 95) + .7 * np.exp(-np.maximum(0, t - .055) * 120) * (t > .055)); return y * .6 + np.sin(2 * np.pi * 92 * t) * np.exp(-t * 26) * .7
def colour(j):
    """A breath of air and a glassy chord as the paint changes."""
    t = tt(1.6); y = whoosh(.55, 6500); z = sum(np.sin(2 * np.pi * hz(m) * t + j) * np.exp(-t * (3 + q)) for q, m in enumerate([86, 90, 93, 98])) * .07 * np.minimum(1, t / .03); z[:len(y)] += y * .7; return z
def apart():
    t = tt(2.6); y = band(noise(2.6), 200, 1500) * np.sin(np.linspace(0, np.pi, len(t))) ** 2 * .5
    for q in range(16): c = latch()[:int(.12 * R)] * rng.uniform(.10, .34); p = int((.05 + 1.7 * (q / 16) ** .8) * R); y[p:p + len(c)] += c
    return y
def engine(sec, rev):
    """A big engine heard from inside a quiet room: firing pulses, softened."""
    t = tt(sec); f = 29 + rev * np.sin(np.linspace(0, np.pi, len(t))) ** 2 * 30; p = 2 * np.pi * np.cumsum(f) / R
    y = sum(np.sin(h * p + .7 * h + .25 * np.sin(p / 2)) / h ** .9 for h in range(1, 12)); y = band(y * (1 + .25 * np.sin(p / 2)) + noise(sec) * .25, 45, 420); return y * shape(len(t), .5, .9) * .20
S = dict(impact=impact(), whoosh=whoosh(), tap=tap(), key=keyed(), latch=latch(), apart=apart(), engine=engine(3.4, .8), glide=whoosh(1.3, 1900) * .7, colour=colour(0), rise=riser(T['chapters'][0] / FPS), closing=impact(1.))
for q, y in S.items(): save(q, y)
level = dict(tap=.30, key=.17, latch=.42, colour=.34, apart=.50, engine=.75, glide=.34, rise=.85); j = 0
for sh in T['shots']:
    for f, kind in EVENTS.get(sh['clip'], []):
        w = sh['start'] + f - sh['first']
        if not sh['start'] <= w < sh['end']: continue
        y = colour(j) if kind == 'colour' else S[kind]; j += kind == 'colour'; fx.add(y, at(w), level[kind], rng.uniform(-.15, .15) if kind in ('tap', 'key') else 0); fxroom.add(y, at(w), level[kind] * .22)
for q, c in enumerate(T['chapters']):
    big = q in (0, len(T['chapters']) - 1); fx.add(S['impact'], at(c), .80 if big else .34); fxroom.add(S['impact'], at(c), .30 if big else .10); w = S['whoosh']; fx.add(w, at(c) - int(.62 * len(w)), .30); fxroom.add(w, at(c) - int(.62 * len(w)), .10)
for sh in T['shots']:
    if sh['clip'] in ('grille', 'lamp', 'shoulder', 'wheel', 'tail'): w = whoosh(.5, 5200); fx.add(w, at(sh['start']) - int(.55 * len(w)), .16, rng.uniform(-.5, .5)); fx.add(thump(.6, 90, 50), at(sh['start']), .22)

# ---------------------------------------------------------------- voice
def read(path): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(R), '-f', 'f64le', '-'], capture_output=True, check=True).stdout).copy()
def spoken(y):
    """Only the part that speaks, with a breath of room round it."""
    w = np.where(np.abs(y) > np.abs(y).max() * .012)[0]; y = y[max(0, w[0] - int(.03 * R)):w[-1] + int(.12 * R)].copy(); k = int(.02 * R); y[:k] *= np.linspace(0, 1, k); y[-3 * k:] *= np.linspace(1, 0, 3 * k); return y
voice = Track(); vroom = Track(); talk = np.zeros(len(voice.x)); spans = []
for name, f in T['voice']:
    y = band(spoken(read(os.path.join(VOICE, name + '.wav'))), 82, 14500, 2); y = y - .30 * band(y, 70, 190) + .55 * band(y, 500, 1800) + .75 * band(y, 2000, 7000)       # less boom, more clearness
    e = np.sqrt(np.maximum(1e-9, band(y ** 2, 0, 9, 1))); y = y * (np.maximum(e, .02) / .12) ** -.42; y *= .30 / np.sqrt((y[np.abs(y) > .01] ** 2).mean())   # even out loud and quiet words
    voice.add(y, at(f)); vroom.add(y, at(f)); talk[at(f):at(f) + len(y)] = 1; spans.append((name, f, f + len(y) / R * FPS))
for a, b in zip(spans, spans[1:]): assert a[2] < b[1] + 1, f'voice lines overlap: {a} {b}'
assert spans[-1][2] < T['frames'] - 12, spans[-1]
duck = 1 - .66 * np.clip(band(talk, 0, 3, 1), 0, 1)

M = band(music.x[:, 0], 28), band(music.x[:, 1], 28); mus = (np.stack(M, 1) + reverb(room.x, 3.4) * .9)[:N]; f = np.minimum(1, np.arange(N) / (.4 * R)) * np.minimum(1, (N - np.arange(N)) / (1.6 * R)); mus *= f[:, None]; mus -= .45 * np.stack([band(mus[:, c], 0, 105, 1) for c in (0, 1)], 1)
eff = (fx.x + reverb(fxroom.x, 2.6, 4200) * .9)[:N] * np.minimum(1, (N - np.arange(N)) / (.9 * R))[:, None]
vo = (voice.x + reverb(vroom.x, 1.1, 4800) * .075)[:N]
mix = mus * 1.75 * duck[:N, None] + eff * .72 * (1 - .22 * (1 - duck[:N, None]) / .66) + vo * .70
def write(path, x, g=None):
    x = np.asarray(x); x = np.stack([x, x], 1) if x.ndim == 1 else x; g = g or .9 / max(1e-9, np.abs(x).max())
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(R); q = np.clip(x * g, -1, 1); i = (q * 8388607).astype('<i4'); w.writeframes(i.view(np.uint8).reshape(-1, 2, 4)[:, :, :3].tobytes()); w.close()
end = '' if T['name'] == 'main' else '_30s'
write(f'{OUT}/background_music{end}.wav', mus); write(f'{OUT}/voiceover{end}.wav', vo)
if not end:
    for q, y in files.items(): write(f'{OUT}/sound_effects/{q}.wav', y)
soft = np.tanh(mix / np.abs(mix).max() * 1.7) / np.tanh(1.7); write(f'{OUT}/.premix{end}.wav', soft, .8)
import json
raw = subprocess.run(['ffmpeg', '-hide_banner', '-i', f'{OUT}/.premix{end}.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr; m = json.loads(raw[raw.rindex('{'):raw.rindex('}') + 1])
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f'{OUT}/.premix{end}.wav', '-af', f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true", '-ar', '48000', '-c:a', 'pcm_s24le', f'{OUT}/final_mix{end}.wav'], check=True); os.remove(f'{OUT}/.premix{end}.wav')
for s in spans: print(f'{s[0]:12} {s[1] / FPS:5.2f} to {s[2] / FPS:5.2f} s')
