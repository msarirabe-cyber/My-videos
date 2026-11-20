"""
mocap.py - put CMU motion-capture clips onto any humanoid rig in Blender.

    import sys; sys.path.insert(0, "/path/to/My-videos/mocap")
    import mocap
    arm = mocap.find_armature(root_object)          # the character's armature
    seq = mocap.Sequence(fps=30)
    seq.add("walk", start=0.5, end=3.0)             # clip name from clips.csv
    seq.add("wave", blend=0.4)                      # 0.4 s cross-fade
    seq.add("sit_down_get_up", end=4.0, blend=0.5)
    res = mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=0)
    report = mocap.check(arm, res, obstacles=[chair])   # collisions / floor / joints

What it does
  * reads the cgspeed CMU BVH files in clips/ (Y-up, frame 0 = T-pose)
  * maps CMU joints onto the target bones by name (Mixamo, Mixamo-with-suffix
    like Sketchfab exports "mixamorig:Hips_94", Rigify/UE/Unity aliases)
  * world-space rotation transfer relative to both rigs' T-poses: the target's
    own rest pose is swung onto the source T-pose limb directions first, so a
    rig resting in an A-pose (Cool Man) and a T-pose rig (Mr Man) both work
  * hips translation is scaled by leg length
  * clips are concatenated in source space with heading/position alignment and
    a smooth cross-fade (quaternion slerp + root lerp)
  * foot planting: contact detection, contact points locked (floor-level ones
    snapped to the floor), analytic two-bone leg IK, smooth in/out blending,
    hips lowered when a leg can't reach - so feet don't slide
  * arm-through-body fix: forearms/hands pushed out of the torso capsule
  * checks: self-intersection (capsules), floor penetration (real skinned mesh),
    penetration into props (BVH tree, signed), knee/elbow hyper-extension
Only numpy + Blender's bundled Python are needed.
"""
import os, re, csv, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS_DIR = os.path.join(HERE, "clips")

# --------------------------------------------------------------------------
# small rotation helpers (rotation matrices [...,3,3], quats w,x,y,z)
# --------------------------------------------------------------------------
def rot_axis(axis, ang):
    """ang array [...]; axis 'X'|'Y'|'Z' or 3-vector"""
    ang = np.asarray(ang, float)
    c, s = np.cos(ang), np.sin(ang)
    if isinstance(axis, str):
        o, z = np.ones_like(ang), np.zeros_like(ang)
        if axis == 'X':
            m = [[o, z, z], [z, c, -s], [z, s, c]]
        elif axis == 'Y':
            m = [[c, z, s], [z, o, z], [-s, z, c]]
        else:
            m = [[c, -s, z], [s, c, z], [z, z, o]]
        return np.moveaxis(np.array(m), [0, 1], [-2, -1])
    k = np.asarray(axis, float)
    k = k / (np.linalg.norm(k, axis=-1, keepdims=True) + 1e-12)
    K = np.zeros(k.shape[:-1] + (3, 3))
    K[..., 0, 1], K[..., 0, 2] = -k[..., 2], k[..., 1]
    K[..., 1, 0], K[..., 1, 2] = k[..., 2], -k[..., 0]
    K[..., 2, 0], K[..., 2, 1] = -k[..., 1], k[..., 0]
    s = s[..., None, None]; c = c[..., None, None]
    return np.eye(3) + s * K + (1 - c) * (K @ K)


def swing(a, b):
    """rotation matrix taking direction a onto direction b (minimal arc)"""
    a = np.asarray(a, float); b = np.asarray(b, float)
    a = a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)
    b = b / (np.linalg.norm(b, axis=-1, keepdims=True) + 1e-12)
    ax = np.cross(a, b)
    s = np.linalg.norm(ax, axis=-1)
    c = np.clip((a * b).sum(-1), -1, 1)
    ang = np.arctan2(s, c)
    # anti-parallel fallback axis
    alt = np.cross(a, np.array([1.0, 0, 0]))
    alt2 = np.cross(a, np.array([0, 1.0, 0]))
    alt = np.where((np.linalg.norm(alt, axis=-1) < 1e-6)[..., None], alt2, alt)
    ax = np.where((s < 1e-8)[..., None], alt, ax)
    return rot_axis(ax, ang)


def mat_to_quat(m):
    m = np.asarray(m, float)
    q = np.empty(m.shape[:-2] + (4,))
    t = m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2]
    w = np.sqrt(np.maximum(0, 1 + t)) / 2
    x = np.sqrt(np.maximum(0, 1 + m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2])) / 2
    y = np.sqrt(np.maximum(0, 1 - m[..., 0, 0] + m[..., 1, 1] - m[..., 2, 2])) / 2
    z = np.sqrt(np.maximum(0, 1 - m[..., 0, 0] - m[..., 1, 1] + m[..., 2, 2])) / 2
    x = np.copysign(x, m[..., 2, 1] - m[..., 1, 2])
    y = np.copysign(y, m[..., 0, 2] - m[..., 2, 0])
    z = np.copysign(z, m[..., 1, 0] - m[..., 0, 1])
    q[..., 0], q[..., 1], q[..., 2], q[..., 3] = w, x, y, z
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def quat_to_mat(q):
    q = q / np.linalg.norm(q, axis=-1, keepdims=True)
    w, x, y, z = q[..., 0], q[..., 1], q[..., 2], q[..., 3]
    m = np.empty(q.shape[:-1] + (3, 3))
    m[..., 0, 0] = 1 - 2 * (y * y + z * z); m[..., 0, 1] = 2 * (x * y - z * w); m[..., 0, 2] = 2 * (x * z + y * w)
    m[..., 1, 0] = 2 * (x * y + z * w); m[..., 1, 1] = 1 - 2 * (x * x + z * z); m[..., 1, 2] = 2 * (y * z - x * w)
    m[..., 2, 0] = 2 * (x * z - y * w); m[..., 2, 1] = 2 * (y * z + x * w); m[..., 2, 2] = 1 - 2 * (x * x + y * y)
    return m


def slerp_mats(a, b, w):
    """blend rotation matrices a->b with weight w (broadcast)"""
    qa, qb = mat_to_quat(a), mat_to_quat(b)
    d = (qa * qb).sum(-1, keepdims=True)
    qb = np.where(d < 0, -qb, qb)
    d = np.abs(d)
    w = np.asarray(w, float)[..., None]
    th = np.arccos(np.clip(d, -1, 1))
    sn = np.sin(th)
    small = sn < 1e-6
    wa = np.where(small, 1 - w, np.sin((1 - w) * th) / np.where(small, 1, sn))
    wb = np.where(small, w, np.sin(w * th) / np.where(small, 1, sn))
    return quat_to_mat(wa * qa + wb * qb)


def smooth(x, sigma, axis=0):
    """gaussian smoothing along axis (edge-padded)"""
    if sigma <= 0:
        return x
    r = int(3 * sigma) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    x = np.moveaxis(np.asarray(x, float), axis, 0)
    pad = np.concatenate([np.repeat(x[:1], r, 0), x, np.repeat(x[-1:], r, 0)])
    out = sum(k[i] * pad[i:i + len(x)] for i in range(2 * r + 1))
    return np.moveaxis(out, 0, axis)


def yaw_of(m):
    """heading angle of a rig whose forward is -Y, from a rotation matrix"""
    f = m @ np.array([0, -1.0, 0])
    return math.atan2(f[0], -f[1]) if np.ndim(f) == 1 else np.arctan2(f[..., 0], -f[..., 1])


# --------------------------------------------------------------------------
# BVH
# --------------------------------------------------------------------------
C_YUP_TO_ZUP = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])  # bvh (x,y,z) -> blender (x,-z,y)


class BVH:
    def __init__(self, path):
        self.names, self.parents, self.offsets, self.channels = [], [], [], []
        ends = {}
        toks = open(path).read().split('MOTION')
        stack, cur = [], -1
        lines = toks[0].splitlines()
        i = 0
        while i < len(lines):
            p = lines[i].split()
            if not p:
                i += 1; continue
            if p[0] in ('ROOT', 'JOINT'):
                self.names.append(p[1]); self.parents.append(cur)
                self.offsets.append(None); self.channels.append([])
                cur = len(self.names) - 1
            elif p[0] == 'End':
                # End Site: remember offset for the end bone direction
                j = i + 1
                while 'OFFSET' not in lines[j]:
                    j += 1
                ends[cur] = np.array([float(v) for v in lines[j].split()[1:4]])
                depth = 0
                while True:
                    if '{' in lines[i]: depth += 1
                    if '}' in lines[i]:
                        depth -= 1
                        if depth == 0: break
                    i += 1
            elif p[0] == '{':
                stack.append(cur)
            elif p[0] == '}':
                stack.pop(); cur = self.parents[cur] if cur >= 0 else -1
                # pop to parent of block
            elif p[0] == 'OFFSET':
                self.offsets[cur] = np.array([float(v) for v in p[1:4]])
            elif p[0] == 'CHANNELS':
                self.channels[cur] = p[2:]
            i += 1
        mot = toks[1].splitlines()
        ft = [l for l in mot if l.startswith('Frame Time')][0]
        self.frame_time = float(ft.split()[-1])
        k = mot.index(ft)
        data = np.array([[float(v) for v in l.split()] for l in mot[k + 1:] if l.strip()])
        self.ends = ends
        self.offsets = np.array(self.offsets)
        self.idx = {n: j for j, n in enumerate(self.names)}
        # local rotations / root translation
        F, J = len(data), len(self.names)
        rot = np.tile(np.eye(3), (F, J, 1, 1))
        root_pos = np.zeros((F, 3))
        c = 0
        for j in range(J):
            R = np.tile(np.eye(3), (F, 1, 1))
            for ch in self.channels[j]:
                v = data[:, c]; c += 1
                if ch.endswith('position'):
                    root_pos[:, 'XYZ'.index(ch[0])] = v
                else:
                    R = R @ rot_axis(ch[0], np.radians(v))
            rot[:, j] = R
        C = C_YUP_TO_ZUP
        self.local = C @ rot @ C.T                      # [F,J,3,3] blender frame
        self.root_pos = root_pos @ C.T
        self.off = self.offsets @ C.T
        self.end_off = {j: C @ v for j, v in ends.items()}

    def fk(self, local, root_pos):
        F, J = local.shape[:2]
        W = np.empty_like(local); P = np.empty((F, J, 3))
        for j in range(J):
            p = self.parents[j]
            if p < 0:
                W[:, j] = local[:, j]; P[:, j] = root_pos + self.off[j]
            else:
                W[:, j] = W[:, p] @ local[:, j]
                P[:, j] = P[:, p] + np.einsum('fij,j->fi', W[:, p], self.off[j])
        return W, P


_bvh_cache = {}


def load_clip(name):
    path = name if name.endswith('.bvh') else os.path.join(CLIPS_DIR, name + '.bvh')
    if path not in _bvh_cache:
        _bvh_cache[path] = BVH(path)
    return _bvh_cache[path]


def clip_index():
    with open(os.path.join(HERE, 'clips.csv')) as f:
        return list(csv.DictReader(f))


# --------------------------------------------------------------------------
# Sequencing / blending (in source space)
# --------------------------------------------------------------------------
class Sequence:
    """Chain clips with heading/position alignment and cross-fades."""

    def __init__(self, fps=30):
        self.fps = fps
        self.items = []

    def add(self, clip, start=0.0, end=None, blend=0.3, speed=1.0, hold=0.0, turn=0.0):
        """clip: name in clips/; start/end seconds within the clip (T-pose frame
        excluded); blend: cross-fade seconds with the previous item; speed:
        playback rate; hold: freeze the last frame for N seconds; turn: extra
        heading change (degrees, + = left) applied to this item."""
        self.items.append(dict(clip=clip, start=start, end=end, blend=blend,
                               speed=speed, hold=hold, turn=turn))
        return self

    def build(self):
        out_local, out_root, marks = None, None, []
        ref = None
        for it in self.items:
            b = load_clip(it['clip'])
            if ref is None:
                ref = b
            src_fps = 1.0 / b.frame_time
            n_src = len(b.local) - 1
            s0 = it['start'] * src_fps
            s1 = n_src - 1 if it['end'] is None else min(n_src - 1, it['end'] * src_fps)
            n = max(2, int(round((s1 - s0) / src_fps * self.fps / it['speed'])) + 1)
            t = np.linspace(s0, s1, n) + 1          # +1 skips the T-pose frame
            i0 = np.floor(t).astype(int); i1 = np.minimum(i0 + 1, len(b.local) - 1)
            w = t - i0
            loc = slerp_mats(b.local[i0], b.local[i1], w[:, None])
            root = b.root_pos[i0] * (1 - w[:, None]) + b.root_pos[i1] * w[:, None]
            if it['hold'] > 0:
                k = int(it['hold'] * self.fps)
                loc = np.concatenate([loc, np.repeat(loc[-1:], k, 0)])
                root = np.concatenate([root, np.repeat(root[-1:], k, 0)])
            hips = b.idx['Hips']
            if out_local is None:
                # start: heading 0 (facing -Y), hips at x=y=0
                yaw = yaw_of(loc[0, hips])
                Rz = rot_axis('Z', -yaw + math.radians(it['turn']))
                loc[:, hips] = Rz @ loc[:, hips]
                root = (root - root[0] * [1, 1, 0]) @ Rz.T
                out_local, out_root = loc, root
                marks.append((0, len(loc)))
                continue
            nb = int(round(it['blend'] * self.fps))
            nb = max(1, min(nb, len(out_local) - 1, len(loc) - 1))
            a = len(out_local) - nb                  # frame where the new clip starts
            # align new clip's first frame to the previous clip's frame a
            yaw_prev = yaw_of(out_local[a, hips]); yaw_new = yaw_of(loc[0, hips])
            Rz = rot_axis('Z', yaw_prev - yaw_new + math.radians(it['turn']))
            loc = loc.copy()
            loc[:, hips] = Rz @ loc[:, hips]
            root = (root - root[0] * [1, 1, 0]) @ Rz.T + out_root[a] * [1, 1, 0]
            # cross-fade
            w = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, nb + 2)[1:-1])
            blend_loc = slerp_mats(out_local[a:], loc[:nb], w[:, None])
            blend_root = out_root[a:] * (1 - w[:, None]) + root[:nb] * w[:, None]
            # keep hips height of the new clip but continuous xy
            out_local = np.concatenate([out_local[:a], blend_loc, loc[nb:]])
            out_root = np.concatenate([out_root[:a], blend_root, root[nb:]])
            marks.append((a, len(out_local)))
        return ref, out_local, out_root, marks


# --------------------------------------------------------------------------
# Target skeleton
# --------------------------------------------------------------------------
CANON = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head',
         'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand',
         'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand',
         'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase',
         'RightUpLeg', 'RightLeg', 'RightFoot', 'RightToeBase']

# target canonical bone <- CMU/cgspeed joint (world rotation transfer)
SRC_FOR = {'Hips': 'Hips', 'Spine': 'LowerBack', 'Spine1': 'Spine', 'Spine2': 'Spine1',
           'Neck': 'Neck1', 'Head': 'Head'}
for s in ('Left', 'Right'):
    for b in ('Shoulder', 'Arm', 'ForeArm', 'Hand', 'UpLeg', 'Leg', 'Foot', 'ToeBase'):
        SRC_FOR[s + b] = s + b
# limb bones whose rest direction is swung onto the source T-pose direction
# (target bone -> (target child, source joint, source child))
SWING = {}
for s in ('Left', 'Right'):
    SWING[s + 'Arm'] = (s + 'ForeArm', s + 'Arm', s + 'ForeArm')
    SWING[s + 'ForeArm'] = (s + 'Hand', s + 'ForeArm', s + 'Hand')
    SWING[s + 'Hand'] = (s + 'HandMiddle1', s + 'Hand', s + 'HandIndex1')
    SWING[s + 'UpLeg'] = (s + 'Leg', s + 'UpLeg', s + 'Leg')
    SWING[s + 'Leg'] = (s + 'Foot', s + 'Leg', s + 'Foot')

# a few aliases for non-Mixamo rigs (lower-case, punctuation stripped)
ALIASES = {
    'pelvis': 'Hips', 'hip': 'Hips', 'root_hips': 'Hips',
    'spine01': 'Spine', 'spine02': 'Spine1', 'spine03': 'Spine2', 'chest': 'Spine1', 'upperchest': 'Spine2',
    'neck01': 'Neck', 'neck': 'Neck', 'head': 'Head',
    'claviclel': 'LeftShoulder', 'clavicler': 'RightShoulder', 'shoulderl': 'LeftShoulder', 'shoulderr': 'RightShoulder',
    'upperarml': 'LeftArm', 'upperarmr': 'RightArm', 'lowerarml': 'LeftForeArm', 'lowerarmr': 'RightForeArm',
    'forearml': 'LeftForeArm', 'forearmr': 'RightForeArm', 'handl': 'LeftHand', 'handr': 'RightHand',
    'thighl': 'LeftUpLeg', 'thighr': 'RightUpLeg', 'upperlegl': 'LeftUpLeg', 'upperlegr': 'RightUpLeg',
    'calfl': 'LeftLeg', 'calfr': 'RightLeg', 'shinl': 'LeftLeg', 'shinr': 'RightLeg', 'lowerlegl': 'LeftLeg', 'lowerlegr': 'RightLeg',
    'footl': 'LeftFoot', 'footr': 'RightFoot', 'balll': 'LeftToeBase', 'ballr': 'RightToeBase', 'toel': 'LeftToeBase', 'toer': 'RightToeBase',
    'leftupperarm': 'LeftArm', 'rightupperarm': 'RightArm', 'leftlowerarm': 'LeftForeArm', 'rightlowerarm': 'RightForeArm',
    'leftupperleg': 'LeftUpLeg', 'rightupperleg': 'RightUpLeg', 'leftlowerleg': 'LeftLeg', 'rightlowerleg': 'RightLeg',
    'lefttoes': 'LeftToeBase', 'righttoes': 'RightToeBase',
}


def canonical(name):
    """'mixamorig:LeftArm_011' -> 'LeftArm'; 'upper_arm.L' -> 'LeftArm' (alias)"""
    n = re.sub(r'^.*?:', '', name)          # namespace (mixamorig:, mixamorig1:)
    n = re.sub(r'_\d+$', '', n)             # Sketchfab/GLTF numeric suffix
    if n in CANON or re.match(r'^(Left|Right)Hand(Thumb|Index|Middle|Ring|Pinky)\d$', n) or n.endswith('_End'):
        return n
    k = re.sub(r'[^a-z0-9]', '', n.lower().replace('def', ''))
    return ALIASES.get(k, n)


class Target:
    """rest data of a Blender armature, in WORLD space (meters)"""

    def __init__(self, arm):
        import bpy
        self.arm = arm
        W = np.array(arm.matrix_world)
        self.W = W
        sc = np.linalg.norm(W[:3, :3], axis=0)
        self.Rw = W[:3, :3] / sc
        self.scale = sc.mean()
        bones = list(arm.data.bones)
        self.bnames = [b.name for b in bones]
        self.bi = {n: i for i, n in enumerate(self.bnames)}
        self.parent = [self.bi[b.parent.name] if b.parent else -1 for b in bones]
        self.Rl = np.array([np.array(b.matrix_local)[:3, :3] for b in bones])     # armature space
        self.Hl = np.array([np.array(b.matrix_local)[:3, 3] for b in bones])
        self.R = self.Rw @ self.Rl                                                 # world rest rot
        self.H = (W[:3, :3] @ self.Hl.T).T + W[:3, 3]                              # world rest heads
        self.map = {}
        for i, n in enumerate(self.bnames):
            c = canonical(n)
            if c not in self.map:
                self.map[c] = i
        missing = [c for c in CANON if c not in self.map and c not in ('Spine2', 'Neck', 'LeftShoulder', 'RightShoulder', 'LeftToeBase', 'RightToeBase')]
        if missing:
            raise RuntimeError(f'{arm.name}: could not map bones {missing}. Bones: {self.bnames[:40]}')
        self.order = []          # parents before children
        seen = set()
        def visit(i):
            if i in seen: return
            if self.parent[i] >= 0: visit(self.parent[i])
            seen.add(i); self.order.append(i)
        for i in range(len(bones)): visit(i)

    def j(self, c):
        return self.map.get(c)

    def head(self, c):
        return self.H[self.map[c]]


# --------------------------------------------------------------------------
# Retarget
# --------------------------------------------------------------------------
def _finger_curl(T):
    """local basis rotations giving a relaxed hand"""
    basis = {}
    for side, sgn in (('Left', 1), ('Right', -1)):
        h = T.j(side + 'Hand'); i1 = T.j(side + 'HandIndex1'); p1 = T.j(side + 'HandPinky1')
        if h is None or i1 is None or p1 is None:
            continue
        n = sgn * np.cross(T.H[i1] - T.H[h], T.H[p1] - T.H[h])
        n /= np.linalg.norm(n) + 1e-9
        for f, angs in (('Index', (18, 28, 18)), ('Middle', (22, 30, 18)), ('Ring', (26, 32, 18)),
                        ('Pinky', (30, 32, 18)), ('Thumb', (5, 12, 10))):
            for k in (1, 2, 3):
                b = T.j(f'{side}Hand{f}{k}'); c = T.j(f'{side}Hand{f}{k + 1}')
                if b is None or c is None:
                    continue
                d = T.H[c] - T.H[b]
                if np.linalg.norm(d) < 1e-6:
                    continue
                ax = np.cross(n, d) if f != 'Thumb' else np.cross(n, d) * 0.6 + n * 0.0
                Rk = rot_axis(ax, math.radians(angs[k - 1]))
                basis[b] = T.R[b].T @ Rk @ T.R[b]
    return basis


def retarget(T, src, local, root):
    """returns per-frame world rotations M[F,B,3,3] for every target bone and
    hips world position [F,3] (heading 0, start at x=y=0, uncorrected height)"""
    F = len(local)
    W, P = src.fk(local, root)
    W0, P0 = src.fk(src.local[:1], src.root_pos[:1])       # T-pose frame
    W0, P0 = W0[0], P0[0]
    si = src.idx
    # leg-length scale
    def leglen_src(s):
        return np.linalg.norm(P0[si[s + 'Leg']] - P0[si[s + 'UpLeg']]) + np.linalg.norm(P0[si[s + 'Foot']] - P0[si[s + 'Leg']])
    def leglen_tgt(s):
        return np.linalg.norm(T.head(s + 'Leg') - T.head(s + 'UpLeg')) + np.linalg.norm(T.head(s + 'Foot') - T.head(s + 'Leg'))
    scale = (leglen_tgt('Left') + leglen_tgt('Right')) / (leglen_src('Left') + leglen_src('Right'))
    A = {}
    for b, (tc, sj, sc) in SWING.items():
        ib, ic = T.j(b), T.j(tc)
        if ib is None or ic is None or sj not in si or sc not in si:
            continue
        dt = T.H[ic] - T.H[ib]
        ds = P0[si[sc]] - P0[si[sj]]
        A[ib] = swing(dt, ds)
    M = np.empty((F, len(T.bnames), 3, 3))
    curl = _finger_curl(T)
    for i in T.order:
        c = canonical(T.bnames[i])
        s = SRC_FOR.get(c)
        p = T.parent[i]
        if s is not None and s in si and c in T.map and T.map[c] == i:
            D = W[:, si[s]] @ W0[si[s]].T
            M[:, i] = D @ (A.get(i, np.eye(3)) @ T.R[i])
        else:
            B = curl.get(i, np.eye(3))
            if p < 0:
                M[:, i] = T.R[i] @ B
            else:
                M[:, i] = M[:, p] @ (T.R[p].T @ T.R[i] @ B)
    hips_src = P[:, si['Hips']]
    hips = np.empty((F, 3))
    hips[:, :2] = scale * (hips_src[:, :2] - hips_src[:1, :2])
    hips[:, 2] = scale * (hips_src[:, 2] - P0[si['Hips'], 2]) + T.head('Hips')[2]
    # stance width: copying rotations onto a rig with narrower hips pinches the
    # feet together (knock-kneed). Keep the mocap's real lateral foot spacing.
    side_ax = np.einsum('fij,j->fi', W[:, si['Hips']] @ W0[si['Hips']].T, np.array([1.0, 0, 0]))
    Pt = target_fk(T, M, hips)
    for s in ('Left', 'Right'):
        want = scale * ((P[:, si[s + 'Foot']] - hips_src) * side_ax).sum(-1)
        have = ((Pt[:, T.map[s + 'Foot']] - hips) * side_ax).sum(-1)
        tgt = Pt[:, T.map[s + 'Foot']] + side_ax * (want - have)[:, None]
        M = leg_ik(T, M, hips, s, tgt, Pt)
        Pt = target_fk(T, M, hips)
    return M, hips, scale


def target_fk(T, M, hips):
    """world joint (bone head) positions for every bone, [F,B,3]"""
    F, B = M.shape[:2]
    P = np.empty((F, B, 3))
    h = T.map['Hips']
    for i in T.order:
        p = T.parent[i]
        if i == h:
            P[:, i] = hips
        elif p < 0:
            P[:, i] = T.H[i]
        else:
            P[:, i] = P[:, p] + np.einsum('fij,j->fi', M[:, p] @ T.R[p].T, T.H[i] - T.H[p])
    # bones above hips (armature root etc) stay; children of hips moved correctly
    return P


def two_bone_ik(Phip, Pknee, Pank, target, pole_hint):
    """returns new knee position for hip-knee-ankle chain to reach target"""
    a = np.linalg.norm(Pknee - Phip, axis=-1); b = np.linalg.norm(Pank - Pknee, axis=-1)
    d_vec = target - Phip
    d = np.linalg.norm(d_vec, axis=-1)
    d = np.clip(d, np.abs(a - b) + 1e-4, (a + b) * 0.9999)
    u = d_vec / (np.linalg.norm(d_vec, axis=-1, keepdims=True) + 1e-9)
    x = (a * a - b * b + d * d) / (2 * d)
    hgt = np.sqrt(np.maximum(0, a * a - x * x))
    pole = pole_hint - Phip
    pole = pole - (pole * u).sum(-1, keepdims=True) * u
    pole /= np.linalg.norm(pole, axis=-1, keepdims=True) + 1e-9
    knee = Phip + u * x[..., None] + pole * hgt[..., None]
    ank = Phip + u * d[..., None]
    return knee, ank


def leg_ik(T, M, hips, side, target, P=None):
    """two-bone IK on one leg so the ankle (Foot head) reaches target[F,3];
    the foot keeps its world rotation; knee stays in its current plane"""
    if P is None:
        P = target_fk(T, M, hips)
    iu, il, ia = T.map[side + 'UpLeg'], T.map[side + 'Leg'], T.map[side + 'Foot']
    hp, kn, an = P[:, iu], P[:, il], P[:, ia]
    pv = kn - (hp + an) / 2
    # no knock-knees: the knee may not point towards the body's midline
    out = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
    out /= np.linalg.norm(out, axis=-1, keepdims=True) + 1e-9
    if side == 'Right':
        out = -out
    c = (pv * out).sum(-1, keepdims=True)
    pv = pv - np.minimum(c, 0) * out
    pole = kn + pv * 2.0
    new_knee, new_ank = two_bone_ik(hp, kn, an, target, pole)
    M = M.copy()
    R1 = swing(kn - hp, new_knee - hp)
    kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp)
    an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
    R2 = swing(an1 - kn1, new_ank - kn1)
    M[:, iu] = R1 @ M[:, iu]
    M[:, il] = R2 @ R1 @ M[:, il]
    return M


def fix_knees(T, M, hips, min_flex=3.0):
    """CLAUDE.md 10.2: knees never bend backwards. On frames where a knee is
    straight or hyper-extended, bend it forward to `min_flex` degrees with a
    forward knee pole (ankle position kept within ~1 mm)."""
    P = target_fk(T, M, hips)
    fwd = np.cross(P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']], np.array([0, 0, 1.0]))
    fwd[:, 2] = 0; fwd /= np.linalg.norm(fwd, axis=-1, keepdims=True) + 1e-9
    side = np.cross(fwd, np.array([0, 0, 1.0]))
    fixed = 0
    for s in ('Left', 'Right'):
        iu, il, ia = T.map[s + 'UpLeg'], T.map[s + 'Leg'], T.map[s + 'Foot']
        hp, kn, an = P[:, iu], P[:, il], P[:, ia]
        u, v = kn - hp, an - kn
        a, b = np.linalg.norm(u, axis=-1), np.linalg.norm(v, axis=-1)
        flex = np.degrees(np.arcsin(np.clip(-(np.cross(u, v) * side).sum(-1) / (a * b + 1e-9), -1, 1)))
        bad = flex < min_flex
        if not bad.any():
            continue
        fixed += int(bad.sum())
        d = np.sqrt(a * a + b * b + 2 * a * b * np.cos(np.radians(min_flex)))
        dirv = (an - hp) / (np.linalg.norm(an - hp, axis=-1, keepdims=True) + 1e-9)
        tgt = np.where(bad[:, None], hp + dirv * np.minimum(d, np.linalg.norm(an - hp, axis=-1))[:, None], an)
        pole = kn + fwd * 0.5 + (kn - hp) * 0.0
        # keep frames that are fine untouched: IK only changes bad frames
        Mn = leg_ik_pole(T, M, hips, s, tgt, pole, P)
        M = np.where(bad[:, None, None, None], Mn, M)
        P = target_fk(T, M, hips)
    return M, fixed


def leg_ik_pole(T, M, hips, side, target, pole, P=None):
    """two-bone leg IK with an explicit knee pole point"""
    if P is None:
        P = target_fk(T, M, hips)
    iu, il, ia = T.map[side + 'UpLeg'], T.map[side + 'Leg'], T.map[side + 'Foot']
    hp, kn, an = P[:, iu], P[:, il], P[:, ia]
    new_knee, new_ank = two_bone_ik(hp, kn, an, target, pole)
    M = M.copy()
    R1 = swing(kn - hp, new_knee - hp)
    kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp)
    an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
    R2 = swing(an1 - kn1, new_ank - kn1)
    M[:, iu] = R1 @ M[:, iu]
    M[:, il] = R2 @ R1 @ M[:, il]
    return M


def contacts(pos, fps, thr_speed, min_len=3):
    """boolean contact flags from low speed"""
    v = np.linalg.norm(np.gradient(smooth(pos, 1.0), axis=0), axis=-1) * fps
    c = v < thr_speed
    # remove short blips
    out = c.copy()
    i = 0
    while i < len(c):
        j = i
        while j < len(c) and c[j] == c[i]:
            j += 1
        if c[i] and j - i < min_len:
            out[i:j] = False
        if (not c[i]) and j - i < 2 and i > 0 and j < len(c):
            out[i:j] = True
        i = j
    return out


def _intervals(c):
    iv, i = [], 0
    while i < len(c):
        if c[i]:
            j = i
            while j < len(c) and c[j]:
                j += 1
            iv.append((i, j)); i = j
        else:
            i += 1
    return iv


def foot_plant(T, M, hips, fps, floor_z=0.0, blend=4):
    """lock feet during contact; returns (M, hips, info)"""
    P = target_fk(T, M, hips)
    H = np.linalg.norm(T.head('Head') - T.head('LeftFoot')) + 0.1
    thr = 0.12 * H / 1.0       # ~0.2 m/s for a 1.7 m person
    info = {}
    hips = hips.copy()
    rest_ank = {s: T.head(s + 'Foot')[2] - floor_z for s in ('Left', 'Right')}
    rest_ball = {s: (T.head(s + 'ToeBase')[2] - floor_z) if T.j(s + 'ToeBase') is not None else None for s in ('Left', 'Right')}
    # --- ground: put contact feet on the floor
    lows = []
    flags = {}
    for s in ('Left', 'Right'):
        ank = P[:, T.map[s + 'Foot']]
        cf = contacts(ank, fps, thr)
        flags[s] = cf
        hgt = ank[:, 2] - floor_z - rest_ank[s]
        if T.j(s + 'ToeBase') is not None:
            ball = P[:, T.map[s + 'ToeBase']]
            hgt = np.minimum(hgt, ball[:, 2] - floor_z - rest_ball[s])
        lows.append(np.where(cf, hgt, np.inf))
    low = np.minimum(*lows)
    finite = low[np.isfinite(low)]
    if len(finite):
        # ground level = typical height of feet in contact near the floor
        g = np.percentile(finite, 20)
        hips[:, 2] -= g
        info['ground_shift'] = float(g)
    P = target_fk(T, M, hips)
    # --- locks
    targets = {}
    for s in ('Left', 'Right'):
        fa = T.map[s + 'Foot']
        ank = P[:, fa]
        cf = contacts(ank, fps, thr)
        off = np.zeros_like(ank)
        wgt = np.zeros(len(ank))
        slide_before = []
        for (a, b) in _intervals(cf):
            seg = ank[a:b]
            lock = seg.mean(0)
            slide_before.append(np.linalg.norm(seg[:, :2] - lock[:2], axis=-1).max())
            near_floor = (seg[:, 2].min() - floor_z - rest_ank[s]) < 0.06 * H
            tgt = np.repeat(lock[None], b - a, 0)
            if near_floor:
                # flat on the floor, but allow the heel to roll up (toe-off)
                tgt[:, 2] = np.maximum(seg[:, 2], floor_z + rest_ank[s])
            off[a:b] = tgt - seg
            wgt[a:b] = 1
        # ease offsets in/out around contacts
        for (a, b) in _intervals(cf):
            for k in range(1, blend + 1):
                w = 0.5 + 0.5 * math.cos(math.pi * k / (blend + 1))
                if a - k >= 0 and wgt[a - k] < w:
                    off[a - k] = off[a] * w; wgt[a - k] = w
                if b - 1 + k < len(off) and wgt[b - 1 + k] < w:
                    off[b - 1 + k] = off[b - 1] * w; wgt[b - 1 + k] = w
        targets[s] = ank + off
        # never below the floor
        targets[s][:, 2] = np.maximum(targets[s][:, 2], floor_z + rest_ank[s] * 0.9)
        info[s + '_contacts'] = len(_intervals(cf))
        info[s + '_slide_before_cm'] = float(max(slide_before) * 100 / (H / 1.75)) if slide_before else 0.0
        flags[s] = cf
    # --- lower hips where a leg cannot reach
    need = np.zeros(len(hips))
    for s in ('Left', 'Right'):
        hp = P[:, T.map[s + 'UpLeg']]; kn = P[:, T.map[s + 'Leg']]; an = P[:, T.map[s + 'Foot']]
        L = 0.995 * (np.linalg.norm(kn - hp, axis=-1) + np.linalg.norm(an - kn, axis=-1))
        d = targets[s] - hp
        dxy = np.linalg.norm(d[:, :2], axis=-1)
        allowed = np.sqrt(np.maximum(L ** 2 - dxy ** 2, 0))
        need = np.maximum(need, np.maximum(0, -d[:, 2] - allowed))
    # spread the drop over neighbouring frames so it isn't a jerk
    k = 3
    pad = np.concatenate([np.zeros(k), need, np.zeros(k)])
    need = np.max([pad[i:i + len(need)] for i in range(2 * k + 1)], axis=0)
    need = smooth(need, 2.0)
    hips[:, 2] -= need
    info['max_hip_drop_cm'] = float(need.max() * 100 / (H / 1.75))
    P = target_fk(T, M, hips)
    # --- IK
    for s in ('Left', 'Right'):
        M = leg_ik(T, M, hips, s, targets[s], P)
        P = target_fk(T, M, hips)
    # children of feet that are not driven (toe ends) follow automatically
    P = target_fk(T, M, hips)
    for s in ('Left', 'Right'):
        ank = P[:, T.map[s + 'Foot']]
        cf = flags[s]
        sl = [np.linalg.norm(ank[a:b, :2] - ank[a:b, :2].mean(0), axis=-1).max() for a, b in _intervals(cf)]
        info[s + '_slide_after_cm'] = float(max(sl) * 100 / (H / 1.75)) if sl else 0.0
    info['contacts'] = flags
    return M, hips, info


# --------------------------------------------------------------------------
# Self-collision (capsules) + arm fix
# --------------------------------------------------------------------------
SEGMENTS = {  # name: (from bone, to bone)
    'torso': ('Hips', 'Neck'), 'head': ('Head', 'HeadTop_End'),
    'l_upperarm': ('LeftArm', 'LeftForeArm'), 'l_forearm': ('LeftForeArm', 'LeftHand'), 'l_hand': ('LeftHand', 'LeftHandMiddle2'),
    'r_upperarm': ('RightArm', 'RightForeArm'), 'r_forearm': ('RightForeArm', 'RightHand'), 'r_hand': ('RightHand', 'RightHandMiddle2'),
    'l_thigh': ('LeftUpLeg', 'LeftLeg'), 'l_shin': ('LeftLeg', 'LeftFoot'), 'l_foot': ('LeftFoot', 'LeftToeBase'),
    'r_thigh': ('RightUpLeg', 'RightLeg'), 'r_shin': ('RightLeg', 'RightFoot'), 'r_foot': ('RightFoot', 'RightToeBase'),
}
PAIRS = [('l_forearm', 'torso'), ('l_hand', 'torso'), ('r_forearm', 'torso'), ('r_hand', 'torso'),
         ('l_forearm', 'head'), ('r_forearm', 'head'),
         ('l_hand', 'l_thigh'), ('r_hand', 'r_thigh'), ('l_forearm', 'l_thigh'), ('r_forearm', 'r_thigh'),
         ('l_thigh', 'r_thigh'), ('l_shin', 'r_shin'), ('l_foot', 'r_foot'), ('l_shin', 'r_foot'), ('r_shin', 'l_foot')]


def _seg_dist(p1, q1, p2, q2):
    """closest distance between segments, vectorised over frames"""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a = (d1 * d1).sum(-1); e = (d2 * d2).sum(-1); f = (d2 * r).sum(-1)
    c = (d1 * r).sum(-1); b = (d1 * d2).sum(-1)
    den = a * e - b * b
    s = np.where(den > 1e-9, np.clip((b * f - c * e) / np.where(den > 1e-9, den, 1), 0, 1), 0)
    t = (b * s + f) / np.where(e > 1e-9, e, 1)
    s = np.where(t < 0, np.clip(-c / np.where(a > 1e-9, a, 1), 0, 1), np.where(t > 1, np.clip((b - c) / np.where(a > 1e-9, a, 1), 0, 1), s))
    t = np.clip(t, 0, 1)
    return np.linalg.norm((p1 + d1 * s[..., None]) - (p2 + d2 * t[..., None]), axis=-1)


def seg_ends(T, seg, P=None):
    """segment end points (rest, or per-frame if P given)"""
    a, b = SEGMENTS[seg]
    G = T.H if P is None else P
    pa = G[..., T.map[a], :]
    if seg == 'head':
        # HeadTop_End is unreliable on some exports: use the neck->head direction
        n = G[..., T.map['Neck'] if 'Neck' in T.map else T.map['Spine2'], :]
        u = pa - n
        u = u / (np.linalg.norm(u, axis=-1, keepdims=True) + 1e-9)
        H = np.linalg.norm(T.head('Head') - T.head('LeftFoot'))
        return pa, pa + u * 0.12 * H
    pb = G[..., T.map[b], :]
    if seg.endswith('thigh'):
        # the tops of the thighs always touch: start the capsule 35% down
        pa = pa + 0.35 * (pb - pa)
    return pa, pb


def capsule_radii(T):
    """per-segment radius from the skinned mesh in rest pose (40th percentile
    distance of the vertices weighted to that bone, so touching skin is OK)"""
    import bpy
    rad = {}
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' and m.object == T.arm for m in o.modifiers)]
    pts = {}
    for o in meshes:
        mw = np.array(o.matrix_world)
        co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        gname = {g.index: g.name for g in o.vertex_groups}
        for v in o.data.vertices:
            if not v.groups: continue
            g = max(v.groups, key=lambda g: g.weight)
            n = gname.get(g.group)
            if n is None: continue
            pts.setdefault(canonical(n), []).append(co[v.index])
    for seg, (a, b) in SEGMENTS.items():
        if T.j(a) is None or T.j(b) is None:
            continue
        bones = {'torso': ['Hips', 'Spine', 'Spine1', 'Spine2'], 'head': ['Head']}.get(seg, [a])
        P = np.array(sum([pts.get(x, []) for x in bones], []))
        pa, pb = seg_ends(T, seg)
        if len(P) < 10:
            rad[seg] = 0.04; continue
        d = pb - pa
        t = ((P - pa) @ d) / (d @ d)
        mid = P[(t > 0.3) & (t < 0.7)]
        if len(mid) < 10:
            mid = P
        tt = np.clip(((mid - pa) @ d) / (d @ d), 0, 1)
        dist = np.linalg.norm(mid - (pa + tt[:, None] * d), axis=1)
        rad[seg] = float(np.percentile(dist, 35))
    return rad


def self_collisions(T, P, rad, tol=0.01):
    out = {}
    for s1, s2 in PAIRS:
        if s1 not in rad or s2 not in rad:
            continue
        d = _seg_dist(*seg_ends(T, s1, P), *seg_ends(T, s2, P))
        out[(s1, s2)] = (rad[s1] + rad[s2]) - d
    return out


def fix_arms(T, M, hips, rad, max_deg=35, tol=0.005):
    """swing upper arms away from the body on frames where the forearm or hand
    would go inside the torso / thigh capsules"""
    M = M.copy()
    for side, seg in (('Left', 'l'), ('Right', 'r')):
        ia, ife = T.map[side + 'Arm'], T.map[side + 'ForeArm']
        P = target_fk(T, M, hips)
        sh = P[:, ia]
        top = T.map['Neck'] if 'Neck' in T.map else T.map['Head']
        outward = sh - (P[:, T.map['Hips']] + P[:, top]) / 2
        outward[:, 2] = 0
        outward /= np.linalg.norm(outward, axis=-1, keepdims=True) + 1e-9
        ang = np.zeros(len(M))
        for step in range(int(max_deg / 2.5) + 1):
            P = target_fk(T, _abduct(T, M, ia, ife, outward, ang), hips)
            pen = np.zeros(len(M))
            for s1, s2 in PAIRS:
                if s1[0] != seg or s2 not in ('torso', f'{seg}_thigh') or s1 not in rad or s2 not in rad:
                    continue
                d = _seg_dist(*seg_ends(T, s1, P), *seg_ends(T, s2, P))
                pen = np.maximum(pen, (rad[s1] + rad[s2]) - d - tol)
            bad = pen > 0
            if not bad.any() or step == int(max_deg / 2.5):
                break
            ang = ang + np.where(bad, math.radians(2.5), 0)
        if ang.any():
            k = 3   # widen then smooth so the fix eases in and out
            pad = np.concatenate([np.zeros(k), ang, np.zeros(k)])
            ang = smooth(np.max([pad[i:i + len(ang)] for i in range(2 * k + 1)], axis=0), 2.0)
            M = _abduct(T, M, ia, ife, outward, ang)
    return M


def _abduct(T, M, ia, ife, outward, ang):
    """rotate the arm chain (arm and all bones below it) about the shoulder so
    the elbow moves outward by angle ang[F]"""
    if not np.any(ang):
        return M
    M2 = M.copy()
    arm_dir = np.einsum('fij,j->fi', M[:, ia] @ T.R[ia].T, T.H[ife] - T.H[ia])
    ax = np.cross(arm_dir, outward)
    R = rot_axis(ax, ang)
    desc = {ia}
    for i in T.order:
        if T.parent[i] in desc:
            desc.add(i)
    for i in desc:
        M2[:, i] = R @ M[:, i]
    return M2


# --------------------------------------------------------------------------
# Joint sanity
# --------------------------------------------------------------------------
def joint_limits(T, P, M):
    """knees and elbows must not bend backwards; returns per-frame flags"""
    out = {}
    for s in ('Left', 'Right'):
        hp, kn, an = P[:, T.map[s + 'UpLeg']], P[:, T.map[s + 'Leg']], P[:, T.map[s + 'Foot']]
        # facing from the pelvis (left hip - right hip) x up
        fwd = np.cross(P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']], np.array([0, 0, 1.0]))
        fwd[:, 2] = 0; fwd /= np.linalg.norm(fwd, axis=-1, keepdims=True) + 1e-9
        # knee should point forward (towards the toes): flag > 8 deg bent backwards
        u, v = kn - hp, an - kn
        side = np.cross(fwd, np.array([0, 0, 1.0]))
        # signed knee flexion in the leg's sagittal plane
        cross = -(np.cross(u, v) * side).sum(-1)   # >0 = normal forward knee
        ang = np.degrees(np.arcsin(np.clip(cross / (np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1) + 1e-9), -1, 1)))
        top = P[:, T.map['Neck'] if 'Neck' in T.map else T.map['Head']] - P[:, T.map['Hips']]
        upright = top[:, 2] / (np.linalg.norm(top, axis=-1) + 1e-9) > 0.6    # facing undefined when lying
        out[s + 'Knee_backwards'] = (ang < -8) & upright
        sh, el, wr = P[:, T.map[s + 'Arm']], P[:, T.map[s + 'ForeArm']], P[:, T.map[s + 'Hand']]
        u, v = el - sh, wr - el
        cosang = (u * v).sum(-1) / (np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1) + 1e-9)
        out[s + 'Elbow_overbent'] = cosang < math.cos(math.radians(160))     # forearm folded >160 deg
    return out


# --------------------------------------------------------------------------
# Blender I/O
# --------------------------------------------------------------------------
def find_armature(obj):
    import bpy
    if obj is None:
        return [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    if obj.type == 'ARMATURE':
        return obj
    for c in obj.children_recursive:
        if c.type == 'ARMATURE':
            return c
    raise RuntimeError('no armature under ' + obj.name)


def write_action(T, M, hips, start_frame=1, name='mocap'):
    import bpy
    arm = T.arm
    F, B = M.shape[:2]
    basis = np.empty_like(M)
    for i in range(B):
        p = T.parent[i]
        if p < 0:
            basis[:, i] = T.R[i].T @ M[:, i]
        else:
            basis[:, i] = T.R[i].T @ T.R[p] @ np.swapaxes(M[:, p], -1, -2) @ M[:, i]
    q = mat_to_quat(basis)
    # sign continuity
    for t in range(1, F):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    hi = T.map['Hips']
    hips_arm = (hips - T.W[:3, 3]) @ np.linalg.inv(T.W[:3, :3]).T
    loc = (hips_arm - T.Hl[hi]) @ T.Rl[hi]          # = Rl^T (p - head)
    if arm.animation_data is None:
        arm.animation_data_create()
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    frames = np.arange(F, dtype=float) + start_frame
    def put(path, idx, vals, group):
        fc = act.fcurves.new(path, index=idx, action_group=group)
        fc.keyframe_points.add(F)
        fc.keyframe_points.foreach_set('co', np.stack([frames, vals], 1).ravel())
        fc.keyframe_points.foreach_set('interpolation', [1] * F)   # LINEAR
        fc.update()
    for i, n in enumerate(T.bnames):
        pb = arm.pose.bones[n]
        pb.rotation_mode = 'QUATERNION'
        if np.allclose(q[:, i], [1, 0, 0, 0], atol=1e-6):
            pb.rotation_quaternion = (1, 0, 0, 0)
            continue
        for k in range(4):
            put(f'pose.bones["{n}"].rotation_quaternion', k, q[:, i, k], n)
    for k in range(3):
        put(f'pose.bones["{T.bnames[hi]}"].location', k, loc[:, k], T.bnames[hi])
    # reset other bones' location
    for pb in arm.pose.bones:
        if pb.name != T.bnames[hi]:
            pb.location = (0, 0, 0)
    return act


def place(M, hips, at=(0.0, 0.0), heading=0.0, floor_z=0.0):
    """rotate/translate the motion: start at `at` (x,y), heading in degrees
    (0 = character walks towards -Y, 90 = towards +X ... counter-clockwise
    from above is positive)"""
    Rz = rot_axis('Z', math.radians(heading))
    M = Rz @ M
    h0 = hips[0].copy()
    hips = (hips - [h0[0], h0[1], 0]) @ Rz.T + [at[0], at[1], 0]
    return M, hips


class Result:
    pass


def rest_heading(T):
    """degrees; 0 = the character faces -Y (Blender front view), + = turned left"""
    f = np.cross(T.head('LeftUpLeg') - T.head('RightUpLeg'), [0, 0, 1.0])
    f = f / np.linalg.norm(f)
    for s in ('Left', 'Right'):            # toes point forward too
        if T.j(s + 'ToeBase') is not None:
            t = T.head(s + 'ToeBase') - T.head(s + 'Foot'); t[2] = 0
            if np.linalg.norm(t) > 1e-6:
                f = f + t / np.linalg.norm(t)
    return math.degrees(math.atan2(f[0], -f[1]))


def apply(arm, seq, start_frame=1, at=None, heading=None, floor_z=0.0,
          plant_feet=True, fix_arm_collisions=True, name=None):
    """Retarget a Sequence onto armature `arm`.
    Place and scale the character in the scene first. `at` = (x, y) where the
    hips start (default: where the character stands now), `heading` = degrees
    the character faces at the start (0 = towards -Y i.e. the Blender front
    view, 90 = towards +X; default: the way the character faces now).
    Returns a Result with .action, .frames, .info, .M, .hips"""
    import bpy
    from mathutils import Matrix, Vector
    # remove the rig's own animation so it doesn't fight ours
    if arm.animation_data:
        arm.animation_data.action = None
        for t in list(arm.animation_data.nla_tracks):
            arm.animation_data.nla_tracks.remove(t)
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    T = Target(arm)
    base = T.head('Hips').copy()
    psi = rest_heading(T)
    at = (base[0], base[1]) if at is None else at
    heading = psi if heading is None else heading
    # the retargeting maths assumes a rig standing in its rest pose facing -Y:
    # temporarily turn the character's top object to face -Y, then turn back
    top = arm
    while top.parent is not None:
        top = top.parent
    turned = abs(psi) > 0.5
    if turned:
        piv = Matrix.Translation(Vector(base))
        top.matrix_world = piv @ Matrix.Rotation(math.radians(-psi), 4, 'Z') @ piv.inverted() @ top.matrix_world
        bpy.context.view_layer.update()
        T = Target(arm)
    src, local, root, marks = seq.build()
    M, hips, scale = retarget(T, src, local, root)
    # place in the (un-turned) frame
    Rm = rot_axis('Z', math.radians(-psi))
    at_l = Rm @ (np.array([at[0], at[1], 0.0]) - base) + base if turned else np.array([at[0], at[1], 0.0])
    M, hips = place(M, hips, at=(at_l[0], at_l[1]), heading=heading - psi, floor_z=floor_z)
    info = {'scale': scale, 'marks': marks}
    rad = None
    if fix_arm_collisions:
        rad = capsule_radii(T)
        M = fix_arms(T, M, hips, rad)
    if plant_feet:
        M, hips, finfo = foot_plant(T, M, hips, seq.fps, floor_z)
        info.update(finfo)
    M, info['knees_fixed'] = fix_knees(T, M, hips)
    if turned:
        # turn the character back; express the motion in world space again
        piv = Matrix.Translation(Vector(base))
        top.matrix_world = piv @ Matrix.Rotation(math.radians(psi), 4, 'Z') @ piv.inverted() @ top.matrix_world
        bpy.context.view_layer.update()
        Rp = rot_axis('Z', math.radians(psi))
        M = Rp @ M
        hips = (hips - base) @ Rp.T + base
        T = Target(arm)
    act = write_action(T, M, hips, start_frame, name or ('mocap_' + '+'.join(i['clip'] for i in seq.items)))
    r = Result()
    r.action, r.M, r.hips, r.T, r.info, r.rad = act, M, hips, T, info, rad
    r.frames = (start_frame, start_frame + len(M) - 1)
    r.floor_z = floor_z
    return r


# --------------------------------------------------------------------------
# Checks on the real skinned mesh
# --------------------------------------------------------------------------
def body_meshes(arm):
    import bpy
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and
            any(m.type == 'ARMATURE' and m.object == arm for m in o.modifiers)]


def vertex_parts(objs, step=1):
    """canonical bone name with the biggest weight for every vertex (same order
    as _eval_points)"""
    out = []
    for o in objs:
        g = {x.index: canonical(x.name) for x in o.vertex_groups}
        lab = []
        for v in o.data.vertices:
            lab.append(g.get(max(v.groups, key=lambda e: e.weight).group, '?') if len(v.groups) else '?')
        out.append(np.array(lab, dtype=object)[::step])
    return np.concatenate(out) if out else np.zeros(0, dtype=object)


def _part_group(name):
    if 'Hand' in name:
        return 'hand'
    for k, v in (('ForeArm', 'forearm'), ('Arm', 'upper arm'), ('Shoulder', 'shoulder'), ('Head', 'head'), ('Neck', 'neck'),
                 ('UpLeg', 'thigh'), ('Leg', 'shin'), ('Foot', 'foot'), ('Toe', 'foot'), ('Spine', 'torso'), ('Hips', 'hips')):
        if k in name:
            return v
    return name


def _eval_points(objs, dg, step=2):
    pts = []
    for o in objs:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world)
        pts.append(co.reshape(-1, 3)[::step] @ mw[:3, :3].T + mw[:3, 3])
        e.to_mesh_clear()
    return np.concatenate(pts) if pts else np.zeros((0, 3))


def check(arm, res, obstacles=(), every=1, floor_tol=0.015, prop_tol=0.02, self_tol=0.035, verbose=True):
    """returns dict with per-problem frame lists. Uses the evaluated (skinned)
    mesh for floor and prop penetration, capsules for self-intersection."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    T = res.T
    P = target_fk(T, res.M, res.hips)
    rad = res.rad or capsule_radii(T)
    rep = {'self': {}, 'floor': [], 'props': {}, 'joints': {}, 'slide_cm': {}}
    for k, pen in self_collisions(T, P, rad).items():
        bad = np.nonzero(pen > self_tol)[0]
        if len(bad):
            rep['self'][f'{k[0]} x {k[1]}'] = (len(bad), float(pen.max() * 100), (bad + res.frames[0]).tolist())
    for k, v in joint_limits(T, P, res.M).items():
        if v.any():
            rep['joints'][k] = (np.nonzero(v)[0] + res.frames[0]).tolist()
    for s in ('Left', 'Right'):
        rep['slide_cm'][s] = (round(res.info.get(s + '_slide_before_cm', 0), 1), round(res.info.get(s + '_slide_after_cm', 0), 1))
    scn = bpy.context.scene
    meshes = body_meshes(arm)
    trees = []
    for ob in obstacles:
        dg = bpy.context.evaluated_depsgraph_get()
        trees.append((ob, BVHTree.FromObject(ob, dg)))
    labels = vertex_parts(meshes, step=2)
    f0, f1 = res.frames
    for f in range(f0, f1 + 1, every):
        scn.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        pts = _eval_points(meshes, dg, step=2)
        mz = pts[:, 2].min()
        if mz < res.floor_z - floor_tol:
            rep['floor'].append((f, round(float((res.floor_z - mz) * 100), 1)))
        for ob, tree in trees:
            mwi = np.linalg.inv(np.array(ob.matrix_world))
            lp = pts @ mwi[:3, :3].T + mwi[:3, 3]
            lo, hi = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
            idx_bb = np.nonzero(np.all((lp > lo - 0.01) & (lp < hi + 0.01), axis=1))[0]
            sc = float(np.linalg.norm(np.array(ob.matrix_world)[:3, 0]))
            worst = {}
            for k in idx_bb:
                loc, nrm, _, dist = tree.find_nearest(Vector(lp[k]))
                if loc is None:
                    continue
                if (Vector(lp[k]) - loc).dot(nrm) < 0 and dist * sc > prop_tol:
                    part = _part_group(labels[k])
                    worst[part] = max(worst.get(part, 0), dist * sc)
            for part, d in worst.items():
                key = f'{ob.name} <- {part}'
                rep['props'].setdefault(key, []).append((f, round(d * 100, 1)))
    if verbose:
        print_report(rep)
    return rep


def print_report(rep):
    print('  foot slide (cm, before -> after planting):', rep['slide_cm'])
    print('  floor penetration frames:', len(rep['floor']), rep['floor'][:8])
    for k, v in rep['props'].items():
        print(f'  inside {k}: {len(v)} frames, max {max(d for _, d in v)} cm', v[:6])
    for k, v in rep['self'].items():
        print(f'  self-intersection {k}: {v[0]} frames, max {v[1]:.1f} cm', v[2][:8])
    for k, v in rep['joints'].items():
        print(f'  joint {k}: {len(v)} frames', v[:8])


# --------------------------------------------------------------------------
# Mesh-based floor fix (falls / lying down): nothing may go below the floor
# --------------------------------------------------------------------------
def fix_floor(arm, res, tol=0.003, every=1):
    """raise the hips on frames where any part of the skinned mesh is below
    the floor (e.g. hands/face on a fall). Rewrites the hips location curve."""
    import bpy
    scn = bpy.context.scene
    meshes = body_meshes(arm)
    f0, f1 = res.frames
    lift = np.zeros(f1 - f0 + 1)
    for k, f in enumerate(range(f0, f1 + 1, every)):
        scn.frame_set(f)
        pts = _eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=2)
        lift[k * every] = max(0.0, res.floor_z - pts[:, 2].min() + tol)
    if lift.max() <= tol:
        return 0.0
    kk = 4
    pad = np.concatenate([np.zeros(kk), lift, np.zeros(kk)])
    lift = smooth(np.max([pad[i:i + len(lift)] for i in range(2 * kk + 1)], axis=0), 1.5)
    res.hips = res.hips + np.stack([0 * lift, 0 * lift, lift], 1)
    write_action(res.T, res.M, res.hips, f0, res.action.name)
    return float(lift.max())


def arm_ik(T, M, hips, side, target, P=None):
    """two-bone IK on one arm so the wrist reaches target[F,3]; the hand keeps
    its world rotation"""
    if P is None:
        P = target_fk(T, M, hips)
    ia, ie, ih = T.map[side + 'Arm'], T.map[side + 'ForeArm'], T.map[side + 'Hand']
    sh, el, wr = P[:, ia], P[:, ie], P[:, ih]
    pole = el + (el - (sh + wr) / 2) * 2.0
    new_el, new_wr = two_bone_ik(sh, el, wr, target, pole)
    M = M.copy()
    R1 = swing(el - sh, new_el - sh)
    el1 = sh + np.einsum('fij,fj->fi', R1, el - sh)
    wr1 = el1 + np.einsum('fij,fj->fi', R1, wr - el)
    R2 = swing(wr1 - el1, new_wr - el1)
    M[:, ia] = R1 @ M[:, ia]
    M[:, ie] = R2 @ R1 @ M[:, ie]
    return M


def fix_hands(arm, res, obstacles, passes=2, margin=0.004):
    """hands that sink into a prop (seat, table, rung) are lifted out along the
    surface normal with arm IK, eased in/out over time"""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    if not obstacles:
        return 0.0
    T = res.T
    meshes = body_meshes(arm)
    labels = vertex_parts(meshes, step=1)
    sides = {s: np.array([l.startswith(s + 'Hand') for l in labels]) for s in ('Left', 'Right')}
    worst = 0.0
    for _ in range(passes):
        dg = bpy.context.evaluated_depsgraph_get()
        trees = [(ob, BVHTree.FromObject(ob, dg), np.linalg.inv(np.array(ob.matrix_world)), np.array(ob.matrix_world)) for ob in obstacles]
        F = len(res.M)
        push = {s: np.zeros((F, 3)) for s in sides}
        for f in range(F):
            bpy.context.scene.frame_set(res.frames[0] + f)
            pts = _eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=1)
            for s, msk in sides.items():
                hp = pts[msk]
                for ob, tree, mwi, mw in trees:
                    lp = hp @ mwi[:3, :3].T + mwi[:3, 3]
                    lo, hi = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
                    wb = np.array(ob.bound_box) @ mw[:3, :3].T + mw[:3, 3]
                    for p in lp[np.all((lp > lo - 0.005) & (lp < hi + 0.005), axis=1)]:
                        loc, nrm, _, d = tree.find_nearest(Vector(p))
                        if loc is None or (Vector(p) - loc).dot(nrm) >= 0:
                            continue
                        n = mw[:3, :3] @ np.array(nrm); n /= np.linalg.norm(n)
                        d = d * np.linalg.norm(mw[:3, 0]) + margin
                        if abs(n[2]) > 0.7:
                            # flat surface (seat, table, rung): out through the top
                            # unless the hand is clearly underneath
                            pz = (mw[:3, :3] @ p + mw[:3, 3])[2]
                            if pz > wb[:, 2].mean() - 0.25 * (wb[:, 2].max() - wb[:, 2].min()):
                                n = np.array([0, 0, 1.0]); d = wb[:, 2].max() - pz + margin
                        cur = push[s][f] @ n
                        if d > cur:
                            push[s][f] += n * (d - cur)
        moved = False
        P = target_fk(T, res.M, res.hips)
        for s in sides:
            mag = np.linalg.norm(push[s], axis=1)
            if mag.max() < 1e-4:
                continue
            moved = True
            worst = max(worst, float(mag.max()))
            k = 3
            pad = np.concatenate([np.zeros((k, 3)), push[s], np.zeros((k, 3))])
            # keep the biggest push in a small window, then smooth
            idx = np.argmax([np.linalg.norm(pad[i:i + F], axis=1) for i in range(2 * k + 1)], axis=0)
            wide = np.array([pad[idx[t] + t] for t in range(F)])
            wide = smooth(wide, 1.5)
            res.M = arm_ik(T, res.M, res.hips, s, P[:, T.map[s + 'Hand']] + wide, P)
            P = target_fk(T, res.M, res.hips)
        if not moved:
            break
        write_action(T, res.M, res.hips, res.frames[0], res.action.name)
    return worst


# --------------------------------------------------------------------------
# Props fitted to the motion (so the body touches them but never goes inside)
# --------------------------------------------------------------------------
def _facing(T, P, f):
    fwd = np.cross(P[f, T.map['LeftUpLeg']] - P[f, T.map['RightUpLeg']], [0, 0, 1.0])
    fwd[2] = 0
    return fwd / (np.linalg.norm(fwd) + 1e-9)


def _cube(name, center, size, rot_z, material=None, coll=None):
    import bpy
    from mathutils import Matrix, Vector
    me = bpy.data.meshes.new(name)
    sx, sy, sz = [v / 2 for v in size]
    vs = [(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(vs, [], fs); me.update()
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, 'Z')
    (coll or bpy.context.scene.collection).objects.link(ob)
    if material:
        me.materials.append(material)
    return ob


def _seated_frames(T, P, H):
    hz = P[:, T.map['Hips'], 2]
    return np.nonzero(hz < np.percentile(hz, 95) - 0.18 * H)[0]


def fit_chair(arm, res, material=None, back=True):
    """build a chair under the character's seated frames; returns the parts.
    Seat height = lowest the buttocks/thighs ever get above the seat area, so
    the body rests on it without sinking in."""
    import bpy
    T = res.T
    P = target_fk(T, res.M, res.hips)
    H = np.linalg.norm(T.head('Head') - T.head('LeftFoot')) + 0.1
    sf = _seated_frames(T, P, H)
    if not len(sf):
        raise RuntimeError('no seated frames in this motion')
    f_low = sf[np.argmin(P[sf, T.map['Hips'], 2])]
    fwd = _facing(T, P, f_low)
    knees = (P[f_low, T.map['LeftLeg']] + P[f_low, T.map['RightLeg']]) / 2
    kf = knees - P[f_low, T.map['Hips']]; kf[2] = 0
    if np.linalg.norm(kf) > 0.05:
        fwd = kf / np.linalg.norm(kf)
    side = np.cross([0, 0, 1.0], fwd)
    hips = P[f_low, T.map['Hips']].copy()
    depth, width = 0.30 * H / 1.75 + 0.12, 0.27 * H / 1.75 * 2
    c = hips + fwd * (0.30 * H / 1.75 - 0.12) / 2 * 1.0
    c = hips + fwd * ((0.30 * H / 1.75) - 0.14) / 2
    meshes = body_meshes(arm)
    labels = vertex_parts(meshes, step=1)
    seat_parts = np.array([_part_group(l) in ('hips', 'thigh', 'torso') for l in labels])
    seat_top = np.inf
    for f in sf:
        bpy.context.scene.frame_set(res.frames[0] + int(f))
        pts = _eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=1)
        rel = pts - c
        u, v = rel @ fwd, rel @ side
        knee_z = min(P[f, T.map['LeftLeg'], 2], P[f, T.map['RightLeg'], 2])
        sel = seat_parts & (np.abs(u) < depth / 2) & (np.abs(v) < width / 2) & (pts[:, 2] > res.floor_z + 0.15) & (pts[:, 2] < knee_z + 0.05)
        if sel.any():
            seat_top = min(seat_top, pts[sel, 2].min())
    seat_top -= 0.002
    th = 0.05
    # shins/feet must never pass through the seat's front edge (standing up)
    legs = np.array([_part_group(l) in ('shin', 'foot') for l in labels])
    front = depth / 2
    for f in range(0, len(P), 2):
        bpy.context.scene.frame_set(res.frames[0] + f)
        pts = _eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=1)[legs]
        rel = pts - c
        u, v = rel @ fwd, rel @ side
        hit = (np.abs(v) < width / 2) & (pts[:, 2] > seat_top - th - 0.01) & (pts[:, 2] < seat_top + 0.01) & (u > -depth / 2) & (u < front)
        if hit.any():
            front = max(-depth / 2 + 0.28, u[hit].min() - 0.01)
    if front < depth / 2:
        c = c - fwd * (depth / 2 - front) / 2
        depth = depth - (depth / 2 - front)
    yaw = math.atan2(fwd[1], fwd[0]) - math.pi / 2
    parts = []
    col = bpy.data.collections.new('Chair'); bpy.context.scene.collection.children.link(col)
    parts.append(_cube('Chair_seat', c - [0, 0, 0] + [0, 0, seat_top - th / 2 - c[2]], (width, depth, th), yaw, material, col))
    legh = seat_top - th - res.floor_z
    for a in (-1, 1):
        for b in (-1, 1):
            p = c + side * a * (width / 2 - 0.03) + fwd * b * (depth / 2 - 0.03)
            p[2] = res.floor_z + legh / 2
            parts.append(_cube(f'Chair_leg{len(parts)}', p, (0.04, 0.04, legh), yaw, material, col))
    if back:
        # backrest just behind the deepest the back ever goes while seated
        back_u = np.inf
        for f in sf[::2]:
            for b in ('Spine', 'Spine1', 'Hips'):
                back_u = min(back_u, (P[f, T.map[b]] - c) @ fwd)
        r_torso = res.rad['torso'] if res.rad else 0.13
        bu = min(back_u - r_torso - 0.04, -depth / 2 + 0.02)
        p = c + fwd * (bu - 0.02); p[2] = seat_top + 0.25
        parts.append(_cube('Chair_back', p, (width, 0.04, 0.5), yaw, material, col))
    return parts


def fit_ladder(arm, res, material=None, width=None, allow_lean=False):
    """build a ladder whose rungs sit exactly under the feet's elevated
    contacts (from the foot-planting pass); returns the parts"""
    import bpy
    T = res.T
    P = target_fk(T, res.M, res.hips)
    flags = res.info['contacts']
    rest_ank = T.head('LeftFoot')[2] - res.floor_z
    pts = []
    for s in ('Left', 'Right'):
        ib = T.map[s + 'ToeBase'] if T.j(s + 'ToeBase') is not None else T.map[s + 'Foot']
        for a, b in _intervals(flags[s]):
            ank = P[a:b, T.map[s + 'Foot']].mean(0)
            if ank[2] - res.floor_z > rest_ank + 0.08:
                ball = P[a:b, ib].mean(0)
                pts.append((ball, ank[2] - rest_ank, (a + b) // 2))
    if not pts:
        raise RuntimeError('no elevated foot contacts - is this a climbing clip?')
    # ladder faces the way the climber travels from the ground to the rungs
    start = (P[0, T.map['LeftFoot']] + P[0, T.map['RightFoot']]) / 2
    fwd = np.mean([p[0] for p in pts], axis=0) - start
    fwd[2] = 0
    if np.linalg.norm(fwd) < 0.05:
        fwd = _facing(T, P, pts[len(pts) // 2][2])
    fwd /= np.linalg.norm(fwd)
    side = np.cross([0, 0, 1.0], fwd)
    heights = sorted(p[1] for p in pts)
    rungs = []
    for h in heights:
        if not rungs or h - rungs[-1][-1] > 0.06:
            rungs.append([h])
        else:
            rungs[-1].append(h)
    rz = [float(np.mean(r)) for r in rungs]
    spacing = float(np.median(np.diff([res.floor_z] + rz))) if len(rz) > 1 else rz[0] - res.floor_z
    # rung line: ball positions + a little forward (rung under the ball)
    base = np.mean([p[0] for p in pts], axis=0)
    u = np.array([(p[0] - base) @ fwd for p in pts]); z = np.array([p[1] for p in pts])
    lean = np.polyfit(z, u, 1)[0] if len(set(np.round(z, 2))) > 1 else 0.0
    lean = float(np.clip(lean, -0.4, 0.4)) if allow_lean else 0.0
    u0 = float(np.mean(u - lean * z))
    center_v = float(np.mean([(p[0] - base) @ side for p in pts]))
    all_z = list(rz)
    zz = rz[0] - spacing
    while zz > res.floor_z + spacing * 0.5:
        all_z.insert(0, zz); zz -= spacing
    hand_top = P[:, [T.map['LeftHand'], T.map['RightHand']], 2].max()
    while all_z[-1] < hand_top + 0.05:
        all_z.append(all_z[-1] + spacing)
    # make it wide enough that shoulders/arms/legs fit between the rails
    if width is None:
        meshes = body_meshes(arm)
        labels = vertex_parts(meshes, step=2)
        body = np.array([_part_group(l) != 'hand' for l in labels])
        fa = min(p[2] for p in pts); fb = max(p[2] for p in pts)
        half = 0.2
        for f in range(max(0, fa - 15), min(len(P), fb + 15), 2):
            bpy.context.scene.frame_set(res.frames[0] + f)
            q = _eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=2)[body]
            uu = (q - base) @ fwd - u0
            vv = (q - base) @ side - center_v
            near = np.abs(uu - 0.03) < 0.08            # in the rails' depth band
            if near.any():
                half = max(half, np.abs(vv[near]).max())
        width = min(2 * half + 0.06, 0.9)
    col = bpy.data.collections.new('Ladder'); bpy.context.scene.collection.children.link(col)
    yaw = math.atan2(fwd[1], fwd[0]) - math.pi / 2
    parts = []
    r_d = 0.035
    for k, h in enumerate(all_z):
        c = base + side * center_v + fwd * (u0 + lean * h + 0.01 + r_d / 2)
        c[2] = h - r_d / 2
        parts.append(_cube(f'Ladder_rung{k}', c, (width, r_d, r_d), yaw, material, col))
    top = all_z[-1] + 0.35
    from mathutils import Matrix, Vector
    for a in (-1, 1):
        c = base + side * (center_v + a * (width / 2 + 0.025)) + fwd * (u0 + lean * top / 2 + 0.01 + r_d / 2)
        c[2] = (res.floor_z + top) / 2
        ob = _cube(f'Ladder_rail{a}', c, (0.05, 0.06, top - res.floor_z), yaw, material, col)
        tilt = math.atan(lean)
        ob.matrix_world = ob.matrix_world @ Matrix.Rotation(-tilt, 4, 'X')
        parts.append(ob)
    return parts


# --------------------------------------------------------------------------
# Small head layers on top of mocap (CMU has no nod clip)
# --------------------------------------------------------------------------
def nod(arm, res, at_frame, count=2, deg=10.0, cycle=0.45, fps=30, smile=None):
    """layer a natural head nod (neck + head, chin down then back) starting at
    scene frame `at_frame`. Rotates the head chain about the character's own
    left-right axis, eased, then rewrites the action."""
    T = res.T
    M = res.M.copy()
    P = target_fk(T, M, res.hips)
    f0 = at_frame - res.frames[0]
    n = int(count * cycle * fps)
    t = np.arange(len(M)) - f0
    w = np.where((t >= 0) & (t < n), np.sin(np.clip(t, 0, n) / max(n, 1) * math.pi * count) ** 2, 0.0)
    w *= np.where((t >= 0) & (t < n), np.sin(np.clip(t, 0, n) / max(n, 1) * math.pi), 0) ** 0.5   # eases in/out
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        ib = T.j(bone)
        if ib is None:
            continue
        side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
        R = rot_axis(side, np.radians(deg * share) * w)
        desc = {ib}
        for i in T.order:
            if T.parent[i] in desc:
                desc.add(i)
        for i in desc:
            M[:, i] = R @ M[:, i]
    res.M = M
    write_action(T, M, res.hips, res.frames[0], res.action.name)
    return res


def head_turn(arm, res, at_frame, deg, ramp=0.35, hold=1.0, fps=30, shake=0):
    """turn the head (neck 40% + head 60%) about the vertical axis by `deg`
    (+ = to the character's left), eased in over `ramp` s, held, eased out.
    shake=N makes N quick left-right head shakes instead (deg = amplitude)."""
    T = res.T
    M = res.M.copy()
    f0 = at_frame - res.frames[0]
    t = (np.arange(len(M)) - f0) / fps
    if shake:
        dur = shake * 0.45
        w = np.where((t >= 0) & (t < dur), np.sin(np.clip(t, 0, dur) / dur * math.pi * 2 * shake) *
                     np.sin(np.clip(t, 0, dur) / dur * math.pi) ** 0.5, 0.0)
    else:
        e = lambda u: np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1))
        w = e(t / ramp) * (1 - e((t - ramp - hold) / ramp))
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        ib = T.j(bone)
        if ib is None:
            continue
        R = rot_axis(np.array([0, 0, 1.0]), np.radians(deg * share) * w)
        desc = {ib}
        for i in T.order:
            if T.parent[i] in desc:
                desc.add(i)
        P = target_fk(T, M, res.hips)
        piv = P[:, ib]
        for i in desc:
            M[:, i] = R @ M[:, i]
    res.M = M
    write_action(T, M, res.hips, res.frames[0], res.action.name)
    return res
