### Review round 2 (same fresh reviewer, re-rendered stills) - verdict: FAIL
Fixed per the reviewer: sneaker stripes, nape lump, hands in pockets, head roll in the face stills, glossy skin / heavy lashes, missing above/below views; mostly fixed: work shirt fit; partly: mouth (AA and shock now open properly), relaxed hand, pointing, jacket (slimmer, sleeve streak gone).
Still open after round 2: **feet floating 1-3 cm above the floor in the new idle (blocker)**, backward lean in the side view, dark grey "molar" block at the mouth corner, talk-O a slit, lopsided big smile, plank/wood-grain hair, grey shin patches on the jeans, grey-blue patch on the work trousers, dark gaps at the jacket armpits, handshake still not palm-to-palm, fist without a visible thumb, stray set geometry in hand stills, chin up in the below view.

**Fixes made after round 2**
- Floating feet: new floating scan (`libtools.float_frames2`: a still, supporting foot 1-6 cm up for >= 4 frames). Both idles are grounded per frame (`libtools.ground`): 0 floating frames, 0 floor penetrations.
  The library clips keep a small hover (see QA section 1 - a grounding pass exposed toe-scuffs on walks/runs and was reverted; per-shot grounding helper documented).
- Backward lean: `libtools.lean_fix` pitches the lowest spine bone so the neck is over the feet (80 % of the lean removed); head pitch + roll levelled.
- Mouth: teeth brightened to a natural off-white (the dark block was the teeth in shade at the corner); talk-O is now a rounded, pursed O (lips-kiss unit + funnel + pucker); big smile is a broad closed-lip smile (no uneven teeth showing).
- Hair: strands now come from rest-pose noise only (no texture shading at all), softer sheen - no plank / wood-grain look.
- Jeans: the bleached wash compressed (soft contrast curve) so no light shin patches; work trousers: brown/grey hem + shoe-side atlas pieces now trouser colour.
- Hands: relaxed hand camera lower (no set edge), handshake filmed from the front against the backdrop.
- A "disappointed" face preset added (requested by the turkey_short session).
