---
name: zackd-short
description: Make a Zack D-style 3D YouTube Short in this repo end to end (idea and script, assets, Blender scene, mocap acting, Zack D camera and look, voice timing, helper-session renders, scans, QA, final 1080x1920). Use whenever the owner asks for a new video, a "Zack D" video, a "what if" / "if you... but what if" Short, or to fix or finish one.
---

# Zack D-style Short: the complete recipe

This collects everything learned on earlier videos (jump_short, pigeon_short, swing_short, copcar_short, walmart_short, skyscraper_short, harvestmen_short). **CLAUDE.md and UPDATES.md always win over this file.** Read UPDATES.md first, and re-read it before every stage (`git fetch origin main && git merge origin/main`).

The owner works ONLY from a phone:
- Keep messages short.
- Send stills and videos with SendUserFile.
- Never ask them to run commands.
- Say plainly what is not fixed.
- Never put model IDs or the owner's email in any file.
- Don't open a PR unless asked.

---

## 0. The format (what a Zack D Short is)
- **Length:** 15-25 s, vertical 9:16, 1080x1920. Final playback is at **1.1x speed**.
- **Script shape:** "If you <everyday thing>, <small result>... **but what if** <absurd escalation>?" Follow it with 2-4 punchy real facts that each have a **number you can show**. End with a twist or a funny payoff line ("So, yeah." / "...just drop the bread").
- **Wackier = better.** Animals beating people, giant versions of small things, weird real survival tricks (e.g. staring down a seagull, coughing at a kangaroo).
- **Every claim must be real.** Check facts before writing. Keep it non-gory: cut away before any impact and show only clean or cartoonish aftermath.
- **Voice:** the owner records it in ElevenLabs (the "Alex - Goofy, Nerdy and Enthusiastic" voice). You write the script and they upload the mp3.
- **One idea per sentence.** Every sentence needs one clear visual.

When asked for ideas, give 10-15 one-liners in the owner's preferred format, then your top 2-3 picks with one reason each.

## 1. Stages (never skip; commit and push after each)
1. **Ideas, then script, then the owner records the voice.**
2. **Assets:** list every model needed. Check `assets/ASSETS.md` first, then Poly Haven (CC0).
   - api.sketchfab.com is blocked and needs a login, so ask the owner to upload zips. Give exact Sketchfab search words ("seagull rigged", "goose animated").
   - Licences: **CC BY and CC0 only.** No NC, no SA, no unknown licence, no ripped game characters, no real logos or brands, no real money.
   - Put every uploaded asset into `assets/<kind>/<name>/` with its credit line in `assets/ASSETS.md`. Inspect untrusted zips in their own scratch folder and open .blend files with `python -I`.
3. **Checkpoint 1, STILLS:** render each character, the main sets and key props. List which model file each came from. **STOP and wait for OK.**
4. **Preview:** the first 6 s at 540x960 with sound. Send it and keep going.
5. **Frame-by-frame check plus scans** (section 8). Fix everything, send the contact sheets and the fix list, and keep going.
6. **Final:** render 540x960, then lanczos-upscale to 1080x1920 (section 9). Send it with QA_REPORT.md and render times.

## 2. Setup (cloud container)
```
python3.11 -m venv /root/bvenv && /root/bvenv/bin/pip install -q bpy==4.2.0 numpy pillow
apt-get update && apt-get install -y libegl1 libegl-mesa0 libgl1-mesa-dri libgles2   # EEVEE needs EGL; "EGL_BAD_MATCH" warning is harmless
```
- End every bpy script with `os._exit(0)`, because bpy can segfault on exit.
- **Background mode only evaluates animation in the context scene.** Put every world (street, space, ...) in ONE scene as separate collections. Per segment, toggle `hide_render` on the collections and swap `scene.world`.
- **Speed:** EEVEE Next at 540x960 takes about 25-40 s per street frame. A pile of 240 people took 2.3 min per frame. Cycles CPU at 8 samples + OIDN takes about 10 s per frame and is faster for heavy sets. Decimate tiny or far copies.
- Good template to copy: **`jump_short/scripts/`**:
  - `shots_j.py`: the render loop, with `LIST=`/`RES=`/`TAA=` env vars and skip-existing.
  - `j_set.py`: sets.
  - `face_rig.py`: builds face shape keys from rest geometry.
  - `scan_j.py`: every-frame scan.
  - `contact.py`, `subtitles.py`, `subscribe_clean.py`, `assemble.sh`, `make_preview.sh`.
  - `audio/make_audio.py`: synthesized SFX + music.

## 3. Characters and acting
- **Models:** only those PROMPT.md names, or from `assets/characters/`. Never people built in code. Extras are re-coloured copies (tint the Outfit materials).
- **Scale every character before mocap:** adults 1.65-1.90 m.
- **ALL body motion comes from CMU mocap** (`mocap/clips.csv`, `mocap.Sequence` + `mocap.apply(arm, seq, start_frame, at, heading)`):
  - heading 0 faces -Y; +90 faces +X.
  - Chain clips with blends of 0.3-0.5 s.
  - Never hand-key limbs and never use a rig's built-in animations.
  - Write ACTIONS.md first: for each beat, the clip, the bones it drives, and what the hands touch. No clip means change the action.
- **Upright posture always:** after every `mocap.apply`, zero the sideways (local Z) lean on the Spine/Neck/Head keys. See `upright()` in j_set.py and swing_short handpose.py.
- **`mocap.apply` with a heading can drift the posed hips by up to 20 cm.** Use `handpose.write_exact`, and always verify on the evaluated mesh, not the FK arrays.
- **Faces must act** (Zack D uses faces hard):
  - If the model has no shape keys, build them with `face_rig.rig_face(meshes)`: jaw_open, lips_part, mouth_wide, smile, frown, brow_down, brow_up, squint.
  - Key both the skin and teeth meshes.
  - Neutral in calm moments, strong expression on the beat, held 0.5-1 s.
  - Show a face-rig still to the owner.
- **Hands:**
  - Grips use auto-curl until contact (≤2 mm).
  - Props get a Child Of constraint to the hand bone.
  - Handled objects are held by the handle.
  - Render a close-up still of every grip.
- **Exaggerated actions are OK when the owner asks** (e.g. "higher jump"): add a ballistic root offset on the airborne frames only (`LIFT*4u(1-u)`), keep the feet planted on the ground, and play it in slow motion.
- **Slow motion:** remap animation time only for that segment: `sc.frame_set(int(g), subframe=g-int(g))` with `g = SLOW0 + (f-SLOW0)*rate`. Start the slow-mo just after takeoff, so the takeoff lands on the spoken word.

## 4. The Zack D camera (one continuous flying camera)
- **Whatever the voice names is in the centre of the frame AT that word.** Word timing comes from Whisper (`<video>_words.json`).
- **Rhythm:** creep for 1.5-2 s (subject size change 10-25%/s), then one fast eased travel of 0.3-0.6 s to the next subject, then keep creeping the same way. The camera NEVER stops.
- **No cuts.** Use smooth glides, fly-throughs, foreground wipes, or a dissolve for a world change. Hard cuts only for jumps in time or place.
- **Push in** when the sentence gets more specific; **pull back** when it gets more general. Alternate about 50/50, and never repeat the same move twice in a row.
- **Land with the subject centred, 35-45% down the frame,** above the captions. The subject fills at least 40% of the frame height.
- **Opening:** at frame 1 it is already in action and the camera is already moving. Wide lens, tight on a face.
- **Ending:** a push-in or orbit that keeps moving to the last frame. The voice ends 0.5-2 s before the video does.
- **Proven opening (jump_short, approved by the owner):**
  1. A wide lens (26 mm) tight on the face.
  2. A crane up to a top-down view of the whole crowd, with a glow outline on "everyone".
  3. A dive to the ground as they act.
  4. Low-angle slow-mo rising with the hero.
  5. The camera keeps rising over everyone into space, then dissolves to Earth while continuing the same pull-out.
- **Scale comparisons:** a seesaw/balance in space. Wide first, then push into each side as the voice names it, pulling out a bit between and after. Weight labels on each end only if the owner asks.
- **Move-to-sentence table:** see `style/REFERENCE_STYLE.md` section 9. Every sentence gets one row of that table in the shot list. Also CLAUDE.md section 13.
- **Camera path code:** keys `(frame, loc, target, lens[, ease])` with eio / eo easing.
  - Don't let one segment cover a huge distance in its first frames (that reads as a cut). Use eio or add a short creep key before it.
  - Route paths AROUND characters (keep the path's x/y on the camera side of the subject) so the lens never passes through a body.
- **Wide lens (22-26 mm) for action and faces up close; 30-45 mm for calm medium shots.** Low angle for heroes and big moments, top-down for crowds and layouts, high angle for the final beat.
- **No motion blur, ever.**

## 5. The Zack D look
- **Colour:**
  - Render with AgX Medium High Contrast.
  - In the final encode add `eq=contrast=1.07:saturation=1.13` (the GRADE env in assemble.sh). This applies to all frames at once, so nothing needs re-rendering.
  - No random tints or colour flashes.
- **Lighting:** bright saturated daylight (Nishita sky + sun at about 4) OR deep-blue night with one warm practical light. One base look per video.
- **Strong rim light** behind characters (2-3x the key) so they pop.
- **Sets:** simple, clean, one strong sky or wall colour, little clutter, only the props the story needs.
  - **Repaint shop sign bands with flat colour so no words are readable**, and blur any texture with text.
- **Glow outline on the named thing for 0.5-1 s, yellow** (255,236,140). Draw it from FILLED projected triangles (`calc_matrix_camera` + `loop_triangles`), never from vertex dots, which leave holes. Make it a ring = dilated mask minus mask, then blur.
- **Space shots:** procedural Earth (noise continents, clouds, fresnel atmosphere), Voronoi stars, black sky.
- **Atoms:** use the owner's atom model at `assets/props/atom/`. Glowing rings, electrons orbiting, random rotation per atom. Don't use blob spheres.

## 6. Text on screen
- **Only the subtitles:** white bold, black outline, 2-3 words, lower-middle, word-timed.
- **SUBSCRIBE / LIKE pop-ups:** the owner wants these, smooth, with **no bell**. Use `subscribe_clean.py` with STARTS ≈ ((0, 3.0), (2, 6.6)).
- **Anything else** (weights, numbers): only when the owner explicitly asks. Otherwise show the idea with objects (a growing pile, not a number).

## 7. Sound
- **Voice:** the owner's mp3. Run Whisper at word level, then save the timings to `<video>_words.json`.
- **SFX for every action,** synthesized in numpy (whoosh = band-passed noise × sin² envelope, thud = decaying low sine, plus clicks, creaks and falling whistles), and a music bed that fits the tone.
  - When the action changes (e.g. the landing is now off-screen), move or remove its SFX.
  - Slow-mo gets a deep slowed rumble.
- **Mix:** the voice is always loudest.
  - The final pass in `assemble.sh` is: atempo 1.1, compressor, limiter, then loudnorm with **LUFS=-8**. That measures about -9.4 integrated ("Louder" was an owner request).

## 8. Checks (a video is NOT done until all pass and QA_REPORT.md exists)
- **Every-frame scan** (`scan_j.py` pattern; run with `-- outputs/scan.json`). It covers:
  - `mocap.check` per character: self-intersection, joint limits (CLAUDE.md 10.2), foot slide, floor.
  - Body vs body BVH.
  - Camera never inside a mesh (more than 2 cm).
  - Props resting on surfaces.
  - Jitter (2nd difference) on bones and camera.
  - Each character's height.
- **Contact sheets of EVERY frame** (`contact.py`, 30 per sheet). Look at every sheet. Typical catches:
  - A cut-like jump between two frames.
  - The camera passing through a character.
  - Objects visible in the wrong segment (hide each segment's objects outside it).
  - Glow holes.
  - Readable sign text.
  - A subject off-centre.
- **Independent review** (UPDATES 2026-11-29): a fresh session that did not make the animation judges each beat from the contact sheets and stills. If it was skipped, say so in the report.
- **QA_REPORT.md:** scan table (scan / frames / failures), what was fixed, **what is NOT fixed (plainly)**, intended exceptions (e.g. feet off the floor during a jump), render times.
- **Never send a final with a failed or skipped scan** without saying so plainly.

## 9. Rendering fast (deadline mode)
- **Low-res test first:** `LIST=30,42,54 RES=270x480 TAA=4 python scripts/shots.py -- <scratch> 1 N`. Look at the test frames, fix, then render for real.
- **Split final frames across helper sessions:** `create_session` with `source_url`, `source_revision` = a FULL commit SHA (push first), and `outcome_branch` = `claude/<video>-<part>`. The prompt gives:
  - Setup commands.
  - **`rm` of the range's old frames first.** The script skips existing files and the old frames are committed, so a helper otherwise does nothing.
  - The render command.
  - "commit ONLY those PNGs, push, send_message '@parent' 'done A-B'".
- **Collect** with `git fetch origin <branch> && git checkout origin/<branch> -- <exact file list>`. Never merge the helper branches: they carry stale files.
- **Ignore a helper that rendered with an old script.** Note which commit each helper used.
- **Heavy frames** (crowds or piles) are about 2.3 min each, so give them smaller ranges or more helpers. Run your own local range at the same time. If a helper goes quiet, `send_message` it a status check before duplicating its work.
- **Only re-render what changed.** Post-only changes (grade, captions, pop-ups) are done in the assembly, never by re-rendering.
- **Final command (jump_short):** `SPEED=1.1 LUFS=-8 bash <video>/scripts/make_preview.sh clean <LAST> <video>/outputs/<video>_final_clean.mp4 1080x1920`.
  - FLAGS=lanczos for the clean look. **"Not PS1":** never nearest-neighbour or a dither look unless asked.
  - The pipeline is: symlink frames, burn subtitles, add pop-ups, then ffmpeg (grade + scale + audio chain).
- **Committing:** commit frames as they land, because the stop hook demands a clean tree. Before ending a turn, commit everything, including work-in-progress frames.

## 10. Owner preferences learned (keep doing these)
- Calm, clear, focused camera, but brisk. "When in doubt, slower and simpler."
- Faces rigged and acting; the owner asked to "rig his face" when it was missing.
- Big readable actions: "a clearer, higher jump", slow-mo push-in on the key action.
- Clean realistic look, not PS1. Louder mix. 1.1x speed. SUBSCRIBE/LIKE pop-ups with no bell.
- Hard deadlines ("finish in 3 hours"): parallelize with helpers, never lower quality ("don't compromise, open new chats").
- When the owner says "continue in helper, let's make another one": hand the remaining work to a helper session with a complete, self-contained brief (state, commands, requests, checks, final command), then start the new video.
- Answer "does it follow the Zack D rules?" honestly: say what matches and what doesn't, and offer the fix.
