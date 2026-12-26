# Impossible things long video: QA report (Dec 26, 2026)

Final: /mnt/project-files/impossible_long/impossible_long_final.mp4, 1920x1080 (rendered 1280x720, Lanczos up),
24 fps, 1x speed, 79.0 s (voice 77.3 s + 1.7 s tail). Voice by Solo (ElevenLabs Alex, impossible_long/audio/voice.mp3).
One living room, one continuous camera, 11 people, 12 beats; red lines/arrows (no words) and subtitles drawn after the render.

## Render
- 1,897 frames in 95 chunks of 20 (Cycles, 32 samples), packed as near-lossless H.264 chunks (project storage is ~9.9/10 GB).
- Chunks: chunks/ (first pass), chunks_cam/ (4 chunks, frames 1441-1520, the slowed camera move), chunks_v2/ (17 chunks,
  frames 481-600 and 1561-1780: subscribe pull-back, mirror close-up, X-ray hair). Later folders replace earlier ones.
- Every chunk checked: 20 frames (last one 17), 1280x720.

## v3 fixes (Dec 26, after a frame check by the coordinator session)
- 32 more chunks re-rendered into chunks_v3/ (crf 17 to fit storage; seams checked: no camera jump where old and new chunks meet).
- Tickle X-ray: only the head outline and the brain (his hair, lashes, eyes and teeth hidden or clear); it was a blotchy pink head.
- Ring hand: camera low and in front of the fingertips, so the middle finger bent under the palm shows (still not perfectly clear).
- Elbows girl's hair: soft dark brown, not shiny grey stripes (her bun keeps the model's helmet-like shape; in the far mirror-beat
  background, frames 1601-1760, her hair is still the old darker colour).
- Kiss elbow: the camera crosses on the TV side of the nose-clip teen and aims a little left, so he no longer fills the right edge.
- Pinch to subscribe: the camera turns to the subscribe man halfway through the move (no couch-only frames).
- Left: the X-ray head is bald for about 0.2 s as it fades in and out; the move from the mirror to the room skims past the sneeze man
  and a doorway post for about 0.3 s (73.7-73.9 s), as before.

## Checks done
- Every-frame scan (il_scan.py, all 1,897 frames): no two people closer than 12 cm; no hand inside the ring man's table;
  the seated man not inside his chair seat; camera never inside a mesh; camera path ray test between frames: 0 hits.
- Camera speed: the one whip (6.8 m/s, sneeze man to elbows girl) slowed to under 1.8 m/s; the fastest travel left is 3.6 m/s
  (nose-clip teen across the room to the subscribe man, about 1 s).
- Contact sheets of every frame looked at. Fixed from them: 2 s on the subscribe man's shirt after the tap; mirror face too
  small; the mirror woman's hair a pink tangle in the X-ray.
- 23 beat stills checked twice against CLAUDE.md, the Zack D guide and Solo's rules (stills/ in project files). Fixed from
  them: exposure (washed out), palm hand at her face, ring hand off the table (forearm bone too short in this import),
  tickle hands at the waist, brain outside the head, elbows not behind the back, swallow framing, sneeze eyes reopening early.
- Red lines/arrows: positions from the final camera every frame (il_points.py); each draws on over 6 frames and fades over 5.
- Subtitles are the only text (plus Solo's Slimey Films logo on the phone screen), word-timed from il_words.json.

## Calls made without Solo (Shabbos)
- Subscribe beat recast to a clean-shaven man in a light blue shirt: the Dancer girl's flat dark doll eyes read creepy up close.
- No glass in the swallow beat: the voice names none, and the drinking clip didn't reach her mouth on her rig.
- 1x speed (the Shorts are 1.1x).

## Known issues left
- Feet 1.5-2 cm above the floor on some idle frames (most people); the palm woman stands about 4 cm above the rug (mostly hidden
  behind the armchair in wide shots); the seated man's shoes sink into the rug (3.7 cm thick).
- The elbows girl's hair looks stripy from behind; the chair man's try to stand is small.
- The camera skims close past people on two travels (frames ~913-920 and ~1117-1133): reads as a foreground wipe, nothing goes through.
- The host's shirt reads pale pink, not red.
- Word times come from pauses in the voice plus syllable counts (no speech recogniser here): about 0.15 s.
- No independent review by a second session.
