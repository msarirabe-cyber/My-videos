"""all character animation for the nuggets short"""
import os as _os; REPO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import bpy, math, numpy as np, sys
sys.path.insert(0, REPO + '/nuggets_short/scripts'); sys.path.insert(0, REPO + '/mocap')
import mocap, rig, scene
from rig import F, shot_frames, ramp, NF, FPS
from mocap import target_fk, rot_axis, slerp_mats
from mathutils import Matrix, Vector

Z = scene.S.COUNTER_Z


def rest_head_points(T, body):
    """woman's head vertices (rest, world) and head-frame helpers"""
    gi = {g.index: g.name for g in body.vertex_groups}
    mw = np.array(body.matrix_world)
    pts = []
    for v in body.data.vertices:
        if v.groups:
            g = max(v.groups, key=lambda g: g.weight)
            if gi.get(g.group, '').endswith('Head') and g.weight > 0.5:
                pts.append(mw[:3, :3] @ np.array(v.co) + mw[:3, 3])
    return np.array(pts)


def to_head(T, M, hips, f, p_rest):
    """rest-world point -> world point at frame index f (follows the head bone)"""
    ih = T.map['Head']
    P = target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
    return P[ih] + M[f, ih] @ T.R[ih].T @ (p_rest - T.H[ih])


def phone_ear_rest(T, hv):
    """phone pose at the right ear in REST world coords (pose A of PROMPT.md)"""
    right = T.head('RightArm') - T.head('LeftArm'); right[2] = 0; right /= np.linalg.norm(right)
    up = np.array([0, 0, 1.0]); fwd = np.cross(up, right)
    hc = T.head('Head')
    zs = hv[:, 2]; zmin, zmax = zs.min(), zs.max()
    ear_z = hc[2] + 0.055
    band = hv[np.abs(hv[:, 2] - ear_z) < 0.015]
    sidept = band[np.argmax(band @ right)]
    ear = hc + up * (ear_z - hc[2]) + right * ((sidept - hc) @ right) + fwd * ((sidept - hc) @ fwd)
    mz = ear_z - 0.075
    band2 = hv[np.abs(hv[:, 2] - mz) < 0.012]
    front = band2[np.argmax(band2 @ fwd)]
    mouth = front - fwd * 0.012 + right * 0.03
    mouth[2] = mz
    a = ear - mouth; a /= np.linalg.norm(a)
    top = ear + a * 0.035
    c = top - a * 0.075
    zp = -(right - a * (right @ a)); zp /= np.linalg.norm(zp)          # screen normal: towards the head
    xp = np.cross(a, zp)
    R = np.stack([xp, a, zp], 1)
    # slide the phone towards the cheek until the screen is 1.5 mm off the skin (in its footprint)
    def gap(c):
        d = hv - c
        lx, ly, lz = d @ xp, d @ a, d @ zp
        m = (np.abs(lx) < 0.036) & (np.abs(ly) < 0.075)
        return (lz[m] - 0.004).min() if m.any() else 0.05
    for _ in range(30):
        g = gap(c); c = c + zp * (g - 0.0015)
        if abs(g - 0.0015) < 2e-4: break
    return c, R, dict(right=right, fwd=fwd, a=a, zp=zp)


def grip_from_phone(T, side, c, R, theta_deg=40.0, palm_off=None):
    """hand rotation + wrist position that hold a phone (centre c, rot R: cols x, y=top, z=screen)
    with the palm on the phone's back. Fingers lie diagonally across the back."""
    a, zp = R[:, 1], R[:, 2]
    palm = zp.copy()                                   # palm faces the same way as the screen (behind the phone)
    th = math.radians(theta_deg)
    f = rot_axis(palm, th) @ a if side == 'Right' else rot_axis(palm, -th) @ a
    Rh = rig.hand_rot_from(T, side, f, palm)
    L = rig.hand_len(T, side)
    fr = Rh @ T.R[T.map[side + 'Hand']].T              # rest->now
    f0, s0, p0 = rig.hand_basis_rest(T, side)
    fw, pw = fr @ f0, fr @ p0
    wrist = c - fw * (0.62 * L) - pw * ((palm_off if palm_off is not None else 0.2 * L) + 0.004)
    return Rh, wrist


EAR_CURL = {'Index': (25, 35, 25), 'Middle': (25, 35, 25), 'Ring': (30, 38, 25), 'Pinky': (50, 45, 30), 'Thumb': (5, 10, 8)}
HOLD_CURL = {'Index': (35, 40, 25), 'Middle': (38, 40, 25), 'Ring': (40, 40, 25), 'Pinky': (45, 45, 30), 'Thumb': (10, 15, 10)}
FLAT = {'Index': (2, 2, 2), 'Middle': (2, 2, 2), 'Ring': (2, 2, 2), 'Pinky': (2, 2, 2), 'Thumb': (0, 0, 0)}
POINT = {'Index': (2, 2, 2), 'Middle': (75, 90, 60), 'Ring': (80, 90, 60), 'Pinky': (85, 90, 60), 'Thumb': (20, 30, 20)}


def flat_palm(T, M, hips, side, contact, fwd, w, inward=15):
    """palm flat ON the counter at contact[F,3] (palm down, fingers straight together)"""
    right = np.cross(fwd, [0, 0, 1.0])
    sgn = -1 if side == 'Right' else 1
    f = rot_axis([0, 0, 1.0], math.radians(sgn * -inward)) @ fwd
    Rh = rig.hand_rot_from(T, side, f, np.array([0, 0, -1.0]))
    fr = Rh @ T.R[T.map[side + 'Hand']].T
    f0, s0, p0 = rig.hand_basis_rest(T, side)
    L = rig.hand_len(T, side)
    wrist = contact - (fr @ f0)[None] * (0.45 * L) + np.array([0, 0, 0.19 * L + 0.004])
    M = rig.reach(T, M, hips, side, wrist, w)
    M = rig.rot_hand(T, M, side, Rh, w)
    M = rig.set_fingers(T, M, side, FLAT, w)
    return M


def animate(o):
    out = {}
    sc = bpy.context.scene
    # ======================================================== WOMAN
    root, arm, meshes = o['woman']
    W = scene.WOMAN
    segs = [((1, 3), 'idle_still', 0.5, 0.9), (4, 'idle_still', 4.0, 0.9), ((5, 7), 'idle_still', 2.0, 0.9),
            (8, 'phone_answer', 0.25, 1.0), (9, 'argue', 4.3, 1.0), (10, 'argue', 5.65, 1.0),
            (11, 'look_at_device', 1.0, 1.2), (12, 'look_at_device', 2.2, 1.0), ((13, 16), 'idle_still', 1.0, 0.9)]
    res = rig.timeline(arm, segs, at=W, heading=90, anchors={**{s: W for s in range(1, 17)}, 4: (W[0] + 0.06, W[1])})
    T = res.T; M = res.M; H = res.hips
    body = meshes[0]
    hv = rest_head_points(T, body)
    c_r, R_r, ax = phone_ear_rest(T, hv)
    Rh_r, wr_r = grip_from_phone(T, 'Right', c_r, R_r)
    ih = T.map['Head']
    # per-frame ear target (follows the head)
    P = target_fk(T, M, H)
    Rhead = M[:, ih] @ T.R[ih].T
    wrist_ear = P[:, ih] + np.einsum('fij,j->fi', Rhead, wr_r - T.H[ih])
    hand_ear = Rhead @ Rh_r
    # weight: phone at the ear
    s8a, s8b = shot_frames(8)
    w_ear = np.zeros(NF)
    w_ear[:shot_frames(2)[1]] = 1                                   # shots 1-2
    w_ear += ramp(F(12.0), F(12.4)) * (np.arange(1, NF + 1) >= s8a) * (np.arange(1, NF + 1) <= shot_frames(10)[1])
    s11a, s11b = shot_frames(11)
    fr = np.arange(1, NF + 1)
    w_ear[(fr >= s11a) & (fr <= s11b)] = 1 - ramp(F(15.75), F(16.05))[(fr >= s11a) & (fr <= s11b)]
    w_ear[(fr >= shot_frames(14)[0]) & (fr <= shot_frames(14)[1])] = 1          # still on the phone when he walks in
    w_ear = np.clip(w_ear, 0, 1)
    # head tilts 7 deg toward the phone while it's at the ear
    M = rig.head_layer(T, M, H, np.zeros(NF), np.zeros(NF))
    side_tilt = 7 * w_ear
    P = target_fk(T, M, H)
    fwdv = P[:, T.map['Head']] - P[:, T.map['Neck']]
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        b = T.map[bone]
        # roll about the facing axis (ear toward the right shoulder)
        facing = np.array([1.0, 0, 0])     # she faces +X
        Rr = rot_axis(np.repeat(facing[None], NF, 0), np.radians(side_tilt * share))
        for j in [b] + rig.descendants(T, b):
            M[:, j] = Rr @ M[:, j]
    P = target_fk(T, M, H)
    Rhead = M[:, ih] @ T.R[ih].T
    wrist_ear = P[:, ih] + np.einsum('fij,j->fi', Rhead, wr_r - T.H[ih])
    hand_ear = Rhead @ Rh_r
    # the hand swings up from the side (outward arc), never across the face
    Pn = target_fk(T, M, H)
    rgt = Pn[:, T.map['RightUpLeg']] - Pn[:, T.map['LeftUpLeg']]; rgt[:, 2] = 0; rgt /= np.linalg.norm(rgt, axis=1, keepdims=True)
    arc = np.sin(np.pi * np.clip(w_ear, 0, 1)) * (w_ear < 0.999)
    wrist_ear = wrist_ear + rgt * (0.16 * arc)[:, None] - np.array([0, 0, 0.05]) * arc[:, None]
    M = rig.reach(T, M, H, 'Right', wrist_ear, w_ear)
    M = rig.rot_hand(T, M, 'Right', hand_ear, w_ear)
    M = rig.set_fingers(T, M, 'Right', EAR_CURL, np.maximum(w_ear, (fr >= s8a) & (fr <= s11b)))
    # --- shot 4: flat right palm slides the cash; left palm rests on the counter
    s4a, s4b = shot_frames(4)
    fwd = np.array([1.0, 0, 0])
    t_on, t_s0, t_s1, t_off = F(4.95), F(5.25), F(5.75), F(6.0)
    lean4 = 14 * ramp(t_on - 10, t_on, t_off, t_off + 8) * (fr >= s4a) * (fr <= s4b)
    M = rig.spine_bend(T, M, H, lean4)
    cx = np.interp(fr, [t_s0, t_s1], [scene.CASH_AT[0] - 0.10, scene.CASH_AT[0] - 0.02])
    contact = np.stack([cx, np.full(NF, scene.CASH_AT[1]), np.full(NF, Z + 0.0012)], 1)
    w4 = ramp(t_on - 8, t_on, t_off, t_off + 6) * (fr >= s4a) * (fr <= s4b)
    M = flat_palm(T, M, H, 'Right', contact, fwd, w4)
    Pc = target_fk(T, M, H); L_ = rig.hand_len(T, 'Right')
    out['cash_err'] = float(np.max(np.linalg.norm(Pc[t_on - 1:t_off - 1, T.map['RightHand']] - (contact[t_on - 1:t_off - 1] + np.array([0, 0, 0.19 * L_ + 0.004])), axis=1)))
    wl = ramp(t_on - 6, t_on + 2, t_off, t_off + 8) * (fr >= s4a) * (fr <= s4b)
    M = flat_palm(T, M, H, 'Left', np.tile([0.24, 0.22, Z + 0.0012], (NF, 1)), fwd, wl)
    out['cash_x'] = (fr, np.where(fr < t_s0, scene.CASH_AT[0] - 0.10, np.where(fr > t_s1, scene.CASH_AT[0] - 0.02, cx)))
    # --- shots 14-16: both palms flat on the counter beside the ticket (14: left only, phone at ear)
    s14a = shot_frames(14)[0]; s15a = shot_frames(15)[0]
    wl2 = (fr >= s14a).astype(float); wr2 = (fr >= s15a).astype(float)
    M = flat_palm(T, M, H, 'Left', np.tile([0.21, 0.165, Z + 0.0012], (NF, 1)), fwd, wl2)
    M = flat_palm(T, M, H, 'Right', np.tile([0.21, -0.165, Z + 0.0012], (NF, 1)), fwd, wr2)
    # shot 9: leans into the phone while yelling
    s9a, s9b = shot_frames(9)
    M = rig.spine_bend(T, M, H, 12 * rig.ease((fr - s9a) / 6) * (fr >= s9a) * (fr <= s9b))
    # looks down at the ticket in 15-16
    pitch = np.where(fr >= s15a, 22 * rig.ease((fr - s15a - 8) / 10), 0)
    M = rig.head_layer(T, M, H, np.zeros(NF), pitch)
    # --- shot 10: left arm points at the tray (comes from the argue clip's forward arm) - keep the clip
    # --- shot 12 (pose B): phone in the LEFT hand at chest, right index taps the green icon
    s12a, s12b = shot_frames(12)
    w12 = ((fr >= s12a) & (fr <= s12b)).astype(float)
    k = s12a - 1
    right_v, fwd_v, up_v, Pk = rig.body_axes(T, M, H, k)
    chest = Pk[T.map['Spine2']]
    c_b = chest + fwd_v * 0.28 - up_v * 0.06
    tilt = math.radians(35)
    n_b = up_v * math.cos(tilt) - fwd_v * math.sin(tilt)
    a_b = fwd_v * math.cos(tilt) + up_v * math.sin(tilt)
    x_b = np.cross(a_b, n_b)
    R_b = np.stack([x_b, a_b, n_b], 1)
    # left hand under the phone: fingers across the back (towards her right), palm up under it
    f_l = right_v - n_b * (right_v @ n_b); f_l /= np.linalg.norm(f_l)
    Rh_l = rig.hand_rot_from(T, 'Left', f_l, n_b)
    frl = Rh_l @ T.R[T.map['LeftHand']].T
    f0l, s0l, p0l = rig.hand_basis_rest(T, 'Left'); Ll = rig.hand_len(T, 'Left')
    wr_l = c_b - (frl @ f0l) * (0.55 * Ll) - (frl @ p0l) * (0.2 * Ll + 0.004)
    M = rig.reach(T, M, H, 'Left', np.tile(wr_l, (NF, 1)), w12)
    M = rig.rot_hand(T, M, 'Left', Rh_l, w12)
    M = rig.set_fingers(T, M, 'Left', HOLD_CURL, w12)
    icon = c_b + R_b @ np.array([0.0, -0.040, 0.0041])
    tap = F(16.75)
    hover = np.interp(fr, [s12a, tap - 6, tap, tap + 5, s12b], [0.05, 0.03, 0.0, 0.03, 0.04])
    f_r = -n_b * 0.85 + a_b * 0.3 - right_v * 0.15; f_r /= np.linalg.norm(f_r)
    p_r = -right_v - f_r * (-right_v @ f_r)
    Rh_rp = rig.hand_rot_from(T, 'Right', f_r, p_r)
    frr = Rh_rp @ T.R[T.map['RightHand']].T
    # index tip offset from wrist in the pointing pose (straight index)
    tip_rest = T.H[T.j('RightHandIndex4')] - T.H[T.map['RightHand']]
    tip_off = frr @ tip_rest
    tip_t = icon[None] + n_b[None] * (0.0065 + hover[:, None])
    M = rig.reach(T, M, H, 'Right', tip_t - tip_off[None], w12)
    M = rig.rot_hand(T, M, 'Right', Rh_rp, w12)
    M = rig.set_fingers(T, M, 'Right', POINT, w12)
    out['phoneB'] = (c_b, R_b)
    pitch12 = 28 * w12
    M = rig.head_layer(T, M, H, np.zeros(NF), pitch12)
    res.M, res.hips = M, H
    rig.write(res)
    out['woman'] = res
    out['ear'] = (c_r, R_r, Rh_r, wr_r, w_ear)
    # ======================================================== CASHIER
    root, carm, cmeshes = o['cashier']
    CA = scene.CASHIER
    segs = [((1, 4), 'idle_still', 0.3, 0.9), (5, 'idle_still', 5.0, 0.9), (6, 'point', 1.0, 1.0, 140),
            (7, 'shrug_2', 0.2, 1.0, -140), ((8, 16), 'idle_still', 1.5, 0.75)]
    cres = rig.timeline(carm, segs, at=CA, heading=-90, anchors={**{s: CA for s in range(1, 13)}, **{s: (1.75, 1.15) for s in range(13, 17)}})
    T = cres.T; M = cres.M; H = cres.hips
    # shot 5: looks down at the cash, presses a register key with one finger
    s5a, s5b = shot_frames(5)
    press = F(6.7)
    w5 = ramp(press - 10, press - 2, press + 6, press + 14) * (fr >= s5a) * (fr <= s5b)
    key = o['keys'][7]
    kp = np.array(key.matrix_world.translation) + np.array([0, 0, 0.006])
    right_v, fwd_v, up_v, Pk = rig.body_axes(T, M, H, s5a - 1)
    f_c = fwd_v * 0.55 - up_v * 0.8 + right_v * 0.1; f_c /= np.linalg.norm(f_c)
    p_c = -right_v
    Rc = rig.hand_rot_from(T, 'Right', f_c, p_c)
    tip_off = (Rc @ T.R[T.map['RightHand']].T) @ (T.H[T.j('RightHandIndex4')] - T.H[T.map['RightHand']])
    dip = np.interp(fr, [press - 6, press, press + 4], [0.03, 0.0, 0.025])
    tgt = kp[None] + np.array([0, 0, 0.004]) + np.stack([np.zeros(NF), np.zeros(NF), dip], 1) - tip_off[None]
    M = rig.reach(T, M, H, 'Right', tgt, w5)
    M = rig.rot_hand(T, M, 'Right', Rc, w5)
    M = rig.set_fingers(T, M, 'Right', POINT, w5)
    pitch = np.where((fr >= s5a) & (fr <= s5b), 24 * rig.ease((fr - s5a) / 8), 0)
    # shot 7: head shake "no"
    s7a, s7b = shot_frames(7)
    tt = (fr - F(9.35)) / FPS
    yaw = np.where((tt > 0) & (tt < 1.2), 14 * np.sin(tt * 2 * math.pi * 2.0) * np.sin(np.clip(tt / 1.2, 0, 1) * math.pi), 0)
    # shot 6: looks at the tray he points at (head follows the arm)
    M = rig.head_layer(T, M, H, yaw, pitch)
    # shot 6: right arm points straight at the EMPTY tray (index finger out)
    s6a, s6b = shot_frames(6)
    w6 = ramp(F(7.62), F(7.95)) * (fr >= s6a) * (fr <= s6b)
    P = target_fk(T, M, H)
    tray = np.array([scene.WARMER_AT[0], scene.WARMER_AT[1], scene.S.BACK_Z + 0.12])
    sh = P[:, T.map['RightArm']]
    dvec = tray[None] - sh; dvec /= np.linalg.norm(dvec, axis=1, keepdims=True)
    armlen = np.linalg.norm(T.head('RightForeArm') - T.head('RightArm')) + np.linalg.norm(T.head('RightHand') - T.head('RightForeArm'))
    M = rig.reach(T, M, H, 'Right', sh + dvec * armlen * 0.93, w6)
    k6 = (s6a + s6b) // 2 - 1
    Rp = rig.hand_rot_from(T, 'Right', dvec[k6], np.array([0, 0, -1.0]))
    M = rig.rot_hand(T, M, 'Right', Rp, w6)
    M = rig.set_fingers(T, M, 'Right', POINT, w6)
    # he looks at the tray he points at
    P = target_fk(T, M, H); ih = T.map['Head']
    right = T.head('RightArm') - T.head('LeftArm'); right[2] = 0; right /= np.linalg.norm(right); fwd0 = np.cross([0, 0, 1.0], right)
    hf = np.einsum('fij,j->fi', M[:, ih] @ T.R[ih].T, fwd0); dd = tray[None] - P[:, ih]
    yw = (np.degrees(np.arctan2(hf[:, 0], hf[:, 1]) - np.arctan2(dd[:, 0], dd[:, 1])) + 180) % 360 - 180
    el = lambda v: np.degrees(np.arctan2(v[:, 2], np.linalg.norm(v[:, :2], axis=1)))
    pt = -(el(dd) - el(hf))
    M = rig.head_layer(T, M, H, np.clip(yw, -60, 60) * w6, np.clip(pt, -25, 30) * w6)
    cres.M = M; rig.write(cres)
    out['cashier'] = cres
    out['press'] = press
    # ======================================================== OFFICER
    root, oarm, ometa = o['officer']
    D = scene.DOOR_IN
    stand = (-0.08, -0.6)
    ang = math.degrees(math.atan2(stand[0] - D[0], -(stand[1] - D[1])))
    segs = [((1, 13), 'idle_still', 0.5, 0.9), (14, 'walk', 1.2, 1.0), (15, 'buy_handover', 1.0, 1.0, 90 - ang),
            (16, 'walk', 1.0, 1.0, 165)]
    ores = rig.timeline(oarm, segs, at=D, heading=ang,
                        anchors={**{s: (D[0], D[1] + 1.5) for s in range(1, 14)}, 14: (D[0], D[1] - 0.25), 15: stand, 16: (stand[0] - 0.1, stand[1] - 0.1)})
    T = ores.T; M = ores.M; H = ores.hips
    out['officer_heading'] = ang
    # shot 15: left palm slaps the ticket FLAT onto the counter (ticket under the palm, never gripped)
    s15a, s15b = shot_frames(15)
    slap, lift0, lift1 = F(19.22), F(19.75), F(20.05)
    tk = o['ticket']; tkp = np.array(tk.location)
    hgt = np.interp(fr, [s15a, slap - 5, slap, lift0, lift1], [0.16, 0.12, 0.0, 0.0, 0.14])
    contact = np.tile(tkp + np.array([0.0, -0.01, 0.0005]), (NF, 1)); contact[:, 2] += hgt
    w15 = ((fr >= s15a) & (fr <= s15b)).astype(float) * (1 - rig.ease((fr - lift1) / 6))
    M = flat_palm(T, M, H, 'Left', contact, np.array([1.0, 0, 0]), w15, inward=25)
    out['slap'] = (slap, hgt)
    ores.M = M; rig.write(ores)
    out['officer'] = ores
    # ======================================================== CUSTOMERS
    for key_, at, hd in (('cust1', scene.CUST1, 90), ('cust2', scene.CUST2, 60)):
        root, a_, m_ = o[key_]
        r = rig.timeline(a_, [((1, 16), 'idle_still', 0.2 if key_ == 'cust1' else 3.0, 0.8)], at=at, heading=hd,
                         anchors={s: at for s in range(1, 17)})
        # shot 10: they turn to look at her a beat (0.2 s) after she points
        look = rig.ramp(F(14.55), F(14.55) + 10)
        yaw_tot = -88 if key_ == 'cust1' else 66
        r.M = rig.spine_twist(r.T, r.M, r.hips, yaw_tot * 0.25 * look)
        r.M = rig.head_layer(r.T, r.M, r.hips, yaw_tot * 0.75 * look, np.zeros(NF))
        rig.write(r)
        out[key_] = r
    return out
