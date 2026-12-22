// Speaks the film's lines with Kokoro-82M (Apache 2.0), on this computer.  node film/voice.mjs <folder with the model and kokoro-js> <out folder> [voice] [speed] [depth]
// depth .84 plays the voice at 84% speed, which makes it deeper, the way a bigger speaker sounds
import { execSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { createRequire } from 'node:module'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
const [home, out, voice = 'bm_george', speed = '1.1', depth = '0.84'] = process.argv.slice(2), req = createRequire(pathToFileURL(resolve(home, 'x.js'))), load = async (n) => { const m = await import(pathToFileURL(req.resolve(n)).href); return { ...m.default, ...m } }
const { KokoroTTS } = await load('kokoro-js'), { env } = await load('@huggingface/transformers'), { phonemize } = await load('phonemizer')
env.allowRemoteModels = false; env.localModelPath = resolve(home) + '/'; mkdirSync(out, { recursive: true })
const tts = await KokoroTTS.from_pretrained('model', { dtype: 'fp32', device: 'cpu' }), { lines } = JSON.parse(execSync('python3 film/timeline.py', { maxBuffer: 1e8 }))
const NAMES = { Mathur: 'mˈɑːtʊə', Aurelis: 'ɔːɹˈiːlɪs' } // said the way the names are meant, not the way English spelling rules would read them
async function sounds(text) {
  const bits = text.split(/(\s*[.,!?…]+\s*|\s+(?=Mathur|Aurelis)|(?<=Mathur|Aurelis)(?=\W))/).filter(Boolean); let s = ''
  for (const b of bits) s += NAMES[b.trim()] ? NAMES[b.trim()] + ' ' : /^[\s.,!?…]+$/.test(b) ? b.replace(/\.\.\.|…/, ',') : (await phonemize(b, 'en')).join(' ')
  return s.replace(/\s+([.,!?])/g, '$1').replace(/\s+/g, ' ').replace(/ðˈə/g, 'ðə').replace(/ʲ/g, 'j').replace(/r/g, 'ɹ').replace(/x/g, 'k').replace(/ɬ/g, 'l').trim()
}
for (const [id, text] of Object.entries(lines)) {
  const p = await sounds(text), { input_ids } = tts.tokenizer(p, { truncation: true }), a = await tts.generate_from_ids(input_ids, { voice, speed: +speed }); a.sampling_rate = Math.round(a.sampling_rate * +depth); a.save(join(out, id + '.wav')); console.log(id.padEnd(12), (a.audio.length / a.sampling_rate).toFixed(2) + ' s ', p)
}
