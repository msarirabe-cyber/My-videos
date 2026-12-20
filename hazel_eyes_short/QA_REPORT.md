# hazel_eyes_short - QA report (Dec 20)

Final: /mnt/project-files/hazel_eyes_short/hazel_eyes_final.mp4 (1080x1920, 16.7 s at 1.1x, -8.5 LUFS).
Key stills: /mnt/project-files/hazel_eyes_short/stills/key_1..5_*.jpg.

## Every-frame scan (hz_scan.py, every 2nd frame of 442)
| Scene | People overlapping | Feet off floor | Camera in a body | Head tilt >12 deg | Jitter flips | Nose clip pads |
|---|---|---|---|---|---|---|
| scene6 (first full build) | 586 frames (row neighbours, teen with row 0) | 0 | 0 | 54 (the man, ~309-441) | 6 (his hands, 309-397) | 0-0.04 mm |
| scene7 (after hz_patch.py) | 0 | 0 | 0 | 0 | 0 | 0-0.04 mm |

## Hands and phone (hz_patch2.py, every frame 240-442)
- Found: during the tap his real fingertip (28 mm past the IK tip bone) went through the phone's left edge; after the tap
  the mocap right hand came back through the phone (frames ~290-294 and ~321-330); his left fingers sat up to 4 mm
  inside the back of the phone the whole time.
- Fixed: IK aimed so the real fingertip lands on Subscribe (0.2 mm off the glass at the press), hand hovers over the
  screen after the tap; phone moved 4.5 mm off the left fingers. Frames 242-298 and 325-360 re-rendered.
- Left: from frame ~392 to the end both hands go up to 4 mm into the phone again (the upper-body mocap). His hands are
  not in view after frame 343 (checked by projecting them into the camera), so it never shows.

## Found in the rendered frames and fixed
- First 60 frames rendered pink: the scene file stored texture paths relative to the shared folder. Paths made absolute,
  the font packed, those frames thrown away and re-rendered.
- Eye close-up: pupils were too wide (0.65 of the iris) and grey. Now 0.42 and black, iris richer hazel (packed into the
  scene). Frames 1-18 re-rendered.

## Not fixed / still off
- Voice is a placeholder: the old recording with a 3.1 s gap where "three nipples, one in a thousand" goes, and it still
  says "fourteen hundred" where the captions say "seventy thousand". Solo's new recording replaces it (re-time then).
- The crowd is about 880 people (20 in the row + ~860), not literally 1,000 / 70,000 / 6,000,000.
- 40 samples (not 64) to make the deadline; native 1080x1920 with denoising.
- Jake is a stylised (cartoon-game) model; the teen's tee renders light blue.
- The nose clip pads touch the skin (0-0.04 mm gap), which is how a real clip sits.
- No independent review was run.

## Render
442 frames, Cycles 40 spp adaptive + OIDN, ~3.5-4.5 min a frame per machine, 1 + up to 7 helper machines; ~4 h total
including re-renders.

## v2 (Dec 20): Solo's new voice on the v1 footage ("just do voice")
Final: /mnt/project-files/hazel_eyes_short/hazel_eyes_final_v2.mp4 (17.8 s at 1.1x, -8.7 LUFS). v1 kept.
- Voice: audio/voice_new.mp3 (Solo's ElevenLabs recording, 18.05 s). No speech recogniser here, so words were placed by
  loudness pauses and syllable peaks (hz_words.py CHUNKS_V2, about +-0.1 s). Captions follow Solo's script without
  "also" (Solo: "No also"); nobody here heard the recording, so the captions are not checked against it.
- No new rendering: hz_retime.py maps each new frame to a v1 frame so the shot changes land on their lines (row on
  "twenty", chest on "three" until "nipples" ends, hair on "red", tap on "subscribed", teen on "and", nose on
  "pinched", X on "not"). Speed vs v1 0.51-1.43x; where it slows most (chest push-in, the ending) the in-between frames
  come from motion interpolation (61 frames); elsewhere a frame repeats about every 7th frame (0.87x) or is skipped.
- Not in v2: the pinker-skin fix and the bigger, darker third nipple (both need a re-render; the scripts for that are in
  hz_man.py / hz_render.py, the full rebuild was stopped when Solo asked for just the voice).
- Without "also", the numbers read as separate facts rather than adding up (e.g. red hair alone is about 1 in 50).
