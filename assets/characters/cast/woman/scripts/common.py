"""Shared helpers for cast/woman scripts."""
import os, sys, math, bpy
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "mocap"))
from mathutils import Vector, Quaternion
import face, pose_cast

N = "Woman"


def rig():
    return bpy.data.objects[N + ".rig"]


def face_bones():
    fb = set()
    for u in face.load_units().values():
        fb |= set(u)
    # eyes are driven by the eye-direction control, not mocap
    fb |= {"eye.L", "eye.R"}
    return fb


def strip(rig, bones):
    act = rig.animation_data and rig.animation_data.action
    if not act:
        return
    bones = set(bones)
    for fc in list(act.fcurves):
        if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] in bones:
            act.fcurves.remove(fc)


def upright(rig, bones=("Spine", "Spine1", "Spine2", "Neck", "neck02", "neck03", "Head"), keep=0.0):
    """remove the sideways lean (twist about the bone's forward axis) of spine/neck/head on every key
    (owner 2026-11-29: head level, never a sideways tilt). keep = fraction of the lean to keep."""
    act = rig.animation_data.action
    for bn in bones:
        pb = rig.pose.bones.get(bn)
        if pb is None:
            continue
        fc = [act.fcurves.find(f'pose.bones["{bn}"].rotation_quaternion', index=i) for i in range(4)]
        if not all(fc):
            continue
        mat = (rig.matrix_world.to_3x3() @ pb.bone.matrix_local.to_3x3())
        axes = [mat.col[i].normalized() for i in range(3)]
        k = max(range(3), key=lambda i: abs(axes[i].dot(Vector((0, -1, 0)))))
        ax = Vector([1.0 if i == k else 0.0 for i in range(3)])
        n = len(fc[0].keyframe_points)
        import numpy as np
        Q = np.empty((4, n * 2))
        for i in range(4):
            fc[i].keyframe_points.foreach_get("co", Q[i]);
        Q = Q.reshape(4, n, 2)
        for j in range(n):
            q = Quaternion(Q[:, j, 1]).normalized()
            p = Vector((q.x, q.y, q.z)).project(ax)
            tw = Quaternion((q.w, p.x, p.y, p.z)).normalized()
            if keep:
                tw = Quaternion().slerp(tw, 1 - keep)
            sw = q @ tw.inverted()
            Q[:, j, 1] = list(sw)
        for i in range(4):
            fc[i].keyframe_points.foreach_set("co", Q[i].ravel())
            fc[i].update()


def bbox_world(objs, dg=None):
    import numpy as np
    dg = dg or bpy.context.evaluated_depsgraph_get()
    P = []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
        mw = np.array(e.matrix_world)
        P.append(c.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    return np.concatenate(P)
