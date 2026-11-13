import bpy, sys, os, math, json, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
from reeser_chars import Landlady
import reeser_anim as RA
from chars import remap
from keith_chars import snap_h
L = Landlady(); yaw = 0.0; arm = L.arm; W = arm.matrix_world
def run(p):
    RA.TELE.update(p)
    pose, _ = RA.body_pose(L, 0.0, 0.0, 12.0, (0, 0.05)); pose = remap(pose, L.map); pose['yaw'] = yaw; pose['loc'] = -L.hips_xy()
    snap_h(L.P, pose, L.feet, lambda x, y: 0.0); RA.hold_telegram_left(L, pose, yaw, 12.0); L.P.apply(pose); bpy.context.view_layer.update()
    th = W @ arm.pose.bones['LeftHandThumb3'].tail; th2 = W @ arm.pose.bones['LeftHandThumb3'].head
    i2 = W @ arm.pose.bones['LeftHandIndex2'].head; i3 = W @ arm.pose.bones['LeftHandIndex3'].head
    return min((th - i2).length, (th - i3).length, (th2 - i2).length)
res = []
for ci, tx, ty, tz in itertools.product((0.2, 0.45, 0.7), (-1.6, -1.2, -0.8, -0.4), (-1.4, -1.0, -0.5), (-0.6, -0.2, 0.2)):
    d = run(dict(ci=ci, tx=tx, ty=ty, tz=tz)); res.append((round(d, 4), ci, tx, ty, tz))
res.sort()
for r in res[:6]: print('TELE', r)
