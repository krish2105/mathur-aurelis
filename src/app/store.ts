import { create } from 'zustand'
import { FACTORY, PAINTABLE, parseConfig, sameConfig } from '../data/config'
import { FACTORY_PAINTS } from '../data/paints'
import type { CarConfig, Paint, PaintArea, PartFile } from '../data/types'

export type Mode = 'story' | 'configure' | 'explore'
export type Tab = 'paint' | 'finish' | 'twotone' | 'wheels' | 'calipers' | 'exterior' | 'interior' | 'seats' | 'trim' | 'stitching' | 'ambient' | 'summary'
export type ExplodeMode = 'complete' | 'exterior' | 'interior' | 'engine' | 'chassis'
export type StudioId = 'dark' | 'white' | 'grey' | 'champagne' | 'daylight' | 'golden' | 'night' | 'rain'
export type Quality = 'high' | 'balanced' | 'performance'
export type PaintTarget = 'whole' | PaintArea | 'panel'
export type Indicators = 'off' | 'left' | 'right' | 'hazard'
export interface SavedCar { id: string; name: string; date: string; config: CarConfig }
export interface Lights { head: boolean; brake: boolean; cabin: boolean; indicators: Indicators }
export interface Compare { a: CarConfig; aName: string; b: CarConfig; bName: string }

const KEY = 'mathur-aurelis'
const LIMIT = 60

interface Persisted { config: CarConfig; customPaints: Paint[]; saves: SavedCar[]; quality: Quality | 'auto'; studio: StudioId }
function restore(): Partial<Persisted> {
  try {
    const d = JSON.parse(localStorage.getItem(KEY) ?? 'null')
    if (!d) return {}
    const clean = (c: unknown) => parseConfig(c).config
    return {
      config: clean(d.config),
      customPaints: Array.isArray(d.customPaints) ? d.customPaints : [],
      saves: Array.isArray(d.saves) ? d.saves.map((s: SavedCar) => ({ ...s, config: clean(s.config) })) : [],
      quality: d.quality ?? 'auto', studio: d.studio ?? 'dark',
    }
  } catch { return {} } // private browsing or damaged data: start fresh
}

export interface State {
  config: CarConfig
  past: CarConfig[]
  future: CarConfig[]
  lastEdit: string
  customPaints: Paint[]
  saves: SavedCar[]
  mode: Mode
  tab: Tab
  storyIndex: number
  paintTarget: PaintTarget
  panelTarget: string | null
  preview: Paint | null
  selected: string | null
  hovered: string | null
  hidden: string[]
  solo: string | null
  panelOpen: boolean
  open: Record<string, number>
  steer: number
  spin: boolean
  lights: Lights
  explodeMode: ExplodeMode
  explode: number
  labels: boolean
  xray: boolean
  view: string
  viewNonce: number
  studio: StudioId
  lightTurn: number
  quality: Quality | 'auto'
  level: Quality
  compare: Compare | null
  loading: Partial<Record<PartFile, number>>
  ready: Partial<Record<PartFile, boolean>>
  error: string | null
  toast: string | null

  set: (patch: Partial<State>) => void
  edit: (key: string, fn: (c: CarConfig) => CarConfig) => void
  undo: () => void
  redo: () => void
  replace: (c: CarConfig) => void
  reset: () => void
  applyPaint: (paint: Paint, target?: PaintTarget) => void
  savePaint: (paint: Paint, replacing?: string) => void
  removePaint: (name: string) => void
  resetPalette: () => void
  saveCar: (name: string) => void
  removeCar: (id: string) => void
  toggleOpen: (id: string, value?: number) => void
  openAll: (value: number) => void
  go: (view: string) => void
  say: (text: string) => void
}

/** The same car with one paint changed. */
export function withPaint(c: CarConfig, paint: Paint, target: PaintTarget, panel: string | null): CarConfig {
  if (target === 'whole') return { ...c, paint: { body: paint, roof: null, mirrors: null, accent: null, panels: {} } }
  if (target === 'panel') return panel && PAINTABLE.includes(panel) ? { ...c, paint: { ...c.paint, panels: { ...c.paint.panels, [panel]: paint } } } : c
  return { ...c, paint: { ...c.paint, [target]: paint } }
}
/** What to draw: the saved choices plus the colour being tried in the editor. */
export const shownConfig = (s: State) => (s.preview ? withPaint(s.config, s.preview, s.paintTarget, s.panelTarget) : s.config)

/** The studio on screen. Bare dark metal needs a lighter room than the dark one, like an engineering drawing. */
export const shownStudio = (s: State): StudioId => (s.studio === 'dark' && s.mode !== 'story' && ['engine', 'chassis'].includes(s.explodeMode) ? 'grey' : s.studio)

const saved = restore() // {} when the browser keeps nothing, or refuses to
let toastTimer = 0

export const useApp = create<State>()((set, get) => ({
  config: saved.config ?? FACTORY,
  past: [], future: [], lastEdit: '',
  customPaints: saved.customPaints ?? [],
  saves: saved.saves ?? [],
  mode: 'story', tab: 'paint', storyIndex: 0,
  paintTarget: 'whole', panelTarget: null, preview: null,
  selected: null, hovered: null, hidden: [], solo: null, panelOpen: true,
  open: {}, steer: 0, spin: false,
  lights: { head: true, brake: false, cabin: false, indicators: 'off' },
  explodeMode: 'complete', explode: 0, labels: true, xray: false,
  view: 'front34', viewNonce: 0,
  studio: saved.studio ?? 'dark', lightTurn: 0,
  quality: saved.quality ?? 'auto', level: 'balanced',
  compare: null, loading: {}, ready: {}, error: null, toast: null,

  set: (patch) => set(patch),
  /** Every change to the car goes through here. Repeated edits with the same key become one undo step. */
  edit: (key, fn) => set((s) => {
    const config = fn(s.config)
    if (sameConfig(config, s.config)) return s
    const merge = key !== '' && key === s.lastEdit
    return { config, past: merge ? s.past : [...s.past, s.config].slice(-LIMIT), future: [], lastEdit: key }
  }),
  undo: () => set((s) => (s.past.length ? { config: s.past.at(-1)!, past: s.past.slice(0, -1), future: [s.config, ...s.future], lastEdit: '' } : s)),
  redo: () => set((s) => (s.future.length ? { config: s.future[0], future: s.future.slice(1), past: [...s.past, s.config], lastEdit: '' } : s)),
  replace: (c) => get().edit('', () => c),
  reset: () => { get().edit('', () => FACTORY); get().say('Factory specification restored') },

  applyPaint: (paint, target = get().paintTarget) => {
    const panel = get().panelTarget
    get().edit(`paint:${target}:${target === 'panel' ? panel : ''}:${paint.name}`, (c) => withPaint(c, paint, target, panel))
  },
  savePaint: (paint, replacing) => set((s) => {
    const rest = s.customPaints.filter((p) => p.name !== paint.name)
    const at = replacing ? s.customPaints.findIndex((p) => p.name === replacing) : -1
    if (at < 0) return { customPaints: [...rest, paint] }
    return { customPaints: s.customPaints.map((p, i) => (i === at ? paint : p)).filter((p, i) => i === at || p.name !== paint.name) }
  }),
  removePaint: (name) => set((s) => ({ customPaints: s.customPaints.filter((p) => p.name !== name) })),
  resetPalette: () => { set({ customPaints: [] }); get().say(`Palette reset to the ${FACTORY_PAINTS.length} factory paints`) },
  saveCar: (name) => {
    const car: SavedCar = { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), name: name.trim() || 'My Aurelis', date: new Date().toISOString(), config: get().config }
    set((s) => ({ saves: [car, ...s.saves] })); get().say(`Saved "${car.name}"`)
  },
  removeCar: (id) => set((s) => ({ saves: s.saves.filter((c) => c.id !== id) })),
  toggleOpen: (id, value) => set((s) => ({ open: { ...s.open, [id]: value ?? (s.open[id] ? 0 : 1) } })),
  openAll: (value) => set((s) => ({ open: { ...s.open, ...Object.fromEntries(OPENABLE.map((id) => [id, value])) } })),
  go: (view) => set((s) => ({ view, viewNonce: s.viewNonce + 1, selected: null })),
  say: (text) => { set({ toast: text }); clearTimeout(toastTimer); toastTimer = setTimeout(() => set({ toast: null }), 2600) as unknown as number },
}))

export const DOORS = ['door_front_left', 'door_front_right', 'door_rear_left', 'door_rear_right']
export const OPENABLE = [...DOORS, 'bonnet', 'boot_lid', 'sunroof']

let writeTimer = 0
useApp.subscribe((s, p) => {
  if (s.config === p.config && s.customPaints === p.customPaints && s.saves === p.saves && s.quality === p.quality && s.studio === p.studio) return
  clearTimeout(writeTimer)
  writeTimer = setTimeout(() => {
    const { config, customPaints, saves, quality, studio } = useApp.getState()
    try { localStorage.setItem(KEY, JSON.stringify({ config, customPaints, saves, quality, studio } satisfies Persisted)) } catch { /* storage is off */ }
  }, 250) as unknown as number
})
