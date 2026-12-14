# Skin side-by-side test (2026-12-14)

Sheets: `skin_sheet_portrait.jpg`, `skin_sheet_closeup.jpg` (stills in `stills/`).
1. MPFB man, MPFB's default skin  2. MPFB man, upgraded skin  3. Jake, upgraded skin  (+ Jake unchanged, for reference)

Same for all: pose = frame 45 of CMU 113_21 "standing still" via mocap.py; both 1.78 m; same lights
(key, fill, two rim lights, Poly Haven studio_small_09 HDRI at 0.25), same camera angles aimed at each head.
Cycles 160 samples, OpenImageDenoise, AgX, no motion blur. ~3-13 min per version (4 CPUs).

## The skin upgrade (built in code, `scripts/skin_test.py` `upgrade_skin`) - no outside textures
- colour variation: large blotches + fine mottling; redder cheeks and nose (vertex-colour mask `skin_zones`)
- pores: Voronoi pits ~0.6 mm apart + micro noise, as bump on top of the existing normal map
- shine: roughness 0.52 on cheeks -> 0.30 on nose/forehead, higher specular there
- light through skin: random-walk skin subsurface, weight 0.5, radius (1, 0.32, 0.16) x 6 mm

## Licences
- MPFB 2.0.18 (github.com/makehumancommunity/mpfb2): base mesh, targets, rigs, default skin node tree = CC0;
  code GPLv3; MPFB states its output (renders, exports) carries no restriction. OK for monetized use.
- Jake: "Free Cartoon Game Man Character (Rigged)" by Canino3d, CC BY 4.0 (already in assets/ASSETS.md).
- HDRI studio_small_09: Poly Haven, CC0. Mocap: CMU (free for commercial use).

## Limits (said plainly)
- files.makehumancommunity.org is BLOCKED by this environment's network, so NO MPFB asset packs:
  no skin textures, eyebrows, eyelashes, hair or clothes. The MPFB man is bald and browless.
- MPFB's procedural eye material needs the eye pack's UVs (rendered blank white), so his eyes use a
  simple brown-iris shader written here, on MPFB's own helper eyeballs.
- "Default skin" = MPFB's own built-in layered skin (no texture), the only skin available without packs.
- MPFB man: gender 1.0, muscle 0.65, rest MPFB defaults. His chest still reads soft in this pose.
- Jake upgraded: cheek redness is a bit strong; easy to tone down.
