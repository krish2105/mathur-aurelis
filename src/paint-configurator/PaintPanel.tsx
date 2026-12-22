import { useEffect, useMemo, useState } from 'react'
import { useApp, withPaint, type PaintTarget } from '../app/store'
import { Button, PaintDisc, Segmented, Slider } from '../components/ui'
import { Icon } from '../components/icons'
import { FACTORY, PAINTABLE } from '../data/config'
import { FACTORY_PAINTS, FINISHES, FINISH_IDS } from '../data/paints'
import { PART } from '../data/parts'
import type { CarConfig, FinishId, Paint, PaintArea, PaintTune } from '../data/types'
import { ColorPicker } from './ColorPicker'

const TARGETS: { id: PaintTarget; label: string }[] = [
  { id: 'whole', label: 'Whole car' }, { id: 'roof', label: 'Roof' }, { id: 'mirrors', label: 'Mirrors' }, { id: 'accent', label: 'Accents' }, { id: 'panel', label: 'One panel' },
]
export const paintAt = (c: CarConfig, t: PaintTarget, panel: string | null): Paint => {
  if (t === 'whole' || t === 'body') return c.paint.body
  if (t === 'panel') return (panel && c.paint.panels[panel]) || c.paint.body
  return c.paint[t] ?? c.paint.body
}
const defaultTune = (f: FinishId): PaintTune => ({ flake: FINISHES[f].flake, gloss: FINISHES[f].coat, pearl: FINISHES[f].pearl, pearlHex: '#F3D9B8' })
const custom = (list: Paint[], p: Paint) => list.some((c) => c.name === p.name)

export function TargetPicker() {
  const { paintTarget, panelTarget, set } = useApp()
  const panels = useMemo(() => PAINTABLE.map((id) => ({ id, name: PART.get(id)!.name })).sort((a, b) => a.name.localeCompare(b.name)), [])
  return (
    <div className="block">
      <h3>Paint</h3>
      <Segmented label="Where the paint goes" value={paintTarget} options={TARGETS} onChange={(t) => set({ paintTarget: t, panelTarget: t === 'panel' ? panelTarget ?? 'bonnet' : panelTarget })} />
      {paintTarget === 'panel' && (
        <label className="select"><span>Panel</span>
          <select value={panelTarget ?? 'bonnet'} onChange={(e) => set({ panelTarget: e.target.value })}>{panels.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select>
          <small>Or click a panel on the car.</small>
        </label>
      )}
    </div>
  )
}

export function CurrentPaint() {
  const s = useApp(), paint = s.preview ?? paintAt(s.config, s.paintTarget, s.panelTarget)
  return <div className="current"><PaintDisc paint={paint} size={64} /><div><strong>{paint.name}</strong><p>{FINISHES[paint.finish].label}, {paint.hex}</p></div></div>
}

export function PaintPanel() {
  const s = useApp(), current = paintAt(s.config, s.paintTarget, s.panelTarget)
  const [editing, setEditing] = useState<Paint | 'new' | null>(null), [comparing, setComparing] = useState(false), [confirm, setConfirm] = useState(false)
  useEffect(() => () => useApp.getState().set({ preview: null }), [])
  if (editing) return <PaintEditor from={editing === 'new' ? { name: '', hex: '#284C7D', finish: 'metallic' } : editing} replacing={editing === 'new' ? undefined : editing.name} onDone={() => { setEditing(null); s.set({ preview: null }) }} />
  const choose = (p: Paint) => {
    if (comparing) {
      setComparing(false)
      s.set({ compare: { a: s.config, aName: `${current.name}, ${FINISHES[current.finish].label.toLowerCase()}`, b: withPaint(s.config, p, s.paintTarget, s.panelTarget), bName: `${p.name}, ${FINISHES[p.finish].label.toLowerCase()}` } })
    } else s.applyPaint(p)
  }
  const same = (p: Paint) => p.name === current.name && p.hex === current.hex
  const grid = (list: Paint[]) => <div className="paint-grid">{list.map((p) => (
    <button key={p.name} type="button" className="swatch" aria-pressed={same(p)} title={`${p.name}, ${FINISHES[p.finish].label}`} aria-label={`${p.name}, ${FINISHES[p.finish].label}`} onClick={() => choose(p)}><PaintDisc paint={p} /></button>))}</div>
  return (
    <>
      <CurrentPaint />
      <TargetPicker />
      <div className="row">
        <Button icon="plus" onClick={() => setEditing('new')}>Mix a colour</Button>
        <Button icon="compare" pressed={comparing} onClick={() => setComparing(!comparing)}>Compare</Button>
        <Button icon="reset" onClick={() => s.edit('', (c) => ({ ...c, paint: FACTORY.paint }))}>Factory white</Button>
      </div>
      {comparing && <p className="hint" role="status">Choose a second paint. Both cars appear side by side.</p>}
      <div className="block"><h3>Factory paints</h3>{grid(FACTORY_PAINTS)}</div>
      <div className="block">
        <h3>Your colours</h3>
        {s.customPaints.length ? (
          <>
            {grid(s.customPaints)}
            <ul className="mine">{s.customPaints.map((p) => <li key={p.name}><span>{p.name}</span><Button kind="quiet" icon="edit" title={`Edit ${p.name}`} onClick={() => setEditing(p)} /><Button kind="quiet" icon="trash" title={`Remove ${p.name}`} onClick={() => { s.removePaint(p.name); s.say(`Removed "${p.name}"`) }} /></li>)}</ul>
            {confirm ? <div className="row"><Button kind="danger" onClick={() => { s.resetPalette(); setConfirm(false) }}>Remove all {s.customPaints.length}</Button><Button onClick={() => setConfirm(false)}>Keep them</Button></div> : <Button kind="quiet" icon="reset" onClick={() => setConfirm(true)}>Reset to factory paints</Button>}
          </>
        ) : <p className="hint">Colours you mix and save appear here.</p>}
      </div>
    </>
  )
}

function PaintEditor({ from, replacing, onDone }: { from: Paint; replacing?: string; onDone: () => void }) {
  const s = useApp(), [paint, setPaint] = useState<Paint>(from), [name, setName] = useState(from.name), [error, setError] = useState('')
  useEffect(() => { s.set({ preview: { ...paint, name: name || 'New colour' } }) }, [paint, name]) // eslint-disable-line react-hooks/exhaustive-deps
  const save = () => {
    const n = name.trim()
    if (!n) return setError('Give the colour a name.')
    if (FACTORY_PAINTS.some((p) => p.name.toLowerCase() === n.toLowerCase())) return setError('A factory paint already has that name.')
    if (n !== replacing && custom(s.customPaints, { ...paint, name: n })) return setError('You already have a colour with that name.')
    const final = { ...paint, name: n }
    s.savePaint(final, replacing); s.set({ preview: null }); s.applyPaint(final); s.say(`Saved "${n}"`); onDone()
  }
  return (
    <div className="editor">
      <div className="editor-head"><Button kind="quiet" icon="back" title="Back to paints" onClick={onDone} /><h3>{replacing ? `Edit ${replacing}` : 'Mix a colour'}</h3></div>
      <CurrentPaint />
      <ColorPicker hex={paint.hex} onChange={(hex) => setPaint((p) => ({ ...p, hex }))} />
      <label className="select"><span>Finish</span><select value={paint.finish} onChange={(e) => setPaint((p) => ({ ...p, finish: e.target.value as FinishId, tune: undefined }))}>{FINISH_IDS.map((f) => <option key={f} value={f}>{FINISHES[f].label}</option>)}</select><small>{FINISHES[paint.finish].note}</small></label>
      <Tune paint={paint} onChange={(tune) => setPaint((p) => ({ ...p, tune }))} />
      <label className="select"><span>Name</span><input value={name} maxLength={40} placeholder="My Arctic Blue" onChange={(e) => { setName(e.target.value); setError('') }} onKeyDown={(e) => e.key === 'Enter' && save()} aria-invalid={!!error} />{error && <small className="error" role="alert">{error}</small>}</label>
      <div className="row"><Button kind="primary" onClick={save}>Save and apply</Button><Button onClick={onDone}>Cancel</Button></div>
    </div>
  )
}

function Tune({ paint, onChange }: { paint: Paint; onChange: (t: PaintTune) => void }) {
  const t = paint.tune ?? defaultTune(paint.finish), put = (p: Partial<PaintTune>) => onChange({ ...t, ...p })
  return (
    <div className="block">
      <Slider label="Flake" value={t.flake} onChange={(flake) => put({ flake })} />
      <Slider label="Gloss" value={t.gloss} onChange={(gloss) => put({ gloss })} />
      <Slider label="Pearl" value={t.pearl} onChange={(pearl) => put({ pearl })} />
      {t.pearl > 0.02 && <label className="colour"><span>Pearl colour</span><input type="color" value={t.pearlHex} onChange={(e) => put({ pearlHex: e.target.value.toUpperCase() })} /></label>}
    </div>
  )
}

export function FinishPanel() {
  const s = useApp(), paint = paintAt(s.config, s.paintTarget, s.panelTarget)
  const apply = (p: Paint, key: string) => s.edit(key, (c) => withPaint(c, p, s.paintTarget, s.panelTarget))
  return (
    <>
      <CurrentPaint /><TargetPicker />
      <div className="block"><h3>Finish</h3>
        <div className="finishes">{FINISH_IDS.map((f) => (
          <button key={f} type="button" aria-pressed={paint.finish === f} onClick={() => apply({ ...paint, finish: f, tune: undefined }, '')}><PaintDisc paint={{ hex: paint.hex, finish: f }} size={40} /><span>{FINISHES[f].label}<small>{FINISHES[f].note}</small></span></button>))}</div>
      </div>
      <div className="block"><h3>Fine tuning</h3><Tune paint={paint} onChange={(tune) => apply({ ...paint, tune }, 'tune')} /></div>
    </>
  )
}

const AREAS: { id: PaintArea; label: string }[] = [{ id: 'body', label: 'Body' }, { id: 'roof', label: 'Roof' }, { id: 'mirrors', label: 'Mirror caps' }, { id: 'accent', label: 'Lower body accents' }]
const P = (name: string) => FACTORY_PAINTS.find((p) => p.name === name)!
const PAIRS: { label: string; paint: Partial<CarConfig['paint']> }[] = [
  { label: 'White and onyx roof', paint: { body: P('Arctic Pearl White'), roof: P('Midnight Onyx'), mirrors: P('Midnight Onyx'), accent: null } },
  { label: 'Navy over champagne', paint: { body: P('Champagne Silver'), roof: P('Imperial Navy'), mirrors: P('Imperial Navy'), accent: P('Imperial Navy') } },
  { label: 'Burgundy and silver', paint: { body: P('Garnet Burgundy'), roof: P('Platinum Silver'), mirrors: null, accent: P('Platinum Silver') } },
  { label: 'Green and bronze', paint: { body: P('Emerald Green'), roof: null, mirrors: P('Copper Bronze'), accent: P('Copper Bronze') } },
]
export function TwoTonePanel() {
  const s = useApp(), [area, setArea] = useState<PaintArea>('roof'), all = [...FACTORY_PAINTS, ...s.customPaints], now = s.config.paint
  const setPaint = (a: PaintArea, p: Paint | null) => s.edit('', (c) => ({ ...c, paint: { ...c.paint, [a]: p ?? (a === 'body' ? c.paint.body : null) } }))
  return (
    <>
      <div className="areas">{AREAS.map((a) => { const p = now[a.id] ?? now.body; return (
        <button key={a.id} type="button" aria-pressed={area === a.id} onClick={() => setArea(a.id)}><PaintDisc paint={p} size={36} /><span>{a.label}<small>{now[a.id] ? p.name : 'Same as body'}</small></span></button>) })}</div>
      <div className="block"><h3>{AREAS.find((a) => a.id === area)!.label} paint</h3>
        <div className="paint-grid">{all.map((p) => <button key={p.name} type="button" className="swatch" aria-pressed={(now[area] ?? now.body).name === p.name} title={p.name} aria-label={`${p.name}, ${FINISHES[p.finish].label}`} onClick={() => setPaint(area, p)}><PaintDisc paint={p} /></button>)}</div>
        {area !== 'body' && now[area] && <Button kind="quiet" icon="reset" onClick={() => setPaint(area, null)}>Match the body</Button>}
      </div>
      <div className="block"><h3>Ready-made pairs</h3><div className="finishes">{PAIRS.map((x) => <button key={x.label} type="button" onClick={() => s.edit('', (c) => ({ ...c, paint: { ...c.paint, panels: {}, ...x.paint } }))}><span className="pair"><PaintDisc paint={x.paint.body!} size={34} /><PaintDisc paint={x.paint.roof ?? x.paint.accent ?? x.paint.body!} size={34} /></span><span>{x.label}</span></button>)}</div></div>
      {Object.keys(now.panels).length > 0 && <div className="block"><h3>Single panels</h3><ul className="mine">{Object.entries(now.panels).map(([id, p]) => <li key={id}><PaintDisc paint={p} size={24} /><span>{PART.get(id)?.name}<small>{p.name}</small></span><button type="button" className="btn quiet only" aria-label={`Clear ${PART.get(id)?.name}`} onClick={() => s.edit('', (c) => { const panels = { ...c.paint.panels }; delete panels[id]; return { ...c, paint: { ...c.paint, panels } } })}><Icon name="close" /></button></li>)}</ul></div>}
    </>
  )
}
