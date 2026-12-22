import { Component, useRef, useState, type ReactNode } from 'react'
import { Emblem } from '../brand/Wordmark'
import { Button } from '../components/ui'
import { Labels } from '../exploded-view/Labels'
import { studioOf } from '../lighting/studios'
import { CompareOverlay } from '../paint-configurator/CompareOverlay'
import { PartPanel } from '../popups/PartPanel'
import { SECTIONS } from '../scroll-experience/sections'
import { Story, StoryNav } from '../scroll-experience/Story'
import { PartsTree, partName } from '../selection/PartsTree'
import { Configure } from './Configure'
import { Dock } from './Dock'
import { Header, setMode } from './Header'
import { useFreeArea } from '../hooks/useFreeArea'
import { useHash } from '../hooks/useHash'
import { useShortcuts } from '../hooks/useShortcuts'
import { Viewer, stageRef } from './Viewer'
import { useApp, shownStudio } from './store'

/** Notices when the 3D view cannot start, for example because the browser has switched 3D off. */
class Guard extends Component<{ children: ReactNode; onFail: () => void }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  componentDidCatch() { this.props.onFail() }
  render() { return this.state.failed ? null : this.props.children }
}

/** Stands in for the whole page when there is no 3D. */
function NoView() {
  return (
    <main className="fatal">
      <img src="./images/car.webp" width={1600} height={900} alt="The Mathur Aurelis in white, seen from the front left" />
      <h1>3D is switched off in this browser</h1>
      <p>So the car can only be shown as a picture here. Browsers and apps turn 3D off after a graphics fault. Quit this one completely and open it again, or open the page in another browser.</p>
      <Button kind="primary" onClick={() => location.reload()}>Try again</Button>
    </main>
  )
}

export function App() {
  const s = useApp(), panel = useRef<HTMLElement>(null), [failed, setFailed] = useState(false)
  useShortcuts(); useHash()
  const story = s.mode === 'story', showPanel = !story && !s.compare
  useFreeArea(panel, [showPanel, s.panelOpen, s.mode])
  if (failed) return <NoView />
  const waiting = s.error ? null : !s.ready.exterior || !s.ready.wheels
  const share = ((s.loading.exterior ?? 0) * 0.8 + (s.loading.wheels ?? 0) * 0.2) * 100
  return (
    <div className="app" data-mode={s.mode} data-tone={studioOf(shownStudio(s)).dark ? 'dark' : 'light'} data-sheet={s.panelOpen}>
      <div className="scroller" tabIndex={story ? 0 : -1}>
        <div className="canvas"><Guard onFail={() => setFailed(true)}><Viewer /></Guard></div>
        {story && <Story />}
      </div>
      <Header />
      {story && <StoryNav />}
      {!story && !s.compare && <Dock />}
      <Labels />
      {showPanel && (
        <aside ref={panel} className={`panel ${s.mode}`} aria-label={s.mode === 'configure' ? 'Configurator' : 'Parts and information'}>
          <button type="button" className="handle" aria-expanded={s.panelOpen} onClick={() => s.set({ panelOpen: !s.panelOpen })}><i /><span>{s.panelOpen ? 'Hide panel' : s.mode === 'configure' ? 'Show choices' : s.selected ? partName(s.selected) : 'Show parts'}</span></button>
          {s.mode === 'configure' ? <Configure /> : s.selected ? <PartPanel id={s.selected} /> : <PartsTree />}
        </aside>)}
      {!story && !s.compare && <div className="return"><Button icon="back" onClick={() => setMode('story')}>Back to {['the story', 'Front design', 'Exterior details', 'the cabin', 'Engineering', 'Craftsmanship', 'the paint story', 'Personalisation', 'Exploded view', 'the final reveal'][s.storyIndex] ?? SECTIONS[0].title}</Button></div>}
      {s.compare && <CompareOverlay compare={s.compare} />}
      {waiting !== null && <div className="loading" data-done={!waiting} role="status" aria-label="Loading the car"><Emblem size={72} /><div className="bar"><i style={{ width: `${share}%` }} /></div><p>{waiting ? 'Bringing the car in' : 'Ready'}</p></div>}
      {s.error && <div className="problem" role="alert"><p>{s.error}</p><Button kind="primary" onClick={() => stageRef.current?.retry()}>Try again</Button><Button onClick={() => s.set({ error: null })}>Close</Button></div>}
      {!waiting && !story && !s.ready.interior && !s.error && <p className="later" role="status">Adding the cabin</p>}
      <div className="toast" role="status" data-show={!!s.toast}>{s.toast}</div>
    </div>
  )
}
