export interface RGB { r: number; g: number; b: number } // 0 to 255
export interface HSV { h: number; s: number; v: number } // 0 to 360, 0 to 100, 0 to 100

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v))

/** Accepts #abc, abc, #aabbcc or aabbcc. Returns #AABBCC, or null if it is not a colour. */
export function normaliseHex(text: string): string | null {
  const t = text.trim().replace(/^#/, '')
  if (/^[0-9a-f]{3}$/i.test(t)) return ('#' + [...t].map((c) => c + c).join('')).toUpperCase()
  return /^[0-9a-f]{6}$/i.test(t) ? ('#' + t).toUpperCase() : null
}

export function hexToRgb(hex: string): RGB {
  const n = parseInt((normaliseHex(hex) ?? '#000000').slice(1), 16)
  return { r: n >> 16, g: (n >> 8) & 255, b: n & 255 }
}

export function rgbToHex({ r, g, b }: RGB): string {
  return '#' + [r, g, b].map((c) => Math.round(clamp(c, 0, 255)).toString(16).padStart(2, '0')).join('').toUpperCase()
}

export function rgbToHsv({ r, g, b }: RGB): HSV {
  const [R, G, B] = [r / 255, g / 255, b / 255]
  const max = Math.max(R, G, B), d = max - Math.min(R, G, B)
  let h = 0
  if (d) h = max === R ? ((G - B) / d) % 6 : max === G ? (B - R) / d + 2 : (R - G) / d + 4
  return { h: (h * 60 + 360) % 360, s: max ? (d / max) * 100 : 0, v: max * 100 }
}

export function hsvToRgb({ h, s, v }: HSV): RGB {
  const S = clamp(s, 0, 100) / 100, V = clamp(v, 0, 100) / 100
  const f = (n: number) => { const k = (n + (((h % 360) + 360) % 360) / 60) % 6; return V - V * S * Math.max(0, Math.min(k, 4 - k, 1)) }
  return { r: f(5) * 255, g: f(3) * 255, b: f(1) * 255 }
}

export const hexToHsv = (hex: string) => rgbToHsv(hexToRgb(hex))
export const hsvToHex = (hsv: HSV) => rgbToHex(hsvToRgb(hsv))

/** Black or white, whichever reads better on this colour. */
export function inkOn(hex: string): '#14110F' | '#FFFFFF' {
  const { r, g, b } = hexToRgb(hex)
  const lin = (c: number) => ((c /= 255) <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b) > 0.24 ? '#14110F' : '#FFFFFF'
}
