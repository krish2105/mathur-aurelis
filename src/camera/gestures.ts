import type { Stage } from '../app/stage'
import { useApp } from '../app/store'
import { PAINTABLE } from '../data/config'

const FEEL = 6 // pixels a finger may slip and still count as a tap

/** Drag to turn, pinch or wheel to zoom, two fingers or right button to move, tap to select. */
export function bindGestures(el: HTMLElement, stage: Stage): () => void {
  const pointers = new Map<number, { x: number; y: number }>()
  let start = { x: 0, y: 0, t: 0 }, moved = false, pinch = 0, hover = 0
  const story = () => useApp.getState().mode === 'story'
  const mid = () => { const p = [...pointers.values()]; return { x: (p[0].x + p[1].x) / 2, y: (p[0].y + p[1].y) / 2, d: Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y) } }
  let last = { x: 0, y: 0 }

  const down = (e: PointerEvent) => {
    if ((e.target as HTMLElement).closest('button, a, input')) return
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY })
    if (!story()) try { el.setPointerCapture(e.pointerId) } catch { /* the pointer already left */ }
    if (pointers.size === 1) { start = { x: e.clientX, y: e.clientY, t: performance.now() }; moved = false }
    else if (pointers.size === 2) { const m = mid(); pinch = m.d; last = m; moved = true }
  }
  const move = (e: PointerEvent) => {
    const p = pointers.get(e.pointerId)
    if (!p) { if (e.pointerType === 'mouse' && !story()) hoverAt(e.clientX, e.clientY); return }
    const dx = e.clientX - p.x, dy = e.clientY - p.y
    p.x = e.clientX; p.y = e.clientY
    if (!moved && Math.hypot(e.clientX - start.x, e.clientY - start.y) > FEEL) { moved = true; el.dataset.dragging = 'true' }
    if (!moved) return
    if (story()) stage.cam.dragStory(dx), stage.nudgeStory()
    else if (pointers.size === 2) { const m = mid(); if (pinch) stage.cam.zoom(pinch / Math.max(20, m.d)); stage.cam.pan(m.x - last.x, m.y - last.y); pinch = m.d; last = m }
    else if (e.buttons & 2 || e.shiftKey) stage.cam.pan(dx, dy)
    else stage.cam.drag(dx, dy)
    stage.invalidate()
  }
  const up = (e: PointerEvent) => {
    if (!pointers.delete(e.pointerId)) return
    if (pointers.size === 1) { pinch = 0; return }
    delete el.dataset.dragging
    if (!moved && e.type === 'pointerup' && performance.now() - start.t < 600) tap(e.clientX, e.clientY)
  }
  const tap = (x: number, y: number) => {
    const s = useApp.getState()
    if (s.mode === 'story' || s.compare || stage.assembling) return
    const hit = stage.pickAt(x, y)
    if (!hit) { s.set({ selected: null }); return }
    if (s.mode === 'configure' && s.paintTarget === 'panel' && ['paint', 'finish'].includes(s.tab)) {
      if (PAINTABLE.includes(hit.id)) s.set({ panelTarget: hit.id }); else s.say('That part is not painted')
      return
    }
    if (s.mode === 'configure') s.set({ mode: 'explore', selected: hit.id, hovered: null, panelOpen: true })
    else s.set({ selected: hit.id === s.selected ? null : hit.id, hovered: null, panelOpen: true })
  }
  const hoverAt = (x: number, y: number) => {
    cancelAnimationFrame(hover)
    hover = requestAnimationFrame(() => {
      const s = useApp.getState()
      if (s.mode !== 'explore' || s.compare || stage.assembling) return
      const id = stage.pickAt(x, y)?.id ?? null
      if (id !== s.hovered) s.set({ hovered: id })
    })
  }
  const leave = () => { if (useApp.getState().hovered) useApp.getState().set({ hovered: null }) }
  const wheel = (e: WheelEvent) => {
    if (story()) return // the page scrolls instead
    e.preventDefault(); stage.cam.zoom(Math.exp(Math.max(-60, Math.min(60, e.deltaY)) * (e.ctrlKey ? 0.012 : 0.0022))); stage.invalidate()
  }
  const menu = (e: Event) => e.preventDefault()
  el.addEventListener('pointerdown', down); el.addEventListener('pointermove', move); el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up)
  el.addEventListener('pointerleave', leave); el.addEventListener('wheel', wheel, { passive: false }); el.addEventListener('contextmenu', menu)
  return () => {
    el.removeEventListener('pointerdown', down); el.removeEventListener('pointermove', move); el.removeEventListener('pointerup', up); el.removeEventListener('pointercancel', up)
    el.removeEventListener('pointerleave', leave); el.removeEventListener('wheel', wheel); el.removeEventListener('contextmenu', menu)
  }
}
