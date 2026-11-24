from lib import *
bpy.ops.wm.read_factory_settings(use_empty=True)
for n in ['steel_frame_shelves_01','steel_frame_shelves_02','CashRegister_01','metal_office_desk','mounted_fluorescent_lights','street_lamp_01','wooden_display_shelves_01','modern_ceiling_lamp_01','SchoolChair_01','island_tree_02','shrub_01','drawer_cabinet','bar_chair_round_01','cardboard_box_01','hanging_picture_frame_01']:
    e,new=ph(n); mn,mx=bounds(new); print(n,(mx-mn).round(2),mn.round(2))
