# effects

`effects.py` - every effect is a function that adds objects to the collection `effects` and returns them.
Test: `test_effects.py -- <eyes|dream|bubble|splash> <out_dir> [w h samples]`.

- `heart_eyes(eyes, frame_in, frame_out, body=, rig=, bone='Head', size_k=1.0)` - one glossy red puffy heart per eye,
  iris-sized, 2.5 mm in front of the cornea (found by a ray cast on `body`), parented to the head bone. Pop in
  0 -> 110% -> 100% over 15 frames, 2 frames apart; pop out over 8 frames; gentle wobble. For Yvonne / the reporter:
  `eyes = effects.rb_eyes(rig, body)`. Checked with `check_clear(..., forward=)`: min gap 0.8 mm, never behind the skin
  (eyelash cards left out of the check).
- `heart_stream(p_from, p_to, frame0, frame1, n=5, size=0.045, barrier=(point, normal))` - hearts float 45 frames each,
  7 frames apart, rising a little and swaying; each shrinks away before it gets 18 cm from the other face, or 4 cm
  before the barrier plane (pass the zoo glass so no heart goes through it).
- `dream_bubble(image, center, radius, frame_in, frame_hold_end, camera, tail_to=head_point)` - cloud-edged white
  bubble with soft shadow, always facing the camera, image inside with a soft round edge; grows in over 5 frames
  (0 -> 108% -> 100%), holds, pops out over 4; 3 small round bubbles lead to the head (they pop in just before).
  Dream picture made for it: `/mnt/project-files/bokito_video/dream/dream_staring.png` (Yvonne and Bokito standing apart,
  just looking at each other, hearts in her eyes, hearts floating between them, no touching).
- `water_splash(point, frame, size=1.0, water=moat_object)` - white-water sheet rising ~1.6 m round a 0.6 m hole and
  falling back into the water, churned white mound, ~2600 drops + 700 white chunks + 1800 mist drops (particles die
  when they fall back into `water`), foam spreading ~5 m and fading over ~3 s, a low ripple ring. Bake/step the
  frames in order before rendering a frame (particles).
- `white_flash(frame)` -> `[frame, frame + 1, frame + 2]` (do it in post).
- `check_clear(objs, body, frames, forward=None)` - for the scans.

No text anywhere. Hearts: base red (0.50, 0, 0.012), no emission.

## Not fixed / to know
- Hearts read a bit pink-red under the strong studio test lights; in daylight they should read red. If they look
  pink in the real shot, lower the coat weight in material `fx_heart`.
- The splash is a believable white burst but still a bit "sculpted" in the first 6 frames (the sheet); a Mantaflow
  sim would be better if render time allows. Droplets are tuned for a body landing at ~5 m/s.
- The bubble's image is shown through AgX, so it is a touch flatter than the original picture; compositing the
  bubble in post (RESEARCH.md recipe) keeps exact colours.

## Credits
All effects built in code. Test scenes use Yvonne (Rocketbox Female_Adult_07, MIT), the repo gorilla
("Gorilla" by Player 1 The SFM Animator, CC BY 4.0) and the gorilla_burp_short enclosure (see album.md).
