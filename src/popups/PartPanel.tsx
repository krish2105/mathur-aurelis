import { stageRef } from '../app/Viewer'
import { useApp } from '../app/store'
import { Button, Toggle } from '../components/ui'
import { GROUPS, PART, wheelSource } from '../data/parts'
import { actionsFor } from './actions'

export function PartPanel({ id }: { id: string }) {
  const s = useApp(), part = PART.get(id)!, info = wheelSource(part, s.config.wheels.design), parent = part.parent && PART.get(part.parent)?.selectable ? PART.get(part.parent)! : null
  const actions = actionsFor(id)
  const step = (d: number) => { const same = [...PART.values()].filter((p) => p.group === part.group && p.selectable); s.set({ selected: same[(same.findIndex((p) => p.id === id) + d + same.length) % same.length].id }) }
  return (
    <div className="panel-main">
      <header className="panel-head">
        <Button kind="quiet" icon="back" title="Back to the full car" onClick={() => { s.set({ solo: null }); s.go(part.file === 'interior' && s.explode === 0 ? 'lounge' : 'front34') }} />
        <h2>{part.name}</h2>
        <Button kind="quiet" icon="up" title="Previous part" onClick={() => step(-1)} /><Button kind="quiet" icon="down" title="Next part" onClick={() => step(1)} />
      </header>
      <div className="panel-body part" key={id}>
        <p className="lead">{info.description}</p>
        {actions.length > 0 && <div className="row">{actions.map((a) => <Button key={a.label} kind={a.main ? 'primary' : 'plain'} onClick={a.run}>{a.label}</Button>)}</div>}
        <dl className="facts">
          <div><dt>What it does</dt><dd>{info.function}</dd></div>
          <div><dt>Material</dt><dd>{info.material}</dd></div>
          {Object.entries(info.specs).map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
          <div><dt>On the car</dt><dd>{where(part.min, part.max)}</dd></div>
          <div><dt>Group</dt><dd>{GROUPS[part.group]}</dd></div>
          {parent && <div><dt>Attached to</dt><dd><button type="button" onClick={() => s.set({ selected: parent.id })}>{parent.name}</button></dd></div>}
        </dl>
        <p className="hint">{info.illustrative ? 'Simplified for illustration. ' : ''}Figures are concept values.</p>
        <Toggle label="Show on its own" on={s.solo === id} onChange={(on) => s.set({ solo: on ? id : null })} />
        <div className="row"><Button icon="camera" onClick={() => stageRef.current?.focusPart(id)}>Close-up</Button><Button icon="eyeOff" onClick={() => { s.set({ hidden: [...s.hidden, id], selected: null }); s.say(`${part.name} hidden`) }}>Hide</Button></div>
      </div>
    </div>
  )
}
function where(min: readonly number[], max: readonly number[]) {
  const x = (min[0] + max[0]) / 2, y = (min[1] + max[1]) / 2, z = (min[2] + max[2]) / 2
  return `${x > 1.1 ? 'Front' : x < -1.1 ? 'Rear' : 'Middle'}${z < -0.15 ? ', left' : z > 0.15 ? ', right' : ''}, ${Math.round(y * 1000).toLocaleString('en')} mm above the ground`
}
