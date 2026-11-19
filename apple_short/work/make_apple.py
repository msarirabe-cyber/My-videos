import sys, os, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import numpy as np
reset()
objs = import_gltf(os.path.join(A, 'apple_model', 'scene.gltf'))
ms = [o for o in objs if o.type == 'MESH']
for o in ms:
    o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix()
for o in objs:
    if o not in ms: bpy.data.objects.remove(o)
bpy.ops.object.select_all(action='DESELECT')
for o in ms: o.select_set(True)
bpy.context.view_layer.objects.active = ms[0]; bpy.ops.object.join()
ap = bpy.context.active_object; ap.name = 'apple'
# merge seams between the scan chunks before decimating
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-4); bpy.ops.object.mode_set(mode='OBJECT')
n0 = len(ap.data.polygons)
d = ap.modifiers.new('dec', 'DECIMATE'); d.ratio = 50000 / n0
bpy.ops.object.modifier_apply(modifier='dec')
P = np.array([tuple(v.co) for v in ap.data.vertices])
mn, mx = P.min(0), P.max(0)
# which axis is up? the scan's stem axis: take the axis with the bbox extent... print
print('faces', n0, '->', len(ap.data.polygons), 'bbox', mn, mx)
ctr = (mn + mx) / 2
ap.data.transform(Matrix.Translation((-ctr[0], -ctr[1], -mn[2])))
h = mx[2] - mn[2]
ap.data.transform(Matrix.Scale(1.0 / h, 4))
ap.data.polygons.foreach_set('use_smooth', [True] * len(ap.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'cache', 'apple.blend'))
import bmesh
bm = bmesh.new(); bm.from_mesh(ap.data); print('boundary after decimate', sum(1 for e in bm.edges if e.is_boundary)); bm.free()
