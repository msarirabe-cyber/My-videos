import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
from reeser_set import *
from reeser_chars import load_landlady
R = build_room(); O = R['O']
c, fwd, seat_z, _ = chair_frame(O)
arm, meshes, P, sk, dims = load_landlady()
seat_character(arm, P, c, fwd, seat_z); sk.hide_render = True
interior_light(); render_setup((540, 540), 12); cam = cam_obj(30)
side = Vector((-fwd.y, fwd.x, 0))
for i, (off, tgt) in enumerate(((fwd * 2.0 + side * 0.6 + Vector((0, 0, 1.0)), Vector((0, 0, 0.7))), (side * 2.2 + Vector((0, 0, 0.9)), Vector((0, 0, 0.7))))):
    aim(cam, c + off, c + tgt); bpy.context.scene.render.filepath = sys.argv[-1] + f'_{i}.jpg'; bpy.ops.render.render(write_still=True)
print('SEAT', seat_z, [round(x,2) for x in (arm.matrix_world @ arm.pose.bones['Hips'].head)])
