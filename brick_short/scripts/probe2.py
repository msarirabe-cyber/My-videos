import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, time
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
import iq30_build as B
A = B.A
objs = B._new_objs(lambda: bpy.ops.import_scene.fbx(filepath=A + '/buildings/low_poly_bank/source/Banca.fbx'))
for o in objs:
    if o.type=='MESH':
        for s in o.material_slots:
            for n in s.material.node_tree.nodes:
                if n.type=='TEX_IMAGE': print('TEX', o.name, n.image.filepath if n.image else None)
for k in ('you','roommate'):
    arm, meshes, ob = B.load_char(k)
    lo, hi = B.bbox(meshes); print('CHAR', k, arm.name, lo, hi, arm.scale, [m.name for m in meshes], len(arm.pose.bones))
    arm.location = (4.0, -1 if k=='you' else 1, 1.06 - lo.z)
B.world((0.3,0.35,0.5), 0.8); B.sun((50,0,60), 2.0)
B.camera((14, 0, 3.0), (3, 0, 3.0), 24)
t=time.time(); B.render('/tmp/claude-0/s/714012185727/scratchpad/bank_front.png', 270, 480, 8); print('RENDER', time.time()-t)
B.camera((5.5, -3, 2.2), (3, 0, 2.2), 24)
B.render('/tmp/claude-0/s/714012185727/scratchpad/bank_close.png', 540, 960, 8)
