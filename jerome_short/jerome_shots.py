"""Shots of the Jerome Short (global frame numbers, 24 fps). build(shot) returns the scene; sound events go to
build/jerome/events_<shot>.json and overlay screen positions to build/jerome/track_<shot>.json.
Fast, high-energy cameras: a new move every 12-30 frames, direction changes, speed ramps (slow-motion
windows in RAMPS: the camera keys bunch up and the sea slows down)."""
import os, sys, math, random, json
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, 'shorts_common')); sys.path.insert(0, os.path.join(REPO, 'adar_short'))
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
import kit, lib
from kit import fwd, left, smooth
from lib import mat, box, cyl, sphere
import jerome_sets as js, jerome_chars as jc
import poses as ap
from jerome_timing import *
V = Vector
EVENTS = {}; TRACK = {}
NO_BLUR = {k: (a - 1, b + 1) for k, (a, b, fac) in RAMPS.items()}      # slow-motion windows: no motion blur (it smears the slowed ocean)
def ev(kind, frame): EVENTS.setdefault(kind, []).append(int(frame))

def base_scene(f0, f1, shutter=0.5):
    s = kit.setup_render(True, shutter=shutter)
    s.frame_start, s.frame_end = f0, f1
    s.cycles.transparent_max_bounces = 8; s.cycles.diffuse_bounces = 1; s.cycles.max_bounces = 3
    s.cycles.caustics_reflective = False; s.cycles.caustics_refractive = False
    s.render.use_simplify = True
    try: s.cycles.texture_limit_render = '1024'
    except Exception: pass
    s.cycles.adaptive_threshold = 0.05
    return s

def shot_camera(lens=28):
    c = lib.camera('Cam', lens); c.data.clip_end = 3000; c.data.clip_start = 0.02
    bpy.context.scene.camera = c
    return c

def cam(c, f0, f1, keys):
    kit.cam_keys(c, f0, f1, [(k[0], V(k[1]), V(k[2]), k[4] if len(k) > 4 else 0, k[3] if len(k) > 3 else 28) for k in keys], seed=f0)

def track(name, f0, f1, fn):
    s = bpy.context.scene; c = s.camera; d = TRACK.setdefault(name, {})
    for f in range(f0, f1 + 1):
        s.frame_set(f); p = world_to_camera_view(s, c, fn(f))
        d[str(f)] = [round(p.x, 4), round(1 - p.y, 4), round(p.z, 3)]

def bvh_of(objs):
    dg = bpy.context.evaluated_depsgraph_get(); Vv = []; P = []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); b = len(Vv)
        Vv += [o.matrix_world @ v.co for v in me.vertices]; P += [[b + i for i in p.vertices] for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(Vv, P)

def expr(a, f, **vals): a.shape(f, **vals)

# ---------------------------------------------------------------- Jerome seated (any surface)
JEROME_YAW = math.radians(200)            # facing the sea, a little to the left

def seated_jerome(seat_pt, yaw, surf, f0, f1, cover=None, width=0.3, reach=0.38, look=None, hands=None, step=2,
                  slide=None, name='jerome'):
    """Jerome sitting at seat_pt (on the surface objects `surf`), posed every `step` frames; look(f) -> dir.
    Dropped so his body rests on the surface; a blanket over his lap (slide=(fa, fb, reach_b): the blanket
    slides back from `reach` to reach_b between fa and fb)."""
    j = jc.make_jerome(name)
    for f in range(f0, f1 + 1, step):
        jc.sit_pose(j, seat_pt, yaw, look=look(f) if look else None, hands=(lambda a, f=f: hands(a, f)) if hands else None)
        j.commit(f)
    j.finalize()
    off = jc.seat_offset(j, bvh_of(surf), f0)
    j.root.location.z -= off - 0.001
    bpy.context.scene.frame_set(f0); bpy.context.view_layer.update()
    j.sync(f0); hp = j.root.matrix_world @ j.P('hips')
    j.blanket = None                                  # review: no cloth on the legs; Jerome is framed from the waist up
    return j
    cv = cover or surf
    bl = jc.drape_blanket(j, name + '_blanket', V((hp.x, hp.y, 0)), yaw, -width, width, -0.04, reach, cv, f0)
    if slide:
        fa, fb, rb = slide
        b2 = jc.drape_blanket(j, name + '_blanket_b', V((hp.x, hp.y, 0)), yaw, -width - 0.02, width - 0.04, -0.04, rb, cv, f0)
        bl.shape_key_add(name='Basis'); kb = bl.shape_key_add(name='slid')
        for i, v in enumerate(b2.data.vertices): kb.data[i].co = v.co
        bpy.data.objects.remove(b2)
        kb.value = 0.0; kb.keyframe_insert('value', frame=fa)
        kb.value = 1.0; kb.keyframe_insert('value', frame=fb)
    j.blanket = bl
    return j

def wu(j, f, dirn, d, side=0.0, h=0.56, tgt_h=0.63):
    """Waist-up framing of Jerome: camera at distance d in direction dirn (world, horizontal) from his chest,
    at chest height, aimed just below his chin; the lens is chosen so the bottom of the frame stays above his hips."""
    j.sync(f); hp = j.root.matrix_world @ j.P('hips')
    dirn = V((dirn.x, dirn.y, 0)).normalized()
    eye = hp + dirn * d + V((0, 0, h)); tgt = hp + V((0, 0, tgt_h))
    lens = max(24.0, 31.6 * (eye - tgt).length * 0.98)
    return eye, tgt, lens

def stumps(j, f):
    """World centre between the two bandaged stumps at frame f."""
    bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
    cs = []
    for o in j.bandages:
        if 'bandage' in o.name:
            bb = [o.matrix_world @ V(c) for c in o.bound_box]; cs.append(sum(bb, V()) / 8)
    return sum(cs, V()) / len(cs)

def jerome_head(j, up=0.0):
    def fn(f):
        j.sync(f); return j.root.matrix_world @ j.P('head') + V((0, 0, 0.1 + up))
    return fn

# ---------------------------------------------------------------- A: the man on the beach
def beach(f0, f1, ramp=None, fog=0.035):
    rr = [ramp] if ramp else []
    B = js.beach_set(f0, f1, ramps=rr, fog=fog)
    for k in range(0, f1 - f0 + 1, 40): ev('waves', f0 + k)
    for k in (8, 50): ev('gull', f0 + k)
    return B

def build_A():
    f0, f1 = SHOTS['A']
    s = base_scene(f0, f1)
    B = beach(f0, f1, RAMPS['A'])
    j = seated_jerome(B['seat'] + V((0, -0.05, 0)), JEROME_YAW, [B['rock']], f0, f1, step=8,
                      look=lambda f: fwd(JEROME_YAW) + V((0, 0, -0.08)))
    J = j.root.matrix_world @ j.P('hips'); F = fwd(JEROME_YAW); L = left(JEROME_YAW)
    c = shot_camera(24)
    e3, t3, l3 = wu(j, 60, F * 0.9 - L * 0.45, 1.25)
    d4 = (F * 0.95 - L * 0.3); d4 = V((d4.x, d4.y, 0)).normalized()
    e5 = J + (F * 0.75 + L * 0.65).normalized() * 2.0 + V((0, 0, 0.55))
    cam(c, f0, f1, [
        (f0, J - F * 6.2 - L * 1.4 + V((0, 0, 0.35)), J + V((0, 0, 0.75)), 24),     # skimming low over the pebbles, behind him
        (f0 + 22, J - F * 2.6 - L * 0.5 + V((0, 0, 0.95)), J + V((0, 0, 0.85)), 30),   # right behind him
        (f0 + 42, *wu(j, f0 + 42, -L * 1.0 - F * 0.15, 1.5)),                         # rises and arcs round him, waist up
        (60, e3, t3, l3),                                                            # snaps to the reveal...
        (66, J + d4 * 1.25 + V((0, 0, 0.45)), J + V((0, 0, 0.12)), 32),               # "both of his legs": tilts down to his waist (slow motion)
        (80, J + d4 * 1.05 + V((0, 0, 0.32)), J + V((0, 0, -0.02)), 32),              # "cut off": nothing below the waist
        (f1, e5, J + V((0, 0, 0.3)), 30)])                                           # fast again, pulling back round him
    ev('impact', T_REVEAL)
    return s

# ---------------------------------------------------------------- B1: aerial over the village
VILLAGE = V((400, 0, 0))

def build_B1():
    f0, f1 = SHOTS['B1']
    s = base_scene(f0, f1)
    w, sun = js.dawn_sky(strength=0.7, grey=0.45)
    js.village(VILLAGE)
    sea = js.ocean(f0, f1, y0=VILLAGE.y + 12, name='vsea'); sea.location.x += VILLAGE.x
    js.fog_box(VILLAGE + V((0, 0, 20)), (400, 400, 60), density=0.006)
    js.grade(0.1)
    o = VILLAGE; sp = js.village.spire
    c = shot_camera(24)
    cam(c, f0, f1, [
        (f0, o + V((-42, 62, 30)), o + V((0, -18, 6)), 22),           # in fast from over the sea
        (f0 + 22, o + V((-30, 24, 24)), o + V((-4, -24, 8)), 24),
        (f0 + 46, sp + V((10, 22, 5)), sp + V((0, 0, -4)), 26),          # swoops past the church spire
        (f0 + 68, sp + V((24, 4, -1)), sp + V((0, 0, -7)), 26),
        (f1, o + V((40, -6, 30)), o + V((0, -26, 4)), 24)])              # banks away over the roofs
    for k in (0, 40, 80): ev('waves', f0 + k)
    ev('gull', f0 + 10); ev('gull', f0 + 55)
    return s

# ---------------------------------------------------------------- B2: the boy
def build_B2():
    f0, f1 = SHOTS['B2']
    s = base_scene(f0, f1)
    B = beach(f0, f1, RAMPS['B2'])
    j = seated_jerome(B['seat'] + V((0, -0.05, 0)), JEROME_YAW, [B['rock']], f0, f1, step=12,
                      look=lambda f: fwd(JEROME_YAW) + V((0, 0, -0.08)))
    J = j.root.matrix_world @ j.P('hips')
    k = jc.make_kid('kid')
    yaw = math.radians(90)                                    # running along the beach toward +x
    start = V((-5.6, -2.8, 0))
    st_ = jc.stick('stick', 0.8)
    sw_hand = []
    def upper(a, f, yaw_, sw):
        if f < T_SPOT + 2:
            ap.run_upper(a, f, yaw_, sw)
            a.curl('R', 0.92, thumb=0.75)
        else:
            u = smooth((f - T_SPOT - 2) / 8.0)
            Fw, Lt = fwd(yaw_), left(yaw_)
            kit.arms_hang(a, yaw_, swingL=0.05, swingR=0.25 * (1 - u), curl=0.4)
            a.curl('R', 0.92, thumb=0.75)
    steps = []
    to_j = lambda f: ((J + V((0, 0, 0.4))) - (k.root.matrix_world @ k.P('head'))).normalized()
    ap.run(k, start, yaw, f0 - 6, f1, 3.6, step=8, stance=4, sound=steps, upper=upper,
           look=lambda f: (fwd(yaw) + V((0, 0, -0.05))) if f < T_SPOT - 4 else V((0.55, 0.8, -0.05)).normalized(),
           decel_from=T_SPOT - 10, decel_len=14, ground=js.ground_z)
    for f in range(f0, f1 + 1, 2):
        sh = smooth((f - T_SPOT) / 6.0)
        expr(k, f, jawOpen=0.75 * sh, mouthOpen=0.4 * sh, eyeWideLeft=0.8 * sh, eyeWideRight=0.8 * sh, browInnerUp=0.9 * sh, mouthSmile=0.3 * (1 - sh))
    k.finalize()
    for f in steps: ev('run_step', f)
    js.clear_pebbles([(start.x + 0.35 * i, start.y) for i in range(16)], r=0.3)
    # once he has stopped, his boots rest exactly on the sand
    s.frame_set(T_SPOT + 20); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in k.meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); pts += [o.matrix_world @ v.co for v in me.vertices]; oe.to_mesh_clear()
    lowz = min(p.z for p in pts); gap = min(p.z - js.ground_z(p.x, p.y) for p in pts if p.z < lowz + 0.06) - 0.002
    k.root.location.z = 0.0; k.root.keyframe_insert('location', index=2, frame=T_SPOT - 2)
    k.root.location.z = -gap - 0.003; k.root.keyframe_insert('location', index=2, frame=T_SPOT + 6)
    s.frame_set(f0); bpy.context.view_layer.update(); k.sync(f0)
    kit.place_in_hand(k, 'R', st_, grip_axis_local=V((0, 0, 1)), aim_local=V((0, -1, 0)), palm_off=0.02, along=0.0)
    s.frame_set(f0)
    def K(f):
        k.sync(f); return k.root.matrix_world @ k.P('head')
    c = shot_camera(26)
    kp = K(T_SPOT + 4)
    dj = V(((J - kp).x, (J - kp).y, 0)).normalized(); rt = V((dj.y, -dj.x, 0))
    if rt.x < 0: rt = -rt                                   # the side away from the cliff (+x)
    cam(c, f0, f1, [
        (f0, K(f0) + V((1.6, -2.0, -0.2)), K(f0) + V((0, 0, -0.35)), 26),      # tracking alongside, fast
        (f0 + 14, K(f0 + 14) + V((1.2, -1.5, -0.15)), K(f0 + 14) + V((0.4, 0, -0.3)), 28),
        (209, kp + dj * 1.0 + rt * 0.35 + V((0, 0, 0.0)), kp + V((0, 0, -0.04)), 34),    # snaps onto his shocked face (slow-mo)
        (230, kp + dj * 0.9 + rt * 0.2 + V((0, 0, 0.02)), kp + V((0, 0, -0.03)), 36),
        (238, kp + rt * 1.15 + V((0, 0, 0.3)), (kp + J) / 2 + V((0, 0, 0.2)), 34),    # wide round his side, never through him
        (246, kp - dj * 0.55 + rt * 0.35 + V((0, 0, 0.2)), J + V((0, 0, 0.75)), 40),    # swings round over his right shoulder
        (f1, kp - dj * 0.2 + rt * 0.3 + V((0, 0, 0.2)) + dj * 1.6, J + V((0, 0, 0.72)), 50)])   # pushing toward Jerome
    track('kid', f0, f1, lambda f: K(f) + V((0, 0, 0.2)))
    return s

# ---------------------------------------------------------------- C, D: the stumps, the bandage
def build_C():
    f0, f1 = SHOTS['C']
    s = base_scene(f0, f1)
    B = beach(f0, f1)
    j = seated_jerome(B['seat'] + V((0, -0.05, 0)), JEROME_YAW, [B['rock']], f0, f1, step=12,
                      look=lambda f: fwd(JEROME_YAW) + V((0, 0, -0.12)))
    F = fwd(JEROME_YAW); L = left(JEROME_YAW)
    c = shot_camera(35)
    J = j.root.matrix_world @ j.P('hips')
    def k_(f, dirn, d):
        e, t, _ = wu(j, f, dirn, d); return (f, e, t, 56)
    def low(f, dirn, d, h, lens):
        dn = V((dirn.x, dirn.y, 0)).normalized(); return (f, J + dn * d + V((0, 0, h)), J + V((0, 0, -0.02)), lens)
    cam(c, f0, f1, [k_(f0, F + L * 0.6, 1.6),
                    low(290, F + L * 0.45, 1.5, 0.42, 34),          # "his legs had been cut off": tilts down to his waist
                    low(318, F + L * 0.3, 1.25, 0.3, 34),           # holds on the empty space below the waist
                    k_(f1, F + L * 0.15, 1.0)])                     # rises back to his face
    return s

def build_D():
    f0, f1 = SHOTS['D']
    s = base_scene(f0, f1)
    B = beach(f0, f1)
    j = seated_jerome(B['seat'] + V((0, -0.05, 0)), JEROME_YAW, [B['rock']], f0, f1, step=12, reach=0.33,
                      look=lambda f: fwd(JEROME_YAW) + V((0, 0, -0.18)))
    F = fwd(JEROME_YAW); L = left(JEROME_YAW)
    j.sync(f0)
    face = j.root.matrix_world @ j.P('head') + V((0, 0, 0.06))
    chest = j.root.matrix_world @ j.P('chest')
    c = shot_camera(50)
    cam(c, f0, f1, [
        (f0, chest + F * 0.62 - L * 0.4 + V((0, 0, 0.02)), chest + V((0, 0, 0.0)), 48),     # close on his worn shirt
        (f0 + 30, chest + F * 0.7 - L * 0.1 + V((0, 0, 0.2)), chest + V((0, 0, 0.18)), 48),  # glides up
        (f1, face + F * 0.75 + L * 0.25 + V((0, 0, -0.05)), face, 45)])                      # to his tired face
    return s

# ---------------------------------------------------------------- E, F: villagers around him
def settle(a, frame):
    """Move an actor so its lowest points (boots) rest exactly on the rendered sand."""
    bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in a.meshes:
        if o.hide_render: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); pts += [o.matrix_world @ v.co for v in me.vertices]; oe.to_mesh_clear()
    lowz = min(p.z for p in pts)
    gaps = [p.z - js.ground_z(p.x, p.y) for p in pts if p.z < lowz + 0.08]
    a.root.location.z -= min(gaps) - 0.002
    bpy.context.view_layer.update()

def crouch(a, pos, yaw, f, gesture=0.0, look=None):
    kit.stand(a, pos, yaw, hip_drop=0.44, pitch=0.32, stance=0.14, foot_fwd=(0.12, -0.06))
    F, L = fwd(yaw), left(yaw)
    for s_, sg in (('L', 1), ('R', -1)):
        knee = a.P(s_ + 'shin')
        a.arm_ik(s_, knee + V((0, 0, 0.06)) + F * 0.04, L * sg * 0.7 + V((0, 0, -0.5)))
        a.hand(s_, (F + V((0, 0, -0.5))).normalized(), V((0, 0, -1)))
        a.curl(s_, 0.3, thumb=0.2)
    if gesture > 0:          # open hand toward Jerome, palm up
        sh = a.P('Rarm')
        w = (a.P('Rshin') + V((0, 0, 0.06))).lerp(sh + F * 0.42 + V((0, 0, -0.18)) - L * 0.05, gesture)
        a.arm_ik('R', w, -L * 0.7 + V((0, 0, -0.5)))
        a.hand('R', (F - L * 0.2).normalized(), V((0, 0, 1)))
        a.curl('R', 0.15, thumb=0.1)
    if look is not None: a.look(look)

def villagers_scene(f0, f1, B, J, ramp_gesture=True, look_each_other=False):
    """Two men crouching in front of him, a woman standing behind them."""
    F = fwd(JEROME_YAW); L = left(JEROME_YAW)
    out = []
    spots = [(J + F * 1.55 + L * 0.8, 'man', 'crowd_brown'), (J + F * 1.45 - L * 1.1, 'man', 'crowd_grey')]
    for i, (p, kind, role) in enumerate(spots):
        a = jc.villager(f'vil{i}', kind, role)
        p = V((p.x, p.y, js.ground_z(p.x, p.y)))
        js.clear_pebbles([(p.x, p.y)])
        to = (J - p); yaw = math.atan2(to.x, -to.y)
        other = spots[1 - i][0]
        for f in range(f0, f1 + 1, 2):
            g = smooth((f - (f0 + 8)) / 8.0) * (1 - smooth((f - (f0 + 60)) / 10.0)) if (i == 0 and ramp_gesture) else 0.0
            lk = (J + V((0, 0, 0.4)) - (p + V((0, 0, 0.9)))).normalized()
            if look_each_other and f > f0 + 14:
                lk = (other + V((0, 0, 0.9)) - (p + V((0, 0, 0.9)))).normalized()
            crouch(a, p, yaw, f, gesture=g, look=lk); a.commit(f)
        a.finalize(); settle(a, f0); out.append(a)
    w = jc.villager('vil2', 'woman')
    p = J - F * 1.0 - L * 0.7; p = V((p.x, p.y, js.ground_z(p.x, p.y))); js.clear_pebbles([(p.x, p.y)])
    to = (J - p); yaw = math.atan2(to.x, -to.y)
    for f in range(f0, f1 + 1, 4):
        kit.stand(w, p, yaw); kit.arms_hang(w, yaw, curl=0.4)
        F2, L2 = fwd(yaw), left(yaw)
        for s_, sg in (('L', 1), ('R', -1)):           # hands clasped in front, worried
            w.arm_ik(s_, w.P('hips') + F2 * 0.2 + L2 * sg * 0.03 + V((0, 0, 0.08)), L2 * sg * 0.8 + V((0, 0, -0.4)))
            w.curl(s_, 0.5, thumb=0.4)
        w.look((J + V((0, 0, 0.4)) - (p + V((0, 0, 1.5)))).normalized()); w.commit(f)
    w.finalize(); out.append(w)
    return out

def build_E():
    f0, f1 = SHOTS['E']
    s = base_scene(f0, f1)
    B = beach(f0, f1, RAMPS['E'])
    F = fwd(JEROME_YAW); L = left(JEROME_YAW)
    def look(f):
        u = smooth((f - (T_JEROME - 10)) / 8.0)
        return (F + V((0, 0, -0.35 + 0.33 * u))).normalized()
    j = seated_jerome(B['seat'] + V((0, -0.05, 0)), JEROME_YAW, [B['rock']], f0, f1, step=2, look=look)
    J = j.root.matrix_world @ j.P('hips')
    villagers_scene(f0, f1, B, J)
    ev('mumble', T_JEROME)
    # lip sync on "Jerome" (21.66-22.31 s): J (lips forward) - E (open) - R (round) - O (open, round) - M (closed)
    for f, jaw, pk in ((516, 0, 0), (519, 0.05, 0.3), (521, 0.3, 0.55), (524, 0.6, 0.1), (527, 0.3, 0.6),
                       (530, 0.65, 0.75), (533, 0.4, 0.5), (535, 0.0, 0.15), (538, 0.0, 0.0)):
        expr(j, f, jawOpen=jaw, mouthPucker=pk)
    face = j.root.matrix_world @ j.P('head')
    c = shot_camera(28)
    e2, t2, l2 = wu(j, f0 + 50, -L * 1.0 + F * 0.4, 1.6)
    cam(c, f0, f1, [
        (f0, J - F * 2.6 + L * 1.6 + V((0, 0, 1.5)), J + F * 1.1 + V((0, 0, 0.5)), 26),     # behind him: the villagers' faces
        (f0 + 26, J - F * 2.2 - L * 1.5 + V((0, 0, 1.3)), J + F * 1.0 + V((0, 0, 0.55)), 27),  # arcs round the group
        (f0 + 50, e2, t2, l2),
        (504, face + F * 0.62 - L * 0.55 + V((0, 0, 0.12)), face + V((0, 0, -0.08)), 36),   # in close by his face, above the crouching villagers' heads
        (T_JEROME - 6, face + F * 0.95 + L * 0.35 + V((0, 0, -0.08)), face, 40),           # onto his face (slow-mo)
        (533, face + F * 0.85 + L * 0.3 + V((0, 0, -0.07)), face, 42),
        (f1, face + F * 1.3 - L * 0.4 + V((0, 0, 0.05)), face, 36)])
    track('jhead', f0, f1, jerome_head(j))
    return s

def build_F():
    f0, f1 = SHOTS['F']
    s = base_scene(f0, f1)
    B = beach(f0, f1)
    F = fwd(JEROME_YAW); L = left(JEROME_YAW)
    sea_dir = V((0.15, 1, 0.02)).normalized()
    j = seated_jerome(B['seat'] + V((0, -0.05, 0)), JEROME_YAW, [B['rock']], f0, f1, step=4, look=lambda f: sea_dir)
    J = j.root.matrix_world @ j.P('hips')
    villagers_scene(f0, f1, B, J, ramp_gesture=False, look_each_other=True)
    for k in (0, 30): ev('waves', f0 + k)
    face = j.root.matrix_world @ j.P('head')
    c = shot_camera(32)
    e0, t0, l0 = wu(j, f0, F * 0.7 - L * 0.7, 1.2)
    cam(c, f0, f1, [
        (f0, e0, t0, l0),                                                                   # his face, staring
        (f0 + 25, face - sea_dir * 1.3 - L * 0.6 + V((0, 0, 0.3)), face + sea_dir * 3.0 + V((0, 0, -0.4)), 30),   # behind him: the sea
        (f1, face - sea_dir * 3.0 - L * 0.8 + V((0, 0, 1.0)), face + sea_dir * 5.0 + V((0, 0, -0.8)), 26)])     # pulling back
    track('jhead', f0, f1, jerome_head(j))
    return s

# ---------------------------------------------------------------- G: the farmhouse, languages
ROOM = V((0, -200, 0))

def interior(f0, f1):
    lib.world_color((0.05, 0.05, 0.06), 0.2)
    R = js.farmhouse_interior(ROOM)
    js.grade(0.0)
    for f in range(f0, f1 + 1, 6): ev('fire', f)
    return R

def lean_talk(a, pos, yaw, f, active, target):
    kit.stand(a, pos, yaw, pitch=0.28 * active)
    kit.arms_hang(a, yaw, curl=0.4)
    F, L = fwd(yaw), left(yaw)
    if active > 0:
        sh = a.P('Rarm')
        w = (a.P('hips') - L * 0.22).lerp(sh + F * 0.38 + V((0, 0, -0.2)) - L * 0.08, active)
        a.arm_ik('R', w, -L * 0.7 + V((0, 0, -0.5)))
        a.hand('R', (F - L * 0.15).normalized(), V((0, 0, 1)).lerp(L, 0.3).normalized())
        a.curl('R', 0.12, thumb=0.1)
    a.look((target - (pos + V((0, 0, 1.55)))).normalized())

def build_G():
    f0, f1 = SHOTS['G']
    s = base_scene(f0, f1)
    R = interior(f0, f1)
    bd = R['bed']; bpy.context.view_layer.update()
    bed_parts = [o for o in bd.children if o.type == 'MESH']
    yaw = math.radians(90)                                     # sitting on the bed facing +x (into the room)
    seat = bd.matrix_world @ V((0.05, -0.1, 0.55))
    j = seated_jerome(seat, yaw, [o for o in bed_parts if 'mattress' in o.name or 'quilt' in o.name], f0, f1, step=6,
                      cover=bed_parts, width=0.3, reach=0.36, look=lambda f: (fwd(math.pi / 2) + V((0, 0, -0.1))).normalized())
    J = j.root.matrix_world @ j.P('hips'); head = j.root.matrix_world @ j.P('head')
    vis = []
    spots = [(V((-0.75, 0.55, 0)), 'man', 'crowd_grey'), (V((-0.7, 1.35, 0)), 'woman', None), (V((-0.75, 2.1, 0)), 'dave', 'crowd_brown')]
    windows = [(605, 640), (640, 668), (668, 699)]
    for i, ((p, kind, role), (wa, wb)) in enumerate(zip(spots, windows)):
        p = ROOM + p
        a = jc.villager(f'visitor{i}', kind, role or 'crowd_brown')
        to = (head - p); yw = math.atan2(to.x, -to.y)
        for f in range(f0, f1 + 1, 2):
            act = smooth((f - wa) / 6.0) * (1 - smooth((f - wb + 4) / 6.0))
            lean_talk(a, p, yw, f, act, head); a.commit(f)
        a.finalize(); vis.append(a)
    for t, w in LANG_T: ev('buzzer', t + 9)
    c = shot_camera(28)
    def vh(i): return ROOM + spots[i][0] + V((0, 0, 1.4))
    cam(c, f0, f1, [
        (f0, ROOM + V((0.6, -1.7, 1.9)), head + V((0, 0, -0.15)), 26),
        (f0 + 20, (vh(0) + head) / 2 + V((0.15, -1.5, 0.1)), (vh(0) + head) / 2, 30),   # glides past each visitor (profiles)
        (f0 + 50, (vh(1) + head) / 2 + V((0.2, -1.55, 0.1)), (vh(1) + head) / 2, 30),
        (f0 + 78, (vh(2) + head) / 2 + V((0.25, -1.6, 0.15)), (vh(2) + head) / 2, 30),
        (f1, *wu(j, f1, V((0.5, -1.0, 0)), 1.2))])                              # Jerome's blank stare, waist up (clear of the visitors)
    return s

# ---------------------------------------------------------------- H1: the official pays the family
FRONT = V((0, -230, 0))

def exterior(f0, f1):
    w, sun = js.dawn_sky(strength=0.8, grey=0.5, sun_energy=1.5)
    Fx = js.farmhouse_front(FRONT)
    js.fog_box(FRONT + V((0, -10, 6)), (80, 80, 14), density=0.012)
    js.grade(0.15)
    return Fx

def build_H1():
    f0, f1 = SHOTS['H1']
    s = base_scene(f0, f1)
    Fx = exterior(f0, f1)
    o = FRONT
    official = jc.villager('official', 'official')
    dad = jc.villager('dad', 'man', 'crowd_brown'); mom = jc.villager('mom', 'woman')
    po, pd, pm = o + V((0.15, -1.15, 0)), o + V((-0.35, -0.33, 0.15)), o + V((0.28, -0.3, 0.15))
    yo = math.radians(180); yd = math.radians(-10); ym = math.radians(15)     # official faces the door (+y); family face out
    T_GIVE = 718
    hand_pt = (po + pd) / 2 + V((0, 0, 1.05))
    def give(a, f, yaw, giver):
        F, L = fwd(yaw), left(yaw)
        u = smooth((f - (T_GIVE - 10)) / 8.0) * (1 - smooth((f - (T_GIVE + 14)) / 8.0)) if giver else smooth((f - (T_GIVE - 4)) / 6.0) * (1 - smooth((f - (T_GIVE + 16)) / 8.0))
        hang = a.P('hips') - L * 0.22 + V((0, 0, -0.08))
        tgt = a.root.matrix_world.inverted() @ hand_pt
        a.arm_ik('R', hang.lerp(tgt + V((0, 0, -0.04)), u), -L * 0.6 + V((0, 0, -0.5)))
        a.hand('R', (F + V((0, 0, -0.2))).normalized(), V((0, 0, 1)) if not giver else -L)
        a.curl('R', 0.55, thumb=0.5)
    for f in range(f0, f1 + 1, 2):
        kit.stand(official, po, yo); kit.arms_hang(official, yo, curl=0.4); give(official, f, yo, True)
        official.look((pd + V((0, 0, 1.55)) - (po + V((0, 0, 1.65)))).normalized()); official.commit(f)
        kit.stand(dad, pd, yd); kit.arms_hang(dad, yd, curl=0.4); give(dad, f, yd, False)
        dad.look((po + V((0, 0, 1.6)) - (pd + V((0, 0, 1.6)))).normalized()); dad.commit(f)
        kit.stand(mom, pm, ym); kit.arms_hang(mom, ym, curl=0.4)
        mom.look((po + V((0, 0, 1.6)) - (pm + V((0, 0, 1.5)))).normalized()); mom.commit(f)
    official.finalize(); dad.finalize(); mom.finalize()
    # the document + coins: in the official's hand until the hand-over, then in the father's
    for who, rng in ((official, (0, T_GIVE)), (dad, (T_GIVE + 1, 5000))):
        fr = T_GIVE - 1 if who is official else T_GIVE + 2
        s.frame_set(fr); bpy.context.view_layer.update(); who.sync(fr)
        doc = js.document(f'doc_{who.name}', V((0, 0, 0)))
        kit.place_in_hand(who, 'R', doc, grip_axis_local=V((1, 0, 0)), aim_local=V((0, 0, 1)), palm_off=0.015)
        for ch in [doc] + list(doc.children): kit.keyed_visibility(ch, [rng])
    purse = sphere('purse', 0.05, o + V((0, 0, 0)), mat('purse_m', (0.3, 0.18, 0.08), 0.7), seg=12, scale=(1, 0.8, 0.7))
    s.frame_set(T_GIVE + 2); official.sync(T_GIVE + 2)
    kit.place_in_hand(official, 'L', purse, palm_off=0.04) if False else None
    ev('coins', T_GIVE + 2)
    c = shot_camera(28)
    cam(c, f0, f1, [
        (f0, o + V((-2.6, -4.0, 1.9)), o + V((0, -1.0, 1.3)), 24),               # fast glide in
        (f0 + 16, o + V((-1.6, -2.3, 1.45)), hand_pt, 30),
        (T_GIVE - 6, o + V((-0.4, -2.9, 1.35)), hand_pt, 32),
        (T_GIVE + 4, o + V((1.4, -2.6, 1.3)), hand_pt, 34),                     # whips round the hand-over
        (f1, o + V((2.2, -3.2, 1.7)), o + V((0, -1.0, 1.35)), 28)])
    return s

# ---------------------------------------------------------------- H2: by the fireplace, the years go by
def build_H2():
    f0, f1 = SHOTS['H2']
    s = base_scene(f0, f1)
    R = interior(f0, f1)
    ch = R['chair']; bpy.context.view_layer.update()
    seat = ch.matrix_world @ V((0, 0.03, 0.46)); cy = ch.rotation_euler.z
    j = seated_jerome(seat, cy, [o for o in ch.children if 'seat' in o.name], f0, f1, step=12,
                      cover=[o for o in ch.children if o.type == 'MESH'], width=0.21, reach=0.31,
                      look=lambda f: (fwd(cy) + left(cy) * 0.4 + V((0, 0, -0.1))).normalized())
    # seasons outside the windows: green -> gold -> white -> green ... (the counter runs 1863 -> 1912)
    em = [n for n in R['season_mat'].node_tree.nodes if n.type == 'EMISSION'][0]
    cols = [(0.35, 0.55, 0.25), (0.8, 0.5, 0.15), (0.9, 0.92, 0.95), (0.45, 0.65, 0.3)]
    for k, f in enumerate(range(f0, f1 + 1, 5)):
        em.inputs['Color'].default_value = (*cols[k % 4], 1); em.inputs['Color'].keyframe_insert('default_value', frame=f)
    ev('tick_fast', 768)
    J = j.root.matrix_world @ j.P('hips'); fp = R['fireplace']
    c = shot_camera(26)
    Fc = fwd(cy); Lc = left(cy)
    cam(c, f0, f1, [
        (f0, *wu(j, f0, Fc - Lc * 0.5, 2.2)),
        (f0 + 30, *wu(j, f0 + 30, Fc - Lc * 0.2, 1.6)),                                   # pushing in toward the fireplace
        (f1, *wu(j, f1, Fc + Lc * 0.35, 1.2))])
    return s

# ---------------------------------------------------------------- I: SEE JEROME - 5 CENTS
def build_I():
    f0, f1 = SHOTS['I']
    s = base_scene(f0, f1)
    Fx = exterior(f0, f1)
    o = FRONT
    kinds = [('woman', None), ('man', 'crowd_grey'), ('dave', 'crowd_brown'), ('man', 'crowd_brown'), ('woman', None)]
    line = [o + V((1.1, -1.5, 0)), o + V((0.05, -2.1, 0)), o + V((0.1, -2.9, 0)), o + V((-0.05, -3.7, 0)), o + V((0.1, -4.5, 0))]
    peek = o + V((0.0, -0.45, 0.15))
    T_COIN = 834
    ppl = []
    for i, ((kind, role), p) in enumerate(zip(kinds, line)):
        a = jc.villager(f'line{i}', kind, role or 'crowd_brown')
        yaw = math.pi if i else math.radians(185)
        for f in range(f0, f1 + 1, 2):
            if i == 1:          # the second one has paid and leans in at the door to peek
                u = smooth((f - (f0 + 8)) / 14.0)
                pos = p.lerp(peek, u); pos.z = 0.15 * smooth((pos.y - p.y) / (peek.y - p.y + 1e-6)) if pos.y > o.y - 0.62 else 0.0
                kit.stand(a, pos, yaw, pitch=0.3 * smooth((f - (f0 + 24)) / 8.0)); kit.arms_hang(a, yaw, curl=0.4)
                a.look(V((0, 1, -0.1)))
            else:
                kit.stand(a, p, yaw); kit.arms_hang(a, yaw, curl=0.4)
                if i == 0:      # drops a coin in the tin
                    F, L = fwd(yaw), left(yaw)
                    u = smooth((f - (T_COIN - 10)) / 8.0) * (1 - smooth((f - (T_COIN + 8)) / 8.0))
                    tgt = a.root.matrix_world.inverted() @ (Fx['tin_top'] + V((0, 0, 0.12)))
                    a.arm_ik('R', (a.P('hips') - L * 0.22).lerp(tgt, u), -L * 0.6 + V((0, 0, -0.5)))
                    a.hand('R', (F + V((0, 0, -0.6))).normalized(), V((0, 0, -1)))
                    a.curl('R', 0.45, thumb=0.6)
                a.look(V((0, 1, -0.15)) if i else (Fx['tin_top'] - (p + V((0, 0, 1.5)))).normalized())
            a.commit(f)
        a.finalize(); ppl.append(a)
    coin_o = js.coin('the_coin', Fx['tin_top'] + V((0, 0, 0.13)))
    for f in range(T_COIN - 2, T_COIN + 6):
        u = (f - (T_COIN - 2)) / 7.0
        coin_o.location = Fx['tin_top'] + V((0, 0, 0.13 * (1 - u * u))); coin_o.keyframe_insert('location', frame=f)
    kit.keyed_visibility(coin_o, [(T_COIN - 2, T_COIN + 4)])
    ev('coin', T_COIN + 4); ev('coins', f0 + 6)
    c = shot_camera(26)
    cam(c, f0, f1, [
        (f0, o + V((-2.4, -1.0, 1.7)), o + V((-1.4, -0.85, 1.25)), 26),          # the sign
        (f0 + 18, o + V((-1.9, -2.6, 1.5)), o + V((0.2, -1.6, 1.2)), 26),         # tracks along the line
        (T_COIN, o + V((1.8, -2.2, 1.4)), Fx['tin_top'], 32),                    # coin in the tin
        (f1, o + V((2.4, -4.4, 1.7)), o + V((0.1, -2.6, 1.3)), 26)])
    return s

# ---------------------------------------------------------------- J: the grave
GRAVE = V((-400, 0, 0))

def build_J():
    f0, f1 = SHOTS['J']
    s = base_scene(f0, f1)
    w, sun = js.dawn_sky(strength=0.6, grey=0.6, sun_energy=0.8)
    G = js.grave_hill(GRAVE)
    sea = js.ocean(f0, f1, y0=GRAVE.y + 14, name='gsea', wave=0.12); sea.location.x += GRAVE.x
    js.fog_box(GRAVE + V((0, 0, 10)), (200, 200, 30), density=0.03)
    js.grade(0.1)
    cr = G['cross']
    ev('wind', f0)
    c = shot_camera(30)
    cam(c, f0, f1, [
        (f0, cr + V((1.6, -4.6, 2.6)), cr + V((0, 0, -0.1)), 34),       # cranes down to the wooden headboard
        (f0 + 26, cr + V((1.1, -3.0, 1.2)), cr, 34),
        (f1, cr + V((0.6, -1.9, 0.25)), cr + V((0, 0, 0.02)), 34)])
    return s

# ---------------------------------------------------------------- K: the empty beach, the ghost ship
def build_K():
    f0, f1 = SHOTS['K']
    s = base_scene(f0, f1)
    B = beach(f0, f1)
    sh = js.ship('ghost', V((10, 55, js.SEA + 0.4)), rot=math.radians(80)); sh.scale = (1.3, 1.3, 1.3)
    for o in [sh] + list(sh.children_recursive):
        if o.type != 'MESH': continue
        for m in o.data.materials:
            b = m.node_tree.nodes['Principled BSDF']
            b.inputs['Alpha'].default_value = 1.0; b.inputs['Alpha'].keyframe_insert('default_value', frame=960)
            b.inputs['Alpha'].default_value = 0.0; b.inputs['Alpha'].keyframe_insert('default_value', frame=1045)
    for f in (f0, 1075):
        sh.location = V((10 + (f - f0) * 0.03, 55 + (f - f0) * 0.05, js.SEA + 0.4)); sh.keyframe_insert('location', frame=f)
    ev('horn', 965)
    seat = B['seat']
    c = shot_camera(24)
    cam(c, f0, f1, [
        (f0, seat + V((-4.0, -3.0, 0.7)), seat + V((0, 0, 0.1)), 24),            # glides along the rocks: empty
        (f0 + 30, seat + V((-1.6, -1.2, 0.5)), seat + V((0.4, 2, 0.4)), 26),
        (f0 + 60, seat + V((1.2, -0.6, 2.6)), V((12, 57, 5)), 55),               # out to sea: the ship in the fog
        (f0 + 100, seat + V((2.8, -0.2, 3.0)), V((13, 59, 5)), 60),
        (f1, seat + V((4.4, 0.6, 3.3)), V((14, 61, 4.5)), 60)])                  # keeps moving after the voice ends
    return s

BUILDERS = {'A': build_A, 'B1': build_B1, 'B2': build_B2, 'C': build_C, 'D': build_D, 'E': build_E, 'F': build_F,
            'G': build_G, 'H1': build_H1, 'H2': build_H2, 'I': build_I, 'J': build_J, 'K': build_K}

def build(shot):
    EVENTS.clear(); TRACK.clear()
    s = BUILDERS[shot]()
    d = os.path.join(REPO, 'build', 'jerome'); os.makedirs(d, exist_ok=True)
    json.dump(EVENTS, open(os.path.join(d, f'events_{shot}.json'), 'w'))
    json.dump(TRACK, open(os.path.join(d, f'track_{shot}.json'), 'w'))
    s.frame_set(SHOTS[shot][0])
    return s
