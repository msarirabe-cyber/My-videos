"""Landlady animation: relaxed natural walk (hip sway, counter-rotating shoulders, loose arm swing, head motion),
telegram held in a lateral pinch in the left hand, right hand closing round the doorknob, yank back, step back."""
import bpy, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from chars import gait, finger_curl, remap, nz, Rx, Ry, Rz, reach, stand_pose
from keith_crowd import _hand_wup
from keith_chars import snap_h
from reeser_chars import arms_out


def _ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def body_pose(L, phi, w_wk, t, look=(0.0, 0.0)):
    """canonical pose (facing -Y) with the natural-walk extras; w_wk = 0 gives a relaxed idle stance that still breathes"""
    dirs, rots, drop = gait(phi, w_wk, 0.0, 0.0, L.legs)
    pose = dict(dirs=dirs, rots=rots, local={}, loc=Vector((0, 0, 0)))
    if w_wk < 0.05:
        st = stand_pose(); pose['dirs'].update(st['dirs'])
    arms_out(pose, 0.3)
    # pelvis: yaw twist + side drop over the stance leg; chest counter-rotates; head stays level, slight nod with the steps
    sway = math.sin(phi) * w_wk
    br = 0.012 * math.sin(t * 2 * math.pi / 4.2)                       # breathing
    rots['hips'] = Rz(-math.radians(7) * sway) @ Ry(math.radians(3.5) * math.cos(phi) * w_wk)
    rots['spine'] = Rx(math.radians(3) * w_wk + br) @ Ry(-math.radians(2) * math.cos(phi) * w_wk)
    rots['chest'] = Rz(math.radians(9) * sway) @ Rx(br * 0.6)
    rots['neck'] = Rz(-math.radians(4) * sway + look[0] * 0.4) @ Rx(-math.radians(2) * w_wk)
    rots['head'] = Rz(look[0] * 0.6) @ Rx(look[1] + math.radians(1.5) * math.sin(2 * phi) * w_wk)
    # looser arm swing: more amplitude, elbow follows through
    for sd, sx in (('L', 1), ('R', -1)):
        ph = phi if sx == 1 else phi + math.pi
        a = -math.radians(16) * math.sin(ph + 0.25) * w_wk                       # swing opposite to the same-side leg
        el = math.radians(7) + math.radians(12) * max(0.0, -math.sin(ph + 0.6)) * w_wk          # nearly straight arm, elbow follows through
        pose['dirs'][f'upper_arm.{sd}'] = nz((sx * 0.5, math.sin(a), -math.cos(a)))                # clear of the full skirt
        pose['dirs'][f'forearm.{sd}'] = nz((sx * 0.3, math.sin(a) - math.sin(el), -math.cos(a + el)))
        pose['dirs'].pop(f'hand.{sd}', None)
        pose['local'].update(finger_curl(sd, 0.16 + 0.06 * math.sin(ph), 0.2))       # relaxed, nearly straight fingers
    return pose, drop


TELE = dict(cf=0.3, c1=0.6, tx=0.4, ty=0.8, tz=0.2, lift=0.024)


def hold_telegram_left(L, pose, yaw, t, near=0.0):
    """left hand palm-up in front of the waist; the telegram lies across the fingers, thumb pressing on top (letter hold)"""
    m = L.map; P = L.P
    fwd = Rz(yaw) @ Vector((0, -1, 0)); lat = Rz(yaw) @ Vector((1, 0, 0)); up = Vector((0, 0, 1))
    ua, fa, hd = m['upper_arm.L'], m['forearm.L'], m['hand.L']
    P.apply(pose); S = P.bone_world_head(ua); A = L.armlen
    bob = 0.012 * math.sin(t * 2 * math.pi * 1.05)
    W = S + fwd * ((0.46 - 0.4 * near) * A) + lat * ((0.12 + 0.26 * near) * A) - up * ((0.6 - 0.04 * near) * A - bob)        # at the door: letter held by her left hip
    hand_dir = (fwd * (0.92 - 0.45 * near) - lat * (0.3 + 0.35 * near) + up * 0.04).normalized()      # at the door the hand turns in, fingers off the door
    reach(P, pose, 'L', W, lat * 0.35 - up * 0.9 - fwd * 0.15, hand_dir, names=(ua, fa, hd), max_bend=55)       # elbow down by her side
    pose.setdefault('wup', {})[hd] = _hand_wup(P, hd, pose['wdirs'][hd], (up + lat * 0.25).normalized())             # palm up (slightly outward to cancel the forearm roll)
    loc = {}
    for fi, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        for j in (1, 2, 3): loc[f'{f}{j}.L'] = (-(TELE['cf'] + 0.06 * fi) * (TELE['c1'] if j == 1 else 1.0), 0, (fi - 1.5) * 0.04 * (j == 1))
    for j in (1, 2, 3): loc[f'thumb{j}.L'] = (TELE['tx'] * (1 if j == 1 else 0.5), TELE['ty'] * (j == 1), TELE['tz'] * (1 if j == 1 else 0.5))
    pose['local'].update(remap(dict(dirs={}, rots={}, local=loc), m)['local'])


def place_telegram(L, env_obj, frame):
    """envelope lies on the finger pads (palm-up hand), long side across the hand, thumb on top"""
    bpy.context.view_layer.update()
    arm, m = L.arm, L.map; pb = lambda n: arm.pose.bones[m[n]]; W_ = arm.matrix_world
    H = W_ @ pb('hand.L').head; K = W_ @ pb('middle1.L').head
    i2 = W_ @ pb('index2.L').head; p2 = W_ @ pb('pinky2.L').head; m2 = W_ @ pb('middle2.L').head
    hb = pb('hand.L'); mw3 = W_.to_3x3().normalized()
    Rh = (mw3 @ hb.matrix.to_3x3()) @ (mw3 @ hb.bone.matrix_local.to_3x3()).inverted()
    hdir = (K - H).normalized(); palm = Rh @ Vector((0, 0, TELE.get('psign', -1))); palm = (palm - hdir * palm.dot(hdir)).normalized()
    nrm = palm                                                    # envelope parallel to the palm, on the palm side
    c = (i2 + p2) / 2 * 0.5 + m2 * 0.5 + nrm * TELE['lift']
    across = (i2 - p2); across = (across - nrm * across.dot(nrm)).normalized()
    X = across; Y = nrm.cross(X).normalized(); Zv = X.cross(Y)
    M = Matrix((X, Y, Zv)).transposed().to_4x4(); M.translation = c + X * 0.035 + Y * 0.0
    env_obj.matrix_world = M
    env_obj.keyframe_insert('location', frame=frame); env_obj.keyframe_insert('rotation_euler', frame=frame)
    return c


GRIP = dict(back=0.009, palm_off=-0.04, along=0.065, curl=1.6, c1=1.3, thumb=0.8, tx=1.0, ty=0.6, tz=0.3, hf=0.5, hl=1.0, hu=0.0, pf=-0.1, pu=-1.0)


def grip_knob_right(L, pose, yaw, knob_ball, k, yank=0.0):
    """right hand closes round the ball of the knob (handshake-like); k: 0 = relaxed by the side, 1 = closed on the knob;
    yank: 0..1 pulls the hand back and up, fingers open"""
    m = L.map; P = L.P
    fwd = Rz(yaw) @ Vector((0, -1, 0)); lat_r = Rz(yaw) @ Vector((-1, 0, 0)); up = Vector((0, 0, 1))
    ua, fa, hd = m['upper_arm.R'], m['forearm.R'], m['hand.R']
    P.apply(pose); S = P.bone_world_head(ua); A = L.armlen
    rest_w = S + fwd * (0.12 * A) + lat_r * (0.45 * A) - up * (0.85 * A)
    # on the knob: palm against the end of the ball (palm faces the door), fingers pointing forward-left and wrapping round it
    # grasp from underneath: palm turned up under the ball, fingers curl up round its far side, thumb rests over the top
    hand_dir = (fwd * GRIP['hf'] - lat_r * GRIP['hl'] + up * GRIP['hu']).normalized()
    pw = (up * GRIP['pu'] - lat_r * GRIP['pf']).normalized()
    palm = (pw - hand_dir * pw.dot(hand_dir)).normalized()
    # lean in a little while reaching
    lean = 0.28 * _ease(k) * (1 - _ease(yank))
    sp = m['spine']; pose['rots'][sp] = Rx(lean) @ pose['rots'].get(sp, Matrix.Identity(3))
    on_w = knob_ball - palm * GRIP['palm_off'] - hand_dir * GRIP['along'] - fwd * GRIP.get('back', 0.0)
    back_w = S + fwd * (0.45 * A) + lat_r * (0.32 * A) - up * (0.25 * A)          # yanked back and up, near the chest
    pre_w = on_w - up * 0.07 - fwd * 0.05 + lat_r * 0.03                 # comes in from below and to the right
    if yank > 0:
        mid = on_w - fwd * 0.09 - up * 0.03
        W = on_w.lerp(mid, _ease(yank / 0.35)) if yank < 0.35 else mid.lerp(back_w, _ease((yank - 0.35) / 0.65))
    elif k < 0.75:
        u_ = _ease(k / 0.75); W = rest_w.lerp(pre_w, u_) + lat_r * (0.08 * math.sin(math.pi * u_))     # swing out round the skirt
    else: W = pre_w.lerp(on_w, _ease((k - 0.75) / 0.25))
    hdir = (hand_dir.lerp((fwd * 0.3 - up).normalized(), 1 - _ease(k))).normalized() if yank <= 0 else hand_dir
    reach(P, pose, 'R', W, lat_r * 0.8 - up * 0.3 + fwd * 0.1, hdir, names=(ua, fa, hd), max_bend=65)
    pose.setdefault('wup', {})[hd] = _hand_wup(P, hd, pose['wdirs'][hd], palm if k > 0.3 or yank > 0 else lat_r)   # (RPM rig: palm sign flipped)
    close = _ease((k - 0.6) / 0.4) * (1 - _ease((yank - 0.25) / 0.6))          # hand comes off the knob first, then the fingers open
    curl = 0.2 + GRIP['curl'] * close + 0.1 * _ease((yank - 0.25) / 0.6)
    loc = {}
    for fi, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        for j in (1, 2, 3): loc[f'{f}{j}.R'] = (-curl * (GRIP['c1'] if j == 1 else 1.0), 0, (fi - 1.5) * 0.05 * (j == 1))
    th = 0.25 + GRIP['thumb'] * close
    for j in (1, 2, 3): loc[f'thumb{j}.R'] = (-GRIP.get('tx', 0.2) * th, GRIP.get('ty', 0.0) * th, -th * (GRIP.get('tz', 1.0) if j == 1 else 0.7))
    pose['local'].update(remap(dict(dirs={}, rots={}, local=loc), m)['local'])


def apply_pose(L, pose, pos, yaw, frame, h_fn=lambda x, y: 0.0):
    pose = remap(pose, L.map) if 'Hips' not in pose.get('rots', {}) and 'hips' in pose.get('rots', {}) else pose
    pose['yaw'] = yaw; pose['loc'] = Vector(pos) - L.hips_xy()
    L.P.apply(pose); bpy.context.view_layer.update()
    snap_h(L.P, pose, L.feet, h_fn, frame=frame)
    return pose


def resolve_knob_contact(L, pose, ball, radius=0.0305, frame=None, iters=10):
    """open any finger (or the thumb) whose skin dips into the knob ball until it only touches the surface"""
    body = L.meshes[0]; m = L.map
    if not hasattr(L, '_vbone'):
        gn = {g.index: g.name for g in body.vertex_groups}
        L._vbone = [gn[max(v.groups, key=lambda g: g.weight).group] if v.groups else '' for v in body.data.vertices]
    fingers = {f: [m[f'{f}{j}.R'] for j in (1, 2, 3)] for f in ('index', 'middle', 'ring', 'pinky', 'thumb')}
    bpy.context.view_layer.update(); B = np.array(ball)
    for _ in range(iters):
        L.P.apply(pose); bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg); me = be.to_mesh()
        Pv = np.array([body.matrix_world @ v.co for v in me.vertices]); be.to_mesh_clear()
        inside = np.where(np.linalg.norm(Pv - B, axis=1) < radius)[0]
        hit = {f for f, bones in fingers.items() if any(L._vbone[i] in bones for i in inside)}
        if not hit: break
        for f in hit:
            for b in fingers[f]:
                e = pose['local'].get(b)
                if e: pose['local'][b] = (e[0] * 0.88, e[1] * 0.88, e[2] * 0.88)
    L.P.apply(pose, frame=frame)
    return pose
