// Writes the benchmark report as Markdown and PDF from the measured data.  node tests/benchmark/report.mjs
import { readFileSync, writeFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import { resolve } from 'node:path'
import { chromium } from 'playwright-core'
const ROOT = 'MATHUR_AURELIS_PROMO/benchmarks', D = JSON.parse(readFileSync(`${ROOT}/processed/benchmark_summary.json`, 'utf8')), F = D.facts, FEAT = JSON.parse(readFileSync('tests/benchmark/features.json', 'utf8'))
const parse = (t) => { const out = []; let row = [''], q = false; for (const ch of t) { if (ch === '"') q = !q; else if (ch === ',' && !q) row.push(''); else if (ch === '\n' && !q) { out.push(row); row = [''] } else row[row.length - 1] += ch } if (row.length > 1) out.push(row); const [h, ...r] = out; return r.map((x) => Object.fromEntries(h.map((k, i) => [k.trim(), (x[i] ?? '').trim()]))) }
const EXT = parse(readFileSync(`${ROOT}/processed/feature_comparison.csv`, 'utf8').replace(/\r/g, '')), CMP = parse(readFileSync(`${ROOT}/processed/benchmark_comparison.csv`, 'utf8').replace(/\r/g, ''))
const n0 = (v) => Math.round(v).toLocaleString('en-GB'), n1 = (v) => (+v).toFixed(1), table = (h, r) => `| ${h.join(' | ')} |\n|${h.map(() => '---').join('|')}|\n${r.map((x) => `| ${x.join(' | ')} |`).join('\n')}\n`
const S = Object.keys(D.scenes.final).map((k) => k.split(' | ')[1]), sc = (side, s) => D.scenes[side][`high | ${s}`], ld = (side, k, q) => D.loading[side][k][q].median, slow = '10 megabits a second | cold', here = 'This computer | cold', again = 'This computer | warm', env = D.conditions.final.frames, eb = D.conditions.baseline.frames
const ch = (b, a) => (b ? `${a - b > 0 ? '+' : ''}${Math.round(((a - b) / b) * 100)}%` : ''), lvl = ['high', 'balanced', 'performance'], mid = (l) => { const q = [...l].sort((x, y) => x - y), h = q.length >> 1; return q.length % 2 ? q[h] : (q[h - 1] + q[h]) / 2 }, done = (s) => mid(S.map((x) => sc(s, x).complete_median_ms))
const states = ['Tested', 'Built, not fully verified', 'Illustration only', 'Not built'], n = (s) => FEAT.filter((f) => f.state === s).length, worse = CMP.filter((c) => +c.change_percent > 5 && Math.abs(+c.after - +c.before) >= (c.unit.startsWith('ms') ? 1 : 0.5) && /ms/.test(c.unit))
const brands = [...new Set(EXT.map((x) => x.brand))], feats = [...new Set(EXT.map((x) => x.feature))], mark = { Verified: 'Yes', 'Not observed': '–', 'Could not verify': '?' }
const OWN = 'Yes, tested', T = { frames: Math.max(...readFileSync(`${ROOT}/raw/final_rendering.csv`, 'utf8').trim().split('\n').slice(1).map((l) => +l.split(',')[2])), load: D.loading.final[here].car_visible_ms.trials }
const md = `# Mathur Aurelis: technical benchmark report

An original concept car and its real-time 3D configurator. The car, the brand and every engineering figure are fictional. The measurements in this report are real.

**Measured** ${new Date(env.date).toLocaleDateString('sv')} on a MacBook Pro with ${env.chip}, ${env.memory_gb} GB memory, ${env.os}, Chrome ${env.chrome}, on mains power, window ${env.viewport}. Graphics: ${env.gpu}. The baseline is build \`${eb.build}\` (tag v1.0). The final version is build \`${env.build}\`.

## In short

- **All ten scenes hold 60 frames a second** at High quality, before and after. 60 is the limit of the test screen, not of the car.
- **A frame is finished in ${n1(done('final'))} ms** (median of ten scenes, before: ${n1(done('baseline'))} ms). There are 16.7 ms available.
- **The first visit is quicker.** At 10 megabits a second the car appears after ${(ld('final', slow, 'car_visible_ms') / 1000).toFixed(2)} s (before: ${(ld('baseline', slow, 'car_visible_ms') / 1000).toFixed(2)} s), and everything is there after ${(ld('final', slow, 'everything_ms') / 1000).toFixed(2)} s (before: ${(ld('baseline', slow, 'everything_ms') / 1000).toFixed(2)} s).
- **The page no longer freezes while the car arrives.** In a typical first visit the longest pause was ${n0(ld('baseline', here, 'longest_task_ms'))} ms. ${ld('final', here, 'longest_task_ms') ? `Now it is ${n0(ld('final', here, 'longest_task_ms'))} ms.` : 'Now no visit had a pause of 50 ms or longer, the shortest one the browser reports. An earlier run on a busier computer had pauses of 50 to 91 ms in 3 of 10 first visits.'}
- **The benchmark found a real fault.** The View, Open, Lights and Studio menus were cut off at the edge of the screen. They now open fully, and a test watches them.

## How it was measured

| Term | Meaning |
|---|---|
| Frames a second | Pace at which Chrome asks the page for a new frame. It comes from the browser's animation timer. It is not a reading from the display itself. |
| Slowest 1% | Average pace of the slowest one in a hundred frames. |
| Time to finish a frame | From the first instruction until the graphics chip reports that the picture is done. This includes about 2.4 ms that asking for that answer costs, so the true time is a little shorter. |
| Processor time | The part of a frame spent in the page's own code. |
| Click response | From the browser's own time stamp of a real mouse click to the first new frame that shows the result. |

- Each scene ran ${T.frames} times for 3 seconds in a fresh page, while the camera, paint, parts or scroll position kept changing. The quality levels ran 3 times. Page loads ran ${T.load} times each. Each click ran 12 times.
- Before and after used the same computer, browser, window, steps and test program. Files were sent compressed, the way the live site sends them.
- For movement and loading, the old and the new version took turns, run by run. A first attempt measured all old runs and then all new ones. It was thrown away, because other programs on the computer had slowed one half more than the other.
- An earlier loading run ended before all visits were done, so it was repeated in full. The report uses the full run. The earlier rows are kept in \`raw/*_load_earlier_run.csv\` and agree with it: the car appeared after 1.62 s in both.
- Chrome ran without a visible window. Other programs were open on the computer (load ${eb.other_load} before, ${env.other_load} after, on 12 cores), so differences under about 1 ms mean nothing.
- A finer timer for the graphics chip alone was tried and left out. It reported 20 to 47 ms while frames arrived every 16.7 ms, so it could not be right.

## Movement

![Frames a second](../charts/fps_by_scene.png)

${table(['Scene', 'Frames a second', 'Slowest 1%', 'Median', '95 of 100', '99 of 100', 'Late frames', 'Over 33.3 ms', 'Longest'], S.map((s) => { const f = sc('final', s); return [s, n1(f.fps), n1(f.low1_fps), f.interval_median_ms + ' ms', f.interval_p95_ms + ' ms', f.interval_p99_ms + ' ms', (f.late_share * 100).toFixed(1) + '%', f.over_33, n1(f.longest_ms) + ' ms'] }))}
"Late" means more than 6% over 16.67 ms. A strict count above 16.67 ms would only show the rounding of the browser's timer, which reports 16.6 and 16.7 in turn.

![Time to finish a frame](../charts/frame_time_analysis.png)

${table(['Scene', 'Finish a frame, before', 'After', '99 of 100, before', 'After', 'Processor, after'], S.map((s) => { const a = sc('baseline', s), b = sc('final', s); return [s, n1(a.complete_median_ms) + ' ms', n1(b.complete_median_ms) + ' ms', n1(a.complete_p99_ms) + ' ms', n1(b.complete_p99_ms) + ' ms', n1(b.cpu_median_ms) + ' ms'] }))}

### Quality levels

![Quality levels](../charts/quality_presets.png)

${table(['Level', 'Scene', 'Frames a second', 'Finish a frame', 'Draw calls', 'Triangles', 'Picture size'], lvl.flatMap((l) => ['Full car', 'Interior', 'Exploded view'].map((s) => { const f = D.quality_levels.final[`${l} | ${s}`], r = D.rendering_by_level[`${l} | ${s}`]; return [l[0].toUpperCase() + l.slice(1), s, n1(f.fps), n1(f.complete_median_ms) + ' ms', r.draw_calls, n0(r.triangles), r.picture.replace('x', ' x ')] })))}

## What is drawn

![Rendering load](../charts/render_complexity.png)

${table(['Scene', 'Draw calls', 'Triangles', 'Shapes', 'Textures', 'Programs', 'Meshes', 'Objects', 'Materials'], S.map((s) => { const r = D.rendering.final[`high | ${s}`]; return [s, r.draw_calls, n0(r.triangles), r.geometries, r.textures, r.programs, r.meshes, r.objects, r.materials] }))}
Draw calls and triangles cover every pass of one frame: the shadow when something moves, the reflection in the floor, and the main picture. The counter is set to zero once per frame, before the first pass.

**Graphics memory cannot be read from a web page.** As an estimate from sizes and formats, the car's shapes hold ${n0(env.memory.geometry_mb)} MB, its textures ${n0(env.memory.textures_mb)} MB, the picture buffers ${n0(env.memory.picture_mb)} MB and the shadow ${n0(env.memory.shadow_mb)} MB. The page itself used ${n0(env.memory.js_heap_mb)} MB of ordinary memory.

## Loading

![Loading](../charts/loading_performance.png)

${table(['Moment', '10 megabits, before', 'After', 'No delay, before', 'After', 'Second visit, before', 'After'], [['Loading screen', 'first_paint_ms'], ['Car on screen', 'car_visible_ms'], ['Answers to clicks', 'interactive_ms'], ['Cabin added', 'cabin_ready_ms'], ['Everything loaded', 'everything_ms'], ['Longest pause', 'longest_task_ms']].map(([t, k]) => [t, ...[slow, here, again].flatMap((w) => ['baseline', 'final'].map((s) => n0(ld(s, w, k)) + ' ms'))]))}
A first visit receives ${n1(ld('final', here, 'transferred_mb'))} MB. A second visit receives almost nothing. No studio photo is needed for the first picture. Each of the three outdoor studios adds about 1.6 MB when it is chosen.

## Clicks

![Click response](../charts/interaction_latency.png)

${table(['Action', 'Before, median', 'After, median', 'After, 95 of 100', 'Answered, before', 'After'], Object.entries(D.clicks.final).map(([k, v]) => { const b = D.clicks.baseline[k]; return [k, b.median_ms ? n0(b.median_ms) + ' ms' : 'no answer', n0(v.median_ms) + ' ms', n0(v.p95_ms) + ' ms', `${b.answered} of ${b.tries}`, `${v.answered} of ${v.tries}`] }))}

## What was changed, and why

| Finding | Fix | Result |
|---|---|---|
| The dock menus had the same style name as the page header, which squeezed them to 68 pixels and pushed them off the screen | Own names, and a height that fits above the bar on phones | Opening the bonnet from the menu: ${D.clicks.baseline['Open the bonnet'].answered} of 12 tries before, ${D.clicks.final['Open the bonnet'].answered} of 12 now |
| The page stood still while the browser built the programs for paint, glass and leather | They are now built in the background, and parts appear when theirs are ready | Longest pause in a typical first visit: ${n0(ld('baseline', here, 'longest_task_ms'))} ms before, ${ld('final', here, 'longest_task_ms') ? n0(ld('final', here, 'longest_task_ms')) + ' ms' : 'under 50 ms'} now |
| The model was read one number at a time | It is read straight from memory. A test proves the shape is the same | Everything loaded, second visit: ${n0(ld('baseline', again, 'everything_ms'))} ms before, ${n0(ld('final', again, 'everything_ms'))} ms now |
| Nothing was shown until the program had arrived | The loading screen is part of the page itself | First sign of the page at 10 megabits: ${n0(ld('baseline', slow, 'first_paint_ms'))} ms before, ${n0(ld('final', slow, 'first_paint_ms'))} ms now |
| The car was only requested after the program had arrived | The page asks for it at once | Car on screen at 10 megabits: ${n0(ld('baseline', slow, 'car_visible_ms'))} ms before, ${n0(ld('final', slow, 'car_visible_ms'))} ms now |
| The floor worked out rain ripples in dry studios too | Only the rainy studio does | No difference that can be measured on this computer. It saves work on slower ones |

![Before and after](../charts/before_after.png)

${worse.length ? `**What got slower.** The last car file arrives a little later, because the browser now builds the paint programs in the same moments. The car, the cabin and the finished scene still appear sooner. In numbers: ${worse.map((c) => `${c.area.replace(/^(Loading|Drawing), /, '')}, ${{ models: 'last car file', 'complete p99': 'slowest 1% of frames finished' }[c.measure] ?? c.measure}: ${Math.round(c.before * 10) / 10} to ${Math.round(c.after * 10) / 10} ms`).join('; ')}.` : 'No measurement got slower by more than 5% and 1 ms.'} The detail, the materials and the picture sizes are unchanged. Nothing was removed.

## The car as files

![File sizes](../charts/asset_sizes.png)

${table(['Item', 'Amount'], [['Parts', F.parts], ['Parts you can select', F.selectable], ['Parts that open or move', F.movable], ['Triangles in memory, all four wheel designs', n0(F.triangles)], ['Vertices', n0(F.vertices)], ['Materials in the scene', F.materials], ['Body and glass', n1(F.file_mb.exterior) + ' MB'], ['Cabin', n1(F.file_mb.interior) + ' MB'], ['Engine and chassis', n1(F.file_mb.mechanical) + ' MB'], ['Wheels and brakes', F.file_mb.wheels.toFixed(2) + ' MB'], ['Blender master file', n1(F.blender_master_mb) + ' MB'], ['Textures', Object.entries(F.textures).map(([k, v]) => `${k.replace('.webp', '')} ${v}`).join(', ')]])}

## Configurator

![Choices](../charts/configurator_capabilities.png)

${table(['Choice', 'Options'], [['Factory paints', F.paints], ['Paint finishes', F.finishes], ['Own colours', 'Any, by HEX, RGB or HSV'], ['Wheel designs and finishes', `${F.wheels} and ${F.wheel_finishes}`], ['Seat leathers', F.leathers], ['Cabin trims', F.trims], ['Stitching colours', F.stitching], ['Carpets and headliners', `${F.carpets} and ${F.headliners}`], ['Ambient light colours', F.ambient], ['Brake calipers', F.calipers]])}

## What is finished, and what is not

![Feature coverage](../charts/feature_coverage.png)

${table(['Area', 'Feature', 'State', 'Evidence'], FEAT.map((f) => [f.area, f.feature, f.state, f.evidence.replace(/\|/g, '/')]))}

## Next to the car makers (features only)

This table is about features, not speed. No car maker's site was measured, so no speed comparison is made. It rests on official pages and press releases read on 23 December 2026. No live configurator was operated: most refuse automated reading. **Yes** means an official source describes it. **–** means the source read does not mention it. **?** means it could not be checked, which is not a "no". Some entries describe a showroom tool or a separate app. Sources and notes are in \`processed/feature_comparison.csv\` and \`documentation/source_register.md\`.

${table(['Feature', 'Mathur Aurelis', ...brands.map((b) => b.replace(' Exclusive Manufaktur', '').replace(' Individual', ''))], feats.map((f) => [f, OWN, ...brands.map((b) => mark[EXT.find((x) => x.brand === b && x.feature === f)?.state] ?? '?')]))}
These gaps do not show that a feature is missing elsewhere. They give no ground for words like "first" or "only", so the film and the captions don't use them.

## Limits of this report

- One computer, one browser. Speed on phones, Windows PCs, Safari and Firefox was not measured.
- The test screen stops at 60 frames a second, so spare speed shows only in the time to finish a frame.
- Chrome's network limit imitates a 10 megabit line with 40 ms delay. Real networks vary more.
- With ${T.load} loads and 12 clicks each, the slowest values are a guide, not a guarantee.

## Repeat it

\`\`\`
npm run build
node tests/benchmark/run.mjs final load      (then frames, levels and clicks, one after another)
node tests/benchmark/facts.mjs
.venv/bin/python tests/benchmark/analyse.py
node tests/benchmark/report.mjs
\`\`\`
`
const REP = `${ROOT}/report/MATHUR_AURELIS_TECHNICAL_BENCHMARK_REPORT`; writeFileSync(REP + '.md', md)
// Markdown to a printed page
const inl = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>'), blocks = md.split(/\n\n+/).map((b) => {
  b = b.trim(); let m
  if ((m = b.match(/^(#+) (.*)$/s))) return `<h${m[1].length}>${inl(m[2])}</h${m[1].length}>`
  if ((m = b.match(/^!\[(.*?)\]\((.*?)\)$/))) return `<img alt="${m[1]}" src="${pathToFileURL(resolve(`${ROOT}/report`, m[2].replace('.png', '.svg'))).href}">`
  if (b.startsWith('```')) return `<pre>${b.replace(/```\n?/g, '').replace(/</g, '&lt;')}</pre>`
  if (b.startsWith('|')) { const lines = b.split('\n'), end = lines.findIndex((l) => !l.startsWith('|')), t = end < 0 ? lines : lines.slice(0, end), r = t.map((l) => l.slice(1, -1).split('|').map((c) => inl(c.trim()))); return `<table class="c${r[0].length}"><tr>${r[0].map((c) => `<th>${c}</th>`).join('')}</tr>${r.slice(2).map((x) => `<tr>${x.map((c) => `<td>${c}</td>`).join('')}</tr>`).join('')}</table>${end < 0 ? '' : `<p>${inl(lines.slice(end).join(' '))}</p>`}` }
  if (b.startsWith('- ')) return `<ul>${b.split('\n').map((l) => `<li>${inl(l.slice(2))}</li>`).join('')}</ul>`
  return `<p>${inl(b)}</p>`
}).join('\n')
const font = (f) => pathToFileURL(resolve('node_modules', f)).href, html = `<!doctype html><html lang="en"><meta charset="utf-8"><title>Mathur Aurelis: technical benchmark report</title><style>@font-face{font-family:Marcellus;src:url(${font('@fontsource/marcellus/files/marcellus-latin-400-normal.woff2')})}@font-face{font-family:Hanken;font-weight:100 900;src:url(${font('@fontsource-variable/hanken-grotesk/files/hanken-grotesk-latin-wght-normal.woff2')})}
@page{size:A4;margin:17mm 16mm 18mm}*{box-sizing:border-box}body{font:9.6pt/1.5 Hanken;color:#1b1815;margin:0}h1,h2,h3{font-family:Marcellus;font-weight:400;line-height:1.2;break-after:avoid}h1{font-size:27pt;margin:6mm 0 5mm}h2{font-size:17pt;margin:9mm 0 3mm;padding-top:3mm;border-top:.6pt solid #b0843a}h3{font-size:13pt;margin:6mm 0 2mm}p,ul{margin:0 0 3.2mm}ul{padding-left:5mm}li{margin-bottom:1.2mm}img{display:block;width:100%;margin:2mm 0 4mm;break-inside:avoid;border-radius:1.5mm}table{width:100%;border-collapse:collapse;margin:0 0 4mm;font-size:8.2pt;line-height:1.35}th{font-weight:600;text-align:left;color:#645d55;border-bottom:.8pt solid #1b1815;padding:1.2mm 1.6mm 1.2mm 0;vertical-align:bottom}td{border-bottom:.4pt solid #ddd7cf;padding:1.25mm 1.6mm 1.25mm 0;vertical-align:top}tr{break-inside:avoid}.c12{font-size:7pt}code{font:8.4pt ui-monospace,monospace}pre{font:8.4pt/1.5 ui-monospace,monospace;background:#f4f0ea;padding:3mm;border-radius:1.5mm;white-space:pre-wrap}</style><body>${blocks}</body></html>`
const tmp = `${ROOT}/report/.print.html`; writeFileSync(tmp, html); const b = await chromium.launch({ channel: 'chrome', headless: true }), p = await b.newPage(); await p.goto(pathToFileURL(resolve(tmp)).href); await p.evaluate(() => document.fonts.ready)
await p.pdf({ path: REP + '.pdf', preferCSSPageSize: true, printBackground: true, displayHeaderFooter: true, headerTemplate: '<i></i>', footerTemplate: '<div style="font-size:7.5px;color:#645d55;width:100%;padding:0 16mm;display:flex;justify-content:space-between"><span>Mathur Aurelis: technical benchmark report</span><span class="pageNumber"></span></div>' }); await b.close()
import('node:fs').then((f) => f.rmSync(tmp)); console.log('report written', md.length, 'characters; slower:', worse.length)
