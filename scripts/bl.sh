#!/bin/zsh
# Run one of the Blender scripts without opening Blender: scripts/bl.sh build_master.py [options]
cd "$(dirname "$0")/.."
B="$(ls -d /Applications/Blender*.app | head -1)/Contents/MacOS/Blender"
S="$1"; shift
exec "$B" -b --factory-startup --python "blender/scripts/$S" -- "$@"
