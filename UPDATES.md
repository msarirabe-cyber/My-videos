# UPDATES FROM THE OWNER - read this first, it overrides everything (newest at the top)

## 2026-11-24 - DON'T WAIT AT THE PREVIEW OR THE FRAME CHECK (ALL videos)
- **Stills: still STOP and WAIT for the owner's OK** (no change).
- **6 s preview: send it to the owner, then KEEP GOING right away - don't wait for an OK.** If the owner later replies with changes, stop, fix them, and continue from there.
- **Frame-by-frame check: do it, send the owner the contact sheets and a 2-line list of what you fixed, then KEEP GOING** into the final render without waiting.
- The render split below now starts right after the frame-by-frame check (no preview OK needed).

## 2026-11-24 - SPLIT THE FINAL RENDER INTO 2 SESSIONS (ALL videos)
After the owner OKs the stills, and after the preview is sent and the frame-by-frame check is done, split the final render in two so it finishes about twice as fast:
1. Commit and push EVERYTHING first (scene files, character setup, settings, shot list) so a second session can rebuild the exact same look. Change nothing after this.
2. Split at a shot boundary near the middle of the video.
3. **If you have a tool that can start another Claude Code session** (a scheduled-task / trigger tool such as create_trigger or send_later to a new session), start ONE new session yourself, on the same repo, with this instruction: "Fetch and merge origin/main. Read UPDATES.md, CLAUDE.md and <video>/PROMPT.md. The look is already built and committed - reuse it exactly, change nothing. Render ONLY shots <X>-<end> (<start time>-<end time> s) of <video> and save as <video>/part2.mp4, commit and push. No background tasks, one render at a time." Then render part 1 yourself.
4. **If you have NO such tool**, don't pretend: tell the owner in 2 lines "Paste this in a new Code chat (Opus):" followed by that exact instruction, then render part 1.
5. When both parts are pushed, join part1 + part2 + the voice into the final video, check the join frame, and report.
Never start more than ONE extra session, and never start one before the owner has OK'd the stills.

## 2026-11-24 (ALL videos)
1. **NO SHAKING.** No character ever jitters, trembles, vibrates or pops between frames. Smooth the mocap (filter the curves) so hands, heads and bodies are always steady. Hands holding something never move around wildly.
2. **CLOTHES SMOOTH AND CLEAN.** No clothing layer ever goes through another layer or through the body (shirt through jacket, skin through shirt, pants through shoes, collar through neck) on ANY frame. Fix with shrinkwrap/offsets or hide the body parts under clothes, and check it in the frame-by-frame check.
3. **No random body movements** - people only move when the story needs it; otherwise calm idle.

## 2026-11-23
1. **Voices: NO ECHO.** The voice files in `inflation_short/`, `weed_short/`, `selfie_short/` and `vent_short/` were replaced with versions WITHOUT echo (same file names, same length, same timing). Fetch, merge, and use the new files for the voice track and every export. Nothing else needs re-timing.
2. **Camera: less fast and crazy, more focused.** The camera was too fast and too busy. From now on (CLAUDE.md section 6 + 13 are updated):
   - Calm, smooth, simple moves (push-in, pull-back, slide, gentle crane). No whips, spins or crazy orbits.
   - A new framing every **2-3 seconds**, and ONLY when the voice moves on to a new thing. If two framings in PLAN.txt cover the same thing, merge them into one.
   - The thing the voice is talking about is ALWAYS the clear center of the shot, big and easy to see, the whole time it's being talked about.
   - Glides between framings take 0.6-0.9 s, smooth and easy to follow.
   - Still never fully stopped: holds keep a gentle creep.
   **Before rendering anything more, rewrite your shot list with these rules, tell me in 2 lines what you changed, and re-do any preview that already used the old fast camera.**
