import { useMemo, useState } from 'react'
import { useApp } from '../app/store'
import { Button } from '../components/ui'
import { Icon } from '../components/icons'
import { GROUPS, GROUP_IDS, PART, SELECTABLE, searchParts } from '../data/parts'
import type { Part } from '../data/types'
import { ExplodeControls } from '../exploded-view/ExplodeControls'
import { ENGINE_COVERS, inspectEngine } from '../popups/actions'

function Row({ part }: { part: Part }) {
  const hidden = useApp((s) => s.hidden.includes(part.id)), set = useApp((s) => s.set)
  return (
    <li className="part-row" data-hidden={hidden}>
      <button type="button" className="name" onClick={() => set({ selected: part.id, hidden: useApp.getState().hidden.filter((h) => h !== part.id) })} onPointerEnter={(e) => e.pointerType === 'mouse' && set({ hovered: part.id })} onPointerLeave={() => set({ hovered: null })}>{part.name}</button>
      <button type="button" className="see" aria-label={hidden ? `Show ${part.name}` : `Hide ${part.name}`} onClick={() => set({ hidden: hidden ? useApp.getState().hidden.filter((h) => h !== part.id) : [...useApp.getState().hidden, part.id] })}><Icon name={hidden ? 'eyeOff' : 'eye'} size={18} /></button>
    </li>
  )
}

/** Search box and the full list of parts, grouped the way the car is built. */
export function PartsTree() {
  const s = useApp(), [q, setQ] = useState(''), hits = useMemo(() => searchParts(q), [q])
  const coversOff = ENGINE_COVERS.every((c) => s.hidden.includes(c))
  return (
    <div className="panel-main">
      <header className="panel-head"><h2>Parts</h2><p>{SELECTABLE.length}</p></header>
      <div className="panel-body">
        <label className="search"><Icon name="search" /><input type="search" value={q} placeholder="Search, for example turbocharger" aria-label="Search parts" onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter' && hits[0]) s.set({ selected: hits[0].id }) }} /></label>
        {q.trim() ? (hits.length ? <ul className="parts" aria-label="Search results">{hits.map((p) => <Row key={p.id} part={p} />)}</ul> : <p className="hint">No part matches "{q}". Try a shorter word, such as "lamp" or "seat".</p>) : (
          <>
            <ExplodeControls />
            <div className="row"><Button onClick={inspectEngine}>Inspect the engine</Button>
              <Button pressed={coversOff} onClick={() => s.set({ hidden: coversOff ? s.hidden.filter((h) => !ENGINE_COVERS.includes(h)) : [...new Set([...s.hidden, ...ENGINE_COVERS])] })}>{coversOff ? 'Refit engine covers' : 'Remove engine covers'}</Button></div>
            {(s.hidden.length > 0 || s.solo) && <div className="row"><Button icon="eye" onClick={() => s.set({ hidden: [], solo: null })}>Show all {s.solo ? '' : `(${s.hidden.length} hidden)`}</Button></div>}
            {GROUP_IDS.map((g) => { const list = SELECTABLE.filter((p) => p.group === g); return (
              <details key={g} className="group"><summary><span>{GROUPS[g]}</span><small>{list.length}</small><Icon name="down" size={18} /></summary><ul className="parts">{list.map((p) => <Row key={p.id} part={p} />)}</ul></details>) })}
          </>
        )}
      </div>
    </div>
  )
}
export const partName = (id: string) => PART.get(id)?.name ?? id
