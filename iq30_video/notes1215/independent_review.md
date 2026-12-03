# Independent review - iq30 scenes 12-15 (finals)

Reviewer: a fresh session that did not make these scenes. Date: 2026-12-03.
What I checked: every contact sheet in `review1215/` (s12 01-17, s13 01-17, s14 01-14, s15 01-22), the close-ups, about 60 extra full-size frames pulled from the final mp4s, and ffprobe/audio checks. I also ran a frame-difference scan to find moments where the camera stands still, and a luminance-jump scan to find colour flashes. I did not re-run the bone/mesh QA scripts. Where I mention their results, they come from the workers' `sNN_qa.md`.

## Technical / audio (all four)

| Scene | Video | Audio | Duration | Voice file ends (last >-45 dB) | Gap to end |
|---|---|---|---|---|---|
| 12 | 1920x1080, 24 fps, 504 fr | AAC present | 21.00 s | ~19.97 s | ~1.0 s OK |
| 13 | 1920x1080, 24 fps, 492 fr | AAC present | 20.50 s | ~19.43 s | ~1.1 s OK |
| 14 | 1920x1080, 24 fps, 409 fr | AAC present | 17.04 s | ~15.95 s | ~1.1 s OK |
| 15 | 1920x1080, 24 fps, 656 fr | AAC present | 27.33 s | ~26.29 s | ~1.0 s OK |

These gaps assume the voice starts at 0.0 s in the mix (the music bed hides the tail, so the gap can't be measured in the final mix directly).
- No motion blur seen. No random colour flashes. The big luminance jumps are all at hard cuts or are the planned lights-out and sunset beats.
- I found no on-screen subtitles or captions. The scene 14 phrase is not written anywhere.

## Cross-scene problem (affects 12, 13, 14, 15)

- **BLOCKER - visible text and flag artwork on the street-kit shop posters.** The street set's shop windows have posters with a national-flag design (yellow/blue/red bands with an emblem), plus white strips with letter-like marks and shop header boards with lettering. These are clearly readable as "text + flag" at 1080p. Where they show:
  - s12: shot 3 f253-298, shot 5 f392-504 (big and central behind the kiosk)
  - s13: shot 2 f158-200 (right-hand shops)
  - s14: shot 3 f187-264, shot 4a f289-334 (big, right of frame next to the handshake), shot 4b shelter ad panel f337-409
  - s15: shot 3a f140-174, shot 4 f227-302, shot 5 f303-408
  - The owner's rule is NO text at all (signs and posters count).
  - **Fix:** in the street kit, replace the poster/sign textures with plain colour or abstract blank images and re-render the affected shots. This one texture swap fixes all four scenes.

---

## Scene 12 "4 PM - animals" - **NOT READY** (only because of the poster text; everything else is minor or should-fix)

1. **Blocker - posters with flag art and letters** behind the kiosk and along the street (f253-298, f392-504). Fix: the texture swap above.
2. **Should-fix - camera and raccoon fully frozen for 0.6 s at f323-337.** The frame difference is 0.04, which is essentially identical frames. This happens at the trash-can lid. Fix: keep the side-track moving through the lid beat, and give the raccoon a held-lid idle (breathing, head turn).
3. **Should-fix - shot 4 is not "side tracking in profile".**
   - During all three key actions the raccoon is seen from BEHIND: the lid (f320-343), the fridge (f355-366) and the back door (f379-391).
   - With its back to us, the lid seems to hover at its paw, and the door opening is hard to read.
   - Fix: turn the raccoon or the path so each action is seen side-on, matching the plan.
4. **Should-fix - shot 5 is missing the raccoon cashier.** The plan and s12_shots.md say the raccoon sits behind the kiosk counter. The counter is empty at f394, f425, f470 and f503. Fix: place the raccoon behind the counter, visible in the opening framing.
5. **Should-fix - shot 2a: the dog's ear blocks the middle of the frame (f85-121).**
   - The right third to half of the frame is a furry blur for most of the gnawing beat.
   - The remote is small, and the tooth marks or "corn cob" gnaw don't read. The pose looks like drinking from a cup.
   - Fix: move the over-shoulder camera so the ear only frames the edge, and push closer on the remote at the hold-up (f130-142).
6. **Minor - shot 2b: the owner at the toaster is tiny in the background** (f145-238), so "remote into the toaster" is barely readable. The dog's deadpan turn does read.
7. **Minor - shot 5: the dog "like a boss" and the crows on the wire are small.** The crows only show on the last ~20 frames. It still reads as a wide shot.
8. **Minor - shot 1: the crows on the ledge read as flat grey blobs** (f7-79). Their head turn at ~1.6 s is hard to see. There is also a stray orange object at the right frame edge (f61-79).

## Scene 13 "6 PM - the lights go out" - **NOT READY**

1. **Blocker - poster/flag text** in the street shot (f158-200). Fix: the texture swap.
2. **Should-fix - shot 1d (f88-157): "close on the operator's face as he stares at the panel" is not delivered.**
   - He faces away from the panel the whole time.
   - From f121-150 his raised forearm covers his face. At f129 and f146 the hand sits like a block on top of his head, and the face is hidden or squashed behind the arm.
   - Fix: turn him toward the panel so his face is visible (3/4 view). Use the scratch clip with the hand behind the head, not over the face.
3. **Should-fix - shot 5 sunset: the camera is nearly still for long stretches.**
   - The scan shows near-zero motion at f373-396 and f468-492. From f373-450 the framing barely changes.
   - The plan asks for "slow rise ... still moving on the last frame", and the rule is that the camera never stops.
   - Fix: give it a steady visible rise (5-10% framing change per second) right to f492.
4. **Should-fix - shot 3 skyline (f232-269): no lit windows switch off.**
   - The Manhattan mesh reads as a jumbled, ruined lump that slowly dims as a whole. The "sweep of windows going dark" can't be seen.
   - Fix: add emissive window cards that go off in a visible left-to-right sweep. Consider a lower, closer angle so it reads as a skyline.
5. **Should-fix - shot 2 (f158-231): the windows on the right building all go dark together** (around f196-201) instead of one by one. The lamps also don't clearly die far-to-near. Fix: stagger each window and lamp off-time along the street with a small flicker.
6. **Should-fix - shot 4 ending (f361-372): man 2's face is pressed against man 1's head.**
   - From this camera, man 2's cheek sits on man 1's hair. It reads as nuzzling or intersecting.
   - Man 2's magnifier is not readable anywhere in the shot.
   - Fix: move man 2 further aside or move the camera so they separate, and show the magnifier in his hand in front of the switch.
7. **Should-fix - shot 4: "man 3 plugs a lamp into bread" doesn't read.** At f280 his open hand hangs near a thin cord and the bread is barely in frame. Fix: frame the plug-into-loaf action for ~0.5 s with the plug held in his fingers.
8. **Minor - shot 4 composition f301-372:** a big blank wall fills half the frame, and man 1 is seen only from behind. The ~14.1 s "macro on the finger" is a medium shot. The finger does touch the switch correctly (close-up f345).
9. **Minor - the power-plant room is a plain saturated green box** (1a, 1d). It looks like a chroma-key room with no power-plant cues. It matched the approved still, but it reads poorly.
10. **Minor - shot 1b rod grip** (close-up f45): the rod line passes beside the right fist rather than through it.
11. **Checked for the negative-scale vertex-snap bug: none found in scene 13.**

## Scene 14 "night" - **NOT READY**

1. **Blocker - poster/flag text and letter strips** in shots 3, 4a and 4b. 4a is the worst: a big flag poster right next to the handshake (f289-334). Fix: the texture swap.
2. **Blocker - shot 2: the nonsense-phrase lip-sync can't be seen.**
   - During the phrase (5.50-7.46 s = f133-179), the red speaker faces away from the camera. Only the back of his head and his ear are visible (checked f136-166).
   - The blue partner is a small 3/4 face.
   - The pair also don't read as facing each other.
   - This is the core beat of the shot, which only works through mouths moving.
   - Fix: angle the dolly so both talking faces are visible during f133-179, and push in on them.
3. **Should-fix - possible stray polygon in shot 4b (f337-409).** A large light translucent plane with a hard diagonal edge cuts across the top-left of the frame over the shelter/shop front. A similar diagonal shows above the shelter in 4a (f279). Scene 14 did NOT get the negative-scale wobble fix, and this looks like that bug. Fix: apply the s15lib abs-scale wobble patch to scene 14 and re-render 4a/4b, then compare.
4. **Should-fix - shot 1a dive-in (f19-55):** the camera dives into giant flat texture squares. For about 1.5 s the screen is an abstract green/grey mosaic, with no clouds and no readable planet. Fix: stop the dive while the curved planet still reads, add a cloud layer to pass through, or cut to the street sooner.
5. **Should-fix - shot 4a: no "arguing" beat.** For f265-290 the two men stand facing each other with their arms down. Fix: add an argue/gesture mocap clip for the first ~1 s before the handshake.
6. **Should-fix - shot 4a handshake (close-up f310) reads as two fists bumping,** not palm-to-palm with the fingers wrapped (UPDATES 2026-11-29 handshake rule). Fix: run the auto-grip with the other hand as the object.
7. **Should-fix - shot 4a hand-on-shoulder:** the black-jacket man's arm sticks out dead straight and horizontal to reach a friend standing about an arm's length away (f283-334). It looks like a mannequin. Fix: move him closer so the elbow bends naturally.
8. **Should-fix - night look:** the plan asks for blue moonlight plus warm glow-stick/candle light with rim light. The renders are flat grey-blue. The only coloured light is one green glow on the grass, and there is no warm light or visible rim. Fix: add warm point lights (candles/glow sticks) near the faces and a rim light.
9. **Minor - shot 4b "happy faces":** two of the three faces look off to the side (green and red, f337-409). Only the purple one shows the soft smile and closed eyes.
10. **Minor - the toe-fungus salad reads as a small white bowl of peas.** It is not the frilly toenail chunks from the stills.
11. **Minor - from the QA file: one foot sinks just over 1 cm at f96, and the bite floats 4-5 mm off the fingers at f108-109.**

## Scene 15 "the next morning" - **NOT READY**

1. **Blocker - poster/flag text** in 3a, 4 and 5 (f140-174, f227-302, f303-408). Fix: the texture swap.
2. **Blocker - the QA scans still fail and aren't fixed** (`s15_qa.md`). UPDATES 2026-11-29 says a video with a failed scan is not done.
   - Shake: 71 failures, mostly the 1b get-up at f42-71, where the jerkiness is visible on the sheets.
   - Grip gaps: 88 frames, with 7a up to 9 cm at f484-487 and 7b at 3-8 mm.
   - Intersections: 164, including the waker 24 cm into the duvet and "You" 2.6 cm into the toilet rim.
   - Feet: 4.
   - Fix: smooth or replace the get-up clip, re-fit the brush to the fist on every frame, and re-run the scans until they pass.
3. **Should-fix - heavy speckle noise in every interior shot.** It shows in the bedroom (f39-139) and the bathroom (f476-656). Black/white salt-and-pepper dots crawl over the walls, the bed, the face and the jacket (clear at f70, f108, f135 and f612), and they change every frame. This is far stronger than the PS1 dither in other scenes and reads as render noise. Fix: raise the samples or denoise, or match the dither strength used in scenes 12-14.
4. **Should-fix - black ribbon shapes stick out of the waker's head (f67-110).** At close range the plant on the shelf behind him renders as black curved strips that seem to grow from his ear or head. Fix: move the plant or the camera.
5. **Should-fix - the "eyes open clear and sharp" beat is not readable.**
   - In 1b and 2 the face is in profile or 3/4 at f67-110.
   - In the close at f131-139 the face is badly deformed: the cheek and mouth are smeared and the nose is flattened by the vertex snap at extreme close range.
   - Fix: frame the eye-opening at ~3.55 s from the front at medium-close, and avoid the extreme close that breaks the face.
6. **Should-fix - the bedroom reads as outdoors.** Behind the bed are an exterior brick facade, a fire escape and an AC unit (f39-139), so it looks like a bed on a balcony. Fix: dress the walls or tighten the framing.
7. **Should-fix - shot 4 bowls/disgust (f227-302).**
   - The bowls are small white dishes, and the toe fungus can't be identified.
   - "Every table" doesn't read: there are a few bowls on tall bar tables.
   - The "disgust" is the blue diner leaning back with her hands on her hips, which reads as a pose, not a nose-wrinkle recoil.
   - Fix: bigger, clearly frilly fungus in the bowls, closer framing, and a head-pull-back reaction on a visible face.
8. **Should-fix - shot 6 (f440-453): the camera passes over a blank awning and wall for ~0.6 s** with nothing to focus on, before finding the window. "You" in the window (f457-475) is small, and the grin and toothbrush don't read. Fix: shorten the blank pass and land closer on him by ~19.2 s.
9. **Should-fix - 7a (f511-559): the brushing is seen from the side and behind.** The brush is hidden behind his hand, so "dips into the paste and brushes happily" only half reads. The dip itself (f484-505) does read: the brush goes into the toilet and the brown blob is visible.
10. **Should-fix - 7b (f560-656): the final grin is not "straight into the lens".**
    - He looks off camera-left the whole time.
    - Little or no brown foam is visible, so the payoff of "that brown paste" is lost.
    - The two big pure-white stepped polygons behind his head (f560-656, also visible in 7a) look like blown-out or stray geometry.
    - Fix: turn his head to the lens by ~25.5 s (f612), add brown foam at the mouth and brush, and check or tone down those white shapes.
11. **Minor - shot 1a dawn (f1-38):** a purple street with a barely visible light change. The night-to-dawn story beat is weak, with no sun or warm light coming up.
12. **Minor - 7a: his head leans into the raised toilet lid during the dip** (f493-505).

---

## Verdict summary

| Scene | Verdict |
|---|---|
| 12 | NOT READY (blocker = poster text; the rest is should-fix/minor) |
| 13 | NOT READY |
| 14 | NOT READY |
| 15 | NOT READY |

If the poster texture swap were the only change, scene 12 would become READY WITH MINOR ISSUES. Scenes 13, 14 and 15 each also need re-work of specific shots, as listed above.
