import { useState } from 'react'
import { Wordmark } from '../brand/Wordmark'
import { Button, Dialog, Segmented, Toggle } from '../components/ui'
import { leaveTo } from '../scroll-experience/Story'
import { onStage, stageRef } from './Viewer'
import { useApp, type Mode, type Quality } from './store'
import { useEffect } from 'react'

const MODES: { id: Mode; label: string }[] = [{ id: 'story', label: 'Story' }, { id: 'configure', label: 'Configure' }, { id: 'explore', label: 'Explore' }]
export function setMode(mode: Mode) {
  const s = useApp.getState()
  if (mode === s.mode) return
  const clean = { selected: null, hovered: null, solo: null, compare: null, spin: false, preview: null }
  if (mode === 'story') { s.set({ ...clean, mode, hidden: [], xray: false, explode: 0, explodeMode: 'complete', open: {}, steer: 0 }); return }
  const whole = { explode: 0, explodeMode: 'complete' as const, xray: false, hidden: [] as string[] } // paint and trim are chosen on a complete car
  if (s.mode === 'story') leaveTo({ ...clean, mode, ...(mode === 'configure' ? whole : {}) }, () => {
    const now = useApp.getState()
    if (now.explode > 0) stageRef.current?.frameMode('complete', now.explode); else now.go('front34')
  })
  else s.set({ ...clean, mode, ...(mode === 'configure' ? whole : {}) })
}

export function Header() {
  const mode = useApp((s) => s.mode), [settings, setSettings] = useState(false)
  return (
    <header className="top">
      <button type="button" className="logo" aria-label="Mathur, back to the start" onClick={() => { useApp.getState().set({ storyIndex: 0 }); setMode('story'); document.querySelector('.scroller')?.scrollTo({ top: 0 }) }}><Wordmark height={17} /></button>
      <nav aria-label="Main">{MODES.map((m) => <button key={m.id} type="button" aria-current={mode === m.id ? 'page' : undefined} onClick={() => setMode(m.id)}>{m.label}</button>)}</nav>
      <Button kind="quiet" icon="gear" title="Settings" onClick={() => setSettings(true)} />
      {settings && <Settings onClose={() => setSettings(false)} />}
    </header>
  )
}

function Settings({ onClose }: { onClose: () => void }) {
  const s = useApp(), [live, setLive] = useState(stageRef.current?.report()), [show, setShow] = useState(false)
  useEffect(() => { const id = setInterval(() => setLive(stageRef.current?.report()), 500), off = onStage(() => {}); return () => { clearInterval(id); off() } }, [])
  return (
    <Dialog title="Settings" onClose={onClose}>
      <h3>Picture quality</h3>
      <Segmented<Quality | 'auto'> label="Picture quality" value={s.quality} onChange={(quality) => s.set({ quality })} options={[{ id: 'auto', label: 'Automatic' }, { id: 'high', label: 'High' }, { id: 'balanced', label: 'Balanced' }, { id: 'performance', label: 'Performance' }]} />
      <p className="hint">{s.quality === 'auto' ? `Now running at ${s.level}. Quality drops by itself if movement is not smooth.` : { high: 'Sharp reflections, soft shadows and paint flakes.', balanced: 'Smaller reflections and shadows.', performance: 'Lighter 3D models, no reflections or shadows.' }[s.quality]}</p>
      <Toggle label="Show drawing details" on={show} onChange={setShow} />
      {show && live && <dl className="facts"><div><dt>Triangles drawn</dt><dd>{live.triangles.toLocaleString('en')}</dd></div><div><dt>Draw calls</dt><dd>{live.calls}</dd></div><div><dt>Resolution</dt><dd>{live.dpr}x</dd></div><div><dt>Parts in view</dt><dd>{live.parts}</dd></div><div><dt>Frames per second while moving</dt><dd>{live.fps || 'Turn the car to measure'}</dd></div></dl>}
      <h3>About</h3>
      <p>Mathur Aurelis is an original, fictional concept car. All engineering figures are concept values and none are certified.</p>
      <p className="hint">Daylight, dusk and city surroundings and the wood and leather textures come from Poly Haven, released under CC0.</p>
    </Dialog>
  )
}
