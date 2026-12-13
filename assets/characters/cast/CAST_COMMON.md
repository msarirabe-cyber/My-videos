# CAST - common brief for the 7 character sessions (read with CAST_TASK.md)

Each character is built by its own Code session, in parallel. You build ONE character.

## Your folder and branch
- Work ONLY inside `assets/characters/cast/<name>/` (blend files, scripts/, textures/, stills, README.md, QA_REPORT.md).
- Do NOT edit shared files (mocap/mocap.py, assets/ASSETS.md, UPDATES.md, CLAUDE.md, other characters). If mocap.py needs a fix,
  put a helper/monkeypatch in your own scripts/ folder and describe it in your README ("mocap.py patch needed: ..."). Put your
  ASSETS.md rows (licence + credit lines) in `cast/<name>/ASSETS_ROWS.md`; the coordinator merges them.
- Commit often and push to YOUR branch `cast-<name>` (git push -u origin HEAD:cast-<name>). Never push to main.
- Keep every file < 95 MB (GitHub limit). Save .blend files with compression (`bpy.ops.wm.save_as_mainfile(compress=True)`).
  If the mocap library makes the .blend too big, put the actions in `<name>_mocap_library.blend` (split into 2 files if needed),
  key only the bones the clip drives (strip face/finger fcurves - fingers get the relaxed/grip poses), and run
  `action.fcurves` keyframe decimation only if the jitter scan still passes.

## Start here (proven setup - see assets/characters/mh_cast/README.md)
- Blender: `python3.11 -m venv ~/bpyenv && ~/bpyenv/bin/pip install bpy==4.2.0 numpy scipy`.
- MPFB2: zip `src/mpfb` from github.com/makehumancommunity/mpfb2, install with
  `bpy.ops.extensions.package_install_files(repo='user_default', filepath=...)`, then `addon_utils.enable('bl_ext.user_default.mpfb')`
  in every script. Asset packs from files.makehumancommunity.org (system assets: asset_packs/makehuman_system_assets/;
  face units: functional/faceunits01.zip) unzipped into `~/.config/blender/4.2/extensions/.user/user_default/mpfb/data`.
  Other packs there (hair, clothes, skins, eyebrows): check EACH asset's licence file - CC0 / CC BY only.
- Working reference code (copy into your scripts/ and adapt):
  - `assets/characters/mh_cast/scripts/` - build_char.py (MPFB human + rig + clothes, Mixamo bone names), look_cast.py (skin/eye/hair
    materials, built glasses/badge), face.py (face pose units + ARKit shape keys, set_expression/key_expression), stills_cast.py,
    recolor.py (remove logos), safebvh.py. `idiot.blend` / `officer.blend` there are the copcar versions (owner OK'd).
  - `copcar_short/scripts/` - scan.py / qa_scans.py (every-frame overlap + jitter scans), grip.py (auto-grip), motion.py.
  - `swing_short/scripts/handpose.py` - write_exact (posed hips drift fix), fit_hold auto-grip, handshake, upright().
  - `assets/characters/new_fool/` - the Fool-model New Fool (owner-chosen version, for reference/comparison).
  - `mocap/mocap.py` (has the _carry_twins fix for MakeHuman twist bones).
- Known gotchas (hours lost before): mocap.apply keys every bone - delete face-bone fcurves before keying expressions and strip finger
  fcurves before hand poses; MakeHuman finger +local X = curl toward palm; palm = -X (right) / +X (left) of the hand bone; blink with
  bone units (UpperLidClosed 1.0), ARKit eyeBlink is lumpy; rest mouth is parted - add mouthClose ~0.25 for closed-mouth expressions;
  ARKit eyeSquint/cheekSquint > 0.4 show a pink inner-lid patch; brows/lashes need Surface Deform to follow shape keys; high-poly eye
  cornea must be clear/glossy or eyes render black; hair textures need their alpha; bmesh.from_mesh on evaluated MH meshes can segfault
  - use safebvh.py (foreach_get arrays); bpy segfaults at exit (rc 139) harmlessly; never name a script inspect.py; fit props in REST
  pose; turn the character (not the camera) for side/back stills; remove sideways spine/neck/head lean after every mocap.apply
  (owner rule: head always level); CMU idle clips carry a sideways head lean.
- Renders: 4-core container, Cycles CPU. Stills ~1-2 min each at 720x1280 low samples. For mocap_test.mp4 and mocap_library.mp4
  use 540 px (or smaller), low samples + OIDN, 1-1.5 s per clip; no on-screen text.

## Deliverables (CAST_TASK.md) - checklist
- `<name>.blend` (+ `<name>_mocap_library.blend` if split), README.md, ASSETS_ROWS.md, scripts/ (so it can be rebuilt)
- turnaround.png (front, 3/4, side, BACK, neutral idle - never T/A-pose), expressions.png, hands.png, mocap_test.mp4, mocap_library.mp4
  (+ compare.png for lead_man / new_fool), outfit stills (every outfit, front + back)
- All 80 clips of mocap/clips.csv as named actions `<name>__<clip>` + `<name>__idle_stand`, `<name>__idle_sit`; per clip: joint limits
  (Limit Rotation constraints from CLAUDE.md 10.2), smoothing, foot planting, mocap.check = 0 failures, jitter scan pass.
  A table in the README: clip / frames / check result / jitter result / OK or BROKEN (+ reason).
- QA_REPORT.md: scan numbers + an INDEPENDENT review by a fresh session that did not build the character (create_session if you have it,
  otherwise a fresh Agent subagent) given only the stills, the clips, CLAUDE.md and UPDATES.md. Fix everything it finds, re-review.
- When finished, push and write `assets/characters/cast/<name>/DONE` (one line: summary) as the last commit.
