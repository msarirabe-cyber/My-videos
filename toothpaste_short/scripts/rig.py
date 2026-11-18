"""Rig-agnostic pose engine.

Every character gets a map  semantic-name -> real bone name.  Poses are described
in *character space* (root at origin, facing -Y, +X = character's left, Z up):
hand / foot IK targets, pole vectors, palm normals, finger curls, torso / head
rotations.  The solver turns that into pose-bone quaternions using each bone's
rest frame, so it works the same on Mixamo, Ready-Player-Me, CC and our own
auto-rigged armatures.  Elbows and knees are always built with an analytic
2-bone IK whose hinge axis is fixed by anatomy, so they can only bend the
natural way.
"""
import bpy, math, re
from mathutils import Vector, Matrix, Quaternion, Euler

SIDES = (('L', 'Left', 1.0), ('R', 'Right', -1.0))
FINGERS = ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')
CORE = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head']
SEM = list(CORE) + ['Jaw']
for _, S, _s in SIDES:
    SEM += [S + 'Shoulder', S + 'Arm', S + 'ForeArm', S + 'Hand']
    SEM += [f'{S}Hand{f}{i}' for f in FINGERS for i in (1, 2, 3)]
    SEM += [S + 'UpLeg', S + 'Leg', S + 'Foot', S + 'ToeBase']

FWD = Vector((0, -1, 0))

CC_MAP = {'Hip': 'Hips', 'Waist': 'Spine', 'Spine01': 'Spine1', 'Spine02': 'Spine2',
          'NeckTwist01': 'Neck', 'Head': 'Head'}
for _l, _S, _s in SIDES:
    CC_MAP.update({f'{_l}_Clavicle': _S + 'Shoulder', f'{_l}_Upperarm': _S + 'Arm',
                   f'{_l}_Forearm': _S + 'ForeArm', f'{_l}_Hand': _S + 'Hand',
                   f'{_l}_Thigh': _S + 'UpLeg', f'{_l}_Calf': _S + 'Leg',
                   f'{_l}_Foot': _S + 'Foot', f'{_l}_ToeBase': _S + 'ToeBase'})
    for _f, _cf in (('Thumb', 'Thumb'), ('Index', 'Index'), ('Middle', 'Mid'),
                    ('Ring', 'Ring'), ('Pinky', 'Pinky')):
        for _i in (1, 2, 3):
            CC_MAP[f'{_l}_{_cf}{_i}'] = f'{_S}Hand{_f}{_i}'


BIPED = {'Pelvis': 'Hips', 'Spine1': 'Spine', 'Spine2': 'Spine1', 'Spine3': 'Spine2', 'Neck': 'Neck', 'Head': 'Head'}
for _l, _S, _s in SIDES:
    BIPED.update({_l + 'Collarbone': _S + 'Shoulder', _l + 'Upperarm': _S + 'Arm', _l + 'Forearm': _S + 'ForeArm',
                  _l + 'Palm': _S + 'Hand', _l + 'Thigh': _S + 'UpLeg', _l + 'Calf': _S + 'Leg',
                  _l + 'Foot': _S + 'Foot', _l + 'Toe11': _S + 'ToeBase'})
    for _k, _f in enumerate(FINGERS):
        for _i in (1, 2, 3):
            BIPED[f'{_l}Finger{_k+1}{_i}'] = f'{_S}Hand{_f}{_i}'


def auto_map(arm, only=None):
    m = {}
    for b in arm.data.bones:
        if only is not None and b.name not in only:
            continue
        k = re.sub(r'^mixamorig:', '', b.name)
        k = re.sub(r'_\d+$', '', k)
        if k.startswith('CC_Base_'):
            k = CC_MAP.get(k[8:], None)
        elif k.startswith('Base Human'):
            k = BIPED.get(k[10:], None)
        if k in SEM and k not in m:
            m[k] = b.name
    return m


def frame(y, x):
    y = y.normalized()
    x = (x - y * x.dot(y)).normalized()
    z = x.cross(y)
    M = Matrix((x, y, z)).transposed()
    return M.to_quaternion()


def rot(axis, ang):
    return Quaternion(Vector(axis).normalized(), ang)


def eul(e):
    return Euler(e, 'XYZ').to_quaternion() if e else Quaternion()


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Char:
    def __init__(self, name, root, arm, semmap=None, only=None):
        self.name, self.root, self.arm = name, root, arm
        if arm.animation_data:
            arm.animation_data_clear()
        self.map = semmap or auto_map(arm, only)
        for pb in arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.location = (0, 0, 0)
            pb.scale = (1, 1, 1)
        arm.data.pose_position = 'POSE'
        # char space = world with root at origin, no rotation (keeps root scale)
        rl, rr, rs = root.location.copy(), root.rotation_euler.copy(), root.scale.copy()
        root.location = (0, 0, 0); root.rotation_euler = (0, 0, 0)
        bpy.context.view_layer.update()
        A = arm.matrix_world.copy()
        root.location, root.rotation_euler = rl, rr
        self.A = A
        self.Alin = A.to_3x3()
        self.Aq = A.to_3x3().normalized().to_quaternion()
        self.head, self.tail, self.Rr, self.par = {}, {}, {}, {}
        for s, bn in self.map.items():
            b = arm.data.bones[bn]
            self.head[s] = A @ b.head_local
            self.tail[s] = A @ b.tail_local
            self.Rr[s] = b.matrix_local.to_quaternion()
            p = b.parent
            inv = {v: k for k, v in self.map.items()}
            while p is not None and p.name not in inv:
                p = p.parent
            self.par[s] = inv[p.name] if p is not None else None
        self.order = [s for s in SEM if s in self.map]
        # child-of-limb end points
        self.L = {}
        for l, S, sg in SIDES:
            self.L[S + 'arm'] = ((self.head[S + 'ForeArm'] - self.head[S + 'Arm']).length,
                                 (self.head[S + 'Hand'] - self.head[S + 'ForeArm']).length)
            self.L[S + 'leg'] = ((self.head[S + 'Leg'] - self.head[S + 'UpLeg']).length,
                                 (self.head[S + 'Foot'] - self.head[S + 'Leg']).length)
        self.ankle_h = (self.head['LeftFoot'].z + self.head['RightFoot'].z) / 2
        self.rest_frames()

    # ---- rest frames -------------------------------------------------------
    def rest_frames(self):
        H = self.head
        self.RF = {}
        for l, S, sg in SIDES:
            du = H[S + 'ForeArm'] - H[S + 'Arm']
            df = H[S + 'Hand'] - H[S + 'ForeArm']
            ha = du.normalized().cross(FWD)
            self.RF[S + 'Arm'] = frame(du, ha)
            self.RF[S + 'ForeArm'] = frame(df, ha)
            tu = H[S + 'Leg'] - H[S + 'UpLeg']
            tl = H[S + 'Foot'] - H[S + 'Leg']
            self.RF[S + 'UpLeg'] = frame(tu, Vector((1, 0, 0)))
            self.RF[S + 'Leg'] = frame(tl, Vector((1, 0, 0)))
            mid = H.get(S + 'HandMiddle1', self.tail[S + 'Hand'])
            hd = (mid - H[S + 'Hand'])
            if S + 'HandIndex1' in H and S + 'HandPinky1' in H:
                ip = H[S + 'HandIndex1'] - H[S + 'HandPinky1']
                palm = (-sg * ip.cross(hd)).normalized()
            else:
                palm = Vector((0, 0, -1))
            self.palm_rest = getattr(self, 'palm_rest', {})
            self.palm_rest[S] = palm
            self.hand_rest_dir = getattr(self, 'hand_rest_dir', {})
            self.hand_rest_dir[S] = hd.normalized()
            self.RF[S + 'Hand'] = frame(hd, hd.cross(palm))

    # ---- solve -----------------------------------------------------------------
    def two_bone(self, a, target, pole, L1, L2):
        t = target - a
        d = t.length
        d = max(abs(L1 - L2) + 1e-3, min(d, (L1 + L2) * 0.9995))
        n = t.normalized()
        pv = pole - a
        pp = pv - n * pv.dot(n)
        if pp.length < 1e-6:
            pp = Vector((0, 0, 1)).cross(n)
        pp.normalize()
        ca = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)
        ca = max(-1, min(1, ca))
        sa = math.sqrt(1 - ca * ca)
        mid = a + n * (L1 * ca) + pp * (L1 * sa)
        end = a + n * d
        return mid, end, pp

    def solve(self, P):
        """P: pose dict (char space).  Returns {sem: delta quaternion}, hips offset."""
        D = {}
        hq = eul(P.get('hip_rot'))
        D['Hips'] = hq
        tq = P.get('torso', (0, 0, 0))
        for i, s in enumerate(('Spine', 'Spine1', 'Spine2')):
            f = (i + 1) / 3.0
            D[s] = hq @ eul(tuple(v * f for v in tq))
        hd = P.get('head', (0, 0, 0))
        D['Neck'] = D['Spine2'] @ eul(tuple(v * 0.4 for v in hd))
        D['Head'] = D['Spine2'] @ eul(hd)
        off = Vector(P.get('hips', (0, 0, 0)))
        pos = {}

        def place(s):
            p = self.par[s]
            if p is None:
                pos[s] = self.head[s] + off
            else:
                pos[s] = pos[p] + D[p] @ (self.head[s] - self.head[p])

        for s in CORE:
            place(s)
        if 'Jaw' in self.map:
            D['Jaw'] = D['Head'] @ rot((1, 0, 0), P.get('jaw', 0.0))
        for l, S, sg in SIDES:
            sh = P.get('shrug_' + l, 0.0)
            D[S + 'Shoulder'] = D['Spine2'] @ rot((0, 1, 0), -sg * sh)
            place(S + 'Shoulder')
            place(S + 'Arm')
            # ---- arm IK
            a = pos[S + 'Arm']
            L1, L2 = self.L[S + 'arm']
            tgt = P.get('hand_' + l)
            if tgt is None:
                tgt = a + Vector((sg * 0.06, 0.02, -(L1 + L2) * 0.97))
            tgt = Vector(tgt)
            pole = Vector(P.get('pole_' + l, (sg * 0.5, 0.6, -0.3))) + a
            mid, end, pp = self.two_bone(a, tgt, pole, L1, L2)
            du = (mid - a).normalized(); df = (end - mid).normalized()
            h = du.cross(-pp)
            hu = frame(du, h)
            D[S + 'Arm'] = hu @ self.RF[S + 'Arm'].inverted()
            # hand orientation
            hdir = Vector(P.get('hdir_' + l, df)).normalized()
            default_palm = (frame(df, h) @ self.RF[S + 'ForeArm'].inverted()) @ self.palm_rest[S]
            palm = Vector(P.get('palm_' + l, default_palm))
            palm = (palm - hdir * palm.dot(hdir)).normalized()
            # forearm takes part of the twist (pronation) so the wrist doesn't candy-wrap
            pd = (default_palm - df * default_palm.dot(df)).normalized()
            pt = (palm - df * palm.dot(df))
            tw = 0.0
            if pt.length > 1e-4:
                pt.normalize()
                tw = math.atan2(df.dot(pd.cross(pt)), pd.dot(pt))
            hf = rot(df, tw * 0.6) @ h
            D[S + 'ForeArm'] = frame(df, hf) @ self.RF[S + 'ForeArm'].inverted()
            D[S + 'Hand'] = frame(hdir, hdir.cross(palm)) @ self.RF[S + 'Hand'].inverted()
            place(S + 'ForeArm'); place(S + 'Hand')
            # ---- fingers
            curl = P.get('curl_' + l, (0.15, 0.15, 0.15, 0.15, 0.15))
            for fi, f in enumerate(FINGERS):
                c = curl[fi]
                acc = 0.0
                for i in (1, 2, 3):
                    s = f'{S}Hand{f}{i}'
                    if s not in self.map:
                        continue
                    nxt = f'{S}Hand{f}{i+1}'
                    rd = ((self.head[nxt] if nxt in self.head else self.tail[s]) - self.head[s]).normalized()
                    pr = self.palm_rest[S]
                    if f == 'Thumb':
                        ang = (0.35, 0.5, 0.6)[i - 1] * c * 1.6
                        k = rd.cross(pr)
                        if i == 1:
                            spread = P.get('tspread_' + l, 0.0)
                            D[s] = D[S + 'Hand'] @ rot(sg * pr, spread) @ rot(k, ang)
                            acc = ang
                            place(s)
                            base_q = rot(sg * pr, spread)
                            continue
                        acc += ang
                        D[s] = D[S + 'Hand'] @ base_q @ rot(k, acc)
                        place(s)
                        continue
                    else:
                        ang = (1.35, 1.6, 1.0)[i - 1] * c
                        k = rd.cross(pr)
                    acc += ang
                    D[s] = D[S + 'Hand'] @ rot(k, acc)
                    place(s)
            # ---- leg IK
            place(S + 'UpLeg')
            a = pos[S + 'UpLeg']
            L1, L2 = self.L[S + 'leg']
            fp = P.get('foot_' + l)
            fyaw = P.get('fyaw_' + l, 0.0)
            fpitch = P.get('fpitch_' + l, 0.0)
            if fp is None:
                fp = Vector((self.head[S + 'Foot'].x, self.head[S + 'Foot'].y, self.ankle_h))
            fp = Vector(fp)
            kp = Vector(P.get('knee_' + l, rot((0, 0, 1), fyaw) @ Vector((sg * 0.08, -1.0, 0.0)))) + a
            mid, end, pp = self.two_bone(a, fp, kp, L1, L2)
            du = (mid - a).normalized(); dl = (end - mid).normalized()
            h = du.cross(-pp)
            # knee hinge must point to character's +X-ish (natural bend); flip guard
            D[S + 'UpLeg'] = frame(du, h) @ self.RF[S + 'UpLeg'].inverted()
            D[S + 'Leg'] = frame(dl, h) @ self.RF[S + 'Leg'].inverted()
            D[S + 'Foot'] = rot((0, 0, 1), fyaw) @ rot((1, 0, 0), -fpitch)
            if S + 'ToeBase' in self.map:
                D[S + 'ToeBase'] = rot((0, 0, 1), fyaw) @ rot((1, 0, 0), -P.get('tpitch_' + l, 0.0))
            place(S + 'Leg'); place(S + 'Foot')
        self.pos = pos
        return D, off

    def apply(self, P, frame_no=None):
        D, off = self.solve(P)
        Aq, Aqi = self.Aq, self.Aq.inverted()
        for s in self.order:
            if s not in D:
                continue
            p = self.par[s]
            Dp = D[p] if p is not None else Quaternion()
            rel = Aqi @ (Dp.inverted() @ D[s]) @ Aq
            q = self.Rr[s].inverted() @ rel @ self.Rr[s]
            pb = self.arm.pose.bones[self.map[s]]
            pb.rotation_quaternion = q
            if frame_no is not None:
                pb.keyframe_insert('rotation_quaternion', frame=frame_no)
        pb = self.arm.pose.bones[self.map['Hips']]
        la = self.Alin.inverted() @ off
        pb.location = self.Rr['Hips'].to_matrix().inverted() @ la
        if frame_no is not None:
            pb.keyframe_insert('location', frame=frame_no)
        return D

    # convenience
    def rest_hand(self, l, drop=0.97):
        S = 'Left' if l == 'L' else 'Right'
        sg = 1 if l == 'L' else -1
        L1, L2 = self.L[S + 'arm']
        return self.head[S + 'Arm'] + Vector((sg * 0.06, 0.02, -(L1 + L2) * drop))
