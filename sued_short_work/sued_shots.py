"""Sued Short shots. usage: python sued_shots.py SCENE OUTDIR FIRST LAST SAMPLES W H   (global frames, 30 fps)
env: ONLY=g1,g2   QC=1 (scripted checks only)   STEP=n (render every n-th frame)"""
import bpy, sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Matrix, Quaternion
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
SCENE, OUT = a[0], a[1]; FIRST, LAST = int(a[2]), int(a[3]); SPP = int(a[4]); RES = (int(a[5]), int(a[6]))
FPS = 30; T = lambda g: (g - 1) / FPS
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
from sued_common import *
from sued_chars import *
from sued_anim import *
from sued_env import *
import sued_hold as HD


def ss_(a_, b_, x):
    t = min(1.0, max(0.0, (x - a_) / (b_ - a_))); return t * t * (3 - 2 * t)


def catmull(keys, t):
    ts = [k[0] for k in keys]
    if t <= ts[0]: return keys[0][1:]
    if t >= ts[-1]: return keys[-1][1:]
    i = max(0, min(len(keys) - 2, next(j for j in range(len(ts) - 1) if ts[j] <= t <= ts[j + 1])))
    k0 = keys[max(0, i - 1)]; k1 = keys[i]; k2 = keys[i + 1]; k3 = keys[min(len(keys) - 1, i + 2)]
    u = (t - k1[0]) / (k2[0] - k1[0]); out = []
    for f in range(1, 4):
        p0, p1, p2, p3 = k0[f], k1[f], k2[f], k3[f]
        if isinstance(p1, (int, float)): out.append(p1 + (p2 - p1) * (u * u * (3 - 2 * u))); continue
        p0, p1, p2, p3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
        d1 = (p2 - p0) * ((k2[0] - k1[0]) / max(1e-6, k2[0] - k0[0])) if k0 is not k1 else (p2 - p1)
        d2 = (p3 - p1) * ((k2[0] - k1[0]) / max(1e-6, k3[0] - k1[0])) if k3 is not k2 else (p2 - p1)
        h00 = 2 * u ** 3 - 3 * u ** 2 + 1; h10 = u ** 3 - 2 * u ** 2 + u; h01 = -2 * u ** 3 + 3 * u ** 2; h11 = u ** 3 - u ** 2
        out.append(p1 * h00 + d1 * h10 + p2 * h01 + d2 * h11)
    return out


def key_camera(cam, keys, roll_fn=None, shake=0.0):
    for g in range(FIRST, LAST + 1):
        t = T(g); loc, tgt, lens = catmull(keys, t)
        if shake:
            loc = Vector(loc) + Vector((math.sin(t * 7.1), math.sin(t * 5.3 + 1), math.sin(t * 6.2 + 2))) * shake
        aim(cam, loc, tgt, roll_fn(t) if roll_fn else 0.0); cam.data.lens = lens
        cam.keyframe_insert('location', frame=g); cam.keyframe_insert('rotation_euler', frame=g); cam.data.keyframe_insert('lens', frame=g)


def drop(obj, t0, rest, h0=3.0, frames=None, bounce=0.22, yaw=0.0, squash=True):
    """object falls from h0 above its rest position at t0, bounces, settles; keyed for every frame"""
    g_ = 9.81; obj.rotation_mode = 'XYZ'; base_s = Vector(obj.scale); base_r = Vector(obj.rotation_euler)
    t_hit = math.sqrt(2 * h0 / g_); v_hit = g_ * t_hit
    for g in range(FIRST, LAST + 1):
        t = T(g) - t0
        if t < 0: z = h0 + 50.0                                          # parked out of sight above the set
        elif t < t_hit: z = h0 - 0.5 * g_ * t * t
        else:
            tb = t - t_hit; v = v_hit * bounce; tf = 2 * v / g_
            z = max(0.0, v * tb - 0.5 * g_ * tb * tb) if tb < tf else 0.0
        obj.location = Vector(rest) + Vector((0, 0, z)); obj.rotation_euler = (base_r.x, base_r.y, base_r.z + yaw + (0.3 * math.sin(t * 4) * max(0, 1 - t) if t > 0 else 0))
        s = Vector(base_s)
        if squash and t >= t_hit:
            k = math.exp(-(t - t_hit) * 14) * math.cos((t - t_hit) * 30)
            s = Vector((base_s.x * (1 + 0.18 * k), base_s.y * (1 + 0.18 * k), base_s.z * (1 - 0.25 * k)))
            if abs(base_r.x) > 1.0: s = Vector((base_s.x * (1 + 0.12 * k), base_s.y * (1 - 0.22 * k), base_s.z))   # upright text: squash its height (local Y)
        obj.scale = s
        obj.keyframe_insert('location', frame=g); obj.keyframe_insert('rotation_euler', frame=g); obj.keyframe_insert('scale', frame=g)
        obj.hide_render = t < 0; obj.keyframe_insert('hide_render', frame=g)


def bottom_align(obj):
    """move obj so its lowest point sits at z=0 (in its current transform); returns the offset"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    lo = 1e9
    for o in [obj] + list(obj.children_recursive):
        if o.type not in ('MESH', 'FONT', 'CURVE'): continue
        e = o.evaluated_get(dg)
        try:
            me = e.to_mesh()
            for v in me.vertices: lo = min(lo, (e.matrix_world @ v.co).z)
            e.to_mesh_clear()
        except Exception: pass
    return lo


# ============================================================ A: mugshot (0 - 4.05 s)
def scene_A():
    S = mugshot_set()
    world_color((0.5, 0.5, 0.52), 0.06)
    area('MugKey', (0.4, -2.6, 2.1), (0, 0, 1.5), 130, 1.2); area('MugFill', (-2.2, -2.0, 2.6), (0, 0, 1.4), 45, 3)
    area('MugTop', (0, -1.0, 2.9), (0, 0, 0.6), 60, 2.5)
    arm, meshes, P, F = load_robert('flannel'); B = Body(arm, meshes, P)
    st = Steps(stand_plants(0.0, Vector((0, 0.06, 0)), 0.0, width=0.12))
    plac = S['placard']; plac.rotation_mode = 'XYZ'
    money = big_money_text(); money.data.size = 0.36; money.rotation_euler = (math.pi / 2, 0, -0.35); bpy.context.view_layer.update()
    lo = bottom_align(money); money.location.z -= lo
    m_rest = Vector((1.2, 0.38, money.location.z)); money.location = m_rest
    drop(money, 1.5, m_rest, h0=3.2, bounce=0.12)
    bags = []
    for k, (x, y, t0, s, yw) in enumerate(((-0.72, -0.42, 1.95, 1.0, 0.3), (0.55, -0.62, 2.1, 0.9, -0.4), (-1.12, 0.12, 2.25, 1.1, 0.8),
                                           (1.5, -0.45, 2.38, 0.85, 0.1), (-0.3, -0.92, 2.5, 0.8, -0.9))):
        b = money_bag(f'Bag{k}', s); drop(b, t0, Vector((x, y, 0)), h0=2.6 + 0.3 * k, bounce=0.18, yaw=yw); bags.append(b)
    T_LOOK = 2.12
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        ph = 2 * math.pi * 1.7 * t
        look_money = ss_(T_LOOK, T_LOOK + 0.25, t)
        sway = Vector((0.035 * math.sin(ph / 2), 0, -0.018 * abs(math.sin(ph / 2)))) * (1 - 0.5 * look_money)
        def upper(pose, ctx, t=t, sway=sway):
            hp = ctx['hip']
            c = hp + Vector((0.0, -0.25, 0.3)) + Vector((0.01 * math.sin(ph), 0, 0.012 * math.sin(ph * 1.3)))
            c += Vector((0.0, 0.0, 0.06)) * look_money
            for s_, sx in (('L', 1), ('R', -1)):
                w = c + Vector((sx * 0.25, 0.03, -0.01))
                reach(P, pose, s_, w, Vector((sx * 0.8, 0.3, -0.6)), nz((-sx * 0.55, -0.35, 0.5)))
                pose['wup'][f'hand.{s_}'] = Vector((sx * 0.6, 0.0, 0.3))
                HD.grip_fingers('paper', s_, pose)
            plac.location = c + Vector((0, -0.035, 0.02)); plac.rotation_euler = (0, math.radians(4) * math.sin(ph / 2), 0)
            plac.keyframe_insert('location', frame=g); plac.keyframe_insert('rotation_euler', frame=g)
        look = (math.radians(6) * math.sin(ph * 0.5) * (1 - look_money) + math.radians(38) * look_money,
                math.radians(5) * math.sin(ph) * (1 - look_money) + math.radians(8) * look_money)
        pose_frame(B, st, t, frame=g, upper=upper, look=look, pelvis_extra=sway, hips_rot=Rz(math.radians(10) * look_money))
        goofy = 1 - look_money
        set_face(meshes, frame=g, cross=goofy, jaw=goofy * (0.85 + 0.15 * math.sin(t * 13)) + 0.45 * look_money,
                 tongue=goofy * (0.75 + 0.25 * math.sin(t * 11)), brows=0.6 + 0.4 * look_money, smile=look_money)
    keys = [(0.0, (0.8, -5.2, 2.3), (0.0, 0.0, 1.35), 32), (0.55, (0.3, -2.9, 1.8), (0.0, 0.0, 1.45), 36),
            (1.15, (0.05, -1.35, 1.58), (0.0, 0.0, 1.5), 40), (1.85, (-0.25, -1.2, 1.5), (0.0, 0.0, 1.45), 40),
            (2.25, (-0.6, -2.6, 1.6), (0.35, 0.0, 1.15), 32), (3.0, (-0.35, -3.9, 1.75), (0.75, 0.1, 0.9), 27),
            (4.2, (-0.5, -4.3, 1.8), (0.8, 0.1, 0.9), 26)]
    cam = cam_obj(30); key_camera(cam, keys, roll_fn=lambda t: 0.06 * math.sin(t * 2.2) * (1 - ss_(1.1, 1.4, t)) + 0.04 * math.sin(t * 3) * ss_(2.0, 2.3, t))
    return dict(cam=cam, rob=(arm, meshes, B), props=[plac, money] + bags)


# ============================================================ B: 1993 street, day (4.05 - 8.40 s)
def robert_path_B(t): return Vector((5.3, -10.0 + 1.3 * (t - 3.6), 0))


def scene_B():
    S = street_set(night=False)
    curb = S['curb']; h_fn = lambda x, y: curb if x > 4.08 else 0.0
    arm, meshes, P, F = load_robert('flannel'); B = Body(arm, meshes, P)
    t0, t1 = 3.6, 9.0
    st = plan_walk(lambda s: robert_path_B(t0 + s * (t1 - t0)), t0, t1, step_t=0.52, width=0.1, h_fn=h_fn)
    # giant subscribe button on the lawn edge
    TX.sign(tex_path('subscribe.png'), 'SUBSCRIBE', (215, 20, 20, 255), (255, 255, 255, 255), W=1400, H=380, radius=120, size=190)
    btn = box('SubButton', (0, 0, 0), (1.9, 0.18, 0.52), mat('SubRed', (0.75, 0.02, 0.02), 0.35), bevel=0.08, seg=4)
    face = plane('SubFace', (0, -0.092, 0), 1.86, 0.5, img_mat('SubTex', tex_path('subscribe.png'), 0.4, alpha=True, emission=0.6), normal='-Y'); parent_keep(face, btn)
    legs = [cyl('SubLeg', (sx * 0.6, 0, -1.2), (sx * 0.6, 0, -0.26), 0.035, mat('SubLegM', (0.2, 0.2, 0.2), 0.4, 0.6)) for sx in (-1, 1)]
    for l in legs: parent_keep(l, btn)
    btn.location = (6.95, -5.0, curb + 1.2); btn.rotation_euler = (0, 0, math.radians(-75)); btn.scale = (1.45, 1.45, 1.45); bpy.context.view_layer.update(); btn.location.z += curb - bottom_align(btn)
    T_GLANCE = 6.55
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        glance = ss_(T_GLANCE, T_GLANCE + 0.3, t) * (1 - ss_(7.5, 7.9, t))
        wave = ss_(7.0, 7.2, t) * (1 - ss_(7.75, 8.0, t))
        def upper(pose, ctx, wave=wave, t=t):
            if wave > 0.01:                                       # dismissive flick of the right hand toward the button: "nah"
                f = ctx['f']; sd = ctx['side']
                a_ = math.sin((t - 7.0) * 18) * 0.35
                pose['wdirs'].pop('upper_arm.R', None)
                pose['dirs']['upper_arm.R'] = nz((-0.35 * wave - 0.12, -0.15 * wave, -1))
                pose['dirs']['forearm.R'] = nz((-0.5 * wave, -0.9 * wave + 0.1, -0.6 + 0.9 * wave))
                pose['dirs']['hand.R'] = nz((-0.7 * wave + a_ * wave, -0.5 * wave, -0.3 + 0.6 * wave))
                pose['local'].update(finger_curl('R', 0.15, 0.2))
        pose_frame(B, st, t, frame=g, upper=upper, look=(math.radians(-55) * glance, math.radians(-4) * glance))
        set_face(meshes, frame=g, brows=0.25 + 0.5 * glance, sad=0.0, smile=0.3 * (1 - glance), jaw=0.15 * glance)
    def R(t): return robert_path_B(t) + Vector((0, 0, 0.95))
    keys = [(4.0, R(4.0) + Vector((-1.6, -3.2, 2.6)), R(4.0) + Vector((0, 0.3, 0.1)), 26),
            (4.6, R(4.6) + Vector((-1.7, -1.4, 0.9)), R(4.6) + Vector((0, 0.2, 0.2)), 28),
            (5.4, R(5.4) + Vector((-1.7, 0.8, 0.55)), R(5.4) + Vector((0, 0, 0.3)), 30),
            (6.2, R(6.2) + Vector((-1.4, 2.2, 0.55)), R(6.2) + Vector((0.2, 0, 0.2)), 30),
            (6.9, R(6.9) + Vector((-2.9, 3.4, 0.9)), (R(6.9) + Vector(btn.location)) / 2 + Vector((0, 0, 0.2)), 22),
            (7.7, R(7.7) + Vector((-2.8, 2.6, 0.8)), (R(7.7) + Vector(btn.location)) / 2 + Vector((0, 0, 0.2)), 22),
            (8.5, R(8.5) + Vector((-1.2, 1.4, 0.45)), R(8.5) + Vector((0, 0, 0.2)), 30)]
    cam = cam_obj(28); key_camera(cam, keys, roll_fn=lambda t: 0.05 * math.sin(t * 1.7))
    return dict(cam=cam, rob=(arm, meshes, B), button=btn)


# ============================================================ C: drunk on the night street (8.40 - 9.95 s)
def follow_light(name, fn, energy=180, size=2.0, color=(0.8, 0.86, 1.0)):
    """soft fill that follows the subject (keeps him readable at night)"""
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.size = size; ld.color = color
    o = bpy.data.objects.new(name, ld); link(o)
    for g in range(FIRST, LAST + 1):
        loc, tgt = fn(T(g)); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        o.keyframe_insert('location', frame=g); o.keyframe_insert('rotation_euler', frame=g)
    return o


def drunk_arms(P, pose, ctx, t, bottle_side='R', swing=True, arm=None):
    """drunk upper body: bottle held upright in a fist in front of the belly (fingers wrap the bottle body)."""
    s_ = bottle_side; sx = 1 if s_ == 'L' else -1
    wob = math.sin(t * 3.3)
    hp = ctx['hip']; f = ctx['f']; sd = ctx['side']
    gp = hp + f * (0.3 + 0.03 * wob) + sd * sx * 0.16 + Vector((0, 0, 0.12 + 0.03 * math.sin(t * 2.1)))
    hdir = (Vector((0, 0, 1)) + f * 0.25 * wob + sd * sx * 0.15).normalized()
    pose['local'].update(finger_curl(s_, 1.3, 1.0))
    HD.fist_on_handle(P, arm, pose, s_, gp, hdir, (-sd * sx * 0.3 - f * 1.0).normalized() * -1, sd * sx * 1.0 + Vector((0, 0, -0.7)), radius=0.032)
    ctx['bottle'] = (gp, hdir)


def place_bottle(bt, ctx, frame=None):
    gp, hdir = ctx['bottle']
    HD.place_handle(bt, gp, hdir, up_hint=ctx['f'], axis_local=Vector((0, 0, 1)), grip_local=Vector((0, 0, 0.085)), frame=frame)


def pole_grip(P, arm, pose, ctx, pole_c, z, k, side='L', radius=0.055):
    """hand wraps the lamp post: palm on the near side, fingers around"""
    hp = ctx['hip']; to = pole_c - hp; to.z = 0; to.normalize()
    sx = 1 if side == 'L' else -1
    gp = Vector((pole_c.x, pole_c.y, z)) - to * (radius - 0.012)
    start = hp + ctx['side'] * sx * 0.25 + Vector((0, 0, -0.4)) + ctx['f'] * 0.1
    pose['local'].update(finger_curl(side, 1.05 * k, 0.8 * k))
    fh = to.cross(Vector((0, 0, 1))) * sx
    if k >= 0.999:
        HD.fist_on_handle(P, arm, pose, side, gp, Vector((0, 0, 1)), fh, Vector((0.3, 0.6, -0.8)))
    else:
        reach(P, pose, side, start.lerp(gp - to * 0.07, k), Vector((0.3, 0.6, -0.8)), (fh * 0.6 + to * 0.8).normalized())
        pose['wup'][f'hand.{side}'] = -to


def scene_C():
    S = street_set(night=True)
    curb = S['curb']; h_fn = lambda x, y: curb if x > 4.08 else 0.0; lp = S['lamp_post']
    arm, meshes, P, F = load_robert('flannel'); B = Body(arm, meshes, P)
    bt = beer_bottle()
    t0, t1 = 7.9, 9.32
    path = lambda s: Vector((5.3 - 0.45 * s ** 2 + 0.08 * math.sin(s * 7), 3.6 + 2.2 * s, 0))
    st = plan_walk(path, t0, t1, step_t=0.5, width=0.14, jitter=0.45, wander=0.02, seed=4, h_fn=h_fn, stumble=[(8.95, 0.16)])
    T_CATCH = 9.18
    pole_pt = Vector((lp.x, lp.y, curb + 1.18))
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        k = ss_(T_CATCH - 0.15, T_CATCH + 0.12, t)
        hic = math.exp(-((t - 8.62) / 0.06) ** 2) + math.exp(-((t - 9.55) / 0.06) ** 2)
        def upper(pose, ctx, t=t, k=k):
            drunk_arms(P, pose, ctx, t, arm=arm)
            if k > 0.001: pole_grip(P, arm, pose, ctx, pole_pt, pole_pt.z, k)
            upper.ctx = ctx
        lean = math.radians(6) + math.radians(8) * k
        extra = Vector((0, 0, -0.03 * hic)) + (pole_pt - Vector((5.0, 5.8, 0))).normalized() * 0.0
        pose_frame(B, st, t, frame=g, drunk=1.0, upper=upper, look=(math.radians(25) * k + 0.1 * math.sin(t * 2), -0.1 + 0.25 * hic),
                   lean=lean, sway_seed=1.0, pelvis_extra=extra)
        place_bottle(bt, upper.ctx, frame=g)
        set_face(meshes, frame=g, smile=0.6 * (1 - hic), jaw=0.25 + 0.6 * hic, cross=0.3, brows=0.5 + 0.4 * hic, up=0.15)
    def R(t): return B.track[max(FIRST, min(LAST, int(round(t * FPS)) + 1))][0]
    keys = [(8.3, R(8.3) + Vector((0.7, 2.6, 0.35)), R(8.3) + Vector((0, 0, 0.2)), 26),
            (8.9, R(8.9) + Vector((0.5, 2.4, 0.25)), R(8.9) + Vector((0, 0, 0.2)), 27),
            (9.4, R(9.4) + Vector((0.25, 2.2, 0.3)), R(9.4).lerp(pole_pt, 0.4) + Vector((0, 0, 0.05)), 28),
            (10.1, R(10.1) + Vector((0.8, 1.9, 0.4)), R(10.1).lerp(pole_pt, 0.45) + Vector((0, 0, 0.1)), 28)]
    cam = cam_obj(28); key_camera(cam, keys, roll_fn=lambda t: 0.07 * math.sin(t * 2.4))
    follow_light('RobFill', lambda t: (R(t) + Vector((-1.6, 1.2, 1.3)), R(t) + Vector((0, 0, 0.3))), 160, 2.0)
    return dict(cam=cam, rob=(arm, meshes, B), props=[bt])


# ============================================================ D: break-in at the house door (9.95 - 11.95 s)
def scene_D():
    S = house_front_set(True)
    PZ = S['porch_z']; hinge = S['hinge']; tv = S['tv']; lamp = S['lamp']
    def h_fn(x, y):
        if y > 0.25 and abs(x) < 1.2: return PZ
        if -0.98 <= y <= 0.25 and abs(x) < 1.5: return PZ
        if -1.325 <= y < -0.98 and abs(x) < 0.9: return S['step']
        if abs(x) < 0.6 and y < -0.98: return 0.015
        return 0.0
    arm, meshes, P, F = load_robert('flannel'); B = Body(arm, meshes, P)
    # 1) stumble up the path and the steps (9.7 - 10.5), 2) spin round on the porch (10.5 - 10.72),
    # 3) back up and bump the door open with his butt (10.72 - 10.95), 4) stagger backwards inside (10.95 - 11.22),
    # 5) waddle back out with the TV and the lamp (11.35 - 12.1)
    yaw_in = math.pi                                                      # facing +Y (toward the door)
    plants = []
    seq = [(9.55, 'L', (0.16, -2.3)), (9.85, 'R', (-0.08, -1.82)), (10.12, 'L', (0.14, -1.17)), (10.36, 'R', (-0.1, -0.62)), (10.52, 'L', (0.12, -0.52))]
    for tt, sd, (x, y) in seq: plants.append((tt, sd, Vector((x, y, 0)), yaw_in + 0.15 * math.sin(tt * 9)))
    plants += [(10.64, 'R', Vector((-0.12, -0.5, 0)), 0.5), (10.74, 'L', Vector((0.13, -0.42, 0)), 0.05),
               (10.84, 'R', Vector((-0.12, -0.3, 0)), 0.0), (10.94, 'L', Vector((0.12, -0.22, 0)), -0.05),
               (11.04, 'R', Vector((0.0, 0.18, 0)), 0.1), (11.13, 'L', Vector((0.12, 0.6, 0)), -0.2), (11.22, 'R', Vector((0.75, 0.98, 0)), -0.3)]
    # back out, forward-facing (-Y), short fast waddle steps, from where he was hidden behind the wall
    for k, (x, y) in enumerate(((0.6, 0.85), (0.22, 0.55), (0.1, 0.12), (-0.1, -0.24), (0.12, -0.52), (-0.1, -0.8), (0.11, -0.88))):
        plants.append((11.36 + k * 0.11, 'L' if k % 2 == 0 else 'R', Vector((x, y, 0)), (0.6 if k < 2 else 0.0) + (0.15 if k % 2 == 0 else -0.15)))
    st = Steps(plants, swing=0.13, h_fn=h_fn)
    tv.rotation_mode = 'QUATERNION'; lamp.rotation_mode = 'QUATERNION'
    tv_home = tv.matrix_world.copy(); lamp_home = lamp.matrix_world.copy()
    T_BUMP, T_OUT = 10.93, 11.32
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        out = t >= T_OUT
        bump = math.exp(-((t - T_BUMP) / 0.06) ** 2)
        # door: bursts open at the bump, overshoots, settles open
        u = t - T_BUMP
        ang = 0.0 if u < 0 else math.radians(105) * (1 - math.exp(-u * 18) * math.cos(u * 14))
        hinge.rotation_euler = (0, 0, ang); hinge.keyframe_insert('rotation_euler', frame=g)
        def upper(pose, ctx, t=t, out=out):
            if not out:
                for s_, sx in (('L', 1), ('R', -1)):
                    pose['dirs'][f'upper_arm.{s_}'] = nz((sx * 0.35, -0.1 * math.sin(t * 4 + sx), -1)); pose['dirs'][f'forearm.{s_}'] = nz((sx * 0.25, -0.5, -0.8))
                    pose['dirs'][f'hand.{s_}'] = nz((sx * 0.15, -0.5, -0.85)); pose['local'].update(finger_curl(s_, 0.35, 0.3))
                return
            # carrying: TV in both arms in front of the chest, the lamp tucked under the left arm
            hp = ctx['hip']; f = ctx['f']; sd = ctx['side']
            c = hp + f * 0.33 + Vector((0, 0, 0.12 + 0.015 * math.sin(t * 22)))
            for s_, sx in (('L', 1), ('R', -1)):
                w = c + sd * sx * 0.29 + f * (-0.05) + Vector((0, 0, 0.0))
                reach(P, pose, s_, w, sd * sx * 1.0 + Vector((0, 0, -0.6)), (f * 0.7 - sd * sx * 0.4 + Vector((0, 0, 0.1))).normalized())
                pose['wup'][f'hand.{s_}'] = (sd * sx + f * 0.2).normalized()
                pose['local'].update(finger_curl(s_, 0.55, 0.4))
            tv.location = c - Vector((0, 0, 0.21)) + f * 0.0
            tv.rotation_quaternion = Quaternion((0, 0, 1), ctx['yaw'] + math.radians(3) * math.sin(t * 22))
        if out:
            pose_frame(B, st, t, frame=g, drunk=0.3, upper=upper, look=(0.1 * math.sin(t * 5), -0.05), lean=-math.radians(6),
                       hips_rot=Ry(math.radians(5) * math.sin(t * 18.5)))
            bpy.context.view_layer.update()
            Ml = arm.matrix_world @ arm.pose.bones['upper_arm.L'].matrix
            sh = Ml.translation; fwd = fwd_of(B.track[g][1]); side = side_of(B.track[g][1])
            lamp.rotation_quaternion = Vector((0, 0, 1)).rotation_difference((fwd * 1.0 + Vector((0, 0, 0.08))).normalized())
            lamp.location = sh + side * 0.17 - fwd * 0.8 - Vector((0, 0, 0.42))
            tv.keyframe_insert('location', frame=g); tv.keyframe_insert('rotation_quaternion', frame=g)
        else:
            pose_frame(B, st, t, frame=g, drunk=1.0, upper=upper, look=(0.15 * math.sin(t * 2.5), -0.05), lean=math.radians(4),
                       pelvis_extra=Vector((0, 0.07 * bump, 0)), sway_seed=2.0)
            tv.matrix_world = tv_home; lamp.matrix_world = lamp_home
            tv.keyframe_insert('location', frame=g); tv.keyframe_insert('rotation_quaternion', frame=g)
        lamp.keyframe_insert('location', frame=g); lamp.keyframe_insert('rotation_quaternion', frame=g)
        set_face(meshes, frame=g, smile=0.7 if out else 0.5, jaw=0.2 + 0.7 * bump, brows=0.4 + 0.6 * bump, cross=0.25 * (not out))
    def R(t): return B.track[max(FIRST, min(LAST, int(round(t * FPS)) + 1))][0]
    keys = [(9.9, Vector((-1.9, -4.0, 0.7)), R(9.9) + Vector((0, 0.2, 0.2)), 24),
            (10.5, Vector((-2.0, -2.2, 1.3)), R(10.5) + Vector((0, 0.1, 0.2)), 26),
            (10.95, Vector((-0.6, -2.4, 1.15)), Vector((0, -0.1, 1.1)), 24),
            (11.5, Vector((1.4, -2.3, 1.2)), Vector((0, 0.1, 1.05)), 24),
            (12.1, Vector((1.6, -2.6, 1.0)), R(12.1) + Vector((0, 0, 0.35)), 24)]
    cam = cam_obj(24); key_camera(cam, keys, roll_fn=lambda t: 0.06 * math.sin(t * 2.0))
    follow_light('RobFill', lambda t: (R(t) + Vector((-1.2, -1.8, 1.4)), R(t) + Vector((0, 0, 0.3))), 120, 2.0)
    return dict(cam=cam, rob=(arm, meshes, B), props=[tv, lamp])


# ============================================================ E: sentenced (11.95 - 13.6 courtroom, 13.6 - 15.5 cell)
def judge_rig(S):
    arm, meshes, P = load_judge(); B = Body(arm, meshes, P, mp=JUDGE_MAP)
    return arm, meshes, P, B


def judge_frame(S, J, g, t, right=None, left=None, look=(0.12, -0.15), face=None):
    """seated judge; right(pose)/left(pose) callbacks pose the arms"""
    arm, meshes, P, B = J; Nj = B.N
    def upper(pose, ctx):
        if right: right(pose)
        else:
            reach(P, pose, 'R', Vector((-0.22, 3.0, 1.33)), Vector((-0.5, 0.2, -1)), nz((-0.1, -1, -0.15)), names=(Nj('upper_arm.R'), Nj('forearm.R'), Nj('hand.R')))
            pose['local'].update(rpm_fingers('R', 0.35, 0.2))
        if left: left(pose)
        else:
            reach(P, pose, 'L', Vector((0.22, 3.0, 1.33)), Vector((0.5, 0.2, -1)), nz((0.1, -1, -0.15)), names=(Nj('upper_arm.L'), Nj('forearm.L'), Nj('hand.L')))
            pose['local'].update(rpm_fingers('L', 0.35, 0.2))
    seat_pose(B, S['judge_seat'], 0.0, floor_z=S['PZ'] + 0.012, feet_fwd=0.4, upper=upper, look=look, frame=g, t=t, hips_up=0.14)
    body = meshes[0]
    if face is not None:
        for k_, v_ in face.items():
            kb = body.data.shape_keys.key_blocks.get(k_)
            if kb: kb.value = v_; kb.keyframe_insert('value', frame=g)


def gavel_strikes(t, hits, sh, blk_top):
    """gavel grip point + handle dir over time: raised between hits, fast downstroke onto the block"""
    head_hit = blk_top + Vector((0, 0, 0.031))
    up_h = nz((0.0, -0.25, 1.0)); up_g = sh + Vector((-0.12, -0.3, 0.22))
    hit_h = nz((-0.1, -1.0, -0.15)); hit_g = head_hit - hit_h * 0.2
    k = 0.0
    for th in hits:
        d = t - th
        if -0.16 <= d <= 0.0: k = max(k, ss_(-0.16, 0.0, d) ** 2)            # accelerate down
        elif 0.0 < d <= 0.22: k = max(k, 1 - ss_(0.0, 0.22, d))             # rebound up
    hd = up_h.lerp(hit_h, k).normalized(); gp = up_g.lerp(hit_g, k)
    return gp, hd, k


def scene_E1():
    S = courtroom_set()
    BLK = Vector((-0.32, 3.0, 1.29)); S['block'].location = BLK; blk_top = BLK + Vector((0, 0, 0.03))
    J = judge_rig(S); arm, meshes, P, B = J; Nj = B.N
    judge_frame(S, J, None, 0.0); bpy.context.view_layer.update(); sh = P.bone_world_head('RightArm')
    hits = [12.32, 12.86]
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        gp, hd, k = gavel_strikes(t, hits, sh, blk_top)
        def right(pose, gp=gp, hd=hd):
            pose['local'].update(rpm_fingers('R', 1.3, 0.9, c1=1.15))
            HD.fist_on_handle(P, arm, pose, 'R', gp, hd, Vector((0.6, 0, -0.4)), Vector((-0.8, 0.4, -0.6)), N=Nj, radius=0.012)
        judge_frame(S, J, g, t, right=right, look=(0.15, -0.22 + 0.05 * k), face={'browDownLeft': 0.8, 'browDownRight': 0.8, 'mouthPressLeft': 0.6, 'mouthPressRight': 0.6})
        HD.place_handle(S['gavel'], gp, hd, frame=g)
    keys = [(11.85, (1.5, -2.8, 1.9), (0, 3.2, 1.5), 24), (12.5, (0.9, -0.2, 1.75), (-0.1, 3.3, 1.5), 28),
            (13.2, (0.6, 1.45, 1.7), (-0.15, 3.35, 1.55), 32), (13.7, (0.35, 1.75, 1.65), (-0.1, 3.4, 1.6), 34)]
    cam = cam_obj(24); key_camera(cam, keys, roll_fn=lambda t: -0.04 * math.sin(t * 2))
    return dict(cam=cam, judge=J, props=[S['gavel']], block=S['block'])


def scene_E2():
    S = cell_set()
    door = S['door']; d_closed = Vector(door.location); d_open = d_closed + Vector((-0.85, 0, 0))
    rob = load_robert('prison', 'Rig_RobertP'); arm, meshes, P, F = rob; B = Body(arm, meshes, P)
    garm, gmeshes, GP = load_guard(); GB = Body(garm, gmeshes, GP); GB.ank += 0.006
    rp = [(13.2, 'L', (-0.48, -3.0)), (13.48, 'R', (-0.72, -2.55)), (13.76, 'L', (-0.5, -2.05)), (14.04, 'R', (-0.7, -1.55)),
          (14.32, 'L', (-0.45, -1.02)), (14.6, 'R', (-0.6, -0.55)), (14.82, 'L', (-0.3, -0.42)), (15.0, 'R', (-0.56, -0.5))]
    plants = [(tt, sd, Vector((x, y, 0)), math.pi) for tt, sd, (x, y) in rp[:6]]
    plants += [(rp[6][0], 'L', Vector((-0.32, -0.38, 0)), 0.4), (rp[7][0], 'R', Vector((-0.58, -0.44, 0)), 0.1)]   # turns back toward the door
    RST = Steps(plants, swing=0.2)
    gp_ = [(13.25, 'R', (-0.12, -3.35), math.pi), (13.53, 'L', (0.02, -2.9), math.pi), (13.81, 'R', (-0.16, -2.42), math.pi),
           (14.09, 'L', (0.0, -2.08), math.pi), (14.45, 'R', (-0.42, -2.12), math.pi * 0.9), (14.6, 'L', (-0.62, -2.05), math.pi),
           (14.75, 'R', (-0.86, -2.15), math.pi), (14.9, 'L', (-0.6, -2.1), math.pi)]
    gplants = [(tt, sd, Vector((x, y, 0)), yw) for tt, sd, (x, y), yw in gp_]
    GST = Steps(gplants, swing=0.2)
    T_SHUT0, T_SHUT1 = 14.72, 15.05
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        u = ss_(T_SHUT0, T_SHUT1, t) ** 1.6
        door.location = d_open.lerp(d_closed, u); door.keyframe_insert('location', frame=g)
        hold = 1 - ss_(14.2, 14.38, t)
        pose_frame(B, RST, t, frame=g, look=(0.0, 0.05), arm_swing=0.6)
        set_face(meshes, frame=g, sad=0.7, brows=0.2, jaw=0.15)
        bpy.context.view_layer.update()
        r_arm = arm.matrix_world @ arm.pose.bones['upper_arm.R'].matrix
        grip_pt = r_arm @ Vector((0, P.world_len('upper_arm.R') * 0.45, 0))
        bar = door.matrix_world @ Vector((-0.05, -0.1, 1.05))
        def gup(pose, ctx, hold=hold, grip_pt=grip_pt, bar=bar, t=t):
            if hold > 0.01:
                cur = ctx['hip'] + ctx['side'] * 0.3 + Vector((0, 0, -0.35))
                w = cur.lerp(grip_pt + Vector((0.05, -0.06, 0)), hold)
                reach(GP, pose, 'L', w, Vector((0.3, -0.3, -1)), nz((0.6, 0.6, -0.1)))
                pose['local'].update(finger_curl('L', 1.0 * hold, 0.7 * hold))
            push = ss_(T_SHUT0 - 0.2, T_SHUT0, t) * (1 - ss_(15.2, 15.4, t))
            if push > 0.01:
                cur = ctx['hip'] - ctx['side'] * 0.3 + Vector((0, 0, -0.35))
                reach(GP, pose, 'R', cur.lerp(bar + Vector((0.0, -0.04, 0)), push), Vector((-0.3, -0.5, -1)), nz((1, 0.2, 0.1)))
                pose['local'].update(finger_curl('R', 1.0 * push, 0.6 * push))
        pose_frame(GB, GST, t, frame=g, upper=gup, look=(0.0, 0.0))
    keys = [(13.4, (0.75, -3.5, 1.85), (-0.35, -2.0, 1.15), 18), (14.2, (0.6, -3.4, 1.7), (-0.4, -1.2, 1.2), 20),
            (14.95, (0.1, -2.9, 1.6), (-0.45, -0.5, 1.4), 26), (15.55, (-0.34, -1.68, 1.55), (-0.45, -0.4, 1.5), 34)]
    cam = cam_obj(22); key_camera(cam, keys, roll_fn=lambda t: 0.04 * math.sin(t * 2.5))
    return dict(cam=cam, rob=(arm, meshes, B), guard=(garm, gmeshes, GB), door=door)


# ============================================================ F: obvious idea on the cot (15.5 - 18.95)
def sit_robert_cot(S, B, meshes, g, t, idea=0.0, upper=None, look=(0.0, 0.0)):
    seat = Vector((0.5, 0.25, 0.53))
    slouch = math.radians(12) * (1 - idea)
    seat_pose(B, seat, -math.pi / 2, upper=upper, look=look, slouch=slouch, frame=g, t=t, feet_fwd=0.44)


def scene_F():
    S = cell_set()
    arm, meshes, P, F = load_robert('prison'); B = Body(arm, meshes, P)
    bulb = light_bulb('Bulb'); bulb.rotation_mode = 'XYZ'
    bl = bpy.data.lights.new('BulbLight', 'POINT'); bl.color = (1.0, 0.9, 0.6); bl.shadow_soft_size = 0.06
    blo = bpy.data.objects.new('BulbLight', bl); link(blo)
    glow = bulb.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    T_IDEA = 17.5
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        idea = ss_(T_IDEA, T_IDEA + 0.25, t)
        def upper(pose, ctx, idea=idea, t=t):
            for s_, sx in (('L', 1), ('R', -1)):
                pose['dirs'][f'upper_arm.{s_}'] = nz((sx * 0.15, -0.35, -1)); pose['dirs'][f'forearm.{s_}'] = nz((-sx * 0.25, -1, -0.55)); pose['dirs'][f'hand.{s_}'] = nz((-sx * 0.2, -1, -0.6))
                pose['local'].update(finger_curl(s_, 0.35, 0.3))
            if idea > 0.01:                                    # "aha!" - right index finger up beside his face
                a_ = idea
                pose['dirs']['upper_arm.R'] = nz((-0.35, -0.55 * a_ - 0.35 * (1 - a_), -1 + 0.6 * a_))
                pose['dirs']['forearm.R'] = nz((-0.05, -0.4 * a_ - 1 * (1 - a_), 1.0 * a_ - 0.55 * (1 - a_)))
                pose['dirs']['hand.R'] = nz((0, -0.2, 1.0 * a_ - 0.6 * (1 - a_)))
                loc = finger_curl('R', 1.2 * a_, 0.8 * a_)
                for j in (1, 2, 3): loc[f'index{j}.R'] = (0.0, 0, 0)
                pose['local'].update(loc)
        bob = math.sin(t * 1.3) * 0.04
        sit_robert_cot(S, B, meshes, g, t, idea, upper, look=(bob * (1 - idea), -0.12 * (1 - idea) + 0.12 * idea))
        set_face(meshes, frame=g, up=1.0 - idea, jaw=0.45 * (1 - idea) + 0.25 * idea, smile=idea, brows=idea, sad=0.0)
        bpy.context.view_layer.update()
        hd = arm.matrix_world @ arm.pose.bones['head'].tail
        pop = 0.0 if t < T_IDEA else min(1.15, (t - T_IDEA) / 0.08) if t < T_IDEA + 0.08 else 1 + 0.15 * math.exp(-(t - T_IDEA - 0.08) * 12) * math.cos((t - T_IDEA) * 30)
        bulb.location = hd + Vector((0, 0, 0.2 + 0.02 * math.sin(t * 6))); bulb.scale = (max(1e-3, pop),) * 3
        bulb.hide_render = pop < 0.01
        glow.default_value = 9.0 * min(1.0, pop); bl.energy = 18.0 * min(1.0, pop)
        blo.location = bulb.location + Vector((0, 0, 0.06))
        for o_, ps in ((bulb, ('location', 'scale', 'hide_render')), (blo, ('location',))):
            for p_ in ps: o_.keyframe_insert(p_, frame=g)
        glow.keyframe_insert('default_value', frame=g); bl.keyframe_insert('energy', frame=g)
    seat = Vector((0.5, 0.25, 1.1))
    keys = []
    for k, tk in enumerate(np.linspace(15.4, 19.05, 6)):
        a_ = math.radians(-60 + 26 * k)                      # arc around him (he faces -X)
        r = 1.45 - 0.1 * k
        keys.append((tk, seat + Vector((-r * math.cos(a_), r * math.sin(a_), 0.25 + 0.05 * math.sin(k))), seat + Vector((0, 0, 0.05 + 0.1 * (tk > 17.4))), 28))
    cam = cam_obj(28); key_camera(cam, keys)
    return dict(cam=cam, rob=(arm, meshes, B), props=[bulb])


# ============================================================ G+H: writing the lawsuit, the culprit is himself (18.95 - 24.55)
def scene_GH():
    S = cell_set()
    arm, meshes, P, F = load_robert('prison'); B = Body(arm, meshes, P)
    seat = Vector((-0.28, 0.62, 0.47)); desk = S['desk']; yaw = -math.pi / 2             # facing -X toward the desk
    pz = desk.z + 0.002
    # paper: 8 progressively written versions stacked, one visible at a time; text faces him (top toward the wall)
    papers = []
    for k in range(9):
        fn = tex_path(f'lawsuit_{k}.jpg'); TX.lawsuit(fn, written=k / 8.0)
        p_ = paper_sheet(f'Lawsuit{k}', fn); p_.location = (desk.x + 0.02, desk.y - 0.02, pz); p_.rotation_euler = (0, 0, math.pi / 2 + 0.08)
        papers.append(p_)
    pen = pencil(); pen.rotation_mode = 'QUATERNION'
    pen_rest = Vector((desk.x + 0.12, desk.y + 0.22, pz + 0.0045))
    T_GRAB, T_WRITE0, T_WRITE1, T_PROUD = 19.0, 19.3, 22.3, 22.45
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        wr = ss_(T_WRITE0, T_WRITE1, t)
        for k, p_ in enumerate(papers):
            p_.hide_render = (k != min(8, int(wr * 8.999))); p_.keyframe_insert('hide_render', frame=g)
        proud = ss_(T_PROUD, T_PROUD + 0.3, t)
        grab = ss_(T_GRAB - 0.25, T_GRAB, t)
        u = (t - T_WRITE0) * 9.0
        tip = Vector((desk.x - 0.07 + 0.11 * wr + 0.004 * math.sin(u * 1.3), desk.y - 0.08 + 0.12 * ((t * 1.1) % 1.0) + 0.004 * math.sin(u * 3.1), pz + 0.001))
        tip.z += 0.004 * max(0.0, math.sin(u * 0.5 + 1))                       # lifts between words
        pdir = nz((0.55, 0.3, 0.8))                                             # tip -> eraser
        def upper(pose, ctx, t=t, grab=grab, tip=tip, proud=proud):
            hp = ctx['hip']
            if proud > 0.01:
                # both thumbs at his chest, nodding proudly
                for s_, sx in (('L', 1), ('R', -1)):
                    pose['dirs'][f'upper_arm.{s_}'] = nz((sx * 0.5, -0.25, -1)); pose['dirs'][f'forearm.{s_}'] = nz((-sx * 1.0, -0.35, 0.35))
                    pose['dirs'][f'hand.{s_}'] = nz((-sx * 0.8, -0.2, 0.5)); pose.setdefault('up', {})[f'hand.{s_}'] = (0, -1, 0.3)
                    loc = finger_curl(s_, 1.4, 0.0)
                    for j in (1, 2, 3): loc[f'thumb{j}.{s_}'] = (0, 0, -sx * 0.4 if j == 1 else 0)
                    pose['local'].update(loc)
                return
            # left hand flat on the paper corner
            lw = Vector((desk.x + 0.06, desk.y - 0.16, pz + 0.05))
            reach(P, pose, 'L', lw, Vector((0.5, -0.6, -0.8)), nz((-1, 0.3, 0.04))); pose['wup']['hand.L'] = Vector((0, 0, 1))
            pose['local'].update(finger_curl('L', 0.05, 0.1))
            if grab < 1.0 and t < T_GRAB:
                rw = (hp + ctx['side'] * -0.3 + Vector((0, 0, 0.1))).lerp(pen_rest + Vector((0.03, 0.02, 0.06)), grab)
                reach(P, pose, 'R', rw, Vector((0.3, 0.6, -0.8)), nz((-1, 0.2, -0.4)))
                pose['local'].update(finger_curl('R', 0.4 + 0.6 * grab, 0.4 + 0.4 * grab))
            else:
                gp = tip + pdir * 0.09
                pose['local'].update(finger_curl('R', 0.95, 0.85))
                HD.fist_on_handle(P, arm, pose, 'R', gp, pdir, nz((-0.6, -0.3, -0.6)), Vector((0.4, 0.6, -0.8)))
        nod = math.sin((t - T_PROUD) * 14) * 0.12 * proud
        lookw = (0.0, -0.35 * (1 - proud) + nod + 0.05 * proud)
        seat_pose(B, seat, yaw + math.radians(55) * proud, upper=upper, look=(math.radians(25) * proud, lookw[1]), lean=math.radians(18) * (1 - proud) * ss_(T_GRAB - 0.3, T_GRAB, t) - math.radians(5) * proud,
                  frame=g, t=t, feet_fwd=0.45)
        if t >= T_GRAB:
            gp = tip + pdir * 0.09
            if proud > 0.01: HD.hold_in_fist(pen, arm, 'R', Vector((-1, 0, 0)), Vector((0.11, 0, 0)), toward='index')
            else: HD.place_handle(pen, gp, pdir, axis_local=Vector((-1, 0, 0)), grip_local=Vector((0.08, 0, 0)))
        else:
            pen.location = pen_rest; pen.rotation_quaternion = Quaternion((0, 0, 1), 0.4)
        pen.keyframe_insert('location', frame=g); pen.keyframe_insert('rotation_quaternion', frame=g)
        scr = abs(math.sin(t * 23)) * (T_WRITE0 < t < T_WRITE1)
        set_face(meshes, frame=g, brows=0.9 * (1 - proud) + proud, jaw=0.15 + 0.35 * scr + 0.2 * proud, smile=0.3 + 0.7 * proud, cross=0.15 * (1 - proud))
    # camera: over the shoulder pushing in to the paper, then a fast pull back
    sh = seat + Vector((0, 0, 0.75))
    keys = [(18.9, sh + Vector((1.0, -0.9, 0.35)), Vector((desk.x, desk.y, 1.0)), 24), (19.6, sh + Vector((0.3, 0.32, 0.6)), Vector((desk.x, desk.y, pz)) + Vector((0.05, 0, 0.05)), 28),
            (21.2, sh + Vector((0.18, 0.22, 0.55)), Vector((desk.x, desk.y - 0.02, pz)) + Vector((0.03, 0, 0.0)), 32), (22.3, sh + Vector((0.15, 0.2, 0.5)), Vector((desk.x, desk.y - 0.02, pz)), 34),
            (22.55, sh + Vector((0.25, -0.35, 0.45)), sh + Vector((-0.25, 0, -0.1)), 30),
            (22.85, sh + Vector((-0.15, -1.0, 0.15)), sh + Vector((-0.1, 0, 0.1)), 28), (23.6, sh + Vector((-0.3, -1.55, 0.2)), sh + Vector((-0.1, 0, 0.12)), 24),
            (24.7, sh + Vector((-0.35, -1.8, 0.25)), sh + Vector((-0.1, 0, 0.14)), 22)]
    cam = cam_obj(28); key_camera(cam, keys, roll_fn=lambda t: 0.04 * math.sin(t * 1.8))
    return dict(cam=cam, rob=(arm, meshes, B), props=[pen] + papers)


# ============================================================ I1: the lawsuit close-up + stamp (24.55 - 27.0)
def scene_I1():
    S = cell_set()
    arm, meshes, P, F = load_robert('prison'); B = Body(arm, meshes, P)
    seat = Vector((-0.28, 0.62, 0.47)); desk = S['desk']; yaw = math.pi / 2; pz = desk.z + 0.002
    fn0 = tex_path('lawsuit_8.jpg'); TX.lawsuit(fn0, written=1.0); fn1 = tex_path('lawsuit_stamped.jpg'); TX.lawsuit(fn1, written=1.0, stamped=True)
    pa = paper_sheet('Lawsuit', fn0); pb = paper_sheet('LawsuitStamped', fn1)
    for p_ in (pa, pb): p_.location = (desk.x + 0.02, desk.y - 0.02, pz); p_.rotation_euler = (0, 0, -math.pi / 2 + 0.08)
    stamp = rubber_stamp(); stamp.rotation_mode = 'QUATERNION'
    T_HIT = 25.62
    # stamp lands on the lower right of the page (as he sees it)
    hit = Vector((desk.x - 0.05, desk.y - 0.07, pz + 0.0007))
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        stamped = t >= T_HIT
        pa.hide_render = stamped; pb.hide_render = not stamped
        pa.keyframe_insert('hide_render', frame=g); pb.keyframe_insert('hide_render', frame=g)
        d = t - T_HIT
        lift = 0.16 * ss_(0.0, 0.5, -d) if d < 0 else 0.13 * ss_(0.06, 0.35, d)
        if -0.12 < d < 0: lift = 0.16 * (-d / 0.12) ** 2 * 0.6
        if t < 24.9: lift = 0.25 - 0.09 * ss_(24.55, 24.9, t)
        sp = hit + Vector((0.0, 0.0, max(0.0, lift))) + Vector((0.12, -0.12, 0.08)) * ss_(0.3, 0.6, d); stamp.location = sp; stamp.rotation_quaternion = Quaternion((0, 0, 1), -math.pi / 2 + 0.08)
        stamp.keyframe_insert('location', frame=g); stamp.keyframe_insert('rotation_quaternion', frame=g)
        def upper(pose, ctx, sp=sp):
            lw = Vector((desk.x + 0.16, desk.y + 0.3, pz + 0.05))
            reach(P, pose, 'L', lw, Vector((0.5, 0.3, -0.8)), nz((-1, -0.25, 0.04))); pose['wup']['hand.L'] = Vector((0, 0, 1))
            pose['local'].update(finger_curl('L', 0.05, 0.1))
            pose['local'].update(finger_curl('R', 1.35, 1.0))
            HD.fist_on_handle(P, arm, pose, 'R', sp + Vector((0, 0, 0.065)), Vector((0, 0, 1)), nz((-0.3, -1, 0)), Vector((-0.3, 0.6, -0.6)), radius=0.012)
        seat_pose(B, seat, yaw, upper=upper, look=(0.0, -0.35), lean=math.radians(16), frame=g, t=t, feet_fwd=0.45)
        set_face(meshes, frame=g, brows=0.9, jaw=0.2, smile=0.5)
    c = Vector((desk.x - 0.01, desk.y - 0.03, pz))
    keys = [(24.45, c + Vector((-0.2, 0.1, 0.3)), c + Vector((0.01, 0.0, 0)), 34), (25.4, c + Vector((-0.17, 0.04, 0.36)), c + Vector((0.01, -0.02, 0)), 32),
            (26.2, c + Vector((-0.15, -0.03, 0.4)), c + Vector((0.01, -0.03, 0)), 30), (27.1, c + Vector((-0.17, -0.08, 0.48)), c + Vector((0.01, -0.03, 0)), 28)]
    cam = cam_obj(34); key_camera(cam, keys, roll_fn=lambda t: 0.05 * math.sin(t * 1.5))
    return dict(cam=cam, rob=(arm, meshes, B), props=[stamp, pa, pb])


# ============================================================ I2: split - drunk Robert (left) vs prisoner Robert (right) (27.0 - 30.3)
def scene_I2a():
    S = street_set(night=True)
    curb = S['curb']; h_fn = lambda x, y: curb if x > 4.08 else 0.0
    arm, meshes, P, F = load_robert('flannel'); B = Body(arm, meshes, P)
    bt = beer_bottle()
    path = lambda s: Vector((5.3 + 0.18 * math.sin(s * 9), -6.0 + 3.6 * s, 0))
    st = plan_walk(path, 26.6, 30.8, step_t=0.55, width=0.16, jitter=0.7, wander=0.04, seed=9, h_fn=h_fn, stumble=[(28.2, 0.25), (29.4, -0.22)])
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        hic = math.exp(-((t - 28.9) / 0.06) ** 2)
        def upper(pose, ctx, t=t):
            drunk_arms(P, pose, ctx, t, arm=arm); upper.ctx = ctx
        pose_frame(B, st, t, frame=g, drunk=1.0, upper=upper, look=(0.15 * math.sin(t * 2.2), -0.1 + 0.25 * hic), lean=math.radians(7), sway_seed=3.0)
        place_bottle(bt, upper.ctx, frame=g)
        set_face(meshes, frame=g, smile=0.7, jaw=0.3 + 0.5 * hic, cross=0.35, brows=0.5, up=0.15)
    def R(t): return B.track[max(FIRST, min(LAST, int(round(t * FPS)) + 1))][0]
    keys = [(tk, R(tk) + Vector((-2.0 + 0.1 * (tk - 26.9), 1.3 - 0.25 * (tk - 26.9), 0.4)), R(tk) + Vector((0, 0, 0.2)), 30) for tk in np.arange(26.9, 30.5, 0.3)]
    cam = cam_obj(30); key_camera(cam, keys)
    follow_light('RobFill', lambda t: (R(t) + Vector((-1.6, 1.2, 1.3)), R(t) + Vector((0, 0, 0.3))), 170, 2.0)
    return dict(cam=cam, rob=(arm, meshes, B), props=[bt])


def scene_I2b():
    S = cell_set()
    arm, meshes, P, F = load_robert('prison'); B = Body(arm, meshes, P)
    pos = Vector((-0.1, 0.0, 0)); yaw = math.radians(-60)          # facing the camera's left (toward the other half)
    st = Steps(stand_plants(0.0, pos, yaw, width=0.13))
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        jab = math.sin(t * 9.0)
        def upper(pose, ctx, t=t, jab=jab):
            f = ctx['f']; sd = ctx['side']; hp = ctx['hip']
            # right arm: angry pointing (index out), jabbing; left fist on the hip
            w = hp + f * (0.5 + 0.06 * jab) - sd * 0.12 + Vector((0, 0, 0.5 + 0.03 * jab))
            reach(P, pose, 'R', w, Vector((0, 0, -1)) - sd * 0.5, (f + Vector((0, 0, 0.05))).normalized())
            loc = finger_curl('R', 1.35, 0.9)
            for j in (1, 2, 3): loc[f'index{j}.R'] = (0.0, 0, 0)
            pose['local'].update(loc)
            reach(P, pose, 'L', hp + sd * 0.27 + f * 0.02 + Vector((0, 0, 0.08)), sd * 1.0 + Vector((0, 0, -0.2)) - f * 0.6, (-sd * 0.4 + Vector((0, 0, -0.9))).normalized())
            pose['local'].update(finger_curl('L', 1.3, 0.8))
        pose_frame(B, st, t, frame=g, upper=upper, look=(0.0, 0.05 + 0.03 * jab), lean=math.radians(8), pelvis_extra=fwd_of(yaw) * 0.015 * jab)
        set_face(meshes, frame=g, sad=0.0, brows=0.0, jaw=0.35 + 0.25 * max(0, jab), smile=0.0)
        for o in meshes:                                           # angry: brows pulled down = 'sad' reversed would be odd; use jaw + no smile
            pass
    c = pos + Vector((0, 0, 1.25))
    keys = [(26.9, c + Vector((-0.4, -2.3, 0.3)), c + Vector((-0.2, 0, 0)), 30), (28.6, c + Vector((-0.75, -2.1, 0.25)), c + Vector((-0.2, 0, 0)), 30),
            (30.4, c + Vector((-1.1, -1.85, 0.2)), c + Vector((-0.2, 0, 0)), 30)]
    cam = cam_obj(30); key_camera(cam, keys)
    return dict(cam=cam, rob=(arm, meshes, B))


# ============================================================ J: empty pockets + moth (30.3 - 32.8)
def scene_J():
    S = cell_set()
    arm, meshes, P, F = load_robert('prison'); B = Body(arm, meshes, P)
    pos = Vector((0.0, 0.1, 0)); yaw = 0.0
    st = Steps(stand_plants(0.0, pos, yaw, width=0.13))
    pk = [pocket_lining('PocketL'), pocket_lining('PocketR')]
    mb, wings = moth(); mb.rotation_mode = 'XYZ'
    T_PULL = 30.75; T_MOTH = 31.25
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        pull = ss_(T_PULL - 0.25, T_PULL + 0.12, t)
        shrug = ss_(31.6, 31.9, t)
        bpy.context.view_layer.update()
        hips_m = arm.matrix_world @ arm.pose.bones['hips'].matrix
        def upper(pose, ctx, pull=pull, shrug=shrug):
            hp = ctx['hip']; f = ctx['f']; sd = ctx['side']
            for s_, sx in (('L', 1), ('R', -1)):
                top = hp + sd * sx * 0.21 + f * 0.11 + Vector((0, 0, -0.06))
                tipp = top + Vector((0, 0, -0.14)) + f * 0.06 + sd * sx * 0.02
                w = (top + f * 0.03 + Vector((0, 0, 0.03))).lerp(tipp + f * 0.02 + Vector((0, 0, 0.02)), pull)
                if shrug > 0.01:                                  # palms up shrug
                    w = w.lerp(hp + sd * sx * 0.38 + f * 0.25 + Vector((0, 0, 0.12)), shrug)
                reach(P, pose, s_, w, sd * sx * 1.0 + Vector((0, 0, -0.6)), (f * 0.5 + Vector((0, 0, -0.85)) + sd * sx * 0.1).normalized() if shrug < 0.5 else (f + sd * sx * 0.4).normalized())
                if shrug > 0.5: pose['wup'][f'hand.{s_}'] = Vector((0, 0, -1))
                pose['local'].update(finger_curl(s_, 0.9 * pull * (1 - shrug), 1.0 * pull * (1 - shrug)))
            upper.ctx = ctx
        pose_frame(B, st, t, frame=g, upper=upper, look=(0.0, -0.35 * (1 - shrug) + 0.05), lean=math.radians(10) * (1 - shrug))
        set_face(meshes, frame=g, sad=0.4 + 0.6 * shrug, brows=0.6, jaw=0.2 + 0.3 * shrug)
        ctx = upper.ctx; hp = ctx['hip']; f = ctx['f']; sd = ctx['side']
        for k_, (o, sx) in enumerate(((pk[0], 1), (pk[1], -1))):
            o.rotation_mode = 'QUATERNION'
            o.location = hp + sd * sx * 0.21 + f * 0.11 + Vector((0, 0, -0.06))
            o.rotation_quaternion = Quaternion((0, 0, 1), ctx['yaw']) @ Quaternion((1, 0, 0), 0.35 * pull)
            o.scale = (max(1e-3, 1.8 * pull),) * 3; o.hide_render = pull < 0.02
            for p_ in ('location', 'rotation_quaternion', 'scale', 'hide_render'): o.keyframe_insert(p_, frame=g)
        # moth: crawls out of the right pocket and flutters up past his face
        u = t - T_MOTH
        start = pk[1].location + Vector((0, 0, -0.08)) + fwd_of(yaw) * 0.02
        if u < 0: mpos = start; mb.hide_render = True
        else:
            mb.hide_render = False
            mpos = start + Vector((0.25 * math.sin(u * 3.2) - 0.1 * u, 0.5 * u * 0 - 0.35 * u, 0.55 * u + 0.05 * math.sin(u * 17)))
        mb.location = mpos; mb.rotation_euler = (0.3, 0, 0.6 * math.sin(u * 2)); mb.scale = (2.2, 2.2, 2.2)
        for p_ in ('location', 'rotation_euler', 'scale', 'hide_render'): mb.keyframe_insert(p_, frame=g)
        for w_, sx in ((wings[0], 1), (wings[1], -1)):
            w_.rotation_euler = (0, sx * (0.9 * math.sin(t * 55) if u > 0 else 0.4), 0); w_.keyframe_insert('rotation_euler', frame=g)
    c = pos + Vector((0, 0, 0.92))
    keys = [(30.25, c + Vector((0.6, -2.1, 0.6)), c + Vector((0, 0, 0.3)), 26), (30.9, c + Vector((0.3, -1.4, 0.1)), c + Vector((0, 0, -0.05)), 36),
            (31.5, c + Vector((0.2, -1.25, 0.15)), c + Vector((0, 0, 0.0)), 40), (32.3, c + Vector((0.15, -1.4, 0.5)), c + Vector((0, 0, 0.35)), 30),
            (32.9, c + Vector((0.1, -1.5, 0.65)), c + Vector((0, 0, 0.5)), 28)]
    cam = cam_obj(30); key_camera(cam, keys, roll_fn=lambda t: 0.04 * math.sin(t * 2.0))
    return dict(cam=cam, rob=(arm, meshes, B), props=pk + [mb])


# ============================================================ K: slides the lawsuit under the bars toward the state emblem (32.8 - 35.75)
def scene_K():
    S = cell_set()
    arm, meshes, P, F = load_robert('prison'); B = Body(arm, meshes, P)
    fn0 = tex_path('lawsuit_8.jpg'); TX.lawsuit(fn0, written=1.0, stamped=True)
    paper = paper_sheet('LawsuitK', fn0); paper.rotation_mode = 'XYZ'
    seat = Vector((0.35, -1.0, 0.42)); yaw = 0.0                         # squatting just behind the bars, facing the corridor (-Y)
    P0 = Vector((0.35, -1.25, 0.0008)); P1 = Vector((0.4, -2.75, 0.0008))
    T_PUSH0, T_PUSH1 = 33.05, 33.75
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        u = ss_(T_PUSH0, T_PUSH1, t); slide = ss_(T_PUSH0 + 0.25, 34.6, t)
        pp = P0.lerp(Vector((0.36, -1.5, 0.0008)), u).lerp(P1, slide)
        paper.location = pp; paper.rotation_euler = (0, 0, 0.15 * slide); paper.keyframe_insert('location', frame=g); paper.keyframe_insert('rotation_euler', frame=g)
        hand_on = 1 - ss_(T_PUSH1 - 0.05, T_PUSH1 + 0.2, t)
        def upper(pose, ctx, pp=pp, hand_on=hand_on, t=t):
            hp = ctx['hip']; f = ctx['f']; sd = ctx['side']
            w = pp + Vector((0.0, 0.08, 0.035)); w.y = max(w.y, -1.36)
            rest = hp + f * 0.25 - sd * 0.18 + Vector((0, 0, -0.1))
            reach(P, pose, 'R', rest.lerp(w, hand_on), -sd * 0.6 + Vector((0, 0, 0.5)), nz((0, -1, -0.25))); pose['wup']['hand.R'] = Vector((0, 0, 1))
            pose['local'].update(finger_curl('R', 0.1, 0.1))
            reach(P, pose, 'L', hp + f * 0.3 + sd * 0.2 + Vector((0, 0, 0.0)), sd * 0.8 + Vector((0, 0, -0.4)), nz((0, -1, -0.3)))
            pose['local'].update(finger_curl('L', 0.4, 0.3))
        seat_pose(B, seat, yaw, upper=upper, look=(0.0, -0.45 + 0.2 * slide), lean=math.radians(28), frame=g, t=t, feet_fwd=0.12, hips_up=0.0, knee_out=0.35)
        set_face(meshes, frame=g, smile=0.6 + 0.4 * slide, brows=0.8)
    keys = [(32.7, Vector((0.95, -2.35, 1.05)), Vector((0.35, -1.0, 0.55)), 24), (33.4, Vector((0.85, -1.95, 0.22)), P0.lerp(P1, 0.1) + Vector((0, 0, 0.05)), 28),
            (34.2, Vector((0.9, -2.15, 0.16)), P0.lerp(P1, 0.6), 28), (35.0, Vector((0.75, -2.05, 0.4)), Vector((0.4, -3.4, 0.9)), 26),
            (35.85, Vector((0.6, -1.85, 0.7)), Vector((0.4, -3.64, 1.45)), 26)]
    cam = cam_obj(28); key_camera(cam, keys)
    return dict(cam=cam, rob=(arm, meshes, B), props=[paper])


# ============================================================ L: the judge reads it, raises an eyebrow, nods (35.75 - 38.05)
def judge_paper_pose(P, arm, pose, Nj, c, f_, up_):
    """both hands grip the sheet's lower side edges: fist closed around the edge, thumb on the front"""
    side = f_.cross(up_).normalized()
    for s_, sx in (('L', 1), ('R', -1)):
        edge = c - side * sx * 0.1 - up_ * 0.04
        gp = edge - side * sx * 0.012
        pose['local'].update(rpm_fingers(s_, 1.05, 0.9, c1=0.9))
        HD.fist_on_handle(P, arm, pose, s_, gp, up_, -f_ - side * sx * 0.3, Vector((sx * 0.6, 0.3, -0.8)), N=Nj, radius=0.006)


def scene_L():
    S = courtroom_set()
    J = judge_rig(S); arm, meshes, P, B = J; Nj = B.N
    fn0 = tex_path('lawsuit_8.jpg'); TX.lawsuit(fn0, written=1.0, stamped=True)
    paper = paper_sheet('LawsuitL', fn0); paper.rotation_mode = 'QUATERNION'
    seat = S['judge_seat']
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        brow = ss_(36.4, 36.7, t); nod = ss_(37.0, 37.2, t) * math.sin((t - 37.0) * 7) * 0.12 * (1 - ss_(37.9, 38.1, t))
        c = seat + Vector((0, -0.4, 0.5)); f_ = Vector((0, 1, -0.45)).normalized(); up_ = Vector((0, 0.45, 1)).normalized()
        c += Vector((0, 0, 0.01 * math.sin(t * 2)))
        def right(pose, c=c):
            judge_paper_pose(P, arm, pose, Nj, c, f_, up_)
        judge_frame(S, J, g, t, right=right, left=lambda pose: None, look=(0.0, 0.22 + nod - 0.12 * brow),
                    face={'browOuterUpLeft': 1.0 * brow, 'browInnerUp': 0.3 * brow, 'eyeSquintRight': 0.5 * brow, 'mouthPressLeft': 0.4, 'mouthPucker': 0.3 * brow})
        # sheet faces the judge (text toward him), tilted back
        q = Vector((0, 0, 1)).rotation_difference(-f_)
        q = Quaternion(-f_, math.pi) @ q
        paper.location = c; paper.rotation_quaternion = q
        paper.keyframe_insert('location', frame=g); paper.keyframe_insert('rotation_quaternion', frame=g)
    hd = seat + Vector((0, 0, 0.7))
    keys = [(35.65, hd + Vector((0.9, -2.2, 0.15)), hd + Vector((0, 0, -0.2)), 30), (36.5, hd + Vector((0.5, -1.35, 0.15)), hd + Vector((0, 0, -0.08)), 34),
            (37.3, hd + Vector((0.32, -0.95, 0.16)), hd + Vector((0, 0, 0.02)), 40), (38.15, hd + Vector((0.24, -0.78, 0.17)), hd + Vector((0, 0, 0.04)), 44)]
    cam = cam_obj(30); key_camera(cam, keys)
    return dict(cam=cam, judge=J, props=[paper])


# ============================================================ M1: crumple + toss over the shoulder (38.05 - 39.4)
def scene_M1():
    S = courtroom_set()
    J = judge_rig(S); arm, meshes, P, B = J; Nj = B.N
    fn0 = tex_path('lawsuit_8.jpg'); TX.lawsuit(fn0, written=1.0, stamped=True)
    paper = paper_sheet('LawsuitM', fn0); paper.rotation_mode = 'QUATERNION'
    ball = crumpled_paper(); ball.rotation_mode = 'XYZ'
    can = S['can']; can_top = Vector(can.location) + Vector((0, 0, 0.42))
    seat = S['judge_seat']
    T_CR0, T_CR1, T_THROW = 38.1, 38.45, 38.62
    c0 = seat + Vector((0, -0.36, 0.56)); f_ = Vector((0, 1, -0.45)).normalized(); up_ = Vector((0, 0.45, 1)).normalized()
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        cr = ss_(T_CR0, T_CR1, t)
        throw = ss_(T_THROW - 0.12, T_THROW + 0.1, t)
        c = c0 + Vector((0, 0.05, -0.05)) * cr
        def right(pose, c=c, cr=cr, throw=throw, t=t):
            if cr < 0.5:
                judge_paper_pose(P, arm, pose, Nj, c, f_, up_)
                if cr > 0: 
                    for s_, sx in (('L', 1), ('R', -1)):
                        pass
            else:
                # both hands squeeze the ball together, then the right hand flicks it back over the right shoulder
                for s_, sx in (('L', 1), ('R', -1)):
                    w = c + Vector((-sx * 0.045, 0, 0))
                    if s_ == 'R' and throw > 0:
                        sh = P.bone_world_head(Nj('upper_arm.R'))
                        w = w.lerp(sh + Vector((-0.16, 0.04, 0.38)), throw)
                    if s_ == 'L': w = w.lerp(c + Vector((0.25, 0.05, -0.25)), throw)
                    reach(P, pose, s_, w, Vector((sx * 0.6, 0.3, -0.8)), Vector((-sx * 0.8, 0.4, 0.2)).normalized() if throw < 0.5 else Vector((0, 0.3, 1)).normalized(),
                          names=(Nj(f'upper_arm.{s_}'), Nj(f'forearm.{s_}'), Nj(f'hand.{s_}')))
                    pose['local'].update(rpm_fingers(s_, 1.0 * (1 - throw * (s_ == 'R')), 0.8))
        judge_frame(S, J, g, t, right=right, left=lambda pose: None, look=(0.0, 0.2 - 0.25 * throw),
                    face={'browDownLeft': 0.6, 'browDownRight': 0.6, 'mouthFrownLeft': 0.4, 'mouthFrownRight': 0.4})
        bpy.context.view_layer.update()
        q = Quaternion(-f_, math.pi) @ Vector((0, 0, 1)).rotation_difference(-f_)
        if cr < 0.5:
            paper.location = c; paper.rotation_quaternion = q; paper.scale = (1 - 0.8 * cr, 1 - 0.5 * cr, 1); paper.hide_render = False
            ball.location = c; ball.scale = (0.2 + 0.8 * cr,) * 3; ball.hide_render = cr < 0.05
        else:
            paper.hide_render = True
            if t < T_THROW + 0.05:
                hr = HD.hand_frame(arm, 'R', Nj)['c']; ball.location = hr if throw > 0.2 else c
            else:
                u = (t - T_THROW - 0.05) / 0.5
                a_ = HD.hand_frame(arm, 'R', Nj)['c'] if u <= 0 else None
                st_ = seat + Vector((-0.25, 0.1, 1.15))
                p_ = st_.lerp(can_top, min(1.0, u)) + Vector((0, 0, 0.9 * math.sin(math.pi * min(1.0, u))))
                if u >= 1.0: p_ = can_top - Vector((0, 0, 0.12))
                ball.location = p_
            ball.scale = (1, 1, 1); ball.hide_render = False
            ball.rotation_euler = (t * 9, t * 7, 0)
        paper.keyframe_insert('location', frame=g); paper.keyframe_insert('rotation_quaternion', frame=g); paper.keyframe_insert('scale', frame=g); paper.keyframe_insert('hide_render', frame=g)
        for p_ in ('location', 'scale', 'hide_render', 'rotation_euler'): ball.keyframe_insert(p_, frame=g)
    hd = seat + Vector((0, 0, 0.7))
    keys = [(38.0, hd + Vector((0.8, -1.4, 0.1)), hd + Vector((0, 0, -0.1)), 30), (38.6, hd + Vector((1.0, -1.6, 0.3)), hd + Vector((-0.35, 0.2, 0.0)), 26),
            (39.5, hd + Vector((1.2, -1.8, 0.4)), hd + Vector((-0.5, 0.3, -0.05)), 24)]
    cam = cam_obj(28); key_camera(cam, keys)
    return dict(cam=cam, judge=J, props=[paper, ball])


# ============================================================ M2: back in the cell, his face drops (39.4 - 41.3)
def scene_M2():
    S = cell_set()
    arm, meshes, P, F = load_robert('prison'); B = Body(arm, meshes, P)
    pos = Vector((0.315, -1.2, 0)); yaw = 0.0
    st = Steps(stand_plants(0.0, pos, yaw, width=0.13))
    bars = [o for o in bpy.data.objects if o.name.startswith('Bar') and o.type == 'MESH' and 'Top' not in o.name and 'Bottom' not in o.name and 'Mid' not in o.name and 'Post' not in o.name]
    def bar_near(x): return min(bars, key=lambda o: abs(o.matrix_world.translation.x - x)).matrix_world.translation.x
    xl, xr = bar_near(pos.x + 0.24), bar_near(pos.x - 0.24)
    for g in range(FIRST, LAST + 1):
        t = T(g); sc.frame_set(g)
        drop_ = ss_(39.55, 39.9, t)
        def upper(pose, ctx):
            for s_, sx, bx in (('L', 1, xl), ('R', -1, xr)):
                gp = Vector((bx, -1.5, 1.38 - 0.06 * drop_))
                pose['local'].update(finger_curl(s_, 0.85, 0.35))
                HD.fist_on_handle(P, arm, pose, s_, gp, Vector((0, 0, 1)), Vector((-sx * 0.3, -1, 0)), Vector((sx * 0.8, 0.3, -0.6)), radius=0.02)
        pose_frame(B, st, t, frame=g, upper=upper, look=(0.0, -0.05 - 0.15 * drop_), lean=math.radians(4) + math.radians(6) * drop_, pelvis_extra=Vector((0, 0, -0.03 * drop_)))
        set_face(meshes, frame=g, smile=0.6 * (1 - drop_), brows=0.7 * (1 - drop_), sad=drop_, jaw=0.15 + 0.45 * drop_)
    c = pos + Vector((0, 0, 1.6))
    keys = [(39.3, c + Vector((0.3, -1.6, 0.05)), c + Vector((0, 0, -0.08)), 32), (40.2, c + Vector((0.06, -1.05, 0.0)), c + Vector((0, 0, -0.06)), 38),
            (41.4, c + Vector((0.0, -0.8, -0.02)), c + Vector((0, 0, -0.05)), 42)]
    cam = cam_obj(32); key_camera(cam, keys)
    return dict(cam=cam, rob=(arm, meshes, B))


SCENES = {'A': scene_A, 'B': scene_B, 'C': scene_C, 'D': scene_D, 'E1': scene_E1, 'E2': scene_E2, 'F': scene_F, 'GH': scene_GH,
          'I1': scene_I1, 'I2a': scene_I2a, 'I2b': scene_I2b, 'J': scene_J, 'K': scene_K, 'L': scene_L, 'M1': scene_M1, 'M2': scene_M2}
info = SCENES[SCENE]()
if os.environ.get('DBGX'):
    from mathutils.bvhtree import BVHTree
    import reeser_qc as RQ
    g = int(os.environ['DBGX']); sc.frame_set(g); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    tgt = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(tuple(os.environ['DBGT'].split(',')))]
    rob = info.get('rob') or info.get('judge') or info.get('guard')
    for o in rob[1]:
        if o.type != 'MESH': continue
        V, F_ = RQ.world_mesh(o, dg)
        for t_ in tgt:
            Vt, Ft = RQ.world_mesh(t_, dg); bt = BVHTree.FromPolygons(Vt, Ft)
            ins = []
            for i, v in enumerate(V):
                h = bt.ray_cast(v, Vector((0, 0, 1)), 5.0); hits = 0; p_ = v
                # inside test: count hits upward
                n_ = 0; o_ = v.copy()
                for _ in range(10):
                    h = bt.ray_cast(o_, Vector((0.0123, 0.0234, 1)).normalized(), 5.0)
                    if h[0] is None: break
                    n_ += 1; o_ = h[0] + Vector((0.0123, 0.0234, 1)).normalized() * 1e-4
                if n_ % 2 == 1: ins.append(i)
            if ins:
                from collections import Counter
                cnt = Counter()
                for i in ins:
                    gs = sorted(o.data.vertices[i].groups, key=lambda x: -x.weight)
                    if gs: cnt[o.vertex_groups[gs[0].group].name] += 1
                print('DBGX', o.name, t_.name, len(ins), cnt.most_common(6))
    sys.exit(0)
if os.environ.get('DBG'):
    for k_ in ('rob', 'guard'):
        if k_ in info:
            tr = info[k_][2].track; ks = sorted(k for k in tr if k > 0)
            print('TRACK', k_, [(k, tuple(round(x, 2) for x in tr[k][0])) for k in ks[::10]])
            print('MESH', k_, [(o.name, o.hide_render, tuple(round(x,2) for x in o.matrix_world.translation)) for o in info[k_][1]][:3])
    sys.exit(0)
sc.frame_start, sc.frame_end = FIRST, LAST
if os.environ.get('QC'):
    import sued_qc as Q
    Q.run(info, SCENE, FIRST, LAST, OUT, int(os.environ.get('QC_STEP', '1')))
    sys.exit(0)
if os.environ.get('CAMOVR'):
    v_ = [float(x) for x in os.environ['CAMOVR'].split(',')]
    c_ = info['cam']; c_.animation_data_clear(); c_.data.animation_data_clear(); aim(c_, Vector(v_[:3]), Vector(v_[3:6])); c_.data.lens = v_[6]
render_setup(RES, SPP)
ONLY = [int(x) for x in os.environ['ONLY'].split(',')] if os.environ.get('ONLY') else None
STEP = int(os.environ.get('STEP', '1'))
import time
for g in range(FIRST, LAST + 1, STEP):
    if ONLY and g not in ONLY: continue
    fn = os.path.join(OUT, f'g{g:04d}.jpg')
    if os.path.exists(fn): continue
    sc.frame_set(g); sc.render.filepath = fn
    t0 = time.time(); bpy.ops.render.render(write_still=True); print('FRAME', g, round(time.time() - t0, 1), flush=True)
print('DONE', SCENE)
