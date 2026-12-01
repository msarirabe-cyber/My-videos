# TASK: face expressions for the PSX characters (texture swap)

Read CLAUDE.md and UPDATES.md first.

These PS1/PSX models have no face rigs. Give each one expressions the PS1 way: swap the FACE TEXTURE.

Characters (all in assets/characters/psx/): psx_high_school, psx_walk_cycle_man, psx_man, psx_rigged_low_poly, psx_soviet_schoolgirl, psx_male_02.
NOT psx_ronald (photo face - skip). psx_rigged_hand has no face.

For each character:
1. Find the face area in its texture (unpack .rar sources if needed).
2. Make these face versions by editing ONLY the eyes, brows and mouth pixels, copying the character's own skin, lip, eye and brow colours and pixel style, so it is clearly the SAME person:
   neutral (original), blink (eyes closed), smile, big grin, scared (eyes wide, brows up), scream (mouth wide open), shocked (small "o" mouth), sad, angry, eyes closed relaxed.
   Same texture size, same pixel look, no smoothing, no new style.
3. Save them in <character>/faces/ as face_<name>.png.
4. Add a simple switch in Blender (a material node/image swap driven by an integer property "face") so a video can key the expression per frame. Blinks = 4 frames of "blink" every 2-6 s.
5. Render ONE expression sheet per character: a close-up of the head in the model, every expression side by side with its name UNDER it (labels only on the sheet). Save <character>/faces/expressions.png.
6. If an expression does not look like the same person, say so in <character>/faces/README.md and do not use it.

Send the owner all expression sheets in one message. Do NOT use any expression in a video until the owner OKs its sheet.
Commit when done. Use the cheapest model that can do the job.
