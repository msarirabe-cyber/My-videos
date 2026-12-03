# iq30 scenes 10-11 (2 PM money, 3 PM language) - STILLS CHECKPOINT

Sheets: `stills1011/sheets/` (A cast front/side/back, B faces + lip-sync mouths, C sets raw vs PS1, D props).

## Characters (all recoloured copies of the PSX models, approved face sheets; no new models)
| Role | Model file | Outfit |
|---|---|---|
| Shopper 1 (counts on fingers) | psx_high_school (Sketchfab_2020_12_11_17_17_43.fbx) | yellow jacket, khaki (faces_walker) |
| Shopper 2 (stares at his hands) | psx_male_02 (Walking.fbx) | blue jacket, red tee (faces_driver) |
| Shopper 3 (counts the same can) | psx_man (misha.rar / Smoking.fbx) | own dark clothes |
| Gum customer | psx_male_02 | green jacket (faces_walker) |
| Cashier A / Cashier B | psx_high_school / psx_male_02 | NEW store uniform: brick-red jacket, black trousers (faces_cashier) |
| Queue: leaves / play bills / toilet roll | psx_man / psx_high_school / psx_male_02 | brown trousers / NEW purple jacket / NEW mustard jacket |
| Speaker + listener (scene 11 shots 1-2) | psx_high_school / psx_male_02 | original red jacket / green jacket |
| Nodding circle (5) | speaker, listener + psx_man, hs yellow, male02 blue | |
| Cafe pairs | psx_man brown / hs teal; male02 maroon / hs purple | |
| Waiter | psx_high_school | navy jacket (faces_suit) |
| Strangers (shot 5) | psx_male_02 grey suit / psx_high_school black + grey sleeves | |
Heights (measured): 1.76-1.82 m after the height fix (all men within ~6 cm).
Note: the plan calls cashier A "she" - there is no allowed female PSX body (schoolgirl excluded), so both cashiers are men.

## Lip-sync
New mouth textures made from each approved face sheet (`assets/characters/psx/tools/talk_faces.py`): mouth half, mouth open, smile + open (only the mouth area of "shocked" is pasted into neutral/smile - eyes stay calm). The face switch now has these 3 extra faces; mouths are keyed per frame from the voice loudness (closed / half / open), small and smooth.

## Sets
- Store: `assets/buildings/convenience_store` (OBJ has no .mtl - materials mapped by hand). ALL packaging/sign text repainted plain (`convenience_store/blank_text.py` -> `blank_text/`: YUM BAR, Silly, BIG, Snack, HOT, chicken, shrimp, hotdog, NEW EAT FOOD, ice cream, CANDY, warning-sign letters, register digits, fine print). **Checkouts (owner 2026-12-03: no new-built ones): the store's OWN counter + register is cut out of the room mesh and copied; the copy stands 2.4 m to the left as the 2nd lane.** The register's base slab is separated into a drawer that slides out toward the cashier (open tray) - used for the leaves + toilet roll in shot 4. No conveyor belt (the store's counter has none): the bill slides across the counter top.
- Street: road + sidewalks with the Buildings set on BOTH sides (shop signs blanked as before), 6 m sidewalk with a cafe: 4 high bistro tables, 8 bar stools, cups.

## Built props
Gum pack, generic play bills (plain colour, light oval, thin border - no numbers/faces/text), fat bill stack, fan of 5 coloured play bills, leaf bunch, toilet roll, cafe table, bar stool, steel tray, coffee cup + saucer, phone (blank screen), tweed flat cap.

## Changes vs the plans (need OK)
1. **No hug clip exists in the CMU mocap set** (and no nod / thumbs-up clip). Per UPDATES rule 1: scene 11 shot 5 = a warm handshake (CMU 80_01) then one hands the other his cap (pass_object); nods are head nods (allowed); thumbs-up = arm-forward clip + thumb finger pose.
2. **Cafe = standing high tables** (people talk standing at bistro tables with bar stools around) - avoids sitting clips under gesturing arms.
3. Scene 10 shot 1: the store's front doors are opaque blue panels in the model, so the dolly starts just inside the doors and pushes into the aisle.
