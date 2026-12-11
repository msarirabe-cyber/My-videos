# mouse_short - QA report

Video: 13.2 s timeline (318 frames, 24 fps) played at 1.1x = 12.0 s, 1080x1920 (rendered 540x960 EEVEE, Lanczos upscale).
Voice 0-12.2 s (timeline); the last image keeps moving for 1 s after the voice.

## Scenes (voice -> picture)
| Voice (s) | Picture |
|---|---|
| "If you swallow a mouse in your sleep" 0-1.7 | night living room: Jake asleep shirtless under a blanket on the sofa, mouth wide open; the mouse runs off the blanket up his chest; zoom-in as it goes into his mouth; X-ray: down the throat into the stomach |
| "don't make yourself throw up" 2.0-3.3 | (dip through black) bathroom: he is bent over an open toilet, one hand on the rim, one braced on the wall, gagging (no vomit shown) |
| "It won't come out" 3.6-4.4 | X-ray of him at the toilet: the stomach heaves twice, the mouse stays inside |
| "Rather, go straight to the ER" 4.9-6.6 | (dip through black) the same X-ray stomach, now on the hospital bed; pull back to the ER room |
| "where a doctor will slide a camera tube down your throat" 6.8-9.2 | the doctor (re-dressed copy of Jake in teal scrubs) at the head of the bed feeds the tube into his mouth; X-ray follows the glowing tube down |
| "and pull it right out" 9.5-10.4 | X-ray: the tube draws the mouse back up; it comes out of his mouth |
| "You can then keep it as a pet" 10.8-11.9 (+1 s) | the mouse sits on his bare chest, he smiles; slow push-in to the end |

## Every-frame scan (`outputs/scan.json`, script `scripts/mo_anim.py` SCAN mode, all 318 frames)
| Scan | Frames | Result |
|---|---|---|
| Doctor: feet on the floor (+-1 cm) | 115-318 | 0 failures |
| Doctor: foot sliding (> 1 cm/frame) | 115-318 | 0 failures (was 196 before the fix) |
| Doctor: height | - | 1.79 m |
| Camera inside a body (< 2 cm) | 1-318 | 0 failures |
| Doctor joints (mocap.check: elbows/knees/wrists) | 1-318 | 0 joint-limit failures |
| Doctor self-intersection | 157-165, 243-266 | left forearm capsule overlaps the torso capsule by up to 9 mm while he raises/lowers the tube - not visible on the contact sheets |
| Doctor hands vs the bed mesh | 159-235 | capsule test reports up to 5 cm into the bed's bounding mesh; on every contact sheet his hands are above the bed rail (the bed's mesh includes the raised rail volume) - not visible |
| Mouse resting on his chest (0-3 mm) | 262-318 | was 16 mm in -> fixed (raised 17 mm), frames 251-318 re-rendered |
| Jitter: doctor head / hands (2nd difference) | 1-318 | head max 1.75 mm (pass); hands up to 9 mm while the arms lift the tube into position (frames 150-169) - a deliberate reach, not noise |
| Jitter: camera | 1-318 | the two place jumps (2.0 s, 4.5 s) are intended (dip through black, excluded); quick glides into the stomach (frames 41-47) and from his face to the X-ray in the bathroom (79-83) |

## Fixed during this video
- MJ (doctor) failed the independent review (stretched arms, standing on another bed, crop top/skirt): replaced by a re-dressed copy of Jake (owner's choice).
- CC rigs + `mocap.apply(heading=...)`: the scene placed the body differently from the mocap arrays (feet slid 25 cm, bathroom pose off). Worked around: legs/hips/pelvis held for the standing doctor; the bathroom character is applied with the default facing and rotated in the scene. (The shared `mocap.py` bug itself is NOT fixed yet.)
- Mouse one-frame flip (frame 38), stomach misplaced (double transform), Jake's eyes rolling white (eye tracking removed), doctor head turning away, tube invisible inside the X-ray throat (now glows), arms flipping over his head at the toilet (elbow pole targets).
- Owner's changes: shirtless under a blanket, wide-open mouth + zoom on the mouse going in, the toilet/throw-up beat.

## NOT fixed (plainly)
- Mouse licence: the model's embedded metadata names a different author and "Sketchfab Standard" - the owner must confirm the CC BY page before publishing.
- Two dips through black (2.0 s, 4.5 s) instead of a camera move - place jumps (sofa -> bathroom -> ER).
- Bathroom X-ray (3.5-4.5 s): his thigh fills much of the frame; the mouse in the stomach is small there.
- The far hand at the toilet rests flat on the wall rather than on the rim, and passes in front of his face on its way there (frames 61-65).
- A blue collar-like band shows at his neck for 2 frames as the X-ray fades in (frames 31-32).
- The hospital bed's head section is raised; Jake lies flat on it.
- Doctor arm IK on top of mocap (no mocap clip exists for feeding an endoscope) - an exception to "all body motion from mocap".
- Rendered at 540x960 (not 720x1280) and upscaled, to finish in time.
- Independent review: done on the earlier version (MJ doctor) only. The final version (re-dressed Jake doctor, bathroom beat) was NOT re-reviewed by a separate session - only by me on the every-frame contact sheets (`outputs/contact/`).

## Independent review
See `REVIEW_HUMAN.md` on branch `claude/mouse-review` (earlier version: MJ doctor - all its MJ findings led to replacing her; Jake's eye finding fixed).

## Render times
- 318 frames at 540x960 EEVEE (16 samples), about 20-60 s per frame, split over 10 helper sessions (about 10-25 min per 32-frame range per pass; 6 passes as fixes landed).
- Assembly (upscale, subtitles, pop-ups, mix, encode): 8 min 43 s.
- Final: `outputs/mouse_final.mp4`, 1080x1920, 12.0 s.
