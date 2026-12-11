### Review round 3 (same fresh reviewer: sheets, all stills, mocap_test.mp4, README, QA report) - verdict: FAIL (usable for limited shots)
Fixed in round 3: big smile (symmetric), dark molar colour (now off-white), work-trousers patch.
Still open per the reviewer: feet hovering in the idle stills, backward lean, teeth only at one mouth corner, talk-O still wide, plank/wood hair from behind, grey shin patches, jacket armpit gaps, handshake = clasp, fist without thumb, relaxed hand too straight, set geometry in hand stills, chin up in the below view; mocap_test: the CMU "wave hello" reads as a hand to the forehead, arms swing wide when sitting/standing, hands on the thighs while walking away, she walks out of the light, right foot slides 3.25 cm. The reviewer also asked for an honest headline (hover counted) and for the idle drift to be called a slide with numbers.

**Fixes after round 3 (final round in this session)**
- Root cause of the "hovering" stills found: the shoes' subdivision surface lifted the soles 1-2 cm in renders (the scans measure the base mesh). Shoes now render without subdivision -> soles touch their shadows. Turnaround + outfit stills re-rendered.
- Root cause of the "shin holes": the MakeHuman sneakers/boots carry long white socks that poked through the slim trousers. Socks cut at 12 cm (`trim_hair.trim_above`).
- Stills use the most upright idle frame (neck over the feet).
- README now starts with a STATUS block: what she can / cannot be used for, the hover counted honestly, the idle slides with numbers.
- `hand_4_cup.jpg` name fixed.

**Not fixed (documented, need a future session):** card hair (needs a real strand/card hair asset or groom), teeth placement, a vertical palm-to-palm handshake, fist thumb, the wave in mocap_test (use CMU 'wave' 143_25 instead of 'wave_hello'), jacket armpits, library foot hover (per-shot grounding + swing-foot lift), idle foot slides.
