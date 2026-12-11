# hiccups_short - assets plan (Slimey Films, Zack D style)
Script: SCRIPT.txt (approved, words unchanged). Voice: owner records in ElevenLabs (Alex) -> hiccups_short/hiccups_voice.mp3.

## Already in the repo
| Need | Asset | Licence | Notes |
|---|---|---|---|
| The man (hero) | assets/characters/teen_boy (aged up to ~1.78 m adult, as in skyscraper_short) | CC BY 4.0 | Mixamo rig with finger bones + full ARKit face (67 keys: blink, brows, jaw, visemes) |
| Restaurant (date) | assets/buildings/restaurant_interior | CC BY 4.0 | low poly; upgrade materials, blank any sign text, warm night light |
| The date (woman) - fallback | assets/characters/dancer_girl | CC BY 4.0 | Mixamo rig, but NO face shape keys (one mesh) - needs a code-built face rig |
| Mocap | mocap/clips.csv: sit_on_stool / sit_down_get_up, drink_coffee, surprised (hiccup jolt), idle, laugh | CMU | |
| Mocap to add | CMU 13_29 / 14_20 "bend over", 56_05 "drink water" | CMU | add via tools_downsample.py |

## Built in code (small props, allowed)
Drinking glass + water, water jug, candle, plates/cutlery if the restaurant lacks them; the nerve (glowing cable) in the cutaway.

## Asked from the owner
1. Voice mp3.
2. Woman with a face rig (preferred): Sketchfab "female avatar blendshapes rigged" / "ready player me woman" (CC BY, downloadable).
3. Anatomy for the "nerve" cutaway: Sketchfab "diaphragm lungs anatomy" (CC BY).
