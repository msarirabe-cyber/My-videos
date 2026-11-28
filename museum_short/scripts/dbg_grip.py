import bpy, sys, os, numpy as np, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import grip
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum_anim.blend'))
sc = bpy.context.scene; G = bpy.data.objects['Guard']; body = bpy.data.objects['Fool.body']; pen = bpy.data.objects['Pen']
sc.frame_set(370)
pm = pen.matrix_world; c = np.array(pm.translation); d = np.array(pm.to_3x3() @ Vector((0, 0, 1)))
print('PB', G.pose.bones['index1.R'].rotation_mode, tuple(round(x, 3) for x in G.pose.bones['index1.R'].rotation_quaternion))
for fc in G.animation_data.action.fcurves:
    if 'index1.R' in fc.data_path: print('FC', fc.data_path, fc.mute, len(fc.keyframe_points))
gd = json.load(open('../data/grip.json'))
for fc in G.animation_data.action.fcurves:
    if any(f'pose.bones["{b}' in fc.data_path for b in ('thumb', 'index', 'middle', 'ring', 'pinky')): fc.mute = True
for s in (0.5, 1.0, 1.6):
    grip.pose_fingers(G, {k: tuple(x * s for x in v) for k, v in gd['curls'].items()})
    co = grip.hand_points(G, body)
    print('S', s, tuple(round(x, 3) for x in G.pose.bones['index1.R'].rotation_quaternion), round(float(co[:, 0].sum()), 3), {k: round(float(v), 2) for k, v in grip._gaps(G, body, c + d * 0.09, d, -0.09, 0.043).items()})
