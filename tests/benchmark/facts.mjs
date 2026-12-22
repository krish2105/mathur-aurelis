// Counts taken from the project itself: files, parts, choices. Writes MATHUR_AURELIS_PROMO/benchmarks/raw/facts.json
import { execSync } from 'node:child_process'
import { readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { brotliCompressSync, constants } from 'node:zlib'
import { chromium } from 'playwright-core'
const walk = (d) => readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(join(d, e.name)) : [join(d, e.name)])), mb = (l) => +(l.reduce((a, f) => a + statSync(f).size, 0) / 1e6).toFixed(3)
const dist = walk('dist'), ext = (r) => dist.filter((f) => r.test(f)), glb = ext(/\.glb$/), parts = JSON.parse(readFileSync('src/data/components.json', 'utf8')).components, file = (n) => mb([`dist/models/${n}.glb`])
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal'] }), p = await b.newPage(); await p.goto(process.env.BASE ?? 'http://localhost:5318/'); await p.waitForFunction(() => window.aurelis?.app.getState().ready.mechanical)
const live = await p.evaluate(async () => {
  const st = aurelis.stage, S = () => aurelis.app.getState(), n = [...st.rig.nodes.values()], out = { parts: n.length, selectable: n.filter((x) => x.part.selectable).length, movable: n.filter((x) => x.part.motion && x.part.motion.kind !== 'spin').length, turning: n.filter((x) => x.part.motion?.kind === 'spin').length }
  let v = 0, t = 0; const by = {}; for (const x of n) for (const i of x.items) { const c = i.geometry.index.count / 3; v += i.geometry.getAttribute('position').count; t += c; by[i.batch.file] = (by[i.batch.file] ?? 0) + c }
  const mats = new Set(), meshes = []; st.scene.traverse((o) => { if (o.isMesh) { meshes.push(o); [o.material].flat().forEach((m) => mats.add(m.uuid)) } })
  S().set({ mode: 'configure' }); const wait = (ms) => new Promise((r) => setTimeout(r, ms)); await wait(700)
  const count = async (tab, label) => { [...document.querySelectorAll('[role=tab]')].find((x) => x.textContent.trim() === tab).click(); await wait(250); if (!label) return 0; const h = [...document.querySelectorAll('.panel [role=group], .panel .block')].find((e) => e.getAttribute('aria-label') === label || e.querySelector('h3')?.textContent.trim() === label); return h ? h.querySelectorAll('button').length : 0 }
  await count('Exterior paint'); out.paints = document.querySelector('.paint-grid').querySelectorAll('button').length
  await count('Paint finish'); out.finishes = document.querySelectorAll('.finishes button').length
  await count('Wheels'); out.wheels = document.querySelectorAll('[data-wheel]').length; out.wheel_finishes = await count('Wheels', 'Wheel finish')
  out.leathers = await count('Seat materials', 'Main leather'); await count('Trim'); out.trims = document.querySelectorAll('.trims button').length; out.stitching = await count('Stitching', 'Stitching'); out.ambient = await count('Ambient light', 'Ambient light'); out.carpets = await count('Interior colours', 'Carpet'); out.headliners = await count('Interior colours', 'Headliner'); out.calipers = await count('Brake calipers', 'Brake calipers'); out.brightwork = await count('Exterior details', 'Brightwork')
  return { ...out, vertices: v, triangles: t, triangles_by_file: by, draw_batches: meshes.length, materials: mats.size }
})
await b.close()
const text = ext(/\.(js|css|html)$/), sent = (l) => +(l.reduce((a, f) => a + brotliCompressSync(readFileSync(f), { params: { [constants.BROTLI_PARAM_QUALITY]: 5 } }).length, 0) / 1e6).toFixed(3), full = glb.filter((f) => !f.includes('-lite'))
const sizes = { 'Car models, full detail': mb(full), 'Car models, light version': mb(glb.filter((f) => f.includes('-lite'))), 'Program code': mb(text), 'Textures': mb(ext(/textures\//)), 'Studio lighting (HDRI)': mb(ext(/\.hdr$/)), 'Fonts, pictures, icons': mb(ext(/\.(woff2?|webp|svg|png)$/).filter((f) => !/textures\//.test(f))) }
const blend = walk('blender').filter((f) => f.endsWith('.blend')), facts = { date: new Date().toLocaleDateString('sv'), build: readFileSync('dist/index.html', 'utf8').match(/index-[\w-]+\.js/)[0], ...live, illustrative: parts.filter((x) => x.illustrative).length, shipped_mb: sizes, first_visit_models_mb: sent(full), first_visit_code_mb: sent(text), file_mb: Object.fromEntries(['exterior', 'interior', 'mechanical', 'wheels'].map((n) => [n, file(n)])), blender_master_mb: mb(blend), blender_renders_mb: mb(walk('blender/renders')), textures: Object.fromEntries(ext(/textures\//).map((f) => [f.split('/').pop(), execSync(`sips -g pixelWidth -g pixelHeight '${f}'`).toString().match(/\d+$/gm).join(' x ')])), browser_checks: Object.keys(JSON.parse(readFileSync('docs/test-results/results.json', 'utf8')).results ?? {}).length }
writeFileSync('MATHUR_AURELIS_PROMO/benchmarks/raw/facts.json', JSON.stringify(facts, null, 1)); console.log(JSON.stringify(facts, null, 1))
