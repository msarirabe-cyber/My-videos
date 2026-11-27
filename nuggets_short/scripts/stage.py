"""phone attachment, prop animation, cameras"""
import os as _os; REPO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import bpy, math, numpy as np, sys
sys.path.insert(0, REPO + '/nuggets_short/scripts')
import rig, scene
from rig import F, shot_frames, NF, SHOTS
from mathutils import Matrix, Vector
from mocap import target_fk

Z = scene.S.COUNTER_Z


def m4(R, t):
    M = Matrix.Identity(4)
    for i in range(3):
        for j in range(3): M[i][j] = R[i, j]
        M[i][3] = t[i]
    return M


def key_vis(ob, frames_visible):
    """frames_visible: boolean array over 1..NF -> keyed hide_render/hide_viewport (constant)"""
    prev = None
    for f in range(1, NF + 1):
        v = bool(frames_visible[f - 1])
        if v != prev:
            for o in [ob] + list(ob.children_recursive):
                o.hide_render = not v; o.keyframe_insert('hide_render', frame=f)
            prev = v


def attach(ob, arm, bone, Wdesired, frame):
    sc = bpy.context.scene; sc.frame_set(frame)
    ob.parent = arm; ob.parent_type = 'BONE'; ob.parent_bone = bone
    bpy.context.view_layer.update()
    ob.matrix_world = Wdesired
    bpy.context.view_layer.update()


def stage(o, a):
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, NF
    fr = np.arange(1, NF + 1)
    inshot = lambda *ss: np.any([(fr >= shot_frames(s)[0]) & (fr <= shot_frames(s)[1]) for s in ss], axis=0)
    # ---------------- phone in the RIGHT hand (pose A + carried), one fixed offset
    wres = a['woman']; T = wres.T
    c_r, R_r, Rh_r, wr_r, w_ear = a['ear']
    ph = o['phone']
    f0 = 1
    M, H = wres.M, wres.hips
    P = target_fk(T, M[f0 - 1:f0], H[f0 - 1:f0])[0]
    ihand = T.map['RightHand']
    Rh = M[f0 - 1, ihand]
    Rp = Rh @ Rh_r.T @ R_r
    cp = P[ihand] + Rh @ Rh_r.T @ (c_r - wr_r)
    arm = o['woman'][1]
    attach(ph, arm, T.bnames[ihand], m4(Rp, cp), f0)
    key_vis(ph, inshot(1, 2, 8, 9, 10, 11, 14))
    # ---------------- phone in the LEFT hand (pose B, shot 12)
    import props as PR
    phB = PR.phone(o['col']); phB.name = 'phoneB'
    c_b, R_b = a['phoneB']
    s12 = shot_frames(12)[0]
    attach(phB, arm, T.bnames[T.map['LeftHand']], m4(R_b, c_b), s12)
    key_vis(phB, inshot(12))
    # ---------------- cash slide (moves only while her flat palm is on it)
    cash = o['cash']
    xs = a['cash_x'][1]
    last = None
    for f in range(1, NF + 1):
        x = float(xs[f - 1])
        if last is None or abs(x - last) > 1e-5 or f in (shot_frames(4)[0],):
            cash.location.x = x; cash.keyframe_insert('location', index=0, frame=f); last = x
    # ---------------- cash drawer opens after the key press (towards the cashier)
    dr = o['drawer']; p = a['press']
    for f, x in ((1, 0.0), (p + 2, 0.0), (p + 11, 0.21)):
        dr.location.x = x; dr.keyframe_insert('location', index=0, frame=f)
    # ---------------- ticket: arrives under the officer's flat palm, then lies on the counter
    tk = o['ticket']; slap, hgt = a['slap']
    s15 = shot_frames(15)[0]
    z0 = Z + 0.0002
    for f in range(s15, slap + 1):
        tk.location.z = z0 + float(hgt[f - 1]); tk.keyframe_insert('location', index=2, frame=f)
    key_vis(tk, fr >= s15)
    # ---------------- glass door: left leaf open while the officer comes in (shot 14)
    lv = o['leaves'][0]
    s14a, s14b = shot_frames(14)
    for f, ang in ((1, 0), (s14a - 1, 0), (s14a, 70), (s14b, 40), (s14b + 1, 0)):
        lv.rotation_euler[2] = math.radians(-ang); lv.keyframe_insert('rotation_euler', index=2, frame=f)
    for fc in lv.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT' if k.co[0] in (s14a - 1, s14a, s14b + 1) else 'BEZIER'
    # ---------------- police car pulls up outside (shot 13), lights flashing from shot 13 on
    car, car_ms, _ = o['car']
    s13a, s13b = shot_frames(13)
    y_end = car.location.y
    for f in range(s13a, s13b + 1):
        u = (f - s13a) / (s13b - s13a); e = 1 - (1 - min(1, u * 1.15)) ** 3
        car.location.y = y_end - 7.0 * (1 - e); car.keyframe_insert('location', index=1, frame=f)
    col = o['col']
    for i, (cl, dy) in enumerate((((1, 0.05, 0.05), -0.35), ((0.05, 0.15, 1), 0.35))):
        L = bpy.data.lights.new(f'beacon{i}', 'POINT'); L.color = cl; L.shadow_soft_size = 0.1
        ob = bpy.data.objects.new(f'beacon{i}', L); col.objects.link(ob); ob.parent = car; ob.location = (0, dy, 1.75)
        for f in range(s13a, NF + 1, 4):
            on = ((f - s13a) // 4 + i) % 2 == 0
            L.energy = 150 if on else 0; L.keyframe_insert('energy', frame=f)
        for fc in L.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    # area lights not seen by the camera
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT': ob.visible_camera = False
    return dict(phone=ph, phoneB=phB)


# ======================================================== CAMERA
def bone(a, key, name, f):
    r = a[key]; T = r.T
    P = target_fk(T, r.M[f - 1:f], r.hips[f - 1:f])[0]
    return P[T.map[name]].copy()


def cam_shots(o, a):
    """returns list of (start_pos, end_pos, start_target, end_target, lens) per shot"""
    mid = lambda i: (shot_frames(i)[0] + shot_frames(i)[1]) // 2
    head = lambda key, i, dz=0.0: bone(a, key, 'Head', mid(i)) + [0, 0, 0.06 + dz]
    cB, RB = a['phoneB']
    tray = np.array([scene.WARMER_AT[0], scene.WARMER_AT[1], scene.S.BACK_Z + 0.10])
    car = np.array([-10.4, 1.0, 0.9])
    tk = np.array(o['ticket'].location)

    def sph(t, d, az, el):
        az, el = math.radians(az), math.radians(el)
        return t + d * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])

    S = []
    # 1 push-in 55% on her face + phone at the ear (front-right)
    t = head('woman', 1, -0.04) + [0, -0.03, 0]; S.append((sph(t, 1.2, -38, 5), sph(t, 0.54, -38, 3), t, t, 40))
    # 2 pull-back +70%: her at the counter, the cashier behind it
    t = (head('woman', 2) + head('cashier', 2)) / 2 - [0, 0, 0.3]; S.append((sph(t, 2.3, -110, 16), sph(t, 3.9, -110, 18), t, t, 26))
    # 3 push-in 55% to the EMPTY tray
    S.append((sph(tray, 2.4, -150, 30), sph(tray, 1.1, -150, 36), tray + [0, -0.1, 0.05], tray + [0, -0.1, 0.05], 32))
    # 4 orbit 43 deg around the cash under her flat hand
    t = np.array([scene.CASH_AT[0] - 0.02, scene.CASH_AT[1], Z + 0.10]); S.append((sph(t, 0.85, -55, 42), sph(t, 0.85, -98, 42), t, t, 32))
    # 5 push-in 55% over her right shoulder: cashier presses a key, drawer opens
    t = (head('cashier', 5, -0.25) + np.array(o['reg'].location)) / 2 + [0, 0, 0.1]
    S.append((sph(t, 2.1, -150, 18), sph(t, 0.95, -150, 20), t, t, 32))
    # 6 side slide 0.7 m, low angle: cashier turns and points at the tray
    p0 = np.array([1.75, -2.0, 1.32]); t0 = np.array([2.35, -0.35, 1.12])
    S.append((p0, p0 + [0.7, 0, 0], t0, t0 + [0.2, 0, -0.02], 18))
    # 7 orbit 43 (other way): his head shake "no"
    t = head('cashier', 7, -0.1); S.append((sph(t, 1.35, 205, 8), sph(t, 1.35, 162, 8), t, t, 40))
    # 8 push-in 55%: she gets mad, the phone comes up
    t = head('woman', 8, -0.12); S.append((sph(t, 1.7, -30, 4), sph(t, 0.77, -30, 2), t, t, 38))
    # 9 crane down 0.5 m + 30% closer: ends low on the cashier side, looking up at her yelling
    t = head('woman', 9, -0.05); p0 = sph(t, 1.45, -22, 14); p1 = t + (p0 - t) * 0.7; p1[2] = p0[2] - 0.5
    S.append((p0, p1, t, t, 32))
    # 10 pull-back +70%: wide - she points at the tray, customers turn
    t = np.array([-0.8, 0.6, 1.2]); S.append((sph(t, 2.3, -30, 18), sph(t, 3.9, -30, 20), t, t, 24))
    # 11 orbit 43: side - she takes the phone from her ear
    t = head('woman', 11, -0.12); S.append((sph(t, 1.05, -100, 8), sph(t, 1.05, -57, 8), t, t, 40))
    # 12 push-in 55% macro: finger taps the green icon
    t = cB.copy(); S.append((sph(t, 0.5, -90, 58), sph(t, 0.23, -90, 60), t, t, 45))
    # 13 side slide 0.7 m out of the window: police car pulls up
    p0 = np.array([-6.35, -1.0, 1.85]); S.append((p0, p0 + [0, 0.7, 0], car + [0, -0.6, 0], car + [0, 0.1, 0], 30))
    # 14 pull-back +70% in front of the officer as he walks in
    f0, f1 = shot_frames(14)
    h0 = bone(a, 'officer', 'Hips', f0 + 1); h1 = bone(a, 'officer', 'Hips', f1 - 1)
    d = h1 - h0; d[2] = 0; d /= np.linalg.norm(d)
    t0 = h0 + [0, 0, 0.45]; t1 = h1 + [0, 0, 0.45]
    S.append((t0 + d * 1.5 + [0, 0, 0.2], t1 + d * 2.55 + [0, 0, 0.25], t0, t1, 28))
    # 15 orbit 43: the ticket slapped down in front of her (both faces)
    t = tk + [-0.12, -0.15, 0.32]; S.append((sph(t, 1.35, -20, 28), sph(t, 1.35, 23, 28), t, t, 30))
    # 16 crane up 1.4 m + back 40%: high angle, she stares at the ticket, officer leaves
    t = tk + [-0.15, 0.0, 0.15]; p0 = sph(t, 1.3, -25, 32); p1 = t + (p0 - t) * 1.4 + [0, 0, 1.4]
    p1[2] = min(p1[2], 3.05)
    S.append((p0, p1, t, t, 38))
    return S


def make_camera(o, a):
    sc = bpy.context.scene
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_width = 36; cam.data.clip_start = 0.02
    shots = cam_shots(o, a)
    for i, (p0, p1, t0, t1, lens) in enumerate(shots, start=1):
        f0, f1 = shot_frames(i)
        f1 = f1 - 1 if i < len(shots) else NF
        for f in range(f0, f1 + 1):
            u = (f - f0) / max(f1 - f0, 1)
            e = 1 - (1 - u) ** 3                  # ease-out cubic
            p = p0 + (p1 - p0) * e; t = t0 + (t1 - t0) * e
            cam.location = Vector(p); cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
            cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
            cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
    for ad in (cam.animation_data, cam.data.animation_data):
        for fc in ad.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    return cam


def aim_head_at_camera(o, a, key, shots, max_yaw=70, max_pitch=25):
    """turn the character's head (neck+head) toward the camera in the given shots"""
    import mocap
    sc = bpy.context.scene; cam = sc.camera
    r = a[key]; T = r.T; M = r.M; H = r.hips
    cp = np.zeros((NF, 3))
    for f in range(1, NF + 1):
        sc.frame_set(f); cp[f - 1] = np.array(cam.matrix_world.translation)
    P = target_fk(T, M, H)
    ih = T.map['Head']
    right = T.head('RightArm') - T.head('LeftArm'); right[2] = 0; right /= np.linalg.norm(right)
    fwd0 = np.cross([0, 0, 1.0], right)
    hf = np.einsum('fij,j->fi', M[:, ih] @ T.R[ih].T, fwd0)
    d = cp - (P[:, ih] + [0, 0, 0.08])
    yaw_c = np.degrees(np.arctan2(hf[:, 0], hf[:, 1]) - np.arctan2(d[:, 0], d[:, 1]))
    yaw_c = (yaw_c + 180) % 360 - 180
    yaw = yaw_c
    el = lambda v: np.degrees(np.arctan2(v[:, 2], np.linalg.norm(v[:, :2], axis=1)))
    pitch = -(el(d) - el(hf))
    fr = np.arange(1, NF + 1)
    w = np.zeros(NF)
    for s in shots:
        f0, f1 = shot_frames(s); w[(fr >= f0) & (fr <= f1)] = 1
    # smooth within shots (no motion across cuts matters)
    yaw = np.clip(yaw, -max_yaw, max_yaw) * w; pitch = np.clip(pitch, -max_pitch, max_pitch) * w
    for s_ in range(1, len(SHOTS) + 1):          # smooth inside each shot only (the camera jumps at cuts)
        a0, a1 = shot_frames(s_); a1 = a1 - 1 if s_ < len(SHOTS) else NF
        yaw[a0 - 1:a1] = mocap.smooth(yaw[a0 - 1:a1], 2.0); pitch[a0 - 1:a1] = mocap.smooth(pitch[a0 - 1:a1], 2.0)
    r.M = rig.head_layer(T, M, H, yaw, pitch)
    rig.write(r)
