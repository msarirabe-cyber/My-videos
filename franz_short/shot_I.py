"""Shots I1, I2, I3: the fall.  'The parachute wrapped around him, and he fell 187 feet straight down...'
I1: the silk twists and wraps round him instead of opening (FAIL); fast orbit round him as he falls.
I2: wide side view, a height line from the platform to the ground (187 FT, drawn in post from saved screen points).
I3: looking straight down from the platform at him falling toward the crowd far below; white-flash cut before impact."""
import bpy, math, sys, json
sys.path.insert(0, "/home/user/franz_work")
import lib_char as C, lib_people as P, lib_set as L, lib_shot as S, lib_anim as A, lib_fall as FL, lib_crowd as CR
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUALITY = args[0] if args else "check"
FRAMES = [int(x) for x in args[1].split(",")] if len(args) > 1 and args[1] != "all" else None
I1 = S.SHOTS["I1"]; I2 = S.SHOTS["I2"]; I3 = S.SHOTS["I3"]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 30
d = L.build_all(sc)
coll = bpy.data.collections.new("People"); sc.collection.children.link(coll)
FZ = L.FLOOR_Z; RAIL = L.RAIL_TOP; RY = L.RAIL_Y; FX = 0.0; Y0 = RY + 0.50          # centred between two railing posts (x = -0.6 / +0.6)

# ------------------------------------------------------------------ Franz: the same takeoff state as shot_GH.py
FS = P.make_franz(coll, "suit", "FranzS"); arm = FS["arm"]; root = FS["root"]
A.reset(arm); C.place_on(FS, FX, Y0, FZ, 0.0); root.rotation_mode = 'XYZ'
M0 = root.matrix_world.copy()
M_ST = Matrix.Translation((0, -0.48, 1.10)) @ M0
piv = Vector((FX, RY, RAIL))
M_T = Matrix.Translation((0, -0.02, -0.10)) @ Matrix.Translation(piv) @ Matrix.Rotation(math.radians(24), 4, 'X') @ Matrix.Translation(-piv) @ M_ST
root.matrix_world = M_T; bpy.context.view_layer.update()
HIP_T = P.wpos(arm, C.pb(arm, "Hips")); Z_HIP0 = HIP_T.z
TK = FL.TAKEOFF
LAND = Vector((FX, HIP_T.y + FL.fall_offset(FL.END + 12, Z_HIP0).y, 0.0))   # where he would come down
json.dump(dict(land=list(LAND)), open(f"{S.ROOT}/full/landing.json", "w"))

def local_frame():
    l = (P.wpos(arm, C.pb(arm, "LeftUpLeg")) - P.wpos(arm, C.pb(arm, "RightUpLeg"))).normalized()
    up = (P.wpos(arm, C.pb(arm, "Spine1")) - P.wpos(arm, C.pb(arm, "Hips"))).normalized()
    return l, up, l.cross(up).normalized()

def fall_pose(f):
    A.reset(arm)
    off = FL.fall_offset(f, Z_HIP0)
    R = Matrix.Rotation(FL.pitch_of(f) - math.radians(24), 4, 'X') @ Matrix.Rotation(FL.yaw_of(f), 4, 'Z')
    root.matrix_world = Matrix.Translation(off) @ Matrix.Translation(HIP_T) @ R @ Matrix.Translation(-HIP_T) @ M_T
    bpy.context.view_layer.update()
    w = FL.wrap_of(f); w = w * w * (3 - 2 * w)
    l, up, fw = local_frame()
    fl = 0.15 * math.sin(f * 0.7) * (1 - w)
    for side, s in (("Left", 1), ("Right", -1)):
        spread = (l * s + up * (0.18 + fl)).normalized()           # arms flung out
        pinned = (-up + l * (s * 0.10) + fw * 0.02).normalized()     # arms pinned at his sides by the silk
        a_dir = spread.lerp(pinned, w).normalized()
        P.aim(arm, C.pb(arm, f"{side}Arm"), a_dir); P.aim(arm, C.pb(arm, f"{side}ForeArm"), a_dir)
        P.aim(arm, C.pb(arm, f"{side}Hand"), a_dir)
        legs_air = (-up + l * (s * 0.12) + fw * 0.2).normalized(); legs_tight = (-up + l * (s * 0.025)).normalized()
        P.aim(arm, C.pb(arm, f"{side}UpLeg"), legs_air.lerp(legs_tight, w))
        shin_air = (-up + l * (s * 0.1) - fw * (0.3 + 0.1 * math.sin(f * 0.5 + s))).normalized()
        P.aim(arm, C.pb(arm, f"{side}Leg"), shin_air.lerp(legs_tight, w))     # knees bend the natural way, then straight
    P.relax_fingers(arm)
    P.aim(arm, C.pb(arm, "Head"), up + fw * (0.2 + 0.3 * w))

for f in list(range(I1[0] - 2, I3[1] + 3, 2)):
    fall_pose(f); A.key_all(arm, root, f)

# ------------------------------------------------------------------ silk wrapping round him
silk = FL.make_silk_obj(coll, "SilkWrap")
for _o in [o for o in A.objs_of("FranzS") if "_silk" in o.name]: _o.hide_render = True; _o.hide_viewport = True   # the silk has left the pack
body_meshes = A.meshes_of("FranzS", exclude=("Footwear",))
def silk_update(f):
    sc.frame_set(f)
    shl = P.wpos(arm, C.pb(arm, "LeftArm")); shr = P.wpos(arm, C.pb(arm, "RightArm"))
    l, up, fw = local_frame()
    chest = P.wpos(arm, C.pb(arm, "Spine2")) + up * 0.28          # from the collar / hood down
    ank = (P.wpos(arm, C.pb(arm, "LeftLeg")) + P.wpos(arm, C.pb(arm, "RightLeg"))) / 2 * 0.25 + (P.wpos(arm, C.pb(arm, "LeftFoot")) + P.wpos(arm, C.pb(arm, "RightFoot"))) / 2 * 0.75
    FL.update_silk(silk, f, shl - fw * 0.20, shr - fw * 0.20, chest, ank, FL.fall_velocity(f, Z_HIP0), body_meshes)

# ------------------------------------------------------------------ the crowd below, behind a rope
crowd = CR.build_crowd(coll, LAND, n=10, radius=6.2, arc=(200, 340), seed=5)
rope = CR.build_rope(coll, LAND, radius=4.8)

# ------------------------------------------------------------------ camera
cam = A.Cam(sc)
def hips(f):
    sc.frame_set(f); return P.wpos(arm, C.pb(arm, "Hips"))
for i, f in enumerate(range(I1[0], I1[1] + 1, 4)):                     # fast orbit round him as the silk wraps
    k = (f - I1[0]) / (I1[1] - I1[0]); a = math.radians(-40 + 300 * k); r = 2.6 - 0.6 * k
    c = hips(f); cam.key(f, c + Vector((r * math.cos(a), r * math.sin(a), 0.5 + 0.6 * math.sin(k * 3))), c, 28)
cam.cut(I1[1] - 1) if False else None
cam.cut(I1[1] - 1)
mid_h = (L.FLOOR_Z) / 2
cam.key(I2[0], (17.0, LAND.y - 31.0, 26.0), Vector((FX, (RY + LAND.y) / 2, mid_h + 1)), 18)           # wide, in front of the tower face
cam.key(I2[1] - 1, (15.0, LAND.y - 28.0, 24.0), Vector((FX, (RY + LAND.y) / 2, mid_h)), 18)
cam.cut(I2[1] - 1)
for f in list(range(I3[0], I3[1], 3)) + [I3[1] - 1]:                                                    # out past the platform edge, looking down at him
    k = (f - I3[0]) / max(1, I3[1] - 1 - I3[0])
    cam.key(f, (FX + 0.5, RY - 3.2, FZ + 0.9 - 0.2 * k), hips(f), 160 - 30 * k)          # past the edge, long lens on him
cam.finish()

# ------------------------------------------------------------------ checks + render
S.setup_render(sc, QUALITY)
ck = S.Checker("I")
for ch in crowd:
    ck.feet.append((ch["name"], A.objs_of(ch["name"]), lambda f: 0.0))
ck.rigs.append(("Franz", arm))
ck.pairs.append(("Silk-Franz", A.meshes_of("FranzS", exclude=("Footwear", "_silk")), [silk]))
def above_ground(f):
    z = S.lowest(A.objs_of("FranzS"), bpy.context.evaluated_depsgraph_get(), mats=None)
    return {"franz_low_m": round(z, 2)}, ([] if z > 1.0 else [f"Franz too close to the ground ({z:.2f} m) before the cut"])
ck.extras.append(above_ground)

def per_frame(f):
    silk_update(f)
    if f % 2 == 0: ck.run(f)
    top = Vector((FX + 0.8, RY, FZ)); bot = Vector((FX + 0.8, LAND.y, 0.0))
    return dict(head=S.screen(sc, cam.cam, P.wpos(arm, C.pb(arm, "Head"), True)), body=S.screen(sc, cam.cam, P.wpos(arm, C.pb(arm, "Hips"))),
                line_top=S.screen(sc, cam.cam, top), line_bot=S.screen(sc, cam.cam, bot))

import os
print("LAND", tuple(round(x, 2) for x in LAND))
if os.environ.get("DEBUG_SILK"):
    for f_ in [int(x) for x in os.environ["DEBUG_SILK"].split(",")]:
        silk_update(f_); bpy.context.view_layer.update()
        for r in S.overlap_detail(A.meshes_of("FranzS", exclude=("Footwear",)), [silk]): print("SILKOVL", f_, r)
        if os.environ.get("DEBUG_AXIS"):
            l_, up_, fw_ = local_frame()
            a_ = P.wpos(arm, C.pb(arm, "Spine2")) + up_ * 0.28; a_ = a_ + (a_ - ((P.wpos(arm, C.pb(arm, "LeftLeg")) + P.wpos(arm, C.pb(arm, "RightLeg"))) / 2 * 0.25 + (P.wpos(arm, C.pb(arm, "LeftFoot")) + P.wpos(arm, C.pb(arm, "RightFoot"))) / 2 * 0.75)).normalized() * 0.05
            b_ = (P.wpos(arm, C.pb(arm, "LeftLeg")) + P.wpos(arm, C.pb(arm, "RightLeg"))) / 2 * 0.25 + (P.wpos(arm, C.pb(arm, "LeftFoot")) + P.wpos(arm, C.pb(arm, "RightFoot"))) / 2 * 0.75
            for r_ in S.overlap_detail(A.meshes_of("FranzS", exclude=("Footwear",)), [silk]):
                c_ = Vector(r_[3]); ax_ = b_ - a_; t_ = (c_ - a_).dot(ax_) / ax_.length_squared
                rr_ = ((c_ - a_) - ax_ * t_).length
                print("AXIS", f_, "t", round(t_, 3), "radial", round(rr_, 3), "axis len", round(ax_.length, 2), "head", tuple(round(x, 2) for x in P.wpos(arm, C.pb(arm, "Head"))), "a", tuple(round(x, 2) for x in a_), "b", tuple(round(x, 2) for x in b_))
        if os.environ.get("DEBUG_DEEP"):
            from mathutils.bvhtree import BVHTree
            dg = bpy.context.evaluated_depsgraph_get()
            for m in A.meshes_of("FranzS", exclude=("Footwear",)):
                if m.hide_render: continue
                vs, fs = S._eval_world(m, dg); bv = BVHTree.FromPolygons(vs, fs)
                sv, sf = S._eval_world(silk, dg); n_in = 0; ex = None
                for p_ in sv:
                    loc, nrm, idx, dist = bv.find_nearest(p_)
                    if loc is not None and dist < 0.05:
                        n_in += 1; ex = (tuple(round(x, 3) for x in p_), round(dist, 3), round((p_ - loc).dot(nrm), 3))
                print("DEEP", f_, m.name, m.material_slots[0].material.name, "silk verts within 5cm:", n_in, "example", ex)
    raise SystemExit
bpy.ops.wm.save_as_mainfile(filepath=f"{S.out_dir(QUALITY)}/shot_I.blend")
for shot in ("I1", "I2", "I3"):
    fr = None if FRAMES is None else [f for f in FRAMES if S.SHOTS[shot][0] <= f < S.SHOTS[shot][1]]
    if fr == []: continue
    S.render_range(sc, shot, QUALITY, per_frame, fr)
ck.save(QUALITY)
