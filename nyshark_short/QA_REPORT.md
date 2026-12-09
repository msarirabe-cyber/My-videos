# QA REPORT - NEW YORKERS vs SHARKS (267 frames, 24 fps, 11.1 s)

All scans were run on EVERY frame of the final render. Raw results are in `qa/*.json`; contact sheets of all 267 frames are in `qa/sheet_01-09.jpg`.

## Scripted scans: final results
| Scan | Shot 1 | Shot 2 | Shot 3 | Shot 4 | Shot 5 | Shot 6 |
|---|---|---|---|---|---|---|
| Frames checked | 78 | 23 | 58 | 27 | 41 | 40 |
| Human body (joints 10.2, jitter, shake, floor sink, foot slide) | 0 failures (New Yorker, 1.80 m) | - | - | - | 0 failures (blond, 1.77 m) | 0 failures (blond, 1.74 m) |
| Body/prop intersections (incl. tie) | 0 | - | - | - | 0 | 0 |
| Camera never still / no jitter | 0 | 0 | 0 | 0 | 0 | 0 |
| Focus inside frame | 0 | 0 | 0 | 0 | 0 | 0 |
| Snail resting on rock (0-3 mm gap) | - | - | 0 | - | - | - |
| Swallow check | - | - | - | - | - | 0 |
| Black / blank / flash frames (image scan) | 0 | 0 | 0 | 0 | 0 | 0 |

- **Teeth (evil-grin texture):** every changed texel is inside the eye/mouth zones (0 outside). All 73 tooth texels sit inside the mouth, within 6 texels of the dark interior: 0 outside.
- **Intended exclusion (logged):** f241-246, the blond man and the shark. The shark's jaws close over him and he is gone from f246 (swallowed whole). This is the only frame range where body-to-shark contact is allowed.
- **PS1 wobble** was switched off during the measurements so the vertex snapping doesn't count as jitter.

## Frame-by-frame check: what I found and fixed
1. Shot 1, f60-62: the teeth-snap face was a blurry "angry" texture. It now uses the clean closed-mouth face (a deliberate 3-frame snap).
2. Shot 5: the shark fin was hidden behind him. His approach path now comes from his left, and the fin rises at the end (f215-227).
3. Shot 5: the SUBSCRIBE button was cut off at the right edge. The button and camera were moved and it is now fully in frame.
4. Shot 6: the crash spray filled the sky like hail. It is now a translucent splash crown with a spray column, still moving on the last frame.
5. Shot 6: dark specks near his head (breach drops seen against the light). The drops are now brighter and lower, and no drips fall near him.
6. Shot 6: the swallow wasn't clear. The jaws now close over his chest at f245 and he is gone from f246.
7. Blond man: mocap hand/head jitter. The curves were filtered (Gaussian on rotations and root), and the scan is now at 0.
8. Tie touched his shirt (0.2 cm intersection). It now sits 8 mm off the shirt: 0.

## Independent review (fresh agent, did not make the video)
What it said, and what I did:
- **Swallow unreadable:** fixed (item 6).
- **Specks near his head could read as debris:** fixed (item 5).
- **Splash looks like ice:** made translucent and softer, with more spray (item 4).
- **Shot 2 charge not close or fast enough:** now 15 frames, and the open mouth fills the frame from f93.
- **Shot 4 copies shot 2:** it now enters from the left, close, swerves, and turns to the lens.
- **Snail's rock looks like water:** made it a matte stone.
- **Button cut off:** fixed (item 3).
- **Fin too early:** now rises only at the end.
- **Grin drops f60-62:** kept on purpose (the teeth-snap beat, with its sound). Now a clean closed mouth.
- **Shot 6 cut "late":** kept. The voice actually cuts off at 9.45 s (f228), not 9.18 s, per Whisper plus the silence check.
- **Blond man looks like a "bust" / arms under water:** kept. He is waist-deep in the sea as the PLAN says, and his arms go into the water.
- **Other passes:** the voice matches the visuals, the only text is the allowed SUBSCRIBE button and the shirt print, there is no gore, the camera moves in every shot with no back-to-back repeats, and the ending is still moving.

## Notes
- **Renderer:** Cycles CPU, 16 samples (EEVEE is slow in this container; same deviation as iq30). Render time for all 267 frames is about 6 min.
- **Snail asset zip:** it was damaged (see CREDITS.md). The texture was rebuilt for the unreadable rows.

## v2 - owner changes 2026-12-09
- **Voice louder and clearer:** new light retro pass (`audio/retro_clear.sh`). It uses an 11 kHz band-limit and light 8-bit grit, with a presence boost and compression. The heavy 5-bit crush, the triple 3.2 kHz low-pass and the tape wobble are gone. During speech the voice now sits about 16 dB above the effects (was 7) and about 23 dB above the music (was 17). The old voice is kept as `audio/voice_v1_heavy_retro.wav`. Timing is identical (cross-correlation lag 5 ms).
- **Sync ("everything happens too late"):** the picture and all its sound effects now run 6 frames (0.25 s) ahead of the voice. Each visual lands just before its word, and the shark breach now hits on "subscri-". The video uses rendered frames 7-273 (shot 6 was extended to 273 so the length stays 267 frames / 11.1 s). Sound effects use `ft(f) = (f-1-6)/24`.
- **Retro titles (owner request, overrides the no-text rule):** "NEW YORKER" (yellow-orange) from frame 43, and "SHARK" (blue) on both "shark" words. They use a 5x7 pixel font built in code (`scripts/retrofont.py`), with a black outline, an extruded shadow and a pop-in bounce. A chiptune blip plays under each pop.
- **Retro SUBSCRIBE button:** a chunky low-poly block with a 160x40 pixel-art face (nearest filtering): dark border, highlight and shade rows, a pixel bell and pixel letters. There is no YouTube logo.
- **Re-checked:** shots 5-6 scans are still at 0 (joints, jitter, intersections, camera, focus, swallow). All 267 output frames: 0 black, blank or flash frames.

## v3 - owner changes 2026-12-09
- **Shark (shot 2):** jaws open from the first frame. The shark no longer stops: it swims straight into the lens, and the last frame (101) is inside the open mouth. That frame is logged as an intended focus-out.
- **Snail (shot 3):** an evil grin (dark crescent with pointed teeth). Each grin vertex is anchored to the head surface, with one shape key per frame, so it follows the head with 0 drift.
- **Rifle (shot 3):** the uploaded SG553 (CC BY, credited). It is held at the snail's side, resting on the rock, and aimed at the camera (about 10 degrees beside the lens so its length reads). It fires 21 rounds in bursts: a muzzle flash per round, tracers, bolt kick, muzzle climb, and gun sounds. Brass casings land and stay on the rock.
- **Scans at 0:**
  - Shot 3: rifle touches the body without going in (every frame, with and without the PS1 vertex snap); rifle resting on the rock is within -0.2 to +0.8 mm; grin is on the head.
  - Shot 2: camera and focus checks pass; frame 101 (inside the mouth) is intended.
  - All 267 output frames: 0 black, blank or flash frames.

## v4 - owner change 2026-12-09
- **New Yorker (shot 1):** mouth open for the first second (picture frames 1-30 use his open-mouth "talk" face, with no blinks), then neutral, then the evil grin on "New Yorker" as before. Frames 1-32 were re-rendered. All 267 output frames: 0 black, blank or flash frames.

## v5 - owner change 2026-12-09
- **New Yorker (shot 1):** the owner meant the toothy grin. He now shows the open evil grin with teeth from the very first frame (it replaces the v4 plain open mouth). The teeth snap at frames 60-62 stays. Frames 1-42 were re-rendered. All 267 output frames: 0 black, blank or flash frames, and the teeth stay inside the mouth.

## v6 - owner change 2026-12-09 ("much louder and clearer" + Slimey Films logo)
- **Voice:** new loud, clean chain (`audio/voice_loud.sh`). It is full-band, with no bit-crush, no 11 kHz band-limit and no echo. It cuts mud, boosts presence and uses firm compression. Timing is unchanged (5 ms lag vs v2). The v2 voice is kept as `audio/voice_v2_retro_clear.wav`.
- **Mix:** effects are 17 dB under the voice, music 27 dB under, gunfire 15 dB under (each 4 dB lower than before). The whole mix is limited to about -10.6 LUFS (v2 was -14).
- **Logo:** "SLIMEY FILMS" in retro pixel letters ("SLIMEY" in slime green with growing drips, "FILMS" in white). It pops in at picture frame 250, after the voice ends and as the shark crashes down, and stays to the last frame, in the empty water area below the splash.
- **Checks:** all 267 output frames: 0 black, blank or flash frames.

## v7 - owner change 2026-12-09 (logo like the owner's reference, low-poly PS1)
- **Logo:** "SLIMEY FILMS" as chunky golden-yellow 3D letters with a dark olive extrusion; each letter is slightly tilted (the owner's reference look).
  - Made low-poly PS1: 2 curve segments per letter, flat shading, vertex snap, a 270x480 render scaled up with nearest-neighbour, 15-bit colour and hard alpha edges.
  - The letters pop in one after another from picture frame 250 (after the last word) and stay to the end, with a slow camera drift.
  - Built by `scripts/logo3d.py` and laid over the frames by `titles.py`.
  - Font: Inter Display Black (OFL, credited).
- **Checks:** all 267 output frames: 0 black, blank or flash frames.

## v8 - owner change 2026-12-09 (snail title + subtitles)
- **Snail title:** retro "FRESHWATER" pops in on "freshwater" (picture frame 143), and "SNAIL" pops in under it on "snail" (frame 150). Both stay to the end of the snail shot. They use the same pixel style as the other titles (warm shell colours) and the same lead time.
- **Subtitles:** white bold (Inter Display Black), black outline, 2-3 words at a time, lower-middle (73 % of the height). They are word-timed from Whisper: each group shows from its first word to the next group's first word, with a small pop-in. Sentence ends hold 0.15 s. The subtitles end before the logo appears.
- **Checks:** all 267 output frames: 0 black, blank or flash frames. Titles, subtitles and the action don't overlap (checked visually on frames 50, 98, 145, 152, 175, 225).

## v9 - owner change 2026-12-09 (PS1-style subtitles)
- **Subtitles:** same word timing as v8, now in a PS1 game-dialogue style: the Pixelify Sans pixel font in capitals, drawn with no anti-aliasing on a quarter-resolution layer. Each text pixel is 4x4 (8x8 in the 1080p video), white with a hard black outline and a hard purple-black drop shadow, plus a 1-frame pop-in.
- **Checks:** all 267 output frames: 0 black, blank or flash frames. Glyphs checked for legibility (an earlier 14 px attempt garbled N into H; 13 px is clean).

## v10 - owner change 2026-12-09
- **Subtitles moved to the bottom:** centred at 92 % of the height (was 73 %). Same style and timing. All 267 frames: 0 black, blank or flash frames.

## v11 - owner change 2026-12-09 (voice: "arcade, stronger")
- **Voice:** the owner picked sample C (arcade 8-bit) and asked for it stronger (`audio/voice_arcade.sh`): 8 kHz sample-rate crunch, 6-bit crush at 50 % mix, a 4.2 kHz low-pass, and +7 dB presence at 2.4 kHz to keep the words clear. Mud is cut and there is no echo. The v6 voice is kept as `audio/voice_v6_loud_clean.wav`.
- **Mix:** same levels as v6, with the whole mix at about -10.9 LUFS. Picture unchanged.

## v12 - owner change 2026-12-09 ("much louder and clearer")
- **Voice:** still arcade, but clearer than v11: 11 kHz and 8-bit at 35% (was 8 kHz and 6-bit at 50%), a 5.2 kHz low-pass, presence boosts at 2.6 and 4.2 kHz, a stronger mud cut and stronger compression. The v11 voice is kept as `audio/voice_v11_arcade_strong.wav`.
- **Mix:** effects are 22 dB under the voice, music 32 dB under, gunfire 19 dB under (each 4-5 dB lower). The mix bus is compressed and limited: the speech part is now -9.5 LUFS (v11: -11.0), peaks are -1 dBFS, and 1.3% of speech samples are near the limit.
