import { BufferAttribute, BufferGeometry, Matrix4, Mesh, Vector3, type InterleavedBufferAttribute, type Object3D } from 'three'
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

/** Copy a compressed mesh into plain arrays in car space. `flip` mirrors it and turns the faces round. */
function bake(mesh: Mesh, matrix: Matrix4): BufferGeometry {
  const g = mesh.geometry, pos = g.getAttribute('position') as Attr, nor = g.getAttribute('normal') as Attr
  const uv = g.getAttribute('uv') as Attr | undefined, col = g.getAttribute('color') as Attr | undefined
  const n = pos.count, P = new Float32Array(n * 3), N = new Float32Array(n * 3), T = new Float32Array(n * 2), C = new Uint8Array(n * 4).fill(255)
  const v = new Vector3()
  for (let i = 0; i < n; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(matrix).toArray(P, i * 3)
    v.fromBufferAttribute(nor, i).transformDirection(matrix).toArray(N, i * 3)
    if (uv) { T[i * 2] = uv.getX(i); T[i * 2 + 1] = uv.getY(i) }
    if (col) C[i * 4] = C[i * 4 + 1] = C[i * 4 + 2] = Math.round(col.getX(i) * 255)
  }
  const src = g.index!, I = new Uint32Array(src.count), flip = matrix.determinant() < 0
  for (let i = 0; i < I.length; i += 3) { I[i] = src.getX(i); I[i + 1] = src.getX(i + (flip ? 2 : 1)); I[i + 2] = src.getX(i + (flip ? 1 : 2)) }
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
