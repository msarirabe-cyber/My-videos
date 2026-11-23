"""Shots 4-9 (street, 7.0 s - end): police car, officers, handover on the porch, evidence bag, cuffs,
him in the back seat waving as the car drives off.  python street_build.py -- [test]"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FPS = 30
T0, T_END = 7.0, 19.5
F0, F1 = int(T0 * FPS) + 1, int(T_END * FPS)          # global frames 211 .. 585
def fr(t): return int(round(t * FPS)) + 1               # global frame of time t

clear(); cam = render_setup((540, 960), int(os.environ.get('SAMPLES', 16)))
S = bpy.context.scene; S.frame_start, S.frame_end = F0, F1
sun = daylight(sun_rot=(math.radians(50), 0, math.radians(30)), sun=2.6, sky=0.5)
sun.visible_transmission = False                       # no sun disk seen through the car glass
_wn = S.world.node_tree; _env = next(n for n in _wn.nodes if n.type == 'TEX_ENVIRONMENT')
_tc = _wn.nodes.new('ShaderNodeTexCoord'); _mp = _wn.nodes.new('ShaderNodeMapping'); _mp.inputs['Rotation'].default_value = (0, 0, math.radians(180))
_wn.links.new(_tc.outputs['Generated'], _mp.inputs['Vector']); _wn.links.new(_mp.outputs['Vector'], _env.inputs['Vector'])   # sky's sun behind the camera side

# ---------------------------------------------------------------- set
house, hobjs = shabby_house((0, 0, 0), 180, 0.027)
mn, mx = bounds(hobjs); FRONT = mn.y                    # -5.0
plane('Lawn', (120, 70), (0, 0, 0.0), ph_material('grass', 'grass_ground', 0.6, (0.55, 0.85, 0.45)))
ROAD_Y = FRONT - 11.0
plane('Road', (160, 7.5), (0, ROAD_Y, 0.012), ph_material('asphalt', 'asphalt_02', 0.25))
plane('Sidewalk', (160, 1.8), (0, ROAD_Y + 4.9, 0.11), ph_material('walk', 'concrete_pavement', 0.5))
rounded_box('Curb', (160, 0.18, 0.12), (0, ROAD_Y + 3.9, 0.06), ph_material('curb', 'concrete_pavement', 1.0), 0.02)
plane('Path', (1.3, FRONT + 0.25 - (ROAD_Y + 5.8)), (1.0, (FRONT + 0.25 + ROAD_Y + 5.8) / 2, 0.02), ph_material('path', 'concrete_pavement', 0.5))
nb, nobjs = neighbor_house((-24, 2, 0), 180, 0.01)
nmn, nmx = bounds(nobjs); nb.scale = (0.01 * 8.0 / (nmx.z - nmn.z),) * 3
nb2, n2 = shabby_house((26, 1, 0), 180, 0.025)
ph_model('island_tree_01', (9, FRONT - 4, 0), 30, 1.0)
ph_model('tree_small_02', (-8, FRONT - 6, 0), 0, 1.0)
ph_model('street_lamp_01', (-5, ROAD_Y + 5.2, 0.11), 90, 1.0)
ph_model('street_lamp_01', (18, ROAD_Y + 5.2, 0.11), 90, 1.0)

# ---------------------------------------------------------------- police car (scaled to a real 5.4 m sedan)
CS = 0.008
car, cobjs = police_car((0, 0, 0), 0); car.scale = (CS,) * 3
bpy.context.view_layer.update()
interior = bpy.data.objects['interior_0']
CAR_OBST = [o for o in cobjs if o.type == 'MESH' and o.name.startswith(('interior', 'CrownVic_Body'))]
def L(x, y, z=0.0): return (x * CS / 0.01, y * CS / 0.01, z * CS / 0.01)       # model metres -> scaled car-local
CAR_FLOOR = L(0, 0, 0.32)[2]
for o in cobjs:
    if o.type == 'MESH' and o.name.startswith('interior'):          # interior dome-light texture glows -> off (daytime)
        for m in o.data.materials:
            b_ = bsdf(m); b_.inputs['Emission Strength'].default_value = 0.0
            for l_ in list(b_.inputs['Emission Color'].links): m.node_tree.links.remove(l_)
    if o.type == 'MESH' and o.name.startswith('windows_glass'):    # low-glare car glass: faces inside stay readable
        g_ = mat('car_glass', (0.85, 0.88, 0.9), 0.04, 0.0, **{'Transmission Weight': 1.0, 'IOR': 1.05, 'Specular IOR Level': 0.08})
        for i_ in range(len(o.data.materials)): o.data.materials[i_] = g_

def seated(ch, base, up, hips_xy, cushion_z, floor_guess, pants_key, start_frame, **kw):
    """layered seated mocap whose buttocks/thighs rest ON the seat cushion (two passes)."""
    pants = next(o for o in ch['objs'] if o.type == 'MESH' and o.data.materials and pants_key in o.data.materials[0].name)
    fz = floor_guess
    for _ in range(2):
        r = layered(ch['arm'], base, up, hips_xy, 0, fz, start_frame=start_frame, **kw)
        S.frame_set(start_frame + 2)
        P = mesh_point_cloud([pants])
        sel = P[(np.abs(P[:, 0] - hips_xy[0]) < 0.2) & (P[:, 1] > hips_xy[1] - 0.05) & (P[:, 1] < hips_xy[1] + 0.22)]
        fz += cushion_z - sel[:, 2].min() - 0.008
    return r

# ---------------------------------------------------------------- characters
def vis(objs, ranges):
    """keyed visibility: shown only inside [(t0, t1), ...]"""
    for o in objs:
        if o.type not in ('MESH', 'ARMATURE', 'EMPTY'): continue
        for f in (F0 - 1, F0):
            pass
        keys = {F0 - 2: True}
        for a, b in ranges:
            keys[fr(a)] = False; keys[fr(b)] = True
        for f, hidden in sorted(keys.items()):
            o.hide_render = hidden; o.keyframe_insert('hide_render', frame=f)
            o.hide_viewport = hidden; o.keyframe_insert('hide_viewport', frame=f)

def char_objs(ch):
    out = [ch['root']] + list(ch['root'].children_recursive)
    for k in ('hood', 'cap', 'badge'):
        v = ch.get(k)
        if v is None: continue
        out += v if isinstance(v, list) else [v]
    return [o for o in out if o.type == 'MESH' and not o.hide_get() and o.visible_get() or o.type == 'MESH' and o.name.startswith(('Hood', 'Cap', 'Badge', 'Drawstring'))]

# officers in the car (shot 4 + 5, then shot 8 + 9): A drives, B is the passenger
cA = officer('cool_man', 'OfficerA_car', 1.83)
cB = officer('mr_man_walking', 'OfficerB_car', 1.80, skin=(0.78, 0.66, 0.58), hair=(0.35, 0.3, 0.28))
NSEAT = int((T_END - T0) * FPS) + 20
def sit_base(): b = mocap.Sequence(FPS); b.add('sit_down_get_up', start=1.9, end=2.1, hold=T_END - T0 + 1); return b
upA = mocap.Sequence(FPS); upA.add('drive', start=0.5, end=None)
upB = mocap.Sequence(FPS); upB.add('idle_still', start=1.0, end=None)
FRONT_Y = L(0, -0.02)[1]
resCA = seated(cA, sit_base(), upA, (L(0.08, 0)[0], FRONT_Y), L(0, 0, 0.61)[2], CAR_FLOOR, 'Outfit_Bottom', F0,
               wL=np.ones(NSEAT), wR=np.ones(NSEAT))
resCB = seated(cB, sit_base(), upB, (L(-0.97, 0)[0], FRONT_Y), L(0, 0, 0.61)[2], CAR_FLOOR, 'Bottommat', F0,
               wL=np.zeros(NSEAT), wR=np.zeros(NSEAT))

# him in the back seat on the car's right (road side, facing the camera), sad little wave through the window
iC = idiot()
bodyC = next(o for o in iC['objs'] if o.type == 'MESH' and o.data.materials and 'Bodymat_1' in o.data.materials[0].name)
fkC = face_keys(bodyC)
upI = mocap.Sequence(FPS); upI.add('idle_still', start=1.0, end=1.0 + (14.4 - T0)); upI.add('wave_hello', start=0.3, end=1.9, blend=0.4, speed=0.55)
resIC = seated(iC, sit_base(), upI, (L(-0.82, 1.0)[0], L(0, 1.0)[1]), L(0, 0, 0.75)[2], CAR_FLOOR, 'Bottommat', F0,
               wL=np.zeros(NSEAT), wR=np.ones(NSEAT))
head_turn(iC['arm'], resIC, -65, 14.0)                     # looks out of his window, at the camera / his house
head_turn(cB['arm'], resCB, 35, 7.4, 8.6)                  # the two officers look at each other, unimpressed
head_turn(cA['arm'], resCA, -25, 7.6, 8.6)

for ch in (cA, cB, iC):
    for r in roots([ch['root']]):
        mw = r.matrix_world.copy(); r.parent = car; r.matrix_world = mw

# ---------------------------------------------------------------- car path: drives in (7.0-10.1), parked, drives off (14.8-)
STOP_X = 1.5; CAR_Y = ROAD_Y + 1.7
def car_x(t):
    if t <= 9.2: return STOP_X - 3.6 - 8.0 * (9.2 - t)
    if t <= 10.1: u = (t - 9.2) / 0.9; return STOP_X - 3.6 + 8.0 * 0.9 * (u - u * u / 2)
    if t <= 14.8: return STOP_X
    return STOP_X + 0.5 * 2.6 * (t - 14.8) ** 2
WHEELS = [o for o in cobjs if o.name.startswith('CrownVic_Wheel_') and o.type == 'EMPTY' and 'Brake' not in o.name]
WR = L(0, 0, 0.40)[2]
for f in range(F0 - 1, F1 + 1):
    t = (f - 1) / FPS; x = car_x(t)
    car.location = (x, CAR_Y, 0); car.rotation_euler = (0, 0, math.radians(90))
    car.keyframe_insert('location', frame=f); car.keyframe_insert('rotation_euler', frame=f)
    for w in WHEELS:
        w.rotation_euler = (-(x - car_x(T0)) / WR, 0, 0); w.keyframe_insert('rotation_euler', frame=f)


TC = 14.3 if os.environ.get('VIS_PRE') else 14.0        # porch -> back-seat time jump (soft dissolve in compositing)

# ---------------------------------------------------------------- porch: handover, evidence bag, cuffs, sad wave
PORCH_Z = 0.345
iD = idiot()
bodyD = next(o for o in iD['objs'] if o.type == 'MESH' and o.data.materials and 'Bodymat_1' in o.data.materials[0].name)
fkD = face_keys(bodyD)
FD = fr(10.3); ND = int((TC + 0.4 - 10.3) * FPS) + 10
sqD = mocap.Sequence(FPS); sqD.add('buy_handover', start=1.1, end=2.7); sqD.add('wave', start=1.4, end=3.2, blend=0.4); sqD.add('sad', start=2.0, end=6.0, blend=0.5)
resD = mocap_apply(iD['arm'], sqD, (0.5, -4.3), 0, start_frame=FD, floor_z=PORCH_Z)
dA = officer('cool_man', 'OfficerA_door', 1.83)
sqA = mocap.Sequence(FPS); sqA.add('buy_handover', start=1.1, end=2.7); sqA.add('look_at_device', start=1.2, end=7.5, blend=0.4)
resA = mocap_apply(dA['arm'], sqA, (0.5, -5.08), 180, start_frame=FD, floor_z=0.02)
dB = officer('mr_man_walking', 'OfficerB_door', 1.80, skin=(0.78, 0.66, 0.58), hair=(0.35, 0.3, 0.28))
sqB = mocap.Sequence(FPS); sqB.add('idle_still', start=1.0, end=8.0)
resB = mocap_apply(dB['arm'], sqB, (-1.0, -6.1), 160, start_frame=FD, floor_z=0.02)
for ch, r in ((iD, resD), (dA, resA), (dB, resB)): mocap.fix_floor(ch['arm'], r)

def gframes(r): return list(range(r.frames[0], r.frames[0] + len(r.M)))
def tips(tr, side):
    t = lambda a, b: tr[b] + (tr[b] - tr[a]) * 0.9
    return (t(f'{side}HandThumb2', f'{side}HandThumb3') + t(f'{side}HandIndex2', f'{side}HandIndex3')) / 2
HN = lambda side: [f'{side}HandThumb2', f'{side}HandThumb3', f'{side}HandIndex2', f'{side}HandIndex3', f'{side}Hand', f'{side}ForeArm', f'{side}HandIndex1', f'{side}HandPinky1']
def ik_to(ch, r, side, goal_fn, t_in, t_hold_end, t_out, ease=0.3):
    """mocap arm + 2-bone IK so the wrist reaches goal_fn(frame) inside [t_in, t_out] (eased) - hands on props/people"""
    T = r.T; P = mocap.target_fk(T, r.M, r.hips); n = len(r.M)
    w = ramp(n, FPS, [(t_in - (r.frames[0] - 1) / FPS, t_hold_end - (r.frames[0] - 1) / FPS)], ease)
    goal = np.array([goal_fn(r.frames[0] + i) if w[i] > 0 else P[i, T.map[side + 'Hand']] for i in range(n)])
    tgt = P[:, T.map[side + 'Hand']] * (1 - w[:, None]) + goal * w[:, None]
    r.M = mocap.arm_ik(T, r.M, r.hips, side, tgt, P)
    mocap.write_action(T, r.M, r.hips, r.frames[0], r.action.name)

trD = bone_track(iD['arm'], HN('Right') + HN('Left') + ['Head', 'Hips'], gframes(resD))
pinD = tips(trD, 'Right')
reach = -pinD[:, 1]; FX = gframes(resD)[int(np.argmax(reach[:int(1.6 * FPS)]))]      # his bag hand furthest out
TX = (FX - 1) / FPS
def ik_path(ch, r, side, segs, ease=0.15):
    """wrist follows goal functions inside time segments (eased in/out, segments may touch); mocap elsewhere"""
    T = r.T; P = mocap.target_fk(T, r.M, r.hips); n = len(r.M); off = (r.frames[0] - 1) / FPS
    # fit world <- mocap-frame transform from the hips (the library's frame can be turned/mirrored by the heading)
    Wh = bone_track(ch['arm'], ['Hips', 'Head'], list(range(r.frames[0], r.frames[0] + n)))
    A_ = np.concatenate([P[:, T.map['Hips']], P[:, T.map['Head']]]); B_ = np.concatenate([Wh['Hips'], Wh['Head']])
    ca, cb = A_.mean(0), B_.mean(0); Hm_ = (A_ - ca).T @ (B_ - cb); U_, _, Vt_ = np.linalg.svd(Hm_)
    Rfit = Vt_.T @ U_.T
    if np.linalg.det(Rfit) < 0: Vt_[-1] *= -1; Rfit = Vt_.T @ U_.T
    to_res = lambda g: Rfit.T @ (g - cb) + ca
    W = [ramp(n, FPS, [(t0 - off, t1 - off)], ease) for t0, t1, _ in segs]
    base = P[:, T.map[side + 'Hand']]; tgt = base.copy()
    for i in range(n):
        tot = sum(w[i] for w in W)
        if tot <= 0: continue
        g = sum(W[k][i] * segs[k][2](r.frames[0] + i) for k in range(len(segs)) if W[k][i] > 0) / tot
        g = to_res(g)                                                       # world goal -> mocap frame
        tgt[i] = base[i] * (1 - min(1, tot)) + g * min(1, tot)
    r.M = mocap.arm_ik(T, r.M, r.hips, side, tgt, P)
    mocap.write_action(T, r.M, r.hips, r.frames[0], r.action.name)
trA0 = bone_track(dA['arm'], HN('Left') + HN('Right') + ['Hips'], gframes(resA))
offL = trA0['LeftHand'] - tips(trA0, 'Left')
wristD = lambda f: trD['RightHand'][f - FD] * 0.75 + trD['RightForeArm'][f - FD] * 0.25
# evidence bag hangs from his RIGHT hand (camera side) by its top corner
ev = evidence_bag()
pinA_R0 = tips(trA0, 'Right')
acrossR = trA0['RightHandIndex1'] - trA0['RightHandPinky1']; evyaw = np.unwrap(np.arctan2(acrossR[:, 1], acrossR[:, 0]))
hang_from(ev, pinA_R0, 0.17, FPS, evyaw, 3.0, 0.16, anchor=(0.10, 0, 0.17), frame0=FD)
def ev_mat(f): S.frame_set(f); return ev.matrix_world.copy()
T_DROP, T_CUFF = 12.35, 13.0
open_pt = lambda f: np.array(ev_mat(f) @ Vector((0.0, 0.0, 0.30)))           # 13 cm above the pouch opening
hipL = lambda f: trA0['Hips'][f - FD] + np.array([-0.17, 0.06, -0.06])        # cuffs on his belt (left front)
ik_path(dA, resA, 'Left', [
    (TX - 0.35, TX + 0.12, lambda f: pinD[f - FD] + np.array([0.035, -0.01, 0.0]) + offL[f - FD]),   # takes the bag
    (12.0, T_DROP, lambda f: open_pt(f) + offL[f - FD]),                                             # over the evidence bag
    (12.5, 12.62, lambda f: hipL(f) + np.array([0, -0.03, 0.06])),                                   # cuffs off his belt
    (12.85, T_CUFF + 0.25, lambda f: wristD(f) + np.array([0.0, -0.05, 0.02]))])                     # cuffs his wrist
trA = bone_track(dA['arm'], HN('Right') + HN('Left') + ['Head', 'Hips'], gframes(resA))
pinA_L = tips(trA, 'Left')
print('handover frame', FX, 'gap', round(float(np.linalg.norm(pinA_L[FX - FD] - pinD[FX - FD])), 3))

# the weed bag: his right hand -> officer's left hand (blend at FX) -> falls into the evidence bag -> rests inside
bag = weed_bag(); bag.rotation_mode = 'QUATERNION'
anchor = np.array([pinD[f - FD] if f < FX - 3 else (pinA_L[f - FD] if f > FX + 3 else
                   pinD[f - FD] * (1 - (f - FX + 3) / 6) + pinA_L[f - FD] * ((f - FX + 3) / 6)) for f in gframes(resD)])
yawb = np.unwrap(np.arctan2(*(trD['RightHandIndex1'] - trD['RightHandPinky1'])[:, [1, 0]].T))
tmp = weed_bag(); hang_from(tmp, anchor, 0.047, FPS, yawb, frame0=FD)
FDROP = fr(T_DROP)
S.frame_set(FDROP); Mrel = tmp.matrix_world.copy()
rest_local = Matrix.Translation((0.0, 0.0, -0.175 + 0.052))
for f in gframes(resD):
    if f <= FDROP:
        S.frame_set(f); M_ = tmp.matrix_world.copy()
    else:
        Me = ev_mat(f) @ rest_local; u = min(1.0, (f - FDROP) / 8.0) ** 2
        M_ = Matrix.Translation(Mrel.translation.lerp(Me.translation, u)) @ Mrel.to_quaternion().slerp(Me.to_quaternion(), min(1, u * 1.5)).to_matrix().to_4x4()
    bag.location, bag.rotation_quaternion = M_.translation, M_.to_quaternion()
    bag.keyframe_insert('location', frame=f); bag.keyframe_insert('rotation_quaternion', frame=f)
for o in [tmp] + list(tmp.children_recursive): bpy.data.objects.remove(o)

# cuffs: on his belt -> in his left hand -> closed on the idiot's right wrist, hanging from it
cuffs = handcuffs(); cuffs.rotation_mode = 'QUATERNION'
FC, FB = fr(T_CUFF), fr(12.56)
def wrist_cuff(f):
    w = Vector(wristD(f)); fa = Vector(trD['RightHand'][f - FD] - trD['RightForeArm'][f - FD]).normalized()
    down = Vector((0, 0, -1)); X = (down - fa * down.dot(fa)).normalized(); Z = fa; Y = Z.cross(X)
    return Matrix.Translation(w) @ Matrix((X, Y, Z)).transposed().to_4x4() @ Matrix.Translation((0.058, 0, -0.004))
def hand_cuff(f):
    S.frame_set(f); hb = next(p for p in dA['arm'].pose.bones if p.name.startswith('mixamorig:LeftHand_'))
    return dA['arm'].matrix_world @ hb.matrix @ Matrix.Translation((0, 0.08, 0.03))
def belt_cuff(f):
    S.frame_set(f); hb = next(p for p in dA['arm'].pose.bones if p.name.startswith('mixamorig:Hips'))
    Hm = dA['arm'].matrix_world @ hb.matrix
    return Matrix.Translation(Vector(hipL(f))) @ Hm.to_quaternion().to_matrix().to_4x4() @ Matrix.Rotation(math.radians(90), 4, 'X')
def blendM(a_, b_, u): return Matrix.Translation(a_.translation.lerp(b_.translation, u)) @ a_.to_quaternion().slerp(b_.to_quaternion(), u).to_matrix().to_4x4()
for f in gframes(resD):
    if f < FB - 2: M_ = belt_cuff(f)
    elif f < FB + 2: M_ = blendM(belt_cuff(f), hand_cuff(f), (f - (FB - 2)) / 4)
    elif f < FC - 2: M_ = hand_cuff(f)
    elif f < FC + 2: M_ = blendM(hand_cuff(f), wrist_cuff(f), (f - (FC - 2)) / 4)
    else: M_ = wrist_cuff(f)
    cuffs.location, cuffs.rotation_quaternion = M_.translation, M_.to_quaternion()
    cuffs.keyframe_insert('location', frame=f); cuffs.keyframe_insert('rotation_quaternion', frame=f)

# faces: proud while handing it over, then sad goodbye; he blinks
key_shape(bodyD, 'smile', [(FD, 0.8), (fr(11.3), 1.0), (fr(11.7), 0)])
key_shape(bodyD, 'sad', [(fr(11.6), 0), (fr(12.1), 1.0), (fr(TC + 0.4), 1.0)])
key_shape(bodyD, 'blink', sum([[(b - 2, 0), (b, 1), (b + 2, 0)] for b in (fr(10.9), fr(12.9))], []))
key_shape(bodyC, 'sad', [(F0, 1.0), (F1, 1.0)])
key_shape(bodyC, 'blink', sum([[(b - 2, 0), (b, 1), (b + 2, 0)] for b in (fr(15.2), fr(17.6))], []))

# ---------------------------------------------------------------- visibility (two copies of each person: car / porch)
def all_objs(ch):
    out = [ch['root']] + list(ch['root'].children_recursive)
    return [o for o in out if o.type in ('MESH', 'ARMATURE')]
porch_set = sum([all_objs(c) for c in (iD, dA, dB)], []) + [bag, ev, cuffs] + list(bag.children_recursive)
def keyvis(objs, visible_ranges):
    for o in objs:
        base_hidden = o.hide_render
        if base_hidden: continue
        state = None
        for f in range(F0 - 1, F1 + 1):
            t = (f - 1) / FPS
            v = any(a <= t < b for a, b in visible_ranges)
            if v != state:
                o.hide_render = not v; o.keyframe_insert('hide_render', frame=f); state = v
TS = 10.45 if os.environ.get('VIS_PRE') else 10.25           # officers out of the car (soft dissolve 10.25-10.45)
keyvis(porch_set, [(TS, TC)])
keyvis(sum([all_objs(c) for c in (cA, cB)], []), [(0, TS), (TC, 99)])
keyvis(all_objs(iC), [(TC, 99)])

# ---------------------------------------------------------------- camera (calm: one framing per voice idea, eased glides)
from bpy_extras.object_utils import world_to_camera_view
V = np.array
allf = list(range(F0, F1 + 1))
heads = {}
for name, ch in (('cA', cA), ('cB', cB), ('iC', iC)):
    heads[name] = bone_track(ch['arm'], ['Head'], allf)['Head']
CARP = []
for f in allf: S.frame_set(f); CARP.append(np.array(car.matrix_world.translation))
CARP = np.array(CARP)
def at(arr, t, base=F0): return arr[min(len(arr) - 1, max(0, fr(t) - base))]
def ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
def s4(t):   # "But the police don't like weed": through the windshield, slow push in on the two officers
    u = ease((t - 7.0) / 1.7); hm = (at(heads['cA'], t) + at(heads['cB'], t)) / 2
    return at(CARP, t) + V([3.6 - 1.1 * u, -0.15, 1.3]), hm + V([0, 0, -0.06]), 42
def s5(t):   # "so the police came to idiot's house": gentle crane, following the car down to his house
    u = ease((t - 8.7) / 1.6); c = at(CARP, t)
    return c + V([-4.0 + 1.0 * u, -7.5 + 1.5 * u, 6.0 - 2.0 * u]), c * (1 - 0.35 * u) + V([0.5, -4.4, 1.2]) * 0.35 * u, 26
def s6(t):   # "to take away his weed": slow slide alongside the handover (side tracking)
    u = (t - 10.3) / 1.5; f = fr(t)
    b = (pinD[min(len(pinD) - 1, f - FD)] + pinA_L[min(len(pinA_L) - 1, f - FD)]) / 2
    return V([2.1 - 0.4 * u, -4.75, 1.5]), b * 0.6 + V([0.5, -4.7, 1.5]) * 0.4, 30
def s7(t):   # "So idiot says goodbye to weed": pull back from the evidence bag to his sad wave + the cuff
    u = ease((t - 11.8) / 2.0); f = fr(t)
    e = np.array(ev_mat(f).translation); S.frame_set(f)
    hd = trD['Head'][min(len(trD['Head']) - 1, f - FD)]
    tg = e * (1 - u) + (hd * 0.5 + e * 0.5 + V([0, 0, -0.15])) * u
    return e + V([0.95 + 0.7 * u, -0.7 - 1.4 * u, 0.3 + 0.4 * u]), tg, 34 - 6 * u
def s8(t):   # CTA: slow push toward the back-seat window, then slide with the car as it pulls away
    u = ease((t - TC) / 1.3); v = ease((t - 14.8) / 2.6)
    h = at(heads['iC'], t)
    return h + V([0.6 * (1 - u) - 0.9 * v, -2.6 + 1.2 * u - 0.6 * v, 0.1 + 0.2 * v]), h + V([0, 0, -0.05]), 35
def s9(t):   # ending: slow rise over the street while the car drives away, moving to the last frame
    u = ease((t - 17.4) / 2.1); c = at(CARP, t); c0 = at(CARP, 17.4)
    return V([c0[0] - 2.0 + 2.5 * u, c0[1] - 3.2 - 1.5 * u, 1.6 + 4.0 * u]), c + V([0, 0, 0.8 * (1 - u)]), 32 - 4 * u
SEGS = [(7.0, s4), (8.7, s5), (10.3, s6), (11.8, s7), (TC, s8), (17.4, s9)]
TRAVEL = {8.7: 0.8, 10.3: 0.85, 11.8: 0.7, 17.4: 0.8}           # TC: soft dissolve (time jump) - no travel
def cam_at(t):
    i = max(k for k, (t0, _) in enumerate(SEGS) if t >= t0)
    l, tg, ln = SEGS[i][1](t); t0 = SEGS[i][0]
    if i > 0 and t0 in TRAVEL and t < t0 + TRAVEL[t0]:
        e = 1 - (1 - (t - t0) / TRAVEL[t0]) ** 3
        l0, tg0, ln0 = SEGS[i - 1][1](t)
        l = l0 * (1 - e) + l * e; tg = tg0 * (1 - e) + tg * e; ln = ln0 * (1 - e) + ln * e
        if t0 == 8.7: l = l + V([0, 0, 2.2 * math.sin(math.pi * min(1.0, e * 1.15))])   # rise over the car roof
    return l, tg, ln
cam.data.sensor_width = 36
prev = None
for f in allf:
    l, tg, ln = cam_at((f - 1) / FPS)
    aim(cam, l, tg, ln)
    e = cam.rotation_euler.copy()
    if prev is not None: e.make_compatible(prev)
    cam.rotation_euler = e; prev = e
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam.data.keyframe_insert('lens', frame=f)
for fc in list(cam.animation_data.action.fcurves) + list(cam.data.animation_data.action.fcurves):
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'

# rim lights
rim((0.5, -4.6, 1.3), (0.2, 1), 3.0, 350, 1.2)
# soft fill inside the car so the officers / him read through the glass
fl = bpy.data.lights.new('CarFill', 'POINT'); fl.energy = 25; fl.shadow_soft_size = 0.5; fl.color = (1.0, 0.95, 0.88)
flo = bpy.data.objects.new('CarFill', fl); S.collection.objects.link(flo); flo.parent = car; flo.location = (L(-0.43, 0.35, 1.05)); flo.visible_glossy = False; flo.visible_transmission = False   # the bulb itself never shows through the glass
# ---------------------------------------------------------------- checks
rep = {}
for name, ch, r, obst in (('idiot_porch', iD, resD, []), ('officerA_porch', dA, resA, []), ('officerB_porch', dB, resB, []),
                          ('officerA_car', cA, resCA, CAR_OBST), ('officerB_car', cB, resCB, CAR_OBST), ('idiot_car', iC, resIC, CAR_OBST)):
    try:
        rr = mocap.check(ch['arm'], r, obstacles=obst, every=3, verbose=False)
        rep[name] = {k: (len(v) if hasattr(v, '__len__') else v) for k, v in rr.items()}
    except Exception as ex:
        rep[name] = str(ex)
print('mocap.check', json.dumps(rep))
json.dump(rep, open(os.path.join(R, 'build', 'street_check.json'), 'w'), indent=1)
if 'test' in args:
    out = '/tmp/claude-0/st'; os.makedirs(out, exist_ok=True)
    for pre_ in [x for x in os.environ.get('HIDE', '').split(',') if x]:
        for o in bpy.data.objects:
            if o.name.startswith(pre_):
                o.animation_data_clear() if o.type == 'LIGHT' else None; o.hide_render = True
                if o.animation_data and o.animation_data.action:
                    for fc in list(o.animation_data.action.fcurves):
                        if fc.data_path == 'hide_render': o.animation_data.action.fcurves.remove(fc)
                o.hide_render = True
    if os.environ.get('NOSUN'): sun.data.energy = 0
    for t in [float(x) for x in os.environ.get('TT', '7.2 8.0 9.4 10.6 11.2 12.2 12.6 13.3 14.5 15.8 17.0 18.8').split()]:
        S.frame_set(fr(t)); still(f'{out}/c_{t:05.2f}{os.environ.get("TAG", "")}.png')
    sys.exit(0)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(R, 'build', 'street_pre.blend' if os.environ.get('VIS_PRE') else 'street.blend'))
