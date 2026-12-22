# Research register

Searched 2026-12-23. "Read as" says how far to trust each entry: **official** (maker's own site or press office), **trade** (press, suppliers, specialist sites), **community** (forums, blogs).
Findings come from search results, not a full read of every page. Items marked *unverified* must not be quoted as fact.

## Exterior design

| Source | Read as | What it says | Effect on the Aurelis |
|---|---|---|---|
| [J.D. Power: dash-to-axle ratio](https://www.jdpower.com/cars/shopping-guides/what-is-a-dash-to-axle-ratio-in-car-design) | trade | Distance from windscreen base to front axle; long reads as premium | Windscreen base sits well behind the front axle |
| [Hagerty: dash to axle](https://www.hagerty.com/media/?p=181035) | trade | A large ratio is not automatically premium | Balanced against cabin length instead of maximised |
| [Hagerty: wheelbase and overhangs](https://www.hagerty.com/media/?p=188075) | trade | Rear-drive cars carry a short front and longer rear overhang | About 0.88 m front, 1.17 m rear |
| [Rolls-Royce: Post Opulence](https://www.press.rolls-roycemotorcars.com/rolls-royce-motor-cars-pressclub/article/detail/T0312245EN/post-opulence-rolls-royce-reveals-the-super-luxury-consumer-insights-that-informed-new-ghost) | official | Luxury expressed through reduction and restraint | Few lines, each one deliberate |
| [Range Rover design](https://media.landrover.com/new-range-rover-modernity-sophistication-and-refinement) | official | Three governing lines, flush glazing, lights hidden until lit | Flush glass; a small number of governing lines |
| [Genesis G90 design](https://www.genesis.com/ae/en/models/luxury-sedan-genesis/g90/design.html) | official | Crest grille, two-line lamps, parabolic side line | **Avoid:** two stacked lamp lines, crest grille |
| [BMW 7 Series design](https://carexpert.com.au/car-news/design-expose-bmw-7-series-and-i7) | trade | Split headlamps, large twin grille, monolithic body | **Avoid:** split lamps, twin grille |
| [S-Class W223 dimensions](https://dimensions.com/element/mercedes-benz-s-class-w223) | trade | About 5.18 m long, 1.95 m wide, 1.50 m high | Confirms the brief's size targets are plausible |

## Paint

| Source | Read as | What it says | Effect on the Aurelis |
|---|---|---|---|
| [Axalta tri-coat procedure](https://secure.axalta.com/content/dam/NA/HQ/Public/Cromax/Documents/TDS/CX-TDS-Tri-Coat-Repair-Procedure-Eng.pdf) | trade | Basecoat, pearl midcoat, clearcoat | Shader has the same three layers |
| [Automotive paint overview](https://en.wikipedia.com/wiki/Basecoat) | community | Whole system about 100 µm | Flakes must be sub-millimetre, never visible glitter |
| [BMW Frozen paint](https://automotivetechinfo.com/wp-content/uploads/2013/03/BMW-Frozen-Matt-Paint-Cool-as-Ice.pdf) | trade | Matte look comes from texture in the clearcoat | Satin and matte raise clearcoat roughness, not just base roughness |
| [Bentley Mulliner features](https://bentleymotors.com/en/models/mulliner/mulliner-features.html) | official | 100+ colours, open-pore veneers, blended two-tone | Bespoke colour tools and open-pore trims |
| [Maybach two-tone](https://www.automotiveworld.com/news-releases/the-new-mercedes-maybach-s-class-a-new-definition-of-luxury/) | trade | Hand-applied, dividing line about 4 mm | Two-tone breaks follow real panel edges |

## Interior

| Source | Read as | What it says | Effect on the Aurelis |
|---|---|---|---|
| [Lexus LS takumi](https://media.lexus.co.uk/lexus-ls-meet-the-takumi/) | official | Hand-pleated trim, cut-glass panels, lantern-like light | One signature craft element, soft indirect light |

## Engineering

| Source | Read as | What it says | Effect on the Aurelis |
|---|---|---|---|
| [Cadillac twin-turbo V8](https://www.automotivepowertraintechnologyinternational.com/news/new-engine/cadillac-twin-turbo-v8.html) | trade | Turbos in the vee, intake on the outside of the heads | Hot-vee layout |
| [Audi S8 drive system](https://www.audi-mediacenter.com:443/en/the-new-audi-s8-exhilarating-performance-in-the-luxury-class-12256/drive-system-12259) | official | 48 V belt starter alongside a pinion starter | 48 V mild-hybrid layout |
| [BMW mixed-material body](https://www.repairerdrivennews.com/2017/11/20/bmw-offers-details-on-exterior-body-of-2018-x3-car-is-121-pounds-lighter-than-2017-model/) | trade | High-strength steel pillars and rails, aluminium strut towers | Exploded view uses the same split |

## Real-time rendering

| Source | Read as | What it says | Effect on the Aurelis |
|---|---|---|---|
| [MeshPhysicalMaterial docs](https://threejs.org/docs/pages/MeshPhysicalMaterial.html.md) | official | Clearcoat is supported; costs more per pixel | Used for paint and glass only |
| [R3F: scaling performance](https://r3f.docs.pmnd.rs/advanced/scaling-performance) | official | Render on demand instead of constantly | Idle scene draws nothing |
| [glTF compression guide](https://jvinhit.github.io/blog/threejs-16-gltf-compression-draco-meshopt-ktx2/) | community | Meshopt decodes fastest | Meshopt for geometry |
| [Mobile KTX2 discussion](https://discourse.threejs.org/t/what-are-your-best-practices-for-keeping-three-js-scenes-performant-on-mobile-devices/95775) | community | KTX2 can load slowly on phones | Few, small textures; measure before choosing KTX2 |
| [Tone mapping overview](https://discourse.threejs.org/t/tone-mapping-overview/75204) | community | Khronos Neutral holds product colour best | First choice so white stays white |
| [Automotive studio lighting](https://www.lightmap.co.uk/blog/lighting-for-automotive-rendering/) | trade | Large overhead softbox shapes the body lines | Overhead softbox plus side strips |

## Gaps

- No official Mercedes or BMW page was found for the W223 or G70; those rows are trade sources.
- No published thickness for the pearl midcoat alone was found.
- A "100K triangles on mobile" figure appeared in one unverified source. We will measure instead.
- Porsche and Aston Martin configurators were searched; nothing confirmed how they handle saving or comparison.
