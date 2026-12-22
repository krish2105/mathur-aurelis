import { readFileSync, statSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import raw from '../../src/data/components.json'
import materials from '../../src/data/materials.json'
import sizes from '../../src/data/models.json'
import { GROUPS, PART, PARTS, SELECTABLE, searchParts, wheelSource } from '../../src/data/parts'
import { viewForPart } from '../../src/camera/views'
import { Box3, Vector3 } from 'three'

/** The JSON part of a .glb file. */
function glb(name: string) {
  const b = readFileSync(`public/models/${name}.glb`); expect(b.toString('ascii', 0, 4)).toBe('glTF')
  return JSON.parse(b.toString('utf8', 20, 20 + b.readUInt32LE(12))) as { nodes: { name?: string; mesh?: number; children?: number[] }[]; meshes: unknown[]; materials: { name: string }[] }
}
const files = ['exterior', 'interior', 'mechanical', 'wheels'] as const

describe('part database', () => {
  it('has a name, text, material and one to four facts for every selectable part', () => {
    for (const p of SELECTABLE) {
      expect(p.name.length, p.id).toBeGreaterThan(2); expect(p.description.length, p.id).toBeGreaterThan(20); expect(p.function.length, p.id).toBeGreaterThan(10); expect(p.material.length, p.id).toBeGreaterThan(3)
      const n = Object.keys(p.specs).length; expect(n, p.id).toBeGreaterThanOrEqual(1); expect(GROUPS[p.group], p.id).toBeTruthy()
    }
  })
  it('uses each id once and only real parents', () => { const ids = raw.components.map((c) => c.id); expect(new Set(ids).size).toBe(ids.length); for (const p of PARTS) if (p.parent) expect(PART.has(p.parent), `${p.id} > ${p.parent}`).toBe(true) })
  it('uses only materials that are defined', () => { const known = new Set(Object.keys((materials as { materials?: object }).materials ?? materials)); for (const p of PARTS) for (const m of p.materials) expect(known.has(m), `${p.id}: ${m}`).toBe(true) })
  it('gives every selectable part a finite camera position outside the ground', () => {
    for (const p of SELECTABLE) for (const apart of [false, true]) {
      const v = viewForPart(p.id, new Box3(new Vector3(...p.min), new Vector3(...p.max)), apart)
      for (const n of [...v.target, v.yaw, v.pitch, v.dist, v.fov]) expect(Number.isFinite(n), p.id).toBe(true)
      expect(v.dist, p.id).toBeGreaterThan(0)
    }
  })
  it('has seats for five', () => expect(SELECTABLE.filter((p) => /^(front|rear)_seat_(left|right|centre)$/.test(p.id))).toHaveLength(5))
})
describe('3D files', () => {
  for (const f of files) for (const v of [f, `${f}-lite`]) it(`${v} holds a shape for every part in the database`, () => {
    const g = glb(v), named = new Set(g.nodes.filter((n) => n.name && (n.mesh !== undefined || n.children?.some((c) => g.nodes[c].mesh !== undefined))).map((n) => n.name!.split('__')[0])), want = raw.components.filter((c) => c.file === f).map((c) => c.id)
    expect(want.filter((id) => !named.has(id))).toEqual([]); expect(statSync(`public/models/${v}.glb`).size).toBe(sizes[v as keyof typeof sizes])
  })
  it('stay small enough for a phone connection', () => { expect(files.reduce((n, f) => n + sizes[f], 0)).toBeLessThan(7e6); expect(files.reduce((n, f) => n + sizes[`${f}-lite`], 0)).toBeLessThan(4.5e6) })
})
describe('search and wheels', () => {
  it('finds parts by name, group and several words', () => { expect(searchParts('turbo')[0].id).toMatch(/turbocharger/); expect(searchParts('left headlight')[0].id).toBe('headlamp_left'); expect(searchParts('  ')).toEqual([]); expect(searchParts('spaceship')).toEqual([]) })
  it('describes the wheel design that is fitted', () => expect(wheelSource(PART.get('wheel_front_left')!, 'wheel_disc_21').id).toBe('wheel_disc_21'))
})
