#!/bin/bash
# splice the D parts, assemble all frames, encode 720x1280 + 1080x1920 with the sound mix
set -e
cd /home/user/My-videos
V=oven_phone_short; S=/tmp/claude-0/-home-user-My-videos/a37c9e0d-c582-5325-a731-659524fdabf2/scratchpad
xp() { git fetch -q origin "$1" && git show origin/$1:$V/parts/$2.mp4 > /tmp/$2.mp4 && ffmpeg -v error -y -i /tmp/$2.mp4 -start_number $3 $V/parts/segD/f%04d.png && echo "$2 ok"; }
xp claude/oven-segD segD 291 || echo "segD main missing"
xp claude/oven-rB1 segD_470_493 470; xp claude/oven-rB2 segD_494_516 494
xp claude/oven-rB1 segD_301_322 301 || echo "MISSING 301-322"
xp claude/oven-rB2 segD_323_344 323 || echo "MISSING 323-344"
xp claude/oven-rA3 segD_345_365 345 || echo "MISSING 345-365"
xp claude/oven-rA4 segD_366_386 366 || echo "MISSING 366-386"
ls $V/parts/segD | wc -l
rm -rf $S/fin; python3 $V/scripts/assemble.py $S/fin 516
ffmpeg -v error -y -framerate 30 -i $S/fin/f%04d.png -i $V/audio/mix.wav -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p -c:a aac -b:a 256k -t 17.2 $V/outputs/oven_phone_720x1280.mp4
ffmpeg -v error -y -i $V/outputs/oven_phone_720x1280.mp4 -vf scale=1080:1920:flags=lanczos -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p -c:a copy $V/outputs/oven_phone_final_1080x1920.mp4
python3 $V/scripts/sheets.py $S/fin $V/qa/sheets 1 516
ffprobe -v error -show_entries format=duration:stream=width,height,nb_frames -of compact $V/outputs/oven_phone_final_1080x1920.mp4
