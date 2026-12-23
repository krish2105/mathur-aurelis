"""Makes the files to publish from the finished masters and checks each one.
.venv/bin/python film/deliver.py <folder with main_ARCHIVE.mov and cut30_ARCHIVE.mov>
"""
import json, os, re, subprocess, sys
SRC, V = sys.argv[1], 'MATHUR_AURELIS_PROMO/video'; os.makedirs(V, exist_ok=True); run = lambda *a: subprocess.run(a, capture_output=True, text=True)
BT = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
def encode(src, dst, w, h, rate, frames):
    """Two passes, so the bits go where the picture needs them. Closed groups of one second, constant 30 a second."""
    vf = ['-vf', f'scale={w}:{h}:flags=lanczos,format=yuv420p,setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv']; log = dst + '.log'
    x = ['-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-b:v', f'{rate}M', '-maxrate', '24M', '-bufsize', '24M', '-r', '30', '-fps_mode', 'cfr', '-g', '30', '-keyint_min', '15', '-bf', '2', '-flags', '+cgop', '-x264-params', 'open-gop=0:aq-mode=3:aq-strength=0.9', *BT, '-passlogfile', log]
    a = run('ffmpeg', '-y', '-v', 'error', '-i', src, *vf, *x, '-pass', '1', '-an', '-f', 'null', '/dev/null'); b = run('ffmpeg', '-y', '-v', 'error', '-i', src, *vf, *x, '-pass', '2', '-frames:v', str(frames), '-c:a', 'aac_at', '-b:a', '256k', '-ar', '48000', '-ac', '2', '-map_metadata', '-1', '-fflags', '+bitexact', '-movflags', '+faststart', dst)
    for f in os.listdir(V):
        if '.log' in f: os.remove(f'{V}/{f}')
    if a.returncode or b.returncode: print(a.stderr[-400:], b.stderr[-400:]); sys.exit(1)
JOBS = [('main', 'MATHUR_AURELIS_INSTAGRAM_REEL_1440x2560_30FPS', 1440, 2560, 12, 1800), ('main', 'MATHUR_AURELIS_INSTAGRAM_REEL_1080x1920_30FPS', 1080, 1920, 9, 1800), ('cut30', 'MATHUR_AURELIS_30S_CUT_1080x1920_30FPS', 1080, 1920, 10, 900)]
just = next((a[5:] for a in sys.argv if a.startswith('only=')), None)      # only=cut30 makes that file again and keeps the others
for s, n, w, h, r, f in JOBS:
    if just in (None, s): encode(f'{SRC}/{s}_ARCHIVE.mov', f'{V}/{n}.mp4', w, h, r, f)
arch = f'{V}/MATHUR_AURELIS_ARCHIVAL_MASTER_1440x2560.mp4'
if just != 'cut30': run('ffmpeg', '-y', '-v', 'error', '-i', f'{SRC}/main_ARCHIVE.mov', '-vf', 'setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv', '-c:v', 'libx264', '-profile:v', 'high422', '-pix_fmt', 'yuv422p10le', '-preset', 'medium', '-crf', '12', '-g', '30', *BT, '-c:a', 'aac_at', '-b:a', '320k', '-map_metadata', '-1', '-fflags', '+bitexact', '-movflags', '+faststart', arch)
report = []
for p, w, h, f in [(f'{V}/{n}.mp4', w, h, f) for _, n, w, h, _, f in JOBS] + [(arch, 1440, 2560, 1800)]:
    d = json.loads(run('ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', p).stdout); v = next(s for s in d['streams'] if s['codec_type'] == 'video'); a = next(s for s in d['streams'] if s['codec_type'] == 'audio')
    pk = json.loads(run('ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'packet=pts_time,size,flags', '-of', 'json', p).stdout)['packets']; t = sorted(float(q['pts_time']) for q in pk); steps = {round(y - x, 4) for x, y in zip(t, t[1:])}
    sec = {}; [sec.__setitem__(int(float(q['pts_time'])), sec.get(int(float(q['pts_time'])), 0) + int(q['size'])) for q in pk]
    err = run('ffmpeg', '-v', 'info', '-i', p, '-vf', 'blackdetect=d=0.4:pix_th=0.03,freezedetect=n=-68dB:d=0.7', '-af', 'ebur128=peak=true,silencedetect=n=-55dB:d=1.2', '-f', 'null', '-').stderr
    loud = [float(x) for x in re.findall(r'I:\s+(-?[\d.]+) LUFS', err)][-1]; peak = [float(x) for x in re.findall(r'Peak:\s+(-?[\d.]+) dBFS', err)][-1]; head = open(p, 'rb').read(4000000); e2 = run('ffmpeg', '-v', 'error', '-i', p, '-f', 'null', '-').stderr
    report.append(dict(file=os.path.basename(p), megabytes=round(os.path.getsize(p) / 1e6, 1), size=f"{v['width']}x{v['height']}", codec=f"{v['codec_name']} {v['profile']} level {v['level'] / 10}", pixels=v['pix_fmt'], scan=v.get('field_order', '?'), colour=f"{v.get('color_space')}/{v.get('color_primaries')}/{v.get('color_transfer')}/{v.get('color_range')}", rate=v['avg_frame_rate'], frames=int(v['nb_read_frames']), constant_rate=len(steps) <= 2 and max(steps) - min(steps) < .0005,
        seconds=float(d['format']['duration']), average_mbps=round(int(d['format']['bit_rate']) / 1e6, 1), peak_mbps=round(max(sec.values()) * 8 / 1e6, 1), key_frames=sum('K' in q['flags'] for q in pk), sound=f"{a['codec_name']} {a['channels']} channels {a['sample_rate']} Hz {int(a.get('bit_rate', 0)) // 1000} kbps", loudness_lufs=loud, peak_dbfs=peak, starts_fast=0 < head.find(b'moov') < (head.find(b'mdat') if head.find(b'mdat') > 0 else 1e12), decode_errors=e2.strip() or 'none', black=re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', err), frozen=re.findall(r'freeze_start: ([\d.]+)', err), silent=re.findall(r'silence_start: ([\d.]+)', err), ok=(v['width'], v['height'], int(v['nb_read_frames'])) == (w, h, f)))
json.dump(report, open(f'{V}/checks.json', 'w'), indent=1); [print(json.dumps(r)) for r in report]
