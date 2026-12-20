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
3. `bokito_video/scripts/bk_assemble.sh`: frames `/mnt/project-files/bokito_video/frames/<seg>/NNNNN.png` (960x540,
   30 fps, video frame numbers; 3166 frames in all). Segment ranges: A 1-433, B 427-940, C 934-1843, D 1844-2692,
   E 2686-3022, E2 3016-3166. Where two segments overlap (A/B, B/C, D/E, E/E2: 7 shared frame numbers) make a
   cross-dissolve over those frames; C->D is one continuous shot (no overlap, just concatenate) -> lanczos upscale to 1920x1080 -> captions -> grade
   `eq=contrast=1.07:saturation=1.13` -> audio mix with loudnorm (LUFS -9) -> H.264 high quality mp4.
   Test it now on the stills: a 10 s preview from repeated stills, so the pipeline is proven before the frames exist.
Hand-in like BEATS.md (files + patch in `/mnt/project-files/bokito_video/assembly/`), report "done assembly".
