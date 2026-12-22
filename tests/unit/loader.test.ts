import { BufferAttribute, BufferGeometry, InterleavedBuffer, InterleavedBufferAttribute, Matrix4, Mesh, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { bake } from '../../src/vehicle/loader'

/** The slow, obvious way, through three's own readers. The fast one must give the same car. */
function plain(mesh: Mesh, m: Matrix4) {
  const g = mesh.geometry, v = new Vector3(), n = g.getAttribute('position').count, P: number[] = [], N: number[] = [], T: number[] = [], C: number[] = []
  for (let i = 0; i < n; i++) {
    P.push(...v.fromBufferAttribute(g.getAttribute('position'), i).applyMatrix4(m).toArray()); N.push(...v.fromBufferAttribute(g.getAttribute('normal'), i).transformDirection(m).toArray())
    T.push(g.getAttribute('uv').getX(i), g.getAttribute('uv').getY(i)); C.push(Math.round(g.getAttribute('color').getX(i) * 255))
  }
  const I = [...g.index!.array]; if (m.determinant() < 0) for (let i = 0; i < I.length; i += 3) [I[i + 1], I[i + 2]] = [I[i + 2], I[i + 1]]
  return { P, N, T, C, I }
}
const rnd = (() => { let s = 5; return () => ((s = (s * 16807) % 2147483647) / 2147483647) })()
function packed() { // whole numbers in one shared array, the way the compressed models arrive
  const n = 60, shared = new InterleavedBuffer(Int16Array.from({ length: n * 4 }, () => (rnd() * 2 - 1) * 32768), 4), g = new BufferGeometry()
  g.setAttribute('position', new InterleavedBufferAttribute(shared, 3, 0, true)); g.setAttribute('normal', new BufferAttribute(Int8Array.from({ length: n * 3 }, () => (rnd() * 2 - 1) * 127), 3, true))
  g.setAttribute('uv', new BufferAttribute(Uint16Array.from({ length: n * 2 }, () => rnd() * 65535), 2, true)); g.setAttribute('color', new BufferAttribute(Uint8Array.from({ length: n * 4 }, () => rnd() * 255), 4, true))
  return g.setIndex(Array.from({ length: n }, (_, i) => i))
}
describe('reading a model', () => {
  const moved = new Matrix4().makeRotationY(0.7).scale(new Vector3(2, 1.4, 0.6)).setPosition(1, 2, 3)
  it.each([['as modelled', moved], ['mirrored', new Matrix4().makeScale(1, 1, -1).multiply(moved)]])('gives the same shape as the slow way: %s', (_, m) => {
    const mesh = new Mesh(packed()), a = plain(mesh, m), b = bake(mesh, m), near = (x: ArrayLike<number>, y: number[]) => { expect(x.length).toBe(y.length); for (let i = 0; i < y.length; i++) expect(Math.abs(x[i] - y[i])).toBeLessThan(2e-5) }
    near(b.getAttribute('position').array, a.P); near(b.getAttribute('normal').array, a.N); near(b.getAttribute('uv').array, a.T)
    expect([...b.getAttribute('color').array].filter((_, i) => i % 4 === 0)).toEqual(a.C); expect([...b.index!.array]).toEqual(a.I)
  })
})
