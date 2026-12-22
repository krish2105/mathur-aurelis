/**
 * Makes the size file, the drawing sheet, the brand guide and the test report from the finished car, so the numbers always match the model.
 *   node scripts/make-docs.mjs            everything
 *   node scripts/make-docs.mjs spec       only: spec, drawings, brand or report
 */
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const want = process.argv.slice(2), on = (k) => !want.length || want.includes(k)
const json = (f) => JSON.parse(readFileSync(f, 'utf8'))
const parts = json('src/data/components.json').components
const mm = (v) => Math.round(v * 1000)

// ---------------------------------------------------------------- sizes
const outside = parts.filter((c) => c.file === 'exterior'), body = outside.filter((c) => !c.id.includes('mirror'))
const span = (list, i) => [Math.min(...list.map((c) => c.min[i])), Math.max(...list.map((c) => c.max[i]))]
const [tail, nose] = span(outside, 0), [, top] = span(outside, 1), side = span(body, 2), mirrors = span(outside, 2)
const AXLE = 1.6
const spec = {
  note: 'Mathur Aurelis is a fictional concept car. Sizes are measured from the 3D model. Everything under "concept" is an invented target, not a tested or certified figure.',
  units: 'millimetres unless stated',
  measured: {
    length: mm(nose - tail), width_body: mm(side[1] - side[0]), width_with_mirrors: mm(mirrors[1] - mirrors[0]), height: mm(top),
    wheelbase: mm(AXLE * 2), front_overhang: mm(nose - AXLE), rear_overhang: mm(-AXLE - tail), tyre_outer_diameter: 747, doors: 4,
    seats: ['front_seat_left', 'front_seat_right', 'rear_seat_left', 'rear_seat_centre', 'rear_seat_right'].filter((id) => parts.some((p) => p.id === id)).length,
  },
  model: { scale: '1:1, one unit is one metre', clickable_parts: parts.filter((c) => c.selectable !== false).length, objects: parts.length, triangles: parts.reduce((n, c) => n + c.triangles, 0) },
  concept: Object.fromEntries(['engine_block', 'crankshaft_and_pistons', 'belt_starter_generator', 'transmission', 'battery_48v', 'fuel_tank', 'brake_disc'].map((id) => { const p = parts.find((c) => c.id === id); return [id, { name: p.name, ...p.specs }] })),
}
if (on('spec')) { writeFileSync('docs/spec.json', JSON.stringify(spec, null, 2) + '\n'); console.log('docs/spec.json', spec.measured) }

// ---------------------------------------------------------------- shared look
const font = (f) => `url(data:font/woff2;base64,${readFileSync(f).toString('base64')})`
const FONTS = `@font-face{font-family:Marcellus;src:${font('node_modules/@fontsource/marcellus/files/marcellus-latin-400-normal.woff2')}}
@font-face{font-family:Hanken;font-weight:100 900;src:${font('node_modules/@fontsource-variable/hanken-grotesk/files/hanken-grotesk-latin-wght-normal.woff2')}}`
const src = readFileSync('src/brand/emblem.ts', 'utf8'), pick = (k) => src.match(new RegExp(`${k} = '([^']+)'`))[1]
const WORD = [...src.slice(src.indexOf('WORDMARK')).matchAll(/'(M[^']+)'/g)].map((m) => `<path d="${m[1]}"/>`).join('')
const wordmark = (h) => `<svg class="word" viewBox="0 -1 230 34.4" height="${h}" fill="currentColor">${WORD}</svg>`
const emblem = (w, sun = '#c9a877') => `<svg class="emblem" viewBox="-70 -56 140 110" width="${w}"><path d="${pick('EMBLEM_M')}" fill="currentColor"/><path d="${pick('EMBLEM_SUN')}" fill="${sun}"/></svg>`
async function print(html, name, width, height, png) {
  const { chromium } = await import('playwright-core'), page_ = `docs/source/.${name}.html`
  writeFileSync(page_, html)
  const b = await chromium.launch({ channel: 'chrome' }), p = await b.newPage({ viewport: { width, height }, deviceScaleFactor: 2 })
  await p.goto(pathToFileURL(resolve(page_)).href); await p.evaluate(() => document.fonts.ready)
  await p.pdf({ path: `docs/${png?.dir ?? ''}${name}.pdf`, width: `${width}px`, height: `${height}px`, printBackground: true })
  if (png) await p.screenshot({ path: `docs/${png.dir ?? ''}${name}.png`, fullPage: true })
  await b.close(); (await import('node:fs')).unlinkSync(page_); console.log(`docs/${png?.dir ?? ''}${name}.pdf`)
}

// ---------------------------------------------------------------- drawing sheet
if (on('drawings')) {
  const S = 138, m = spec.measured, view = (n, w, h, x, y) => `<image href="../../blender/renders/drawings/drawing_${n}.png" x="${x}" y="${y}" width="${w * S}" height="${h * S}"/>`
  const T = (x, y, t, a = 'middle', r = 0) => `<text x="${x}" y="${y}" text-anchor="${a}"${r ? ` transform="rotate(${r} ${x} ${y})"` : ''}>${t}</text>`
  const f = (n) => n.toLocaleString('en-GB')
  // a dimension: thin line, small ticks, figure in the gap
  const H = (x0, x1, y, t, from) => `<path d="M${x0} ${y}H${x1}M${x0} ${from}V${y + 5}M${x1} ${from}V${y + 5}"/><rect x="${(x0 + x1) / 2 - 24}" y="${y - 9}" width="48" height="18"/>${T((x0 + x1) / 2, y + 4.5, t)}`
  const V = (y0, y1, x, t, from) => `<path d="M${x} ${y0}V${y1}M${from} ${y0}H${x + 5}M${from} ${y1}H${x + 5}"/><rect x="${x - 9}" y="${(y0 + y1) / 2 - 24}" width="18" height="48"/>${T(x + 4.5, (y0 + y1) / 2, t, 'middle', -90)}`
  const L = 50, R1 = 118, R2 = 424, R3 = 706, C = L + 5.6 * S + 30                   // columns and rows
  const X = (x) => L + (2.8 - x) * S, Z = (z, r) => r + (1.7 - z) * S                 // car metres to sheet
  const zero = Z(0, R1), cx = C + 1.25 * S
  const rows = [['Length', m.length], ['Width, body', m.width_body], ['Width, mirrors', m.width_with_mirrors], ['Height', m.height], ['Wheelbase', m.wheelbase], ['Front overhang', m.front_overhang], ['Rear overhang', m.rear_overhang], ['Tyre diameter', m.tyre_outer_diameter]]
  const html = `<!doctype html><meta charset="utf-8"><style>${FONTS}
  @page{margin:0}*{margin:0}body{width:1587px;height:1122px;background:#f4f4f2;color:#1b1a19;font:13px/1.45 Hanken}
  svg.sheet{position:absolute;inset:0}svg.sheet path{stroke:#8a6a3a;stroke-width:1;fill:none}svg.sheet rect{fill:#f4f4f2}svg.sheet text{font:600 13px Hanken;fill:#1b1a19}svg.sheet .n{font-weight:400;fill:#5d5a56}
  header{position:absolute;left:50px;right:50px;top:34px;display:flex;justify-content:space-between;align-items:baseline}header h1{font:400 25px Marcellus}
  aside{position:absolute;right:50px;top:112px;width:270px}aside h2{font:400 19px Marcellus;margin-bottom:8px}table{width:100%;border-collapse:collapse}td{padding:7px 0;border-bottom:1px solid #d9d7d2}td+td{text-align:right;font-weight:600;font-variant-numeric:tabular-nums}
  aside p{margin-top:14px;color:#5d5a56}</style>
  <header><h1>Aurelis, exterior drawings</h1>${wordmark(17)}</header>
  <svg class="sheet" width="1587" height="1122">
  ${view('left', 5.6, 1.9, L, R1)}${view('front', 2.5, 1.9, C, R1)}${view('right', 5.6, 1.9, L, R2)}${view('rear', 2.5, 1.9, C, R2)}${view('top', 5.6, 2.5, L, R3)}${view('three_quarter', 4.9, 4.9 * 3.2 / 5.6, C - 40, R3 - 14)}
  ${H(X(1.6), X(-1.6), zero + 16, f(m.wheelbase), zero - 6)}${H(X(nose), X(1.6), zero + 16, f(m.front_overhang), zero - 6)}${H(X(-1.6), X(tail), zero + 16, f(m.rear_overhang), zero - 6)}${H(X(nose), X(tail), zero + 42, f(m.length), zero - 6)}
  ${V(Z(top, R1), zero, C + 2.5 * S + 6, f(m.height), C + 1.7 * S)}
  ${H(cx - (m.width_body * S) / 2000, cx + (m.width_body * S) / 2000, zero + 16, f(m.width_body), zero - 60)}${H(cx - (m.width_with_mirrors * S) / 2000, cx + (m.width_with_mirrors * S) / 2000, zero + 42, f(m.width_with_mirrors), zero - 100)}
  <g class="n">${[['Left', L, R1], ['Front', C, R1], ['Right', L, R2 + 6], ['Rear', C, R2 + 6], ['Top', L, R3 + 4], ['Three-quarter', C, R3 + 4]].map(([t, x, y]) => `<text class="n" x="${x}" y="${y + 6}">${t}</text>`).join('')}</g></svg>
  <aside><h2>Main sizes</h2><table>${rows.map(([a, b]) => `<tr><td>${a}</td><td>${f(b)} mm</td></tr>`).join('')}<tr><td>Doors</td><td>${m.doors}</td></tr><tr><td>Seats</td><td>${m.seats}</td></tr></table>
  <p>All sizes are measured from the 3D model. The five straight-on views share one scale.</p><p>Fictional concept car. Not for manufacture.</p></aside>`
  await print(html, 'drawing-sheet', 1587, 1122, { dir: 'drawings/' })
}

// ---------------------------------------------------------------- brand guide
if (on('brand')) {
  const html = readFileSync('docs/source/brand-guide.html', 'utf8').replace('/*FONTS*/', FONTS).replace(/\{\{word (\d+)\}\}/g, (_, h) => wordmark(h)).replace(/\{\{emblem (\d+)(?: (#\w+))?\}\}/g, (_, w, c) => emblem(w, c))
  await print(html, 'brand-guide', 1280, 720, { dir: '' })
}

// ---------------------------------------------------------------- test report
if (on('report') && existsSync('docs/test-results/results.json')) {
  const r = json('docs/test-results/results.json'), by = {}
  for (const t of r.results) (by[t.group] ??= []).push(t)
  const ok = r.results.filter((t) => t.pass).length, cell = (s) => String(s ?? '').replace(/\|/g, '/').replace(/\n/g, ' ')
  const lines = ['# Test report', '', `Run on ${new Date(r.date).toLocaleDateString('sv')} (${r.system}) in Chrome, against the production build.`, '',
    `**${ok} of ${r.results.length} browser checks passed.** Phone checks use Chrome's phone emulation on this computer. They were not run on a real phone.`, '',
    'Unit tests: run `npm test`. Browser tests: run `npm run build`, then `npm run test:browser`. Screenshots are in [test-results](test-results/).', '']
  for (const [g, list] of Object.entries(by)) lines.push(`## ${g[0].toUpperCase() + g.slice(1)}`, '', '| Check | Result | Measured |', '|---|---|---|', ...list.map((t) => `| ${cell(t.what)} | ${t.pass ? 'Pass' : '**Fail**'} | ${cell(t.note)} |`), '')
  const extra = 'docs/source/test-notes.md'; if (existsSync(extra)) lines.push(readFileSync(extra, 'utf8'))
  writeFileSync('docs/test-report.md', lines.join('\n')); console.log('docs/test-report.md', ok, r.results.length)
}
