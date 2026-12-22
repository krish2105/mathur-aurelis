import { useRef, useState } from 'react'
import { Button, Dialog, PaintDisc } from '../components/ui'
import { exportConfig, parseConfig, sameConfig } from '../data/config'
import { AMBIENTS, BRIGHTWORK, CALIPERS, CARPETS, HEADLINERS, LEATHERS, STITCHES, TRIMS, WHEELS, WHEEL_FINISHES, find } from '../data/options'
import { FINISHES } from '../data/paints'
import { PART } from '../data/parts'
import type { CarConfig } from '../data/types'
import { useApp, type Tab } from './store'

export function describe(c: CarConfig): { tab: Tab; label: string; value: string }[] {
  const p = c.paint, i = c.interior, own = (v: string, list: { id: string; label: string }[]) => (v.startsWith('#') ? `Own colour ${v}` : find(list, v).label)
  const rows: { tab: Tab; label: string; value: string }[] = [
    { tab: 'paint', label: 'Paint', value: `${p.body.name}, ${FINISHES[p.body.finish].label.toLowerCase()}` },
    { tab: 'twotone', label: 'Roof', value: p.roof?.name ?? 'Same as body' },
    { tab: 'twotone', label: 'Mirror caps', value: p.mirrors?.name ?? 'Same as body' },
    { tab: 'twotone', label: 'Accents', value: p.accent?.name ?? 'Same as body' },
    { tab: 'wheels', label: 'Wheels', value: `${find(WHEELS, c.wheels.design).label}, ${find(WHEELS, c.wheels.design).size}, ${find(WHEEL_FINISHES, c.wheels.finish).label.toLowerCase()}` },
    { tab: 'calipers', label: 'Brake calipers', value: find(CALIPERS, c.caliper).label },
    { tab: 'exterior', label: 'Brightwork', value: find(BRIGHTWORK, c.brightwork).label },
    { tab: 'seats', label: 'Seats', value: i.seat === i.seatSecondary ? find(LEATHERS, i.seat).label : `${find(LEATHERS, i.seat).label} with ${find(LEATHERS, i.seatSecondary).label}` },
    { tab: 'interior', label: 'Dashboard', value: find(LEATHERS, i.dash).label }, { tab: 'interior', label: 'Door panels', value: find(LEATHERS, i.door).label },
    { tab: 'interior', label: 'Steering wheel', value: find(LEATHERS, i.steering).label }, { tab: 'interior', label: 'Carpet', value: find(CARPETS, i.carpet).label },
    { tab: 'interior', label: 'Headliner', value: find(HEADLINERS, i.headliner).label }, { tab: 'trim', label: 'Trim', value: find(TRIMS, i.trim).label },
    { tab: 'stitching', label: 'Stitching', value: own(i.stitch, STITCHES) }, { tab: 'ambient', label: 'Ambient light', value: `${own(c.ambient.color, AMBIENTS)}, ${Math.round(c.ambient.level * 100)}%` },
  ]
  const panels = Object.keys(p.panels).length
  if (panels) rows.splice(4, 0, { tab: 'twotone', label: 'Single panels', value: Object.entries(p.panels).map(([id, x]) => `${PART.get(id)?.name}: ${x.name}`).join(', ') })
  return rows
}

export function SummaryPanel() {
  const s = useApp(), [name, setName] = useState(''), [dialog, setDialog] = useState<'export' | 'import' | null>(null), [confirm, setConfirm] = useState(false)
  return (
    <>
      <dl className="summary">{describe(s.config).map((r) => <div key={r.label}><dt>{r.label}</dt><dd><button type="button" onClick={() => s.set({ tab: r.tab })}>{r.value}</button></dd></div>)}</dl>
      <div className="block"><h3>Save this car</h3>
        <form className="save" onSubmit={(e) => { e.preventDefault(); s.saveCar(name); setName('') }}><input value={name} maxLength={40} aria-label="Name for this car" placeholder="Evening white" onChange={(e) => setName(e.target.value)} /><button className="btn primary" type="submit"><span>Save</span></button></form>
        {s.saves.length ? <ul className="mine saves">{s.saves.map((c) => (
          <li key={c.id}><PaintDisc paint={c.config.paint.body} size={30} /><span>{c.name}<small>{new Date(c.date).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })}{sameConfig(c.config, s.config) ? ', on screen now' : ''}</small></span>
            <Button kind="quiet" onClick={() => { s.replace(c.config); s.say(`Loaded "${c.name}"`) }}>Load</Button>
            <Button kind="quiet" icon="compare" title={`Compare with ${c.name}`} onClick={() => s.set({ compare: { a: s.config, aName: 'This car', b: c.config, bName: c.name } })} />
            <Button kind="quiet" icon="trash" title={`Delete ${c.name}`} onClick={() => { s.removeCar(c.id); s.say(`Deleted "${c.name}"`) }} /></li>))}</ul> : <p className="hint">Saved cars stay in this browser. Save two or more to compare them.</p>}
      </div>
      <div className="row"><Button onClick={() => setDialog('export')}>Export</Button><Button onClick={() => setDialog('import')}>Import</Button>
        {confirm ? <Button kind="danger" onClick={() => { s.reset(); setConfirm(false) }}>Yes, reset everything</Button> : <Button icon="reset" onClick={() => setConfirm(true)}>Factory reset</Button>}</div>
      {dialog === 'export' && <ExportDialog onClose={() => setDialog(null)} />}
      {dialog === 'import' && <ImportDialog onClose={() => setDialog(null)} />}
    </>
  )
}

const framed = (() => { try { return window.self !== window.top } catch { return true } })()
function ExportDialog({ onClose }: { onClose: () => void }) {
  const s = useApp(), json = exportConfig(s.config, 'My Aurelis'), area = useRef<HTMLTextAreaElement>(null)
  const copy = async () => { try { await navigator.clipboard.writeText(json); s.say('Configuration copied') } catch { area.current?.select(); s.say('Press Ctrl or Cmd and C to copy') } }
  const download = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([json], { type: 'application/json' })); a.download = 'mathur-aurelis.json'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000) }
  return <Dialog title="Export this car" onClose={onClose}><p>Keep this text to open the same car on another device.</p><textarea ref={area} readOnly value={json} rows={12} aria-label="Configuration as JSON" /><div className="row"><Button kind="primary" icon="copy" onClick={copy}>Copy</Button>{!framed && <Button onClick={download}>Download file</Button>}</div></Dialog>
}
function ImportDialog({ onClose }: { onClose: () => void }) {
  const s = useApp(), [text, setText] = useState(''), [error, setError] = useState(''), [problems, setProblems] = useState<string[]>([])
  const run = (t: string) => {
    try {
      const r = parseConfig(JSON.parse(t)); s.replace(r.config); setError('')
      if (r.problems.length) setProblems(r.problems); else { s.say('Configuration loaded'); onClose() }
    } catch (e) { setProblems([]); setError(e instanceof SyntaxError ? 'This text is not valid JSON.' : (e as Error).message) }
  }
  return (
    <Dialog title="Import a car" onClose={onClose}>
      <p>Paste an exported configuration, or choose a file.</p>
      <textarea value={text} rows={8} onChange={(e) => setText(e.target.value)} aria-label="Configuration as JSON" placeholder='{ "brand": "MATHUR", ... }' />
      <input type="file" accept="application/json,.json" aria-label="Choose a file" onChange={async (e) => { const f = e.target.files?.[0]; if (f) { const t = await f.text(); setText(t); run(t) } }} />
      {error && <p className="error" role="alert">{error}</p>}
      {problems.length > 0 && <div role="alert"><p>The car was loaded. These values were not recognised, so the factory choice was used:</p><ul className="problems">{problems.map((p) => <li key={p}>{p}</li>)}</ul></div>}
      <div className="row"><Button kind="primary" disabled={!text.trim()} onClick={() => run(text)}>Load this car</Button>{problems.length > 0 && <Button onClick={onClose}>Done</Button>}</div>
    </Dialog>
  )
}
