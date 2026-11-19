# Franz Reichelt short - build scripts

Step 2 (stills) of `franz_bundle.zip` / PROMPT.md. Blender 5.2.4 (`pip install bpy==5.2.4`), Cycles on CPU.

- `lib_set.py` - Eiffel Tower (Eiffel_Tower.usdz, CC BY Johnson Martin) scaled x1.0622 (first-platform floor 57.0 m, tip 318.7 m), retextured, PlatformFloor at 57.00 m, 1912 railing cut into the edge panel (top rail 58.10 m), Champ de Mars, Paris, overcast winter sky.
- `lib_paris.py` - 1912 Paris: ~2,700 Haussmann blocks (stone facades with windows, zinc mansard roofs, chimneys), Champ de Mars lawns and bare trees, the Seine with quays, Pont d'Iena, Trocadero palace, Ecole Militaire, Invalides gilded dome, Arc de Triomphe, Sacre-Coeur; distance haze.
- `lib_char.py`, `lib_people.py` - character import/placement (feet snapped 2 mm above the floor), costumes, hats, props, posing (aim / 2-bone IK / grip solver).
- `build_stills.py` - builds the platform scene and renders `outputs/stills/`. Expects the bundle assets unzipped under `/home/user/franz_work/assets/`.

Run: `python build_stills.py -- <out_dir> [comma-separated still names]`

## Step 3 - opening preview
- `whisper_words.py` -> `words.json`: word timestamps of franz_voice.mp3 (Whisper small.en).
- `build_preview.py` - animates scene A + start of B (Franz balancing on the top rail, crouch, ballistic leap; camera dive / orbit / pull-back / whip / Paris swoop) and renders 540x960 frames (resumable).
- `post_preview.py` - word-timed captions, pop-ups (IDIOT + arrow tracking Franz, DIED, 1912), synthesized whooshes / wind / air rush / musette waltz under the voice, H.264 encode.
- Output: `outputs/preview/opening_preview_6s.mp4` (1080x1920 container, rendered at 540x960).
