"""camera moves for every shot (FOCUS noted per shot). Called on an opened scene blend."""
import sys; sys.path.insert(0, '/home/user/My-videos/selfie_short/scripts')
import bpy, math, json, numpy as np
from mathutils import Vector
from timeline import *
from bpy_extras.object_utils import world_to_camera_view


def get_cam():
    s = bpy.context.scene
    c = bpy.data.objects.get('ShotCam')
    if c is None:
        c = bpy.data.objects.new('ShotCam', bpy.data.cameras.new('ShotCam')); s.collection.objects.link(c)
    c.data.clip_start = 0.01; c.data.sensor_fit = 'AUTO'
    s.camera = c
    return c


def station(cam):
    s = bpy.context.scene
    mug = np.array(s['mug'])
    T = CamTrack()
    # SHOT 1  0.00-1.45 "Police want idiot,"  FOCUS: the ugly mugshot on the station monitor.
    # Opening 13.2b: behind the officer's right shoulder, already pushing toward the monitor.
    T.add(1, fr(1.62), [(-0.36, 0.38, 1.78), (-0.23, -0.12, 1.56)],
          [mug + [0.0, 0, -0.02], mug], lens=(32, 40), roll=(-2, -1), ease=lambda x: 1 - (1 - x) ** 1.6)
    # SHOT 9  16.35-18.00 "Police say thank you"  FOCUS: the officer's thumbs-up at the monitor (his selfie arrives)
    # gentle side slide past the desk edge, from the screen to the officer
    T.add(fr(16.2), fr(18.3), [(-0.95, 0.45, 1.62), (-0.72, 0.12, 1.66)],
          [mug + [0.12, 0.25, 0.12], mug + [0.08, 0.3, 0.18]], lens=(26, 28), ease=ease_io)
    T.key(cam, fr(16.2), fr(18.3))
    T.key(cam, 1, fr(1.62))
    # projection of the mugshot (for the IDIOT arrow)
    proj = {}
    for f in range(1, fr(1.62) + 1):
        s.frame_set(f)
        p = world_to_camera_view(s, cam, Vector(mug))
        proj[f] = [p.x, 1 - p.y]
    json.dump(proj, open('/home/user/My-videos/selfie_short/gen/mug_proj.json', 'w'))


def _eyes(s):
    eo = [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.vertices) == 804 and o.visible_get()][0]
    dg = bpy.context.evaluated_depsgraph_get(); e = eo.evaluated_get(dg); me = e.to_mesh()
    co = np.array([e.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear()
    return co.mean(0)


def clearance(cam, f0, f1, objs, warn=0.12):
    """min distance from the camera to any vertex of objs (characters) per frame; prints problems"""
    s = bpy.context.scene; bad = []
    dg = bpy.context.evaluated_depsgraph_get()
    for f in range(f0, f1 + 1, 2):
        s.frame_set(f); c = np.array(cam.matrix_world.translation); m = 9
        for o in objs:
            e = o.evaluated_get(dg); me = e.to_mesh()
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[::7]
            mw = np.array(e.matrix_world); e.to_mesh_clear()
            m = min(m, np.linalg.norm(co @ mw[:3, :3].T + mw[:3, 3] - c, axis=1).min())
        if m < warn: bad.append((f, round(m, 3)))
    print('CLEARANCE problems:', bad[:20])
    return bad


def keep_clear(cam, f0, f1, objs, dmin=0.20):
    """push the keyed camera away from the body wherever it gets closer than dmin (smoothed), re-key location"""
    from scipy.ndimage import gaussian_filter1d
    s = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    F = list(range(f0, f1 + 1)); push = np.zeros((len(F), 3))
    for k, f in enumerate(F):
        s.frame_set(f); c = np.array(cam.matrix_world.translation)
        pts = []
        for o in objs:
            e = o.evaluated_get(dg); me = e.to_mesh()
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[::3]
            mw = np.array(e.matrix_world); e.to_mesh_clear(); pts.append(co @ mw[:3, :3].T + mw[:3, 3])
        P = np.concatenate(pts); d = np.linalg.norm(P - c, axis=1)
        near = P[d < dmin]
        if len(near):
            for _ in range(3):
                dd = np.linalg.norm(near - (c + push[k]), axis=1); i = dd.argmin()
                if dd[i] >= dmin: break
                v = (c + push[k]) - near[i]; v /= np.linalg.norm(v) + 1e-9
                push[k] += v * (dmin - dd[i] + 0.005)
    sm = np.stack([gaussian_filter1d(push[:, i], 3) for i in range(3)], 1)
    big = np.linalg.norm(push, axis=1) > np.linalg.norm(sm, axis=1)
    sm[big] = push[big] * 0.5 + sm[big] * 0.5
    sm = np.stack([gaussian_filter1d(sm[:, i], 2) for i in range(3)], 1)
    n = 0
    for k, f in enumerate(F):
        if np.linalg.norm(sm[k]) < 1e-4: continue
        s.frame_set(f); cam.location = cam.location + Vector(sm[k]); cam.keyframe_insert('location', frame=f); n += 1
    print('keep_clear moved', n, 'frames, max', round(float(np.linalg.norm(push, axis=1).max()) * 100, 1), 'cm')


def home(cam):
    s = bpy.context.scene
    HX = np.array(list(s['HX']) + [0.0])
    ph = bpy.data.objects['Phone']
    def at(t):
        s.frame_set(fr(t))
        P = np.array(ph.matrix_world.translation); n = np.array(ph.matrix_world.to_3x3() @ Vector((0, 0, 1)))
        up = np.array(ph.matrix_world.to_3x3() @ Vector((0, 1, 0)))
        return P, n, up, _eyes(s)
    T = CamTrack()
    eo = lambda x: 1 - (1 - min(max(x, 0), 1)) ** 1.6       # gentle: lands soft, keeps creeping
    # SHOT 2  1.45-3.75 "so idiot help police find idiot"  FOCUS: Donald with his phone (his selfie in the chat)
    # slow pull-back from the phone screen to Donald on the couch holding it
    P, n, up, E = at(1.6)
    end2 = HX + [-0.42, -1.15, 1.02]
    T.add(fr(1.42), fr(3.75), [P + [-0.13, -0.15, 0.17], end2],
          [P, P * 0.45 + E * 0.55], lens=(34, 34), ease=eo)
    # SHOT 3  3.75-6.20 "In 2016, idiot named Donald"  FOCUS: Donald on the couch, scrolling
    # gentle slide to the right, ending lower on his face lit by the phone
    P2, n2, up2, E2 = at(6.1)
    end3 = E2 + [0.22, -0.62, -0.16]
    T.add(fr(3.75), fr(6.2), [end2, HX + [0.05, -1.05, 1.0], end3],
          [P * 0.45 + E * 0.55, E2 * 0.6 + P2 * 0.4, E2 * 0.65 + P2 * 0.35], lens=(34, 40), ease=ease_io)
    # ---- phone-relative camera for the phone close-ups (follows the phone as his hands move)
    def ph_at(f):
        s.frame_set(f)
        M = ph.matrix_world; P = np.array(M.translation)
        n = np.array(M.to_3x3() @ Vector((0, 0, 1))); up = np.array(M.to_3x3() @ Vector((0, 1, 0)))
        return P, n, up, np.cross(up, n)
    def macro(f, dn, du=0.0, ds=0.0, tu=0.0):
        """over his left shoulder looking down at the phone (his own view); dn = distance factor (1 = ~0.55 m),
        ds slides sideways along the screen, tu shifts the aim along the screen's long axis"""
        P, n, up, sd = ph_at(f)
        E = _eyes(s)
        base = E + np.array([0.16, 0.12, 0.26])
        loc = P + (base - P) * dn + sd * ds
        upv = up * 0.7 + np.array([0, 0, 1.0]) * 0.3
        return loc, P + up * tu + sd * ds * 0.5, upv
    def glide(fa, fb, A, B, lens, mid=None):
        """eased glide between two camera states A(f)->(loc,tgt,up) and B(f)"""
        def fn(f, e):
            la, ta, ua = A(f); lb, tb, ub = B(f)
            w = e
            loc = la * (1 - w) + lb * w
            if mid is not None: loc = loc + np.array(mid) * math.sin(math.pi * w)
            return loc, ta * (1 - w) + tb * w, ua * (1 - w) + ub * w
        T.add(fa, fb, None, None, lens=lens, ease=ease_io, fn=fn)
    face = lambda off, mix=1.0: (lambda f: (lambda P, n, up, sd, E: (E + np.array(off), E * mix + P * (1 - mix), np.array([0, 0, 1.0])))(*ph_at(f), _eyes(s)))
    # SHOT 4  6.20-7.85 "not subscribed to my channel"  FOCUS: finger scrolling past the plain red button
    sh3_end = lambda f: (end3, E2 * 0.65 + P2 * 0.35, np.array([0, 0, 1.0]))
    m4a = lambda f: macro(f, 1.0, 0, 0.0, 0.01)
    m4b = lambda f: macro(f, 0.9, 0, 0.0, 0.015)
    glide(fr(6.2), fr(7.0), sh3_end, m4a, (40, 85), mid=[0.35, 0.0, 0.3])
    T.add(fr(7.0), fr(7.85), None, None, lens=(85, 88), ease=ease_io,
          fn=lambda f, e: tuple(np.array(x) * (1 - e) + np.array(y) * e for x, y in zip(m4a(f), m4b(f))))
    # SHOT 5  7.85-11.00 "saw WANTED photo of idiot Donald on police Facebook page"
    # FOCUS: the WANTED post with its badge page - slow pull-back from the photo to the whole screen
    m5 = lambda f: macro(f, 1.2, 0, 0.0, 0.0)
    T.add(fr(7.85), fr(11.0), None, None, lens=(88, 80), ease=ease_io,
          fn=lambda f, e: tuple(np.array(x) * (1 - e) + np.array(y) * e for x, y in zip(m4b(f), m5(f))))
    # SHOT 6  11.00-12.65 "Idiot not happy"  FOCUS: his offended face (gasp) - 0.75 s glide up, slow push-in
    f6a = face([0.12, -0.62, -0.06]); f6b = face([0.09, -0.46, -0.04])
    glide(fr(11.0), fr(11.75), m5, f6a, (80, 45), mid=[0.35, 0.0, 0.3])
    T.add(fr(11.75), fr(12.65), None, None, lens=(45, 46), ease=ease_io,
          fn=lambda f, e: tuple(np.array(x) * (1 - e) + np.array(y) * e for x, y in zip(f6a(f), f6b(f))))
    # SHOT 7  12.65-14.05 "Photo was ugly"  FOCUS: the ugly mugshot on his phone - glide down, slow slide across it
    m7a = lambda f: macro(f, 0.95, 0, -0.03, 0.0); m7b = lambda f: macro(f, 0.9, 0, 0.025, 0.0)
    glide(fr(12.65), fr(13.4), f6b, m7a, (46, 88), mid=[0.35, 0.0, 0.3])
    T.add(fr(13.4), fr(14.05), None, None, lens=(88, 90), ease=ease_io,
          fn=lambda f, e: tuple(np.array(x) * (1 - e) + np.array(y) * e for x, y in zip(m7a(f), m7b(f))))
    # SHOT 8  14.05-16.45 "So idiot send police better photo of idiot"
    # FOCUS: Donald fixing his hair (14.2-14.9), then his phone: the selfie on the camera screen (shutter 15.5)
    # and the chat with the sent selfie (15.9) - glide up to his face + slow push-in, glide down, slow pull-back on the phone
    f8a = face([0.18, -0.55, -0.1], 0.75); f8b = face([0.14, -0.45, -0.08], 0.8)
    glide(fr(14.05), fr(14.75), m7b, f8a, (90, 42), mid=[0.35, 0.0, 0.3])
    T.add(fr(14.75), fr(15.15), None, None, lens=(42, 44), ease=ease_io,
          fn=lambda f, e: tuple(np.array(x) * (1 - e) + np.array(y) * e for x, y in zip(f8a(f), f8b(f))))
    m8a = lambda f: macro(f, 0.95, 0, 0.0, 0.01); m8b = lambda f: macro(f, 1.2, 0, 0.0, 0.0)
    glide(fr(15.15), fr(15.6), f8b, m8a, (44, 88), mid=[0.35, 0.0, 0.3])
    T.add(fr(15.6), fr(16.45), None, None, lens=(88, 78), ease=ease_io,
          fn=lambda f, e: tuple(np.array(x) * (1 - e) + np.array(y) * e for x, y in zip(m8a(f), m8b(f))))
    T.key(cam, fr(1.42), fr(16.45))
    don = [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and any(m.type == 'ARMATURE' for m in o.modifiers)]
    keep_clear(cam, fr(1.42), fr(16.45), don, dmin=0.14)
    clearance(cam, fr(1.42), fr(16.45), don, warn=0.15)


def _hide(names, hide=True):
    for n in names:
        o = bpy.data.objects.get(n)
        if o is not None:
            o.hide_render = hide


def _eyes_of(prefix):
    s = bpy.context.scene
    names = s['ch_' + prefix]
    eo = [bpy.data.objects[n] for n in names if n in bpy.data.objects and bpy.data.objects[n].type == 'MESH'
          and len(bpy.data.objects[n].data.vertices) == 804][0]
    dg = bpy.context.evaluated_depsgraph_get(); e = eo.evaluated_get(dg); me = e.to_mesh()
    co = np.array([e.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear()
    return co.mean(0)


def house_a(cam):
    """SHOT 10  18.00-19.35 "and arrest idiot"  FOCUS: the handcuffs clicking on Donald at his door, police outside.
    gentle crane-down over Donald's shoulder from the doorway: officers + police car -> the cuffs on his wrist"""
    s = bpy.context.scene
    _hide(s['ch_DonaldCar'])
    cu = bpy.data.objects['Cuffs']
    s.frame_set(fr(18.45)); C = np.array(cu.matrix_world.translation)
    T = CamTrack()
    T.add(fr(17.8), fr(19.75), [(7.4, -2.6, 2.4), (5.2, -1.6, 1.6), (3.75, -0.55, 1.28)], [(3.7, 0.8, 1.15), C + [0, 0.1, 0.02], C + [0, 0, 0.02]],
          lens=(30, 40), ease=ease_io)
    T.key(cam, fr(17.8), fr(19.75))


def house_b(cam):
    """SHOT 11  19.35-21.60 "If you know story about idiot, post in comment"  FOCUS: Donald in the back seat, checking
    his hair in the window - slow push-in towards the rear side window.
    SHOT 12  21.60-26.00 "and I make video of the best idiot"  FOCUS: the police car driving away -
    slow crane-up / pull-back that keeps the car in the middle until the last frame"""
    s = bpy.context.scene
    for k in ('ch_DonaldPorch', 'ch_OfficerB', 'ch_OfficerA'):
        _hide(s[k])
    _hide(s['cuffs']); _hide(s['phone'])
    car = bpy.data.objects['PoliceCar']
    s.frame_set(fr(20.5)); E = _eyes_of('DonaldCar')
    T = CamTrack()
    a0 = E + [-1.7, 0.25, 0.08]; a1 = E + [-1.02, 0.06, 0.02]
    T.add(fr(19.2), fr(21.6), [a0, a1], [E + [0, 0, -0.02], E], lens=(38, 44), ease=ease_io)
    def carpos(f):
        s.frame_set(f); return np.array(car.matrix_world.translation) + [-0.36, 0, 0.75]
    end = np.array([12.0, 3.5, 7.0])
    def fn(f, e):
        c = carpos(f)
        loc = catmull([a1, a1 + np.array([-1.0, 0.4, 1.0]), end], e)
        tgt = E * (1 - min(1, e * 2.5)) + c * min(1, e * 2.5)
        return loc, tgt, np.array([0, 0, 1.0])
    T.add(fr(21.6), N_FRAMES + 1, None, None, lens=(44, 30), ease=lambda x: x * x * (3 - 2 * x) * 0.85 + 0.15 * x, fn=fn)
    T.key(cam, fr(19.2), N_FRAMES + 1)
