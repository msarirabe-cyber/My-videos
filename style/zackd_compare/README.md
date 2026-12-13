# Zack D comparison scan

Compares our video with real Zack D Films frames, category by category, and fails anything that isn't as good.
When a category fails, it writes `RESEARCH_NEEDED.md` and a research session watches YouTube for the fix,
without the owner doing anything.

Run it on the preview render and again on the final render. It sits next to the scans in UPDATES.md (QA_REPORT.md);
it does not replace them.

## What it checks

| Category | How |
|---|---|
| Opening (first 3 s) | looked at |
| Lighting | looked at + pixels: brightness, contrast, colour, blown highlights, crushed shadows, noise, flicker, one-frame flashes |
| Materials and skin | looked at (detail sheets) |
| Faces and expressions | looked at + Blender: **expressions on high**, every emotional beat's main face keys reach 0.8 |
| Hands and holding | looked at + Blender: skin 0-3 mm from the held object, 2+ fingers (or palm + finger) touching, thumb opposite or palm underneath |
| Pressure and contact | looked at + Blender: feet planted (no hovering, sinking, sliding), hands that rest on things touch them |
| Stance and balance | looked at + Blender: centre of mass over the feet (or whatever the body rests on) when standing still |
| Physics | looked at + Blender: falling things fall at gravity, nothing floats at rest, no body snaps; pixels: pops |
| Common sense: real-world motion | looked at on every sheet: would it happen exactly like this in real life? cause before effect, reactions in the right direction and size, weight, gravity, balance, follow-through, people and animals reacting + Blender physics/stance + pixel pops |
| **Physical plausibility** (anything that looks weird, random or wrong) | looked at on every PLAUSIBILITY sheet ("what here looks wrong or random? does every body look like a real person or animal?") + Blender: fists/grips held out or punching at nothing, held or carried bodies not clamped from both sides or carried from below (floating, gaps), held bodies stiff and level instead of hanging with gravity, characters or things hanging in mid-air or crouching/sitting on thin air, stiff plank leans, feet bent at odd angles (heel only, tiptoe, rolled on the edge), one character passing into another, backwards knees, reaches aimed at nothing |
| **Lighting: main subjects clear** | looked at + Blender silhouettes + pixels: each character's separation from its surroundings and detail vs the background, frame haze (colour strength, black level), all against the Zack D stills |
| Body pose and motion | looked at + pixels: pops |
| Camera, framing and focus | looked at + pixels: soft/out-of-focus frames + `style/compare_reference.py` camera rhythm |
| Composition | looked at + pixels: where the detail sits |
| No motion blur | pixels: frames smeared in one direction + Blender: render motion blur switch |
| Nothing passing through anything | looked at + Blender: fingers in held objects, feet in the floor, hands in surfaces |
| Water and fluids | looked at (only where tags say there is water) |
| Animals and creatures | looked at (only where tags say there is an animal) |

What good looks like, the reference stills and the YouTube searches for each category are in `categories.json`.
The stills are in `references/` (see `references/INDEX.md`).

## How to run it (Code session)

1. **Tag the video** (2 minutes, from ACTIONS.md). Save `<video>_short/zackd_tags.json`:
   ```json
   {"segments": [
     {"frames": "1-60",   "categories": ["faces_expression"], "emotion": "fear", "note": "boy sees the croc"},
     {"frames": "61-130", "categories": ["hands_holding", "pressure_contact"], "note": "grabs the rope"},
     {"frames": "131-220","categories": ["water_fluids", "animals_creatures"], "note": "croc in the river"}
   ]}
   ```
   Frame numbers are the render frame numbers (the numbers in the PNG names). Every emotional beat gets `"emotion"`
   (fear, shock, surprise, joy, sad, anger, disgust, pain) and optionally `"character"`. Lighting, materials,
   stance, physics, pose, camera, composition, motion blur and intersections are checked everywhere anyway.

2. **Prepare** (measures every frame and makes the compare sheets):
   ```
   python3 style/zackd_compare/scan.py prepare --frames <video>_short/render/ --fps 24 \
       --tags <video>_short/zackd_tags.json --out <video>_short/zackd_compare
   ```
   (or `--video <video>_short/preview.mp4`; then frames count from 1.) Needs numpy + Pillow, ffmpeg for mp4.

   `prepare` also makes `plaus_*.jpg` PLAUSIBILITY sheets: 2 frames a second, 8 to a sheet, with the checklist
   and the scan's flags printed on them.

3. **Look at every sheet** in `<video>_short/zackd_compare/sheets/` with the Read tool. Top row = our frames,
   bottom row = Zack D. `detail_*.jpg` shows one of our frames full size beside two Zack D stills, for hands,
   faces, skin, water and animals. For every category on the sheet, ask: *is ours as good as the Zack D frame?*
   Fill `verdicts.json`: `"pass": true/false` and `"why"` (for a fail: what is wrong, on which frames).
   Be as strict as the owner: a face that is mildly scared on a "freaking out" line is a fail.
   Anything left `null` counts as NOT CHECKED, and NOT CHECKED blocks the video like a fail.

4. **Blender physics** (on the .blend you render from):
   ```
   blender -b <video>_short/scene.blend --python style/zackd_compare/blender_physics.py -- \
       --out <video>_short/zackd_compare/physics.json --tags <video>_short/zackd_tags.json
   ```
   Options: `--step 2` for speed, `--slowmo 0.5` if the action plays at half speed, `--ground-z 0` for a flat floor,
   `--tag-offset N` if you tagged mp4 frame numbers (N = scene start frame - 1), `--expr-min 0.8`,
   `--reach-cm 8` (how close a fist or grip must be to a target), `--mask-every 6` (how often to save the
   character silhouettes to `subjects/` next to physics.json, used by the lighting check).
   Every visible mesh of a character counts for contact (shoes reach the floor, gloves hold), and a file saved
   with an empty frame range is scanned over its animation's frames.

5. **Camera rhythm**: `python3 style/compare_reference.py <video>.mp4 > <video>_short/zackd_compare/camera.txt`

6. **Report**:
   ```
   python3 style/zackd_compare/scan.py report --out <video>_short/zackd_compare \
       --physics <video>_short/zackd_compare/physics.json --camera-report <video>_short/zackd_compare/camera.txt
   ```
   Writes `<video>_short/ZACKD_COMPARE.md` (pass/fail per category with frame ranges) and
   `<video>_short/RESEARCH_NEEDED.md`. Exit code 1 = something failed or wasn't checked.

7. **Commit and push both files right away** (with the sheets folder), so the research can start.
   Then fix what you already know how to fix. `git pull` at every stage; when `YT_RESEARCH_<video>.md`
   appears, apply it. Re-render the failed frames and run the scan again. The video is not done until
   ZACKD_COMPARE.md says **Overall: PASS**. Add its table to QA_REPORT.md.

## Automatic YouTube research

Code sessions can't open YouTube, so the research is handed off through the repo:

1. `report` writes `RESEARCH_NEEDED.md` with a machine-readable block
   (`<!-- research-request v1 {...} -->`: video, branch, commit, status, and per failed category the frames,
   the problem and YouTube searches). `status: none` means nothing to research.
2. A watcher in the main chat runs `python3 style/zackd_compare/research_watch.py` every 30 minutes.
   It lists open requests on recently pushed branches as JSON lines (about 6 seconds, uses `gh api` only).
3. For each new request, the main chat starts a research session that watches the YouTube searches
   (read-only, no vidIQ), and pushes `YT_RESEARCH_<video>.md` next to `RESEARCH_NEEDED.md` on the same branch:
   per topic, the sources with timestamps, what real people or good animators do, and the exact Blender fix with numbers.
   It then marks the topics done:
   `python3 style/zackd_compare/scan.py mark-done --request <video>_short/RESEARCH_NEEDED.md`
4. The main chat tells the Code session the research has landed. The Code session also sees it on its next `git pull`.

Re-running `report` keeps topics that were already researched as done. To ask for fresh research on a topic,
set its status back to "open".

## Files

- `scan.py`: prepare / report / mark-done / build-refs
- `blender_physics.py`: stance, pressure, holding, physics, intersections, motion blur switch, expression strength, physical plausibility, subject silhouettes
- `SKILL_ADDITION.md`: the text to add to the zackd-short skill (not applied to the skill yet)
- `research_watch.py`: finds open research requests on GitHub
- `categories.json`: categories, what to look for, reference stills, YouTube searches
- `references/`: Zack D stills + INDEX.md, `subjects.json` (where the main subjects are in each still, for the lighting check); `ref_image_stats.json`: their measurements (`scan.py build-refs` remakes it)
