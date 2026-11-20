# Be Kind for No Reason - You're Better channel - instructions for Claude Code

**READ CLAUDE.md IN THE REPO ROOT FIRST AND FOLLOW ITS RULES** (workflow and both checkpoints, characters and licenses, section 10 human body, section 11 mocap for ALL body movement, hands, nothing floats, nothing goes through anything, no motion blur, frame-by-frame check). This file says WHAT happens, and it has a few clearly marked overrides.

A 46-second vertical (1080x1920) 3D animated Short with NO voiceover - music and sound effects only. A mail carrier walks his route and fixes one small problem for a stranger in every scene, without ever stopping. In the last scene, everyone he helped helps him.

## THIS OVERRIDES CLAUDE.md (for this video only)
- **Camera (replaces sections 6 and 13 pacing):** this video is staged like a stage play. Each gag is ONE wide, side-on shot lasting 3.5-4 seconds, so the whole gag reads at once. The camera is not locked dead - it drifts very slowly (a gentle slide or creep, about 3-5% of the frame per second) - but it does NOT fly around. Scenes are joined by HARD CUTS. Use exactly three surprise angles, marked below (a top-down, a straight-up, and a ground-level shot).
- **Text (replaces the subtitles-only rule):** there are no subtitles because there is no voice. The ONLY text is the title "Be kind for no reason" in white bold with a black outline at the top of the frame for the whole video. No other text anywhere.
- **Look:** a clean, friendly, slightly stylized city in soft morning daylight: pale walls and sidewalks, soft shadows, ONE bright accent color per scene (named below). The hero's dark blue uniform must stand out against every background.

## THE STAGING RULES (the heart of this video)
1. **He never stops walking.** One steady walking pace (about 2 steps per second) through every scene, entering from the LEFT edge and exiting the RIGHT edge. He helps mid-stride, with one hand, a foot, a shoulder, or his bag - the other hand always holds his thermos.
2. **He barely looks.** A small glance at most. Calm face, mouth closed. He sips from the thermos right after a fix (not every time - 3 times in the video).
3. **He never waits for thanks.** By the time the person reacts, he is already walking out of frame.
4. **The stranger's problem is readable in the first half second** of each scene (the scene opens with the problem already happening).
5. **Reactions are big, whole-body, and LATE:** the stranger reacts only after he has passed - a jump of surprise, hands to the head, arms thrown up, a relieved slump, turning to look after him. Hold the reaction for about 1 second before the cut.
6. **Each fix takes less than 1 second** and must be physically believable: his hand/foot actually touches the thing, the object responds with real weight.
7. Everyone else is a clear "type" you understand instantly from clothes and props.

## CHARACTERS - ONLY THESE MODELS (from assets/characters)
- cool_man = THE MAIL CARRIER (hero): dark blue postal-style uniform (generic, no real postal logo), blue cap, a brown leather mailbag on a strap across his body, a steel thermos in his right hand. Same look in every scene.
- mr_man_walking = EVERYONE ELSE, one clearly different copy per scene (different clothes, colors, hair, height):
  1. a dad in a green jacket, 2. a shopper in a yellow raincoat, 3. a house painter in white overalls and a cap, 4. a fruit-stand owner in a red apron, 5. a street musician with a guitar and a brown hat, 6. a waiter in a black vest and white shirt, 7. a kite flyer in an orange hoodie, 8. a courier in a purple polo.
- No people built in code, no other character models. If the license of any extra model is not CC BY/CC0, don't use it.

## SETS & PROPS
Use assets/ first (assets/buildings/manhattan and old_apartment_building for the streets and building fronts, assets/props/apple for the apples), then Poly Haven CC0, then build simple props in code and list what you built: a baby stroller (hood up - no baby visible), a paper grocery bag, a ladder and paint bucket, a shopping cart, a fruit stand, a hat, a round cafe table with a tray and glasses, a kite and a tree, a stack of cardboard boxes and a shop door, letters/envelopes, the mailbag.

## SCENES (seconds; 30 fps)
0. 0.0-3.0 OPENING - accent: his blue uniform against a pale street.
   Morning street. He steps out of a doorway, slings the mailbag over his shoulder, takes a sip from the thermos, and starts walking right. The slow drift follows him for one second, then he walks out of frame. The title is already on screen.
1. 3.0-7.0 THE STROLLER - accent: a red stroller.
   A sloped sidewalk. The dad is crouched tying his shoe (back to the stroller); the stroller has started rolling downhill toward the right. The hero walks in and, mid-stride, plants his left foot against a front wheel and stops it; a nudge of his knee turns it sideways against the wall so it can't roll. He walks on. The dad looks up, sees the stroller, grabs his own head with both hands, then looks after him.
2. 7.0-10.8 THE APPLES - accent: red apples. SURPRISE ANGLE 1: TOP-DOWN, looking straight down at the sidewalk.
   The shopper's paper bag rips at the bottom; apples drop and roll. The hero, passing, swings the open flap of his mailbag under the falling apples and catches three, then tips them into the shopper's arms without stopping. The shopper stands frozen holding three apples and a torn bag.
3. 10.8-14.6 THE LADDER - accent: a bright yellow wall being painted.
   The painter stands high on a ladder that is tipping away from the wall, arms windmilling, the paint bucket sliding. The hero leans his left shoulder into the ladder as he passes, pushing it back against the wall, and with his free left hand nudges the bucket back to the middle of its shelf. He walks on. The painter hugs the ladder with both arms, then slowly peeks down.
4. 14.6-18.4 THE CART - accent: a striped red-and-white fruit stand awning.
   A runaway shopping cart rolls from the left toward the fruit stand; the owner sees it and throws his arms up. The hero hooks the cart's lower bar with his right foot (thermos hand stays level), swings it around in a half circle, and leaves it parked neatly beside the stand. The owner lowers his arms, stares at the cart, then at him.
5. 18.4-22.2 THE HAT - accent: the musician's orange guitar. SURPRISE ANGLE 2: GROUND-LEVEL, the camera almost on the sidewalk.
   Wind blows the musician's hat, with a few coins, along the ground toward the camera. The hero's shoe comes down on the hat's brim and stops it (seen huge in the foreground); he bends at the knees mid-stride, scoops it up with his left hand, and places it on the musician's guitar case as he passes. The musician, who was reaching after it, straightens up and gives a little bow to his back.
6. 22.2-26.0 THE GLASS - accent: green cafe umbrellas.
   A sidewalk cafe. The waiter turns with a tray; a tall glass slides off the edge. The hero's left hand catches it at hip height and sets it back on the tray in one motion. He takes a sip from his own thermos as he exits. The waiter looks at the tray, at the glass, then spins around to look after him.
7. 26.0-29.8 THE KITE - accent: a bright pink kite. SURPRISE ANGLE 3: STRAIGHT UP, the camera on the ground looking up the tree trunk to the sky.
   The kite is stuck in the branches; the kite flyer is jumping underneath, pulling the string. The hero pulls a rolled-up newspaper from his mailbag and, without looking up, flicks the branch as he passes - the kite pops free and sails into the open sky. The kite flyer throws both arms up and spins around.
8. 29.8-33.6 THE DOOR - accent: a purple shop door.
   The courier stands at a shop door hugging a tall stack of boxes, trying to reach the handle with one knee. The hero pushes the door open with his left elbow as he passes and holds it one beat with his foot; the courier shuffles through; the door swings shut behind. The top box wobbles and settles.
9. 33.6-46.0 THE PAYOFF - accent: white letters against the sky.
   9a (33.6-36.6) A small plaza. He walks in, still calm. The strap of his mailbag SNAPS. The bag drops, bursts open, and dozens of letters explode up into the wind. For the first time he STOPS, eyes wide, mouth open (his only big expression in the video).
   9b (36.6-41.0) From every edge of the frame, the eight people he helped rush in: the dad with the stroller, the shopper, the painter (still holding his brush), the fruit-stand owner, the musician with his guitar on his back, the waiter with his tray, the kite flyer, the courier. Each one catches letters out of the air - in a hat, on a tray, in the shopping cart, against a chest - until not a single letter touches the ground. (Mocap: jumps, reaches, catches. Nobody goes through anybody.)
   9c (41.0-46.0) They walk up and hold the letters out to him. The painter ties the broken strap in a knot and hangs the bag back on his shoulder. He looks around at all of them, tips his cap, and smiles (the only smile in the video). The slow drift pushes in gently on the group; it keeps moving until the last frame.

## SOUND (no voice)
- Music: ONE original, cheerful, light tune (walking tempo, about 120 beats per minute: plucked bass, soft whistling or clarinet, brushed drums) made in code or from a CC0 source - never copyrighted music. Each fix lands on a beat. The music drops out at the strap snap (9a), holds two beats of silence, then swells warm and full when the people rush in (9b).
- Sound effects for every action: footsteps the whole time, stroller wheels, a paper rip and apples thudding, the ladder creak, cart wheels, wind and coins, a glass "ting", a branch rustle and kite flutter, a door creak, the strap snapping, letters fluttering, and a soft group cheer at the end.

## CHECK BEFORE RENDERING
- A shot list with start time, length, camera position, and the accent color for each scene.
- He enters left and exits right in scenes 1-8 at the same walking speed, never stopping until 9a.
- Every reaction happens after he has passed, and is held about 1 second.
- Hands and feet actually touch what they fix on the exact frame (stroller wheel, mailbag flap under the apples, shoulder on the ladder, foot on the cart bar, shoe on the hat brim, hand around the glass, elbow on the door).
