const PATHS = {
  close: 'M5 5L19 19M19 5L5 19', back: 'M14.5 5L7.5 12L14.5 19', next: 'M9.5 5L16.5 12L9.5 19', down: 'M5 9.5L12 16.5L19 9.5', up: 'M5 14.5L12 7.5L19 14.5',
  undo: 'M8 5L4 9L8 13M4 9H14.5A5.5 5.5 0 0 1 14.5 20H9', redo: 'M16 5L20 9L16 13M20 9H9.5A5.5 5.5 0 0 0 9.5 20H15',
  search: 'M10.5 4A6.5 6.5 0 1 1 10.5 17A6.5 6.5 0 0 1 10.5 4M15.3 15.3L20.5 20.5', eye: 'M2.5 12S6 5.5 12 5.5S21.5 12 21.5 12S18 18.5 12 18.5S2.5 12 2.5 12M12 9.2A2.8 2.8 0 1 1 12 14.8A2.8 2.8 0 0 1 12 9.2',
  eyeOff: 'M4 4L20 20M9.5 6A9.6 9.6 0 0 1 12 5.5C18 5.5 21.5 12 21.5 12A16 16 0 0 1 18.2 15.8M6 8A16 16 0 0 0 2.5 12S6 18.5 12 18.5A9.4 9.4 0 0 0 15.5 17.8',
  camera: 'M4 8H7.5L9 5.5H15L16.5 8H20V18.5H4ZM12 10A3.2 3.2 0 1 1 12 16.4A3.2 3.2 0 0 1 12 10', door: 'M5 20V9.5L10 4H18V20ZM5 11.5H18M14.5 14.5H16', light: 'M13 5.5C8 5.5 4.5 8.5 4.5 12S8 18.5 13 18.5C14 16.5 14.4 14.3 14.4 12S14 7.5 13 5.5M17.5 8L20.5 7M17.8 12H21M17.5 16L20.5 17',
  studio: 'M4 19H20M6 19L9 10H15L18 19M12 10V6M8.5 6H15.5', parts: 'M12 3L20 7.5L12 12L4 7.5ZM4 12L12 16.5L20 12M4 16.5L12 21L20 16.5', gear: 'M4 7H13M17 7H20M4 17H7M11 17H20M15 4.8V9.2M9 14.8V19.2',
  plus: 'M12 5V19M5 12H19', check: 'M5 12.5L10 17.5L19.5 7', edit: 'M5 19L6 15L16 5L19 8L9 18Z', trash: 'M5 7H19M9.5 7V4.5H14.5V7M7 7L8 20H16L17 7', compare: 'M12 4V20M4 7H9V17H4M15 7H20V17H15', reset: 'M5 5V10H10M5.6 10A7.5 7.5 0 1 1 5 14.5', copy: 'M9 9H20V20H9ZM5 15H4V4H15V5',
}
export type IconName = keyof typeof PATHS
export const Icon = ({ name, size = 20 }: { name: IconName; size?: number }) => (
  <svg viewBox="0 0 24 24" width={size} height={size} fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={PATHS[name]} /></svg>
)
