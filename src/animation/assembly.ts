const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2)
const ORDER: Record<string, number> = { chassis: 0, suspension: 0.08, electrical: 0.12, transmission: 0.16, engine: 0.2, brakes: 0.28, interior: 0.36, body: 0.5, glass: 0.62, doors: 0.6, front: 0.7, rear: 0.7, lighting: 0.76, brand: 0.84, wheels: 0.34 }

/** How far a part still is from its place while the car builds itself. `t` runs from 0 to 1. */
export function assemblyLift(group: string, t: number) {
  const start = (ORDER[group] ?? 0.5) * 0.72
  return (1 - ease(Math.min(1, Math.max(0, (t - start) / 0.3)))) * 1.35
}
