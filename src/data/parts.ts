import raw from './components.json'
import type { Part, Vec3 } from './types'

/** Where the four wheels sit, in metres: +X is the front of the car, +Y up, -Z its left side. */
export const CORNERS = [
  { id: 'front_left', label: 'Front left', x: 1.6, z: -0.835, side: 1, front: true },
  { id: 'front_right', label: 'Front right', x: 1.6, z: 0.835, side: -1, front: true },
  { id: 'rear_left', label: 'Rear left', x: -1.6, z: -0.835, side: 1, front: false },
  { id: 'rear_right', label: 'Rear right', x: -1.6, z: 0.835, side: -1, front: false },
] as const
export const WHEEL_Y = 0.3735

const all = raw.components as unknown as Part[]
/** Wheel geometry as modelled once at the origin; the site places it at each corner. */
export const WHEEL_SOURCES = all.filter((p) => p.file === 'wheels')
const source = (id: string) => WHEEL_SOURCES.find((p) => p.id === id)!

const shift = (v: Vec3, x: number, z: number): Vec3 => [v[0] + x, v[1] + WHEEL_Y, v[2] + z]
const corner = (kind: 'wheel' | 'tyre' | 'brake_disc' | 'brake_caliper', name: string, from: string) =>
  CORNERS.map((c): Part => {
    const s = source(from)
    const out = c.side // wheels move away from the car when it comes apart
    const reach = { wheel: 0.95, tyre: 1.25, brake_disc: 0.6, brake_caliper: 0.6 }[kind]
    return {
      ...s, id: `${kind}_${c.id}`, name: `${c.label} ${name}`, pivot: [c.x, WHEEL_Y, c.z],
      min: shift(s.min, c.x, c.z), max: shift(s.max, c.x, c.z),
      explode: [kind === 'brake_caliper' ? (c.front ? 0.1 : -0.1) : 0, kind === 'brake_caliper' ? 0.45 : 0, -reach * out], parent: null,
    }
  })

export const WHEEL_PARTS: Part[] = [
  ...corner('wheel', 'wheel', 'wheel_precision_20'), ...corner('tyre', 'tyre', 'tyre_precision_20'),
  ...corner('brake_disc', 'brake disc', 'brake_disc'), ...corner('brake_caliper', 'brake caliper', 'brake_caliper'),
]
export const PARTS: Part[] = [...all.filter((p) => p.file !== 'wheels'), ...WHEEL_PARTS]
export const PART = new Map(PARTS.map((p) => [p.id, p]))
export const SELECTABLE = PARTS.filter((p) => p.selectable)
export const GROUPS = raw.groups as Record<string, string>
export const GROUP_IDS = Object.keys(GROUPS).filter((g) => SELECTABLE.some((p) => p.group === g))

/** Which wheel model a corner part shows right now. */
export function wheelSource(part: Part, design: string): Part {
  if (part.id.startsWith('wheel_')) return source(design)
  if (part.id.startsWith('tyre_')) return source(design.replace('wheel_', 'tyre_'))
  return part
}

const text = (p: Part) => `${p.name} ${GROUPS[p.group]} ${p.id.replaceAll('_', ' ')}`.toLowerCase()
const index = SELECTABLE.map((p) => ({ p, name: p.name.toLowerCase(), text: text(p) }))

/** Name matches first, then group and id matches. Every word must appear. */
export function searchParts(query: string): Part[] {
  const words = query.toLowerCase().trim().split(/\s+/).filter(Boolean)
  if (!words.length) return []
  return index
    .filter((e) => words.every((w) => e.text.includes(w)))
    .sort((a, b) => Number(words.every((w) => b.name.includes(w))) - Number(words.every((w) => a.name.includes(w))) || a.name.localeCompare(b.name))
    .map((e) => e.p)
}
