import { beforeEach, describe, expect, it } from 'vitest'
import { shownConfig, shownStudio, useApp } from '../../src/app/store'
import { FACTORY } from '../../src/data/config'
import { FACTORY_PAINTS } from '../../src/data/paints'

const s = () => useApp.getState(), [white, , black, , silver] = FACTORY_PAINTS
beforeEach(() => useApp.setState({ config: FACTORY, past: [], future: [], lastEdit: '', customPaints: [], saves: [], preview: null, paintTarget: 'whole', panelTarget: null }))

describe('paint', () => {
  it('paints the whole car and clears separate areas', () => {
    s().applyPaint(black, 'roof'); s().applyPaint(silver, 'whole')
    expect(s().config.paint).toEqual({ body: silver, roof: null, mirrors: null, accent: null, panels: {} })
  })
  it('paints roof, mirrors, accents and one panel on their own', () => {
    s().applyPaint(black, 'roof'); s().applyPaint(silver, 'mirrors'); s().applyPaint(black, 'accent')
    s().set({ panelTarget: 'bonnet' }); s().applyPaint(black, 'panel')
    expect(s().config.paint).toEqual({ body: white, roof: black, mirrors: silver, accent: black, panels: { bonnet: black } })
  })
  it('will not paint a part that has no paint', () => { s().set({ panelTarget: 'windscreen' }); s().applyPaint(black, 'panel'); expect(s().config).toBe(FACTORY) })
  it('shows a colour being mixed without changing the car', () => { s().set({ preview: black }); expect(shownConfig(s()).paint.body).toBe(black); expect(s().config).toBe(FACTORY) })
})
describe('undo and redo', () => {
  it('steps back and forward, and drops the redo list after a new choice', () => {
    s().applyPaint(black); s().applyPaint(silver); s().undo(); expect(s().config.paint.body).toBe(black)
    s().redo(); expect(s().config.paint.body).toBe(silver); s().undo(); s().undo(); expect(s().config).toEqual(FACTORY); s().undo(); expect(s().config).toEqual(FACTORY)
    s().applyPaint(silver); expect(s().future).toEqual([])
  })
  it('counts one slider drag as one step', () => { for (const level of [0.1, 0.2, 0.3]) s().edit('level', (c) => ({ ...c, ambient: { ...c.ambient, level } })); expect(s().past).toHaveLength(1) })
  it('ignores a choice that changes nothing', () => { s().applyPaint(white); expect(s().past).toHaveLength(0) })
  it('can undo a factory reset', () => { s().applyPaint(black); s().reset(); expect(s().config).toEqual(FACTORY); s().undo(); expect(s().config.paint.body).toBe(black) })
})
describe('own colours and saved cars', () => {
  const blue = { name: 'My Arctic Blue', hex: '#284C7D', finish: 'metallic' as const }
  it('saves, renames in place, removes and resets', () => {
    s().savePaint(blue); s().savePaint({ ...blue, name: 'Second' }); s().savePaint({ ...blue, name: 'Renamed' }, 'My Arctic Blue')
    expect(s().customPaints.map((p) => p.name)).toEqual(['Renamed', 'Second']); s().removePaint('Second'); expect(s().customPaints).toHaveLength(1); s().resetPalette(); expect(s().customPaints).toEqual([])
  })
  it('keeps the saved car when the car on screen changes', () => { s().applyPaint(black); s().saveCar(' Evening '); s().applyPaint(silver); expect(s().saves[0]).toMatchObject({ name: 'Evening', config: { paint: { body: black } } }) })
})
it('shows bare machinery in the grey studio only when the dark one is chosen', () => {
  s().set({ mode: 'explore', explodeMode: 'engine', studio: 'dark' }); expect(shownStudio(s())).toBe('grey')
  s().set({ studio: 'white' }); expect(shownStudio(s())).toBe('white'); s().set({ explodeMode: 'complete', studio: 'dark' }); expect(shownStudio(s())).toBe('dark')
})
