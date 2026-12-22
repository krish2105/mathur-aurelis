#!/bin/zsh
# Join numbered screenshots into one sheet: sheet.sh <prefix> <columns> <width each>
P="$1"; C="${2:-3}"; W="${3:-800}"
F=($(ls ${P}[0-9]*.png | sort -V)); A=(); for f in $F; do A+=(-i "$f"); done
N=${#F}; L=""; G=""
for ((i=0;i<N;i++)); do G+="[$i]scale=$W:-2,setsar=1[s$i];"; done
for ((i=0;i<N;i++)); do G+="[s$i]"; x=$((i%C)); y=$((i/C)); X="0"; for ((k=0;k<x;k++)); do X+="+w0"; done; Y="0"; for ((k=0;k<y;k++)); do Y+="+h0"; done; L+="${L:+|}$X"_"$Y"; done
if (( N > 1 )); then ffmpeg -loglevel error -y $A -filter_complex "${G}xstack=inputs=${N}:layout=${L}:fill=black" "${P}sheet.png"; else cp $F "${P}sheet.png"; fi
