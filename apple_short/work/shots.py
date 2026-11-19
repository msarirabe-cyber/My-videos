"""Shots of the Apple short. Global timeline at 30 fps, frames 0..326 (10.9 s).
build(shot) returns the scene for that shot with everything keyed on global frames."""
import bpy, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from city import *
from props import *
from chars import *

FPS = 30
END = 326
SHOTS = {            # global frame ranges (inclusive)
    'A1': (0, 44),     # NY dive to the New Yorker sipping coffee          "New York is the"
    'A2': (45, 82),    # MN swoop down the snowy street                      "exact opposite of"
    'A3': (83, 110),   # MN close: waving mitten                             "Minnesota"
    'B1': (111, 152),  # NY: walks toward the giant apple, taxi             "because New York is where the"
    'B2': (153, 180),  # rise up the giant apple                            "big apple"
    'B3': (181, 197),  # fast orbit: leaning on it, taxi honks past        "is"
    'C1': (198, 250),  # MN: push-in to the tiny apple in his mitten       "while Minnesota is where the mini"
    'C2': (251, 281),  # macro: tiny apple next to his proud face          "apple is."
    'D1': (282, 326),  # split screen, top half: giant apple
    'D2': (282, 326),  # split screen, bottom half: tiny apple
}
# whip-pan frames at the cuts (handled by camera keys + post blur)
APPLE_H = 7.0          # two stories
TINY_H = 0.022         # grape size


def secs(f): return f / FPS


# ------------------------------------------------------------------ camera helpers
def make_cam(lens=24):
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); link(cam)
    cam.data.lens = lens; cam.data.sensor_width = 36; cam.data.clip_start = 0.02; cam.data.clip_end = 6000
    tgt = bpy.data.objects.new('cam_tgt', None); link(tgt)
    tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    bpy.context.scene.camera = cam
    return cam, tgt


def key_cam(cam, tgt, f, pos, look, lens=None, roll=None):
    cam.location = pos; cam.keyframe_insert('location', frame=f)
    tgt.location = look; tgt.keyframe_insert('location', frame=f)
    if lens is not None:
        cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
    if roll is not None:
        cam.rotation_euler = (0, 0, 0)
        cam.delta_rotation_euler = (0, 0, 0)


def ease(cam_objs, kind='BEZIER', handle='AUTO_CLAMPED'):
    for o in cam_objs:
        for ad in (o.animation_data, getattr(getattr(o, 'data', None), 'animation_data', None)):
            if not ad or not ad.action: continue
            for fc in ad.action.fcurves:
                for k in fc.keyframe_points:
                    k.interpolation = kind; k.handle_left_type = handle; k.handle_right_type = handle


def linear(objs):
    ease(objs, 'LINEAR', 'VECTOR')


def path_keys(cam, tgt, f0, f1, pos_fn, look_fn, lens_fn=None, step=1):
    """Key camera every `step` frames from functions of u in [0,1] (lets us shape speed exactly)."""
    for f in list(range(f0, f1 + 1, step)) + ([f1] if (f1 - f0) % step else []):
        u = (f - f0) / max(1, f1 - f0)
        key_cam(cam, tgt, f, pos_fn(u), look_fn(u), lens_fn(u) if lens_fn else None)
    linear([cam, tgt])


def ease_out(u, p=2.5): return 1 - (1 - u) ** p
def ease_in(u, p=2.5): return u ** p
def smooth(u): return u * u * (3 - 2 * u)
def lerp(a, b, u): return Vector(a).lerp(Vector(b), u)


def whip_out(cam, tgt, f0, f1, direction, amount=40.0):
    """Whip-pan at the end of a shot: the look target swings sideways fast (motion blur does the rest)."""
    cam_pos = cam.location.copy()
    base = tgt.location.copy()
    d = Vector(direction).normalized()
    for f in range(f0, f1 + 1):
        u = (f - f0 + 1) / (f1 - f0 + 1)
        tgt.location = base + d * amount * (u ** 1.6); tgt.keyframe_insert('location', frame=f)


# ------------------------------------------------------------------ render setup
def render_setup(s, motion_blur=True):
    s.render.use_motion_blur = motion_blur
    s.render.motion_blur_shutter = 0.5
    s.cycles.motion_blur_position = 'CENTER'
    s.frame_start, s.frame_end = 0, END
    s.render.fps = FPS


# ------------------------------------------------------------------ sets
def sidewalk_spot(dt, near, lo=2.0, hi=3.0, res=0.25, half=200.0):
    y, x = np.mgrid[0:dt.shape[0], 0:dt.shape[1]]
    m = (dt > lo) & (dt < hi)
    X = x[m] * res - half; Y = y[m] * res - half
    k = np.argmin((X - near[0]) ** 2 + (Y - near[1]) ** 2)
    return Vector((float(X[k]), float(Y[k]), 0.0))


def dt_at(dt, p, res=0.25, half=200.0):
    return float(dt[int((p[1] + half) / res), int((p[0] + half) / res)])


def ny_set(apple_on=True, billboards=True, taxis=True):
    s = reset(); render_setup(s)
    daylight(sun_elev=52, sun_rot=-35, strength=1.0)
    city, g = load_city(NY_C)
    sw, fp, dt = sidewalks(city)
    mist((0.72, 0.8, 0.9), 120, 3500, 0.45)
    S = {'scene': s, 'city': city, 'dt': dt, 'fp': fp}
    if billboards:
        dress_billboards(city, (0, 0), n_dirs=36, heights=(8, 15, 23, 32), maxdist=90, seed=3)
    if apple_on:
        ap = apple(APPLE_H, 'big_apple'); apple_material_punch(ap)
        ap.location = (0, 0, -0.012 * APPLE_H)          # small contact patch: rests on the street, not floating
        ap.rotation_euler.z = math.radians(20)
        S['apple'] = ap
    return S


def mn_set():
    s = reset(); render_setup(s)
    overcast()
    city, g = load_city(MN_C, radius=650, snow=True)
    sw, fp, dt = sidewalks(city, snow=True)
    sb = snowbanks(dt, exclude=tuple(MN_AX * 11.0)[:2], ex_r=3.2)
    mist((0.74, 0.76, 0.8), 25, 420, 0.75)
    S = {'scene': s, 'city': city, 'dt': dt, 'fp': fp}
    # bare trees along the sidewalks
    rnd = random.Random(4)
    from skimage import measure
    k = 0
    for ctr in measure.find_contours(dt, 3.0):
        pts = np.c_[ctr[:, 1] * 0.25 - 200, ctr[:, 0] * 0.25 - 200]
        acc = 0
        for i in range(1, len(pts)):
            acc += np.linalg.norm(pts[i] - pts[i - 1])
            if acc < 11: continue
            acc = 0
            x, y = pts[i]
            if math.hypot(x, y) > 90 or math.hypot(x, y) < 6: continue
            bare_tree(f'tree{k}', (x, y, 0.15), rnd.uniform(6, 8.5), seed=k); k += 1
    return S


# ------------------------------------------------------------------ characters
def ny_char(S):
    c = load_char('cool_man', 'NY'); newyorker_textures(c)
    set_action(c, None)
    add_arm_ik(c, 'L'); add_arm_ik(c, 'R')
    c.cup = coffee_cup()
    return c


def mn_char(S):
    c = load_char('mr_man_walking', 'MN'); minnesotan_outfit(c)
    set_action(c, None)
    add_arm_ik(c, 'L'); add_arm_ik(c, 'R')
    return c


def place(c, pos, face_dir):
    """Put the character at pos facing face_dir (world). The rig faces -Y."""
    d = Vector(face_dir).normalized()
    c.ctrl.location = pos
    c.ctrl.rotation_euler = (0, 0, math.atan2(d.y, d.x) + math.pi / 2)
    bpy.context.view_layer.update()


def L2W(c, p):
    return c.ctrl.matrix_world @ Vector(p)


def relaxed_fingers(c, side, f, k=1.0):
    key_fingers(c, side, f, {'Index': (12 * k, 18 * k, 10 * k), 'Middle': (15 * k, 20 * k, 10 * k), 'Ring': (18 * k, 22 * k, 10 * k),
                             'Pinky': (20 * k, 24 * k, 10 * k), 'Thumb': (4 * k, 8 * k, 4 * k)})


def cup_fingers(c, side, f):
    key_fingers(c, side, f, {'Index': (55, 55, 38), 'Middle': (55, 55, 38), 'Ring': (55, 55, 38), 'Pinky': (55, 55, 38), 'Thumb': (11, 22, 16)})


def arm_down(c, side, f, sway=0.0, kind='NY'):
    sx = 1 if side == 'L' else -1
    if kind == 'NY':
        key_ik(c, side, f, wrist=(sx * 0.2, 0.0 + sway, 0.97), fingers=(sx * 0.05, -0.05 + sway, -1), palm=(-sx, 0, 0), pole=(sx * 0.3, 0.6, 1.2))
    else:
        key_ik(c, side, f, wrist=(sx * 0.21, 0.0 + sway, 0.98), fingers=(sx * 0.05, -0.05 + sway, -1), palm=(-sx, 0, 0), pole=(sx * 0.3, 0.6, 1.2))


def cup_hand_at_chest(c, f, lift=0.0):
    key_ik(c, 'R', f, wrist=(-0.16, -0.25, 1.12 + lift), fingers=(0.4, -0.75, 0.3), palm=(0.8, 0.3, 0.2), pole=(-0.5, 0.4, 1.0))


def sip_matrix(c, Mrel, tilt_deg=28):
    """Hand world matrix that puts the cup lid at the mouth, tilted toward the face."""
    head = bone_world(c, 'Head')
    hp = head.translation
    fwd = (c.ctrl.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
    mouth = hp + Vector((0, 0, 0.055)) + fwd * 0.115
    up = Vector((0, 0, 1))
    side = fwd.cross(up).normalized()
    R = Matrix.Rotation(math.radians(tilt_deg), 3, side)    # tip the cup top toward the face
    zc = (R @ up).normalized()
    # lid (top of cup at +0.05 along zc) touches the mouth, cup body hangs in front
    centre = mouth - zc * 0.05 + fwd * 0.045
    xc = side; yc = zc.cross(xc)
    Mc = Matrix((xc, yc, zc)).transposed().to_4x4(); Mc.translation = centre
    return Mc @ Mrel.inverted()


def hips_offset(c, f, dz=0.0, dx=0.0):
    pb = c.B['Hips']; pb.location = (dx, dz, 0); pb.keyframe_insert('location', frame=f)


def ground_char(c, frame, floor):
    """Shift the character so the lowest shoe vertex sits on `floor` at `frame`."""
    s = bpy.context.scene; s.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    zmin = 1e9
    for o in c.meshes:
        if not any(k in o.name for k in ('Footwear', 'Shoes')): continue
        e = o.evaluated_get(dg)
        for v in e.data.vertices:
            zmin = min(zmin, (e.matrix_world @ v.co).z)
    c.ctrl.location.z += floor - zmin
    bpy.context.view_layer.update()
    return floor - zmin


# ------------------------------------------------------------------ NY staging
NY_STREET = Vector((0.89, -0.46, 0)).normalized()      # ESE street (A1 dive corridor)
NY_AVE = Vector((0.53, 0.848, 0)).normalized()         # avenue through the junction
LEAN_SIDE = Vector((0.5, 0.86, 0)).normalized()        # sunny side of the apple (sun is to the north-east)


def lean_on_apple(c, ap, f0, f1, side_dir):
    """Stand beside the giant apple (apple at his left), left palm flat on its surface at shoulder height.
    side_dir: horizontal unit vector from the apple centre toward him."""
    sd = Vector(side_dir).normalized()
    face = Vector((0, 0, 1)).cross(sd).normalized()            # he faces 90 deg from the apple -> apple on his left
    # find the radius of the apple at shoulder height by ray-casting
    def surf(z):
        o = sd * 20 + Vector((0, 0, z)); return ray_obj(ap, o, -sd, 40)
    loc, nrm = surf(1.5)
    # his left shoulder ~0.40 m from the surface (elbow slightly bent); shoulder is ~0.17 m left of his centre
    pos = loc + sd * (0.40 + 0.17) - Vector((0, 0, loc.z))
    place(c, pos, face)
    S_ = c.ctrl.matrix_world
    # body lean toward the apple: rotate the spine a little toward his left (+X local is his left)
    for f in (f0, f1):
        for bn, a in (('Spine', 3.0), ('Spine1', 3.0), ('Spine2', 2.5)):
            pb = c.B[bn]; pb.rotation_quaternion = Quaternion(Vector((0, 0, 1)), math.radians(-a)); pb.keyframe_insert('rotation_quaternion', frame=f)
        pb = c.B['Head']; pb.rotation_quaternion = Quaternion(Vector((0, 0, 1)), math.radians(6)) @ Quaternion(Vector((0, 1, 0)), math.radians(-12))
        pb.keyframe_insert('rotation_quaternion', frame=f)
    bpy.context.scene.frame_set(f0)
    sh = bone_world(c, 'LeftArm').translation
    o = Vector((sh.x, sh.y, sh.z + 0.1)) + sd * 3
    loc, nrm = ray_obj(ap, o, -sd, 10)
    n = Vector(nrm).normalized()
    up = Vector((0, 0, 1)); fy = (up - n * n.dot(up)).normalized()
    fy = (fy * 0.85 - face * 0.5).normalized()                 # fingers point up and a bit back
    fy = (fy - n * n.dot(fy)).normalized()
    zc = -n                                                     # palm faces the apple
    xc = fy.cross(zc).normalized()
    M = Matrix((xc, fy, zc)).transposed().to_4x4()
    wrist = loc + n * 0.028 - fy * 0.055
    M.translation = wrist
    pole = sh + face * -0.3 + Vector((0, 0, -0.5)) + sd * 0.1
    for f in (f0, f1):
        key_ik_world(c, 'L', f, M, pole)
        key_fingers(c, 'L', f, {'Index': (4, 3, 2), 'Middle': (4, 3, 2), 'Ring': (5, 4, 2), 'Pinky': (6, 4, 2), 'Thumb': (0, 4, 2)})
    return pos, face, loc, n


def grad_dir(dt, p, res=0.25, half=200.0):
    """Unit horizontal direction of increasing distance-from-buildings (toward the street) at p."""
    e = 2.0
    gx = dt_at(dt, (p[0] + e, p[1])) - dt_at(dt, (p[0] - e, p[1]))
    gy = dt_at(dt, (p[0], p[1] + e)) - dt_at(dt, (p[0], p[1] - e))
    return Vector((gx, gy, 0)).normalized()


def static_taxis(spots):
    out = []
    for i, (p, yaw) in enumerate(spots):
        t, w = taxi(f'taxi_p{i}'); t.location = (p[0], p[1], 0.0); t.rotation_euler.z = yaw; out.append(t)
    return out


def moving_taxi(name, p0, direction, speed, f_pass, f0, f1, at):
    """Taxi driving straight along `direction`, passing point `at` at frame f_pass."""
    t, wheels = taxi(name)
    d = Vector(direction).normalized()
    yaw = math.atan2(d.y, d.x) - math.pi / 2
    t.rotation_euler.z = yaw
    for f in (f0, f1):
        t.location = Vector(at) + d * speed * (f - f_pass) / FPS
        t.keyframe_insert('location', frame=f)
    linear([t])
    for w in wheels:
        w.rotation_mode = 'XYZ'
        for f in (f0, f1):
            w.rotation_euler.x = speed * (f - f_pass) / FPS / 0.34
            w.keyframe_insert('rotation_euler', index=0, frame=f)
        linear([w])
    return t


# ------------------------------------------------------------------ A1: NY dive
def ny_stand_spot(S):
    spot = sidewalk_spot(S['dt'], (40, -8), 2.2, 2.8)
    face = grad_dir(S['dt'], spot)
    return Vector((spot.x, spot.y, 0.15)), face


def build_A(shot):
    if shot == 'A1': return build_A1()
    return build_MN(shot)


def build_A1():
    S = ny_set(apple_on=False); s = S['scene']
    c = ny_char(S); S['char'] = c
    f0, f1 = SHOTS['A1']
    spot, face0 = ny_stand_spot(S)
    face = (NY_STREET * 0.85 - face0 * 0.5).normalized()     # looks up the sidewalk; camera ends on the building side, street behind him
    place(c, spot, face)
    # idle: arms + coffee sip
    for f in (f0 - 5, f1 + 5):
        arm_down(c, 'L', f, 0.0); relaxed_fingers(c, 'L', f)
        cup_fingers(c, 'R', f)
    cup_hand_at_chest(c, f0 - 5, -0.02); cup_hand_at_chest(c, 14, 0.0)
    s.frame_set(f0)
    Mrel = grip_cup(c, c.cup, 'R', 0.075, 0.045, 1)
    s.frame_set(f0)
    Msip = sip_matrix(c, Mrel, 30)
    pole = L2W(c, (-0.45, 0.25, 0.95))
    key_ik_world(c, 'R', 25, Msip, pole); key_ik_world(c, 'R', 36, Msip, pole)
    cup_hand_at_chest(c, 44, 0.03)
    # head tips back a touch while sipping
    for f, a in ((f0, 0), (20, 0), (27, -9), (36, -9), (44, -2)):
        pb = c.B['Head']; pb.rotation_quaternion = Quaternion(Vector((1, 0, 0)), math.radians(a)); pb.keyframe_insert('rotation_quaternion', frame=f)
    # weight shift
    for f, dx in ((f0, 0.0), (22, 0.012), (44, 0.0)):
        hips_offset(c, f, 0.0, dx)
    ground_char(c, f0, 0.15)
    static_taxis([(spot + face * 7.5 + NY_STREET * 9, math.atan2(NY_STREET.y, NY_STREET.x) - math.pi / 2),
                  (spot + face * 12 - NY_STREET * 14, math.atan2(-NY_STREET.y, -NY_STREET.x) - math.pi / 2)])
    cam, tgt = make_cam(20)
    side = NY_STREET
    start = spot + face0 * 10.5 + side * 110 + Vector((0, 0, 140))
    end = spot + face * 2.9 + Vector((0, 0, 1.58))
    look_end = spot + Vector((0, 0, 1.45))
    def P(u):
        k = ease_out(min(1, u / 0.86), 2.8)
        p = start.lerp(end, k)
        # bow the path: stay higher early (clear the street walls), sink fast late
        p.z = start.z + (end.z - start.z) * (ease_out(min(1, u / 0.86), 2.2))
        return p
    def LK(u):
        k = smooth(min(1, u / 0.86))
        return (spot + Vector((0, 0, 0.5))).lerp(look_end, k)
    path_keys(cam, tgt, f0, 40, P, LK, lambda u: 20 + 8 * smooth(u))
    whip_out(cam, tgt, 41, 44, face0 * -1.0 + side * 0.3, 45)
    linear([cam, tgt])
    return S


def build_B(shot):
    S = ny_set(); s = S['scene']; ap = S['apple']
    c = ny_char(S); S['char'] = c
    f0, f1 = SHOTS[shot]
    side = LEAN_SIDE
    face = Vector((0, 0, 1)).cross(side).normalized()
    taxi_dir = NY_AVE
    if shot == 'B1':
        # compute the lean spot (without keeping the pose) to know where the walk ends
        sd = side
        loc, nrm = ray_obj(ap, sd * 20 + Vector((0, 0, 1.5)), -sd, 40)
        end = loc + sd * 0.57; end.z = 0
        stride = 1.7 / 35.0
        start = end - face * stride * (f1 - f0 + 2)
        place(c, start, face)
        act = bpy.data.actions['walking']
        c.arm.animation_data.action = act
        new = bpy.data.actions.new('walk_B1')
        poses = {}
        for F in range(f0 - 2, f1 + 3):
            k = F - (f0 - 2)
            cyc, sf = divmod(k, 35)
            s.frame_set(1 + sf)
            poses[F] = (cyc, {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy()) for pb in c.arm.pose.bones})
        c.arm.animation_data.action = new
        last = None
        for F, (cyc, ps) in poses.items():
            for pb in c.arm.pose.bones:
                pb.location, pb.rotation_quaternion = ps[pb.name]
                pb.keyframe_insert('location', frame=F); pb.keyframe_insert('rotation_quaternion', frame=F)
            if cyc != last:
                c.ctrl.location = start + face * 1.7 * cyc
                c.ctrl.keyframe_insert('location', frame=F); last = cyc
        for fc in c.ctrl.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
        for f in (f0 - 2, f1 + 2):
            cup_fingers(c, 'R', f)
        s.frame_set(f0)
        # cup in the right hand; walking arm swing carries it
        grip_cup(c, c.cup, 'R', 0.075, 0.045, 1)
        gz = ground_char(c, f0, 0.0)
        cam, tgt = make_cam(18)
        # low tracking push from behind-right: him + the apple ahead, fast forward & rise
        def P(u):
            base = start.lerp(end, u)
            return base - face * (4.2 - 1.6 * ease_out(u)) + side * (2.2 + 0.8 * u) + Vector((0, 0, 0.55 + 1.6 * ease_in(u, 1.6)))
        def LK(u):
            base = start.lerp(end, u)
            return base + face * 2.0 + Vector((0, 0, 1.6 + 1.2 * u)) + side * (-1.2 * u)
        path_keys(cam, tgt, f0, f1, P, LK, lambda u: 18 + 4 * u)
        moving_taxi('taxi_m1', None, face, 12.0, 140, f0, f1, side * 9.0)
        static_taxis([(side * 10 + face * 14, math.atan2(face.y, face.x) - math.pi / 2), (-side * 11 - face * 8, math.atan2(-face.y, -face.x) - math.pi / 2)])
        return S
    pos, face, hit, n = lean_on_apple(c, ap, f0 - 5, f1 + 5, side)
    s.frame_set(f0)
    cup_hand_at_chest(c, f0 - 5, -0.05); cup_hand_at_chest(c, f1 + 5, -0.03)
    cup_fingers(c, 'R', f0 - 5); cup_fingers(c, 'R', f1 + 5)
    s.frame_set(f0)
    grip_cup(c, c.cup, 'R', 0.075, 0.045, 1)
    ground_char(c, f0, 0.0)
    S['lean'] = (pos, face, hit, n)
    static_taxis([(side * 10 + face * 14, math.atan2(face.y, face.x) - math.pi / 2), (-side * 11 - face * 8, math.atan2(-face.y, -face.x) - math.pi / 2)])
    cam, tgt = make_cam(18)
    if shot == 'B2':
        # fast rise up the side of the apple, from his palm to above the top
        out = side * 1.0 + face * 1.0
        def P(u):
            k = ease_out(u, 2.2)
            return hit + out.normalized() * (2.4 + 3.4 * k) + Vector((0, 0, -0.3 + 9.8 * k))
        def LK(u):
            k = smooth(u)
            return hit.lerp(Vector((0, 0, APPLE_H * 0.62)), k)
        path_keys(cam, tgt, f0, f1, P, LK, lambda u: 20 - 3 * u)
    elif shot in ('B3', 'D1'):
        R = 8.2 if shot == 'B3' else 11.0
        mid = pos * 0.55
        a0 = math.atan2(side.y, side.x) + math.radians(-40 if shot == 'B3' else 5)
        span = 80 if shot == 'B3' else 8
        def P(u):
            a = a0 + math.radians(span) * (smooth(u) if shot == 'B3' else u)
            r = R - (0 if shot == 'B3' else 1.0 * u)
            return mid + Vector((math.cos(a) * r, math.sin(a) * r, 0)) + Vector((0, 0, 2.0 if shot == 'B3' else 3.0))
        look = mid + Vector((0, 0, 2.3 if shot == 'B3' else 3.3))
        path_keys(cam, tgt, f0, f1, P, lambda u: look, lambda u: 20 if shot == 'B3' else 22)
        if shot == 'B3':
            moving_taxi('taxi_m1', None, -face, 13.0, 186, f0 - 2, f1 + 2, -side * 7.5)
    return S


# ------------------------------------------------------------------ Minneapolis
MN_AX = Vector((-0.669, 0.743, 0)).normalized()          # street toward the north-west
MN_PERP = Vector((MN_AX.y, -MN_AX.x, 0))


def mn_spot():
    return MN_AX * 11.0


def wave(c, f0, f1, start_up):
    """Right arm raised, mitten waving side to side (~2.2 Hz)."""
    arm_down(c, 'R', f0 - 5, kind='MN'); arm_down(c, 'R', start_up - 6, kind='MN')
    f = start_up
    i = 0
    while f <= f1 + 6:
        sway = 0.11 if i % 2 == 0 else -0.09
        key_ik(c, 'R', f, wrist=(-0.33 + sway, -0.12, 1.78), fingers=(sway * 1.6, -0.08, 1), palm=(0, -1, 0), pole=(-0.6, 0.3, 1.2))
        f += 7; i += 1
    key_fingers(c, 'R', f0 - 5, {'Index': (-22, -15, -8), 'Middle': (-22, -15, -8), 'Ring': (-20, -15, -8), 'Pinky': (-18, -15, -8), 'Thumb': (-10, -5, 0)})


def pinch_pose(c, f):
    key_ik(c, 'R', f, wrist=(-0.21, -0.3, 1.42), fingers=(0.0, -0.15, 1), palm=(1, 0, 0), pole=(-0.55, 0.15, 1.0))
    key_fingers(c, 'R', f, {'Index': (10, 10, 10), 'Middle': (75, 80, 55), 'Ring': (80, 85, 55), 'Pinky': (85, 85, 55), 'Thumb': (10, 15, 10)})


def build_MN(shot):
    S = mn_set(); s = S['scene']
    c = mn_char(S); S['char'] = c
    f0, f1 = SHOTS[shot]
    spot = mn_spot()
    place(c, spot, MN_AX)
    for f in (f0 - 6, f1 + 6):
        arm_down(c, 'L', f, kind='MN'); relaxed_fingers(c, 'L', f)
    sign = welcome_sign()
    sp = sidewalk_spot(S['dt'], spot + MN_PERP * 9 + MN_AX * 4, 1.5, 2.2)
    sign.location = (sp.x, sp.y, 0.15)
    sign.rotation_euler.z = math.atan2(MN_AX.y, MN_AX.x) - math.pi / 2 + math.radians(-20)
    falling_snow(spot + Vector((0, 0, -1)), (40, 40, 14), 5000)
    tiny = None
    if shot in ('C1', 'C2', 'D2'):
        pinch_pose(c, f0 - 6); pinch_pose(c, f1 + 6)
        if shot == 'C1':
            arm_down(c, 'R', f0 - 6, kind='MN'); arm_down(c, 'R', f0 + 2, kind='MN')
            relaxed_fingers(c, 'R', f0 - 6); relaxed_fingers(c, 'R', f0 + 2)
            pinch_pose(c, f0 + 16)
        s.frame_set(f1)
        tip_i = finger_tip(c, 'R', 'Index'); tip_t = finger_tip(c, 'R', 'Thumb')
        tiny = apple(TINY_H, 'tiny_apple'); apple_material_punch(tiny, 1.5, 1.0)
        mid = (tip_i + tip_t) / 2
        d = (tip_i - tip_t).normalized()
        # apple's equator between the pads: its local X along the pinch axis, centred between the tips
        tiny.rotation_euler = (0, 0, 0)
        bpy.context.view_layer.update()
        zc = Vector((0, 0, 1)); xc = (d - zc * zc.dot(d)).normalized(); yc = zc.cross(xc)
        M = Matrix((xc, yc, zc)).transposed().to_4x4(); M.translation = mid - zc * TINY_H * 0.45
        M = M @ Matrix.Scale(TINY_H, 4)
        tiny.matrix_world = M
        bw = bone_world(c, 'RightHand')
        attach_to_bone(c, tiny, 'RightHand', bw.inverted() @ M)
        S['tiny'] = tiny
    else:
        wave(c, f0, f1, f0 + (8 if shot == 'A2' else -10))
    ground_char(c, f0, 0.0)
    cam, tgt = make_cam(22)
    up = Vector((0, 0, 1))
    if shot == 'A2':
        start = spot + MN_AX * 55 + MN_PERP * 3 + up * 17
        end = spot + MN_AX * 6.5 - MN_PERP * 1.2 + up * 0.85
        def P(u):
            k = ease_out(u, 2.2); p = start.lerp(end, k); p.z = start.z + (end.z - start.z) * ease_out(u, 1.6)
            return p
        path_keys(cam, tgt, f0, f1, P, lambda u: (spot + up * (0.3 + 1.2 * smooth(u))), lambda u: 22)
    elif shot == 'A3':
        R = 3.6
        a0 = math.atan2(MN_AX.y, MN_AX.x) + math.radians(35)
        def P(u):
            a = a0 - math.radians(55) * smooth(u)
            r = R - 1.6 * ease_out(u)
            return spot + Vector((math.cos(a) * r, math.sin(a) * r, 1.25 + 0.4 * u))
        path_keys(cam, tgt, f0, f1, P, lambda u: spot + up * 1.6 - MN_PERP * 0.25 * u, lambda u: 24 + 6 * u)
    elif shot == 'C1':
        s.frame_set(f1); tp = S['tiny'].matrix_world.translation.copy()
        start = spot + MN_AX * 7.5 + MN_PERP * 2.5 + up * 1.2
        end = tp + (MN_AX * 0.55 + MN_PERP * 0.12) + up * 0.02
        def P(u):
            return start.lerp(end, ease_in(min(1, u / 0.9), 1.7) * 0.75 + ease_out(min(1, u / 0.9), 3) * 0.25)
        path_keys(cam, tgt, f0, f1, P, lambda u: (spot + up * 1.25).lerp(tp, smooth(min(1, u * 1.2))), lambda u: 24 + 16 * u)
    elif shot in ('C2', 'D2'):
        s.frame_set(f0); tp = S['tiny'].matrix_world.translation.copy()
        face = bone_world(c, 'Head').translation + up * 0.06
        if shot == 'C2':
            def P(u):
                return tp + MN_AX * (0.32 - 0.06 * u) + MN_PERP * (-0.03 + 0.07 * u) + up * (0.035 - 0.01 * u)
            path_keys(cam, tgt, f0, f1, P, lambda u: tp.lerp(face, 0.3), lambda u: 32)
            cam.data.dof.use_dof = True; cam.data.dof.focus_object = S['tiny']; cam.data.dof.aperture_fstop = 11.0
        else:
            def P(u):
                return tp + MN_AX * (0.6 - 0.12 * u) + MN_PERP * -0.12 + up * 0.03
            path_keys(cam, tgt, f0, f1, P, lambda u: tp.lerp(face, 0.3), lambda u: 40)
    return S


def build_C(shot): return build_MN(shot)


def build_D(shot):
    return build_B('D1') if shot == 'D1' else build_MN('D2')


def build(shot):
    if shot == 'A1': return build_A1()
    if shot in ('A2', 'A3', 'C1', 'C2', 'D2'): return build_MN(shot)
    return build_B(shot)


# ------------------------------------------------------------------ D: split screen, no people (user note)
def build_D1_noppl():
    S = ny_set(); s = S['scene']; ap = S['apple']
    f0, f1 = SHOTS['D1']
    static_taxis([(LEAN_SIDE * 10 + NY_AVE * 9, math.atan2(NY_AVE.y, NY_AVE.x) - math.pi / 2),
                  (-LEAN_SIDE * 11 - NY_AVE * 8, math.atan2(-NY_AVE.y, -NY_AVE.x) - math.pi / 2)])
    cam, tgt = make_cam(20)
    d = (LEAN_SIDE * 0.9 - NY_AVE * 0.45).normalized()
    def P(u):   # low angle, slow push: apple in front of the towers
        return d * (12.5 - 1.8 * u) + Vector((0, 0, 1.2 + 0.2 * u))
    path_keys(cam, tgt, f0, f1, P, lambda u: Vector((0, 0, 6.5)), lambda u: 20)
    return S


def build_D2_noppl():
    S = mn_set(); s = S['scene']
    f0, f1 = SHOTS['D2']
    spot = mn_spot()
    falling_snow(spot - MN_AX * 14 + Vector((0, 0, -1)), (24, 24, 14), 6000)   # flakes start 2 m+ beyond the lens
    sign = welcome_sign()
    sp = sidewalk_spot(S['dt'], spot - MN_AX * 9 + MN_PERP * 7, 1.5, 2.2)
    sign.location = (sp.x, sp.y, 0.15)
    sign.rotation_euler.z = math.atan2(MN_AX.y, MN_AX.x) - math.pi / 2 + math.radians(25)
    tiny = apple(TINY_H, 'tiny_apple'); apple_material_punch(tiny, 1.5, 1.0)
    tiny.location = spot + Vector((0, 0, -0.08 * TINY_H))     # resting in the snow (a hair sunk in), not floating
    tiny.rotation_euler.z = math.radians(30)
    S['tiny'] = tiny
    cam, tgt = make_cam(30)
    look_far = spot - MN_AX * 40 + Vector((0, 0, 9))
    def P(u):   # ground-level macro looking down the snowy street, slow push
        return spot + MN_AX * (0.11 - 0.02 * u) + MN_PERP * 0.012 + Vector((0, 0, 0.018))
    path_keys(cam, tgt, f0, f1, P, lambda u: (spot + Vector((0, 0, 0.012))).lerp(look_far, 0.0035), lambda u: 30)
    cam.data.dof.use_dof = True; cam.data.dof.focus_object = tiny; cam.data.dof.aperture_fstop = 5.6
    return S


_build_orig = build
def build(shot):
    if shot == 'D1': return build_D1_noppl()
    if shot == 'D2': return build_D2_noppl()
    return _build_orig(shot)


# ================================================================== NO-PEOPLE VERSION (skylines + apples only)
def mn_sign_near(S, spot, along, perp, rot_deg):
    sign = welcome_sign()
    sp = sidewalk_spot(S['dt'], spot + MN_AX * along + MN_PERP * perp, 1.5, 2.2)
    sign.location = (sp.x, sp.y, 0.15)
    sign.rotation_euler.z = math.atan2(MN_AX.y, MN_AX.x) - math.pi / 2 + math.radians(rot_deg)
    for o in [o for o in bpy.data.objects if o.name.startswith('tree')]:
        if (o.location.xy - sp.xy).length < 7: bpy.data.objects.remove(o)
    return sign, Vector((sp.x, sp.y, 0.15))


def build_N(shot):
    f0, f1 = SHOTS[shot]
    up = Vector((0, 0, 1))
    if shot == 'A1':
        S = ny_set(apple_on=False); s = S['scene']
        spot, face0 = ny_stand_spot(S)
        static_taxis([(spot + face0 * 7.5 + NY_STREET * 9, math.atan2(NY_STREET.y, NY_STREET.x) - math.pi / 2),
                      (spot + face0 * 12 - NY_STREET * 14, math.atan2(-NY_STREET.y, -NY_STREET.x) - math.pi / 2)])
        cam, tgt = make_cam(20)
        start = spot + face0 * 10.5 + NY_STREET * 110 + up * 140
        end = spot + face0 * 8.0 + NY_STREET * 6 + up * 1.4
        far = spot + face0 * 9 - NY_STREET * 120 + up * 60          # ends looking up the canyon at the skyline
        end2 = end - NY_STREET * 7 + Vector((0, 0, 0.6))        # keeps pushing up the street after the landing
        def P(u):
            k = ease_out(min(1, u / 0.72), 2.6); p = start.lerp(end, k)
            p.z = start.z + (end.z - start.z) * ease_out(min(1, u / 0.72), 2.1)
            if u > 0.6: p = p + (end2 - end) * smooth((u - 0.6) / 0.4)
            return p
        path_keys(cam, tgt, f0, 40, P, lambda u: (spot + face0 * 9).lerp(far, smooth(min(1, u / 0.8))), lambda u: 20 - 4 * smooth(u))
        whip_out(cam, tgt, 41, 44, -face0 + NY_STREET * 0.3, 45); linear([cam, tgt])
        return S
    if shot in ('A2', 'A3', 'C1', 'C2'):
        S = mn_set(); s = S['scene']
        spot = mn_spot()
        sign, sp = mn_sign_near(S, spot, 4, 9, -20)
        falling_snow(spot - MN_AX * (14 if shot == 'C2' else 0) + Vector((0, 0, -1)), (40, 40, 14), 5000)
        cam, tgt = make_cam(22)
        sc = sp + up * 3.0                                            # sign centre
        if shot == 'A2':
            start = spot + MN_AX * 55 + MN_PERP * 3 + up * 17
            end = sc + MN_AX * 9 - MN_PERP * 4 + up * -2.0
            def P(u):
                k = ease_out(u, 2.2); p = start.lerp(end, k); p.z = start.z + (end.z - start.z) * ease_out(u, 1.6); return p
            path_keys(cam, tgt, f0, f1, P, lambda u: (spot + up * 1.0).lerp(sc, smooth(u)), lambda u: 22)
        elif shot == 'A3':
            n = Vector((math.sin(-sign.rotation_euler.z), -math.cos(-sign.rotation_euler.z), 0))
            n = (Matrix.Rotation(sign.rotation_euler.z, 3, 'Z') @ Vector((0, -1, 0)))
            def P(u):
                a = math.radians(-25 + 35 * smooth(u))
                return sc + (Matrix.Rotation(a, 3, 'Z') @ n) * (8.0 - 2.5 * ease_out(u)) + up * (-1.2 + 0.5 * u)
            path_keys(cam, tgt, f0, f1, P, lambda u: sc + up * 0.1, lambda u: 26 + 4 * u)
        else:
            tiny = apple(TINY_H, 'tiny_apple'); apple_material_punch(tiny, 1.5, 1.0)
            tiny.location = spot + Vector((0, 0, -0.08 * TINY_H)); tiny.rotation_euler.z = math.radians(30)
            S['tiny'] = tiny
            tp = spot + up * TINY_H * 0.5
            if shot == 'C1':
                start = spot + MN_AX * 8 + MN_PERP * 2.5 + up * 1.6
                end = spot + MN_AX * 0.22 + MN_PERP * 0.03 + up * 0.04
                end_b = end + MN_AX * -0.06 + MN_PERP * 0.04
                def P(u):
                    k = min(1, u / 0.7)
                    p = start.lerp(end, ease_in(k, 1.5) * 0.6 + ease_out(k, 3) * 0.4)
                    return p.lerp(end_b, smooth((u - 0.7) / 0.3)) if u > 0.7 else p
                path_keys(cam, tgt, f0, f1, P, lambda u: tp, lambda u: 24 + 20 * min(1, u / 0.7))
            else:
                look_far = spot - MN_AX * 40 + up * 9
                def P(u):
                    a = math.radians(-50 + 95 * smooth(u))
                    return tp + (Matrix.Rotation(a, 3, 'Z') @ MN_AX) * (0.10 - 0.02 * u) + up * (0.004 + 0.012 * u)
                path_keys(cam, tgt, f0, f1, P, lambda u: tp.lerp(look_far, 0.002), lambda u: 30)
                cam.data.dof.use_dof = True; cam.data.dof.focus_object = tiny; cam.data.dof.aperture_fstop = 5.6
        return S
    if shot in ('B1', 'B2', 'B3'):
        S = ny_set(); s = S['scene']; ap = S['apple']
        side = LEAN_SIDE; face = Vector((0, 0, 1)).cross(side).normalized()
        static_taxis([(side * 12 - face * 13, math.atan2(face.y, face.x) - math.pi / 2), (-side * 11 - face * 8, math.atan2(-face.y, -face.x) - math.pi / 2)])
        cam, tgt = make_cam(18)
        if shot == 'B1':
            # low, fast push across the junction toward the apple, taxi crossing
            def P(u): return side * (19 - 7 * ease_out(u, 1.8)) + face * (-5 + 2.5 * u) + up * (0.6 + 0.9 * u)
            path_keys(cam, tgt, f0, f1, P, lambda u: up * (2.5 + 1.0 * u), lambda u: 18 + 4 * u)
            moving_taxi('taxi_m1', None, face, 12.0, 140, f0, f1, side * 6.8)
        elif shot == 'B2':
            loc, nrm = ray_obj(ap, side * 20 + up * 0.4, -side, 40)
            out = (side + face * 0.6).normalized()
            def P(u):
                k = ease_out(u, 2.2); return loc + out * (2.2 + 3.6 * k) + up * (0.1 + 9.8 * k)
            path_keys(cam, tgt, f0, f1, P, lambda u: loc.lerp(up * APPLE_H * 0.62, smooth(u)), lambda u: 20 - 3 * u)
        else:
            a0 = math.atan2(side.y, side.x) - math.radians(40)
            def P(u):
                a = a0 + math.radians(80) * smooth(u); return Vector((math.cos(a) * 9.0, math.sin(a) * 9.0, 2.2))
            path_keys(cam, tgt, f0, f1, P, lambda u: up * 3.0, lambda u: 18)
            moving_taxi('taxi_m1', None, -face, 13.0, 186, f0 - 2, f1 + 2, side * 4.8)
        return S
    if shot == 'D1': return build_D1_noppl()
    if shot == 'D2': return build_D2_noppl()


def build_version(shot):
    if os.environ.get('VERSION', 'people') == 'noppl': return build_N(shot)
    return build(shot)
