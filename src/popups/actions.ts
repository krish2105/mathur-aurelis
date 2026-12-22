import { DOORS, useApp, type Tab } from '../app/store'
import { PAINTABLE } from '../data/config'
import { PART, PARTS } from '../data/parts'

export interface Action { label: string; run: () => void; main?: boolean }
const s = () => useApp.getState()
const tab = (t: Tab) => s().set({ mode: 'configure', tab: t, selected: null, panelOpen: true })
export const ENGINE_COVERS = PARTS.filter((p) => /^(engine_cover|cam_cover|intake_manifold|timing_cover|airbox|cylinder_head)/.test(p.id)).map((p) => p.id)

export function inspectEngine() {
  s().set({ mode: 'explore', selected: null, solo: null, explodeMode: 'complete', explode: 0, xray: false, panelOpen: true })
  s().toggleOpen('bonnet', 1); s().go('engine')
}

const VERB: Record<string, [string, string]> = { sunroof: ['Open the roof', 'Close the roof'], sunroof_shade: ['Open the shade', 'Close the shade'], front_armrest: ['Lift the armrest', 'Lower the armrest'], rear_armrest: ['Fold the armrest away', 'Fold the armrest down'] }

/** What you can do with a part, beyond reading about it. */
export function actionsFor(id: string): Action[] {
  const st = s(), part = PART.get(id)!, out: Action[] = []
  // a door, or something carried by one
  const mover = part.motion && part.motion.kind !== 'spin' ? part : part.parent && PART.get(part.parent)?.motion?.kind === 'hinge' ? PART.get(part.parent)! : null
  if (mover) {
    const open = !!st.open[mover.id], mirror = mover.id.startsWith('mirror_')
    const [o, c] = VERB[mover.id] ?? (mirror ? ['Fold the mirror', 'Unfold the mirror'] : [`Open the ${mover.name.toLowerCase()}`, `Close the ${mover.name.toLowerCase()}`])
    out.push({ label: open ? c : o, run: () => s().toggleOpen(mover.id), main: true })
    if (mover.id.startsWith('door_')) { const all = DOORS.every((d) => st.open[d]); out.push({ label: all ? 'Close all doors' : 'Open all doors', run: () => DOORS.forEach((d) => s().toggleOpen(d, all ? 0 : 1)) }) }
  }
  const L = st.lights, light = (p: Partial<typeof L>) => s().set({ lights: { ...s().lights, ...p } })
  if (id.startsWith('headlamp') || id.startsWith('tail_lamp')) {
    const side = id.endsWith('left') ? 'left' : 'right'
    out.push({ label: L.head ? 'Turn the lights off' : 'Turn the lights on', run: () => light({ head: !L.head }), main: true }, { label: L.indicators === side ? `Stop the ${side} indicator` : `Signal ${side}`, run: () => light({ indicators: L.indicators === side ? 'off' : side }) })
  }
  if (id.startsWith('tail_lamp') || id === 'brake_light_high') out.push({ label: L.brake ? 'Release the brake' : 'Press the brake', run: () => light({ brake: !L.brake }), main: id === 'brake_light_high' })
  if (/^(wheel|tyre|brake_disc)_/.test(id)) out.push({ label: 'Change the wheels', run: () => tab('wheels'), main: true }, { label: st.spin ? 'Stop the wheels' : 'Spin the wheels', run: () => s().set({ spin: !st.spin }) })
  if (id.startsWith('brake_caliper')) out.push({ label: 'Change the caliper colour', run: () => tab('calipers'), main: true })
  if (id === 'steering_wheel') out.push({ label: st.steer ? 'Straighten the wheels' : 'Turn the wheels', run: () => s().set({ steer: st.steer ? 0 : 1 }), main: true })
  if (/ambient/.test(id)) out.push({ label: 'Change the ambient light', run: () => tab('ambient'), main: true })
  if (/cabin_lamps|footwell/.test(id)) out.push({ label: L.cabin ? 'Turn the cabin lamps off' : 'Turn the cabin lamps on', run: () => light({ cabin: !L.cabin }), main: true })
  if (part.materials.some((m) => m.startsWith('leather_seat'))) out.push({ label: 'Change the leather', run: () => tab('seats') })
  if (part.materials.includes('wood')) out.push({ label: 'Change the trim', run: () => tab('trim') })
  if (part.materials.some((m) => /leather_(dash|door|wheel)|carpet|headliner/.test(m))) out.push({ label: 'Change the colours', run: () => tab('interior') })
  if (PAINTABLE.includes(id)) out.push({ label: 'Paint this panel', run: () => { s().set({ paintTarget: 'panel', panelTarget: id }); tab('paint') } })
  if (['grille_frame', 'grille'].includes(id)) out.push({ label: 'Change the brightwork', run: () => tab('exterior') })
  if (part.group === 'engine' && !st.open.bonnet) out.push({ label: 'Open the bonnet', run: inspectEngine })
  return out
}
