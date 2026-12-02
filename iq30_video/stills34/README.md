# iq30_video scenes 3-4 - stills checkpoint (2026-12-02)
Same PS1 look pass as scene 2 (scripts/ps1.py: textures nearest-neighbour 128 px, vertex snapping, 480x270 internal -> nearest upscale, 15-bit colour + ordered dither). EEVEE.

| Role | Model file | Outfit (faces_<variant> = approved faces, clothes recoloured only) |
|---|---|---|
| You | psx_walk_cycle_man/source/Player walk.fbx | scene 2 as is |
| Driver 1 | psx_high_school/source/*.fbx | original red jacket |
| Driver 2 | psx_male_02/source/Walking.fbx | faces_driver: blue jacket, red tee |
| Driver 3 | psx_man/source/misha.rar (Smoking.fbx) | faces_driver: brown trousers |
| Driver 4 | psx_high_school | faces_driver: teal jacket |
| Highway walkers | psx_high_school / psx_male_02 | faces_walker: yellow / green |
| Businessmen | psx_high_school / psx_male_02 / psx_man | faces_suit: navy / grey / black; built wristwatch on the left wrist |
| Car thief | psx_man | original + black ski mask |
| Bank thief | psx_high_school | faces_thief + black ski mask |
| Attacker | psx_male_02 | faces_attacker: maroon jacket |
| Medics | psx_high_school / psx_male_02 | faces_medic: blue uniforms |
Heights (m): you 1.73, drivers 1.72-1.83, walkers 1.73/1.82, businessmen 1.75/1.84/1.81, thieves 1.80/1.74, attacker 1.83, medics 1.74/1.84.

Sets: street = Low road tiles + sidewalks/curbs, lined both sides with the Elbolillo Buildings (shop signs blanked: assets/buildings/elbolillo_buildings/blank_signs) + the old apartment building where he starts; cross street with the stop-sign corner; highway = Modular Bridge straight piece (x5.5 wide, 3 lanes each way) lined with Buildings on both sides; bank = Low Poly Bank (3D sign letters removed) in the street's left row; empty lot = gap in the right row, dirt + tall grass + scarecrow.
Vehicles: lowpoly cars (recoloured; plates/badges blanked: assets/vehicles/*/textures_blank), PS1 bus (destination sign blanked), white van, ambulance (= van + red stripe + light bar).
Not used: psx_rigged_low_poly (its control rig ignores the mocap - stayed in T-pose), building_interior_effect (OPEN sign + photo of a real person).
Scripts: scripts/build34.py, cast34.py, sets34.py, still34_*.py, compose34.py.
