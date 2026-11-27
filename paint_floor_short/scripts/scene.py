"""Build the whole animated scene for paint_floor_short (deterministic: every session that runs
this gets the exact same look). python build_all.py out.blend"""
import os, sys, math, numpy as np, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
import set as S, props as PR, chars as C, anim as A, rig
from rig import F, NF, SHOTS, ease
from mathutils import Vector, Matrix

OUT = REPO + '/paint_floor_short/build'
CAN_AT = (-0.72, 1.06); TRAY_AT = (-0.52, 1.52)
RES = 0.005                                     # mask pixel (m)


def render_settings(res=(720, 1280), samples=12):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 4
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.fps = 30
    sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'
    sc.view_settings.exposure = -0.35
    sc.frame_start, sc.frame_end = 1, NF


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col, meshes = S.build()
    S.daylight(col)
    pc = bpy.data.collections.new('props'); bpy.context.scene.collection.children.link(pc)
    o = dict(room=col, props=pc)
    o['roller'] = PR.roller(pc)
    o['can'] = PR.paint_can(pc, CAN_AT, rot=0.6)
    o['tray'] = PR.tray(pc, TRAY_AT, rot=math.radians(-75))
    o['floor_paint'], o['mask_node'] = PR.floor_paint(pc, S.X0, S.X1, S.Y0 + 0.02, S.Y1)
    o['fool'] = C.the_fool(at=(-1.05, 1.30))
    render_settings()
    return o


# ------------------------------------------------------------------ roller keys
def key_roller(o, lay):
    root = o['roller']
    cover = bpy.data.objects['roller_cover']
    spin = 0.0; prev = None
    a, u, x = lay['a'], lay['u'], lay['x']
    for f in range(1, NF + 1):
        k = f - 1
        PR.place_roller(root, Vector(a[k]), Vector(u[k]), Vector(x[k]))
        root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_euler', frame=f)
        # cover spins with the distance rolled (along the rolling direction)
        if prev is not None and not any(f == A.frames(i)[0] for i in range(1, 9)):
            d = a[k] - a[prev]
            rdir = np.cross(x[k], [0, 0, 1.0]) if f < A.frames(7)[0] or f > A.frames(7)[1] else np.cross(x[k], u[k])
            spin += float(np.dot(d, rdir)) / PR.ROLLER_R
        cover.rotation_euler[0] = spin; cover.keyframe_insert('rotation_euler', index=0, frame=f)
        prev = k
    for ob in (root, cover):
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    # euler flips: make the rotation continuous
    fcs = [fc for fc in root.animation_data.action.fcurves if fc.data_path == 'rotation_euler']
    for fc in fcs:
        pts = fc.keyframe_points; v = [p.co[1] for p in pts]
        for j in range(1, len(v)):
            while v[j] - v[j - 1] > math.pi: v[j] -= 2 * math.pi
            while v[j] - v[j - 1] < -math.pi: v[j] += 2 * math.pi
        for p, vv in zip(pts, v): p.co[1] = vv


# ------------------------------------------------------------------ wet paint mask (image sequence)
def _grid():
    nx = int(round((S.X1 - S.X0) / RES)); ny = int(round((S.Y1 - (S.Y0 + 0.02)) / RES))
    xs = S.X0 + (np.arange(nx) + 0.5) * RES; ys = S.Y0 + 0.02 + (np.arange(ny) + 0.5) * RES
    return nx, ny, xs, ys


def _noise(ny, nx, seed, scale):
    rng = np.random.default_rng(seed)
    g = rng.standard_normal((ny // scale + 3, nx // scale + 3))
    from scipy.ndimage import zoom, gaussian_filter
    z = zoom(g, scale, order=3)[:ny, :nx]
    return gaussian_filter(z, 1.0)


def paint_masks(lay):
    """mask per frame: wet paint where the roller has been (union of its contact strips),
    ragged edges, plus the story states between hard cuts"""
    from scipy.ndimage import gaussian_filter
    nx, ny, xs, ys = _grid()
    X, Y = np.meshgrid(xs, ys)
    n1 = _noise(ny, nx, 3, 18); n2 = _noise(ny, nx, 5, 6)
    rag = 0.02 * n1 + 0.006 * n2
    a, x = lay['a'], lay['x']
    W = PR.ROLLER_W

    def stamp(acc, f0, f1):
        for k in range(f0 - 1, f1 - 1):
            p0, p1 = a[k], a[k + 1]
            for s in np.linspace(0, 1, 6):
                c = p0 + (p1 - p0) * s; xx = x[k] if np.linalg.norm(x[k][:2]) > 0.3 else x[k]
                ends = [c + xx * W / 2 * t for t in np.linspace(-1, 1, 28)]
                for e in ends:
                    i = int((e[0] - S.X0) / RES); j = int((e[1] - S.Y0 - 0.02) / RES)
                    if 0 <= i < nx and 0 <= j < ny:
                        acc[max(0, j - 3):j + 4, max(0, i - 3):i + 4] = 1.0
        return acc

    def soften(m):
        m = gaussian_filter(m.astype(float), 1.2) + rag * 8
        return np.clip((m - 0.45) * 6, 0, 1)

    masks = np.zeros((NF, ny, nx), np.float32)
    acc = np.zeros((ny, nx))
    f20, f21 = A.frames(2)
    for f in range(f20, f21 + 1):
        if f > f20: stamp(acc, f - 1, f)
        masks[f - 1] = soften(acc)
    # shot 3 starts later: the band at the door is done, he keeps going backwards
    band = (Y + rag * 3 > 1.28).astype(float)
    acc3 = np.maximum(acc, band)
    f30, f31 = A.frames(3)
    front = 1.28
    for f in range(f30, f31 + 1):
        if f > f30: stamp(acc3, f - 1, f)
        # everything between him and the door is wet: the front follows the roller back across the room
        front = min(front, a[f - 1][1] - 0.13)
        wet = (Y + rag * 4 > front).astype(float)
        wet[(X < S.X0 + 0.0) | (X > S.X1 - 0.0)] = 0
        masks[f - 1] = soften(np.maximum(acc3, wet))
    # shots 4-8: the whole floor is wet except his corner island and under the tray and can
    dc = np.hypot(np.maximum(X - S.X0, 0), np.maximum(Y - S.Y0, 0))
    isl = (np.maximum(X - S.X0, Y - S.Y0) * 0.6 + dc * 0.4) + rag * 2.5 < A.ISLAND
    full = (~isl).astype(float)
    for (cx, cy), r in ((CAN_AT, 0.09), ((CAN_AT[0] + 0.16, CAN_AT[1] + 0.06), 0.09)):
        full[np.hypot(X - cx, Y - cy) < r] = 0
    # tray footprint (rotated rectangle)
    tr = math.radians(-75); dx, dy = X - TRAY_AT[0], Y - TRAY_AT[1]
    lx = dx * math.cos(tr) + dy * math.sin(tr); ly = -dx * math.sin(tr) + dy * math.cos(tr)
    full[(np.abs(lx) < 0.185) & (np.abs(ly) < 0.215)] = 0
    fullm = soften(full)
    for f in range(A.frames(4)[0], NF + 1):
        masks[f - 1] = fullm
    return masks


def write_masks(masks, folder):
    from PIL import Image
    os.makedirs(folder, exist_ok=True)
    last = None
    for f in range(1, NF + 1):
        m = masks[f - 1]
        p = f'{folder}/m_{f:04d}.png'
        Image.fromarray((np.flipud(m) * 255).astype(np.uint8)).save(p)
    return folder


def hook_masks(o, folder):
    t = o['mask_node']
    im = bpy.data.images.load(f'{folder}/m_0001.png'); im.source = 'SEQUENCE'
    im.colorspace_settings.name = 'Non-Color'
    t.image = im; t.image_user.frame_duration = NF; t.image_user.frame_start = 1; t.image_user.frame_offset = 0
    t.image_user.use_auto_refresh = True


# ------------------------------------------------------------------ seat patch
def key_patch(o):
    rv = o['fool']['patch']
    f0, f1 = A.frames(7)
    t0, t1 = 11.25, 12.25
    for f in range(1, NF + 1):
        t = (f - 1) / 30.0
        if f < f0: r = 0.0
        else: r = 1.0 * ease((t - t0) / (t1 - t0)) if f <= f1 else 1.0
        rv.outputs[0].default_value = r; rv.outputs[0].keyframe_insert('default_value', frame=f)


# ------------------------------------------------------------------ cameras (hard cuts, fast ease-out moves)
def cam_shots(o, res):
    T, M, H = res.T, res.M, res.hips
    from mocap import target_fk
    P = target_fk(T, M, H)
    head = lambda i, dz=0.0: P[(A.frames(i)[0] + A.frames(i)[1]) // 2 - 1, T.map['Head']] + [0, 0, 0.08 + dz]
    hip = lambda i: P[(A.frames(i)[0] + A.frames(i)[1]) // 2 - 1, T.map['Hips']]
    lay = res.lay

    def sph(t, d, az, el):
        az, el = math.radians(az), math.radians(el)
        return np.asarray(t) + d * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    Sx = []
    # 1 pull-back +70%: tight on his proud face -> him + roller + can
    h1 = head(1, -0.03); b1 = hip(1) + [0.12, -0.05, 0.05]
    Sx.append((sph(h1, 0.75, -100, 2), sph(b1, 1.9, -100, 12), h1, b1, 30))
    # 2 push-in 55%: low behind him toward the first stripe at the door
    k = A.frames(2); s2 = lay['a'][k[0]:k[1]].mean(0); t2 = (s2 * 0.6 + hip(2) * 0.4); t2[2] = 0.35
    t2 = (s2 * 0.5 + hip(2) * 0.5); t2[2] = 0.55
    Sx.append((sph(t2, 2.6, -97, 20), sph(t2, 1.2, -97, 26), t2, (s2 * 0.75 + hip(2) * 0.25) + [0, 0, 0.25], 24))
    # 3 crane up, top-down: the wet area spreading as he backs away
    h3 = hip(3); t3 = np.array([h3[0], h3[1] + 0.45, 0.0])
    Sx.append((t3 + [0.0, -0.40, 1.45], t3 + [0.0, -0.55, 2.2], t3, t3 + [0, 0.1, 0], 15))
    # 4 push-in 55%: low in front of him in the corner, on his face
    h4 = head(4, -0.05); fw = A.hvec(168)
    az4 = math.degrees(math.atan2(fw[1], fw[0]))
    Sx.append((sph(h4, 1.9, az4 + 38, -10), sph(h4, 0.85, az4 + 38, -12), h4 - [0, 0, 0.25], h4, 32))
    # 5 side slide 1 m: wide from the doorway, his foot over the wet floor
    t5 = hip(5) + [0.15, 0.25, -0.35]
    p5 = np.array([-1.15, 1.75, 1.45])
    Sx.append((p5, p5 + [-0.85, 0, 0], t5, t5 + [-0.05, 0, 0], 40))
    # 6 orbit 43 deg around him, bored in the corner
    h6 = head(6, -0.18); fw = A.hvec(135); az6 = math.degrees(math.atan2(fw[1], fw[0]))
    Sx.append((sph(h6, 1.55, az6 - 22, 6), sph(h6, 1.55, az6 + 21, 6), h6, h6, 32))
    # 7 pull-back +70%: from the roller on his seat out to him looking back at it
    s7 = o['seat'][A.frames(7)[0]:A.frames(7)[1]].mean(0); fw = A.hvec(315); az7 = math.degrees(math.atan2(-fw[1], -fw[0]))
    t7b = (s7 + head(7)) / 2
    Sx.append((sph(s7 + [0, 0, 0.1], 0.85, az7 + 18, 10), sph(t7b, 1.45 * 1.0 + 0.55, az7 + 18, 10), s7 + [0, 0, 0.1], t7b, 30))
    # 8 crane UP to a high angle of the whole blue room
    h8 = hip(8) + [0, 0, 0.1]
    t8b = np.array([(S.X0 + S.X1) / 2 - 0.25, -0.6, 0.0])
    p8 = h8 + np.array([0.95, 0.75, 0.15])
    Sx.append((p8, np.array([-0.85, 0.75, 2.2]), h8 - [0, 0, 0.2], t8b * 0.5 + h8 * 0.5, 24))
    return Sx


def make_camera(o, res):
    sc = bpy.context.scene
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_width = 36; cam.data.clip_start = 0.02
    shots = cam_shots(o, res)
    for i, (p0, p1, t0, t1, lens) in enumerate(shots, start=1):
        f0, f1 = A.frames(i)
        for f in range(f0, f1 + 1):
            u = (f - f0) / max(f1 - f0, 1)
            e = 1 - (1 - u) ** 3
            if i == 8:          # creep while he turns, then crane up once the blue seat is shown
                e = 0.12 * ease(u / 0.42) if u < 0.42 else 0.12 + 0.88 * (1 - (1 - (u - 0.42) / 0.58) ** 3)
            p = p0 + (p1 - p0) * e; t = t0 + (t1 - t0) * e
            # never outside the room (walls / window): keep the lens 10 cm inside
            p = np.array([min(max(p[0], S.X0 + 0.10), S.X1 - 0.10), min(max(p[1], S.Y0 + 0.10), S.Y1 - 0.10), min(p[2], 2.22)])
            cam.location = Vector(p)
            d = Vector(t) - Vector(p)
            cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler() if abs(d.normalized().z) < 0.995 else \
                (Matrix.Rotation(math.radians(180), 3, 'Z') @ Matrix.Rotation(0, 3, 'X')).to_euler()
            cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
            cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
    for ad in (cam.animation_data, cam.data.animation_data):
        for fc in ad.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    return cam


def stage(o, res, masks_dir=OUT + '/masks', write=True):
    key_roller(o, res.lay)
    if write:
        write_masks(paint_masks(res.lay), masks_dir)
    hook_masks(o, masks_dir)
    key_patch(o)
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT' and ob.data.type != 'SUN': ob.visible_camera = False
