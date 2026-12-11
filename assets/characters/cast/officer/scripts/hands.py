"""Hand poses for the officer (fingers only - allowed by hand per UPDATES 2026-11-29 rule 1):
relaxed / fist / point / grip (auto-grip, grip.py) ; palm frame helpers.
MakeHuman fingers: +local X curls toward the palm; thumb base (Thumb1) bends about local Z (+Z right hand, -Z left)."""
import math, bpy
from mathutils import Quaternion, Vector, Matrix
import pose_cast

F4 = ("Index", "Middle", "Ring", "Pinky")


def clear(rig, side=None):
    bones = [b.name for b in rig.data.bones if "Hand" in b.name and b.name[-1] in "123" and (side is None or b.name.startswith(side))]
    pose_cast.strip_fcurves(rig, bones)
    return bones


def _set(rig, bn, axis, deg):
    pb = rig.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = Quaternion(axis, math.radians(deg))


def thumb(rig, side, a1, a2, a3):
    z = 1 if side == "Right" else -1
    _set(rig, f"{side}HandThumb1", Vector((0, 0, z)), a1)
    _set(rig, f"{side}HandThumb2", Vector((1, 0, 0)), a2)
    _set(rig, f"{side}HandThumb3", Vector((1, 0, 0)), a3)


def relaxed(rig, side):
    clear(rig, side)
    for F, angs in pose_cast.RELAX.items():
        if F == "Thumb":
            continue
        for k, a in zip((1, 2, 3), angs):
            _set(rig, f"{side}Hand{F}{k}", Vector((1, 0, 0)), a)
    thumb(rig, side, 8, 8, 10)


def fist(rig, side):
    clear(rig, side)
    for i, F in enumerate(F4):
        for k, a in zip((1, 2, 3), (82 + 3 * i, 100, 65)):
            _set(rig, f"{side}Hand{F}{k}", Vector((1, 0, 0)), a)
    thumb(rig, side, 35, 25, 35)


def point(rig, side):
    clear(rig, side)
    for k in (1, 2, 3):
        _set(rig, f"{side}HandIndex{k}", Vector((1, 0, 0)), 2)
    for i, F in enumerate(F4[1:]):
        for k, a in zip((1, 2, 3), (85 + 3 * i, 100, 65)):
            _set(rig, f"{side}Hand{F}{k}", Vector((1, 0, 0)), a)
    thumb(rig, side, 30, 20, 25)


def palm_frame(rig, side):
    """world (centre of the palm skin, palm normal out of the palm, finger direction, across-palm axis)"""
    mw = rig.matrix_world
    P = rig.pose.bones
    hd = mw @ P[side + "Hand"].head
    mid = mw @ P[side + "HandMiddle1"].head
    i1 = mw @ P[side + "HandIndex1"].head
    p1 = mw @ P[side + "HandPinky1"].head
    fd = (mid - hd).normalized()
    sg = 1 if side == "Left" else -1
    n = (sg * (i1 - hd).cross(p1 - hd)).normalized()
    # palm normal must point to the palm side: the side the curled fingertips move to
    tip0 = mw @ P[side + "HandMiddle3"].tail
    q = P[side + "HandMiddle1"].rotation_quaternion.copy()
    P[side + "HandMiddle1"].rotation_quaternion = Quaternion((1, 0, 0), math.radians(60))
    bpy.context.view_layer.update()
    tip1 = mw @ P[side + "HandMiddle3"].tail
    P[side + "HandMiddle1"].rotation_quaternion = q
    bpy.context.view_layer.update()
    if (tip1 - tip0).dot(n) < 0:
        n = -n
    across = fd.cross(n).normalized()
    centre = hd.lerp(mid, 0.55)
    return centre, n, fd, across
