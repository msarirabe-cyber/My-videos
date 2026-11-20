import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; import film as FM
S, cam, P = FM.build("ABCDEFGHIJK")
sc = bpy.context.scene
for f in (500, 530, 560, 600, 640, 700, 900, 915, 930):
    sc.frame_set(f)
    b = S.bill.matrix_world
    c = S.cashier; r = c.rig
    print(f, FM.SCN and [k for k,(a,e) in FM.SCN.items() if a<=f<=e], "bill", tuple(round(v,3) for v in b.translation), "scale", tuple(round(v,3) for v in b.to_scale()),
          "hide", S.bill.hide_render, "Lhand", tuple(round(v,3) for v in r.wpos("LeftHand")), "Rhand", tuple(round(v,3) for v in r.wpos("RightHand")),
          "LtargetDist", round((r.tg["Left"]["hand"].matrix_world.translation - r.wpos("LeftHand")).length,3),
          "RtargetDist", round((r.tg["Right"]["hand"].matrix_world.translation - r.wpos("RightHand")).length,3))
