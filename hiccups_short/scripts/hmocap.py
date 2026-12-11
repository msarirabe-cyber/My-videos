"""Masked mocap layering in CMU source space (UPDATES 2026-11-29 rule 1: each bone group comes from a real clip).
OSeq = mocap.Sequence + overlays:
  replace(joints, clip, timemap, weights): those joints' LOCAL rotations come from another clip
      timemap = [(out_sec, clip_sec), ...] piecewise-linear; weights = [(out_sec, w), ...] (0..1, eased)
  additive(joints, clip, ref_sec, timemap, weights, gain): adds the clip's motion relative to ref_sec
Every overlay is real CMU data; nothing is hand-keyed."""
import sys, math
import numpy as np
sys.path.insert(0, '/home/user/My-videos/mocap')
import mocap

ARM = {s: [f'{s}Arm', f'{s}ForeArm', f'{s}Hand', f'{s}FingerBase', f'{s}HandIndex1', ('L' if s == 'Left' else 'R') + 'Thumb']
       for s in ('Left', 'Right')}
TORSO = ['LowerBack', 'Spine', 'Spine1', 'Neck', 'Neck1', 'Head', 'LeftShoulder', 'RightShoulder']


def _interp(keys, t):
    k = np.array(keys, float)
    return np.interp(t, k[:, 0], k[:, 1])


def _ease_w(keys, t):
    """piecewise weights with smoothstep easing inside each segment"""
    k = np.array(keys, float); out = np.empty_like(t)
    for n, x in enumerate(t):
        j = np.searchsorted(k[:, 0], x)
        if j <= 0: out[n] = k[0, 1]; continue
        if j >= len(k): out[n] = k[-1, 1]; continue
        a, b = k[j - 1], k[j]; u = (x - a[0]) / max(1e-9, b[0] - a[0]); u = u * u * (3 - 2 * u)
        out[n] = a[1] + (b[1] - a[1]) * u
    return out


def _sample(b, secs):
    """clip local rotations at clip seconds (T-pose frame 0 skipped)"""
    fps = 1.0 / b.frame_time; t = np.clip(np.asarray(secs) * fps, 0, len(b.local) - 2) + 1
    i0 = np.floor(t).astype(int); i1 = np.minimum(i0 + 1, len(b.local) - 1); w = t - i0
    return mocap.slerp_mats(b.local[i0], b.local[i1], w[:, None])


class OSeq(mocap.Sequence):
    def __init__(self, fps=24):
        super().__init__(fps); self.layers = []

    def replace(self, joints, clip, timemap, weights):
        self.layers.append(('rep', joints, clip, None, timemap, weights, 1.0)); return self

    def additive(self, joints, clip, ref_sec, timemap, weights, gain=1.0):
        self.layers.append(('add', joints, clip, ref_sec, timemap, weights, gain)); return self

    def build(self):
        ref, loc, root, marks = super().build()
        n = len(loc); t = np.arange(n) / self.fps
        for kind, joints, clip, ref_sec, tmap, wkeys, gain in self.layers:
            b = mocap.load_clip(clip); ct = _interp(tmap, t); w = _ease_w(wkeys, t)
            src = _sample(b, ct)
            r0 = _sample(b, [ref_sec])[0] if kind == 'add' else None
            for jn in joints:
                j = ref.idx[jn]; sj = b.idx[jn]
                if kind == 'rep':
                    loc[:, j] = mocap.slerp_mats(loc[:, j], src[:, sj], w)
                else:
                    delta = np.einsum('ji,fjk->fik', r0[sj], src[:, sj])          # R_ref^T R_t (local)
                    eye = np.broadcast_to(np.eye(3), delta.shape)
                    d = mocap.slerp_mats(eye, delta, w * gain)
                    loc[:, j] = loc[:, j] @ d
        return ref, loc, root, marks
