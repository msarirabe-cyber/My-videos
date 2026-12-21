"""Bokito video - segment B, 14.3-31.2 s (beats 3-4): the album, then the road.
Two parts, each its own scene build (different sets / worlds), joined in the editor by a 6-frame match-dissolve:
  album  frames 430-777  (14.3-25.87 s)   album opens by itself, pages flip, hearts rise, last photo fills the frame
  road   frames 772-937  (25.7-31.2 s)    top-down over the truck + crate, then turn round to Yvonne through her windshield
Dissolve album -> road over frames 772-777 (album photo 6 fills the frame, road starts top-down over the crate).

usage (Blender as a module, /root/bvenv/bin/python):
  seg_B.py -- stills [names,...]          key-moment stills (1920x1080, Cycles 64, denoise) -> stills/ + wip/
  seg_B.py -- frames <f0> <f1> <outdir>   render frames (skip existing)
  seg_B.py -- scan                        checks: Yvonne (floor/self/feet), body vs car, camera never inside a mesh,
                                          heart / page clearances; prints the table
Voice word times: /mnt/project-files/bokito_video/voice_final_words.json. Video frame = 1 + round(t * 30)."""
import bpy, sys, os, math, time, shutil
import numpy as np
from mathutils import Vector, Matrix, Quaternion

REPO = '/home/user/My-videos/'
SCR = REPO + 'bokito_video/scripts/'
sys.path[:0] = [SCR, SCR + 'sets', REPO + 'bokito_video/facecap', REPO + 'mocap']
PF = '/mnt/project-files/bokito_video/'
STILLS, WIP = PF + 'stills/', PF + 'wip/'
FPS = 30


def F(t): return 1 + int(round(t * FPS))


ALBUM_F = (427, F(25.85))              # 427 .. 777 (BEATS final range starts at 427: A/B dissolve 427-433)
ROAD_F = (F(25.7), 940)                # 772 .. 940 (B/C dissolve 934-940)
HIP_FWD, LEAN, FOOT_FWD = float(os.environ.get('HIP_FWD', 0.03)), float(os.environ.get('LEAN', 14)), float(os.environ.get('FOOT_FWD', 0.55))
BENCH_FWD, BENCH_DOWN = float(os.environ.get('BENCH_FWD', 0.14)), float(os.environ.get('BENCH_DOWN', 0.13))
PHOTO_W = 0.265
HQ = False
SPEED = 22.0                           # m/s (~80 km/h)

# ------------------------------------------------------------------ camera
def _ease(u, kind):
    if kind == 'lin': return u
    if kind == 'eo': return 1 - (1 - u) ** 3
    if kind == 'ei': return u ** 3
    return u * u * (3 - 2 * u)


def cam_sample(keys, t):
    if t <= keys[0][0]: k = keys[0]; return Vector(k[1]), Vector(k[2]), k[3]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0]); e = _ease(u, b[4] if len(b) > 4 else 'eio')
            return Vector(a[1]).lerp(Vector(b[1]), e), Vector(a[2]).lerp(Vector(b[2]), e), a[3] + (b[3] - a[3]) * e
    k = keys[-1]; return Vector(k[1]), Vector(k[2]), k[3]


def cam_build(keys, f0, f1, frame_of=None, name='CamB'):
    """keys in a frame that may move: frame_of(t) -> Matrix (world from key space); identity if None"""
    cd = bpy.data.cameras.new(name); cd.sensor_width = 36.0; cd.clip_start = 0.01; cd.clip_end = 4000
    cam = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(cam)
    cam.rotation_mode = 'QUATERNION'
    for f in range(f0, f1 + 1):
        t = (f - 1) / FPS
        loc, tgt, lens = cam_sample(keys, t)
        if frame_of:
            Mw = frame_of(t); loc = Mw @ loc; tgt = Mw @ tgt
        d = tgt - loc
        w = min(1.0, max(0.0, (abs(d.normalized().z) - 0.75) / 0.2)); w = w * w * (3 - 2 * w)
        up = (Vector((0, 0, 1)) * (1 - w) + Vector((0, 1, 0)) * w).normalized()     # smooth: no roll jump on steep views
        z = -d.normalized(); x = up.cross(z).normalized(); y = z.cross(x)
        q = Matrix((x, y, z)).transposed().to_quaternion()
        if f > f0 and cam.rotation_quaternion.dot(q) < 0: q.negate()
        cam.location = loc; cam.rotation_quaternion = q; cd.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); cd.keyframe_insert('lens', frame=f)
    for fc in list(cam.animation_data.action.fcurves) + list(cd.animation_data.action.fcurves):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    bpy.context.scene.camera = cam
    return cam


def _render_setup(sc, spp=64):
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.render.resolution_percentage = 100
    sc.render.use_motion_blur = False; sc.render.fps = FPS
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'PNG'


def _plane_center(o, frame):
    sc = bpy.context.scene; sc.frame_set(frame); dg = bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    c = sum((oe.matrix_world @ v.co for v in me.vertices), Vector()) / len(me.vertices)
    oe.to_mesh_clear(); return c


# ------------------------------------------------------------------ part 1: album
def build_album():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    import album, effects
    # Solo (Dec 20): photos fill much more of each page -> prints 26.5 x 17.7 cm on the 30 x 23.5 cm pages (88% of the width)
    album.PW, album.PH = PHOTO_W, PHOTO_W / 1.5
    A = album.build((0, 0, 0.75)); album.look(sc); _render_setup(sc)
    sc.frame_start, sc.frame_end = ALBUM_F
    # timing (voice): album opens by itself 14.7; "photos" 15.64 -> photo 1 (baby); leaf 1 flips -> spread 2 at
    # "videos" 17.2; "tiny baby" 19.42 -> photo 3; leaf 2 flips -> spread 3; "huge silverback" 20.7-22.0 -> photo 6;
    # "as the gorilla grew" 22.4-23.6 -> photos 5 + 6 side by side; "her love" 24.43 -> hearts rise off photo 6;
    # 24.9-25.85 dive into photo 6 until it fills the frame (match-dissolve to the road).
    album.open_cover(F(14.7), F(15.55))
    album.flip_page(1, F(16.45), F(17.25))
    album.flip_page(2, F(19.95), F(20.8))
    pl = A['page_photo_planes']
    c1 = _plane_center(pl[0], F(16.2)); c3 = _plane_center(pl[2], F(18.5)); c5 = _plane_center(pl[4], F(22.5))
    c6 = _plane_center(pl[5], F(22.5)); cc = A['album_center_closed']; co = A['album_center']
    spread = (c5 + c6) / 2
    # hearts rise off photo 6, drifting away from the camera (+Y) so none crosses the lens on the dive
    hs = effects.heart_stream(c6 + Vector((0.0, 0.0, 0.012)), c6 + Vector((0.0, 0.05, 0.30)), F(23.9), F(24.4),
                              n=4, size=0.042, gap_frames=5, stop_short=0.08, seed=5)
    for i, h in enumerate(hs):       # face the camera (front = -Y), not edge-on; a gentle in-plane sway only
        for fc in list(h.animation_data.action.fcurves):
            if fc.data_path == 'rotation_euler': h.animation_data.action.fcurves.remove(fc)
        f0 = F(23.9) + 5 * i
        for k, a in enumerate((0, 7, 0, -7, 0)):
            h.rotation_euler = (math.radians(8), math.radians(a + (i % 2) * 3), 0.0); h.keyframe_insert('rotation_euler', frame=f0 + 11 * k)
    keys = [
        (14.18, cc + Vector((0.035, -0.112, 0.61)), cc + Vector((0.0, 0.0, 0.0)), 40),                # (dissolve frames: already creeping)
        (14.30, cc + Vector((0.03, -0.11, 0.60)), cc + Vector((0.0, 0.0, 0.0)), 40, 'lin'),           # top-down over the closed album
        (15.00, cc + Vector((0.0, -0.10, 0.54)), cc + Vector((-0.04, 0.0, 0.0)), 40),                 # creep down as it starts to open
        (16.10, c1 + Vector((0.0, -0.06, 0.34)), c1, 40, 'eo'),                                       # "photos": push in on photo 1
        (16.42, c1 + Vector((0.008, -0.056, 0.325)), c1, 40),                                         # creep
        (17.40, co + Vector((0.0, -0.15, 0.62)), co + Vector((0.0, 0.0, 0.0)), 40),                   # rise: the page turns, spread 2 ("videos")
        (18.10, co + Vector((-0.03, -0.145, 0.58)), co + Vector((-0.02, 0.0, 0.0)), 40),              # creep
        (19.45, c3 + Vector((0.035, -0.09, 0.30)), c3, 40),                                           # drift down onto photo 3 ("tiny baby")
        (19.90, c3 + Vector((0.03, -0.087, 0.29)), c3, 40),                                           # creep
        (20.45, co + Vector((-0.06, -0.20, 0.52)), co + Vector((-0.02, 0.0, 0.0)), 40),               # up and over while leaf 2 turns
        (21.30, c6 + Vector((0.0, -0.10, 0.34)), c6, 40),                                             # down onto photo 6 ("huge silverback")
        (22.30, c6 + Vector((-0.012, -0.092, 0.315)), c6, 40),                                        # creep
        (23.55, spread + Vector((0.0, -0.33, 0.52)), spread + Vector((0.0, 0.03, 0.0)), 30),         # pull back low: photos 5 + 6 ("the gorilla grew")
        (24.55, c6 + Vector((-0.05, -0.34, 0.30)), c6 + Vector((0.0, 0.02, 0.05)), 34),               # slide + tilt up with the hearts ("her love")
        (25.85, c6 + Vector((0.0, -0.004, 0.185)), c6 + Vector((0.0, 0.0, 0.0)), 40),                 # dive: photo 6 fills the frame
    ]
    cam = cam_build(keys, *ALBUM_F)
    return dict(sc=sc, A=A, cam=cam, hearts=hs, photo_centers=dict(c1=c1, c3=c3, c5=c5, c6=c6))


# ------------------------------------------------------------------ part 2: road + Yvonne driving
def _desc(T, ib):
    d = {ib}
    for i in T.order:
        if T.parent[i] in d: d.add(i)
    return d


def _grip(T, M, hips, side, curl=(78, 88, 58), thumb=(22, 34, 28)):
    import mocap
    M = M.copy(); sgn = 1 if side == 'Left' else -1      # n = back of the hand; a + rotation about n x d curls toward the palm
    h = T.j(side + 'Hand'); i1 = T.j(side + 'HandIndex1'); p1 = T.j(side + 'HandPinky1')
    if h is None or i1 is None or p1 is None: return M
    for k in (1, 2, 3):
        P = mocap.target_fk(T, M, hips)
        n = sgn * np.cross(P[:, i1] - P[:, h], P[:, p1] - P[:, h]); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
        for f in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb'):
            b = T.j(f'{side}Hand{f}{k}'); c = T.j(f'{side}Hand{f}{k + 1}')
            if b is None or c is None: continue
            ax = np.cross(n, P[:, c] - P[:, b])
            R = mocap.rot_axis(ax, np.radians((thumb if f == 'Thumb' else curl)[k - 1]))
            for i in _desc(T, b): M[:, i] = R @ M[:, i]
    return M


def _frame_rot(a0, n0, a1, n1):
    """rotation taking orthonormal frame (a0, n0) to (a1, n1) (vectors per frame [F,3])"""
    def basis(a, n):
        a = a / np.linalg.norm(a, axis=-1, keepdims=True)
        n = n - a * (n * a).sum(-1, keepdims=True); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        return np.stack([a, n, np.cross(a, n)], axis=-1)
    B0, B1 = basis(a0, n0), basis(a1, n1)
    return B1 @ np.transpose(B0, (0, 2, 1))


def adjust_bench(S, fwd, down):
    """slide the front bench seat forward and down (bench seats adjust) so a 1.68 m driver reaches the wheel with her
    arms and her head clears the roof. Moves only the bench's own loose parts of the Interior mesh (not the wheel/dash).
    Returns the new driver seat point (world)."""
    import road_truck as RT
    car = S['car']; Ci = car.matrix_world.inverted(); Cw = car.matrix_world
    n = 0
    for o in S['car_meshes']:
        if o.type != 'MESH' or not any(m and m.name.startswith('Interior') for m in o.data.materials): continue
        me = o.data; L = Ci @ o.matrix_world; Li = L.inverted()
        for part in RT._loose_parts(me):
            cs = [L @ me.vertices[i].co for i in part]
            mn = Vector([min(v[k] for v in cs) for k in range(3)]); mx = Vector([max(v[k] for v in cs) for k in range(3)])
            if mn.x > -0.8 and mx.x < 0.8 and mn.y > -0.35 and mx.y < 0.58 and mn.z > 0.28 and mx.z < 1.1 and mn.y < 0.42:
                for i, v in zip(part, cs): me.vertices[i].co = Li @ (v + Vector((0, fwd, -down)))
                n += 1
        me.update()
    print('BENCH moved parts:', n, 'fwd', fwd, 'down', down)
    seat = S['driver_seat'] + Cw.to_3x3() @ Vector((0, fwd, -down))
    S['driver_seat'] = seat
    return seat


def fit_wheel(S):
    """the set's steering-wheel centre is biased (it took only the upper rim pieces): refit the rim circle from all rim
    pieces of the Interior mesh (car-local). Returns (centre, normal toward the driver, radius) in car-local space."""
    import road_truck as RT
    car = S['car']; Ci = car.matrix_world.inverted()
    pts = []
    for o in S['car_meshes']:
        if o.type != 'MESH' or not any(m and m.name.startswith('Interior') for m in o.data.materials): continue
        me = o.data
        for part in RT._loose_parts(me):
            cs = [Ci @ (o.matrix_world @ me.vertices[i].co) for i in part]
            c = sum(cs, Vector()) / len(cs)
            ext = Vector([max(v[k] for v in cs) - min(v[k] for v in cs) for k in range(3)])
            if -0.66 < c.x < -0.16 and 0.42 < c.y < 0.72 and 0.6 < c.z < 1.08 and ext.x > 0.3 and len(part) in (32, 36):
                pts += [list(v) for v in cs]
    P = np.array(pts); c = P.mean(0)
    w, v = np.linalg.eigh((P - c).T @ (P - c)); n = v[:, 0]
    if n[1] > 0: n = -n                                  # toward the driver (-Y)
    d = (P - c) - np.outer((P - c) @ n, n); r = np.linalg.norm(d, axis=1).mean()
    print('WHEEL refit: centre', np.round(c, 3), 'normal', np.round(n, 3), 'radius %.3f (set said centre %s r %.3f)' % (
        r, tuple(round(x, 3) for x in Ci @ S['steering_wheel']['center']), S['steering_wheel']['radius']))
    return Vector(c), Vector(n), float(r)


def seat_driver(c, S):
    """Yvonne sitting in the driver's seat, both hands ON the wheel rim at 10 and 2.
    Body: the seated part of the real mocap clip get_up_from_chair (0-1.2 s, slowed: calm breathing-size motion), held;
    torso placed on the cushion against the backrest, feet on the floor by leg IK, wrists by arm IK onto the rim,
    hands turned to wrap the rim and fingers curled round it. Parented to the car root (drives with it)."""
    import mocap
    arm = c['arm']; car = S['car']; sc = bpy.context.scene
    n_fr = ROAD_F[1] - ROAD_F[0] + 1
    seq = mocap.Sequence(); seq.add('get_up_from_chair', 0.1, 0.9, blend=0.3, speed=0.25, hold=max(0.0, n_fr / FPS - 3.2))
    res = mocap.apply(arm, seq, ROAD_F[0], at=(0, 0), heading=0.0, floor_z=0.0, plant_feet=False, fix_arm_collisions=False)
    T, M, hips = res.T, res.M.copy(), res.hips.copy()
    F_ = len(M)
    P = mocap.target_fk(T, M, hips)
    # world frame of the car (static at build time; she is parented afterwards)
    Cw = car.matrix_world.copy(); Ci = Cw.inverted()
    seat_w = S['driver_seat']; seat_l = Ci @ seat_w
    swc, swn, swr = fit_wheel(S)
    # the character was built at the origin facing -Y; the car drives toward +Y. Work in car-local space with her
    # facing +Y: rotate 180 deg about Z.
    Rz = mocap.rot_axis(np.array([0, 0, 1.0]), math.pi)
    M = np.einsum('ij,fbjk->fbik', Rz, M); hips = hips @ Rz.T
    P = mocap.target_fk(T, M, hips)
    M0, hips0 = M.copy(), hips.copy(); hip_dz, foot_dz = 0.0, 0.0; FLOOR_CACHE = {}
    for attempt in range(5):
        M, hips = M0.copy(), hips0.copy(); P = mocap.target_fk(T, M, hips)
        ih = T.map['Hips']
        # put the hips joint over the seat point: buttock surface ~ 9 cm under the hip joint for her size
        off = np.array([seat_l.x, seat_l.y + HIP_FWD, seat_l.z + 0.105 + hip_dz]) - P[:, ih].mean(0)
        hips = hips + off
        # the bench seat is far from the wheel: she sits a little forward on it and leans ~6 deg toward the wheel
        # (an attentive driver following a truck); arms then reach the rim with the elbows slightly bent
        import bk_poses
        side_axis = np.array([1.0, 0, 0])
        M = bk_poses._rot_sub(T, M, 'Spine', side_axis, math.radians(-LEAN))
        # eyes on the road ahead (the truck): the seated clip turns her head to her left; turn the neck back so the face
        # points straight ahead (+Y), per frame (eyes lead -> calm, no snap: the clip is held, so this is a fixed offset)
        ihd = T.map['Head']; fw = np.einsum('fij,j->fi', M[:, ihd] @ T.R[ihd].T, np.array([0, -1.0, 0]))   # M = absolute world rotation
        yaw = float(np.clip(np.degrees(np.arctan2(fw[:, 0], fw[:, 1])).mean(), -40, 40))
        nb = 'Neck' if T.j('Neck') is not None else 'Head'
        M = bk_poses._rot_sub(T, M, nb, np.array([0, 0, 1.0]), math.radians(yaw))
        print('DRIVER head turned back by %.1f deg' % yaw, flush=True)
        P = mocap.target_fk(T, M, hips)
        # feet on the floor in the footwell: ray down in front of the seat
        def ray_l(o, d):
            dg = bpy.context.evaluated_depsgraph_get()
            ok, loc, n, i, ob, mx = sc.ray_cast(dg, Cw @ Vector(o), (Cw.to_3x3() @ Vector(d)).normalized())
            return (Ci @ loc, ob) if ok else (None, None)
        for side in ('Left', 'Right'):
            ia = T.map[side + 'Foot']
            x = P[:, ia, 0].mean()
            y = seat_l.y + FOOT_FWD
            if side not in FLOOR_CACHE:      # cast once, before her body sits in the car (it would hit her own legs)
                hit, ob = ray_l((x, y, seat_l.z + 0.1), (0, 0, -1))
                FLOOR_CACHE[side] = (hit.z if hit is not None else seat_l.z - 0.32); print('FOOTWELL floor', side, FLOOR_CACHE[side], ob.name if ob else None)
            fz = FLOOR_CACHE[side]
            tgt = np.tile(np.array([x, y, fz + 0.085 + foot_dz]), (F_, 1))
            M = mocap.leg_ik(T, M, hips, side, tgt, P)
            P = mocap.target_fk(T, M, hips)
        # wheel frame: up (in-plane) = world-up projected, side = up x normal
        nn = np.array(swn); up = np.array([0, 0, 1.0]) - nn * nn[2]; up /= np.linalg.norm(up)
        lat = np.cross(up, nn)                         # in-plane, toward +X when facing the wheel? sign fixed below
        if lat[0] < 0: lat = -lat
        ctr = np.array(swc)
        # small steering corrections (+-3 deg, slow)
        t = np.arange(F_) / FPS
        steer = np.radians(2.5) * np.sin(2 * math.pi * t / 4.3) + np.radians(1.2) * np.sin(2 * math.pi * t / 1.9 + 1.0)
        for side, sgn in (('Left', -1), ('Right', 1)):
            ang = np.radians(60.0) * sgn + steer       # 10 o'clock (left) / 2 o'clock (right) from the top
            r_hat = (np.cos(ang)[:, None] * up[None] + np.sin(ang)[:, None] * lat[None])
            g = ctr[None] + swr * r_hat                # grip point on the rim centre line
            tan = np.cross(nn[None], r_hat); tan /= np.linalg.norm(tan, axis=-1, keepdims=True)
            palm_n = -(0.75 * r_hat + 0.66 * nn[None]); palm_n /= np.linalg.norm(palm_n, axis=-1, keepdims=True)   # palm faces the rim
            a_dir = np.cross(tan, palm_n); a_dir /= np.linalg.norm(a_dir, axis=-1, keepdims=True)
            if (a_dir @ -nn).mean() < 0: a_dir = -a_dir                                                          # knuckles point away from her
            h = T.map[side + 'Hand']; i1 = T.map[side + 'HandIndex1']; m1 = T.map[side + 'HandMiddle1']; p1 = T.map[side + 'HandPinky1']
            for it in range(3):
                P = mocap.target_fk(T, M, hips)
                a0 = P[:, m1] - P[:, h]
                n0 = -(1 if side == 'Left' else -1) * np.cross(P[:, i1] - P[:, h], P[:, p1] - P[:, h])     # palm side on this rig (checked in renders)
                R = _frame_rot(a0, n0, a_dir, palm_n)
                for i in _desc(T, h): M[:, i] = R @ M[:, i]
                P = mocap.target_fk(T, M, hips)
                palm_c = P[:, h] + 0.55 * (P[:, m1] - P[:, h])
                wrist_t = P[:, h] + (g - palm_n * 0.024 - palm_c)
                M = mocap.arm_ik(T, M, hips, side, wrist_t, P)
            P = mocap.target_fk(T, M, hips); pc = P[:, h] + 0.55 * (P[:, m1] - P[:, h])
            ia_, ie_ = T.map[side + 'Arm'], T.map[side + 'ForeArm']
            L_ = np.linalg.norm(P[0, ie_] - P[0, ia_]) + np.linalg.norm(P[0, h] - P[0, ie_])
            print('REACH', side, 'arm %.3f' % L_, 'shoulder->wrist target max %.3f' % np.linalg.norm(wrist_t - P[:, ia_], axis=-1).max(),
                  'shoulder', np.round(P[0, ia_], 3), 'grip', np.round(g[0], 3))
            print('GRIP', side, 'palm-centre error mm: max %.1f' % (1000 * np.linalg.norm(pc - (g - palm_n * 0.028), axis=-1).max()),
                  'fingers', [T.j(f'{side}Hand{f}1') is not None for f in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb')])
            M = _grip(T, M, hips, side)
        # back to the world: car-local -> world (car is static during build; she gets parented to it)
        Rw = np.array(Cw.to_3x3()); tw = np.array(Cw.translation)
        M = np.einsum('ij,fbjk->fbik', Rw, M); hips = hips @ Rw.T + tw
        res.M, res.hips = M, hips
        mocap.write_action(T, M, hips, ROAD_F[0], 'yvonne_driving')
        clear, inside = driver_report(c, S, ROAD_F[0] + 30)
        dz_h = max(inside.get('hips', 0.0), inside.get('thigh', 0.0)); dz_f = inside.get('foot', 0.0)
        if dz_h < 0.001 and dz_f < 0.001: break
        hip_dz += dz_h + 0.003 if dz_h >= 0.001 else 0.0; foot_dz += dz_f + 0.003 if dz_f >= 0.001 else 0.0
        print('DRIVER refit: hips +%.3f, feet +%.3f' % (hip_dz, foot_dz), flush=True)
    top = arm
    while top.parent is not None: top = top.parent
    mw = top.matrix_world.copy(); top.parent = car; top.matrix_parent_inverse = car.matrix_world.inverted(); top.matrix_world = mw
    return res


def driver_report(c, S, frame):
    """head clearance under the roof, and how deep her seat (hips/thighs) and feet sink below the car's surfaces:
    for each body point a ray goes UP (her own body hidden); a car surface hit within 6 cm above it = she is under that
    surface by that much (inside the cushion / under the floor)."""
    import mocap
    sc = bpy.context.scene; sc.frame_set(frame)
    bms = mocap.body_meshes(c['arm']); dg = bpy.context.evaluated_depsgraph_get()
    pts = mocap._eval_points(bms, dg, step=4); labels = [mocap._part_group(l) for l in mocap.vertex_parts(bms, step=4)]
    allm = [o for o in c['ms'] if o.type == 'MESH' and o.visible_get()]   # hair and every other mesh of hers (evaluated BEFORE hiding)
    pts_all = mocap._eval_points(allm, dg, step=1)
    print('DRIVER meshes', [o.name for o in allm], flush=True)
    for o in bms: o.hide_viewport = True
    for o in allm: o.hide_viewport = True
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    hb = pts[np.argmax(pts[:, 2])]                                  # top of her skinned body = her head
    near = pts_all[np.linalg.norm(pts_all[:, :2] - np.array(hb[:2]), axis=1) < 0.35]
    near = near[near[:, 2] > near[:, 2].max() - 0.12]               # the top of her head and hair
    clear = 9.0
    for p in near[::3]:
        ok, loc, n, i, ob, mx = sc.ray_cast(dg, Vector(p), Vector((0, 0, 1)), distance=1.0)
        clear = min(clear, (loc.z - p[2]) if (ok and n.z < 0) else -1.0)   # nothing / a roof top face above = through the roof
    depth = {}
    for p, g in zip(pts, labels):
        if g not in ('hips', 'thigh', 'foot', 'shin'): continue
        hit, l, nn, _, ob, _ = sc.ray_cast(dg, Vector(p), Vector((0, 0, 1)), distance=0.06)
        if hit and nn.z > 0.2 and ob.name in [o.name for o in S['car_meshes']]:     # hit the BACK of an upward face = inside
            depth[g] = max(depth.get(g, 0.0), l.z - p[2])
    for o in bms + allm: o.hide_viewport = False
    bpy.context.evaluated_depsgraph_get().update()
    print('DRIVER head-roof clearance %.3f m; sunk below car surfaces (m): %s' % (clear, {k: round(v, 3) for k, v in depth.items()}), flush=True)
    return clear, depth


def _drive(S, f0, f1):
    """truck + car drive toward +Y at SPEED; wheels roll. Positions chosen so the run stays inside the grass zone."""
    truck, car = S['truck'], S['car']
    y_t0 = truck.location.y - 70.0; y_c0 = car.location.y - 70.0
    for f in (f0 - 2, f1 + 2):
        dt = (f - f0) / FPS
        truck.location.y = y_t0 + SPEED * dt; car.location.y = y_c0 + SPEED * dt
        for o in (truck, car):
            o.keyframe_insert('location', index=1, frame=f)
            for kp in o.animation_data.action.fcurves[0].keyframe_points: kp.interpolation = 'LINEAR'
        for ws, r in ((S['truck_wheels'], S['truck_wheel_radius']), (S['trailer_wheels'], S['trailer_wheel_radius']),
                      (S['car_wheels'], S['car_wheel_radius'])):
            for w in ws:
                w.rotation_euler[0] = -SPEED * dt / r; w.keyframe_insert('rotation_euler', index=0, frame=f)
                for fc in w.animation_data.action.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'


def _scipy_shim():
    """apply_face smooths with scipy.ndimage.gaussian_filter1d; scipy isn't in this venv (nothing extra may be installed),
    so give it the same filter in numpy (mode 'nearest')"""
    try:
        import scipy.ndimage  # noqa
        return
    except ImportError:
        pass
    import types
    def gaussian_filter1d(x, sigma, axis=0, mode='nearest'):
        x = np.asarray(x, float); r = int(4 * sigma + 0.5)
        k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
        x = np.moveaxis(x, axis, 0); pad = np.concatenate([np.repeat(x[:1], r, 0), x, np.repeat(x[-1:], r, 0)], 0)
        out = np.stack([np.tensordot(k, pad[i:i + 2 * r + 1], axes=(0, 0)) for i in range(len(x))], 0)
        return np.moveaxis(out, 0, axis)
    sp = types.ModuleType('scipy'); nd = types.ModuleType('scipy.ndimage'); nd.gaussian_filter1d = gaussian_filter1d; sp.ndimage = nd
    sys.modules['scipy'] = sp; sys.modules['scipy.ndimage'] = nd


def build_road():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    import road_truck as RT, bk_cast, apply_face
    S = RT.build((0, 0, 0)); RT.look(sc); _render_setup(sc)
    sc.frame_start, sc.frame_end = ROAD_F
    adjust_bench(S, BENCH_FWD, BENCH_DOWN)
    c = bk_cast.yvonne(); sc.render.fps = FPS
    bpy.context.view_layer.update()
    res = seat_driver(c, S)
    # face: calm, eyes ahead on the truck; Solo's neutral capture with its natural blinks (clip 163040)
    _scipy_shim()
    try:
        apply_face.apply(c, PF + 'facecap_json/20261220_163040.json', F(29.2), src_t0=0.0, src_t1=None, neutral=(0, 0.4))
    except Exception as e:
        print('face capture not applied:', e)
    # camera keys in the CAR's moving frame (car root; car faces +Y). Truck + crate are ahead (+Y).
    crate_l = S['car'].matrix_world.inverted() @ S['crate'].matrix_world.translation
    seat_l = S['car'].matrix_world.inverted() @ S['driver_seat']
    import mocap
    Pq = mocap.target_fk(res.T, res.M, res.hips)
    head_l = S['car'].matrix_world.inverted() @ Vector(Pq[F(30.5) - ROAD_F[0], res.T.map['Head']]) + Vector((0, 0.02, 0.06))   # eyes
    ws_l = S['car'].matrix_world.inverted() @ S['steering_wheel']['center']
    keys = [
        (25.70, crate_l + Vector((0.0, 0.0, 7.0)), crate_l + Vector((0.0, 0.0, 0.0)), 40),                   # top-down over the crate (matches photo)
        (27.30, crate_l + Vector((0.6, 2.5, 23.0)), crate_l + Vector((0.0, 3.0, 0.0)), 30),                # crane up: truck + crate on the road ("moved")
        (28.70, crate_l + Vector((-3.0, -16.0, 9.5)), crate_l + Vector((0.0, 30.0, 0.0)), 30),               # tilt to look down the road ahead ("another zoo, Rotterdam")
        (29.95, head_l + Vector((0.5, 4.8, 0.55)), head_l + Vector((0.0, 0.0, -0.12)), 32),                 # swing round between truck and car: look back at her ("Yvonne")
        (31.20, head_l + Vector((0.1, 2.2, 0.12)), head_l, 50),
        (31.35, head_l + Vector((0.098, 2.15, 0.118)), head_l, 50, 'lin'),                                  # keeps creeping through the dissolve                  # push in through the windshield on her face
    ]
    _drive(S, *ROAD_F)
    car = S['car']
    cam = cam_build(keys, *ROAD_F, frame_of=lambda t: _car_mat(car, t))
    return dict(sc=sc, S=S, c=c, res=res, cam=cam)


def _car_mat(car, t):
    sc = bpy.context.scene
    fc = car.animation_data.action.fcurves[0]
    y = fc.evaluate(t * FPS + 1)
    m = car.matrix_world.copy(); m.translation.y = y; return m


# ------------------------------------------------------------------ stills / frames / scan
STILLS_ALBUM = [(14.5, 'closed_album'), (15.2, 'album_opening'), (15.9, 'photos_baby'), (16.85, 'page_turning'),
                (17.4, 'videos_spread2'), (19.6, 'tiny_baby'), (20.3, 'page2_turning'), (21.5, 'huge_silverback'),
                (23.4, 'gorilla_grew'), (24.45, 'her_love_hearts'), (25.85, 'photo_fills_frame')]
STILLS_ROAD = [(25.75, 'road_topdown_crate'), (27.3, 'truck_moved'), (28.6, 'road_ahead_rotterdam'),
               (29.95, 'yvonne_followed'), (31.2, 'windshield_face')]


def render_stills(which=None):
    os.makedirs(STILLS, exist_ok=True); os.makedirs(WIP, exist_ok=True)
    from PIL import Image
    for part, lst, build in (('album', STILLS_ALBUM, build_album), ('road', STILLS_ROAD, build_road)):
        todo = [(t, w) for t, w in lst if not which or w in which or part in which]
        if not todo: continue
        B = build(); sc = B['sc']
        draft = os.environ.get('SEGB_DRAFT')
        if draft: sc.render.resolution_x, sc.render.resolution_y = 640, 360; sc.cycles.samples = 8
        elif not HQ:      # Solo: stills and scans at low quality; high quality only for the final after all scans pass
            sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.cycles.samples = 16
        for t, what in todo:
            sc.frame_set(F(t)); sc.render.filepath = (draft + '/' if draft else STILLS) + f'segB_{t:05.2f}s_{what}.png'
            if draft:
                bpy.ops.render.render(write_still=True); print('DRAFT', what, flush=True); continue
            t0 = time.time(); bpy.ops.render.render(write_still=True)
            Image.open(sc.render.filepath).convert('RGB').save(WIP + f'segB_{t:05.2f}s_{what}.jpg', quality=90)
            print('STILL', sc.render.filepath, round(time.time() - t0, 1), 's', flush=True)


def render_frames(f0, f1, out=None):
    """final frames (BEATS: B = 427-940) -> frames/B/NNNNN.png. Album and road are two scene builds; their overlap
    772-777 is cross-dissolved here (photo 6 filling the frame -> top-down over the crate). Skips existing frames."""
    from PIL import Image
    out = out or PF + 'frames/B'
    tmp = out + '/_parts'; os.makedirs(tmp, exist_ok=True)
    for part, (a, b), build in (('album', ALBUM_F, build_album), ('road', ROAD_F, build_road)):
        lo, hi = max(f0, a), min(f1, b)
        if lo > hi: continue
        todo = [f for f in range(lo, hi + 1) if not os.path.exists(f'{out}/{f:05d}.png')]
        if not todo: continue
        B = build(); sc = B['sc']
        for f in todo:
            p = f'{tmp}/{part}_{f:05d}.png'
            if not os.path.exists(p):
                sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    d0, d1 = ROAD_F[0], ALBUM_F[1]
    for f in range(f0, f1 + 1):
        dst = f'{out}/{f:05d}.png'
        if os.path.exists(dst): continue
        pa, pr = f'{tmp}/album_{f:05d}.png', f'{tmp}/road_{f:05d}.png'
        if d0 <= f <= d1:
            if not (os.path.exists(pa) and os.path.exists(pr)): continue
            w = (f - d0 + 1) / (d1 - d0 + 2)
            Image.blend(Image.open(pa).convert('RGB'), Image.open(pr).convert('RGB'), w).save(dst)
        elif os.path.exists(pa): shutil.copy(pa, dst)
        elif os.path.exists(pr): shutil.copy(pr, dst)


def scan():
    import mocap
    from mathutils.bvhtree import BVHTree
    rows = []
    # album: camera never inside a mesh / closer than 1 cm to a page; hearts never through a page or the camera
    B = build_album(); sc = B['sc']; cam = B['cam']
    meshes = [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith('fx_heart')]
    worst_cam, worst_heart = 9.0, 9.0
    for f in range(ALBUM_F[0], ALBUM_F[1] + 1, 2):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); cp = cam.matrix_world.translation
        for o in meshes:
            if (o.matrix_world.translation - cp).length > 2.5 and 'table' not in o.name: continue
            tr = BVHTree.FromObject(o, dg); mi = o.matrix_world.inverted()
            loc, n, i, d = tr.find_nearest(mi @ cp)
            if loc is not None: worst_cam = min(worst_cam, (o.matrix_world @ loc - cp).length)
        for h in B['hearts']:
            if h.matrix_world.to_scale().x < 1e-3: continue
            worst_heart = min(worst_heart, (h.matrix_world.translation - cp).length)
    rows.append(('album camera: nearest mesh (m)', round(worst_cam, 4), 'OK' if worst_cam > 0.01 else 'FAIL'))
    rows.append(('album camera: nearest heart (m)', round(worst_heart, 4), 'OK' if worst_heart > 0.05 else 'FAIL'))
    # road: Yvonne checks + body vs car + camera vs meshes
    B = build_road(); sc = B['sc']; c = B['c']; res = B['res']; cam = B['cam']; S = B['S']
    rep = mocap.check(c['arm'], res, obstacles=[o for o in S['car_meshes'] if o.type == 'MESH'], every=3, verbose=False)
    for k, v in (rep.items() if isinstance(rep, dict) else []):
        rows.append(('yvonne ' + str(k), str(v)[:80], ''))
    worst = 9.0
    cms = [o for o in S['car_meshes'] + S['truck_meshes'] if o.type == 'MESH']
    for f in range(ROAD_F[0], ROAD_F[1] + 1, 2):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); cp = cam.matrix_world.translation
        for o in cms:
            tr = BVHTree.FromObject(o, dg); mi = o.matrix_world.inverted()
            loc, n, i, d = tr.find_nearest(mi @ cp)
            if loc is not None: worst = min(worst, (o.matrix_world @ loc - cp).length)
    rows.append(('road camera: nearest vehicle mesh (m)', round(worst, 3), 'OK' if worst > 0.05 else 'FAIL'))
    print('\nSCAN segB'); [print(f'  {a:42s} {b!s:>12s} {c_}') for a, b, c_ in rows]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    mode = args[0] if args else 'stills'
    HQ = 'hq' in args
    if mode == 'stills': render_stills(args[1].split(',') if len(args) > 1 and args[1] != 'hq' else None)
    elif mode == 'frames': render_frames(int(args[1]), int(args[2]), args[3] if len(args) > 3 else None)
    elif mode == 'scan': scan()
    sys.stdout.flush(); os._exit(0)
