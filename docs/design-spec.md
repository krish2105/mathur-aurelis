# Mathur Aurelis: design spec

Date: 2026-12-23. Status: built. Design chosen: Executive.

## Decisions you made

- Original car body modelled here. Free CC0 lighting and textures (Poly Haven) and npm packages are approved.
- One car for phone and desktop, equally smooth.
- Review point: three rough 3D designs, then build to the end.
- Delivered three ways: local, ready to host, and a private Claude link.

## What those decisions mean

- **Size budget:** the first load stays under 10 MB; interior and engine load afterwards. No file over 30 MB. Result: the car is 5.8 MB in total, 1.8 MB of it before it appears.
- **Triangle budget:** first planned at about 350k. Measurement showed that about 530k in a typical view, reflection included, still runs smoothly, so the shapes were kept rounder.
- **No server:** saved cars live in the browser and export as JSON.

## The car is one surface

The exterior is a single smooth surface (cubic B-spline) running from the bumper, over the shoulder and up to the roof. Doors, bonnet, glass and lamps are cut out of it. Reflections therefore flow across panel gaps, as on a real car, and every panel is still its own object with its own hinge.

## Parts

| Unit | Job | Depends on |
|---|---|---|
| `blender/scripts/aurelis` | Generates the car from numbers; saves the .blend and exports GLB | Blender 5.3 |
| `src/data` | Component database, paints, wheels, trims as JSON | none |
| `src/vehicle` | Loads the GLB and registers parts by ID | data |
| `src/app/store.ts` | One store for the current car, with undo and redo | data |
| `src/app/stage.ts` | Owns the 3D scene and draws a frame only when something changed | vehicle, camera, lighting |
| `src/selection`, `src/camera` | Click a part, highlight it, fly to it | vehicle, store |
| `src/paint-configurator` | Paint editor, two-tone, compare | store |
| `src/scroll-experience` | Ten sections mapped to scroll | camera, store |

Every part's ID is identical in Blender, the GLB and the JSON. A test fails if they differ.

## Errors

- A missing part or a failed load shows a message and leaves the rest usable.
- An imported configuration is validated; unknown values are reported, not applied.
- If the frame rate drops, quality steps down automatically.

## Tests

- Unit: colour conversion, undo and redo, configuration import and export, part IDs against the GLB.
- Browser: each feature in section 21 of the brief, on desktop and phone sizes.
- Visual: white paint checked for clipped highlights in every studio.
- Performance: measured on this Mac. Phone results are emulated unless tested on a real phone, and will be labelled that way.

## Honest limits

- All engineering figures are fictional concept values.
- Realism target is a high-quality concept car, not manufacturer CAD.

## Design studies (measured from the models)

| Study | Length | Width | Height |
|---|---|---|---|
| Executive | 5,275 mm | 1,978 mm | 1,515 mm |
| Futuristic | 5,278 mm | 1,978 mm | 1,496 mm |
| Timeless | 5,274 mm | 1,984 mm | 1,510 mm |

Wheelbase is 3,200 mm on all three. Studies carry about 0.9 million triangles each. The finished car measures 5,280 x 1,978 x 1,515 mm; see [spec.json](spec.json).
