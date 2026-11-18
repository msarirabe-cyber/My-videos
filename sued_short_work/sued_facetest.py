import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
from sued_common import *
from sued_chars import *
OUT = sys.argv[-1]
render_setup((400, 400), 16); world_color((0.5, 0.52, 0.55), 0.6)
area('Key', (-1.5, -3, 3), (0, 0, 1.6), 900, 2.5); area('Fill', (2.5, -2, 2), (0, 0, 1.6), 350, 3)
arm, meshes, P, F = load_robert('flannel'); P.apply(stand_pose())
cam = cam_obj(85); aim(cam, (0.0, -0.75, 1.64), (0, 0, 1.62))
hide = [o for o in meshes if 'Hair' in o.name]
for i, kw in enumerate([{}, dict(cross=1), dict(jaw=1), dict(jaw=1, tongue=1), dict(smile=1, brows=1), dict(sad=1)]):
    set_face(meshes, **kw); bpy.context.scene.render.filepath = os.path.join(OUT, f'f{i}.jpg'); bpy.ops.render.render(write_still=True)
for o in meshes:
    if 'Std_Skin_Head' in (o.data.materials[0].name if o.data.materials else ''): o.hide_render = True
set_face(meshes); bpy.context.scene.render.filepath = os.path.join(OUT, 'f_nohead.jpg'); bpy.ops.render.render(write_still=True)
