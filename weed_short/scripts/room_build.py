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
up.add('phone_answer', start=1.45, end=2.9, blend=0.35)    # 3.9-5.0   phone to the ear ("called 911")
up.add('argue', start=3.2, end=4.4, blend=0.35)            # 5.0-      angry, holds the phone out, shakes the bag at it
up.add('argue', start=5.4, end=8.0, blend=0.35)
left = mocap.Sequence(FPS)                                 # left arm (bag hand): same clips, holds the bag at his chest during the call
left.add('wave', start=0.9, end=2.4)
left.add('pass_object', start=0.2, end=2.6, blend=0.35, hold=1.8)
left.add('argue', start=3.2, end=4.4, blend=0.35)
left.add('argue', start=5.4, end=8.0, blend=0.35)
right = mocap.Sequence(FPS)                                # right arm: phone held at his belly, then to the ear, then the rant
right.add('look_at_device', start=1.6, end=5.85)
right.add('phone_answer', start=1.45, end=2.9, blend=0.35)
right.add('argue', start=3.2, end=4.4, blend=0.35)
right.add('argue', start=5.4, end=8.0, blend=0.35)
F = NF + 10
wL = np.ones(F)
wR = np.ones(F)
res = layered(arm, base, up, HIP, 0, 0.057, wL, wR, gripL=np.ones(F), gripR=np.full(F, 0.3), left_seq=left, right_seq=right)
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
bpy.context.scene.frame_set(1)
ph = phone()
h, m1 = Vector(tr['RightHand'][0]), Vector(tr['RightHandMiddle1'][0])
i1, p1 = Vector(tr['RightHandIndex1'][0]), Vector(tr['RightHandPinky1'][0])
along = (m1 - h).normalized(); side = (i1 - p1).normalized()
nrm = along.cross(side).normalized()                  # palm normal (right hand)
Rm = Matrix((side, -nrm, along)).transposed()          # phone X across, -Y (screen) toward palm, Z along fingers
ph.matrix_world = Matrix.Translation(h + along * 0.06 - nrm * 0.03) @ Rm.to_4x4()
parent_to_bone(ph, arm, 'RightHand')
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
def s1(t):   # opening (13.2a): tight on his proud face, fast pull back to reveal him + the bag on the couch
    u = 1 - (1 - min(1, t / 1.0)) ** 3
    a = face(t) + V([0.05, -0.42, 0.02]); b = V([HIP[0] + 0.45, HIP[1] - 1.95, 1.2])
    tg = face(t) * (1 - u) + ((face(t) + at(BAG, t)) / 2 + V([0, 0, -0.25])) * u
    return a * (1 - u) + b * u + V([0.08 * max(0, t - 1.0), 0, 0]), tg, 42 - 10 * u
def s2(t):   # push in on his face sniffing the bag
    u = min(1, max(0, (t - 1.15) / 1.5))
    return face(t) + V([0.34, -0.85, -0.02]) * (1 - 0.35 * u), face(t) * 0.65 + at(BAG, t) * 0.35, 45
def s3(t):   # macro insert: the sad dry buds in his fingers, slow creep
    u = min(1, max(0, (t - 2.65) / 1.25))
    return at(BAG, t) + V([0.26, -0.1, 0.0]) * (1 - 0.25 * u), at(BAG, t) + V([0, 0, -0.012]), 62
def s4(t):   # object-follow: ride with the phone up to his ear
    u = min(1, max(0, (t - 3.9) / 1.1))
    p = at(PHO, t)
    return p + V([-0.32, -0.5, 0.02 + 0.05 * u]), p * (1 - 0.5 * u) + face(t) * 0.5 * u, 38
def s5(t):   # wrap-around from his side to his front while he rants
    u = min(1, max(0, (t - 5.0) / 1.6)); u = 1 - (1 - u) ** 2
    th = math.radians(196 + 64 * u + 6 * max(0, t - 6.6))
    cc = at(CHEST, t)
    return cc + V([1.45 * math.cos(th), 1.45 * math.sin(th), 0.12]), cc + V([0, 0, 0.12]), 30
SEGS = [(0.0, s1), (1.15, s2), (2.65, s3), (3.9, s4), (5.0, s5)]
TRAVEL = 0.45
def cam_at(t):
    i = max(k for k, (t0, _) in enumerate(SEGS) if t >= t0)
    l, tg, ln = SEGS[i][1](t)
    if i > 0 and t < SEGS[i][0] + TRAVEL:
        u = (t - SEGS[i][0]) / TRAVEL; e = 1 - (1 - u) ** 3                 # fast start, soft landing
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
