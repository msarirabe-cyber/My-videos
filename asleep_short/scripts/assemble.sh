#!/bin/bash
# join part1 + part2 (+ optional local tail), upscale to 1080x1920, captions + audio, exports
set -e
cd "$(dirname "$0")/../.."
SP=${SP:-/tmp/asleep_assemble}; mkdir -p $SP/frames asleep_short/outputs
rm -f $SP/frames/*
ffmpeg -loglevel error -y -i asleep_short/part1.mp4 -start_number 1 $SP/frames/%04d.png
N1=$(ls $SP/frames | wc -l)
ffmpeg -loglevel error -y -i asleep_short/part2.mp4 -start_number $((N1+1)) $SP/frames/%04d.png
if [ -n "$TAIL_DIR" ]; then cp -n $TAIL_DIR/*.png $SP/frames/ 2>/dev/null || true; fi
N=$(ls $SP/frames | wc -l); echo "frames $N"
~/bvenv/bin/python asleep_short/scripts/audio.py asleep_short/outputs    # voice track (owner: no SFX, no music)
ffmpeg -loglevel error -y -i asleep_short/outputs/voice_only.wav -af "volume=7.6dB,alimiter=limit=0.85:level=false" -ar 48000 -ac 2 $SP/v.wav && mv $SP/v.wav asleep_short/outputs/voice_only.wav   # louder: about -14.5 LUFS, peak -1.3 dBTP
~/bvenv/bin/python asleep_short/scripts/compose.py $SP/frames 1 $N asleep_short/outputs/voice_only.wav asleep_short/outputs/asleep_final_1080x1920.mp4 1080x1920
rm -rf asleep_short/outputs/asleep_final_1080x1920.mp4_frames asleep_short/outputs/mix.wav asleep_short/outputs/sfx_only.wav
