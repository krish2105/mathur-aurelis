import { useEffect, useRef, useState, type PointerEvent } from 'react'
import { stageRef } from '../app/Viewer'
import { useApp, type Compare } from '../app/store'
import { describe } from '../app/Summary'
import { Button } from '../components/ui'

/** Two cars in one picture with a handle between them. */
export function CompareOverlay({ compare }: { compare: Compare }) {
  const s = useApp(), [x, setX] = useState(50), ref = useRef<HTMLDivElement>(null)
  const put = (v: number) => { const n = Math.min(94, Math.max(6, v)); setX(n); stageRef.current?.setSplit(n / 100) }
  useEffect(() => { put(50) }, [])
  const move = (e: PointerEvent) => { if (e.buttons) { const r = ref.current!.getBoundingClientRect(); put(((e.clientX - r.left) / r.width) * 100) } }
  const a = describe(compare.a), b = describe(compare.b), diff = a.filter((r) => b.find((q) => q.label === r.label)?.value !== r.value)
  return (
    <div ref={ref} className="compare">
      <div className="split" style={{ left: `${x}%` }}><button type="button" role="slider" aria-label="Move the divider" aria-valuemin={6} aria-valuemax={94} aria-valuenow={Math.round(x)} onPointerDown={(e) => e.currentTarget.setPointerCapture(e.pointerId)} onPointerMove={move}
        onKeyDown={(e) => { const d = { ArrowLeft: -3, ArrowRight: 3 }[e.key]; if (d) { e.preventDefault(); put(x + d) } }}><span /></button></div>
      <div className="compare-bar">
        <div className="names"><strong>{compare.aName}</strong><strong>{compare.bName}</strong></div>
        {diff.length ? <table><tbody>{diff.map((r) => <tr key={r.label}><td>{r.value}</td><th scope="row">{r.label}</th><td>{b.find((q) => q.label === r.label)?.value ?? 'None'}</td></tr>)}</tbody></table> : <p>These two cars are identical.</p>}
        <div className="row"><Button onClick={() => { s.set({ compare: null }); s.replace(compare.a) }}>Keep left</Button><Button onClick={() => { s.set({ compare: null }); s.replace(compare.b) }}>Keep right</Button><Button kind="quiet" onClick={() => s.set({ compare: null })}>Close</Button></div>
      </div>
    </div>
  )
}
