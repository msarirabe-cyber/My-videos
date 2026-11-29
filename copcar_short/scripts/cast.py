"""Bring the MakeHuman cast (assets/characters/mh_cast) into a scene and drive them with CMU mocap.
    import cast
    rig = cast.load("idiot")                     # appends the .blend, applies look_cast (glasses / badge ...)
    res = cast.mocap(rig, seq, at=(x, y), heading=deg, floor_z=0.0)
    cast.expr(rig, "shock", frame)               # face key (blends: key the previous expression a few frames before)
"""
import os, sys, math, bpy
from mathutils import Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..")
MH = os.path.join(REPO, "assets", "characters", "mh_cast")
for p in (os.path.join(MH, "scripts"), os.path.join(REPO, "mocap")):
    if p not in sys.path:
        sys.path.insert(0, p)
import look_cast, face, pose_cast, mocap  # noqa: E402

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


def load(who):
    path = os.path.join(MH, f"{who}.blend")
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    for o in dst.objects:
        if o is not None and o.name not in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.link(o)
    look_cast.apply(who)
    rig = bpy.data.objects[look_cast.CFG[who]["name"] + ".rig"]
    return rig


def upright(rig, bones=("Spine", "Spine1", "Spine2", "Neck", "neck02", "neck03", "Head")):
    """remove the sideways lean of spine/neck/head on every keyed frame (owner: posture straight, head level)"""
    act = rig.animation_data.action
    for bn in bones:
        pb = rig.pose.bones.get(bn)
        if pb is None:
            continue
        fc = [act.fcurves.find(f'pose.bones["{bn}"].rotation_quaternion', index=i) for i in range(4)]
        if not all(fc):
            continue
        mat = rig.matrix_world.to_3x3() @ pb.bone.matrix_local.to_3x3()
        axes = [mat.col[i].normalized() for i in range(3)]
        k = max(range(3), key=lambda i: abs(axes[i].dot(Vector((0, -1, 0)))))
        ax = Vector([1.0 if i == k else 0.0 for i in range(3)])
        for kp in zip(*[f.keyframe_points for f in fc]):
            q = Quaternion([p.co.y for p in kp]).normalized()
            p = Vector((q.x, q.y, q.z)).project(ax)
            tw = Quaternion((q.w, p.x, p.y, p.z)).normalized()
            sw = q @ tw.inverted()
            for i in range(4):
                kp[i].co.y = sw[i]
    for f in act.fcurves:
        f.update()


def mocap_apply(rig, seq, start_frame=1, **kw):
    res = mocap.apply(rig, seq, start_frame=start_frame, **kw)
    pose_cast.strip_fcurves(rig, face_bones())
    upright(rig)
    pose_cast.relax_hands(rig)
    return res


def rewrite(rig, res):
    """write res.M / res.hips back after editing them (IK), keeping face/finger/upright fixes"""
    mocap.write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)
    pose_cast.strip_fcurves(rig, face_bones())
    upright(rig)
    pose_cast.relax_hands(rig)


def expr(rig, name, frame, scale=1.0):
    face.key_expression(rig, name, frame, units(), scale)
