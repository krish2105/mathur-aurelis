import { DirectionalLight, MathUtils, NeutralToneMapping, PCFShadowMap, PointLight, Raycaster, Scene, Vector2, Vector3, type Object3D, type PerspectiveCamera, type WebGLRenderer } from 'three'
import { CameraRig } from '../camera/rig'
import { viewForPart, viewOf } from '../camera/views'
import { PART, WHEEL_SOURCES } from '../data/parts'
import type { CarConfig, PartFile } from '../data/types'
import { surround } from '../lighting/environment'
import { Ground } from '../lighting/floor'
import { studioOf } from '../lighting/studios'
import { storyPose } from '../animation/storyPose'
import { SECTIONS } from '../scroll-experience/sections'
import { CarMaterials, type LampLevels } from '../vehicle/materials'
import { loadPrims } from '../vehicle/loader'
import { Rig, type Pose } from '../vehicle/rig'
import { Screens } from '../vehicle-parts/screens'
import { useApp, type Quality, shownStudio } from './store'

const LEVELS: Record<Quality, { moving: number; still: number; least: number; mirror: number; shadow: number; env: number; lite: boolean; flakes: boolean }> = {
  high: { moving: 2, still: 2, least: 1.5, mirror: 1024, shadow: 2048, env: 512, lite: false, flakes: true },
  balanced: { moving: 1.5, still: 2, least: 1, mirror: 512, shadow: 1024, env: 256, lite: false, flakes: true },
  performance: { moving: 1, still: 1.5, least: 1, mirror: 0, shadow: 0, env: 256, lite: true, flakes: false },
}
export const reducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches
const touch = () => matchMedia('(pointer: coarse)').matches

/**
 * Owns everything on the 3D side and draws a frame only when something changed.
 * React decides what the car should be; the stage makes it so.
 */
export class Stage {
  readonly mats = new CarMaterials()
  readonly rig = new Rig(this.mats)
  readonly cam: CameraRig
  readonly ground: Ground
  readonly screens: Screens
  readonly key = new DirectionalLight('#fff', 1)
  readonly cabin = new PointLight('#ffefd9', 0, 2.8, 1.5)
  private ray = new Raycaster()
  private lamps: LampLevels = { head: 0, tail: 0, brake: 0, left: 0, right: 0, cabin: 0 }
  private wake: () => void
  private studio = ''
  private exposure = 1
  private exposureGoal = 1
  private spin = 0
  private clock = 0
  private assembly: number | null = null
  private story: number | null = null
  private split = 0.5
  private dpr = 0
  private slow = 0
  private smooth = 0
  private average = 16
  private last = 0
  private stillTimer = 0
  private restTimer = 0
  private beat = 16.7
  private probed = -1e9
  private loads = new Map<PartFile, Promise<void>>()
  private generation = 0
  readonly listeners = new Set<() => void>()
  fps = 0
  frames = 0

  constructor(readonly gl: WebGLRenderer, readonly scene: Scene, readonly camera: PerspectiveCamera, invalidate: () => void) {
    this.wake = invalidate
    this.cam = new CameraRig(camera)
    this.ground = new Ground(invalidate)
    this.screens = new Screens(invalidate)
    this.mats.onChange = invalidate
    gl.toneMapping = NeutralToneMapping
    gl.debug.checkShaderErrors = import.meta.env.DEV // reading the error log makes the page wait for the graphics chip
    gl.shadowMap.enabled = true; gl.shadowMap.type = PCFShadowMap; gl.shadowMap.autoUpdate = false
    this.key.castShadow = true
    const s = this.key.shadow; s.mapSize.set(1024, 1024); s.radius = 5; s.bias = -0.0006; s.normalBias = 0.02
    Object.assign(s.camera, { left: -4.2, right: 4.2, top: 3.4, bottom: -3.4, near: 1, far: 18 })
    this.key.layers.enable(1); this.cabin.layers.enable(1)
    this.cabin.position.set(-0.35, 1.24, 0)
    this.ground.attach(scene)
    scene.add(this.rig.root, this.key, this.key.target, this.cabin)
    const st = useApp.getState()
    this.cam.fly(SECTIONS[0].view, true)
    this.applyConfig(st.config, true)
    this.setQuality(st.quality === 'auto' ? (touch() || (navigator.hardwareConcurrency ?? 8) <= 4 ? 'balanced' : 'high') : st.quality)
  }
  readonly invalidate = () => this.wake()

  // ---------------------------------------------------------------- loading
  load(file: PartFile): Promise<void> {
    const old = this.loads.get(file)
    if (old) return old
    const gen = this.generation, lite = LEVELS[useApp.getState().level].lite
    const progress = (v: number) => { if (gen === this.generation) useApp.setState((s) => ({ loading: { ...s.loading, [file]: v } })) }
    const job = loadPrims(file, lite, (id) => (file === 'wheels' ? WHEEL_SOURCES.some((w) => w.id === id) : PART.has(id)), progress).then(async (prims) => {
      if (gen !== this.generation) return
      const fresh = this.rig.add(file, prims)
      await this.warm(fresh)
      if (gen !== this.generation) return
      this.rig.ready(fresh)
      if (file === 'interior') this.screens.attach(this.rig)
      this.rig.paintPanels(Object.keys(useApp.getState().config.paint.panels))
      progress(1)
      useApp.setState((s) => ({ ready: { ...s.ready, [file]: true } }))
      this.wake()
    }).catch((e) => {
      console.error(e); this.loads.delete(file)
      useApp.setState({ error: file === 'exterior' || file === 'wheels' ? 'The car could not be loaded. Check your connection and try again.' : `The ${file === 'interior' ? 'cabin' : 'engine and chassis'} could not be loaded. Everything else still works.` })
    })
    this.loads.set(file, job)
    return job
  }
  /** Let the browser build the paint, glass and leather programs in the background, so the page never freezes while the car arrives. */
  private async warm(parts: Object3D[]) {
    if (!this.gl.extensions.has('KHR_parallel_shader_compile')) return
    this.ground.prepare(this.gl, this.scene, parts)
    for (const p of parts) this.gl.compile(p, this.camera, this.scene)
    const until = performance.now() + 4000, programs = () => (this.gl.info.programs ?? []) as unknown as { isReady(): boolean }[]
    while (programs().some((p) => !p.isReady()) && performance.now() < until) await new Promise((r) => setTimeout(r, 8))
  }
  retry() { useApp.setState({ error: null }); for (const f of ['exterior', 'wheels', 'interior', 'mechanical'] as const) if (!this.rig.has(f)) void this.load(f) }

  setQuality(q: Quality) {
    const before = useApp.getState().level, L = LEVELS[q]
    const swap = this.rig.has('exterior') && LEVELS[before].lite !== L.lite
    useApp.setState({ level: q })
    this.dpr = this.density(L.moving, L.least)
    this.gl.setPixelRatio(this.dpr)
    this.mats.flakes = L.flakes
    this.ground.setMirror(L.mirror)
    this.key.castShadow = L.shadow > 0; this.ground.shadow.visible = L.shadow > 0
    if (L.shadow && this.key.shadow.mapSize.x !== L.shadow) { this.key.shadow.mapSize.set(L.shadow, L.shadow); this.key.shadow.map?.dispose(); this.key.shadow.map = null }
    this.rig.shadowsDirty = true
    this.studio = ''
    if (swap) { // load the other level of detail
      this.generation++
      const files = [...this.loads.keys()]; this.loads.clear()
      for (const f of files) void this.load(f)
    }
    this.wake()
  }

  private applyStudio(id: string) {
    if (id === this.studio) return
    const first = this.studio === ''
    this.studio = id
    const s = studioOf(id as never), L = LEVELS[useApp.getState().level]
    this.ground.setStudio(s, first)
    this.ground.rain.visible = !!s.wet && L.flakes && !reducedMotion()
    this.key.color.set(s.key.color); this.key.position.set(...s.key.from); this.key.intensity = s.key.power
    this.rig.shadowsDirty = true
    this.exposureGoal = s.exposure; if (first) this.exposure = s.exposure
    void surround(this.gl, s, L.env).then((r) => {
      if (this.studio !== id) return
      this.scene.environment = r.env
      this.scene.background = r.sky; this.scene.backgroundBlurriness = s.sky ?? 0; this.scene.backgroundIntensity = s.skyPower ?? 1
      this.wake()
    }).catch(() => useApp.getState().say('That studio could not be loaded'))
  }

  // ---------------------------------------------------------------- the car
  applyConfig(c: CarConfig, instant = false) {
    this.mats.apply(c, instant)
    this.rig.paintPanels(Object.keys(c.paint.panels))
    this.wake()
  }

  private pose(wheel: string): Pose {
    const s = useApp.getState()
    const story = this.story !== null && s.mode === 'story' ? storyPose(this.story) : null
    const open = story ? story.open : s.open
    const explode = story ? story.explode : s.explode
    const bonnet = this.rig.nodes.get('bonnet')!.open
    const p = this.camera.position
    return {
      open, explode, mode: story ? 'complete' : s.explodeMode, steer: story ? story.steer : s.steer, spin: s.spin || this.spin ? this.spin : 0,
      hidden: new Set(s.hidden), solo: story ? null : s.solo, wheel, xray: !story && s.xray, assembly: this.assembly,
      showMechanical: bonnet > 0.01 || (open.bonnet ?? 0) > 0 || p.y < 0.42 || s.hidden.some((id) => PART.get(id)?.file === 'exterior'),
    }
  }
  /** Scroll position of the story, in sections. */
  setStory(p: number) {
    this.story = MathUtils.clamp(p, 0, SECTIONS.length - 1)
    const i = Math.min(SECTIONS.length - 2, Math.floor(this.story)), t = MathUtils.smoothstep(this.story - i, 0.12, 0.88)
    this.cam.blend(SECTIONS[i].view, SECTIONS[i + 1].view, t)
    const side = (k: number) => SECTIONS[k].shift ?? 0
    if (this.cam.portrait) this.cam.shift(0, 0.12); else this.cam.shift(MathUtils.lerp(side(i), side(i + 1), t), 0)
    this.wake()
  }
  resizeTo(w: number, h: number) { this.cam.resize(w, h); this.nudgeStory(); this.wake() }
  /** Redraw the current story position after a sideways drag. */
  nudgeStory() { if (this.story !== null) this.setStory(this.story) }
  leaveStory(): Partial<ReturnType<typeof useApp.getState>> {
    const s = this.story === null ? null : storyPose(this.story)
    this.story = null; this.cam.shift(0, 0)
    if (!s) return {}
    this.cam.goal.yaw = this.cam.now.yaw
    return { open: Object.fromEntries(Object.entries(s.open).map(([k, v]) => [k, Math.round(v)])), explode: s.explode > 0.5 ? 1 : 0 }
  }

  /** Camera that fits everything an exploded mode shows. */
  frameMode(mode: Pose['mode'], amount: number) {
    const file: PartFile = mode === 'interior' ? 'interior' : 'mechanical'
    if (mode !== 'exterior' && !this.rig.has(file)) void this.load(file).then(() => { const s = useApp.getState(); if (s.explodeMode === mode && s.explode === amount && !s.selected) this.frameMode(mode, amount) })
    const b = this.rig.extent(mode, amount)
    if (b.isEmpty()) return
    const c = b.getCenter(new Vector3()), s = b.getSize(new Vector3()), yaw = 42, y = MathUtils.degToRad(yaw)
    const wide = Math.abs(Math.sin(y)) * s.x + Math.abs(Math.cos(y)) * s.z, tall = s.y + 0.3 * (s.x * Math.cos(y) + s.z * Math.sin(y)) * 0.6
    const t = 2 * Math.tan(MathUtils.degToRad(15)), a = 1.62 // the camera rig widens this for narrow windows
    this.cam.fly({ target: [c.x, c.y, c.z], yaw, pitch: 17, dist: Math.max(wide / (t * a), tall / t) * 1.12 + (s.x * Math.cos(y) + s.z * Math.sin(y)) * 0.32, fov: 30 })
    this.wake()
  }
  private autoXray = false
  /** Parts under the bodywork: make the closed car see-through so the part can be seen. */
  reveal(id: string | null) {
    const s = useApp.getState(), part = id ? PART.get(id) : null
    const buried = !!part && part.file === 'mechanical' && s.explode < 0.05 && s.explodeMode === 'complete' && !s.solo
    if (buried && !s.xray) { this.autoXray = true; useApp.setState({ xray: true }) }
    else if (!buried && this.autoXray) { this.autoXray = false; if (s.xray) useApp.setState({ xray: false }) }
    this.rig.through(buried)
  }
  focusPart(id: string) {
    const s = useApp.getState(), box = this.rig.restBounds(id, s.explode)
    if (!box) return
    if (id === 'boot_interior' && s.explode < 0.05) s.toggleOpen('boot_lid', 1)
    this.cam.fly(viewForPart(id, box, s.explode > 0.05 || s.explodeMode === 'interior'))
    this.wake()
  }
  flyTo(id: string) { this.cam.fly(viewOf(id)); this.wake() }

  /** Build the car from its parts. */
  async assemble() {
    if (this.assembly !== null) return
    await Promise.all([this.load('interior'), this.load('mechanical')])
    useApp.setState({ explode: 0, explodeMode: 'complete', xray: false, selected: null })
    if (reducedMotion()) return
    this.assembly = 0
    this.cam.fly({ target: [0, 0.95, 0], yaw: 42, pitch: 14, dist: 11.5, fov: 30 })
    this.wake()
  }
  /** Finish the building animation at once, so a chosen part is where it belongs. */
  finish() { if (this.assembly !== null) { this.assembly = null; this.rig.shadowsDirty = true; this.wake() } }
  get assembling() { return this.assembly !== null }

  pickAt(x: number, y: number) {
    const r = this.gl.domElement.getBoundingClientRect()
    this.ray.setFromCamera(new Vector2(((x - r.left) / r.width) * 2 - 1, -((y - r.top) / r.height) * 2 + 1), this.camera)
    return this.rig.pick(this.ray.ray)
  }
  project(v: Vector3) {
    const r = this.gl.domElement, p = v.clone().project(this.camera)
    return { x: ((p.x + 1) / 2) * r.clientWidth, y: ((1 - p.y) / 2) * r.clientHeight, front: p.z < 1 && p.z > -1 }
  }
  setSplit(v: number) { this.split = MathUtils.clamp(v, 0.06, 0.94); this.wake() }

  // ---------------------------------------------------------------- one frame
  frame(delta: number) {
    const now = performance.now(), gap = now - this.last
    this.last = now
    const dt = Math.min(delta, 0.05), s = useApp.getState(), L = LEVELS[s.level]
    this.clock += dt; this.frames++
    const studio = shownStudio(s)
    if (studio !== this.studio) this.applyStudio(studio)

    if (this.assembly !== null) { this.assembly += dt / 6; if (this.assembly >= 1.02) { this.assembly = null; useApp.getState().go('front34') } }
    if (s.spin) this.spin += dt * 5; else if (this.spin) this.spin = 0
    let busy = s.spin || this.assembly !== null
    const pose = this.pose(s.config.wheels.design)
    if (this.rig.update(pose, dt)) busy = true
    if (!s.compare && this.mats.update(dt)) busy = true
    if (this.cam.update(dt)) busy = true

    // lamps
    const story = this.story !== null && s.mode === 'story' ? storyPose(this.story) : null
    const blink = s.lights.indicators !== 'off' && this.clock % 0.78 < 0.42 ? 1 : 0
    const want: LampLevels = {
      head: s.lights.head ? 1 : 0, tail: s.lights.head ? 1 : 0.05, brake: s.lights.brake ? 1 : 0,
      left: blink && s.lights.indicators !== 'right' ? 1 : 0, right: blink && s.lights.indicators !== 'left' ? 1 : 0,
      cabin: story ? story.cabin : s.lights.cabin || this.cam.inside || Object.entries(s.open).some(([k, v]) => v > 0 && k.startsWith('door')) ? 1 : 0,
    }
    let lamp = 0
    for (const k of Object.keys(want) as (keyof LampLevels)[]) { const e = want[k] - this.lamps[k]; lamp += Math.abs(e); this.lamps[k] += e * (1 - Math.exp(-dt * (k === 'left' || k === 'right' ? 26 : 9))) }
    if (lamp > 0.004) { this.mats.light(this.lamps); busy = true }
    if (s.lights.indicators !== 'off') busy = true
    if (this.cam.inside || (story?.cabin ?? 0) > 0.5) this.screens.start(); else if (this.lamps.cabin < 0.05) this.screens.stop()
    // one small lamp does two jobs: cabin light, or work light over the open engine bay
    const bay = pose.explode < 0.5 && !this.cam.inside ? this.rig.nodes.get('bonnet')!.open : 0
    if (bay > 0.02) { this.cabin.position.set(1.75, 1.42, -0.25); this.cabin.intensity = 5 * bay } else { this.cabin.position.set(-0.35, 1.24, 0); this.cabin.intensity = 0.5 * this.lamps.cabin }
    this.ground.floor.material.uniforms.uHead.value = this.lamps.head * (studioOf(studio).dark ? 0.55 : 0.05)
    this.ground.floor.material.uniforms.uTail.value = this.lamps.tail * (studioOf(studio).dark ? 0.5 : 0.04) + this.lamps.brake * 0.8

    // surroundings
    this.ground.contactScale = MathUtils.clamp(1 - pose.explode * 0.75, 0, 1) * (this.assembly !== null || pose.mode === 'interior' || pose.mode === 'engine' ? 0.2 : 1)
    if (this.ground.update(dt)) busy = true
    const de = this.exposureGoal - this.exposure; this.exposure += de * (1 - Math.exp(-dt * 4)); if (Math.abs(de) > 0.003) busy = true
    this.gl.toneMappingExposure = this.exposure
    const bare = pose.mode === 'engine' || pose.mode === 'chassis' || pose.xray ? 1 : pose.explode * 0.5
    this.mats.bare.value = Math.min(0.88, Math.max(this.rig.apart, pose.solo ? 1 : pose.mode === 'engine' || pose.mode === 'chassis' ? 0.45 : 0))
    const wantEnv = studioOf(studio).env * (1 + 0.9 * bare), dEnv = wantEnv - this.scene.environmentIntensity
    if (Math.abs(dEnv) > 0.004) { this.scene.environmentIntensity += dEnv * (1 - Math.exp(-dt * 5)); busy = true }
    const turn = s.lightTurn * Math.PI * 2 - this.scene.environmentRotation.y
    if (Math.abs(turn) > 0.002) { this.scene.environmentRotation.y += turn * (1 - Math.exp(-dt * 8)); this.scene.backgroundRotation.y = this.scene.environmentRotation.y; busy = true }
    this.ground.floor.material.uniforms.uTime.value = this.clock
    if (this.ground.rain.visible) busy = true

    this.rig.mark(s.selected, s.hovered)
    if (s.selected) { const v = reducedMotion() ? 0.35 : 0.5 + 0.5 * Math.sin(this.clock * 2.6); this.rig.pulse(v); if (!reducedMotion()) busy = true }
    if (this.screens.update(this.clock, dt)) busy = true
    if (this.rig.prepare(3)) busy = true
    if (this.rig.shadowsDirty && L.shadow) { this.gl.shadowMap.needsUpdate = true; this.rig.shadowsDirty = false }

    this.gl.info.autoReset = false; this.gl.info.reset()
    if (s.compare) this.drawCompare(s.compare.a, s.compare.b, pose)
    else { this.ground.reflect(this.gl, this.scene, this.camera); this.gl.render(this.scene, this.camera) }
    for (const f of this.listeners) f()

    this.adapt(busy, gap, L)
    if (busy) this.wake()
  }

  private drawCompare(a: CarConfig, b: CarConfig, pose: Pose) {
    const { gl } = this, w = gl.domElement.clientWidth, h = gl.domElement.clientHeight, x = Math.round(w * this.split)
    gl.setScissorTest(false); gl.clear()
    for (const [c, from, width] of [[a, 0, x], [b, x, w - x]] as const) {
      this.mats.apply(c, true); this.rig.show({ ...pose, wheel: c.wheels.design })
      gl.setScissorTest(false); this.ground.reflect(gl, this.scene, this.camera)
      gl.setScissor(from, 0, width, h); gl.setScissorTest(true); gl.render(this.scene, this.camera)
    }
    gl.setScissorTest(false)
  }

  /**
   * While nothing is being drawn, time how often this screen can show a new picture.
   * Battery savers hold every page to 30 a second. Less detail would not help then, so it must not be taken for a slow device.
   */
  private probe() {
    if (performance.now() - this.probed < 10000) return
    const gaps: number[] = [], drawn = this.frames; let last = 0
    const tick = (t: number) => {
      if (this.frames !== drawn || document.hidden) return
      if (last) gaps.push(t - last)
      last = t
      if (gaps.length < 14) { requestAnimationFrame(tick); return }
      this.beat = Math.min(33.4, gaps.sort((a, b) => a - b)[7]); this.probed = performance.now()
    }
    requestAnimationFrame(tick)
  }

  /** Lower the resolution while a device struggles, and draw one sharp frame when the picture rests. */
  private adapt(busy: boolean, gap: number, L: (typeof LEVELS)[Quality]) {
    clearTimeout(this.stillTimer); clearTimeout(this.restTimer)
    if (!busy) this.restTimer = setTimeout(() => this.probe(), 500) as unknown as number
    const slowAt = Math.max(23, this.beat * 1.38), smoothAt = Math.max(17.6, this.beat * 1.06)
    const max = this.density(L.moving, L.least), still = this.density(L.still, L.least > 1 ? 2 : 1)
    if (busy && gap < 200) {
      this.average += (gap - this.average) * 0.06; this.fps = 1000 / this.average
      if (this.average > slowAt) this.slow++; else { this.slow = Math.max(0, this.slow - 1); this.smooth = this.average < smoothAt ? this.smooth + 1 : 0 }
      const s = useApp.getState()
      if (this.slow > 40 && !document.hidden) {
        this.slow = 0; this.smooth = 0
        if (this.dpr > 0.9) this.resize(Math.max(0.85, this.dpr * 0.82))
        else if (s.quality === 'auto' && s.level !== 'performance') { this.setQuality(s.level === 'high' ? 'balanced' : 'performance'); s.say('Quality adjusted to keep movement smooth') }
      } else if (this.smooth > 240 && this.dpr < max) { this.smooth = 0; this.resize(Math.min(max, this.dpr * 1.12)) }
      if (this.gl.getPixelRatio() !== this.dpr) this.gl.setPixelRatio(this.dpr)
    }
    if (!busy && this.gl.getPixelRatio() < still - 0.01) this.stillTimer = setTimeout(() => { this.gl.setPixelRatio(still); this.last = 0; this.wake() }, 160) as unknown as number
  }
  /** Pixels drawn per CSS pixel. Ordinary screens get extra samples so thin panel gaps stay clean. */
  private density(max: number, least: number) { return Math.min(Math.max(devicePixelRatio, least), max) }
  private resize(v: number) { this.dpr = v; this.gl.setPixelRatio(v) }

  report() {
    const i = this.gl.info
    return { fps: Math.round(this.fps), dpr: +this.gl.getPixelRatio().toFixed(2), calls: i.render.calls, triangles: i.render.triangles, programs: i.programs?.length ?? 0, textures: i.memory.textures, geometries: i.memory.geometries, level: useApp.getState().level, beat: +this.beat.toFixed(1), frames: this.frames, ...this.rig.stats() }
  }
  dispose() { clearTimeout(this.stillTimer); clearTimeout(this.restTimer); for (const f of ['exterior', 'interior', 'mechanical', 'wheels'] as const) this.rig.remove(f); this.screens.dispose() }
}
