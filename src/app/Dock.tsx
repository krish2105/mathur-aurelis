import { VIEWS } from '../camera/views'
import { Popover, Slider, Toggle } from '../components/ui'
import { STUDIOS, studioOf } from '../lighting/studios'
import { DOORS, useApp, type Indicators } from './store'

const PLACES = [['outside', 'Outside'], ['detail', 'Close up'], ['inside', 'Inside']] as const
const OPEN: { label: string; ids: string[] }[] = [
  { label: 'All doors', ids: DOORS }, { label: 'Front left door', ids: ['door_front_left'] }, { label: 'Front right door', ids: ['door_front_right'] }, { label: 'Rear left door', ids: ['door_rear_left'] }, { label: 'Rear right door', ids: ['door_rear_right'] },
  { label: 'Bonnet', ids: ['bonnet'] }, { label: 'Boot', ids: ['boot_lid'] }, { label: 'Glass roof', ids: ['sunroof', 'sunroof_shade'] }, { label: 'Fold the mirrors', ids: ['mirror_left', 'mirror_right'] }, { label: 'Fold the rear armrest', ids: ['rear_armrest'] },
]
/** Camera, openings, lamps and studio: always within reach at the bottom of the picture. */
export function Dock() {
  const s = useApp(), L = s.lights, light = (p: Partial<typeof L>) => s.set({ lights: { ...L, ...p } })
  return (
    <div className="dock" role="toolbar" aria-label="Car controls">
      <Popover label="View" icon="camera">{(close) => <div className="menu columns">{PLACES.map(([id, label]) => <div key={id}><h3>{label}</h3>{VIEWS.filter((v) => v.place === id).map((v) => <button key={v.id} type="button" aria-pressed={s.view === v.id} onClick={() => { s.go(v.id); if (v.id === 'engine') s.toggleOpen('bonnet', 1); if (v.id === 'boot') s.toggleOpen('boot_lid', 1); close() }}>{v.label}</button>)}</div>)}</div>}</Popover>
      <Popover label="Open" icon="door"><div className="menu">{OPEN.map((o) => <Toggle key={o.label} label={o.label} on={o.ids.every((i) => !!s.open[i])} onChange={(on) => o.ids.forEach((i) => s.toggleOpen(i, on ? 1 : 0))} />)}
        <button type="button" onClick={() => s.set({ open: {}, steer: 0 })}>Close everything</button></div></Popover>
      <Popover label="Lights" icon="light"><div className="menu">
        <Toggle label="Headlights and tail lights" on={L.head} onChange={(head) => light({ head })} />
        <Toggle label="Brake lights" on={L.brake} onChange={(brake) => light({ brake })} />
        {([['left', 'Left indicator'], ['right', 'Right indicator'], ['hazard', 'Hazard lights']] as [Indicators, string][]).map(([id, label]) => <Toggle key={id} label={label} on={L.indicators === id} onChange={(on) => light({ indicators: on ? id : 'off' })} />)}
        <Toggle label="Cabin lamps" on={L.cabin} onChange={(cabin) => light({ cabin })} /></div></Popover>
      <Popover label="Studio" icon="studio" value={studioOf(s.studio).label}><div className="menu">
        <div className="studios">{STUDIOS.map((x) => <button key={x.id} type="button" aria-pressed={s.studio === x.id} data-studio={x.id} onClick={() => s.set({ studio: x.id })}><i style={{ background: `linear-gradient(${x.ceiling}, ${x.wall} 58%, ${x.floor} 62%)` }} />{x.label}</button>)}</div>
        <Slider label="Turn the light" value={s.lightTurn} show={`${Math.round(s.lightTurn * 360)}°`} onChange={(lightTurn) => s.set({ lightTurn })} /></div></Popover>
    </div>
  )
}
