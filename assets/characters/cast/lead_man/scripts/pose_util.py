"""pose helpers on top of mocap.apply for lead_man"""
import os, sys, bpy
from mathutils import Vector, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "mocap"))
import mocap, lead


def upright(rig, bones=("Spine", "spine04", "Spine1", "spine02", "Spine2", "Neck", "neck02", "neck03", "Head"), act=None):
    """remove the sideways lean (twist about the bone-local axis nearest world forward) of spine/neck/head
    on every keyed frame (owner 2026-11-29: head always level)"""
    act = act or rig.animation_data.action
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
        vals = np.empty((4, n * 2))
        for i in range(4):
            fc[i].keyframe_points.foreach_get("co", vals[i])
        V = vals[:, 1::2]
        for t in range(n):
            q = Quaternion(V[:, t]).normalized()
            p = Vector((q.x, q.y, q.z)).project(ax)
            tw = Quaternion((q.w, p.x, p.y, p.z)).normalized()
            sw = q @ tw.inverted()
            V[:, t] = tuple(sw)
        vals[:, 1::2] = V
        for i in range(4):
            fc[i].keyframe_points.foreach_set("co", vals[i]); fc[i].update()


def idle_pose(rig, clip="idle_standing", start=0.0, end=3.0, frame=20):
    seq = mocap.Sequence(fps=30); seq.add(clip, start=start, end=end)
    res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0)
    upright(rig)
    lead.strip_bones(rig, lead.FACE_BONES | lead.FINGER_BONES)
    lead.relax_hands(rig)
    bpy.context.scene.frame_set(frame)
    return res


def smooth_action(act, sigma=1.0, bones=None, skip=()):
    """Gaussian smoothing of every quaternion / location fcurve group of the action (sign-continuous,
    re-normalised). bones=None -> all bones in the action."""
    import numpy as np
    from scipy.ndimage import gaussian_filter1d
    groups = {}
    for fc in act.fcurves:
        if not fc.data_path.startswith('pose.bones["'):
            continue
        bn = fc.data_path.split('"')[1]
        if (bones is not None and bn not in bones) or bn in skip:
            continue
        groups.setdefault((bn, fc.data_path.rsplit('.', 1)[1]), {})[fc.array_index] = fc
    for (bn, prop), fcs in groups.items():
        idx = sorted(fcs)
        n = len(fcs[idx[0]].keyframe_points)
        if n < 5 or any(len(fcs[i].keyframe_points) != n for i in idx):
            continue
        V = np.empty((len(idx), n))
        co = np.empty(n * 2)
        for k, i in enumerate(idx):
            fcs[i].keyframe_points.foreach_get("co", co); V[k] = co[1::2]
        frames = co[0::2].copy()
        if prop == "rotation_quaternion" and len(idx) == 4:
            Q = V.T.copy()
            for t in range(1, n):
                if np.dot(Q[t], Q[t - 1]) < 0:
                    Q[t] = -Q[t]
            Q = gaussian_filter1d(Q, sigma, axis=0, mode='nearest')
            Q /= np.linalg.norm(Q, axis=1, keepdims=True)
            V = Q.T
        else:
            V = gaussian_filter1d(V, sigma, axis=1, mode='nearest')
        for k, i in enumerate(idx):
            co[0::2] = frames; co[1::2] = V[k]
            fcs[i].keyframe_points.foreach_set("co", co); fcs[i].update()


def floor_fix(rig, act, frames, floor_z=0.0, tol=0.004):
    """raise the Hips (action location keys) on frames where any visible mesh of the character dips below the
    floor; the lift is spread smoothly (dilate + Gaussian) so it never pops"""
    import numpy as np
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    sc = bpy.context.scene
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig and o.visible_get()]
    f0, f1 = frames
    need = np.zeros(f1 - f0 + 1)
    for k, f in enumerate(range(f0, f1 + 1)):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        mz = 1e9
        for o in meshes:
            e = o.evaluated_get(dg); me = e.to_mesh()
            c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
            W = np.array(e.matrix_world)
            mz = min(mz, float((c.reshape(-1, 3) @ W[:3, 2:3].ravel()[:3] if False else (c.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3])[:, 2]).min()))
            e.to_mesh_clear()
        need[k] = max(0.0, floor_z + tol - mz)
    if need.max() <= tol:
        return 0.0
    lift = gaussian_filter1d(maximum_filter1d(need, 7), 1.5)
    lift = np.maximum(lift, need)
    hb = rig.pose.bones["Hips"].bone
    Rl = np.array(hb.matrix_local)[:3, :3]
    Rw = np.array(rig.matrix_world)[:3, :3]
    for i in range(3):
        fc = act.fcurves.find('pose.bones["Hips"].location', index=i)
        if fc is None:
            continue
        n = len(fc.keyframe_points)
        co = np.empty(n * 2); fc.keyframe_points.foreach_get("co", co)
        fr = co[0::2].astype(int)
        # world +Z lift expressed in the Hips bone's local axes
        dl = (Rl.T @ np.linalg.inv(Rw) @ np.array([0, 0, 1.0]))[i]
        for t, f in enumerate(fr):
            if f0 <= f <= f1:
                co[2 * t + 1] += dl * lift[f - f0]
        fc.keyframe_points.foreach_set("co", co); fc.update()
    return float(lift.max())
