/**
 * Browser tests. They click the real interface, then check both the app and the drawn picture.
 *   node tests/browser/run.mjs                    all groups, on the production build (npm run build first)
 *   node tests/browser/run.mjs paint phone        only these groups
 *   BASE=http://localhost:5317 node tests/...     another address
 * Phone results come from Chrome's phone emulation on this computer, not from a real phone.
 */
import { spawn } from 'node:child_process'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { cpus, platform, release } from 'node:os'
import { chromium } from 'playwright-core'

const BASE = process.env.BASE ?? 'http://localhost:5318', OUT = 'docs/test-results', only = process.argv.slice(2)
mkdirSync(OUT, { recursive: true })
let server = null
const up = () => fetch(BASE).then((r) => r.ok, () => false)
if (!(await up())) { server = spawn('npx', ['vite', 'preview'], { stdio: 'ignore' }); for (let i = 0; i < 60 && !(await up()); i++) await new Promise((r) => setTimeout(r, 150)) }
if (!(await up())) { console.error('No site at ' + BASE + '. Run "npm run build" first.'); process.exit(1) }

const DESK = { viewport: { width: 1440, height: 810 } }, PHONE = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true }
const results = [], groups = {}
const group = (name, options, fn) => { groups[name] = { options, fn } }

/** Helpers that run inside the page. */
const inside = () => {
  window.T = {
    s: () => aurelis.app.getState(), st: () => aurelis.stage,
    until: async (f, ms = 9000) => { const t = performance.now(); while (performance.now() - t < ms) { if (await f()) return true; await new Promise((r) => setTimeout(r, 40)) } return false },
    /** Wait until nothing moves any more. */
    rest: async (ms = 6000) => { const st = aurelis.stage; let last = -1, same = 0; return T.until(() => { const f = st.frames; same = f === last ? same + 1 : 0; last = f; return same > 5 }, ms) },
    /** Average colour and share of pure white pixels in a box, in shares of the picture. */
    look: (x, y, w, h) => {
      const st = aurelis.stage, c = document.createElement('canvas'); c.width = 96; c.height = 96
      st.frame(0.0001); const g = st.gl.domElement, k = c.getContext('2d'); k.drawImage(g, x * g.width, y * g.height, w * g.width, h * g.height, 0, 0, 96, 96)
      const d = k.getImageData(0, 0, 96, 96).data; let r = 0, gr = 0, b = 0, white = 0, sum = 0
      for (let i = 0; i < d.length; i += 4) { r += d[i]; gr += d[i + 1]; b += d[i + 2]; if (d[i] > 253 && d[i + 1] > 253 && d[i + 2] > 253) white++; sum += (d[i] * 31 + d[i + 1] * 17 + d[i + 2] * 7) * (i + 1) }
      const n = d.length / 4; return { r: r / n, g: gr / n, b: b / n, white: white / n, sum }
    },
    /** Where a part is on the screen. */
    at: (id) => { const b = T.st().rig.bounds(id); return T.st().project(b.getCenter(b.min.clone())) },
  }
}
class Check {
  constructor(name, page) { this.name = name; this.page = page; this.rows = [] }
  ok(what, pass, note = '') { this.rows.push({ group: this.name, what, pass: !!pass, note: String(note) }); if (!pass) console.log(`  FAIL ${this.name}: ${what} ${note}`) }
  run(f, a) { return this.page.evaluate(f, a) }
  state(k) { return this.page.evaluate((key) => key.split('.').reduce((o, p) => o?.[p], aurelis.app.getState()), k) }
  btn(name, exact = true) { return this.page.getByRole('button', { name, exact }) }
  async click(name, exact = true) { await this.btn(name, exact).first().click() }
  async tab(name) { await this.page.getByRole('tab', { name, exact: true }).click() }
  rest() { return this.run(() => T.rest()) }
  shot(file) { return this.page.screenshot({ path: `${OUT}/${file}.webp`.replace('.webp', '.png') }) }
}
/** Every menu in the bar under the car opens fully on screen, and tall enough to use. */
const menus = async (t) => {
  for (const name of ['View', 'Open', 'Lights', 'Studio']) {
    await t.page.locator('.dock button.pop').filter({ hasText: name }).first().click(); await t.page.waitForTimeout(420)
    const r = await t.run(() => { const e = document.querySelector('.pop-body'), b = e.getBoundingClientRect(), want = Math.min(e.scrollHeight, parseFloat(getComputedStyle(e).maxHeight)) - 4; return { top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), ok: b.top >= document.querySelector('header').getBoundingClientRect().bottom && b.bottom <= innerHeight && b.left >= 0 && b.right <= innerWidth && b.height >= Math.min(want, 180) } })
    t.ok(`The "${name}" menu opens fully on the screen`, r.ok, JSON.stringify(r)); await t.page.keyboard.press('Escape'); await t.page.waitForTimeout(60)
  }
}
const mode = async (t, m) => { await t.page.getByRole('navigation', { name: 'Main' }).getByRole('button', { name: m }).click(); await t.page.waitForFunction((x) => T.s().mode === x, m.toLowerCase()) }

/** What the front door looks like once the paint has finished changing. */
const DOOR = async () => { await T.rest(); const p = T.at('door_front_left'), g = T.st().gl.domElement; return T.look(p.x / g.clientWidth - 0.03, p.y / g.clientHeight - 0.01, 0.06, 0.05) }

// ---------------------------------------------------------------------------------------------------- groups
group('story', DESK, async (t) => {
  t.ok('Opens on the story with the car in Arctic Pearl White', (await t.state('mode')) === 'story' && (await t.state('config.paint.body.name')) === 'Arctic Pearl White')
  const seen = new Set()
  for (let i = 0; i < 10; i++) {
    await t.run((k) => { const e = document.querySelector('.scroller'); e.scrollTo({ top: ((e.scrollHeight - e.clientHeight) * k) / 9, behavior: 'instant' }) }, i)
    await t.page.waitForTimeout(500)
    const r = await t.run(() => ({ i: T.s().storyIndex, bonnet: T.st().rig.nodes.get('bonnet').open, door: T.st().rig.nodes.get('door_front_left').open, apart: T.st().rig.apart, inside: T.st().cam.inside, sum: T.look(0, 0, 1, 1).sum }))
    seen.add(r.sum)
    if (i === 3) t.ok('Cabin section opens the doors and moves the camera inside', r.inside && r.door > 0.3, `door ${r.door.toFixed(2)}`)
    if (i === 4) t.ok('Engineering section opens the bonnet', r.bonnet > 0.5, r.bonnet.toFixed(2))
    if (i === 8) t.ok('Exploded section takes the car apart', r.apart > 0.5, r.apart.toFixed(2))
    if (r.i !== i) t.ok(`Section ${i + 1} is the current one`, false, `is ${r.i}`)
  }
  t.ok('Ten sections each draw a different picture', seen.size === 10, seen.size)
  const yaw = await t.run(() => T.st().cam.now.yaw)
  await t.page.mouse.move(900, 250); await t.page.mouse.down(); await t.page.mouse.move(1100, 250, { steps: 6 }); await t.page.mouse.up(); await t.page.waitForTimeout(250)
  t.ok('The car can be turned by hand during the story', Math.abs((await t.run(() => T.st().cam.now.yaw)) - yaw) > 3)
  await t.run(() => { const e = document.querySelector('.scroller'); e.scrollTo({ top: ((e.scrollHeight - e.clientHeight) * 5) / 9, behavior: 'instant' }) }); await t.page.waitForTimeout(400)
  await t.click('Explore freely'); t.ok('"Explore freely" leaves the story', (await t.state('mode')) === 'explore')
  await t.page.locator('.return button').click(); await t.page.waitForTimeout(500)
  t.ok('The way back returns to the same section', (await t.state('mode')) === 'story' && (await t.state('storyIndex')) === 5, await t.state('storyIndex'))
})

group('selection', DESK, async (t) => {
  await mode(t, 'Explore'); await t.page.waitForTimeout(700); await t.rest()
  const hit = async (id, view) => {
    if (view) { await t.run((v) => T.s().go(v), view); await t.page.waitForTimeout(200); await t.rest() }
    const p = await t.run((x) => T.at(x), id); await t.page.mouse.click(p.x, p.y); await t.page.waitForTimeout(80)
    const got = await t.state('selected'); await t.run(() => T.s().set({ selected: null })); return got
  }
  for (const [id, view] of [['bonnet', 'front34'], ['door_front_left', 'side'], ['door_rear_left', 'side'], ['headlamp_left', 'front34'], ['boot_lid', 'rear34'], ['windscreen', 'front34']]) { const g = await hit(id, view); t.ok(`Clicking the ${id.replaceAll('_', ' ')} selects it`, g === id, g) }
  await t.run(() => T.s().go('side')); await t.page.waitForTimeout(200); await t.rest()
  const empty = await t.run(() => T.st().pickAt(30, 400)); t.ok('Clicking the background selects nothing', !empty)
  // every part, through the store: panel, text and camera
  const all = await t.run(async () => {
    const list = [...document.querySelectorAll('.part-row .name')].map((b) => b.textContent), bad = []
    const ids = [...new Set([...T.st().rig.nodes.values()].filter((n) => n.part.selectable).map((n) => n.part.id))]
    for (const id of ids) {
      T.s().set({ selected: id }); await new Promise((r) => setTimeout(r, 12))
      const p = document.querySelector('.panel'), n = T.st().rig.nodes.get(id).part, g = T.st().cam.goal
      if (p.querySelector('h2')?.textContent !== n.name || !p.textContent.includes('What it does') || !p.textContent.includes('Material')) bad.push(id + ' text')
      if (![g.yaw, g.pitch, g.logd].every(Number.isFinite)) bad.push(id + ' camera')
    }
    T.s().set({ selected: null }); return { n: ids.length, rows: list.length, bad }
  })
  t.ok(`All ${all.n} selectable parts open an information panel and move the camera`, all.bad.length === 0 && all.n > 200, all.bad.slice(0, 5).join(', '))
  t.ok('Every selectable part is in the parts list', all.rows === all.n, `${all.rows} of ${all.n}`)
  // every selectable part is really drawn when shown on its own
  const drawn = await t.run(async () => {
    const st = T.st(), bad = []
    for (const n of st.rig.nodes.values()) if (n.part.selectable && !n.items.length) bad.push(n.part.id)
    return bad
  })
  t.ok('Every selectable part has its own shape', drawn.length === 0, drawn.join(', '))
  await t.page.getByRole('searchbox', { name: 'Search parts' }).fill('turbocharger'); await t.page.keyboard.press('Enter'); await t.page.waitForTimeout(100)
  t.ok('Search finds the turbocharger', /^turbocharger/.test(await t.state('selected')), await t.state('selected'))
  await t.rest(); const xray = await t.state('xray'); t.ok('A part hidden under the bodywork turns the body see-through', xray)
  await t.page.waitForTimeout(500); await t.shot('selection')
  await t.page.getByText('Show on its own', { exact: true }).click(); await t.page.waitForTimeout(300); t.ok('"Show on its own" leaves one part', (await t.run(() => [...T.st().rig.nodes.values()].filter((n) => n.shown && n.part.selectable).length)) <= 2)
  await t.click('Back to the full car'); await t.page.waitForTimeout(400); t.ok('Back shows the full car again', !(await t.state('selected')) && !(await t.state('solo')) && !(await t.state('xray')))
  await t.run(() => T.s().set({ selected: 'bonnet' })); await t.click('Hide'); await t.page.waitForTimeout(150); t.ok('A part can be hidden and shown again', !(await t.run(() => T.st().rig.nodes.get('bonnet').shown)))
  await t.click('Show all', false); t.ok('"Show all" brings it back', await t.run(() => T.until(() => T.st().rig.nodes.get('bonnet').shown, 3000)))
})

group('paint', DESK, async (t) => {
  await mode(t, 'Configure'); await t.page.waitForTimeout(700); await t.rest()
  const door = () => t.run(DOOR)
  const white = await door(); t.ok('Factory white looks white, not grey, cream or burnt out', Math.min(white.r, white.g, white.b) > 170 && Math.max(white.r, white.b) - Math.min(white.r, white.b) < 22 && white.white < 0.02, `rgb ${[white.r, white.g, white.b].map(Math.round)} clipped ${(white.white * 100).toFixed(1)}%`)
  const swatches = t.page.locator('.paint-grid').first().locator('button'); t.ok('18 factory paints are offered', (await swatches.count()) === 18)
  const pictures = new Set([])
  for (let i = 0; i < 18; i++) { await swatches.nth(i).click(); const c = await door(); pictures.add(`${Math.round(c.r)},${Math.round(c.g)},${Math.round(c.b)}`) }
  t.ok('Each of the 18 paints changes the car on screen', pictures.size === 18, pictures.size)
  await t.click('Undo'); const back = await t.state('config.paint.body.name'); await t.click('Redo'); t.ok('Undo and redo step through paints', back !== (await t.state('config.paint.body.name')))
  // the editor
  await t.click('Factory white'); await t.click('Mix a colour'); await t.page.getByRole('textbox', { name: 'HEX' }).fill('#284C7D')
  const f = async (n) => t.page.getByRole('textbox', { name: n, exact: true }).inputValue()
  t.ok('HEX, RGB and HSV fields agree for #284C7D', [await f('Red'), await f('Green'), await f('Blue'), await f('Hue'), await f('Saturation'), await f('Brightness')].join() === '40,76,125,215,68,49', [await f('Red'), await f('Green'), await f('Blue'), await f('Hue'), await f('Saturation'), await f('Brightness')].join())
  const live = await door(); t.ok('The car shows the colour while it is being mixed', live.b > live.r + 15 && (await t.state('config.paint.body.name')) === 'Arctic Pearl White', `rgb ${[live.r, live.g, live.b].map(Math.round)}`)
  await t.click('Save and apply'); t.ok('A colour without a name is refused', await t.page.getByText('Give the colour a name.').isVisible())
  await t.page.getByLabel('Name').fill('My Arctic Blue'); await t.shot('paint-editor'); await t.click('Save and apply'); t.ok('The new colour is saved and applied', (await t.state('config.paint.body.name')) === 'My Arctic Blue' && (await t.state('customPaints')).length === 1)
  await t.click('Mix a colour'); await t.page.getByRole('slider', { name: 'Hue' }).fill('20'); await t.click('Cancel'); t.ok('Cancel leaves the car as it was', (await t.state('config.paint.body.name')) === 'My Arctic Blue' && !(await t.state('preview')))
  await t.click('Edit My Arctic Blue'); await t.page.getByLabel('Name').fill('Harbour'); await t.page.getByLabel('Finish').selectOption('matte'); await t.click('Save and apply'); const c = await t.state('customPaints'); t.ok('A saved colour can be renamed and changed', c.length === 1 && c[0].name === 'Harbour' && c[0].finish === 'matte')
  await t.click('Compare'); await swatches.nth(2).click(); await t.page.waitForTimeout(500)
  const sides = await t.run(async () => { await T.rest(); return [T.look(0.36, 0.45, 0.1, 0.12), T.look(0.54, 0.45, 0.1, 0.12)] }); t.ok('Compare draws two different cars side by side, with names', Math.abs(sides[0].b - sides[1].b) > 6 && (await t.page.getByText('Harbour, matte').first().isVisible()))
  await t.shot('paint-compare'); await t.click('Keep left')
  await t.click('Remove Harbour'); t.ok('A saved colour can be removed', (await t.state('customPaints')).length === 0)
})

group('two-tone', DESK, async (t) => {
  await mode(t, 'Configure'); await t.page.waitForTimeout(700); await t.rest()
  const swatches = t.page.locator('.paint-grid').first().locator('button')
  const door = () => t.run(DOOR)
  await t.run(() => T.s().applyPaint({ name: 'Test', hex: '#6E2430', finish: 'solid' }, 'whole')); await t.tab('Paint finish')
  const fin = t.page.locator('.finishes button'), looks = []
  for (let i = 0; i < 8; i++) { await fin.nth(i).click(); looks.push((await door()).sum) }
  t.ok('Eight finishes of one colour all look different', (await fin.count()) === 8 && new Set(looks).size === 8, new Set(looks).size)
  // areas
  await t.click('Undo'); await t.tab('Two-tone'); await t.page.locator('.areas button').nth(1).click(); await t.page.locator('.paint-grid button').nth(2).click()
  await t.page.locator('.areas button').nth(2).click(); await t.page.locator('.paint-grid button').nth(4).click(); await t.page.locator('.areas button').nth(3).click(); await t.page.locator('.paint-grid button').nth(6).click()
  const p = await t.state('config.paint'); t.ok('Roof, mirror caps and accents take their own paint', p.roof && p.mirrors && p.accent && p.body.name === 'Test' && new Set([p.roof.name, p.mirrors.name, p.accent.name]).size === 3)
  await t.tab('Exterior paint'); await t.click('One panel'); await t.page.getByLabel('Panel').selectOption('bonnet'); await swatches.nth(8).click(); await t.page.waitForTimeout(200)
  t.ok('One panel can be painted by itself', !!(await t.state('config.paint.panels.bonnet')) && (await t.run(() => T.st().rig.nodes.get('bonnet').items.some((i) => i.own))))
  await t.rest(); await t.shot('paint-two-tone')
  await t.click('Factory white'); await t.page.waitForTimeout(150); const w2 = await t.state('config.paint'); t.ok('Factory white restores the whole car', w2.body.name === 'Arctic Pearl White' && !w2.roof && !Object.keys(w2.panels).length)
})

group('interior', DESK, async (t) => {
  await mode(t, 'Configure'); await t.run(() => T.until(() => T.s().ready.interior))
  const pic = async () => { await t.page.waitForTimeout(60); return t.run(async () => { await T.until(() => !T.st().mats.update(0.016), 1500); return T.look(0.02, 0.1, 0.55, 0.8).sum }) }
  await t.run(() => { const s = T.st().screens; s.stop?.() })
  const each = async (what, tab, label, n) => {
    await t.tab(tab); await t.page.waitForTimeout(700); const box = label ? t.page.getByRole('group', { name: label, exact: true }).or(t.page.locator('.block', { has: t.page.getByRole('heading', { name: label, exact: true }) })).first() : t.page.locator('.trims')
    const b = box.locator('button'), before = JSON.stringify(await t.state('config')), seen = new Set(); const count = await b.count()
    for (let i = 0; i < count; i++) { await b.nth(i).click(); seen.add(JSON.stringify(await t.state('config'))) }
    t.ok(`${what}: ${count} choices, each changes the car`, count >= n && seen.size === count, `${seen.size} of ${count}`); return before
  }
  await each('Seat leather', 'Seat materials', 'Main leather', 8); await each('Contrast leather', 'Seat materials', 'Contrast leather', 8)
  for (const l of ['Dashboard', 'Door panels', 'Steering wheel']) await each(l, 'Interior colours', l, 8)
  await each('Carpet', 'Interior colours', 'Carpet', 4); await each('Headliner', 'Interior colours', 'Headliner', 3); await each('Trim', 'Trim', 'Trim', 8); await each('Stitching', 'Stitching', 'Stitching', 4); await each('Ambient light', 'Ambient light', 'Ambient light', 4)
  await t.tab('Interior colours'); await t.page.waitForTimeout(500); await t.rest(); const moods = t.page.locator('.finishes button'), pics = new Set(); for (let i = 0; i < (await moods.count()); i++) { await moods.nth(i).click(); pics.add(await pic()) }
  t.ok('The ready-made cabins draw different cabins', pics.size === (await moods.count()) && pics.size >= 5, pics.size)
  await t.page.waitForTimeout(400); await t.shot('interior')
  await t.tab('Wheels'); const wheels = t.page.locator('[data-wheel]'), tris = new Set()
  for (let i = 0; i < 4; i++) { await wheels.nth(i).click(); await t.page.waitForTimeout(250); tris.add(await t.run(() => { const n = T.st().rig.nodes.get('wheel_front_left'); return T.s().config.wheels.design + n.items.filter((i) => i.batch.mesh.getVisibleAt(i.instance)).length + T.look(0.1, 0.1, 0.4, 0.8).sum })) }
  t.ok('Four wheel designs swap the wheel shape', tris.size === 4)
  const loaded = await t.run(() => [...document.querySelectorAll('[data-wheel] img')].filter((i) => i.naturalWidth > 0).length); t.ok('Each wheel has a picture', loaded === 4, loaded)
  await each('Wheel finish', 'Wheels', 'Wheel finish', 5); await each('Brake calipers', 'Brake calipers', 'Brake calipers', 5); await each('Brightwork', 'Exterior details', 'Brightwork', 3)
})

group('saving', { ...DESK, permissions: ['clipboard-read', 'clipboard-write'] }, async (t) => {
  await mode(t, 'Configure'); await t.page.locator('.paint-grid').first().locator('button').nth(5).click(); await t.tab('Wheels'); await t.page.locator('[data-wheel]').nth(3).click()
  const car = await t.state('config'); await t.tab('Summary'); await t.page.getByLabel('Name for this car').fill('Evening'); await t.click('Save'); await t.page.waitForTimeout(400)
  await t.page.reload(); await t.page.waitForFunction(() => window.aurelis?.app.getState().ready.wheels); await t.run(inside)
  t.ok('The car and saved cars survive a reload', JSON.stringify(await t.state('config')) === JSON.stringify(car) && (await t.state('saves'))[0]?.name === 'Evening')
  await mode(t, 'Configure').catch(() => {}); await t.tab('Summary'); await t.click('Factory reset'); await t.click('Yes, reset everything'); t.ok('Factory reset restores white', (await t.state('config.paint.body.name')) === 'Arctic Pearl White')
  await t.click('Compare with Evening'); await t.page.waitForTimeout(400); t.ok('A saved car can be compared, listing what differs', (await t.page.locator('.compare-bar tr').count()) >= 2); await t.click('Close')
  await t.click('Load'); t.ok('A saved car loads', JSON.stringify(await t.state('config')) === JSON.stringify(car))
  await t.click('Export'); const text = await t.page.getByLabel('Configuration as JSON').inputValue(); await t.click('Copy'); t.ok('Export copies the same text', (await t.run(() => navigator.clipboard.readText())) === text && JSON.parse(text).vehicle === 'AURELIS')
  const wait = t.page.waitForEvent('download', { timeout: 3000 }).catch(() => null); await t.page.getByRole('dialog').getByRole('button', { name: /download/i }).click(); const file = await wait
  t.ok('Export downloads a file', file && JSON.parse(readFileSync(await file.path(), 'utf8')).configuration.wheels.design === car.wheels.design, file?.suggestedFilename()); await t.page.keyboard.press('Escape')
  await t.run(() => T.s().reset()); await t.click('Import'); const box = t.page.getByLabel('Configuration as JSON'); await box.fill('{ nope'); await t.click('Load this car'); t.ok('Broken text is refused with a reason', await t.page.getByText('This text is not valid JSON.').isVisible())
  await box.fill(text); await t.click('Load this car'); t.ok('An exported car comes back exactly', JSON.stringify(await t.state('config')) === JSON.stringify(car)); await t.shot('summary')
  await t.click('Delete Evening'); t.ok('A saved car can be deleted', (await t.state('saves')).length === 0)
})

group('movement', DESK, async (t) => {
  await mode(t, 'Explore'); await t.run(() => T.until(() => T.s().ready.mechanical)); await t.page.waitForTimeout(500)
  const ids = await t.run(() => [...T.st().rig.nodes.values()].filter((n) => n.part.motion && n.part.motion.kind !== 'spin').map((n) => n.part.id))
  const bad = await t.run(async (list) => {
    const out = [], at = (id) => [...T.st().rig.nodes.get(id).world.elements], close = (a, b) => a.every((v, i) => Math.abs(v - b[i]) < 1e-3)
    const rest = Object.fromEntries(list.map((i) => [i, at(i)])); list.forEach((i) => T.s().toggleOpen(i, 1)); await T.until(() => list.every((i) => T.st().rig.nodes.get(i).open === 1))
    for (const i of list) if (close(rest[i], at(i))) out.push(i + ' does not move')
    list.forEach((i) => T.s().toggleOpen(i, 0)); await T.until(() => list.every((i) => T.st().rig.nodes.get(i).open === 0)); await T.rest()
    for (const i of list) if (!close(rest[i], at(i))) out.push(i + ' does not return'); return out
  }, ids)
  t.ok(`${ids.length} hinged and sliding parts open, and close exactly where they started`, bad.length === 0, bad.join(', ') || ids.join(', '))
  await t.run(() => T.s().go('rear34')); await t.click('Open', true); await t.page.getByText('All doors', { exact: true }).click(); await t.page.getByText('Boot', { exact: true }).click(); await t.page.keyboard.press('Escape'); await t.page.waitForTimeout(300); await t.rest(); await t.shot('doors-open')
  t.ok('The Open menu opens four doors and the boot', (await t.run(() => ['door_front_left', 'door_front_right', 'door_rear_left', 'door_rear_right', 'boot_lid'].every((d) => T.st().rig.nodes.get(d).open > 0.98))))
  await t.run(() => T.s().set({ open: {} })); await t.run(() => T.rest())
  // steering and wheels
  const w = await t.run(async () => { const m = () => [...T.st().rig.nodes.get('wheel_front_left').world.elements], r = () => [...T.st().rig.nodes.get('wheel_rear_left').world.elements], a = m(), b = r(); T.s().set({ steer: 1 }); await T.rest(); const c = m(), d = r(); T.s().set({ steer: 0, spin: true }); await new Promise((x) => setTimeout(x, 400)); const e = r(); T.s().set({ spin: false }); const df = (p, q) => Math.max(...p.map((v, i) => Math.abs(v - q[i]))); return [df(a, c), df(b, d), df(b, e)] })
  t.ok('Steering turns the front wheels only', w[0] > 0.1 && w[1] < 1e-6); t.ok('The wheels spin', w[2] > 0.05)
  // lamps
  const lamp = async (patch) => { await t.run((p) => T.s().set({ lights: { head: false, brake: false, cabin: false, indicators: 'off', ...p } }), patch); if (!patch.indicators) { await t.page.waitForTimeout(150); await t.rest() } return t.run(() => ({ ...T.st().lamps })) }
  const off = await lamp({}), head = await lamp({ head: true }), brake = await lamp({ brake: true }); t.ok('Headlights and brake lights switch on and off', off.head < 0.05 && head.head > 0.95 && brake.brake > 0.95 && off.brake < 0.05)
  await lamp({ indicators: 'left' }); const blink = await t.run(async () => { const v = []; for (let i = 0; i < 40; i++) { v.push([T.st().lamps.left, T.st().lamps.right]); await new Promise((r) => setTimeout(r, 40)) } return { l: [Math.min(...v.map((x) => x[0])), Math.max(...v.map((x) => x[0]))], r: Math.max(...v.map((x) => x[1])) } })
  t.ok('The left indicator blinks and the right one stays off', blink.l[0] < 0.2 && blink.l[1] > 0.8 && blink.r < 0.05, JSON.stringify(blink)); await t.run(() => T.s().set({ lights: { head: true, brake: false, cabin: false, indicators: 'off' } }))
  // apart
  for (const [label, id, min] of [['Whole car', 'complete', 200], ['Exterior', 'exterior', 50], ['Cabin', 'interior', 45], ['Engine', 'engine', 24], ['Chassis', 'chassis', 60]]) {
    await t.page.getByRole('group', { name: 'Which parts to show' }).getByRole('button', { name: label }).click(); await t.page.waitForTimeout(60); if ((await t.state('explode')) < 1) await t.click('Take apart')
    await t.run(() => T.until(() => T.st().rig.apart > 0.99)); await t.run(() => T.rest())
    const r = await t.run(() => { const v = [...T.st().rig.nodes.values()].filter((n) => n.shown); const w = T.st().gl.domElement.clientWidth, h = T.st().gl.domElement.clientHeight, off = v.filter((n) => { const p = T.at(n.part.id); return p.x < 0 || p.x > w || p.y < 0 || p.y > h }); return { n: v.length, off: off.length, labels: document.querySelectorAll('.labels button:not([hidden])').length } })
    t.ok(`${label}: ${r.n} parts stand apart inside the picture, with ${r.labels} labels`, r.n >= min && r.off === 0 && r.labels >= 5, `${r.off} outside`); await t.shot('apart-' + id)
  }
  await t.click('Reset'); await t.run(() => T.until(() => T.st().rig.apart === 0)); t.ok('Reset puts the car together', (await t.state('explodeMode')) === 'complete')
  await t.click('Watch it being built'); await t.page.waitForTimeout(700); const started = await t.run(() => T.st().assembling); const done = await t.run(() => T.until(() => !T.st().assembling, 14000)); t.ok('The building animation runs and finishes', started && done)
  // turning, zooming
  const cam = await t.run(async () => { await T.rest(); return { y: T.st().cam.now.yaw, d: T.st().cam.now.logd } }); await t.page.mouse.move(400, 500); await t.page.mouse.down(); await t.page.mouse.move(650, 520, { steps: 8 }); await t.page.mouse.up(); await t.page.mouse.wheel(0, -400); await t.page.waitForTimeout(500)
  const c2 = await t.run(() => ({ y: T.st().cam.now.yaw, d: T.st().cam.now.logd })); t.ok('Dragging turns the car and the mouse wheel zooms', Math.abs(c2.y - cam.y) > 5 && c2.d < cam.d - 0.05)
})

group('studios', DESK, async (t) => {
  await mode(t, 'Configure'); const sums = new Set(), clipped = []
  for (const id of ['dark', 'white', 'grey', 'champagne', 'daylight', 'golden', 'night', 'rain']) {
    await t.click('Studio', false); await t.page.locator(`[data-studio="${id}"]`).click(); await t.page.keyboard.press('Escape'); await t.page.waitForTimeout(900); await t.run(() => T.rest(2500))
    const l = await t.run(() => ({ all: T.look(0, 0.1, 0.55, 0.85).sum, car: (() => { const p = T.at('door_front_left'), g = T.st().gl.domElement; return T.look(p.x / g.clientWidth - 0.05, p.y / g.clientHeight - 0.06, 0.1, 0.12) })() }))
    sums.add(l.all); if (l.car.white > 0.03) clipped.push(`${id} ${(l.car.white * 100).toFixed(1)}%`); await t.shot('studio-' + id)
  }
  t.ok('Eight studios draw eight different pictures', sums.size === 8); t.ok('White paint keeps its shading in every studio', clipped.length === 0, clipped.join(', '))
  t.ok('No loading errors', !(await t.state('error')))
})

group('quality', DESK, async (t) => {
  await mode(t, 'Explore'); await t.run(() => T.until(() => T.s().ready.mechanical)); const mem = []
  await t.click('Settings'); const set = async (q) => { await t.page.getByRole('group', { name: 'Picture quality' }).or(t.page.locator('.segmented')).first().getByRole('button', { name: q }).click(); await t.page.waitForTimeout(150); await t.run(() => T.until(() => ['exterior', 'interior', 'mechanical', 'wheels'].every((f) => T.st().rig.has(f)))); await t.run(() => T.rest()); return t.run(() => T.st().report()) }
  const high = await set('High'), bal = await set('Balanced'), low = await set('Performance'); await t.shot('quality-performance')
  t.ok('Performance draws under half the triangles of High', low.triangles < high.triangles * 0.5, `${high.triangles} / ${bal.triangles} / ${low.triangles}`)
  for (let i = 0; i < 3; i++) { await set('High'); mem.push(await set('Performance')) }
  t.ok('Changing quality again and again does not use more and more memory', mem[2].geometries <= mem[0].geometries && mem[2].textures <= mem[0].textures, mem.map((m) => `${m.geometries}/${m.textures}`).join(' '))
})

group('menus', DESK, async (t) => {
  await mode(t, 'Configure'); await t.page.waitForTimeout(700); await menus(t)
  await t.page.locator('.dock button.pop').filter({ hasText: 'Open' }).first().click(); await t.page.waitForTimeout(400)
  const q = await t.page.locator('.menu').getByText('Bonnet', { exact: true }).boundingBox(); await t.page.mouse.click(q.x + q.width / 2, q.y + q.height / 2)
  t.ok('A real click on "Bonnet" in the menu opens it', await t.run(() => T.until(() => T.st().rig.nodes.get('bonnet').open > 0.5, 3000)))
})

group('phone', PHONE, async (t) => {
  const wide = () => t.run(() => document.documentElement.scrollWidth <= innerWidth)
  await t.page.waitForTimeout(1300); t.ok('Story fits the screen', await wide()); await t.shot('phone-story')
  await mode(t, 'Configure'); await t.page.waitForTimeout(900); t.ok('Configurator fits the screen', await wide()); await t.shot('phone-configure'); await menus(t)
  const small = await t.run(() => [...document.querySelectorAll('button, select, input')].filter((b) => b.offsetParent && b.getBoundingClientRect().width > 0 && !b.closest('.labels')).filter((b) => { const r = (b.closest('label') ?? b).getBoundingClientRect(); return r.height < 40 }).map((b) => (b.getAttribute('aria-label') || b.textContent || b.className).slice(0, 24)))
  t.ok('Buttons are at least 40 px high for a finger', small.length === 0, small.slice(0, 6).join(', '))
  await t.page.locator('.paint-grid').first().locator('button').nth(9).tap(); t.ok('A tap changes the paint', (await t.state('config.paint.body.name')) !== 'Arctic Pearl White')
  await t.page.locator('.handle').tap(); await t.page.waitForTimeout(700); t.ok('The panel folds away to show the car', !(await t.state('panelOpen'))); await t.shot('phone-car')
  await mode(t, 'Explore'); await t.page.waitForTimeout(900); await t.run(() => T.s().set({ panelOpen: true })); await t.page.waitForTimeout(500); await t.rest(); const p = await t.run(() => T.at('door_front_left')); await t.page.touchscreen.tap(p.x, p.y); await t.page.waitForTimeout(200); t.ok('A tap on the car selects the part', (await t.state('selected')) === 'door_front_left', await t.state('selected')); await t.page.waitForTimeout(900); await t.shot('phone-part')
  await t.page.setViewportSize({ width: 844, height: 390 }); await t.page.waitForTimeout(700); t.ok('Turned sideways, the page still fits', await wide()); await t.shot('phone-landscape')
  await t.page.setViewportSize({ width: 820, height: 1180 }); await t.page.waitForTimeout(700); t.ok('A tablet fits', await wide()); await t.shot('tablet')
})

group('care', { ...DESK, reducedMotion: 'reduce' }, async (t) => {
  await mode(t, 'Explore'); await t.page.waitForTimeout(400); await t.rest(); await t.run(() => T.s().go('rear34')); await t.page.waitForTimeout(120); const jump = await t.run(() => Math.abs(T.st().cam.now.yaw - T.st().cam.goal.yaw)); t.ok('With reduced motion the camera cuts instead of flying', jump < 0.5, jump.toFixed(2))
  const names = await t.run(() => [...document.querySelectorAll('button, input, select, [role=slider]')].filter((e) => !(e.getAttribute('aria-label') || e.title || e.textContent.trim() || e.labels?.[0]?.textContent.trim() || e.getAttribute('aria-labelledby'))).length); t.ok('Every control has a name for screen readers', names === 0, names)
  await mode(t, 'Configure'); await t.page.locator('body').click({ position: { x: 5, y: 400 } }).catch(() => {}); let steps = 0, focus = ''; for (; steps < 14; steps++) { await t.page.keyboard.press('Tab'); focus = await t.run(() => document.activeElement?.textContent?.trim() ?? ''); if (focus === 'Exterior paint') break }
  t.ok('The configurator can be reached with the Tab key', steps < 14, `after ${steps} presses`)
  await t.page.route('**/interior*.glb', (r) => r.abort()); await t.page.reload(); await t.run(inside).catch(() => {}); const shown = await t.page.getByText('The cabin could not be loaded.', { exact: false }).waitFor({ timeout: 8000 }).then(() => true, () => false); t.ok('A failed download is explained and the rest keeps working', shown && (await t.run(() => aurelis.app.getState().ready.exterior)))
  await t.page.unroute('**/interior*.glb'); await t.click('Try again'); await t.run(inside); t.ok('"Try again" loads the missing part', await t.run(() => T.until(() => T.s().ready.interior && !T.s().error)))
})

/** Speed runs alone, after everything else, so other tests do not slow it down. */
const speed = {}
const measure = async (t, label) => {
  const r = await t.run(async () => {
    const st = T.st(); await T.rest(); const gaps = []; let last = 0
    await new Promise((done) => { const t0 = performance.now(); const tick = (now) => { if (last) gaps.push(now - last); last = now; st.cam.drag(4, 0); st.invalidate(); if (now - t0 < 4000) requestAnimationFrame(tick); else done() }; requestAnimationFrame(tick) })
    gaps.sort((a, b) => a - b); const q = (p) => +gaps[Math.floor(gaps.length * p)].toFixed(1); return { fps: Math.round(1000 / (gaps.reduce((a, b) => a + b) / gaps.length)), median: q(0.5), p95: q(0.95), worst: +gaps.at(-1).toFixed(1), ...st.report() }
  })
  speed[label] = r; return r
}
const fast = (r) => `${r.fps} frames a second, 95% within ${r.p95} ms, ${r.triangles.toLocaleString('en')} triangles, ${r.calls} draw calls, ${r.level}${speed.emptyPage < 50 ? ', with the browser\'s 30-a-second battery limit lifted' : ''}`

// ---------------------------------------------------------------------------------------------------- run
const FLAGS = ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist']
let browser = await chromium.launch({ channel: 'chrome', headless: true, args: FLAGS })
/** Frames a second on an empty page: the most this browser can show right now. */
async function ceiling() {
  const p = await browser.newPage(); await p.goto('about:blank')
  const n = await p.evaluate(() => new Promise((r) => { let n = 0; const t0 = performance.now(), f = () => { n++; const t = performance.now() - t0; if (t < 1500) requestAnimationFrame(f); else r(Math.round((n / t) * 1000)) }; requestAnimationFrame(f) }))
  await p.close(); return n
}
async function open(options) {
  const page = await (await browser.newContext({ acceptDownloads: true, ...options })).newPage(), errors = []
  page.on('pageerror', (e) => errors.push(e.message)); page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)) }); page.on('response', (r) => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`) })
  const t0 = Date.now(); await page.goto(BASE); await page.waitForFunction(() => window.aurelis?.app.getState().ready.wheels && window.aurelis.app.getState().ready.exterior, null, { timeout: 20000 }); const ready = Date.now() - t0
  await page.evaluate(inside); return { page, errors, ready }
}
async function one(name) {
  const { options, fn } = groups[name], t0 = Date.now(); let o
  try {
    o = await open(options); const t = new Check(name, o.page); o.page.setDefaultTimeout(8000)
    await o.page.evaluate(() => T.until(() => T.s().ready.mechanical, 15000))
    try { await fn(t) } catch (e) { t.ok('Ran to the end', false, e.message.split('\n').slice(0, 3).join(' ')); await t.shot('failure-' + name).catch(() => {}) }
    const real = o.errors.filter((e) => name !== 'care' || !/interior|ERR_FAILED|Failed to (load|fetch)/.test(e)); t.ok('No errors in the console', real.length === 0, real.slice(0, 3).join(' | ')); results.push(...t.rows)
  } catch (e) { results.push({ group: name, what: 'Page opened', pass: false, note: e.message.slice(0, 200) }) }
  await o?.page.context().close(); console.log(`${name.padEnd(10)} ${((Date.now() - t0) / 1000).toFixed(0)} s`)
}
const queue = Object.keys(groups).filter((g) => !only.length || only.includes(g)), workers = +(process.env.WORKERS ?? 3)
await Promise.all(Array.from({ length: workers }, async () => { while (queue.length) await one(queue.shift()) }))
if (!only.length || only.includes('no-3d')) { // a browser that has switched 3D off, as they do after graphics crashes
  const off = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-gl=disabled', '--disable-gpu', '--disable-software-rasterizer'] })
  for (const [label, viewport] of [['Computer', { width: 1200, height: 800 }], ['Small pane', { width: 541, height: 405 }], ['Phone size', { width: 390, height: 844 }]]) {
    const page = await off.newPage({ viewport }), t = new Check('no-3d', page); await page.goto(BASE); await page.waitForTimeout(1500)
    const r = await page.evaluate(() => {
      const top = (e) => { if (!e) return false; e.scrollIntoView({ block: 'nearest' }); const b = e.getBoundingClientRect(), x = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2); return !!x && (x === e || e.contains(x)) }
      const find = (q, text) => [...document.querySelectorAll(q)].find((e) => e.textContent.includes(text)), img = document.querySelector('.fatal img')
      return { gl: !!document.createElement('canvas').getContext('webgl2'), says: top(find('h1', '3D is switched off')), again: top(find('button', 'Try again')), picture: !!img?.naturalWidth && top(img), wide: document.documentElement.scrollWidth > innerWidth }
    })
    t.ok(`${label}: the page says that 3D is off, on top of everything else`, !r.gl && r.says && r.again, JSON.stringify(r)); t.ok(`${label}: a picture of the car stands in for it`, r.picture && !r.wide)
    await page.screenshot({ path: `${OUT}/no-3d-${viewport.width}.png` }); results.push(...t.rows); await page.close()
  }
  await off.close()
}
if (!only.length || only.includes('speed')) {
  const most = await ceiling(); speed.emptyPage = most
  if (most < 50) { // a battery saver is holding every page back: first check that the site copes, then measure without that limit
    const o = await open({ ...DESK, deviceScaleFactor: 2 }), t = new Check('speed', o.page); await o.page.evaluate(() => T.until(() => T.s().ready.mechanical, 15000)); await mode(t, 'Configure'); await t.page.waitForTimeout(3000)
    const a = await measure(t, 'Browser held back'); t.ok('Detail stays high when a battery saver limits the browser', a.level === 'high' && a.dpr >= 1.5, `empty page ${most}, car ${a.fps} frames a second, ${a.level}, ${a.dpr} pixels per point`); results.push(...t.rows)
    await browser.close(); browser = await chromium.launch({ channel: 'chrome', headless: true, args: [...FLAGS, '--disable-frame-rate-limit', '--disable-gpu-vsync'] })
  }
  for (const [label, options] of [['Computer, 1440 x 810', { ...DESK, deviceScaleFactor: 2 }], ['Phone size, 390 x 844 (emulated)', PHONE]]) {
    const o = await open(options), t = new Check('speed', o.page); await o.page.evaluate(() => T.until(() => T.s().ready.mechanical, 15000))
    await mode(t, 'Configure'); await t.page.waitForTimeout(900); const a = await measure(t, `${label}, turning the car`); t.ok(`${label}: turning the car is smooth`, a.fps >= 55 && a.p95 < 25, fast(a))
    await t.run(() => { T.s().set({ mode: 'explore', explode: 1 }) }); await t.page.waitForTimeout(900); const b = await measure(t, `${label}, turning the car taken apart`); t.ok(`${label}: turning the car taken apart is smooth`, b.fps >= 50 && b.p95 < 34, fast(b))
    t.ok(`${label}: the car is on screen quickly from this computer`, o.ready < 4000, `${o.ready} ms`); results.push(...t.rows); await o.page.context().close()
  }
}
await browser.close(); server?.kill()
const failed = results.filter((r) => !r.pass)
const build = readFileSync('dist/index.html', 'utf8').match(/index-[\w-]+\.js/)?.[0]
let report = { date: new Date().toISOString(), system: `${platform()} ${release()}, ${cpus()[0].model}`, build, speed, results }
if (only.length) { // some groups only: put them into the full report, if that was made with the same build
  let full = null; try { full = JSON.parse(readFileSync(`${OUT}/results.json`, 'utf8')) } catch { /* no report yet */ }
  if (full?.build === build) report = { ...full, date: report.date, speed: only.includes('speed') ? speed : full.speed, results: [...full.results.filter((r) => !only.includes(r.group)), ...results] }
}
report.passed = report.results.filter((r) => r.pass).length; report.failed = report.results.length - report.passed
writeFileSync(`${OUT}/results${only.length && report.results.length === results.length ? '-part' : ''}.json`, JSON.stringify(report, null, 1))
console.log(`\n${results.length - failed.length} passed, ${failed.length} failed`); failed.forEach((f) => console.log(`  ${f.group}: ${f.what}  ${f.note}`)); process.exit(failed.length ? 1 : 0)
