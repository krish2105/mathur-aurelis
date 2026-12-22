import type { FinishId, Paint } from './types'

/** How each finish behaves in the shader. None of them is a plain colour with metalness turned up. */
export interface Finish {
  label: string
  note: string
  metal: number
  rough: number
  coat: number
  coatRough: number
  flake: number   // size of the sparkle
  flop: number    // how much the colour darkens as the panel turns away
  pearl: number   // strength of the colour that appears at an angle
  shift: number   // colour travel for special-effect paint
}

export const FINISHES: Record<FinishId, Finish> = {
  solid: { label: 'Solid', note: 'Even colour under a deep clear coat.', metal: 0, rough: 0.55, coat: 1, coatRough: 0.015, flake: 0, flop: 0, pearl: 0, shift: 0 },
  metallic: { label: 'Metallic', note: 'Aluminium flakes brighten the faces and darken the edges.', metal: 0.5, rough: 0.4, coat: 1, coatRough: 0.02, flake: 0.55, flop: 0.42, pearl: 0, shift: 0 },
  pearl: { label: 'Pearl', note: 'Mica gives a soft second colour at an angle.', metal: 0.16, rough: 0.42, coat: 1, coatRough: 0.018, flake: 0.22, flop: 0.14, pearl: 0.45, shift: 0 },
  tricoat: { label: 'Tri-coat pearl', note: 'Base, mica and clear layers. The colour glows from below.', metal: 0.08, rough: 0.38, coat: 1, coatRough: 0.012, flake: 0.16, flop: 0.07, pearl: 0.75, shift: 0 },
  satin: { label: 'Satin', note: 'A silky clear coat that softens reflections.', metal: 0.34, rough: 0.46, coat: 0.65, coatRough: 0.4, flake: 0.1, flop: 0.25, pearl: 0, shift: 0 },
  matte: { label: 'Matte', note: 'No mirror reflections, only shape and shade.', metal: 0.04, rough: 0.78, coat: 0, coatRough: 0.6, flake: 0, flop: 0.1, pearl: 0, shift: 0 },
  effect: { label: 'Special-effect metallic', note: 'Coarse flakes with a colour that travels as you move.', metal: 0.62, rough: 0.34, coat: 1, coatRough: 0.015, flake: 1, flop: 0.3, pearl: 0.3, shift: 0.16 },
  bespoke: { label: 'Bespoke colour', note: 'Your own mix. Set flake, gloss and pearl by hand.', metal: 0.3, rough: 0.4, coat: 1, coatRough: 0.02, flake: 0.4, flop: 0.25, pearl: 0.4, shift: 0 },
}
export const FINISH_IDS = Object.keys(FINISHES) as FinishId[]

export const FACTORY_PAINTS: Paint[] = [
  { name: 'Arctic Pearl White', hex: '#E8E9E7', finish: 'tricoat' },
  { name: 'Glacier White', hex: '#F2F3F0', finish: 'solid' },
  { name: 'Obsidian Black', hex: '#101114', finish: 'metallic' },
  { name: 'Midnight Onyx', hex: '#17191D', finish: 'pearl' },
  { name: 'Platinum Silver', hex: '#A9ADB0', finish: 'metallic' },
  { name: 'Graphite Grey', hex: '#484D52', finish: 'metallic' },
  { name: 'Champagne Silver', hex: '#B5A58A', finish: 'metallic' },
  { name: 'Midnight Sapphire', hex: '#132947', finish: 'metallic' },
  { name: 'Imperial Navy', hex: '#10213B', finish: 'pearl' },
  { name: 'Emerald Green', hex: '#123B32', finish: 'metallic' },
  { name: 'British Green', hex: '#183C32', finish: 'metallic' },
  { name: 'Garnet Burgundy', hex: '#4C1726', finish: 'pearl' },
  { name: 'Imperial Ruby', hex: '#6C1724', finish: 'metallic' },
  { name: 'Copper Bronze', hex: '#8A5C3D', finish: 'metallic' },
  { name: 'Titanium Grey', hex: '#64686B', finish: 'satin' },
  { name: 'Frozen Silver', hex: '#B7BABD', finish: 'satin' },
  { name: 'Velvet Black', hex: '#202124', finish: 'matte' },
  { name: 'Ceramic White', hex: '#E4E3DE', finish: 'matte' },
]
export const FACTORY_WHITE = FACTORY_PAINTS[0]
