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
