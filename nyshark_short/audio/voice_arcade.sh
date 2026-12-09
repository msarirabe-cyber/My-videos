#!/bin/bash
# v12 (owner "much louder and clearer"): 11 kHz + 8-bit @35% (less mush than v11), wider top end, stronger compression, louder.
# STRONG ARCADE voice (owner 2026-12-09 picked sample C "arcade 8-bit" and asked "stronger"): 8 kHz sample-rate
# crunch + heavier 8-bit crush, kept intelligible with a presence boost, mud cut and firm compression. No echo.
# usage: voice_arcade.sh voice_raw.mp3 out.wav   (sped up 1.2x, pitch kept)
ffmpeg -y -v error -i "$1" -af "atempo=1.2,aformat=channel_layouts=mono,highpass=f=110:poles=2,aresample=11025,aresample=44100,acrusher=bits=8:mix=0.35:mode=lin:aa=1,lowpass=f=5200,equalizer=f=2600:t=q:w=1.3:g=7,equalizer=f=4200:t=q:w=1.5:g=3,equalizer=f=320:t=q:w=1:g=-5,acompressor=threshold=-26dB:ratio=5:attack=3:release=60:makeup=8,alimiter=limit=0.9,loudnorm=I=-9:TP=-1.0:LRA=5" -ar 44100 "$2"
