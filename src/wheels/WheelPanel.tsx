import { useApp } from '../app/store'
import { SwatchGrid, Toggle, Slider } from '../components/ui'
import { BRIGHTWORK, CALIPERS, WHEELS, WHEEL_FINISHES } from '../data/options'

export function WheelPanel() {
  const s = useApp(), w = s.config.wheels
  return (
    <>
      <div className="block"><h3>Design</h3>
        <div className="cards">{WHEELS.map((x) => (
          <button key={x.id} type="button" aria-pressed={x.id === w.design} data-wheel={x.id} onClick={() => s.edit('', (c) => ({ ...c, wheels: { ...c.wheels, design: x.id } }))}>
            <img src={`./images/${x.id}.webp`} alt="" width="240" height="240" loading="lazy" /><span>{x.label}<small>{x.size}</small></span>
          </button>))}</div>
      </div>
      <SwatchGrid label="Wheel finish" items={WHEEL_FINISHES} value={w.finish} onChange={(finish) => s.edit('', (c) => ({ ...c, wheels: { ...c.wheels, finish } }))} />
      <div className="block">
        <Toggle label="Spin the wheels" on={s.spin} onChange={(spin) => s.set({ spin })} />
        <Slider label="Steering" min={-1} max={1} value={s.steer} show={`${Math.abs(Math.round(s.steer * 30))}° ${s.steer > 0.01 ? 'left' : s.steer < -0.01 ? 'right' : ''}`} onChange={(steer) => s.set({ steer: Math.abs(steer) < 0.04 ? 0 : steer })} />
      </div>
    </>
  )
}
export function CaliperPanel() {
  const s = useApp()
  return <SwatchGrid label="Brake calipers" items={CALIPERS} value={s.config.caliper} onChange={(caliper) => s.edit('', (c) => ({ ...c, caliper }))} />
}
export function DetailPanel() {
  const s = useApp()
  return (
    <>
      <SwatchGrid label="Brightwork" items={BRIGHTWORK} value={s.config.brightwork} onChange={(brightwork) => s.edit('', (c) => ({ ...c, brightwork }))} />
      <p className="hint">Changes the grille, window surrounds, sill strips and exhaust outlets together.</p>
      <div className="block"><h3>Lamps</h3>
        <Toggle label="Headlights and tail lights" on={s.lights.head} onChange={(head) => s.set({ lights: { ...s.lights, head } })} />
        <Toggle label="Hazard lights" on={s.lights.indicators === 'hazard'} onChange={(on) => s.set({ lights: { ...s.lights, indicators: on ? 'hazard' : 'off' } })} />
      </div>
    </>
  )
}
