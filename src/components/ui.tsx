import { useEffect, useId, useRef, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from 'react'
import type { Paint } from '../data/types'
import { inkOn } from '../paint-configurator/color'
import { Icon, type IconName } from './icons'

export function Button({ children, onClick, kind = 'plain', icon, disabled, pressed, title }: { children?: ReactNode; onClick?: () => void; kind?: 'plain' | 'primary' | 'quiet' | 'danger'; icon?: IconName; disabled?: boolean; pressed?: boolean; title?: string }) {
  return (
    <button type="button" className={`btn ${kind}${children ? '' : ' only'}`} onClick={onClick} disabled={disabled} aria-pressed={pressed} title={title} aria-label={children ? undefined : title}>
      {icon && <Icon name={icon} />}{children && <span>{children}</span>}
    </button>
  )
}

export function Segmented<T extends string>({ value, options, onChange, label }: { value: T; options: { id: T; label: string }[]; onChange: (v: T) => void; label: string }) {
  return <div className="segmented" role="group" aria-label={label}>{options.map((o) => <button key={o.id} type="button" aria-pressed={o.id === value} onClick={() => onChange(o.id)}>{o.label}</button>)}</div>
}

export function Slider({ label, value, onChange, min = 0, max = 1, step = 0.01, show, track }: { label: string; value: number; onChange: (v: number) => void; min?: number; max?: number; step?: number; show?: string; track?: string }) {
  const id = useId()
  return (
    <div className="slider">
      <label htmlFor={id}>{label}</label><output htmlFor={id}>{show ?? `${Math.round(((value - min) / (max - min)) * 100)}%`}</output>
      <input id={id} type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(+e.target.value)} style={{ '--fill': `${((value - min) / (max - min)) * 100}%`, ...(track ? { '--track': track } : {}) } as CSSProperties} data-track={track ? '' : undefined} />
    </div>
  )
}

export function Toggle({ label, on, onChange, note }: { label: string; on: boolean; onChange: (v: boolean) => void; note?: string }) {
  return <button type="button" className="toggle" role="switch" aria-checked={on} onClick={() => onChange(!on)}><span>{label}{note && <small>{note}</small>}</span><i /></button>
}

/** A painted disc whose highlight shows the finish, not just the colour. */
export const PaintDisc = ({ paint, size = 44 }: { paint: Pick<Paint, 'hex' | 'finish'>; size?: number }) => <span className="disc" data-finish={paint.finish} style={{ '--c': paint.hex, width: size, height: size } as CSSProperties} />

export function SwatchGrid<T extends { id: string; label: string; hex: string }>({ items, value, onChange, label }: { items: T[]; value: string; onChange: (id: string) => void; label: string }) {
  const current = items.find((i) => i.id === value)
  return (
    <div className="swatches">
      <div className="swatches-head"><h3>{label}</h3><p>{current?.label ?? 'Own colour'}</p></div>
      <div className="swatch-grid" role="group" aria-label={label}>
        {items.map((i) => (
          <button key={i.id} type="button" className="swatch" aria-pressed={i.id === value} aria-label={i.label} title={i.label} onClick={() => onChange(i.id)} style={{ '--c': i.hex, '--ink': inkOn(i.hex) } as CSSProperties} data-swatch={i.id}>
            <span className="chip" />
          </button>
        ))}
      </div>
    </div>
  )
}

/** Buttons that behave as tabs: arrow keys move between them. */
export function Tabs<T extends string>({ items, value, onChange, label, vertical }: { items: { id: T; label: string }[]; value: T; onChange: (id: T) => void; label: string; vertical?: boolean }) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => { const el = ref.current?.querySelector<HTMLElement>('[aria-selected="true"]'), box = ref.current; if (el && box) box.scrollTo({ left: el.offsetLeft - box.clientWidth / 2 + el.clientWidth / 2, behavior: 'smooth' }) }, [value])
  const key = (e: KeyboardEvent) => {
    const step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key]
    if (!step) return
    e.preventDefault(); const i = (items.findIndex((t) => t.id === value) + step + items.length) % items.length
    onChange(items[i].id); requestAnimationFrame(() => ref.current?.querySelector<HTMLElement>('[aria-selected="true"]')?.focus())
  }
  return (
    <div ref={ref} className="tabs" role="tablist" aria-label={label} aria-orientation={vertical ? 'vertical' : 'horizontal'} onKeyDown={key}>
      {items.map((t) => <button key={t.id} type="button" role="tab" id={`tab-${t.id}`} aria-selected={t.id === value} aria-controls="tabpanel" tabIndex={t.id === value ? 0 : -1} onClick={() => onChange(t.id)}>{t.label}</button>)}
    </div>
  )
}

/** A small menu that opens from a button. Escape or a click elsewhere closes it. */
export function Popover({ label, icon, children, align = 'start', side = 'top', value }: { label: string; icon: IconName; children: ReactNode | ((close: () => void) => ReactNode); align?: 'start' | 'end'; side?: 'top' | 'bottom'; value?: string }) {
  const [open, setOpen] = useState(false), ref = useRef<HTMLDivElement>(null), btn = useRef<HTMLButtonElement>(null)
  useEffect(() => {
    if (!open) return
    const away = (e: Event) => { if (!ref.current?.contains(e.target as Node)) setOpen(false) }
    const esc = (e: globalThis.KeyboardEvent) => { if (e.key === 'Escape') { setOpen(false); btn.current?.focus() } }
    addEventListener('pointerdown', away, true); addEventListener('keydown', esc)
    return () => { removeEventListener('pointerdown', away, true); removeEventListener('keydown', esc) }
  }, [open])
  return (
    <div className="popover" ref={ref} data-open={open}>
      <button ref={btn} type="button" className="btn quiet pop" aria-expanded={open} aria-haspopup="true" onClick={() => setOpen(!open)} aria-label={value ? `${label}: ${value}` : label}><Icon name={icon} /><span>{label}</span></button>
      {open && <div className={`pop-body align-${align} side-${side}`} role="group" aria-label={label}>{typeof children === 'function' ? children(() => setOpen(false)) : children}</div>}
    </div>
  )
}

/** Built on the native dialog, so focus stays inside and Escape works. */
export function Dialog({ title, onClose, children, wide }: { title: string; onClose: () => void; children: ReactNode; wide?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => { const d = ref.current!; if (!d.open) d.showModal(); return () => d.close() }, [])
  return (
    <dialog ref={ref} className={wide ? 'wide' : ''} onCancel={(e) => { e.preventDefault(); onClose() }} onPointerDown={(e) => { if (e.target === ref.current) onClose() }} aria-label={title}>
      <div className="dialog-in"><header><h2>{title}</h2><Button kind="quiet" icon="close" title="Close" onClick={onClose} /></header>{children}</div>
    </dialog>
  )
}
