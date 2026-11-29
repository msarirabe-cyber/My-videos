"""Shared helpers for friend_man: paths, idle posing after mocap.apply, upright fix, face-bone/finger curve stripping."""
import os, sys, math, bpy
from mathutils import Vector, Quaternion, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "mocap"))
import mocap, face, pose_cast, look_friend  # noqa
import mocap_patch
mocap_patch.install(mocap)

NAME = "FriendMan"


def rig():
    return bpy.data.objects[NAME + ".rig"]


def face_bones():
    fb = set()
    for u in face.load_units().values():
        fb |= set(u)
    return fb


def strip(rig_, bones):
    act = rig_.animation_data and rig_.animation_data.action
    if not act:
        return
    bones = set(bones)
    for fc in list(act.fcurves):
        if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] in bones:
            act.fcurves.remove(fc)


def upright(rig_, bones=("Spine", "Spine1", "Spine2", "Neck", "neck02", "neck03", "Head"), amount=1.0):
    """remove the sideways lean (twist about the bone's forward axis) of spine/neck/head on every keyed frame
    (owner rule: head level, no sideways tilt). amount<1 removes only part of it."""
    act = rig_.animation_data.action
    for bn in bones:
        pb = rig_.pose.bones.get(bn)
        if pb is None:
            continue
        fc = [act.fcurves.find(f'pose.bones["{bn}"].rotation_quaternion', index=i) for i in range(4)]
        if not all(fc):
            continue
        mat = (rig_.matrix_world.to_3x3() @ pb.bone.matrix_local.to_3x3())
        axes = [mat.col[i].normalized() for i in range(3)]
        k = max(range(3), key=lambda i: abs(axes[i].dot(Vector((0, -1, 0)))))
        ax = Vector([1.0 if i == k else 0.0 for i in range(3)])
        n = len(fc[0].keyframe_points)
        import numpy as np
        co = [np.empty(n * 2) for _ in range(4)]
        for i in range(4):
            fc[i].keyframe_points.foreach_get("co", co[i])
        vals = np.stack([c.reshape(-1, 2)[:, 1] for c in co], 1)
        for j in range(n):
            q = Quaternion(vals[j]).normalized()
            p = Vector((q.x, q.y, q.z)).project(ax)
            tw = Quaternion((q.w, p.x, p.y, p.z)).normalized()
            if amount < 1.0:
                tw = Quaternion().slerp(tw, amount)
            sw = q @ tw.inverted()
            vals[j] = tuple(sw)
        for i in range(4):
            c = co[i].reshape(-1, 2); c[:, 1] = vals[:, i]
            fc[i].keyframe_points.foreach_set("co", c.ravel())
            fc[i].update()


def idle_pose(clip="idle_standing", start=0.0, end=4.0, frame=12):
    """pose from the library's calm standing idle (friend_man__idle_stand) when the file has it"""
    r = rig()
    act = bpy.data.actions.get("friend_man__idle_stand")
    if act is not None and clip == "idle_standing":
        for pb in r.pose.bones:
            pb.rotation_mode = 'QUATERNION'
        r.animation_data_create()
        r.animation_data.action = act.copy()          # stills set expressions by hand: drop the idle's lid keys
        strip(r, face_bones())
        bpy.context.scene.frame_set(frame)
        return None
    seq = mocap.Sequence(fps=30); seq.add(clip, start=start, end=end)
    res = mocap.apply(r, seq, start_frame=1, at=(0, 0), heading=0)
    upright(r)
    strip(r, face_bones())
    pose_cast.relax_hands(r)
    bpy.context.scene.frame_set(frame)
    return res
