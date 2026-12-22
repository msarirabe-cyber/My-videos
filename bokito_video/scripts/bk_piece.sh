#!/bin/bash
# Deadline helper: one VIDEO-ONLY piece of the final (START..END seconds) so pieces can be encoded as their frames land;
# bk_join.sh then joins the pieces and lays the whole mix under them. Cut each piece inside a take, never on a cut.
# usage: START=0 END=60 OUT=/tmp/bk/p1.mp4 [FR=/tmp/bk_asm/main] [PRESET=medium] bash bk_piece.sh
set -e
S=$(cd "$(dirname "$0")" && pwd)
export FR=${FR:-/tmp/bk_asm/main}; export XF=${XF:-/tmp/bk_asm/xfade}; CRF=${CRF:-16}; PRESET=${PRESET:-medium}
read F0 F1 <<< $(python3 -c "s,e=$START,$END; print(1+round(s*30), round(e*30))")
echo "piece frames $F0-$F1 -> $OUT"
python3 "$S/bk_post.py" "$F0" "$F1" | ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - -an \
  -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -c:v libx264 -preset "$PRESET" -crf "$CRF" -profile:v high -pix_fmt yuv420p "$OUT"
ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of default=nw=1 "$OUT"
