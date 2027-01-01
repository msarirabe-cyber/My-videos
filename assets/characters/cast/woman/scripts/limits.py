"""CLAUDE.md 10.2 joint limits for the MakeHuman 'default' rig (Mixamo-renamed) of cast/woman.

add_constraints(rig)  - a Limit Rotation constraint (LOCAL space) on every body joint. The anatomical axes
                        (flex / side / twist) are found numerically from each bone's rest orientation, so the
                        same code works for both sides and any MakeHuman proportions.
angles(rig)           - anatomical angles of every limited joint in the CURRENT evaluated pose (swing-twist,
                        independent of Euler order) -> dict joint -> (flex, side, twist) degrees
violations(rig, tol)  - joints outside the limits in the current pose
Directions: the character faces -Y in rest, +X is her left."""
import math, bpy
from mathutils import Vector, Matrix, Quaternion

FWD, UP, LEFT = Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))

# per side: bone -> (flex direction of the bone tip (world, rest) or 'elbow'/'knee',
#                    flex max, ext max, side direction (world) or None, side+ max, side- max, twist max)
# whole-body limits from CLAUDE 10.2; multi-bone chains (spine 5 bones, neck 4 bones) get per-bone shares,
# the whole-chain totals are checked in the joint scan (chain_angles).


def spec(s):
    o = LEFT if s == "Left" else -LEFT       # 'outward' for this side
    S = {
        f"{s}UpLeg": (FWD, 120, 20, o, 45, 25, 40),          # hip: forward 120, back 20, out 45, across 25, twist 40
        f"{s}Leg": ("knee", 140, 5, o, 6, 6, 12),           # knee hinge
        f"{s}Foot": (UP, 26, 50, o, 15, 30, 12),            # ankle: toes up 20 (+6 weight-bearing, see README) / down 50, roll out 15 / in 30
        f"{s}Arm": ("arm", 180, 50, o, 180, 40, 90),        # shoulder (ball joint; flex fwd/up 180, back 50)
        f"{s}ForeArm": ("elbow", 145, 5, o, 8, 8, 85),      # elbow hinge, forearm twist 85
        f"{s}Hand": ("palm", 80, 70, "thumb", 20, 30, 15),  # wrist: down 80 / up 70, thumb-side 20 / pinky 30
        f"{s}Shoulder": (UP, 30, 15, FWD, 25, 15, 20),      # clavicle: elevate 30 / depress 15, protract 25 / retract 15
    }
    for F in ("Index", "Middle", "Ring", "Pinky"):
        for k in (1, 2, 3):
            S[f"{s}Hand{F}{k}"] = ("curl", 100 if k > 1 else 90, 15, None, 12 if k == 1 else 3,
                                   12 if k == 1 else 3, 5 if k == 1 else 3)
    for k in (1, 2, 3):
        S[f"{s}HandThumb{k}"] = ("curl", 60, 20, None, 35, 35, 35)
    return S


SPINE = ["Spine", "spine04", "Spine1", "spine02", "Spine2"]
NECK = ["Neck", "neck02", "neck03", "Head"]
CENTRE = {b: (FWD, 25, 10, LEFT, 12, 12, 15) for b in SPINE}
CENTRE.update({b: (FWD, 20, 25, LEFT, 15, 15, 30) for b in NECK})
CHAINS = {"spine": (SPINE, 80, 25, 30, 40), "neck": (NECK, 45, 60, 45, 80)}   # flex, ext, side, twist


def all_specs():
    d = dict(CENTRE)
    d.update(spec("Left")); d.update(spec("Right"))
    return d


def _rest(rig, b):
    return rig.data.bones[b].matrix_local.to_3x3()


def axes(rig, b, sp):
    """-> (flex local axis index, flex sign, side axis index, side sign). Twist is always local Y (index 1)."""
    M = _rest(rig, b)
    bone = rig.data.bones[b]
    ydir = M.col[1].normalized()
    D = sp[0]
    side = sp[3]
    if D == "knee":
        D = -FWD                                            # shin swings back
    elif D == "elbow":
        u = (rig.data.bones[b.replace("ForeArm", "Arm")].head_local - bone.head_local).normalized()   # to the shoulder
        D = (u - u.dot(ydir) * ydir).normalized()
    elif D == "arm":
        D = FWD
    elif D == "palm":
        # flexion = tip toward the palm. MakeHuman palm normal = +X_local (left hand) / -X_local (right hand)
        D = M.col[0].normalized() * (1 if b.startswith("Left") else -1)
    if D == "curl":
        fi, fs = 0, 1                                       # MakeHuman: +local X curls a finger to the palm
    else:
        best = None
        for i in (0, 2):
            disp = M.col[i].normalized().cross(ydir)
            d = disp.dot(D)
            if best is None or abs(d) > abs(best[1]):
                best = (i, d)
        fi, fs = best[0], (1 if best[1] > 0 else -1)
    si = 2 if fi == 0 else 0
    if side == "thumb":
        th = rig.data.bones[b.replace("Hand", "HandThumb1")] if "Hand" in b else None
        rel = (th.head_local - bone.head_local)
        side = (rel - rel.dot(ydir) * ydir).normalized()
    if side is None:
        ss = 1
    else:
        w = M.col[si].normalized()
        ss = 1 if w.cross(ydir).dot(side) > 0 else -1
    return fi, fs, si, ss


def rest_bend(rig, b, sp):
    """rest-pose flexion already present (elbow / knee), degrees"""
    if sp[0] not in ("elbow", "knee"):
        return 0.0
    bone = rig.data.bones[b]
    up = rig.data.bones[b.replace("ForeArm", "Arm").replace("Leg", "UpLeg")]
    u = (bone.head_local - up.head_local).normalized()
    v = (bone.tail_local - bone.head_local).normalized()
    return math.degrees(u.angle(v))


def side_rest(rig, b, sp):
    """rest-pose abduction already present (A-pose upper arm), degrees"""
    if sp[0] != "arm":
        return 0.0
    bone = rig.data.bones[b]
    v = (bone.tail_local - bone.head_local).normalized()
    out = LEFT if b.startswith("Left") else -LEFT
    return math.degrees(math.atan2(v.dot(out), -v.z))


def table(rig):
    """bone -> dict(axis idx -> (min, max) degrees in local rotation), and axis meta"""
    out = {}
    for b, sp in all_specs().items():
        if b not in rig.data.bones:
            continue
        fi, fs, si, ss = axes(rig, b, sp)
        a0 = rest_bend(rig, b, sp)
        fmax, emax = sp[1] - a0, sp[2] + a0
        s0 = side_rest(rig, b, sp)
        smax, smin = sp[4] - s0, sp[5] + s0
        lim = {}
        lim[fi] = (-emax, fmax) if fs > 0 else (-fmax, emax)
        lim[si] = (-smin, smax) if ss > 0 else (-smax, smin)
        lim[1] = (-sp[6], sp[6])
        out[b] = dict(lim=lim, fi=fi, fs=fs, si=si, ss=ss, a0=a0, s0=s0, spec=sp)
    return out


def add_constraints(rig):
    T = table(rig)
    for b, t in T.items():
        pb = rig.pose.bones[b]
        for c in [c for c in pb.constraints if c.type == 'LIMIT_ROTATION']:
            pb.constraints.remove(c)
        c = pb.constraints.new('LIMIT_ROTATION')
        c.name = "CLAUDE 10.2 limits"
        c.owner_space = 'LOCAL'
        c.euler_order = 'YXZ' if t["fi"] == 0 else 'YZX'     # twist first, then the main hinge, then the side
        for i, ax in enumerate("xyz"):
            lo, hi = t["lim"][i]
            lo, hi = max(lo, -180), min(hi, 180)
            setattr(c, f"use_limit_{ax}", not (lo <= -180 and hi >= 180))
            setattr(c, f"min_{ax}", math.radians(lo)); setattr(c, f"max_{ax}", math.radians(hi))
    rig["joint_limits"] = "CLAUDE.md 10.2 - limits.py"
    return T


def _local(rig, b):
    pb = rig.pose.bones[b]
    bone = pb.bone
    if bone.parent:
        rest = bone.parent.matrix_local.inverted() @ bone.matrix_local
        pose = pb.parent.matrix.inverted() @ pb.matrix
    else:
        rest, pose = bone.matrix_local, pb.matrix
    return (rest.inverted() @ pose).to_quaternion()


def decompose(q, fi, si):
    """swing-twist about local Y; swing split into rotation angles about the flex / side local axes (degrees)"""
    q = q.normalized()
    if q.w < 0:
        q = -q
    p = Vector((q.x, q.y, q.z)).project(Vector((0, 1, 0)))
    tw = Quaternion((q.w, p.x, p.y, p.z)).normalized()
    sw = q @ tw.inverted()
    v = sw.axis * sw.angle
    twist = math.degrees(2 * math.atan2(p.y, tw.w if tw.w else 1e-9)) if abs(q.w) > 1e-9 else 180
    twist = math.degrees(tw.angle) * (1 if p.y >= 0 else -1)
    if twist > 180:
        twist -= 360
    return math.degrees(v[fi]), math.degrees(v[si]), twist


def angles(rig, T=None):
    """per joint (flex, side, twist) in degrees, measured with the SAME Euler order as the joint's Limit Rotation
    constraint (twist first, then the main hinge, then the side), signs: + = flexion / + = the spec's side direction"""
    T = T or table(rig)
    out = {}
    for b, t in T.items():
        e = _local(rig, b).to_euler('YXZ' if t["fi"] == 0 else 'YZX')
        e = [math.degrees(x) for x in e]
        out[b] = (e[t["fi"]] * t["fs"], e[t["si"]] * t["ss"], e[1])
    return out


def violations(rig, T=None, tol=2.0, skip_fingers=False):
    T = T or table(rig)
    A = angles(rig, T)
    bad = []
    for b, (f, s, tw) in A.items():
        if skip_fingers and "Hand" in b and b[-1].isdigit():
            continue
        sp = T[b]["spec"]; a0 = T[b]["a0"]
        if f > sp[1] - a0 + tol or f < -(sp[2] + a0) - tol:
            bad.append((b, "flex", round(f + a0, 1)))
        s0 = T[b]["s0"]
        if s > sp[4] - s0 + tol or s < -(sp[5] + s0) - tol:
            bad.append((b, "side", round(s + s0, 1)))
        if abs(tw) > sp[6] + tol:
            bad.append((b, "twist", round(tw, 1)))
    return bad
