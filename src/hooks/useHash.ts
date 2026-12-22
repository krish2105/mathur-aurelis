import { useEffect, useRef } from 'react'
import { setMode } from '../app/Header'
import { useApp, type Mode } from '../app/store'

/** #story, #configure and #explore open that part of the site directly. */
export function useHash() {
  const mode = useApp((s) => s.mode)
  useEffect(() => {
    const read = () => { const h = location.hash.slice(1); if (['story', 'configure', 'explore'].includes(h)) setMode(h as Mode) }
    read(); addEventListener('hashchange', read); return () => removeEventListener('hashchange', read)
  }, [])
  const first = useRef(true)
  useEffect(() => { if (first.current) { first.current = false; return } if (location.hash !== `#${mode}`) history.replaceState(null, '', `#${mode}`) }, [mode])
}
