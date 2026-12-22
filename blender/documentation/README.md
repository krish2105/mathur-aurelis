# Blender notes

`Mathur_Aurelis_Master.blend` holds the whole car at real size: one unit is one metre. +X is the front, +Y is the car's left, +Z is up.

- **21 collections** sort the parts, from exterior body and doors to cameras and studio lights.
- **One object is one clickable part.** Its name is the part's id on the website and in `src/data/components.json`. Keep the names.
- **Timeline:** frame 1 is closed. Frames 1 to 60 open the doors, bonnet and boot. Frames 120 to 220 take the car apart.
- **Pivots:** each moving part's origin sits on its real hinge. The hinge axes are shown by arrows in the animation collection.
- **Materials** come from `blender/materials/materials.json`, which the website reads too. The walnut picture is packed into the file.

## Scripts

| File | Job |
|---|---|
| `scripts/build_master.py` | Builds the master file, bakes soft shadows into the parts, exports the web models |
| `scripts/render_final.py` | Still pictures, wheel pictures, drawing views and a turntable |
| `scripts/aurelis/car.py`, `designs.py`, `faces.py`, `surface.py` | The body surface and how it is cut into panels |
| `scripts/aurelis/exterior.py`, `wheels.py` | Panels, glass, lamps, wheels, brakes |
| `scripts/aurelis/interior*.py` | Dashboard, seats, doors, console, trim |
| `scripts/aurelis/mech*.py` | Engine, transmission, suspension, structure |
| `studies/` | The three early designs. "Executive" was chosen |
