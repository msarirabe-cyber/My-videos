"""posing helpers for stills/tests: load a library action (or retarget a clip), clean head/face/fingers"""
import os, sys, bpy
HERE = os.path.dirname(os.path.abspath(__file__))
import common, mocap, pose_cast, headlevel
LIB = os.path.join(HERE, "..")


def load_action(name):
    """append officer__<name> from the mocap library blends"""
    full = name if name.startswith("officer__") else "officer__" + name
    if full in bpy.data.actions:
        return bpy.data.actions[full]
    import glob
    for p in sorted(glob.glob(os.path.join(LIB, "officer_mocap_library*.blend"))):
        with bpy.data.libraries.load(p, link=False) as (src, dst):
            if full in src.actions:
                dst.actions = [full]
        if full in bpy.data.actions:
            return bpy.data.actions[full]
    raise KeyError(full)


def use_action(rig, name, slot_offset=0):
    act = load_action(name)
    if rig.animation_data is None:
        rig.animation_data_create()
    rig.animation_data.action = act
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    return act


def retarget(rig, clip, start=0.0, end=None, at=(0, 0), heading=0, start_frame=1):
    seq = mocap.Sequence(fps=30); seq.add(clip, start=start, end=end)
    res = mocap.apply(rig, seq, start_frame=start_frame, at=at, heading=heading)
    pose_cast.strip_fcurves(rig, common.face_bones() | {b.name for b in rig.data.bones if "Hand" in b.name and b.name[-1] in "123"})
    common.upright(rig)
    headlevel.level_head(rig, res.frames); headlevel.level_head(rig, res.frames)
    pose_cast.relax_hands(rig, frame=start_frame)
    return res
