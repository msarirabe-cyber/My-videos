import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; import film as FM
S, cam, P = FM.build("ABCDEFGHIJK")
sc = bpy.context.scene; a = S.alice; r = a.rig
sc.frame_set(850)
v = lambda x: tuple(round(c, 3) for c in x)
for b in ("Hips", "LeftUpLeg", "LeftLeg", "LeftFoot", "Head", "LeftHand"):
    print("J", b, v(r.wpos(b)))
print("J footTarget", v(r.tg["Left"]["foot"].matrix_world.translation), "knee", v(r.tg["Left"]["knee"].matrix_world.translation))
print("J legIK infl", r.b["LeftLeg"].constraints["IK"].influence, "root", v(a.root.location), a.root.rotation_euler[2])
print("J book", v(S.book[0].matrix_world.translation), "car", S.car["seat_top"], S.car["floor_z"], S.car["seat_front_x"])
