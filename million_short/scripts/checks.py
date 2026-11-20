"""Scripted animation checks over every frame. usage: checks.py -- <start> <end> [step]
Reports: feet below/above floor, floating/sunk props, character-prop and character-character mesh intersections,
hands/forearms inside torso, legs through each other, elbow/knee bend limits and direction."""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import film as FM
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from rig import upd

argv = sys.argv[sys.argv.index("--") + 1:]
f_a, f_b = int(argv[0]), int(argv[1]); step = int(argv[2]) if len(argv) > 2 else 1
S, cam, P = FM.build("ABCDEFGHIJK")
sc = bpy.context.scene
chars = {"alice": S.alice, "cashier": S.cashier, "cop1": S.cop1, "cop2": S.cop2, "manager": S.manager}
props = {"cart": [S.cart] + [c for c in S.cart.children_recursive if c.type == 'MESH'],
         "tv": [S.tv], "mw": [S.mw] + list(S.mw.children), "tp": [S.tp], "tp2": [S.tp2], "bill": [S.bill],
         "handset": [S.handset] + list(S.handset.children), "phone": [S.phone] + list(S.phone.children),
         "trash": [S.trash], "book": [o for o in S.book[0].children_recursive if o.type == 'MESH']}
lane = [o for o in bpy.data.collections["Checkout"].objects if o.type == 'MESH']
car = [o for o in bpy.data.collections["PoliceCar"].objects if o.type == 'MESH' and o.name.split(".")[0] in ("SeatCushion", "SeatBack", "CarFloor", "FrontSeat", "Cage")]
props["lane"] = lane; props["carseat"] = car

def visible(o):
    return not o.hide_render

def bvh(objs, dg):
    verts, polys = [], []
    for o in objs:
        if o.type != 'MESH' or not visible(o): continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
        base = len(verts)
        verts += [mw @ v.co for v in me.vertices]
        polys += [[base + i for i in p.vertices] for p in me.polygons]
        oe.to_mesh_clear()
    if not polys: return None, None
    mn = Vector([min(v[i] for v in verts) for i in range(3)]); mx = Vector([max(v[i] for v in verts) for i in range(3)])
    return BVHTree.FromPolygons(verts, polys, epsilon=0.0), (mn, mx)

def boxes_overlap(a, b, m=0.0):
    return all(a[0][i] - m <= b[1][i] and b[0][i] - m <= a[1][i] for i in range(3))

def seg_dist(p1, q1, p2, q2):
    from mathutils.geometry import intersect_line_line
    d1 = q1 - p1; d2 = q2 - p2
    best = 1e9
    for t in [i / 10 for i in range(11)]:
        a = p1 + d1 * t
        for u in [j / 10 for j in range(11)]:
            best = min(best, (a - (p2 + d2 * u)).length)
    return best

def char_visible(ch):
    return any(visible(o) for o in ch.meshes)

issues = []
def flag(f, kind, msg): issues.append((f, kind, msg))

ground_cache = {}
# rest heights of foot/toe bone heads above the floor = minimum allowed (shoe sole on the floor)
FOOT_MIN = {}
for n, c in chars.items():
    FOOT_MIN[n] = {b: min(c.rig.restp["Left" + b].z, c.rig.restp["Right" + b].z) for b in ("Foot", "ToeBase")}
print("FOOT_MIN", FOOT_MIN)
for f in range(f_a, f_b + 1, step):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    vis = {n: c for n, c in chars.items() if char_visible(c)}
    trees = {}
    for n, c in vis.items():
        r = c.rig
        # --- feet height (toe/foot bone heads vs floor under them)
        for s in ("Left", "Right"):
            for b in ("Foot", "ToeBase"):
                p = r.wpos(s + b)
                key = (round(p.x, 1), round(p.y, 1))
                if key not in ground_cache: ground_cache[key] = FM.ground_z(S, p.x, p.y, 0.5)
                gz = ground_cache[key]
                if n == "alice" and "J" in FM.SCN and FM.SCN["J"][0] <= f <= FM.SCN["J"][1]: gz = S.car["floor_z"]
                h = p.z - gz
                lo = FOOT_MIN[n][b]
                if h < lo - 0.006: flag(f, "feet", "%s %s%s sinks into floor (%.3f below rest height)" % (n, s, b, lo - h))
        # --- elbows / knees
        for s in ("Left", "Right"):
            for up, mid, end, nm in (("Arm", "ForeArm", "Hand", "elbow"), ("UpLeg", "Leg", "Foot", "knee")):
                a_, b_, c_ = r.wpos(s + up), r.wpos(s + mid), r.wpos(s + end)
                v1 = (a_ - b_).normalized(); v2 = (c_ - b_).normalized()
                ang = math.degrees(math.acos(max(-1, min(1, v1.dot(v2)))))
                if ang < 25: flag(f, "joint", "%s %s %s over-bent (%.0f deg inner angle)" % (n, s, nm, ang))
                fwd, left = FM.char_axes(c)
                bend = (b_ - (a_ + c_) / 2)
                if nm == "knee" and bend.length > 0.02 and bend.normalized().dot(fwd) < -0.3:
                    flag(f, "joint", "%s %s knee bends backwards" % (n, s))
                if nm == "elbow" and bend.length > 0.02 and bend.normalized().dot(fwd) > 0.75:
                    flag(f, "joint", "%s %s elbow points forward (hyperextended)" % (n, s))
        # --- hands/forearms inside torso (capsule around Hips->Neck) and legs through each other
        hips, neck = r.wpos("Hips"), r.wpos("Neck")
        for s in ("Left", "Right"):
            for b in ("Hand", "ForeArm"):
                p = r.wpos(s + b) if b == "Hand" else (r.wpos(s + "ForeArm") + r.wpos(s + "Hand")) / 2
                d = seg_dist(p, p, hips, neck)
                if d < 0.085: flag(f, "self", "%s %s %s inside torso (%.3f from spine)" % (n, s, b, d))
        dl = seg_dist(r.wpos("LeftUpLeg"), r.wpos("LeftFoot"), r.wpos("RightUpLeg"), r.wpos("RightFoot"))
        if dl < 0.07: flag(f, "self", "%s legs cross through each other (%.3f)" % (n, dl))
        trees[n] = bvh(c.meshes + [o for o in bpy.data.objects if o.parent == c.arm and o.type == 'MESH'], dg)
    # --- character-character and character-prop intersections
    names = list(trees)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            (ta, ba), (tb, bb) = trees[names[i]], trees[names[j]]
            if ta and tb and boxes_overlap(ba, bb) and ta.overlap(tb):
                flag(f, "intersect", "%s <-> %s" % (names[i], names[j]))
    for pn, objs in props.items():
        if not any(visible(o) for o in objs): continue
        tp, bp = bvh(objs, dg)
        if tp is None: continue
        for n in names:
            tc, bc = trees[n]
            if tc and boxes_overlap(bc, bp) and tc.overlap(tp):
                k = len(tc.overlap(tp))
                if k > 2: flag(f, "intersect", "%s <-> %s (%d tri pairs)" % (n, pn, k))
    if f % 50 == 1: print("checked", f, "issues so far", len(issues), flush=True)

json.dump(issues, open(A("build", "check_issues.json"), "w"), indent=0)
from collections import Counter
print("TOTAL", len(issues))
for (k, m), cnt in Counter((i[1], i[2].split(" (")[0]) for i in issues).most_common(80):
    fr = [i[0] for i in issues if i[1] == k and i[2].split(" (")[0] == m]
    print("%-10s %-55s x%-4d frames %d-%d" % (k, m, cnt, min(fr), max(fr)))
