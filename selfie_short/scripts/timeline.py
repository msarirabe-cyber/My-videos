"""word timings (Whisper) + camera path helpers"""
import json, math, numpy as np
FPS = 30
WORDS = [(w.strip(), s, e) for w, s, e in json.load(open('/home/user/My-videos/selfie_short/words.json'))]
END_T = 26.0
N_FRAMES = int(END_T * FPS)          # 780


def fr(t):
    """scene frame for time t (s); frame 1 = t 0"""
    return int(round(t * FPS)) + 1


def word_t(i):
    return WORDS[i][1]


def ease_out(x):
    """fast start, soft landing (most distance in the first half)"""
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 2.6


def ease_io(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def catmull(pts, u):
    """point on a Catmull-Rom spline through pts at u in [0,1]"""
    pts = [np.array(p, float) for p in pts]
    if len(pts) == 2:
        return pts[0] * (1 - u) + pts[1] * u
    P = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    n = len(pts) - 1
    s = min(u * n, n - 1e-9); i = int(s); t = s - i
    p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)


class CamTrack:
    """camera = list of segments; each segment: frames [f0,f1], waypoints for location and
    target, lens a->b, roll a->b, easing. Evaluated per frame and keyed (linear between keys)."""

    def __init__(self):
        self.segs = []

    def add(self, f0, f1, locs, tgts, lens=(35, 35), roll=(0, 0), ease=ease_out, name='', ups=None, fn=None):
        """fn(f, e) -> (loc, tgt, up) overrides locs/tgts/ups (camera relative to a moving object)"""
        self.segs.append(dict(f0=f0, f1=f1, locs=locs, tgts=tgts, lens=lens, roll=roll, ease=ease, name=name, ups=ups, fn=fn))
        return self

    def at(self, f):
        seg = None
        for s in self.segs:
            if s['f0'] <= f <= s['f1']:
                seg = s
        if seg is None:
            seg = self.segs[0] if f < self.segs[0]['f0'] else self.segs[-1]
        u = (f - seg['f0']) / max(1, seg['f1'] - seg['f0'])
        e = seg['ease'](u)
        if seg['fn'] is not None:
            loc, tgt, up = seg['fn'](f, e)
            lens = seg['lens'][0] + (seg['lens'][1] - seg['lens'][0]) * e
            return np.array(loc), np.array(tgt), lens, 0.0, np.array(up)
        loc = catmull(seg['locs'], e); tgt = catmull(seg['tgts'], e)
        lens = seg['lens'][0] + (seg['lens'][1] - seg['lens'][0]) * e
        roll = seg['roll'][0] + (seg['roll'][1] - seg['roll'][0]) * e
        up = catmull(seg['ups'], e) if seg['ups'] is not None else np.array([0, 0, 1.0])
        if seg['fn'] is not None:
            loc, tgt, up = seg['fn'](f, e)
        return loc, tgt, lens, roll, up

    def key(self, cam, f_from, f_to):
        import bpy
        from mathutils import Vector
        cam.rotation_mode = 'XYZ'
        for f in range(f_from, f_to + 1):
            loc, tgt, lens, roll, up = self.at(f)
            cam.location = Vector(loc)
            fw = np.array(tgt) - np.array(loc); fw /= np.linalg.norm(fw)
            upv = np.array(up, float); upv = upv - fw * (upv @ fw); upv /= np.linalg.norm(upv)
            rt = np.cross(fw, upv)
            from mathutils import Matrix
            R = Matrix(np.stack([rt, upv, -fw], 1).tolist())
            cam.rotation_euler = R.to_euler('XYZ', cam.rotation_euler)
            if roll:
                cam.rotation_euler.rotate_axis('Z', math.radians(roll))
            cam.data.lens = lens
            cam.keyframe_insert('location', frame=f)
            cam.keyframe_insert('rotation_euler', frame=f)
            cam.data.keyframe_insert('lens', frame=f)
        # euler continuity
        act = cam.animation_data.action
        for fc in act.fcurves:
            if fc.data_path == 'rotation_euler':
                prev = None
                for kp in fc.keyframe_points:
                    if prev is not None:
                        while kp.co[1] - prev > math.pi: kp.co[1] -= 2 * math.pi
                        while kp.co[1] - prev < -math.pi: kp.co[1] += 2 * math.pi
                    prev = kp.co[1]
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
        for fc in cam.data.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
