"""Scripted physical checks on the baked film: feet height, resting props, intersections, joint limits.
usage: python3 checks.py <film.blend> <step> -> work/check_report.json"""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
blend, step = sys.argv[1], int(sys.argv[2])
bpy.ops.wm.open_mainfile(filepath=blend)
sys.path.insert(0, "/home/user/My-videos/gas_short/work")
from lib import canon
sc = bpy.context.scene
FPS = 24
CHARS = {}
for col in bpy.data.collections:
    if col.name.startswith("C_"):
        arm = [o for o in col.all_objects if o.type == "ARMATURE"][0]
        meshes = [o for o in col.all_objects if o.type == "MESH" and o.find_armature() == arm and not o.hide_render or (o.type == "MESH" and o.find_armature() == arm)]
        CHARS[col.name[2:]] = dict(arm=arm, meshes=[m for m in meshes if m.find_armature() == arm],
                                   bmap={canon(b.name): b.name for b in arm.data.bones})
STATIC = ["s1_counter", "s1_countertop", "stool_seat", "stool_leg", "reg_body", "reg_base", "s1_shelf1.6", "s1_shelf3.8", "s1_back", "s1_sideL",
          "s1_sideR", "s1_fridge", "s1_backshelf", "foot_rail", "s1_coffee_table", "s1_f_low_l", "s1_f_low_r", "s1_f_col-1.0", "s1_f_col0.7"]
boxes = {}
for n in STATIC:
    o = bpy.data.objects.get(n)
    if not o: continue
    pts = np.array([o.matrix_world @ Vector(c) for c in o.bound_box]); boxes[n] = (pts.min(0), pts.max(0))
def verts(o, dg):
    ev = o.evaluated_get(dg); me = ev.to_mesh(); n = len(me.vertices)
    a = np.empty(n * 3); me.vertices.foreach_get("co", a); a = a.reshape(-1, 3)
    M = np.array(o.matrix_world); a = a @ M[:3, :3].T + M[:3, 3]; ev.to_mesh_clear(); return a
def visible(o): return not o.hide_render
def bw(ch, cn, tail=False):
    pb = ch["arm"].pose.bones[ch["bmap"][cn]]; return ch["arm"].matrix_world @ (pb.tail if tail else pb.head)
def bdir(ch, cn): return (bw(ch, cn, True) - bw(ch, cn)).normalized()
def bend(ch, parent, child):
    a, b = bdir(ch, parent), bdir(ch, child); ang = math.degrees(a.angle(b))
    # bend axis in the parent bone's frame -> sign of flexion
    pb = ch["arm"].pose.bones[ch["bmap"][parent]]; Mi = (ch["arm"].matrix_world.to_3x3() @ pb.matrix.to_3x3()).inverted()
    return ang, (Mi @ a.cross(b)).normalized() if ang > 1 else Vector()
JOINTS = [("LeftArm", "LeftForeArm", 155, "elbow"), ("RightArm", "RightForeArm", 155, "elbow"),
          ("LeftUpLeg", "LeftLeg", 160, "knee"), ("RightUpLeg", "RightLeg", 160, "knee"), ("Spine2", "Neck", 60, "neck"), ("Neck", "Head", 60, "head")]
# reference flexion axes from natural motion (sit action for the clerk rig, walk for others) = first frame where bend > 20
ref = {}
report = dict(feet=[], rest=[], inter=[], joints=[], summary={})
frames = list(range(1, sc.frame_end + 1, step))
# first pass: collect bend axes to find each joint's dominant (natural) flexion direction
axes = {}
for f in frames:
    sc.frame_set(f)
    for nm, ch in CHARS.items():
        if not any(visible(m) for m in ch["meshes"]): continue
        for p, c, lim, kind in JOINTS:
            ang, ax = bend(ch, p, c)
            if ang > 25: axes.setdefault((nm, p), []).append(ax)
for k, v in axes.items(): ref[k] = sum(v, Vector()).normalized()
for f in frames:
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); t = (f - 1) / FPS
    V = {}
    for nm, ch in CHARS.items():
        ms = [m for m in ch["meshes"] if visible(m)]
        if not ms: continue
        V[nm] = {m.name: verts(m, dg) for m in ms}
        allv = np.concatenate(list(V[nm].values()))
        # feet
        shoe = [m for m in ms if any(s and ("Footwear" in s.name or "Shoes" in s.name or "mshoes" in s.name) for s in m.data.materials)]
        if nm == "manager": fz = allv[:, 2].min()
        elif shoe: fz = np.concatenate([V[nm][m.name] for m in shoe])[:, 2].min()
        else: fz = allv[:, 2].min()
        if nm == "clerk":
            rail = bpy.data.objects["foot_rail"]; rail_top = (rail.matrix_world.translation.z + 0.022)
            if abs(fz - rail_top) > 0.03 and abs(fz) > 0.03: report["feet"].append([f, nm, round(float(fz), 3), "rail_top=%.3f" % rail_top])
        elif fz > 0.03 or fz < -0.03: report["feet"].append([f, nm, round(float(fz), 3)])
        # penetration into static boxes
        for bn, (lo, hi) in boxes.items():
            inside = np.all((allv > lo) & (allv < hi), 1)
            if inside.any():
                p = allv[inside]; depth = np.minimum(p - lo, hi - p).min(1).max()
                if depth > 0.015: report["inter"].append([f, nm, bn, round(float(depth), 3), int(inside.sum())])
        # joints
        for p_, c_, lim, kind in JOINTS:
            ang, ax = bend(CHARS[nm], p_, c_)
            r = ref.get((nm, p_))
            wrong = r is not None and ang > 15 and kind in ("elbow", "knee") and ax.dot(r) < -0.3
            if ang > lim or wrong: report["joints"].append([f, nm, kind + ("_" + p_[:1]), round(ang, 1), "WRONG-DIR" if wrong else "over-limit"])
    # character vs character
    names = list(V)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            A = np.concatenate(list(V[names[i]].values())); B = np.concatenate(list(V[names[j]].values()))
            if np.linalg.norm(A.mean(0) - B.mean(0)) > 3: continue
            ch = CHARS[names[j]]; dgo = []
            n_in = 0
            for m in [bpy.data.objects[k] for k in V[names[j]]]:
                bvh = BVHTree.FromObject(m, dg)
                Mi = m.matrix_world.inverted()
                for p in A[::7]:
                    loc, nor, idx, dist = bvh.find_nearest(Mi @ Vector(p), 0.03)
                    if loc is not None and (Mi @ Vector(p) - loc).dot(nor) < -0.012: n_in += 1
            if n_in > 3: report["inter"].append([f, names[i], names[j], "pts_inside", n_in])
    # held / carried props vs bodies (oriented box test in prop space; hands excluded)
    for pn in ("duffel", "cup", "sign", "cash_in_hand"):
        po = bpy.data.objects.get(pn)
        if not po or po.matrix_world.translation.y < -150: continue
        kids = [po] + [c for c in po.children_recursive if c.type == "MESH"]
        for nm in V:
            for mn, a in V[nm].items():
                mo = bpy.data.objects[mn]
                for k in kids:
                    if k.type != "MESH": continue
                    Mi = np.array(k.matrix_world.inverted()); loc = a @ Mi[:3, :3].T + Mi[:3, 3]
                    bb = np.array([list(c) for c in k.bound_box]); lo, hi = bb.min(0), bb.max(0)
                    ins = np.all((loc > lo + 0.004) & (loc < hi - 0.004), 1)
                    grip = pn == "cash_in_hand" or k.name.startswith("duffel_handle") or (pn == "cup" and nm == "clerk")
                    if ins.sum() > (400 if grip else 25): report["inter"].append([f, nm + ":" + mn, k.name, "verts_in_prop", int(ins.sum())])
    # resting props
    cup = bpy.data.objects["cup"]; z = cup.matrix_world.translation.z
    if abs(z - 1.0) > 0.005 and abs(z - 1.0) < 0.15 and (cup.matrix_world.translation - Vector((20.72, -3.32, 1.0))).length < 0.01: report["rest"].append([f, "cup", z])
    bag = bpy.data.objects["duffel"]; bp_ = bag.matrix_world.translation
    if 19.5 < bp_.x < 21 and -3 < bp_.y < -1 and abs(bp_.z - 1.0) > 0.005 and bp_.z < 1.2: report["rest"].append([f, "bag_on_counter", bp_.z])
    if f % 48 == 1: print("checked", f, flush=True)
for k in ("feet", "rest", "inter", "joints"):
    report["summary"][k] = len(report[k])
json.dump(report, open("/home/user/My-videos/gas_short/work/check_report.json", "w"), indent=0)
print("SUMMARY", report["summary"])
