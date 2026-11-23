# I DISAPPEARED - 3D remake (You're Better, motivational, 108 s) - instructions for Claude Code

**READ CLAUDE.md IN THE REPO ROOT FIRST AND FOLLOW EVERY RULE**, except the OVERRIDES below. Workflow + checkpoints (stills -> STOP, 6 s preview -> STOP, frame-by-frame check -> final), real models only (no boxy stand-ins), mocap for ALL body movement (section 11), human body reference (section 10), hands (section 4), nothing floats / nothing clips (section 5), no motion blur, no random colours, never repeat a camera move back-to-back.

This is the owner's OWN video, first made in 2D. `reference_1080p.mp4` in this folder is the finished 2D version. **Remake it scene-for-scene in realistic 3D:** same story, same scenes in the same order, same timings, same on-screen lines at the same moments, same mood and colour of each scene. Make contact sheets of the reference (every 0.5 s) before you start and keep comparing.

## OVERRIDES (this overrides CLAUDE.md)
1. **There is no voice.** The story is told by the on-screen lines, exactly like the reference: same words, same timing, same calm white serif style, each line placed in its own spot near the character (left/right/top/bottom as in the reference), fading in and out softly. These lines replace subtitles. Big lines ("Depressed.", "ALONE.", "I DISAPPEARED.", "THE REAL ME.") are larger and bolder, as in the reference.
2. Keep the opening "VIEWER DISCRETION ADVISED" card (0-4 s) exactly as in the reference (red title, white text, black background).
3. Keep the small countdown timer at the top centre exactly as in the reference (counts down, turns red near the end, gone after it hits 0:00 at the "I DISAPPEARED" card).
4. Keep the club's neon sign "THE LAST EXIT" (flickering red neon) - it's part of the story.
5. **Sound:** use `original_soundtrack.mp3` (the reference's own music and sound, 108 s) as the soundtrack, in sync - it is already timed to the scenes. Add 3D sound effects only where they help (rain, footsteps, door, alarm beep, sheets). Also export a version with SFX only (no soundtrack).
6. **Camera: NOT slow.** Follow CLAUDE.md sections 6 + 13: brisk, always moving, always focused on what the current line is about (his face, his phone, the alarm, his feet running...). A new framing about every 2 seconds (a sad story, so ~2 s, not 1.2), joined by smooth fast travel moves (12-18 frames), push-ins and pull-backs alternating, never the same move twice in a row. Inside each framing the camera keeps a clear purposeful move (push, pull, slide, orbit, crane). Brisk but smooth and clear - never frantic, never shaky. Hold up to 3-4 s only on the big lines ("Depressed.", "ALONE.", "I DISAPPEARED.", "THE REAL ME."), still creeping. Write a shot list (CLAUDE.md 13.6) naming the FOCUS of every framing before rendering.
7. **Format: vertical 9:16, 1080x1920** (CLAUDE.md). Keep each reference composition centred on the character and extend the scene above and below.

## THE CHARACTER (only one main person)
- A young man, about 20, slim, messy dark hair. Scenes 1-6: plain blue t-shirt and jeans. From the mirror scene on: black hoodie, jeans.
- Model: `assets/characters/cool_man/` restyled (hair, clothes). Same face all video.
- Faces: sad/ashamed, eyes down, shoulders slumped in the first half; calm and determined in the second half. In the final mirror scene his face is in the hood's shadow (as in the reference).
- Party dancers: 3-4 `assets/characters/mr_man_walking/` copies + `assets/characters/dancer_girl/` re-clothed, dancing in the dark behind him (each with its own mocap dance clip and speed), never in focus.

## SETS (from `assets/` - see assets/ASSETS.md)
- Club exterior + interior ("The Last Exit"): `assets/buildings/barranco_bar/` (+ `building_interior_effect` for the outside if it fits). Dark, red/purple party lights, a mirror ball, laser beams.
- Rainy road home + streetlight: `assets/buildings/old_apartment_building/` along the street; streetlight and road built in code (realistic).
- Bedroom: `assets/buildings/modern_apartment_interior/` (dark at night, grey morning light).
- Mirror scenes: `assets/buildings/bathroom_interior/` (cold grey light in scene 6, warm golden light in scene 12).
- Dawn city run in the rain: `assets/buildings/manhattan/` skyline behind, he runs along a rooftop/sidewalk.
- Night fence + streetlight in the rain: chain-link fence and lamp built in code (realistic).
Props built in code (must look real): phone with screen glow, alarm clock showing 6:00 (red digits as in the reference), hoodie, bed sheets, rain.

## SCENES (times from the reference - match them exactly)
1. **0.0-4.0** Black "VIEWER DISCRETION ADVISED" card.
2. **4.0-9.5** Night. Outside the club, red neon "THE LAST EXIT" flickering, moon. Fast push toward the window: he stands alone inside. Lines: "Thursday night —", "a party."
3. **9.5-24.5** Inside the party: he stands still in the middle, sad, while dancers move in the dark behind him, lasers and a mirror ball. Brisk framings: dancers -> his face -> his hands -> his eyes, a new one about every 2 s. Lines: "I wanted to be noticed.", "But I felt", "I wasn't enough.", "I was weak.", "I was ashamed", "of myself.", "Depressed."
4. **24.5-29.5** Rain at night. He walks home alone along an empty road under a single streetlight. Line: "I went home."
5. **29.5-40.0** Dark bedroom. He lies in bed on his side staring at his phone, its glow on his face (the "bad habit" = scrolling his phone late at night - nothing else is shown). Lines: "And…", "I did a bad habit", "before bed."
6. **40.0-42.5** Grey morning. He wakes up and sits up heavily. Line: "I woke up,"
7. **42.5-60.5** Bathroom mirror, cold grey light. He stands looking at his reflection, ashamed. At ~59.5 he slowly pulls his hood up. Lines: "and I felt terrible,", "ashamed,", "ALONE.", "I thought to myself…", "I cannot go on.", "So…"
8. **60.5-64.0** Black card: "So…" then "I DISAPPEARED." (the timer hits 0:00 here).
9. **64.0-73.0** The alarm clock shows 6:00; he gets straight out of bed, out the door, and runs through the city at dawn in the rain, skyline behind. Lines: "I disappeared", "from my bed", "at 6 AM."
10. **73.0-82.0** Night, rain. Instead of being at a party, he stands under a streetlight by a fence, hood up, breathing hard after his run, then keeps going. Lines: "I disappeared", "from those parties", "late at night."
11. **82.0-90.0** Bedroom at night. He sits on the edge of the bed, puts the phone down on the nightstand screen-down, lies down and falls asleep peacefully. Lines: "I disappeared", "from my phone", "before bed."
12. **90.0-108.0** Bathroom mirror again, now in WARM GOLDEN light. He stands tall in his hoodie, face in shadow, calm and strong. Brisk moves around him, ending on a push-in that keeps moving until the last frame. Lines: "Where did I go,", "you ask?", "I went to myself.", "'Cause I don't know", "who the other guy was,", "but THIS is me.", "THE REAL ME."

## CREDITS.md
Every model's credit line from assets/ASSETS.md with "Modified: ..." notes, and the CMU mocap line.

## CHECKS
CLAUDE.md section 8 frame-by-frame check. Phone gripped in his fingers on every frame he holds it; he lies ON the bed, not inside it; feet planted while standing; no sliding on the run. Also compare every scene side by side with the reference. Report fixes and render times. Commit after every stage.
