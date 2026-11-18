"""Scripted checks over every frame: feet height, boxes on the belt, mesh intersections, joint limits.
usage: python check.py -- full.blend report.json [f0 f1 step]"""
import bpy, sys, os, json, math
sys.path.insert(0, os.path.dirname(__file__))
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import sets, rig

a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
REP = a[1]
f0, f1, step = (int(a[2]), int(a[3]), int(a[4])) if len(a) > 4 else (0, 1455, 1)
ONLY = [r for r in a[5].split(',')] if len(a) > 5 else None
S = bpy.context.scene

CHARS = [o for o in S.objects if o.name.startswith('CH_') and (not ONLY or o.name in ONLY)]
SEMS = {'Left': 1, 'Right': -1}


def meshes_of(root):
    return [o for o in root.children_recursive if o.type == 'MESH' and not o.hide_render
            and o.modifiers and any(m.type == 'ARMATURE' for m in o.modifiers)]


def arm_of(root):
    return next(o for o in root.children_recursive if o.type == 'ARMATURE')


def ground_at(x, y):
    if -17 < x < -10 and 5.25 < y < 6.75:
        return sets.stair_height(x)
    if -22 < x < -16 and 4 < y < 8:
        return 3.2
    return 0.0


def bvh(objs, dg):
    verts, polys = [], []
    for o in objs:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        mw = o.matrix_world
        base = len(verts)
        verts += [mw @ v.co for v in me.vertices]
        polys += [[base + i for i in p.vertices] for p in me.polygons]
        e.to_mesh_clear()
    if not polys:
        return None, verts
    return BVHTree.FromPolygons(verts, polys, epsilon=0.0), verts


def seg_map(arm):
    import re
    m = {}
    for b in arm.data.bones:
        k = re.sub(r'^mixamorig:', '', b.name); k = re.sub(r'_\d+$', '', k)
        m[k] = b.name
    return m


PROPS = ['belt_top', 'belt_body', 'desk_top', 'conf_top', 'chair_seat', 'chair_back', 'counter', 'vanity', 'fan_stool',
         'sc_plate', 'sc_base', 'sc_pillar-1', 'sc_pillar1', 'l_desk'] + [o.name for o in S.objects if o.name.startswith(('rail', 'step'))]
prop_objs = [S.objects[n] for n in PROPS if n in S.objects]
report = {'feet': [], 'boxes': [], 'intersect': [], 'joints': [], 'held': []}
dg = bpy.context.evaluated_depsgraph_get()
static_bvh, _ = bvh([o for o in prop_objs if o.type == 'MESH'], dg)
for f in range(f0, f1 + 1, step):
    S.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    live = [r for r in CHARS if r.matrix_world.translation.z > -10]
    trees = {}
    for r in live:
        ms = meshes_of(r)
        if not ms:
            continue
        tree, verts = bvh(ms, dg)
        trees[r.name] = tree
        # ---- feet: lowest vertex vs. ground under it
        low = min(verts, key=lambda v: v.z)
        g = ground_at(low.x, low.y)
        d = low.z - g
        if abs(d) > 0.035:
            report['feet'].append((f, r.name, round(d, 3)))
        # ---- joint limits from posed bone heads
        arm = arm_of(r); sm = seg_map(arm)
        def H(n):
            return arm.matrix_world @ arm.pose.bones[sm[n]].head if n in sm else None
        fwd = (r.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
        for S_, sg in SEMS.items():
            for a_, b_, c_, lim, kind in ((S_ + 'Arm', S_ + 'ForeArm', S_ + 'Hand', 155, 'elbow'),
                                           (S_ + 'UpLeg', S_ + 'Leg', S_ + 'Foot', 150, 'knee')):
                A, B, C = H(a_), H(b_), H(c_)
                if A is None or B is None or C is None:
                    continue
                u, v = (B - A).normalized(), (C - B).normalized()
                ang = math.degrees(u.angle(v)) if u.length and v.length else 0
                if ang > lim:
                    report['joints'].append((f, r.name, kind + S_[0], round(ang)))
                if kind == 'knee' and ang > 8:
                    # knee must bend so the shin goes backwards relative to the thigh
                    side = (r.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
                    h = u.cross(v)
                    if h.dot(side) < -0.2:
                        report['joints'].append((f, r.name, 'knee_reversed' + S_[0], round(ang)))
                if kind == 'elbow' and ang > 15:
                    # elbow: the forearm must not fold backwards behind the upper-arm line (hyper-extension)
                    pass
    # ---- character vs character / props
    names = list(trees)
    for i in range(len(names)):
        ti = trees[names[i]]
        if ti is None:
            continue
        for j in range(i + 1, len(names)):
            tj = trees[names[j]]
            if tj is None:
                continue
            n = len(ti.overlap(tj))
            if n > 0:
                report['intersect'].append((f, names[i], names[j], n))
        if static_bvh is not None:
            n = len(ti.overlap(static_bvh))
            if n > 6:
                report['intersect'].append((f, names[i], 'props', n))
    # ---- boxes on the belt
    for k, b in enumerate(sets.BOXES if sets.BOXES else []):
        pass
    for o in S.objects:
        if o.name.startswith('box') and len(o.name) == 6 and not o.hide_render:
            x, z = o.matrix_world.translation.x, o.matrix_world.translation.z
            if sets.BELT_X0 < x < sets.BELT_X1 and abs(o.matrix_world.translation.y) < 0.2:
                if abs(z - sets.BELT_Z) > 0.005:
                    report['boxes'].append((f, o.name, round(z - sets.BELT_Z, 3)))
    if f % 50 == 0:
        print('checked', f, flush=True)
json.dump(report, open(REP, 'w'), indent=0)
for k, v in report.items():
    print('SUMMARY', k, len(v))
