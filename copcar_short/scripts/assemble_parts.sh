#!/bin/bash
# fetch the helpers' part videos (made from commit >= d75af23) and join them: parts 1..N (contiguous) + voice/SFX
# usage: assemble_parts.sh <out.mp4> [partial]   (partial: use partN_partial.mp4 where the full part isn't there yet)
set -e; cd "$(dirname "$0")/.."
OUT=$1; MODE=$2; rm -f /tmp/parts.txt; n=0
for i in 1 2 3 4 5 6 7 8; do
  git fetch -q origin copcar-render-part$i 2>/dev/null || break
  # only commits made after the final code (d75af23) count
  # the commit that last changed the part video itself must contain d75af23 (a merge alone doesn't count)
  pc=$(git log -1 --format=%H FETCH_HEAD -- ":/copcar_short/parts/part$i.mp4" ":/copcar_short/parts/part${i}_partial.mp4")
  if [ -z "$pc" ] || ! git merge-base --is-ancestor d75af23 $pc 2>/dev/null; then break; fi
  if git cat-file -e FETCH_HEAD:copcar_short/parts/part$i.mp4 2>/dev/null; then f=part$i.mp4; full=1
  elif [ "$MODE" = partial ] && git cat-file -e FETCH_HEAD:copcar_short/parts/part${i}_partial.mp4 2>/dev/null; then f=part${i}_partial.mp4; full=0
  else break; fi
  git show FETCH_HEAD:copcar_short/parts/$f > /tmp/p$i.mp4
  echo "file '/tmp/p$i.mp4'" >> /tmp/parts.txt; n=$i
  [ $full = 1 ] || break
done
[ $n -gt 0 ] || { echo "NO PARTS"; exit 1; }
ffmpeg -y -loglevel error -f concat -safe 0 -i /tmp/parts.txt -c copy /tmp/joined.mp4
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 /tmp/joined.mp4)
ffmpeg -y -loglevel error -i /tmp/joined.mp4 -i audio/mix.wav -filter_complex "[0:v]scale=1080:1920:flags=lanczos[v]" \
  -map "[v]" -map 1:a -c:v libx264 -crf 17 -preset medium -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -t $D -movflags +faststart $OUT
echo "PARTS $n DURATION $D"
