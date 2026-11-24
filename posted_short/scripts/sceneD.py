"""SHOTS 12-17 (knock, arrest, police car, drive away) global frames 476-801"""
from common import *
from mathutils import Quaternion
import props as P
from sets import plane as _pl
args = sys.argv[sys.argv.index('--') + 1:]
quality = args[0]; frames = [int(x) for x in args[1].split(',')] if len(args) > 1 and args[1] else None
FA, FB = 476, 801
scn, cam = setup((720, 1280)); sun(3.5)
e, new, door, hinge, db = house((0, 0, 0))
street((0, 16.5, 0), length=110)
ph('island_tree_02', loc=(9, 6, 0.13)); ph('shrub_01', loc=(-3.5, 6.2, 0.13)); ph('island_tree_02', loc=(-12, 7, 0.13))
for tx in (-22, 22, 44): import_usd(A + "buildings/suburban_house/Suburban_House.usdz", 0.01, loc=(tx, -2, 0))
for tx in (-20, 4, 26): import_usd(A + "buildings/suburban_house/Suburban_House.usdz", 0.01, loc=(tx, 35, 0), rot_z=180)
mn, mx = db; dc = Vector(((mn[0] + mx[0]) / 2, mx[1], 0))
pz = ground_z(dc.x, dc.y + 0.8, z_from=1.5, ignore=('front_door',))
# hallway floor + dim light just inside the door (seen through the doorway)
_pl('hall_floor', (dc.x, dc.y - 1.0, pz + 0.002), (1.6, 2.0), mat=tex_mat('hall', 'laminate_floor_02', 1.0), uv_scale=1.0)
point('hall_light', (dc.x, dc.y - 1.2, pz + 2.2), 120, (1, 0.85, 0.7), 0.2)
area('porch_fill', (dc.x + 0.8, dc.y + 2.2, pz + 2.1), (dc.x, dc.y - 0.3, pz + 1.2), 160, 1.5)
# door: closed for the knock, swings open at 524
hinge.rotation_euler[2] = 0; hinge.keyframe_insert('rotation_euler', frame=522)
hinge.rotation_euler[2] = math.radians(88); hinge.keyframe_insert('rotation_euler', frame=533)
# ---------------- cop knocking (3 knocks), then reaching to cuff him
cop = dress(character('cop'))
KN = [('high_five', 0.55, 1.05, 0.0, 1.5), ('high_five', 0.65, 1.05, 0.12, 1.5), ('high_five', 0.65, 1.05, 0.12, 1.5), ('idle_still', 1.0, 1.6, 0.3), ('pass_object', 1.8, 5.0, 0.35)]
def place_cop(ydoor_gap):
    return animate(cop, KN, (dc.x + 0.12, dc.y + ydoor_gap), 0, pz, start_frame=FA)
rc = place_cop(0.7)
print('cop floor lift', mocap.fix_floor(cop['arm'], rc))
Tt = rc.T; Pp = mocap.target_fk(Tt, rc.M, rc.hips); R = np.array(rc.Mx)[:3, :3]; t = np.array(rc.Mx)[:3, 3]
rh = Pp[:, Tt.map['RightHand']] @ R.T + t
reach = rh[:45, 1].min()           # nearest the hand gets to the door during the knocks
gap = 0.7 - (reach - (dc.y + 0.07))
top = cop['arm']
while top.parent: top = top.parent
i_r = int(np.argmin(rh[:45, 1])); dxx = (dc.x + 0.1) - rh[i_r, 0]
top.location.y -= (reach - (dc.y + 0.07)); top.location.x += dxx
bpy.context.view_layer.update()
rh = rh + np.array([dxx, -(reach - (dc.y + 0.07)), 0])
knock_frames = [int(FA + i) for i in np.nonzero((rh[1:-1, 1] < rh[:-2, 1]) & (rh[1:-1, 1] <= rh[2:, 1]) & (rh[1:-1, 1] < dc.y + 0.12))[0] + 1]
print('knocks at', knock_frames, 'hand z', rh[:45, 2].max())
scn.frame_set(600)
# make a fist while knocking (finger pose only)
for b in cop['arm'].pose.bones:
    if 'RightHand' in b.name and any(k in b.name for k in ('Index', 'Middle', 'Ring', 'Pinky')) and b.name[-1:] in '123' or ('RightHandIndex' in b.name):
        pass
def fist(arm, side, f0, f1, amount=70):
    names = [b for b in arm.pose.bones if side + 'Hand' in b.name and any(k in b.name for k in ('Index', 'Middle', 'Ring', 'Pinky')) and 'Ctrl' not in b.name]
    for b in names:
        for f in range(f0, f1 + 1, 3):
            scn.frame_set(f)
            b.rotation_quaternion = b.rotation_quaternion @ Quaternion((1, 0, 0), math.radians(amount))
            b.keyframe_insert('rotation_quaternion', frame=f)
fist(cop['arm'], 'Right', FA, FA + 50)
# ---------------- the idiot in the doorway, handcuffed
idiot = dress(character('idiot'))
for o in [idiot['backpack']] + list(idiot['backpack'].children_recursive) + [o for o in bpy.data.objects if o.name.startswith('bp_strap')]:
    o.hide_render = True
ri = animate(idiot, [('surprised', 3.55, 4.1, 0.0), ('two_hand_work', 2.5, 6.0, 0.35)], (dc.x + 0.05, dc.y - 0.4), 180, pz, start_frame=523)
mocap.fix_floor(idiot['arm'], ri)
CLICK = 534
def cuffs_pair(name):
    st = pbr('steel', (0.72, 0.72, 0.74), 0.22, 1.0)
    rings = []
    for s in (0, 1):
        r_ = P.lathe(f'{name}_ring{s}', [(0.036, -0.005), (0.043, -0.005), (0.043, 0.005), (0.036, 0.005), (0.036, -0.005)], 40, st)
        lk = P.rounded_box(f'{name}_lock{s}', (0.014, 0.03, 0.022), 0.003, st); lk.location = (0, 0.05, 0); lk.parent = r_
        rings.append(r_)
    links = [P.lathe(f'{name}_link{i}', [(0.0055, -0.0016), (0.0088, -0.0016), (0.0088, 0.0016), (0.0055, 0.0016), (0.0055, -0.0016)], 16, st) for i in range(5)]
    return rings, links
rings, links = cuffs_pair('cuffs')
def wrist(ch, side):
    m = bone_world(ch, side + 'Hand'); return Matrix.LocRotScale(m.translation, m.to_quaternion(), Vector((1, 1, 1)))
fa_ = bone_world  # noqa
def cuff_mats(f, ch):
    out = []
    for side in ('Left', 'Right'):
        w = wrist(ch, side); fa = bone_world(ch, side + 'ForeArm').translation
        ax = (w.translation - fa).normalized()
        q = ax.to_track_quat('Z', 'Y')            # ring axis along the forearm
        out.append(Matrix.Translation(w.translation + ax * 0.015) @ q.to_matrix().to_4x4())
    return out
HOLD = {}
for f in range(FA, FB + 1):
    scn.frame_set(f)
    if f < 523:
        HOLD[f] = None
    elif f < CLICK:      # the cop brings the cuffs in his right hand
        w = wrist(cop, 'Right'); k = CP.ease_io((f - 523) / (CLICK - 523))
        tgt = cuff_mats(f, idiot)
        HOLD[f] = [Matrix.LocRotScale((w.translation + Vector((0, -0.08, -0.04))).lerp(m.translation, k), m.to_quaternion(), Vector((1, 1, 1))) for m in tgt]
    else:
        HOLD[f] = cuff_mats(f, idiot)
def put_rings(f):
    hm = HOLD[f]
    for i, r_ in enumerate(rings):
        r_.matrix_world = hm[i] if hm else Matrix.Translation((0, 0, -50))
        r_.keyframe_insert('location', frame=f); r_.keyframe_insert('rotation_euler', frame=f)
    for j, l in enumerate(links):
        if hm:
            a = hm[0] @ Vector((0, 0.05, 0)); b = hm[1] @ Vector((0, 0.05, 0)); p = a.lerp(b, (j + 1) / (len(links) + 1))
            p.z -= 0.025 * math.sin(math.pi * (j + 1) / (len(links) + 1))
            d = (b - a).normalized(); q = d.to_track_quat('X', 'Z')
            l.matrix_world = Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Rotation(math.pi / 2 * (j % 2), 4, 'X') @ Matrix.Diagonal((1.45, 1, 1, 1))
        else: l.matrix_world = Matrix.Translation((0, 0, -50))
        l.keyframe_insert('location', frame=f); l.keyframe_insert('rotation_euler', frame=f); l.keyframe_insert('scale', frame=f)
for f in range(FA, 600): scn.frame_set(f); put_rings(f)
# ---------------- police car parked at the kerb (faces +X); idiot in the back, cop driving
CAR = Vector((0.0, 14.76, 0.0))
car, cn = police_car(tuple(CAR), rot_z=90)
car_empty = bpy.data.objects.new('car_move', None); scn.collection.objects.link(car_empty)
car.parent = car_empty
ic = dress(character('idiot'))
for o in [ic['backpack']] + list(ic['backpack'].children_recursive) + [o for o in bpy.data.objects if o.name.startswith('bp_strap') and o.parent and o.parent == ic['arm']]:
    o.hide_render = True
rci = animate(ic, [('get_up_from_chair', 0.0, 0.8, 0.3, 1.0, 9.0)], (CAR.x - 0.62, CAR.y - 0.36 - 0.42), 90, -0.08, start_frame=560)
copc = dress(character('cop2'))
rcc = animate(copc, [('get_up_from_chair', 0.0, 0.8, 0.3, 1.0, 9.0)], (CAR.x + 0.25, CAR.y - 0.36 + 0.4), 90, -0.12, start_frame=560)
for ch in (ic, copc):
    t_ = ch['arm']
    while t_.parent: t_ = t_.parent
    mw = t_.matrix_world.copy(); t_.parent = car_empty; t_.matrix_world = mw
# cuffs stay on the idiot in the car
rings2, links2 = cuffs_pair('cuffs_car')
for f in range(560, FB + 1):
    scn.frame_set(f); hm = cuff_mats(f, ic)
    for i, r_ in enumerate(rings2):
        r_.matrix_world = hm[i]; r_.keyframe_insert('location', frame=f); r_.keyframe_insert('rotation_euler', frame=f)
    for j, l in enumerate(links2):
        a = hm[0] @ Vector((0, 0.05, 0)); b = hm[1] @ Vector((0, 0.05, 0)); p = a.lerp(b, (j + 1) / 6)
        d = (b - a).normalized(); q = d.to_track_quat('X', 'Z')
        l.matrix_world = Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Rotation(math.pi / 2 * (j % 2), 4, 'X') @ Matrix.Diagonal((1.45, 1, 1, 1))
        l.keyframe_insert('location', frame=f); l.keyframe_insert('rotation_euler', frame=f); l.keyframe_insert('scale', frame=f)
# drive away: parked until GO, then accelerate along +X; wheels roll
GO = 650
def car_x(f):
    t_ = max(0, (f - GO) / 30); return 0.5 * 2.6 * t_ * t_
for f in range(FA, FB + 1):
    car_empty.location = (car_x(f), 0, 0); car_empty.keyframe_insert('location', frame=f)
wheels = [o for o in cn if o.type == 'MESH' and 'Wheel' in o.name]
for w in wheels:
    a, b = bounds([w]); c = Vector((a + b) / 2)
    pm = w.parent.matrix_world.inverted(); c_l = pm @ c
    base = w.matrix_basis.copy()
    axis_l = (pm.to_3x3() @ Vector((0, 1, 0))).normalized()
    for f in range(GO - 2, FB + 1):
        ang = -car_x(f) / 0.32
        w.matrix_basis = Matrix.Translation(c_l) @ Matrix.Rotation(ang, 4, axis_l) @ Matrix.Translation(-c_l) @ base
        w.keyframe_insert('location', frame=f); w.keyframe_insert('rotation_euler', frame=f); w.keyframe_insert('rotation_quaternion', frame=f)
# hide the doorway pair once we are at the car
for ch in (idiot, cop):
    for o in ch['meshes'] + ([ch['cap']] + list(ch['cap'].children_recursive) if 'cap' in ch else []):
        o.hide_render = False; o.keyframe_insert('hide_render', frame=590); o.hide_render = True; o.keyframe_insert('hide_render', frame=591)
for o in rings + links:
    o.hide_render = False; o.keyframe_insert('hide_render', frame=590); o.hide_render = True; o.keyframe_insert('hide_render', frame=591)
# ---------------- camera
kf = knock_frames[0] if knock_frames else 489
hand_k = Vector(rh[kf - FA]) if knock_frames else Vector((dc.x + 0.1, dc.y + 0.07, pz + 1.45))
FPi, _ = track_face(scn, idiot, 526, 570)
def wr(f):
    scn.frame_set(f); return (wrist(idiot, 'Left').translation + wrist(idiot, 'Right').translation) / 2
W0 = wr(548)
FPc, _ = track_face(scn, ic, 575, 660)
def carc(f): return Vector((car_x(f) + CAR.x - 0.07, CAR.y - 0.36, 0.8))
F = [
 dict(f0=FA + 2, f1=520, eye0=tuple(hand_k + Vector((0.85, 0.62, -0.32))), tgt0=tuple(hand_k + Vector((-0.05, 0.05, -0.1))), eye1=tuple(hand_k + Vector((0.68, 0.5, -0.28))), tgt1=tuple(hand_k + Vector((-0.05, 0.05, -0.08))), lens0=26, lens1=28),
 dict(f0=528, f1=568, fn=lambda f: (lambda k: (tuple(FPi[f].lerp(wr(f), k) + Vector((0.5, 1.0, 0.1 + 0.08 * k))), tuple(FPi[f].lerp(wr(f), k))))(CP.ease_io((f - 528) / 40)), lens0=34, lens1=36, roll0=0, roll1=10),
 dict(f0=578, f1=620, eye0=(CAR.x - 2.6, CAR.y - 3.6, 1.55), tgt0=tuple(FPc[578] + Vector((0, 0, -0.2))), eye1=(CAR.x - 1.6, CAR.y - 3.0, 1.45), tgt1=tuple(FPc[620] + Vector((0, 0, -0.15))), lens0=30, lens1=32),
 dict(f0=626, f1=652, fn=lambda f: (tuple(FPc[f] + Vector((-0.05, -1.3 + 0.4 * CP.ease_out((f - 626) / 26), -0.08))), tuple(FPc[f])), lens0=40, lens1=45),
 dict(f0=660, f1=718, fn=lambda f: ((CAR.x - 5.2 - 0.01 * (f - 660), CAR.y - 1.2, 1.5), tuple(carc(f))), lens0=30, lens1=34),
 dict(f0=724, f1=FB, fn=lambda f: (lambda k: ((CAR.x - 5.8 + 6 * k, CAR.y - 1.4 - 3 * k, 1.6 + 9.5 * k), tuple(carc(f))))(CP.ease_io((f - 724) / (FB - 724))), lens0=34, lens1=30),
]
scn.frame_set(620); print('car idiot head', FPc[620], 'roof ~', 1.40)
for f in (489, 495, 560):
    scn.frame_set(f); print(f, 'R hand bone', bone_world(cop, 'RightHand').translation, 'hand_k', hand_k, 'ring0', rings[0].matrix_world.translation, 'Lwrist', wrist(idiot, 'Left').translation, rings[0].hide_render)
run(scn, cam, F, FA, FB, quality, 'D', frames, obstacles=[door] + [o for o in cn if o.type == 'MESH' and ('Body' in o.name or 'interior' in o.name)])
