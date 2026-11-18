"""Animation helpers: pose tracks, idle motion, camera shots."""
import bpy, math
from mathutils import Vector, Quaternion
import rig, common

FPS = 30


def ease(t, kind='smooth'):
    t = max(0.0, min(1.0, t))
    if kind == 'linear':
        return t
    if kind == 'out':
        return 1 - (1 - t) ** 3
    if kind == 'in':
        return t ** 3
    if kind == 'expo_out':
        return 1 - 2 ** (-10 * t) if t < 1 else 1.0
    return t * t * (3 - 2 * t)


def lerp(a, b, u):
    if a is None:
        return b
    if b is None:
        return a
    if isinstance(a, (int, float)):
        return a + (b - a) * u
    if isinstance(a, Vector):
        return a.lerp(Vector(b), u)
    return tuple(x + (y - x) * u for x, y in zip(a, b))


class Track:
    """Keyed pose overrides: keys = [(time_s, {param: value}, ease)]."""
    def __init__(self):
        self.keys = []

    def key(self, t, ease_kind='smooth', **p):
        p = {k: (Vector(v) if (isinstance(v, (tuple, list)) and len(v) == 3 and (k.startswith('hand_') or k.startswith('foot_') or k == 'hips')) else v)
             for k, v in p.items()}
        self.keys.append((t, p, ease_kind))
        self.keys.sort(key=lambda k: k[0])
        return self

    def at(self, t):
        out = {}
        names = set()
        for _, p, _ in self.keys:
            names |= set(p)
        for n in names:
            ks = [(kt, p[n], e) for kt, p, e in self.keys if n in p]
            if t <= ks[0][0]:
                out[n] = ks[0][1]; continue
            if t >= ks[-1][0]:
                out[n] = ks[-1][1]; continue
            for (t0, v0, _), (t1, v1, e1) in zip(ks, ks[1:]):
                if t0 <= t <= t1:
                    u = ease((t - t0) / (t1 - t0), e1)
                    out[n] = lerp(v0, v1, u)
                    break
        return out


def idle(c, t, seed=0.0, amount=1.0):
    """Natural standing idle: breathing, slow weight shift, relaxed arms with a tiny sway."""
    br = math.sin(2 * math.pi * (t * 0.28 + seed))
    sw = math.sin(2 * math.pi * (t * 0.11 + seed * 1.7))
    a = amount
    hipx = 0.012 * sw * a
    P = {
        'hips': Vector((hipx, 0, -0.008 + 0.003 * br * a)),
        'hip_rot': (0, -0.02 * sw * a, 0.03 * sw * a),
        'torso': (0.015 * br * a, 0.015 * sw * a, -0.02 * sw * a),
        'head': (0.02 * br * a, 0, 0.03 * sw * a),
        'hand_L': c.rest_hand('L', 0.965) + Vector((0.025 + 0.004 * br, -0.03 + 0.01 * sw, 0.004 * br)),
        'hand_R': c.rest_hand('R', 0.965) + Vector((-0.025 - 0.004 * br, -0.03 - 0.01 * sw, 0.004 * br)),
        'curl_L': (0.25, 0.3, 0.35, 0.4, 0.45), 'curl_R': (0.25, 0.3, 0.35, 0.4, 0.45),
        'palm_L': Vector((-1, 0.15, 0)), 'palm_R': Vector((1, 0.15, 0)),
        'shrug_L': 0.0, 'shrug_R': 0.0,
        'foot_L': Vector((c.head['LeftFoot'].x + 0.02, c.head['LeftFoot'].y, c.ankle_h)), 'fyaw_L': 0.12,
        'foot_R': Vector((c.head['RightFoot'].x - 0.02, c.head['RightFoot'].y - 0.03, c.ankle_h)), 'fyaw_R': -0.12,
    }
    return P


def bake(c, f0, f1, pose_fn):
    """pose_fn(t, frame) -> pose dict.  Keys every frame."""
    for f in range(f0, f1 + 1):
        c.apply(pose_fn(f / FPS, f), frame_no=f)


def key_root(c, f, loc, yaw_deg):
    c.root.location = Vector(loc) + getattr(c, 'offset', Vector())
    c.root.rotation_euler = (0, 0, math.radians(yaw_deg))
    c.root.keyframe_insert('location', frame=f)
    c.root.keyframe_insert('rotation_euler', frame=f)


def constant_keys(obj):
    if obj.animation_data and obj.animation_data.action:
        import sets
        for fc in sets.fcurves(obj.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT'


def key_shape(sk, f, v):
    sk.value = v
    sk.keyframe_insert('value', frame=f)


# --------------------------------------------------------------------- camera
def catmull(p0, p1, p2, p3, u):
    u2, u3 = u * u, u * u * u
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3)


class Shot:
    """Camera shot from frame f0 to f1 through control points (time fraction, loc, target, lens)."""
    def __init__(self, f0, f1, pts, ease_kind='smooth', roll=None):
        self.f0, self.f1, self.pts, self.ease = f0, f1, pts, ease_kind
        self.roll = roll

    def eval(self, f):
        u = ease((f - self.f0) / max(1, (self.f1 - self.f0)), self.ease)
        ts = [p[0] for p in self.pts]
        k = 0
        while k < len(ts) - 2 and u > ts[k + 1]:
            k += 1
        t0, t1 = ts[k], ts[k + 1]
        w = (u - t0) / max(1e-6, (t1 - t0))
        w = max(0, min(1, w))
        def g(i, j):
            i = max(0, min(len(self.pts) - 1, i))
            return Vector(self.pts[i][j])
        loc = catmull(g(k - 1, 1), g(k, 1), g(k + 1, 1), g(k + 2, 1), w)
        tgt = catmull(g(k - 1, 2), g(k, 2), g(k + 1, 2), g(k + 2, 2), w)
        lens = self.pts[k][3] + (self.pts[k + 1][3] - self.pts[k][3]) * w
        roll = self.roll(u) if self.roll else 0.0
        return loc, tgt, lens, roll


def bake_camera(cam, shots, whips=()):
    """shots: list of Shot.  whips: list of (f0, f1, yaw_deg, pitch_deg) fast pans added on top."""
    for sh in shots:
        for f in range(sh.f0, sh.f1 + 1):
            loc, tgt, lens, roll = sh.eval(f)
            for (w0, w1, dyaw, dpitch) in whips:
                if w0 <= f <= w1:
                    u = (f - w0) / max(1, (w1 - w0))
                    d = (tgt - loc)
                    yaw = math.radians(dyaw) * ease(u, 'in')
                    pitch = math.radians(dpitch) * ease(u, 'in')
                    d = Quaternion((0, 0, 1), yaw) @ d
                    d.z += d.length * math.sin(pitch)
                    tgt = loc + d
            common.look_at(cam, loc, tgt, roll)
            cam.data.lens = lens
            cam.keyframe_insert('location', frame=f)
            cam.keyframe_insert('rotation_euler', frame=f)
            cam.data.keyframe_insert('lens', frame=f)


def cut_keys(obj, cut_frames):
    import sets
    cut = set(cut_frames)
    for idb in (obj, obj.data):
        if idb.animation_data and idb.animation_data.action:
            for fc in sets.fcurves(idb.animation_data.action):
                for k in fc.keyframe_points:
                    k.interpolation = 'CONSTANT' if int(round(k.co[0])) in cut else 'LINEAR'


# --------------------------------------------------------------------- walking
class Path:
    def __init__(self, pts, ground=None):
        self.p = [Vector(p) for p in pts]
        self.seg = [(self.p[i + 1] - self.p[i]).length for i in range(len(self.p) - 1)]
        self.L = sum(self.seg)
        self.ground = ground or (lambda x, y: 0.0)

    def at(self, s):
        s = max(0.0, min(self.L, s))
        for i, l in enumerate(self.seg):
            if s <= l or i == len(self.seg) - 1:
                u = s / l if l > 0 else 0
                p = self.p[i].lerp(self.p[i + 1], min(1, u))
                d = (self.p[i + 1] - self.p[i]).normalized()
                return p, d
            s -= l


def heading_yaw(d):
    return math.atan2(d.x, -d.y)


def walk(c, path, t, t0, t1, step=0.36, lift=0.09, arm_swing=0.16, bounce=0.022, ease_kind='smooth',
         strut=0.0, root_ground=None):
    """Returns (pose, root_loc, yaw).  Feet are planted in world space (no sliding)."""
    u = (t - t0) / (t1 - t0)
    u = max(0.0, min(1.0, u))
    s = path.L * ease(u, ease_kind)
    root, d = path.at(s)
    yaw = heading_yaw(d)
    phi = s / (2 * step)
    P = {}
    rq = Quaternion((0, 0, 1), -yaw)
    hw = 0.10
    foot_rel = {}
    moving = 0.0 < u < 1.0
    for l, off, sg in (('L', 0.0, 1), ('R', 0.5, -1)):
        x = phi + off
        k = math.floor(x)
        w = x - k
        def plant(kk):
            dd = (kk - off + 0.275) * 2 * step
            dd = max(-0.45 * step, min(path.L + 0.45 * step, dd))
            p, dir_ = path.at(dd)
            side = Vector((dir_.y, -dir_.x, 0)) * (-sg)   # character's left = +X when facing -Y
            q = p + Vector((-dir_.y, dir_.x, 0)) * (sg * hw)
            return q
        swing_g = None
        if w < 0.55 or not moving:
            fp = plant(k); lz = 0.0; pitch = 0.0
        else:
            v = (w - 0.55) / 0.45
            vv = ease(v)
            p0_, p1_ = plant(k), plant(k + 1)
            fp = p0_.lerp(p1_, vv)
            lz = lift * math.sin(math.pi * v)
            pitch = -0.45 * math.sin(math.pi * min(1, v * 1.6)) * (1 - v) + 0.15 * math.sin(math.pi * v)
            g0_, g1_ = path.ground(p0_.x, p0_.y), path.ground(p1_.x, p1_.y)
            if g0_ != g1_:
                # clear every step in between: stay at the higher level, drop/climb only near the end
                hi = max(g0_, g1_, path.ground(fp.x, fp.y))
                drop = ease(max(0.0, (v - 0.6) / 0.4))
                swing_g = hi + (g1_ - hi) * drop if g1_ < hi else hi
        if not moving:
            # settle: both feet under the body
            p_end, dir_ = path.at(s)
            fp = p_end + Vector((-dir_.y, dir_.x, 0)) * (sg * hw)
        gz = path.ground(fp.x, fp.y) if swing_g is None else swing_g
        rel = rq @ (fp - root)
        rg = (root_ground or path.ground)(root.x, root.y)
        P['foot_' + l] = Vector((rel.x, rel.y, c.ankle_h + gz - rg + lz))
        P['fpitch_' + l] = pitch
        P['fyaw_' + l] = 0.0
        foot_rel[l] = rel.y
    amp = 1.0 if moving else 0.0
    P['hips'] = Vector((0.018 * math.sin(2 * math.pi * phi) * amp, 0.0,
                        (-0.012 - bounce * 0.5 * (1 - math.cos(4 * math.pi * phi))) * amp + (-0.01 if moving else 0)))
    P['hip_rot'] = (0.0, 0.0, 0.07 * math.sin(2 * math.pi * phi) * amp)
    P['torso'] = (0.04 * amp - 0.06 * strut, 0.0, -0.09 * math.sin(2 * math.pi * phi) * amp)
    P['head'] = (0.0, 0.0, 0.02 * math.sin(2 * math.pi * phi) * amp)
    for l, sg in (('L', 1), ('R', -1)):
        hr = c.rest_hand(l, 0.95) + Vector((sg * 0.03, 0, 0))
        sw = -foot_rel[l] / (step * 1.1) * arm_swing
        sw = max(-arm_swing, min(arm_swing, sw)) * (1.0 if moving else 0.0)
        P['hand_' + l] = hr + Vector((0, sw, 0.04 * abs(sw) / max(1e-3, arm_swing)))
        P['curl_' + l] = (0.3, 0.35, 0.4, 0.45, 0.5)
        P['palm_' + l] = Vector((-sg, 0.2, 0))
    root3 = Vector((root.x, root.y, (root_ground or path.ground)(root.x, root.y)))
    return P, root3, yaw


def key_root_raw(c, f, loc, yaw):
    c.root.location = Vector(loc) + getattr(c, 'offset', Vector())
    c.root.rotation_euler = (0, 0, yaw)
    c.root.keyframe_insert('location', frame=f)
    c.root.keyframe_insert('rotation_euler', frame=f)


def key_visible(objs, ranges, nf):
    for o in objs:
        o.hide_render = True
        o.keyframe_insert('hide_render', frame=0)
        for a, b in ranges:
            o.hide_render = False; o.keyframe_insert('hide_render', frame=a)
            o.hide_render = True; o.keyframe_insert('hide_render', frame=b + 1)


def hold(obj, c, sem, f0, f1, offset=None):
    """Glue obj to a bone (world transform keyed every frame).  offset = bone^-1 @ obj at f0 if None."""
    S = bpy.context.scene
    pb = c.arm.pose.bones[c.map[sem]]
    S.frame_set(f0); bpy.context.view_layer.update()
    M0 = c.arm.matrix_world @ pb.matrix
    if offset is None:
        offset = M0.inverted() @ obj.matrix_world
    obj.rotation_mode = 'QUATERNION'
    for f in range(f0, f1 + 1):
        S.frame_set(f)
        M = c.arm.matrix_world @ pb.matrix @ offset
        loc, rq, sc = M.decompose()
        obj.location = loc; obj.rotation_quaternion = rq
        obj.keyframe_insert('location', frame=f); obj.keyframe_insert('rotation_quaternion', frame=f)
    return offset


def bone_world(c, sem):
    pb = c.arm.pose.bones[c.map[sem]]
    return c.arm.matrix_world @ pb.matrix
