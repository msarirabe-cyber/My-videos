#!/bin/bash
# CLEARER retro voice pass (owner 2026-12-09: "voiceover louder and clearer"): keeps a light PS1/retro colour
# (11 kHz band-limit, light 8-bit grit, short room) but no heavy crush/triple low-pass/wobble; presence boost + compression.
# usage: retro_clear.sh voice_raw.mp3 out.wav   (sped up 1.2x, pitch unchanged)
ffmpeg -y -v error -i "$1" -af "atempo=1.2,aformat=channel_layouts=mono,highpass=f=90,aresample=11025,aresample=44100,acrusher=bits=8:mix=0.25:mode=lin:aa=1,highpass=f=140:poles=2,lowpass=f=5000:poles=2,equalizer=f=2600:t=q:w=1.2:g=4,equalizer=f=250:t=q:w=1:g=-2,acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=4,aecho=0.85:0.3:28:0.07,loudnorm=I=-13:TP=-1.0:LRA=7" -ar 44100 "$2"
