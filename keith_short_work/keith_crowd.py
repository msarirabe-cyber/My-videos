"""Keith Short: searchers (adults) walking / sprinting, optional flashlight held in a real fist grip."""
import bpy, math, os
from mathutils import Vector, Matrix
from chars import Poser, gait, reach, finger_curl, remap, nz, Rx, Ry, Rz, DAVE_MAP, stand_pose
from keith_chars import load_allen, load_rpm, load_iwi, put_hat, build_flashlight, leg_meshes, snap

IDENT = {k: k for k in ['hips', 'spine', 'chest', 'neck', 'head'] + [f'{b}.{s}' for b in ('clavicle', 'upper_arm', 'forearm', 'hand', 'thigh', 'shin', 'foot') for s in 'LR']
         + [f'{f}{j}.{s}' for f in ('index', 'middle', 'ring', 'pinky', 'thumb') for j in (1, 2, 3) for s in 'LR']}


class Person:
    def __init__(self, kind, name, hat=True):
        self.name = name
        if kind in ('allen', 'searcher_g'):
            self.arm, objs, self.P = load_allen(kind); self.map = IDENT
            self.meshes = [o for o in objs if o.type == 'MESH']
            self.heads = [o for o in self.meshes if 'Hair' in o.name or o.name.startswith('__1')] or self.meshes
        elif kind in ('grandpa', 'searcher_d'):
            self.arm, self.meshes, self.P = load_rpm(kind); self.map = DAVE_MAP; self.heads = self.meshes
        else:
            self.arm, self.meshes, self.P = load_iwi(name='Rig_' + name); self.map = IDENT; self.heads = self.meshes
        self.arm.name = 'Rig_' + name
        self.P.apply(remap(stand_pose(), self.map)); bpy.context.view_layer.update()
        self.hat = None
        if hat:
            hb = self.map['head']
            if kind == 'allen': self.hat = put_hat(self.arm, self.P, hb, 'rancher', (0.2, 0.13, 0.07))
            elif kind == 'searcher_g': self.hat = put_hat(self.arm, self.P, hb, 'knit', (0.35, 0.05, 0.04), lift=0.13)
            elif kind == 'searcher_d': self.hat = put_hat(self.arm, self.P, hb, 'knit', (0.1, 0.12, 0.2), lift=0.16, scale=0.95)
            elif kind == 'grandpa': self.hat = put_hat(self.arm, self.P, hb, 'fedora', (0.15, 0.12, 0.09), scale=0.95)
            else: self.hat = put_hat(self.arm, self.P, hb, 'knit', (0.45, 0.4, 0.3), lift=0.13, fwd=-0.03)
        m = self.map
        self.legs = (self.P.world_len(m['thigh.L']), self.P.world_len(m['shin.L']))
        self.armlen = self.P.world_len(m['upper_arm.L']) + self.P.world_len(m['forearm.L'])
        self.feet = leg_meshes(self.meshes) if kind != 'grandma' else self.meshes
        self.light = None; self.light_side = None
        from keith_chars import lowest_z
        bpy.context.view_layer.update()
        self.ankle_h = (self.arm.matrix_world @ self.arm.pose.bones[m['foot.L']].head).z - lowest_z(self.feet)
        self.grip_curl = 1.45 if kind == 'iwi' else 1.3

    def give_flashlight(self, side='R', energy=60, beam_len=6.0, glow=0.18, volume=0.0):
        assert self.map is IDENT, 'flashlight grip is tuned for the marine-layout rigs only'
        self.light = build_flashlight('Flash_' + self.name, beam_len, energy, glow, volume); self.light_side = side
        self.light.rotation_mode = 'QUATERNION'
        return self.light

    def hips_xy(self):
        return (self.arm.matrix_world @ self.arm.data.bones[self.map['hips']].head_local) * Vector((1, 1, 0))


def hat_gap(h, heads):
    """signed: + = rim floats above the head/hair, - = rim sunk inside the head (parity inside-test on the non-hair meshes)"""
    import numpy as np
    from qc import _bvh, _inside
    tree, V = _bvh(heads)
    solid = [o for o in heads if 'hair' not in o.name.lower()] or heads
    tsol = _bvh(solid)[0]
    L = np.array([v.co[:] for v in h.data.vertices]) * np.array(h.scale)
    inner = np.linalg.norm(L[:, :2], axis=1) < 0.115
    Lz = L[inner, 2]; sel = np.where(inner)[0][Lz < Lz.min() + 0.015]
    M = h.matrix_world; out = []
    for i in sel[:: max(1, len(sel) // 24)]:
        p = M @ Vector(h.data.vertices[i].co); d = tree.find_nearest(p)[3]
        out.append(-tsol.find_nearest(p)[3] if _inside(tsol, p) else d)
    return min(out) if all(x >= 0 for x in out) else min(out)       # deepest sink, else closest float


def seat_hat(h, heads):
    """move the hat along its crown axis until the rim rests on the head (0..6 mm above the surface)"""
    for _ in range(15):
        g = hat_gap(h, heads)
        if 0.0 <= g <= 0.006: break
        print('SEAT', round(g, 4), tuple(round(x, 3) for x in h.matrix_world.translation), tuple(round(x, 2) for x in (h.matrix_world.to_3x3() @ Vector((0, 0, 1)))))
        M = h.matrix_world.copy(); M.translation.z += (0.003 - g) * 0.8
        h.matrix_world = M; bpy.context.view_layer.update()
    return hat_gap(h, heads)


def _hand_wup(P, hb, d_world, palm_world):
    """world target for the hand bone's Z axis so the bone points along d_world and the palm faces palm_world
    (rest palm = world -Z, the T-pose palms-down convention of all rigs used here)"""
    e1 = P.d0[hb].normalized(); n = P.Rarm.inverted() @ Vector((0, 0, -1))
    e2 = (n - e1 * n.dot(e1)).normalized(); e3 = e1.cross(e2)
    zb = P.B[hb] @ Vector((0, 0, 1)); a, b, c = zb.dot(e1), zb.dot(e2), zb.dot(e3)
    f1 = d_world.normalized(); f2 = (palm_world - f1 * palm_world.dot(f1)).normalized(); f3 = f1.cross(f2)
    return a * f1 + b * f2 + c * f3


def walk(pp, t, pos, heading, frame, h_fn, w_wk=1.0, w_sp=0.0, phi=None, light_aim=0.45, look=None, extra=None):
    """pose a Person walking (w_wk) / sprinting (w_sp) at world pos facing heading (Vector); flashlight hand if any."""
    P, m = pp.P, pp.map
    if phi is None: phi = 2 * math.pi * (0.95 + 0.6 * w_sp) * t
    dirs, rots, drop = gait(phi, w_wk, w_sp, 0.0, pp.legs)
    yaw = math.atan2(heading.x, -heading.y)
    pose = dict(dirs=dirs, rots=rots, local={}, loc=Vector((0, 0, 0)))
    for sd in ('L', 'R'): pose['local'].update(finger_curl(sd, 0.35 + 0.5 * w_sp, 0.2))
    if look is not None: pose['rots']['head'] = look
    if extra: extra(pose)
    pose = remap(pose, m); pose['yaw'] = yaw
    pose['loc'] = Vector(pos) - pp.hips_xy()
    if pp.light:
        _hold_light(pp, pose, yaw, light_aim)
    P.apply(pose); bpy.context.view_layer.update()
    snap(P, pose, pp.feet, h_fn(pos[0], pos[1]), frame=frame)
    if pp.light: _place_light(pp, frame)
    return pose


def _hold_light(pp, pose, yaw, aim):
    P, m, sd = pp.P, pp.map, pp.light_side; sx = 1 if sd == 'L' else -1
    sw = getattr(pp, 'sweep', 0.0)
    fwd = Rz(yaw + sw) @ Vector((0, -1, 0)); lat = Rz(yaw + sw) @ Vector((sx, 0, 0)); up = Vector((0, 0, 1))
    ua, fa, hd = m[f'upper_arm.{sd}'], m[f'forearm.{sd}'], m[f'hand.{sd}']
    P.apply(pose); S = P.bone_world_head(ua); L = pp.armlen
    # forearm angled forward-down, elbow slightly bent, fist held in front of the hip, thumb forward
    W = S + fwd * ((0.18 - 0.3 * max(0.0, aim - 0.45)) * L) + lat * (0.2 * L) - up * (0.88 * L)                 # arm hangs almost straight, fist beside the thigh
    pole = lat * 0.6 - fwd * 0.5 - up * 0.2
    a = 0.15 + 0.55 * aim                                                         # wrist tipped back -> beam (across the fist) points down by a
    hand_dir = (-up * math.cos(a) - fwd * math.sin(a)).normalized()
    reach(P, pose, sd, W, pole, hand_dir, names=(ua, fa, hd))
    hd_dir = pose['wdirs'][hd]
    pose.setdefault('wup', {})[hd] = _hand_wup(P, hd, hd_dir, -lat)            # palm faces the thigh, thumb forward
    pose['local'].update(remap(dict(dirs={}, rots={}, local=finger_curl(sd, pp.grip_curl, 0.75), loc=Vector()), m)['local'])
    pp._beam_tilt = aim


def _place_light(pp, frame):
    bpy.context.view_layer.update()                      # bone heads/tails must reflect the snapped pose
    arm, m, sd = pp.arm, pp.map, pp.light_side
    pb = lambda n: arm.pose.bones[m[n]]
    H = arm.matrix_world @ pb(f'hand.{sd}').head
    K = arm.matrix_world @ pb(f'middle1.{sd}').head
    I = arm.matrix_world @ pb(f'index1.{sd}').head; Pk = arm.matrix_world @ pb(f'pinky1.{sd}').head
    T3 = arm.matrix_world @ pb(f'middle3.{sd}').tail
    hdir = (K - H).normalized()
    hb = arm.pose.bones[m[f'hand.{sd}']]; mw3 = arm.matrix_world.to_3x3().normalized()
    Rh = (mw3 @ hb.matrix.to_3x3()) @ (mw3 @ hb.bone.matrix_local.to_3x3()).inverted()
    palm = Rh @ Vector((0, 0, -1)); palm = (palm - hdir * palm.dot(hdir)).normalized()   # rest palm faces down (T-pose)
    ax = (I - Pk).normalized()                                                     # barrel runs through the fist, beam out of the thumb side
    ax = (ax - palm * ax.dot(palm)).normalized()
    c = K + palm * 0.031 + hdir * 0.012
    Y = ax; Zv = (palm - Y * palm.dot(Y)).normalized(); X = Y.cross(Zv)
    M = Matrix((X, Y, Zv)).transposed().to_4x4(); M.translation = c - Y * (-0.015)
    pp.light.matrix_world = M
    pp.light.keyframe_insert('location', frame=frame); pp.light.keyframe_insert('rotation_quaternion', frame=frame)


# ------------------------------------------------------------------ generic poses (canonical: facing -Y), blending, kneel + point
from mathutils import Quaternion


def gait_pose(pp, phi, w_wk=1.0, w_sp=0.0):
    dirs, rots, drop = gait(phi, w_wk, w_sp, 0.0, pp.legs)
    pose = dict(dirs=dirs, rots=rots, local={}, loc=Vector((0, 0, 0)))
    for sd in ('L', 'R'): pose['local'].update(finger_curl(sd, 0.35 + 0.5 * w_sp, 0.2))
    return pose


def kneel_pose(look_down=0.35):
    """down on the right knee, left foot flat, leaning in to look at the ground ahead"""
    d = {'thigh.L': nz((0.14, -1, -0.12)), 'shin.L': nz((0.04, 0.1, -1)), 'foot.L': ('rest', 0.0),
         'thigh.R': nz((-0.12, -0.12, -1)), 'shin.R': nz((-0.03, 1, 0.0)), 'foot.R': nz((-0.02, 1, -0.45)),
         'upper_arm.L': nz((0.15, -0.1, -1)), 'forearm.L': nz((0.06, -0.35, -1)), 'hand.L': nz((0.03, -0.3, -1)),
         'upper_arm.R': nz((-0.15, -0.1, -1)), 'forearm.R': nz((-0.06, -0.35, -1)), 'hand.R': nz((-0.03, -0.3, -1))}
    rots = {'spine': Rx(0.22), 'chest': Rx(0.18), 'neck': Rx(0.12), 'head': Rx(look_down)}
    pose = dict(dirs=d, rots=rots, local={}, loc=Vector((0, 0, 0)))
    for sd in ('L', 'R'): pose['local'].update(finger_curl(sd, 0.4, 0.2))
    return pose


def _rest_vec(r):
    # canonical flat foot (facing -Y): rest foot slopes ~30 deg down to the ball; pitch r tips the toe down
    e = math.radians(30) + r[1]
    return Vector((0, -math.cos(e), -math.sin(e)))


def _vlerp(a, b, u):
    ra = isinstance(a, tuple) and a and a[0] == 'rest'; rb = isinstance(b, tuple) and b and b[0] == 'rest'
    if ra and rb: return ('rest', a[1] + (b[1] - a[1]) * u)
    if ra: a = _rest_vec(a)
    if rb: b = _rest_vec(b)
    return (Vector(a) * (1 - u) + Vector(b) * u).normalized()


def blend(pa, pb, u):
    if u <= 0: return pa
    if u >= 1: return pb
    out = dict(dirs={}, rots={}, local={}, loc=Vector((0, 0, 0)))
    for k in set(pa['dirs']) | set(pb['dirs']):
        if k in pa['dirs'] and k in pb['dirs']: out['dirs'][k] = _vlerp(pa['dirs'][k], pb['dirs'][k], u)
        else: out['dirs'][k] = (pa['dirs'] if k in pa['dirs'] else pb['dirs'])[k]
    for k in set(pa['rots']) | set(pb['rots']):
        qa = pa['rots'].get(k, Matrix.Identity(3)).to_quaternion(); qb = pb['rots'].get(k, Matrix.Identity(3)).to_quaternion()
        out['rots'][k] = qa.slerp(qb, u).to_matrix()
    for k in set(pa['local']) | set(pb['local']):
        ea = Vector(pa['local'].get(k, (0, 0, 0))); eb = Vector(pb['local'].get(k, (0, 0, 0)))
        out['local'][k] = tuple(ea * (1 - u) + eb * u)
    return out


def pose_person(pp, gpose, pos, heading, frame, h_fn, light_aim=0.45, point=None, point_u=0.0, plant=None):
    """apply a generic pose at pos/heading; flashlight hand; optional left-hand pointing at world `point` (blend point_u)"""
    P, m = pp.P, pp.map
    yaw = math.atan2(heading.x, -heading.y)
    pose = remap(gpose, m); pose['yaw'] = yaw
    pose['loc'] = Vector(pos) - pp.hips_xy()
    if pp.light: _hold_light(pp, pose, yaw, light_aim)
    if point is not None and point_u > 0:
        P.apply(pose); S = P.bone_world_head(m['upper_arm.L'])
        want = (Vector(point) - S).normalized()
        hang = Vector((0, 0, -1))
        d = (hang * (1 - point_u) + want * point_u).normalized()
        W = S + d * pp.armlen * 0.97
        side = Rz(yaw) @ Vector((1, 0, 0))
        reach(P, pose, 'L', W, side * 0.5 - Vector((0, 0, 1)), d, names=(m['upper_arm.L'], m['forearm.L'], m['hand.L']))
        pose['wup'] = pose.get('wup', {}); pose['wup'][m['hand.L']] = _hand_wup(P, m['hand.L'], d, Vector((0, 0, -1)))   # palm down
        loc = remap(dict(dirs={}, rots={}, local=finger_curl('L', 1.35 * point_u + 0.4 * (1 - point_u), 0.7), loc=Vector()), m)['local']
        for j in (1, 2, 3): loc[m[f'index{j}.L']] = (-0.05, 0, 0)          # index finger straight
        pose['local'].update(loc)
    P.apply(pose); bpy.context.view_layer.update()
    snap(P, pose, pp.feet, h_fn(pos[0], pos[1]))
    if plant:                                               # kneeling: back knee in the snow, back toes tucked on the snow, front foot flat (leg IK)
        import numpy as np
        from qc import _bvh
        gz0 = h_fn(pos[0], pos[1])
        def part_min(bone, rad, head=True):
            bpy.context.view_layer.update(); _, V = _bvh(pp.feet)
            pb = P.arm.pose.bones[bone]; c = P.arm.matrix_world @ (pb.head if head else pb.tail)
            sel = V[np.linalg.norm(V - np.array(c[:]), axis=1) < rad]
            return float(sel[:, 2].min()) if len(sel) else c.z
        u = max(w for _, w in plant)
        # 1) knee (head of the shin bone) rests 5 mm into the snow
        kz = part_min(m['shin.R'], 0.09)
        pose['loc'] = Vector(pose['loc']) + Vector((0, 0, (gz0 - 0.005 - kz) * u)); P.apply(pose)
        # 2) back toes tucked on the snow: pitch the back shin up until the toe tip touches
        base = pose['dirs'].get(m['shin.R'])
        if base is not None and not isinstance(base, tuple):
            lo, hi = -0.25, 0.6
            for _ in range(12):
                p_ = (lo + hi) / 2
                pose['dirs'][m['shin.R']] = (Vector(base) + Vector((0, 0, math.tan(p_)))).normalized()
                P.apply(pose)
                tz = part_min(m['foot.R'], 0.07, head=False)
                if tz < h_fn(pos[0], pos[1]) + 0.004: lo = p_
                else: hi = p_
            pose['dirs'][m['shin.R']] = (Vector(base) * (1 - u) + (Vector(base) + Vector((0, 0, math.tan(lo)))).normalized() * u).normalized()
            P.apply(pose)
        # 3) front foot flat on the snow by leg IK
        for sd, w in plant:
            if w <= 0: continue
            th, sh, ft = m[f'thigh.{sd}'], m[f'shin.{sd}'], m[f'foot.{sd}']
            A = P.bone_world_head(ft)
            gz = h_fn(A.x, A.y) + pp.ankle_h
            tgt = Vector((A.x, A.y, max(gz, A.z + (gz - A.z) * w)))
            knee_dir = Rz(yaw) @ Vector((0, -1, 0.3))
            reach(P, pose, sd, tgt, knee_dir, Vector((0, 0, -1)), names=(th, sh, ft))
            pose['wdirs'].pop(ft, None); pose['dirs'][ft] = ('rest', 0.0)
        P.apply(pose); bpy.context.view_layer.update()
        from keith_chars import lowest_z
        lz = lowest_z(pp.feet)
        if lz < gz0 - 0.008:                                  # nothing may sink into the snow mid-transition
            pose['loc'] = Vector(pose['loc']) + Vector((0, 0, gz0 - 0.005 - lz)); P.apply(pose); bpy.context.view_layer.update()
    P.apply(pose, frame=frame)
    if pp.light: _place_light(pp, frame)
    return pose
