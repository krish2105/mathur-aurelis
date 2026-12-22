import type { ExplodeMode, StudioId } from '../app/store'
import { lookFrom, viewOf, type View } from '../camera/views'

export interface Section {
  id: string
  title: string
  body: string
  /** Where the words sit, so they never cover what the section shows. */
  side: 'left' | 'right'
  view: View
  /** Moves the car sideways, as a share of the window width. */
  shift?: number
  open?: Record<string, number>
  explode?: number
  mode?: ExplodeMode
  cabin?: number
  steer?: number
  studio?: StudioId
  action?: { label: string; run: 'paint' | 'personalise' | 'explore' | 'explode' | 'engine' | 'interior' }
}

const DOORS = { door_front_left: 1, door_rear_left: 1 }
export const SECTIONS: Section[] = [
  { id: 'arrival', title: 'Mathur Aurelis', body: 'A full-size concept saloon, drawn as one continuous surface from grille to boot.', side: 'left', view: { target: [0.1, 0.7, 0], yaw: 38, pitch: 5, dist: 9.2, fov: 28 }, shift: 0.17 },
  { id: 'front', title: 'Two peaks, one sun', body: 'The grille rises to the twin peaks of the Mathur M. Nine bars repeat the line, softer each time.', side: 'left', view: { target: [2.2, 0.68, -0.12], yaw: 14, pitch: 5, dist: 3.7, fov: 30, fit: 0.6 }, shift: 0.17 },
  { id: 'details', title: 'Light in three strokes', body: 'Three upright blades mark the car by day. A square projector sits beside each one.', side: 'right', view: { target: [2.2, 0.74, -0.7], yaw: 24, pitch: 6, dist: 2.2, fov: 28, fit: 0.45 }, shift: -0.24 },
  { id: 'cabin', title: 'A quiet room', body: 'Ivory leather, espresso carpet and open-pore walnut, with five seats and a rear armrest that folds away.', side: 'left', view: { ...lookFrom([-0.78, 1.14, -0.02], [0.9, 0.74, -0.3], 64) }, open: DOORS, cabin: 1, action: { label: 'Look around the cabin', run: 'interior' } },
  { id: 'engineering', title: 'Eight cylinders, mild hybrid', body: 'A 4.0 litre twin-turbo V8 with a 48-volt starter generator. Every figure is a concept value.', side: 'right', view: { target: [1.5, 0.76, 0], yaw: -30, pitch: 30, dist: 4, fov: 32, fit: 0.55 }, shift: -0.19, open: { bonnet: 1 }, action: { label: 'Inspect the engine', run: 'engine' } },
  { id: 'craft', title: 'Forged, then finished by hand', body: 'Four wheel designs, from thirty slim spokes to a nearly closed disc, over 404 mm brake discs.', side: 'left', view: { target: [1.6, 0.42, -0.86], yaw: 96, pitch: 4, dist: 2.7, fov: 28, fit: 0.45 }, shift: 0.2, steer: 0.55 },
  { id: 'paint', title: 'Eighteen paints, or your own', body: 'Solid, metallic, pearl, tri-coat, satin and matte each reflect light in their own way.', side: 'right', view: { target: [0, 0.72, 0], yaw: 152, pitch: 8, dist: 8.8, fov: 28 }, shift: -0.18, action: { label: 'Open the paint studio', run: 'paint' } },
  { id: 'personal', title: 'Made for one person', body: 'Choose leather, trim, stitching, wheels and light. Save each car and compare two side by side.', side: 'left', view: { target: [0, 0.72, 0], yaw: 214, pitch: 9, dist: 9, fov: 28 }, shift: 0.17, action: { label: 'Configure yours', run: 'personalise' } },
  { id: 'exploded', title: 'Taken apart', body: 'Every panel, seat and gear is a separate part. Click one to learn what it does.', side: 'left', view: { target: [0, 1.05, 0], yaw: 42, pitch: 17, dist: 14, fov: 30 }, shift: 0.1, explode: 1, action: { label: 'Explore the parts', run: 'explode' } },
  { id: 'reveal', title: 'Aurelis', body: 'Turn it, open it, make it yours.', side: 'left', view: { ...viewOf('front34'), yaw: -34, pitch: 6, dist: 9.2 }, shift: 0.15, action: { label: 'Explore freely', run: 'explore' } },
]
