import { assemblyLift } from '../animation/assembly'
import { BatchedMesh, Box3, Color, Group, Matrix4, Mesh, Quaternion, Ray, ShaderMaterial, Vector3, type BufferGeometry, type Material } from 'three'
import { MeshBVH } from 'three-mesh-bvh'
import { CORNERS, PART, PARTS, WHEEL_Y } from '../data/parts'
import type { ExplodeMode } from '../app/store'
import type { Part, PartFile } from '../data/types'
import type { CarMaterials } from './materials'
import type { Prim } from './loader'

interface Batch { mesh: BatchedMesh; file: PartFile; material: Material; glass: boolean }
interface Item { batch: Batch; instance: number; geometry: BufferGeometry; variant?: string; material: string; paint: boolean; bvh?: MeshBVH; own?: Mesh }
export interface Node { part: Part; parent: Node | null; items: Item[]; open: number; goal: number; world: Matrix4; box: Box3; shown: boolean }

/** What the car should look like this instant. Everything the rig animates comes from here. */
export interface Pose {
  open: Record<string, number>
  explode: number
  mode: ExplodeMode
  steer: number
  spin: number
  hidden: Set<string>
  solo: string | null
  wheel: string
  xray: boolean
  showMechanical: boolean
  /** 0 to 1 while the car is being put together, otherwise null */
  assembly: number | null
}

const CHASSIS = new Set(['chassis', 'suspension', 'brakes', 'electrical'])
const ENGINE = new Set(['engine'])

/** `lift` below 1 draws the shape slightly nearer to the eye, so a highlight never fights with the panel under it. */
const ghostShader = (color: string, strength: number, floor: number, lift = 1) => new ShaderMaterial({
  transparent: true, depthWrite: false, uniforms: { uColor: { value: new Color(color) }, uGain: { value: strength }, uFloor: { value: floor }, uLift: { value: lift } },
  vertexShader: /* glsl */ `
    #include <common>
    #include <batching_pars_vertex>
    uniform float uLift; varying vec3 vN; varying vec3 vV;
    void main() {
      #include <batching_vertex>
      #include <beginnormal_vertex>
      #include <defaultnormal_vertex>
      #include <begin_vertex>
      #include <project_vertex>
      gl_Position = projectionMatrix * vec4(mvPosition.xyz * uLift, 1.);
      vN = transformedNormal; vV = -mvPosition.xyz;
    }`,
  fragmentShader: /* glsl */ `
    uniform vec3 uColor; uniform float uGain, uFloor; varying vec3 vN; varying vec3 vV;
    void main() {
      float f = pow(1. - abs(dot(normalize(vN), normalize(vV))), 2.2);
      gl_FragColor = vec4(uColor, uFloor + uGain * f);
      #include <colorspace_fragment>
    }`,
})

export class Rig {
  readonly root = new Group()
  readonly nodes = new Map<string, Node>()
  readonly marks = new Group()
  private order: Node[] = []
  private batches: Batch[] = []
  private ghost = ghostShader('#cfe0ee', 0.34, 0.018)
  private glow = ghostShader('#ffcf8f', 0.85, 0.1, 0.997)
  private hoverGlow = ghostShader('#ffe6c2', 0.42, 0.045, 0.997)
  private xrayOn = false
  private explode = 0
  private steer = 0
  private lastKey = ''
  private marked = ''
  private jobs: Item[] = []
  shadowsDirty = true

  constructor(private mats: CarMaterials) {
    for (const part of PARTS) this.nodes.set(part.id, { part, parent: null, items: [], open: 0, goal: 0, world: new Matrix4(), box: new Box3(new Vector3(...part.min), new Vector3(...part.max)), shown: false })
    for (const n of this.nodes.values()) n.parent = n.part.parent ? this.nodes.get(n.part.parent) ?? null : null
    const seen = new Set<Node>()
    const visit = (n: Node) => { if (seen.has(n)) return; if (n.parent) visit(n.parent); seen.add(n); this.order.push(n) }
    for (const n of this.nodes.values()) visit(n)
    this.marks.renderOrder = 5
    this.root.add(this.marks)
  }

  /** All parts of one file that share a material become a single draw call. They stay hidden until `ready` is called on them. */
  add(file: PartFile, prims: Prim[]): BatchedMesh[] {
    this.remove(file)
    const fresh: BatchedMesh[] = []
    const inner = file !== 'exterior'
    const by = new Map<string, Prim[]>()
    for (const p of prims) { // left and right indicators flash on their own
      const key = p.material === 'light_indicator' ? `light_indicator@${p.part.endsWith('_left') ? 'left' : 'right'}` : p.material
      const list = by.get(key); if (list) list.push(p); else by.set(key, [p])
    }
    for (const [name, list] of by) {
      const material = this.mats.get(name, inner)
      const verts = list.reduce((n, p) => n + p.geometry.getAttribute('position').count, 0), idx = list.reduce((n, p) => n + p.geometry.index!.count, 0)
      const mesh = new BatchedMesh(list.length, verts, idx, material)
      mesh.name = `${file}:${name}`
      const glass = material.transparent
      const batch: Batch = { mesh, file, material, glass }
      for (const p of list) {
        const instance = mesh.addInstance(mesh.addGeometry(p.geometry))
        mesh.setVisibleAt(instance, false)
        const item: Item = { batch, instance, geometry: p.geometry, variant: p.variant, material: name, paint: name.startsWith('paint_') }
        this.nodes.get(p.part)!.items.push(item); this.jobs.push(item)
      }
      mesh.castShadow = !glass && !name.startsWith('light_'); mesh.receiveShadow = !glass
      mesh.renderOrder = glass ? 2 : 0
      mesh.layers.enable(file === 'exterior' || file === 'wheels' ? 1 : 2) // layer 1 is what the floor reflects
      mesh.visible = false; fresh.push(mesh); this.batches.push(batch); this.root.add(mesh)
    }
    this.lastKey = ''
    return fresh
  }
  ready(fresh: BatchedMesh[]) { for (const m of fresh) m.visible = true; this.shadowsDirty = true }

  remove(file: PartFile) {
    const gone = this.batches.filter((b) => b.file === file)
    if (!gone.length) return
    for (const n of this.nodes.values()) {
      for (const i of n.items) if (i.batch.file === file) { i.own?.removeFromParent(); i.geometry.dispose() }
      n.items = n.items.filter((i) => i.batch.file !== file)
    }
    for (const b of gone) { b.mesh.removeFromParent(); b.mesh.dispose() }
    this.batches = this.batches.filter((b) => b.file !== file)
    this.jobs = this.jobs.filter((i) => i.batch.file !== file)
    this.marked = ''
  }
  has(file: PartFile) { return this.batches.some((b) => b.file === file) }

  /** Prepare fast clicking a little at a time, so it never causes a stutter. */
  prepare(budgetMs: number): boolean {
    const end = performance.now() + budgetMs
    while (this.jobs.length && performance.now() < end) this.bvh(this.jobs.pop()!)
    return this.jobs.length > 0
  }
  private bvh(i: Item) { return (i.bvh ??= new MeshBVH(i.geometry, { indirect: true })) }

  private visible(n: Node, p: Pose, variant?: string): boolean {
    const { file, group, id } = n.part
    if (variant && variant !== p.wheel) return false
    if (p.hidden.has(id)) return false
    if (p.solo) return id === p.solo || n.parent?.part.id === p.solo
    if (id === 'inner_shell' && (p.explode > 0.004 || p.xray || p.mode !== 'complete' || p.assembly !== null)) return false
    if (p.mode === 'exterior') return file === 'exterior'
    if (p.mode === 'interior') return file === 'interior'
    if (p.mode === 'engine') return ENGINE.has(group) || id === 'transmission'
    if (p.mode === 'chassis') return CHASSIS.has(group) || file === 'wheels'
    if (file === 'mechanical') return p.showMechanical || p.xray || p.explode > 0.004 || p.assembly !== null
    return true
  }

  /** Move everything one step towards the pose. Returns true while anything is still moving. */
  update(p: Pose, dt: number): boolean {
    const k = 1 - Math.exp(-dt * 5.2)
    let moving = false
    const near = (a: number, b: number) => Math.abs(a - b) < 0.0006
    for (const n of this.nodes.values()) {
      if (!n.part.motion && !n.open) continue
      n.goal = p.open[n.part.id] ?? 0
      if (n.open !== n.goal) { n.open = near(n.open, n.goal) ? n.goal : n.open + (n.goal - n.open) * k; moving = true }
    }
    if (this.explode !== p.explode) { this.explode = near(this.explode, p.explode) ? p.explode : this.explode + (p.explode - this.explode) * k; moving = true }
    if (this.steer !== p.steer) { this.steer = near(this.steer, p.steer) ? p.steer : this.steer + (p.steer - this.steer) * k; moving = true }

    const key = [p.mode, p.wheel, p.xray, p.showMechanical, p.assembly === null, [...p.hidden].join(), p.solo, this.explode > 0.004, this.batches.length].join('|')
    if (!moving && p.assembly === null && !p.spin && key === this.lastKey) return false
    this.lastKey = key
    this.solve(p)
    this.shadowsDirty = true
    return moving || p.assembly !== null || p.spin !== 0
  }

  /** Draw another configuration without moving anything, for side-by-side comparison. */
  show(p: Pose) { this.lastKey = ''; this.solve(p) }

  private solve(p: Pose) {
    const M = new Matrix4(), T = new Matrix4(), axis = new Vector3(), q = new Quaternion(), piv = new Vector3()
    for (const n of this.order) {
      const { part } = n, m = part.motion, W = n.world.identity()
      let lift = this.explode
      if (p.assembly !== null) lift = assemblyLift(part.group, p.assembly)
      const e = part.explode
      W.makeTranslation(e[0] * lift, e[1] * lift, e[2] * lift)
      if (m && n.open) {
        axis.set(...m.axis).normalize(); piv.set(...part.pivot)
        if (m.kind === 'slide') W.multiply(T.makeTranslation(axis.x * m.amount * n.open, axis.y * m.amount * n.open, axis.z * m.amount * n.open))
        else W.multiply(T.makeTranslation(piv.x, piv.y, piv.z)).multiply(M.makeRotationFromQuaternion(q.setFromAxisAngle(axis, (m.amount * n.open * Math.PI) / 180))).multiply(T.makeTranslation(-piv.x, -piv.y, -piv.z))
      }
      if (part.id === 'steering_wheel' && this.steer) this.turn(W, part.pivot, m?.axis ?? [-0.92, 0.38, 0], this.steer * 2.2)
      const c = part.file === 'wheels' ? CORNERS.find((x) => part.id.endsWith(x.id)) : undefined
      if (c) {
        if (c.front && this.steer) this.turn(W, [c.x, WHEEL_Y, c.z], [0, 1, 0], this.steer * 0.52)
        if (p.spin && !part.id.startsWith('brake_caliper')) this.turn(W, [c.x, WHEEL_Y, c.z], [0, 0, 1], -p.spin)
      }
      if (n.parent) W.premultiply(n.parent.world)
      n.shown = false
      for (const i of n.items) {
        const on = this.visible(n, p, i.variant)
        if (on) n.shown = true
        i.batch.mesh.setMatrixAt(i.instance, W)
        i.batch.mesh.setVisibleAt(i.instance, on && !i.own)
        if (i.own) { i.own.visible = on; i.own.matrix.copy(W) }
      }
    }
    if (this.xrayOn !== p.xray) {
      this.xrayOn = p.xray
      for (const b of this.batches) if (b.file === 'exterior' || b.file === 'interior') { b.mesh.material = p.xray ? this.ghost : b.material; b.mesh.castShadow = !p.xray && !b.glass; b.mesh.renderOrder = p.xray ? 3 : b.glass ? 2 : 0 }
    }
  }
  private turn(W: Matrix4, at: readonly number[], axis: readonly number[], angle: number) {
    const q = new Quaternion().setFromAxisAngle(new Vector3(...(axis as [number, number, number])).normalize(), angle)
    W.multiply(new Matrix4().makeTranslation(at[0], at[1], at[2])).multiply(new Matrix4().makeRotationFromQuaternion(q)).multiply(new Matrix4().makeTranslation(-at[0], -at[1], -at[2]))
  }

  /** Give single panels their own paint. */
  paintPanels(ids: string[]) {
    const want = new Set(ids)
    for (const n of this.nodes.values()) for (const i of n.items) {
      if (!i.paint) continue
      const on = want.has(n.part.id)
      if (on && !i.own) {
        const m = new Mesh(i.geometry, this.mats.panel(n.part.id)); m.matrixAutoUpdate = false; m.castShadow = m.receiveShadow = true; m.layers.enable(1)
        i.own = m; this.root.add(m)
      } else if (!on && i.own) { i.own.removeFromParent(); i.own = undefined }
    }
    this.lastKey = ''
  }

  /** Mesh for a part that needs a picture of its own, such as a display. Takes it out of the shared batch. */
  takeOut(id: string, material: string, make: (g: BufferGeometry) => Mesh): Mesh | null {
    const i = this.nodes.get(id)?.items.find((x) => x.material === material)
    if (!i) return null
    const m = make(i.geometry); m.matrixAutoUpdate = false; m.layers.enable(2)
    i.own = m; this.root.add(m); this.lastKey = ''
    return m
  }

  mark(selected: string | null, hovered: string | null) {
    const key = `${selected}|${hovered}`
    if (key !== this.marked) {
      this.marked = key; this.marks.clear()
      for (const [id, mat] of [[selected, this.glow], [hovered !== selected ? hovered : null, this.hoverGlow]] as const) {
        if (!id) continue
        for (const i of this.nodes.get(id)?.items ?? []) {
          const m = new Mesh(i.geometry, mat); m.matrixAutoUpdate = false; m.userData = { id, item: i }; m.renderOrder = 6; this.marks.add(m)
        }
      }
    }
    for (const m of this.marks.children) { const n = this.nodes.get(m.userData.id)!, i = m.userData.item as Item; m.matrix.copy(n.world); m.visible = n.shown && (i.own?.visible ?? i.batch.mesh.getVisibleAt(i.instance)) }
  }
  /** Draw the highlight over everything in front of it. */
  through(on: boolean) { this.glow.depthTest = !on }
  pulse(v: number) { this.glow.uniforms.uGain.value = 0.55 + 0.75 * v; this.glow.uniforms.uFloor.value = 0.05 + 0.16 * v }

  /** The closest clickable part under a ray. Ghosted panels let the click through. */
  pick(ray: Ray): { id: string; point: Vector3 } | null {
    const inv = new Matrix4(), r = new Ray(), box = new Box3(), hit = new Vector3()
    let best = Infinity, found: { id: string; point: Vector3 } | null = null
    for (const n of this.nodes.values()) {
      if (!n.shown || !n.part.selectable) continue
      if (this.xrayOn && (n.part.file === 'exterior' || n.part.file === 'interior')) continue
      inv.copy(n.world).invert(); r.copy(ray).applyMatrix4(inv)
      for (const i of n.items) {
        if (!(i.own?.visible ?? i.batch.mesh.getVisibleAt(i.instance))) continue
        if (!r.intersectBox(box.copy(i.geometry.boundingBox!), hit)) continue
        if (hit.distanceTo(r.origin) > best && !box.containsPoint(r.origin)) continue
        const h = this.bvh(i).raycastFirst(r)
        if (h && h.distance < best) { best = h.distance; found = { id: n.part.id, point: h.point.clone().applyMatrix4(n.world) } }
      }
    }
    return found
  }

  /** Bounds of a part where it is now, including open doors and the exploded view. */
  bounds(id: string): Box3 | null {
    const n = this.nodes.get(id)
    return n ? n.box.clone().applyMatrix4(n.world) : null
  }
  /** Box around everything a mode shows, with the parts pulled apart by `amount`. */
  /** How far apart the parts are right now. */
  get apart() { return this.explode }
  /** Where a part will be once the parts have stopped moving apart or together. */
  restBounds(id: string, amount: number): Box3 | null {
    const n = this.nodes.get(id)
    if (!n || Math.abs(this.explode - amount) < 0.002) return this.bounds(id)
    const at = new Vector3()
    for (let k: Node | null = n; k; k = k.parent) at.addScaledVector(new Vector3(...k.part.explode), amount)
    return n.box.isEmpty() ? this.bounds(id) : n.box.clone().translate(at)
  }
  extent(mode: ExplodeMode, amount: number): Box3 {
    const out = new Box3(), pose = { mode, hidden: new Set<string>(), solo: null, xray: false, assembly: null, explode: amount, wheel: '', showMechanical: true } as unknown as Pose, at = new Vector3()
    for (const n of this.nodes.values()) {
      if (!n.items.length || !this.visible(n, pose)) continue
      at.set(0, 0, 0)
      for (let k: Node | null = n; k; k = k.parent) at.addScaledVector(new Vector3(...k.part.explode), amount)
      out.union(n.box.clone().translate(at))
    }
    return out
  }
  stats() {
    let parts = 0
    for (const n of this.nodes.values()) if (n.shown) parts++
    return { batches: this.batches.length, parts }
  }
}
export const isWheel = (id: string) => PART.get(id)?.file === 'wheels'
