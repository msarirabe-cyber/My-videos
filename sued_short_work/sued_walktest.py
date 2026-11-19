import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
from sued_common import *
from sued_chars import *
from sued_anim import *
OUT, mode = sys.argv[-2], sys.argv[-1]
render_setup((360, 640), 8); world_color((0.5, 0.52, 0.55), 0.5)
bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(mat('Floor', (0.35, 0.35, 0.37), 0.8))
area('Key', (-3, -3, 4), (0, 0, 1), 1500, 4)
arm, meshes, P, F = load_robert('flannel'); B = Body(arm, meshes, P)
path = lambda s: Vector((0, -s * 5.0, 0)) if mode != 'drunk' else Vector((0.25 * math.sin(s * 9), -s * 4.0, 0))
st = plan_walk(path, 0.0, 4.0, step_t=0.53 if mode != 'drunk' else 0.6, width=0.1 if mode != 'drunk' else 0.16,
               jitter=0.0 if mode != 'drunk' else 0.5, stumble=[(2.0, 0.35)] if mode == 'drunk' else None)
sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = 120
for g in range(1, 121):
    pose_frame(B, st, (g - 1) / 30, frame=g, drunk=1.0 if mode == 'drunk' else 0.0)
cam = cam_obj(35)
for g in range(1, 121, 4):
    sc.frame_set(g); hp = B.track[g][0]
    aim(cam, hp + Vector((4.5, -0.4, 0.1)), hp + Vector((0, 0, -0.1)))
    sc.render.filepath = os.path.join(OUT, f'{mode}_{g:03d}.jpg'); bpy.ops.render.render(write_still=True)
