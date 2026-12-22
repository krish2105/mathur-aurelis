import { useGSAP } from '@gsap/react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { useRef } from 'react'
import { onStage, stageRef } from '../app/Viewer'
import { useApp } from '../app/store'
import { Button } from '../components/ui'
import { inspectEngine } from '../popups/actions'
import { setExplode } from '../exploded-view/ExplodeControls'
import { SECTIONS, type Section } from './sections'

gsap.registerPlugin(ScrollTrigger, useGSAP)

/** Leave the story, keeping the car exactly as it is on screen. */
export function leaveTo(patch: Parameters<ReturnType<typeof useApp.getState>['set']>[0], after?: () => void) {
  const left = stageRef.current?.leaveStory() ?? {}
  useApp.getState().set({ ...left, ...patch, panelOpen: true })
  after?.()
}
const s = () => useApp.getState()
const RUN: Record<NonNullable<Section['action']>['run'], () => void> = {
  paint: () => leaveTo({ mode: 'configure', tab: 'paint', explode: 0 }), personalise: () => leaveTo({ mode: 'configure', tab: 'summary', explode: 0 }),
  interior: () => leaveTo({ mode: 'explore', explode: 0 }, () => s().go('lounge')), engine: () => leaveTo({ mode: 'explore' }, inspectEngine),
  explode: () => leaveTo({ mode: 'explore' }, () => setExplode('complete', 1)), explore: () => leaveTo({ mode: 'explore', explode: 0, open: {} }, () => s().go('front34')),
}

const scroller = () => document.querySelector<HTMLElement>('.scroller')!
/** Scroll to a section. */
export function toSection(i: number, smooth = true) {
  const el = scroller()
  el.scrollTo({ top: ((el.scrollHeight - el.clientHeight) * i) / (SECTIONS.length - 1), behavior: smooth && !matchMedia('(prefers-reduced-motion: reduce)').matches ? 'smooth' : 'instant' })
}

/** The words. They sit in the scrolling area, above the fixed picture of the car. */
export function Story() {
  const root = useRef<HTMLDivElement>(null)

  useGSAP(() => {
    const el = scroller()
    toSection(s().storyIndex, false)
    let st: ScrollTrigger | undefined // made when the 3D view is ready, so it has to be removed by hand
    const off = onStage((stage) => {
      st = ScrollTrigger.create({
        scroller: el, trigger: root.current, start: 'top top', end: 'bottom bottom', scrub: true,
        onUpdate: (t) => { const p = t.progress * (SECTIONS.length - 1); stage.setStory(p); const i = Math.round(p); if (i !== s().storyIndex) s().set({ storyIndex: i }) },
      })
      stage.setStory(st.progress * (SECTIONS.length - 1))
    })
    const mm = gsap.matchMedia()
    mm.add('(prefers-reduced-motion: no-preference)', () => {
      gsap.utils.toArray<HTMLElement>('.story-text').forEach((t, i) => {
        if (i) gsap.fromTo(t, { autoAlpha: 0, y: 56 }, { autoAlpha: 1, y: 0, ease: 'none', scrollTrigger: { scroller: el, trigger: t.parentElement, start: 'top 62%', end: 'top 14%', scrub: true } })
        if (i < SECTIONS.length - 1) gsap.fromTo(t, { opacity: 1 }, { opacity: 0, ease: 'none', immediateRender: false, scrollTrigger: { scroller: el, trigger: t.parentElement, start: 'bottom 78%', end: 'bottom 42%', scrub: true } })
      })
    })
    return () => { off(); st?.kill(); mm.revert() }
  }, { scope: root })

  return (
    <div ref={root} className="story">
      {SECTIONS.map((x, i) => (
        <section key={x.id} id={`section-${x.id}`} className={`story-section ${x.side}`} aria-label={x.title}>
          <div className="story-text">
            {i === 0 ? <h1>{x.title}</h1> : <h2>{x.title}</h2>}
            <p>{x.body}</p>
            {x.action && <Button kind="primary" onClick={RUN[x.action.run]}>{x.action.label}</Button>}
            {i === 0 && <Button onClick={() => toSection(1)}>Scroll to begin</Button>}
          </div>
        </section>))}
    </div>
  )
}
/** Section markers and the way out. They stay put while the page scrolls. */
export function StoryNav() {
  const index = useApp((x) => x.storyIndex)
  return (
    <>
      <nav className="story-nav" aria-label="Story sections">{SECTIONS.map((x, i) => <button key={x.id} type="button" aria-label={NAV[i]} aria-current={i === index ? 'step' : undefined} onClick={() => toSection(i)}><span>{NAV[i]}</span><i /></button>)}</nav>
      <div className="story-free"><Button icon="parts" onClick={() => leaveTo({ mode: 'explore' })}>Explore freely</Button></div>
    </>
  )
}
const NAV = ['Arrival', 'Front design', 'Exterior details', 'Cabin', 'Engineering', 'Craftsmanship', 'Paint studio', 'Personalisation', 'Exploded view', 'Final reveal']
