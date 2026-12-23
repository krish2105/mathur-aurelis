/**
 * Films the real app, one frame at a time, with real taps on real controls.
 *   node film/capture.mjs <folder for the clips> <shot,shot|all> [still=seconds]
 * The page runs on a clock this script moves by hand, so every frame is finished before it is photographed and nothing stutters.
 * Each film frame is the average of five moments inside half a frame, which gives true motion blur.
 * film/capture.css only moves the panel and hides the buttons under it, so the picture fits a phone video. Nothing is drawn in by hand except the ring that marks a tap.
 */
import { spawn } from 'node:child_process'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { chromium } from 'playwright-core'

const [out, want = 'all', extra = ''] = process.argv.slice(2), FPS = 30, SUB = Number(process.env.SUB ?? 5), BASE = process.env.BASE ?? 'http://localhost:5318/'
const still = extra.startsWith('still=') ? extra.slice(6).split(',').map(Number) : null
mkdirSync(out, { recursive: true })
const CSS = readFileSync(new URL('./capture.css', import.meta.url), 'utf8')

/** Runs before the app: a clock that stands still until it is moved. */
const clock = () => {
  const R = { raf: window.requestAnimationFrame.bind(window), caf: window.cancelAnimationFrame.bind(window), now: performance.now.bind(performance), date: Date.now, set: window.setTimeout.bind(window), clear: window.clearTimeout.bind(window) }
  let on = false, t = 0, from = 0, day = 0, id = 1e9; const frames = new Map(), timers = new Map(), seen = new Map()
  window.requestAnimationFrame = (f) => (on ? (frames.set(++id, f), id) : R.raf(f)); window.cancelAnimationFrame = (i) => { frames.delete(i); R.caf(i) }
  performance.now = () => (on ? t : R.now()); Date.now = () => (on ? day + (t - from) : R.date())
  window.setTimeout = (f, ms = 0, ...a) => (on ? (timers.set(++id, { f: () => f(...a), at: t + ms }), id) : R.set(f, ms, ...a)); window.clearTimeout = (i) => { timers.delete(i); R.clear(i) }
  const over = new WeakSet(), hold = () => { for (const a of document.getAnimations()) { if (over.has(a)) continue; if (!seen.has(a)) { a.pause(); seen.set(a, t) } const end = a.effect.getComputedTiming().endTime, at = t - seen.get(a); if (at >= end) { a.finish(); seen.delete(a); over.add(a) } else a.currentTime = at } }
  window.film = {
    start() { from = t = R.now(); day = R.date(); on = true; for (const a of document.getAnimations()) { a.pause(); seen.set(a, t - (a.currentTime ?? 0)) } },
    async step(ms) {
      t += ms; for (const [i, x] of [...timers]) if (x.at <= t) { timers.delete(i); x.f() }
      const run = [...frames.values()]; frames.clear(); for (const f of run) f(t)
      await new Promise((r) => R.set(r, 0)); await new Promise((r) => R.set(r, 0)); hold()
    },
  }
}

const S = {} // the shots
const ease = (x) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x) }
/** Tap a control or a part of the car. The ring appears first, the way a finger would. */
const tapAt = async (p, x, y) => { await p.evaluate(([x, y]) => ring(x, y), [x, y]); await p.mouse.move(x, y); await p.mouse.down(); await p.mouse.up(); await p.mouse.move(-5, -5).catch(() => {}) }
const tapPart = async (p, id, up = 0) => { const q = await p.evaluate((i) => { const st = aurelis.stage, b = st.rig.bounds(i); return st.project(b.getCenter(b.min.clone())) }, id); await tapAt(p, q.x, q.y + up) }
const tapOn = async (p, loc) => { const b = await loc.boundingBox(); await tapAt(p, b.x + b.width / 2, b.y + b.height / 2) }
const setup = (p, state, view, bottom = 0.3) => p.evaluate(([state, view, bottom]) => {
  const st = aurelis.stage, app = aurelis.app; window.S = () => app.getState(); st.adapt = () => {}; st.probe = () => {}
  const lay = Object.getPrototypeOf(st.cam).layout; st.cam.layout = () => {}; app.getState().set({ selected: null, explode: 0, explodeMode: 'complete', xray: false, open: {}, panelOpen: true, ...state })
  st.gl.setPixelRatio(2); lay.call(st.cam, innerWidth, innerHeight, 0, innerHeight * bottom); st.cam.offset = { ...st.cam.offsetGoal }
  if (view) st.cam.fly({ fit: 0, ...view }, true)
  window.steer = (g) => { Object.assign(st.cam.goal, g); st.cam.now = { ...st.cam.goal }; st.invalidate() }
  window.fly = (v, speed) => { st.cam.fly({ fit: 0, ...v }, false, speed); st.invalidate() }
}, [state, view, bottom])

S.tap_light = { n: 78, bottom: 0.28, state: { mode: 'explore' }, view: { target: [0.2, 0.56, 0], yaw: 34, pitch: 6, dist: 15.4, fov: 28 },
  at: { 14: (p) => tapPart(p, 'headlamp_left') }, each: (p, i) => (i < 14 ? p.evaluate((y) => steer({ yaw: y }), 34 + i * 0.12) : null), fly: { target: [2.2, 0.72, -0.62], yaw: 40, pitch: 6, dist: 4.0, fov: 28 } }
S.tap_wheel = { n: 57, bottom: 0.28, state: { mode: 'explore' }, view: { target: [0.7, 0.34, -0.4], yaw: 66, pitch: 4, dist: 12.4, fov: 28 },
  at: { 9: (p) => tapPart(p, 'wheel_front_left') }, each: (p, i) => (i < 9 ? p.evaluate((y) => steer({ yaw: y }), 66 + i * 0.14) : null), fly: { target: [1.6, 0.2, -0.85], yaw: 76, pitch: 3, dist: 5.0, fov: 28 } }
S.tap_door = { n: 57, bottom: 0.28, state: { mode: 'explore' }, view: { target: [0.1, 0.62, 0], yaw: 72, pitch: 6, dist: 12.6, fov: 28 },
  at: { 7: (p) => tapPart(p, 'door_front_left', 14), 22: async (p) => tapOn(p, p.locator('.panel').getByRole('button', { name: /^Open/ }).first()) }, each: (p, i) => p.evaluate((y) => steer({ yaw: y }), 72 - i * 0.2), hold: true }
S.tap_dash = { n: 60, bottom: 0.28, state: { mode: 'explore' }, inside: 'driver', at: { 12: (p) => tapPart(p, 'steering_wheel', -20) } }
const PAINTS = { 18: 'Obsidian Black', 46: 'Midnight Sapphire', 74: 'Emerald Green', 102: 'Champagne Silver', 130: 'Garnet Burgundy' }
S.paint = { n: 240, bottom: 0.3, state: { mode: 'configure' }, view: { target: [0.05, 0.62, 0], yaw: 30, pitch: 6, dist: 17.4, fov: 28 },
  at: { ...Object.fromEntries(Object.entries(PAINTS).map(([k, name]) => [k, async (p) => tapOn(p, p.locator('.paint-grid').first().getByRole('button', { name: new RegExp(name) }).first())])),
    158: async (p) => tapOn(p, p.getByRole('button', { name: 'Mix a colour', exact: true })),
    170: async (p) => { await p.getByRole('textbox', { name: 'HEX' }).fill('#'); },
    ...Object.fromEntries([...'146C78'].map((c, k) => [174 + k * 4, (p) => p.keyboard.type(c)])) },
  each: (p, i) => p.evaluate(([y, d]) => steer({ yaw: y, logd: Math.log(d) }), [30 + 118 * ease(i / 150) - 100 * ease((i - 150) / 90), 17.4 + 3.4 * Math.sin((Math.PI * Math.min(i, 150)) / 150) + 3.8 * Math.sin((Math.PI * Math.max(0, i - 150)) / 90) ** 0.8 + 1.4 * ease((i - 150) / 90)]) }
S.explode = { n: 130, bottom: 0.12, css: '.app .panel { visibility: hidden !important; inset: 860px 48px auto !important }', inset: 28, state: { mode: 'explore', labels: true }, view: { target: [0.1, 0.72, 0], yaw: 28, pitch: 9, dist: 16.6, fov: 28 },
  each: (p, i) => p.evaluate(([y, q, d, h, e]) => { S().set({ explode: e }); steer({ yaw: y, pitch: q, logd: Math.log(d), y: h }) }, [28 + i * 0.16, 9 + 6 * ease(i / 80), 16.6 + 8.2 * ease((i - 4) / 80), 0.72 + 0.5 * ease((i - 4) / 80), ease((i - 6) / 74)]) }
// the scroll story in three stretches, cut on the beat: scrolled in one go, the camera flies through the bodywork on its way into the cabin
const story = (n, stops) => { const at = (t) => { const i = Math.max(1, stops.findIndex((s) => t <= s[0])), [a, b] = [stops[i - 1], stops[i]]; return a[1] + (b[1] - a[1]) * ease((t - a[0]) / (b[0] - a[0])) }; return { n, bottom: 0.3, story: stops[0][1], state: { mode: 'story' }, each: (p, i) => scrollTo(p, at(i)) } }
const scrollTo = (p, k) => p.evaluate((k) => { const e = document.querySelector('.scroller'); e.scrollTop = ((e.scrollHeight - e.clientHeight) * k) / 9 }, k)
S.scroll_a = story(90, [[0, 0], [36, 0.04], [62, 1], [90, 1.06]])
S.scroll_b = story(40, [[0, 2.94], [18, 3], [40, 3.05]])
S.scroll_c = story(60, [[0, 4.97], [14, 5.02], [48, 8], [60, 8.03]])
// the see-through car stands low, so the numbers above it have a quiet background
S.xray = { n: 210, bottom: -0.44, css: '.app .panel { visibility: hidden !important }', state: { mode: 'explore', xray: true, labels: false }, view: { target: [0, 0.66, 0], yaw: 36, pitch: 8, dist: 20.5, fov: 28 }, each: (p, i) => p.evaluate((y) => steer({ yaw: y }), 36 + i * 0.3) }

const launch = () => chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
let beat = 0 // when the last picture was taken
async function film(name) {
  const b = await launch(); beat = Date.now(); let watch
  const stalled = new Promise((_, no) => { watch = setInterval(() => { if (Date.now() - beat > 60000) no(new Error('nothing happened for a minute')) }, 2000) })
  try { await Promise.race([shoot(name, b), stalled]) } finally { clearInterval(watch); await Promise.race([b.close(), new Promise((r) => setTimeout(r, 5000))]) } // a fresh browser each time: after one lost picture it refuses 3D
}
async function shoot(name, b) {
  const s = S[name], c = await b.newContext({ viewport: { width: 720, height: 1280 }, deviceScaleFactor: 2 }), p = await c.newPage(); await p.addInitScript(clock)
  await p.goto(BASE); await p.waitForFunction(() => window.aurelis?.app.getState().ready.mechanical, null, { timeout: 40000 }); await p.addStyleTag({ content: CSS + (s.css ?? '') })
  await p.evaluate(() => { aurelis.app.getState().set({ quality: 'high' }); window.ring = (x, y) => { const e = document.createElement('i'); e.className = 'tap'; e.style.left = x + 'px'; e.style.top = y + 'px'; document.body.append(e) } })
  await setup(p, s.state, s.view, s.bottom); if (s.inset) await p.evaluate((d) => { const st = aurelis.stage, was = st.project; st.project = (v) => { const q = was.call(st, v); if (q) q.x -= d; return q } }, s.inset) // the labels stand a little in from the edge
  if (s.inside) await p.evaluate((v) => S().go(v), s.inside)
  if (s.story !== undefined) await scrollTo(p, s.story)
  await p.waitForTimeout(1800); await p.evaluate(() => { film.start() }); for (let i = 0; i < 12; i++) await p.evaluate(() => film.step(33))
  const d = await c.newCDPSession(p), shot = () => d.send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true, clip: { x: 0, y: 0, width: 720, height: 1280, scale: 2 } }).then((r) => { beat = Date.now(); return Buffer.from(r.data, 'base64') })
  const ff = still ? null : spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS * SUB), '-c:v', 'png', '-i', '-', '-vf', `tmix=frames=${SUB},select='eq(mod(n\\,${SUB})\\,${SUB - 1})',setpts=N/${FPS}/TB,format=yuv444p10le`, '-r', String(FPS), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '8', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', join(out, name + '.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] })
  const log = [], t0 = Date.now()
  for (let i = 0; i < s.n; i++) {
    if (s.at?.[i]) { await s.at[i](p); log.push(i); if (s.fly && Object.keys(s.at)[0] == i) await p.evaluate((v) => { const st = aurelis.stage; setTimeout(() => {}, 0); window.__fly = v }, s.fly) }
    if (s.each) await s.each(p, i, s.n)
    for (let k = 0; k < SUB; k++) {
      await p.evaluate((ms) => film.step(ms), (1000 / FPS) * (k ? 0.5 / (SUB - 1) : 0.5))
      if (k === 0) await p.evaluate(() => { if (window.__fly) { fly(window.__fly, 3.4); window.__fly = null } })
      if (still) { if (k === 1 && still.includes(i)) writeFileSync(join(out, `${name}_${String(i).padStart(3, '0')}.png`), await shot()) }
      else if (!ff.stdin.write(await shot())) await new Promise((r) => ff.stdin.once('drain', r))
    }
    if (still && i >= Math.max(...still)) break
    if (await p.evaluate(() => aurelis.stage.gl.getContext().isContextLost())) { ff?.stdin.destroy(); await c.close(); throw new Error('the browser lost its graphics memory at frame ' + i) }
  }
  if (ff) { ff.stdin.end(); await new Promise((r) => ff.on('close', r)) }
  console.log(name, s.n, 'frames', ((Date.now() - t0) / 1000).toFixed(0) + ' s', 'taps at', log.join(' ')); await c.close()
}
const list = want === 'all' ? Object.keys(S) : want.split(',')
for (const n of list) for (let go = 1; go <= 3; go++) { try { await film(n); break } catch (e) { console.log(n, 'FAILED', go, e.message.slice(0, 300)); await new Promise((r) => setTimeout(r, 4000)) } }
