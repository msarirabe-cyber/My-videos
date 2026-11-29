"""CLAUDE.md 10.2 joint limits as Blender Limit Rotation constraints (LOCAL space) on the old woman's rig.
    import limits; limits.add(rig)       # once (the rig keeps them; every action is clamped live)
Each limit is written anatomically (flex / side / twist, degrees) and mapped onto the bone's own local axes:
flex and side axes are worked out from the rest pose (world direction of the motion), twist = bone local Y.
Hinges (knee, elbow) can't bend backwards (max 5 deg past straight); fingers curl toward the palm only."""
import math
from mathutils import Vector

FWD, UP, LEFT = Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))     # rig faces -Y, her left = +X


def _limbs(s):
    out = Vector((1, 0, 0)) if s == "Left" else Vector((-1, 0, 0))
    palm = None
    return out


SPECS = {}   # bone -> (kind, ref, (flex_min, flex_max), side_ref, (side_min, side_max), (twist_min, twist_max)), degrees
# Rest-pose offsets (measured on this rig): knee rests bent 8.6 deg, elbow 39 deg -> hinge ranges are shifted so the
# anatomical 0 = straight. Twist ranges are wider than 10.2 where the retarget puts the forearm / neck twist on that bone.
KNEE0, ELBOW0 = 8.6, 39.0
for b in ("Spine", "spine04", "Spine1", "spine02", "Spine2"):        # 5 bones share the back: fwd 80, back 25, side 30, twist 40
    SPECS[b] = ("axis", LEFT, (-10, 55), FWD, (-15, 15), (-25, 25)) if b in ("Spine", "Spine1", "Spine2") else \
        ("axis", LEFT, (-6, 19), FWD, (-7, 7), (-12, 12))      # the retarget puts the bend on the 3 mapped bones
for b, tw in (("Neck", 60), ("neck02", 25), ("neck03", 25), ("Head", 50)):   # neck: chin 45, up 60, side 45, turn 80
    SPECS[b] = ("axis", LEFT, (-35, 30), FWD, (-22, 22), (-tw, tw)) if b in ("Neck", "Head") else \
        ("axis", LEFT, (-16, 13), FWD, (-12, 12), (-tw, tw))
for s in ("Left", "Right"):
    out = Vector((1, 0, 0)) if s == "Left" else Vector((-1, 0, 0))
    SPECS[s + "Shoulder"] = ("dir", UP, (-15, 35), FWD, (-25, 25), (-25, 25))          # clavicle shrug / protraction
    # ball joints: Euler limits are not reliable for big swings -> only a safety cage here; the 10.2 shoulder/hip
    # ranges are checked geometrically on every frame by qa_scan.py
    SPECS[s + "Arm"] = ("dir", FWD, (-179, 179), out, (-179, 179), (-120, 120))
    SPECS[s + "UpLeg"] = ("dir", FWD, (-179, 179), out, (-179, 179), (-120, 120))
    SPECS[s + "ForeArm"] = ("dir", FWD, (-5 - ELBOW0, 145 - ELBOW0), out, (-32, 32), (-85, 85))    # hinge (side: this rig's elbow rests with a ~17 deg carrying angle) 0-145, never backward
    SPECS[s + "Hand"] = ("palm", None, (-70, 80), None, (-30, 20), (-85, 85))             # wrist 80 down / 70 up / 20-30 side
    SPECS[s + "Leg"] = ("dir", Vector((0, 1, 0)), (-5 - KNEE0, 140 - KNEE0), out, (-12, 12), (-15, 15))   # knee hinge 0-140
    SPECS[s + "Foot"] = ("dir", UP, (-40, 50), out, (-30, 30), (-25, 25))    # ankle: up 20 / down 50 around the measured standing neutral (~15 deg up from rest) + slack
    for F in ("Index", "Middle", "Ring", "Pinky"):                                     # fingers curl to the palm only
        SPECS[f"{s}Hand{F}1"] = ("x", None, (-15, 90), None, (-12, 12), (-5, 5))
        SPECS[f"{s}Hand{F}2"] = ("x", None, (-5, 110), None, (-2, 2), (-3, 3))
        SPECS[f"{s}Hand{F}3"] = ("x", None, (-5, 90), None, (-2, 2), (-3, 3))
    # thumb: first joint opposes about +Z (toward the pinky, in front of the palm), joints 2-3 curl with +X
    SPECS[f"{s}HandThumb1"] = ("x", None, (-30, 30), None, (-30, 65), (-30, 30))
    SPECS[f"{s}HandThumb2"] = ("x", None, (-10, 80), None, (-10, 10), (-10, 10))
    SPECS[f"{s}HandThumb3"] = ("x", None, (-10, 90), None, (-8, 8), (-5, 5))


def _local(rig, bone, v):
    return (rig.data.bones[bone].matrix_local.to_3x3().inverted() @ v)


def _dominant(v):
    """local axis index (0=X, 2=Z, never Y = twist) and sign"""
    i = 0 if abs(v.x) >= abs(v.z) else 2
    return i, (1 if v[i] >= 0 else -1)


def add(rig):
    report = {}
    for bn, (kind, ref, flex, sref, side, tw) in SPECS.items():
        pb = rig.pose.bones.get(bn)
        if pb is None:
            continue
        for c in [c for c in pb.constraints if c.type == 'LIMIT_ROTATION']:
            pb.constraints.remove(c)
        b = rig.data.bones[bn]
        d = (b.tail_local - b.head_local).normalized()
        if kind == "axis":
            fax = _local(rig, bn, ref)
            sax = _local(rig, bn, sref)
        elif kind == "dir":
            # rotation that moves the bone toward `ref` = about d x ref
            fax = _local(rig, bn, d.cross(ref).normalized())
            sax = _local(rig, bn, d.cross(sref).normalized()) if sref is not None else Vector((0, 0, 1))
        elif kind == "palm":
            s = 1 if bn.startswith("Left") else -1
            fax = Vector((0, 0, 1)) * 1.0      # placeholder, fixed below
            palm = rig.data.bones[bn].matrix_local.to_3x3() @ Vector((s, 0, 0))
            fax = _local(rig, bn, d.cross(palm).normalized())
            sax = _local(rig, bn, d.cross(rig.data.bones[bn].matrix_local.to_3x3() @ Vector((0, 0, 1))).normalized())
        else:   # "x": MakeHuman fingers curl with +local X
            fax, sax = Vector((1, 0, 0)), Vector((0, 0, 1))
        fi, fs = _dominant(fax)
        si = 2 if fi == 0 else 0
        ss = 1 if (sax[si] >= 0) else -1
        lim = [None, None, None]
        lim[fi] = flex if fs > 0 else (-flex[1], -flex[0])
        lim[si] = side if ss > 0 else (-side[1], -side[0])
        lim[1] = tw
        c = pb.constraints.new('LIMIT_ROTATION')
        c.name = "Limit 10.2"
        c.owner_space = 'LOCAL'
        c.euler_order = 'YXZ' if bn.endswith(("Arm", "UpLeg")) and not bn.endswith("ForeArm") else 'XZY'
        for k, ax in enumerate("xyz"):
            lo, hi = lim[k]
            setattr(c, f"use_limit_{ax}", True)
            setattr(c, f"min_{ax}", math.radians(lo)); setattr(c, f"max_{ax}", math.radians(hi))
        report[bn] = {"flex_axis": "XYZ"[fi] + ("+" if fs > 0 else "-"), "limits_deg": [tuple(l) for l in lim]}
    return report
