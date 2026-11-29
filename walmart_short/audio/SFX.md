# walmart_short - audio (mix.wav, 48 kHz stereo, 18.9 s)
Voice: walmart_voice.mp3 from 0.0 s, peak -3 dBFS. No music. Last 0.4 s faded out.
All sound effects are SYNTHESIZED in code (numpy/scipy: filtered noise, impulses, resonators) - no downloaded files, no licence needed (own work).
SFX peaks sit 10-19 dB under the voice peak.

| Effect | Time (s) | Level vs voice | How |
|---|---|---|---|
| Store ambience (HVAC hum + distant murmur) | 0.0-18.9 | ~-31 dB | low-passed noise + 60/120 Hz hum; granular band-passed noise bursts |
| Cart wheel rattle (rolling) | 0.0-1.9 | -16 dB | random ticks through metal resonators + rumble |
| Cart rattle (fast shove to doors) | 11.2-12.6 | -13 dB | same, faster tick rate |
| Knuckle cracks | 3.00-3.28 | -14..-16 dB | 4 short band-passed pops |
| Police radio crackle + squelch (off-screen, right) | 3.5-4.2 | -18..-19 dB | band-limited crackle, garble, soft clip; squelch tail at 4.02 |
| Kids' chatter/laughter | 4.4-9.8, 12.2-14.4 | ~-25..-28 dB | formant-like noise bursts + pulsed laughs |
| Toy box into cart (cardboard thump) | 8.8 | -12 dB | low-passed decaying noise + body resonance |
| High-five clap | 9.3 | -13 dB | short band-passed burst |
| Footsteps (cops stepping in) | 12.2-13.0 | -16..-22 dB | 14 random steps, spread in stereo |
| Handcuff ratchet click | 15.10-15.24 | -10..-12 dB | 7 metallic resonator clicks |
| Footsteps walking out | 16.5-18.9 | -16 dB fading to -30 dB | 3 walkers, 2 steps/s |

Preview: mix_preview6s.wav = first 6 s.
