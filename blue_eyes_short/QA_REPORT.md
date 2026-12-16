# blue_eyes_short QA report

## Scans
| Scan | Frames | Failures |
|---|---|---|
| Every-frame scan 1 (mocap.check, bodies, camera, floor, jitter, heights) | 1-361 | 66 (left knee bent backwards: green woman 64-103, subscriber 73-103) |
| Every-frame scan 2 after knee fix | 1-361 | 0 |
| Every-frame scan 3 after row clip change (scan_every_frame.json) | 1-361 | 0 |
| Neighbour-frame jump check (jumps.py) | 1-361 | see final line below |
| Contact sheets of every frame (30 per sheet) | 1-361 | looked at every sheet |
| v3 scan (adds the subscribe guy and his phone; crowd left out of this run) | 200-361 | 0 (min camera distance to him 7.8 cm) |
| v3 jump check (jumps.py) | 200-361 | 0 |
| v3 contact sheets of the new frames | 217-361 | looked at |

Info from scan 3: heights Jake 1.75 m, green woman 1.66 m, subscriber 1.65 m; lowest foot points -3 to +8 mm;
no two crowd people closer than 40 cm; camera never inside a mesh.

## Fixed
- Knees bent backwards on the green woman and the subscriber (mirrored forward with two-bone IK).
- Girl in the row of 10 tipped her head sideways (phone clip): row now uses calm standing clips only.
- Row of 10: camera lower and pushes in so Jake is centred and big on "one in ten".
- Opening pull-back from Jake's eye jumped at frame 33: keys re-spaced so eye, face, head, torso grow evenly.
- Green woman: closer, centred eye close-up; approach key added so the camera no longer swings at frames 82-83,
  camera a little above her eyes (no up-the-nose angle), and a pull key so the pull back from her eye grows evenly
  (was a big step at 97-98). Frames 66-127 re-rendered.
- Ending: camera flew over rooftops and the crowd sat in building shadow behind them; now it rises over the roofs
  and out over the plaza's sunlit half so the crowd fills the frame from the bottom edge to the far buildings,
  still rising at the last frame. Frames 218-361 re-rendered.
- Comment card moved to 60% height so it no longer covers the subscriber's mouth.
- Glow outline now covers the subscriber's hair, not only her body.

## v3 (Solo: thicker comment, one guy subscribes then zoom out to 11 million, Slimey Films logo)
- Comment card redrawn thicker (make_card.py), sits on her torso below her face.
- A man in a teal shirt stands mid-plaza in the sun; the camera dives to him, looks at his phone (Solo's Slimey Films
  logo on the channel page), he taps Subscribe on "channel" and the button turns grey with a tick, then the camera pulls
  back over the whole crowd. Tap click added to the sound.
- Caught and fixed before sending: the first pull back went through his head (one black frame, 296); in the phone
  shot the camera sat 1-2 mm from his chin/chest. The camera now stays 7.8 cm or more from him and goes round his right
  side; it rolls about 55 deg so the phone screen reads upright, then rolls back.
- Not checked in v3: the every-frame scan ran without the plaza crowd (memory), so camera-to-crowd distance in the
  dive was checked on contact sheets only. Scan flags his right hand touching his chest at frames 52-65, while he is
  off screen (not visible).

## Not fixed (plainly)
- Green woman's hair reads a little auburn in strong sun.
- In the crowd of 50 she is small; the yellow glow is what makes her easy to find.
- The camera passes over rooftops for about a second (frames 250-270) on the way to the plaza.
- A few crowd people use a laughing clip that throws the head far back (one is visible behind the subscriber at
  193-204, one in the green woman's crowd around 83). Changing it means re-rendering every crowd frame.
- In the row of 10 Jake is about an eighth to a quarter of the frame height and the sun patch also catches his
  neighbours a little; the big crowd is visible far behind the row.
- Crowd people are cartoon-style models next to realistic main characters (the reused crowd assets).
- Subscriber's hair reads ash-blonde in shade; her face is half in shadow at 169-181 (side sun).
- Word timing comes from the voice loudness envelope (Whisper download blocked), checked by ear against the waveform.

## Intended exceptions
- Solo's comment card ("What is blonde with blue eyes and pale", orange M avatar) is the only on-screen text besides subtitles.

## Render
- 540x960 Cycles CPU + OIDN, no motion blur, AgX; frames 1-172 at 20 samples, 173-361 at 14 samples
  (to finish by 7 AM ET); Lanczos upscale to 1080x1920; grade eq=contrast=1.07:saturation=1.13; 1.1x; LUFS -8.
- About 13-60 s per frame depending on load; all frames rendered in this session (no helpers available).

## Independent review
- Done by a fresh session from contact sheets of frames 1-217 (it did not make the video). It found the two camera
  jolts and the low angle on the green woman (fixed), and the head-back crowd people, cartoon crowd models, small Jake in
  the row and side shadow on the subscriber's face (not fixed, listed above). The ending (218-361) was checked by me
  on contact sheets after its re-render.
