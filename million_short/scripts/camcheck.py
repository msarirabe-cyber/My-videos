"""Camera sanity over every frame: camera not inside geometry, nothing within 0.25 m in front of the lens,
the scene's subject projected inside the frame. usage: camcheck.py -- [step]"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import film as FM
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
step = int(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1 else 1
S, cam, P = FM.build("ABCDEFGHIJK")
sc = bpy.context.scene; c = sc.camera
SUBJ = { "B2": "alice", "B3": "alice", "C1": "alice", "C2": "alice", "C3": "alice", "D": "alice", "E1": "alice",
        "E2": "cashier", "G": "cashier", "H": "manager", "I": "alice", "J": "alice"}
CH = {"alice": S.alice, "cashier": S.cashier, "manager": S.manager}
def scene_of(f):
    for k, (a, b) in FM.SCN.items():
        if a <= f <= b: return k
out = []
for f in range(1, 1016, step):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    o = c.matrix_world.translation; R = c.matrix_world.to_3x3()
    near = 9.0; nearob = None
    for dx, dy in ((0, 0), (0.25, 0.4), (-0.25, 0.4), (0.25, -0.4), (-0.25, -0.4), (0, 0.45), (0, -0.45)):
        d = (R @ Vector((dx, dy, -1))).normalized()
        p1 = o.copy(); hit = False
        for _ in range(6):
            hit, loc, n, i, ob, m = sc.ray_cast(dg, p1, d, distance=9.0)
            if hit and ob.hide_render: p1 = loc + d * 0.001; continue
            break
        if hit:
            if ob.name.startswith(("Glass", "SlideDoor", "DoorCut", "InteriorVolume")) or "Cage" in ob.name: continue
            if (loc - o).length < near and (loc - o).length > 0: near = (loc - o).length; nearob = ob.name
    inside = False
    p0 = o.copy()
    for _ in range(4):
        hit, loc, n, i, ob, m = sc.ray_cast(dg, p0, Vector((0, 0, 1)), distance=50)
        if hit and (ob.hide_render or ob.name.startswith(("DoorCut", "InteriorVolume"))): p0 = loc + Vector((0, 0, 0.001)); continue
        if hit and n.z > 0.2: inside = ob.name
        break
    k = scene_of(f); subj = SUBJ.get(k)
    vis = None
    if subj:
        h = (CH[subj].arm.matrix_world @ CH[subj].bones["Head"].matrix).translation
        v = world_to_camera_view(sc, c, h)
        vis = (round(v.x, 2), round(v.y, 2), round(v.z, 2))
    bad = near < 0.25 or inside or (vis is not None and not (0.02 < vis[0] < 0.98 and 0.02 < vis[1] < 0.98 and vis[2] > 0))
    if bad: out.append((f, k, round(near, 2), nearob, inside, subj, vis))
for r in out: print("CAM", *r)
print("CAMTOTAL", len(out))
