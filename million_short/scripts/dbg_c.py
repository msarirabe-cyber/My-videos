import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; import film as FM
S, cam, P = FM.build("ABCDEFGHIJK")
sc = bpy.context.scene
v = lambda x: tuple(round(c, 2) for c in x)
print("SCN C", FM.SCN["C1"], FM.SCN["C2"], FM.SCN["C3"])
for f in (339, 345, 352, 360, 373, 374, 380, 390, 400, 408, 409, 430, 455):
    sc.frame_set(f)
    print("C", f, "alice", v(S.alice.root.location), round(S.alice.root.rotation_euler[2],2), "tv", v(S.tv.matrix_world.translation), S.tv.hide_render,
          "mw", v(S.mw.matrix_world.translation), S.mw.hide_render, "tp", v(S.tp.matrix_world.translation), "cart", v(S.cart.location), "cam", v(sc.camera.location))
