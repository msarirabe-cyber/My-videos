# ILLUSTRATED "GRAPHIC-NOVEL" LOOK IN BLENDER - instructions for Claude Code

The owner wants the look of the reference sheets in this folder (`reference_sheet_1.png`, `reference_sheet_2.png` - contact sheets of a Short by another channel, used ONLY as a style reference; never copy its story, characters or shots). Make our 3D scenes LOOK like 2D illustration, rendered from Blender (non-photoreal / NPR rendering). All other rules in CLAUDE.md and UPDATES.md still apply (real models from assets/, mocap, hands, no clipping, no shaking, no gore).

## What the look is (study the reference sheets)
- **Thick black ink outlines** around every character and object, slightly varying thickness; thinner inner lines for folds, wrinkles and features.
- **Flat, bold colour** in 2-3 tones per surface (light / mid / shadow), hard edges between tones - no smooth realistic gradients.
- **Cross-hatched line shading** inside the shadow areas (fine diagonal ink lines), especially on faces, clothes and wood.
- **Pinkish, warm skin**; blond/orange/blue palette; strong **warm orange vs cool blue** lighting (sunset orange key, blue shadows; night = deep blue with warm window light).
- **Backgrounds** softer and more painterly than characters (less outline, softer shading, slight depth haze), so characters pop.
- Paper-like grain over everything; no motion blur; no photoreal reflections.
- Shots change every ~1-1.5 s; each shot has one small clear motion (look, turn, lift, smoke) and a gentle camera creep.

## How to build it in Blender (EEVEE)
1. **Toon shading:** for every material, Principled/Diffuse -> **Shader to RGB** -> **Color Ramp (Constant interpolation, 3 stops)** -> mix with the base colour. Shadow stop tinted blue/purple, light stop tinted warm.
2. **Hatching:** in the shadow band, multiply a **screen-space hatch texture** (diagonal lines, built procedurally with a Wave texture in Window/screen coordinates, or a tiling hatch PNG made in code) so lines appear only in shadows; a second, crossed layer in the darkest band.
3. **Outlines:** **Line Art** (Grease Pencil Line Art modifier, Scene or Collection source) with ~3-5 px black lines for silhouettes/contours, crease + material-border lines for inner detail; thinner lines on background collections. Alternative/extra: Freestyle with a thickness modifier.
4. **Skin & colours:** skin base pinkish (#E9A08F-ish), cheeks slightly redder; clothes in flat saturated colours; avoid photoreal textures - flatten texture maps (posterize) or replace them with flat colours.
5. **Faces:** stylize where possible - larger eyes/brows via shape keys or a scaled face rig, bold black brows/eye outlines through Line Art, simple shadow shapes under brows/nose. (The realistic models won't get fully cartoon proportions - push expressions as far as the rig allows within section 10.)
6. **Lighting:** one strong warm key light + blue fill/ambient; rim light; World colour warm sky gradient (sunset) or deep blue (night). Sun/area lights with hard shadows (small radius) so shadow shapes are crisp.
7. **Backgrounds:** separate collection with thinner/lighter Line Art, softer ramp, a little mist pass for depth.
8. **Post (compositor):** slight paper-grain overlay, a touch of edge darkening; NO glare/bloom except for real light sources (lamps, sunset sun). No motion blur.
9. **Cheap render settings (this style looks good at low quality):** EEVEE, 8-16 samples, no screen-space reflections, no AO, no bloom except real lamps; render 720x1280, upscale to 1080x1920. The black outlines must stay crisp and constant in thickness on every frame (no jaggies, no flicker) - give Line Art enough resolution even if everything else is cheap.

## Style test (do this first, before any video in this look)
Render 3 test stills with existing repo assets and show them to the owner next to crops of the reference sheets:
- Cool Man close-up, worried face, warm sunset light.
- Cool Man full body standing on a street (old_apartment_building) at sunset.
- A night interior (living_room) with warm lamp light and blue shadows.
**STOP and wait for the owner's OK on the look.** Then the owner will say which video to make in this style.
