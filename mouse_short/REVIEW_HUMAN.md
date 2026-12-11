# mouse_short - independent human-motion review (UPDATES 2026-11-29 rule 4)

Reviewer: separate session that did NOT make the animation. Scene built from `scripts/mo_anim.py` as committed (25e6f43), all 318 frames measured.
Images: `review/` (close-ups, 450-600 px; `review_sheet_1.png` + `review_sheet_2_feet.png` are overviews). Joint data per frame: `review/joint_angles_f1-318.json` (made by `review/measure.py`; renders by `review/close.py`).

**Verdict: MJ (doctor) FAILS - she does not look like a real doctor doing the action, in any frame she is on screen (115-206, 243-318). Jake passes for body, FAILS for eyes. Mouse: one thing to verify.**
The owner is right: MJ's arms and hands are wrong in every beat. Root cause: the clip `look_at_device` (holding a small object at the chest) was used for "slide a tube down his throat", and she was placed in the wrong spot (standing on another bed, about 1 m from his mouth).

---

## 1. MJ - the doctor

### Top problems (fix these first)
| # | Problem | Frames | Evidence | Fix |
|---|---|---|---|---|
| 1 | **Arms crossed in an X in front of her chest, hands flat and spread open** - reads as a dance pose, not tube work. Both hands cross the body's midline (L hand 0.0 m, R hand -0.10 m past centre). | 154-246 | `mj_f180_arms_front.png`, `mj_f180_body_front.png`, stills `f_doctor.png` | Drop `look_at_device`. Use `pass_object` (22_13, reach forward and hand over) or `place_object` (69_72, bends and reaches down ~3.3 s) for the lean + reach toward his mouth, arms + spine only (legs from idle). Then pin the hands with `mocap.fix_hands`/`arm_ik`: R hand on the tube 10-15 cm above his mouth, L hand 25-35 cm further back along the tube, both palms facing the tube, elbows down and out to the side by ~20-30 deg. |
| 2 | **Hands do not hold the black tube.** The tube is hooked to a point 8 cm along the hand bone; it lies across the back of the right wrist. All fingertips are 9-11 cm from the tube on every frame; fingers straight (2nd knuckles -1 deg). Left hand holds nothing. | 115-270 | `mj_f180_Rhand_tube.png`, `mj_f180_Lhand.png`, still `g_tube.png` (open hand above the tube) | Follow UPDATES "HOW TO MAKE HANDS ACTUALLY HOLD THINGS": tube end Child-Of the R hand at the PALM centre (offset toward the palm side, not along the bone), auto-grip fingers to contact <= 2 mm. This rig has only 2 joints per finger: curl joint 1 ~60-75 deg and joint 2 ~60-80 deg, thumb opposed from the other side. Left hand: second grip further back on the tube (feeding it hand over hand). |
| 3 | **She stands ON another bed/gurney, not on the floor**, about 1 m from his mouth. Her shoes are ~30 cm above the ER floor (floor z -0.544, shoes -0.24). `ER_FLOOR` = lowest point of the patient bed's mesh, not the room floor. | 115-318 | `mj_f125_feet_side.png`, `mj_f180_feet_side.png` | Raycast down for the real floor (`Main_4m_0`, z = -0.544) and place her there, beside the HEAD end of his bed, 0.35-0.5 m from the mattress edge, facing his face, so her reach (about 40% of her height) gets to his mouth. Move/remove the second bed under her. |
| 4 | **She rises onto her toes / floats.** Hip goes up 13 cm (0.66 -> 0.79 m) and shoes lift 12 cm when the device clip blends in, then drop again. | 150-160 rise, 245-255 drop | `mj_f180_feet_side.png` (on tiptoe at the edge) | Pass the real `floor_z` to `mocap.apply`; run `mocap.fix_floor`; check shoe lowest vertex = floor +/- 1 cm every frame. |
| 5 | **Feet slide while "standing still".** Left toe moves 29 cm (f110 -> f130); hips drift ~15 cm during idle. | 110-145, 255-300 | `joint_angles` json + toe positions | `plant_feet=True` (default) and check `res` foot contacts; use a calmer idle section (`idle` 141_20 or `idle_standing` 111_28). |
| 6 | **Idle arms look bowed and rubbery**: upper arms pulled 15-26 deg BEHIND the torso, elbows flaring out, both wrists bent BACK 25-36 deg the whole time, hands flaring away from the hips. Elbows show a pinch/candy-wrapper (twist bones not driven). | 115-150, 250-318 | `mj_f125_arms_front.png`, `mj_f125_arms_side.png`, `mj_f150_arms_front.png` | CLAUDE 10.3: arms hang beside the body, palms to the thighs, wrists nearly straight. Clamp wrist extension to <= 10 deg at rest and shoulder backward to <= 5 deg (Limit Rotation, 10.2). Drive `ForearmTwist01` with ~50% of the hand twist and `ElbowShareBone`/`UpperarmTwist01` so the elbow doesn't pinch. |
| 7 | **Head tilted 30-43 deg** (ear toward shoulder / bowed) - UPDATES 2026-11-27 allows max 5-10 deg. The extra head Damped Track (0.3) to his mouth adds to the clip's head motion. | 101-145, 255 | `mj_f125_arms_front.png`, `mj_f125_arms_side.png`, `mj_f300_face.png` | Remove the head Damped Track; keep the head upright and turn it toward him with a small yaw only; make her look down at him by leaning from the hips (spine from the reach clip) + eyes. |
| 8 | **Hair goes through her face/mouth** when the head tilts; hair is blocky/faceted. | 115-145, 300 | `mj_f125_arms_front.png`, `mj_f125_arms_side.png` | Head upright fixes most of it. Better: hair tied back or under a surgical cap (fits a doctor anyway). |
| 9 | **Eyes turned too far** (eyeball 35-46 deg, whites showing at the side). | 87-146, 253-318 | `mj_f300_face.png` | Limit Rotation on eye bones +/-25 deg; turn the head a little instead. |
| 10 | **Jerks at the clip blend**: forearm twist accel 8 deg/frame^2 (f149), R elbow 4.4 (f154), shoulders 4.0-4.4 (f151-153); limit is 2 deg/frame^2 (UPDATES 11-29 scan 1). The forearms also twist the opposite way (L -70 deg, R +80 deg vs idle) during the crossing. | 148-156, 245-250 | json | Goes away with a better clip; otherwise longer blend (0.5 s) + smoothing of the twist curves. |

### Outfit: does it read as doctor scrubs? **No.**
It is the original MJ outfit recoloured teal: a **crop top with bare midriff, a short pleated mini-skirt, and boots** (meshes `Top_Top_lambert2_0`, `Outfit_Japan_Skirt_Model`, `Outfit_Japan_Panties_Model`, `Boot_*`). At a glance it reads as a teal schoolgirl/dance outfit, not a doctor (see `mj_f180_body_front.png`, `mj_f125_arms_side.png`).
Fix: real scrubs = loose V-neck short-sleeve top covering the waist + long straight scrub trousers + clogs/sneakers, ideally a white coat over it, a surgical cap, gloves (helps hands read as "medical"). Needs a scrubs/doctor model (Sketchfab, CC BY only: "medical scrubs", "doctor scrubs rigged", "nurse uniform CC BY") or a different allowed character already dressed in long trousers + top. Recolouring the current clothes cannot fix it. If a new model is needed, ask the owner to upload it.

---

## 2. Jake (patient, lying)

| # | Problem | Frames | Evidence | Fix |
|---|---|---|---|---|
| 1 | **Eyes rolled - only the whites show.** Eye bones rotated 48-57 deg (Damped Track to the doctor's head, influence 0.5, then to the mouse). | 127-318 | `jake_f195_face.png`, stills `f_doctor.png`, `g_tube.png`, `i_out.png` | Limit Rotation +/-25 deg on both eye bones (after the track), or aim at a target in front of his face; turn his head ~15-20 deg toward the doctor/mouse so the eyes don't have to do it all. |
| 2 | Eye snap when the track target switches doctor -> mouse (14-16 deg/frame^2). | 252-256 | json | Blend the influences over 8-10 frames, with the 25 deg limit. |
| 3 | Mouse on his chest looks half sunk into the shirt. | ~265-318 | `jake_f300_chest_mouse.png` | Check mouse lowest vertex vs shirt surface (0-3 mm, never inside); raise `CHEST` offset from 4 mm to ~1.5 cm (mouse belly radius). |
| 4 | Body OK: lying pose from `lay_down` (111_12) is smooth (all joint accelerations <= 0.8 deg/frame^2), elbows 20/40 deg, wrists 0-9 deg, all inside 10.2. Arms beside the body, no crossing. | - | json | none |
| 5 | (Set, not body) The patient mattress is tilted while his body is flat, and the purple sheet is faceted - check he lies ON the mattress along its whole length. | 115+ | `review_sheet_2_feet.png` | Flatten the bed back section or match it. |

---

## 3. Joint-limit scan summary (CLAUDE 10.2, frames 1-318)
| Check | MJ | Jake |
|---|---|---|
| Elbow bends backward | none (24-114 deg flex) | none (19-40 deg) |
| Wrist down/up limits (80/70) | within, but bent back 22-36 deg at REST all the time (looks wrong) | OK |
| Wrist sideways (20/30) | OK (max 10.6) | OK |
| Forearm twist vs idle (85) | L ~-73, R ~+80 during the crossing - at the limit, looks twisted | OK |
| Fingers | never curled (2nd knuckles -1 deg) -> no grip | relaxed, OK |
| Head tilt (UPDATES <= 10 deg) | FAIL 30-43 deg, f101-145 | OK (8-26 deg = turning toward the mouse) |
| Eyes | FAIL 35-46 deg | FAIL 48-57 deg |
| Feet on floor / no slide | FAIL (30 cm up on another bed, +12 cm tiptoe, 29 cm slide) | n/a (lying) |
| Jitter (<= 2 deg/frame^2) | FAIL f148-156 | FAIL eyes f252-256 |

## 4. What a fixed tube beat should look like (one line per beat)
- 6.4-7.5 s "doctor": she stands at the head of his bed on the floor, upright, tube coiled in both hands at waist height, looks at his face. (idle + grips)
- 7.5-9.2 s "slide a camera tube down your throat": she leans forward from the hips, R hand 10-15 cm above his mouth feeding the tube down, L hand behind it on the tube, eyes on his mouth. (reach clip + IK on both hands)
- 9.5-10.4 s "pull it right out": both hands draw back and up along the tube line, body leans back slightly. (reach clip reversed / `drag_heavy` 81_07 arms only, small amplitude)
