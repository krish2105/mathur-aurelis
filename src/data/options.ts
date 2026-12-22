/** Everything you can choose apart from paint. Ids are what a saved configuration stores. */
export interface Swatch { id: string; label: string; hex: string; note?: string }
export interface TrimOption extends Swatch { tex: 'walnut' | 'ash' | 'brushed' | 'carbon' | null; metal: number; rough: number; coat: number }

export const LEATHERS: Swatch[] = [
  { id: 'ivory', label: 'Ivory Cream', hex: '#E9DFCB' },
  { id: 'obsidian', label: 'Obsidian Black', hex: '#1B1B1D' },
  { id: 'espresso', label: 'Espresso Brown', hex: '#3A271D' },
  { id: 'saddle', label: 'Saddle Tan', hex: '#A5673A' },
  { id: 'burgundy', label: 'Burgundy', hex: '#5A1C28' },
  { id: 'slate', label: 'Slate Grey', hex: '#6A6E73' },
  { id: 'navy', label: 'Midnight Navy', hex: '#1C2A42' },
  { id: 'champagne', label: 'Warm Champagne', hex: '#CDB591' },
]
export const TRIMS: TrimOption[] = [
  { id: 'walnut-open', label: 'Open-pore walnut', hex: '#A97C57', tex: 'walnut', metal: 0, rough: 0.5, coat: 0.12 },
  { id: 'walnut-dark', label: 'Dark walnut', hex: '#5F4231', tex: 'walnut', metal: 0, rough: 0.42, coat: 0.45 },
  { id: 'piano', label: 'Piano black', hex: '#050506', tex: null, metal: 0, rough: 0.12, coat: 1 },
  { id: 'aluminium', label: 'Brushed aluminium', hex: '#BFC2C5', tex: 'brushed', metal: 1, rough: 0.36, coat: 0 },
  { id: 'champagne-metal', label: 'Brushed champagne metal', hex: '#CDA974', tex: 'brushed', metal: 1, rough: 0.34, coat: 0 },
  { id: 'carbon', label: 'Carbon composite', hex: '#4A4C50', tex: 'carbon', metal: 0.25, rough: 0.35, coat: 1 },
  { id: 'oak', label: 'Light oak', hex: '#D9BC8F', tex: 'ash', metal: 0, rough: 0.55, coat: 0.08 },
  { id: 'ash-dark', label: 'Dark ash', hex: '#4B4640', tex: 'ash', metal: 0, rough: 0.5, coat: 0.15 },
]
export const CARPETS: Swatch[] = [
  { id: 'espresso', label: 'Espresso', hex: '#33261E' },
  { id: 'cream', label: 'Cream', hex: '#CFC3AE' },
  { id: 'black', label: 'Black', hex: '#17171A' },
  { id: 'slate', label: 'Slate', hex: '#4B4F55' },
  { id: 'navy', label: 'Navy', hex: '#1B2437' },
]
export const HEADLINERS: Swatch[] = [
  { id: 'ivory', label: 'Ivory', hex: '#EFE8DA' },
  { id: 'sand', label: 'Sand', hex: '#C9B797' },
  { id: 'grey', label: 'Dove grey', hex: '#A5A6A6' },
  { id: 'black', label: 'Black', hex: '#1D1D20' },
]
export const STITCHES: Swatch[] = [
  { id: 'champagne', label: 'Champagne', hex: '#C9A877' },
  { id: 'ivory', label: 'Ivory', hex: '#F1E9D8' },
  { id: 'espresso', label: 'Espresso', hex: '#3A271D' },
  { id: 'graphite', label: 'Graphite', hex: '#3E4146' },
  { id: 'burgundy', label: 'Burgundy', hex: '#7A2435' },
  { id: 'sapphire', label: 'Sapphire', hex: '#2F5C9C' },
]
export const WHEELS = [
  { id: 'wheel_multispoke_19', tyre: 'tyre_multispoke_19', label: 'Regent multi-spoke', size: '19 inch' },
  { id: 'wheel_precision_20', tyre: 'tyre_precision_20', label: 'Meridian twin-spoke', size: '20 inch' },
  { id: 'wheel_turbine_21', tyre: 'tyre_turbine_21', label: 'Solstice forged turbine', size: '21 inch' },
  { id: 'wheel_disc_21', tyre: 'tyre_disc_21', label: 'Monolith executive disc', size: '21 inch' },
]
export const WHEEL_FINISHES = [
  { id: 'polished', label: 'Polished silver', hex: '#D3D5D8', metal: 1, rough: 0.12 },
  { id: 'diamond', label: 'Diamond-cut', hex: '#EDEEF0', metal: 1, rough: 0.06 },
  { id: 'gloss-black', label: 'Gloss black', hex: '#0B0B0D', metal: 0.2, rough: 0.1 },
  { id: 'graphite', label: 'Satin graphite', hex: '#4B4E53', metal: 0.9, rough: 0.42 },
  { id: 'champagne', label: 'Champagne metallic', hex: '#C9A878', metal: 1, rough: 0.24 },
]
export const CALIPERS: Swatch[] = [
  { id: 'black', label: 'Gloss black', hex: '#1A1A1C' },
  { id: 'silver', label: 'Silver', hex: '#A8ABAF' },
  { id: 'champagne', label: 'Champagne', hex: '#B8955F' },
  { id: 'ruby', label: 'Ruby', hex: '#8E1420' },
  { id: 'sapphire', label: 'Sapphire', hex: '#1D3F78' },
  { id: 'ivory', label: 'Ivory', hex: '#E6DFCF' },
]
export const BRIGHTWORK = [
  { id: 'chrome', label: 'Polished', hex: '#D8D6D2', rough: 0.09 },
  { id: 'satin', label: 'Satin silver', hex: '#B6B7B8', rough: 0.32 },
  { id: 'dark', label: 'Dark chrome', hex: '#45464A', rough: 0.16 },
  { id: 'champagne', label: 'Champagne', hex: '#CDA56C', rough: 0.16 },
]
export const AMBIENTS: Swatch[] = [
  { id: 'warm', label: 'Warm gold', hex: '#FFC27A' },
  { id: 'white', label: 'Soft white', hex: '#FFF0DC' },
  { id: 'rose', label: 'Rose', hex: '#FF8FA0' },
  { id: 'blue', label: 'Evening blue', hex: '#6FA8FF' },
  { id: 'teal', label: 'Lagoon', hex: '#5FE0CF' },
  { id: 'violet', label: 'Violet', hex: '#A98BFF' },
]
export const find = <T extends { id: string }>(list: T[], id: string) => list.find((o) => o.id === id) ?? list[0]
