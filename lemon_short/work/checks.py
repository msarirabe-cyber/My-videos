"""Scripted physical checks on the baked film: feet height, resting props, mesh intersections, joint limits.
usage: python3 checks.py <film.blend> <step> -> work/check_report.json"""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
blend, step = sys.argv[1], int(sys.argv[2])
bpy.ops.wm.open_mainfile(filepath=blend)
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
from lib import canon
sc = bpy.context.scene; FPS = 24
CHARS = {}
for col in bpy.data.collections:
    if col.name.startswith("C_"):
        arm = [o for o in col.all_objects if o.type == "ARMATURE"][0]
        CHARS[col.name[2:]] = dict(arm=arm, meshes=[o for o in col.all_objects if o.type == "MESH" and o.find_armature() == arm],
                                   bmap={canon(b.name): b.name for b in arm.data.bones})
SKIP = ("floor", "ground", "_ceil", "panel", "_pl", "light", "line", "chart", "sign", "poster", "_win", "window", "backdrop", "hill", "house", "tower",
        "river", "confluence", "_m", "st_road", "st_walk", "outside", "dream_", "led", "seccam", "glass_top", "bulb", "shade", "rope")
STATIC = []
for o in bpy.data.collections["SETS"].all_objects:
    if o.type != "MESH" or any(k in o.name for k in SKIP): continue
    STATIC.append(o)
SB = {o.name: (np.array(o.matrix_world.inverted()), np.array([list(c) for c in o.bound_box])) for o in STATIC}
SC = {o.name: np.array(o.matrix_world @ Vector([sum(c[i] for c in o.bound_box) / 8 for i in range(3)])) for o in STATIC}
FLOOR_Z = lambda p: 0.12 if 7990 < p[1] < 8010 else 0.0      # street sidewalk vs. interior floors
def verts(o, dg):
    ev = o.evaluated_get(dg); me = ev.to_mesh(); n = len(me.vertices)
    a = np.empty(n * 3); me.vertices.foreach_get("co", a); a = a.reshape(-1, 3)
    M = np.array(o.matrix_world); a = a @ M[:3, :3].T + M[:3, 3]; ev.to_mesh_clear(); return a
def bw(ch, cn, tail=False):
    pb = ch["arm"].pose.bones[ch["bmap"][cn]]; return ch["arm"].matrix_world @ (pb.tail if tail else pb.head)
def bdir(ch, cn): return (bw(ch, cn, True) - bw(ch, cn)).normalized()
def bend(ch, parent, child):
    a, b = bdir(ch, parent), bdir(ch, child); ang = math.degrees(a.angle(b))
    pb = ch["arm"].pose.bones[ch["bmap"][parent]]; Mi = (ch["arm"].matrix_world.to_3x3() @ pb.matrix.to_3x3()).inverted()
    return ang, (Mi @ a.cross(b)).normalized() if ang > 1 else Vector()
JOINTS = [("LeftArm", "LeftForeArm", 155, "elbow"), ("RightArm", "RightForeArm", 155, "elbow"),
          ("LeftUpLeg", "LeftLeg", 160, "knee"), ("RightUpLeg", "RightLeg", 160, "knee"), ("Spine2", "Neck", 60, "neck"), ("Neck", "Head", 65, "head")]
PROPS = ["mugboard", "lemon_hand", "brush", "polaroid", "photo", "pistol", "money_bag", "cuffs", "newspaper", "marker", "phone"]
report = dict(feet=[], rest=[], inter=[], joints=[], summary={})
frames = list(range(1, sc.frame_end + 1, step))
def vis(o): return not o.hide_render
axes = {}
for f in frames[::3]:
    sc.frame_set(f)
    for nm, ch in CHARS.items():
        if not any(vis(m) for m in ch["meshes"]): continue
        for p, c, lim, kind in JOINTS:
            ang, ax = bend(ch, p, c)
            if ang > 25: axes.setdefault((nm, p), []).append(ax)
ref = {k: sum(v, Vector()).normalized() for k, v in axes.items()}
for f in frames:
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    V = {}
    for nm, ch in CHARS.items():
        ms = [m for m in ch["meshes"] if vis(m)]
        if not ms: continue
        V[nm] = {m.name: verts(m, dg) for m in ms}
        allv = np.concatenate(list(V[nm].values())); cen = allv.mean(0)
        shoe = [m for m in ms if any(s and ("sneakers" in s.name or "shoe_" in s.name) for s in m.data.materials)]
        fz = np.concatenate([V[nm][m.name] for m in shoe])[:, 2].min() if shoe else allv[:, 2].min()
        fl = FLOOR_Z(cen)
        if abs(fz - fl) > 0.03: report["feet"].append([f, nm, round(float(fz - fl), 3)])
        # penetration into nearby set pieces (oriented boxes)
        for sn, (Mi, bb) in SB.items():
            if np.linalg.norm(SC[sn][:2] - cen[:2]) > 3.0: continue
            loc = allv @ Mi[:3, :3].T + Mi[:3, 3]; lo, hi = bb.min(0), bb.max(0)
            ins = np.all((loc > lo) & (loc < hi), 1)
            if ins.any():
                sz = (hi - lo); p = loc[ins]; depth = (np.minimum(p - lo, hi - p) * (np.linalg.norm(np.array(bpy.data.objects[sn].matrix_world.to_3x3()), axis=0))).min(1).max()
                if depth > 0.015: report["inter"].append([f, nm, sn, round(float(depth), 3), int(ins.sum())])
        for p_, c_, lim, kind in JOINTS:
            ang, ax = bend(ch, p_, c_); r = ref.get((nm, p_))
            wrong = r is not None and ang > 20 and kind in ("elbow", "knee") and ax.dot(r) < -0.3
            if ang > lim or wrong: report["joints"].append([f, nm, kind + "_" + p_[:1], round(ang, 1), "WRONG-DIR" if wrong else "over-limit"])
    names = list(V)
    for i in range(len(names)):
        for j in range(len(names)):
            if i == j: continue
            A = np.concatenate(list(V[names[i]].values())); B = np.concatenate(list(V[names[j]].values()))
            if np.linalg.norm(A.mean(0) - B.mean(0)) > 2.5: continue
            n_in = 0
            for m in [bpy.data.objects[k] for k in V[names[j]]]:
                bvh = BVHTree.FromObject(m, dg); Mi = m.matrix_world.inverted()
                for p in A[::7]:
                    q = Mi @ Vector(p); loc, nor, idx, dist = bvh.find_nearest(q, 0.03)
                    if loc is not None and (q - loc).dot(nor) < -0.012: n_in += 1
            if n_in > 3: report["inter"].append([f, names[i], names[j], "pts_inside", n_in])
    # held props vs bodies: vertices inside the prop's boxes (grips allow a few)
    for pn in PROPS:
        po = bpy.data.objects.get(pn)
        if not po: continue
        kids = [k for k in [po] + list(po.children_recursive) if k.type == "MESH" and vis(k)]
        for nm in V:
            for mn, a in V[nm].items():
                for k in kids:
                    Mi = np.array(k.matrix_world.inverted()); loc = a @ Mi[:3, :3].T + Mi[:3, 3]
                    bb = np.array([list(c) for c in k.bound_box]); lo, hi = bb.min(0), bb.max(0)
                    if np.linalg.norm(np.array(k.matrix_world.translation) - a.mean(0)) > 2.0: continue
                    ins = np.all((loc > lo + 0.003) & (loc < hi - 0.003), 1)
                    if ins.sum() > 30: report["inter"].append([f, nm + ":" + mn, k.name, "verts_in_prop", int(ins.sum())])
    # resting props
    for pn, z0 in (("paper_flat", 0.762), ("money_bag", 1.075)):
        o = bpy.data.objects.get(pn)
        if o and vis(o):
            lo = min((o.matrix_world @ Vector(c)).z for c in o.bound_box)
            if pn == "money_bag" and lo > 1.2: continue
            if abs(lo - z0) > 0.006: report["rest"].append([f, pn, round(lo, 3)])
    if f % 96 == 1: print("checked", f, flush=True)
for k in ("feet", "rest", "inter", "joints"): report["summary"][k] = len(report[k])
json.dump(report, open("/home/user/My-videos/lemon_short/work/check_report.json", "w"), indent=0)
print("SUMMARY", report["summary"])
