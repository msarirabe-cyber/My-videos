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


HEIGHT = 1.78          # owner: both are normal adult men of about the same height (1.75-1.82 m)


def standing_height(rig):
    """rest-pose height (soles to top of head/hair) of the visible meshes"""
    import numpy as np
    pp = rig.data.pose_position; rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    zs = []
    for o in bpy.data.objects:
        if o.parent == rig and o.type == 'MESH' and any(k in o.name for k in ("short", "shoes")) or o.name == rig.name[:-4]:
            e = o.evaluated_get(dg); me = e.to_mesh()
            a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", a)
            a = a.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
            zs.append((a[:, 2].min(), a[:, 2].max())); e.to_mesh_clear()
    rig.data.pose_position = pp; bpy.context.view_layer.update()
    return max(z[1] for z in zs) - min(z[0] for z in zs)


def load(who, height=HEIGHT):
    path = os.path.join(MH, f"{who}.blend")
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    for o in dst.objects:
        if o is not None and o.name not in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.link(o)
    look_cast.apply(who)
    rig = bpy.data.objects[look_cast.CFG[who]["name"] + ".rig"]
    if height:
        h0 = standing_height(rig)
        rig.scale = rig.scale * (height / h0)               # scale BEFORE any mocap (UPDATES 2026-11-29)
        bpy.context.view_layer.update()
        print("HEIGHT", who, round(h0, 3), "->", round(standing_height(rig), 3))
    return rig


def smooth_action(rig, sigma=1.6, skip=()):
    """Gaussian smoothing of every per-frame pose curve (rotation + hips location) - removes mocap/IK
    shake (UPDATES 2026-11-29 jitter scan). Face bones / sparse keys are left alone."""
    import numpy as np
    from scipy.ndimage import gaussian_filter1d
    act = rig.animation_data.action
    for fc in act.fcurves:
        if not fc.data_path.startswith('pose.bones["'):
            continue
        bn = fc.data_path.split('"')[1]
        if bn in skip:
            continue
        kp = fc.keyframe_points
        if len(kp) < 8:
            continue
        co = np.empty(len(kp) * 2); kp.foreach_get("co", co); co = co.reshape(-1, 2)
        if np.max(np.diff(co[:, 0])) > 1.01:           # only dense per-frame curves
            continue
        co[:, 1] = gaussian_filter1d(co[:, 1], sigma, mode='nearest')
        kp.foreach_set("co", co.ravel())
        fc.update()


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
    if name == "blink":
        return blink(rig, frame)
    face.key_expression(rig, name, frame, units(), scale)


def _fc_val(idb, path, idx, frame, default):
    ad = idb.animation_data
    if ad and ad.action:
        fc = ad.action.fcurves.find(path, index=idx)
        if fc:
            return fc.evaluate(frame)
    return default


def blink(rig, frame):
    """a blink LAYERED on top of whatever expression is on the face (a blink must not wipe a smile):
    the face at frame-2 and frame+3 is keyed as it is, and at `frame` the lids are closed on top of it"""
    U = units()
    lid = {}
    for un in ("LeftUpperLidClosed", "RightUpperLidClosed"):
        for bn, q in U[un].items():
            lid[bn] = lid.get(bn, Quaternion()) @ Quaternion(q)
    bones = face_bones()
    shapes = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig and o.data.shape_keys]

    def state(f):
        B = {bn: Quaternion([_fc_val(rig, f'pose.bones["{bn}"].rotation_quaternion', i, f, (1, 0, 0, 0)[i])
                             for i in range(4)]) for bn in bones}
        S = {(o.name, k.name): _fc_val(o.data.shape_keys, f'key_blocks["{k.name}"].value', 0, f, k.value)
             for o in shapes for k in o.data.shape_keys.key_blocks if k.name[:1].islower() and not k.name.startswith('$')}
        return B, S

    snaps = {f: state(f) for f in (frame - 2, frame, frame + 3)}
    for f, (B, S) in snaps.items():
        for bn, q in B.items():
            if f == frame and bn in lid:
                q = q @ lid[bn]
            pb = rig.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f, group="face")
        for o in shapes:
            for k in o.data.shape_keys.key_blocks:
                if (o.name, k.name) in S:
                    k.value = S[(o.name, k.name)]; k.keyframe_insert("value", frame=f)
