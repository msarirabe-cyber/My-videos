# Bokito video - beat helpers (characters, animation, camera, stills)

You are a helper on Solo's Bokito video (Slimey Films, a 3D animated true story: Bokito the gorilla and Yvonne, 2007).
The sets are built (bokito_video/scripts/sets/). You build ONE SEGMENT of the video: the characters, their motion and
faces, the camera, and stills of its key moments. Do only your segment. The main thread joins the segments.

## Setup (once)
1. `git clone --depth 1 -b claude/bokito-video https://github.com/msarirabe-cyber/my-videos /home/user/My-videos`
   (scripts expect the repo at /home/user/My-videos; no push access here - see "Hand-in").
2. Read and follow: `CLAUDE.md`, `UPDATES.md`, `bokito_video/PLAN.md` (the beat table: what is on screen and the camera
   move at each word), `bokito_video/ACTIONS.md` (which mocap clip for each action), `bokito_video/facecap/FACE_CLIPS.md`.
3. `python3.11 -m venv /root/bvenv && /root/bvenv/bin/pip install -q bpy==4.2.0 numpy pillow`;
   `apt-get install -y libegl1 libgles2 libgl1`. End every bpy script with `sys.stdout.flush(); os._exit(0)`.

## Tools already built (use them, don't rebuild)
- Sets: `sets/<name>.py` -> `build(origin) -> dict of anchors` + `look(scene)`. Read each set's `.md` for its anchors.
- Cast (`scripts/bk_cast.py`): `yvonne()`, `reporter()`, `husband()` (Jake), `keeper(0|1)`, `gorilla(scale)`
  (1.0 = Bokito adult, 0.42 = baby). Each returns dict(arm, ms, face, kind). After loading any FBX set
  `scene.render.fps = 30` again (FBX import resets it to 24).
- Gorilla motion: `bk_gorilla.animate(g, seq, at, heading, hold=..., reach=0.5, down=0.35)` (plants the knuckles, lifts
  the head so he looks forward). Never rotate his Neck/Head bones (tears the skull). Jaw: `g_gorilla.key_jaw(arm, [(t, deg)])`.
- People motion: `mocap.Sequence().add(clip, start, end, blend, speed, hold)` + `mocap.apply(arm, seq, start_frame, at,
  heading)` (heading 0 = facing -Y, 90 = +X). ALL body motion comes from mocap clips (mocap/clips.csv). Hands that touch
  things: `mocap.arm_ik` / `mocap.fix_hands`. Held poses: see `scripts/bk_poses.py`.
- Faces from Solo's own face videos: `facecap/apply_face.py` `apply(c, '/mnt/project-files/bokito_video/facecap_json/<clip>.json',
  frame0, src_t0, src_t1, neutral=(0, 0.4))` - pick the clip per FACE_CLIPS.md. Calm moments: neutral face, blinks
  (clip 163040). Captures for all 15 clips are in `/mnt/project-files/bokito_video/facecap_json/`.
- Effects (`sets/effects.py`): `heart_eyes`, `heart_stream`, `dream_bubble`, `water_splash`, `white_flash`.
- Camera (`scripts/bk_cam.py`): `build(keys, 30, f0, f1)`; key = (t_seconds, loc, target, lens[, ease]).
- Voice word times: `/mnt/project-files/bokito_video/voice_final_words.json` (seconds). Video frame = 1 + round(t*30).

## Rules (Solo's, all hold)
- One continuous camera, no cuts, brisk leaning toward slow, always focused on what the voice names at that word,
  never the same camera move twice in a row, no motion blur, no random colours, no text on screen.
- Nothing ever goes through anything (bodies, hands, props, camera). Nothing floats. Feet and knuckles ON the ground.
- Everyone moves like a real human (mocap, real weight, no shaking, no weird poses); faces normal: neutral in calm
  moments, big clear expressions only at the emotional peaks; mouths/eyes open and close smoothly; teeth white.
- Look: realistic GTA-style daylight (the set's `look()`), AgX Medium High Contrast. Face close-ups: add a soft fill
  light near the camera so mouths and eyes aren't dark.

## Your script
`bokito_video/scripts/beats/seg_<X>.py`:
- `python seg_<X>.py -- stills` renders the key-moment stills (1920x1080, Cycles 64 samples, denoise) to
  `/mnt/project-files/bokito_video/stills/seg<X>_<t>s_<what>.png`, and copies each into
  `/mnt/project-files/bokito_video/wip/seg<X>_<t>s_<what>.jpg` the moment it renders (Solo watches wip/).
- `python seg_<X>.py -- frames <f0> <f1> <outdir>` renders frames (for the final, later; skip-existing).
- `python seg_<X>.py -- scan` runs the checks: `mocap.check` per character (floor, self-intersection, foot slide),
  body-vs-body and body-vs-set contact, camera never inside a mesh, every frame of the segment. Print the table.
Look at every still yourself before you hand in: faces, hands, contacts, framing, what the voice says at that moment.

## Segments (video seconds; times of key words in PLAN.md)
- **A, 0.0-14.3 (beats 1-2), set zoo_berlin.** Frame 0: close on baby Bokito's face in the straw, already moving;
  pull back to the enclosure with his mother hunched beside him ("Berlin Zoo" 3.2), back to the baby on "Bokito" 5.3;
  slide to the glass: Yvonne (yvonne()) standing at it staring ("Yvonne" 8.7), push in to her face; "fell in love" 12.3:
  heart eyes pop in + she smiles (face clip 163230); hold to 14.3. End state at 14.3: tight on her face (eyes + hearts).
- **B, 14.3-31.2 (beats 3-4), sets album + road_truck.** Starts with a 6-frame dissolve from A's last face close-up:
  begin top-down close over the closed album on the table. Album opens by itself 14.7; pages flip: baby photo ("photos"
  15.6), next spread ("videos" 17.2), photos of him growing (19.4-22.0) with the subscribe button growing in each,
  hearts rise off the page on "her love" 24.4. The last photo fills the frame -> match-dissolve to top-down over the road:
  the truck with the crate ("moved" 27.2, "Rotterdam" 28.5); "Yvonne followed" 29.9: camera swings round to look back
  through the car's windshield: Yvonne driving (drive clip, both hands ON the wheel), behind the truck.
  End state at 31.2: through the windshield on her face.
- **C, 31.2-61.4 (beats 5-8), set zoo_rotterdam.** Starts with a 6-frame dissolve from B's windshield shot: begin on Yvonne
  through the Rotterdam viewing glass, then: she and her husband at the window ("husband" 34.7); "press her hand" 38.6
  macro on her right palm flat ON the glass (0-3 mm, never through); rise to her eyes "stare" 41.3; through the glass to
  Bokito behind it staring back ("eyes" 42.7); back to her smile ("smile" 43.9). 44.6-47.6 dream bubble
  (effects.dream_bubble) above her head showing the two of them staring at each other through the glass, Bokito's face
  lit and turned to her, her smiling, hearts streaming between them - render that picture yourself in this set
  (replace /mnt/project-files/bokito_video/dream/dream_staring.png). 47.6-54.4 over Bokito's shoulder: she grins with
  teeth ("teeth" 51.8, clip 163413); his head lowers, shoulders rise, one chest beat on "challenge" 53.6. 54.4-61.4 a
  keeper (keeper(0)) walks up, waves her back, points at his eyes ("warned" 56.6, face clip 163839); she turns back to
  the glass and smiles again ("ignored" 60.7, clip 163434 then a smile).
  End state at 61.4 (shared with D, exactly): camera at visitor_spot + (-1.4, -2.2, 1.55) looking at visitor_spot +
  (0, 0, 1.45), lens 32, ease 'eio'; the couple standing at the glass, Yvonne smiling, husband beside her (on her left).
- **D, 61.4-89.6 (beats 9-11), set zoo_rotterdam.** Starts at exactly C's end state (same characters, same places, same
  pose at 61.4). The couple turn and walk away along the path (path_walk_from -> to; "turned" 66.9), camera in front,
  low; "splash" 69.8 behind them (effects.water_splash at moat_splash), they startle and turn (clips surprised; faces
  163502 Yvonne, 163614 husband); Bokito climbs out of the moat ("leaped" 71.6) and knuckle-runs past 3 screaming
  visitors (extra Rocketbox women / keeper(1) recoloured) straight to her ("her" 76.5). NON-GRAPHIC: he grabs her
  forearm (77.3), drags her along the grass (78.3) seen wide, partly hidden by a bench; "bit" 80.1: white flash and the
  camera turns to the screaming crowd (face 163704), keepers run in ("keepers" 82.8); the camera cranes up to a high wide
  view over the zoo while the injuries are listed (to 89.6). End state at 89.6: high wide, slowly rising.
- **E, 89.6-105.5 (beats 12-13), set hospital** - the main thread does this one.

## Hand-in (you cannot push)
Commit your script to a local branch `claude/bokito-seg-<x>`, then copy the script, a `git format-patch` of the commit
and a short `seg_<X>.md` (what's where, what each still shows, what is NOT right yet, plainly, render seconds per still)
to `/mnt/project-files/bokito_video/seg_<x>/`. Report to the coordinator: "done seg<X>", the still names, and what's
not fixed. STOP at the stills: no full frame renders until the main thread says so.

## Frame ranges for the final (added): your `frames` mode must render these exact video frames
A 1-433, B 427-940, C 934-1843, D 1844-2692 (E 2686-3022 and E2 3016-3166 are the main thread's).
The 7 frames shared at A/B, B/C and D/E are cross-dissolved, so your scene must still look right for those 3 extra
frames past your start/end (just hold your first/last camera move a little longer). C ends and D starts as one shot.
Output to `/mnt/project-files/bokito_video/frames/<X>/NNNNN.png` (render helpers do this from RENDER.md).

## Scans and rules added Dec 21 (Solo; every segment, every stills round, before hand-in)
1. **Motion / transition scan (every frame).** Add a `scan` mode to your script that builds the scene (no render) and runs
   `import bk_motion_scan; bk_motion_scan.scan(f0, f1)` over your whole frame range. It checks every deforming bone of
   every character on every frame and prints:
   - `POP`: a sudden change of speed (a bad clip join or blend, a jump). Fix by moving the join to where the two clips'
     poses match, lengthening the blend (0.4-0.6 s), or adding a short in-between clip.
   - `SHAKE`: jitter, a bone turning back and forth frame after frame (e.g. a shaky gorilla). Fix by smoothing that
     stretch (`mocap.smooth`, `BZ.despike`) or holding the bone still.
   - `FREEZE`: a bone that is fully still and then snaps into motion with no ease-in.
   Also look frame by frame at the contact sheet around every clip join. Hand in with zero POP/SHAKE/FREEZE, or list each
   one left and why it is right (e.g. a real impact).
2. **Real-life scan (every stills round).** Before the stills, write `REALLIFE_<seg>.md`: for each moment, what would
   really happen in real life (everyone's reaction, cause and effect, physics, timing) and the frame that shows it.
   Then check each item on screen. Examples Solo gave: when a gorilla breaks out, EVERYONE nearby runs, not only her;
   her turn to run comes straight out of the reaction with no pause, and the turn takes a real person's time (about
   0.6-0.9 s, feet stepping round), not a snap.
3. **Bokito must read as a gorilla (lighting).** Every shot with Bokito uses `bk_gorilla.light_rig(g, cam, '<seg>_bokito')`
   after the camera exists: a soft key from the camera side plus two rim lights behind him that follow him and the
   camera on every frame, light-linked to him only, so fur edges, face and silver back always read. Tune with env
   GKEY / GRIM, never by brightening the whole set. A still where he reads as a dark shape is not done.
