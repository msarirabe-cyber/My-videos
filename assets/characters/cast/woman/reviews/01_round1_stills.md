### Review round 1 (fresh agent, stills only) - verdict: FAIL
The reviewer was given CLAUDE.md, UPDATES.md, CAST_TASK.md and the stills (turnaround, outfits, expressions, hands, single stills). Findings (abridged, all items kept):
1. **Hair** looked like a plastic helmet from back/side: smooth planks, one centre plank with a different wood-like texture, a dark lump at the nape, crown ridge, dark see-through card ends, a stray card behind the neck. (serious)
2. **Sneakers** had 3-4 diagonal side stripes = brand look-alike. (blocker)
3. **Mouth**: talk AA / O / shock barely opened, a lopsided slit with a dark corner; shock read as "confused". (serious)
4. **Handshake** was not palm-to-palm (one hand pinching from above). (serious)
5. **Relaxed hand** read as a claw; fist without a visible thumb; pointing with ring finger half open. (serious/medium)
6. **Work outfit** (men's shirt) made her broad and boxy; **jacket** bulky with dark gaps at the armpits and a streak on the left sleeve. (serious)
7. **Jeans**: flat grey diamond patches at the shins. (medium)
8. **Idle pose**: head rolled 8-10 deg and chin up; fingertips sinking into the jeans pockets. (medium)
9. **Skin** very pale with glossy neck/chest; orange-red lid rims; very heavy lashes. (medium)
10. Above / below views missing.

**Fixes made after round 1**
1. Hair: new shader - one even brown with fine vertical strands in rest-pose space (no texture planks, nothing swims), soft highlights; card alpha kept.
2. Sneakers: stripes and green accents removed from the texture (morphological fill, `recolor_woman.py`).
3. Mouth: talk AA / O / shock / big smile opened further (jaw 0.6 units, rounded funnel + pucker for O, wider eyes + higher brows for shock), still <= ~2 cm.
4. Handshake: re-staged from the CMU handshake at full reach, palm to palm, both hands auto-gripped, side view on a bright background.
5. Relaxed hand: gentle curl (pinky most, thumb beside the index); fist built with the auto-grip around a 1.5 cm core; pointing: ring + pinky fully curled, thumb on the middle finger.
6. Work shirt / trousers and jacket fitted to her body (`slim_clothes.py`: looseness pulled in toward the skin, 0.8 cm / 1.6 cm ease).
7. Jeans: the atlas background / text corner that showed as grey patches filled with denim.
8. Idle: new standing idle from CMU 111_28 (arms relaxed at the sides, no hands in pockets); head pitch AND roll levelled (`libtools.level_head`).
9. Skin: no clear-coat, lower specular, rougher; lashes lighter (60 % alpha, brown tint).
10. Turnaround now includes views from above and below.
