"""Build + render one shot of the gator short.
usage: python shots.py -- SHOT [--res 720x1280] [--samples 24] [--frames a b] [--every n] [--out DIR] [--save]
frames are GLOBAL video frames (1..624, 30 fps)."""
import bpy, math, os, sys, json, argparse
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from core import *

ap = argparse.ArgumentParser()
ap.add_argument('shot', type=int)
ap.add_argument('--res', default='720x1280')
ap.add_argument('--samples', type=int, default=24)
ap.add_argument('--frames', type=int, nargs=2)
ap.add_argument('--every', type=int, default=1)
ap.add_argument('--out', default=os.path.join(VID, 'build', 'frames'))
ap.add_argument('--save', action='store_true')
ap.add_argument('--norender', action='store_true')
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
SHOT = A.shot
F0, F1 = SHOTS[SHOT]

# ---------------------------------------------------------------- shared placements
LANE_Y = -5.15
PARK_X = 4.95                      # car centre when stopped at the drive-thru window
STOP_F = 68
def car_x_arrive(f):
    """approach + brake to a stop at PARK_X on frame STOP_F"""
    v0 = 5.0; fb = 31; Tb = (STOP_F - fb) / FPS; a = v0 / Tb
    if f >= STOP_F: return PARK_X
    if f >= fb:
        t = (STOP_F - f) / FPS; return PARK_X - 0.5 * a * t * t
    return PARK_X - 0.5 * a * Tb * Tb - v0 * (fb - f) / FPS
def car_x_leave(f):
    f_go = 270
    if f <= f_go: return PARK_X
    t = (f - f_go) / FPS; return PARK_X + 0.5 * 3.2 * t * t
CAR_H = 90.0                       # heading (deg): front -Y rotated to +X

def car_matrix(x, y, h=CAR_H):
    return Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(h), 4, 'Z')

def to_world(Mc, p):
    return Mc @ Vector(p)

GATOR_LAND = Vector((5.12, -1.55, 0.15))

def shop_set():
    root, objs = load('shop', 'SHOP')
    sun = daylight(sun_energy=4.0, sun_rot=(math.radians(40), 0, math.radians(-150)))
    # coffee cart next to the drive-thru counter, the cashier works at it
    cart = bpy.data.objects.get('prop_CoffeeCart_01')
    if cart:
        cart.location = (7.2, -1.25, 0.15); cart.rotation_euler = (0, 0, 0)
    for o in list(bpy.data.objects):
        if o.name.startswith('CoffeeCart_01_props'):     # the brewer has a brand-like word on it: left out
            bpy.data.objects.remove(o)
    # interior fill (the ceiling panels are emissive, these add soft light so faces read)
    for x in (4.6, 6.8, 8.6):
        area('in_fill_%s' % x, (x, -1.2, 3.1), (x, -1.2, 0), 120, size=1.2)
    return root, sun

def car_fill(car_root):
    l = area('car_fill', (0.4 * CS, -2.2 * CS, 1.9), (0.4 * CS, -0.2 * CS, 1.25), 60, size=0.8)
    l.parent = car_root; l.matrix_parent_inverse = car_root.matrix_world.inverted()
    return l

def idiot_in_car(dur, start_frame, car_root, hands_w=None, gator_targets=None):
    car_fill(car_root)
    iroot, arm, objs = char('idiot', 'IDIOT')
    res = seat_driver(arm, dur, start_frame=start_frame, hands_on_wheel=hands_w)
    iroot.parent = car_root
    iroot.matrix_parent_inverse = Matrix()          # car is at the origin while posing
    iroot.matrix_basis = Matrix.Diagonal((1 / CS, 1 / CS, 1 / CS, 1)) @ iroot.matrix_basis
    return iroot, arm, res

def gator_anim(arm, scene_f0, a0, a1, speed=1.0, repeats=1.0):
    ad = arm.animation_data
    act = ad.action; ad.action = None
    tr = ad.nla_tracks.new()
    st = tr.strips.new('g', int(scene_f0), act)
    st.action_frame_start = a0; st.action_frame_end = a1
    st.scale = 1.0 / speed; st.repeat = repeats
    st.extrapolation = 'HOLD'

def gator_obj():
    root, objs = load('gator', 'GATOR')
    arm = [o for o in objs if o.type == 'ARMATURE'][0]
    return root, arm

def key_obj(o, f, loc, rot):
    o.location = loc; o.rotation_euler = rot
    o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)

def look(p, t):
    return (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()

def mix(a, b, t):
    return Vector(a).lerp(Vector(b), t)

def popup_track(cam, obj, bone, f0, f1):
    """screen position of the head for the IDIOT pop-up arrow (written next to the frames)"""
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene; out = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        pb = obj.pose.bones[bone]
        hw = obj.matrix_world @ pb.tail
        v = world_to_camera_view(sc, cam, hw)
        out[f] = (v.x, 1 - v.y)
    os.makedirs(BUILD, exist_ok=True)
    path = BUILD + '/popup_track.json'
    old = json.load(open(path)) if os.path.exists(path) else {}
    old.update({str(k): v for k, v in out.items()})
    json.dump(old, open(path, 'w'))

def headbone(arm):
    return [b.name for b in arm.pose.bones if 'HeadTop_End' in b.name or b.name.endswith('Head_1')][0]

# ======================================================================= shots
def shot_1_2():
    shop_set()
    car, cobjs, wheels = load_car()
    iroot, arm, res = idiot_in_car((F1 - F0) / FPS + 0.5, F0, car)
    drive_path(car, wheels, F0, F1, lambda f: (car_x_arrive(f), LANE_Y), lambda f: CAR_H)
    if SHOT == 1:
        # through the windshield, push in on his face, camera rides with the car
        def cam(f):
            t = ease(shot_t(f, 1))
            Mc = car_matrix(car_x_arrive(f), LANE_Y)
            face = Vector((0.43, -0.20, 1.33)) * CS
            p0 = Vector((0.40, -3.05, 1.42)) * CS
            p = face.lerp(p0, 1 - 0.55 * t)
            return to_world(Mc, p), to_world(Mc, face + Vector((0, 0, -0.03))), 38
        c = camera(cam, F0, F1)
        popup_track(c, arm, headbone(arm), F0, F1)
    else:
        # outside, side slide: the car pulls up and stops with his window at the drive-thru window
        def cam(f):
            t = ease(shot_t(f, 2))
            p = mix((6.3, -10.6, 2.5), (5.3, -10.6, 2.5), t)
            tgt = mix((4.6, -4.2, 1.0), (5.0, -4.0, 1.1), t)
            return p, tgt, 30
        c = camera(cam, F0, F1)
        popup_track(c, arm, headbone(arm), F0, min(F1, 37))

# gator held across the forearms (car-origin coords, car scaled CS, car front = -Y)
def held_path():
    """returns dict frame-> (gator centre in car coords, yaw about Z (deg, 0 = head to +X), pitch)"""
    lap = np.array([0.15, -0.30, 0.80]) * [CS, CS, 1]
    lap[2] = 0.555 * CS + 0.23
    chest = np.array([0.42 * CS, -0.40 * CS, 1.28])   # lifted with its head already out of the window
    back = chest + [-0.12, 0.04, 0.02]
    out_ = chest + [0.40, 0.02, 0.04]
    keys = [(76, lap), (80, lap), (98, chest), (110, chest), (121, back), (124, back), (131, out_)]
    return keys

def interp_keys(keys, f):
    for (fa, a), (fb, b) in zip(keys, keys[1:]):
        if fa <= f <= fb:
            t = smoothstep((f - fa) / max(fb - fa, 1)); return np.asarray(a) * (1 - t) + np.asarray(b) * t
    return np.asarray(keys[0][1] if f < keys[0][0] else keys[-1][1])

RELEASE_F = 131
SLOW = 0.75       # slow motion speed during the flight (shot 4 only)
def flight_world(f, Mc):
    """gator centre in world during the flight after release"""
    rel = to_world(Mc, interp_keys(held_path(), RELEASE_F))
    t = (f - RELEASE_F) / FPS * SLOW
    v = Vector((0.0, 3.8, 2.4))
    p = rel + v * t + Vector((0, 0, -4.9 * t * t))
    return p, t

def landed_frame(Mc):
    f = RELEASE_F
    while True:
        p, t = flight_world(f, Mc)
        if p.z <= GATOR_LAND.z + 0.001 or f > 200: return f
        f += 1

def shot_3_4():
    shop_set()
    car, cobjs, wheels = load_car()
    gate, garm = gator_obj()
    keys = held_path()
    fA, fB = 76, 166
    F = fB - fA + 1
    # hands: wheel until 76 (cut), then under the gator
    iroot, arm, objs = char('idiot', 'IDIOT')
    res = seat_driver(arm, F / FPS + 0.3, start_frame=fA, hands_on_wheel=0)
    Fr = len(res.M)
    w = np.ones(Fr)
    rel = RELEASE_F - fA
    # after the release the arms stay out towards the window for a beat, then come back in
    w_after = np.array([1.0 if i <= rel + 6 else max(0.0, 1 - (i - rel - 6) / 14.0) for i in range(Fr)])
    for side, off in (('Left', 0.17), ('Right', -0.17)):
        tg = np.zeros((Fr, 3))
        for i in range(Fr):
            c = interp_keys(keys, min(fA + i, RELEASE_F + 3))
            tg[i] = c + [off, 0.0, -0.035]
            if i > rel + 3:       # arms follow through, out towards the window, then relax
                k = min(1.0, (i - rel - 3) / 6.0)
                tg[i] = tg[i] + [0.08 * k, 0.0, 0.02 * k]
        d_w = np.tile(nrm([0.0, -1.0, 0.15]), (Fr, 1))       # fingers pointing forward
        p_w = np.tile([0.0, 0.0, 1.0], (Fr, 1))               # palms up
        palm = tg - p_w * 0.03
        wrist = palm - d_w * 0.08
        hand_ik(res, side, wrist, w_after)
        hand_align(res, side, d_w, p_w, w_after)
        curl(res, side, w_after * 0.15)                         # fingers spread flat on the belly
    # turn the chest a little towards the window for the throw
    tw = np.array([0.0 if fA + i < 112 else (0.4 if fA + i < 121 else 1.0) * smoothstep(min(1, (fA + i - 112) / 12)) for i in range(Fr)])
    bone_rot(res, 'Spine1', up_axis(Fr), np.radians(-12) * tw + np.radians(10) * np.array([smoothstep((fA + i - 112) / 9) * (1 - smoothstep((fA + i - 121) / 6)) if 112 <= fA + i < 127 else 0 for i in range(Fr)]))
    rewrite(res)
    iroot.parent = car; iroot.matrix_parent_inverse = Matrix()
    iroot.matrix_basis = Matrix.Diagonal((1 / CS, 1 / CS, 1 / CS, 1)) @ iroot.matrix_basis
    # car parked at the window
    Mc = car_matrix(PARK_X, LANE_Y)
    drive_path(car, wheels, fA, fB, lambda f: (PARK_X, LANE_Y), lambda f: CAR_H)
    # gator keys
    land = landed_frame(Mc)
    for f in range(fA, fB + 1):
        if f <= RELEASE_F:
            c = interp_keys(keys, f)
            pw = to_world(Mc, c); yaw = math.radians(CAR_H)
            roll = 0.0
            key_obj(gate, f, pw, (0, 0, yaw))
        elif f < land:
            p, t = flight_world(f, Mc)
            pitch = math.radians(-8 + 30 * (t / max((land - RELEASE_F) / FPS * SLOW, 1e-3)))   # nose dips as it falls
            key_obj(gate, f, p, (0, pitch, math.radians(CAR_H) + math.radians(6) * t))  # flight
        else:
            k = min(1.0, (f - land) / 4.0)
            p = Vector((flight_world(land, Mc)[0].x, flight_world(land, Mc)[0].y, GATOR_LAND.z))
            key_obj(gate, f, p, (0, 0, math.radians(CAR_H) + math.radians(6 * 0.8)))
    gate.location.z = gate.location.z
    gator_anim(garm, fA, 100, 136, speed=0.5, repeats=3)
    # cashier, back to the window, busy at the coffee cart
    croot, carm, cobjs2 = char('cashier', 'CASHIER')
    croot.location = (7.2, -2.15, 0.15)
    seq = mocap.Sequence(); seq.add('two_hand_work', 1.0, 6.0, speed=0.8)
    cres = mocap.apply(carm, seq, start_frame=fA, at=(7.2, -2.15), heading=180, floor_z=0.15)
    # soft light inside the car on him and the alligator (from the open window side)
    area('car_in', to_world(Mc, Vector((0.9, -0.4, 1.75))), to_world(Mc, Vector((0.2, -0.45, 1.15))), 45, size=0.5)
    if SHOT == 3:
        tgt = to_world(Mc, Vector((0.28 * CS, -0.40 * CS, 1.18)))
        p0 = Vector((4.75, -1.0, 1.55))
        def cam(f):
            t = ease(shot_t(f, 3))
            p = tgt.lerp(p0, 1 - 0.55 * t)
            return p, tgt + Vector((0, 0, -0.02)), 27
        camera(cam, F0, F1)
    else:
        # object-follow: inside, the camera backs away as the alligator flies in at it (slow motion)
        def cam(f):
            t = ease(shot_t(f, 4))
            g = gate.location.copy() if False else None
            p = mix((5.1, -2.55, 1.5), (5.0, 0.2, 1.0), t)
            if f <= RELEASE_F:
                tg = to_world(Mc, interp_keys(keys, f))
            elif f < land:
                tg, _ = flight_world(f, Mc)
            else:
                tg = Vector((5.12, -1.55, 0.2))
            return p, tg + Vector((0, 0, 0.05)), 24
        camera(cam, F0, F1)

def shot_5():
    shop_set()
    car, cobjs, wheels = load_car()
    iroot, arm, res = idiot_in_car((F1 - F0) / FPS + 0.5, F0, car)
    drive_path(car, wheels, F0, F1, lambda f: (PARK_X, LANE_Y), lambda f: CAR_H)
    Mc = car_matrix(PARK_X, LANE_Y)
    gate, garm = gator_obj()
    pl = flight_world(landed_frame(Mc), Mc)[0]
    gpos = Vector((pl.x, pl.y, GATOR_LAND.z))
    key_obj(gate, F0, gpos, (0, 0, math.radians(CAR_H) + math.radians(4.8)))
    gator_anim(garm, F0 - 8, 8, 60, speed=1.0)          # mouth opens wide, tail swings
    croot, carm, cobjs2 = char('cashier', 'CASHIER')
    croot.location = (7.2, -2.15, 0.15)
    seq = mocap.Sequence()
    seq.add('two_hand_work', 4.6, 5.0, speed=0.8)
    seq.add('surprised', 4.05, 4.75, blend=0.3, turn=70)
    seq.add('idle_still', 1.0, 2.0, blend=0.5)
    cres = mocap.apply(carm, seq, start_frame=F0, at=(7.2, -2.15), heading=180, floor_z=0.15)
    c = gpos.copy()
    mid = c.lerp(Vector((7.2, -2.15, 0.15)), 0.45)
    def cam(f):
        t = ease(shot_t(f, 5))
        a0 = math.radians(160); a = a0 + math.radians(30) * t
        p = Vector((mid.x + 1.9 * math.cos(a), mid.y + 1.9 * math.sin(a), 0.55))
        return p, Vector((mid.x - 0.15, mid.y + 0.05, 0.6)), 24
    camera(cam, F0, F1)

def shot_6():
    shop_set()
    croot, carm, cobjs2 = char('cashier', 'CASHIER')
    croot.location = (7.7, -1.3, 0.15)
    seq = mocap.Sequence(); seq.add('jump_forward', 0.75, 2.85, speed=1.25)
    cres = mocap.apply(carm, seq, start_frame=F0, at=(7.7, -1.3), heading=90, floor_z=0.14)
    win = Vector((10.0, -1.3, 1.0))
    p0 = Vector((12.7, -0.2, 1.25))
    def cam(f):
        t = ease(shot_t(f, 6))
        p = win.lerp(p0, 1 + 0.7 * t)
        tg = win.lerp(Vector((11.2, -1.3, 0.9)), t)
        return p, tg, 24
    camera(cam, F0, F1)
    # the car still at the window in the background
    car, cobjs, wheels = load_car()
    iroot, arm, res = idiot_in_car((F1 - F0) / FPS + 0.5, F0, car)
    drive_path(car, wheels, F0, F1, lambda f: (PARK_X, LANE_Y), lambda f: CAR_H)

def shot_7():
    shop_set()
    car, cobjs, wheels = load_car()
    iroot, arm, res = idiot_in_car((F1 - F0) / FPS + 0.5, F0, car)
    # laughing: head back, shoulders shake gently with the laugh (head/neck only on top of mocap)
    Fr = len(res.M); T = res.T
    i = np.arange(Fr)
    env = np.array([smoothstep((k - 8) / 10) * (1 - smoothstep((k - 46) / 8)) for k in i])
    bone_rot(res, 'Neck', side_axis(T), np.radians(-10) * env)
    bone_rot(res, 'Head', side_axis(T), np.radians(-9) * env + np.radians(3.0) * env * np.sin(i / FPS * 2 * math.pi * 3.2))
    bone_rot(res, 'Spine2', side_axis(T), np.radians(-4) * env)
    wheel_hands(res, np.ones(Fr))
    rewrite(res)
    drive_path(car, wheels, F0, F1, lambda f: (car_x_leave(f), LANE_Y), lambda f: CAR_H)
    def cam(f):
        t = ease(shot_t(f, 7))
        Mc = car_matrix(car_x_leave(f), LANE_Y)
        face = Vector((0.42 * CS, -0.22 * CS, 1.40))
        p = Vector((1.30 * CS, -0.70 * CS, 1.42)).lerp(Vector((1.33 * CS, -0.35 * CS, 1.48)), t)
        return to_world(Mc, p), to_world(Mc, face), 22
    camera(cam, F0, F1)

def shot_8():
    root, objs = load('shop', 'SHOP')
    daylight(sun_energy=4.0, sun_rot=(math.radians(40), 0, math.radians(-150)))
    car, cobjs, wheels = load_car()
    iroot, arm, res = idiot_in_car((F1 - F0) / FPS + 0.5, F0, car)
    CX, CY = -16.0, -16.0
    drive_path(car, wheels, F0, F1, lambda f: (CX, CY), lambda f: CAR_H)
    pol, pobjs = load('police', 'POLICE')
    stop = CX - 2.725 * CS - 1.4 - 2.6
    fs = 348
    fb = 336; vp = 8.0; Tb = (fs - fb) / FPS
    def px(f):
        if f >= fs: return stop
        if f >= fb:
            t = (fs - f) / FPS; return stop - 0.5 * (vp / Tb) * t * t
        return stop - 0.5 * vp * Tb - vp * (fb - f) / FPS
    for f in range(F0, F1 + 1):
        key_obj(pol, f, (px(f), CY, 0), (0, 0, math.radians(CAR_H)))
    # flashing roof lights (red / blue), only on the police car
    for o in pobjs:
        if o.type == 'MESH' and ('roof_light' in o.name or 'Roof_light' in o.name or 'roof_light' in o.data.materials[0].name):
            for m in o.data.materials:
                b = m.node_tree.nodes.get('Principled BSDF')
                if not b: continue
                for f in range(F0, F1 + 1):
                    ph = int((f - F0) / 4) % 2
                    b.inputs['Emission Strength'].default_value = 6.0
                    b.inputs['Emission Color'].default_value = (1, 0.05, 0.03, 1) if ph == 0 else (0.05, 0.2, 1, 1)
                    b.inputs['Emission Color'].keyframe_insert('default_value', frame=f)
                    b.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    tgt0 = Vector((CX - 4.3, CY, 0.9))
    p0 = Vector((CX - 4.3, CY - 19.0, 2.8))
    def cam(f):
        t = ease(shot_t(f, 8))
        p = tgt0.lerp(p0, 1 - 0.45 * t)
        tg = Vector((CX - 4.6, CY, 0.9)).lerp(Vector((CX - 4.1, CY, 0.95)), t)
        return p, tg, 26
    camera(cam, F0, F1)

# ---------------------------------------------------------------- courtroom
JUDGE_AT = (-6.95, 0.4); JUDGE_Z = 0.10
SEAT_TOPS = {}
BENCHES = [(3.5, -1.3), (3.5, 2.1), (4.9, -1.3), (4.9, 2.1)]      # gallery behind the bar, facing the judge (-X)
SPECTATORS = [('judge', (3.5, -1.55), 'navy'), ('judge', (3.5, 2.35), 'brown'), ('mrman', (4.9, -1.0), 'blue'), ('judge', (4.9, 1.85), 'grey')]
DEF_AT = (-1.3, 0.4)
def court_set():
    root, objs = load('court', 'COURT')
    sc = bpy.context.scene
    w = bpy.data.worlds.new('court'); w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.6, 0.55, 0.5, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.15
    sc.world = w
    for x in np.linspace(-8, 8, 5):
        for y in np.linspace(-6, 6, 3):
            area('ceil_%.0f_%.0f' % (x, y), (x, y, 2.95), (x, y, 0), 260, size=1.4, color=(1, 0.95, 0.86))
    # judge's armchair and the gallery benches (Poly Haven CC0)
    ch = wrap(import_any(TEX + '/models/ArmChair_01/ArmChair_01.gltf'), 'prop_judge_chair')
    ch.location = (JUDGE_AT[0] - 0.05, JUDGE_AT[1], JUDGE_Z); ch.rotation_euler.z = math.radians(90)
    leather = mat_simple('judge_chair_leather', (0.045, 0.02, 0.012), 0.4)
    for o in ch.children_recursive:
        if o.type == 'MESH':
            for i in range(len(o.data.materials)):
                o.data.materials[i] = leather
    for i, (x, y) in enumerate(BENCHES):
        b = wrap(import_any(TEX + '/models/painted_wooden_bench/painted_wooden_bench.gltf'), 'prop_bench_%d' % i)
        b.location = (x, y, 0); b.rotation_euler.z = math.radians(-90)
    bpy.context.view_layer.update()
    SEAT_TOPS.clear()
    SEAT_TOPS['judge'] = seat_top_at(JUDGE_AT[0] + 0.05, JUDGE_AT[1])
    for k, (kind, (x, y), col) in enumerate(SPECTATORS):
        SEAT_TOPS[k] = seat_top_at(x, y)
    print('SEAT TOPS', SEAT_TOPS)
    area('gallery_fill', (4.2, 0.4, 2.8), (4.2, 0.4, 0), 220, size=2.0)
    # warm key on the judge and a rim light behind the defendant
    area('key_judge', (-3.4, -1.6, 2.6), (-6.1, 0.4, 1.9), 180, size=1.0)
    area('rim_def', (-3.6, 2.2, 2.5), (-1.3, 0.4, 1.4), 120, size=0.8)
    return root

def judge_char(seq_fn, f0, dur=2.6):
    jroot, jarm, jobjs = char('judge2', 'JUDGE')
    jroot.location = (JUDGE_AT[0], JUDGE_AT[1], JUDGE_Z)
    top = SEAT_TOPS['judge']
    res = seat_person(jarm, JUDGE_AT, 90, top, JUDGE_Z, f0, dur, back=-0.02)
    return jroot, jarm, res

SUIT = {'navy': (0.03, 0.04, 0.09), 'brown': (0.12, 0.07, 0.04), 'grey': (0.12, 0.12, 0.13), 'blue': (0.25, 0.4, 0.6)}
def spectators(f0, dur):
    for k, (kind, (x, y), col) in enumerate(SPECTATORS):
        name = 'judge' if kind == 'judge' else 'judge2'
        root, arm, objs = char(name, 'JUDGE')
        root.name = 'SPECT_%d' % k
        for o in objs:
            if o.type != 'MESH': continue
            for i, m in enumerate(o.data.materials):
                if m and m.name.startswith(('judge_robe', 'judge2_robe')):
                    o.data.materials[i] = mat_simple('suit_%d' % k, SUIT[col], 0.6)
                if m and m.name.startswith('judge_hair'):
                    o.data.materials[i] = mat_simple('hair_%d' % k, (0.08, 0.05, 0.03) if k % 2 else (0.25, 0.2, 0.15), 0.6)
        if kind == 'mrman':
            for o in objs:      # a younger look: drop the beard/moustache, normal hair colour
                if o.type == 'MESH' and o.data.materials and o.data.materials[0].name.startswith(('Beardmat', 'Moustachemat')):
                    o.hide_render = True
        root.location = (x, y, 0)
        top = SEAT_TOPS[k]
        seat_person(arm, (x, y), -90, top, 0.0, f0, dur, t0=0.45 + 0.35 * k, speed=0.45 + 0.04 * k, back=-0.03)

def defendant(seq_fn, f0):
    iroot, arm, objs = char('idiot', 'IDIOT')
    iroot.location = (DEF_AT[0], DEF_AT[1], 0)
    res = mocap.apply(arm, seq_fn(), start_frame=f0, at=DEF_AT, heading=-90, floor_z=0.0)
    return iroot, arm, res

def idle_seq(d, start=0.3):
    s = mocap.Sequence(); s.add('idle_still', start, start + d + 0.4, speed=0.9); return s

def shot_9():
    court_set()
    spectators(F0, (F1 - F0) / FPS + 0.3)
    judge_char(lambda: idle_seq(2.0), F0)
    defendant(lambda: idle_seq(2.0, 2.0), F0)
    def cam(f):
        t = ease(shot_t(f, 9))
        p = mix((6.4, -2.6, 1.85), (6.4, -1.6, 1.85), t)
        tg = mix((-3.5, -0.2, 0.95), (-3.5, 0.8, 0.95), t)
        return p, tg, 28
    camera(cam, F0, F1)

def shot_10():
    court_set()
    spectators(F0, (F1 - F0) / FPS + 0.3)
    judge_char(lambda: idle_seq(2.2), F0)
    def seq():
        s = mocap.Sequence(); s.add('idle_still', 2.0, 2.3); s.add('shrug', 0.15, 1.9, blend=0.3, speed=0.95); s.add('idle_still', 2.3, 3.0, blend=0.4); return s
    iroot, arm, res = defendant(seq, F0)
    limit_arm_raise(res, 50.0)
    rewrite(res)
    face = Vector((DEF_AT[0], DEF_AT[1], 1.5))
    p0 = Vector((DEF_AT[0] - 3.0, DEF_AT[1] - 1.3, 1.45))
    def cam(f):
        t = ease(shot_t(f, 10))
        return face.lerp(p0, 1 - 0.55 * t), face + Vector((0, 0, -0.12)), 40
    camera(cam, F0, F1)

def shot_11():
    court_set()
    spectators(F0, (F1 - F0) / FPS + 0.3)
    jroot, jarm, jres = judge_char(None, F0)
    Fr = len(jres.M); T = jres.T
    # leans forward over the bench, then points at the defendant (index finger straight, others curled)
    lean = np.array([smoothstep((k - 4) / 12) for k in range(Fr)])
    sh0 = P_of(jres)[:, T.map['Head'], 0].mean()
    bone_rot(jres, 'Spine1', side_axis(T), np.radians(14) * lean)
    if P_of(jres)[:, T.map['Head'], 0].mean() < sh0:
        bone_rot(jres, 'Spine1', side_axis(T), np.radians(-28) * lean)
    P = P_of(jres)
    sh = P[:, T.map['RightArm']]
    dface = np.array([DEF_AT[0], DEF_AT[1], 1.5])
    d = dface - sh; d /= np.linalg.norm(d, axis=1, keepdims=True)
    w = np.array([smoothstep((k - 10) / 9) for k in range(Fr)])
    wrist = sh + d * 0.50 + np.array([0, 0, -0.02])
    hand_ik(jres, 'Right', wrist, w)
    hand_align(jres, 'Right', d, np.tile([0, 0, -1.0], (Fr, 1)), w)
    curl(jres, 'Right', w * 1.3, fingers=('Middle', 'Ring', 'Pinky'), thumb=w * 0.6)
    rewrite(jres)
    defendant(lambda: idle_seq(2.0, 1.0), F0)
    face = Vector((JUDGE_AT[0] + 0.15, JUDGE_AT[1], JUDGE_Z + 1.28))
    def cam(f):
        t = ease(shot_t(f, 11))
        p0 = Vector((-4.0, -1.5, 1.55))
        p1 = Vector((-4.55, -0.95, 1.15))
        p = p0.lerp(p1, t)
        return p, face + Vector((0.25, 0, -0.1)), 26, 6 * t
    camera(cam, F0, F1)

def shot_12():
    court_set()
    spectators(F0, (F1 - F0) / FPS + 0.3)
    judge_char(lambda: idle_seq(2.0, 1.0), F0)
    iroot, arm, res = defendant(lambda: idle_seq(2.2, 3.0), F0)
    Fr = len(res.M); T = res.T
    env = np.array([smoothstep((k - 6) / 16) for k in range(Fr)])
    bone_rot(res, 'Neck', side_axis(T), np.radians(14) * env)
    bone_rot(res, 'Head', side_axis(T), np.radians(12) * env)
    bone_rot(res, 'Spine2', side_axis(T), np.radians(5) * env)
    rewrite(res)
    c = Vector((DEF_AT[0], DEF_AT[1], 1.35))
    def cam(f):
        t = ease(shot_t(f, 12))
        a = math.radians(205) + math.radians(43) * t
        p = Vector((c.x + 1.7 * math.cos(a), c.y + 1.7 * math.sin(a), 1.55))
        return p, c + Vector((0, 0, 0.05)), 38
    camera(cam, F0, F1)

def shot_13():
    court_set()
    spectators(F0, (F1 - F0) / FPS + 0.3)
    judge_char(lambda: idle_seq(2.6, 1.0), F0)
    iroot, arm, res = defendant(lambda: idle_seq(2.8, 3.0), F0)
    Fr = len(res.M); T = res.T
    bone_rot(res, 'Neck', side_axis(T), np.full(Fr, np.radians(14)))
    bone_rot(res, 'Head', side_axis(T), np.full(Fr, np.radians(12)))
    rewrite(res)
    def cam(f):
        t = ease(shot_t(f, 13)) * 0.85 + 0.15 * shot_t(f, 13)
        p = mix((0.1, -0.9, 1.5), (0.4, -1.4, 2.8), t)
        tg = mix((-1.6, 0.4, 1.25), (-2.4, 0.4, 0.55), t)
        return p, tg, 24
    camera(cam, F0, F1)

BUILDERS = {1: shot_1_2, 2: shot_1_2, 3: shot_3_4, 4: shot_3_4, 5: shot_5, 6: shot_6, 7: shot_7, 8: shot_8,
            9: shot_9, 10: shot_10, 11: shot_11, 12: shot_12, 13: shot_13}

reset()
BUILDERS[SHOT]()
w, h = map(int, A.res.split('x'))
a, b = A.frames if A.frames else (F0, F1)
setup_render(a, b, (w, h), A.samples)
sc = bpy.context.scene
sc.frame_step = A.every
os.makedirs(A.out, exist_ok=True)
if A.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, 'shot%02d.blend' % SHOT))
if not A.norender:
    for f in range(a, b + 1, A.every):
        if os.environ.get('SKIP_EXISTING') and os.path.exists(os.path.join(A.out, 'f%04d.png' % f)):
            continue
        sc.frame_set(f)
        sc.render.filepath = os.path.join(A.out, 'f%04d.png' % f)
        bpy.ops.render.render(write_still=True)
        print('RENDERED', f, flush=True)
