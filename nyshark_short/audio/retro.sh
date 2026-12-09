#!/bin/bash
# retro PS1 audio pass (PROMPT: mono, 7 kHz, 5-bit crunch 80% mix, 180-3400 Hz, steep LP 3.2k after crush, treble -6, bass +3, tape wobble, room echo, -15 LUFS)
# usage: retro.sh in out [pre-filters]
PRE=${3:-anull}
ffmpeg -y -v error -i "$1" -af "$PRE,aformat=channel_layouts=mono,aresample=7000,aresample=44100,acrusher=bits=5:mix=0.8:mode=lin:aa=0,highpass=f=180:poles=2,lowpass=f=3400:poles=2,lowpass=f=3200:poles=2,lowpass=f=3200:poles=2,lowpass=f=3200:poles=2,treble=g=-6:f=3000,bass=g=3:f=150,vibrato=f=0.7:d=0.025,aecho=0.8:0.55:35|60:0.18|0.10,loudnorm=I=-15:TP=-1.5:LRA=11" -ar 44100 "$2"
