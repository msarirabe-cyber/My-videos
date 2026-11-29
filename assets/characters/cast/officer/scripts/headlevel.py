"""Owner rule: head always level. Remove the world roll of the head (ear-to-shoulder tilt) on every frame while the
body is upright, by a counter-rotation about the head's own forward axis (smoothed, faded out when lying down)."""
import math, bpy
import numpy as np
from mathutils import Quaternion, Vector
from scipy.ndimage import gaussian_filter1d


def level_head(rig, frames, bone="Head", keep=0.0):
    act = rig.animation_data.action
    fc = [act.fcurves.find(f'pose.bones["{bone}"].rotation_quaternion', index=i) for i in range(4)]
    if not all(fc):
        return 0.0
    sc = bpy.context.scene
    f0, f1 = frames
    corr, w = [], []
    pb = rig.pose.bones[bone]
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        m = (rig.matrix_world @ pb.matrix).to_3x3().normalized()
        X, Y = m.col[0], m.col[1]
        corr.append(math.atan2(-X.z, Y.z))
        w.append(float(np.clip((Y.z - 0.35) / 0.25, 0, 1)))
    a = np.clip(np.unwrap(np.array(corr)), -0.6, 0.6) * np.array(w)
    a = gaussian_filter1d(a * (1 - keep), 1.5)
    n = len(fc[0].keyframe_points)
    Q = np.empty((4, n * 2))
    for i in range(4):
        fc[i].keyframe_points.foreach_get("co", Q[i])
    fr = Q[0, 0::2].astype(int)
    for t in range(n):
        k = fr[t] - f0
        if 0 <= k < len(a):
            q = Quaternion(Q[:, 2 * t + 1]) @ Quaternion(Vector((0, 0, 1)), a[k])
            Q[:, 2 * t + 1] = tuple(q)
    for i in range(4):
        fc[i].keyframe_points.foreach_set("co", Q[i]); fc[i].update()
    return float(np.degrees(np.abs(a).max()))
