#!/bin/zsh
# Render design studies in parallel: study.sh <out> <views> <width> <samples> <design...>
cd "${0:A:h}/.."; out=$1; views=$2; w=$3; spp=$4; shift 4; mkdir -p $out
B=$(ls -d /Applications/Blender*.app | head -1)/Contents/MacOS/Blender
for d in $@; do
  "$B" --background --factory-startup --python blender/scripts/build_study.py -- $d $out $views $w $spp ${=SAVE:+$SAVE/$d.blend} > $out/$d.log 2>&1 &
done; wait
grep -hE "^BUILD|^RENDER|Error|error:|Warning|line [0-9]+, in" $out/*.log
