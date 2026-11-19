"""Reusable pose builders (armature space; character faces -Y, its left is +X, up +Z)."""
import math
from mathutils import Vector, Matrix

FWD = Vector((0, -1, 0))
LEFT = Vector((1, 0, 0))
UP = Vector((0, 0, 1))


def side_sign(side):
    return 1 if side == 'Left' else -1


def relax_arm(p, side, out=0.10, fwd=0.06, bend=0.25, palm_in=True, curl=0.35):
    s = side_sign(side)
    p.aim(side + 'Arm', Vector((s * out, -fwd, -1)))
    fa = Vector((s * out * 0.6, -fwd - math.sin(bend), -math.cos(bend)))
    p.aim(side + 'ForeArm', fa)
    palm = Vector((-s, -0.15, 0))
    p.aim(side + 'Hand', fa, up=palm)
    p.curl(side, curl, thumb=0.25)


def stand(p, curl=0.35):
    """Neutral standing pose from a T/A-pose rest."""
    relax_arm(p, 'Left', curl=curl)
    relax_arm(p, 'Right', curl=curl)
    for side in ('Left', 'Right'):
        s = side_sign(side)
        p.aim(side + 'UpLeg', Vector((s * 0.04, 0.0, -1)))
        p.aim(side + 'Leg', Vector((s * 0.02, 0.02, -1)))
    return p


def look(p, yaw=0.0, pitch=0.0, neck_share=0.4):
    """Turn head: yaw>0 turns toward character's left; pitch>0 looks down."""
    for n, k in (('Neck', neck_share), ('Head', 1 - neck_share)):
        p.rot_world(n, UP, yaw * k)
        p.rot_world(n, p.axis(n, 0) if False else LEFT, -pitch * k)


def spine_bend(p, fwd=0.0, side=0.0, twist=0.0):
    for n, k in (('Spine', 0.3), ('Spine1', 0.35), ('Spine2', 0.35)):
        if fwd:
            p.rot_world(n, LEFT, -fwd * k)
        if side:
            p.rot_world(n, FWD, side * k)
        if twist:
            p.rot_world(n, UP, twist * k)


def hand_to(p, side, target, pole, finger_dir, palm_dir, curl=0.0, thumb=None):
    """IK the arm so the wrist reaches target, then orient the hand."""
    p.ik(side + 'Arm', side + 'ForeArm', side + 'Hand', target, pole)
    p.aim(side + 'Hand', finger_dir, up=palm_dir)
    if curl is not None:
        p.curl(side, curl, thumb=thumb)


def foot_to(p, side, target, pole=FWD, foot_dir=None):
    p.ik(side + 'UpLeg', side + 'Leg', side + 'Foot', target, pole)
    if foot_dir is not None:
        p.aim(side + 'Foot', foot_dir)


def lerp_pose(a, b, t):
    """Blend two poses (same rig)."""
    out = a.copy()
    for n in a.basis:
        la, qa = a.basis[n]
        lb, qb = b.basis[n]
        out.basis[n] = [la.lerp(lb, t), qa.slerp(qb, t)]
    out.dirty()
    return out


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)
