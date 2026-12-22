import type { CSSProperties } from 'react'
import { useApp } from '../app/store'
import { Button, Slider, SwatchGrid, Toggle } from '../components/ui'
import { AMBIENTS, CARPETS, HEADLINERS, LEATHERS, STITCHES, TRIMS, find } from '../data/options'
import type { CarConfig } from '../data/types'

type Interior = CarConfig['interior']
const useInterior = () => { const s = useApp(); return { s, i: s.config.interior, put: (p: Partial<Interior>, key = '') => s.edit(key, (c) => ({ ...c, interior: { ...c.interior, ...p } })) } }

const MOODS: { label: string; set: Interior }[] = [
  { label: 'Ivory and espresso', set: { seat: 'ivory', seatSecondary: 'espresso', dash: 'espresso', door: 'ivory', steering: 'espresso', trim: 'walnut-open', carpet: 'espresso', headliner: 'ivory', stitch: 'champagne' } },
  { label: 'Obsidian evening', set: { seat: 'obsidian', seatSecondary: 'obsidian', dash: 'obsidian', door: 'obsidian', steering: 'obsidian', trim: 'piano', carpet: 'black', headliner: 'black', stitch: 'champagne' } },
  { label: 'Saddle and navy', set: { seat: 'saddle', seatSecondary: 'navy', dash: 'navy', door: 'saddle', steering: 'navy', trim: 'oak', carpet: 'navy', headliner: 'ivory', stitch: 'ivory' } },
  { label: 'Burgundy salon', set: { seat: 'burgundy', seatSecondary: 'burgundy', dash: 'obsidian', door: 'burgundy', steering: 'obsidian', trim: 'walnut-dark', carpet: 'black', headliner: 'sand', stitch: 'champagne' } },
  { label: 'Champagne light', set: { seat: 'champagne', seatSecondary: 'ivory', dash: 'slate', door: 'champagne', steering: 'slate', trim: 'champagne-metal', carpet: 'cream', headliner: 'ivory', stitch: 'ivory' } },
]
export function InteriorPanel() {
  const { i, put } = useInterior()
  return (
    <>
      <div className="block"><h3>Ready-made cabins</h3>
        <div className="finishes">{MOODS.map((m) => (
          <button key={m.label} type="button" aria-pressed={JSON.stringify(m.set) === JSON.stringify(i)} onClick={() => put(m.set)}>
            <span className="mood">{[find(LEATHERS, m.set.seat).hex, find(LEATHERS, m.set.dash).hex, find(TRIMS, m.set.trim).hex].map((h, k) => <i key={k} style={{ background: h }} />)}</span><span>{m.label}</span>
          </button>))}</div>
      </div>
      <SwatchGrid label="Dashboard" items={LEATHERS} value={i.dash} onChange={(dash) => put({ dash })} />
      <SwatchGrid label="Door panels" items={LEATHERS} value={i.door} onChange={(door) => put({ door })} />
      <SwatchGrid label="Steering wheel" items={LEATHERS} value={i.steering} onChange={(steering) => put({ steering })} />
      <SwatchGrid label="Carpet" items={CARPETS} value={i.carpet} onChange={(carpet) => put({ carpet })} />
      <SwatchGrid label="Headliner" items={HEADLINERS} value={i.headliner} onChange={(headliner) => put({ headliner })} />
    </>
  )
}
export function SeatPanel() {
  const { i, put } = useInterior()
  return (
    <>
      <SwatchGrid label="Main leather" items={LEATHERS} value={i.seat} onChange={(seat) => put({ seat })} />
      <SwatchGrid label="Contrast leather" items={LEATHERS} value={i.seatSecondary} onChange={(seatSecondary) => put({ seatSecondary })} />
      <Button onClick={() => put({ seatSecondary: i.seat })}>Use one leather throughout</Button>
    </>
  )
}
export function TrimPanel() {
  const { i, put } = useInterior()
  return (
    <div className="block"><h3>Trim</h3>
      <div className="trims">{TRIMS.map((t) => (
        <button key={t.id} type="button" aria-pressed={i.trim === t.id} data-swatch={t.id} onClick={() => put({ trim: t.id })}><span className="veneer" data-tex={t.tex ?? 'none'} style={{ '--c': t.hex } as CSSProperties} /><span>{t.label}</span></button>))}</div>
    </div>
  )
}
export function StitchPanel() {
  const { i, put } = useInterior(), hex = i.stitch.startsWith('#') ? i.stitch : find(STITCHES, i.stitch).hex
  return (
    <>
      <SwatchGrid label="Stitching" items={STITCHES} value={i.stitch} onChange={(stitch) => put({ stitch })} />
      <label className="colour"><span>Own thread colour</span><input type="color" value={hex} onChange={(e) => put({ stitch: e.target.value.toUpperCase() }, 'stitch')} /></label>
    </>
  )
}
export function AmbientPanel() {
  const s = useApp(), a = s.config.ambient, hex = a.color.startsWith('#') ? a.color : find(AMBIENTS, a.color).hex
  const put = (p: Partial<CarConfig['ambient']>, key = '') => s.edit(key, (c) => ({ ...c, ambient: { ...c.ambient, ...p } }))
  return (
    <>
      <SwatchGrid label="Ambient light" items={AMBIENTS} value={a.color} onChange={(color) => put({ color })} />
      <label className="colour"><span>Own light colour</span><input type="color" value={hex} onChange={(e) => put({ color: e.target.value.toUpperCase() }, 'ambient')} /></label>
      <Slider label="Brightness" value={a.level} onChange={(level) => put({ level }, 'ambient-level')} />
      <Toggle label="Cabin lamps" on={s.lights.cabin} onChange={(cabin) => s.set({ lights: { ...s.lights, cabin } })} />
    </>
  )
}
