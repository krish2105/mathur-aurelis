// Draws the film's titles as see-through pictures, one per film frame.  node film/titles.mjs <main|cut30> <folder> [only=frame,frame]
import { execSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import { chromium } from 'playwright-core'
const [which, out, only] = process.argv.slice(2), T = JSON.parse(execSync('python3 film/timeline.py', { maxBuffer: 1e8 }))[which]; mkdirSync(out, { recursive: true })
const numbers = JSON.parse(readFileSync('film/numbers.json', 'utf8')), brand = readFileSync('src/brand/emblem.ts', 'utf8'), emblem = [...brand.matchAll(/EMBLEM_(?:M|SUN) = '([^']+)'/g)].map((m, i) => `<path d="${m[1]}" fill="${i ? '#e3b45c' : '#f6f1ea'}"/>`).join('')
const want = only ? new Set(only.slice(5).split(',').map(Number)) : null
const jobs = T.titles.flatMap(([id, a, b]) => Array.from({ length: b - a }, (_, i) => [id, a, b, a + i])).filter((j) => !want || want.has(j[3]))
const b = await chromium.launch({ channel: 'chrome', headless: true }), list = {}, t0 = Date.now(); let next = 0
await Promise.all([0, 1, 2, 3].map(async () => {
  const p = await b.newPage({ viewport: { width: 720, height: 1280 }, deviceScaleFactor: 2 }); await p.goto(pathToFileURL('film/titles.html').href); await p.evaluate(([n, e]) => { window.NUMBERS = n; window.EMBLEM_PATH = e }, [numbers, emblem]); await p.evaluate(() => Promise.all(['40px Marcellus', '500 17px Hanken'].map((f) => document.fonts.load(f))))
  while (next < jobs.length) { const j = jobs[next++], key = createHash('md5').update(await p.evaluate((a) => draw(...a), j)).digest('hex').slice(0, 12), f = `${out}/${key}.png`; list[j[3]] = key; if (!existsSync(f)) writeFileSync(f, await p.screenshot({ omitBackground: true })) }
}))
writeFileSync(`${out}/list.json`, JSON.stringify(list)); console.log(which, jobs.length, 'title frames', new Set(Object.values(list)).size, 'pictures', ((Date.now() - t0) / 1000).toFixed(0) + ' s'); await b.close()
