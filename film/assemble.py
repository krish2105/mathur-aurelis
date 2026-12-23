"""Puts the film together: footage, colour, titles, sound.
.venv/bin/python film/assemble.py <main|cut30> <footage folder> <titles folder> <sound file> <out.mp4> [frames=a-b]
"""
import json, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import MAIN, CUT, FPS
W, H = 1440, 2560; T = dict(main=MAIN, cut30=CUT)[sys.argv[1]]; FOOT, TITLES, SOUND, OUT = sys.argv[2:6]; part = next((a[7:] for a in sys.argv if a.startswith('frames=')), None)
A, B = map(int, part.split('-')) if part else (0, T['frames'])
BLEND = {min((s['start'] for s in T['shots']), key=lambda x: abs(x - c)): 8 for c in T['chapters']}                   # chapters melt into each other over 8 frames; everything else is a straight cut
WARM = np.array([1.085, 1.045, .985], np.float32)        # the Blender studio is a little cooler and darker than the app's: this brings both whites together
INSIDE = np.array([.965, 1., 1.105], np.float32)       # lamps in the cabin are warm: this keeps ivory leather ivory
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vig = 1 - .20 * np.clip(((xx / W - .5) / .74) ** 2 + ((yy / H - .46) / .70) ** 2, 0, 1.4) ** 1.5; vig = vig[..., None].astype(np.float32); del yy, xx
titles = json.load(open(os.path.join(TITLES, 'list.json')))

@lru_cache
def clip_len(name):
    d = os.path.join(FOOT, name)
    if os.path.isdir(d): n = sorted(int(f[:-4]) for f in os.listdir(d) if f.endswith('.png')); assert n[-1] - n[0] + 1 == len(n), f'{name} has gaps'; return n[0], n[-1]
    return 0, int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', d + '.mp4'], capture_output=True, text=True).stdout.strip().strip(',')) - 1

class Clip:
    """Frames of one app clip, read in order."""
    def __init__(s, name, first): s.at = first; s.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{max(0, first - .5) / FPS:.5f}', '-i', os.path.join(FOOT, name + '.mp4'), '-vf', 'scale=in_color_matrix=bt709:in_range=tv,format=rgb48le', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE); s.last = None
    def get(s, i):
        while s.last is None or s.at <= i:
            b = s.p.stdout.read(W * H * 6)
            if len(b) < W * H * 6: break
            s.last = np.frombuffer(b, np.uint16).reshape(H, W, 3); s.at += 1
        return s.last.astype(np.float32) / 65535
open_clips = {}
def picture(shot, f):
    """Frame f of the film from this shot, 0 to 1."""
    name, i = shot['clip'], shot['first'] + f - shot['start']; lo, hi = clip_len(name); i = max(lo, min(hi, i)); d = os.path.join(FOOT, name)
    if os.path.isdir(d): return np.asarray(Image.open(f'{d}/{i:04d}.png').convert('RGB'), np.float32) / 255
    k = (name, shot['start'])
    if k not in open_clips: open_clips[k] = Clip(name, i)
    return open_clips[k].get(i)
def grade(x, name):
    """One look for both sources: a soft shoulder keeps the white paint from burning out, shadows stay open and slightly warm."""
    if name in ('cabin', 'seats', 'rear'): x = x * INSIDE
    elif os.path.isdir(os.path.join(FOOT, name)): x = x * WARM
    y = x @ np.array([.2126, .7152, .0722], np.float32); y = y[..., None]
    x = y + (x - y) * 1.05; hi = .80; x = np.where(x > hi, hi + (1 - hi) * np.tanh((x - hi) / (1 - hi) * .92) / np.tanh(1.5), x)
    x = x + .045 * (x - .42) * (1 - np.abs(2 * x - 1)) * 2; return x * np.array([1.004, 1., .992], np.float32)
def frame(f):
    j = next(k for k, s in enumerate(T['shots']) if s['start'] <= f < s['end'] or k == len(T['shots']) - 1); s = T['shots'][j]; x = grade(picture(s, f), s['clip'])
    n = BLEND.get(s['start'])
    if n and j and f - s['start'] < n // 2: t = .5 + (f - s['start'] + .5) / n; t = t * t * (3 - 2 * t); x = x * t + grade(picture(T['shots'][j - 1], f), T['shots'][j - 1]['clip']) * (1 - t)
    e = BLEND.get(s['end'])
    if e and j + 1 < len(T['shots']) and s['end'] - f <= e // 2: q = T['shots'][j + 1]; t = (f - (s['end'] - e // 2) + .5) / e; t = t * t * (3 - 2 * t); x = x * (1 - t) + grade(picture(dict(q, start=q['start']), f), q['clip']) * t
    x *= vig; g = np.random.default_rng(f).standard_normal((H // 2, W // 2, 1)).astype(np.float32); x += np.repeat(np.repeat(g, 2, 0), 2, 1) * .0065   # fine grain, so dark gradients don't band
    if f < 10: x *= (f / 10) ** 1.5
    k = titles.get(str(f))
    if k: o = np.asarray(Image.open(f'{TITLES}/{k}.png').convert('RGBA'), np.float32) / 255; a = o[..., 3:]; x = x * (1 - a) + o[..., :3] * a
    return (np.clip(x, 0, 1) * 65535 + .5).astype(np.uint16).tobytes()
def piece(job):
    """Each worker makes one stretch of the film without losses; the stretches are joined and encoded once."""
    n, a, b, path = job; ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv422p10le', '-c:v', 'prores_ks', '-profile:v', '3', '-vendor', 'apl0', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', path], stdin=subprocess.PIPE)
    for f in range(a, b): ff.stdin.write(frame(f))
    for c in open_clips.values(): c.p.kill()      # stop reading clips the film doesn't use to the end
    open_clips.clear(); ff.stdin.close(); assert ff.wait() == 0, path; return path
if __name__ == '__main__':
    tmp = OUT + '.parts'; os.makedirs(tmp, exist_ok=True); k = int(os.environ.get('WORKERS', 4)); e = np.linspace(A, B, k + 1).astype(int)
    with ProcessPoolExecutor(k) as ex: parts = list(ex.map(piece, [(i, e[i], e[i + 1], f'{tmp}/{i}.mov') for i in range(k)]))
    open(f'{tmp}/list.txt', 'w').write(''.join(f"file '{i}.mov'\n" for i in range(k))); master = OUT.replace('.mp4', '_ARCHIVE.mov')
    cut = ['-ss', f'{A / FPS:.5f}', '-t', f'{(B - A) / FPS:.5f}'] if part else ['-t', f"{T['frames'] / FPS:.5f}"]
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', f'{tmp}/list.txt', *cut, '-i', SOUND, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'pcm_s24le', '-map_metadata', '-1', master], check=True)
    for q in os.listdir(tmp): os.remove(f'{tmp}/{q}')
    os.rmdir(tmp); print('master', master, os.path.getsize(master) // 1000000, 'MB')
