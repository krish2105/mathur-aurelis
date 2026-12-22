import { FACTORY_WHITE, FINISHES } from './paints'
import { AMBIENTS, BRIGHTWORK, CALIPERS, CARPETS, HEADLINERS, LEATHERS, STITCHES, TRIMS, WHEELS, WHEEL_FINISHES } from './options'
import { PARTS } from './parts'
import type { CarConfig, FinishId, Paint, PaintTune } from './types'

export const FACTORY: CarConfig = {
  version: 1,
  paint: { body: FACTORY_WHITE, roof: null, mirrors: null, accent: null, panels: {} },
  wheels: { design: 'wheel_precision_20', finish: 'polished' },
  caliper: 'black',
  brightwork: 'chrome',
  interior: {
    seat: 'ivory', seatSecondary: 'espresso', dash: 'espresso', door: 'ivory', steering: 'espresso',
    trim: 'walnut-open', carpet: 'espresso', headliner: 'ivory', stitch: 'champagne',
  },
  ambient: { color: 'warm', level: 0.6 },
}

export const PAINTABLE = PARTS.filter((p) => p.materials.some((m) => m.startsWith('paint_'))).map((p) => p.id)

const HEX = /^#[0-9a-f]{6}$/i
const isObj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v)
const unit = (v: unknown, d: number) => (typeof v === 'number' && Number.isFinite(v) ? Math.min(1, Math.max(0, v)) : d)

/**
 * Read a configuration that came from outside. Values we do not know are
 * reported and replaced by the factory choice; they are never applied.
 */
export function parseConfig(input: unknown): { config: CarConfig; problems: string[] } {
  const problems: string[] = []
  const src = isObj(input) && isObj(input.configuration) ? input.configuration : input
  if (!isObj(src) || !(['paint', 'wheels', 'interior'] as const).some((k) => k in src)) throw new Error('This is not a Mathur Aurelis configuration.')

  const paint = (v: unknown, where: string): Paint | null => {
    if (!isObj(v)) { problems.push(`${where}: not a paint`); return null }
    if (typeof v.hex !== 'string' || !HEX.test(v.hex)) { problems.push(`${where}: colour "${String(v.hex)}" is not a HEX value`); return null }
    if (typeof v.finish !== 'string' || !(v.finish in FINISHES)) { problems.push(`${where}: unknown finish "${String(v.finish)}"`); return null }
    const out: Paint = { name: String(v.name ?? 'Unnamed').slice(0, 40), hex: v.hex.toUpperCase(), finish: v.finish as FinishId }
    if (isObj(v.tune)) {
      const t = v.tune
      const tune: PaintTune = { flake: unit(t.flake, 0.4), gloss: unit(t.gloss, 1), pearl: unit(t.pearl, 0.4), pearlHex: typeof t.pearlHex === 'string' && HEX.test(t.pearlHex) ? t.pearlHex : '#F3D9B8' }
      out.tune = tune
    }
    return out
  }
  const choice = (v: unknown, list: { id: string }[], fallback: string, where: string) => {
    if (v === undefined) return fallback
    if (typeof v === 'string' && list.some((o) => o.id === v)) return v
    problems.push(`${where}: "${String(v)}" is not available`)
    return fallback
  }
  const P = isObj(src.paint) ? src.paint : {}
  const optional = (k: string) => (P[k] === undefined || P[k] === null ? null : paint(P[k], `${k} paint`))
  const panels: Record<string, Paint> = {}
  if (isObj(P.panels)) for (const [id, v] of Object.entries(P.panels)) {
    if (!PAINTABLE.includes(id)) { problems.push(`Panel "${id}" cannot be painted`); continue }
    const p = paint(v, id)
    if (p) panels[id] = p
  }
  const W = isObj(src.wheels) ? src.wheels : {}
  const I = isObj(src.interior) ? src.interior : {}
  const A = isObj(src.ambient) ? src.ambient : {}
  const F = FACTORY
  return {
    problems,
    config: {
      version: 1,
      paint: { body: (P.body === undefined ? null : paint(P.body, 'body paint')) ?? F.paint.body, roof: optional('roof'), mirrors: optional('mirrors'), accent: optional('accent'), panels },
      wheels: { design: choice(W.design, WHEELS, F.wheels.design, 'Wheel design'), finish: choice(W.finish, WHEEL_FINISHES, F.wheels.finish, 'Wheel finish') },
      caliper: choice(src.caliper, CALIPERS, F.caliper, 'Brake caliper'),
      brightwork: choice(src.brightwork, BRIGHTWORK, F.brightwork, 'Brightwork'),
      interior: {
        seat: choice(I.seat, LEATHERS, F.interior.seat, 'Seat leather'),
        seatSecondary: choice(I.seatSecondary, LEATHERS, F.interior.seatSecondary, 'Contrast leather'),
        dash: choice(I.dash, LEATHERS, F.interior.dash, 'Dashboard'),
        door: choice(I.door, LEATHERS, F.interior.door, 'Door panels'),
        steering: choice(I.steering, LEATHERS, F.interior.steering, 'Steering wheel'),
        trim: choice(I.trim, TRIMS, F.interior.trim, 'Trim'),
        carpet: choice(I.carpet, CARPETS, F.interior.carpet, 'Carpet'),
        headliner: choice(I.headliner, HEADLINERS, F.interior.headliner, 'Headliner'),
        stitch: typeof I.stitch === 'string' && HEX.test(I.stitch) ? I.stitch : choice(I.stitch, STITCHES, F.interior.stitch, 'Stitching'),
      },
      ambient: { color: typeof A.color === 'string' && HEX.test(A.color) ? A.color : choice(A.color, AMBIENTS, F.ambient.color, 'Ambient light'), level: unit(A.level, F.ambient.level) },
    },
  }
}

export const exportConfig = (config: CarConfig, name: string) =>
  JSON.stringify({ brand: 'MATHUR', vehicle: 'AURELIS', name, exported: new Date().toISOString(), configuration: config }, null, 2)

export const sameConfig = (a: CarConfig, b: CarConfig) => JSON.stringify(a) === JSON.stringify(b)
