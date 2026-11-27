"""small pose helpers on top of mocap: aim a bone's world direction (swing only)"""
import bpy
from mathutils import Vector, Matrix


def aim(rig, bone, direction, roll_ref=None):
    """rotate pose bone so its head->tail points along `direction` (world)"""
    bpy.context.view_layer.update()
    pb = rig.pose.bones[bone]
    mw = rig.matrix_world
    h = mw @ pb.head; t = mw @ pb.tail
    cur = (t - h).normalized(); want = Vector(direction).normalized()
    q = cur.rotation_difference(want)
    Mw = mw @ pb.matrix
    R = q.to_matrix().to_4x4()
    newW = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ Mw
    pb.matrix = mw.inverted() @ newW
    bpy.context.view_layer.update()
