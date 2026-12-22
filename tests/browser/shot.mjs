// usage: node shot.mjs <out> <w> <h> <mobile?> <script file or inline js> 
import { chromium } from 'playwright-core'
const [out, w, h, mobile, js] = process.argv.slice(2)
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
const p = await (await b.newContext({ viewport: { width: +w, height: +h }, deviceScaleFactor: mobile === '1' ? 3 : +(process.env.DPR ?? 1), isMobile: mobile === '1', hasTouch: mobile === '1' })).newPage()
const logs = []
p.on('console', (m) => { if (['error', 'warning'].includes(m.type())) logs.push(m.type() + ' ' + m.text().slice(0, 1500)) }); p.on('pageerror', (e) => logs.push('PAGEERROR ' + e.message + (e.stack ?? '').slice(0, 400)))
p.on('response', (r) => { if (r.status() >= 400) logs.push(r.status() + ' ' + r.url()) })
await p.goto('http://localhost:5317/#check'); 
await p.waitForFunction(() => window.aurelis && window.aurelis.app.getState().ready.wheels, null, { timeout: 25000 }).catch((e) => logs.push('TIMEOUT ' + e.message))
const steps = js ? js.split('||') : ['']
for (const [i, s] of steps.entries()) {
  const r = s ? await p.evaluate(s).catch((e) => 'EVAL ' + e.message) : null
  if (r !== undefined && r !== null) console.log(i, JSON.stringify(r).slice(0, 1500))
  await p.waitForTimeout(+(process.env.WAIT ?? 1300))
  await p.screenshot({ path: `${out}${steps.length > 1 ? i : ''}.png` })
}
console.log(JSON.stringify(await p.evaluate(() => window.aurelis?.stage.report())))
console.log([...new Set(logs)].slice(0, 14).join('\n'))
await b.close()
