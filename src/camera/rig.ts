import { MathUtils, PerspectiveCamera, Vector3 } from 'three'
import type { View } from './views'

interface Orbit { x: number; y: number; z: number; yaw: number; pitch: number; logd: number; fov: number }
const KEYS = ['x', 'y', 'z', 'yaw', 'pitch', 'logd', 'fov'] as const
const rad = MathUtils.degToRad

/**
 * One smooth camera for everything: orbiting outside, looking around inside,
 * scroll-driven moves and close-ups. You steer `goal`; `now` follows it.
 */
export class CameraRig {
  goal: Orbit = { x: 0, y: 0.66, z: 0, yaw: 33, pitch: 7, logd: Math.log(9), fov: 28 }
  now: Orbit = { ...this.goal }
  inside = false
  /** Speed of following: high while dragging, gentle while flying. */
  private speed = 3.4
  private offset = { x: 0, y: 0 }
  private offsetGoal = { x: 0, y: 0 }
  private panel = { x: 0, y: 0 }
  private moved = { x: 0, y: 0 }
  private size = { w: 1, h: 1 }
  private fitK = 1
  private covered: [number, number, number] = [0, 0, 0]
  private base = { dist: 9, fit: 1 }
  drift = 0 // extra yaw from dragging during the scroll story

  constructor(readonly camera: PerspectiveCamera) { camera.near = 0.02; camera.far = 160 }

  /** `right` and `bottom` are pixels covered by panels; the car is centred in what is left. */
  layout(w: number, h: number, right: number, bottom: number, left = 0) {
    this.size = { w, h }; this.covered = [right, bottom, left]
    this.panel = { x: (right - left) / 2, y: bottom / 2 }; this.shift(this.moved.x, this.moved.y)
    const free = Math.max(0.35, (w - right - left) / Math.max(1, h - bottom))
    const old = this.fitK
    const tight = 0.7 + 0.3 * Math.min(1, Math.max(0, (free - 0.5) / 1.1)) // a phone held upright lets the car fill the width
    this.fitK = Math.max(1, (1.62 / free) * tight) * Math.min(1.35, Math.max(1, (h / Math.max(1, h - bottom)) ** 0.9))
    if (!this.inside && old !== this.fitK) this.goal.logd += this.base.fit * Math.log(this.fitK / old)
  }

  resize(w: number, h: number) { this.layout(w, h, ...this.covered) }
  /** Move the picture sideways or up by a share of the window, so words beside the car stay readable. */
  shift(x: number, y: number) { this.moved = { x, y }; this.offsetGoal = { x: this.panel.x - x * this.size.w, y: this.panel.y + y * this.size.h } }
  get portrait() { return this.size.w < 861 }

  fly(v: View, immediate = false, speed = 2.9) {
    this.write(this.goal, v)
    // turn the short way round
    this.now.yaw += Math.round((this.goal.yaw - this.now.yaw) / 360) * 360
    this.speed = speed; this.drift = 0
    if (immediate || matchMedia('(prefers-reduced-motion: reduce)').matches) this.now = { ...this.goal }
  }
  /** Camera between two views, used by the scroll story. */
  blend(a: View, b: View, t: number, speed = 6) {
    const A = { ...this.goal }, B = { ...this.goal }
    this.write(A, a); this.write(B, b)
    B.yaw += Math.round((A.yaw - B.yaw) / 360) * 360
    for (const k of KEYS) this.goal[k] = MathUtils.lerp(A[k], B[k], t)
    this.goal.yaw += this.drift
    this.now.yaw += Math.round((this.goal.yaw - this.now.yaw) / 360) * 360
    this.inside = t < 0.5 ? !!a.inside : !!b.inside
    this.speed = speed
  }
  private write(o: Orbit, v: View) {
    const fit = v.inside ? 0 : v.fit ?? 1
    this.base = { dist: v.dist, fit }
    Object.assign(o, { x: v.target[0], y: v.target[1], z: v.target[2], yaw: v.yaw, pitch: v.pitch, logd: Math.log(v.dist) + fit * Math.log(this.fitK), fov: v.inside ? this.wideFov(v.fov) : v.fov })
    this.inside = !!v.inside
  }
  private wideFov(fov: number) { const a = this.size.w / this.size.h; return a < 1 ? Math.min(84, fov * (1 + (1 - a) * 0.5)) : fov }

  drag(dx: number, dy: number) {
    const k = this.inside ? -this.goal.fov * 0.0032 : 0.24
    this.goal.yaw -= dx * k
    this.goal.pitch = MathUtils.clamp(this.goal.pitch + dy * k * 0.75, this.inside ? -60 : -4, this.inside ? 60 : 88)
    this.speed = 14
  }
  dragStory(dx: number) { this.drift = MathUtils.clamp(this.drift - dx * 0.22, -170, 170) }
  zoom(f: number) {
    if (this.inside) this.goal.fov = MathUtils.clamp(this.goal.fov * f, 18, 84)
    else this.goal.logd = MathUtils.clamp(this.goal.logd + Math.log(f), Math.log(0.45), Math.log(26))
    this.speed = Math.max(this.speed, 9)
  }
  /** Slide the target across the screen (two fingers, or right mouse button). */
  pan(dx: number, dy: number) {
    if (this.inside) return
    const d = Math.exp(this.goal.logd), k = (2 * d * Math.tan(rad(this.goal.fov / 2))) / this.size.h, y = rad(this.goal.yaw)
    this.goal.x = MathUtils.clamp(this.goal.x + Math.sin(y) * dx * k * -1, -3.4, 3.4)
    this.goal.z = MathUtils.clamp(this.goal.z + Math.cos(y) * dx * k * -1, -2.4, 2.4)
    this.goal.y = MathUtils.clamp(this.goal.y + dy * k, 0.1, 2.6)
    this.speed = 14
  }

  update(dt: number): boolean {
    const t = 1 - Math.exp(-dt * this.speed)
    let d = 0
    for (const k of KEYS) { const e = this.goal[k] - this.now[k]; d += Math.abs(e) * (k === 'yaw' || k === 'pitch' || k === 'fov' ? 0.02 : 1); this.now[k] += e * t }
    const o = this.offset, g = this.offsetGoal, to = 1 - Math.exp(-dt * 6)
    d += (Math.abs(g.x - o.x) + Math.abs(g.y - o.y)) * 0.002
    o.x += (g.x - o.x) * to; o.y += (g.y - o.y) * to
    this.place()
    return d > 0.0012
  }
  snap() { this.now = { ...this.goal }; this.offset = { ...this.offsetGoal }; this.place() }

  private place() {
    const { now, camera } = this, y = rad(now.yaw), p = rad(MathUtils.clamp(now.pitch, -89, 89)), d = Math.exp(now.logd)
    camera.position.set(now.x + d * Math.cos(p) * Math.cos(y), Math.max(0.09, now.y + d * Math.sin(p)), now.z - d * Math.cos(p) * Math.sin(y))
    camera.lookAt(new Vector3(now.x, now.y, now.z))
    camera.fov = now.fov
    camera.near = d < 0.5 ? 0.02 : 0.08
    camera.setViewOffset(this.size.w, this.size.h, this.offset.x, this.offset.y, this.size.w, this.size.h)
    camera.updateProjectionMatrix(); camera.updateMatrixWorld()
  }
}
