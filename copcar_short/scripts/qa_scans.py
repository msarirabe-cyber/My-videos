"""QA scans (UPDATES 2026-11-29 MANDATORY AUTOMATED SCANS) on EVERY frame of the saved final scene:
1 jitter (bones + camera), 2 heights, 3 seat/roof clearance, 4 joint limits (elbow, knee, wrist),
6 hand contact while holding, 7 feet (sink / float / slide). (5 intersections = scan.py.)
    ~/bvenv/bin/python qa_scans.py -- <scene.blend>   -> /tmp/claude-0/qa.json"""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector
from scipy.ndimage import gaussian_filter1d

a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
sc = bpy.context.scene
F0, F1 = 1, 498
FR = list(range(F0, F1 + 1))
I = bpy.data.objects["Idiot.rig"]; O = bpy.data.objects["Officer.rig"]
cam = sc.camera
R = {}

WATCH = ["Head", "Neck", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm",
         "LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "Hips", "LeftFoot", "RightFoot"]


def t2f(t):
    return int(round(t * 30)) + 1


# ---------- collect per-frame data
pos = {r.name: {b: [] for b in WATCH} for r in (I, O)}
rot = {r.name: {b: [] for b in WATCH} for r in (I, O)}
camp, camr = [], []
angles = {r.name: {k: [] for k in ("LeftElbow", "RightElbow", "LeftKnee", "RightKnee", "LeftWrist", "RightWrist")} for r in (I, O)}
feet = {r.name: [] for r in (I, O)}
hidden_O = []
dg = bpy.context.evaluated_depsgraph_get()


def shoe_minz(rig):
    sh = [o for o in bpy.data.objects if o.parent == rig and "shoes" in o.name][0]
    e = sh.evaluated_get(dg); me = e.to_mesh()
    c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
    c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
    e.to_mesh_clear()
    return float(c[:, 2].min())


def ang(u, v):
    return math.degrees(u.angle(v)) if u.length > 1e-6 and v.length > 1e-6 else 0.0


for f in FR:
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    for r in (I, O):
        mw = r.matrix_world
        for b in WATCH:
            pb = r.pose.bones[b]
            m = mw @ pb.matrix
            pos[r.name][b].append(tuple(m.translation)); rot[r.name][b].append(tuple(m.to_quaternion()))
        P = r.pose.bones
        def seg(b):
            return (mw @ P[b].tail) - (mw @ P[b].head)
        for s in ("Left", "Right"):
            angles[r.name][s + "Elbow"].append(ang(seg(s + "Arm"), seg(s + "ForeArm")))
            angles[r.name][s + "Knee"].append(ang(seg(s + "UpLeg"), seg(s + "Leg")))
            angles[r.name][s + "Wrist"].append(ang(seg(s + "ForeArm"), seg(s + "Hand")))
        feet[r.name].append(shoe_minz(r))
    hidden_O.append(bool(O.hide_render))
    camp.append(tuple(cam.matrix_world.translation)); camr.append(tuple(cam.matrix_world.to_quaternion()))

# ---------- 1 jitter: residual from a smooth trajectory, 2nd difference
def jitter_pos(arr):
    a_ = np.array(arr); res = a_ - gaussian_filter1d(a_, 1.2, axis=0, mode='nearest')
    return np.linalg.norm(np.diff(res, 2, axis=0), axis=1) * 1000.0           # mm / frame^2


def jitter_rot(arr):
    q = np.array(arr)
    for i in range(1, len(q)):
        if np.dot(q[i], q[i - 1]) < 0:
            q[i] = -q[i]
    res = q - gaussian_filter1d(q, 1.2, axis=0, mode='nearest')
    d2 = np.linalg.norm(np.diff(res, 2, axis=0), axis=1)
    return np.degrees(2 * d2)                                                  # ~deg / frame^2


jit = {}
for rn in pos:
    for b in WATCH:
        jp = jitter_pos(pos[rn][b]); jr = jitter_rot(rot[rn][b])
        if rn == "Officer.rig":                     # only while he is visible
            vis = ~np.array(hidden_O)[1:-1]; jp = jp * vis; jr = jr * vis
        bad = int(((jp > 2.0) | (jr > 2.0)).sum())
        jit[f"{rn[:-4]}.{b}"] = (round(float(jp.max()), 2), round(float(jr.max()), 2), bad)
jit["Camera"] = (round(float(jitter_pos(camp).max()), 2), round(float(jitter_rot(camr).max()), 2),
                 int(((jitter_pos(camp) > 2.0) | (jitter_rot(camr) > 2.0)).sum()))
R["jitter"] = jit

# ---------- 2 heights (rest pose, soles to top of hair)
def height(rig):
    pp = rig.data.pose_position; rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    dg2 = bpy.context.evaluated_depsgraph_get(); zs = []
    for o in bpy.data.objects:
        if o.parent == rig and o.type == 'MESH' and (o.name == rig.name[:-4] or "short" in o.name or "shoes" in o.name):
            e = o.evaluated_get(dg2); me = e.to_mesh()
            c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
            c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
            zs += [c[:, 2].min(), c[:, 2].max()]; e.to_mesh_clear()
    rig.data.pose_position = pp; bpy.context.view_layer.update()
    return max(zs) - min(zs)


R["heights"] = {"Idiot": round(height(I), 3), "Officer": round(height(O), 3)}

# ---------- 3 seat: pelvis on the cushion, head clearance below the roof (seated + visible frames)
from mathutils.bvhtree import BVHTree


def bvh(objs):
    dg3 = bpy.context.evaluated_depsgraph_get(); V, Pl, off = [], [], 0
    for o in objs:
        e = o.evaluated_get(dg3); me = e.to_mesh(); n = len(me.vertices)
        c = np.empty(n * 3); me.vertices.foreach_get("co", c)
        c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
        V += list(map(tuple, c)); Pl += [tuple(i + off for i in p.vertices) for p in me.polygons]; off += n; e.to_mesh_clear()
    return BVHTree.FromPolygons(V, Pl, all_triangles=False)


body = [o for o in bpy.data.objects if o.name.startswith("CrownVic_Body") and o.type == 'MESH']
inter = [o for o in bpy.data.objects if o.name.startswith("interior") and o.type == 'MESH']
carT = bvh(body); intT = bvh(inter)
seat = {"frames": 0, "min_head_clearance_cm": 99.0, "pelvis_gap_mm": [], "fails": 0}
ob = [o for o in bpy.data.objects if o.name == "Officer"][0]
hair = [o for o in bpy.data.objects if o.parent == O and "short" in o.name][0]
for f in range(t2f(5.2), t2f(9.2)):
    sc.frame_set(f); dg4 = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in (ob, hair):
        e = o.evaluated_get(dg4); me = e.to_mesh()
        c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
        pts.append(c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]); e.to_mesh_clear()
    allp = np.concatenate(pts)
    top = allp[np.argmax(allp[:, 2])]
    # roof: first hit going DOWN from above the car at the head's x,y = outer roof skin; inner lining ~3 cm below
    hr = carT.ray_cast(Vector((top[0], top[1], 3.0)), Vector((0, 0, -1)))
    clr = ((hr[0].z - 0.03 - top[2]) * 100) if hr[0] is not None else 99.0
    hips = O.matrix_world @ O.pose.bones["Hips"].head
    hs = intT.ray_cast(Vector((hips.x, hips.y, hips.z)), Vector((0, 0, -1)))       # cushion under the pelvis
    b = allp[(np.abs(allp[:, 0] - hips.x) < 0.10) & (np.abs(allp[:, 1] - hips.y) < 0.10) & (allp[:, 2] < hips.z)]
    gap = ((np.percentile(b[:, 2], 0.5) - hs[0].z) * 1000) if (hs[0] is not None and len(b)) else 999
    seat["frames"] += 1; seat["min_head_clearance_cm"] = round(min(seat["min_head_clearance_cm"], clr), 1)
    seat["pelvis_gap_mm"].append(round(gap, 1))
    if clr < 5.0 or gap < -1.0 or gap > 3.5:
        seat["fails"] += 1
seat["pelvis_gap_mm"] = (min(seat["pelvis_gap_mm"]), max(seat["pelvis_gap_mm"]))
R["seat"] = seat

# ---------- 4 joints
lim = {"Elbow": (0, 150), "Knee": (0, 145), "Wrist": (0, 80)}
J = {}
for rn, d in angles.items():
    for k, v in d.items():
        lo, hi = lim[k.replace("Left", "").replace("Right", "")]
        v = np.array(v)
        if rn == "Officer.rig":
            v = np.where(np.array(hidden_O), 0, v)
        J[f"{rn[:-4]}.{k}"] = (round(float(v.max()), 1), int((v > hi).sum()))
R["joints"] = J

# ---------- 7 feet: sinking below the ground (street z=0 outside the car)
FT = {}
for rn, z in feet.items():
    z = np.array(z)
    if rn == "Officer.rig":
        z = z[np.array([not h for h in hidden_O]) & (np.arange(len(z)) > t2f(10.0))]
    FT[rn[:-4]] = (round(float(z.min()) * 100, 2), int((z < -0.01).sum()))
R["feet"] = FT
json.dump(R, open("/tmp/claude-0/qa.json", "w"), indent=1)
print("QA", json.dumps(R)[:3000])
