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
    """shot list (PLAN.txt, fix round 2): Jake and MJ face each other across the table (window wall behind the table,
    the room on one side). MJ's arms are never in frame: she is seen from behind (head and hair in the foreground,
    shoulders below the frame) or tight on her face."""
    sc = bpy.context.scene; jake = o['jake']; J, M = o['J'], o['M']
    def at(f, fn):
        sc.frame_set(f); o['gp'].apply(f); bpy.context.view_layer.update(); return fn()
    G = lambda f: at(f, lambda: o['glass'].matrix_world @ Vector((0, 0, 0.06)))
    B = lambda f, b: at(f, lambda: H.bone_w(jake, b).translation.copy())
    mouth = lambda f: at(f, lambda: H.bone_w(jake, 'CC_Base_Head') @ o['mouth_local'])
    hip = lambda f: B(f, 'CC_Base_Hip')
    V = Vector; Z = lambda z: V((0, 0, z))
    u = (M[1] - J[1]); u.z = 0; u.normalize()                       # Jake -> MJ
    room = V((u.y, -u.x, 0))
    if room.dot(V((0.866, 0.5, 0))) < 0: room = -room               # away from the window wall
    k = []
    # S1 0-1.25 s  FOCUS Jake's face (hiccup 0.20, mouth pops open) -> "date" (0.68): pull back past MJ's head (OTS)
    k += [(1, J[1] + u * 0.42 + room * 0.06 + Z(0.02), J[1], 26),
          (9, J[9] + u * 0.50 + room * 0.08 + Z(0.03), J[9], 26, eo),
          (24, M[24] + u * 0.32 + room * 0.13 + Z(0.07), J[24] - Z(0.06), 27)]     # her hair at the edge of frame
    # S2 1.25-2.3 s  FOCUS Jake, second hiccup (1.44): push past her hair to a medium of him (the jolt fills the frame)
    k += [(40, J[40] + u * 0.80 + room * 0.24 + Z(0.00), J[40] - Z(0.12), 30),
          (52, J[52] + u * 0.70 + room * 0.30 + Z(0.02), J[52] - Z(0.20), 30)]
    # S3 2.4-3.1 s  FOCUS his hand closing round the glass ("grab a glass of water"): crane down to a macro from the room side
    g60 = G(60)
    k += [(62, g60 + room * 0.34 + u * 0.12 + Z(0.13), g60, 34),
          (72, G(72) + room * 0.44 + u * 0.05 + Z(0.22), G(72) + Z(0.03), 32)]
    # S4 3.1-4.9 s  FOCUS his whole body: stands, turns to the room, bends over upside down -> pull back, wide, in front of him
    h100 = hip(100); fwd = (h100 - hip(60)); fwd.z = 0; fwd = fwd.normalized() if fwd.length > 0.05 else room
    k += [(88, hip(88) + room * 1.55 + u * 0.15 + Z(0.55), hip(88) + Z(0.15), 22),
          (112, h100 + room * 1.70 - u * 0.45 + Z(0.35), (h100 + mouth(112)) * 0.5, 22)]
    # his bent-over facing (hips -> head, horizontal) and the open profile side (away from MJ / the table)
    def prof(f):
        hd = B(f, 'CC_Base_Head'); hp = hip(f); fw = hd - hp; fw.z = 0; fw.normalize()
        sd_ = V((0, 0, 1)).cross(fw)
        if sd_.dot(-u) < 0: sd_ = -sd_
        return fw, sd_
    # S5 5.0-7.4 s  FOCUS the glass at his upside-down mouth ("drink from the far side"): profile, push in, the water drains
    fw, sd = prof(150)
    m140 = mouth(140); g140 = G(140); c140 = (m140 + g140) * 0.5
    m176 = mouth(176); g176 = G(176); c176 = (m176 + g176) * 0.5
    k += [(138, c140 + sd * 0.70 + fw * 0.25 + Z(0.08), c140, 34),
          (178, c176 + sd * 0.48 + fw * 0.18 + Z(0.05), c176, 38)]
    # S6 7.6-10.9 s  FOCUS inside him (x-ray): throat on "swallow" -> close on the NERVE ("reset the nerve") -> diaphragm ("hiccup")
    xr = o['xr']
    nm = lambda f, u_: at(f, lambda: xr.along(xr.pts(xr.nerve), u_))
    th = lambda f, u_: at(f, lambda: xr.along(xr.pts(xr.throat), u_))
    t198 = th(198, 0.45); n218 = nm(218, 0.3); n232 = nm(232, 0.55)
    def lft(f):      # his left side (the nerve runs down his left side)
        v = B(f, 'CC_Base_L_Thigh') - B(f, 'CC_Base_R_Thigh'); v.z = 0; return v.normalized()
    sd2 = lft(222)
    d256 = at(256, lambda: xr.dia.matrix_world.translation.copy()) if True else None
    fw3, sd3 = prof(256)
    sdl = lft(198)
    k += [(198, t198 + sdl * 0.95 + fw * 0.15 + Z(0.10), t198, 32),
          (218, n218 + sd2 * 0.62 + Z(0.06), n218, 36),
          (234, n232 + sd2 * 0.34 + Z(0.03), n232, 42),                 # close-up of the nerve as the pulse runs down it
          (256, B(256, 'CC_Base_Spine02') + lft(256) * 1.05 + fw3 * 0.25 + Z(0.05), B(256, 'CC_Base_Spine02') - Z(0.06), 32)]
    # S7 11.0-14.5 s  FOCUS the date: he stands grinning (seen from MJ's side) -> glide over his shoulder to MJ's laughing face
    def vjm(f):
        v = M[f] - J[f]; v.z = 0; return v.normalized()
    side7 = lambda f: V((0, 0, 1)).cross(vjm(f)) if V((0, 0, 1)).cross(vjm(f)).dot(room) > 0 else -V((0, 0, 1)).cross(vjm(f))
    k += [(284, M[284] - vjm(284) * 0.10 + side7(284) * 0.55 + Z(0.30), J[284] - Z(0.12), 30),
          (300, (J[300] + M[300]) * 0.5 + side7(300) * 0.85 + Z(0.10), (J[300] + M[300]) * 0.5, 34),      # around him, never through
          (318, J[318] - vjm(318) * 0.42 + side7(318) * 0.17 + Z(0.03), M[318] + Z(0.02), 50),
          (NF, J[NF] - vjm(NF) * 0.28 + side7(NF) * 0.14 + Z(0.01), M[NF] + Z(0.02), 56, lambda q: q)]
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
