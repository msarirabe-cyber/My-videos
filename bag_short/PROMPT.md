# The Clear Bag Mask (idiot video, ~24.5 s) - instructions for Claude Code

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE** (stills -> STOP for OK; preview + frame check sent and you keep going; split the final render; ONE clear purpose per shot, never ending abruptly; NO CUTS - the camera moves from shot to shot; acting guide 10.12; no shaking; clean clothes; hands grip what they hold; nothing floats or clips; NO TEXT except subtitles + the opening "IDIOT" pop-up; no motion blur; no violence shown).

`PLAN.txt` is the shot list - follow it exactly, one shot per line, timed to the words with Whisper.

True story: Jamie Neil, St Austell, Cornwall, England, September 2012 - robbed a Co-op petrol station with a friend (who wore a scarf) while wearing a see-through plastic carrier bag over his head; caught two days later; jailed for two years. (Do NOT show any violence - the real case had some; leave it out completely.)

## AUDIO
- Voice: `bag_voice.mp3` (snarky, 1.1x, no echo, 23.4 s; speech ends ~22.5 s). Video ~24.5 s.
- **NO MUSIC** (the owner adds it). Export: full video (voice + SFX), voice-only WAV, SFX-only WAV.
- SFX: plastic bag crinkle (every time Jamie moves), shop door bell, till drawer, bottles clinking, running footsteps, police radio, cell door clang, a cartoony "brain" boing.

## TWO VERSIONS: ILLUSTRATED + REGULAR 3D
Make the SAME video (same animation, same camera, same timing) in TWO looks, and export both:
1. **Regular 3D** - the normal realistic 3D game look from CLAUDE.md section 7 (normal render settings) -> `bag_short_3d.mp4`.
2. **Illustrated comic** - the look below -> `bag_short_illustrated.mp4`.
Build the scene once, then switch only the materials/lighting/outlines for the second render (a style toggle), so the animation is identical. At the stills checkpoint show each still in BOTH looks side by side.

## ILLUSTRATED LOOK (for version 2 only)
- Make this video in the **illustrated graphic-novel look from `styles/illustrated/STYLE.md`**: thick black ink outlines, flat 2-3-tone colours, cross-hatching in the shadows, pinkish skin, warm orange vs cool blue light, softer painted backgrounds. Do the style test from STYLE.md as part of the stills checkpoint.
- Night, England: wet street, blue night light + warm shop/forecourt lights. Rim light on everyone.
- **Fast, cheap render settings (the flat style looks good at low quality):** EEVEE, 8-16 samples, no screen-space reflections, no ambient occlusion, no bloom except lamps; render 720x1280 then upscale to 1080x1920. **Keep the black outlines crisp and the same thickness on every frame** (no jagged or flickering lines) - that's the one thing that must stay high quality.

## CHARACTERS (real models only - no mr_man_walking)
- **Jamie:** `assets/characters/cool_man/` - grey tracksuit, a CLEAR plastic carrier bag over his whole head (see-through: his face is fully visible, slightly wrinkled through the plastic, no logo/text on the bag).
- **His friend:** `cool_man` copy, clearly different (dark hoodie, a scarf wrapped over his nose and mouth).
- **Cashier:** `assets/characters/dancer_girl/` in a plain shop uniform (no logos).
- **Detective/officer:** `cool_man` copy in a plain coat (detective) and a generic police uniform for the jail shot (no logos).
- CREDITS.md: every model's credit line + "Modified: ..." + the CMU mocap line.

## SETS / PROPS
- **Gas station:** `assets/buildings/gas_station/` (inside a .rar - see ASSETS.md for how to extract). Use its own shop interior; `building_interior_effect` only if needed.
- Jail: `assets/buildings/jail_cell/`.
- Code-built props (must look real): clear plastic carrier bag (thin, crinkly, transparent), scarf, till, bottles, CCTV camera on the wall, CCTV monitor showing Jamie's clear face, handcuffs, a cartoon brain under a glass dome for the last joke.
