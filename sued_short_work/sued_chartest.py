import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
from sued_common import *
from sued_chars import *
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else sys.argv[1]
which = sys.argv[-1]
render_setup((540, 960), 24)
world_color((0.5, 0.52, 0.55), 0.6)
bpy.ops.mesh.primitive_plane_add(size=30); fl = bpy.context.object; fl.data.materials.append(mat('Floor', (0.4, 0.4, 0.42), 0.8))
area('Key', (-1.5, -3, 3), (0, 0, 1.3), 900, 2.5); area('Fill', (2.5, -2, 2), (0, 0, 1.2), 350, 3)
cam = cam_obj(50)
if which in ('flannel', 'prison', 'goofy'):
    arm, meshes, P, F = load_robert('prison' if which == 'prison' else 'flannel')
    pose = stand_pose(); P.apply(pose)
    if which == 'goofy': set_face(meshes, cross=1, jaw=1, tongue=1, brows=1)
elif which == 'judge':
    arm, meshes, P = load_judge(); pose = remap(stand_pose(), JUDGE_MAP); P.apply(pose)
    b = meshes[0]
    for k in ('browOuterUpLeft',):
        b.data.shape_keys.key_blocks[k].value = 0.0
elif which == 'guard':
    arm, meshes, P = load_guard(); P.apply(stand_pose())
bpy.context.view_layer.update()
cam.data.lens = 40; aim(cam, (0.3, -4.4, 1.0), (0, 0, 0.92)); sc = bpy.context.scene
sc.render.filepath = os.path.join(OUT, f'{which}_full.jpg'); bpy.ops.render.render(write_still=True)
dg = bpy.context.evaluated_depsgraph_get()
hz = max((o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box)
cam.data.lens = 85; aim(cam, (0.15, -1.0, hz - 0.12), (0, 0, hz - 0.14))
sc.render.filepath = os.path.join(OUT, f'{which}_face.jpg'); bpy.ops.render.render(write_still=True)
