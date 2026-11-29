"""Pose helpers for the MakeHuman cast after mocap.apply:
strip_fcurves(rig, bones) - drop mocap keys on face/finger bones so expressions / hand poses are not overridden
relax_hands(rig)          - natural relaxed curl (CLAUDE.md 10.3/10.8): pinky curls most, thumb resting by the index
(positive local-X rotation curls MakeHuman finger bones toward the palm - checked on a close-up)"""
import math
from mathutils import Quaternion

RELAX = {"Index": (16, 24, 14), "Middle": (20, 28, 16), "Ring": (24, 30, 18), "Pinky": (28, 34, 20), "Thumb": (6, 12, 12)}   # review: fingers gently together + curled, pinky most


def finger_bones(rig):
    return [f"{s}Hand{F}{k}" for s in ("Left", "Right") for F in RELAX for k in (1, 2, 3) if f"{s}Hand{F}{k}" in rig.pose.bones]


def strip_fcurves(rig, bones):
    act = rig.animation_data and rig.animation_data.action
    if not act:
        return
    bones = set(bones)
    for fc in list(act.fcurves):
        if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] in bones:
            act.fcurves.remove(fc)


def relax_hands(rig, scale=1.0, frame=None):
    strip_fcurves(rig, finger_bones(rig))
    for s in ("Left", "Right"):
        for F, angs in RELAX.items():
            for k, a in zip((1, 2, 3), angs):
                pb = rig.pose.bones.get(f"{s}Hand{F}{k}")
                if pb is None:
                    continue
                pb.rotation_mode = 'QUATERNION'
                pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(a * scale))
                if frame is not None:
                    pb.keyframe_insert("rotation_quaternion", frame=frame, group="fingers")
