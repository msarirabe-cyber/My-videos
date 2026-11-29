# CAST TASK - build our reusable face-rigged characters (do this ONCE, reuse in every video)
Follow UPDATES.md (esp. 2026-11-29 "STOP REPEATING THE SAME MISTAKES" rule 3, the 2026-11-28 faces rule and NEW FOOL entry) and CLAUDE.md section 10 (human body reference).

## Tool
- MakeHuman via MPFB2 for Blender (CC0 base: github.com/makehumancommunity/mpfb2). Use ONLY CC0 or CC BY assets (skins, hair, eyebrows, eyes, clothes). Write every asset's licence + credit line in the character's README and in assets/ASSETS.md. No CC BY-NC / BY-SA / unknown.
- Realistic, smooth, normal adult human proportions (7.5 heads tall), GTA-style realistic look, NOT blocky or cartoonish. Good skin, hair and eye materials. Rim-lit test renders.

## The cast (build all, one Code session per character, in parallel)
| folder | who | look | height |
|---|---|---|---|
| cast/lead_man | regular-video idiot / main man | look-alike of Cool Man (assets/characters/cool_man): black glasses, short dark hair, East-Asian features, slim build | 1.75 m |
| cast/new_fool | RUSSIAN videos only | look-alike of The Fool (see UPDATES 2026-11-28 NEW FOOL) | match The Fool |
| cast/officer | police / authority / firefighter body | white or mixed adult man ~35, short brown hair, clean-shaven, fit | 1.80 m |
| cast/friend_man | 2nd adult man / extras | Black adult man ~28, short curly hair | 1.78 m |
| cast/woman | adult woman / extras | ~30, shoulder-length brown hair | 1.66 m |
| cast/old_woman | grandma (stickshift etc.) | ~75, grey hair in a bun, slightly stooped, glasses | 1.58 m |
| cast/kid | child | ~8 years old, real child proportions (bigger head, shorter limbs) | 1.28 m |

## Each character must have
1. **Body rig** that works with mocap/mocap.py (test: mocap.apply a walk, a sit, the "wave_hello" clip and a handshake; run mocap.check - 0 failures; joint limits from CLAUDE 10.2 as Limit Rotation constraints).
2. **Working face**: eyelids (blink), brows (up/down/inner-up), mouth (smile, open/talk visemes, frown, O-shape), cheeks, jaw, eye direction. Expression controls that blend smoothly (0-1).
3. **Hands**: full finger bones (3 joints each + thumb) ready for the auto-grip method (UPDATES "HOW TO MAKE HANDS ACTUALLY HOLD THINGS").
4. **2-3 outfits** each as separate swappable meshes (casual, work/uniform as fits: officer = police uniform AND firefighter gear; lead_man = hoodie + jeans AND jacket), no logos or text. Clothes never go through the body in any test pose.
5. **Deliverables in the folder**: `<name>.blend`, `README.md` (height, outfits, controls, asset licences + credit lines), and these stills:
   - `turnaround.png`: front / 3-4 / side / back, full body, neutral idle pose (never T-pose)
   - `expressions.png`: close-up grid - neutral, smile, big smile, shock, sad, angry, disgusted, blink, mouth open (talk), looking left/right
   - `hands.png`: relaxed hand, fist, pointing, gripping a cylinder (cup) and a handle, handshake with another cast member
   - `mocap_test.mp4`: 6 s - walk, sit down on a chair, wave, smile, blink (540 px is fine)
   - for lead_man / new_fool: `compare.png` next to the original model (front, 3-4, side)
6. **QA**: an independent fresh Code session reviews every still and the test clip: "Does this look like a real, normal human? Any face that looks creepy, any bad hand, anything through anything?" Fix until it passes. Write QA_REPORT.md in the folder.

## MOCAP LIBRARY ON EVERY CHARACTER (ready to use in any video)
- Retarget EVERY clip in mocap/clips.csv (all 80) onto every character with mocap/mocap.py, and save each one as a named Blender Action in the character's .blend (e.g. `officer__walk`, `officer__wave_hello`).
- For each retargeted clip: keep the character's own proportions, apply the Limit Rotation joint limits, smooth the curves (no shaking - the jitter scan from UPDATES.md must pass), fix foot sliding and floor contact, and run mocap.check (0 failures). Clips that can't be made clean get marked BROKEN in the README with the reason - never leave a broken clip unmarked.
- Add a tested IDLE for each character (standing and sitting): breathing, blinks, small weight shift - calm, never frozen, never fidgety.
- `mocap_library.mp4` per character: a quick montage of every clip (a 1-2 s bit of each, labelled only in the README, no on-screen text) so the reviewer can check them all.
- The independent review checks every clip on every character: elbows, knees, wrists, hands, feet, no shaking, no body parts through each other.

## When done
- Add every character to assets/ASSETS.md (CC0 / credit lines).
- Add a short entry at the top of UPDATES.md: "CAST READY - use assets/characters/cast/* for all new videos; lead_man = regular idiot, new_fool = Russian idiot only".
- Commit, push to main, and send the owner ONE message with all the turnaround + expression sheets. Do not stop before that.
