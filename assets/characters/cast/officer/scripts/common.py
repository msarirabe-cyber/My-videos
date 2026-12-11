"""shared helpers: open the officer, pose with mocap, stage + render"""
import os, sys, math, bpy
import numpy as np
from mathutils import Vector, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
for p in (HERE, os.path.join(REPO, "mocap")):
    if p not in sys.path:
        sys.path.insert(0, p)
import mocap, mhlook, face, pose_cast, outfit  # noqa

_UNITS = None


def units():
    global _UNITS
    if _UNITS is None:
        _UNITS = face.load_units()
    return _UNITS


def face_bones():
    b = set()
    for u in units().values():
        b |= set(u)
    return b


def open_officer(path=None):
    bpy.ops.wm.open_mainfile(filepath=path or os.path.join(ROOT, "officer.blend"))
    return bpy.data.objects["Officer.rig"]


def upright(rig, bones=("Spine", "Spine1", "Spine2", "Neck", "neck02", "neck03", "Head")):
    """drop the sideways lean (twist about the forward axis) of spine/neck/head on every key (head level)"""
    act = rig.animation_data.action
    for bn in bones:
        pb = rig.pose.bones.get(bn)
        if pb is None:
            continue
        fc = [act.fcurves.find(f'pose.bones["{bn}"].rotation_quaternion', index=i) for i in range(4)]
        if not all(fc):
            continue
        mat = rig.matrix_world.to_3x3().normalized() @ pb.bone.matrix_local.to_3x3()
        axes = [mat.col[i].normalized() for i in range(3)]
        k = max(range(3), key=lambda i: abs(axes[i].dot(Vector((0, -1, 0)))))
        ax = Vector([1.0 if i == k else 0.0 for i in range(3)])
        n = len(fc[0].keyframe_points)
        Q = np.empty((4, n * 2))
        for i in range(4):
            fc[i].keyframe_points.foreach_get("co", Q[i])
        q = Q[:, 1::2].T
        for t in range(n):
            qq = Quaternion(q[t]).normalized()
            p = Vector((qq.x, qq.y, qq.z)).project(ax)
            tw = Quaternion((qq.w, p.x, p.y, p.z)).normalized()
            q[t] = tuple(qq @ tw.inverted())
        for i in range(4):
            Q[i, 1::2] = q[:, i]
            fc[i].keyframe_points.foreach_set("co", Q[i]); fc[i].update()


def stage(wall=(0.05, 0.12, 0.14)):
    mhlook.stage(wall)


def render_settings(w, h, spp):
    mhlook.render_settings(w, h, spp)
    sc = bpy.context.scene
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 6
    sc.render.threads_mode = 'AUTO'


def camera(loc, target, lens=50):
    return mhlook.camera(loc, target, lens)


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def turn(rig, deg):
    """turn the character (not the camera) about its hips"""
    hips = rig.matrix_world @ rig.pose.bones["Hips"].head
    rig.rotation_mode = 'XYZ'
    rig.rotation_euler.z = math.radians(deg)
    bpy.context.view_layer.update()
