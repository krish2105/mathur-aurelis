import { Box3, Vector3 } from 'three'
import { PART } from '../data/parts'

/**
 * A camera position as an orbit: what it looks at, from which heading and height, how far away.
 * yaw 0 is in front of the car, 90 its left side, 180 behind it. Degrees and metres.
 */
export interface View { target: [number, number, number]; yaw: number; pitch: number; dist: number; fov: number; inside?: boolean; fit?: number }
export interface NamedView extends View { id: string; label: string; place: 'outside' | 'detail' | 'inside' }

/** Stand at a point inside the car and look towards another. Points are x forward, y up, z right. */
export function lookFrom(eye: [number, number, number], at: [number, number, number], fov: number): View {
  const d = new Vector3(...eye).sub(new Vector3(...at)).normalize()
  return { target: eye, yaw: (Math.atan2(-d.z, d.x) * 180) / Math.PI, pitch: (Math.asin(d.y) * 180) / Math.PI, dist: 0.02, fov, inside: true }
}

export const VIEWS: NamedView[] = [
  { id: 'front34', label: 'Three-quarter front', place: 'outside', target: [0.05, 0.66, 0], yaw: 33, pitch: 7, dist: 8.3, fov: 28 },
  { id: 'front', label: 'Front', place: 'outside', target: [0, 0.7, 0], yaw: 0, pitch: 4, dist: 8.2, fov: 24, fit: 0.55 },
  { id: 'side', label: 'Side', place: 'outside', target: [0, 0.7, 0], yaw: 90, pitch: 3, dist: 9.2, fov: 28 },
  { id: 'rear34', label: 'Three-quarter rear', place: 'outside', target: [-0.05, 0.68, 0], yaw: 146, pitch: 8, dist: 8.3, fov: 28 },
  { id: 'rear', label: 'Rear', place: 'outside', target: [0, 0.72, 0], yaw: 180, pitch: 5, dist: 8.2, fov: 24, fit: 0.55 },
  { id: 'top', label: 'Top', place: 'outside', target: [0, 0.7, 0], yaw: 90, pitch: 82, dist: 9.6, fov: 30 },
  { id: 'grille', label: 'Grille and emblem', place: 'detail', target: [2.42, 0.68, 0], yaw: 16, pitch: 7, dist: 2.3, fov: 30, fit: 0.5 },
  { id: 'headlamp', label: 'Headlight', place: 'detail', target: [2.25, 0.75, -0.72], yaw: 38, pitch: 7, dist: 1.7, fov: 28, fit: 0.4 },
  { id: 'wheel', label: 'Wheel', place: 'detail', target: [1.6, 0.4, -0.85], yaw: 74, pitch: 4, dist: 2.3, fov: 28, fit: 0.4 },
  { id: 'tail', label: 'Tail light', place: 'detail', target: [-2.36, 0.83, -0.62], yaw: 150, pitch: 8, dist: 2.1, fov: 28, fit: 0.45 },
  { id: 'engine', label: 'Engine bay', place: 'detail', target: [1.5, 0.72, 0], yaw: 22, pitch: 38, dist: 3.2, fov: 32, fit: 0.5 },
  { id: 'boot', label: 'Boot', place: 'detail', target: [-2.05, 0.75, 0], yaw: 168, pitch: 26, dist: 3.4, fov: 32, fit: 0.5 },
  { ...lookFrom([-0.4, 1.14, -0.4], [0.9, 0.78, -0.3], 62), id: 'driver', label: 'Driver', place: 'inside' },
  { ...lookFrom([-0.4, 1.14, 0.4], [0.9, 0.78, 0.2], 62), id: 'passenger', label: 'Front passenger', place: 'inside' },
  { ...lookFrom([-1.28, 1.12, 0.36], [0.2, 0.84, -0.05], 64), id: 'rear_seat', label: 'Rear seat', place: 'inside' },
  { ...lookFrom([-0.62, 1.12, 0], [0.9, 0.7, 0], 60), id: 'dash', label: 'Dashboard', place: 'inside' },
  { ...lookFrom([0.1, 1.17, 0], [-1.5, 0.72, 0], 66), id: 'lounge', label: 'Rear cabin', place: 'inside' },
]
export const viewOf = (id: string): NamedView => VIEWS.find((v) => v.id === id) ?? VIEWS[0]

const OUT = { front: 24, rear: 156 }
/** Choose a sensible close-up for any part from where it sits on the car. */
export function viewForPart(id: string, box: Box3, exploded: boolean): View {
  const part = PART.get(id)!
  const c = box.getCenter(new Vector3()), s = box.getSize(new Vector3()), size = s.length()
  const target: [number, number, number] = [c.x, c.y, c.z]
  if (id === 'boot_interior' && !exploded) return viewOf('boot')
  // a seat is best seen from the dashboard, or from between the front seats
  if (/^(front|rear)_seat_(left|right)$/.test(id) && !exploded) return lookFrom(id[0] === 'f' ? [0.56, 1.16, c.z * -0.25] : [-0.36, 1.14, c.z * -0.2], [c.x, c.y - 0.02, c.z * 0.9], 66)
  const inside = part.file === 'interior' && !exploded
  if (inside) {
    // stand in the empty middle of the cabin, on the opposite side of the part
    const rear = c.x < -0.75
    const eye: [number, number, number] = rear ? [0.05, 1.12, c.z * -0.25] : [-0.72, 1.12, Math.abs(c.z) > 0.55 ? c.z * -0.3 : c.z * 0.45]
    if (c.y > 1.2) eye[1] = 0.9
    const d = Math.max(0.35, new Vector3(...eye).distanceTo(c))
    return lookFrom(eye, target, Math.min(68, Math.max(22, (2 * Math.atan((size * 0.72) / d) * 180) / Math.PI)))
  }
  const left = c.z < -0.12, right = c.z > 0.12
  let yaw = c.x > 1.9 ? OUT.front : c.x < -1.9 ? OUT.rear : 68
  if (c.x > 0.4 && c.x <= 1.9) yaw = 52
  if (c.x < -0.6 && c.x >= -1.9) yaw = 118
  if (right) yaw = -yaw
  else if (!left && c.x > 1.9) yaw = 14
  else if (!left && c.x < -1.9) yaw = 166
  const flat = s.y < 0.3 * Math.max(s.x, s.z)
  let pitch = c.y > 0.95 ? 24 : c.y < 0.35 ? 8 : 11
  if (flat && !['front', 'rear', 'lighting', 'brand'].includes(part.group)) pitch = 38
  if (['engine', 'electrical', 'transmission'].includes(part.group)) pitch = 32
  if (part.group === 'wheels' || part.group === 'brakes') { yaw = (right ? -1 : 1) * (c.x > 0 ? 72 : 104); pitch = 5 }
  return { target, yaw, pitch, dist: Math.max(0.75, size * 1.95), fov: 30, fit: 0.45 }
}
