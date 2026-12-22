#!/bin/bash
# v3: v2 with the D8 bite shot (frames 2401-2469) from frames_d8/D. Re-encodes only piece 2 (55-83 s), joins with v2's pieces.
set -e
S=$(cd "$(dirname "$0")" && pwd); BV=/mnt/project-files/bokito_video
MAIN=/tmp/bk_asm/main_v3 FR=$BV/frames_hq python3 "$S/bk_gather.py" | tail -3
for f in $(seq -f %05g 2401 2469); do
  [ -s $BV/frames_d8/D/$f.png ] || { echo "missing D8 frame $f"; exit 1; }
  ln -sf $BV/frames_d8/D/$f.png /tmp/bk_asm/main_v3/$f.png
done
FR=/tmp/bk_asm/main_v3 START=55 END=83 OUT=/tmp/bk/p2v3.mp4 bash "$S/bk_piece.sh"
OUT=$BV/bokito_final_v3.mp4 MIX=$BV/_pieces/mix.wav bash "$S/bk_join.sh" $BV/_pieces/p1.mp4 /tmp/bk/p2v3.mp4 $BV/_pieces/p3b.mp4
