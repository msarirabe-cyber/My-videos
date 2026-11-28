"""HOUSE block (frames 430-511, CUT in at 430): his shabby house in the evening, then inside.
S8 [the house, then the second pound]: push in from the street to his red front door ('they search his house');
   match through the red door to the red dresser inside; a detective pulls the drawer open ('and find');
   dive into the drawer to the second bag of weed ('another pound', glow 0.5 s); the camera sinks into the
   dark drawer -> the arrest outside (WIPE)."""
import bpy, sys, math
import numpy as np
sys.path.insert(0, '/home/user/My-videos/wrongnumber_short/scripts')
from mathutils import Vector, Matrix
import lib, sets, chars, props, act, cam, rig, mocap
from timing import *

IN = Vector((60.0, 0.0, 0.0))               # the living room (his house inside) sits away from the street
DOOR = Vector((1.85, 4.02, 1.45))           # red front door (street side)
DRESSER = IN + Vector((-1.15, -0.30, 0.0))  # against the back wall, facing -Y
DRAWER = 'painted_wooden_cabinet_drawer_02'
FLOOR_Z = 0.062


def build(f0=CUT2, f1=WIPE - 1):
    sc = lib.reset()
    sc.frame_start, sc.frame_end = f0, f1
    S = sets.build_arrest()
    for o in S['pc_meshes'] + [S['pc']]:
        o.hide_render = True
    # inside: his living room moved to IN
    before = set(bpy.data.objects)
    sets.build_room()
    for o in [o for o in bpy.data.objects if o not in before and o.parent is None]:
        o.location += IN
    # red dresser with two drawers (Poly Haven CC0 'painted_wooden_cabinet', repainted red like his front door)
    new = lib.import_any(lib.TEX + 'models/painted_wooden_cabinet/painted_wooden_cabinet.gltf')
    g = lib.group(new, 'Dresser'); g.location = DRESSER
    for o in new:
        if o.type == 'MESH':
            for m in o.data.materials:
                if m and lib.bsdf_of(m): lib.multiply_color(m, (1.0, 0.25, 0.22))
    drawer = bpy.data.objects[DRAWER]
    d0 = drawer.location.copy()
    t_open0, t_open1 = FIND - 10, FIND + 4
    drawer.keyframe_insert('location', frame=t_open0)
    drawer.location.y = d0.y - 0.30; drawer.keyframe_insert('location', frame=t_open1)
    for fc in drawer.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'BEZIER'
    herb = props.herb_bag('Herb2', L=0.28, W=0.20, H=0.065)
    herb.parent = drawer; herb.location = (0.0, 0.16, -0.085); herb.rotation_euler.z = math.radians(4)
    props.glow(herb, POUND2, 15)
    # handle position (world) per frame: front of the drawer, centre
    bpy.context.view_layer.update()
    lo, hi = lib.bb_bounds([drawer])
    handle0 = Vector(((lo[0] + hi[0]) / 2, lo[1] - 0.012, (lo[2] + hi[2]) / 2 + 0.01))
    # detective in front of the dresser, facing it
    n = f1 - f0 + 1
    d = chars.fool('det1', 'Det1'); act.fool_fingers(d)
    at = (handle0.x + 0.10, handle0.y - 0.62)
    r = act.apply_at(d, act.loop_seq('idle_standing', 0.5, 12.0, n / 30.0), f0, at, 180, floor_z=FLOOR_Z)
    r.M = r.M[:n]; r.hips = r.hips[:n]
    F = n
    hand = np.zeros((F, 3))
    for i in range(F):
        f = f0 + i
        u = rig.ease((f - t_open0) / (t_open1 - t_open0)) if f >= t_open0 else 0.0
        hand[i] = np.array(handle0) + np.array([0, -0.30 * min(u, 1.0), 0])
    w = rig.ramp(F, t_open0 - 12 - f0, t_open0 - 2 - f0, POUND2 + 6 - f0, POUND2 + 16 - f0)
    rig.grip(r, 'Right', hand + np.array([0, -0.01, 0.0]), np.tile([0, 1.0, 0], (F, 1)), np.tile([0, 0, -1.0], (F, 1)) * 0.3 + np.tile([0, 1.0, 0], (F, 1)) * 0 + np.tile([1.0, 0, 0], (F, 1)) * 0 + np.tile([0, 0.2, -1.0], (F, 1)), w)
    rig.curl(r, 'Right', act.HANDLE_CURL, w)
    act.look_at(r, np.tile(np.array(handle0) + np.array([0, 0.1, -0.05]), (F, 1)), rig.ramp(F, 0, 1) * 0.8)
    act.upright(r, max_down=30.0)
    act.smooth_all(r, 1.0)
    act.commit(r); act.no_subsurf(d); act.clear_along([d.badge] + list(d.badge.children), act.skinned(d), list(range(f0, f0 + n, 2)))
    print('POSTURE det1 house', act.head_roll_report(r))
    act.commit(r)
    vs = bpy.context.scene.view_settings
    vs.exposure = 0.4; vs.keyframe_insert('exposure', frame=452)      # street at night
    vs.exposure = -0.7; vs.keyframe_insert('exposure', frame=453)     # inside, under the lamps
    for fc in bpy.context.scene.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    return dict(f0=f0, handle0=handle0, herb=herb, drawer=drawer, det=(d, r))


def camera_keys(B):
    K = []
    door = DOOR
    # exterior: already moving, from the street towards the house, then push to the red door (fills the frame)
    K.append((CUT2, door + Vector((-1.6, -10.5, 1.2)), door + Vector((-1.2, 0, 1.8)), 22, 'lin'))
    K.append((SEARCH + 6, door + Vector((-1.1, -7.6, 0.6)), door + Vector((-0.6, 0, 1.2)), 22, 'io'))
    K.append((452, door + Vector((0, -0.10, 0.0)), door + Vector((0, 1.0, 0.0)), 26, 'lin'))
    # inside: from the red dresser front (fills the frame) pull back to the detective at the drawer
    h = B['handle0']
    K.append((453, h + Vector((0.0, -0.32, 0.12)), h + Vector((0.0, 1.0, 0.0)), 26, 'out'))   # the whole red dresser reads at once
    K.append((FIND - 6, h + Vector((0.95, -1.55, 0.55)), h + Vector((0.25, 0, 0.30)), 24, 'lin'))
    K.append((FIND + 4, h + Vector((0.95, -1.40, 0.50)), h + Vector((0.20, 0, 0.25)), 24, 'io'))
    # dive into the open drawer to the bag ('another pound')
    hb = Vector(B['herb'].matrix_world.translation) if False else h + Vector((0.0, -0.30 + 0.16, -0.04))
    # come in from the side (to his left), never through him, and look down into the open drawer
    K.append((FIND + 12, h + Vector((0.60, -0.55, 0.45)), hb, 28, 'io'))
    K.append((POUND2 - 2, hb + Vector((0.30, -0.26, 0.42)), hb, 30, 'lin'))
    K.append((WIPE - 7, hb + Vector((0.26, -0.22, 0.36)), hb, 30, 'io'))
    # foreground wipe: slide right so the red side of the dresser fills the lens (lit, never black)
    K.append((WIPE - 1, h + Vector((0.40, -0.10, -0.05)), h + Vector((0.20, 0.30, -0.10)), 30, 'lin'))
    return K
