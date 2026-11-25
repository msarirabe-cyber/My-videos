# UPDATES FROM THE OWNER - read this first, it overrides everything (newest at the top)

## 2026-11-25 - CAMERA SPEED: BRISK, LEANING TOWARD SLOW - ONE CONTINUOUS CAMERA (ALL videos)
- Not fast, not plain brisk: **brisk but on the slower side.** Moves are smooth and unhurried; shots about **2-3 s** each; glides between purposes about **0.7-1 s**, eased in and out.
- **ONE camera, NO CUTS for the whole video** - it travels from purpose to purpose (following looks, objects, movement); a change of place = the camera moves through/over something (window, sky, wall). No hard cuts, no dissolves.
- Everything else from the 2026-11-24 rules stays (one clear purpose per shot, action completes before moving on, never random, no shaking).

## 2026-11-24 - ACTING GUIDE (ALL videos)
Read and follow the new **CLAUDE.md section 10.12 ACTING GUIDE** for how every character moves and idles: move only when the story needs it; idle = calm breathing, blinks, small weight shifts, eyes on something meaningful (never frozen, never fidgety, never shaking); every action = look first -> small anticipation -> one clear action -> follow-through -> hold the result -> smooth blend back to idle; others react a beat later.

## 2026-11-24 - EVERY SHOT: ONE PURPOSE, SHOWN CLEARLY, NEVER ENDS ABRUPTLY (ALL videos)
This is the camera/pacing rule from now on (it replaces "calm" and "brisk" - it is BRISK BUT CLEAR AND FOCUSED):
1. **Every shot has ONE purpose** - the thing the voice is saying right then (a person, an object, an action, an idea). Write it in the shot list as "PURPOSE:". The whole shot is built to make that purpose obvious: it is big, centered/well-framed, sharp and lit, and nothing else competes with it.
2. **Never end a shot abruptly.** A shot never leaves mid-action: the action starts, completes, and READS (the viewer sees the result) - then hold about 0.3-0.5 s on the result before moving on. The camera move eases out and lands before the transition starts.
3. **Not too quick, not slow:** most shots about 1.5-2.5 s (long enough to read the purpose, short enough to stay brisk). Big reveals up to 3-4 s, still creeping.
4. **NO CUTS - MOVE INSTEAD.** Go from one shot to the next by moving the camera, not by cutting: the camera glides (about 0.4-0.7 s, eased) following a look, an object, a line or a movement to the next purpose, so the whole video feels like ONE continuous camera. Only when the story jumps to a different place or time, use a smooth camera move through something (a window, a wall, the sky, a foreground wipe) - avoid hard cuts and dissolves whenever possible.
5. **The camera always moves with a reason** (follow, reveal, push in on the purpose) - never random, never shaky, never frantic.
6. In the frame-by-frame check, verify for every shot: purpose clear? action completed and readable? shot didn't end abruptly? If not, fix the timing.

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
