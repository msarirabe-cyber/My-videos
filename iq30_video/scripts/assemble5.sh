#!/bin/bash
# scene 5: PS1 frames (960x540, already nearest-upscaled from 480x270) -> previews / final 1920x1080 with the mix
F=${1:-/tmp/s5/full}; O=/home/user/My-videos/iq30_video/outputs; A=/home/user/My-videos/iq30_video/audio/scene5_mix.wav
ffmpeg -v error -y -framerate 24 -i $F/f%04d.png -i $A -t 6 -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 160k -shortest $O/scene5_preview6s.mp4
ffmpeg -v error -y -framerate 24 -i $F/f%04d.png -i $A -vf "scale=1920:1080:flags=neighbor" -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k -shortest $O/scene5_1920x1080.mp4
ffmpeg -v error -y -i $O/scene5_1920x1080.mp4 -vf "scale=960:540:flags=neighbor" -c:v libx264 -crf 24 -pix_fmt yuv420p -c:a aac -b:a 128k $O/scene5_960x540_phone.mp4
