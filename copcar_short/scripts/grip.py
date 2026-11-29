"""Hands that really hold things (UPDATES 2026-11-29): orient the hand, then curl each finger joint step by step
(within CLAUDE.md 10.2 limits) and stop the joint the moment its phalanx touches the object (<= 2-3 mm).
    grip.autogrip(rig, "Right", [handle_obj, door_obj], frame)"""
import math, bpy, bmesh
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree

FINGERS = ("Index", "Middle", "Ring", "Pinky")
RAD = {1: 0.0085, 2: 0.0078, 3: 0.007}       # phalanx radius (skin) for the contact test
LIMIT = {1: 90, 2: 105, 3: 80}


def bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        b2 = bmesh.new(); b2.from_mesh(me); b2.transform(e.matrix_world)
        tmp = bpy.data.meshes.new("_t"); b2.to_mesh(tmp); b2.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        e.to_mesh_clear()
    t = BVHTree.FromBMesh(bm); bm.free()
    return t


def _seg_dist(tree, a, b, n=5):
    d = 1e9
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        h = tree.find_nearest(p)
        if h[0] is not None:
            d = min(d, h[3])
    return d


def _world(rig, pb):
    return rig.matrix_world @ pb.head, rig.matrix_world @ pb.tail


def autogrip(rig, side, objs, frame=None, step=3.0, gap=0.0025, thumb=True, spread=None):
    """curl the four fingers (and thumb) of `side` around objs; returns {bone: angle}"""
    tree = bvh(objs)
    out = {}
    chains = [(F, [f"{side}Hand{F}{k}" for k in (1, 2, 3)]) for F in FINGERS]
    if thumb:
        chains.append(("Thumb", [f"{side}HandThumb{k}" for k in (1, 2, 3)]))
    for F, bones in chains:
        for k, bn in enumerate(bones, 1):
            pb = rig.pose.bones.get(bn)
            if pb is None:
                continue
            pb.rotation_mode = 'QUATERNION'
            lim = LIMIT[k] if F != "Thumb" else (35, 50, 60)[k - 1]
            def colliding(angle):
                pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(angle))
                bpy.context.view_layer.update()
                for kk, bb in enumerate(bones[k - 1:], k):
                    a_, b_ = _world(rig, rig.pose.bones[bb])
                    if _seg_dist(tree, a_, b_) < RAD.get(kk, 0.007) + gap:
                        return True
                return False
            ang = 0.0
            touching = False
            if colliding(0.0):
                # already pressing on the object: curl toward the palm until this phalanx is just free
                while ang < lim and colliding(ang):
                    ang += step
                touching = True
            else:
                while ang < lim:
                    if colliding(ang + step):
                        touching = True
                        break
                    ang += step
            pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(ang))
            bpy.context.view_layer.update()
            out[bn] = (ang, touching)
            if frame is not None:
                pb.keyframe_insert("rotation_quaternion", frame=frame, group="grip")
    return out


def key_hand_pose(rig, side, frames, src_frame):
    """copy the finger rotations of src_frame onto other frames (hand fixed relative to the object)"""
    bpy.context.scene.frame_set(src_frame)
    vals = {}
    for pb in rig.pose.bones:
        if pb.name.startswith(side + "Hand") and pb.name != side + "Hand":
            vals[pb.name] = pb.rotation_quaternion.copy()
    for f in frames:
        for n, q in vals.items():
            pb = rig.pose.bones[n]; pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f, group="grip")


def contact_report(rig, side, objs):
    """distance of every finger phalanx to the object (negative = inside)"""
    tree = bvh(objs)
    rep = {}
    for pb in rig.pose.bones:
        if pb.name.startswith(side + "Hand") and pb.name[-1] in "123":
            a, b = _world(rig, pb)
            rep[pb.name] = round(_seg_dist(tree, a, b) - RAD.get(int(pb.name[-1]), 0.007), 4)
    return rep
