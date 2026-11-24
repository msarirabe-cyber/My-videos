# BE MEAN FOR NO REASON - 2D anime-style animation (~47 s) - instructions for Claude Code

The owner made "Be kind for no reason" (2D). This is its **exact opposite**: the SAME 13 scenes, SAME shots, SAME camera angles, SAME timing, SAME characters, SAME look - but in every scene the hero does the mean thing instead of the kind thing. Pure cartoon slapstick: nobody is ever shown hurt; cut away before every landing.

**Read `UPDATES.md` and `CLAUDE.md` first** for workflow (stills -> STOP for OK; then preview and frame check are sent and you keep going; split the final render as UPDATES.md says), hands, nothing floats / nothing goes through anything, no shaking, clean clothes, no motion blur, no random colours, no gore. **CLAUDE.md's 3D-specific rules (Blender, mocap, real 3D models) do NOT apply - this is a 2D video.**

## REFERENCE (the owner's own video)
- `../kind_exact_short/reference_144p.mp4` = the original "Be kind" video (only 144p - the owner lost the file).
- `stills/sceneNN_0/1/2.png` = 3 frames (start / middle / end) of each of the 13 original scenes, upscaled. **Match every shot to these: same composition, camera angle, characters, colours, background.**
- The original has black bars and the title on screen; ignore those in the stills, and build the new frame full-screen 9:16.
- If the 144p reference is too blurry to rebuild something, say so at the stills checkpoint and ask the owner for a higher-quality download.

## LOOK - 2D anime style, as close to the original as possible
- Clean 2D anime/cartoon look like the original: soft painterly city backgrounds (NYC-style streets, brick, fire escapes, brownstones, storefronts with awnings), warm daylight colours, night only in scene 7, dusk/golden light in scene 13.
- Build it as **2D cut-out animation**: painted background layers + character layers with separate parts (head, torso, arms, forearms, hands, legs, coat) animated with smooth eased keyframes (Python + Pillow/Cairo/Skia/SVG, or Blender's 2D Grease Pencil if you prefer). Characters must look drawn, not boxy - proper outlines, shading, folds.
- Re-draw characters and backgrounds to match the stills (you may trace/redraw from the owner's own frames - it's their video). Keep every character's design consistent across all shots.
- Movement natural and smooth, joints bend the right way, no shaking, hands grip what they hold.
- 9:16, 1080x1920, 30 fps.

## THE HERO (every scene)
Tall thin man, spiky black hair, long black coat (open, to the knees), white shirt, thin black tie, dark trousers and shoes. ALWAYS holds a coffee cup in one hand and a closed black umbrella in the other. Calm, sly little smile. He never stops walking (except scene 13), does every mean thing casually with the umbrella, and sips his coffee now and then.

## ON SCREEN TEXT
- Title **"Be mean for no reason"** - white bold, centered near the top, the whole video (same style/place as the original's title). No other text.

## SOUND
No voice, **no music** (the owner adds music). Sound effects for every action: footsteps, sips, umbrella swish, manhole scrape + a cartoon falling whistle + distant splash, fountain splash, taxi pulling away, sheet flap, dog barks + leash jingle, crash into the pile, trash-can clang, wood creak + awning "boing", pop of the basketball, cups clattering, velvet rope clip, crowd murmur. Export: full video with SFX, and an SFX-only WAV.

## THE 13 SCENES (same times as the original; same shot as the matching stills)
1. **0.0-4.1 Manhole** (stills scene01): behind the hero on the sidewalk by the bakery window. He hooks the manhole cover with his umbrella and slides it OPEN. The woman in the beige coat and red scarf, staring at her phone, steps into the hole and drops out of sight (cut before she lands) - her phone pops back up out of the hole. He keeps walking.
2. **4.1-8.1 Fountain** (scene02): he passes in the foreground and flicks the little girl's toy INTO the fountain with his umbrella tip; big splash soaks the girl, who stands dripping, mouth open.
3. **8.1-11.4 Taxi** (scene03): the businessman (grey suit, red tie, briefcase) rushes for the yellow taxi; the hero hooks his ankle with the umbrella handle; he sits down on the curb stunned as the taxi drives off without him.
4. **11.4-14.9 Tourists** (scene04): foggy street; hero sips coffee in the close foreground and points his umbrella down a dead-end alley; the two tourists with the huge map nod and walk confidently into the alley and bump into the brick wall at the end.
5. **15.0-18.0 Sheet** (scene05, looking straight up between brick buildings): the umbrella tip pokes up and knocks a white sheet off the clothesline; it falls toward the lens and lands over a man walking below, who staggers around like a ghost.
6. **18.0-22.0 Dog walker** (scene06, brownstone steps): one tug of a leash with the umbrella and the six dogs run in circles, wrapping the dog walker up even tighter like a mummy; the hero walks toward the camera sipping.
7. **22.0-26.0 Night window** (scene07, green awning): the couple looks in the window; the big man in the dark coat runs along the sidewalk; the hero, standing calmly at the left, steers him with the umbrella straight into the couple - all three end up in a cartoon pile (nobody hurt).
8. **26.0-28.4 Breakdancer** (scene08, iron fence): the hero's umbrella nudges the spinning breakdancer's legs; he spins off the cardboard head-first into a trash can, legs sticking out.
9. **28.4-31.5 Stilts** (scene09, worm's-eye view up between skyscrapers): the hero taps one tall wooden pole; the poles wobble and the man on top tips out of frame (cut away) - a moment later he bounces back into view on a stretchy shop awning, unhurt and shocked.
10. **31.5-34.4 Pizza** (scene10, ground level by the fire hydrant and green subway railing): a hand reaches for the pizza slice; just before it grabs it, the umbrella tip flips the slice cheese-down onto the pavement; the hero's shoes walk on.
11. **34.4-38.4 Basketball** (scene11, fenced court, players in white): the ball flies over the fence; the hero pops it with his umbrella tip; it goes flat and drops; the players freeze and stare; he sips and walks on.
12. **38.4-42.6 Heavy man** (scene12, red awning + fruit stand): the hero hooks a crate away with the umbrella; the heavy man in the brown suit stumbles and the tall stack of cups rains down on him until he's buried up to his eyes.
13. **42.6-46.5(+0.8) Red carpet - twist** (scene13): the hero walks up the red carpet smiling; the bouncer (black suit, sunglasses) crosses his arms and BLOCKS him. The bouncer then lifts the rope for the soaking-wet little girl from scene 2, who walks in. The hero turns away and steps backward into an open manhole, dropping out of sight - his coffee cup lands upright on the carpet. Hold on the cup with a slow push-in to the end.

## CAMERA
Copy the original's camera for each scene (mostly staged framings with a slow creep; the three surprise angles in scenes 5, 9, 10). Hard cuts between scenes, like the original. Never fully still.

## CHECKS
Stills checkpoint: one still per scene next to the matching original still. Then preview (send, keep going), frame-by-frame check (send, keep going), final. Commit after every stage.
