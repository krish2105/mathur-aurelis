import { useEffect } from 'react'
import { useApp } from '../app/store'

/** Undo, redo and Escape. */
export function useShortcuts() {
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      const s = useApp.getState()
      if ((e.target as HTMLElement).closest?.('input, textarea, select, dialog')) return
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); if (e.shiftKey) s.redo(); else s.undo() }
      if (e.key === 'Escape') { if (s.compare) s.set({ compare: null }); else if (s.selected) s.set({ selected: null, solo: null }) }
    }
    addEventListener('keydown', key); return () => removeEventListener('keydown', key)
  }, [])
}
