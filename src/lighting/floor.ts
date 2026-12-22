import { CircleGeometry, Color, HalfFloatType, LinearFilter, LinearMipmapLinearFilter, Matrix4, Mesh, PerspectiveCamera, PlaneGeometry, Scene, ShaderMaterial, ShadowMaterial, SphereGeometry, BackSide, TextureLoader, Vector3, WebGLRenderTarget, BufferGeometry, BufferAttribute, LineSegments, type Object3D, type WebGLRenderer } from 'three'
import type { Studio } from './studios'

const TONE = '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>'

/** Floor, backdrop, contact shadow, reflection of the car, light pools and rain. */
export class Ground {
  readonly floor: Mesh<CircleGeometry, ShaderMaterial>
  readonly dome: Mesh<SphereGeometry, ShaderMaterial>
  readonly shadow: Mesh<PlaneGeometry, ShadowMaterial>
  readonly rain: LineSegments<BufferGeometry, ShaderMaterial>
  private target: WebGLRenderTarget | null = null
  private eye = new PerspectiveCamera()
  private goal: Studio | null = null
  private wallGoal = new Color(); private topGoal = new Color(); private floorGoal = new Color()
  private numbers = { uMirror: 0, uLod: 2, uContact: 0.9, uOpen: 0, uWet: 0 }
  contactScale = 1

  constructor(onLoad: () => void) {
    const contact = new TextureLoader().load('./textures/contact.webp', onLoad)
    this.floor = new Mesh(new CircleGeometry(70, 96).rotateX(-Math.PI / 2), new ShaderMaterial({
      transparent: true,
      uniforms: {
        uFloor: { value: new Color('#17120f') }, uWall: { value: new Color('#8a735c') }, uContactMap: { value: contact }, uContact: { value: 0.9 }, uMirrorMap: { value: null }, uMirrorMatrix: { value: new Matrix4() },
        uMirror: { value: 0 }, uLod: { value: 2 }, uOpen: { value: 0 }, uWet: { value: 0 }, uTime: { value: 0 }, uHead: { value: 0 }, uTail: { value: 0 }, uHasMirror: { value: 0 },
      },
      vertexShader: /* glsl */ `
        varying vec3 vW; varying vec4 vM; uniform mat4 uMirrorMatrix;
        void main() { vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vM = uMirrorMatrix * w; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: /* glsl */ `
        varying vec3 vW; varying vec4 vM;
        uniform vec3 uFloor, uWall; uniform sampler2D uContactMap, uMirrorMap;
        uniform float uContact, uMirror, uLod, uOpen, uWet, uTime, uHead, uTail, uHasMirror;
        float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
        float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + 1.), f.x), f.y); }
        vec2 drops(vec2 p, float t) {
          vec2 sum = vec2(0.);
          for (int k = 0; k < 2; k++) {
            vec2 q = p * (2.6 + float(k) * 1.7) + float(k) * 7.3, c = floor(q);
            float h = hash(c + float(k) * 3.1), life = fract(t * (.7 + h * .5) + h);
            vec2 d = fract(q) - (.3 + .4 * vec2(hash(c + 1.7), hash(c + 5.1))); float r = length(d);
            float ring = sin((r - life * .5) * 60.) * smoothstep(.10, .0, abs(r - life * .45)) * (1. - life);
            sum += d / max(r, .02) * ring;
          }
          return sum;
        }
        void main() {
          float r = length(vW.xz);
          vec3 V = normalize(cameraPosition - vW);
          // the floor turns into the wall without an edge, like a photographer's curved backdrop
          // only behind the car: the floor between the viewer and the car stays dark
          float behind = dot(vW.xz, -normalize(cameraPosition.xz + 1e-4)) / max(r, .01);
          float far = smoothstep(3.4, 20., r) * smoothstep(-.75, .35, behind);
          vec3 col = mix(uFloor, uWall, far * far * (3. - 2. * far));
          // light from the softbox above pools on the floor around the car
          col *= 1. + .75 * exp(-dot(vW.xz * vec2(.24, .42), vW.xz * vec2(.24, .42))) * (1. - uOpen);
          // distance from the car: a satin floor reflects the sills clearly and the roof only as a glow
          vec2 q = abs(vW.xz) - vec2(2.3, .72); float gap = length(max(q, 0.));
          vec2 cu = vec2(vW.x / 7.2 + .5, .5 - vW.z / 4.);
          float inside = step(0., cu.x) * step(cu.x, 1.) * step(0., cu.y) * step(cu.y, 1.);
          float dark = texture2D(uContactMap, cu).a * inside * uContact;
          col *= 1. - dark;
          // lamps
          float d = vW.x - 2.45;
          float beam = 0.;
          for (int k = -1; k <= 1; k += 2) { float w = .30 + max(d, 0.) * .23; float o = vW.z - float(k) * .74; beam += exp(-o * o / (w * w)); }
          col += uHead * beam * smoothstep(.1, 1.1, d) * exp(-max(d, 0.) * .34) * vec3(.86, .93, 1.) * (uFloor + .035) * 1.5;
          float b = -vW.x - 2.55; col += uTail * smoothstep(-.05, .3, b) * exp(-max(b, 0.) * 2.2) * exp(-vW.z * vW.z * .9) * vec3(.8, .02, .015) * (uFloor + .03) * 1.6;
          if (uHasMirror > .5) {
            vec2 uv = vM.xy / vM.w;
            float puddle = 1.;
            if (uWet > .001) { // only the rainy studio pays for puddles and ripples
              puddle = mix(1., smoothstep(.30, .62, noise(vW.xz * .9) * .7 + noise(vW.xz * 2.7) * .3), uWet);
              uv += uWet * drops(vW.xz, uTime) * .012;
            }
            float lod = mix(uLod + 1.4 * uWet, uLod, puddle) + gap * mix(1.25, .25, uWet);
            // a few taps spread out like a soft gloss
            vec4 m = vec4(0.); float a = hash(gl_FragCoord.xy * .013) * 6.283;
            for (int i = 0; i < 6; i++) { float k = float(i); float ang = a + k * 2.4; float rad = sqrt((k + .5) / 6.) * exp2(lod) * .0009; m += min(textureLod(uMirrorMap, uv + vec2(cos(ang), sin(ang)) * rad, lod), vec4(1.1)); }
            m /= 6.;
            float fres = mix(.32, 1., pow(1. - max(V.y, 0.), 3.));
            float k = uMirror * fres * mix(.35, 1., puddle) * (1. - smoothstep(2.6, 7., r)) * mix(exp(-gap * .85), 1., uWet * .7);
            col = mix(col, m.rgb + (1. - m.a) * col, k);
          }
          float alpha = mix(1., 1. - smoothstep(4., 15., r), uOpen);
          gl_FragColor = vec4(col, alpha);
${TONE}
          gl_FragColor.rgb += (hash(gl_FragCoord.xy * .37) - .5) / 200.; // hides banding in the soft gradients
        }`,
    }))
    this.floor.renderOrder = -1
    this.dome = new Mesh(new SphereGeometry(78, 48, 32), new ShaderMaterial({
      side: BackSide, depthWrite: false, uniforms: { uWall: this.floor.material.uniforms.uWall, uTop: { value: new Color('#1b1613') } },
      vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: /* glsl */ `
        varying vec3 d; uniform vec3 uWall, uTop;
        float n(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
        void main() { float y = normalize(d).y; vec3 c = mix(uWall, uTop, smoothstep(-.04, .5, y)); gl_FragColor = vec4(c, 1.);
${TONE}
 gl_FragColor.rgb += (n(gl_FragCoord.xy) - .5) / 200.; }`,
    }))
    this.dome.renderOrder = -2; this.dome.frustumCulled = false
    this.shadow = new Mesh(new PlaneGeometry(16, 16).rotateX(-Math.PI / 2), new ShadowMaterial({ opacity: 0.32, depthWrite: false }))
    this.shadow.position.y = 0.003; this.shadow.receiveShadow = true

    const n = 1400, pos = new Float32Array(n * 6), end = new Float32Array(n * 2)
    for (let i = 0; i < n; i++) {
      const x = (Math.random() - 0.5) * 16, y = Math.random() * 7, z = (Math.random() - 0.5) * 16
      pos.set([x, y, z, x, y, z], i * 6); end.set([0, 1], i * 2)
    }
    const g = new BufferGeometry().setAttribute('position', new BufferAttribute(pos, 3)).setAttribute('end', new BufferAttribute(end, 1))
    this.rain = new LineSegments(g, new ShaderMaterial({
      transparent: true, depthWrite: false, uniforms: { uTime: this.floor.material.uniforms.uTime },
      vertexShader: /* glsl */ `attribute float end; uniform float uTime; varying float a;
        void main() { vec3 p = position; float s = 8.5 + fract(p.x * 7.3) * 3.; p.y = mod(p.y - uTime * s, 7.); p.y += end * .16; a = (1. - end) * .16;
          if (abs(p.x) < 2.75 && abs(p.z) < 1.05 && p.y < 1.6) a = 0.; gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.); }`,
      fragmentShader: 'varying float a; void main(){ gl_FragColor = vec4(vec3(.72, .8, .88), a); }',
    }))
    this.rain.frustumCulled = false; this.rain.visible = false; this.rain.renderOrder = 7
  }

  attach(scene: Scene) { scene.add(this.dome, this.floor, this.shadow, this.rain) }

  setStudio(s: Studio, instant: boolean) {
    this.goal = s
    this.wallGoal.set(s.wall); this.topGoal.set(s.ceiling); this.floorGoal.set(s.floor)
    this.numbers = { uMirror: s.mirror, uLod: 3.6 - 3.2 * s.polish, uContact: s.contact, uOpen: s.hdr ? 1 : 0, uWet: s.wet ? 1 : 0 }
    this.dome.visible = !s.hdr
    if (instant) this.update(1e3)
  }
  update(dt: number): boolean {
    if (!this.goal) return false
    const t = 1 - Math.exp(-dt * 4), u = this.floor.material.uniforms, top = this.dome.material.uniforms.uTop.value as Color
    let d = 0
    for (const [c, g] of [[u.uWall.value, this.wallGoal], [u.uFloor.value, this.floorGoal], [top, this.topGoal]] as [Color, Color][]) { d += Math.abs(c.r - g.r) + Math.abs(c.g - g.g) + Math.abs(c.b - g.b); c.lerp(g, t) }
    for (const [k, v] of Object.entries(this.numbers)) { const w = k === 'uContact' ? v * this.contactScale : v; d += Math.abs(u[k].value - w); u[k].value += (w - u[k].value) * t }
    return d > 0.004
  }

  /** Size 0 turns the reflection off. */
  setMirror(size: number) {
    if (size === (this.target?.width ?? 0)) return
    this.target?.dispose(); this.target = null
    if (size) {
      this.target = new WebGLRenderTarget(size, size, { type: HalfFloatType, generateMipmaps: true, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, samples: 0 })
      this.floor.material.uniforms.uMirrorMap.value = this.target.texture
    }
    this.floor.material.uniforms.uHasMirror.value = size ? 1 : 0
  }
  /** Start building the programs the reflection needs for these parts. */
  prepare(gl: WebGLRenderer, scene: Scene, parts: Object3D[]) {
    if (!this.target) return
    this.eye.layers.set(1); gl.setRenderTarget(this.target); for (const p of parts) gl.compile(p, this.eye, scene); gl.setRenderTarget(null)
  }
  /** Draw the car upside down below the floor. Only the outside of the car is drawn. */
  reflect(gl: WebGLRenderer, scene: Scene, camera: PerspectiveCamera) {
    if (!this.target || (this.goal?.mirror ?? 0) <= 0.02 || camera.position.y < 0.05) return
    const e = this.eye, dir = new Vector3(), up = new Vector3(0, 1, 0).applyQuaternion(camera.quaternion)
    camera.getWorldDirection(dir)
    e.position.copy(camera.position).setY(-camera.position.y)
    e.up.set(up.x, -up.y, up.z)
    e.lookAt(e.position.clone().add(new Vector3(dir.x, -dir.y, dir.z)))
    e.projectionMatrix.copy(camera.projectionMatrix); e.projectionMatrixInverse.copy(camera.projectionMatrixInverse)
    e.near = camera.near; e.far = camera.far
    e.updateMatrixWorld(); e.matrixWorldInverse.copy(e.matrixWorld).invert()
    e.layers.set(1)
    ;(this.floor.material.uniforms.uMirrorMatrix.value as Matrix4).set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(e.projectionMatrix).multiply(e.matrixWorldInverse)
    const bg = scene.background, auto = gl.shadowMap.autoUpdate, need = gl.shadowMap.needsUpdate
    scene.background = null; gl.shadowMap.autoUpdate = false; gl.shadowMap.needsUpdate = false
    const old = gl.getClearAlpha(), c = gl.getClearColor(new Color())
    gl.setClearColor(0x000000, 0); gl.setRenderTarget(this.target); gl.clear(); gl.render(scene, e); gl.setRenderTarget(null)
    gl.setClearColor(c, old); scene.background = bg; gl.shadowMap.autoUpdate = auto; gl.shadowMap.needsUpdate = need
  }
}
