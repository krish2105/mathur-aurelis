/**
 * Benchmark of the production build in Chrome on this computer.
 *   node tests/benchmark/run.mjs baseline frames          every scene at High quality
 *   node tests/benchmark/run.mjs baseline levels          three scenes at three quality levels
 *   node tests/benchmark/run.mjs baseline load            cold and warm page loads
 *   node tests/benchmark/run.mjs baseline clicks          time from a real click to a changed picture
 *   BEFORE=<old build> node tests/benchmark/run.mjs both frames     (or load) old and new by turns, so other programs on the computer disturb both alike
 * Raw rows go to MATHUR_AURELIS_PROMO/benchmarks/raw/. Run the parts one after another, with nothing else using the graphics chip.
 *
 * What is measured
 *   interval_ms  time between two requestAnimationFrame callbacks. It shows the pace the browser asks for frames. It is not a reading from the display.
 *   cpu_ms       time the page spends in one call of Stage.frame (moving parts, sending draw calls).
 *   complete_ms  time to draw one frame and wait until the graphics chip has finished it (a one-pixel readPixels after each frame).
 *                It is the most careful figure: in normal use the page and the chip work at the same time.
 * EXT_disjoint_timer_query_webgl2 was tried and left out: on this chip it reported 20 to 47 ms while frames arrived every 16.7 ms.
 */
import { execSync } from 'node:child_process'
import { loadavg } from 'node:os'
import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import { extname, join } from 'node:path'
import { brotliCompressSync, constants } from 'node:zlib'
import { chromium } from 'playwright-core'

let [label, part] = process.argv.slice(2), root = process.env.DIST ?? 'dist'
const both = label === 'both', BUILDS = { baseline: process.env.BEFORE, final: root }; if (both) label = 'baseline'
const RAW = 'MATHUR_AURELIS_PROMO/benchmarks/raw', PORT = 5341
mkdirSync(RAW, { recursive: true })
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.glb': 'model/gltf-binary' }, kept = new Map()
const squeeze = (b) => brotliCompressSync(b, { params: { [constants.BROTLI_PARAM_QUALITY]: 5 } })
const server = createServer((q, r) => { // behaves like the live host: text and models are sent compressed, hashed files can be kept
  const u = q.url.split('?')[0], f = join(root, u === '/' ? 'index.html' : u); if (!existsSync(f)) { r.statusCode = 404; return r.end() }
  if (!kept.has(f)) { const b = readFileSync(f), z = /\.(html|js|css|svg|glb)$/.test(f); kept.set(f, { b: z ? squeeze(b) : b, z, tag: `"${b.length}"` }) }
  const k = kept.get(f); r.setHeader('content-type', TYPES[extname(f)] ?? 'application/octet-stream'); r.setHeader('etag', k.tag); r.setHeader('cache-control', u.startsWith('/assets/') ? 'public, max-age=31536000, immutable' : 'public, max-age=0, must-revalidate')
  if (q.headers['if-none-match'] === k.tag) { r.statusCode = 304; return r.end() }
  if (k.z) r.setHeader('content-encoding', 'br'); r.setHeader('content-length', k.b.length); r.end(k.b)
}).listen(PORT)
for (const f of execSync(`find '${root}' ${both ? `'${BUILDS.baseline}'` : ''} -name '*.glb' -o -name '*.js' -o -name '*.css'`).toString().trim().split('\n')) kept.set(f, { b: squeeze(readFileSync(f)), z: true, tag: `"${readFileSync(f).length}"` }) // compress before the clock starts
const URL_ = `http://localhost:${PORT}/`, VIEW = { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 }
const launch = () => chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
const file = (name, head) => { for (const l of both ? Object.keys(BUILDS) : [label]) writeFileSync(`${RAW}/${l}_${name}.csv`, head + '\n'); return (rows) => appendFileSync(`${RAW}/${label}_${name}.csv`, rows.map((r) => r.join(',')).join('\n') + '\n') }
const power = execSync('pmset -g batt').toString().includes('AC Power') ? 'mains' : 'battery', b = await launch()
const env = { label, part, other_load: +loadavg()[0].toFixed(1), date: new Date().toISOString(), chrome: b.version(), power, battery: +(execSync('pmset -g batt').toString().match(/(\d+)%/)?.[1] ?? 0), chip: execSync('sysctl -n machdep.cpu.brand_string').toString().trim(), memory_gb: +execSync('sysctl -n hw.memsize') / 2 ** 30, os: 'macOS ' + execSync('sw_vers -productVersion').toString().trim(), viewport: '1440 x 900, 2 pixels per point', build: '' }
const buildOf = (d) => readFileSync(join(d, 'index.html'), 'utf8').match(/index-[\w-]+\.js/)[0]
/** Old and new by turns: old first, then new first, and so on. */
const turns = (i) => (both ? (i % 2 ? ['baseline', 'final'] : ['final', 'baseline']) : [label]), use = (l) => { label = l; if (both) root = BUILDS[l] }

async function open(quality = 'high') {
  const c = await b.newContext(VIEW), p = await c.newPage(); await p.goto(URL_)
  await p.waitForFunction(() => window.aurelis?.app.getState().ready.mechanical, null, { timeout: 30000 })
  await p.evaluate((q) => { aurelis.app.getState().set({ mode: 'configure', quality: q }) }, quality); await p.waitForTimeout(600)
  await p.waitForFunction(() => window.aurelis?.app.getState().ready.mechanical, null, { timeout: 30000 }); await p.waitForTimeout(900)
  env.gpu ??= await p.evaluate(() => { const g = aurelis.stage.gl.getContext(), x = g.getExtension('WEBGL_debug_renderer_info'); return x ? g.getParameter(x.UNMASKED_RENDERER_WEBGL) : 'unknown' })
  return p
}

/** Each scene: how to get there, and what moves on every frame. Runs inside the page. */
const SCENES = {
  'Full car': { go: 'front34', turn: 1.6 }, 'Front close-up': { go: 'grille', turn: 0.8 }, 'Side': { go: 'side', turn: 1.6 }, 'Rear': { go: 'rear34', turn: 1.6 }, 'Interior': { go: 'driver', turn: 1.2 },
  'Paint configurator': { go: 'front34', turn: 1, act: 'paint' }, 'Part selection': { go: 'front34', mode: 'explore', act: 'select' }, 'Exploded view': { go: 'front34', mode: 'explore', explode: 1, turn: 1.6 },
  'Scroll story': { mode: 'story', act: 'scroll' }, 'Wheel close-up': { go: 'wheel', turn: 0.8 },
}
const record = ({ scene, seconds, timed }) => new Promise(async (done) => {
  const st = aurelis.stage, app = aurelis.app, S = app.getState(), wait = (ms) => new Promise((r) => setTimeout(r, ms))
  S.set({ selected: null, explode: scene.explode ?? 0, explodeMode: 'complete', xray: false, mode: scene.mode ?? 'configure' }); if (scene.go) S.go(scene.go); await wait(1500)
  const g = st.gl.getContext(), cpu = [], gpu = [], px = new Uint8Array(4)
  const paints = [...document.querySelectorAll('.paint-grid button')].slice(0, 6), parts = ['bonnet', 'door_front_left', 'headlamp_left', 'windscreen', 'wheel_front_left', 'boot_lid'], el = document.querySelector('.scroller')
  if (timed) { // no waiting for the screen: draw, wait for the chip, repeat
    const el2 = document.querySelector('.scroller')
    for (let k = 0; k < 100; k++) {
      if (scene.turn) st.cam.drag(scene.turn, 0)
      if (scene.act === 'scroll' && k % 4 === 0) { el2.scrollTop = (k / 100) * (el2.scrollHeight - el2.clientHeight); await new Promise((r) => requestAnimationFrame(r)) }
      g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px) // finish anything the app drew itself first
      const a = performance.now(); st.frame(1 / 60); const c = performance.now(); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); const e = performance.now()
      if (k >= 20) { cpu.push(c - a); gpu.push(e - a) }
    }
    return done({ cpu, gpu })
  }
  const gaps = [], calls = []; let last = 0, n = 0, t0 = 0
  const tick = (now) => {
    if (!t0) t0 = now; if (last) gaps.push(now - last); last = now; n++
    if (scene.turn) st.cam.drag(scene.turn, 0)
    if (scene.act === 'paint' && n % 45 === 1) paints[((n / 45) | 0) % paints.length]?.click()
    if (scene.act === 'select' && n % 60 === 1) app.getState().set({ selected: parts[((n / 60) | 0) % parts.length] })
    if (scene.act === 'scroll') el.scrollTop = ((now - t0) / (seconds * 1000)) * (el.scrollHeight - el.clientHeight)
    st.invalidate(); if (n % 20 === 0) { const i = st.gl.info; calls.push([i.render.calls, i.render.triangles]) }
    if (now - t0 < seconds * 1000) requestAnimationFrame(tick)
    else { const m = (k) => calls.map((c) => c[k]).sort((x, y) => x - y)[calls.length >> 1]
      let meshes = 0, objects = 0; const mats = new Set(); st.scene.traverse((o) => { objects++; if (o.isMesh) { meshes++; [o.material].flat().forEach((x) => mats.add(x.uuid)) } })
      const c = st.gl.domElement; done({ gaps, cpu, gpu, info: { calls: m(0), triangles: m(1), ...(({ geometries, textures }) => ({ geometries, textures }))(st.gl.info.memory), programs: st.gl.info.programs.length, meshes, objects, materials: mats.size, pixels: `${c.width}x${c.height}`, level: app.getState().level } }) }
  }
  requestAnimationFrame(tick)
})
async function frames(levels, scenes, trials) {
  const out = file(levels.length > 1 ? 'levels' : 'frames', 'level,scene,trial,kind,frame,ms'), info = file(levels.length > 1 ? 'levels_rendering' : 'rendering', 'level,scene,trial,draw_calls,triangles,geometries,textures,programs,meshes,objects,materials,picture')
  for (const level of levels) for (let trial = 1; trial <= trials; trial++) for (const l of turns(trial)) {
    use(l); const p = await open(level)
    for (const name of scenes) {
      const a = await p.evaluate(record, { scene: SCENES[name], seconds: 3, timed: false }), t = await p.evaluate(record, { scene: SCENES[name], timed: true })
      out([...a.gaps.map((v, i) => [level, name, trial, 'interval', i, v.toFixed(2)]), ...t.cpu.map((v, i) => [level, name, trial, 'cpu', i, v.toFixed(2)]), ...t.gpu.map((v, i) => [level, name, trial, 'complete', i, v.toFixed(3)])])
      const i = a.info; info([[level, name, trial, i.calls, i.triangles, i.geometries, i.textures, i.programs, i.meshes, i.objects, i.materials, i.pixels]])
      const s = [...a.gaps].sort((x, y) => x - y), md = (x) => [...x].sort((q, w) => q - w)[x.length >> 1]
      console.log(label.padEnd(9), level.padEnd(11), name.padEnd(19), trial, `${(1000 / (a.gaps.reduce((x, y) => x + y) / a.gaps.length)).toFixed(1)} fps`, `p99 ${s[Math.floor(s.length * 0.99)].toFixed(1)}`, `cpu ${md(t.cpu)?.toFixed(1)}`, `complete ${t.gpu.length ? md(t.gpu).toFixed(1) : '-'}`, i.calls, i.triangles, i.pixels, i.level)
    }
    env.memory ??= await p.evaluate(() => { // sizes worked out from what the page holds, not read from the chip
      const st = aurelis.stage, seen = new Set(); let geo = 0, tex = 0; const T = (t) => { if (!t?.isTexture || seen.has(t.uuid) || !t.image) return; seen.add(t.uuid); const w = t.image.width ?? 0, h = t.image.height ?? 0; tex += w * h * (t.type === 1016 ? 8 : 4) * (t.generateMipmaps ? 4 / 3 : 1) }
      st.scene.traverse((o) => { if (!o.isMesh) return; const g = o.geometry; if (!seen.has(g.uuid)) { seen.add(g.uuid); for (const a of Object.values(g.attributes)) geo += a.array?.byteLength ?? 0; geo += g.index?.array.byteLength ?? 0 } for (const m of [o.material].flat()) { Object.values(m).forEach(T); Object.values(m.uniforms ?? {}).forEach((u) => T(u?.value)) } }); T(st.scene.environment)
      const c = st.gl.domElement; return { geometry_mb: geo / 1e6, textures_mb: tex / 1e6, picture_mb: (c.width * c.height * (4 * 4 + 4 * 4 + 4)) / 1e6, shadow_mb: (2048 * 2048 * 4) / 1e6, js_heap_mb: performance.memory?.usedJSHeapSize / 1e6 }
    })
    await p.context().close()
  }
}

/** Runs before the page: notes when each part of the car is ready, and every long task. */
const watch = () => {
  const m = (window.__m = { long: [] }); new PerformanceObserver((l) => l.getEntries().forEach((e) => m.long.push([e.startTime, e.duration]))).observe({ type: 'longtask', buffered: true }); new PerformanceObserver((l) => { m.lcp = l.getEntries().at(-1).startTime }).observe({ type: 'largest-contentful-paint', buffered: true })
  const t = () => { const a = window.aurelis?.app.getState(); if (a) { const r = a.ready; if (r.exterior && r.wheels && m.car === undefined) requestAnimationFrame(() => { m.car ??= performance.now() }); if (r.interior && !m.interior) m.interior = performance.now(); if (r.mechanical && !m.all) m.all = performance.now() } if (!m.all) requestAnimationFrame(t) }; requestAnimationFrame(t)
}
async function load(trials) {
  const out = file('load', 'network,cache,trial,first_paint_ms,largest_paint_ms,car_visible_ms,interactive_ms,cabin_ready_ms,everything_ms,models_ms,textures_ms,longest_task_ms,blocked_ms,transferred_mb')
  for (const [net, mbit, rtt] of [['This computer', 0, 0], ['10 megabits a second', 10, 40]]) for (let i = 1; i <= trials; i++) for (const l of turns(i)) {
    use(l); const c = await b.newContext(VIEW), p = await c.newPage(), d = await c.newCDPSession(p); await p.addInitScript(watch); await d.send('Network.enable')
    if (mbit) await d.send('Network.emulateNetworkConditions', { offline: false, latency: rtt, downloadThroughput: (mbit * 1e6) / 8, uploadThroughput: (mbit * 1e6) / 8 })
    for (const cache of ['cold', 'warm']) {
      let bytes = 0; const add = (e) => { bytes += e.encodedDataLength }; d.on('Network.loadingFinished', add)
      await p.goto(cache === 'cold' ? URL_ : 'about:blank'); if (cache === 'warm') { bytes = 0; await p.goto(URL_) }
      await p.waitForFunction(() => window.__m?.all, null, { timeout: 60000 }); await p.waitForTimeout(1200)
      const r = await p.evaluate(() => {
        const m = window.__m, res = performance.getEntriesByType('resource'), span = (q) => { const x = res.filter((e) => q.test(e.name)); return x.length ? Math.max(...x.map((e) => e.responseEnd)) - Math.min(...x.map((e) => e.startTime)) : 0 }
        let ready = m.car; for (const [s, l] of m.long) if (s < ready + 50 && s + l > ready) ready = s + l // a click is answered once the task that is running ends
        return [performance.getEntriesByName('first-contentful-paint')[0]?.startTime, m.lcp, m.car, ready, m.interior, m.all, span(/\.glb/), span(/textures\//), Math.max(0, ...m.long.map((x) => x[1])), m.long.reduce((a, x) => a + Math.max(0, x[1] - 50), 0)].map((v) => Math.round(v ?? 0))
      })
      d.off('Network.loadingFinished', add); out([[net, cache, i, ...r, (bytes / 1e6).toFixed(2)]]); console.log(label, net, cache, i, r.join(' '), (bytes / 1e6).toFixed(2))
    }
    await c.close()
  }
}

/** Real mouse clicks. Time runs from the browser's own time stamp of the click to the frame after the picture or panel changed. */
async function clicks(trials) {
  const out = file('clicks', 'action,trial,response_ms,settled_ms'), p = await open('high'), run = (f, a) => p.evaluate(f, a)
  await run(() => {
    window.arm = (test) => { const ok = new Function('return ' + test)(), st = aurelis.stage; window.__r = null; addEventListener('click', (e) => { const t0 = e.timeStamp, f0 = st.frames; let first = 0, still = 0, lf = f0; const look = () => { const now = performance.now(); if (!first && ok() && st.frames > f0) { first = -1; requestAnimationFrame(() => { first = performance.now() }) } still = st.frames === lf ? still + 1 : 0; lf = st.frames; if (first > 0 && (still > 3 || now - t0 > 2600)) window.__r = [first - t0, now - t0 - still * 16.7]; else if (now - t0 < 4000) requestAnimationFrame(look); else window.__r = [-1, -1] }; requestAnimationFrame(look) }, { capture: true, once: true }) }
    window.at = (id) => { const st = aurelis.stage, q = st.rig.bounds(id); return st.project(q.getCenter(q.min.clone())) }; window.S = () => aurelis.app.getState()
  })
  const reset = async (o, view = 'front34') => { await run(([o, v]) => { S().set({ selected: null, explode: 0, explodeMode: 'complete', xray: false, compare: null, ...o }); S().openAll?.(0); S().go(v) }, [o, view]); await p.waitForTimeout(1250) }
  const tap = async (name, i, test, where) => { await run((t) => arm(t), test); const box = typeof where === 'string' ? await run((id) => at(id), where) : await where.boundingBox().then((q) => ({ x: q.x + q.width / 2, y: q.y + q.height / 2 })); await p.mouse.move(box.x, box.y); await p.waitForTimeout(60); await p.mouse.click(box.x, box.y); await p.waitForFunction(() => window.__r, null, { timeout: 6000 }); const r = await run(() => window.__r); out([[name, i, r[0].toFixed(1), r[1].toFixed(1)]]); return r }
  const btn = (name) => p.getByRole('button', { name, exact: true }).first(), tab = (n) => p.getByRole('tab', { name: n, exact: true }), all = {}
  const add = (n, r) => (all[n] ??= []).push(r)
  for (let i = 1; i <= trials; i++) {
    await reset({ mode: 'explore' }); add('Click the headlight', await tap('Click the headlight', i, `() => S().selected === 'headlamp_left' && !!document.querySelector('.panel h2')`, 'headlamp_left'))
    await reset({ mode: 'explore' }); add('Click a wheel', await tap('Click a wheel', i, `() => (S().selected ?? '').startsWith('wheel') || (S().selected ?? '').startsWith('tyre')`, 'wheel_front_left'))
    await reset({ mode: 'explore' }, 'side'); add('Open an information panel', await tap('Open an information panel', i, `() => document.querySelector('.panel h2')?.textContent.toLowerCase().includes('door')`, 'door_front_left'))
    await reset({ mode: 'explore' }); await run(() => { window.y0 = aurelis.stage.cam.now.dist ?? aurelis.stage.cam.now.logd }); add('Camera starts moving to a part', await tap('Camera starts moving to a part', i, `() => Math.abs((aurelis.stage.cam.now.dist ?? aurelis.stage.cam.now.logd) - window.y0) > 0.002`, 'headlamp_left'))
    await reset({ mode: 'explore' }); await p.getByRole('button', { name: /^Take/ }).first().scrollIntoViewIfNeeded(); add('Enter the exploded view', await tap('Enter the exploded view', i, `() => S().explode === 1 && aurelis.stage.rig.apart > 0.002`, p.getByRole('button', { name: /^Take/ }).first())); await p.waitForTimeout(700)
    add('Return to the whole car', await tap('Return to the whole car', i, `() => S().explode === 0 && aurelis.stage.rig.apart < 0.998`, btn('Put together')))
    await reset({ mode: 'configure' }); await tab('Exterior paint').click(); await run(() => { window.c0 = JSON.stringify(S().config.paint) }); add('Apply a paint colour', await tap('Apply a paint colour', i, `() => JSON.stringify(S().config.paint) !== window.c0`, p.locator('.paint-grid button').nth((i % 16) + 1)))
    await tab('Paint finish').click(); await p.waitForTimeout(500); await run(() => { window.c0 = S().config.paint.body.finish }); const fin = p.locator('.finishes button[aria-pressed=false], .finishes button:not([aria-pressed=true])'); add('Change the paint finish', await tap('Change the paint finish', i, `() => S().config.paint.body.finish !== window.c0`, fin.nth(i % 5)))
    await tab('Seat materials').click(); await reset({ mode: 'configure' }, 'driver'); await run(() => { window.c0 = JSON.stringify(S().config.interior) }); add('Change the seat leather', await tap('Change the seat leather', i, `() => JSON.stringify(S().config.interior) !== window.c0`, p.getByRole('group', { name: 'Main leather', exact: true }).or(p.locator('.block', { has: p.getByRole('heading', { name: 'Main leather', exact: true }) })).first().locator('button').nth((i % 7) + 1)))
    await reset({ mode: 'configure' }); await btn('Open').click(); await p.waitForTimeout(150); add('Open the bonnet', await tap('Open the bonnet', i, `() => aurelis.stage.rig.nodes.get('bonnet').open > 0.002`, p.locator('.menu').getByText('Bonnet', { exact: true }))); await p.keyboard.press('Escape')
    await reset({ mode: 'configure' }); await tab('Exterior paint').click(); await btn('Mix a colour').click(); const hex = p.getByRole('textbox', { name: 'HEX' }); await hex.fill('#00000'); await p.waitForTimeout(300)
    await run(() => { const st = aurelis.stage, key = () => JSON.stringify([S().preview, S().config.paint]), k = key(); window.__r = null; addEventListener('input', (e) => { const t0 = e.timeStamp, f0 = st.frames; const look = () => { if (key() !== k && st.frames > f0) requestAnimationFrame(() => { window.__r = [performance.now() - t0, 0] }); else if (performance.now() - t0 < 3000) requestAnimationFrame(look); else window.__r = [-1, -1] }; requestAnimationFrame(look) }, { capture: true, once: true }) })
    await hex.press('End'); await hex.press('Backspace'); await hex.fill(['#7A1F2B', '#1F5A7A', '#2B7A1F'][i % 3]); await p.waitForFunction(() => window.__r, null, { timeout: 5000 }); const r = await run(() => window.__r); out([['Type a colour code', i, r[0].toFixed(1), '']]); add('Type a colour code', r); await p.keyboard.press('Escape'); await btn('Cancel').click({ timeout: 400 }).catch(() => {})
  }
  for (const [n, r] of Object.entries(all)) { const v = r.map((x) => x[0]).sort((x, y) => x - y); console.log(n.padEnd(32), 'n', v.length, 'median', v[v.length >> 1].toFixed(0), 'worst', v.at(-1).toFixed(0), 'missed', v.filter((x) => x < 0).length) }
  await p.context().close()
}

const t0 = Date.now()
if (part === 'frames') await frames(['high'], Object.keys(SCENES), +(process.env.TRIALS ?? 3))
if (part === 'levels') await frames(['high', 'balanced', 'performance'], ['Full car', 'Interior', 'Exploded view'], +(process.env.TRIALS ?? 3))
if (part === 'load') await load(+(process.env.TRIALS ?? 5))
if (part === 'clicks') await clicks(+(process.env.TRIALS ?? 12))
env.seconds = Math.round((Date.now() - t0) / 1000); for (const l of both ? Object.keys(BUILDS) : [label]) { use(l); writeFileSync(`${RAW}/${l}_${part}_conditions.json`, JSON.stringify({ ...env, label: l, order: both ? 'old and new by turns' : 'one build', build: buildOf(root) }, null, 1)) } console.log(JSON.stringify(env)); await b.close(); server.close()
