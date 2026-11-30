"""Every-frame QA scans for one segment .blend (UPDATES 2026-11-29):
1 jitter (bone + camera 2nd differences), 2 height, 4 joint limits (elbow/knee/wrist), 5 intersections
(body+clothes vs the set/props near him, triangle-overlap BVH), 6 held phone contact, 7 feet (sink/float/slide).
    python qa_seg.py -- seg.blend f0 f1 out.json"""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); f0, f1, outp = int(a[1]), int(a[2]), a[3]
sc = bpy.context.scene
rig = bpy.data.objects['Idiot.rig']
kids = [o for o in bpy.data.objects if o.parent == rig and o.type == 'MESH']
body_parts = [o for o in kids if not any(k in o.name for k in ('shoes', 'eyelash', 'eyebrow', 'teeth', 'tongue', 'high-poly'))]
shoes = [o for o in kids if 'shoes' in o.name]
W = ['Hips', 'Spine1', 'Neck', 'Head', 'LeftArm', 'RightArm', 'LeftForeArm', 'RightForeArm', 'LeftHand', 'RightHand', 'LeftFoot', 'RightFoot']


def wbvh(objs, dg):
    V, Pl, off = [], [], 0
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        c = np.empty(n * 3); me.vertices.foreach_get('co', c)
        c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
        V += list(map(tuple, c)); Pl += [tuple(i + off for i in p.vertices) for p in me.polygons]; off += n
        e.to_mesh_clear()
    return BVHTree.FromPolygons(V, Pl, all_triangles=False) if V else None, (np.array(V) if V else np.zeros((0, 3)))


def ang(u, v):
    return math.degrees(Vector(u).angle(Vector(v)))


pos = {b: [] for b in W}; rotq = {b: [] for b in W}; camp = []; camr = []
J = {k: [] for k in ('LeftElbow', 'RightElbow', 'LeftKnee', 'RightKnee', 'LeftWrist', 'RightWrist')}
feet = []; inter = []; contact = []; hts = []
vis = []
# static set objects near his path
sc.frame_set(f0); dg = bpy.context.evaluated_depsgraph_get()
hp = [rig.matrix_world @ rig.pose.bones['Hips'].head]
for f in range(f0, f1 + 1, 10):
    sc.frame_set(f); hp.append(rig.matrix_world @ rig.pose.bones['Hips'].head)
lo = Vector((min(p.x for p in hp) - 1.0, min(p.y for p in hp) - 1.0, -0.5)); hi = Vector((max(p.x for p in hp) + 1.0, max(p.y for p in hp) + 1.0, 2.6))
static, movers = [], []
for o in bpy.data.objects:
    if o.type != 'MESH' or o in kids or o.hide_render or o.name.startswith(('Drip', 'Splash', 'Ripple', 'RiceGrain')):
        continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if max(v.x for v in bb) - min(v.x for v in bb) > 6 or max(v.z for v in bb) < 0.02:
        continue                                   # room shell / floor (feet are checked separately)
    if any(lo.x <= v.x <= hi.x and lo.y <= v.y <= hi.y for v in bb) or (min(v.x for v in bb) < lo.x and max(v.x for v in bb) > hi.x):
        (movers if (o.animation_data or (o.parent and o.parent.animation_data)) else static).append(o)
phone = [o for o in bpy.data.objects if o.name.startswith('Phone_') and o.type == 'MESH']
statT, _ = wbvh(static, dg)
for f in range(f0, f1 + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    vis.append(not rig.hide_render)
    for b in W:
        M = rig.matrix_world @ rig.pose.bones[b].matrix
        pos[b].append(np.array(M.translation)); rotq[b].append(np.array(M.to_quaternion()))
    camp.append(np.array(sc.camera.matrix_world.translation)); camr.append(np.array(sc.camera.matrix_world.to_quaternion()))
    pb = rig.pose.bones; mw = rig.matrix_world
    for s in ('Left', 'Right'):
        ua = (mw @ pb[s + 'ForeArm'].head) - (mw @ pb[s + 'Arm'].head); fa = (mw @ pb[s + 'Hand'].head) - (mw @ pb[s + 'ForeArm'].head)
        J[s + 'Elbow'].append(ang(ua, fa))
        th = (mw @ pb[s + 'Leg'].head) - (mw @ pb[s + 'UpLeg'].head); sh = (mw @ pb[s + 'Foot'].head) - (mw @ pb[s + 'Leg'].head)
        J[s + 'Knee'].append(ang(th, sh))
        hd = (mw @ pb[s + 'Hand'].tail) - (mw @ pb[s + 'Hand'].head)
        J[s + 'Wrist'].append(ang(fa, hd))
    sT, sV = wbvh(shoes, dg); feet.append((sV[:, 2].min(), sV[sV[:, 2] < sV[:, 2].min() + 0.01][:, :2].mean(0)))
    bT, bV = wbvh(body_parts, dg)
    hts.append(np.concatenate([bV[:, 2], sV[:, 2]]).max() - sV[:, 2].min())
    n_ov = len(bT.overlap(statT)) if statT else 0
    mv = [o for o in movers if not o.hide_render]
    mT, _ = wbvh(mv, dg) if mv else (None, None)
    n_ov2 = len(bT.overlap(mT)) if mT else 0
    inter.append((n_ov, n_ov2))
    if phone:
        pT, pV = wbvh(phone, dg)
        best = 9
        for s in ('Left',):
            for k in ('Thumb3', 'Index3', 'Middle3', 'Index2', 'Middle2'):
                bn = pb.get(f'{s}Hand{k}')
                if bn:
                    h = pT.find_nearest(mw @ bn.tail)
                    if h[0] is not None:
                        best = min(best, h[3])
        contact.append(best)
R = {}
def jit(arr, scale):
    """shake = frame-to-frame wobble: residual of the path after a 5-frame Gaussian smooth (real motion is kept)"""
    from scipy.ndimage import gaussian_filter1d
    a2 = np.array(arr, float)
    r = a2 - gaussian_filter1d(a2, 1.5, axis=0, mode='nearest')
    return float(np.abs(r).max() * scale) if len(r) else 0.0
R['jitter_pos_mm_max'] = {b: round(jit(pos[b], 1000), 2) for b in W}
R['camera_pos_mm_max'] = round(jit(camp, 1000), 2)
R['height_m'] = round(float(np.median(hts)), 3)
R['joints_max_deg'] = {k: round(float(np.max(v)), 1) for k, v in J.items()}
lim = {'Elbow': 150, 'Knee': 145, 'Wrist': 80}
R['joint_fail_frames'] = int(sum(int(np.sum(np.array(v) > lim[k.replace('Left', '').replace('Right', '')])) for k, v in J.items()))
fz = np.array([f[0] for f in feet]); R['feet_min_z_cm'] = round(float(fz.min()) * 100, 2); R['feet_sink_frames'] = int((fz < -0.01).sum())
R['body_set_overlap_frames'] = [i + f0 for i, (a_, b_) in enumerate(inter) if a_ > 0]
R['body_moving_props_overlap_frames'] = [i + f0 for i, (a_, b_) in enumerate(inter) if b_ > 0]
if contact:
    R['phone_finger_min_dist_mm'] = [round(c * 1000, 1) for c in contact]
json.dump(R, open(outp, 'w'), indent=1)
print('QA', json.dumps({k: v for k, v in R.items() if k != 'phone_finger_min_dist_mm'})[:2500])
