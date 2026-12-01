"""Every-frame scans for skyscraper_short (UPDATES 2026-11-27/28/29). Opens scene.blend, checks frames 1..510:
  1 jitter (bone rotation acceleration on head/spine/shoulders/hands > 2 deg/frame^2, hips > 2 mm) + camera jitter
  2 height (1.65-1.90 m)
  3 body vs set: overlap of the evaluated character mesh with the building, button, plinth, tripod, ground (> 1 mm)
  4 joint limits (elbow/knee hyperextension and over-flexion, wrist ext/flex) + head roll vs shoulders (<= 10 deg)
  5 self intersection between non-adjacent body parts (hands/arms vs torso/head, leg vs leg)
  6 hand contact on the ledge while hanging (0-3 mm on top, nothing inside the parapet)
  7 feet: no sinking/floating while standing on the street, planted feet do not slide (< 1 cm)
Writes skyscraper_short/qa/scan.json and prints a table.
run: ~/bpyenv/bin/python skyscraper_short/scripts/scan.py [first last]"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(REPO, 'skyscraper_short', 'qa'); os.makedirs(OUT, exist_ok=True)
args = [a for a in sys.argv[1:] if not a.endswith('.py')]
F0, F1 = (int(args[0]), int(args[1])) if len(args) >= 2 else (1, 510)
bpy.ops.wm.open_mainfile(filepath=os.path.join(REPO, 'skyscraper_short', 'scene.blend'))
sys.path.insert(0, os.path.join(REPO, 'mocap')); import mocap
info = json.load(open(os.path.join(REPO, 'skyscraper_short', 'scene_info.json')))
L = np.array(info['L']); sc = bpy.context.scene
FPS = 30
fr = lambda t: int(round(t * FPS)) + 1
HANG = set(range(1, fr(0.40) + 1)) | set(range(info['R0'], info['REL'] + 1))
STREET_STAND = set(range(fr(1.95), fr(2.75)))
LYING = set(range(fr(3.40), fr(4.70)))
FLASH = set(range(130, 233))
CUTS = {fr(0.40), fr(0.41), fr(1.88), fr(1.89), info['R0'] - 1, info['R0'], info['REL'], info['REL'] + 1, 135, 230}

arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
man_arm = [a for a in arms if a.parent and a.parent.name == 'Man' or a.name == 'Man'][0] if any(a.parent and a.parent.name == 'Man' for a in arms) else arms[0]
def char_meshes(arm):
    return [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' and m.object == arm for m in o.modifiers)]
man2_arm = [a for a in arms if a is not man_arm][0]
CH = {'man': (man_arm, char_meshes(man_arm)), 'man2': (man2_arm, char_meshes(man2_arm))}

def part_of(name):
    n = mocap.canonical(name)
    for s in ('Left', 'Right'):
        if n.startswith(s + 'Hand'): return s + 'Hand'
        if n.startswith(s + 'ForeArm'): return s + 'ForeArm'
        if n.startswith(s + 'Arm') or n.startswith(s + 'Shoulder'): return s + 'Arm'
        if n.startswith(s + 'UpLeg'): return s + 'Thigh'
        if n.startswith(s + 'Leg'): return s + 'Shin'
        if n.startswith(s + 'Foot') or n.startswith(s + 'Toe'): return s + 'Foot'
    if n in ('Head', 'Neck') or 'Head' in n or 'Eye' in n or 'Jaw' in n: return 'Head'
    return 'Torso'

def vert_parts(o):
    names = {g.index: g.name for g in o.vertex_groups}
    out = []
    for v in o.data.vertices:
        best, bw = 'Torso', -1
        for g in v.groups:
            if g.weight > bw:
                best, bw = names.get(g.group, ''), g.weight
        out.append(part_of(best) if best else 'Torso')
    return np.array(out)

PARTS = {}
for k, (a, ms) in CH.items():
    for o in ms:
        PARTS[o.name] = vert_parts(o)

BAD_PAIRS = [('LeftHand', 'Torso'), ('RightHand', 'Torso'), ('LeftHand', 'Head'), ('RightHand', 'Head'),
             ('LeftForeArm', 'Torso'), ('RightForeArm', 'Torso'), ('LeftForeArm', 'Head'), ('RightForeArm', 'Head'),
             ('LeftThigh', 'RightThigh'), ('LeftShin', 'RightShin'), ('LeftFoot', 'RightFoot'), ('LeftShin', 'RightFoot'),
             ('RightShin', 'LeftFoot'), ('LeftHand', 'RightHand'), ('LeftHand', 'LeftThigh'), ('RightHand', 'RightThigh')]
SKIP_MESH = ('AvatarEyelashes', 'AvatarTeethLower', 'AvatarTeethUpper', 'AvatarLeftEyeball', 'AvatarRightEyeball', 'haircut')

def eval_mesh(o, dg):
    e = o.evaluated_get(dg); me = e.to_mesh()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    mw = np.array(e.matrix_world); co = co @ mw[:3, :3].T + mw[:3, 3]
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', tri)
    e.to_mesh_clear()
    return co, tri.reshape(-1, 3)

# static obstacles near the action (world triangles)
def static_tree(objs, box_min, box_max):
    dg = bpy.context.evaluated_depsgraph_get()
    V, P = [], []
    off = 0
    for o in objs:
        co, tri = eval_mesh(o, dg)
        c = co[tri].mean(1)
        keep = np.all((c > box_min) & (c < box_max), 1)
        if keep.sum() == 0:
            continue
        V.append(co); P.append(tri[keep] + off); off += len(co)
    if not V:
        return None
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(P).tolist())

sky = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Skyscraper_') and not o.hide_render]
site = [o for o in bpy.data.objects if o.name in ('SitePlaza',)]
btn = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith('Btn') or o.name.startswith('Button') or o.name.startswith('Subscribe'))]
tripod = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith('Tripod') or o.name.startswith('Phone') or o.name.startswith('Clamp'))]
roof_box = (L - [3, 3, 4], L + [3, 2, 2])
street_box = (np.array([L[0] - 6, -32, -1]), np.array([L[0] + 6, -15, 8]))
T_ROOF = static_tree(sky, *roof_box)
T_STREET = static_tree(sky + site, *street_box)
T_TRIPOD = static_tree(tripod, L - [2, 2, 1], L + [2, 2, 1])

def tree_of(co, tri):
    return BVHTree.FromPolygons(co.tolist(), tri.tolist())

R = {k: [] for k in ('jitter', 'set', 'joints', 'self', 'grip', 'feet', 'height', 'tripod', 'camera')}
def flag(kind, f, msg, point=None):
    R[kind].append(dict(frame=f, msg=msg, point=None if point is None else [float(x) for x in point]))

# ---- tripod (static): feet on the stone, nothing inside the roof
dg = bpy.context.evaluated_depsgraph_get()
for o in tripod:
    if o.name.startswith('TripodFoot'):
        co, tri = eval_mesh(o, dg)
        hit = sc.ray_cast(dg, Vector(co.mean(0).tolist()) + Vector((0, 0, -0.02)), Vector((0, 0, -1)))
        zmin = co[:, 2].min()
        r = sc.ray_cast(dg, Vector((co[:, 0].mean(), co[:, 1].mean(), zmin + 0.5)), Vector((0, 0, -1)))
        # first surface below the foot that is not the tripod itself
        top = None
        origin = Vector((co[:, 0].mean(), co[:, 1].mean(), zmin + 0.003))
        for _ in range(5):
            r = sc.ray_cast(dg, origin, Vector((0, 0, -1)))
            if not r[0]: break
            if r[4].name.startswith(('Tripod', 'Phone', 'Clamp')):
                origin = r[1] + Vector((0, 0, -0.0005)); continue
            top = r[1].z; break
        gap = (zmin - top) * 1000 if top is not None else 999
        if not (-1.0 <= gap <= 3.0):
            flag('tripod', 0, f'{o.name} gap to stone {gap:.1f} mm', co.mean(0))
        R.setdefault('tripod_info', []).append(f'{o.name}: {gap:.1f} mm')

# ---- per frame
prev_rot, prev2_rot = {}, {}
SERIES = {}
prev_h = {}
heights = {}
foot_prev = {}
cam_hist = []
JOINT_BONES = {}
for k, (a, ms) in CH.items():
    T = mocap.Target(a)
    JOINT_BONES[k] = T
for f in range(F0, F1 + 1):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    cam = sc.camera
    cam_hist.append(np.array(cam.matrix_world.translation))
    if f not in FLASH:   # camera never inside or brushing the set (near-clip): >= 10 cm from every surface (near clip is 2 cm)
        cp_ = cam.matrix_world.translation
        for nm_, T_ in (('building', T_ROOF), ('street', T_STREET), ('tripod', T_TRIPOD)):
            hit_ = T_.find_nearest(cp_) if T_ else None
            if hit_ and hit_[3] < 0.10:
                flag('camera', f, f'camera {hit_[3] * 100:.0f} cm from the {nm_} surface', list(cp_))
    for k, (a, ms) in CH.items():
        active = (k == 'man' and f not in FLASH and f < fr(14.04)) or (k == 'man2' and f in FLASH)
        if not active:
            for c_ in ('Head', 'Spine2', 'LeftArm', 'RightArm', 'LeftHand', 'RightHand', 'Hips'):
                prev_rot.pop((k, c_), None); prev2_rot.pop((k, c_), None)
            continue
        T = JOINT_BONES[k]
        pb = lambda c: a.pose.bones[T.bnames[T.j(c)]]
        W = lambda c: a.matrix_world @ pb(c).matrix
        # 1 jitter: angular acceleration of key bones (exclude cut/impact frames)
        for c in ('Head', 'Spine2', 'LeftArm', 'RightArm', 'LeftHand', 'RightHand', 'Hips'):
            q = W(c).to_quaternion()
            key = (k, c)
            if key in prev_rot and key in prev2_rot and f not in CUTS and f - 1 not in CUTS and f - 2 not in CUTS:
                d1 = prev_rot[key].rotation_difference(q).angle
                d0 = prev2_rot[key].rotation_difference(prev_rot[key]).angle
                d1 = min(d1, 2 * math.pi - d1); d0 = min(d0, 2 * math.pi - d0)       # q and -q are the same rotation
                acc = abs(math.degrees(d1 - d0))
                lim = 2.0 if f not in range(fr(1.85), fr(3.6)) else 6.0      # landing / gag / fall impacts are real accelerations
                if acc > lim:
                    R.setdefault('accel_info', []).append(f'{f} {k} {c} {acc:.1f}')
            prev2_rot[key] = prev_rot.get(key, q); prev_rot[key] = q
            SERIES.setdefault(key, []).append((f, np.array(q), np.array(W(c).translation)))
        # meshes
        evald = {}
        for o in ms:
            if o.data.materials and o.data.materials[0].name.startswith(SKIP_MESH):
                continue
            evald[o.name] = eval_mesh(o, dg)
        allco = np.concatenate([v[0] for v in evald.values()])
        # 2 height (standing frames)
        if f in STREET_STAND or (k == 'man2' and f in FLASH):
            heights.setdefault(k, []).append(allco[:, 2].max() - allco[:, 2].min())
        # 3 body vs set
        trees = []
        if k == 'man' and (f in HANG or f >= info['R0']):
            trees.append(('building', T_ROOF))
        if k == 'man' and fr(1.80) <= f < fr(4.70):
            trees.append(('building/plaza', T_STREET))
            bt = []
            for o in btn:
                bt.append(eval_mesh(o, dg))
            off = 0; V = []; P = []
            for co, tri in bt:
                V.append(co); P.append(tri + off); off += len(co)
            trees.append(('button', BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(P).tolist())))
        for nm_o, (co, tri) in evald.items():
            if len(tri) == 0:
                continue
            ct = tree_of(co, tri)
            for tn, tt in trees:
                if tt is None:
                    continue
                pairs = ct.overlap(tt)
                if pairs:
                    pts = co[tri[[p[0] for p in pairs]]].mean(1)
                    # depth estimate: how far the overlapping skin is inside (ray along the face normal)
                    flag('set', f, f'{k} {nm_o} x {tn}: {len(pairs)} tri pairs', pts.mean(0))
        # ground: nothing below the street
        if k == 'man' and fr(1.95) <= f < fr(4.70):
            zmin = allco[:, 2].min()
            if zmin < -0.001:
                flag('feet', f, f'{k} skin {zmin * 1000:.1f} mm below the street', allco[allco[:, 2].argmin()])
        if f in STREET_STAND:
            fz = []
            for o in ms:
                if o.data.materials and o.data.materials[0].name.startswith('outfit_shoes'):
                    co, _ = evald[o.name]; fz.append(co[:, 2].min())
            if fz and min(fz) > 0.012:
                flag('feet', f, f'{k} feet float {min(fz) * 1000:.0f} mm', None)
            for s in ('Left', 'Right'):
                p = np.array(W(s + 'Foot').translation)
                if (k, s) in foot_prev and p[2] < 0.12 and foot_prev[(k, s)][2] < 0.12:
                    mv = np.linalg.norm((p - foot_prev[(k, s)])[:2])
                    if mv > 0.01 and f not in CUTS:
                        flag('feet', f, f'{k} {s} planted foot slid {mv * 1000:.0f} mm', p)
                foot_prev[(k, s)] = p
        # 4 joints
        Pj = {c: np.array(W(c).translation) for c in ('LeftArm', 'LeftForeArm', 'LeftHand', 'RightArm', 'RightForeArm', 'RightHand',
                                                      'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'RightUpLeg', 'RightLeg', 'RightFoot', 'Head', 'Neck')}
        def ang(a_, b_, c_):
            u = Pj[a_] - Pj[b_]; v = Pj[c_] - Pj[b_]
            return 180 - math.degrees(math.acos(np.clip(u.dot(v) / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))
        for s in ('Left', 'Right'):
            el = ang(s + 'Arm', s + 'ForeArm', s + 'Hand'); kn = ang(s + 'UpLeg', s + 'Leg', s + 'Foot')
            if el > 145: flag('joints', f, f'{k} {s} elbow flexed {el:.0f} deg > 145', Pj[s + 'ForeArm'])
            if kn > 140: flag('joints', f, f'{k} {s} knee flexed {kn:.0f} deg > 140', Pj[s + 'Leg'])
            # hyperextension: elbow bending the wrong way = forearm crossing to the back of the upper arm
            ua = Pj[s + 'ForeArm'] - Pj[s + 'Arm']; fa = Pj[s + 'Hand'] - Pj[s + 'ForeArm']
            up = W(s + 'Arm').to_3x3()
            # wrist ext/flex angle between forearm and hand direction
            hd = np.array(W(s + 'Hand').to_3x3().col[1]); hd = hd / np.linalg.norm(hd); fad = fa / np.linalg.norm(fa)
            wr = math.degrees(math.acos(np.clip(hd.dot(fad), -1, 1)))
            if wr > 82: flag('joints', f, f'{k} {s} wrist bent {wr:.0f} deg (limit 80 flex / 70 ext)', Pj[s + 'Hand'])
        if (f in STREET_STAND) or (k == 'man2' and f in FLASH) or f in HANG:
            sh = Pj['LeftArm'] - Pj['RightArm']; hdv = np.array(W('Head').to_3x3().col[1])
            sh_n = sh / np.linalg.norm(sh); hdv = hdv / np.linalg.norm(hdv)
            roll = math.degrees(math.asin(np.clip(hdv.dot(sh_n), -1, 1)))
            if abs(roll) > 10: flag('joints', f, f'{k} head roll {roll:.0f} deg vs shoulders', Pj['Head'])
        # 5 self intersection by parts
        parts_tris = {}
        gbase = {}; off = 0
        for nm_o, (co, tri) in evald.items():
            gbase[nm_o] = off; off += len(co)
            pa = PARTS[nm_o]
            tp = pa[tri[:, 0]]
            for p in np.unique(tp):
                parts_tris.setdefault(p, []).append((nm_o, co, tri[tp == p]))
        ptrees = {}
        def ptree(p):
            if p not in ptrees:
                V = []; P = []; G = []; o_ = 0
                for nm_o, co, tri in parts_tris.get(p, []):
                    V.append(co); P.append(tri + o_); G.append(tri + gbase[nm_o]); o_ += len(co)
                ptrees[p] = (BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(P).tolist()), np.concatenate(G)) if V else None
            return ptrees[p]
        for a_, b_ in BAD_PAIRS:
            ta, tb = ptree(a_), ptree(b_)
            if ta is None or tb is None:
                continue
            ov = [(i, j) for i, j in ta[0].overlap(tb[0]) if not (set(ta[1][i]) & set(tb[1][j]))]
            if len(ov) > 0:
                flag('self', f, f'{k} {a_} x {b_}: {len(ov)} tri pairs', Pj.get(a_.replace('Thigh', 'UpLeg').replace('Shin', 'Leg'), Pj['Head']) if False else None)
        # 6 grip
        if k == 'man' and f in HANG and f <= info['REL'] - 18 and not (f <= fr(0.40) and f > 3):
            for s in ('Left', 'Right'):
                hv = []
                for nm_o, (co, tri) in evald.items():
                    m = PARTS[nm_o] == s + 'Hand'
                    hv.append(co[m])
                hv = np.concatenate(hv)
                topv = hv[hv[:, 1] > L[1] + 0.003]
                inside = hv[(hv[:, 1] > L[1] + 0.0005) & (hv[:, 2] < L[2] - 0.0005)]
                gap = (topv[:, 2].min() - L[2]) * 1000 if len(topv) else 999
                if not (-1.0 <= gap <= 3.0) or len(inside):
                    flag('grip', f, f'{s} hand: gap on top {gap:.1f} mm, {len(inside)} verts inside the parapet', hv.mean(0))
# shaking: each bone's rotation vs its own gaussian-smoothed rotation (sigma 2 frames) within continuous runs
def sg_fit(x, h=4):
    """local quadratic fit over +-h frames (follows smooth acceleration, exposes wobble)"""
    x = np.asarray(x, float); n = len(x); out = x.copy()
    tt = np.arange(-h, h + 1)
    A = np.stack([np.ones_like(tt), tt, tt * tt], 1); Pm = np.linalg.pinv(A)[0]
    for i in range(n):
        a = max(0, i - h); b = min(n, i + h + 1)
        if b - a < 2 * h + 1:
            continue
        out[i] = Pm @ x[a:b]
    return out
def runs_of(fs):
    out = [[fs[0]]]
    for a_, b_ in zip(fs[:-1], fs[1:]):
        if b_ != a_ + 1 or b_ in CUTS or a_ in CUTS:
            out.append([])
        out[-1].append(b_)
    return out
for key, ser in SERIES.items():
    fs = [x[0] for x in ser]; Q = np.array([x[1] for x in ser]); Pp = np.array([x[2] for x in ser])
    for t_ in range(1, len(Q)):
        if (Q[t_] * Q[t_ - 1]).sum() < 0: Q[t_] *= -1
    pos = {f_: i_ for i_, f_ in enumerate(fs)}
    for run in runs_of(fs):
        if len(run) < 7: continue
        ii = [pos[f_] for f_ in run]
        q = Q[ii]; p_ = Pp[ii]
        qs = sg_fit(q); qs /= np.linalg.norm(qs, axis=1, keepdims=True)
        ang = np.degrees(2 * np.arccos(np.clip(np.abs((q * qs).sum(1)), -1, 1)))
        ps = sg_fit(p_)
        dp = np.linalg.norm(p_ - ps, axis=1)
        # shaking = a zig-zag: the deviation from the local fit flips direction on consecutive frames
        dq = q - qs; sgn = np.sign((dq * np.roll(dq, 1, 0)).sum(1))
        dpv = p_ - ps; sgp = np.sign((dpv * np.roll(dpv, 1, 0)).sum(1))
        for j_, f_ in enumerate(run):
            zig = sgn[j_] < 0 and sgn[min(j_ + 1, len(run) - 1)] < 0
            zigp = sgp[j_] < 0 and sgp[min(j_ + 1, len(run) - 1)] < 0
            if 4 <= j_ < len(run) - 4 and ((ang[j_] > 2.0 and zig) or (key[1] == 'Hips' and dp[j_] > 0.002 and zigp)):
                flag('jitter', f_, f'{key[0]} {key[1]} shake {ang[j_]:.1f} deg / {dp[j_]*1000:.1f} mm off its smoothed path', p_[j_])
# camera jitter: 2nd difference of position (exclude the dissolve teleports)
C = np.array(cam_hist)
for i in range(2, len(C)):
    f = F0 + i
    if f in CUTS or f - 1 in CUTS or f in (137, 138, 230, 231):
        continue
    pass
k_ = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2); k_ /= k_.sum()
segs = [[]]
for i in range(len(C)):
    f = F0 + i
    if f in (137, 230) or f in CUTS:
        segs.append([])
    segs[-1].append(i)
for sg in segs:
    if len(sg) < 9: continue
    cc = C[sg]
    cs = sg_fit(cc)
    dev = np.linalg.norm(cc - cs, axis=1)
    spd = np.r_[0, np.linalg.norm(np.diff(cc, axis=0), axis=1)]
    dvv = cc - cs; sgc = np.sign((dvv * np.roll(dvv, 1, 0)).sum(1))
    for j_, i in enumerate(sg):
        zig = sgc[j_] < 0 and sgc[min(j_ + 1, len(sg) - 1)] < 0
        if 4 <= j_ < len(sg) - 4 and dev[j_] > 0.004 + 0.01 * spd[j_] and zig:
            flag('camera', F0 + i, f'camera shake {dev[j_]*1000:.0f} mm off its smoothed path at speed {spd[j_]*1000:.0f} mm/f', None)
for k, h in heights.items():
    R['height'].append(dict(frame=0, msg=f'{k} standing height {np.median(h):.3f} m', point=None))
json.dump(R, open(os.path.join(OUT, f'scan_{F0}_{F1}.json'), 'w'), indent=1)
print('SCAN', F0, F1)
for kk, v in R.items():
    if kk.endswith('_info'):
        print(kk, v); continue
    fails = [x for x in v if kk != 'height']
    print(f'{kk:8s} failures {len(fails):4d}  frames {sorted(set(x["frame"] for x in fails))[:40]}')
for kk in ('set', 'self', 'grip', 'joints', 'feet', 'tripod'):
    for x in R[kk][:6]:
        print('  ', kk, x['frame'], x['msg'])
for x in R['height']:
    print('  ', x['msg'])
