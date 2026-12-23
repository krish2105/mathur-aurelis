# Production notes

How the film was made, and how to make it again. All commands run from the project folder.

## What you see

- **Cinematic shots** are Cycles renders of `blender/Mathur_Aurelis_Master.blend`. The master file itself is never changed: `film/shots.py` sets lights, camera and moving parts in memory.
- **App shots** are the real configurator, with real taps on real controls. `film/capture.mjs` moves the page's clock by hand, so each frame is finished before it is photographed.
- **Changed for the camera:** `film/capture.css` hides the buttons under the panel, shortens the panel and enlarges the labels, so the picture fits a phone. The ring that marks a tap is drawn by the script. Nothing else is added.
- **The scroll story** is shown in three stretches, cut on the beat. Scrolled in one go, the camera flies through the bodywork on its way into the cabin.
- No stock footage, no pictures of other cars and no AI-made images are used.

## How it moves

- 30 frames a second throughout. Every frame was made at 1440 x 2560. Nothing is enlarged and no frames are invented between others.
- Motion blur is real: Blender keeps the shutter open for half a frame, and each app frame averages five to eight moments within half a frame.
- Cuts fall on a beat of 21 frames (about 86 beats a minute), or half of one. Chapters melt into each other over 8 frames.

## Colour

One light grade for both sources: a soft limit at the top so the white paint keeps its shape, slightly deeper contrast, a gentle darkening at the edges, and very fine grain against stripes in dark areas. See `grade()` in `film/assemble.py`.

## Sound

- Narration: Kokoro-82M, voice `bm_george`, on this computer. Speed and pitch are lowered a little. The model files are not part of this project.
- Music and effects are calculated by `film/score.py` from sine waves and noise. No samples.
- The music steps back whenever the voice speaks. The mix aims at about -14 LUFS.

## The numbers in the film

| Shown | Where it comes from |
|---|---|
| 60 frames a second | Benchmark, ten scenes at High quality on an M4 Pro Mac. 60 is the limit of the test screen |
| 250 parts to explore | Counted in the running app |
| 1.6 s to see the car | Benchmark, first visit with an empty cache at 10 megabits a second, median of 6 |

The [technical report](../benchmarks/report/MATHUR_AURELIS_TECHNICAL_BENCHMARK_REPORT.md) has the method and the limits. The numbers are stored in `film/numbers.json`.

## Broken frames

Blender sometimes wrote black or torn pictures without an error, most likely when the computer ran short of graphics memory. The first render had more than 50 of them. `film/shots.py` now compares each frame with the one before, throws a broken one away and starts again. All 852 rendered frames were then checked once more, whole and in blocks.

## Make it again

| Step | Command |
|---|---|
| Film the app | `node film/capture.mjs <footage> all` |
| Render the cinematic shots, one at a time | `<Blender> -b blender/Mathur_Aurelis_Master.blend --python film/shots.py -- only=reveal from=0 to=148 out=<footage> samples=14 noise=.12` |
| Titles | `node film/titles.mjs main <titles>` |
| Voice | `node film/voice.mjs <folder with Kokoro> <voice>` |
| Music, effects and mix | `.venv/bin/python film/score.py main <voice> <sound>` |
| Put it together | `.venv/bin/python film/assemble.py main <footage> <titles> <sound>/final_mix.wav <folder>/main.mp4` |
| Files to publish, with checks | `.venv/bin/python film/deliver.py <folder>` |
| Covers | `node film/cover.mjs <picture> MATHUR_AURELIS_PROMO/cover` |

For the short cut, use `cut30` in place of `main`. The order, length and titles of every shot are in `film/timeline.py`.

`film/capture.mjs` films the built site at http://localhost:5318. Set `BASE` to use another address. Film the app and render in Blender one after the other: together they can run out of graphics memory.

## What stays on the computer

Raw footage and the archive master are too large for GitHub, so `.gitignore` leaves them out.
