#!/bin/bash
# re-download the Poly Haven (CC0) assets used by posted_short into work/ph (not committed: 90 MB)
cd "$(dirname "$0")/ph" 2>/dev/null || { mkdir -p "$(dirname "$0")/ph"; cd "$(dirname "$0")/ph"; }
python3 ../phget.py steel_frame_shelves_01 steel_frame_shelves_02 CashRegister_01 metal_office_desk mounted_fluorescent_lights street_lamp_01 wooden_display_shelves_01 modern_ceiling_lamp_01 SchoolChair_01 island_tree_02 shrub_01 drawer_cabinet bar_chair_round_01 cardboard_box_01 hanging_picture_frame_01
python3 ../phtex.py kloofendal_48d_partly_cloudy_puresky laminate_floor_02 painted_plaster_wall asphalt_02 floor_tiles_06 concrete_floor_02 grass_ground concrete_pavement white_plaster_02 large_grey_tiles dirty_carpet beige_wall_001
