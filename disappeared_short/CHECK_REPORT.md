# Frame-by-frame check (all scene motion, before the preview)

Every frame of every 3D scene's motion was checked (club 616, road 118, phone-in-bed 348, wake 69,
cold mirror 546, alarm/get-up 84, city run 186, fence 270, bed at night 240, golden mirror 540 = 3017 frames)
with `src/checks.py` (scripted) and looked at on contact sheets from `src/render_check.py` (camera following him).

Scripted checks per frame: body part vs body part, body vs props (solid: inside test; thin/open props like the bed
frame, lamp and fence: exact triangle intersection), person vs person, hands vs head/hair/hood (exact triangles),
phone touching the hand and never inside it, hair poking through the hood, knees/elbows bending backwards,
neck and wrist limits, feet below/above the floor, foot sliding (0.0 cm after planting), clip covers the whole scene.
`src/props_check.py`: every prop against every other prop.

## Result: all 10 scenes pass on every frame.

## What was wrong and is fixed
- Road: feet 14 cm below the sidewalk -> ground rebuilt so the walking surface is the floor; head hung too low -> reduced.
- Bedroom floor is 16 cm above zero: bed legs were sunk in it -> whole bedroom rebuilt on the real floor.
- A coffee table and pouf (baked into the room mesh) were under the bed -> removed.
- Mattress/sheet cut into the bed frame -> sized to fit between the boards, resting on the rails.
- Bed was too short for him (1.92 m stretched out vs 1.86 m) -> standard 2.1 m bed; his feet/head no longer hit the boards.
- Shoulder/arm 4-7 cm into the pillow, feet into the duvet -> pillow placed under his head and soft (compresses where pressed), duvet moved past his feet.
- Lying down: forearm folded into chest/head; phone hand pressed into his face -> arm collision fix + one steady 8 deg arm correction.
- Getting up: hand into hair for 4 frames -> fixed.
- Golden mirror: hands 10-13 cm into his belly, left knee bending backwards (152 frames) -> different, cleaner standing take.
- Head tilted onto his shoulder (golden mirror) -> that part of the take is skipped.
- Hood up: the hood popped up while his hands were at his belly; then his hands went into his face -> re-timed to the moment both
  hands are at his head (59.6 s) and hands now rest on the head/hood instead of going in.
- Boots 2 cm into the bathroom tiles (tiles are 1.3 cm above zero) -> settled on the real floor.
- Hair poked through the hood -> hair tucked under the hood.
- Club: two dancers stood inside the bar counter -> moved to the dance floor; a dance take bent a knee backwards and two crossed
  thighs -> other takes/sections; dancers' feet sank into the floor -> settled; a hand hit a potted plant -> moved.
- Props: neighbouring apartment buildings overlapped, an apartment block cut into the club, fence panels overlapped,
  the Manhattan model reached through the promenade, kerbs overlapped the road -> all separated.
- City run: he started from a standstill and stopped -> runs the whole shot.

## Known, not a fault
- Window frames, sign brackets, railings meet walls/posts where they are mounted (normal joinery, nothing pokes out).
- Golden mirror 12-16 s: he glances down/aside (natural); can be calmer if you prefer.

## Full-video frame-by-frame check (with the final camera, 3,044 frames, 4.0-108 s)
Every frame rendered at 360x640 with the shot-list camera and viewed on 30-frame contact sheets (102 sheets).
Found and fixed:
- Club: the push through the window crossed the window's crossbar -> path now goes through the middle of the upper pane.
- Phone in bed: opening and closing camera moves went into the ceiling/wall (black frames) -> lower, shorter moves.
- Bed at night: phone-on-nightstand close-up did not show the phone -> camera raised, phone fills the shot.
- Bedroom scenes were too dark / camera above the ceiling -> per-scene lighting (phone glow, grey morning, dawn, moonlight) and a ceiling limit.
- Bathroom: mirror was coplanar with a wood panel and showed black -> real mirror 3 mm in front, always visible; studio lights hidden from reflections.
- Golden mirror: the bathroom's wall panels glowed and lit his face -> glow off; his face now sits in the hood's shadow.
- Golden mirror reveal pan spent 1 s on an empty wall -> starts closer to him.
- Fence/rain: brighter moonlight and lamp so he reads at night.
(Light cones and glass show as solid grey in the quick check renders; in the real render they are transparent.)

## Final render
- 3,042 3D frames at 720x1280, Cycles 4 samples + denoise, ~11-12 s per frame (about 10 h total), upscaled to 1080x1920, then cards, timer and lines drawn at full size.
- Fixed during the final render: rain was invisible (emitter hid its drops; now vertical streaks, falling from the first frame), chain-link fence rendered solid (added Poly Haven's wire alpha map), city skyline was out of frame and looked noisy, room too dark as he walks out, hood-up shot looked down on the top of the hood.
- outputs/i_disappeared_3d_final.mp4 (soundtrack + SFX), outputs/i_disappeared_3d_sfx_only.mp4.
- Known: in the original, older lines stay on screen dimmed; here each line fades out on its own timing. He leaves the phone on the nightstand (no put-down hand move - no mocap clip for it).
