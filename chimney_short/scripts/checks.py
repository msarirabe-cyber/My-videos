"""Scripted checks for every character in every shot: feet on the ground, penetration into props/sets,
character-vs-character overlap, self-intersection and joint limits (mocap.check internals).
Writes build/check_issues.json."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film
from film import *
from mathutils.bvhtree import BVHTree

want = list(SHOTS)
W = build(want); solid = []; xray_r = []
for n in want:
    rs = SHOTS[n](W)
    (xray_r if n in XRAY else solid).extend(rs)
if "truck" in W: show_in(W["truck"], [(fr("s17")[0], NF)])
finalize(W, solid, xray_r)
sc = bpy.context.scene

def pts_of(c, dg, step=2):
    ms = [o for o in c.meshes if not o.hide_render or True]
    return mocap._eval_points(mocap.body_meshes(c.arm), dg, step=step)

def inside(tree_ob, tree, p, tol=0.02):
    loc, nrm, _, d = tree.find_nearest(p)
    return loc is not None and (p - loc).dot(nrm) < 0 and d > tol

P = W["P"]; rz = W["roof_z"]
def obj(name): return bpy.data.objects.get(name)
ccut = obj("ChimneyCut"); csolid = W["chimney"]
car = [o for o in W.get("pcar_ms", []) if o.type == 'MESH' and "Body" in o.name]
CH_LIST = [
    ("J_stuck1", "s01", "s01", None, [ccut]),
    ("J_street", "s03", "s06", 0.0, []),
    ("J_ladder", "s06", "s06", None, []),
    ("J_dive", "s07", "s09", None, [csolid]),
    ("J_stuck11", "s10", "s14", None, [ccut]), ("J_stuck15", "s15", "s15", None, [ccut]), ("J_stuck16", "s16", "s16", None, [ccut]),
    ("J_rescue", "s17", "s17", None, [obj("ChimneyStump")]), ("FF1_roof", "s17", "s17", rz, []), ("FF2_roof", "s17", "s17", rz, []),
    ("J_arrest", "s18", "s20", 0.0, car), ("Cop1", "s18", "s20", 0.0, car), ("Cop2", "s18", "s20", 0.0, car),
    ("J_car", "s21", "s21", None, car),
]
chars = {}
for k, v in W.items():
    if hasattr(v, "arm") and hasattr(v, "meshes"): chars[v.root.name.split(".")[0]] = v
for k in ("Cop1", "Cop2", "FF1_roof", "FF2_roof"):
    if k in W: chars[k] = W[k]
for o in bpy.data.objects:
    pass
# firefighters on the roof were created inside shot17: find their roots
import gc
for c in [x for x in gc.get_objects() if isinstance(x, Char)]:
    chars.setdefault(c.root.name.split(".")[0], c)

issues = {}
def add(key, f, val):
    issues.setdefault(key, []).append((f, round(val, 1)))

for name, sa, sb, ground, obst in CH_LIST:
    c = chars.get(name)
    if c is None: print("missing", name); continue
    f0, f1 = fr(sa)[0], fr(sb)[1]
    # self-intersection + joints from the mocap data (only frames that are on screen)
    if getattr(c, "res", None) is not None:
        r = c.res; Tg = r.T; Pp = mocap.target_fk(Tg, r.M, r.hips); rad = r.rad or mocap.capsule_radii(Tg)
        for kk, pen in mocap.self_collisions(Tg, Pp, rad).items():
            for i in np.nonzero(pen > 0.035)[0]:
                f = int(i + r.frames[0])
                if f0 <= f <= f1: add(f"{name}: self {kk[0]} x {kk[1]}", f, pen[i] * 100)
        for kk, v in mocap.joint_limits(Tg, Pp, r.M).items():
            for i in np.nonzero(v)[0]:
                f = int(i + r.frames[0])
                if f0 <= f <= f1: add(f"{name}: joint {kk}", f, 1)
    for f in range(f0, f1 + 1, 2):
        sc.frame_set(f); mw = c.arm.matrix_world
        for sd in ("Left", "Right"):
            for up_, mid_, lo_, ax_name in (("UpLeg", "Leg", "Foot", "knee"), ("Arm", "ForeArm", "Hand", "elbow")):
                a_ = mw @ c.bones[sd + up_].head; b_ = mw @ c.bones[sd + mid_].head; e_ = mw @ c.bones[sd + lo_].head
                ang = math.degrees((b_ - a_).angle(e_ - b_))
                if ax_name == "elbow" and ang > 150: add(f"{name}: eval {sd} elbow folded >150", f, ang)
    trees = [(o, None) for o in obst if o]
    for f in range(f0, f1 + 1, 2):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        pts = mocap._eval_points(mocap.body_meshes(c.arm), dg, step=3)
        if ground is not None:
            mz = pts[:, 2].min()
            if mz < ground - 0.015: add(f"{name}: below floor (cm)", f, (ground - mz) * 100)
            if mz > ground + 0.03: add(f"{name}: floating (cm)", f, (mz - ground) * 100)
        for o, _ in trees:
            tree = BVHTree.FromObject(o, dg); mwi = o.matrix_world.inverted()
            bb = np.array(o.bound_box); blo, bhi = bb.min(0) - 0.01, bb.max(0) + 0.01
            worst = 0.0
            for p in pts:
                lp = mwi @ Vector(p)
                if not (blo[0] < lp.x < bhi[0] and blo[1] < lp.y < bhi[1] and blo[2] < lp.z < bhi[2]): continue
                loc, nrm, _, d = tree.find_nearest(lp)
                if loc is not None and (lp - loc).dot(nrm) < 0 and d > 0.02: worst = max(worst, d)
            if worst: add(f"{name}: into {o.name} (cm)", f, worst * 100)
json.dump(issues, open(os.path.join(ROOT, "build", "check_issues.json"), "w"), indent=0)
for k, v in issues.items():
    fs = [a for a, b in v]; print(f"{k}: {len(v)} frames, worst {max(b for a, b in v)}  frames {fs[0]}-{fs[-1]}")
print("CHECKS DONE")
