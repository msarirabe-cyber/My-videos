"""Limit Rotation constraints (CLAUDE.md 10.2 joint limits) for the MPFB 'default' rig of friend_man.
Axes were measured on this rig (scripts/README: local +X = flexion for elbow/knee/shoulder-forward/spine/neck/head,
-X = hip flexion, +X = ankle plantar-flexion, wrist flexion about Z, fingers curl about +X).
Limits are anatomical ranges converted to the bone's local rotation from its REST pose (MakeHuman's rest has bent
elbows/knees and A-pose arms, measured below), local space, so a joint physically cannot go past them.
    import limits; limits.add(rig)          # idempotent
    limits.mute(rig, True/False)"""
import math, os, json, bpy
from mathutils import Vector

TAG = "LIMIT_10.2"


def _dir(rig, b):
    bb = rig.data.bones[b]
    return (rig.matrix_world.to_3x3() @ (bb.tail_local - bb.head_local)).normalized()


def _ang(u, v):
    return math.degrees(u.angle(v))


def rest_angles(rig):
    r = {}
    for s in ("Left", "Right"):
        r[s + "Elbow"] = _ang(_dir(rig, s + "Arm"), _dir(rig, s + "ForeArm"))
        r[s + "Knee"] = _ang(_dir(rig, s + "UpLeg"), _dir(rig, s + "Leg"))
        a = _dir(rig, s + "Arm")
        r[s + "ArmAbd"] = math.degrees(math.atan2(abs(a.x), -a.z))         # 0 = hanging down
        l = _dir(rig, s + "UpLeg")
        r[s + "HipFlex"] = math.degrees(math.atan2(-l.y, -l.z))           # + = thigh forward
        r[s + "HipAbd"] = math.degrees(math.atan2(abs(l.x), -l.z))
    return r


def table(rig):
    """bone -> (x(min,max), y(min,max), z(min,max)) in degrees, local space, relative to rest"""
    R = rest_angles(rig)
    T = {}
    for s, sg in (("Left", 1), ("Right", -1)):
        el, kn = R[s + "Elbow"], R[s + "Knee"]
        ab = R[s + "ArmAbd"]
        hf, ha = R[s + "HipFlex"], R[s + "HipAbd"]
        # elbow: 0-145 flexion, max 5 deg past straight; forearm twist 85 each way
        T[s + "ForeArm"] = ((-(el + 5), 145 - el), (-85, 85), (-8, 8))
        # knee: 0-140, max 5 past straight, no sideways, tiny twist
        T[s + "Leg"] = ((-(kn + 5), 140 - kn), (-10, 10), (-6, 6))
        # shoulder: forward/up 180, backward 50; out to the side 180 / across the body ~40; twist 70 in / 90 out
        zab = (-(ab + 40), 180 - ab)              # left: +Z = abduction
        T[s + "Arm"] = ((-50, 180), (-90, 90), zab if sg > 0 else (-zab[1], -zab[0]))
        # hip: flexion 120 (-X), extension 20; abduction 45 / adduction 25; twist 40
        zl = (-(45 - ha), 25 + ha)                 # left: +Z = adduction
        T[s + "UpLeg"] = ((-(120 - hf), 20 + hf), (-40, 40), zl if sg > 0 else (-zl[1], -zl[0]))
        # ankle: plantar (+X) 50, dorsi 20; roll in 30 / out 15
        T[s + "Foot"] = ((-20, 50), (-15, 15), (-30, 30))
        # wrist: flexion 80 / extension 70 about Z (left: -Z = flexion toward the palm), radial/ulnar about X
        T[s + "Hand"] = ((-30, 30), (-20, 20), (-80, 70) if sg > 0 else (-70, 80))
        # clavicle
        T[s + "Shoulder"] = ((-25, 25), (-25, 25), (-30, 30))
        # fingers: curl toward the palm (+X) up to 110, never more than ~15 backward, barely spread
        for F in ("Index", "Middle", "Ring", "Pinky"):
            for k in (1, 2, 3):
                T[f"{s}Hand{F}{k}"] = ((-15, 110 if k < 3 else 90), (-10, 10), (-20, 20) if k == 1 else (-5, 5))
        for k in (1, 2, 3):
            T[f"{s}HandThumb{k}"] = ((-20, 80), (-40, 40), (-45, 45))
    # spine (3 driven bones share the 80 fwd / 25 back / 30 side / 40 twist of the whole back)
    for b in ("Spine", "Spine1", "Spine2"):
        T[b] = ((-12, 40), (-20, 20), (-15, 15))
    # neck + head share 45 chin-to-chest / 60 look-up / 45 ear-to-shoulder / 80 turn
    T["Neck"] = ((-35, 30), (-45, 45), (-25, 25))
    T["Head"] = ((-35, 30), (-45, 45), (-25, 25))
    return T


ENVELOPE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "face", "limits_envelope.json")
HINGE = {"LeftForeArm", "RightForeArm", "LeftLeg", "RightLeg"}


def final_table(rig, margin=5.0):
    """CLAUDE 10.2 limits, widened per axis to the envelope of all 80 retargeted CMU clips (+margin) where this rig's
    local Euler axes do not line up with the anatomical ones (otherwise the constraint clamps normal human poses and
    the planted feet slide). The hinge rule stays strict: knee/elbow flexion axis keeps its anatomical range."""
    T = table(rig)
    if not os.path.exists(ENVELOPE):
        return T
    env = json.load(open(ENVELOPE))
    out = {}
    for b, axes in T.items():
        e = env.get(b)
        new = []
        for k, (lo, hi) in enumerate(axes):
            if e is None:
                new.append((lo, hi)); continue
            elo, ehi = e[k]
            if b in HINGE and k == 0:
                new.append((lo, max(hi, ehi + margin)))      # never more backward than anatomy allows
            else:
                new.append((min(lo, elo - margin), max(hi, ehi + margin)))
        out[b] = tuple(new)
    return out


def add(rig, order='XZY'):
    T = final_table(rig)
    for b, (x, y, z) in T.items():
        pb = rig.pose.bones.get(b)
        if pb is None:
            continue
        c = pb.constraints.get(TAG) or pb.constraints.new('LIMIT_ROTATION')
        c.name = TAG
        c.owner_space = 'LOCAL'
        c.euler_order = order
        c.use_transform_limit = True
        c.use_legacy_behavior = False
        c.use_limit_x = c.use_limit_y = c.use_limit_z = True
        c.min_x, c.max_x = math.radians(x[0]), math.radians(x[1])
        c.min_y, c.max_y = math.radians(y[0]), math.radians(y[1])
        c.min_z, c.max_z = math.radians(z[0]), math.radians(z[1])
    return T


def mute(rig, on=True):
    for pb in rig.pose.bones:
        c = pb.constraints.get(TAG)
        if c:
            c.mute = on
