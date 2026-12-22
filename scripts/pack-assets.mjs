// Turn the raw Blender exports in build/ into small web files in public/.
// Models: weld, simplify within a tolerance, quantise, compress (meshopt). Pictures: WebP.
import { Logger, NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions'
import { dedup, prune, quantize, reorder, weld } from '@gltf-transform/functions'
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer'
import { existsSync, mkdirSync, renameSync, statSync, writeFileSync } from 'node:fs'

await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready])
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder })
io.setLogger(new Logger(Logger.Verbosity.ERROR))
const only = process.argv.slice(2)
mkdirSync('public/models', { recursive: true })

const tris = (doc) => doc.getRoot().listMeshes().flatMap((m) => m.listPrimitives()).reduce((n, p) => n + (p.getIndices()?.getCount() ?? 0) / 3, 0)
/** ratio: aim for this share of triangles; error: never move the surface by more than this many metres. */
const JOBS = {
  exterior: [{ out: 'exterior', ratio: 0.4, error: 0.0006, bend: 0.02 }, { out: 'exterior-lite', ratio: 0.14, error: 0.004, bend: 0.02 }],
  interior: [{ out: 'interior', ratio: 0.75, error: 0.0006, bend: 0.01 }, { out: 'interior-lite', ratio: 0.3, error: 0.004, bend: 0.01 }],
  mechanical: [{ out: 'mechanical', ratio: 0.75, error: 0.0008, bend: 0.01 }, { out: 'mechanical-lite', ratio: 0.3, error: 0.005, bend: 0.01 }],
  wheels: [{ out: 'wheels', ratio: 0.8, error: 0.0003, bend: 0.01 }, { out: 'wheels-lite', ratio: 0.35, error: 0.002, bend: 0.01 }],
}
/** Remove triangles where neither the shape nor the way it reflects light would change. `bend` is how much normals count. */
const reduce = (ratio, error, bend) => (doc) => {
  for (const mesh of doc.getRoot().listMeshes()) for (const p of mesh.listPrimitives()) {
    const idx = p.getIndices(), pos = p.getAttribute('POSITION'), nor = p.getAttribute('NORMAL')
    if (!idx || !nor || idx.getCount() < 60) continue
    const I = new Uint32Array(idx.getArray()), P = new Float32Array(pos.getArray()), N = new Float32Array(nor.getArray())
    const glossy = /paint|glass|chrome|trim_black/.test(p.getMaterial()?.getName() ?? '')
    const scale = MeshoptSimplifier.getScale(P, 3) // errors are given in metres
    const [out] = MeshoptSimplifier.simplifyWithAttributes(I, P, 3, N, 3, glossy ? [bend, bend, bend] : [bend / 5, bend / 5, bend / 5], null, 3 * Math.floor((I.length * (glossy ? Math.min(1, ratio * 1.25) : ratio)) / 3), (glossy ? error : error * 2) / scale, [])
    p.setIndices(doc.createAccessor().setType('SCALAR').setArray(out).setBuffer(doc.getRoot().listBuffers()[0]))
    idx.dispose()
  }
}
const sizes = {}
await Promise.all(Object.entries(JOBS).map(async ([src, outs]) => {
  const file = `build/${src}.glb`
  if (!existsSync(file) || (only.length && !only.includes(src))) return
  for (const { out, ratio, error, bend } of outs) {
    const doc = await io.read(file), before = tris(doc)
    const steps = [dedup(), weld()]
    steps.push(reduce(ratio, error, bend))
    steps.push(prune({ keepAttributes: true, keepLeaves: false }), reorder({ encoder: MeshoptEncoder }), quantize({ quantizePosition: 15, quantizeNormal: 12, quantizeTexcoord: 16, quantizeColor: 8 }))
    await doc.transform(...steps)
    doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE })
    const path = `public/models/${out}.glb`
    await io.write(path.replace('.glb', '.tmp.glb'), doc); renameSync(path.replace('.glb', '.tmp.glb'), path)
    console.log(out.padEnd(16), String(before).padStart(7), '->', String(tris(doc)).padStart(7), 'triangles', (statSync(path).size / 1e6).toFixed(2), 'MB')
  }
}))
for (const { out } of Object.values(JOBS).flat()) if (existsSync(`public/models/${out}.glb`)) sizes[out] = statSync(`public/models/${out}.glb`).size
writeFileSync('src/data/models.json', JSON.stringify(sizes, null, 1) + '\n')
