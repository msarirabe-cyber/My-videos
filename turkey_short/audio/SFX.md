# turkey_short - audio (mix.wav, 48 kHz stereo, 20.3 s)
Voice: turkey_voice.mp3 from 0.0 s (original timing), voice ends 18.96 s. No music (owner adds it). Last 0.4 s faded.
Loudness: -14.0 LUFS integrated, true peak -0.8 dBFS, no clipping (look-ahead gain limiter).
Word timing: words.json (openai-whisper small.en, word timestamps). Matches PLAN.txt key words.

**Licence: ALL sound effects are SYNTHESIZED in code by `make_mix.py` (numpy/scipy: filtered noise, random impulses, sine sweeps, simple reverb) - own work, no downloaded files, no third-party licence. Safe for commercial use.**
SFX are gently ducked (max 3 dB) under the voice. Levels below = SFX peak vs voice peak.

| Effect | Time (s) | Level vs voice | How |
|---|---|---|---|
| Fire roar + crackle (opening, burning garage) | 0.00-2.34 | -15..-18 dB | low-passed rumbling noise + random crackle pops |
| Dissolve swoosh | 2.1-2.65 (centre 2.34) | -24 dB | band-pass sweep on noise |
| Suburban ambience (light wind + birds) | 2.3-8.6, 14.0-20.3 (ducked during fire) | ~-28..-40 dB | low-passed noise wind + synthesized chirps |
| Propane burner hiss | 2.6-10.1 | -32 dB | high-passed + low-band noise, slight flutter |
| Oil sizzle (gentle, then harsh after contact) | 2.7-12.0 | -36 -> -20 dB | dense tiny band-passed pops |
| Footsteps walking in (concrete) | 2.55-4.6 | -30 dB | 4 steps, heel thump + scuff, small room reverb |
| Plunge "whump" | 8.64 | -14 dB | low sine drop + thud |
| Violent bubbling | 8.64-10.7 | -13..-22 dB | ~1100 rising-pitch bubble blips + low boil rumble |
| Steam burst hiss | 8.64-10.1 | -16 dB fading | high-passed noise |
| Fire WHOOSH (fireball) | 10.10 (1.6 s) | -7 dB | swelling low noise + 55 Hz boom |
| Crackling flames | 10.1-20.3 (-24 dB on the lawn 13.9-17.1) | -14..-24 dB | as opening |
| Smoke alarm beeping (garage) | 10.6-13.9 | -21 dB fading to -34 dB | 3150 Hz 3-beep pattern, room reverb, panned right |
| Running steps on concrete | 11.9-13.2 (+2 stopping steps 13.25, 13.65) | -18 dB | ~3 steps/s |
| Slow steps on grass | 13.9-15.2 | -23 dB | soft crunchy grass texture, 1.25 steps/s |

Re-timing: edit the `EV` dict at the top of make_mix.py and re-run it (5 s).
Preview: mix_preview6s.wav = first 6 s.
