#!/bin/bash
# extract helper renders (mp4 on their branches) into parts/segX/f####.png with global frame numbers
cd /home/user/My-videos
x() { # branch path seg start
  git fetch -q origin "$1" && git show FETCH_HEAD:"$2" > /tmp/part.mp4 || return 1
  mkdir -p oven_phone_short/parts/$3
  ffmpeg -v error -y -i /tmp/part.mp4 -start_number $4 oven_phone_short/parts/$3/f%04d.png
  echo "$3 from $4: $(ffprobe -v error -count_frames -show_entries stream=nb_read_frames -of csv=p=0 /tmp/part.mp4) frames"
}
case "$1" in
  A) x claude/oven-rA3 oven_phone_short/parts/segA_31_63.mp4 segA 31; x claude/oven-rA4 oven_phone_short/parts/segA_64_96.mp4 segA 64;;
  B) x claude/oven-rB1 oven_phone_short/parts/segB_90_142.mp4 segB 90; x claude/oven-rB2 oven_phone_short/parts/segB_143_196.mp4 segB 143;;
  C) x claude/oven-segC oven_phone_short/parts/segC.mp4 segC 195;;
  D) x claude/oven-segD oven_phone_short/parts/segD.mp4 segD 291;;
esac
