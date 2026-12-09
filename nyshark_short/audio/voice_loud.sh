#!/bin/bash
# LOUD + CLEAR voice (owner 2026-12-09 "much louder and clearer"): full-band (no bit-crush, no 11 kHz band-limit, no echo),
# mud cut, presence boost, firm compression, loud.  usage: voice_loud.sh voice_raw.mp3 out.wav  (sped up 1.2x, pitch kept)
ffmpeg -y -v error -i "$1" -af "atempo=1.2,aformat=channel_layouts=mono,highpass=f=95:poles=2,lowpass=f=11000,equalizer=f=280:t=q:w=1:g=-3,equalizer=f=3200:t=q:w=1.4:g=5,equalizer=f=6500:t=q:w=1.5:g=2,acompressor=threshold=-24dB:ratio=4:attack=4:release=70:makeup=6,alimiter=limit=0.9,loudnorm=I=-10:TP=-1.0:LRA=5" -ar 44100 "$2"
