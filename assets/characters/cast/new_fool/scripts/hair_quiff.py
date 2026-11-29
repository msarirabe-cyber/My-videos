"""Give MakeHuman 'short02' hair The Fool's quiff: the hair over the forehead is swept UP and a little forward,
the outer layer more than the inner one (so the hair stays attached to the scalp), sides/back untouched.
Works on the rest coordinates (base + every shape key moved by the same delta)."""
import numpy as np


def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def quiff(rig, hair, lift=0.028, fwd=0.018):
    me = hair.data
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
    mw = np.array(hair.matrix_world)
    W = co @ mw[:3, :3].T + mw[:3, 3]
    eL = np.array(rig.matrix_world @ rig.data.bones["eye.L"].head_local)
    eR = np.array(rig.matrix_world @ rig.data.bones["eye.R"].head_local)
    em = (eL + eR) / 2
    top = W[:, 2].max()
    # head centre ~ 3 cm above the eyes, 8 cm behind them
    c = em + np.array([0, 0.08, 0.03])
    d = W - c
    r = np.linalg.norm(d, axis=1)
    front = _smooth(-(W[:, 1] - em[1]), -0.07, 0.0)                 # 1 at the hairline, 0 at the crown
    upper = _smooth(W[:, 2], em[2] + 0.04, em[2] + 0.10)             # only above the brows
    side = 1 - _smooth(np.abs(W[:, 0] - em[0]), 0.025, 0.065)        # centre of the forehead
    layer = _smooth(r, np.percentile(r, 20), np.percentile(r, 95))   # outer layer moves more
    w = front * upper * side * (0.35 + 0.65 * layer)
    delta = np.zeros_like(W)
    delta[:, 2] = lift * w
    delta[:, 1] = -fwd * w
    dl = delta @ np.linalg.inv(mw[:3, :3]).T
    me.vertices.foreach_set("co", (co + dl).ravel())
    if me.shape_keys:
        for kb in me.shape_keys.key_blocks:
            k = np.empty(n * 3); kb.data.foreach_get("co", k)
            kb.data.foreach_set("co", (k.reshape(n, 3) + dl).ravel())
    me.update()
    return float(w.max())
