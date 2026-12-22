import { useEffect, useRef, useState, type PointerEvent, type KeyboardEvent } from 'react'
import { hexToHsv, hexToRgb, hsvToHex, normaliseHex, rgbToHex, type HSV } from './color'

function Field({ label, value, max, onChange }: { label: string; value: number; max: number; onChange: (v: number) => void }) {
  const [text, setText] = useState<string | null>(null)
  return (
    <label className="num"><span>{label}</span>
      <input inputMode="numeric" value={text ?? Math.round(value)} aria-label={label} onFocus={(e) => e.target.select()} onBlur={() => setText(null)}
        onChange={(e) => { setText(e.target.value); const n = Number(e.target.value); if (e.target.value.trim() !== '' && Number.isFinite(n) && n >= 0 && n <= max) onChange(n) }}
        onKeyDown={(e) => { const d = e.key === 'ArrowUp' ? 1 : e.key === 'ArrowDown' ? -1 : 0; if (d) { e.preventDefault(); setText(null); onChange(Math.min(max, Math.max(0, Math.round(value) + d * (e.shiftKey ? 10 : 1)))) } }} />
    </label>
  )
}

/** Visual picker with HEX, RGB and HSV fields that always agree. Hue survives greys and black. */
export function ColorPicker({ hex, onChange }: { hex: string; onChange: (hex: string) => void }) {
  const [hsv, setHsv] = useState<HSV>(() => hexToHsv(hex)), [text, setText] = useState<string | null>(null), box = useRef<HTMLDivElement>(null)
  useEffect(() => { setHsv((h) => (hsvToHex(h) === hex ? h : keepHue(hexToHsv(hex), h))) }, [hex])
  const put = (v: HSV) => { setHsv(v); onChange(hsvToHex(v)) }
  const putHex = (h: string) => { setHsv((old) => keepHue(hexToHsv(h), old)); onChange(h) }
  const at = (e: PointerEvent) => {
    const r = box.current!.getBoundingClientRect()
    put({ ...hsv, s: Math.min(100, Math.max(0, ((e.clientX - r.left) / r.width) * 100)), v: Math.min(100, Math.max(0, (1 - (e.clientY - r.top) / r.height) * 100)) })
  }
  const key = (e: KeyboardEvent) => {
    const k = e.shiftKey ? 10 : 2, d = { ArrowLeft: [-k, 0], ArrowRight: [k, 0], ArrowUp: [0, k], ArrowDown: [0, -k] }[e.key]
    if (d) { e.preventDefault(); put({ ...hsv, s: Math.min(100, Math.max(0, hsv.s + d[0])), v: Math.min(100, Math.max(0, hsv.v + d[1])) }) }
  }
  const rgb = hexToRgb(hex)
  return (
    <div className="picker">
      <div ref={box} className="sv" tabIndex={0} role="slider" aria-label="Saturation and brightness" aria-valuenow={Math.round(hsv.s)} aria-valuetext={`Saturation ${Math.round(hsv.s)}%, brightness ${Math.round(hsv.v)}%`} style={{ backgroundColor: `hsl(${hsv.h} 100% 50%)` }}
        onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); at(e) }} onPointerMove={(e) => { if (e.buttons) at(e) }} onKeyDown={key}>
        <i style={{ left: `${hsv.s}%`, top: `${100 - hsv.v}%`, background: hex }} />
      </div>
      <input className="hue" type="range" min={0} max={359} value={Math.round(hsv.h)} aria-label="Hue" onChange={(e) => put({ ...hsv, h: +e.target.value })} />
      <div className="fields">
        <label className="num hex"><span>HEX</span><input value={text ?? hex} spellCheck={false} aria-label="HEX" aria-invalid={text !== null && !normaliseHex(text)} onFocus={(e) => e.target.select()} onBlur={() => setText(null)} onChange={(e) => { setText(e.target.value); const h = normaliseHex(e.target.value); if (h) putHex(h) }} /></label>
        <Field label="Red" value={rgb.r} max={255} onChange={(r) => putHex(rgbToHex({ ...rgb, r }))} />
        <Field label="Green" value={rgb.g} max={255} onChange={(g) => putHex(rgbToHex({ ...rgb, g }))} />
        <Field label="Blue" value={rgb.b} max={255} onChange={(b) => putHex(rgbToHex({ ...rgb, b }))} />
        <Field label="Hue" value={hsv.h} max={359} onChange={(h) => put({ ...hsv, h })} />
        <Field label="Saturation" value={hsv.s} max={100} onChange={(s) => put({ ...hsv, s })} />
        <Field label="Brightness" value={hsv.v} max={100} onChange={(v) => put({ ...hsv, v })} />
      </div>
    </div>
  )
}
const keepHue = (next: HSV, old: HSV): HSV => ({ h: next.s < 0.5 || next.v < 0.5 ? old.h : next.h, s: next.v < 0.5 ? old.s : next.s, v: next.v })
