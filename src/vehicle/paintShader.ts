import { Color, type MeshPhysicalMaterial, type WebGLProgramParametersWithUniforms } from 'three'
import { FINISHES } from '../data/paints'
import type { Paint } from '../data/types'
import { hexToHsv, hsvToHex } from '../paint-configurator/color'

export interface PaintParams {
  color: Color; pearlColor: Color; shiftColor: Color
  metal: number; rough: number; coat: number; coatRough: number; flake: number; flop: number; pearl: number; shift: number
}
const NUMS = ['metal', 'rough', 'coat', 'coatRough', 'flake', 'flop', 'pearl', 'shift'] as const

/** Turn a named paint into numbers for the shader. */
export function paintParams(p: Paint): PaintParams {
  const f = FINISHES[p.finish], hsv = hexToHsv(p.hex)
  const light = hsv.v > 70 && hsv.s < 14
  // mica: whites glow warm, colours glow towards a lighter neighbour
  const pearlHex = p.tune?.pearlHex ?? (light ? '#F1E6DA' : hsvToHex({ h: hsv.h + 24, s: Math.min(70, hsv.s * 0.75), v: Math.min(100, hsv.v * 1.9 + 14) }))
  const out: PaintParams = {
    color: new Color(p.hex), pearlColor: new Color(pearlHex), shiftColor: new Color(hsvToHex({ h: hsv.h + 58, s: Math.min(100, hsv.s + 12), v: Math.min(100, hsv.v * 1.25 + 8) })),
    metal: f.metal, rough: f.rough, coat: f.coat, coatRough: f.coatRough, flake: f.flake, flop: f.flop, pearl: f.pearl, shift: f.shift,
  }
  if (light) { out.metal *= 0.5; out.flop *= 0.5; out.pearl *= 0.7; out.flake *= 0.75 } // a bright white must stay white
  if (p.tune) {
    out.flake = p.tune.flake; out.pearl = p.tune.pearl
    out.coat = f.coat * (0.25 + 0.75 * p.tune.gloss); out.coatRough = f.coatRough + (1 - p.tune.gloss) * 0.45
  }
  return out
}

export function lerpPaint(a: PaintParams, b: PaintParams, t: number): boolean {
  let d = 0
  for (const k of NUMS) { d += Math.abs(b[k] - a[k]); a[k] += (b[k] - a[k]) * t }
  for (const k of ['color', 'pearlColor', 'shiftColor'] as const) { d += Math.abs(b[k].r - a[k].r) + Math.abs(b[k].g - a[k].g) + Math.abs(b[k].b - a[k].b); a[k].lerp(b[k], t) }
  return d > 0.002
}

export interface PaintUniforms { uFlake: { value: number }; uFlop: { value: number }; uPearl: { value: number }; uShift: { value: number }; uPearlColor: { value: Color }; uShiftColor: { value: Color } }
export const paintUniforms = (): PaintUniforms => ({
  uFlake: { value: 0 }, uFlop: { value: 0 }, uPearl: { value: 0 }, uShift: { value: 0 }, uPearlColor: { value: new Color() }, uShiftColor: { value: new Color() },
})

export function writePaint(m: MeshPhysicalMaterial, u: PaintUniforms, p: PaintParams, flakes: boolean) {
  m.color.copy(p.color); m.metalness = p.metal; m.roughness = p.rough
  m.clearcoat = Math.max(p.coat, 0.0001); m.clearcoatRoughness = p.coatRough // never exactly 0: that would build a second shader
  u.uFlake.value = flakes ? p.flake : 0; u.uFlop.value = p.flop; u.uPearl.value = p.pearl; u.uShift.value = p.shift
  u.uPearlColor.value.copy(p.pearlColor); u.uShiftColor.value.copy(p.shiftColor)
}

const HEAD = /* glsl */ `
varying vec3 vCar;
uniform float uFlake, uFlop, uPearl, uShift;
uniform vec3 uPearlColor, uShiftColor;
vec3 hash3(vec3 p) {
  p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33);
  return fract((p.xxy + p.yxx) * p.zyx);
}`

/**
 * Three layers, as on a real car. The base layer (colour, flakes, pearl) is what we change here.
 * The clear coat on top keeps the smooth normal, so reflections stay sharp above the sparkle.
 */
const BODY = /* glsl */ `
{
  vec3 V = normalize(vViewPosition);
  float facing = saturate(dot(normal, V));
  // flakes sit in the paint, about 0.6 mm apart, and fade before they get smaller than a pixel
  float px = length(fwidth(vCar));
  float lod = clamp(ceil(log2(max(px * 2400., 1.))), 0., 3.);
  float cells = 1700. / exp2(lod);
  float seen = (1. - smoothstep(.5, 1.6, px * cells)) * exp2(-lod * .75);
  vec3 r = hash3(floor(vCar * cells) + 91.7);
  vec3 tilt = (r * 2. - 1.) * uFlake * seen;
  float glint = pow(saturate(1. - length(tilt.xy) * .5), 2.) * step(.86, r.z) * uFlake * seen;
  normal = normalize(normal + tilt * .42);
  // metal flakes lie flat: bright face-on, deeper at the edge
  diffuseColor.rgb *= mix(1. - uFlop, 1. + uFlop * .32, pow(facing, 1.35));
  diffuseColor.rgb *= 1. + glint * .9;
  // mica: a second colour that arrives as the panel turns away
  float turn = pow(1. - facing, 2.1);
  diffuseColor.rgb = mix(diffuseColor.rgb, uPearlColor, uPearl * turn * .62);
  float band = smoothstep(.15, .75, 1. - facing) * (1. - smoothstep(.8, 1., 1. - facing));
  diffuseColor.rgb = mix(diffuseColor.rgb, uShiftColor, uShift * 3.2 * band);
}
#include <lights_physical_fragment>`

export function patchPaint(shader: WebGLProgramParametersWithUniforms, u: PaintUniforms) {
  Object.assign(shader.uniforms, u)
  shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vCar;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvCar = position;')
  shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>${HEAD}`).replace('#include <lights_physical_fragment>', BODY)
}
