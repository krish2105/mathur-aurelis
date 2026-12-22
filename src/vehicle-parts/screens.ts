import { BufferAttribute, CanvasTexture, Mesh, MeshStandardMaterial, SRGBColorSpace, Vector3, type BufferGeometry } from 'three'
import type { Rig } from '../vehicle/rig'
import { EMBLEM_M, EMBLEM_SUN } from '../brand/emblem'

type Draw = (c: CanvasRenderingContext2D, w: number, h: number, t: number) => void
interface Panel { draw: Draw; ctx: CanvasRenderingContext2D; tex: CanvasTexture; mesh: Mesh }

const SANS = '"Hanken Grotesk Variable", system-ui, sans-serif', SERIF = 'Marcellus, Georgia, serif'
const GOLD = '#E2BE86', INK = '#F3EEE6', DIM = '#9A9187', LINE = '#3A342E'
const ease = (t: number) => 1 - (1 - Math.min(1, Math.max(0, t))) ** 3

function emblem(c: CanvasRenderingContext2D, x: number, y: number, size: number, t = 1) {
  c.save(); c.translate(x, y); c.scale(size / 100, size / 100); c.globalAlpha *= ease(t)
  c.fillStyle = INK; c.fill(new Path2D(EMBLEM_M)); c.fillStyle = GOLD; c.translate(0, (1 - ease(t)) * 26); c.fill(new Path2D(EMBLEM_SUN)); c.restore()
}
const text = (c: CanvasRenderingContext2D, s: string, x: number, y: number, px: number, color = INK, font = SANS, weight = 400, align: CanvasTextAlign = 'left') => {
  c.font = `${weight} ${px}px ${font}`; c.fillStyle = color; c.textAlign = align; c.textBaseline = 'middle'; c.fillText(s, x, y)
}
const back = (c: CanvasRenderingContext2D, w: number, h: number) => { const g = c.createLinearGradient(0, 0, 0, h); g.addColorStop(0, '#0d0c0c'); g.addColorStop(1, '#1b1714'); c.fillStyle = g; c.fillRect(0, 0, w, h) }

function welcome(c: CanvasRenderingContext2D, w: number, h: number, t: number) {
  back(c, w, h); emblem(c, w / 2, h * 0.42, h * 0.42, t / 1.1)
  c.save(); c.globalAlpha = ease((t - 0.7) / 0.9); c.letterSpacing = `${h * 0.035}px`
  text(c, 'MATHUR', w / 2 + h * 0.017, h * 0.76, h * 0.1, INK, SERIF, 400, 'center'); c.restore()
}
function dial(c: CanvasRenderingContext2D, x: number, y: number, r: number, share: number, value: string, unit: string) {
  c.lineCap = 'round'; c.lineWidth = r * 0.07
  c.strokeStyle = LINE; c.beginPath(); c.arc(x, y, r, Math.PI * 0.75, Math.PI * 2.25); c.stroke()
  c.strokeStyle = GOLD; c.beginPath(); c.arc(x, y, r, Math.PI * 0.75, Math.PI * (0.75 + 1.5 * Math.max(0.004, share))); c.stroke()
  c.lineWidth = r * 0.02; c.strokeStyle = '#6b6259'
  for (let i = 0; i <= 13; i++) { const a = Math.PI * (0.75 + (1.5 * i) / 13); c.beginPath(); c.moveTo(x + Math.cos(a) * r * 0.86, y + Math.sin(a) * r * 0.86); c.lineTo(x + Math.cos(a) * r * 0.78, y + Math.sin(a) * r * 0.78); c.stroke() }
  text(c, value, x, y - r * 0.02, r * 0.58, INK, SANS, 300, 'center'); text(c, unit, x, y + r * 0.42, r * 0.19, DIM, SANS, 400, 'center')
}
const cluster: Draw = (c, w, h, t) => {
  if (t < 2.4) return welcome(c, w, h, t)
  back(c, w, h); c.globalAlpha = ease((t - 2.4) / 0.8)
  const sweep = Math.sin(Math.min(1, (t - 2.4) / 1.4) * Math.PI)
  dial(c, w * 0.185, h * 0.53, h * 0.36, sweep, String(Math.round(sweep * 260)), 'km/h')
  dial(c, w * 0.815, h * 0.53, h * 0.36, 0.09 + sweep * 0.8, (0.6 + sweep * 5.9).toFixed(1), 'x1000 rpm')
  text(c, 'P', w / 2, h * 0.3, h * 0.24, GOLD, SANS, 500, 'center')
  text(c, 'Ready to drive', w / 2, h * 0.55, h * 0.085, INK, SANS, 400, 'center')
  text(c, 'Range 742 km', w / 2, h * 0.69, h * 0.07, DIM, SANS, 400, 'center')
  text(c, 'Comfort', w / 2, h * 0.86, h * 0.07, GOLD, SANS, 500, 'center'); c.globalAlpha = 1
}
const map = (c: CanvasRenderingContext2D, x: number, y: number, w: number, h: number) => {
  c.save(); c.beginPath(); c.roundRect(x, y, w, h, h * 0.05); c.clip(); c.fillStyle = '#191614'; c.fillRect(x, y, w, h)
  c.strokeStyle = '#2f2923'; c.lineWidth = h * 0.022
  for (let i = -3; i < 9; i++) { c.beginPath(); c.moveTo(x + (i * w) / 6, y + h); c.bezierCurveTo(x + ((i + 0.6) * w) / 6, y + h * 0.6, x + ((i + 0.3) * w) / 6, y + h * 0.4, x + ((i + 1.4) * w) / 6, y); c.stroke() }
  for (let i = 0; i < 5; i++) { c.beginPath(); c.moveTo(x, y + h * (0.12 + i * 0.22)); c.quadraticCurveTo(x + w / 2, y + h * (0.02 + i * 0.24), x + w, y + h * (0.16 + i * 0.2)); c.stroke() }
  c.fillStyle = '#16212a'; c.beginPath(); c.ellipse(x + w * 0.86, y + h * 0.8, w * 0.24, h * 0.3, -0.4, 0, 7); c.fill()
  c.strokeStyle = GOLD; c.lineWidth = h * 0.028; c.lineJoin = c.lineCap = 'round'; c.beginPath(); c.moveTo(x + w * 0.24, y + h * 0.86); c.bezierCurveTo(x + w * 0.3, y + h * 0.5, x + w * 0.5, y + h * 0.62, x + w * 0.54, y + h * 0.4); c.quadraticCurveTo(x + w * 0.6, y + h * 0.16, x + w * 0.76, y + h * 0.14); c.stroke()
  c.fillStyle = INK; c.beginPath(); c.arc(x + w * 0.24, y + h * 0.86, h * 0.035, 0, 7); c.fill(); c.restore()
}
const centre: Draw = (c, w, h, t) => {
  if (t < 2.4) return welcome(c, w, h, t)
  back(c, w, h); c.globalAlpha = ease((t - 2.4) / 0.8)
  const p = h * 0.06; map(c, p, h * 0.16, w * 0.6, h * 0.62)
  text(c, '10:24', p, h * 0.08, h * 0.065, INK, SANS, 500); text(c, '21 °C', w - p, h * 0.08, h * 0.05, DIM, SANS, 400, 'right')
  const x = w * 0.6 + p * 2
  text(c, 'Next stop', x, h * 0.21, h * 0.045, DIM); text(c, 'Lakeside House', x, h * 0.285, h * 0.062, INK, SANS, 500); text(c, '18 min, 14 km', x, h * 0.36, h * 0.045, GOLD)
  text(c, 'Now playing', x, h * 0.5, h * 0.045, DIM); text(c, 'Evening raga', x, h * 0.575, h * 0.062, INK, SANS, 500)
  c.fillStyle = LINE; c.fillRect(x, h * 0.66, w - x - p, h * 0.008); c.fillStyle = GOLD; c.fillRect(x, h * 0.66, (w - x - p) * 0.38, h * 0.008)
  const items = ['Navigation', 'Media', 'Phone', 'Climate', 'Car']
  items.forEach((s, i) => text(c, s, p + ((w - p * 2) * (i + 0.5)) / items.length, h * 0.895, h * 0.05, i ? DIM : INK, SANS, i ? 400 : 600, 'center')); c.globalAlpha = 1
}
const rear: Draw = (c, w, h, t) => {
  if (t < 2.4) return welcome(c, w, h, t)
  back(c, w, h); const g = c.createLinearGradient(0, h * 0.1, 0, h * 0.75); g.addColorStop(0, '#2b3b52'); g.addColorStop(0.6, '#b97d4e'); g.addColorStop(1, '#3a2418')
  c.fillStyle = g; c.beginPath(); c.roundRect(w * 0.05, h * 0.08, w * 0.9, h * 0.62, h * 0.03); c.fill()
  c.fillStyle = '#1c1512'; c.beginPath(); c.moveTo(w * 0.05, h * 0.7); c.lineTo(w * 0.05, h * 0.55); c.lineTo(w * 0.3, h * 0.33); c.lineTo(w * 0.46, h * 0.52); c.lineTo(w * 0.64, h * 0.28); c.lineTo(w * 0.95, h * 0.58); c.lineTo(w * 0.95, h * 0.7); c.fill()
  text(c, 'Two Peaks', w * 0.05, h * 0.81, h * 0.085, INK, SANS, 500); text(c, 'Film, 1 h 48 min', w * 0.05, h * 0.91, h * 0.055, DIM); text(c, '1.0 h left', w * 0.95, h * 0.81, h * 0.055, GOLD, SANS, 400, 'right')
}
const climate: Draw = (c, w, h) => { back(c, w, h); const f = Math.min(h * 0.6, w * 0.13); text(c, '21°', w * 0.06, h / 2, f, INK, SANS, 400); text(c, 'Auto', w / 2, h / 2, f * 0.8, GOLD, SANS, 500, 'center'); text(c, '21°', w * 0.94, h / 2, f, INK, SANS, 400, 'right') }
const control: Draw = (c, w, h) => {
  back(c, w, h); const s = ['Seats', 'Blinds', 'Climate', 'Media', 'Light', 'Rest']
  s.forEach((n, i) => { const x = w * (0.04 + (i % 3) * 0.315), y = h * (0.07 + Math.floor(i / 3) * 0.45); c.fillStyle = i === 2 ? '#4a3a26' : '#26211d'; c.beginPath(); c.roundRect(x, y, w * 0.29, h * 0.4, h * 0.05); c.fill(); text(c, n, x + w * 0.145, y + h * 0.2, h * 0.11, i === 2 ? GOLD : INK, SANS, 500, 'center') })
}
function pickDraw(id: string, aspect: number): Draw {
  if (/cluster|instrument/.test(id)) return cluster
  if (/climate/.test(id) || aspect > 3) return climate
  if (/rear.*(screen|display|entertain)|screen_rear|entertainment/.test(id)) return rear
  if (/centre_display|infotainment|central/.test(id)) return centre
  return control
}

/** Live pictures on every display in the cabin. */
export class Screens {
  private panels: Panel[] = []
  private t = 0
  private drawn = -1
  on = false
  constructor(private wake: () => void) { void document.fonts?.ready.then(() => { this.drawn = -1; wake() }) }

  attach(rig: Rig) {
    this.dispose()
    for (const n of rig.nodes.values()) {
      if (!n.items.some((i) => i.material === 'screen')) continue
      rig.takeOut(n.part.id, 'screen', (g) => {
        const size = planarUv(g), aspect = size.w / size.h, h = aspect > 3 ? 128 : aspect > 2 ? 384 : 512
        const canvas = document.createElement('canvas'); canvas.height = h; canvas.width = Math.round(h * aspect)
        const tex = new CanvasTexture(canvas); tex.colorSpace = SRGBColorSpace; tex.anisotropy = 8
        const mat = new MeshStandardMaterial({ color: '#050505', roughness: 0.14, metalness: 0, emissive: '#ffffff', emissiveMap: tex, emissiveIntensity: 0.95 })
        const mesh = new Mesh(g, mat)
        this.panels.push({ draw: pickDraw(n.part.id, aspect), ctx: canvas.getContext('2d')!, tex, mesh })
        return mesh
      })
    }
    this.drawn = -1; this.wake()
  }
  /** Switch the displays on with the welcome animation. */
  start() { if (!this.on) { this.on = true; this.t = 0; this.drawn = -1; this.wake() } }
  stop() { this.on = false; this.t = 9; this.drawn = -1 }

  update(_clock: number, dt: number): boolean {
    if (!this.panels.length) return false
    const playing = this.on && this.t < 4.4
    if (playing) this.t += dt; else if (!this.on) this.t = 9
    const step = Math.floor(this.t * 24)
    if (step !== this.drawn) {
      this.drawn = step
      for (const p of this.panels) { p.ctx.globalAlpha = 1; p.draw(p.ctx, p.ctx.canvas.width, p.ctx.canvas.height, this.t); p.tex.needsUpdate = true }
    }
    return playing
  }
  dispose() { for (const p of this.panels) { p.tex.dispose(); (p.mesh.material as MeshStandardMaterial).dispose() } this.panels = [] }
}

/** Lay a picture upright on a flat rectangle, whichever way it faces. */
function planarUv(g: BufferGeometry) {
  const pos = g.getAttribute('position'), n = new Vector3().fromBufferAttribute(g.getAttribute('normal') as BufferAttribute, 0).normalize()
  const up = Math.abs(n.y) > 0.85 ? new Vector3(1, 0, 0) : new Vector3(0, 1, 0)
  up.addScaledVector(n, -up.dot(n)).normalize()
  const right = new Vector3().crossVectors(up, n), v = new Vector3(), A: number[] = [], B: number[] = []
  for (let i = 0; i < pos.count; i++) { v.fromBufferAttribute(pos as BufferAttribute, i); A.push(v.dot(right)); B.push(v.dot(up)) }
  const a0 = Math.min(...A), a1 = Math.max(...A), b0 = Math.min(...B), b1 = Math.max(...B), uv = new Float32Array(pos.count * 2)
  for (let i = 0; i < pos.count; i++) { uv[i * 2] = (A[i] - a0) / (a1 - a0); uv[i * 2 + 1] = (B[i] - b0) / (b1 - b0) }
  g.setAttribute('uv', new BufferAttribute(uv, 2))
  return { w: a1 - a0, h: b1 - b0 }
}
