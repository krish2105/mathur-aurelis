import { describe, expect, it } from 'vitest'
import { FACTORY, PAINTABLE, exportConfig, parseConfig, sameConfig } from '../../src/data/config'
import { AMBIENTS, BRIGHTWORK, CALIPERS, LEATHERS, TRIMS, WHEELS, WHEEL_FINISHES } from '../../src/data/options'
import { FACTORY_PAINTS, FACTORY_WHITE, FINISH_IDS } from '../../src/data/paints'

describe('factory choices', () => {
  it('offers 18 paints with different names, in eight finishes', () => {
    expect(FACTORY_PAINTS).toHaveLength(18)
    expect(new Set(FACTORY_PAINTS.map((p) => p.name.toLowerCase())).size).toBe(18)
    expect(FINISH_IDS).toHaveLength(8)
    for (const p of FACTORY_PAINTS) { expect(p.hex).toMatch(/^#[0-9A-F]{6}$/); expect(FINISH_IDS).toContain(p.finish) }
  })
  it('starts in Arctic Pearl White', () => { expect(FACTORY_WHITE.name).toBe('Arctic Pearl White'); expect(FACTORY.paint.body).toBe(FACTORY_WHITE) })
  it('offers 8 leathers, 8 trims, 4 wheels and 5 wheel finishes', () => { expect([LEATHERS.length, TRIMS.length, WHEELS.length, WHEEL_FINISHES.length]).toEqual([8, 8, 4, 5]) })
  it('uses each option id once', () => { for (const list of [LEATHERS, TRIMS, WHEELS, WHEEL_FINISHES, CALIPERS, BRIGHTWORK, AMBIENTS]) expect(new Set(list.map((o) => o.id)).size).toBe(list.length) })
})

describe('export and import', () => {
  const car = {
    ...FACTORY, caliper: CALIPERS[1].id, wheels: { design: WHEELS[2].id, finish: WHEEL_FINISHES[1].id },
    paint: { ...FACTORY.paint, body: { name: 'My Arctic Blue', hex: '#284C7D', finish: 'metallic' as const }, roof: FACTORY_PAINTS[2], panels: { bonnet: FACTORY_PAINTS[4] } },
    interior: { ...FACTORY.interior, stitch: '#AA3311' }, ambient: { color: '#3355FF', level: 0.25 },
  }
  it('gives back exactly the car that was exported', () => {
    const r = parseConfig(JSON.parse(exportConfig(car, 'Test')))
    expect(r.problems).toEqual([]); expect(sameConfig(r.config, car)).toBe(true)
  })
  it('refuses text that is not a car', () => { for (const bad of [null, 3, 'x', [], {}, { hello: 1 }]) expect(() => parseConfig(bad)).toThrow('not a Mathur Aurelis') })
  it('reports unknown values and uses the factory choice', () => {
    const r = parseConfig({ paint: { body: { name: 'Bad', hex: 'red', finish: 'metallic' }, panels: { nonsense: FACTORY_WHITE } }, wheels: { design: 'square' }, interior: { seat: 'lava' } })
    expect(r.problems).toHaveLength(4)
    expect(r.config.paint.body).toEqual(FACTORY_WHITE); expect(r.config.wheels.design).toBe(FACTORY.wheels.design); expect(r.config.interior.seat).toBe(FACTORY.interior.seat)
  })
  it('keeps numbers within range', () => { expect(parseConfig({ paint: {}, ambient: { level: 40 } }).config.ambient.level).toBe(1) })
  it('knows which panels take paint', () => { for (const id of ['bonnet', 'roof', 'boot_lid', 'door_front_left', 'mirror_left', 'bumper_front']) expect(PAINTABLE).toContain(id); expect(PAINTABLE).not.toContain('windscreen') })
})
