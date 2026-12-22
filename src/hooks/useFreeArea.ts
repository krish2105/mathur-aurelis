import { useEffect, useRef, type RefObject } from 'react'
import { onStage, stageRef } from '../app/Viewer'

/** Tell the camera which part of the window is covered by panels. */
export function useFreeArea(right: RefObject<HTMLElement | null>, deps: unknown[]) {
  const last = useRef('')
  useEffect(() => {
    const measure = () => {
      const s = stageRef.current; if (!s) return
      const el = s.gl.domElement, w = el.clientWidth, h = el.clientHeight, p = right.current?.getBoundingClientRect()
      const sheet = p && p.width > w * 0.7
      const r = p && !sheet ? Math.max(0, w - p.left) : 0, b = p && sheet ? Math.max(0, h - p.top) : 0
      const key = [w, h, Math.round(r), Math.round(b)].join()
      if (key === last.current) return
      last.current = key; s.cam.layout(w, h, r, Math.min(b, h * 0.62)); s.invalidate()
    }
    const off = onStage(measure), ro = new ResizeObserver(measure)
    ro.observe(document.documentElement); if (right.current) ro.observe(right.current)
    addEventListener('resize', measure); const id = setInterval(measure, 400)
    return () => { off(); ro.disconnect(); removeEventListener('resize', measure); clearInterval(id) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
}
