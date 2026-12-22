import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { useEffect, useState } from 'react'
import type { PerspectiveCamera } from 'three'
import { Stage } from './stage'
import { shownConfig, useApp } from './store'
import { bindGestures } from '../camera/gestures'

/** The stage, for code outside the canvas. Null until the canvas is up. */
export const stageRef: { current: Stage | null } = { current: null }
const waiting = new Set<(s: Stage) => void>()
export function onStage(fn: (s: Stage) => void) { if (stageRef.current) fn(stageRef.current); else { waiting.add(fn); return () => void waiting.delete(fn) } return () => {} }

function Director() {
  const { gl, scene, camera, invalidate, size } = useThree()
  const [stage, setStage] = useState<Stage | null>(null)
  useEffect(() => {
    const s = new Stage(gl, scene, camera as PerspectiveCamera, invalidate)
    stageRef.current = s; setStage(s)
    waiting.forEach((f) => f(s)); waiting.clear()
    ;(window as unknown as { aurelis: unknown }).aurelis = { stage: s, app: useApp } // for the browser tests and the console
    void Promise.all([s.load('exterior'), s.load('wheels')]).then(() => s.load('interior')).then(() => s.load('mechanical'))
    const unsub = useApp.subscribe((a, b) => {
      if (a.config !== b.config || a.preview !== b.preview) s.applyConfig(shownConfig(a))
      if (a.compare !== b.compare && !a.compare) s.applyConfig(shownConfig(a), true)
      if (a.quality !== b.quality && a.quality !== 'auto') s.setQuality(a.quality)
      if (a.viewNonce !== b.viewNonce) s.flyTo(a.view)
      if (a.mode !== b.mode && a.mode !== 'story') s.leaveStory()
      if (a.selected !== b.selected) { if (a.selected) s.finish(); s.reveal(a.selected); if (a.selected) s.focusPart(a.selected) }
      invalidate()
    })
    const off = bindGestures(gl.domElement.parentElement!, s)
    return () => { off(); unsub(); s.dispose(); stageRef.current = null }
  }, [gl, scene, camera, invalidate])
  useEffect(() => { stage?.resizeTo(size.width, size.height) }, [stage, size])
  useFrame((_, dt) => stage?.frame(dt), 1)
  return null
}

export function Viewer() {
  return (
    <Canvas frameloop="demand" shadows camera={{ fov: 28, near: 0.05, far: 160 }} gl={{ antialias: true, powerPreference: 'high-performance', stencil: false }}
      dpr={1} aria-label="3D model of the Mathur Aurelis" role="img">
      <Director />
    </Canvas>
  )
}
