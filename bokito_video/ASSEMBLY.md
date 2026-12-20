# Bokito video - assembly + sound helper

Build the finishing pipeline for Solo's Bokito video, so the final can be assembled the minute the frames land.
Setup as in BEATS.md (clone branch claude/bokito-video, read CLAUDE.md, UPDATES.md, PLAN.md). Copy the proven pieces
from `gorilla_burp_short/scripts/` (bz_subtitles.py, bz_audio.py, bz_finish.sh) and `jump_short/scripts/`.

1. `bokito_video/scripts/bk_subtitles.py`: word-timed captions from `/mnt/project-files/bokito_video/voice_final_words.json`
   (2-3 words, white bold, black outline, lower-middle, as recorded; 16:9 1920x1080).
2. `bokito_video/scripts/bk_audio.py`: voice `/mnt/project-files/bokito_video/voice_final.wav` (loudest, never ducked or
   dipped) + synthesized SFX at the PLAN.md moments (album page flips 14.7-22, truck/road ambience 25-31, zoo ambience,
   the splash 69.8, gorilla knuckle-run thumps 71.6-76.5, crowd screams 75-82, hospital room tone + monitor beeps 90-100)
   + a calm music bed that turns tense from 61 s and soft at the end. No sound in the last 1.5 s but a soft music tail.
3. `bokito_video/scripts/bk_assemble.sh`: frames `/mnt/project-files/bokito_video/frames/NNNNN.png` (960x540, 30 fps,
   3165 frames) -> 6-frame cross-dissolves at the segment joins (14.3, 31.2, 89.6, 100.6 s: each side's frames overlap by
   3 frames - see the beats/seg_*.py ranges) -> lanczos upscale to 1920x1080 -> captions -> grade
   `eq=contrast=1.07:saturation=1.13` -> audio mix with loudnorm (LUFS -9) -> H.264 high quality mp4.
   Test it now on the stills: a 10 s preview from repeated stills, so the pipeline is proven before the frames exist.
Hand-in like BEATS.md (files + patch in `/mnt/project-files/bokito_video/assembly/`), report "done assembly".
