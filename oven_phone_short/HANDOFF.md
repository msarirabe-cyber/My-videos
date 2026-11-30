# oven_phone_short - segment hand-off spec (parallel build, deadline 3:00 pm EST)

Read CLAUDE.md, UPDATES.md, oven_phone_short/PLAN.txt, ACTIONS.md first. Python: `pip install bpy==4.2.0 scipy pillow` in a python3.11 venv.
Shared code: oven_phone_short/scripts (common.py = timing F(t), CamPath, droplets, key_world, palm_point; props.py/props2.py = phone,
scorched phone, laptop, rice bag, bowl; oven.py = Retro Oven in the counter (load_oven, cut_counter, door_angle); world_bits.py = apartment
basics + lights; cast.py = MakeHuman Cool Man (`cast.load('idiot_home')`, `cast.mocap_apply`, `cast.rewrite`, `cast.expr`, `cast.blink`);
grip.py = autogrip fingers; motion.py = warp/reach). Example of a finished segment: scripts/segA.py (bathroom).

Each segment = one script `scripts/segX.py` that builds ONE .blend (`build/segX.blend`) holding the whole apartment (scene.load_apartment +
world_bits.apt_basics + oven.load_oven + oven.cut_counter), the character, props, lights and ITS OWN camera keyed every frame of its range.
Frames are GLOBAL video frames (30 fps, frame = round(t*30)+1). Render 720x1280, Cycles, no motion blur.

| Seg | Frames | Beats | Owner |
|---|---|---|---|
| A | 1-96 | 1-2 bathroom | main session (done) |
| B | 90-195 | 3-4 desk laptop + subscribe screen | main session |
| C | 195-291 | 5-6 island: rice pour, phone into rice, lifts it, taps the counter | helper 1 |
| D | 291-516 | 7-9 oven, explosion, fire, ending | helper 2 |

## Fixed positions (world metres, apartment floor z=0)
- Island counter top z 0.8495, its aisle-side edge at y ~1.03, spans x 1.9-5.0. Oven (oven.py) centred x 3.33 against the back wall, front ~y 2.0.
- He works at the island STANDING IN THE AISLE, hips at (3.33, 1.40), facing -Y (heading 0), i.e. his back to the oven.
- Rice bowl on the island at (3.20, 0.78, 0.8495); rice bag at (3.48, 0.80, 0.8495) at the start of C.
- Phone: always in his LEFT hand (palm-attached like segA.held_matrix).

## Hand-off states (must match exactly)
- Frame 195 (B->C) camera: loc (3.05, -0.55, 1.50), target (3.30, 0.95, 0.95), lens 30. C starts by gliding from here to the island.
- Frame 291 (C->D): he stands at hips (3.33, 1.40) facing -Y, phone in his left hand at chest, using clip look_at_device at clip time 3.0 s
  (C ends on that pose, D starts on that pose). Camera at frame 291: loc (3.22, 0.55, 1.62), target = his head (bone 'Head' head) , lens 50.
- Bowl of rice stays on the island in D (fill 1.0, no phone in it). Rice bag lying where C leaves it: (3.52, 0.80, 0.8495), upright.

## Rules that bite (owner's)
ALL body motion = mocap clips (ACTIONS.md); contact IK only to put hands on things; fingers via grip.autogrip; no text anywhere
(no words on the laptop, oven or props); no blood/injury; nothing floats/clips; camera always moving, eased, no shake; no same move twice in a row.

## Deliver
Push scripts/segX.py + a contact sheet stills/segX_sheet.jpg (every 4th frame, 270x480) to your branch, then render your frames
720x1280 24 spp + OIDN to `parts/segX/f####.png` and push them as `parts/segX.mp4` (ffmpeg -framerate 30 -start_number <f0> -i f%04d.png -c:v libx264 -crf 14 -pix_fmt yuv420p).
