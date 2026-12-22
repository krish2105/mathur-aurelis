import { describe, expect, it } from 'vitest'
import { hexToHsv, hexToRgb, hsvToHex, normaliseHex, rgbToHex, rgbToHsv } from '../../src/paint-configurator/color'

describe('colour conversion', () => {
  it('reads #284C7D as the known RGB and HSV values', () => {
    expect(hexToRgb('#284C7D')).toEqual({ r: 40, g: 76, b: 125 })
    const h = hexToHsv('#284C7D'); expect(Math.round(h.h)).toBe(215); expect(Math.round(h.s)).toBe(68); expect(Math.round(h.v)).toBe(49)
  })
  it('returns every tested colour unchanged after HSV and back', () => {
    for (let r = 0; r < 256; r += 17) for (let g = 0; g < 256; g += 17) for (let b = 0; b < 256; b += 17) { const hex = rgbToHex({ r, g, b }); expect(hsvToHex(rgbToHsv({ r, g, b }))).toBe(hex) }
  })
  it('accepts short, long and unprefixed HEX, and nothing else', () => {
    expect(normaliseHex('#abc')).toBe('#AABBCC'); expect(normaliseHex('284c7d')).toBe('#284C7D')
    for (const bad of ['', '#12', '#12345', 'zzzzzz', '#1234567']) expect(normaliseHex(bad)).toBeNull()
  })
})
