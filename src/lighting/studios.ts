import type { StudioId } from '../app/store'

/** A soft light panel: centre, what it points at, width, height, brightness, colour. Metres, car at the origin. */
export interface Panel { at: [number, number, number]; to?: [number, number, number]; w: number; h: number; power: number; color?: string; soft?: number }
export interface Studio {
  id: StudioId
  label: string
  wall: string; ceiling: string; floor: string
  hdr?: string
  skyPower?: number       // brightness of those surroundings
  grade?: [number, number, number, number] // colour strength, then red, green and blue balance of the light on the car
  sky?: number            // blur of the photographic surroundings, 0 to 1
  panels: Panel[]
  ambient: string; ambientPower: number
  fill: number            // how much of the wall colour lights the car
  env: number             // strength of reflections and soft light
  exposure: number
  key: { color: string; power: number; from: [number, number, number] }
  mirror: number          // how strongly the floor reflects the car
  polish: number          // 0 soft reflection, 1 sharp
  contact: number         // darkness of the shadow under the car
  wet?: boolean
  dark: boolean           // is the surrounding dark, so text over it must be light
}

// One wide softbox above, a tall one to each side, and a soft strip low down that draws the shoulder line.
const overhead = (power: number, color = '#ffffff'): Panel[] => [
  { at: [0.2, 5.0, 0], w: 8.6, h: 2.1, power, color, soft: 0.35 },
  { at: [0.8, 3.3, -5.6], to: [0, 1.0, 0], w: 9.5, h: 0.9, power: power * 0.8, color, soft: 0.6 },
  { at: [-0.8, 3.3, 5.6], to: [0, 1.0, 0], w: 9.5, h: 0.9, power: power * 0.55, color, soft: 0.6 },
  // dim grey cards at wheel height: metal and tyres need something to reflect
  { at: [0, 1.5, -7.6], to: [0, 1.5, 0], w: 16, h: 3.4, power: power * 0.1, color, soft: 0.7 },
  { at: [0, 1.5, 7.6], to: [0, 1.5, 0], w: 16, h: 3.4, power: power * 0.08, color, soft: 0.7 },
  { at: [0, 1.35, -6.4], to: [0, 1.0, 0], w: 12, h: 0.8, power: power * 0.2, color, soft: 1 },
  { at: [0, 1.35, 6.4], to: [0, 1.0, 0], w: 12, h: 0.8, power: power * 0.14, color, soft: 1 },
]
const ends = (front: number, rear: number, color = '#ffffff'): Panel[] => [
  { at: [7.4, 2.5, -2.6], to: [0, 0.8, 0], w: 2.6, h: 2.0, power: front, color, soft: 0.6 },
  { at: [-7.4, 2.5, 2.4], to: [0, 0.8, 0], w: 3.4, h: 1.6, power: rear, color, soft: 0.6 },
]

export const STUDIOS: Studio[] = [
  { id: 'dark', label: 'Dark luxury', wall: '#766658', ceiling: '#14100d', floor: '#2a221d', panels: [...overhead(13, '#fffdf9'), ...ends(5, 4.4, '#fff8ef')], ambient: '#8c7a68', ambientPower: 0.06, fill: 0.16, env: 1, exposure: 1, key: { color: '#fffaf4', power: 1, from: [2.5, 7, -3.5] }, mirror: 0.62, polish: 0.5, contact: 0.96, dark: true },
  { id: 'white', label: 'White minimal', wall: '#e9e9e7', ceiling: '#f4f4f2', floor: '#dededb', panels: [...overhead(5), ...ends(2.4, 2.4)], ambient: '#ffffff', ambientPower: 0.3, fill: 0.42, env: 0.92, exposure: 0.94, key: { color: '#ffffff', power: 0.9, from: [2.5, 7, -3.5] }, mirror: 0.16, polish: 0.5, contact: 0.8, dark: false },
  { id: 'grey', label: 'Grey photographic', wall: '#9da2a6', ceiling: '#54585c', floor: '#6d7175', panels: [...overhead(9), ...ends(4, 4)], ambient: '#b4bac0', ambientPower: 0.12, fill: 0.3, env: 1, exposure: 0.98, key: { color: '#ffffff', power: 1.1, from: [2.5, 7, -3.5] }, mirror: 0.25, polish: 0.35, contact: 0.9, dark: false },
  { id: 'champagne', label: 'Warm champagne', wall: '#d9bf98', ceiling: '#7a6246', floor: '#8d7252', panels: [...overhead(9.5, '#fff6e8'), ...ends(4, 4, '#fff0da')], ambient: '#dcc19a', ambientPower: 0.12, fill: 0.26, env: 1, exposure: 0.98, key: { color: '#ffe8c4', power: 1.2, from: [2.5, 7, -3.5] }, mirror: 0.34, polish: 0.45, contact: 0.9, dark: false },
  { id: 'daylight', label: 'Daylight', hdr: 'daylight', sky: 0.12, wall: '#c9d3da', ceiling: '#7ea2c6', floor: '#8f8c86', panels: [], ambient: '#cfe0f0', ambientPower: 0, fill: 0, env: 0.85, exposure: 0.72, key: { color: '#fff6e6', power: 2.6, from: [4, 7, -4.5] }, mirror: 0.05, polish: 0.1, contact: 0.95, dark: false },
  { id: 'golden', label: 'Golden hour', hdr: 'golden-hour', sky: 0.14, skyPower: 0.95, grade: [0.4, 1.1, 1.0, 0.82], wall: '#d9a87a', ceiling: '#5b6480', floor: '#5d4c40', panels: [], ambient: '#ffcf9d', ambientPower: 0, fill: 0, env: 1.25, exposure: 1.05, key: { color: '#ffc793', power: 2.2, from: [6.5, 2.6, -4.5] }, mirror: 0.16, polish: 0.2, contact: 0.9, dark: true },
  { id: 'night', label: 'Night city', hdr: 'night-city', sky: 0.12, skyPower: 0.34, grade: [0.3, 0.94, 0.98, 1.1], wall: '#2a2d3a', ceiling: '#0c0e16', floor: '#15161b', panels: overhead(2.2, '#dfe8ff'), ambient: '#6d7ba8', ambientPower: 0.1, fill: 0.2, env: 1.2, exposure: 1.05, key: { color: '#c9d6ff', power: 0.5, from: [2.5, 7, -3.5] }, mirror: 0.6, polish: 0.55, contact: 0.9, dark: true },
  { id: 'rain', label: 'Rain', wall: '#4d5a66', ceiling: '#10151a', floor: '#11161a', panels: [...overhead(10, '#eef5ff'), ...ends(5, 5, '#ffe3c2')], ambient: '#7e93a6', ambientPower: 0.08, fill: 0.2, env: 1, exposure: 1, key: { color: '#e2eeff', power: 0.8, from: [2.5, 7, -3.5] }, mirror: 0.95, polish: 0.8, contact: 0.85, wet: true, dark: true },
]
export const studioOf = (id: StudioId) => STUDIOS.find((s) => s.id === id) ?? STUDIOS[0]
