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
3. `bokito_video/scripts/bk_assemble.sh`: frames `/mnt/project-files/bokito_video/frames/<seg>/NNNNN.png` (1920x1080 native,
   30 fps, video frame numbers; 3166 frames in all). Segment ranges: A 1-433, B 427-940, C 934-1843, D 1844-2692,
   E 2686-3022, E2 3016-3166. Where two segments overlap (A/B, B/C, D/E, E/E2: 7 shared frame numbers) make a
   cross-dissolve over those frames; C->D is one continuous shot (no overlap, just concatenate) -> lanczos upscale to 1920x1080 -> captions -> grade
   `eq=contrast=1.07:saturation=1.13` -> audio mix with loudnorm (LUFS -9) -> H.264 high quality mp4.
   Test it now on the stills: a 10 s preview from repeated stills, so the pipeline is proven before the frames exist.
Hand-in like BEATS.md (files + patch in `/mnt/project-files/bokito_video/assembly/`), report "done assembly".

## Built (assembly helper, Dec 20) - how to use
- `scripts/bk_subtitles.py list|sheet OUT.jpg` - 114 captions. The caption text is the recording word for word
  (numbers as digits: 1996, 2005, MAY 18, 2007); it is checked against voice_final_words.json on every run and stops if
  they differ. Last line as recorded: "HE WAS STILL HER SWEETHEART" (no "To her,").
- `scripts/bk_audio.py OUT.wav` - mix + stems (_voice/_fx/_music) + _levels.json. Voice is processed alone
  (leveller + compressor + look-ahead limiter, the same at every moment) and is never pulled down; only the
  effects/music bed is lowered for a few ms where the sum would clip (~5% of the time). Effects -22 LUFS and music -24
  LUFS are set by measurement under a voice at ~-9.4; finished mix -9.2 LUFS, -0.9 dBTP. Event times: EVENTS dict at
  the top (page flips 16.7/18.85/20.25/21.35 are guesses until seg B exists). Knobs: LUFS, FX_UNDER, MUSIC_UNDER.
- `scripts/bk_post.py` + `scripts/bk_assemble.sh` - frames -> dissolves -> white flash (80.1 s, frames 2404-2406) ->
  lanczos 1920x1080 -> grade (eq contrast 1.07 / saturation 1.13, done in numpy) -> captions (drawn after the grade so
  they stay pure white) -> x264 crf 16 + AAC 256k. No loudnorm on the whole mix (that is what dipped the voice in the
  gorilla Short; the mix is already at -9). ~13 frames/s on 4 cores: the full 3165 frames take ~4-5 min.
  `OUT=/mnt/project-files/bokito_video/bokito_final.mp4 bash bokito_video/scripts/bk_assemble.sh`
  `START=80 END=90 OUT=... bash ...` for a piece; `HOLD_MISSING=1` repeats the last frame where one is missing.
- **Dissolve frames (render helpers need this):** at each join frame J (14.3 s=430, 31.2 s=937, 89.6 s=2689,
  100.6 s=3019) frames J-3..J+2 mix the two sides. `frames/NNNNN.png` holds the outgoing side for f < J and the incoming
  side for f >= J. The OTHER side goes in `frames/xfade/NNNNN.png`: the incoming segment renders J-3, J-2, J-1 there,
  the outgoing segment renders J, J+1, J+2 there. A missing xfade frame = a hard cut at that join (warned on stderr).
