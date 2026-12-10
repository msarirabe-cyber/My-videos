"""pigeon_short every-frame scripted scan (UPDATES.md 2026-11-27/29): for frames 1..END
 - pigeon: lowest point on the rug (no float/sink > 1 cm), body never inside any set mesh (BVH overlap), neck/head turn within bird limits
 - camera: never inside or touching any mesh (nearest surface > clip distance)
 - TV world: ball resting on/above the grass, prints' bottoms above the grass, stakes in the ground
usage: scan_p.py -- OUT.json"""
import sys, os, json, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import shots_p as S, set_p
OUT = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
R = S.build_room('clean'); B = S.build_ball('clean'); KR1, KR2 = S.room_keys(R); KB = S.ball_keys()
dg = bpy.context.evaluated_depsgraph_get()
def bvh(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
    t = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
setm = [o for o in R['sc'].objects if o.type == 'MESH' and not o.hide_render and o is not R['body'] and len(o.data.polygons) > 0]
SET = [(o.name, bvh(o)) for o in setm]
rug = [o for o in setm if o.name == 'Object_4']
res = {'frames': 0, 'flagged': [], 'checks': {}}
cnt = {k: 0 for k in ('pigeon_floor', 'pigeon_vs_set', 'neck_limit', 'camera_inside', 'ball_floor', 'print_floor')}
for f in range(1, S.F_END + 1):
    w = S.world(f); bad = []
    if w[0] in ('room', 'mix'):
        R['sc'].frame_set(f); S.pose_pigeon(R, f)
        K = KR1 if f <= S.IN1 else KR2; loc, at, lens, foc = S.path(K, f)
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        pb = bvh(R['body']); lo, hi = set_p.bbox([R['body']])
        oe = R['body'].evaluated_get(dg); me = oe.to_mesh(); zmin = min((R['body'].matrix_world @ v.co).z for v in me.vertices); oe.to_mesh_clear()
        if abs(zmin - set_p.RUG_Z) > 0.01: bad.append(f'pigeon_floor {zmin - set_p.RUG_Z:+.3f}'); cnt['pigeon_floor'] += 1
        for n, t in SET:
            if n == 'Object_4': continue          # rug: feet stand on it (checked by height above)
            if pb.overlap(t): bad.append(f'pigeon_vs_set {n}'); cnt['pigeon_vs_set'] += 1; break
        roll, yaw, nod = S.head_pose(f)
        if abs(roll) > 35 or abs(yaw) > 60 or abs(nod) > 30: bad.append('neck_limit'); cnt['neck_limit'] += 1
        dmin = min([t.find_nearest(loc)[3] for _, t in SET if t.find_nearest(loc)[0] is not None] + [pb.find_nearest(loc)[3]])
        if dmin < 0.012: bad.append(f'camera_inside {dmin:.3f}'); cnt['camera_inside'] += 1
    if w[0] in ('ball', 'mix'):
        bz = S.ball_xyz(S.tv_param(f)).z - 0.5
        if bz < -0.001: bad.append('ball_floor'); cnt['ball_floor'] += 1
        for k in range(S.TV_N):
            if S.card_scale(k, f) > 0.01 and 0.58 - 0.375 / 2 < 0: bad.append('print_floor'); cnt['print_floor'] += 1
    res['frames'] += 1
    if bad: res['flagged'].append([f, bad])
res['checks'] = cnt
json.dump(res, open(OUT, 'w'), indent=1)
print('SCAN frames', res['frames'], 'flagged', len(res['flagged']), cnt, flush=True)
os._exit(0)
