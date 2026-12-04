"""quick inspection: snake rig, man rig + size, bathroom toilet location"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import iq30_build as B
bpy.ops.wm.read_factory_settings(use_empty=True)
V = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
objs = B._new_objs(lambda: bpy.ops.import_scene.gltf(filepath=V + '/snake/src/source/Q10983-3-1_animation_9_0_8.glb'))
for o in objs: print('SNAKE', o.name, o.type, o.parent.name if o.parent else None, tuple(round(x,3) for x in o.scale), tuple(round(x,3) for x in o.location))
arm = [o for o in objs if o.type == 'ARMATURE'][0]
bn = arm.data.bones; print('BONES', len(bn), bn[0].name, bn[1].name, bn[-1].name)
W = arm.matrix_world
print('bone0', W @ bn[0].head_local, W @ bn[0].tail_local, 'last', W @ bn[-1].head_local, W @ bn[-1].tail_local)
print('ACTIONS', [(a.name, a.frame_range[:]) for a in bpy.data.actions])
m = [o for o in objs if o.type == 'MESH'][0]; lo, hi = B.bbox([m]); print('SNAKE BBOX', lo, hi)
for o in objs: bpy.data.objects.remove(o)
arm, meshes, mobjs = B.load_char('you')
lo, hi = B.bbox(meshes); print('MAN BBOX', lo, hi, 'scale', arm.scale[:])
print('MAN BONES', [b.name for b in arm.data.bones])
print('MAN MATS', [(o.name, [s.material.name for s in o.material_slots]) for o in meshes])
for o in mobjs: bpy.data.objects.remove(o)
root, setm = B.load_set('bath')
for o in setm:
    lo, hi = B.bbox([o]); d = hi - lo
    if d.length < 3: print('SET', o.name, len(o.data.polygons), tuple(round(x,2) for x in lo), tuple(round(x,2) for x in hi))
os._exit(0)
