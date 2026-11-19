"""Checkpoint 1: stills of Alice+cart, cashier, manager, police, bill, store."""
import sys, os, time, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; import scene as SC; import set_build as SB
from mathutils import Vector
from rig import upd
out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
reset(); S = SC.build()
f = 1
# --- Alice pushing cart into the hero lane (heading -Y)
S.cart.location = (7.05, 2.3, 0); S.cart.rotation_euler = (0, 0, 0)
SC.load_cart(S, 4)
a = S.alice; a.root.location = (7.05, 2.3 + 0.59 + 0.42, 0); a.root.rotation_euler = (0, 0, 0)
upd(); SC.pose_push_cart(S, f, 0)
# --- cashier at register facing -X, hands on counter edge
c = S.cashier; c.root.location = (8.85, 0.9, 0); c.root.rotation_euler = (0, 0, math.radians(-90))
upd(); r = c.rig
for s, dy in (("Left", -0.22), ("Right", 0.22)):
    wrist = Vector((8.47, 0.9 + dy, 0.95))
    r.key_hand(s, f, wrist, fwd=(-1, 0, -0.25), palm=(0, 0, -1), elbow=wrist + Vector((0.4, dy * 1.5, -0.3)))
    r.key_fingers(s, f, curl=0.15)
r.set_influence("arms", 1, f)
# --- manager holding clipboard
m = S.manager; m.root.location = (9.2, -0.9, 0); m.root.rotation_euler = (0, 0, math.radians(-120))
upd(); r = m.rig
fwd_m = SC.R2(-120, (0, -1, 0))
clip_c = m.root.location + fwd_m * 0.36 + Vector((0, 0, 1.12))
S.clip.location = clip_c
# clipboard tilted 45deg toward his face
from mathutils import Quaternion
S.clip.rotation_quaternion = SC.yawq(-120) @ Quaternion((1, 0, 0), math.radians(-50))
upd()
cw = S.clip.matrix_world
for s, sx in (("Left", 1), ("Right", -1)):
    edge = cw @ Vector((sx * 0.115, -0.02, 0))
    out_dir = (cw.to_3x3() @ Vector((sx, 0, 0))).normalized()
    nrm = (cw.to_3x3() @ Vector((0, 0, 1))).normalized()
    fwd = (-out_dir * 0.6 - nrm * 0.0 + Vector((0, 0, -0.0))).normalized()
    fwd = (-out_dir).normalized()
    wrist = edge + out_dir * 0.065 - nrm * 0.02
    r.key_hand(s, f, wrist, fwd=fwd, palm=nrm, elbow=wrist + Vector((0, 0, -0.35)) + SC.R2(-120, (sx * 0.15, 0.2, 0)))
    r.key_fingers(s, f, curl=0.55, thumb=0.2)
r.set_influence("arms", 1, f)
# --- police officers side by side near the doors facing in (+Y)
for cop, x in ((S.cop1, -0.6), (S.cop2, 0.6)):
    cop.root.location = (x, -0.5, 0); cop.root.rotation_euler = (0, 0, math.pi)
    upd(); r = cop.rig
    for s, sx in (("Left", 1), ("Right", -1)):
        sh = r.wpos(s + "Arm"); hip = r.wpos(s + "UpLeg")
        fw = SC.R2(180, (0, -1, 0)); side = (sh - Vector((cop.root.location.x, cop.root.location.y, sh.z))).normalized()
        wrist = Vector((sh.x, sh.y, hip.z - 0.02)) + side * 0.06 + fw * 0.05
        r.key_hand(s, f, wrist, fwd=(Vector((0, 0, -1)) + fw * 0.15).normalized(), palm=-side, elbow=wrist + Vector((0, 0, 0.3)) - fw * 0.3 + side * 0.05)
        r.key_fingers(s, f, curl=0.3, thumb=0.2)
    r.set_influence("arms", 1, f)
# --- bill on counter
S.bill.location = (7.74, 0.55, 0.9 + 0.0002); S.bill.rotation_quaternion = SC.yawq(80)
bpy.context.scene.frame_set(f); upd()
setup_render(720, 1280, 16)
cam = add_camera((0, 0, 0), (0, 0, 0), 35)
shots = {
 "01_alice_cart": ((5.6, 0.9, 1.6), (7.05, 2.9, 0.95), 26),
 "01b_alice_cart_back": ((6.3, 5.2, 1.8), (7.05, 2.6, 0.95), 26),
 "02_cashier": ((6.6, 0.3, 1.55), (8.85, 0.9, 1.25), 30),
 "03_manager": ((7.4, -1.7, 1.55), (9.2, -0.9, 1.15), 30),
 "04_police": ((0.0, 2.6, 1.5), (0.0, -0.5, 1.0), 26),
 "05_bill": ((7.56, 0.40, 1.05), (7.74, 0.55, 0.9), 50),
 "06_store_ext": ((10, -42, 4.0), (0, -3, 5.0), 24),
 "07_store_int": ((-1.6, -1.5, 2.2), (6, 3.5, 1.0), 16),
 "08_store_aerial": ((160, -330, 190), (0, -20, 0), 32),
}
only = os.environ.get("ONLY")
for name, (loc, tg, lens) in shots.items():
    if only and only not in name: continue
    cam.location = loc; look_at(cam, tg); cam.data.lens = lens
    ext = name.startswith('06') or name.startswith('08')

    t = time.time(); render(os.path.join(out, name + ".png")); print(name, round(time.time() - t, 1))
