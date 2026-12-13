# Text to add to the zackd-short skill (not applied yet)

## 0. New first rule for section 2 ("The steps"), above step 1:

**Physical plausibility + lighting pass before the owner sees ANYTHING.** Before every send (stills, preview, contact sheets, final), run the pass below (B, "Physical plausibility and lighting"). Nothing is shown to the owner while "Physical plausibility" or "Lighting: main subjects clear" fails in ZACKD_COMPARE.md. The owner should never be the one who spots a fist punching air or a kid floating in a croc's mouth.

## A. In section 2 ("The steps"), change step 5 to:

5. **Frame-by-frame check plus scans** (section 8), including the **Zack D comparison scan** on the preview. Commit and push ZACKD_COMPARE.md and RESEARCH_NEEDED.md as soon as they exist. Fix everything, send the contact sheets, the comparison table and the fix list, and keep going.

And step 6: run the Zack D comparison scan again on the final render. The final is not sent unless ZACKD_COMPARE.md says **Overall: PASS**.

## B. In section 8 ("Checks"), add after the contact-sheets bullet:

- **Zack D comparison scan** (`style/zackd_compare/`, how-to in its README.md). It compares our frames with real Zack D Films stills and fails anything that isn't as good:
  - Categories: opening, lighting, lighting: main subjects clear, physical plausibility, materials and skin, faces and expressions, hands and holding, pressure and contact, stance and balance, physics, common sense (real-world motion: would it happen exactly like this in real life?), body pose and motion, camera/framing/focus, composition, no motion blur, nothing passing through anything, water, animals.
  - Steps:
    1. Write `<video>_short/zackd_tags.json` from ACTIONS.md: which frames show hands holding, pressure, water, animals, and every emotional beat with `"emotion"`.
    2. `scan.py prepare` (on the PNG frames or the mp4).
    3. Look at every sheet yourself and fill `verdicts.json`. Leaving one blank counts as NOT CHECKED, and that blocks the video.
    4. `blender_physics.py` on the .blend: stance, pressure, holding, physics, intersections, the motion-blur switch, expression strength, physical plausibility, and the subject silhouettes for the lighting check.
    5. `style/compare_reference.py` into camera.txt.
    6. `scan.py report`.
  - **Physical plausibility and lighting (owner's rule: catch anything that looks weird, random or wrong before the owner does).** `blender_physics.py` measures it in the .blend and every PLAUSIBILITY sheet (2 frames a second) gets two questions: "what here looks wrong or random?" and "does every body look like a real person or animal?". It fails:
    - a fist or gripping hand held out, or punching, at nothing (no target within 8 cm)
    - anything held or carried (objects, kids, animals) that isn't clamped from both sides or carried from below by what holds it: no floating, hovering or gaps (the kid between the open croc jaws)
    - a held or limp body that stays stiff and level instead of hanging, sagging and swinging with gravity; anything hanging in mid-air touching nothing
    - feet or body floating above the ground, or crouching or sitting on thin air (Jake's burp crouch and the crouched gorilla in the gorilla Short)
    - a stiff straight body tipped over like a plank; feet bent at odd angles: standing on the heel with the front of the foot up, on tiptoe, rolled onto the edge (Jake's wave in the gorilla Short)
    - one character passing into another (teeth through a body), knees bending backwards
    - a reach or pose aimed at nothing in the scene (warning, judged on the sheet)
    - lighting that doesn't make the main subjects clear: each character's silhouette is measured against its surroundings (separation, background detail) and the whole frame for haze (colour strength, black level), against the Zack D stills. The croc stills (hazy, the dark croc lost on the sand) fail this.
  - **Expressions on high (owner's rule):** every emotional beat must read as strongly as Zack D's peaks. The main face keys must reach at least 0.8 (fear: browInnerUp, eyeWide and jawOpen). A half-strength face fails.
  - **Automatic YouTube research:** when a category fails, `report` writes `RESEARCH_NEEDED.md` with the failed frames, the problem and YouTube searches. Push it at once. The main chat finds it (`research_watch.py`) and a research session pushes `YT_RESEARCH_<video>.md` to the same branch. Meanwhile, keep fixing what you can and `git pull` at every stage. Apply the research when it lands, re-render, and re-run the scan.
  - Do not open YouTube or vidIQ from the Code session.
  - Put the ZACKD_COMPARE.md table in QA_REPORT.md.

## C. In section 8's QA_REPORT.md bullet, add:

"... the Zack D comparison table (category / result / failed frames) and which YouTube research was applied ..."
