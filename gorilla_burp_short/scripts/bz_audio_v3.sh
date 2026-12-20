#!/bin/bash
# v3 sound: voice processed on its own (compressor + limiter, steady level), effects/burps on their own 8 dB under,
# summed with only a 1 ms peak catcher, so nothing ever pulls the voice down at the burps. Same frames as v2.
set -e; S=/tmp/work/burp/scripts; T=/tmp/work/burp/post; D=/mnt/project-files/gorilla_burp_short
STEMS=1 BURP_GAIN=1.1 /tmp/bv/bin/python $S/bz_audio.py $T/mix_v3.wav
ffmpeg -v error -y -i $T/mix_v3_voice.wav -af "atempo=1.1,acompressor=threshold=-30dB:ratio=4:attack=5:release=100:makeup=1" $T/vc.wav
M=$(ffmpeg -nostats -i $T/vc.wav -af ebur128 -f null - 2>&1 | grep -E "^\s+I:" | awk '{print $2}')
G=$(python3 -c "print(round(-10.5-($M),2))")
ffmpeg -v error -y -i $T/vc.wav -af "volume=${G}dB,alimiter=limit=0.89:attack=2:release=40:level=disabled" $T/vf.wav
ffmpeg -v error -y -i $T/mix_v3_fx.wav -af "atempo=1.1" $T/fxt.wav
ffmpeg -v error -y -i $T/vf.wav -i $T/fxt.wav -filter_complex "[1:a]volume=-8dB[f];[0:a][f]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.97:attack=1:release=10:level=disabled[m]" -map "[m]" -ar 48000 $T/mix_v3_final.wav
ffmpeg -v error -y -i $D/gorilla_burp_final_v2.mp4 -i $T/mix_v3_final.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -ar 48000 -t 13.257576 $D/gorilla_burp_final_v3.mp4
