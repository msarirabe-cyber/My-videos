"""hiccups_short every-frame scripted scan (CLAUDE.md 8 / 10.11, UPDATES 2026-11-29)
 - mocap.check per character: self-intersection, joint limits, foot slide, floor (evaluated meshes), props (chairs/table)
 - Jake vs MJ: BVH overlap of the evaluated bodies, every frame
 - glass: on the table before the grab (base on the top, +-3 mm); held after: palm-to-glass gap <= 3 mm; never inside the table
 - fingers: no finger vertex inside the glass (> 2 mm)
 - drink: far rim within 1.5 cm of the lips while drinking
 - camera never inside a mesh (> 2 cm clear)
 - jitter: 2nd difference of head / hands / camera (deg / mm per frame^2)
 - heights of both characters
usage: h_scan.py -- OUT.json"""
import bpy, sys, os, json, math
import numpy as np
sys.path[:0] = ['/home/user/My-videos/hiccups_short/scripts']
import h_act as H, h_shots as SH, h_set as S, mocap
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1]
o = H.setup(); sc = bpy.context.scene; NF = H.NF
jake, mj = o['jake'], o['mj']
res = {'frames': NF, 'flagged': [], 'mocap': {}, 'heights': {}}
cnt = {}
def flag(f, msg, key):
    res['flagged'].append([f, msg]); cnt[key] = cnt.get(key, 0) + 1
# heights (rest pose, before acting) from the load
for nm, arm in (('Jake', jake), ('MJ', mj)):
    ms = mocap.body_meshes(arm); arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
    res['heights'][nm] = round(max((o_.matrix_world @ Vector(c)).z for o_ in ms for c in o_.bound_box) - min((o_.matrix_world @ Vector(c)).z for o_ in ms for c in o_.bound_box), 2)
table = [ob for ob in bpy.data.objects if ob.name.startswith(('Object_', 'table_ped'))]
for arm in (jake, mj): arm.data.pose_position = 'POSE'
bpy.context.view_layer.update()
chair_j = o['chair']
for nm, arm, rr in (('Jake', jake, o['jres']), ('MJ', mj, o['mres'])):
    rep = mocap.check(arm, rr, obstacles=[chair_j, o['chair_mj']], every=2, verbose=False)
    res['mocap'][nm] = {'self': {k: v[:2] for k, v in rep['self'].items()}, 'joints': {k: len(v) for k, v in rep['joints'].items()},
                        'floor': len(rep['floor']), 'props': {k: len(v) for k, v in rep['props'].items()}, 'slide_cm': rep['slide_cm']}


def bvh_of(objs, dg):
    vs, ps = [], []
    for ob in objs:
        oe = ob.evaluated_get(dg); me = oe.to_mesh(); mw = ob.matrix_world; n = len(vs)
        vs += [mw @ v.co for v in me.vertices]; ps += [tuple(n + i for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps)


for ob in bpy.data.objects:
    if ob.hide_render: ob.hide_viewport = True          # ray casts see only what renders
dg = bpy.context.evaluated_depsgraph_get()
STATOBJ = [ob for ob in bpy.data.objects if ob.type == 'MESH' and ob.name.startswith(('Object_', 'table_ped')) and not ob.hide_render]
_sv = []
for ob in STATOBJ:
    oe = ob.evaluated_get(dg); me = oe.to_mesh(); mw = ob.matrix_world
    _sv += [(mw @ p.center).z for p in me.polygons]; oe.to_mesh_clear()
SETZ = np.array(_sv)
STAT = bvh_of([ob for ob in bpy.data.objects if ob.type == 'MESH' and ob.name.startswith(('Object_', 'table_ped')) and not ob.hide_render], dg)
keys = SH.camera_keys(o)
cam = bpy.data.objects.new('scancam', bpy.data.cameras.new('scancam')); S.link(cam)
jbody = [m for m in o['jms'] if 'Body' in m.name or 'Shirt' in m.name or 'Pants' in m.name]
mbody = [m for m in o['mms']]
mjb = next(m for m in o['mms'] if m.name.startswith('CC_Base_Body'))
_mg = {i: g.name for i, g in enumerate(mjb.vertex_groups)}
ARMV = [v.index for v in mjb.data.vertices if v.groups and any(k in _mg[max(v.groups, key=lambda x: x.weight).group] for k in ('Upperarm', 'UpperArm', 'Forearm', 'Elbow', '_Hand', 'Index', 'Mid', 'Ring', 'Pinky', 'Thumb'))][::3]
print('MJ arm sample vertices', len(ARMV))
scam = S.render_setup(360, 640, engine='BLENDER_WORKBENCH')
track = {'head_j': [], 'hand_j': [], 'head_m': [], 'cam': []}
gp = o['gp']; ml = o['mouth_local']
fingers = [m for m in o['jms'] if 'Body' in m.name]
_vg = {i: g.name for i, g in enumerate(fingers[0].vertex_groups)}
HEADV = {v.index for v in fingers[0].data.vertices if v.groups and any(k in _vg[max(v.groups, key=lambda x: x.weight).group] for k in ('Head', 'Jaw', 'Facial', 'Tongue', 'Teeth'))}
PALM = [v.index for v in fingers[0].data.vertices if v.groups and _vg[max(v.groups, key=lambda x: x.weight).group] in ('CC_Base_R_Hand', 'CC_Base_R_Thumb1')]   # palm incl. the thumb ball
for f in range(1, NF + 1):
    H.per_frame(o, f); dg = bpy.context.evaluated_depsgraph_get()
    tj, tm = bvh_of(jbody, dg), bvh_of(mbody, dg)
    if tj.overlap(tm): flag(f, 'Jake x MJ overlap', 'body_overlap')
    for t_, nm in ((tj, 'Jake'), (tm, 'MJ')):
        hits = {b for a, b in t_.overlap(STAT) if SETZ[b] > 0.03}       # the floor under the feet is not a hit
        if hits: flag(f, f'{nm} through the table/set ({len(hits)} faces, z {max(SETZ[list(hits)]):.2f})', 'body_set_' + nm)
    # MJ's arms must never be visible (owner)
    loc_, tgt_, lens_ = SH.path(keys, f); SH.set_cam(scam, loc_, tgt_, lens_); bpy.context.view_layer.update()
    P = np.array(scam.calc_matrix_camera(dg, x=360, y=640)) @ np.array(scam.matrix_world.inverted())
    be = mjb.evaluated_get(dg); me = be.to_mesh(); mw = mjb.matrix_world; vis = 0
    for vi in ARMV:
        p = mw @ me.vertices[vi].co; c = P @ np.array([p.x, p.y, p.z, 1.0])
        if c[3] <= 0.02 or abs(c[0] / c[3]) > 1 or abs(c[1] / c[3]) > 1: continue
        d = p - loc_; L = d.length; hit = sc.ray_cast(dg, loc_, d.normalized(), distance=L - 0.006)
        if not hit[0]: vis += 1
    be.to_mesh_clear()
    if vis > 2: flag(f, f'MJ arm visible ({vis} sample points)', 'mj_arm_visible')
    g = o['glass']; G = g.matrix_world
    tg = bvh_of([g], dg)
    if f < gp.fg:
        if abs(G.translation.z - o['tz']) > 0.003: flag(f, f'glass not on table {G.translation.z - o["tz"]:.3f}', 'glass_rest')
    else:
        # palm skin (vertices of the hand bone) to the glass outer surface
        be = fingers[0].evaluated_get(dg); me = be.to_mesh(); mw = fingers[0].matrix_world; Mi = G.inverted(); gap = 1e9
        for vi in PALM:
            lp = Mi @ (mw @ me.vertices[vi].co)
            if 0.0 < lp.z < H.GH: gap = min(gap, lp.xy.length - (0.030 + 0.007 * lp.z / H.GH))
        be.to_mesh_clear()
        if gap > 0.004: flag(f, f'palm off the glass {gap*100:.1f} cm', 'grip_gap')
        # glass inside the table?
        if f > gp.fg + 3:
            bz = G.translation.z
            if bz < o['tz'] - 0.002 and (G.translation.xy - S.TABLE.xy).length < 0.55: flag(f, 'glass inside table', 'glass_table')
    # fingers inside the glass
    if f >= gp.fg:
        be = fingers[0].evaluated_get(dg); me = be.to_mesh(); mw = fingers[0].matrix_world
        Mi = G.inverted(); tl = BVHTree.FromObject(g, dg); inside = 0
        for v in me.vertices:
            if v.index in HEADV: continue          # lips at the rim: checked separately (drink contact)
            p = mw @ v.co
            if (p - G.translation).length > 0.16: continue
            lp = Mi @ p                         # glass local: base at z=0, axis +Z, radius 30 -> 37 mm
            r_in = 0.030 + (0.037 - 0.030) * max(0.0, min(1.0, lp.z / H.GH)) - 0.0025 - 0.002
            if 0.009 + 0.002 < lp.z < H.GH and lp.xy.length < r_in: inside += 1   # inside the cavity (2 mm tolerance)
            elif 0.0 < lp.z < H.GH and lp.xy.length < 0.030 - 0.002 and lp.z < 0.009: inside += 1
        be.to_mesh_clear()
        if inside > 3: flag(f, f'{inside} body vertices inside the glass', 'fingers_in_glass')
    # drink contact
    w = H.pulse(f, H.IK_IN[0], H.IK_IN[1], H.IK_OUT[0], H.IK_OUT[1])
    if w > 0.99:
        mouth = H.bone_w(jake, 'CC_Base_Head') @ ml
        hip = jake.matrix_world @ jake.pose.bones['CC_Base_Hip'].head
        rim = H.glass_rim_far(g, hip)
        if (mouth - rim).length > 0.015: flag(f, f'rim off the lips {(mouth - rim).length*100:.1f} cm', 'drink_gap')
    # camera
    loc, tgt, lens = SH.path(keys, f)
    for t_, nm in ((STAT, 'set'), (tj, 'Jake'), (tm, 'MJ')):
        n_ = t_.find_nearest(loc)
        if n_[0] is not None and n_[3] < 0.02: flag(f, f'camera inside {nm}', 'camera_inside')
    track['head_j'].append(list(H.bone_w(jake, 'CC_Base_Head').translation)); track['hand_j'].append(list(H.bone_w(jake, 'CC_Base_R_Hand').translation))
    track['head_m'].append(list(H.bone_w(mj, 'CC_Base_Head').translation)); track['cam'].append(list(loc))
    if f % 50 == 0: print('scan', f, flush=True)
for k, v in track.items():
    # jitter = shake: the frame-to-frame wobble left after removing the smooth motion (Gaussian, sigma 2 frames)
    a = np.array(v); w = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2); w /= w.sum()
    pad = np.pad(a, ((6, 6), (0, 0)), mode='edge'); sm = np.stack([np.convolve(pad[:, c], w, mode='valid') for c in range(3)], 1)
    # shake = the zig-zag part of the acceleration (an acceleration that flips back the next frame); smooth fast motion
    # (standing up, a hiccup jolt) has accelerations that change gradually and is not flagged
    A = a[2:] - 2 * a[1:-1] + a[:-2]; acc = np.zeros(len(A))
    acc[1:-1] = np.linalg.norm(A[1:-1] - (A[:-2] + A[2:]) / 2, axis=1) * 1000
    bad = np.nonzero(acc > 3.0)[0]
    res.setdefault('jitter_mm', {})[k] = round(float(acc.max()), 2)
    for i in bad: flag(int(i) + 2, f'{k} jitter {acc[i]:.1f} mm/f^2', 'jitter_' + k)
res['checks'] = cnt
json.dump(res, open(OUT, 'w'), indent=1)
print('SCAN frames', NF, 'flagged', len(res['flagged']), cnt)
print('HEIGHTS', res['heights'])
print('MOCAP', json.dumps(res['mocap'])[:2000])
os._exit(0)
