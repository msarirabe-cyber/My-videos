"""One continuous camera for the whole Short (no cuts). Positions/targets are smooth
Catmull-Rom splines through timed keys; within a framing the camera creeps, between
framings it glides. Changes of place (shop -> jail -> back office -> jail) happen behind a
dark bar passing right in front of the lens (foreground wipe)."""
import bpy, math, numpy as np
from mathutils import Vector
import mocap

SHOTS = []   # filled by build(): (t0, t1, number, purpose)


def head_track(ch, F):
    res = ch['res']; T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    h = P[:, T.map['Head']]; ht = P[:, T.j('HeadTop_End')] if T.j('HeadTop_End') is not None else h + [0, 0, 0.18]
    face = h * 0.55 + ht * 0.45

    def at(t):
        i = int(np.clip(round(t * 30) + 1 - res.frames[0], 0, len(face) - 1))
        return Vector(face[i])
    return at


def hips_track(ch):
    res = ch['res']

    def at(t):
        i = int(np.clip(round(t * 30) + 1 - res.frames[0], 0, len(res.hips) - 1))
        return Vector(res.hips[i])
    return at


def catmull(ts, ps, t):
    """non-uniform Catmull-Rom (C1) through points ps at times ts"""
    ts = np.asarray(ts, float); ps = [np.asarray(p, float) for p in ps]
    i = int(np.clip(np.searchsorted(ts, t) - 1, 0, len(ts) - 2))
    t0, t1 = ts[i], ts[i + 1]; p0, p1 = ps[i], ps[i + 1]
    def tangent(k):
        if k == 0:
            return (ps[1] - ps[0]) / (ts[1] - ts[0])
        if k == len(ts) - 1:
            return (ps[-1] - ps[-2]) / (ts[-1] - ts[-2])
        return (ps[k + 1] - ps[k - 1]) / (ts[k + 1] - ts[k - 1])
    m0, m1 = tangent(i) * (t1 - t0), tangent(i + 1) * (t1 - t0)
    u = (t - t0) / (t1 - t0); u = min(max(u, 0), 1)
    h00 = 2 * u ** 3 - 3 * u ** 2 + 1; h10 = u ** 3 - 2 * u ** 2 + u; h01 = -2 * u ** 3 + 3 * u ** 2; h11 = u ** 3 - u ** 2
    return h00 * p0 + h10 * m0 + h01 * p1 + h11 * m1


class Seg:
    """a run of keys evaluated on one continuous spline (no teleports inside)"""
    def __init__(self):
        self.keys = []         # (t, eye_fn_or_vec, target_fn_or_vec, lens)

    def k(self, t, eye, tgt, lens):
        self.keys.append((t, eye, tgt, lens)); return self

    def eval(self, t):
        ts = [k[0] for k in self.keys]
        ev = lambda x, tt: np.array(x(tt) if callable(x) else x, float)
        # evaluate key positions at their own time (moving subjects), then spline
        eyes = [ev(k[1], k[0]) for k in self.keys]; tg = [ev(k[2], k[0]) for k in self.keys]
        e = catmull(ts, eyes, t); g = catmull(ts, tg, t)
        # inside a tracking key span with moving subjects: blend toward live positions
        i = int(np.clip(np.searchsorted(ts, t) - 1, 0, len(ts) - 2))
        a, b = self.keys[i], self.keys[i + 1]
        if callable(a[1]) and callable(b[1]) and getattr(a[1], 'live', False):
            e = ev(a[1], t) * 1.0
        if callable(a[2]) and callable(b[2]) and getattr(a[2], 'live', False):
            g = ev(a[2], t) * 1.0
        lens = np.interp(t, ts, [k[3] for k in self.keys])
        lt = [k[3] for k in self.keys]
        u = np.clip((t - ts[i]) / (ts[i + 1] - ts[i]), 0, 1); u = u * u * (3 - 2 * u)
        lens = lt[i] + (lt[i + 1] - lt[i]) * u
        return e, g, lens


def live(fn):
    fn.live = True; return fn


def build(cam, S, F):
    def tr(name):
        arr = S['tracks'][name]
        def at(t):
            x = t * 30; i = int(np.clip(math.floor(x), 0, len(arr) - 2)); u = x - i
            return Vector(arr[i] * (1 - u) + arr[i + 1] * u)
        return at
    jc_h = tr('jamie_counter'); jw_h = tr('jamie_walk'); fr_h = tr('friend'); jj_h = tr('jamie_jail')
    V = lambda *a: Vector(a)
    JB = S['JBARS_Y']; FJ = S['FLOOR_JAIL']
    jjx = S['J_J'][0]

    # ---- segment A: shop counter -> street -> walk -> door -> CCTV -> monitor  (0 - 14.65 s)
    A = Seg()
    A.k(0.00, lambda t: jc_h(t) + V(0.50, -0.58, 0.02), lambda t: jc_h(t) + V(0, 0, -0.01), 46)      # 1 face through bag
    A.k(0.95, lambda t: jc_h(t) + V(0.43, -0.50, 0.02), lambda t: jc_h(t) + V(0, 0, -0.01), 46)
    A.k(1.60, V(6.78, 14.62, 1.85), V(8.20, 16.45, 1.38), 24)                                        # 2 pull back: pointing at till
    A.k(2.00, V(6.72, 14.55, 1.87), V(8.20, 16.45, 1.38), 24)
    A.k(2.60, lambda t: jc_h(t) + V(0.14, -0.60, 0.10), lambda t: jc_h(t) + V(0, 0, 0.03), 40)       # 3 push in: the bag
    A.k(3.55, lambda t: jc_h(t) + V(0.12, -0.52, 0.08), lambda t: jc_h(t) + V(0, 0, 0.03), 42)
    A.k(3.85, lambda t: jc_h(t) + V(0.05, -0.12, 1.05), lambda t: jc_h(t) + V(0.0, 0.05, -1.0), 30)    # 4 crane straight up...
    A.k(4.10, V(6.9, 15.2, 6.3), V(6.6, 9.0, 0.0), 26)                                              #   ...through the roof
    A.k(4.65, V(6.3, 12.0, 7.6), V(6.1, -3.0, 0.0), 24)                                            #   the street + station lights
    A.k(5.00, V(6.3, 11.8, 7.3), V(6.1, -2.0, 0.0), 24)
    A.k(5.75, live(lambda t: (jw_h(t) + fr_h(t)) / 2 + V(0.05, 2.55, -0.25)), live(lambda t: (jw_h(t) + fr_h(t)) / 2 + V(0, 0, -0.25)), 30)   # 5 front retreat
    A.k(6.56, lambda t: (jw_h(t) + fr_h(t)) / 2 + V(0.05, 2.45, -0.22), lambda t: (jw_h(t) + fr_h(t)) / 2 + V(0, 0, -0.25), 30)
    A.k(7.20, lambda t: (jw_h(t) + fr_h(t)) / 2 + V(1.95, 1.05, -0.05), lambda t: (jw_h(t) + fr_h(t)) / 2 + V(0, 0, -0.22), 28)   # 6 side tracking
    A.k(8.40, lambda t: (jw_h(t) + fr_h(t)) / 2 + V(1.80, 0.98, -0.05), lambda t: (jw_h(t) + fr_h(t)) / 2 + V(0, 0, -0.22), 28)
    A.k(9.00, lambda t: fr_h(t) + V(0.10, 0.86, 0.0), lambda t: fr_h(t) + V(0, 0, -0.02), 44)        # 7 friend's scarf (push in)
    A.k(10.45, lambda t: fr_h(t) + V(0.08, 0.70, 0.0), lambda t: fr_h(t) + V(0, 0, -0.02), 46)
    A.k(11.20, lambda t: jw_h(t) + V(-0.38, 1.05, 0.0), lambda t: jw_h(t) + V(-0.24, 0, -0.04), 36)  # 8 reveal pan to Jamie
    A.k(13.20, lambda t: jw_h(t) + V(-0.30, 0.92, 0.0), lambda t: jw_h(t) + V(-0.20, 0, -0.04), 37)
    A.k(13.45, V(6.95, 13.55, 1.95), V(3.8, 14.6, 2.9), 34)                                         #   look up and round...
    A.k(13.72, V(7.55, 13.95, 2.35), V(9.0, 17.5, 3.1), 34)                                         #   ...through the window                                          # 9 through the window...
    A.k(13.95, V(8.45, 16.85, 2.95), V(10.05, 18.6, 3.42), 36)                                      #   ...to the CCTV camera
    A.k(14.30, V(8.30, 17.55, 2.30), V(10.05, 19.5, 2.02), 32)                                      #   follow the cable down
    A.k(14.65, V(8.42, 17.70, 2.27), V(10.05, 19.5, 2.02), 32)

    # ---- segment B: jail (14.65 - 16.0 s)
    B = Seg()
    B.k(14.65, V(jjx + 0.15, JB + 0.95, FJ + 1.55), lambda t: jj_h(t) + V(0, 0, -0.08), 32)          # 10 push through the bars
    B.k(16.00, V(jjx + 0.14, JB + 0.45, FJ + 1.52), lambda t: jj_h(t) + V(0, 0, -0.10), 34)

    # ---- segment C: back office, the brain (16.0 - 18.55 s)
    C = Seg()
    dome = V(S['DOME'][0], S['DOME'][1], 1.26)
    C.k(16.00, V(5.35, 25.45, 1.78), dome + V(0, 0.45, 0.18), 28)                                     # 11 push in to the dome
    C.k(18.55, V(6.05, 25.45, 1.62), dome + V(0, 0.35, 0.12), 38)

    # ---- segment D: jail, slow pull back to the end (18.55 - 24.3 s)
    D = Seg()
    D.k(18.55, V(jjx + 0.14, JB + 0.26, FJ + 1.56), lambda t: jj_h(t) + V(0, 0, -0.05), 50)          # 12 close on Jamie...
    D.k(24.35, V(jjx + 0.60, JB + 3.10, FJ + 1.85), lambda t: jj_h(t) + V(0, 0, -0.35), 30)          #    ...slow pull back

    segs = [(0.0, A), (14.65, B), (16.0, C), (18.55, D)]
    wipes = [14.65, 16.0, 18.55]
    total = int(24.3 * 30)
    cam.rotation_mode = 'QUATERNION'
    def orient(t):
        seg = [s for t0, s in segs if t >= t0 - 1e-6][-1]
        e, g, lens = seg.eval(t)
        return e, (Vector(g) - Vector(e)).to_track_quat('-Z', 'Y'), lens
    # turns that are too fast when aimed by a target point: even rotation (slerp) instead
    EVEN = [(13.2, 13.95)]
    for f in range(1, total + 1):
        t = (f - 1) / 30.0
        e, q, lens = orient(t)
        for a, b in EVEN:
            if a < t < b:
                qa = orient(a)[1]; qb = orient(b)[1]
                u = (t - a) / (b - a); u = u * u * (3 - 2 * u)
                q = qa.slerp(qb, u)
        cam.location = Vector(e); cam.rotation_quaternion = q; cam.data.lens = float(lens)
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
        cam.data.keyframe_insert('lens', frame=f)
    for fc in list(cam.animation_data.action.fcurves) + list(cam.data.animation_data.action.fcurves):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'

    # foreground wipe card (a dark bar right in front of the lens)
    me = bpy.data.meshes.new('wipe'); bm_v = [(-0.09, -0.2, 0), (0.09, -0.2, 0), (0.09, 0.2, 0), (-0.09, 0.2, 0)]
    me.from_pydata(bm_v, [], [(0, 1, 2, 3)])
    card = bpy.data.objects.new('wipe_card', me); bpy.context.scene.collection.objects.link(card)
    m = bpy.data.materials.new('wipe'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (0.015, 0.018, 0.035, 1); nt.links.new(em.outputs[0], o.inputs[0])
    m['no_toon'] = True; me.materials.append(m)
    card.lineart.usage = 'EXCLUDE'
    card.parent = cam; card.location = (0.3, 0, -0.045)
    card.keyframe_insert('location', frame=1)
    for tw in wipes:
        fw = int(round(tw * 30)) + 1
        for df, x in ((-5, 0.17), (-1, 0.035), (0, 0.0), (1, -0.035), (5, -0.17)):
            card.location = (x, 0, -0.045); card.keyframe_insert('location', frame=fw + df)
        card.location = (0.3, 0, -0.045); card.keyframe_insert('location', frame=fw + 6)
        card.location = (0.3, 0, -0.045); card.keyframe_insert('location', frame=fw - 6)
    for fc in card.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
    return card
