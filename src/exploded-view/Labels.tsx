import { useEffect, useRef } from 'react'
import { Vector3 } from 'three'
import { onStage } from '../app/Viewer'
import type { Stage } from '../app/stage'
import { useApp, type ExplodeMode } from '../app/store'
import { PART } from '../data/parts'

const SETS: Record<ExplodeMode, string[]> = {
  complete: ['bonnet', 'grille', 'headlamp_left', 'engine_cover', 'engine_block', 'wheel_front_left', 'door_front_left', 'roof', 'sunroof', 'dashboard', 'steering_wheel', 'front_seat_left', 'rear_seat_left', 'boot_lid', 'tail_lamp_left', 'windscreen', 'automatic_gearbox', 'transmission', 'brake_disc_front_left'],
  exterior: ['bonnet', 'grille', 'headlamp_left', 'bumper_front', 'fender_front_left', 'door_front_left', 'door_rear_left', 'mirror_left', 'windscreen', 'roof', 'sunroof', 'boot_lid', 'tail_lamp_left', 'bumper_rear', 'side_frame_left', 'diffuser'],
  interior: ['dashboard', 'steering_wheel', 'instrument_cluster', 'infotainment_display', 'centre_console', 'front_seat_left', 'front_seat_right', 'rear_seat_left', 'rear_seat_centre', 'rear_armrest', 'headliner', 'carpets', 'parcel_shelf', 'rear_screen_left', 'gear_selector'],
  engine: ['engine_cover', 'engine_block', 'crankshaft_and_pistons', 'cylinder_head_left', 'cam_cover_left', 'turbocharger_left', 'turbocharger_right', 'intake_manifold_left', 'timing_cover', 'belt_starter_generator', 'oil_pan', 'charge_cooler', 'automatic_gearbox', 'transmission'],
  chassis: [],
}
const MAX = 14

/** Names with leader lines, laid out in two columns like an engineering drawing. */
export function Labels() {
  const on = useApp((s) => s.labels && (s.explode > 0.35 || (s.mode === 'explore' && ['engine', 'chassis'].includes(s.explodeMode))) && !s.selected && !s.compare), story = useApp((s) => s.mode === 'story'), mode = useApp((s) => s.explodeMode)
  const root = useRef<HTMLDivElement>(null), svg = useRef<SVGSVGElement>(null)
  useEffect(() => {
    const el = root.current, lines = svg.current
    if (!on || story || !el || !lines) return
    let stage: Stage | null = null
    const v = new Vector3(), buttons = [...el.querySelectorAll('button')], paths = [...lines.querySelectorAll('g')]
    const place = () => {
      if (!stage) return
      const w = el.clientWidth, h = el.clientHeight, free = { l: 16, r: w - 16 }
      const panel = document.querySelector('.panel')?.getBoundingClientRect()
      const narrow = !!panel && panel.width > w * 0.7, bottom = panel && narrow ? panel.top - 70 : h - 96
      if (panel && !narrow) free.r = panel.left - 24
      const items = buttons.map((b, i) => {
        const box = stage!.rig.bounds(b.dataset.id!), node = stage!.rig.nodes.get(b.dataset.id!)
        const p = box ? stage!.project(box.getCenter(v)) : null
        return { b, g: paths[i], p, ok: !!node?.shown && !!p?.front && p.x > free.l && p.x < free.r && p.y > 70 && p.y < bottom }
      })
      const shown = items.filter((i) => i.ok).slice(0, narrow ? 7 : MAX), mid = (free.l + free.r) / 2
      for (const i of items) if (!shown.includes(i)) { i.b.hidden = true; i.g.style.display = 'none' }
      for (const side of ['l', 'r'] as const) {
        const list = shown.filter((i) => (i.p!.x < mid) === (side === 'l')).sort((a, b) => a.p!.y - b.p!.y), gap = narrow ? 29 : 32
        let y = side === 'l' && !narrow ? 124 : 84 // below the way back to the story
        list.forEach((i, k) => {
          const last = bottom - (list.length - 1 - k) * gap
          y = Math.min(Math.max(y, i.p!.y - 14), last)
          i.b.hidden = false; i.g.style.display = ''
          const bw = i.b.offsetWidth, x = side === 'l' ? free.l : free.r - bw
          i.b.style.transform = `translate(${x}px, ${y - 12}px)`
          const ax = side === 'l' ? x + bw + 6 : x - 6, bend = side === 'l' ? Math.min(ax + 28, i.p!.x) : Math.max(ax - 28, i.p!.x)
          i.g.firstElementChild!.setAttribute('d', `M${ax} ${y}L${bend} ${y}L${i.p!.x} ${i.p!.y}`)
          i.g.lastElementChild!.setAttribute('cx', String(i.p!.x)); i.g.lastElementChild!.setAttribute('cy', String(i.p!.y))
          y += gap
        })
      }
    }
    const off = onStage((s) => { stage = s; s.listeners.add(place); s.invalidate() })
    return () => { off(); stage?.listeners.delete(place) }
  }, [on, story, mode])
  if (!on || story) return null
  const ids = (SETS[mode].length ? SETS[mode] : [...PART.values()].filter((p) => ['chassis', 'suspension', 'electrical', 'brakes'].includes(p.group) && p.selectable && !p.id.endsWith('_right')).sort((a, b) => b.triangles - a.triangles).map((p) => p.id)).filter((id) => PART.has(id)).slice(0, 22)
  return (
    <div ref={root} className="labels">
      <svg ref={svg} aria-hidden="true">{ids.map((id) => <g key={id}><path /><circle r="3" /></g>)}</svg>
      {ids.map((id) => <button key={id} type="button" data-id={id} hidden onClick={() => useApp.getState().set({ selected: id, panelOpen: true })}>{PART.get(id)!.name}</button>)}
    </div>
  )
}
