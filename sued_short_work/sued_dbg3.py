import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import sued_chars as C
import keith_chars as K
from chars import import_usd_char
arm, meshes = import_usd_char(os.path.join(C.KA, 'Man_Player.usdz'), 1.80, 'R')
C.private_mats(meshes)
for o in meshes:
    a = o.data.attributes.new('restpos', 'FLOAT_VECTOR', 'POINT')
    for i, v in enumerate(o.data.vertices): a.data[i].vector = o.matrix_world @ v.co
def chk(tag):
    for o in meshes:
        mx = max((g.group for v in o.data.vertices for g in v.groups), default=-1)
        if mx >= len(o.vertex_groups): print('BAD', tag, o.name, mx, len(o.vertex_groups))
chk('attr')
F = C.face_rig(meshes)
def chk(tag):
    for o in meshes:
        mx = max((g.group for v in o.data.vertices for g in v.groups), default=-1)
        if mx >= len(o.vertex_groups): print('BAD', tag, o.name, mx, len(o.vertex_groups))
chk('face'); C.slim_shorts(meshes); chk('slim')

K.rigid_head(arm, meshes); chk('rigid')
