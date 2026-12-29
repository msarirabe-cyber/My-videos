# Stills checkpoint (2026-12-29) - waiting for owner OK

| Still | Model file |
|---|---|
| 01_jake_front/side/back | assets/characters/cc_cast/jake/source/Jake.fbx (CMU idle_still pose) |
| 02_face_neutral / 02_face_shock | Jake CC face shape keys (Brow_Raise, Eye_Wide, Mouth_Open, Open at 35-60%) |
| 03_sailboat_sinking | assets/vehicles/sailboat/Sailboat.usdz, ocean = Blender Ocean modifier, sky = Nishita |
| 04_raft_jake | assets/vehicles/inflatable_raft/Inflatable_Raft.usdz + Jake (CMU sit_ground) + tins/food bag built in code |
| 05_solar_still | built in code (clear dome, black wick, orange float ring, catch pouch) |
| 06_fish | assets/animals/bream_fish/Bream_Fish_Dorade_Royale.usdz |
| 07_fishing_boat | assets/vehicles/fishing_boat/Fishing_Boat_1.usdz (name plates painted out) |
| 08_gulls | assets/animals/seagull/seagull.glb |
| 09_props_tins_fork | built in code |

Speargun: not uploaded yet.

## Jake reactions v2 (owner: "more reaction from Jake")
- 10_face_shock / yell / worried / strain / exhausted / joy: CC face keys at 50-100% plus jaw bone opened (CC_Base_JawRoot, local Z: 14 deg shock, 18 deg yell, 4 deg joy/exhausted). Camera aimed square at the face (eye line).
- 11_body_shock (CMU surprised ~4.65 s), 11_body_scared (CMU scared), 11_body_cheer (CMU cheer, for the rescue wave).

## Jake v3: sailing clothes, very thin (owner 2026-12-29: "Dress him in sailboat clothes very thin tho")
- Read as: Jake himself very thin (he lost 40 lb), in light sailing clothes.
- cs_set.sail_outfit(): navy/white striped shirt (procedural, rest-pose coords), khaki shorts grown from the leg skin (load_cc.swimwear), brown boat shoes, body + clothes shrunk 1.6 cm along normals (head, neck, hands, feet kept), Cheek_Suck 0.45.
- Stills: outputs/stills_v3/.

## Raft fix (owner: "Why is the raft floating in the air")
- The model's tubes are very tall: height squashed to 55%, sunk so ~17 cm is under water (floor now ~11 cm above the sea), calmer waves (wave_scale 0.12), broken foam ring at the waterline (cs_set.raft_foam). In the animation the raft and Jake bob together with the waves.
