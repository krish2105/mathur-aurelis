# Mathur Aurelis: technical benchmark report

An original concept car and its real-time 3D configurator. The car, the brand and every engineering figure are fictional. The measurements in this report are real.

**Measured** 2026-12-23 on a MacBook Pro with Apple M4 Pro, 24 GB memory, macOS 27.3, Chrome 159.0.8154.113, on mains power, window 1440 x 900, 2 pixels per point. Graphics: ANGLE (Apple, ANGLE Metal Renderer: Apple M4 Pro, Unspecified Version). The baseline is build `index-C2OYwrRR.js` (tag v1.0). The final version is build `index-Ci0M7DIj.js`.

## In short

- **All ten scenes hold 60 frames a second** at High quality, before and after. 60 is the limit of the test screen, not of the car.
- **A frame is finished in 5.7 ms** (median of ten scenes, before: 6.3 ms). There are 16.7 ms available.
- **The first visit is quicker.** At 10 megabits a second the car appears after 1.62 s (before: 1.77 s), and everything is there after 3.48 s (before: 3.59 s).
- **The page no longer freezes while the car arrives.** In a typical first visit the longest pause was 96 ms. Now no visit had a pause of 50 ms or longer, the shortest one the browser reports. An earlier run on a busier computer had pauses of 50 to 91 ms in 3 of 10 first visits.
- **The benchmark found a real fault.** The View, Open, Lights and Studio menus were cut off at the edge of the screen. They now open fully, and a test watches them.

## How it was measured

| Term | Meaning |
|---|---|
| Frames a second | Pace at which Chrome asks the page for a new frame. It comes from the browser's animation timer. It is not a reading from the display itself. |
| Slowest 1% | Average pace of the slowest one in a hundred frames. |
| Time to finish a frame | From the first instruction until the graphics chip reports that the picture is done. This includes about 2.4 ms that asking for that answer costs, so the true time is a little shorter. |
| Processor time | The part of a frame spent in the page's own code. |
| Click response | From the browser's own time stamp of a real mouse click to the first new frame that shows the result. |

- Each scene ran 4 times for 3 seconds in a fresh page, while the camera, paint, parts or scroll position kept changing. The quality levels ran 3 times. Page loads ran 6 times each. Each click ran 12 times.
- Before and after used the same computer, browser, window, steps and test program. Files were sent compressed, the way the live site sends them.
- For movement and loading, the old and the new version took turns, run by run. A first attempt measured all old runs and then all new ones. It was thrown away, because other programs on the computer had slowed one half more than the other.
- An earlier loading run ended before all visits were done, so it was repeated in full. The report uses the full run. The earlier rows are kept in `raw/*_load_earlier_run.csv` and agree with it: the car appeared after 1.62 s in both.
- Chrome ran without a visible window. Other programs were open on the computer (load 12.3 before, 12.3 after, on 12 cores), so differences under about 1 ms mean nothing.
- A finer timer for the graphics chip alone was tried and left out. It reported 20 to 47 ms while frames arrived every 16.7 ms, so it could not be right.

## Movement

![Frames a second](../charts/fps_by_scene.png)

| Scene | Frames a second | Slowest 1% | Median | 95 of 100 | 99 of 100 | Late frames | Over 33.3 ms | Longest |
|---|---|---|---|---|---|---|---|---|
| Full car | 60.0 | 59.5 | 16.7 ms | 16.7 ms | 16.8 ms | 0.0% | 0 | 16.8 ms |
| Front close-up | 60.0 | 59.5 | 16.7 ms | 16.7 ms | 16.8 ms | 0.0% | 0 | 16.8 ms |
| Side | 60.0 | 59.5 | 16.7 ms | 16.7 ms | 16.8 ms | 0.0% | 0 | 16.8 ms |
| Rear | 60.0 | 59.5 | 16.7 ms | 16.8 ms | 16.8 ms | 0.0% | 0 | 16.8 ms |
| Interior | 60.0 | 59.5 | 16.7 ms | 16.7 ms | 16.8 ms | 0.0% | 0 | 16.8 ms |
| Paint configurator | 60.0 | 59.5 | 16.7 ms | 16.8 ms | 16.8 ms | 0.0% | 0 | 16.8 ms |
| Part selection | 60.0 | 59.5 | 16.7 ms | 16.79 ms | 16.8 ms | 0.0% | 0 | 16.8 ms |
| Exploded view | 60.0 | 59.5 | 16.7 ms | 16.8 ms | 16.8 ms | 0.0% | 0 | 16.8 ms |
| Scroll story | 60.0 | 59.5 | 16.7 ms | 16.8 ms | 16.8 ms | 0.0% | 0 | 16.8 ms |
| Wheel close-up | 60.0 | 59.5 | 16.7 ms | 16.7 ms | 16.8 ms | 0.0% | 0 | 16.8 ms |

"Late" means more than 6% over 16.67 ms. A strict count above 16.67 ms would only show the rounding of the browser's timer, which reports 16.6 and 16.7 in turn.

![Time to finish a frame](../charts/frame_time_analysis.png)

| Scene | Finish a frame, before | After | 99 of 100, before | After | Processor, after |
|---|---|---|---|---|---|
| Full car | 6.0 ms | 5.3 ms | 7.7 ms | 7.6 ms | 0.9 ms |
| Front close-up | 6.9 ms | 6.5 ms | 8.2 ms | 9.3 ms | 0.9 ms |
| Side | 5.4 ms | 5.6 ms | 8.2 ms | 7.7 ms | 0.9 ms |
| Rear | 5.8 ms | 5.8 ms | 8.5 ms | 8.6 ms | 0.9 ms |
| Interior | 5.5 ms | 5.4 ms | 7.1 ms | 7.9 ms | 0.6 ms |
| Paint configurator | 6.0 ms | 5.4 ms | 9.0 ms | 7.6 ms | 0.9 ms |
| Part selection | 6.7 ms | 5.5 ms | 8.9 ms | 8.0 ms | 0.9 ms |
| Exploded view | 6.8 ms | 6.2 ms | 9.3 ms | 8.9 ms | 1.3 ms |
| Scroll story | 8.5 ms | 7.9 ms | 11.4 ms | 11.4 ms | 1.3 ms |
| Wheel close-up | 7.8 ms | 7.4 ms | 10.6 ms | 10.5 ms | 0.9 ms |


### Quality levels

![Quality levels](../charts/quality_presets.png)

| Level | Scene | Frames a second | Finish a frame | Draw calls | Triangles | Picture size |
|---|---|---|---|---|---|---|
| High | Full car | 60.0 | 6.3 ms | 86 | 533,263 | 2880 x 1800 |
| High | Interior | 60.0 | 5.9 ms | 71 | 292,298 | 2880 x 1800 |
| High | Exploded view | 60.0 | 7.8 ms | 104 | 613,601 | 2880 x 1800 |
| Balanced | Full car | 60.0 | 5.6 ms | 86 | 533,263 | 2160 x 1350 |
| Balanced | Interior | 60.0 | 5.3 ms | 71 | 292,298 | 2160 x 1350 |
| Balanced | Exploded view | 60.0 | 6.6 ms | 104 | 613,601 | 2160 x 1350 |
| Performance | Full car | 60.0 | 5.1 ms | 57 | 119,076 | 1440 x 900 |
| Performance | Interior | 60.0 | 4.2 ms | 49 | 76,838 | 1440 x 900 |
| Performance | Exploded view | 60.0 | 5.5 ms | 75 | 177,949 | 1440 x 900 |


## What is drawn

![Rendering load](../charts/render_complexity.png)

| Scene | Draw calls | Triangles | Shapes | Textures | Programs | Meshes | Objects | Materials |
|---|---|---|---|---|---|---|---|---|
| Full car | 86 | 533,263 | 87 | 151 | 23 | 77 | 84 | 67 |
| Front close-up | 81 | 513,736 | 87 | 151 | 23 | 77 | 84 | 67 |
| Side | 86 | 533,263 | 87 | 151 | 23 | 77 | 84 | 67 |
| Rear | 86 | 533,263 | 87 | 151 | 23 | 77 | 84 | 67 |
| Interior | 71 | 292,298 | 87 | 151 | 23 | 77 | 84 | 67 |
| Paint configurator | 86 | 533,263 | 87 | 151 | 23 | 77 | 84 | 67 |
| Part selection | 86 | 485,514 | 105 | 151 | 24 | 80 | 87 | 68 |
| Exploded view | 104 | 613,601 | 105 | 151 | 24 | 77 | 84 | 67 |
| Scroll story | 126 | 818,254 | 105 | 151 | 24 | 77 | 84 | 67 |
| Wheel close-up | 86 | 533,263 | 105 | 151 | 24 | 77 | 84 | 67 |

Draw calls and triangles cover every pass of one frame: the shadow when something moves, the reflection in the floor, and the main picture. The counter is set to zero once per frame, before the first pass.

**Graphics memory cannot be read from a web page.** As an estimate from sizes and formats, the car's shapes hold 20 MB, its textures 38 MB, the picture buffers 187 MB and the shadow 17 MB. The page itself used 81 MB of ordinary memory.

## Loading

![Loading](../charts/loading_performance.png)

| Moment | 10 megabits, before | After | No delay, before | After | Second visit, before | After |
|---|---|---|---|---|---|---|
| Loading screen | 508 ms | 156 ms | 64 ms | 24 ms | 38 ms | 24 ms |
| Car on screen | 1,774 ms | 1,620 ms | 314 ms | 275 ms | 265 ms | 228 ms |
| Answers to clicks | 1,774 ms | 1,620 ms | 314 ms | 275 ms | 265 ms | 228 ms |
| Cabin added | 2,612 ms | 2,536 ms | 348 ms | 300 ms | 294 ms | 258 ms |
| Everything loaded | 3,589 ms | 3,483 ms | 452 ms | 371 ms | 383 ms | 263 ms |
| Longest pause | 63 ms | 0 ms | 96 ms | 0 ms | 76 ms | 0 ms |

A first visit receives 4.0 MB. A second visit receives almost nothing. No studio photo is needed for the first picture. Each of the three outdoor studios adds about 1.6 MB when it is chosen.

## Clicks

![Click response](../charts/interaction_latency.png)

| Action | Before, median | After, median | After, 95 of 100 | Answered, before | After |
|---|---|---|---|---|---|
| Click the headlight | 22 ms | 23 ms | 29 ms | 12 of 12 | 12 of 12 |
| Click a wheel | 22 ms | 22 ms | 23 ms | 12 of 12 | 12 of 12 |
| Open an information panel | 22 ms | 23 ms | 23 ms | 12 of 12 | 12 of 12 |
| Camera starts moving to a part | 22 ms | 22 ms | 23 ms | 12 of 12 | 12 of 12 |
| Enter the exploded view | 22 ms | 22 ms | 23 ms | 12 of 12 | 12 of 12 |
| Return to the whole car | 38 ms | 38 ms | 39 ms | 12 of 12 | 12 of 12 |
| Apply a paint colour | 22 ms | 22 ms | 23 ms | 12 of 12 | 12 of 12 |
| Change the paint finish | 37 ms | 38 ms | 38 ms | 12 of 12 | 12 of 12 |
| Change the seat leather | 21 ms | 22 ms | 22 ms | 12 of 12 | 12 of 12 |
| Open the bonnet | no answer | 23 ms | 24 ms | 0 of 12 | 12 of 12 |
| Type a colour code | 31 ms | 31 ms | 35 ms | 12 of 12 | 12 of 12 |


## What was changed, and why

| Finding | Fix | Result |
|---|---|---|
| The dock menus had the same style name as the page header, which squeezed them to 68 pixels and pushed them off the screen | Own names, and a height that fits above the bar on phones | Opening the bonnet from the menu: 0 of 12 tries before, 12 of 12 now |
| The page stood still while the browser built the programs for paint, glass and leather | They are now built in the background, and parts appear when theirs are ready | Longest pause in a typical first visit: 96 ms before, under 50 ms now |
| The model was read one number at a time | It is read straight from memory. A test proves the shape is the same | Everything loaded, second visit: 383 ms before, 263 ms now |
| Nothing was shown until the program had arrived | The loading screen is part of the page itself | First sign of the page at 10 megabits: 508 ms before, 156 ms now |
| The car was only requested after the program had arrived | The page asks for it at once | Car on screen at 10 megabits: 1,774 ms before, 1,620 ms now |
| The floor worked out rain ripples in dry studios too | Only the rainy studio does | No difference that can be measured on this computer. It saves work on slower ones |

![Before and after](../charts/before_after.png)

**What got slower.** The last car file arrives a little later, because the browser now builds the paint programs in the same moments. The car, the cabin and the finished scene still appear sooner. In numbers: this computer, cold, last car file: 267 to 342.5 ms; 10 megabits a second, cold, last car file: 2987.5 to 3407.5 ms; 10 megabits a second, warm, last car file: 282.5 to 354 ms; Front close-up, slowest 1% of frames finished: 8.2 to 9.3 ms. The detail, the materials and the picture sizes are unchanged. Nothing was removed.

## The car as files

![File sizes](../charts/asset_sizes.png)

| Item | Amount |
|---|---|
| Parts | 251 |
| Parts you can select | 250 |
| Parts that open or move | 14 |
| Triangles in memory, all four wheel designs | 521,038 |
| Vertices | 461,298 |
| Materials in the scene | 67 |
| Body and glass | 1.4 MB |
| Cabin | 1.8 MB |
| Engine and chassis | 2.1 MB |
| Wheels and brakes | 0.34 MB |
| Blender master file | 60.9 MB |
| Textures | ash 1024 x 1024, carpet-normal 512 x 512, contact 900 x 500, fabric-normal 512 x 512, leather-normal 512 x 512, walnut 1024 x 1024 |


## Configurator

![Choices](../charts/configurator_capabilities.png)

| Choice | Options |
|---|---|
| Factory paints | 18 |
| Paint finishes | 8 |
| Own colours | Any, by HEX, RGB or HSV |
| Wheel designs and finishes | 4 and 5 |
| Seat leathers | 8 |
| Cabin trims | 8 |
| Stitching colours | 6 |
| Carpets and headliners | 5 and 4 |
| Ambient light colours | 6 |
| Brake calipers | 6 |


## What is finished, and what is not

![Feature coverage](../charts/feature_coverage.png)

| Area | Feature | State | Evidence |
|---|---|---|---|
| Exterior | Turn and zoom the car | Tested | Dragging turns the car and the mouse wheel zooms |
| Exterior | 18 factory paints | Tested | Each of the 18 paints changes the car on screen |
| Exterior | 8 paint finishes | Tested | Eight finishes of one colour all look different |
| Exterior | Mix any colour (HEX, RGB, HSV) | Tested | HEX, RGB and HSV fields agree for #284C7D |
| Exterior | Two-tone paint and accents | Tested | Roof, mirror caps and accents take their own paint |
| Exterior | Paint one panel | Tested | One panel can be painted by itself |
| Exterior | 4 wheel designs | Tested | Four wheel designs swap the wheel shape |
| Exterior | Brake caliper colours | Tested | Brake calipers: 6 choices, each changes the car |
| Exterior | Brightwork choices | Tested | Brightwork: 4 choices, each changes the car |
| Interior | 8 leathers, 5 areas | Tested | Seat leather: 8 choices, each changes the car |
| Interior | Trim, stitching, carpet, headliner | Tested | Trim: 8 choices, each changes the car |
| Interior | Ambient light | Tested | Ambient light: 6 choices, each changes the car |
| Interior | Ready-made cabins | Tested | The ready-made cabins draw different cabins |
| Explore | Click a part for its description | Tested | All 250 selectable parts open an information panel and move the camera |
| Explore | Search the parts | Tested | Search finds the turbocharger |
| Explore | Hide a part or show it alone | Tested | "Show on its own" leaves one part |
| Explore | Doors, bonnet, boot and roof open | Tested | 14 hinged and sliding parts open, and close exactly where they started |
| Explore | Steering and spinning wheels | Tested | Steering turns the front wheels only |
| Explore | Working lamps and indicators | Tested | Headlights and brake lights switch on and off |
| Explore | 5 exploded views with labels | Tested | Whole car: 250 parts stand apart inside the picture, with 14 labels |
| Explore | Building animation | Tested | The building animation runs and finishes |
| Explore | 8 studios | Tested | Eight studios draw eight different pictures |
| Story | 10-section scroll story | Tested | Ten sections each draw a different picture |
| Story | Return to the same section | Tested | The way back returns to the same section |
| Saving | Save, load and delete cars | Tested | A saved car loads |
| Saving | Compare two cars | Tested | A saved car can be compared, listing what differs |
| Saving | Export and import a car | Tested | An exported car comes back exactly |
| Saving | Undo and redo | Tested | Undo and redo step through paints |
| Care | Phone and tablet layout | Tested | Configurator fits the screen |
| Care | Menus fit every window | Tested | The "Open" menu opens fully on the screen |
| Care | 3 quality levels | Tested | Performance draws under half the triangles of High |
| Care | Help when 3D is off or a file fails | Tested | "Try again" loads the missing part |
| Care | Less movement on request | Tested | With reduced motion the camera cuts instead of flying |
| Care | Safari and Firefox | Built, not fully verified | Uses only standard features, but every check here ran in Chrome |
| Care | Screen reader journey | Built, not fully verified | Every control has a name and can be reached with Tab. Nobody has completed a full journey with a screen reader |
| Care | Speed on real phones | Built, not fully verified | The owner found it smooth on their phone. No frame times were recorded on a phone |
| Engineering | Engine, gearbox and chassis internals | Illustration only | Shapes and descriptions are drawn to be believable. Nothing is engineered or simulated |
| Engineering | Power, weight and range figures | Illustration only | Invented concept values, marked as such in the app |
| Engineering | Dashboard screens | Illustration only | The screens show moving pictures. They cannot be used |
| Engineering | Sound inside the app | Not built | The film has sound, the app has none |
| Saving | Shareable web link for a saved car | Not built | Cars are saved in the browser or as a file |


## Next to the car makers (features only)

This table is about features, not speed. No car maker's site was measured, so no speed comparison is made. It rests on official pages and press releases read on 23 December 2026. No live configurator was operated: most refuse automated reading. **Yes** means an official source describes it. **–** means the source read does not mention it. **?** means it could not be checked, which is not a "no". Some entries describe a showroom tool or a separate app. Sources and notes are in `processed/feature_comparison.csv` and `documentation/source_register.md`.

| Feature | Mathur Aurelis | Rolls-Royce | Bentley | Mercedes-Benz | Mercedes-Maybach | BMW | Porsche | Audi | Lexus | Genesis | Aston Martin |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Interactive vehicle rotation | Yes, tested | ? | – | ? | ? | – | – | ? | ? | ? | – |
| Paint selection | Yes, tested | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| Paint finish selection | Yes, tested | Yes | ? | Yes | Yes | Yes | Yes | Yes | Yes | Yes | ? |
| Custom paint | Yes, tested | Yes | ? | Yes | ? | ? | Yes | ? | ? | ? | Yes |
| Interior selection | Yes, tested | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| Wheel selection | Yes, tested | ? | Yes | ? | Yes | Yes | Yes | Yes | ? | ? | ? |
| 360-degree exploration | Yes, tested | ? | – | ? | ? | – | Yes | ? | Yes | ? | – |
| Component inspection | Yes, tested | ? | – | ? | ? | – | Yes | ? | ? | ? | Yes |
| Exploded engineering view | Yes, tested | ? | – | ? | ? | – | – | ? | ? | ? | – |
| Scroll-driven presentation | Yes, tested | ? | – | ? | ? | – | – | ? | ? | ? | – |
| Saving a configuration | Yes, tested | ? | ? | Yes | ? | – | Yes | ? | ? | ? | – |
| Technical information | Yes, tested | ? | – | Yes | ? | – | – | ? | ? | ? | Yes |

These gaps do not show that a feature is missing elsewhere. They give no ground for words like "first" or "only", so the film and the captions don't use them.

## Limits of this report

- One computer, one browser. Speed on phones, Windows PCs, Safari and Firefox was not measured.
- The test screen stops at 60 frames a second, so spare speed shows only in the time to finish a frame.
- Chrome's network limit imitates a 10 megabit line with 40 ms delay. Real networks vary more.
- With 6 loads and 12 clicks each, the slowest values are a guide, not a guarantee.

## Repeat it

```
npm run build
node tests/benchmark/run.mjs final load      (then frames, levels and clicks, one after another)
node tests/benchmark/facts.mjs
.venv/bin/python tests/benchmark/analyse.py
node tests/benchmark/report.mjs
```
