"""Shots 1-5 (living room): builds build/room.blend - set, idiot with layered mocap, props, face, camera.
python room_build.py -- [test]"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FPS = 30
END_T = 7.2                       # room scene runs until the wipe to the station at ~7.0 s
NF = int(END_T * FPS)
W = {w['w'].strip('.,').lower() + f"@{i}": w for i, w in enumerate(json.load(open(os.path.join(R, 'words.json'))))}
words = json.load(open(os.path.join(R, 'words.json')))

clear(); cam = render_setup((540, 960), int(os.environ.get("SAMPLES", 16)))
s = bpy.context.scene; s.frame_start, s.frame_end = 1, NF
daylight(sun_rot=(math.radians(55), 0, math.radians(-30)), sun=2.0, sky=0.45)
g, objs = living_room()
area('Window', (1.9, -3.2, 2.9), (1.9, -0.8, 0.8), 600, 3.0, (1.0, 0.97, 0.92))
HIP = (1.9, -0.92)

c = idiot(); arm = c['arm']
body = next(o for o in c['objs'] if o.type == 'MESH' and o.data.materials and o.data.materials[0].name.endswith('Bodymat_1'))
fk = face_keys(body)

# ---- motion: seated legs + gesture upper body (all CMU mocap)
base = mocap.Sequence(FPS); base.add('sit_down_get_up', start=1.9, end=2.1, hold=END_T + 0.5)
up = mocap.Sequence(FPS)
up.add('wave', start=0.9, end=2.4)                          # 0.0-1.15  proudly holds the bag up
up.add('pass_object', start=0.2, end=3.3, blend=0.35)      # 1.15-3.9  bag to the nose, sniff, lowers it (cough)
up.add('phone_answer', start=1.45, end=2.4, blend=0.35, hold=3.2)   # 3.9-  phone up to the ear ("called 911"), then he stays on the call
left = mocap.Sequence(FPS)                                 # left arm (bag hand): same clips, holds the bag at his chest during the call
left.add('wave', start=0.9, end=2.4)
left.add('pass_object', start=0.2, end=2.6, blend=0.35, hold=1.8)
left.add('argue', start=3.2, end=4.4, blend=0.35)
left.add('argue', start=5.4, end=8.0, blend=0.35)
right = mocap.Sequence(FPS)                                # right arm: phone held at his belly, then to the ear, then the rant
right.add('look_at_device', start=1.6, end=5.85)
right.add('phone_answer', start=1.45, end=2.4, blend=0.35, hold=3.2)  # phone stays at his ear, right arm still
F = NF + 10
wL = np.ones(F)
wR = np.ones(F)
res = layered(arm, base, up, HIP, 0, 0.057, wL, wR, gripL=np.ones(F), gripR=0.3 + 0.3 * ramp(F, FPS, [(4.55, 99)], 0.3), left_seq=left, right_seq=right)
lift = mocap.fix_floor(arm, res); print(f'feet lifted out of the floor by {lift * 100:.1f} cm')
print('marks', res.info.get('marks'))

# ---- sofa lowered so he sits ON the cushion (cushion squashes ~1 cm)
bpy.context.scene.frame_set(1)
pants = next(o for o in c['objs'] if o.type == 'MESH' and o.data.materials and o.data.materials[0].name.endswith('Bottommat'))
sofa = bpy.data.objects['Object_30']; inv = sofa.matrix_world.inverted()
def cushion_z(x, y):
    ok, l, *_ = sofa.ray_cast(inv @ Vector((x, y, 3)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
    return (sofa.matrix_world @ l).z if ok else None
# deepest any part of his trousers goes into the cushion over all frames (sampled) -> lower the sofa by that
sink = 0.0
for f in range(1, NF + 1, 2):
    bpy.context.scene.frame_set(f)
    P0 = mesh_point_cloud([pants])
    sel = P0[(np.abs(P0[:, 0] - HIP[0]) < 0.35) & (P0[:, 1] > -1.25) & (P0[:, 1] < -0.72)][::3]
    for p in sel:
        cz = cushion_z(p[0], p[1])
        if cz is not None and cz - 0.12 < p[2] < cz + 0.3: sink = max(sink, cz - p[2])
sink += 0.004
COUCH = [bpy.data.objects[n] for n in ('Object_30', 'Object_7', 'Object_19', 'Object_13')]
# remove the throw pillow that would sit where he sits (pillows are separate islands of Object_19)
pil = bpy.data.objects['Object_19']; mw = pil.matrix_world
bm = bmesh.new(); bm.from_mesh(pil.data); bm.verts.ensure_lookup_table()
seen = set(); kill = []
for v in bm.verts:
    if v.index in seen: continue
    isl, stack = [], [v]
    while stack:
        x = stack.pop()
        if x.index in seen: continue
        seen.add(x.index); isl.append(x)
        stack.extend(e.other_vert(x) for e in x.link_edges)
    cen = sum(((mw @ q.co) for q in isl), Vector()) / len(isl)
    if abs(cen.x - HIP[0]) < 0.75 and cen.y > -1.3: kill += isl
bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(pil.data); bm.free()
for o in COUCH:
    o.matrix_world = Matrix.Translation((0, 0, -sink)) @ o.matrix_world
os.environ.setdefault('SINK', '0.20')   # measured with side views: thighs/buttocks rest on the cushion
if os.environ.get('SINK'):
    extra = float(os.environ['SINK']) - sink
    for o in COUCH: o.matrix_world = Matrix.Translation((0, 0, -extra)) @ o.matrix_world
    sink += extra
for it in range(0 if os.environ.get('SINK') else 3):                           # refine against the mesh check: no part of him inside the sofa
    rp = mocap.check(arm, res, obstacles=COUCH[:2], every=4, verbose=False)['props']
    deep = max([max(x[1] for x in v) for k, v in rp.items() if not k.endswith('hand') and not k.endswith('forearm')] + [0]) / 100
    if deep < 0.01: break
    for o in COUCH: o.matrix_world = Matrix.Translation((0, 0, -(deep + 0.005))) @ o.matrix_world
    sink += deep + 0.005
print(f'sofa lowered {sink * 100:.1f} cm')

# ---- face: proud smile -> disgust (sniff) -> cough -> angry rant; blinks
key_shape(body, 'smile', [(1, 0.9), (30, 1.0), (40, 0.0)])
key_shape(body, 'disgust', [(44, 0), (56, 1.0), (100, 1.0), (118, 0.6), (125, 0.3), (135, 0)])
key_shape(body, 'cough', [(92, 0), (96, 1.0), (100, 0.2), (104, 0.9), (108, 0)])
key_shape(body, 'angry', [(122, 0), (135, 0.7), (150, 1.0), (NF, 1.0)])
blinks = [26, 112, 168, 205]
key_shape(body, 'blink', sum([[(b - 2, 0), (b, 1), (b + 2, 0)] for b in blinks], []))
mocap.nod(arm, res, at_frame=92, count=2, deg=-9, cycle=0.22)        # the cough: head jerks forward twice

# ---- phone held normally against his right ear: once the hand arrives, the right arm stays still there
T = res.T
def pbone(n): return next(p for p in arm.pose.bones if p.name.startswith('mixamorig:' + n + '_') or p.name == 'mixamorig:' + n)
rh_track = bone_track(arm, ['RightHand'], list(range(1, NF + 1)))['RightHand']
spd = np.linalg.norm(np.gradient(rh_track, axis=0), axis=1) * FPS
F_EAR = next(f for f in range(int(4.3 * FPS), NF) if spd[f] < 0.03 and spd[f + 1] < 0.03) + 1   # scene frame the hand settles
bpy.context.scene.frame_set(F_EAR)
hb = pbone('Head'); Hm = arm.matrix_world @ hb.matrix; Hr = arm.matrix_world @ hb.bone.matrix_local
# head axes: which local axis was world forward (-Y) / his left (+X) / up (+Z) in the rest pose
R0 = Hr.to_3x3().normalized(); R1 = Hm.to_3x3().normalized()
def ax(world):
    loc = R0.inverted() @ Vector(world); return (R1 @ loc).normalized()
fwd, lft, upv = ax((0, -1, 0)), ax((1, 0, 0)), ax((0, 0, 1))
hc = Hm.translation
ear = hc - lft * 0.088 + upv * 0.062 + fwd * 0.004        # just outside his right ear (phone back of the screen touches it)
mouth = hc - lft * 0.088 + upv * -0.005 + fwd * 0.10      # level with the corner of his mouth, same side plane
d = (mouth - ear).normalized()
Z = -d                                                    # phone +Z (top) toward the ear
Yv = -lft                                                 # screen (-Y) faces his cheek (+left = toward the head)
Xv = Yv.cross(Z).normalized(); Zv = Xv.cross(Yv).normalized()
PH_EAR = Matrix.Translation(ear + d * 0.063) @ Matrix((Xv, Yv, Zv)).transposed().to_4x4()
# hand holds the phone's back: palm toward his head, fingers along the phone toward its top, thumb on the front edge
P = mocap.target_fk(T, res.M, res.hips)
ih = T.map['RightHand']
Rrest = T.R[ih]
def hand_basis(Pf):
    a = Pf[T.map['RightHandMiddle1']] - Pf[ih]; sd = Pf[T.map['RightHandIndex1']] - Pf[T.map['RightHandPinky1']]
    a /= np.linalg.norm(a); n = np.cross(a, sd); n /= np.linalg.norm(n); s_ = np.cross(n, a)
    return a, s_, n
Prest = T.H
a0, s0, n0 = hand_basis(Prest)                               # rest-pose hand axes (world) -> bone-local
Bl = Rrest.T @ np.stack([a0, s0, n0], 1)
aw = np.array(Zv); nw = np.array(-lft); sw = np.cross(nw, aw); sw /= np.linalg.norm(sw); nw = np.cross(aw, sw)
Rgoal = np.stack([aw, sw, nw], 1) @ Bl.T                      # world rotation of the hand bone at the ear
palm_c = np.array(ear + d * 0.063) - np.array(lft) * 0.018   # palm on the back of the phone
wrist_goal = palm_c - aw * 0.075
w = ramp(len(res.M), FPS, [((F_EAR - 1) / FPS - 0.25, 99)], 0.35)       # ease in over the last moment of the lift
tgt = P[:, ih] * (1 - w[:, None]) + wrist_goal * w[:, None]
M2 = mocap.arm_ik(T, res.M, res.hips, 'Right', tgt, P)
Lh = {i: np.swapaxes(res.M[:, T.parent[i]], -1, -2) @ res.M[:, i] for i in T.order if T.parent[i] >= 0}
M2[:, ih] = mocap.slerp_mats(M2[:, ih], np.repeat(Rgoal[None], len(M2), 0), w)
desc = set([ih])
for i in T.order:
    if T.parent[i] in desc:
        desc.add(i); M2[:, i] = M2[:, T.parent[i]] @ Lh[i]
res.M = M2
mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name)
print('phone reaches the ear at frame', F_EAR)

# ---- props
frames = list(range(1, NF + 1))
tr = bone_track(arm, ['LeftHandThumb2', 'LeftHandThumb3', 'LeftHandIndex2', 'LeftHandIndex3', 'LeftHandIndex1', 'LeftHandPinky1', 'LeftHand',
                      'RightHand', 'RightHandMiddle1', 'RightHandIndex1', 'RightHandPinky1', 'Head', 'Neck', 'Spine2'], frames)
tip = lambda a, b: tr[b] + (tr[b] - tr[a]) * 0.9         # end bones of this rig are broken -> extrapolate fingertips
pinch = (tip('LeftHandThumb2', 'LeftHandThumb3') + tip('LeftHandIndex2', 'LeftHandIndex3')) / 2
across = tr['LeftHandIndex1'] - tr['LeftHandPinky1']
yaw = np.unwrap(np.arctan2(across[:, 1], across[:, 0]))
bag = weed_bag(); hang_from(bag, pinch, 0.047, FPS, yaw)
# phone in the right hand: centred on the palm, screen to the palm, long side along the fingers
ph = phone()
h, m1 = Vector(tr['RightHand'][0]), Vector(tr['RightHandMiddle1'][0])
i1, p1 = Vector(tr['RightHandIndex1'][0]), Vector(tr['RightHandPinky1'][0])
along = (m1 - h).normalized(); side = (i1 - p1).normalized()
nrm = along.cross(side).normalized()                  # palm normal (right hand)
Rm = Matrix((side, -nrm, along)).transposed()          # in the palm at his belly: screen up toward his face
PALM = Matrix.Translation(h + along * 0.09 - nrm * 0.03) @ Rm.to_4x4()
rhb = pbone('RightHand')
HAND = []
for f in frames:
    bpy.context.scene.frame_set(f); HAND.append((arm.matrix_world @ rhb.matrix).copy())
O1 = HAND[0].inverted() @ PALM                         # grip at the belly
O2 = HAND[F_EAR + 8].inverted() @ PH_EAR               # grip at the ear (hand fully settled)
ph.rotation_mode = 'QUATERNION'
for f in frames:
    u = min(1.0, max(0.0, (f - (F_EAR - 14)) / 14)); u = u * u * (3 - 2 * u)     # hand turns the phone as it lifts
    l1, q1, _ = O1.decompose(); l2, q2, _ = O2.decompose()
    O = Matrix.Translation(l1.lerp(l2, u)) @ q1.slerp(q2, u).to_matrix().to_4x4()
    Mw = HAND[f - 1] @ O
    ph.location, ph.rotation_quaternion = Mw.translation, Mw.to_quaternion()
    ph.keyframe_insert('location', frame=f); ph.keyframe_insert('rotation_quaternion', frame=f)
# contact check: phone vs his head at the ear frame
bpy.context.scene.frame_set(F_EAR + 5)
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get()
bt = BVHTree.FromObject(body, dg); pe = ph.evaluated_get(dg); pm = pe.to_mesh()
dmin = min((bt.find_nearest(body.matrix_world.inverted() @ (pe.matrix_world @ v.co))[3] or 9) for v in pm.vertices) * body.matrix_world.to_scale().x
pe.to_mesh_clear(); print(f'phone-to-head min distance at the ear: {dmin * 100:.1f} cm')
mess = []
cb = crumpled('ChipBag', (0.24, 0.32, 0.06), (0.85, 0.35, 0.05), 0.7, 0.4); drop_to(cb, 2.6, -0.85, 1.5, ignore=[bag, ph]); mess.append(cb)
for i, (x, y, col) in enumerate([(1.75, -2.2, (0.7, 0.05, 0.05)), (2.05, -2.45, (0.1, 0.3, 0.7))]):
    sc = soda_can(f'Can{i}', col); drop_to(sc, x, y, 1.5); mess.append(sc)
for i, (x, y) in enumerate([(1.4, -1.9), (2.4, -1.5), (1.0, -2.6), (2.3, -2.1)]):
    w = crumpled(f'Wrapper{i}', (0.09, 0.05, 0.03), [(0.9, 0.75, 0.1), (0.6, 0.1, 0.5), (0.2, 0.6, 0.85), (0.9, 0.9, 0.9)][i], 0.6, i)
    drop_to(w, x, y, 1.5); mess.append(w)

# ---- checks
rep = mocap.check(arm, res, obstacles=COUCH, verbose=False)
summ = {k: (len(v) if hasattr(v, '__len__') else v) for k, v in rep.items()}
print('mocap.check summary', summ)
def _rng(v):
    if isinstance(v, dict): return {k: _rng(x) for k, x in v.items()}
    if isinstance(v, list) and v and isinstance(v[0], tuple):
        return {'frames': [int(x[0]) for x in v], 'max_cm': max(float(x[1]) for x in v)}
    return str(v)
json.dump(_rng(rep), open(os.path.join(R, 'build', 'room_check.json'), 'w'))
np.savez(os.path.join(R, 'build', 'room_tracks.npz'), **tr, pinch=pinch)
rim((HIP[0], HIP[1], 1.0), (-0.6, 0.8), 2.2, 220, 0.9)

# ---- camera: one flying camera, brisk eased travel moves between framings (CLAUDE.md 6 + 13)
from bpy_extras.object_utils import world_to_camera_view
BAG, PHO = [], []
for f in frames:
    bpy.context.scene.frame_set(f)
    BAG.append(np.array(bag.matrix_world.translation)); PHO.append(np.array(ph.matrix_world.translation))
BAG, PHO = np.array(BAG), np.array(PHO)
HEAD = tr['Head']; CHEST = tr['Spine2']
def at(arr, t): return arr[min(len(arr) - 1, max(0, int(round(t * FPS))))]
def face(t): return at(HEAD, t) + np.array([0, -0.07, 0.07])
V = np.array
def ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
def s1(t):   # 0-2.7 "He bought weed. But he didn't like weed": tight on his proud face, smooth pull-back, then a gentle push-in as he sniffs
    u = ease(t / 1.1); p = ease((t - 1.3) / 1.4)
    near = face(t) + V([0.05, -0.45, 0.02])
    wide = V([HIP[0] + 0.35, HIP[1] - 2.05, 1.18])
    mid = (face(t) + at(BAG, t)) / 2
    loc = near * (1 - u) + wide * u
    loc = loc + (mid + V([0.25, -1.05, 0.05]) - loc) * 0.55 * p          # push back in toward face + bag
    tg = face(t) * (1 - u) + (mid + V([0, 0, -0.18])) * u
    tg = tg + (mid - tg) * p
    return loc, tg, 40 - 6 * u + 6 * p
def s2(t):   # 2.7-4.2 "It was bad weed": the dry buds in his fingers, slow creep
    u = min(1, max(0, (t - 2.7) / 1.5))
    return at(BAG, t) + V([0.26, -0.2, 0.03]) * (1 - 0.12 * u), at(BAG, t) + V([0, 0, -0.012]), 55
def s3(t):   # 4.2-7.0 "So he called 911 to complain about weed": him with phone + bag, gentle slide across the front
    u = min(1, max(0, (t - 4.2) / 2.8))
    cc = at(CHEST, t)
    return cc + V([0.55 - 0.5 * u, -1.7 - 0.15 * u, 0.28]), cc + V([0, 0, 0.18]), 32
SEGS = [(0.0, s1), (2.7, s2), (4.2, s3)]
TRAVEL = {2.7: 0.75, 4.2: 0.8}
def cam_at(t):
    i = max(k for k, (t0, _) in enumerate(SEGS) if t >= t0)
    l, tg, ln = SEGS[i][1](t)
    T0 = SEGS[i][0]
    if i > 0 and t < T0 + TRAVEL[T0]:
        u = (t - T0) / TRAVEL[T0]; e = 1 - (1 - u) ** 3                   # smooth glide: starts brisk, lands soft
        l0, tg0, ln0 = SEGS[i - 1][1](t)
        l = l0 * (1 - e) + l * e; tg = tg0 * (1 - e) + tg * e; ln = ln0 * (1 - e) + ln * e
    return l, tg, ln
cam.data.sensor_width = 36
track = []
for f in frames:
    t = (f - 1) / FPS
    l, tg, ln = cam_at(t)
    aim(cam, l, tg, ln)
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam.data.keyframe_insert('lens', frame=f)
for fc in cam.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
# euler continuity
import mathutils
prev = None
for f in frames:
    bpy.context.scene.frame_set(f)
    e = cam.rotation_euler.copy()
    if prev is not None: e.make_compatible(prev)
    cam.rotation_euler = e; cam.keyframe_insert('rotation_euler', frame=f); prev = e
# head position on screen (for the opening "IDIOT" arrow)
scr = []
for f in frames[:45]:
    bpy.context.scene.frame_set(f)
    p = world_to_camera_view(bpy.context.scene, cam, Vector(face((f - 1) / FPS)))
    scr.append([f, p.x, p.y])
json.dump(scr, open(os.path.join(R, 'build', 'room_head_screen.json'), 'w'))

if 'test' in args:
    out = '/tmp/claude-0/rt'; os.makedirs(out, exist_ok=True)
    for t in (0.1, 0.8, 1.9, 3.2, 4.7, 6.0):
        f = int(t * FPS) + 1; bpy.context.scene.frame_set(f)
        hd = tr['Head'][f - 1]
        aim(cam, (hd[0] + 0.5, hd[1] - 2.0, hd[2] - 0.2), (hd[0], hd[1], hd[2] - 0.35), 35)
        still(f'{out}/t_{t:.1f}.png')
else:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(R, 'build', 'room.blend'))
