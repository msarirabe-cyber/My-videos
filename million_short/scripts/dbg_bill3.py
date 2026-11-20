import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; import film as FM
S, cam, P = FM.build("ABCDEFGHIJK")
sc = bpy.context.scene
def v(x): return tuple(round(a, 2) for a in x)
for f in (560, 600, 700, 712, 760, 920, 935):
    sc.frame_set(f)
    c = S.cashier; m = S.manager
    print(f, "bill", v(S.bill.matrix_world.translation), "handset", v(S.handset.matrix_world.translation), "phone", v(S.phone.matrix_world.translation),
          "cL", v(c.rig.wpos("LeftHand")), "cR", v(c.rig.wpos("RightHand")), "mR", v(m.rig.wpos("RightHand")),
          "cLidx4", v(c.rig.wpos("LeftHandIndex4")))
