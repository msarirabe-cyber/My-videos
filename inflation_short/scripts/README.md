Run with Blender 4.2 as a Python module (python3.11 venv, `pip install bpy==4.2.0 pillow scipy`).
1. Poly Haven (CC0) downloads go to inflation_short/polyhaven/ (git-ignored):
   cd inflation_short/polyhaven
   python3 ../scripts/fetch_polyhaven_models.py treasure_chest WoodenTable_01 wicker_basket_01 barrel_stove brass_pot_01 wooden_barrels_01 wooden_crate_01 old_bed_frame
   python3 ../scripts/fetch_polyhaven_textures.py cobblestone_floor_001 brown_planks_05 brick_wall_02 wood_table_worn rough_linen denim_fabric brown_leather leafy_grass
   + HDRI kloofendal_48d_partly_cloudy_puresky_2k.hdr
2. python3 maketex.py ; python sim_piles.py (coin piles -> cache/)
3. stills_chars.py, stills_props.py, stills_sets.py -> stills/
