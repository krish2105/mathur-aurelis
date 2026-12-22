import { useEffect, useRef } from 'react'
import { AmbientPanel, InteriorPanel, SeatPanel, StitchPanel, TrimPanel } from '../interior-configurator/InteriorPanels'
import { FinishPanel, PaintPanel, TwoTonePanel } from '../paint-configurator/PaintPanel'
import { CaliperPanel, DetailPanel, WheelPanel } from '../wheels/WheelPanel'
import { Button, Tabs } from '../components/ui'
import { SummaryPanel } from './Summary'
import { useApp, type Tab } from './store'

export const TABS: { id: Tab; label: string; view: string; panel: () => React.ReactNode }[] = [
  { id: 'paint', label: 'Exterior paint', view: 'front34', panel: PaintPanel }, { id: 'finish', label: 'Paint finish', view: 'front34', panel: FinishPanel },
  { id: 'twotone', label: 'Two-tone', view: 'rear34', panel: TwoTonePanel }, { id: 'wheels', label: 'Wheels', view: 'wheel', panel: WheelPanel },
  { id: 'calipers', label: 'Brake calipers', view: 'wheel', panel: CaliperPanel }, { id: 'exterior', label: 'Exterior details', view: 'grille', panel: DetailPanel },
  { id: 'interior', label: 'Interior colours', view: 'dash', panel: InteriorPanel }, { id: 'seats', label: 'Seat materials', view: 'lounge', panel: SeatPanel },
  { id: 'trim', label: 'Trim', view: 'dash', panel: TrimPanel }, { id: 'stitching', label: 'Stitching', view: 'lounge', panel: StitchPanel },
  { id: 'ambient', label: 'Ambient light', view: 'dash', panel: AmbientPanel }, { id: 'summary', label: 'Summary', view: 'front34', panel: SummaryPanel },
]

export function Configure() {
  const s = useApp(), tab = TABS.find((t) => t.id === s.tab)!, last = useRef(''), Panel = tab.panel, body = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (last.current === tab.view) { body.current?.scrollTo(0, 0); return }
    last.current = tab.view; useApp.getState().go(tab.view); body.current?.scrollTo(0, 0)
  }, [tab])
  return (
    <>
      <Tabs label="What to change" vertical items={TABS} value={s.tab} onChange={(t) => s.set({ tab: t })} />
      <div className="panel-main">
        <header className="panel-head"><h2>{tab.label}</h2>
          <Button kind="quiet" icon="undo" title="Undo" disabled={!s.past.length} onClick={s.undo} /><Button kind="quiet" icon="redo" title="Redo" disabled={!s.future.length} onClick={s.redo} />
        </header>
        <div ref={body} className="panel-body" id="tabpanel" role="tabpanel" aria-labelledby={`tab-${s.tab}`}><Panel /></div>
      </div>
    </>
  )
}
