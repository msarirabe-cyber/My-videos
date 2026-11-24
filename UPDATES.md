# UPDATES FROM THE OWNER - read this first, it overrides everything (newest at the top)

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
