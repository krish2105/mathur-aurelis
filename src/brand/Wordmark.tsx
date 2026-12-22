import { EMBLEM_M, EMBLEM_SUN, WORDMARK } from './emblem'

export const Wordmark = ({ height = 18 }: { height?: number }) => (
  <svg viewBox="0 -1 230 34.4" height={height} role="img" aria-label="Mathur" className="wordmark">{WORDMARK.map((d) => <path key={d} d={d} fill="currentColor" />)}</svg>
)
export const Emblem = ({ size = 40 }: { size?: number }) => (
  <svg viewBox="-70 -56 140 110" width={size} height={size * 0.786} aria-hidden="true"><path d={EMBLEM_M} fill="currentColor" /><path d={EMBLEM_SUN} fill="var(--gold)" /></svg>
)
