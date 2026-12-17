#!/bin/bash
# 16:9 render lane for the "sued himself" Short.
# usage (from the repo root, on branch claude/sued-wide-setup): bash sued_wide/sued_wide_lane.sh LANE "SCENE FIRST LAST" ...
# Writes JPG frames to /home/user/sued_wide/<SCENE>/ and, at the end, sued_wide/parts/sued_laneLANE.tgz (all frames of this lane).
R=$(cd "$(dirname "$0")/.." && pwd); S=/home/user/sued_s; LANE=$1; shift; RANGES=("$@")
if [ ! -f $S/ok ]; then
  T=$(mktemp -d)
  for b in keith soldier reeser sued; do
    mkdir -p $S/$b/x; z=$R/${b}_bundle.zip
    if ls $R/${b}_bundle.z01 >/dev/null 2>&1; then zip -q -s 0 $z --out $T/$b.zip; z=$T/$b.zip; fi
    unzip -qo $z -d $S/$b/x
  done
  (cd $S/keith/x/keith_short && for z in *.zip; do mkdir -p a/${z%.zip}; unzip -qo $z -d a/${z%.zip}; done
   for z in a/*/source/*.zip; do [ -f "$z" ] && unzip -qo "$z" -d "$(dirname "$z")"; done)
  mkdir -p $S/sued/work $S/work; tar -xzf $R/sued_wide/sued_work.tgz -C $S/sued/work
  for h in evening_road_01_puresky qwantani_night_puresky; do
    curl -sfL -o $S/keith/x/keith_short/${h}_4k.hdr https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/${h}_4k.hdr
  done
  touch $S/ok
fi
if [ ! -x /home/user/bl/bin/python ]; then python3.11 -m venv /home/user/bl && /home/user/bl/bin/pip -q install bpy==4.2.0 numpy pillow; fi
fc-list | grep -q DejaVuSans-Oblique || (apt-get update -q >/dev/null 2>&1; apt-get install -y -q fonts-dejavu-extra >/dev/null 2>&1 || true)
export KEITH_ASSETS=$S/keith/x/keith_short KEITH_WORK=$S/sued/work SOLDIER_ASSETS=$S/soldier/x/soldier_short SOLDIER_WORK=$S/work
export REESER_ASSETS=$S/reeser/x/reeser_short REESER_WORK=$S/sued/work SUED_ASSETS=$S/sued/x/sued_short SUED_WORK=$S/sued/work
export PYTHONPATH=$R/sued_short_work:$R/keith_short_work:$R/reeser_short_work WIDE_K=0.9
OUT=/home/user/sued_wide; mkdir -p $OUT
for r in "${RANGES[@]}"; do
  set -- $r
  ( cd $R/sued_short_work && /home/user/bl/bin/python sued_shots.py $1 $OUT/$1 $2 $3 24 1920 1080 >> $OUT/$1.log 2>&1 )
done
mkdir -p $R/sued_wide/parts; n=0
for r in "${RANGES[@]}"; do set -- $r; for f in $(seq $2 $3); do [ -f $OUT/$1/$(printf g%04d.jpg $f) ] && n=$((n+1)); done; done
(cd $OUT && tar -czf $R/sued_wide/parts/sued_lane$LANE.tgz $(for r in "${RANGES[@]}"; do set -- $r; for f in $(seq $2 $3); do p=$1/$(printf g%04d.jpg $f); [ -f $p ] && echo $p; done; done))
echo "lane $LANE frames $n"
