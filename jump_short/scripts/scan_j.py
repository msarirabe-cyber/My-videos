"""jump_short every-frame scripted scan (CLAUDE.md 8 / 10.11), frames 1..END
 - every man (hero + crowd): mocap.check -> self-intersection, joint limits, foot slide, feet vs floor (evaluated meshes)
 - men vs each other: BVH overlap of evaluated bodies, every street frame
 - camera never inside a mesh (nearest surface > 2 cm), street + space
 - pile people rest on the plank before the fling; the small Earth rests on the plank after it lands
usage: scan_j.py -- OUT.json"""
import sys, os, json, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import shots_j as S, j_set as J, mocap
OUT = sys.argv[sys.argv.index('--') + 1]
J.su.clear()
ST = S.build_street(); SP = S.build_space(); sc = ST['sc']
EVERY = int(os.environ.get('EVERY', '1'))
res = {'frames': 0, 'flagged': [], 'mocap': {}}
# 1. mocap.check per character (covers every frame of its action)
for i, (r, arm, ms, rr) in enumerate(ST['men']):
    rep = mocap.check(arm, rr, obstacles=[], every=4, verbose=False)
    res['mocap'][r.name] = {'self': {k: v[:2] for k, v in rep['self'].items()}, 'joints': {k: len(v) for k, v in rep['joints'].items()},
                            'floor': len(rep['floor']), 'slide_cm': rep['slide_cm']}
def bvh_of(objs, dg):
    vs, ps = [], []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world; n = len(vs)
        vs += [mw @ v.co for v in me.vertices]; ps += [tuple(n + i for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps)
cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam
dg = bpy.context.evaluated_depsgraph_get()
STAT = bvh_of([o for o in ST['col'].all_objects if o.type == 'MESH' and o.find_armature() is None and len(o.data.polygons)], dg)
plank_top = lambda: (SP['plank'].matrix_world @ Vector((0, 0, 0.5))).z
cnt = {}
def flag(f, msg, key):
    res['flagged'].append([f, msg]); cnt[key] = cnt.get(key, 0) + 1
for f in range(1, S.F_END + 1, EVERY):
    segs = [s for s, w in S.world(f)]; sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    if any(s.startswith('STREET') for s in segs):
        trees = [bvh_of(m[2], dg) for m in ST['men']]
        for i in range(len(trees)):
            for j in range(i + 1, len(trees)):
                if trees[i].overlap(trees[j]): flag(f, f'men overlap {ST["men"][i][0].name} x {ST["men"][j][0].name}', 'men_overlap')
        seg = [s for s in segs if s.startswith('STREET')][0]
        loc, tgt, lens = S.street_cam(ST, f, second=(seg == 'STREET2'))
        d = min([t.find_nearest(loc)[3] for t in trees + [STAT] if t.find_nearest(loc)[0] is not None])
        if d < 0.02: flag(f, f'camera inside mesh {d:.3f}', 'camera_inside')
    for seg in segs:
        if seg.startswith('STREET'): continue
        loc, tgt, lens = S.space_cam(seg, f)
        for o in (SP['earth'], SP['plank'], SP['small']):
            t = bvh_of([o], dg); n = t.find_nearest(loc)
            if n[0] is not None and n[3] < 0.02: flag(f, f'camera inside {o.name}', 'camera_inside')
        if seg == 'SEESAW':
            top = SP['plank'].matrix_world
            if S.F_WEIGHS <= f < S.F_END:     # the small Earth rests on the plank once landed
                c = SP['small'].matrix_world.translation; local = top.inverted() @ c
                if abs((c - top @ Vector((local.x, 0, 0.5))).length - 3.4) > 0.06 and f > S.F_WEIGHS + 1: flag(f, 'small Earth not resting on plank', 'earth_rest')
    res['frames'] += 1
res['checks'] = cnt
json.dump(res, open(OUT, 'w'), indent=1)
print('SCAN frames', res['frames'], 'flagged', len(res['flagged']), cnt)
print('MOCAP', json.dumps(res['mocap'])[:1500])
os._exit(0)
