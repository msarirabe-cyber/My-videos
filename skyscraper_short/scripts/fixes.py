"""Posture fixes applied after mocap.apply.

upright(arm, frames): removes the SIDEWAYS lean (roll in the body's frontal plane) of the spine,
neck and head on every frame, keeping forward/back lean and turns (owner rule 2026-11-29:
straight posture, head level, never a sideways neck/head tilt). Only for upright bodies
(standing, hanging, posing) - not for lying/falling frames.
"""
import math
import bpy
from mathutils import Matrix, Vector

CHAIN = ('Spine', 'Spine1', 'Spine2', 'Neck', 'Head')


def _bone(arm, canon):
    import mocap
    for b in arm.pose.bones:
        if mocap.canonical(b.name) == canon:
            return b
    return None


def upright(arm, frames, keep=0.0):
    sc = bpy.context.scene
    bones = [b for b in (_bone(arm, c) for c in CHAIN) if b is not None]
    hips = _bone(arm, 'Hips')
    for f in frames:
        sc.frame_set(f)
        for pb in bones:
            bpy.context.view_layer.update()
            # body forward axis in armature space: hips' forward, flattened
            hm = hips.matrix.to_3x3()
            up_arm = (arm.matrix_world.inverted().to_3x3() @ Vector((0, 0, 1))).normalized()
            fwd = hm @ Vector((0, 0, 1))
            fwd = (fwd - up_arm * fwd.dot(up_arm)).normalized()
            y = (pb.matrix.to_3x3() @ Vector((0, 1, 0))).normalized()      # bone points up the chain
            yp = (y - fwd * y.dot(fwd))
            if yp.length < 1e-6:
                continue
            yp.normalize()
            ang = math.atan2(fwd.dot(up_arm.cross(yp)), up_arm.dot(yp))
            ang *= (1.0 - keep)
            if abs(ang) < 1e-4:
                continue
            R = Matrix.Rotation(-ang, 4, fwd)
            h = pb.head.copy()
            pb.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ pb.matrix
            bpy.context.view_layer.update()
            pb.keyframe_insert('rotation_quaternion', frame=f)
