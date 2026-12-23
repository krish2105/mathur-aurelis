// Makes the covers from one rendered picture.  node film/cover.mjs <picture 1440 x 2560> <out folder>
import { mkdirSync, readFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { resolve } from 'node:path'
import { chromium } from 'playwright-core'
const [pic, out] = process.argv.slice(2); mkdirSync(out, { recursive: true })
const brand = readFileSync('src/brand/emblem.ts', 'utf8'), paths = [...brand.matchAll(/EMBLEM_(?:M|SUN) = '([^']+)'/g)].map((m, i) => `<path d="${m[1]}" fill="${i ? '#e3b45c' : '#f6f1ea'}"/>`).join('')
const font = (f) => readFileSync(`node_modules/${f}`).toString('base64'), img = readFileSync(resolve(pic)).toString('base64')
const html = `<!doctype html><meta charset="utf-8"><style>
@font-face { font-family: M; src: url(data:font/woff2;base64,${font('@fontsource/marcellus/files/marcellus-latin-400-normal.woff2')}); }
@font-face { font-family: H; font-weight: 100 900; src: url(data:font/woff2;base64,${font('@fontsource-variable/hanken-grotesk/files/hanken-grotesk-latin-wght-normal.woff2')}); }
* { margin: 0; } body { width: 720px; height: 1280px; overflow: hidden; background: #0a0807; position: relative; color: #f6f1ea; text-align: center; text-transform: uppercase; }
img { position: absolute; inset: 0; width: 720px; } i { position: absolute; inset: 0 0 auto; height: 545px; background: linear-gradient(180deg, rgb(8 6 5 / .72), rgb(8 6 5 / .42) 66%, transparent); }
svg { position: absolute; left: 317px; top: 236px; } h1 { position: absolute; top: 338px; width: 100%; font: 400 68px/1 M; letter-spacing: .055em; text-indent: .055em; } p { position: absolute; top: 426px; width: 100%; font: 500 20px/1 H; letter-spacing: .17em; text-indent: .17em; color: #e3cfa8; }
</style><img src="data:image/png;base64,${img}"><i></i><svg width="86" height="67.6" viewBox="-70 -56 140 110">${paths}</svg><h1>Mathur Aurelis</h1><p>The art of redefining luxury</p>`
const b = await chromium.launch({ channel: 'chrome', headless: true }), p = await b.newPage({ viewport: { width: 720, height: 1280 }, deviceScaleFactor: 2 }); await p.setContent(html); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(200)
await p.screenshot({ path: `${out}/REEL_COVER.png` }); await b.close()
const ff = (...a) => execFileSync('ffmpeg', ['-y', '-v', 'error', ...a])
ff('-i', `${out}/REEL_COVER.png`, '-q:v', '2', '-pix_fmt', 'yuvj444p', '-map_metadata', '-1', `${out}/REEL_COVER.jpg`)
for (const e of ['png', 'jpg']) ff('-i', `${out}/REEL_COVER.png`, '-vf', 'crop=1440:1920:0:320', ...(e === 'jpg' ? ['-q:v', '2', '-pix_fmt', 'yuvj444p'] : []), '-map_metadata', '-1', `${out}/REEL_COVER_GRID_3x4.${e}`)
console.log('covers in', out)
