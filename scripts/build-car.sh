#!/bin/zsh
# Rebuild the whole car: Blender master file, baked shading, 3D files, part database.
# Needs Blender 5 in /Applications and, for the floor shadow, cwebp (brew install webp).
set -e
cd "$(dirname "$0")/.."
scripts/bl.sh build_master.py "$@" 2>&1 | grep -E "MASTER|CONTRACT|Error|Traceback|^  File" || true
[[ -f build/exterior.glb ]] || { echo "Blender did not produce the car. Run scripts/bl.sh build_master.py to see why."; exit 1 }
cwebp -quiet -q 90 -alpha_q 95 build/contact.png -o public/textures/contact.webp
node scripts/pack-assets.mjs

command -v zstd >/dev/null && python3 scripts/strip-paths.py blender/Mathur_Aurelis_Master.blend || true
