"""Microwave Phone - the 6 shots (hard cuts, owner's request). Times from Whisper (whisper_words.json).

  python shots.py -- <group> <first_frame> <last_frame> <width> <samples> [outdir]
groups: A = shots 1-2 (desk), B = shots 3-4 (kitchen, peek + close door, press start),
        C = shot 5 (through the window: sparks, boom, smoke), D = shot 6 (holding the burnt phone)
Frame f = round(t*30)+1."""
import sys, json
sys.path.insert(0, '/home/user/My-videos/microwave_short/scripts')
from world import *
import fingers
from mathutils import Quaternion

FPS = 30
def F(t):
    return int(round(t * FPS)) + 1

# shot boundaries (cut on the first word of each line)
SHOTS = {1: (1, 61), 2: (62, 125), 3: (126, 187), 4: (188, 226), 5: (227, 265), 6: (266, 336)}
GROUP = {'A': (1, 2), 'B': (3, 4), 'C': (5,), 'D': (6,)}
# key beats
NOD = F(2.50)            # "microwave charge phone": slow nod
CLOSE0, CLOSE1, RELEASE, SHUT = 158, 173, 170, 178   # door: grab .. release .. fully shut
REACH0, PRESS, PRESS_END, BACK = 190, 205, 212, 224   # "press start" 6.58-7.14
LAMP_ON = 208
SPARK0, BOOM = 230, F(7.98)                           # sparks, then BOOM on "boom"
COUGH = None if os.environ.get('MW_V2') == '1' else F(10.35)   # v2: no cough (it would land on "phone")
HOLD_ROLL = float(os.environ.get('HOLD_ROLL', '80'))


def smooth01(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3


def key_cam(cam, f0, f1, keys):
    """keys = [(frame, loc, target, lens)], interpolated per frame (smooth), keyed every frame"""
    for f in range(f0, f1 + 1):
        if f <= keys[0][0]:
            a = b = keys[0]; w = 0
        elif f >= keys[-1][0]:
            a = b = keys[-1]; w = 0
        else:
            k = max(i for i in range(len(keys)) if keys[i][0] <= f)
            a, b = keys[k], keys[k + 1]
            w = smooth01((f - a[0]) / (b[0] - a[0]))
        loc = Vector(a[1]).lerp(Vector(b[1]), w)
        tgt = Vector(a[2]).lerp(Vector(b[2]), w)
        lens = a[3] + (b[3] - a[3]) * w
        aim(cam, loc, tgt, lens)
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('lens', frame=f)
    for fc in (cam.animation_data.action.fcurves if cam.animation_data else []):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'


def key_cam_path(cam, f0, f1, pts, tgts, lenses, ease=ease_out):
    """one continuous move through several points: catmull-like smooth path, eased (fast start, soft land)"""
    import mathutils.geometry as G
    n = len(pts)
    for f in range(f0, f1 + 1):
        u = ease((f - f0) / max(1, f1 - f0)) * (n - 1)
        i = min(int(u), n - 2); w = u - i
        p0, p1, p2, p3 = (Vector(pts[max(i - 1, 0)]), Vector(pts[i]), Vector(pts[i + 1]), Vector(pts[min(i + 2, n - 1)]))
        loc = 0.5 * ((2 * p1) + (-p0 + p2) * w + (2 * p0 - 5 * p1 + 4 * p2 - p3) * w * w + (-p0 + 3 * p1 - 3 * p2 + p3) * w ** 3)
        tgt = Vector(tgts[i]).lerp(Vector(tgts[i + 1]), w)
        lens = lenses[i] + (lenses[i + 1] - lenses[i]) * w
        aim(cam, loc, tgt, lens)
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('lens', frame=f)


def key_value(obj, path, frames_vals, index=-1, interp='LINEAR'):
    for f, v in frames_vals:
        if index >= 0:
            getattr(obj, path)[index] = v
            obj.keyframe_insert(path, index=index, frame=f)
        else:
            setattr(obj, path, v)
            obj.keyframe_insert(path, frame=f)
    ad = obj.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    kp.interpolation = interp


def socket_keys(sock, owner_tree, frames_vals):
    for f, v in frames_vals:
        sock.default_value = v
        sock.keyframe_insert('default_value', frame=f)


def lights_common():
    area('Moon', (0.2, -1.5, 2.2), (0, math.radians(-60), 0), 2.0, 60, (0.45, 0.6, 1.0))
    bpy.context.scene.view_settings.exposure = -0.4


def rim(name, loc, target, energy=80, color=(1.0, 0.8, 0.6), size=0.6):
    o = area(name, loc, (0, 0, 0), size, energy, color)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def face_point(res, f, fwd_sign=1.0):
    """approximate centre of the face at sequence frame f"""
    T = res.T; P = mocap.target_fk(T, res.M, res.hips)
    hd = P[f, T.map['Head']]
    fw = mocap._facing(T, P, f)
    return Vector(hd) + Vector((0, 0, 0.10)) + Vector(fw) * 0.09 * fwd_sign


# --------------------------------------------------------------------------
# microwave behaviour (door, plate, lamp, button), shared by groups B, C, D
# --------------------------------------------------------------------------
def door_angle(f):
    """degrees (0 = shut, -95 = wide open)"""
    if f < CLOSE0:
        return -95.0
    if f < SHUT:
        w = (f - CLOSE0) / (SHUT - CLOSE0)
        w = w * w * (3 - 2 * w) if f < RELEASE else 0.85 + 0.15 * ease_out((f - RELEASE) / (SHUT - RELEASE))
        return -95.0 * (1 - min(1, w))
    if f < 266:
        return 0.0
    return -80.0          # shot 6: he has opened it again and taken the phone out


def animate_microwave(mw, f0, f1):
    hinge = mw['hinge']
    for f in range(f0, f1 + 1):
        hinge.rotation_euler = (0, 0, math.radians(door_angle(f)))
        hinge.keyframe_insert('rotation_euler', index=2, frame=f)
    # START button: pressed in 3 mm around PRESS
    st = mw['start']; y0 = st.location.y
    key_value(st, 'location', [(PRESS - 1, y0), (PRESS + 2, y0 + 0.003), (PRESS_END, y0 + 0.003), (PRESS_END + 3, y0)], index=1)
    # lamp + display + plate rotation after START
    lamp = mw['lamp'].data
    key_value(lamp, 'energy', [(LAMP_ON - 1, 0.0), (LAMP_ON, 4.0), (BOOM, 4.0), (BOOM + 1, 1.2)])
    em = mw['lampmat'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    socket_keys(em, None, [(LAMP_ON - 1, 0.0), (LAMP_ON, 3.0), (BOOM, 3.0), (BOOM + 1, 0.0)])
    de = mw['display'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    socket_keys(de, None, [(LAMP_ON - 1, 0.0), (LAMP_ON, 0.5), (BOOM, 0.5), (BOOM + 1, 0.0)])
    piv = mw['plate_pivot']
    for f in range(f0, f1 + 1):
        a = 0.0 if f <= LAMP_ON else min(f, BOOM) - LAMP_ON
        piv.rotation_euler = (0, 0, a * 2 * math.pi * 0.2 / FPS)      # 12 rpm turntable
        piv.keyframe_insert('rotation_euler', index=2, frame=f)


def handle_world(mw, ang):
    """world position of the door handle's centre for a door angle (degrees)"""
    h = bpy.data.objects['MW_handle']
    hinge = mw['hinge']
    keep = hinge.rotation_euler.z
    hinge.rotation_euler.z = math.radians(ang); bpy.context.view_layer.update()
    p = h.matrix_world.translation.copy()
    hinge.rotation_euler.z = keep; bpy.context.view_layer.update()
    return p


# --------------------------------------------------------------------------
# groups
# --------------------------------------------------------------------------
def group_A(W, cam):
    arm, meshes, res = seated_man(W, start_frame=1, length_s=4.3)
    mocap.nod(arm, res, at_frame=NOD, count=2, deg=8, cycle=0.55)
    fingers.clear_keys(arm)
    for s in 'LR':
        fingers.set_pose(arm, s, 'relaxed', frame=1)
    sc = bpy.context.scene
    fp1 = face_point(res, 0)
    rim('RimA', (DESK_X - 0.9, -2.6, 1.9), (DESK_X, -1.95, 1.1))
    # shot 1: tight on the face (blue screen light), one continuous pull-back past the monitor
    key_cam_path(cam, 1, 61,
                 [(fp1.x + 0.03, fp1.y + 0.36, fp1.z - 0.04), (fp1.x + 0.36, fp1.y + 0.58, fp1.z + 0.0),
                  (DESK_X + 0.55, -0.85, 1.28), (DESK_X + 0.60, -0.42, 1.36)],
                 [tuple(fp1 + Vector((0, 0, -0.05))), tuple(fp1 + Vector((0, 0, -0.08))), (DESK_X, -1.75, 0.95), (DESK_X, -1.72, 0.88)],
                 [40, 33, 26, 23], ease=lambda x: 0.35 * x + 0.65 * ease_out(x))
    # shot 2: over his right shoulder onto the reel, slow push-in; he nods
    scr = (DESK_X, -1.03, TABLE_TOP + 0.31)
    key_cam(cam, 62, 125, [(62, (DESK_X + 0.36, -2.58, 1.38), scr, 30), (125, (DESK_X + 0.22, -2.10, 1.28), scr, 40)])
    return arm, meshes, res


def kitchen_man(W, f0=126):
    mx, my, mz = MW_LOC
    mw = W['mw']
    arm, _, meshes = load_man(at=(mx - 0.06, my - 0.8, 0))
    seq = mocap.Sequence(30)
    seq.add('place_object', start=2.25, end=2.72, speed=0.72)            # steps in, bends to look inside
    seq.add('place_object', start=3.55, end=4.25, blend=0.35, speed=0.8)  # straightens up
    seq.add('idle_still', start=1.0, end=5.5, blend=0.45)
    # place him so his face stops ~10 cm in front of the door opening
    res = mocap.apply(arm, seq, start_frame=f0, at=(mx - 0.06, my - 0.8), heading=180)
    T = res.T; P = mocap.target_fk(T, res.M, res.hips)
    head_y = (P[:, T.map['Head']][:, 1]).max()
    front = my - MW['D'] / 2
    shift = (front - 0.17) - head_y
    res = mocap.apply(arm, seq, start_frame=f0, at=(mx - 0.06, my - 0.8 + shift), heading=180)
    print(f'kitchen: shifted {shift:+.3f} m so the head stops in front of the door')
    return arm, meshes, res


def show(arm, meshes, f0, f1):
    """this copy of the character renders only in frames f0..f1"""
    for o in meshes + [c for c in arm.children if c.type == 'MESH' and c not in meshes]:
        for f, h in ((1, True), (f0, False), (f1 + 1, True)):
            o.hide_render = h; o.keyframe_insert('hide_render', frame=f)
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'


def aim_hand(T, M, hips, side, frames, f0, dir_fn, weight_fn, roll=0.0):
    """turn the hand (and its fingers) so it points along dir_fn(f) (world), blended by weight_fn(f)"""
    ih = T.map[side + 'Hand']
    mid = T.bi['middle1.' + side[0]]
    desc = [ih]
    for i in T.order:
        if T.parent[i] in desc and i not in desc:
            desc.append(i)
    P = mocap.target_fk(T, M, hips)
    M = M.copy()
    for f in frames:
        w = weight_fn(f)
        if w <= 0:
            continue
        i = f - f0
        cur = P[i, mid] - P[i, ih]; cur /= np.linalg.norm(cur)
        des = np.array(dir_fn(f), float); des /= np.linalg.norm(des)
        want = cur * (1 - w) + des * w
        R = mocap.swing(cur, want)
        if roll:
            R = mocap.rot_axis(want, np.radians(roll * w)) @ R
        for d in desc:
            M[i, d] = R @ M[i, d]
    return M


EYE_DOWN = float(os.environ.get('EYE_DOWN', '25'))


def look_down(arm, deg, frame):
    """turn both eyeballs down (toward the phone in his hands)"""
    act = arm.animation_data.action
    for s_ in 'LR':
        nm = f'Eyeball.{s_}'
        for fc in list(act.fcurves):
            if f'"{nm}"' in fc.data_path:
                act.fcurves.remove(fc)
        pb = arm.pose.bones[nm]; pb.rotation_mode = 'QUATERNION'
        ax = pb.bone.matrix_local.to_3x3().inverted() @ Vector((1, 0, 0))   # armature X = his left-right axis
        pb.rotation_quaternion = Quaternion(ax.normalized(), math.radians(deg))
        pb.keyframe_insert('rotation_quaternion', frame=frame)


def head_tilt(arm, res, deg):
    """constant forward tilt of neck+head (looking down), on top of the mocap"""
    T = res.T
    M = res.M.copy()
    P = mocap.target_fk(T, M, res.hips)
    side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        ib = T.j(bone)
        R = mocap.rot_axis(side, np.full(len(M), np.radians(deg * share)))
        desc = {ib}
        for i in T.order:
            if T.parent[i] in desc:
                desc.add(i)
        for i in desc:
            M[:, i] = R @ M[:, i]
    res.M = M
    mocap.write_action(T, M, res.hips, res.frames[0], res.action.name)


def place_on_palm(arm, phone, side, frame):
    """rest the phone's back on the palm (long side along the fingers), then parent it to the hand"""
    bpy.context.scene.frame_set(frame)
    mwa = arm.matrix_world
    hand = arm.pose.bones['hand.' + side]
    m1 = arm.pose.bones['middle1.' + side]
    wr = mwa @ hand.head
    kn = mwa @ m1.head
    pn = (mwa.to_3x3() @ m1.matrix.to_3x3()).col[2].normalized()     # finger bones' Z = palm normal
    along = (kn - wr).normalized()
    across = along.cross(pn).normalized()
    centre = wr + (kn - wr) * 0.95 + pn * 0.016
    R = Matrix((across, along, pn)).transposed()
    phone.matrix_world = Matrix.Translation(centre) @ R.to_4x4()
    bpy.context.view_layer.update()
    keep = phone.matrix_world.copy()
    phone.parent = arm; phone.parent_type = 'BONE'; phone.parent_bone = 'hand.' + side
    phone.matrix_world = keep


def ik_track(arm, res, side, frames, target_fn, weight_fn, tip_bone=None, iters=3, dir_fn=None, roll=0.0):
    """move one hand so its wrist (or a finger tip) follows target_fn(f) with weight_fn(f) in 0..1;
    dir_fn(f) (optional) = the direction the hand should point"""
    T = res.T
    ih = T.map[side + 'Hand']
    hb = arm.pose.bones[T.bnames[ih]]
    if dir_fn is not None:
        res.M = aim_hand(T, res.M, res.hips, side, frames, res.frames[0], dir_fn, weight_fn, roll)
    base_M = res.M.copy()
    P0 = mocap.target_fk(T, base_M, res.hips)
    F = len(res.M)
    offs = np.zeros((F, 3))
    for it in range(iters):
        tgt = P0[:, ih].copy()
        for f in frames:
            i = f - res.frames[0]
            w = weight_fn(f)
            if w <= 0:
                continue
            want = np.array(target_fn(f)) - offs[i]
            tgt[i] = tgt[i] * (1 - w) + want * w
        res.M = mocap.arm_ik(T, base_M, res.hips, side, tgt, P0)
        mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name)
        if tip_bone is None:
            break
        for f in frames:
            if weight_fn(f) <= 0:
                continue
            bpy.context.scene.frame_set(f)
            pb = arm.pose.bones[tip_bone]
            tip = arm.matrix_world @ pb.tail
            wr = arm.matrix_world @ hb.head
            offs[f - res.frames[0]] = np.array(tip - wr)
    return res


def group_B(W, cam):
    mx, my, mz = MW_LOC
    mw = W['mw']
    arm, meshes, res = kitchen_man(W)
    T = res.T
    # left hand: grabs the open door's handle, swings it shut, lets go
    grab = lambda f: smooth01((f - (CLOSE0 - 9)) / 9) * (1 - smooth01((f - RELEASE) / 6))
    def handle_target(f):
        P = mocap.target_fk(T, res.M, res.hips)
        sh = Vector(P[f - res.frames[0], T.map['LeftArm']])
        hp = handle_world(mw, door_angle(max(f, CLOSE0)) if f < RELEASE else door_angle(RELEASE))
        d = (hp - sh).normalized()
        return hp - d * 0.07
    def handle_dir(f):
        P = mocap.target_fk(T, res.M, res.hips)
        sh = Vector(P[f - res.frames[0], T.map['LeftArm']])
        hp = handle_world(mw, door_angle(max(f, CLOSE0)) if f < RELEASE else door_angle(RELEASE))
        d = hp - sh; d.z = -0.15 * d.length
        return tuple(d)
    res = ik_track(arm, res, 'Left', range(CLOSE0 - 10, RELEASE + 7), handle_target, grab, dir_fn=handle_dir)
    show(arm, meshes, 126, 187)
    # shot 4 (hard cut): he stands right at the counter, right index finger presses START
    arm4, _, meshes4 = load_man(at=(mx + 0.02, 1.86, 0))
    seq4 = mocap.Sequence(30); seq4.add('idle_still', start=2.0, end=6.0)
    res4 = mocap.apply(arm4, seq4, start_frame=186, at=(mx + 0.02, 1.86), heading=180)
    show(arm4, meshes4, 188, 226)
    arm, meshes, res = arm4, meshes4, res4
    st = mw['start']
    def press_target(f):
        b = st.matrix_world.translation
        front = b + Vector((0, -0.006, 0))
        if f < PRESS:
            w = ease_out((f - REACH0) / (PRESS - REACH0))
            return front + Vector((0.02, -0.10, 0.06)) * (1 - w)
        if f <= PRESS_END:
            return front + Vector((0, 0.003 * smooth01((f - PRESS) / 3), 0))
        return front + Vector((0.02, -0.16, 0.10)) * smooth01((f - PRESS_END) / (BACK - PRESS_END))
    reach = lambda f: smooth01((f - REACH0) / 8) * (1 - smooth01((f - 228) / 6))
    res = ik_track(arm, res, 'Right', range(REACH0, 236), press_target, reach, tip_bone='index3.R', dir_fn=lambda f: (-0.15, 1.0, -0.45))
    # hands: relaxed, left grips the handle, right points while pressing
    arm3 = bpy.data.objects['Fool']
    fingers.clear_keys(arm3); fingers.clear_keys(arm)
    for s in 'LR':
        fingers.set_pose(arm3, s, 'relaxed', frame=126)
        fingers.set_pose(arm, s, 'relaxed', frame=186)
    for f, p, m in ((CLOSE0 - 6, 'relaxed', 1), (CLOSE0, 'grip_phone', 1), (RELEASE, 'grip_phone', 1), (RELEASE + 5, 'relaxed', 1)):
        fingers.set_pose(arm3, 'L', p, frame=f, mix=m)
    for f, p in ((REACH0, 'relaxed'), (REACH0 + 8, 'point'), (BACK - 4, 'point'), (BACK + 2, 'relaxed')):
        fingers.set_pose(arm, 'R', p, frame=f)
    ph = build_phone(); ph.parent = mw['plate_pivot']; ph.location = (0, 0, 0.0065); ph.rotation_euler = (0, 0, 0.4)
    animate_microwave(mw, 126, 226)
    rim('RimB', (mx - 1.0, my - 1.6, 1.9), (mx, my - 0.6, 1.1), 60, (0.6, 0.75, 1.0))
    # shot 3: slow slide along the counter toward the microwave (his right side)
    key_cam(cam, 126, 187, [(126, (mx + 1.15, my - 1.30, 1.45), (mx - 0.30, my - 0.40, 1.00), 21),
                            (187, (mx + 0.95, my - 1.22, 1.40), (mx - 0.25, my - 0.30, 1.00), 23)])
    # shot 4: close on the microwave front, slow creep-in; the hand comes in and presses START
    sp = st.matrix_world.translation
    c4 = Vector((mx - 0.02, my - 0.2, mz + 0.14))
    key_cam(cam, 188, 226, [(188, (mx + 0.62, my - 0.62, mz + 0.30), c4 + Vector((0.06, 0, -0.02)), 30),
                            (226, (mx + 0.54, my - 0.54, mz + 0.27), c4 + Vector((0.05, 0, -0.02)), 32)])
    return arm, meshes, res, ph


def build_sparks(mw, ph):
    """blue electric arcs: jagged emissive curves from the phone to the plate/cavity, a new set each frame"""
    em = pmat('spark', (0.5, 0.7, 1.0), 0.5, emit=(0.45, 0.65, 1.0), estr=60.0)
    rng = np.random.default_rng(7)
    piv = mw['plate_pivot']
    arcs = []
    glow = point('SparkGlow', (0, 0, 0), 0.0, (0.4, 0.6, 1.0), 0.002); glow.parent = piv; glow.location = (0, 0, 0.03)
    for f in range(SPARK0, BOOM):
        n = 2 + int(4 * (f - SPARK0) / (BOOM - SPARK0))
        for k in range(n):
            cu = bpy.data.curves.new(f'arc{f}_{k}', 'CURVE'); cu.dimensions = '3D'
            cu.bevel_depth = 0.0008; cu.bevel_resolution = 1
            sp = cu.splines.new('POLY')
            a = rng.uniform(0, 2 * math.pi)
            start = np.array([0.038 * math.cos(a) * 0.5, 0.08 * math.sin(a) * 0.6, 0.0105])
            end = start + np.array([rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), rng.uniform(0.01, 0.06)])
            pts = [start + (end - start) * t + rng.normal(0, 0.006, 3) * (0 < t < 1) for t in np.linspace(0, 1, 7)]
            sp.points.add(len(pts) - 1)
            for p, q in zip(sp.points, pts):
                p.co = (*q, 1)
            o = bpy.data.objects.new(f'Arc{f}_{k}', cu); link(o); o.parent = piv
            cu.materials.append(em)
            o.hide_render = True; o.keyframe_insert('hide_render', frame=f - 1)
            o.hide_render = False; o.keyframe_insert('hide_render', frame=f)
            o.hide_render = True; o.keyframe_insert('hide_render', frame=f + 1)
            arcs.append(o)
        glow.data.energy = float(rng.uniform(0.3, 1.2)); glow.data.keyframe_insert('energy', frame=f)
    glow.data.energy = 0.0; glow.data.keyframe_insert('energy', frame=SPARK0 - 1)
    # the BOOM: a bright pop (light + emissive flash ball) for 3 frames
    glow.data.energy = 150.0; glow.data.keyframe_insert('energy', frame=BOOM)
    glow.data.energy = 20.0; glow.data.keyframe_insert('energy', frame=BOOM + 2)
    glow.data.energy = 0.0; glow.data.keyframe_insert('energy', frame=BOOM + 4)
    return arcs


def smoke_volume(name, center, size, parent=None, density_keys=(), rise=0.04, scale=40.0, color=(0.35, 0.35, 0.36)):
    """grey smoke: a box of Principled Volume with drifting noise density, edges faded"""
    o = rbox(name, size, center, 0.0, None, parent)
    m = bpy.data.materials.new(name + '_mat'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    vol = nt.nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (*color, 1)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 4
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    # fade to the box edges
    grad = nt.nodes.new('ShaderNodeTexGradient'); grad.gradient_type = 'SPHERICAL'
    sc = nt.nodes.new('ShaderNodeMapping'); sc.inputs['Scale'].default_value = (2 / size[0], 2 / size[1], 2 / size[2])
    nt.links.new(tc.outputs['Object'], sc.inputs['Vector']); nt.links.new(sc.outputs['Vector'], grad.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.45; mr.inputs['From Max'].default_value = 0.75
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(mr.outputs['Result'], mul.inputs[0]); nt.links.new(grad.outputs['Fac'], mul.inputs[1])
    amt = nt.nodes.new('ShaderNodeValue'); amt.name = 'amount'; amt.outputs[0].default_value = 0.0
    mul2 = nt.nodes.new('ShaderNodeMath'); mul2.operation = 'MULTIPLY'
    nt.links.new(mul.outputs[0], mul2.inputs[0]); nt.links.new(amt.outputs[0], mul2.inputs[1])
    nt.links.new(mul2.outputs[0], vol.inputs['Density'])
    nt.links.new(vol.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
    o.data.materials.append(m)
    for f, v in density_keys:
        amt.outputs[0].default_value = v; amt.outputs[0].keyframe_insert('default_value', frame=f)
    # drift: noise W and upward travel
    for f in (1, 400):
        nz.inputs['W'].default_value = f * 0.02; nz.inputs['W'].keyframe_insert('default_value', frame=f)
        mp.inputs['Location'].default_value = (0, 0, -rise * f / 30); mp.inputs['Location'].keyframe_insert('default_value', frame=f)
    for fc in nt.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    return o


def group_C(W, cam):
    mx, my, mz = MW_LOC
    mw = W['mw']
    ph = build_phone(); ph.parent = mw['plate_pivot']; ph.location = (0, 0, 0.0065); ph.rotation_euler = (0, 0, 0.4)
    burnt = build_phone('Burnt', True); burnt.parent = mw['plate_pivot']; burnt.location = (0, 0, 0.0075); burnt.rotation_euler = (0, 0, 0.4)
    for o in [ph] + list(ph.children):
        o.hide_render = False; o.keyframe_insert('hide_render', frame=BOOM)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=BOOM + 1)
    for o in [burnt] + list(burnt.children):
        o.hide_render = True; o.keyframe_insert('hide_render', frame=BOOM)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=BOOM + 1)
    animate_microwave(mw, 227, 265)
    build_sparks(mw, ph)
    cx0, cx1, y0, y1, z0, z1 = mw['cav']
    smoke_volume('CavSmoke', ((cx0 + cx1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (cx1 - cx0 - 0.01, y1 - y0 - 0.01, z1 - z0 - 0.01),
                 mw['root'], [(BOOM, 0.0), (BOOM + 2, 1.5), (BOOM + 10, 5.0), (BOOM + 24, 12.0), (265, 16.0)], rise=0.08, scale=16.0)
    # shot 5: through the door window, slow push-in
    c = Vector((mx - 0.065, my - 0.02, mz + 0.06))
    key_cam(cam, 227, 265, [(227, (mx - 0.04, my - 0.62, mz + 0.30), c, 40), (265, (mx - 0.05, my - 0.48, mz + 0.25), c, 42)])


def group_D(W, cam, end=368):
    mx, my, mz = MW_LOC
    mw = W['mw']
    animate_microwave(mw, 266, end)
    cx0, cx1, y0, y1, z0, z1 = mw['cav']
    smoke_volume('CavSmoke', ((cx0 + cx1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (cx1 - cx0 - 0.01, y1 - y0 - 0.01, z1 - z0 - 0.01),
                 mw['root'], [(266, 90.0), (336, 60.0)], rise=0.05, scale=60.0)
    # a little smoke in the kitchen air around him (thin)
    smoke_volume('RoomHaze', (mx - 0.1, my - 0.55, 1.35), (1.3, 1.0, 0.9), None, [(266, 2.5), (336, 1.8)], rise=0.03, scale=6.0)
    # he stands in the aisle facing the camera (turned away from the microwave), holding the burnt phone
    arm, _, meshes = load_man(at=(mx - 0.05, my - 0.85, 0))
    seq = mocap.Sequence(30)
    seq.add('idle_still', start=1.0, end=1.0 + (end - 266) / 30)
    res = mocap.apply(arm, seq, start_frame=266, at=(mx - 0.05, my - 0.85), heading=0)
    # right hand raised in front of the chest, palm up and tilted toward his face (holding the phone)
    T = res.T
    def hold_target(f):
        P = mocap.target_fk(T, res.M, res.hips)
        i = f - res.frames[0]
        hp = Vector(P[i, T.map['Hips']]); fw = Vector(mocap._facing(T, P, i))
        side_ = Vector(P[i, T.map['RightUpLeg']] - P[i, T.map['LeftUpLeg']]).normalized()
        return hp + fw * 0.33 + side_ * 0.03 + Vector((0, 0, 0.50))
    res = ik_track(arm, res, 'Right', range(266, end + 1), hold_target, lambda f: 1.0,
                   dir_fn=lambda f: (0.35, -1.0, 0.25), roll=HOLD_ROLL)
    if COUGH:
        mocap.nod(arm, res, at_frame=COUGH, count=1, deg=12, cycle=0.30)   # the cough: a quick forward jerk
    head_tilt(arm, res, 30.0)                                              # looks down at the phone, sad
    fingers.clear_keys(arm)
    for s_ in 'LR':
        fingers.set_pose(arm, s_, 'relaxed', frame=266)
    fingers.set_pose(arm, 'R', 'cradle', frame=266)
    burnt = build_phone('Burnt', True)
    place_on_palm(arm, burnt, 'R', 280)
    smoke_volume('PhoneSmoke', (0, 0, 0.12), (0.12, 0.12, 0.25), burnt, [(266, 25.0), (336, 18.0)], rise=0.10, scale=55.0)
    fp = face_point(res, 10)
    rim('RimD', (mx - 0.3, my + 0.1, 2.0), (mx - 0.05, my - 0.85, 1.4), 90, (1.0, 0.78, 0.55))
    # slow push-in on his face, following it (the idle sways a little)
    T = res.T; P = mocap.target_fk(T, res.M, res.hips)
    faces = np.array([np.array(face_point(res, i)) for i in range(len(P))])
    faces = mocap.smooth(faces, 6.0)
    for f in range(266, 337):
        i = min(f - 266, len(faces) - 1); w = smooth01((f - 266) / 70)
        fc = Vector(faces[i])
        loc = Vector((fc.x + 0.10, my - 2.05 + 0.25 * w, 1.45 + 0.02 * w))
        aim(cam, loc, fc + Vector((0, 0, -0.16 + 0.06 * w)), 34 + 6 * w)
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam.data.keyframe_insert('lens', frame=f)
    look_down(arm, EYE_DOWN, 266)
    return arm, meshes, res, burnt


# ---------------------------------------------------------------- v2 new shots
E0, E1 = 132, 173          # v2 shot 3 "Idiot believe ad" (native v2 frames)
E_NOD = 138                # nods on "believe ad" (4.88-5.54 s)
F0, F1 = 323, 358          # v2 shot 8 "Dis is true story" = scene frames 323-358 of the shot-7 set-up


def group_E(W, cam):
    """shot 3: low side view at desk height, slide from the monitor's edge round to the front of his face;
    he nods slowly twice, believing the ad"""
    arm, meshes, res = seated_man(W, start_frame=E0 - 12, length_s=2.4)
    mocap.nod(arm, res, at_frame=E_NOD, count=2, deg=10, cycle=0.55)
    fingers.clear_keys(arm)
    for s_ in 'LR':
        fingers.set_pose(arm, s_, 'relaxed', frame=E0 - 12)
    rim('RimE', (DESK_X - 0.9, -2.6, 1.9), (DESK_X, -1.95, 1.1))
    T = res.T; P = mocap.target_fk(T, res.M, res.hips)
    faces = mocap.smooth(np.array([np.array(face_point(res, i)) for i in range(len(P))]), 8.0)
    fc0 = Vector(faces[E0 - res.frames[0]])
    R0, R1 = float(os.environ.get('E_R0', '1.10')), float(os.environ.get('E_R1', '0.62'))
    A0, A1 = float(os.environ.get('E_A0', '26')), float(os.environ.get('E_A1', '2'))
    ZC = float(os.environ.get('E_Z', '-0.12'))
    for f in range(E0, E1 + 1):
        w = ease_out((f - E0) / (E1 - E0))
        fc = Vector(faces[min(f - res.frames[0], len(faces) - 1)])
        a = math.radians(A0 + (A1 - A0) * w); r = R0 + (R1 - R0) * w
        loc = Vector((fc.x + r * math.sin(a), fc.y + r * math.cos(a), fc.z + ZC))
        aim(cam, loc, fc + Vector((0, 0, -0.03)), 28 + 14 * w)
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam.data.keyframe_insert('lens', frame=f)
    return arm, meshes, res


def group_F(W, cam):
    """shot 8: from close on his sad face, pull back and rise to a high angle on the whole kitchen:
    him holding the burnt phone, smoke drifting out of the open microwave"""
    mx, my, mz = MW_LOC
    out = group_D(W, cam)
    arm, meshes, res, burnt = out
    cam.animation_data_clear(); cam.data.animation_data_clear()
    mw = W['mw']
    D = MW['D']
    smoke_volume('DoorSmoke', (mx - 0.06, my - D / 2 - 0.14, mz + 0.34), (0.40, 0.30, 0.55), None,
                 [(F0, 90.0), (F1, 100.0)], rise=0.14, scale=6.0, color=(0.6, 0.6, 0.62))
    T = res.T; P = mocap.target_fk(T, res.M, res.hips)
    faces = mocap.smooth(np.array([np.array(face_point(res, i)) for i in range(len(P))]), 6.0)
    fc = Vector(faces[F0 - res.frames[0]])
    start = fc + Vector((-0.10, -0.60, 0.02))       # close on his sad face, about eye level
    mid = Vector((mx - 0.08, my - 1.75, 1.80))
    endp = Vector((mx - 0.10, my - 2.12, 2.15))    # above the island, clear of the pillar at x > 4.0
    chest = Vector((mx - 0.05, my - 0.85, 1.25))
    look_end = Vector((mx - 0.04, my - 0.55, 1.00))  # him + the smoking microwave behind him
    key_cam_path(cam, F0, F1, [tuple(start), tuple(mid), tuple(endp)],
                 [tuple(fc + Vector((0, 0, -0.04))), tuple(chest), tuple(look_end)],
                 [40, 28, 22], ease=lambda x: 0.25 * x + 0.75 * ease_out(x))
    return out


def build(group, res=(720, 1280), samples=32):
    W = build_world(res, samples)
    lights_common()
    cam = make_cam()
    out = {'A': group_A, 'B': group_B, 'C': group_C, 'D': group_D, 'E': group_E, 'F': group_F}[group](W, cam)
    sc = bpy.context.scene
    if group in GROUP:
        a, b = SHOTS[GROUP[group][0]][0], SHOTS[GROUP[group][-1]][1]
    else:
        a, b = {'E': (E0, E1), 'F': (F0, F1)}[group]
    sc.frame_start, sc.frame_end = a, b
    return W, cam, out


if __name__ == '__main__' and '--' in sys.argv:
    args = sys.argv[sys.argv.index('--') + 1:]
    g, f0, f1, wid, spp = args[0], int(args[1]), int(args[2]), int(args[3]), int(args[4])
    outdir = args[5] if len(args) > 5 else VID + '/build/frames'
    os.makedirs(outdir, exist_ok=True)
    W, cam, out = build(g, (wid, wid * 16 // 9), spp)
    bpy.ops.wm.save_as_mainfile(filepath=VID + f'/build/group_{g}.blend')
    sc = bpy.context.scene
    import time
    for f in range(f0, f1 + 1):
        t0 = time.time()
        sc.frame_set(f)
        sc.render.filepath = f'{outdir}/{f:04d}.png'
        bpy.ops.render.render(write_still=True)
        print(f'FRAME {f} {time.time() - t0:.1f}s', flush=True)
