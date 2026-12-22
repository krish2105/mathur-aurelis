import { stageRef } from '../app/Viewer'
import { useApp, type ExplodeMode } from '../app/store'
import { Button, Slider, Toggle } from '../components/ui'

export const MODES: { id: ExplodeMode; label: string }[] = [
  { id: 'complete', label: 'Whole car' }, { id: 'exterior', label: 'Exterior' }, { id: 'interior', label: 'Cabin' }, { id: 'engine', label: 'Engine' }, { id: 'chassis', label: 'Chassis' },
]
export function setExplode(mode: ExplodeMode, amount: number) {
  useApp.getState().set({ explodeMode: mode, explode: amount, selected: null, solo: null, xray: false })
  stageRef.current?.frameMode(mode, amount)
}
export function ExplodeControls() {
  const s = useApp()
  return (
    <div className="block">
      <h3>Take it apart</h3>
      <div className="segmented wrap" role="group" aria-label="Which parts to show">{MODES.map((m) => <button key={m.id} type="button" aria-pressed={s.explodeMode === m.id} onClick={() => setExplode(m.id, s.explode)}>{m.label}</button>)}</div>
      <Slider label="Distance between parts" value={s.explode} onChange={(explode) => s.set({ explode })} />
      <div className="row">
        <Button kind="primary" onClick={() => setExplode(s.explodeMode, s.explode > 0.5 ? 0 : 1)}>{s.explode > 0.5 ? 'Put together' : 'Take apart'}</Button>
        <Button onClick={() => void stageRef.current?.assemble()}>Watch it being built</Button>
        <Button icon="reset" onClick={() => { s.set({ hidden: [], xray: false, solo: null, explode: 0, explodeMode: 'complete' }); s.openAll(0); s.go('front34') }}>Reset</Button>
      </div>
      <Toggle label="Labels" on={s.labels} onChange={(labels) => s.set({ labels })} />
      <Toggle label="See through the body" on={s.xray} onChange={(xray) => s.set({ xray, explodeMode: 'complete' })} />
    </div>
  )
}
