"""Clean-ups on a mocap Result (UPDATES rule 7 and the jitter scan):
  ground(arm, res)  - feet on the floor every frame: lowers a body that floats, lifts one that sinks (standing clips)
  dejitter(res)     - light smoothing of the retargeted rotations and hips, so heads and hands don't shake"""
import numpy as np
import mocap


def ground(arm, res, tol=0.003, every=2):
    import bpy
    scn = bpy.context.scene
    meshes = mocap.body_meshes(arm)
    f0, f1 = res.frames
    fs = list(range(f0, f1 + 1, every))
    if fs[-1] != f1: fs.append(f1)
    z = []
    for f in fs:
        scn.frame_set(f)
        pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=3)
        z.append(pts[:, 2].min())
    z = np.interp(np.arange(f0, f1 + 1), fs, z)
    d = z - (res.floor_z + tol)                  # > 0 floats, < 0 sinks
    off = mocap.smooth(d, 1.2)
    rest = d - off                               # what is left after the smooth drop; lift anything still under
    lift = np.maximum(0.0, -rest)
    if lift.max() > 0:
        kk = 3
        pad = np.concatenate([np.zeros(kk), lift, np.zeros(kk)])
        lift = mocap.smooth(np.max([pad[i:i + len(lift)] for i in range(2 * kk + 1)], axis=0), 1.0)
    dz = -off + lift
    res.hips = res.hips + np.stack([0 * dz, 0 * dz, dz], 1)
    mocap.write_action(res.T, res.M, res.hips, f0, res.action.name)
    return float(np.abs(d).max()), float(np.abs(d + dz).max())


def _orth(R):
    U, _, Vt = np.linalg.svd(R)
    D = np.ones(R.shape[:-2] + (3,)); D[..., 2] = np.sign(np.linalg.det(U @ Vt))
    return U @ (D[..., None] * Vt)


def dejitter(res, sigma=1.0, write=True):
    M = mocap.smooth(res.M, sigma)
    res.M = _orth(M)
    res.hips = mocap.smooth(res.hips, sigma)
    if write:
        mocap.write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)
    return res
