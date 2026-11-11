#!/bin/bash
# Full render of the soldier Short: 720x1280 Cycles, low samples, no motion blur; per-shot commit; final comp/upscale to 1080x1920.
S=/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad; R=/home/user/My-videos
cd $S
export SOLDIER_ASSETS=$S/soldier/x/soldier_short MARINE_BLEND=$S/marine/out/marine_rigged_fingers.blend SOLDIER_WORK=$S/work
OUTD=$R/outputs/soldier_short; mkdir -p $OUTD/shots; LOG=$OUTD/render_times.txt
SAMPLES=${SAMPLES:-12}
push() { cd $R; git add -A outputs/soldier_short soldier_short_work >/dev/null 2>&1; git commit -q -m "$1

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01VrAXegqeWkwW6fWrNmqJWz" >/dev/null 2>&1
  for i in 1 2 3 4; do git push -q -u origin claude/render-last-donut-3d-wefgga >/dev/null 2>&1 && break; sleep $((2**i)); done; cd $S; }
cp $S/work/{chars.py,env.py,shots.py,shots_b.py,comp.py,audio.py,render_all.sh,newspaper.png,leaflet.png,order.png,bubble_officer.png,dave_cardigan.jpg,dave_suit.jpg} $R/soldier_short_work/ 2>/dev/null
[ -f $LOG ] || echo "Soldier Short render log (720x1280, Cycles CPU 4 cores, ${SAMPLES} samples + denoise, no motion blur)" > $LOG
T0=$(date +%s)
for spec in "1 1 75" "2 70 150" "3 145 228" "4 223 324" "5 319 411" "6 412 474" "7 475 519" "8a 520 555" "8b 550 579" "9 580 669" "10 670 729" "11 730 792" "12 787 882" "13 877 1071"; do
  set -- $spec; N=$1; F=$2; L=$3
  if [ -f $OUTD/shots/shot$N.mp4 ]; then continue; fi
  s0=$(date +%s)
  bpyenv/bin/python work/shots.py $N soldier/final/$N $F $L $SAMPLES 720 1280 > soldier/final_$N.log 2>&1
  cnt=$(ls soldier/final/$N 2>/dev/null | wc -l); want=$((L - F + 1))
  if [ "$cnt" -lt "$want" ]; then echo "shot $N FAILED ($cnt/$want frames) see final_$N.log" >> $LOG; push "Soldier Short: shot $N render failed"; continue; fi
  dt=$(( $(date +%s) - s0 ))
  ffmpeg -y -loglevel error -framerate 30 -start_number $F -i soldier/final/$N/g%04d.jpg -c:v libx264 -pix_fmt yuv420p -crf 14 $OUTD/shots/shot$N.mp4
  printf "shot %-3s frames %4d-%4d  %4d frames  %6ds  (%.1f s/frame)\n" $N $F $L $want $dt $(python3 -c "print($dt/$want)") >> $LOG
  push "Soldier Short: shot $N rendered (720x1280)"
done
# composite at 1080x1920 (upscale + transitions + captions + rain/pop-up/bubble), add sound
s0=$(date +%s)
rm -rf soldier/final_comp
bpyenv/bin/python work/comp.py soldier/words.json soldier/final_comp 1 1071 1080 1920 soldier/final:0:0 > soldier/final_comp.log 2>&1
ffmpeg -y -loglevel error -framerate 30 -start_number 1 -i soldier/final_comp/c%04d.jpg -i soldier/soundtrack.wav -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart $OUTD/soldier_short_1080x1920.mp4
dt=$(( $(date +%s) - s0 )); tot=$(( $(date +%s) - T0 ))
echo "composite + upscale to 1080x1920 + encode: ${dt}s" >> $LOG
echo "this run total: ${tot}s" >> $LOG
cp $S/soldier/x/soldier_short/CREDITS.md $OUTD/CREDITS.md
push "Soldier Short: final 1080x1920 video"
echo ALLDONE >> $LOG
