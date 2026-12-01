# Skyscraper Pull-ups (idiot video, Slimey Films) - instructions for Claude Code

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE**, except the overrides below. `PLAN.txt` is the shot list - follow it exactly.
Stills -> STOP for OK; then preview, frame check and final render as UPDATES.md says (send and keep going). Real models only (no boxy stand-ins), mocap for ALL body movement, hands grip what they hold, nothing floats / nothing clips, no motion blur, no random colours, no shaking.

## OVERRIDES FOR THIS VIDEO (owner's request - these override CLAUDE.md / UPDATES.md)
1. **A death is shown** in shot 2 only: he falls off the button onto his back on the street and lies still. At the end (shots 7-9) he is still in the air when the video ends. Keep it clean: NO blood, NO injuries, eyes closed.
5. **Fall look:** copy the camera of `reference/fall_reference.mp4` - its first 4 s for the fall (shot 1, repeated as the same fall in shots 7-8) - IGNORE the reference's ending (contact sheets in `reference/`). Reference only: do not copy its character, logo or tree.
2. **Button gag:** a quick CLOTHED hump on the giant red button, about 0.7 s, no nudity.
3. **Two quick dissolves (3-7 frames)** into and out of the flashback (shots 3 and 4). Everything else is one continuous camera.
4. **NO text on screen at all** (no IDIOT pop-up) - except the word SUBSCRIBE on the red button. **NO subtitles** - the owner adds them.

## AUDIO
- Voice: `skyscraper_voice.mp3` (16.27 s). Time every shot with Whisper word timings. Voice always loudest.
- **NO MUSIC.** SFX: wind at the top, fingers scraping the ledge, a whoosh while falling, a big button CLICK, a soft thud when he falls off the button, camera shutter clicks + flash pops in the flashback, phone record beep, grunts on the pull-ups.
- Export: full video, voice-only WAV, SFX-only WAV.

## CHARACTER - ONLY THE TEEN BOY, AGED UP (owner's choice: he has a face rig)
- `assets/characters/teen_boy/source/protagonist.fbx`, aged up to a normal adult man (about 1.78 m, adult face and body proportions). Plain t-shirt, jeans, sneakers.
- He has a full ARKit-style face rig (jawOpen, mouthSmile, eyeBlink, eyeWide, eyeSquint, brows...). USE IT: straining face with gritted teeth at the ledge (shots 1, 6, 7), big confident smile while posing (shot 3), focused face on the pull-ups (shots 4-5), eyes closed and face relaxed when he lies dead (shot 2). Blinks every 2-6 s when alive. Smooth transitions, no snaps.
- No other people anywhere. Do NOT use Cool Man, mr_man_walking or The Fool.

## SETS / PROPS
- Skyscraper: `assets/buildings/skyscraper/Skyscraper.obj` (+ textures) - his building.
- **City background and other buildings: `assets/buildings/nyc_manhattan/scene.gltf` (CC BY 4.0, truekit).** Place his skyscraper inside this Manhattan model so the surrounding buildings and skyline are the real Manhattan model - do NOT use copies of the skyscraper as the other buildings. The street below and the skyline must read clearly as a big city 1,000 ft down. Bright daylight.
- Giant red YouTube SUBSCRIBE button (owner's request - overrides the no-text / no-logo rules for this one prop): built in code as a real 3D button, a glossy red rounded-rectangle pill (YouTube red #FF0000) with the white bold word "SUBSCRIBE" on top, exactly like the classic red YouTube subscribe button, about 2.5 m wide and 1.2 m tall, STANDING UPRIGHT on a sturdy base on the street at the foot of the building, facing the camera, its face at his hip height. When he hits it, it clicks down and turns grey like a pressed (subscribed) button.
- Premiere backdrop: built in code, a plain patterned backdrop wall (no brands, no words) with a short carpet. No other people.
- Phone on a small tripod: built in code, realistic, no logos.

## MOCAP
- ALL body movement from `mocap/clips.csv` via `mocap/mocap.py`. Fall/lying: `fall_banana_slip`, `lay_down` (+ `mocap.fix_floor`).
- clips.csv has NO pull-up, NO hanging-from-a-ledge and NO posing clip. Search the CMU set (github.com/una-dinosauria/cmu-mocap) for hang / pull-up / pose clips, add them with `mocap/tools_downsample.py` and list them in clips.csv. If you cannot find a fitting clip, STOP at the stills checkpoint and tell me.
- Button gag (0.7 s): CMU has no humping motion. He is STANDING facing the upright button: build it from a short standing hip-thrust section of a CMU dance clip. Keep it clothed and about 0.7 s.
- Hands grip the ledge with fingers wrapped over the edge (never inside it). Run `mocap.check` and all scans in CLAUDE.md section 8 / UPDATES.md on every frame. QA_REPORT.md required.

## STAGES
1. Stills: Cool Man, the skyscraper top and street, the red button, the premiere backdrop, the phone on tripod. List which file each came from. STOP and wait for OK.
2. Preview: first 6 s at 540x960 with sound. Send it and keep going.
3. Frame-by-frame check, fix, QA_REPORT.md.
4. Final: 720x1280 then upscale to 1080x1920. Render 0-17.00 s. Save to outputs/. Independent review in a fresh session, then report.
Commit after every stage. Use the cheapest model that can do the job.
