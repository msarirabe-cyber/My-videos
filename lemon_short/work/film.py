"""The Lemon Juice Robber - main scene builder. usage: python3 film.py [last_frame]"""
import bpy, sys, math, time, json, random
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
from mathutils import Vector, Matrix, Quaternion, Euler
from lib import *
from chars import *
import sets as S
from sets import *

FPS = 24
def F(s): return int(round(s * FPS)) + 1
END = F(44.6) - 1                 # 1071
ROOT = "/home/user/My-videos/lemon_short/"
def T(f): return (f - 1) / FPS
def seg(t, a, b): return smooth((t - a) / (b - a)) if b > a else float(t >= a)
def lerp(a, b, w): return a + (b - a) * w

SHOTS = [("A", 0.0, 2.2), ("B", 2.2, 4.2), ("C1", 4.2, 5.8), ("C2", 5.8, 7.6), ("C3", 7.6, 9.75), ("D", 9.75, 11.25),
         ("E1", 11.25, 12.95), ("E2", 12.95, 14.0), ("E3", 14.0, 14.75), ("F1", 14.75, 16.65), ("F2", 16.65, 18.3), ("F3", 18.3, 20.4),
         ("G1", 20.4, 21.95), ("G2", 21.95, 23.55), ("H1", 23.55, 24.75), ("H2", 24.75, 25.85), ("H3", 25.85, 27.4),
         ("I1", 27.4, 28.2), ("I2", 28.2, 29.3), ("I3", 29.3, 30.55), ("I4", 30.55, 33.05), ("J1", 33.05, 35.1), ("J2", 35.1, 37.25),
         ("K1", 37.25, 40.1), ("K2", 40.1, 42.0), ("K3", 42.0, 44.65)]
def shot_at(f):
    t = T(f)
    for n, a, b in SHOTS:
        if a <= t < b: return n, a, b
    return SHOTS[-1]

reset()
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = END
SETOBJ = build_all()
PROPS = col_("PROPS")
W = wheeler()
face_keys(W, W["head"], W["teeth"])
PEOPLE_CH = {n: person(n) for n in ("teller1", "teller2", "cop1", "cop2", "sci1", "sci2", "viewer")}
TL1, TL2, CP1, CP2, SC1, SC2, VW = [PEOPLE_CH[n] for n in ("teller1", "teller2", "cop1", "cop2", "sci1", "sci2", "viewer")]
vbody = [m for m in VW["meshes"] if len(m.data.vertices) == 9904][0]
face_keys(VW, vbody, None, mouth_pt=mouth_from_eyes(VW, vbody), half_w=0.022, cav_depth=0.03)
ALL = [W] + list(PEOPLE_CH.values())
def A(ch, prefix): return [v for k, v in ch["acts"].items() if k.startswith(prefix)][0]
for ch in ALL: rest_eval(ch)

# ---------------- world (sky color keyed per shot) ----------------
world = bpy.data.worlds.new("world"); sc.world = world; world.use_nodes = True
BG = world.node_tree.nodes["Background"]

# ---------------- generic helpers ----------------
def place(ch, loc, rz):
    ch["root"].location = loc; ch["root"].rotation_euler = (0, 0, rz); bpy.context.view_layer.update()
def palm_center(ch, side):
    return (bone_world(ch, side + "HandMiddle1") * 0.6 + bone_world(ch, side + "Hand") * 0.4)
def finger_tip(ch, side, f="Index"):
    return bone_world(ch, f"{side}Hand{f}4") if f"{side}Hand{f}4" in ch["bmap"] else bone_world(ch, f"{side}Hand{f}3", True)
def place_hand(ch, side, palm_tgt, hdir, pnorm, pole, curl_amt=0.0, thumb=None, iters=4):
    tgt = Vector(palm_tgt)
    for i in range(iters):
        ik_arm(ch, side, tgt, pole); aim_bone(ch, side + "Hand", hdir); set_palm(ch, side, pnorm)
        err = Vector(palm_tgt) - palm_center(ch, side); tgt = tgt + err
        if err.length < 0.002: break
    if curl_amt or thumb: curl(ch, side, curl_amt, thumb)
def point_finger(ch, side, others=80):
    """index straight, other fingers curled"""
    for f in ("Middle", "Ring", "Pinky"):
        for j in (1, 2, 3):
            cn = f"{side}Hand{f}{j}"
            pn = palm_normal(ch, side); d = bone_dir(ch, cn); ax = d.cross(pn)
            if ax.length > 1e-4: rot_bone(ch, cn, ax, others * (0.8 if j == 1 else 1.0))
    for j in (2, 3):
        cn = f"{side}HandThumb{j}"; pn = palm_normal(ch, side); d = bone_dir(ch, cn); ax = d.cross(pn)
        if ax.length > 1e-4: rot_bone(ch, cn, ax, 35)
def head_pt(ch):
    hb = bone_world(ch, "Head"); nb = bone_world(ch, "Neck"); d = (hb - nb).normalized()
    return hb + d * 0.085
def from_base(ch, base, fn):
    apply_pose(ch, base); fn(char_axes(ch)); return capture(ch)
def turn_head(ch, yaw=0.0, pitch=0.0, roll=0.0, neck=0.4):
    """yaw +: turn to his left; pitch +: look down; roll +: tilt"""
    a = char_axes(ch)
    for bn, w in (("Neck", neck), ("Head", 1 - neck)):
        if yaw: rot_bone(ch, bn, a["up"], yaw * w)
        if pitch: rot_bone(ch, bn, a["left"], pitch * w)
        if roll: rot_bone(ch, bn, a["fwd"], roll * w)
def bend(ch, deg, bones=("Spine", "Spine1", "Spine2")):
    a = char_axes(ch)
    for bn in bones: rot_bone(ch, bn, a["left"], deg / len(bones))

# ---------------- stand poses ----------------
SALUTE = Sampler(W, A(W, "salute"))
WALKW = Sampler(W, A(W, "walking"))
place(W, (0, -500, 0), 0)
W_STAND = SALUTE(1)
def relaxed_arms(ch, base, spread=0.18, bend=12, curl_amt=18):
    apply_pose(ch, base); a = char_axes(ch)
    for side, sg in (("Left", 1), ("Right", -1)):
        aim_bone(ch, side + "Arm", -a["up"] + a["left"] * sg * spread + a["fwd"] * 0.05)
        aim_bone(ch, side + "ForeArm", -a["up"] + a["left"] * sg * spread * 0.6 + a["fwd"] * math.tan(math.radians(bend)))
        aim_bone(ch, side + "Hand", -a["up"] + a["fwd"] * 0.12 + a["left"] * sg * 0.05); set_palm(ch, side, -a["left"] * sg)
        curl(ch, side, curl_amt, 10)
    return capture(ch)
W_STAND = relaxed_arms(W, W_STAND, 0.2, 10, 20)
P_STAND = {}
for n, ch in PEOPLE_CH.items():
    place(ch, (0, -520, 0), 0); P_STAND[n] = relaxed_arms(ch, {}, 0.12, 8, 15)

def breath(ch, pose, t, amp=1.0, phase=0.0):
    """apply idle breathing/sway on top of a pose (returns new pose)"""
    apply_pose(ch, pose); a = char_axes(ch)
    s = math.sin((t + phase) * 2 * math.pi / 3.1); s2 = math.sin((t + phase) * 2 * math.pi / 4.3)
    rot_bone(ch, "Spine1", a["left"], 1.2 * s * amp); rot_bone(ch, "Spine2", a["left"], -0.8 * s * amp)
    rot_bone(ch, "Neck", a["up"], 1.5 * s2 * amp)
    return capture(ch)

# ---------------- walk cycle (Wheeler) ----------------
def detrended_walk(ch, smp):
    a, b = smp.range; n = int(round(b - a))
    hipb = ch["bmap"]["Hips"]
    l0 = smp(a)[hipb][1]; l1 = smp(b)[hipb][1]
    cyc = []
    for i in range(n):
        p = dict(smp(a + i)); q, l = p[hipb]; p[hipb] = (q, l - (l1 - l0) * (i / n)); cyc.append(p)
    place(ch, (0, -500, 0), 0)
    apply_pose(ch, smp(a)); h0 = bone_world(ch, "Hips"); apply_pose(ch, smp(b)); h1 = bone_world(ch, "Hips")
    d = h1 - h0; d.z = 0
    return cyc, d.length, n
W_CYC, W_STRIDE, W_N = detrended_walk(W, WALKW)
print("WHEELER stride", W_STRIDE, "frames", W_N, flush=True)
def walk_pose(cyc, n, dist, stride):
    ph = (dist / stride) * n
    i0 = int(math.floor(ph)) % n; w = ph - math.floor(ph)
    return blend(cyc[i0], cyc[(i0 + 1) % n], w)

exec(open(ROOT + "work/poses.py").read())
exec(open(ROOT + "work/bake.py").read())

if __name__ == "__main__":
    last = int(sys.argv[1]) if len(sys.argv) > 1 else END
    frames = list(range(1, last + 1))
    t0 = time.time()
    bake_everything(frames)
    bake_camera(frames)
    print("BAKED", round(time.time() - t0, 1), flush=True)
    export_overlay(frames, ROOT + "work/overlay_data.json")
    bpy.ops.wm.save_as_mainfile(filepath=ROOT + "work/film.blend")
    print("SAVED", flush=True)
