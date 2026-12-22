import { BufferAttribute, BufferGeometry, Matrix4, Mesh, type Vector3, type InterleavedBufferAttribute, type Object3D } from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import sizes from '../data/models.json'
import { CORNERS, WHEEL_Y } from '../data/parts'
import type { PartFile } from '../data/types'

/** One material of one part, with its geometry already in car coordinates. */
export interface Prim { part: string; material: string; geometry: BufferGeometry; variant?: string }
export type PrimBox = { min: Vector3; max: Vector3 }

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
type Attr = BufferAttribute | InterleavedBufferAttribute

/** Where an attribute keeps its numbers, and what turns them into real values. Compressed models store whole numbers. */
function raw(a: Attr) {
  const inter = (a as InterleavedBufferAttribute).isInterleavedBufferAttribute, d = (inter ? (a as InterleavedBufferAttribute).data.array : (a as BufferAttribute).array) as unknown as Float32Array & { BYTES_PER_ELEMENT: number }
  const signed = d instanceof (Int8Array as never) || d instanceof (Int16Array as never), bits = d.BYTES_PER_ELEMENT * 8
  return { d, step: inter ? (a as InterleavedBufferAttribute).data.stride : a.itemSize, at: inter ? (a as InterleavedBufferAttribute).offset : 0, k: !a.normalized || (d as unknown) instanceof Float32Array ? 1 : 1 / (2 ** (signed ? bits - 1 : bits) - 1) }
}

/** Copy a compressed mesh into plain arrays in car space. `flip` mirrors it and turns the faces round. Works on the arrays directly: this runs for every vertex of the car while the page is opening. */
export function bake(mesh: Mesh, matrix: Matrix4): BufferGeometry {
  const g = mesh.geometry, uv = g.getAttribute('uv') as Attr | undefined, col = g.getAttribute('color') as Attr | undefined
  const p = raw(g.getAttribute('position') as Attr), q = raw(g.getAttribute('normal') as Attr), n = g.getAttribute('position').count
  const P = new Float32Array(n * 3), N = new Float32Array(n * 3), T = new Float32Array(n * 2), C = new Uint8Array(n * 4).fill(255), m = matrix.elements
  for (let i = 0, a = p.at, b = q.at, o = 0; i < n; i++, a += p.step, b += q.step, o += 3) {
    let x = Math.max(p.d[a] * p.k, p.k < 1 ? -1 : -Infinity), y = Math.max(p.d[a + 1] * p.k, p.k < 1 ? -1 : -Infinity), z = Math.max(p.d[a + 2] * p.k, p.k < 1 ? -1 : -Infinity)
    P[o] = m[0] * x + m[4] * y + m[8] * z + m[12]; P[o + 1] = m[1] * x + m[5] * y + m[9] * z + m[13]; P[o + 2] = m[2] * x + m[6] * y + m[10] * z + m[14]
    x = q.d[b]; y = q.d[b + 1]; z = q.d[b + 2]
    const u = m[0] * x + m[4] * y + m[8] * z, v = m[1] * x + m[5] * y + m[9] * z, w = m[2] * x + m[6] * y + m[10] * z, l = 1 / (Math.sqrt(u * u + v * v + w * w) || 1)
    N[o] = u * l; N[o + 1] = v * l; N[o + 2] = w * l
  }
  if (uv) { const r = raw(uv); for (let i = 0, a = r.at; i < n; i++, a += r.step) { T[i * 2] = r.d[a] * r.k; T[i * 2 + 1] = r.d[a + 1] * r.k } }
  if (col) { const r = raw(col); for (let i = 0, a = r.at; i < n; i++, a += r.step) C[i * 4] = C[i * 4 + 1] = C[i * 4 + 2] = Math.round(r.d[a] * r.k * 255) }
  const src = g.index!.array, I = new Uint32Array(src), flip = matrix.determinant() < 0
  if (flip) for (let i = 0; i < I.length; i += 3) { I[i + 1] = src[i + 2]; I[i + 2] = src[i + 1] }
  const out = new BufferGeometry()
  out.setAttribute('position', new BufferAttribute(P, 3)).setAttribute('normal', new BufferAttribute(N, 3))
  out.setAttribute('uv', new BufferAttribute(T, 2)).setAttribute('color', new BufferAttribute(C, 4, true))
  out.setIndex(new BufferAttribute(I, 1))
  out.computeBoundingBox(); out.computeBoundingSphere()
  return out
}

export async function loadPrims(file: PartFile, lite: boolean, known: (id: string) => boolean, onProgress: (share: number) => void): Promise<Prim[]> {
  const name = (lite ? `${file}-lite` : file) as keyof typeof sizes
  const total = sizes[name] ?? 0
  const gltf = await loader.loadAsync(`./models/${name}.glb`, (e) => onProgress(Math.min(0.95, e.loaded / (total || e.total || Infinity))))
  gltf.scene.updateMatrixWorld(true)
  const found: { id: string; mesh: Mesh }[] = []
  gltf.scene.traverse((o) => {
    if (!(o as Mesh).isMesh) return
    let owner: Object3D | null = o
    while (owner && !known(owner.name)) owner = owner.parent
    if (owner) found.push({ id: owner.name, mesh: o as Mesh })
    else console.warn('Unknown object in', name, o.name)
  })
  const matName = (m: Mesh) => (Array.isArray(m.material) ? m.material[0] : m.material).name
  if (file !== 'wheels') return found.map(({ id, mesh }) => ({ part: id, material: matName(mesh), geometry: bake(mesh, mesh.matrixWorld) }))

  // Wheels are modelled once, facing the left side. Mirror them for the right, and turn rear calipers to face forward.
  const out: Prim[] = []
  for (const { id, mesh } of found) {
    const cache = new Map<string, BufferGeometry>()
    for (const c of CORNERS) {
      const sx = id === 'brake_caliper' && !c.front ? -1 : 1, key = `${sx}${c.side}`
      if (!cache.has(key)) cache.set(key, bake(mesh, new Matrix4().makeScale(sx, 1, c.side).multiply(mesh.matrixWorld)))
      const kind = id.startsWith('wheel_') ? 'wheel' : id.startsWith('tyre_') ? 'tyre' : id
      const geometry = cache.get(key)!.clone().translate(c.x, WHEEL_Y, c.z)
      geometry.computeBoundingBox(); geometry.computeBoundingSphere()
      out.push({ part: `${kind}_${c.id}`, material: matName(mesh), geometry, variant: kind === 'wheel' ? id : kind === 'tyre' ? id.replace('tyre_', 'wheel_') : undefined })
    }
  }
  return out
}
