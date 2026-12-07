import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
import iq30_build as B
A = B.A
objs = B._new_objs(lambda: bpy.ops.import_scene.fbx(filepath=A + '/buildings/low_poly_bank/source/Banca.fbx'))
for o in objs:
    if o.type == 'MESH':
        lo, hi = B.bbox([o]); print('BANK', o.name, [round(x,2) for x in lo], [round(x,2) for x in hi], len(o.data.polygons), [s.material.name for s in o.material_slots][:3])
lo, hi = B.bbox([o for o in objs if o.type=='MESH']); print('BANKALL', lo, hi)
