import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
from chars import import_usd_char
arm, meshes = import_usd_char(os.path.join(os.environ['KEITH_ASSETS'], 'Man_Player.usdz'), 1.80, 'Rig_R')
for o in meshes:
    vs=[o.matrix_world @ v.co for v in o.data.vertices]
    print('MESH', o.name, len(vs), 'z', round(min(v.z for v in vs),2), round(max(v.z for v in vs),2), [ (m.name, [n.image.name for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]) for m in o.data.materials if m])
