#!/bin/bash
# rare_traits_long: compose the long video in 4 parts side by side, then join and add the mixed sound once.
# usage: bash rt_join.sh FRAMES_ROOT MIX.wav OUT.mp4 STRIP_DIR
set -e
R=/home/user/My-videos/rare_traits_long/scripts; T=$(mktemp -d)
NG=$(/root/bvenv/bin/python -c "import json;S=json.load(open('$R/../timeline.json'));print(int(round(S[-1]['t1']*24)))")
Q=$(( (NG + 3) / 4 )); : > $T/list.txt
for i in 0 1 2 3; do a=$((i*Q+1)); b=$(( (i+1)*Q )); [ $b -gt $NG ] && b=$NG
  NOAUDIO=1 G0=$a G1=$b /root/bvenv/bin/python $R/rt_compose.py "$1" "$2" $T/p$i.mp4 "$4" > $T/p$i.log 2>&1 &
  echo "file '$T/p$i.mp4'" >> $T/list.txt; done
wait; cat $T/p*.log
ffmpeg -y -loglevel error -f concat -safe 0 -i $T/list.txt -i "$2" -map 0:v -map 1:a -c:v copy \
  -af "acompressor=threshold=-20dB:ratio=4:attack=5:release=80:makeup=2,alimiter=limit=0.9,loudnorm=I=-8:TP=-0.5:LRA=9" \
  -ar 48000 -c:a aac -b:a 192k -t $(/root/bvenv/bin/python -c "print($NG/24)") "$3"
echo joined "$3"
