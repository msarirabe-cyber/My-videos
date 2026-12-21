# Rare eyes Short: QA report (Dec 21, 2026)

Final: rare_eyes_short/outputs/rare_eyes_final.mp4 (copy in /mnt/project-files/rare_eyes_short/). 1080x1920, 546 frames
at 24 fps played at 1.1x, Cycles 40 samples + denoise, Solo's ElevenLabs voice, subtitles only, 3D "1 in N" numbers.

## Every-frame check (re_scan.py, all 546 frames, light scene without town/crowd)
| check | result |
|---|---|
| people touching each other | none |
| phone touched by anyone but its owner | none; phone stays in his hand |
| feet sinking/floating | fixed: six-finger man stood ~5 cm high in his wave (frames 239-335); now 6-8 mm (shoe soles) |
| her left palm flat on her shoulder | 0-2 mm from the shirt through the hold |
| her hand going on/off the shoulder | fixed: it went 3-6 cm through her hair/neck for ~4 frames each way; now arcs over and drops from above (checked in close renders) |
| her arms inside her body | only idle fingertips into thighs (up to ~3 cm) while her hands are off screen or she is far away |
| head tilt | phone man's head rolls 13-38 deg after the phone beat; on screen only at frame ~357, mild |
| camera inside anyone / path hits | none |

## Render
19 helper sessions + this one, ~4 min a frame. Frames 181-336 and 397-474 were re-queued after the two fixes so no old frames
are in the final. Frames 315-330 (10) rendered here after their helper stopped.

## Not fixed (known)
- End of the shoulder hold (frames ~444-460, about half a second): the camera pushes past the palm and her hand drifts to the
  left edge, partly cut off; the forearm fills the middle. Frames 415-440 show the palm clearly. Fix = aim the camera at the
  palm each frame and re-render ~30 frames (about 1 hour with 2-3 helpers).
- Small lump at the sixth finger's root; amber-eye man's skin a little pink and flat; his knees close together.
- Wrist bend on the flat palm is ~90-110 deg on purpose (Solo: a pose a person can't do).
- Smiles are subtle.

## v2 (Dec 21, Solo's notes): rare_eyes_final_v2.mp4, 20.7 s
- Grey eyes: iris recoloured to a plain neutral grey (was blue-grey); checked in the close-up frames.
- Six-finger man: only his right arm waves (CMU wave masked to that arm over a standing idle), extra smoothing, so he
  no longer sways or shakes. His model's knees bow inward, so the pull-back now frames him square from the front,
  waist up, with the waving hand in view; "1 in 1,000" moved to sit centred above him.
- Shoulder hold: the camera now follows her palm through the end of the hold (palm stays mid-frame until she lets go).
- Re-rendered only the frames that changed (76-118, 219-311, 426-476; 187 frames, 8 helpers); the seams between old and
  new frames match normal frame-to-frame motion.
- Still known: amber man's knees also bow slightly (seen briefly full-body), sixth-finger root lump, subtle smiles.
