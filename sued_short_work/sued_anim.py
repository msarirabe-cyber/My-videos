"""Motion for the Sued Short: a foot-locked, motion-capture-style walker (normal / drunk / waddle / backwards),
seated poses, hand frames for holding props. Rigs: marine-layout autorig (Robert, guard)."""
import bpy, math, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from chars import Poser, two_bone, reach, finger_curl, stand_pose, nz, Rx, Ry, Rz, ss

FPS = 30


def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def fwd_of(yaw): return Vector((math.sin(yaw), -math.cos(yaw), 0.0))          # canonical forward is -Y, rotated by yaw about Z
def side_of(yaw): return Vector((math.cos(yaw), math.sin(yaw), 0.0))          # character's left (+X at yaw 0)


class Body:
    """measures a rig once (rest): leg lengths, ankle height, hip / foot geometry. mp maps marine names -> rig names"""
    def __init__(self, arm, meshes, P, mp=None):
        self.arm, self.meshes, self.P = arm, meshes, P; self.mp = mp or {}
        N = self.N
        bpy.context.view_layer.update()
        b = arm.data.bones; M = arm.matrix_world
        self.H0 = M @ b[N('hips')].head_local
        self.l1 = P.world_len(N('thigh.L')); self.l2 = P.world_len(N('shin.L'))
        self.ank = (M @ b[N('foot.L')].head_local).z
        toe = M @ b[N('foot.L')].tail_local; an = M @ b[N('foot.L')].head_local
        self.foot_len = (Vector((toe.x, toe.y, 0)) - Vector((an.x, an.y, 0))).length
        self.hip_w = abs((M @ b[N('thigh.L')].head_local).x - (M @ b[N('thigh.R')].head_local).x)
        r = P.Rarm @ P.d0[N('foot.L')]; self.foot_e0 = math.atan2(r.z, math.hypot(r.x, r.y))
        self.hips_h = self.H0.z
        self.thz = (M @ b[N('thigh.L')].head_local).z
        self.track = {}

    def N(self, n): return self.mp.get(n, n)


# ------------------------------------------------------------------ footstep plans
class Steps:
    """list of plants: (t_land, side, pos(Vector xy z=ground), yaw). Each foot is planted from t_land until it lifts for its next plant."""
    def __init__(self, plants, swing=0.42, h_fn=lambda x, y: 0.0):
        self.plants = sorted(plants, key=lambda p: p[0]); self.swing = swing; self.h = h_fn
        self.by = {'L': [p for p in self.plants if p[1] == 'L'], 'R': [p for p in self.plants if p[1] == 'R']}

    def foot(self, side, t, B):
        """-> ankle world position, foot yaw, pitch (toe-down +), contact weight (1 planted)"""
        ps = self.by[side]
        if t <= ps[0][0]: p = ps[0]; return self._flat(p, B), p[3], 0.0, 1.0, p
        for i in range(len(ps)):
            a = ps[i]; b = ps[i + 1] if i + 1 < len(ps) else None
            if b is None or t < b[0]:
                break
        if b is None: return self._flat(a, B), a[3], 0.0, 1.0, a
        sw = min(self.swing, (b[0] - a[0]) * 0.8)
        t_off = b[0] - sw
        if t < t_off - 0.12 or t < a[0]:                           # flat stance
            return self._flat(a, B), a[3], 0.0, 1.0, a
        if t < t_off:                                               # heel rises, foot rolls over the toes
            k = smooth((t - (t_off - 0.12)) / 0.12); pitch = math.radians(20) * k
            return self._roll(a, B, pitch), a[3], pitch, 1.0, a
        u = (t - t_off) / sw; e = smooth(u)
        A = self._roll(a, B, math.radians(20)); C = self._flat(b, B)
        pos = A.lerp(C, e)
        pos.z = A.z + (C.z - A.z) * (smooth(min(1.0, u * 3.5)) if C.z > A.z + 0.05 else e)        # stepping up: rise early
        dist = (Vector((C.x, C.y)) - Vector((A.x, A.y))).length
        pos.z += (0.05 + 0.08 * min(1.0, dist / 0.7)) * math.sin(math.pi * min(1.0, u * 1.05))       # foot clearance
        pos.z += max(0.0, self.h((A.x + C.x) / 2, (A.y + C.y) / 2) - min(A.z, C.z) + B.ank) * math.sin(math.pi * u) * 0.0
        pitch = math.radians(20) * (1 - smooth(u / 0.45)) - math.radians(14) * smooth((u - 0.6) / 0.35) * (1 - smooth((u - 0.95) / 0.05))
        yaw = a[3] + (b[3] - a[3]) * e
        if pitch < 0: pos.z += 0.075 * math.sin(-pitch)                 # toe-up at heel strike: keep the heel above the ground
        return pos, yaw, pitch, 0.0, None

    def _flat(self, p, B):
        return Vector((p[2].x, p[2].y, self.h(p[2].x, p[2].y) + B.ank))

    def _roll(self, p, B, pitch):
        """heel lifted: rotate the ankle about the toe line"""
        f = fwd_of(p[3]); toe = self._flat(p, B) + f * B.foot_len * 1.2 - Vector((0, 0, B.ank * 0.85))
        r = B.foot_len * 1.2; a0 = math.atan2(B.ank * 0.85, r); R = math.hypot(r, B.ank * 0.85)
        return toe - f * R * math.cos(a0 + pitch) + Vector((0, 0, R * math.sin(a0 + pitch)))


def plan_walk(path, t0, t1, step_t=0.53, step_len=None, width=0.10, start_side='L', jitter=0.0, wander=0.0, seed=1, h_fn=lambda x, y: 0.0,
              stumble=None, yaw_fn=None, backwards=False):
    """footsteps along path(s) (s = 0..1 over t0..t1 at constant pace). stumble: list of (time, lateral metres) extra side steps."""
    rng = random.Random(seed); plants = []; t = t0 - step_t; side = start_side; k = 0
    while t < t1 + step_t * 0.5:
        tt = min(max(t, t0 - step_t), t1)
        s = min(1.0, max(0.0, (tt - t0) / (t1 - t0)))
        p = path(s); d = path(min(1.0, s + 0.01)) - path(max(0.0, s - 0.01))
        yaw = math.atan2(d.x, -d.y) if d.length > 1e-6 else (yaw_fn(s) if yaw_fn else 0.0)
        if backwards: yaw += math.pi
        if yaw_fn: yaw = yaw_fn(s)
        sx = 1 if side == 'L' else -1
        lat = side_of(yaw) * (sx * width * (1 + jitter * rng.uniform(-0.6, 1.2)) + wander * rng.uniform(-1, 1))
        if stumble:
            for (ts, dl) in stumble:
                if abs(tt - ts) < step_t * 0.5: lat += side_of(yaw) * dl
        pos = Vector((p.x, p.y, 0)) + lat
        plants.append((t + jitter * rng.uniform(-0.12, 0.12) * step_t, side, pos, yaw + jitter * rng.uniform(-0.25, 0.25)))
        side = 'R' if side == 'L' else 'L'; t += step_t * (1 + jitter * rng.uniform(-0.25, 0.3)); k += 1
    return Steps(plants, swing=step_t * 0.78, h_fn=h_fn)


def stand_plants(t, pos, yaw, width=0.11):
    return [(t, 'L', pos + side_of(yaw) * width, yaw), (t, 'R', pos - side_of(yaw) * width, yaw)]


# ------------------------------------------------------------------ the per-frame solver
def pose_frame(B, steps, t, frame=None, yaw=None, drunk=0.0, upper=None, look=(0.0, 0.0), lean=0.0, pelvis_extra=Vector(), height_scale=1.0,
               arm_swing=1.0, sway_seed=0.0, hips_rot=None):
    """solve one frame: feet from the plan, pelvis over them (weight shift, bob), legs by IK, natural arm swing.
    upper(pose, ctx) can override arms / hands afterwards (holding things). Returns the pose dict."""
    P = B.P
    fL = steps.foot('L', t, B); fR = steps.foot('R', t, B)
    pL, pR = fL[0], fR[0]
    if yaw is None:
        a = (fL[1] + fR[1]) / 2; yaw = a
    f = fwd_of(yaw); sd = side_of(yaw)
    # pelvis: between the feet, shifted over the planted / more-loaded foot, slightly ahead
    wL, wR = 0.5 + 0.5 * (fL[3] - fR[3]), 0.5 + 0.5 * (fR[3] - fL[3])
    mid = (pL * 0.5 + pR * 0.5)
    sup = pL * wL + pR * wR
    lateral = (sup - mid).dot(sd) * (0.55 + 0.6 * drunk)
    ahead = 0.04
    base = Vector((mid.x, mid.y, 0)) + sd * lateral + f * ahead
    gz = max(steps.h(pL.x, pL.y), steps.h(pR.x, pR.y)) if False else min(pL.z, pR.z) - B.ank
    # height: legs never over-extended (keeps a soft knee), bob from the gait
    # height: a soft-kneed standing height with a small gait bob; only the leg in FRONT limits it (heel-strike);
    # a trailing planted foot rolls onto its toes (heel lifts) when the leg can't reach it flat
    Lmax = (B.l1 + B.l2) * 0.993
    z_th = gz + B.thz - 0.006
    for ft, sx in ((fL, 1), (fR, -1)):
        hp = base + sd * sx * B.hip_w / 2 + f * 0.08
        if (ft[0] - hp).dot(f) > 0.02:
            dh = (Vector((hp.x, hp.y)) - Vector((ft[0].x, ft[0].y))).length
            z_th = min(z_th, ft[0].z + math.sqrt(max(0.0, Lmax ** 2 - dh ** 2)))
    feet = []
    for ft, sx in ((fL, 1), (fR, -1)):
        pos, fy, pitch, w, plant = ft
        hp = Vector((base.x, base.y, z_th)) + sd * sx * B.hip_w / 2 + f * 0.08
        if plant is not None and (pos - hp).length > Lmax:
            for k in range(1, 40):
                pitch2 = max(pitch, math.radians(1.0 * k)); pos2 = steps._roll(plant, B, pitch2)
                if (pos2 - hp).length <= Lmax or k == 39: pos, pitch = pos2, pitch2; break
        feet.append((pos, fy, pitch, w, plant))
    if drunk > 0: feet = [(pos + Vector((0, 0, 0.008 * drunk)), fy, pitch, w, plant) for (pos, fy, pitch, w, plant) in feet]
    fL, fR = feet; pL, pR = fL[0], fR[0]
    hip_pos = Vector((base.x, base.y, z_th + (B.H0.z - B.thz) - 0.03 * drunk)) + pelvis_extra
    # torso
    stride_phase = math.atan2((pL - pR).dot(f), 0.25)                           # >0: left foot ahead
    twist = math.radians(6) * max(-1.0, min(1.0, (pL - pR).dot(f) / 0.35))
    sw = math.sin(t * 2.3 + sway_seed) * drunk; sw2 = math.sin(t * 1.3 + 1.7 + sway_seed) * drunk
    rots = {}
    hip_tilt = (wL - wR) * math.radians(4)
    rots['hips'] = Rz(twist * 0.5 + math.radians(6) * sw2) @ Ry(-hip_tilt + math.radians(5) * sw)
    if hips_rot is not None: rots['hips'] = hips_rot @ rots['hips']
    rots['spine'] = Rx(math.radians(3) + lean * 0.5 + math.radians(6) * drunk) @ Ry(math.radians(7) * sw)
    rots['chest'] = Rz(-twist * 1.2) @ Rx(lean * 0.5) @ Ry(math.radians(5) * sw)
    rots['neck'] = Rz(-math.radians(8) * sw2 + look[0] * 0.4) @ Ry(-math.radians(9) * sw)
    rots['head'] = Rz(look[0] * 0.6) @ Rx(look[1] + math.radians(8) * drunk * math.sin(t * 3.1)) @ Ry(-math.radians(6) * sw)
    pose = dict(dirs={}, rots=rots, local={}, loc=hip_pos - B.H0, yaw=yaw, wdirs={}, wup={})
    # arms: swing opposite to the legs, elbows bend forward only
    lead = max(-1.0, min(1.0, (pL - pR).dot(f) / 0.35))
    for s_, sx in (('L', 1), ('R', -1)):
        a = -math.radians(20) * lead * sx * arm_swing                           # left arm forward when right leg forward
        el = math.radians(10) + math.radians(14) * max(0.0, -a) / math.radians(20) * arm_swing
        out = 0.12 + 0.35 * drunk
        pose['dirs'][f'upper_arm.{s_}'] = nz((sx * out, -math.sin(a), -math.cos(a)))
        pose['dirs'][f'forearm.{s_}'] = nz((sx * (out * 0.6), -math.sin(a + el), -math.cos(a + el)))
        pose['dirs'][f'hand.{s_}'] = nz((sx * 0.06, -math.sin(a + el + 0.1), -math.cos(a + el + 0.1)))
        pose['local'].update(finger_curl(s_, 0.25, 0.25))
    ctx = dict(B=B, t=t, yaw=yaw, f=f, side=sd, feet=(fL, fR), hip=hip_pos, drunk=drunk)
    if upper: upper(pose, ctx)
    # legs by IK (after the torso so the hip joints are where the pelvis really is)
    P.apply(pose)
    for s_, ft in (('L', fL), ('R', fR)):
        S = P.bone_world_head(f'thigh.{s_}'); W = ft[0]
        fy = fwd_of(ft[1]); sx = 1 if s_ == 'L' else -1
        pole = fy * 1.0 + side_of(ft[1]) * sx * 0.12
        ua, fa = two_bone(S, W, P.world_len(f'thigh.{s_}'), P.world_len(f'shin.{s_}'), pole)
        e = B.foot_e0 - ft[2]
        fd = fy * math.cos(e) + Vector((0, 0, math.sin(e)))
        pose['wdirs'][f'thigh.{s_}'] = ua; pose['wdirs'][f'shin.{s_}'] = fa; pose['wdirs'][f'foot.{s_}'] = fd
        for n in ('thigh', 'shin', 'foot'): pose['dirs'].pop(f'{n}.{s_}', None)
    P.apply(pose, frame=frame)
    B.track[frame if frame is not None else -1] = (hip_pos.copy(), yaw)
    return pose


# ------------------------------------------------------------------ hands: palm frame + holding props
def palm_frame(B, side):
    """world palm centre, palm normal (out of the palm), finger direction, thumb-side direction from the posed bones"""
    bpy.context.view_layer.update()
    A = B.arm; M = A.matrix_world; pb = A.pose.bones
    W = M @ pb[f'hand.{side}'].head; I = M @ pb[f'index1.{side}'].head; K = M @ pb[f'pinky1.{side}'].head; Md = M @ pb[f'middle1.{side}'].head
    fing = (Md - W).normalized(); across = (I - K).normalized()                 # pinky -> index
    n = fing.cross(across).normalized()
    if side == 'R': n = -n
    # the palm side is the one the fingers curl toward: check against middle2 (curled) if available
    c = W.lerp(Md, 0.55)
    return dict(c=c, n=n, f=fing, a=across, W=W, M=Md, I=I, K=K)


def hand_target_pose(B, pose, side, wrist, palm_n, fing, pole=None):
    """IK the arm so the wrist is at `wrist`; orient the hand so its finger axis = fing and palm faces palm_n"""
    P = B.P
    if pole is None: pole = Vector((0, 0, -1)) + side_of(pose.get('yaw', 0.0)) * (0.6 if side == 'L' else -0.6) - fwd_of(pose.get('yaw', 0.0)) * 0.2
    reach(P, pose, side, wrist, pole, fing, max_bend=75.0)
    # roll the hand about its finger axis so the palm normal matches
    pose.setdefault('wup', {})
    up = -palm_n if side == 'L' else -palm_n
    pose['wup'][f'hand.{side}'] = up
    return pose


def grip_curl(side, curl=1.25, thumb=0.9):
    return finger_curl(side, curl, thumb, 0.0)


def place_in_hand(obj, B, side, local_offset=Matrix.Identity(4), frame=None):
    """put obj in the palm: obj axes = (finger dir, palm normal, across) at the palm centre, then local_offset"""
    pf = palm_frame(B, side)
    X = pf['f']; Z = pf['n']; Y = Z.cross(X).normalized(); X = Y.cross(Z).normalized()
    R = Matrix((X, Y, Z)).transposed().to_4x4()
    obj.matrix_world = Matrix.Translation(pf['c']) @ R @ local_offset
    if frame is not None:
        obj.keyframe_insert('location', frame=frame); obj.rotation_mode = 'QUATERNION' if obj.rotation_mode != 'QUATERNION' else 'QUATERNION'
        obj.keyframe_insert('rotation_quaternion' if obj.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=frame)
    return pf


def key_obj(obj, frame):
    obj.keyframe_insert('location', frame=frame)
    obj.keyframe_insert('rotation_quaternion' if obj.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=frame)
    obj.keyframe_insert('scale', frame=frame)


# ------------------------------------------------------------------ seated
def seat_pose(B, seat, yaw, floor_z=0.0, feet_fwd=0.42, feet_w=0.13, lean=0.0, look=(0.0, 0.0), frame=None, upper=None, t=0.0,
              hips_up=0.085, knee_out=0.12, slouch=0.0, feet_pitch=0.0):
    """sitting: hips head above the seat point, feet planted on the floor in front, legs by IK (knees forward/out).
    names: marine layout via B.N (mapping) so the RPM judge works too."""
    P = B.P; N = B.N; f = fwd_of(yaw); sd = side_of(yaw)
    hip = Vector(seat) + Vector((0, 0, hips_up)) - f * 0.02
    br = 0.01 * math.sin(t * 2 * math.pi / 4.0)
    rots = {N('hips'): Rx(-math.radians(8) - slouch * 0.3), N('spine'): Rx(math.radians(10) + lean * 0.5 + br + slouch * 0.4),
            N('chest'): Rx(lean * 0.5 + br * 0.5 + slouch * 0.3), N('neck'): Rz(look[0] * 0.4) @ Rx(-lean * 0.4 - slouch * 0.3),
            N('head'): Rz(look[0] * 0.6) @ Rx(look[1] - lean * 0.2 - slouch * 0.2)}
    pose = dict(dirs={}, rots=rots, local={}, loc=hip - B.H0, yaw=yaw, wdirs={}, wup={})
    for s_, sx in (('L', 1), ('R', -1)):
        pose['dirs'][N(f'upper_arm.{s_}')] = nz((sx * 0.12, -0.25, -1)); pose['dirs'][N(f'forearm.{s_}')] = nz((sx * 0.05, -1, -0.45))
        pose['dirs'][N(f'hand.{s_}')] = nz((sx * 0.02, -1, -0.5))
    ctx = dict(B=B, t=t, yaw=yaw, f=f, side=sd, hip=hip)
    if upper: upper(pose, ctx)
    P.apply(pose)
    for s_, sx in (('L', 1), ('R', -1)):
        S = P.bone_world_head(N(f'thigh.{s_}'))
        ank = Vector(seat) + f * feet_fwd + sd * sx * feet_w; ank.z = floor_z + B.ank
        pole = f * 1.0 + Vector((0, 0, 0.6)) + sd * sx * knee_out
        ua, fa = two_bone(S, ank, P.world_len(N(f'thigh.{s_}')), P.world_len(N(f'shin.{s_}')), pole)
        e = B.foot_e0 - feet_pitch
        pose['wdirs'][N(f'thigh.{s_}')] = ua; pose['wdirs'][N(f'shin.{s_}')] = fa; pose['wdirs'][N(f'foot.{s_}')] = f * math.cos(e) + Vector((0, 0, math.sin(e)))
        for n in ('thigh', 'shin', 'foot'): pose['dirs'].pop(N(f'{n}.{s_}'), None)
    P.apply(pose, frame=frame)
    return pose
