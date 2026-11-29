"""Joint limits for the kid rig (CLAUDE.md 10.2) as Blender Limit Rotation constraints + the same limits baked
into actions (clamp_action), so the constraints are a safety net and the stored animation is already inside them.

Every limited bone uses euler order YZX (twist about the bone's own Y axis first, then the two swing axes), LOCAL space.
Which local axis/sign is "flexion" etc. is found by forward-kinematics tests on the rest skeleton (resolve_limits).
    import rig_kid
    rig_kid.add_constraints(rig)       # once (stored in kid.blend)
    rig_kid.clamp_action(rig, action)  # after mocap.apply / any edit
"""
import math, bpy
from mathutils import Matrix, Vector, Euler, Quaternion

ORDER = 'YZX'
SIDES = ("Left", "Right")
FINGERS = ("Index", "Middle", "Ring", "Pinky")


def _child_head(rig, bone):
    b = rig.data.bones[bone]
    for c in b.children:
        return c.name
    return None


def _moved(rig, bone, axis, deg, probe):
    """world displacement of point `probe` (armature space) when `bone` rotates by deg about its local axis"""
    b = rig.data.bones[bone]
    M = b.matrix_local
    R = Matrix.Rotation(math.radians(deg), 4, axis)
    T = M @ R @ M.inverted()
    p = Vector(probe)
    return (T @ p) - p


def _sign(rig, bone, axis, probe, want):
    """+1 if rotating +axis moves probe along `want` (armature space), else -1"""
    d = _moved(rig, bone, axis, 20, probe)
    return 1 if d.dot(Vector(want)) > 0 else -1


def _head(rig, n):
    return rig.data.bones[n].head_local


def _tail(rig, n):
    return rig.data.bones[n].tail_local


FWD = (0, -1, 0)   # the rig faces -Y
UP = (0, 0, 1)


def _dir(rig, n):
    b = rig.data.bones[n]
    return (b.tail_local - b.head_local).normalized()


def _best_axis(rig, bone, probe, want):
    """local axis (X or Z) whose rotation moves `probe` most along `want`, and its sign"""
    best = None
    for ax in ('X', 'Z'):
        d = _moved(rig, bone, ax, 20, probe).dot(Vector(want))
        if best is None or abs(d) > abs(best[1]):
            best = (ax, d)
    return best[0], (1 if best[1] > 0 else -1)


def resolve_limits(rig):
    """bone -> {'X': (min,max), 'Y': (...), 'Z': (...)} in degrees, local axes (rotation relative to the REST pose).
    Ranges follow CLAUDE.md 10.2; hinge ranges are shifted by the rest bend of the MakeHuman skeleton
    (rest knee ~10 deg, rest elbow ~45 deg already bent), so 'never past straight' is exact."""
    L = {}

    def lim(bone, x, y, z):
        if bone in rig.data.bones:
            L[bone] = {'X': x, 'Y': y, 'Z': z}

    def rng(s, pos, neg):
        """`pos` deg toward +s, `neg` deg the other way -> (min, max)"""
        return (-neg, pos) if s > 0 else (-pos, neg)

    def put(bone, axis, s, pos, neg, other, twist):
        d = {'X': other, 'Y': twist, 'Z': other}
        d[axis] = rng(s, pos, neg)
        lim(bone, d['X'], d['Y'], d['Z'])

    for S in SIDES:
        sfx = 'L' if S == "Left" else 'R'
        out = Vector((1, 0, 0)) if S == "Left" else Vector((-1, 0, 0))
        # knee: hinge, 0-140 flexion (ankle moves backward), max 5 past straight
        th, sh = _dir(rig, f"upperleg02.{sfx}"), _dir(rig, S + "Leg")
        rest = math.degrees(th.angle(sh))
        ax, s = _best_axis(rig, S + "Leg", _head(rig, S + "Foot"), (0, 1, 0))
        put(S + "Leg", ax, s, 140 - rest, 5 + rest, (-25, 25), (-45, 45))
        # hip: flexion 120 (knee forward), extension 20, abduction 45 / adduction 25, twist 40
        sx = _sign(rig, S + "UpLeg", 'X', _head(rig, S + "Leg"), FWD)
        sz = _sign(rig, S + "UpLeg", 'Z', _head(rig, S + "Leg"), out)
        lim(S + "UpLeg", rng(sx, 125, 40), (-45, 45), rng(sz, 50, 30))
        # ankle: toes up 20, down 50 (rest = standing flat), roll 30 in / 15 out (+ margin for retarget axis skew)
        ax, s = _best_axis(rig, S + "Foot", _tail(rig, S + "Foot"), UP)
        put(S + "Foot", ax, s, 35, 60, (-40, 40), (-50, 50))
        lim(S + "ToeBase", (-45, 45), (-12, 12), (-12, 12))
        # shoulder: forward/up 180, back 50, out 180, in ~40, twist 70/90 (A-pose rest: arm already 45 deg out)
        el = _head(rig, S + "ForeArm")
        sx = _sign(rig, S + "Arm", 'X', el, FWD)
        sz = _sign(rig, S + "Arm", 'Z', el, out)
        lim(S + "Arm", rng(sx, 180, 60), (-90, 90), rng(sz, 150, 75))
        lim(S + "Shoulder", (-25, 25), (-20, 20), (-25, 25))
        lim(f"shoulder01.{sfx}", (-25, 25), (-20, 20), (-25, 25))
        # elbow: hinge 0-145, max 5 past straight; forearm twist 85
        ua, fa = _dir(rig, f"upperarm02.{sfx}"), _dir(rig, S + "ForeArm")
        rest = math.degrees(ua.angle(fa))
        wr = _head(rig, S + "Hand"); shp = _head(rig, S + "Arm")
        best = None
        for a in ('X', 'Z'):
            d = _moved(rig, S + "ForeArm", a, 20, wr)
            gain = (wr - shp).length - (wr + d - shp).length      # > 0 = folds the arm
            if best is None or abs(gain) > abs(best[1]):
                best = (a, gain)
        put(S + "ForeArm", best[0], 1 if best[1] > 0 else -1, 145 - rest, 5 + rest, (-25, 25), (-85, 85))
        # wrist: 80 toward the palm, 70 back; 20 thumb side / 30 pinky side
        tip = _tail(rig, S + "HandMiddle3")
        palm = _moved(rig, S + "HandMiddle1", 'X', 30, tip).normalized()
        ax, s = _best_axis(rig, S + "Hand", tip, palm)
        oth = 'Z' if ax == 'X' else 'X'
        thumb = (_head(rig, S + "HandThumb1") - _head(rig, S + "HandPinky1")).normalized()
        so = _sign(rig, S + "Hand", oth, tip, thumb)
        d = {'Y': (-30, 30)}
        d[ax] = rng(s, 80, 70); d[oth] = rng(so, 22, 32)
        lim(S + "Hand", d['X'], d['Y'], d['Z'])
        # fingers: curl toward the palm only (+X), max 15 backward, barely spread
        for F in FINGERS:
            for k in (1, 2, 3):
                lim(f"{S}Hand{F}{k}", (-15, 105) if k == 1 else (-10, 110), (-8, 8), (-18, 18) if k == 1 else (-10, 10))
        for k in (1, 2, 3):
            lim(f"{S}HandThumb{k}", (-25, 80), (-40, 40), (-40, 40) if k == 1 else (-15, 15))
        for k in (1, 2, 3, 4):
            lim(f"metacarpal{k}.{sfx}", (-12, 12), (-8, 8), (-8, 8))
        for tb in ("upperarm02", "lowerarm02", "upperleg02", "lowerleg02"):
            lim(f"{tb}.{sfx}", (-8, 8), (-60, 60), (-8, 8))
    # spine: CMU drives Spine/Spine1/Spine2 (spine04/02 follow); whole back 80 fwd / 25 back / 30 side / 40 twist
    for b in ("Spine", "Spine1", "Spine2"):
        s = _sign(rig, b, 'X', _head(rig, "Head"), FWD)
        lim(b, rng(s, 45, 20), (-25, 25), (-20, 20))
    for b in ("spine04", "spine02"):
        lim(b, (-10, 10), (-10, 10), (-10, 10))
    # neck + head: CMU drives Neck and Head (neck02/03 follow): chin-to-chest 45, up 60, side 45, turn 80
    for b in ("Neck", "Head"):
        s = _sign(rig, b, 'X', _tail(rig, "Head") + Vector((0, -0.1, 0)), FWD)
        lim(b, rng(s, 40, 45), (-60, 60), (-30, 30))
    for b in ("neck02", "neck03"):
        lim(b, (-15, 15), (-20, 20), (-12, 12))
    return L


def add_constraints(rig):
    L = resolve_limits(rig)
    for bn, ax in L.items():
        pb = rig.pose.bones[bn]
        for c in [c for c in pb.constraints if c.type == 'LIMIT_ROTATION']:
            pb.constraints.remove(c)
        c = pb.constraints.new('LIMIT_ROTATION')
        c.name = "JointLimit"
        c.owner_space = 'LOCAL'
        c.euler_order = ORDER
        for a in "XYZ":
            lo, hi = ax[a]
            setattr(c, f"use_limit_{a.lower()}", True)
            setattr(c, f"min_{a.lower()}", math.radians(lo))
            setattr(c, f"max_{a.lower()}", math.radians(hi))
        try:
            c.use_legacy_behavior = False
        except AttributeError:
            pass
    rig["joint_limits"] = {k: [list(v['X']), list(v['Y']), list(v['Z'])] for k, v in L.items()}
    return L


def limits(rig):
    J = rig.get("joint_limits")
    if J is None:
        return resolve_limits(rig)
    return {k: {'X': tuple(v[0]), 'Y': tuple(v[1]), 'Z': tuple(v[2])} for k, v in J.to_dict().items()}


def clamp_quat(q, ax):
    e = q.to_euler(ORDER)
    ch = 0.0
    for i, a in enumerate("XYZ"):
        lo, hi = (math.radians(x) for x in ax[a])
        v = e[i]
        c = min(max(v, lo), hi)
        ch = max(ch, abs(c - v))
        e[i] = c
    return e.to_quaternion(), math.degrees(ch)


def clamp_action(rig, action, report=None):
    """clamp every keyed bone rotation of `action` into the joint limits; returns {bone: max clamp in deg}"""
    L = limits(rig)
    out = {}
    for bn, ax in L.items():
        fcs = [action.fcurves.find(f'pose.bones["{bn}"].rotation_quaternion', index=i) for i in range(4)]
        if not all(fcs):
            continue
        n = len(fcs[0].keyframe_points)
        if any(len(f.keyframe_points) != n for f in fcs):
            continue
        import numpy as np
        co = [np.empty(n * 2) for _ in range(4)]
        for f, c in zip(fcs, co):
            f.keyframe_points.foreach_get("co", c)
        vals = np.stack([c[1::2] for c in co], 1)
        worst = 0.0
        prev = None
        for i in range(n):
            q = Quaternion(vals[i])
            if q.magnitude < 1e-6:
                continue
            q.normalize()
            q2, ch = clamp_quat(q, ax)
            if prev is not None and q2.dot(prev) < 0:
                q2.negate()
            prev = q2
            vals[i] = tuple(q2)
            worst = max(worst, ch)
        if worst > 1e-3:
            for k, (f, c) in enumerate(zip(fcs, co)):
                c[1::2] = vals[:, k]
                f.keyframe_points.foreach_set("co", c)
                f.update()
        out[bn] = worst
    return out
