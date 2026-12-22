import { BackSide, Color, DataTexture, DataUtils, DoubleSide, EquirectangularReflectionMapping, Mesh, PMREMGenerator, PlaneGeometry, Scene, ShaderMaterial, SphereGeometry, Vector3, type PixelFormat, type Texture, type WebGLRenderer } from 'three'
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js'
import type { Studio } from './studios'

export interface Surround { env: Texture; sky: Texture | null }
const cache = new Map<string, Promise<Surround>>()

/** A light panel that is brightest in the middle, like a real softbox. Hard edges look cheap on white paint. */
const panelMaterial = (color: string, power: number, soft: number) => new ShaderMaterial({
  side: DoubleSide, transparent: true, depthWrite: false, uniforms: { c: { value: new Color(color).multiplyScalar(power) }, s: { value: soft } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: 'uniform vec3 c; uniform float s; varying vec2 vUv; void main(){ vec2 d = min(vUv, 1. - vUv) * 2.; vec2 e = smoothstep(vec2(0.), vec2(s), d); gl_FragColor = vec4(c, e.x * e.y); }',
})

function roomScene(s: Studio): Scene {
  const scene = new Scene()
  // The car sees a calmer, greyer room than the eye does. Otherwise brown walls turn white paint to cream.
  const calm = (hex: string, k: number) => { const c = new Color(hex), y = c.r * 0.2126 + c.g * 0.7152 + c.b * 0.0722; return c.lerp(new Color(y, y, y), 0.72).multiplyScalar(k) }
  const amb = calm(s.ambient, s.ambientPower)
  const room = new Mesh(new SphereGeometry(30, 32, 24), new ShaderMaterial({
    side: BackSide, depthWrite: false,
    uniforms: { wall: { value: calm(s.wall, s.fill).add(amb) }, top: { value: calm(s.ceiling, s.fill).add(amb.clone().multiplyScalar(0.6)) }, floor: { value: calm(s.floor, 0.8).add(amb.clone().multiplyScalar(0.25)) } },
    vertexShader: 'varying vec3 d; void main(){ d = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'uniform vec3 wall, top, floor; varying vec3 d; void main(){ float y = normalize(d).y; vec3 c = mix(wall, top, smoothstep(.02, .62, y)); gl_FragColor = vec4(mix(floor, c, smoothstep(-.10, .03, y)), 1.); }',
  }))
  scene.add(room)
  for (const p of s.panels) {
    const m = new Mesh(new PlaneGeometry(p.w, p.h), panelMaterial(p.color ?? '#ffffff', p.power, p.soft ?? 0.4))
    m.position.set(...p.at); m.lookAt(new Vector3(...(p.to ?? [0, 0, 0]))); scene.add(m)
    if (!p.to) { m.rotation.set(Math.PI / 2, 0, 0) }
  }
  return scene
}

/** The same surroundings with their colours calmed and balanced, so paint keeps its own colour. */
function grade(t: DataTexture, [k, r, g, b]: [number, number, number, number]): DataTexture {
  const from = t.image.data as Uint16Array, out = new Uint16Array(from.length), { fromHalfFloat: f, toHalfFloat: h } = DataUtils
  for (let i = 0; i < from.length; i += 4) {
    const R = f(from[i]), G = f(from[i + 1]), B = f(from[i + 2]), y = R * 0.2126 + G * 0.7152 + B * 0.0722
    out[i] = h(Math.min(60000, (y + (R - y) * k) * r)); out[i + 1] = h(Math.min(60000, (y + (G - y) * k) * g)); out[i + 2] = h(Math.min(60000, Math.max(0, (y + (B - y) * k) * b))); out[i + 3] = from[i + 3]
  }
  const c = new DataTexture(out, t.image.width, t.image.height, t.format as PixelFormat, t.type)
  c.colorSpace = t.colorSpace; c.minFilter = t.minFilter; c.magFilter = t.magFilter; c.flipY = t.flipY; c.mapping = t.mapping; c.needsUpdate = true
  return c
}

export function surround(gl: WebGLRenderer, s: Studio, size: number): Promise<Surround> {
  const key = `${s.id}:${size}`
  let job = cache.get(key)
  if (job) return job
  job = (async () => {
    const pm = new PMREMGenerator(gl)
    try {
      if (!s.hdr) return { env: pm.fromScene(roomScene(s), 0, 0.1, 60, { size, position: new Vector3(0, 0.8, 0) }).texture, sky: null }
      const hdr: DataTexture = await new HDRLoader().loadAsync(`./hdri/${s.hdr}.hdr`)
      hdr.mapping = EquirectangularReflectionMapping
      if (!s.grade) return { env: pm.fromEquirectangular(hdr).texture, sky: hdr }
      const light = grade(hdr, s.grade), sky = grade(hdr, [0.85, s.grade[1], s.grade[2], s.grade[3]]), env = pm.fromEquirectangular(light).texture
      light.dispose(); hdr.dispose()
      return { env, sky }
    } finally { pm.dispose() }
  })()
  cache.set(key, job)
  job.catch(() => cache.delete(key))
  return job
}
export function clearSurrounds() { for (const j of cache.values()) void j.then((s) => { s.env.dispose(); s.sky?.dispose() }); cache.clear() }
