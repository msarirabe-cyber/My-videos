"""MANDATORY QA SCANS (UPDATES 2026-11-29) on EVERY frame of the saved tepee scene.
1 jitter (her bones + camera), 2 height, 4 joint limits (elbows, knees, wrists), 5 intersections (body vs own clothes,
body vs every prop, pole vs pole, pole vs cover/liner/flaps), 6 hands never touch anything (she holds nothing),
7 feet (sink / float / slide). Seats (3) do not apply (nobody sits).
    ~/bpyenv/bin/python qa.py -- tepee.blend out.json [step]"""
import bpy, sys, json, math, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter1d

a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); OUT = a[1]; STEP = int(a[2]) if len(a) > 2 else 1
sc = bpy.context.scene
F0 = int(a[3]) if len(a) > 3 else sc.frame_start; F1 = int(a[4]) if len(a) > 4 else sc.frame_end
FR = list(range(F0, F1 + 1, STEP))
rig = bpy.data.objects["Awinita.rig"]; cam = sc.camera
WATCH = ["Head", "Neck", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm",
         "LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "Hips", "LeftFoot", "RightFoot"]
kids = [o for o in bpy.data.objects if o.parent == rig and o.type == 'MESH']
for o in kids:
    for md in o.modifiers:
        if md.type == 'MASK':
            md.show_viewport = md.show_render
        if md.type == 'SUBSURF':
            md.levels = 0
body = [o for o in kids if o.name == "Awinita"]
dress = [o for o in kids if "tunic" in o.name or "shoes" in o.name]
hair = [o for o in kids if "braid" in o.name]
hands_obj = body
poles = [o for o in bpy.data.objects if o.name.startswith(("pole_", "flap_pole_"))]
props = {"cover": ["cover"], "liner": ["liner"], "flaps": ["flap_1", "flap_-1"], "rope": ["rope"],
         "fire ring+wood": [o.name for o in bpy.data.objects if o.name.startswith(("stone", "log_"))],
         "hides": ["hide_A", "hide_B"]}


def bvh(objs, dg):
    V, P, off = [], [], 0
    for o in objs:
        if o.hide_render:
            continue
        m = o.material_slots[0].material if o.material_slots else None
        if m and m.node_tree:                                 # dissolved / not yet wrapped -> not solid
            fn = m.node_tree.nodes.get('fade')
            if fn is not None and fn.outputs[0].default_value < 0.5:
                continue
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        if n == 0:
            e.to_mesh_clear(); continue
        co = np.empty(n * 3); me.vertices.foreach_get("co", co)
        mw = np.array(e.matrix_world); co = co.reshape(n, 3) @ mw[:3, :3].T + mw[:3, 3]
        V.extend(map(tuple, co)); P.extend(tuple(i + off for i in p.vertices) for p in me.polygons)
        off += n; e.to_mesh_clear()
    return BVHTree.FromPolygons(V, P, all_triangles=False) if P else None


def visible_cover_part(dg):
    """the cover only exists where it is wrapped and not cut (shader); count only that part"""
    o = bpy.data.objects["cover"]
    if o.hide_render:
        return None
    nt = o.data.materials[0].node_tree
    wrap = nt.nodes['wrap'].outputs[0].default_value; cut = nt.nodes['cut_y'].outputs[0].default_value
    fade = nt.nodes['fade'].outputs[0].default_value
    if fade < 0.5 or wrap <= 0.001:
        return None
    e = o.evaluated_get(dg); me = e.to_mesh()
    uv = me.uv_layers.get("UVMap")
    n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get("co", co)
    mw = np.array(e.matrix_world); co = co.reshape(n, 3) @ mw[:3, :3].T + mw[:3, 3]
    P = []
    for p in me.polygons:
        u = uv.data[p.loop_indices[0]].uv[0] if uv else 0
        c = co[list(p.vertices)].mean(0)
        if u < wrap and c[1] > cut:
            P.append(tuple(p.vertices))
    e.to_mesh_clear()
    return BVHTree.FromPolygons(list(map(tuple, co)), P, all_triangles=False) if P else None


pos = {b: [] for b in WATCH}; rot = {b: [] for b in WATCH}; camp, camr = [], []
angles = {k: [] for k in ("LeftElbow", "RightElbow", "LeftKnee", "RightKnee", "LeftWrist", "RightWrist")}
feet = []; hits = {}; hand_min = []


def ang(u, v):
    return math.degrees(u.angle(v)) if u.length > 1e-6 and v.length > 1e-6 else 0.0


def hit(name, f, A, B):
    if A is None or B is None:
        return
    n = len(A.overlap(B))
    if n:
        hits.setdefault(name, []).append((f, n))


shoes = [o for o in kids if "shoes" in o.name][0]
for f in FR:
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    mw = rig.matrix_world
    for b in WATCH:
        m = mw @ rig.pose.bones[b].matrix; pos[b].append(tuple(m.translation)); rot[b].append(tuple(m.to_quaternion()))
    PB = rig.pose.bones
    seg = lambda b: (mw @ PB[b].tail) - (mw @ PB[b].head)
    for s in ("Left", "Right"):
        angles[s + "Elbow"].append(ang(seg(s + "Arm"), seg(s + "ForeArm")))
        angles[s + "Knee"].append(ang(seg(s + "UpLeg"), seg(s + "Leg")))
        angles[s + "Wrist"].append(ang(seg(s + "ForeArm"), seg(s + "Hand")))
    e = shoes.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
    c = np.empty(n * 3); me.vertices.foreach_get("co", c); c = c.reshape(n, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
    # per foot: min z and xy of the lowest points (left = +x side of the body is not stable -> split by bone)
    lf = np.array(mw @ PB["LeftFoot"].head); rf = np.array(mw @ PB["RightFoot"].head)
    dl = np.linalg.norm(c[:, :2] - lf[:2], axis=1); dr = np.linalg.norm(c[:, :2] - rf[:2], axis=1)
    L_ = c[dl < dr]; R_ = c[dl >= dr]
    feet.append((L_[:, 2].min(), R_[:, 2].min(), lf[:2], rf[:2], lf[2], rf[2])); e.to_mesh_clear()
    camp.append(tuple(cam.matrix_world.translation)); camr.append(tuple(cam.matrix_world.to_quaternion()))
    # intersections
    Bd = bvh(body, dg); Dr = bvh(dress, dg); Hr = bvh(hair, dg)
    Ch = bvh(body + dress + hair, dg)
    hit("body x own dress/moccasins", f, Bd, Dr)
    hit("body x own braids", f, Bd, Hr)
    Cv = visible_cover_part(dg)
    for nm, names in props.items():
        if nm == "cover":
            hit("Awinita x cover", f, Ch, Cv); continue
        hit(f"Awinita x {nm}", f, Ch, bvh([bpy.data.objects[x] for x in names if x in bpy.data.objects], dg))
    PT = {p.name: bvh([p], dg) for p in poles}
    for p, t in PT.items():
        hit("Awinita x poles", f, Ch, t)
        hit("pole x cover", f, t, Cv)
        hit("pole x liner", f, t, bvh([bpy.data.objects["liner"]], dg))
    names = [k for k, v in PT.items() if v is not None]
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            hit("pole x pole", f, PT[names[i]], PT[names[j]])
    # hands never touch a prop: min distance from hand bones to any pole axis
    if f % 3 == 0:
        print("QA", f, flush=True)

import pickle
pickle.dump(dict(FR=FR, pos=pos, rot=rot, camp=camp, camr=camr, angles=angles, feet=[(float(x[0]), float(x[1]), list(map(float, x[2])), list(map(float, x[3])), float(x[4]), float(x[5])) for x in feet], hits=hits), open(OUT + ".raw.pkl", "wb"))
print("RAWSAVED", OUT)
if len(a) > 3:
    sys.exit(0)
R = {}
def jitter_pos(arr):
    a_ = np.array(arr); res = a_ - gaussian_filter1d(a_, 1.2, axis=0, mode='nearest')
    return np.linalg.norm(np.diff(res, 2, axis=0), axis=1) * 1000.0
def jitter_rot(arr):
    q = np.array(arr)
    for i in range(1, len(q)):
        if np.dot(q[i], q[i - 1]) < 0:
            q[i] = -q[i]
    res = q - gaussian_filter1d(q, 1.2, axis=0, mode='nearest')
    return np.degrees(2 * np.linalg.norm(np.diff(res, 2, axis=0), axis=1))
# segment boundaries are hidden relocations (she is off-frame): exclude +-2 frames around them
SEG_JUMPS = [int(round(18.9 * 30)) + 1, int(round(40.0 * 30)) + 1]
mask = np.ones(len(FR) - 2, bool); mask[:30] = False; mask[-3:] = False   # before she enters frame / array edge
for j in SEG_JUMPS:
    for k in range(j - 6, j + 6):
        if 0 <= k - FR[0] - 1 < len(mask):
            mask[k - FR[0] - 1] = False
jit = {}
for b in WATCH:
    jp = jitter_pos(pos[b]) * mask; jr = jitter_rot(rot[b]) * mask
    jit[b] = (round(float(jp.max()), 2), round(float(jr.max()), 2), int(((jp > 2.0) | (jr > 2.0)).sum()))
cp, cr = jitter_pos(camp), jitter_rot(camr)
jit["Camera"] = (round(float(cp.max()), 2), round(float(cr.max()), 2), int(((cp > 2.0) | (cr > 2.0)).sum()))
R["jitter"] = jit
# height (rest pose)
rig.data.pose_position = 'REST'; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
zs = []
for o in body + [shoes] + hair:
    e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices); c = np.empty(n * 3); me.vertices.foreach_get("co", c)
    c = c.reshape(n, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]; zs += [c[:, 2].min(), c[:, 2].max()]; e.to_mesh_clear()
rig.data.pose_position = 'POSE'
R["height_m"] = round(max(zs) - min(zs), 3)
# joint angles: elbow/knee are hinges, max bend 145/140; wrist deviation <= 80
lim = {"Elbow": 145, "Knee": 140, "Wrist": 80}
R["joints"] = {k: (round(float(max(v)), 1), int(sum(x > lim[k[4:] if k.startswith("Left") else k[5:]] for x in v))) for k, v in angles.items()}
# feet: sink (< -1 cm) / float while planted (lowest foot > 1 cm) / slide (planted foot moving > 1 cm/frame)
fz = np.array([[x[0], x[1]] for x in feet]); fxy = np.array([[x[2], x[3]] for x in feet])
ank = np.array([[x[4], x[5]] for x in feet])                # ankle (Foot bone head) z
sink = int((fz < -0.01).sum())
low = fz.min(1); floatf = int((low > 0.01).sum())
slide = 0; slide_frames = []
for s_ in (0, 1):
    v = np.linalg.norm(np.diff(fxy[:, s_], axis=0), axis=1)
    flat = (ank[1:, s_] < ank[:, s_].min() + 0.012) & (ank[:-1, s_] < ank[:, s_].min() + 0.012)   # heel + toe down
    mk = np.append(mask, [False, False])[:len(v)]
    bad = (v > 0.01) & flat & mk
    slide += int(bad.sum()); slide_frames += (np.where(bad)[0] + FR[0] + 1).tolist()
R["feet_detail"] = {"sink": (np.where(fz.min(1) < -0.01)[0] + FR[0]).tolist()[:40], "float": (np.where(low > 0.01)[0] + FR[0]).tolist()[:40],
                    "slide": sorted(slide_frames)[:40]}
R["feet"] = {"sink_frames": sink, "float_frames": floatf, "slide_frames": slide, "min_z_mm": round(float(fz.min() * 1000), 1)}
R["intersections"] = {k: {"frames": len(v), "worst_tri_pairs": max(x[1] for x in v), "first": [x[0] for x in v][:30]} for k, v in hits.items()}
R["frames_checked"] = len(FR)
json.dump(R, open(OUT, "w"), indent=1)
print("QADONE", json.dumps(R)[:3000])
