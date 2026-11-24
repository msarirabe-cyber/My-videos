#!/bin/bash
# Final render (owner chose STANDARD): 720x1280, fast settings (24 samples, denoised), every scene in order.
# Re-running resumes: frames that already exist are skipped (scenes already complete are skipped too). Upscale to 1080x1920 + overlay/encode is done by post.py afterwards.
cd "$(dirname "$0")"
OUT=../work/final; mkdir -p $OUT
for s in "sky 1 173" "truck 174 312" "yard 313 839" "high 840 1293" "dusk 1294 1421"; do
  set -- $s; have=0; for f in $(seq $2 $3); do [ -f $OUT/$(printf f%04d.png $f) ] && have=$((have+1)); done
  [ $have -eq $(( $3 - $2 + 1 )) ] && continue
  start=$(date +%s)
  /home/user/bl/bin/python run.py $1 render $2 $3 720 1280 24 $OUT > /tmp/final_$1.log 2>&1
  echo "$1 $2-$3 $(( $(date +%s) - start )) s" >> $OUT/times.txt
done
echo done >> $OUT/times.txt
