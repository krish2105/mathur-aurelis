"""Turns the raw benchmark rows into a summary, a comparison and ten charts.
.venv/bin/python tests/benchmark/analyse.py            needs baseline_* and final_* and facts.json in MATHUR_AURELIS_PROMO/benchmarks/raw
"""
import datetime, csv, json, os
from collections import defaultdict
import matplotlib; matplotlib.use('svg')
import matplotlib.pyplot as plt, numpy as np
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch
from fontTools.ttLib import TTFont

ROOT = 'MATHUR_AURELIS_PROMO/benchmarks'; RAW, OUT, PIC = f'{ROOT}/raw', f'{ROOT}/processed', f'{ROOT}/charts'; os.makedirs(PIC, exist_ok=True)
rows = lambda f: list(csv.DictReader(open(f'{RAW}/{f}.csv'))); cond = lambda f: json.load(open(f'{RAW}/{f}_conditions.json'))
facts = json.load(open(f'{RAW}/facts.json')); pct = lambda v, p: float(np.percentile(v, p)); med = lambda v: float(np.median(v)); SIDES = ('baseline', 'final'); r1 = lambda v: round(v, 1); r2 = lambda v: round(v, 2)

# ---------------------------------------------------------------- summary
def frames(side, kind):
    d = defaultdict(lambda: defaultdict(list))
    for r in rows(f'{side}_{kind}'): d[(r['level'], r['scene'])][r['kind']].append(float(r['ms']))
    out = {}
    for k, v in d.items():
        g, c = np.array(v['interval']), v['complete']; slow = np.sort(g)[-max(1, len(g) // 100):]
        out[k] = dict(frames=len(g), fps=r1(1000 / g.mean()), low1_fps=r1(1000 / slow.mean()), interval_median_ms=r2(med(g)), interval_p95_ms=r2(pct(g, 95)), interval_p99_ms=r2(pct(g, 99)), late_share=round(float((g > 16.67 * 1.06).mean()), 4), over_33=int((g > 33.33 * 1.02).sum()), longest_ms=r1(g.max()),
            cpu_median_ms=r2(med(v['cpu'])), complete_median_ms=r2(med(c)), complete_p95_ms=r2(pct(c, 95)), complete_p99_ms=r2(pct(c, 99)))
    return out
F = {s: frames(s, 'frames') for s in SIDES}; L = {s: frames(s, 'levels') for s in SIDES}; SCENES = [k[1] for k in F['final']]
def picture(side, kind):
    d = {}
    for r in rows(f'{side}_{kind}'): d[(r['level'], r['scene'])] = {k: int(r[k]) for k in ('draw_calls', 'triangles', 'geometries', 'textures', 'programs', 'meshes', 'objects', 'materials')} | dict(picture=r['picture'])
    return d
R = {s: picture(s, 'rendering') for s in SIDES}; RL = picture('final', 'levels_rendering')
LOAD = ['first_paint_ms', 'car_visible_ms', 'interactive_ms', 'cabin_ready_ms', 'everything_ms', 'models_ms', 'textures_ms', 'longest_task_ms', 'blocked_ms', 'transferred_mb']
def load(side):
    d = defaultdict(lambda: defaultdict(list))
    for r in rows(f'{side}_load'):
        for k in LOAD: d[(r['network'], r['cache'])][k].append(float(r[k]))
    return {k: {q: dict(median=r2(med(v)), low=min(v), high=max(v), trials=len(v)) for q, v in x.items()} for k, x in d.items()}
W = {s: load(s) for s in SIDES}
def clicks(side):
    d = defaultdict(list)
    for r in rows(f'{side}_clicks'): d[r['action']].append(float(r['response_ms']))
    return {k: dict(tries=len(v), answered=sum(x > 0 for x in v), median_ms=r1(med([x for x in v if x > 0])) if any(x > 0 for x in v) else None, p95_ms=r1(pct([x for x in v if x > 0], 95)) if any(x > 0 for x in v) else None) for k, v in d.items()}
C = {s: clicks(s) for s in SIDES}
flat = lambda d: {' | '.join(k): v for k, v in d.items()}
json.dump(dict(about='Medians and percentiles over all trials. interval = time between animation callbacks in Chrome (not a reading from the display). complete = time to draw one frame and wait for the graphics chip, including about 2.4 ms that the waiting itself costs.',
    conditions={s: {k: cond(f'{s}_{k}') for k in ('frames', 'levels', 'load', 'clicks')} for s in SIDES}, scenes={s: flat(F[s]) for s in SIDES}, quality_levels={s: flat(L[s]) for s in SIDES}, rendering={s: flat(R[s]) for s in SIDES}, rendering_by_level=flat(RL), loading={s: flat(W[s]) for s in SIDES}, clicks=C, facts=facts), open(f'{OUT}/benchmark_summary.json', 'w'), indent=1)
COMP = []
def compare(area, what, unit, a, b): COMP.append(dict(area=area, measure=what, unit=unit, before=a, after=b, change_percent='' if not a or b is None else r1((b - a) / a * 100)))
for net, c in W['final']:
    for k in LOAD: compare(f'Loading, {net.lower()}, {c}', k.replace('_ms', '').replace('_mb', '').replace('_', ' '), 'MB' if k.endswith('mb') else 'ms', W['baseline'][(net, c)][k]['median'], W['final'][(net, c)][k]['median'])
for s in SCENES:
    a, b = F['baseline'][('high', s)], F['final'][('high', s)]
    for k, u in (('fps', 'per second'), ('low1_fps', 'per second'), ('interval_p99_ms', 'ms'), ('complete_median_ms', 'ms'), ('complete_p99_ms', 'ms'), ('cpu_median_ms', 'ms')): compare(f'Drawing, {s}', k.replace('_ms', '').replace('_', ' '), u, a[k], b[k])
for k in C['final']: compare('Clicks', k, 'ms, median', C['baseline'][k]['median_ms'], C['final'][k]['median_ms'])
for s in SCENES: compare(f'Picture, {s}', 'draw calls', 'count', R['baseline'][('high', s)]['draw_calls'], R['final'][('high', s)]['draw_calls'])
with open(f'{OUT}/benchmark_comparison.csv', 'w', newline='') as f: w = csv.DictWriter(f, COMP[0]); w.writeheader(); w.writerows(COMP)

RUNS = max(int(r['trial']) for r in rows('final_rendering'))
# ---------------------------------------------------------------- charts
fonts = os.path.join('.venv', 'chart-fonts'); os.makedirs(fonts, exist_ok=True)
for n, src in (('Marcellus', '@fontsource/marcellus/files/marcellus-latin-400-normal.woff2'), ('Hanken', '@fontsource-variable/hanken-grotesk/files/hanken-grotesk-latin-wght-normal.woff2')):
    if not os.path.exists(f'{fonts}/{n}.ttf'):
        old = f'{fonts}/{n}-src.ttf'; t = TTFont(old if os.path.exists(old) else 'node_modules/' + src); t.flavor = None  # reading .woff2 needs the brotli package; an unpacked copy does not
        if n == 'Hanken':
            from fontTools.varLib.instancer import instantiateVariableFont; t = instantiateVariableFont(t, {'wght': 450})
        t.save(f'{fonts}/{n}.ttf')
    font_manager.fontManager.addfont(f'{fonts}/{n}.ttf')
TITLE = font_manager.FontProperties(fname=f'{fonts}/Marcellus.ttf').get_name(); BODY = font_manager.FontProperties(fname=f'{fonts}/Hanken.ttf').get_name()
plt.rcParams.update({'font.family': BODY, 'font.size': 12, 'svg.fonttype': 'path', 'axes.spines.top': False, 'axes.spines.right': False, 'axes.spines.left': False, 'xtick.major.size': 0, 'ytick.major.size': 0, 'svg.hashsalt': 'aurelis'})
MODES = {'light': dict(bg='#faf8f5', ink='#1b1815', soft='#645d55', grid='#e4dfd8', gold='#b0843a', steel='#7a8591', shade=['#dcc190', '#b0843a', '#6b4c18'], quiet='#d5d0c9'), 'dark': dict(bg='#12100e', ink='#f4efe8', soft='#aca49a', grid='#2b2723', gold='#cfa452', steel='#75828f', shade=['#6d5427', '#b0843a', '#ecd09a'], quiet='#403a34')}
e = cond('final_frames'); DAY = datetime.datetime.fromisoformat(e['date'].replace('Z', '+00:00')).astimezone().strftime('%Y-%m-%d'); MACHINE = f"MacBook Pro, {e['chip']}, {e['memory_gb']:.0f} GB, {e['os']}, Chrome {e['chrome'].split('.')[0]}, 1440 x 900 at 2x"
def chart(name, title, sub, draw, size=(11, 6.2), note='', left=.22, top=.80, bottom=.14, grid=None):
    for mode, P in MODES.items():
        fig = plt.figure(figsize=size, facecolor=P['bg']); axes = fig.subplots(*grid, squeeze=False).ravel() if grid else [fig.add_subplot()]
        for ax in axes: ax.set_facecolor(P['bg']); ax.tick_params(colors=P['soft'], labelsize=11.5); ax.spines['bottom'].set_color(P['grid']); ax.set_axisbelow(True)
        fig.subplots_adjust(left=left, right=.955, top=top, bottom=bottom, wspace=.42, hspace=.5); draw(axes if grid else axes[0], P, fig); h = size[1]
        fig.text(.045, 1 - .50 / h, title, fontfamily=TITLE, fontsize=21, color=P['ink'], va='center'); fig.text(.045, 1 - .86 / h, sub, fontsize=12.5, color=P['soft'], va='center')
        fig.text(.045, .26 / h, (note + '   ' if note else '') + f'Source: own measurements, {DAY}. {MACHINE}.' if not note.startswith('!') else note[1:], fontsize=9.2, color=P['soft'], va='center')
        end = '' if mode == 'light' else '_dark'; fig.savefig(f'{PIC}/{name}{end}.png', dpi=200, facecolor=P['bg'], metadata={'Software': None}); fig.savefig(f'{PIC}/{name}{end}.svg', facecolor=P['bg'], metadata={'Date': None, 'Creator': None}); plt.close(fig)
def bars(ax, P, y, v, color, h=.34, fmt='{:.0f}', pad=None, label=True):
    lim = ax.get_xlim()[1]
    for a, b in zip(y, v):
        if b is None: continue
        ax.barh(a, b, h, color=color, linewidth=0)
        if label: ax.text(b + lim * .010, a, fmt.format(b), va='center', fontsize=11, color=P['ink'])
def xgrid(ax, P): ax.xaxis.grid(True, color=P['grid'], linewidth=.8); ax.spines['bottom'].set_visible(False)
def key(fig, P, items, x=.955, y=None, size=6.2):
    y = y or 1 - .50 / size
    for name, color in reversed(items):
        t = fig.text(x, y, name, ha='right', va='center', fontsize=11.5, color=P['soft']); fig.canvas.draw(); w = t.get_window_extent().width / fig.bbox.width; x -= w + .012
        fig.patches.append(plt.Rectangle((x - .006, y - .011), .012, .022, transform=fig.transFigure, facecolor=color, edgecolor='none')); x -= .026
def limit(ax, P, x, text, y): ax.axvline(x, color=P['soft'], linewidth=1.5, dashes=(6, 4)); ax.text(x - ax.get_xlim()[1] * .012, y, text, ha='right', va='bottom', fontsize=10.5, color=P['soft'])
n = len(SCENES); Y = np.arange(n)[::-1]

def c1(ax, P, fig):
    ax.set_xlim(0, 68); f = [F['final'][('high', s)] for s in SCENES]; bars(ax, P, Y, [q['fps'] for q in f], P['gold'], .42, '{:.1f}', label=False)
    for y, q in zip(Y, f): ax.plot([q['low1_fps']] * 2, [y - .3, y + .3], color=P['ink'], linewidth=2); ax.text(62.5, y, f"{q['fps']:.0f}", va='center', color=P['ink'], fontsize=12)
    ax.set_yticks(Y, SCENES, color=P['ink']); xgrid(ax, P); ax.set_xticks([0, 15, 30, 45, 60]); limit(ax, P, 60, 'Limit of the test screen: 60', n - .35); ax.set_ylim(-.6, n + .1); key(fig, P, [('Average', P['gold']), ('Slowest 1% of frames', P['ink'])], size=6.6)
chart('fps_by_scene', 'Every scene keeps pace with the screen', f'Frames a second at High quality, {RUNS} runs of 3 seconds each. The browser never asks for more than 60 here.', c1, (11, 6.6), top=.79)
def c2(ax, P, fig):
    ax.set_xlim(0, 18.5); f = [F['final'][('high', s)] for s in SCENES]
    for y, q in zip(Y, f):
        a, b, c = q['complete_median_ms'], q['complete_p95_ms'], q['complete_p99_ms']; ax.plot([a, c], [y, y], color=P['quiet'], linewidth=3, solid_capstyle='round', zorder=1)
        for v, col in zip((a, b, c), P['shade']): ax.scatter(v, y, s=95, color=col, edgecolor=P['bg'], linewidth=2, zorder=3)
        ax.text(c + .32, y, f'{c:.1f}', va='center', fontsize=11, color=P['ink']); ax.text(a - .32, y, f'{a:.1f}', va='center', ha='right', fontsize=11, color=P['ink'])
    ax.set_yticks(Y, SCENES, color=P['ink']); xgrid(ax, P); ax.set_xticks([0, 4, 8, 12, 16]); ax.set_xlabel('Milliseconds, lower is better', color=P['soft']); limit(ax, P, 16.67, 'Time for one frame at 60 a second: 16.7', n - .35); ax.set_ylim(-.6, n + .1); key(fig, P, [('Median', P['shade'][0]), ('95 of 100', P['shade'][1]), ('99 of 100', P['shade'][2])], size=6.8)
chart('frame_time_analysis', 'Time to finish one frame', 'From the first instruction until the graphics chip is done. Includes about 2.4 ms that waiting for the answer costs.', c2, (11, 6.8), top=.80, bottom=.17)
def c3(axes, P, fig):
    lv = ['high', 'balanced', 'performance']; sc = ['Full car', 'Interior', 'Exploded view']
    for ax, s in zip(axes, sc):
        q = [L['final'][(l, s)] for l in lv]; ax.set_xlim(0, 11); bars(ax, P, [2, 1, 0], [v['complete_median_ms'] for v in q], P['gold'], .42, '{:.1f} ms'); ax.set_title(s, loc='left', color=P['ink'], fontsize=13, pad=26); ax.text(0, 2.62, 'Frame time', fontsize=10.5, color=P['soft']); ax.set_ylim(-.5, 2.8)
        ax.set_yticks([2, 1, 0], [f"{l.capitalize()}\n{v['fps']:.0f} a second" for l, v in zip(lv, q)], color=P['ink'], fontsize=11); ax.set_xticks([]); ax.spines['bottom'].set_visible(False)
chart('quality_presets', 'Three quality levels, one pace', 'All three reach 60 frames a second on this computer. The lower levels leave more time spare for slower devices.', c3, (11, 5.3), grid=(1, 3), left=.13, top=.66, bottom=.13)
STEP = [('first_paint_ms', 'Loading screen'), ('car_visible_ms', 'Car on screen'), ('interactive_ms', 'Answers to clicks'), ('cabin_ready_ms', 'Cabin added'), ('everything_ms', 'Everything loaded')]
def pair(ax, P, k, unit=1000, fmt='{:.2f} s'):
    y = np.arange(len(STEP))[::-1] * 1.; a = [W['baseline'][k][q]['median'] / unit for q, _ in STEP]; b = [W['final'][k][q]['median'] / unit for q, _ in STEP]; ax.set_xlim(0, max(a + b) * 1.24); bars(ax, P, y + .19, a, P['steel'], .30, fmt); bars(ax, P, y - .19, b, P['gold'], .30, fmt); ax.set_yticks(y, [t for _, t in STEP], color=P['ink']); xgrid(ax, P)
def c4(axes, P, fig):
    for ax, k, t in zip(axes, [('10 megabits a second', 'cold'), ('This computer', 'cold')], ['First visit at 10 megabits a second', 'First visit, no network delay']): pair(ax, P, k); ax.set_title(t, loc='left', color=P['ink'], fontsize=13, pad=10); ax.xaxis.set_major_formatter(lambda v, _: f'{v:g}'); ax.set_xlabel('Seconds', color=P['soft'])
    key(fig, P, [('Before', P['steel']), ('After', P['gold'])], size=5.8)
chart('loading_performance', 'From opening the page to a finished car', f"Median of {W['final'][('This computer', 'cold')]['car_visible_ms']['trials']} first visits with an empty cache.", c4, (12, 5.8), grid=(1, 2), left=.155, top=.76, bottom=.18)
def c5(axes, P, fig):
    sc = ['Full car', 'Front close-up', 'Interior', 'Exploded view', 'Scroll story']; y = np.arange(5)[::-1]
    for i, (ax, k, t, f) in enumerate(zip(axes, ['draw_calls', 'triangles', 'geometries', 'textures'], ['Draw calls', 'Triangles, thousands', 'Shapes in memory', 'Textures in memory'], ['{:.0f}'] * 4)):
        v = [R['final'][('high', s)][k] / (1000 if k == 'triangles' else 1) for s in sc]; ax.set_xlim(0, max(v) * 1.2); bars(ax, P, y, v, P['gold'], .42, f); ax.set_title(t, loc='left', color=P['ink'], fontsize=13, pad=8); ax.set_yticks(y, sc if i % 2 == 0 else [''] * 5, color=P['ink']); ax.set_xticks([]); ax.spines['bottom'].set_visible(False)
chart('render_complexity', 'What the graphics chip is given each frame', 'High quality, all passes counted: shadow, floor reflection and main picture.', c5, (11, 7.2), grid=(2, 2), left=.14, top=.80, bottom=.10)
def c6(ax, P, fig):
    k = sorted(C['final'], key=lambda q: C['final'][q]['median_ms'] or 0); y = np.arange(len(k))[::-1]; ax.set_xlim(0, 108)
    for a, q in zip(y, k): v = C['final'][q]; ax.plot([v['median_ms'], v['p95_ms']], [a, a], color=P['quiet'], linewidth=3, zorder=1); ax.scatter(v['p95_ms'], a, s=95 if v['p95_ms'] - v['median_ms'] > 1.6 else 0, color=P['shade'][2], edgecolor=P['bg'], linewidth=2, zorder=2); ax.scatter(v['median_ms'], a, s=95, color=P['shade'][0], edgecolor=P['bg'], linewidth=2, zorder=3); ax.text(max(v['p95_ms'], v['median_ms']) + 2, a, f"{v['median_ms']:.0f}" if round(v['median_ms']) == round(v['p95_ms']) else f"{v['median_ms']:.0f} to {v['p95_ms']:.0f}", va='center', fontsize=11, color=P['ink'])
    ax.set_yticks(y, k, color=P['ink']); xgrid(ax, P); ax.set_xticks([0, 20, 40, 60, 80, 100]); ax.set_xlabel('Milliseconds, lower is better', color=P['soft']); limit(ax, P, 100, 'Feels instant below 100', len(k) - .3); ax.set_ylim(-.6, len(k) + .2); key(fig, P, [('Median', P['shade'][0]), ('95 of 100', P['shade'][2])], size=6.6)
chart('interaction_latency', 'From a click to a changed picture', '12 real clicks each, timed from the browser\'s own time stamp to the first new frame.', c6, (11, 6.6), left=.27, top=.79, bottom=.17)
def c7(axes, P, fig):
    s = facts['shipped_mb']; items = sorted(s.items(), key=lambda q: -q[1]); ax = axes[0]; y = np.arange(len(items))[::-1]; ax.set_xlim(0, max(s.values()) * 1.25); bars(ax, P, y, [v for _, v in items], P['gold'], .42, '{:.1f}'); ax.set_yticks(y, [k for k, _ in items], color=P['ink']); ax.set_title(f'On the website: {sum(s.values()):.1f} MB', loc='left', color=P['ink'], fontsize=13, pad=10); ax.set_xticks([]); ax.spines['bottom'].set_visible(False)
    m = facts['file_mb'] | {}; lab = {'exterior': 'Body and glass', 'interior': 'Cabin', 'mechanical': 'Engine and chassis', 'wheels': 'Wheels and brakes'}; ax = axes[1]; it = sorted(m.items(), key=lambda q: -q[1]); y = np.arange(len(it))[::-1]; ax.set_xlim(0, max(v for _, v in it) * 1.25); bars(ax, P, y, [v for _, v in it], P['gold'], .42, '{:.1f}'); ax.set_yticks(y, [lab.get(k, 'Blender master file') for k, _ in it], color=P['ink']); ax.set_title('One detailed car, by assembly', loc='left', color=P['ink'], fontsize=13, pad=10); ax.set_xticks([]); ax.spines['bottom'].set_visible(False)
chart('asset_sizes', 'Where the megabytes go', f"File sizes in MB. A first visit receives {facts['first_visit_models_mb'] + facts['first_visit_code_mb']:.1f} MB of car and code, because both travel compressed. The Blender master ({facts['blender_master_mb']:.0f} MB) stays off it.", c7, (12, 5.4), grid=(1, 2), left=.19, top=.75, bottom=.12, note=f"!Source: sizes of the built files, {facts['date']}, build {facts['build']}.")
def c8(ax, P, fig):
    slow, here = ('10 megabits a second', 'cold'), ('This computer', 'cold'); warm = ('This computer', 'warm'); B, A = W['baseline'], W['final']
    it = [('Loading screen, 10 megabits', B[slow]['first_paint_ms']['median'], A[slow]['first_paint_ms']['median'], 'ms'), ('Car on screen, 10 megabits', B[slow]['car_visible_ms']['median'], A[slow]['car_visible_ms']['median'], 'ms'), ('Everything loaded, 10 megabits', B[slow]['everything_ms']['median'], A[slow]['everything_ms']['median'], 'ms'), ('Car on screen, no network delay', B[here]['car_visible_ms']['median'], A[here]['car_visible_ms']['median'], 'ms'), ('Everything loaded, no network delay', B[here]['everything_ms']['median'], A[here]['everything_ms']['median'], 'ms'), ('Everything loaded, second visit', B[warm]['everything_ms']['median'], A[warm]['everything_ms']['median'], 'ms'), ('Longest freeze while loading', B[here]['longest_task_ms']['median'], A[here]['longest_task_ms']['median'], 'ms'),
        ('Finishing a frame, median of 10 scenes', med([F['baseline'][('high', s)]['complete_median_ms'] for s in SCENES]), med([F['final'][('high', s)]['complete_median_ms'] for s in SCENES]), 'ms'), ('Click response, median of 10 actions', med([C['baseline'][k]['median_ms'] for k in C['final'] if C['baseline'][k]['median_ms']]), med([C['final'][k]['median_ms'] for k in C['final'] if C['baseline'][k]['median_ms']]), 'ms')]
    y = np.arange(len(it))[::-1]; ax.set_xlim(-118, 48); ax.axvline(0, color=P['soft'], linewidth=1)
    for a, (t, b, c, u) in zip(y, it): d = (c - b) / b * 100; ax.barh(a, d, .42, color=P['gold'] if d <= 0 else P['steel'], linewidth=0); ax.text(d - 1.5 if d <= 0 else d + 1.5, a, f'{d:+.0f}%', ha='right' if d <= 0 else 'left', va='center', fontsize=11.5, color=P['ink']); f = (lambda v: f'{int(v + .5)}' if v >= 20 or v == 0 else f'{v:.1f}'); ax.text(46, a, f'{f(b)} to {f(c)} {u}', ha='right', va='center', fontsize=11, color=P['soft'])
    ax.set_yticks(y, [q[0] for q in it], color=P['ink']); ax.set_xticks([-100, -75, -50, -25, 0], ['-100%', '-75%', '-50%', '-25%', '0']); xgrid(ax, P); key(fig, P, [('Shorter', P['gold']), ('Longer', P['steel'])], size=6.0)
chart('before_after', 'Before and after', 'Change in waiting time. Shorter is better. Same computer, browser, window and steps.', c8, (11.6, 6.0), left=.30, top=.80)
FEAT = json.load(open('tests/benchmark/features.json')); STATE = ['Tested', 'Built, not fully verified', 'Illustration only', 'Not built']; cnt = {s: sum(f['state'] == s for f in FEAT) for s in STATE}
def c9(ax, P, fig):
    y = np.arange(4)[::-1]; ax.set_xlim(0, max(cnt.values()) * 1.2); col = [P['gold'], P['steel'], P['quiet'], P['quiet']]
    for a, s, c in zip(y, STATE, col): ax.barh(a, cnt[s], .42, color=c, linewidth=0); ax.text(cnt[s] + max(cnt.values()) * .012, a, f'{cnt[s]}   ({cnt[s] / len(FEAT) * 100:.0f}%)', va='center', color=P['ink'], fontsize=12)
    ax.set_yticks(y, STATE, color=P['ink']); ax.set_xticks([]); ax.spines['bottom'].set_visible(False)
chart('feature_coverage', f'What is finished, and what is not', f'{len(FEAT)} features, sorted by the evidence for each. The full list is in the report.', c9, (11, 4.4), left=.24, top=.70, bottom=.12, note=f"!Source: browser and unit tests of build {facts['build']}, {facts['date']}. 'Tested' means an automatic check confirms it in the running app.")
def c10(axes, P, fig):
    it = [(facts['paints'], 'factory paints'), (facts['finishes'], 'paint finishes'), (facts['wheels'], 'wheel designs'), (facts['leathers'], 'seat leathers'), (facts['trims'], 'cabin trims'), (facts['ambient'], 'ambient lights'), (facts['movable'], 'parts that open or move'), (facts['selectable'], 'parts you can select')]
    for ax, (v, t) in zip(axes, it): ax.axis('off'); ax.plot([0, 1], [1, 1], color=P['gold'], linewidth=1.2, transform=ax.transAxes, clip_on=False); ax.text(0, .44, str(v), fontfamily=TITLE, fontsize=44, color=P['ink'], transform=ax.transAxes); ax.text(0, .16, t, fontsize=12.5, color=P['soft'], transform=ax.transAxes)
chart('configurator_capabilities', 'What can be changed', 'Counted in the running app. On top of the factory paints, any colour can be mixed by name, slider or code.', c10, (11, 5.6), grid=(2, 4), left=.045, top=.76, bottom=.12, note=f"!Source: counted in build {facts['build']}, {facts['date']}.")
print('comparison rows', len(COMP)); [print(f"{c['area'][:44]:46}{c['measure'][:26]:28}{c['before']!s:>8} {c['after']!s:>8} {c['change_percent']!s:>7}") for c in COMP if c['area'].startswith(('Loading', 'Clicks')) or c['measure'] == 'complete median']
