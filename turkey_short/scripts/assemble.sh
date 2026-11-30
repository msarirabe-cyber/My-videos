#!/bin/bash
# join the render parts -> 5-frame dissolve at 2.34 s (A frames 71-75 over B 71-75) -> upscale 1080x1920 -> voice+SFX
set -e; cd "$(dirname "$0")/.."
P=parts
ls $P/A_*.mp4 | sort > /tmp/a.txt; ls $P/B_*.mp4 | sort > /tmp/b.txt
sed 's/^/file /' /tmp/a.txt | sed "s#file #file '$PWD/#; s#\$#'#" > /tmp/a_list.txt
sed 's/^/file /' /tmp/b.txt | sed "s#file #file '$PWD/#; s#\$#'#" > /tmp/b_list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i /tmp/a_list.txt -c copy /tmp/A.mp4      # frames 1-75
ffmpeg -y -loglevel error -f concat -safe 0 -i /tmp/b_list.txt -c copy /tmp/B.mp4      # frames 71-609
# A ends at 2.50 s; B starts at frame 71 = 2.333 s: xfade over the 5 shared frames (0.1667 s)
ffmpeg -y -loglevel error -i /tmp/A.mp4 -i /tmp/B.mp4 -i audio/mix.wav -filter_complex \
 "[0:v]settb=1/30,fps=30[a];[1:v]settb=1/30,fps=30[b];[a][b]xfade=transition=fade:duration=0.1667:offset=2.3333,scale=1080:1920:flags=lanczos,format=yuv420p[v]" \
 -map "[v]" -map 2:a -c:v libx264 -crf 17 -preset medium -r 30 -c:a aac -b:a 192k -t 20.3 -movflags +faststart outputs/turkey_v1_full.mp4
ffprobe -v error -show_entries format=duration:stream=width,height,nb_frames -of csv=p=0 outputs/turkey_v1_full.mp4
