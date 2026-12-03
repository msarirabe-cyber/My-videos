# Scene 13 - 6 PM, the lights go out (20.50 s, voice scene13_lights_voice.mp3, voice ends 19.39)
Hard cuts between shots; one gentle move inside each, never the same move twice in a row.
Voice phrases (loudness envelope; Whisper is blocked): 0.04-0.82 "Power plants," | 1.09-1.92 "water plants," | 2.12-3.36 "air traffic towers," | 3.86-6.07 "they all need smart people to run them." | 6.63-9.03 "One by one, the lights start going out." | 9.74-10.52 "Cities go dark." | 11.25-14.79 "Nobody can fix it ... light switch works." | 15.57-19.39 "People stare at the sunset ... turned the sky off." All shot cuts fall in the gaps.

| # | Time | Frames | FOCUS | Move | Start -> end framing |
|---|---|---|---|---|---|
| 1a | 0.00-1.30 | 1-31 | the power plant: operator mashing the keys with a banana | slow push-in | medium of operator + blinking console (booth interior, golden light) -> closer on banana/keys |
| 1b | 1.30-2.20 | 32-53 | the water plant: worker with a fishing rod over a settling tank | slow side slide | medium-wide worker at the tank rail -> same, slid along the walkway |
| 1c | 2.20-3.60 | 54-87 | the control tower: controller eats a donut, his empty swivel chair still spinning, airliner outside | slow pull-back | medium on him (bite) -> wide cab with chair, console and the plane through the glass |
| 1d | 3.60-6.50 | 88-157 | the confused operator: stares at the blinking panel, scratches his head | slow push-in | medium from the panel side -> medium-close on his face + hand |
| 2 | 6.50-9.60 | 158-231 | the street lights dying one by one (far -> near), then the windows | pull-back ahead of the wave | low view up the dusk street -> wider/higher, lamps dead |
| 3 | 9.60-11.20 | 232-269 | the skyline: Manhattan's lit windows switch off in a sweep | slow lateral drift | skyline across the water, windows lit -> skyline dark, orange sky left |
| 4 | 11.20-15.50 | 270-372 | the light switch: man 1 flicks it, man 2 studies it with a magnifier, man 3 plugs a lamp into bread | slow rising push-in to the side | room wide (all three, window light) -> medium side view: man 1's finger flicking the switch, man 2's magnifier behind him (~14.1) |
| 5 | 15.50-20.50 | 373-493 | the sunset: hilltop crowd; sun sets ~18.6, sky to blue, gasp, one man reaches up to "flip" it | slow rise behind the crowd toward the horizon (still moving at the end) | backs of the crowd + sun -> higher, sky dark blue |

Moves in order: push / slide / pull / push / pull-back-travel / lateral drift / rising push / rise - no two the same back-to-back.

## Simplified (and why)
- 1b: the worker stands at the tank rail instead of sitting on the edge (no sitting-on-a-ledge clip that keeps the rod in both hands).
- 1c: "spins on his chair" -> he stands beside his swivel chair, which is still spinning, and bites the donut (the eating clip is a standing take; spinning a seated mocap body would slide the feet).
- 1d: the banana lies on the desk while he scratches his head (holding it, the comb_hair hand pushed the banana through his head).
- Control room = the power plant's raised glass booth; tower cab = the tower's own glass cab with an added floor (no interiors in the models).
- Living room: the switch is on the back wall left of the sofa (the room is open to the balcony elsewhere); man 3 uses the room's own table lamp (cord added) and a loaf on the side table.
- 4: the camera ends on a medium side view (finger on the switch + man 2's magnifier) instead of a macro: the macro hid man 2 and showed the hand only.

## Render
- Cycles CPU, 6 samples + OpenImageDenoise, Standard view, no motion blur (EEVEE on this container's software GL took 17-22 s per 480x270 frame; Cycles 11-12 s and looks the same, without EEVEE's speckle). Final mode: 960x540, filter 0.01 px (no anti-aliasing) -> ffmpeg nearest-neighbour 2x to 1920x1080.
