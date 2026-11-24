from sets import *
bpy.ops.wm.read_factory_settings(use_empty=True)
se, sn = ph('steel_frame_shelves_01', scale=0.1, loc=(0, 0, 0), rot_z=90); bpy.context.view_layer.update()
print('levels', shelf_levels(sn)); print(bounds(sn))
