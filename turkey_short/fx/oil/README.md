# turkey_short - oil / frost FX + fryer props (Blender 4.2 scripts)

Reusable scripts for the props and effects of `turkey_short` (no characters here).
Everything is built in code at **real size** (metres, Z up, 30 fps) and is **procedural**:
no simulation caches to bake or commit. Every frame can be rendered on its own, on any machine.

```
props.py       fryer pot, burner stand (+ blue flame), 20 lb propane tank, hose + regulator,
               raw turkey (6 kg), poultry rack, lifting hook, smoke alarm, fryer_setup(), mount_on_rack()
turkey_sdf.py  sculpt of the raw turkey (signed-distance shapes -> marching cubes), cached in turkey_mesh.npz
frost.py       frost/ice on the turkey: material, ice crystals (GN), ice chunks in the cavity, cold mist volume
oil.py         oil_boil(): golden oil, calm shimmer -> violent boil (bubbles, surge, spatter) -> foam ->
               overflow down the pot side -> streams onto the burner/floor;  steam(): white steam burst
gn.py, common.py  helpers (node builders, render helpers, Poly Haven download)
tests/         test scripts, stills (720x1280), 2 s clips (360x640) + contact sheets, render_times.txt
```

## Setup
```
python3.11 -m venv ~/bpyenv && ~/bpyenv/bin/pip install bpy==4.2.0 numpy scipy
# optional (only to re-sculpt the turkey): ~/bpyenv/bin/pip install scikit-image
```
```python
import sys; sys.path.insert(0, 'turkey_short/fx/oil')
import common as C, props as P, frost as F, oil as O
```

## How to use (turkey_short timeline, frame = round(t * 30) + 1 when frame_start = 1)
```python
S = P.fryer_setup(origin=(gx, gy, 0))          # burner + pot on it + tank + hose (garage floor at z=0)
pot, stand = S['pot'], S['stand']               # pot bottom sits at stand['pot_seat_z'] = 0.305 m

tk   = P.turkey(frost=True)                     # raw frozen 6 kg bird (+ crystals, cavity ice, cold mist)
rack = P.fryer_rack(); hook = P.lift_hook()
P.mount_on_rack(tk, rack, hook)                 # bird upright on the rack, hook in the rack loop
# hands: Hook_Grip_L / Hook_Grip_R empties (children of the hook) = palm centres on the T-handle

fx = O.oil_boil(pot, start_frame=260,           # 8.64 s  turkey touches the oil -> eruption
                overflow_frame=290,             # foam reaches the rim and spills over
                contact_frame=304,              # 10.10 s oil reaches the burner flames -> FIREBALL
                fall_h=stand['pot_seat_z'])
fx['contact_frame'], fx['contact_pos']          # hand these to the fireball (world Vector at the pot's bottom edge)
st = O.steam(fx['steam_pos'], start_frame=260)  # steam burst from the oil surface
```
* Lower the rack so the bird's lowest point reaches the oil surface (pot z + 0.24 m) exactly at
  `start_frame`, then keep lowering ~0.15 m over ~1.5 s (see `tests/test_oil.py`).
* `oil_boil` keys these Geometry-Nodes inputs (change them with `gn.key_input(fx['mods']['oil'], ...)`):
  `Level` (0.24 m, +0.065 m turkey displacement), `Boil` 0..1.25, `Foam` (m above the oil), `Spill` 0..1;
  overflow sheet: `Front` (m of travel down the outside). `spill_angle` = pot-local side that spills most
  (default -90 deg = the pot's -Y side) - turn it toward the camera.
* Calm oil before `start_frame`: gentle shimmer only. After: violent boil for the rest of the shot.
* Oil streams fall from the pot's bottom edge to the floor (free fall) after `contact_frame`.

### Origins / sizes
| object | size | origin |
|---|---|---|
| `fryer_pot()` | 34.4 cm across, 39 cm tall (~34 L), 1.6 mm brushed steel, rolled rim, 2 riveted handles | centre of the outer bottom. props `inner_radius, outer_radius, height, rim_z` |
| `burner_stand()` | tripod, 38 cm ring, 30.5 cm tall, cast-iron jet burner, flickering blue flame | floor centre. `pot_seat_z`, `flame_z`, empty `Burner_Inlet` |
| `propane_tank()` | 20 lb: 30.5 cm dia, 46 cm + valve, collar with handle holes, brass valve, black handwheel | floor centre, empty `Tank_Valve_Outlet` |
| `hose(a, b)` | 13 mm LP hose with regulator, rests on the floor | world points |
| `turkey()` | 38 x 28 x 19 cm (6 kg), breast up, neck +X, cavity -X | centre of the resting base, empty `Turkey_Cavity` |
| `fryer_rack()` | 15.8 cm perforated plate, 32 cm stem, top loop | plate bottom centre, empty `Rack_Hook_Loop` |
| `lift_hook(length=0.62, origin='hook')` | steel rod, J-hook, 14 cm wooden T-handle. Short works too: `length=0.08` = T-handle right above the rack loop (tests/hook_short.png) | `origin='hook'`: bottom of the hook bend (on `Rack_Hook_Loop`); `origin='handle'`: T-handle centre (hand pivot), hook bend at `hook['hook_local']`. Empties `Hook_Grip_L/R` |
| `smoke_alarm()` | 13.2 cm dia, 4 cm deep, vent slots, test button, red LED | top centre (ceiling face). `alarm_blink(alarm, start, end)` |

### Frost (`frost.py`)
`P.turkey(frost=True)` calls `F.apply_frost(tk)`: white rough translucent frost coat (subsurface,
noise-driven roughness, bump, glinting crystal facets, ~0.6 mm crystal displacement) in patches over the
raw pink skin; ~25k tiny hexagonal ice plates / needles (GN modifier `FrostCrystals`); 7 clear ice chunks
in the cavity; `ColdMist` = a volume computed from the distance to the bird + noise travelling DOWN, so a
thin cold mist clings to the skin and rolls down off it. It is parented to the bird, so it follows the
carry. **Hide `ColdMist` (hide_render) outside the macro shot** - it is the slowest part. For far shots
also disable the `FrostCrystals` modifier.

## Test renders (tests/)
* `frost_macro.png` - frozen turkey macro, 720x1280, 32 spp: 272 s
* `oil_boil_f24.png`, `oil_boil_f45.png` - eruption + foam with the frozen bird going in, 720x1280: 277 s for both
* `oil_overflow_f66.png`, `oil_overflow_f80.png` - overflow down the pot onto the burner, 720x1280: 137 s for both
  (`oil_overflow_f80.png` was re-rendered at 360x640 after the overflow was made thinner and glossier)
* `oil_steam_f*.png`, `oil_calm_f5.png`, `hook_short.png` - 360x640 checks
* The 2 s mp4 batch (`tests/batch.sh`) was interrupted (container restart) and is not in the repo yet; run
  `tests/batch.sh` to make the clips + contact sheets (~1.5-2 h on 4 cores).

## Speed (4-core CPU, Cycles, OIDN denoise) - see tests/render_times.txt
* Geometry-Nodes evaluation: oil ~0.5 s/frame, steam ~1 s/frame, cold mist ~10 s/frame (macro only).
* No bakes: everything is computed per frame (deterministic).

## Mantaflow does NOT work in the pip bpy build
`bpy.ops.fluid.bake_all()` crashes in bpy **4.2.0 and 4.3.0** from pip
(`AttributeError: 'LevelsetGrid' object has no attribute 'setConst'`, then
`Manta::Error can't clean grid cache`), even for a minimal smoke domain. download.blender.org is blocked,
so no full Blender is available. That is why the steam (and the oil) are procedural
Geometry-Nodes effects instead of Mantaflow sims. **The fireball session will hit the same bug.**

## Credits
Test scenes only: Poly Haven (CC0) HDRI "Abandoned Garage", texture "Concrete Floor Worn 001".
All props and effects are made in code for this project (no third-party models).
