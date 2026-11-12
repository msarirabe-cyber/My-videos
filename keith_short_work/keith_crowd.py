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
        self.grip_curl = 1.45 if kind == 'iwi' else 1.3

    def give_flashlight(self, side='R', energy=60, beam_len=6.0, glow=0.18):
        assert self.map is IDENT, 'flashlight grip is tuned for the marine-layout rigs only'
        self.light = build_flashlight('Flash_' + self.name, beam_len, energy, glow); self.light_side = side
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
    fwd = Rz(yaw) @ Vector((0, -1, 0)); lat = Rz(yaw) @ Vector((sx, 0, 0)); up = Vector((0, 0, 1))
    ua, fa, hd = m[f'upper_arm.{sd}'], m[f'forearm.{sd}'], m[f'hand.{sd}']
    P.apply(pose); S = P.bone_world_head(ua); L = pp.armlen
    # forearm angled forward-down, elbow slightly bent, fist held in front of the hip, thumb forward
    W = S + fwd * (0.38 * L) + lat * (0.05 * L) - up * (0.78 * L)
    pole = lat * 0.6 - fwd * 0.4 - up * 0.3
    fdir = (W - S).normalized()
    hand_dir = (-up - fwd * (0.45 + aim * 0.4)).normalized()                       # wrist tipped so the barrel (across the fist) aims ahead and a little down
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
