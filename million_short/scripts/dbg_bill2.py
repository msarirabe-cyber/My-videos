import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; import film as FM
from rig import anim_curves
S, cam, P = FM.build("ABCDEFGHIJK")
sc = bpy.context.scene
for fc in anim_curves(S.bill):
    if fc.data_path == "location" and fc.array_index == 0:
        ks = [(int(k.co.x), round(k.co.y, 3), k.interpolation) for k in fc.keyframe_points if 500 <= k.co.x <= 700]
        print("BILLX keys", ks[:12], "...", ks[-6:], "count", len(ks))
print("SCN", sorted(FM.SCN.items(), key=lambda kv: kv[1]))
c = S.cashier
sc.frame_set(560)
off = FM.bill_offset_pinch(c, "Left")
H = FM.ch_bone_world(c, "LeftHand")
print("H", H.translation, "H@off", (H @ off).translation, "off t", off.translation, "Hscale", H.to_scale())
r = c.rig
print("TIPS", r.wpos("LeftHandIndex3", True), r.wpos("LeftHandThumb3", True), "hand", r.wpos("LeftHand"), "mid1", r.wpos("LeftHandMiddle1"))
print("bone names", c.bones["LeftHandIndex3"].name, c.bones["LeftHandThumb3"].name, c.bones["LeftHand"].name)
print("palm_local", r.palm_local["Left"])
