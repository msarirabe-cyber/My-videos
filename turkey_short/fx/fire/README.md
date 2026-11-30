# Turkey short – FIRE effects (`fx_fire.py`)

Reusable Blender 4.2 scripts (Cycles, Mantaflow) for the turkey-fryer video:
garage fire, oil fireball, propane burner ring, after-fire smoke plume.
Only the effects live here – no characters, no set.

## IMPORTANT: Mantaflow is broken in `pip install bpy` – `manta_fix.py` repairs it
The pip `bpy` wheels (4.2.0 and 4.5 tested) and Ubuntu's `blender` 4.0 package
register Mantaflow's Python classes **without their base classes**, so every gas
bake crashes (`'LevelsetGrid' object has no attribute 'setConst'`).
`manta_fix.apply()` rebuilds the class hierarchy with ctypes at runtime.
`import fx_fire` calls it automatically – **import fx_fire before you open/evaluate
any scene that has a fluid domain.** Harmless on a correct Blender build.

## How rendering works (read this once)
* Each sim builder creates a **domain** (sim only, never renders, its modifier is
  switched off outside `bake()`) and a **Volume object `<name>_vdb`** that plays the
  baked OpenVDB sequence `cache/<name>/vdb/<name>_####.vdb`. The Volume carries the
  fire material, so the cache renders in any scene/process without Mantaflow.
* Why: Blender only reads a fluid cache when the domain has its "baked" flag,
  and it **deletes** the cache when a fresh script sets domain properties. Copying
  the VDBs out of the scratch `_manta/` dir avoids both.
* `bake(fx)` skips when the VDBs exist (pass `force=True` to re-bake). The scratch
  `_manta/` dir is deleted after the copy (`keep_manta=True` keeps it).
* Caches are **not committed** (`.gitignore`), each is 1-9 GB. Re-bake by running
  your scene script (or `run_all.sh` for the tests).
* Frames before 1 are fine (preroll): the sim runs on shifted "sim frames", the
  Volume maps them back to scene frames (`sequence_mode = CLIP`, invisible outside
  `start-preroll .. end_frame`).

## Usage
```python
import sys; sys.path.insert(0, "<repo>/turkey_short/fx/fire")
import fx_fire                                    # patches Mantaflow

# 1a. garage fire  (door_center = bottom-middle of the door opening, on the floor,
#     in the plane of the wall's outer face; outward = direction the door faces)
g = fx_fire.garage_fire((0, 0, 0), door_width=2.6, door_height=2.2, depth=6.0,
                        start_frame=1, end_frame=70, outward=(0, -1, 0),
                        wall_height=2.95)          # eave height above the floor
fx_fire.bake(g)

# 1b. fireball (pos = burner / pot bottom; bursts UP at start_frame)
f = fx_fire.fireball((x, y, z), start_frame=303, duration=45)
fx_fire.bake(f)

# 1c. blue propane ring under the pot (no sim) – pos = top of the burner head
b = fx_fire.burner_flame((x, y, z), radius=0.085, start_frame=70, end_frame=330)

# 1d. smoking garage for the lawn beat
p = fx_fire.smoke_plume((0, 0, 0), start_frame=417, end_frame=609, width=2.6,
                        outward=(0, -1, 0))
fx_fire.bake(p)

fx_fire.volume_render_settings(bpy.context.scene, samples=64)  # optional
```
Each returns `{"domain", "volume", "objects", "lights", "cache", "frame_start", "frame_end"}`.
Everything goes into the collection `FX_fire`.

### Parameters worth knowing
| function | key options |
|---|---|
| `garage_fire` | `outward` (±X/±Y only – domains can't rotate), `wall_height`, `preroll=45` (fire fully developed at start_frame), `res=144`, `noise=2`, `intensity`, `roof_flames`, `make_colliders=True` (invisible wall/lintel/ceiling colliders so the gas leaves through the door top; or pass False and call `fx_fire.add_colliders([your closed house meshes])`) |
| `fireball` | `duration`, `size` (1 = ~1-1.3 m ball), `linger=True` (oil keeps burning on the burner), `light` (orange flash, peak ~3 kW decaying to a ~450 W flicker) |
| `burner_flame` | `radius` (jet ring), `jets=28`, `jet_height=0.05`, blue flicker light |
| `smoke_plume` | `width`, `height=9`, `preroll=60`, `glow` (two flickering orange lights in the doorway) |
| `fire_material` | `smoke_density`, `flame_strength`, `flame_temp` (blackbody K range), `flame_range` / `detail` (contrast + fine animated noise so flames read as tongues), `flame_tint` |

### Lights
Fire lights are POINT lights with smooth flicker (`flicker()`: 3 sines 1.6-9 Hz +
low-passed noise, ±22-28 %, never a strobe), colour ~1900 K orange, keyed per frame.
They have **volume scatter disabled** (a light inside the smoke turns it into glowing
pink cotton); the smoke is lit by the flame emission instead. They light faces,
walls and the driveway. Scale with `intensity` or edit `light.data.energy` keys.

## Settings used
* Mantaflow gas, `cache_type=ALL`, OpenVDB 16-bit Blosc, adaptive time steps (CFL 3),
  noise upres ×2. Garage: res 128-144 (cell ≈ 5 cm, noise 2.5 cm), alpha 0, beta 4.5,
  vorticity 0.2, burning rate 0.75, flame vorticity 0.7. Fireball: res 128, beta 2.0,
  vorticity 0.35, burn rate 0.6, 6-frame emission (keyed amounts, emitter does not move –
  a moving emitter injects its own motion as velocity). Plume: smoke-only, beta 3.5,
  vorticity 0.25, log dissolve.
* Shader (Cycles volume): absorption + scatter (dark soot, albedo ≈ 0.11) from
  `density_noise`, emission = blackbody(flame→1000-2700 K) × orange tint (AgX would
  otherwise bleach bright blackbody light to salmon pink).
* Render: Cycles CPU, denoise, `volume_bounces=0`, `volume_step_rate=2`, no motion blur,
  AgX "Punchy". 720x1280 still ≈ 5 min (garage, 32 spp), 360x640 frame ≈ 30-75 s.

## Bake times (4 CPU cores)
BAKE_TABLE

## Tests (stand-in wall/doorway + stand-in pot only, daylight HDRI
`kloofendal_48d_partly_cloudy_puresky`, Poly Haven CC0)
`python test_fire.py <garage|fireball|burner|plume> [--stills 80,110] [--anim] [--force]`,
or `./run_all.sh` for all. `sim_debug.py` = 1-minute low-res behaviour check
(density/flame projections), `shade_try.py` = re-render a saved test scene with other
material values (no re-bake).

STILLS_TABLE
