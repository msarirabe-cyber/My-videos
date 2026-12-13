# croc_short review 1 - stills + ACTIONS.md (independent reviewer)
Looked at: kid_sheet, mom_sheet, croc_sheet, croc_mouth, set_wide, ACTIONS.md, croc_words.json, c_set.py loaders.
Research: none needed yet (no motion to judge). YouTube research is planned for the wrestling, key-stab and spit-out beats when the contact sheets arrive.

## Blocking (fix before the preview)
1. **Word timing is not word-level.** croc_words.json has the words inside each phrase spaced evenly (~0.19 s each, "If" is as long as "crocodile"), so it was interpolated, not recognised. CLAUDE 7 needs word timing. Fix: Whisper/HF/azure are blocked here, so at least align the KEY words by hand on the waveform (syllable onsets from an RMS/onset envelope: librosa.onset is on PyPI): "crocodile", "child", "body", "mad", "sharp", "keys", "gouge", "eyes", "skin", "welcome". Every beat change and every subtitle should land on those onsets.
2. **Mom's neck is tilted back** (chin up about 25°, looking at the sky) in all 3 views. That breaks the upright-posture rule. Fix: neck/head rest pose level (eyes on the horizon). In shots, her eyes must be on the croc or the kid (10.12 A).
3. **Mom's stance in the side view** has the knees bent and the hips pushed back (a half-squat). That's a rest pose, not a human idle. Fix: use the CMU standing idle (10.3), with straight-ish legs and weight on one leg.
4. **Croc feet on the water.** In croc_mouth and croc_sheet the front feet stand on top of the water plane. Fix: put the croc fully on the mud, OR sink the front half into the water up to the belly, so the legs go under the surface. Nothing may stand on water.
5. **The water reads as green plastic**: perfectly flat, no ripples, a huge mirror sun hotspot (set_wide, bottom right). Fix: murky brown-green, roughness 0.15-0.3, a small noise/wave bump (scale ~0.3 m, strength 0.02), and a darker wet-mud band 0.5-1 m along the shoreline.
6. **The set reads as a white beach, not a river bank.** Fix: darker brown mud/sand near the water, a few reeds/grass clumps (Poly Haven CC0), and a far bank tree line instead of an empty haze horizon.
7. **CREDITS.md is missing.** It needs: toddler (who made the Meshy model and its licence; the SCRIPT still names Sunny's Young Boy, so update SCRIPT/credits), cast woman (source + licence), Alligator by Lahcen.el CC BY ("Modified: textures repainted"), jungle trees, Poly Haven, and the CMU mocap line.
8. **Kid is barefoot** but the script says sneakers stick out of the mouth. Either give him simple sneakers (a small prop shoe is OK) or tell the owner it's bare feet. Bare feet sticking out of a croc mouth may read as creepier.

## Should fix
9. **Kid hair:** white/grey strands on top of the head (all 3 views). It looks like a texture/alpha error. Fix: recolour those hair faces to the hair brown.
10. **Rock:** the left face has a stretched, smeared UV texture. Fix: re-UV it (cube/smart project) or use a Poly Haven rock.
11. **Right tree trunk** is two different barks (grey + orange patch). Fix: give it one bark material.
12. **Look is washed out:** heavy haze and low contrast, and no visible rim light on mom or the kid. Fix: AgX Medium High Contrast, less mist, a rim light behind the characters 2-3x the key, and the grade eq=contrast=1.07:saturation=1.13 at the end.
13. **Mom's hair** is a hard, solid bob "helmet" from the back. Acceptable at distance; keep close-ups on her face from the front/3/4.
14. **Croc = alligator asset.** With the lower teeth visible and a fairly narrow snout it passes as a croc at a glance. OK as the fallback, but tell the owner it's the alligator model.

## ACTIONS.md (clip choices)
- **Beat 1, kid kicking = `walk` on a lying body:** OK as a cycling kick, but play it faster (1.3-1.5x) and in short bursts with pauses, so it reads as struggling, not walking. The jaw must close AROUND the hips/waist with the teeth resting on the overalls, not through them (check with a BVH scan). Kid's height 0.82 m fits inside a ~0.6 m head only if the croc length is ~5 m: check.
- **Beat 2, `dig` for punching:** wrong action. Dig = two hands on a shovel, not a fist strike. The croc's back is ~0.4 m high, so a standing mom can't punch it naturally. Fix: mom KNEELS beside the croc (`kneel` 23_03, legs/hips) + an arm-only strike. No punch clip in clips.csv, so add CMU 02_05 ("punch/strike") or 143_xx boxing via mocap/tools_downsample.py, masked to the right arm + spine. Fist lands ON the back plates (0-3 mm), then bounces up 10-15 cm. The croc's thrash comes ~0.2 s after the hit.
- **Beat 3, `pay_handover` from pocket:** OK. Make sure the hand actually enters the jeans pocket area (hand ON the hip, not inside the leg). Key ring in fist, key between thumb and index, autogrip <=2 mm, glow on the keys at "keys" (7.65 s).
- **Beat 4, `pass_object` for the gouge:** too slow and open-palmed, a handing-over gesture. Fix: same strike clip as beat 2 (a short fast jab, 0.3 s) from the kneeling pose, with the key tip landing on the eye at "eyes" (~9.2 s). The eyelid closes and the head jerks away 0.1-0.2 s after contact. No blood.
- **Beat 5:** mom must not freeze. She holds the kneel idle, the key hand still, eyes on the croc.
- **Beat 6 is too short:** the voice gives only 14.0-15.0 s. Start the spit-out at "thick skin" (~13.2 s), so the kid is out on "You're welcome", then the hug, then the croc into the water in the 1-2 s tail after the voice. Kid `get_up_from_floor` is OK. The croc should NOT reverse-slide (crocs don't back up). Turn it ~90-120° toward the water and belly-slide forward in, using its own walk anim if the FBX has one, else a root move with the legs tucked.
- **Hug:** `kneel` 23_03 is fine for the mom. Her arms rest ON the kid's back (no arm through the overalls). The kid's arms go around her neck only if a clip exists; otherwise his arms hang/hold her sides.
- **Croc procedural spine/tail sway:** OK (an animal, not a human). Keep it smooth, with no jitter spikes.
