#!/bin/bash
# STRONG ARCADE voice (owner 2026-12-09 picked sample C "arcade 8-bit" and asked "stronger"): 8 kHz sample-rate
# crunch + heavier 8-bit crush, kept intelligible with a presence boost, mud cut and firm compression. No echo.
# usage: voice_arcade.sh voice_raw.mp3 out.wav   (sped up 1.2x, pitch kept)
ffmpeg -y -v error -i "$1" -af "atempo=1.2,aformat=channel_layouts=mono,highpass=f=110:poles=2,aresample=8000,aresample=44100,acrusher=bits=6:mix=0.5:mode=lin:aa=1,lowpass=f=4200,equalizer=f=2400:t=q:w=1.2:g=7,equalizer=f=320:t=q:w=1:g=-4,acompressor=threshold=-22dB:ratio=4:attack=4:release=70:makeup=5,alimiter=limit=0.9,loudnorm=I=-10:TP=-1.0:LRA=5" -ar 44100 "$2"
