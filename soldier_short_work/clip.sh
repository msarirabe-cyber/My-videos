#!/bin/bash
# clip.sh NAME FRAMEDIR FIRST LAST  -> soldier/NAME.mp4 (captions + soundtrack segment)
S=/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad; cd $S
N=$1; D=$2; F=$3; L=$4
rm -rf soldier/c_$N
bpyenv/bin/python work/comp.py soldier/words.json soldier/c_$N $F $L 540 960 $D:$F:$L > /dev/null 2>&1
T0=$(python3 -c "print(($F-1)/30)"); DUR=$(python3 -c "print(($L-$F+1)/30)")
ffmpeg -y -loglevel error -framerate 30 -start_number $F -i soldier/c_$N/c%04d.jpg -ss $T0 -t $DUR -i soldier/soundtrack.wav -c:v libx264 -pix_fmt yuv420p -crf 18 -c:a aac -b:a 192k -shortest soldier/$N.mp4
echo "CLIP $N $(ffprobe -v error -show_entries format=duration -of csv=p=0 soldier/$N.mp4)"
