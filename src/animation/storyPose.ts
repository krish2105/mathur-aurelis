import { MathUtils } from 'three'
import { SECTIONS } from '../scroll-experience/sections'

/** How open, exploded, steered and lit the car is at a scroll position, blended between two sections. */
export function storyPose(p: number) {
  const i = Math.min(SECTIONS.length - 2, Math.floor(p)), t = MathUtils.smoothstep(p - i, 0.18, 0.82), a = SECTIONS[i], b = SECTIONS[i + 1]
  const open: Record<string, number> = {}
  for (const id of new Set([...Object.keys(a.open ?? {}), ...Object.keys(b.open ?? {})])) open[id] = MathUtils.lerp(a.open?.[id] ?? 0, b.open?.[id] ?? 0, t)
  const mix = (k: 'explode' | 'steer' | 'cabin') => MathUtils.lerp(a[k] ?? 0, b[k] ?? 0, t)
  return { open, explode: mix('explode'), steer: mix('steer'), cabin: mix('cabin') }
}
