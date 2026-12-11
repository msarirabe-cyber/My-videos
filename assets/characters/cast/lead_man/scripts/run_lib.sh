#!/bin/bash
# retarget every clip of mocap/clips.csv (+ idle_stand, idle_sit) onto lead_man, N in parallel
# usage: run_lib.sh <lead_man.blend> <outdir> [N] [clip ...]
BL=$1; OUT=$2; N=${3:-3}; shift 3
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT"
if [ $# -gt 0 ]; then CL="$*"; else CL="$(tail -n +2 "$HERE/../../../../../mocap/clips.csv" | cut -d, -f1) idle_stand idle_sit"; fi
for c in $CL; do echo $c; done | xargs -P "$N" -I{} sh -c "[ -f '$OUT/{}.json' ] || ~/bpyenv/bin/python '$HERE/lib_clip.py' -- '$BL' {} '$OUT' > '$OUT/{}.log' 2>&1"
