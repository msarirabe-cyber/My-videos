"""hiccups_short render loop: one continuous camera (no cuts), glow outlines (post), x-ray cutaway.
usage: [LIST=1,30] [RES=540x960] [SPP=24] python h_shots.py -- OUTDIR F0 F1
Shot list (FOCUS = what the voice names) - see PLAN.txt."""
import bpy, sys, os, math, json, time
import numpy as np
sys.path[:0] = ['/home/user/My-videos/hiccups_short/scripts']
import h_act as H, h_set as S
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFilter
FPS = 24; NF = H.NF; fr = H.fr; ss = H.ss


def eio(u): u = max(0.0, min(1.0, u)); return u * u * u * (u * (6 * u - 15) + 10)
def eo(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3


def path_raw(keys, f):
    """piecewise linear through the keys (constant speed per glide); path() smooths it"""
    if f <= keys[0][0]: k = keys[0]; return Vector(k[1]), Vector(k[2]), k[3]
    for a, b in zip(keys, keys[1:]):
        if f <= b[0]:
            u = (f - a[0]) / (b[0] - a[0])
            return Vector(a[1]).lerp(Vector(b[1]), u), Vector(a[2]).lerp(Vector(b[2]), u), a[3] + (b[3] - a[3]) * u
    k = keys[-1]; return Vector(k[1]), Vector(k[2]), k[3]


_PC = {}
def path(keys, f, sigma=6.0):
    """one continuous camera: the key path Gaussian-smoothed over time - it never stops at a key, eases every change of
    direction/speed, and has no acceleration spikes"""
    kid = id(keys)
    if kid not in _PC:
        F0, F1 = 1 - 30, NF + 30
        raw = np.array([list(path_raw(keys, x)[0]) + list(path_raw(keys, x)[1]) + [path_raw(keys, x)[2]] for x in range(F0, F1 + 1)])
        r = int(3 * sigma); w = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); w /= w.sum()
        pad = np.pad(raw, ((r, r), (0, 0)), mode='edge')
        sm = np.stack([np.convolve(pad[:, c], w, mode='valid') for c in range(raw.shape[1])], 1)
        _PC[kid] = (F0, sm)
    F0, sm = _PC[kid]; i = int(round(f)) - F0; i = max(0, min(len(sm) - 1, i)); v = sm[i]
    return Vector(v[:3]), Vector(v[3:6]), float(v[6])


def camera_keys(o):
    sc = bpy.context.scene; jake = o['jake']; J, M = o['J'], o['M']
    def at(f, fn):
        sc.frame_set(f); o['gp'].apply(f); bpy.context.view_layer.update(); return fn()
    G = lambda f: at(f, lambda: o['glass'].matrix_world @ Vector((0, 0, 0.06)))
    B = lambda f, b: at(f, lambda: H.bone_w(jake, b).translation.copy())
    mouth = lambda f: at(f, lambda: H.bone_w(jake, 'CC_Base_Head') @ o['mouth_local'])
    sc.frame_set(150)
    hip = lambda f: B(f, 'CC_Base_Hip')
    V = Vector
    face_dir = V((0.71, 0.70, 0)).normalized()               # standing / bending heading (measured from the hips)
    left = V((-face_dir.y, face_dir.x, 0))                   # his left (toward +Y: open floor, MJ + table behind him)
    u = (M[1] - J[1]); u.z = 0; u.normalize()                # Jake -> MJ
    lat = V((u.y, -u.x, 0))                                  # side of the table the glass is on
    ots = lambda f: M[f] + u * 0.58 + lat * 0.19 + V((0, 0, 0.16))   # behind MJ, past her left cheek and hair
    two = lambda f: M[f] + u * 1.00 + lat * 0.45 + V((0, 0, 0.42))   # high and wide behind MJ: both of them, the candle, the table
    k = []
    # S1 0-1.2 s  FOCUS Jake's face (hiccup 0.22) -> pull back past MJ to reveal the date ("date" 0.68)
    k += [(1, J[1] + u * 0.40 + lat * 0.12 + V((0, 0, 0.03)), J[1], 24),
          (8, J[8] + u * 0.46 + lat * 0.14 + V((0, 0, 0.04)), J[8], 24, eo),
          (26, two(26), J[26] - V((0, 0, 0.20)) + u * 0.25, 22)]       # wide two-shot on "date"
    # S2 1.2-2.3 s  FOCUS Jake, second hiccup (1.46) - his hand by the glass: slow push over her shoulder
    k += [(44, two(44) + (J[44] - two(44)) * 0.22, J[44] - V((0, 0, 0.22)), 25),
          (54, ots(54) + (J[54] - ots(54)) * 0.15, J[54] - V((0, 0, 0.28)), 28)]
    # S3 2.4-3.2 s  FOCUS his hand closing on the glass ("grab a glass of water"): drop to a macro from MJ's side
    g62 = G(62); g74 = G(74)
    k += [(64, g62 + u * 0.30 + lat * 0.06 + V((0, 0, 0.11)), g62, 32),
          (74, G(70) + u * 0.90 + lat * 0.20 + V((0, 0, 0.70)), hip(74) + V((0, 0, 0.25)), 26)]   # above MJ's head, looking down at him rising
    # S4 3.3-5.1 s  FOCUS his whole body: stands, bends over, upside down -> pull back and crane around to a 3/4 front wide
    h96 = hip(96); m110 = mouth(110)
    k += [(86, V((-2.85, -5.70, 1.50)), hip(86) + V((0, 0, 0.10)), 24),
          (100, h96 + face_dir * 1.60 + left * 0.90 + V((0, 0, 0.60)), h96 + face_dir * 0.2 + V((0, 0, -0.2)), 24),
          (122, h96 + face_dir * 1.45 + left * 0.90 + V((0, 0, 0.50)), (h96 + m110) * 0.5, 24)]
    # S5 5.4-7.4 s  FOCUS the glass at his upside-down mouth ("drink from the far side"): push in
    m138 = mouth(138); m176 = mouth(176)
    k += [(140, m138 + left * 0.80 + face_dir * 0.42 + V((0, 0, 0.08)), m138 - V((0, 0, 0.05)), 30),
          (178, m176 + left * 0.62 + face_dir * 0.32 + V((0, 0, 0.06)), m176 - V((0, 0, 0.05)), 32)]
    # S6 7.7-10.9 s  FOCUS inside him (x-ray): throat (swallow 8.16) -> nerve (reset 8.98) -> diaphragm (hiccup 10.5)
    n196 = B(196, 'CC_Base_NeckTwist01'); c214 = B(214, 'CC_Base_Spine02'); d240 = B(240, 'CC_Base_Spine01')
    sd = (left * 0.80 + face_dir * 0.60).normalized()
    k += [(198, n196 + sd * 1.15 + V((0, 0, 0.12)), n196 + face_dir * 0.10, 32),
          (220, (n196 + c214) * 0.5 + sd * 1.55 + V((0, 0, 0.14)), (n196 + c214) * 0.5 + face_dir * 0.12, 30),
          (240, (c214 + d240) * 0.5 + sd * 1.75 + V((0, 0, 0.20)), (c214 + d240) * 0.5 + face_dir * 0.12 + V((0, 0, 0.05)), 30),
          (258, B(258, 'CC_Base_Spine02') + sd * 1.70 + V((0, 0, 0.10)), B(258, 'CC_Base_Spine02'), 28)]
    # S7 11.0-14.5 s  FOCUS the date again ("continue your date"): pull back to both of them, then slow push in
    mid = (J[300] + M[300]) * 0.5; vd = V((-0.10, 1.0, 0)).normalized()
    k += [(284, mid + vd * 2.45 + V((0, 0, 0.35)), mid - V((0, 0, 0.10)), 22),
          (NF, mid + vd * 2.05 + V((0, 0, 0.32)) + (J[300] - M[300]) * 0.12, mid + V((0, 0, 0.08)) + (J[300] - M[300]) * 0.15, 22, lambda u: u)]
    return k


def set_cam(cam, loc, tgt, lens):
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens


# ------------------------------------------------------------------ glow outlines (post, from projected filled triangles)
def glow_windows():
    a = fr(H.tw('glass')); b = fr(H.tw('far'))
    return [('glass', a - 2, a + 3, a + 18, a + 24), ('rim', b - 2, b + 3, b + 18, b + 24)]


def glow_amt(f, which):
    return 0.0   # glow outline dropped: it read as a random yellow scribble over the fingers (review)


def mask_of(objs, cam, W, Hh):
    m = Image.new('L', (W, Hh), 0); d = ImageDraw.Draw(m); dg = bpy.context.evaluated_depsgraph_get()
    P = np.array(cam.calc_matrix_camera(dg, x=W, y=Hh)) @ np.array(cam.matrix_world.inverted())
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
        n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co)
        co = np.c_[co.reshape(-1, 3), np.ones(n)] @ (P @ np.array(o.matrix_world)).T
        ok = co[:, 3] > 0.02; xy = co[:, :2] / np.where(ok, co[:, 3], 1)[:, None]
        xs = (xy[:, 0] * 0.5 + 0.5) * W; ys = (0.5 - xy[:, 1] * 0.5) * Hh
        tri = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', tri)
        for a, b, c in tri.reshape(-1, 3):
            if ok[a] and ok[b] and ok[c]: d.polygon([(xs[a], ys[a]), (xs[b], ys[b]), (xs[c], ys[c])], fill=255)
        oe.to_mesh_clear()
    return m


def add_glow(img, mask, amt):
    if amt <= 0: return img
    W = img.size[0]; k = max(3, int(W / 540 * 7) | 1)
    ring = mask.filter(ImageFilter.MaxFilter(k))
    edge = Image.fromarray(np.clip(np.asarray(ring, np.int16) - np.asarray(mask, np.int16), 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(W / 540 * 2.2))
    a = np.asarray(edge, np.float32)[..., None] / 255 * amt
    out = np.asarray(img, np.float32) * (1 - a) + np.array([255, 236, 140], np.float32) * a
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def far_rim_arc():
    """mask-only object: the far third of the glass rim (re-placed per frame)"""
    import bmesh
    bm = bmesh.new(); R, r = 0.0375, 0.004
    segs = 24; ring = 8
    for i in range(segs + 1):
        t = math.radians(-60 + 120 * i / segs)
        for j in range(ring):
            p = math.radians(360 * j / ring)
            bm.verts.new(((R + r * math.cos(p)) * math.cos(t), (R + r * math.cos(p)) * math.sin(t), r * math.sin(p)))
    bm.verts.ensure_lookup_table()
    for i in range(segs):
        for j in range(ring):
            a = i * ring + j; b = i * ring + (j + 1) % ring
            bm.faces.new((bm.verts[a], bm.verts[b], bm.verts[b + ring], bm.verts[a + ring]))
    me = bpy.data.meshes.new('rim_arc'); bm.to_mesh(me); bm.free()
    ob = S.link(bpy.data.objects.new('rim_arc', me)); ob.hide_render = True
    return ob


def place_rim(ob, o):
    G = o['glass'].matrix_world; jake = o['jake']
    hip = jake.matrix_world @ jake.pose.bones['CC_Base_Hip'].head
    c = G @ Vector((0, 0, H.GH)); ax = G.to_3x3().col[2].normalized()
    d = c - hip; d -= ax * d.dot(ax); d.normalize(); x = d; y = ax.cross(x).normalized()
    ob.matrix_world = Matrix.Translation(c) @ Matrix((x, y, ax)).transposed().to_4x4()


# ------------------------------------------------------------------ main
def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    OUT, F0, F1 = argv[0], int(argv[1]), int(argv[2]); os.makedirs(OUT, exist_ok=True)
    W, Hh = map(int, os.environ.get('RES', '540x960').split('x'))
    LIST = os.environ.get('LIST'); frames = [int(x) for x in LIST.split(',')] if LIST else range(F0, F1 + 1)
    todo = [f for f in frames if not os.path.exists(f'{OUT}/f{f:04d}.png')]
    if not todo: print('nothing to do'); return
    t0 = time.time(); o = H.setup(); print('setup', round(time.time() - t0), 's', flush=True)
    sc = bpy.context.scene
    cam = S.render_setup(W, Hh, samples=int(os.environ.get('SPP', '24')), engine=os.environ.get('ENGINE', 'CYCLES'))
    cam.data.clip_start = 0.03; cam.data.clip_end = 200
    sc.render.resolution_percentage = 100
    if sc.render.engine == 'CYCLES':
        sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
        sc.cycles.max_bounces = 10; sc.cycles.transparent_max_bounces = 16; sc.cycles.transmission_bounces = 10; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 3
    keys = camera_keys(o); rim = far_rim_arc()
    json.dump([[k[0], list(k[1]), list(k[2]), k[3]] for k in keys], open(f'{OUT}/_camkeys.json', 'w'))
    for f in todo:
        t1 = time.time()
        H.per_frame(o, f)
        loc, tgt, lens = path(keys, f); set_cam(cam, loc, tgt, lens)
        place_rim(rim, o); bpy.context.view_layer.update()
        sc.render.filepath = f'{OUT}/_r{f:04d}.png'; bpy.ops.render.render(write_still=True)
        im = Image.open(sc.render.filepath).convert('RGB')
        for which, objs in (('glass', [o['glass']]), ('rim', [rim])):
            a = glow_amt(f, which)
            if a > 0: im = add_glow(im, mask_of(objs, cam, W, Hh), a)
        im.save(f'{OUT}/f{f:04d}.png'); os.remove(sc.render.filepath)
        print('FRAME', f, round(time.time() - t1, 1), 's', flush=True)


if __name__ == '__main__':
    main(); os._exit(0)
