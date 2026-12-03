"""helpers for the scene 10-11 shot scripts: store/street build + light, props held in hands (Child Of to the hand
bone), hand-offs between hands (IK on the mocap arm to a meeting point, fingers auto-gripped), finger poses."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../scripts')
import cast1011                                    # noqa: registers the new roles before shot34 loads cast34
from shot34 import *                               # noqa
import shot34
# Actor.solve() already low-passes the spine/neck/head (smooth_upper) BEFORE props are fitted to the hands;
# shot34.finish()'s extra smooth_heads() pass ran AFTER the fitting and moved hands (and the props on them) by 1-3 cm
shot34.smooth_heads = lambda *a, **k: None
import grip34
import props1011 as P
from sets1011 import *                             # noqa
from build import area as _area, world as _world, upright, ps1
from mathutils import Quaternion
import faces

SHOTS10 = {'1': (0.00, 2.60), '2': (2.60, 6.90), '3': (6.90, 10.80), '4a': (10.80, 12.70), '4b': (12.70, 15.30)}
SHOTS11 = {}
def shot_range(table, n, last):
    a, b = table[n]; return fr(a), (fr(b) - 1 if n != last else fr(b))

def light_store():
    _world((0.9, 0.92, 0.95), 0.45)
    for x in (-3, 1, 5): _area((x, 0, 3.6), (0, 0, 0), 3.0, 110, (1.0, 0.97, 0.92))

def hb(a, side):
    return [b.name for b in a.pose.bones if mocap.canonical(b.name) == side + 'Hand'][0]

def hand_mat(a, side, f):
    sc = bpy.context.scene; sc.frame_set(f); bpy.context.view_layer.update()
    return a.matrix_world @ a.pose.bones[hb(a, side)].matrix

def attach(o, a, side, f, world):
    """Child Of o -> a's hand; o's world matrix at frame f becomes `world` (Matrix 4x4, metres, no scale)."""
    con = o.constraints.new('CHILD_OF'); con.target = a; con.subtarget = hb(a, side)
    con.inverse_matrix = hand_mat(a, side, f).inverted()
    o.matrix_basis = world
    return o

def in_hand(a, side, f, off=(0.0, 0.13, -0.02), rz=90.0, rx=0.0):
    """world matrix for an object held in a's hand at frame f: offset in the hand bone's frame (Y = to the fingers,
    -Z = palm side), rotated rz about the hand Z (bills: long side along the fingers)."""
    Mh = hand_mat(a, side, f); Mn = Matrix.LocRotScale(Mh.translation, Mh.to_quaternion(), None)
    return Mn @ Matrix.Translation(off) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(rx), 4, 'X')

def show(objs, f_on, f_off=None):
    """visible from f_on (inclusive) to f_off (exclusive); constant keys."""
    for o in objs:
        for f, v in ((0, True), (f_on, False)) + (((f_off, True),) if f_off else ()):
            o.hide_render = v; o.hide_viewport = v
            o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

def window(n, f0, a, b, ramp=6):
    """weights [n] (frame index from f0): 0 -> 1 over `ramp` frames before a, 1 on a..b, back to 0 over ramp after b."""
    w = np.zeros(n)
    for i in range(n):
        f = f0 + i
        if f < a: w[i] = ease(1 - (a - f) / ramp) if a - f < ramp else 0.0
        elif f <= b: w[i] = 1.0
        else: w[i] = ease(1 - (f - b) / ramp) if f - b < ramp else 0.0
    return w

def person_masked(role, items, start_frame, at, heading, floor_z=0.0, lower_start=1.0, smooth=1.5):
    """like shot34.person(), but the clip(s) drive ONLY the upper body (spine, neck, head, arms, hands); hips and
    legs come from the calm standing clip idle_still (several CMU action takes stand with the feet ~3.4 hip-widths
    apart, which looks like a split on our characters). UPDATES 2026-11-29: mask the bones a clip shouldn't drive."""
    arm, ms, ex = load_role(role)
    arm.location = (at[0], at[1], floor_z); bpy.context.view_layer.update()
    sU = mocap.Sequence(fps=FPS)
    for it in items: sU.add(**it)
    rU = mocap.apply(arm, sU, start_frame=start_frame, at=at, heading=heading, floor_z=floor_z)
    n = len(rU.M)
    sL = mocap.Sequence(fps=FPS); sL.add('idle_still', start=lower_start, end=min(11.3, lower_start + n / FPS + 0.3))
    if lower_start + n / FPS + 0.3 > 11.3: sL.add('idle_still', start=1.0, end=1.0 + (lower_start + n / FPS + 0.3 - 11.3) + 0.6, blend=0.5)
    res = mocap.apply(arm, sL, start_frame=start_frame, at=at, heading=heading, floor_z=floor_z)
    T = res.T; n = min(n, len(res.M))
    low = {T.map['Hips']}
    for side in ('Left', 'Right'):
        d = {T.map[side + 'UpLeg']}
        for j in T.order:
            if T.parent[j] in d: d.add(j)
        low |= d
    up = [j for j in range(res.M.shape[1]) if j not in low]
    M = res.M[:n].copy(); M[:, up] = rU.M[:n, up]; res.hips = res.hips[:n].copy()
    lo_i = sorted(low)                                   # calm stance: hips + legs held in ONE planted pose (no foot slide)
    M[:, lo_i] = M[n // 2, lo_i][None]; res.hips[:] = res.hips[n // 2][None]; res.M = M
    res.frames = (start_frame, start_frame + n - 1)
    if smooth:
        Ms = mocap.smooth(res.M[:, up], smooth)          # upper body only: hips/legs keep the clip's foot plants
        for k in range(len(Ms)):
            for j in range(Ms.shape[1]):
                u_, _, vt = np.linalg.svd(Ms[k, j]); Ms[k, j] = u_ @ vt
        res.M[:, up] = Ms
    shot34.clamp_wrists(res); mocap.write_action(T, res.M, res.hips, start_frame, res.action.name)
    res.floor_z = floor_z; mocap.fix_floor(arm, res, tol=0.002)
    settle(arm, ms, res, floor_z)
    upright(arm, range(res.frames[0], res.frames[1] + 1))
    return arm, ms, ex, res

def settle(arm, ms, res, floor_z, tol=0.002):
    """standing people: if the soles hover above the floor on every frame (some rigs' retarget leaves the
    hips too high), lower the whole body so the lowest sole touches the floor."""
    sc = bpy.context.scene; lows = []
    for f in range(res.frames[0], res.frames[1] + 1, 4):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); m = 9.0
        for o in ms:
            e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
            m = min(m, min((mw @ v.co).z for v in me.vertices)); e.to_mesh_clear()
        lows.append(m)
    off = min(lows) - floor_z - tol
    if off > 0.004:
        print('SETTLE', arm.name, 'lowered %.3f' % off)
        res.hips = res.hips - np.array([0, 0, off]); mocap.write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)

class Actor:
    """a person from mocap + its IK requests; call solve() once all requests are in."""
    def __init__(self, role, items, f0, at, heading, floor_z=0.0, mask=True):
        if mask: self.a, self.ms, self.ex, self.res = person_masked(role, items, f0, at, heading, floor_z)
        else:
            self.a, self.ms, self.ex, self.res = person(role, items, f0, at, heading, floor_z)
            settle(self.a, self.ms, self.res, floor_z); upright(self.a, range(self.res.frames[0], self.res.frames[1] + 1))
        print('ACTOR', role, 'frames', self.res.frames)
        self.f0 = f0; self.reqs = []; self.role = role; self.nods = []; self._P = None
    def P(self):
        if self._P is None: self._P = mocap.target_fk(self.res.T, self.res.M, self.res.hips)
        return self._P
    def nod(self, at, count=1, deg=6.0, cycle=0.6):
        self.nods.append((at, count, deg, cycle))
    def tilt(self, a, b, deg, ramp=8):
        """small head pitch (chin up = negative deg) held between frames a..b, eased in/out (neck 40% / head 60%)."""
        self.nods.append(('tilt', a, b, deg, ramp))
    def wrist(self, side, f):
        return self.P()[f - self.f0, self.res.T.map[side + 'Hand']]
    def shoulder(self, side, f):
        return self.P()[f - self.f0, self.res.T.map[side + 'Arm']]
    def reach(self, side, a, b, target, fingers=None, palm=None, ramp=6):
        self.reqs.append((side, a, b, None if target is None else np.array(target, float), fingers, palm, ramp))
    def orient(self, side, a, b, fingers, palm, ramp=6):
        self.reach(side, a, b, None, fingers, palm, ramp)
    def solve(self):
        T = self.res.T; n = len(self.res.M)
        for side in ('Left', 'Right'):
            rq = [r for r in self.reqs if r[0] == side]
            if not rq: continue
            self._P = None; P = self.P(); tgt = P[:, T.map[side + 'Hand']].copy(); wsum = np.zeros(n)
            Yw = np.zeros((n, 3)); Pw = np.zeros((n, 3)); wo = np.zeros(n)
            for _, a, b, t, fing, palm, ramp in rq:
                w = window(n, self.f0, a, b, ramp)
                if t is not None:
                    t = np.broadcast_to(t, (n, 3))
                    tgt = tgt * (1 - w[:, None]) + t * w[:, None]; wsum = np.maximum(wsum, w)
                if fing is not None:
                    Yw = Yw * (1 - w[:, None]) + np.array(fing, float) * w[:, None]
                    Pw = Pw * (1 - w[:, None]) + np.array(palm, float) * w[:, None]; wo = np.maximum(wo, w)
            if wsum.max() > 0: self.res.M = mocap.arm_ik(T, self.res.M, self.res.hips, side, tgt, P)
            if wo.max() > 0:
                Yw[wo == 0] = (1, 0, 0); Pw[wo == 0] = (0, 0, -1)
                self.res.M = grip34.orient_hand(T, self.res.M, side, Yw, Pw, wo)
        shot34.clamp_wrists(self.res)
        smooth_pose(self.res)
        for nd in self.nods:
            if nd[0] == 'tilt':
                _, a_, b_, d_, r_ = nd; T_ = self.res.T; M_ = self.res.M; P_ = mocap.target_fk(T_, M_, self.res.hips)
                w_ = window(len(M_), self.f0, a_, b_, r_)
                side_ = P_[:, T_.map['LeftUpLeg']] - P_[:, T_.map['RightUpLeg']]
                for bone, share in (('Neck', 0.4), ('Head', 0.6)):
                    ib = T_.j(bone)
                    if ib is None: continue
                    R_ = mocap.rot_axis(side_, np.radians(d_ * share) * w_)
                    desc = {ib}
                    for i in T_.order:
                        if T_.parent[i] in desc: desc.add(i)
                    for i in desc: M_[:, i] = R_ @ M_[:, i]
                self.res.M = M_
            else:
                at, c, d, cy = nd; mocap.nod(self.a, self.res, at, count=c, deg=d, cycle=cy, fps=FPS)
        self._P = None
        mocap.write_action(T, self.res.M, self.res.hips, self.f0, self.res.action.name)
        upright(self.a, range(self.res.frames[0], self.res.frames[1] + 1))
        smooth_upper(self.a)
        free_fingers(self.a, self.f0)

RELAX = {'Index': 20, 'Middle': 25, 'Ring': 30, 'Pinky': 35, 'Thumb': 8}

def free_fingers(a, f0, curls=RELAX):
    """write_action keys every finger bone on every frame, which would override single-frame finger poses and
    grips between their keys. Drop those finger keys (mocap has no finger data) and key one relaxed hand (10.3)."""
    act = a.animation_data.action; names = {bn for side in ('Left', 'Right') for _, ch in grip34.bones(a, side) for bn in ch}
    for fc in [fc for fc in act.fcurves if any('"%s"' % n in fc.data_path for n in names)]: act.fcurves.remove(fc)
    for side in ('Left', 'Right'): finger_pose(a, side, f0, curls)

def finger_pose(a, side, f, curls):
    """curls: {'Index': deg, 'Middle': .., 'Ring': .., 'Pinky': .., 'Thumb': ..} on all 3 joints (CLAUDE.md 10.2)."""
    for F, ch in grip34.bones(a, side):
        d = curls.get(F, 20.0)
        for k, bn in enumerate(ch):
            pb = a.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'
            dd = d * (0.6 if F == 'Thumb' else (1.0, 0.9, 0.6)[k])
            pb.rotation_quaternion = Quaternion(Vector((1, 0, 0)), math.radians(dd)); pb.keyframe_insert('rotation_quaternion', frame=f, group='grip')

def ps1_set(set_objs):
    ms = [o for o in set_objs if o.type == 'MESH']
    ps1.textures(ms, 256); ps1.wobble(ms)

def _mn(a, side, f):
    Mh = hand_mat(a, side, f); return Matrix.LocRotScale(Mh.translation, Mh.to_quaternion(), None)

def take(o, a, side, S, W, off, rz=90.0, rx=0.0, n=6):
    """receiver's copy o: Child Of a's hand from frame S where its world matrix is W (= where the giver held it);
    over n frames it slides into the receiver's own grip (offset `off`, rotations rz/rx in the hand frame)."""
    con = o.constraints.new('CHILD_OF'); con.target = a; con.subtarget = hb(a, side)
    con.inverse_matrix = hand_mat(a, side, S).inverted()
    MnS = _mn(a, side, S)
    O0 = MnS.inverted() @ W
    O1 = off if isinstance(off, Matrix) else Matrix.Translation(off) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(rx), 4, 'X')
    l0, q0, _ = O0.decompose(); l1, q1, _ = O1.decompose()
    o.rotation_mode = 'QUATERNION'
    for i in range(n + 1):
        k = ease(i / n); O = Matrix.LocRotScale(l0.lerp(l1, k), q0.slerp(q1, k), None)
        B = MnS @ O; lb, qb, _ = B.decompose()
        o.location = lb; o.rotation_quaternion = qb
        o.keyframe_insert('location', frame=S + i); o.keyframe_insert('rotation_quaternion', frame=S + i)
    return o


# ---------------- lip-sync from the voice ----------------
_ENV = {}
def voice_env(path):
    """RMS of the voice per video frame (24 fps), normalised to the loudest frame."""
    if path not in _ENV:
        import subprocess
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', '24000', '-'], capture_output=True, check=True).stdout
        v = np.frombuffer(raw, np.float32); hop = 1000
        e = np.array([np.sqrt((v[i:i + hop] ** 2).mean()) for i in range(0, len(v) - hop, hop)])
        e = np.convolve(e, [0.25, 0.5, 0.25], 'same'); _ENV[path] = e / e.max()
    return _ENV[path]

def lipsync(ms, path, f_a, f_b, t_src, base='neutral', half='talk half', full='talk', gain=1.0, hold=2):
    """key mouth faces on frames f_a..f_b from the voice envelope starting at voice time t_src (seconds):
    quiet -> base, medium -> half-open, loud -> open; each mouth shape held >= `hold` frames (no flicker)."""
    e = voice_env(path); last, lastf = None, -99
    for f in range(f_a, f_b + 1):
        i = int(round((t_src + (f - f_a) / FPS) * FPS))
        lv = e[i] * gain if 0 <= i < len(e) else 0.0
        nm = full if lv > 0.42 else (half if lv > 0.13 else base)
        if nm != last and f - lastf >= hold:
            faces.key(ms, f, nm); last, lastf = nm, f
    faces.key(ms, f_b + 1, base)

def smooth_pose(res, sigma=1.6, skip=('Hips',)):
    """CLAUDE.md 10.12F / UPDATES jitter scan: low-pass every bone's global rotation over time (Gaussian, sigma in
    frames) after IK / orient / wrist clamps, so no joint shakes frame to frame. Hips (root) left as is."""
    T, M = res.T, res.M; n = len(M); r = int(3 * sigma) + 1
    if n < 2 * r + 2: return
    skip_i = {T.map[b] for b in skip if b in T.map}
    for leg in ('LeftUpLeg', 'RightUpLeg'):              # legs stay exactly as foot-planted (no sliding)
        if leg in T.map: skip_i.add(T.map[leg])
    for i in T.order:
        if T.parent[i] in skip_i and T.parent[i] != T.map.get('Hips'): skip_i.add(i)
    for i in range(M.shape[1]):
        if i in skip_i: continue
        q = mocap.mat_to_quat(M[:, i])
        for t in range(1, n):
            if (q[t] * q[t - 1]).sum() < 0: q[t] *= -1
        pad = np.concatenate([2 * q[:1] - q[r:0:-1], q, 2 * q[-1:] - q[-2:-r - 2:-1]])
        qs = mocap.smooth(pad, sigma)[r:r + n]; qs /= np.linalg.norm(qs, axis=1, keepdims=True)
        M[:, i] = mocap.quat_to_mat(qs)
    res.M = M

def seat(root, parts, a, side, f0, f1, target=0.0012, sigma=0.8, rad=0.22, fade=(0, 0), passes=4, avoid=()):
    for _ in range(passes): _seat(root, parts, a, side, f0, f1, target, sigma, rad, fade, avoid)

def _seat(root, parts, a, side, f0, f1, target, sigma, rad, fade, avoid=()):
    """UPDATES 2026-11-29 grips: the held object touches the hand skin (0-3 mm) on every held frame. After the
    fingers are fitted, measure the hand-to-object gap per frame on the evaluated meshes and move the object
    (in its Child Of space) toward the nearest hand point by gap - target; offsets smoothed over time."""
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; ms = [o for o in sc.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' and m.object == a for m in o.modifiers)]
    hn = hb(a, side); deltas = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        V, Pp = [], []
        for o in parts:
            if o.type != 'MESH': continue
            e = o.evaluated_get(dg); me = e.to_mesh(); M_ = o.matrix_world; b = len(V)
            V += [M_ @ v.co for v in me.vertices]; Pp += [[b + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
        t = BVHTree.FromPolygons(V, Pp); hw = a.matrix_world @ a.pose.bones[hn].head; best = (9.0, None, None); deep = (0.0, None)
        solid = any(min(o.dimensions) > 0.012 for o in parts if o.type == 'MESH')    # has a body (cap crown, roll...)    # own size: thin bills/leaves/cards -> gap only
        for o in ms:
            e = o.evaluated_get(dg); me = e.to_mesh(); M_ = o.matrix_world
            for v in me.vertices:
                p = M_ @ v.co
                if (p - hw).length > rad: continue
                loc, nrm, _, d = t.find_nearest(p)
                if loc is None: continue
                if solid and d > 0.0005 and _inside(t, p):     # hand skin INSIDE the object (3-ray parity, as the QA scan): push it off
                    if 0.03 > d > deep[0]: deep = (d, (p - loc).normalized())   # move the surface past p: no normals needed
                elif d < best[0]: best = (d, p, loc)
            e.to_mesh_clear()
        push = Vector()                                  # other people's hands (avoid=[armatures]) must not dip into it either
        if solid and avoid:
            c0 = sum(V, Vector()) / len(V); R = max((v - c0).length for v in V) + 0.01; dv = (0.0, None)
            for o in [o for o in sc.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' and m.object in avoid for m in o.modifiers)]:
                e = o.evaluated_get(dg); me = e.to_mesh(); M_ = o.matrix_world
                for v in me.vertices:
                    p = M_ @ v.co
                    if (p - c0).length > R: continue
                    loc, nrm, _, d = t.find_nearest(p)
                    if loc is not None and 0.03 > d > max(dv[0], 0.0003) and _inside(t, p): dv = (d, (p - loc).normalized())
                e.to_mesh_clear()
            if dv[1] is not None: push = dv[1] * (dv[0] + 0.0015)
        d, p, loc = best; tg = target if solid else max(target, 0.0025)
        if deep[1] is not None and deep[0] > 0.0005: deltas.append(np.array(deep[1] * (deep[0] + target)))
        else: deltas.append(np.zeros(3) if p is None or d <= tg + 0.0004 else np.array((p - loc).normalized() * (d - tg)))
        deltas[-1] = deltas[-1] + np.array(push)
    D = np.array(deltas); r = int(3 * sigma) + 1
    if len(D) > 2 * r + 2:
        pad = np.concatenate([D[:1].repeat(r, 0), D, D[-1:].repeat(r, 0)]); D = mocap.smooth(pad, sigma)[r:r + len(D)]
    n = len(D); w = np.ones(n)                       # fade the correction to 0 at hand-off ends (no pop between copies)
    if fade[0]: w[:fade[0]] = np.linspace(0, 1, fade[0] + 1)[:-1]
    if fade[1]: w[n - fade[1]:] = np.linspace(1, 0, fade[1] + 1)[1:]
    D = D * w[:, None]
    con = [c for c in root.constraints if c.type == 'CHILD_OF'][0]; base = []
    for f in range(f0, f1 + 1):                      # read every frame's own basis BEFORE writing any key
        sc.frame_set(f); base.append((root.matrix_basis.translation.copy(), (hand_mat(a, side, f) @ con.inverse_matrix).to_3x3().inverted()))
    for k, f in enumerate(range(f0, f1 + 1)):
        root.location = base[k][0] + base[k][1] @ Vector(D[k]); root.keyframe_insert('location', frame=f)
    print('SEAT', root.name, 'max move %.1f mm' % (np.linalg.norm(D, axis=1).max() * 1000))

def smooth_upper(a, sigma=1.6):
    """last pass after nods / upright: Gaussian low-pass on the keyed rotation channels of every upper-body bone
    (spine, neck, head, arms; not hips/legs, which keep their foot plants) - removes single-frame pops."""
    act = a.animation_data.action
    for pb in a.pose.bones:
        c = mocap.canonical(pb.name) or ''
        if c == 'Hips' or 'Leg' in c or 'Foot' in c or 'Toe' in c or 'Hand' in c and any(F in c for F in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')): continue
        fcs = [act.fcurves.find('pose.bones["%s"].rotation_quaternion' % pb.name, index=i) for i in range(4)]
        if any(fc is None for fc in fcs) or len(fcs[0].keyframe_points) < 8: continue
        f0 = int(fcs[0].keyframe_points[0].co[0]); f1 = int(fcs[0].keyframe_points[-1].co[0])
        q = np.array([[fc.evaluate(f) for fc in fcs] for f in range(f0, f1 + 1)])
        for t in range(1, len(q)):
            if (q[t] * q[t - 1]).sum() < 0: q[t] *= -1
        r = int(3 * sigma) + 1
        if len(q) < 2 * r + 2: continue
        pad = np.concatenate([2 * q[:1] - q[r:0:-1], q, 2 * q[-1:] - q[-2:-r - 2:-1]])
        qs = mocap.smooth(pad, sigma)[r:r + len(q)]; qs /= np.linalg.norm(qs, axis=1, keepdims=True)
        for i, fc in enumerate(fcs):
            fc.keyframe_points.clear(); fc.keyframe_points.add(len(qs))
            fc.keyframe_points.foreach_set('co', np.stack([np.arange(f0, f1 + 1), qs[:, i]], 1).ravel().astype(np.float32))
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
            fc.update()

def _inside(t, p):
    """point inside a closed mesh BVH: odd hit count on all three rays (same test as the QA scan)."""
    votes = 0
    for dvec in (Vector((0, 0, 1)), Vector((1, 0.13, 0.07)), Vector((-0.2, -1, 0.11))):
        n, o = 0, Vector(p)
        for _ in range(40):
            h = t.ray_cast(o, dvec)
            if h[0] is None: break
            n += 1; o = h[0] + dvec * 1e-4
        votes += n % 2
    return votes == 3

def set_near(items):
    """spacing-scan exceptions for intended reaches (hand-offs, handshake, high-five): [[arm_a, arm_b, f0, f1], ...]"""
    import json
    sc = bpy.context.scene; sc['near'] = json.dumps(json.loads(sc.get('near', '[]')) + [list(i) for i in items])
