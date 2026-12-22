import {
  CanvasTexture, Color, DoubleSide, FrontSide, LinearSRGBColorSpace, MeshPhysicalMaterial, MeshStandardMaterial, RepeatWrapping, SRGBColorSpace, TextureLoader, Vector2,
  type Texture, type WebGLProgramParametersWithUniforms,
} from 'three'
import specs from '../data/materials.json'
import { AMBIENTS, BRIGHTWORK, CALIPERS, CARPETS, HEADLINERS, LEATHERS, STITCHES, TRIMS, WHEEL_FINISHES, find } from '../data/options'
import type { CarConfig, MaterialSpec, Paint, PaintArea } from '../data/types'
import { lerpPaint, paintParams, paintUniforms, patchPaint, writePaint, type PaintParams, type PaintUniforms } from './paintShader'

const SPECS = specs as Record<string, MaterialSpec>
type Mat = MeshPhysicalMaterial | MeshStandardMaterial
interface PaintSlot { mat: MeshPhysicalMaterial; u: PaintUniforms; cur: PaintParams; goal: PaintParams }
export interface LampLevels { head: number; tail: number; brake: number; left: number; right: number; cabin: number }

const load = new TextureLoader()
const TILE = { leather: 0.42, wood: 0.62, carpet: 0.3, fabric: 0.16 } as const // metres per repeat
const AREA: Record<string, PaintArea> = { paint_body: 'body', paint_roof: 'roof', paint_mirror: 'mirrors', paint_accent: 'accent' }

function texture(url: string, metres: number, srgb: boolean, onLoad?: (t: Texture) => void) {
  const t = load.load(url, onLoad)
  t.wrapS = t.wrapT = RepeatWrapping
  t.repeat.setScalar(4 / metres) // the models store UVs at one unit per four metres
  t.colorSpace = srgb ? SRGBColorSpace : LinearSRGBColorSpace
  t.anisotropy = 8
  return t
}

/** Brushed metal and carbon weave are drawn here instead of downloaded. */
function drawn(size: number, metres: number, paint: (c: CanvasRenderingContext2D, s: number) => void) {
  const c = document.createElement('canvas'); c.width = c.height = size
  paint(c.getContext('2d')!, size)
  const t = new CanvasTexture(c)
  t.wrapS = t.wrapT = RepeatWrapping; t.repeat.setScalar(4 / metres); t.colorSpace = SRGBColorSpace; t.anisotropy = 8
  return t
}
const brushed = () => drawn(512, 0.3, (c, s) => {
  c.fillStyle = '#b8b8b8'; c.fillRect(0, 0, s, s)
  for (let i = 0; i < 2600; i++) {
    const v = 150 + Math.random() * 90, y = Math.random() * s, x = Math.random() * s, w = 60 + Math.random() * 400
    c.fillStyle = `rgba(${v},${v},${v},.16)`; c.fillRect(x, y, w, 1); c.fillRect(x - s, y, w, 1)
  }
})
const carbon = () => drawn(256, 0.032, (c, s) => {
  const n = 8, k = s / n
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const warp = ((x + y) >> 1) % 2 === 0
    const g = warp ? c.createLinearGradient(x * k, 0, (x + 1) * k, 0) : c.createLinearGradient(0, y * k, 0, (y + 1) * k)
    const hi = warp ? '#c9c9c9' : '#8b8b8b'
    g.addColorStop(0, '#3c3c3c'); g.addColorStop(0.5, hi); g.addColorStop(1, '#3c3c3c')
    c.fillStyle = g; c.fillRect(x * k, y * k, k, k)
  }
})

/** Average colour of a texture, in linear light, so any picture can be re-tinted to any trim colour. */
function average(img: CanvasImageSource, into: Color) {
  const c = document.createElement('canvas'); c.width = c.height = 16
  const x = c.getContext('2d', { willReadFrequently: true })!
  x.drawImage(img, 0, 0, 16, 16)
  const d = x.getImageData(0, 0, 16, 16).data, p = new Color()
  let r = 0, g = 0, b = 0
  for (let i = 0; i < d.length; i += 4) { p.setRGB(d[i] / 255, d[i + 1] / 255, d[i + 2] / 255, SRGBColorSpace); r += p.r; g += p.g; b += p.b }
  into.setRGB(r / 256, g / 256, b / 256, LinearSRGBColorSpace)
}

const AO = /* glsl */ `
{
  float shade = mix(vColor.r, 1., uBare);                               // baked in Blender: how open this spot is
  reflectedLight.indirectDiffuse *= shade;
  reflectedLight.directDiffuse *= mix(1., shade, .55);
  float shadeS = saturate(shade * 1.15 - .04);
  reflectedLight.indirectSpecular *= shadeS * mix(shadeS, 1., .4);
  #ifdef USE_CLEARCOAT
    clearcoatSpecularIndirect *= shadeS;
  #endif
}`
const TINT = /* glsl */ `
#ifdef USE_MAP
  diffuseColor.rgb *= clamp(texture2D(map, vMapUv).rgb / uAverage, vec3(0.), vec3(2.4));
#endif`
/** Glass: reflections stay bright even where the glass itself is nearly clear. */
const GLASS = /* glsl */ `
{
  float fres = pow(1. - saturate(dot(normalize(normal), normalize(vViewPosition))), 4.);
  float a = saturate(diffuseColor.a + fres * (1. - diffuseColor.a));
  outgoingLight = totalDiffuse * diffuseColor.a / a + totalSpecular / a + totalEmissiveRadiance;
  diffuseColor.a = a;
}
#include <opaque_fragment>`

export class CarMaterials {
  private made = new Map<string, Mat>()
  private paints: PaintSlot[] = []
  private panelPaints = new Map<string, PaintSlot>()
  private areaSlots: Partial<Record<PaintArea, PaintSlot[]>> = {}
  private tex: Record<string, Texture> = {}
  private averages: Record<string, Color> = {}
  private colours = new Map<Mat, { color: Color; rough: number; metal: number }>()
  private config: CarConfig | null = null
  /** 0 when the car is together, towards 1 when parts stand apart: the shade baked for the closed car then no longer applies. */
  readonly bare = { value: 0 }
  private ambient = { color: new Color('#FFC27A'), level: 0.6 }
  private lamps: LampLevels = { head: 1, tail: 1, brake: 0, left: 0, right: 0, cabin: 0 }
  flakes = true
  onChange: () => void = () => {}

  /** `inner` materials carry baked shading in their vertex colours. */
  get(name: string, inner: boolean): Mat {
    const key = name + (inner ? ':inner' : '')
    let m = this.made.get(key)
    if (!m) { m = this.make(name, inner); this.made.set(key, m); if (this.config) this.apply(this.config, true) }
    return m
  }
  names(slot: string) { return [...this.made].filter(([k]) => SPECS[k.split(/[:@]/)[0]]?.slot === slot).map(([, m]) => m) }

  private make(name: string, inner: boolean): Mat {
    const s = SPECS[name.split('@')[0]]
    if (!s) { console.warn('No material called', name); return new MeshStandardMaterial({ color: '#888' }) }
    if (s.slot === 'paint') {
      const slot = this.paintSlot()
      const area = AREA[name]; (this.areaSlots[area] ??= []).push(slot)
      slot.mat.name = name
      return slot.mat
    }
    const physical = (s.coat ?? 0) > 0 || s.slot === 'trim'
    const base = { color: s.color, metalness: s.metal, roughness: s.rough, name, side: s.alpha === undefined ? DoubleSide : FrontSide } // sheet parts such as the bonnet are seen from below too
    const m: Mat = physical ? new MeshPhysicalMaterial({ ...base, clearcoat: s.coat ?? 0.12, clearcoatRoughness: 0.03 }) : new MeshStandardMaterial(base)
    if (s.alpha !== undefined) { m.transparent = true; m.opacity = s.alpha; m.depthWrite = false }
    if (s.emit) { m.emissive = new Color(s.emit); m.emissiveIntensity = s.power ?? 0 }
    if (s.metal === 1 && s.rough <= 0.2) m.envMapIntensity = 1.12
    const uAverage = { value: new Color(1, 1, 1) }
    if (s.tex) {
      const kind = s.tex
      if (kind !== 'wood') { m.normalMap = this.shared(`${kind}-normal`, TILE[kind], false); m.normalScale = new Vector2().setScalar(kind === 'leather' ? 0.55 : 0.8) }
      m.userData.uAverage = uAverage
    }
    const glass = s.alpha !== undefined
    if (inner || s.tex || glass) {
      m.vertexColors = inner
      m.onBeforeCompile = (shader: WebGLProgramParametersWithUniforms) => {
        shader.uniforms.uAverage = uAverage; shader.uniforms.uBare = this.bare
        let f = shader.fragmentShader
        f = f.replace('#include <color_fragment>', '')
        if (inner) f = f.replace('#include <common>', '#include <common>\nuniform float uBare;').replace('#include <aomap_fragment>', AO)
        if (s.tex) f = f.replace('#include <common>', '#include <common>\nuniform vec3 uAverage;').replace('#include <map_fragment>', TINT)
        if (glass) f = f.replace('#include <opaque_fragment>', GLASS)
        shader.fragmentShader = f
      }
      m.customProgramCacheKey = () => `aurelis:${inner}:${!!s.tex}:${glass}`
    }
    return m
  }

  private shared(file: string, metres: number, srgb: boolean) {
    return (this.tex[file] ??= texture(`./textures/${file}.webp`, metres, srgb, () => this.onChange()))
  }

  private paintSlot(): PaintSlot {
    const u = paintUniforms(), mat = new MeshPhysicalMaterial({ clearcoat: 1, side: DoubleSide })
    mat.onBeforeCompile = (s: WebGLProgramParametersWithUniforms) => patchPaint(s, u)
    mat.customProgramCacheKey = () => 'aurelis:paint'
    const cur = paintParams({ name: '', hex: '#E8E9E7', finish: 'tricoat' })
    const slot = { mat, u, cur, goal: cur }
    this.paints.push(slot)
    return slot
  }
  /** Own material for a single painted panel. */
  panel(id: string): MeshPhysicalMaterial {
    let s = this.panelPaints.get(id)
    if (!s) { s = this.paintSlot(); this.panelPaints.set(id, s) }
    return s.mat
  }

  apply(c: CarConfig, instant = false) {
    this.config = c
    const goal = (s: PaintSlot, p: Paint) => { s.goal = paintParams(p); if (instant) { s.cur = paintParams(p); writePaint(s.mat, s.u, s.cur, this.flakes) } }
    for (const [area, slots] of Object.entries(this.areaSlots)) for (const s of slots) goal(s, c.paint[area as PaintArea] ?? c.paint.body)
    for (const [id, p] of Object.entries(c.paint.panels)) { this.panel(id); goal(this.panelPaints.get(id)!, p) }

    const I = c.interior
    const set = (slot: string, hex: string, extra: { rough?: number; metal?: number } = {}) => {
      for (const m of this.names(slot)) this.colours.set(m, { color: new Color(hex), rough: extra.rough ?? m.roughness, metal: extra.metal ?? m.metalness })
    }
    set('seat', find(LEATHERS, I.seat).hex); set('seat_secondary', find(LEATHERS, I.seatSecondary).hex)
    set('dash', find(LEATHERS, I.dash).hex); set('door', find(LEATHERS, I.door).hex); set('steering', find(LEATHERS, I.steering).hex)
    set('carpet', find(CARPETS, I.carpet).hex); set('headliner', find(HEADLINERS, I.headliner).hex)
    set('stitch', I.stitch.startsWith('#') ? I.stitch : find(STITCHES, I.stitch).hex)
    set('caliper', find(CALIPERS, c.caliper).hex)
    const b = find(BRIGHTWORK, c.brightwork); set('brightwork', b.hex, { rough: b.rough })
    const w = find(WHEEL_FINISHES, c.wheels.finish); set('wheel', w.hex, { rough: w.rough, metal: w.metal })
    const t = find(TRIMS, I.trim); set('trim', t.hex, { rough: t.rough, metal: t.metal })
    for (const m of this.names('trim') as MeshPhysicalMaterial[]) this.dressTrim(m, t.tex, t.coat)
    this.ambient = { color: new Color(c.ambient.color.startsWith('#') ? c.ambient.color : find(AMBIENTS, c.ambient.color).hex), level: c.ambient.level }
    if (instant) for (const [m, v] of this.colours) { m.color.copy(v.color); m.roughness = v.rough; m.metalness = v.metal }
    this.light(this.lamps)
    this.onChange()
  }

  private dressTrim(m: MeshPhysicalMaterial, tex: string | null, coat: number) {
    m.clearcoat = Math.max(coat, 0.0001)
    if (m.userData.trim === tex) return
    m.userData.trim = tex
    const had = !!m.map
    if (tex === 'walnut' || tex === 'ash') {
      const avg = (this.averages[tex] ??= new Color(1, 1, 1))
      m.map = this.tex[tex] ??= texture(`./textures/${tex}.webp`, TILE.wood, true, (t) => { average(t.image as CanvasImageSource, avg); this.onChange() })
      m.userData.uAverage.value = avg
    } else if (tex === 'brushed' || tex === 'carbon') {
      if (!this.tex[tex]) { this.tex[tex] = tex === 'brushed' ? brushed() : carbon(); average(this.tex[tex].image as CanvasImageSource, (this.averages[tex] = new Color())) }
      m.map = this.tex[tex]; m.userData.uAverage.value = this.averages[tex]
    } else m.map = null
    if (had !== !!m.map) m.needsUpdate = true
  }

  light(l: LampLevels) {
    this.lamps = { ...l }
    const put = (slot: string, v: number) => { for (const m of this.names(slot)) m.emissiveIntensity = v }
    put('light_drl', 5.5 * l.head); put('light_projector', 0.15 + 2.6 * l.head); put('light_tail', 3.4 * l.tail); put('light_brake', 6 * l.brake)
    put('light_cabin', 0.25 + 2.2 * l.cabin); put('ambient', 2.6 * this.ambient.level)
    for (const [k, m] of this.made) if (k.startsWith('light_indicator')) m.emissiveIntensity = 7 * (k.includes('@left') ? l.left : l.right)
    for (const m of this.names('ambient')) m.emissive.copy(this.ambient.color)
  }
  get glow() { return this.ambient }

  /** Ease every colour towards its goal. Returns true while something is still changing. */
  update(dt: number): boolean {
    const t = 1 - Math.exp(-dt * 7)
    let moving = false
    for (const s of this.paints) { if (lerpPaint(s.cur, s.goal, t)) moving = true; writePaint(s.mat, s.u, s.cur, this.flakes) }
    for (const [m, v] of this.colours) {
      const d = Math.abs(m.color.r - v.color.r) + Math.abs(m.color.g - v.color.g) + Math.abs(m.color.b - v.color.b) + Math.abs(m.roughness - v.rough) + Math.abs(m.metalness - v.metal)
      if (d < 0.003) { m.color.copy(v.color); m.roughness = v.rough; m.metalness = v.metal; continue }
      moving = true; m.color.lerp(v.color, t); m.roughness += (v.rough - m.roughness) * t; m.metalness += (v.metal - m.metalness) * t
    }
    return moving
  }
}
