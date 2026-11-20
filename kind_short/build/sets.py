"""Sets for the Short. Every set is a slice of pale street centred on x = 0:
the hero walks along +X near y = 0, building fronts on +Y, the camera in the road (-Y).
Each builder returns a dict of the things the animation needs."""
import math
import numpy as np
import bpy
from common import *

WALL_Y = 2.2


def stage_camera(cam, width=4.6, lens=35, z=1.45, lift=0.21, x=0.0, y_subject=0.0):
    """side-on 'stage' camera: level (verticals stay vertical), frame `width` metres wide
    at the subject plane, the frame shifted up so the ground sits near the bottom."""
    scn = bpy.context.scene
    asp = scn.render.resolution_x / scn.render.resolution_y
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36; cam.data.lens = lens
    d = width / (2 * math.tan(math.atan(18 * asp / lens)))
    cam.location = (x, y_subject - d, z); cam.rotation_euler = (math.pi / 2, 0, 0)
    cam.data.shift_y = lift
    return d


def dressing(kind, at, rot=0.0, **kw):
    o = polyhaven(kind, **kw); o.location = at; o.rotation_euler = (0, 0, rot)
    return o


def set_opening():
    street_base()
    f = facade('home', -7, 3.2, (0.95, 0.91, 0.82), WALL_Y, 9.6, 3, door=None, shutters=(0.62, 0.72, 0.78), ground_windows=False)
    facade('next', 3.2, 12, (0.88, 0.90, 0.92), WALL_Y, 8.4, 3, shutters=None)
    # the doorway he steps out of: a dark opening with the door standing open inward
    dx = -1.35
    box('doorway_dark', (dx, WALL_Y + 0.02, 1.10), (1.04, 0.10, 2.20), mat('doorway_dark', (0.05, 0.045, 0.04), 1.0))
    fr = mat('win_frame', (0.97, 0.97, 0.95), 0.6)
    box('door_frame_t', (dx, WALL_Y - 0.05, 2.27), (1.30, 0.16, 0.14), fr)
    for s in (-1, 1): box('door_frame_s', (dx + s * 0.58, WALL_Y - 0.05, 1.10), (0.12, 0.16, 2.20), fr)
    box('door_step', (dx, WALL_Y - 0.30, 0.004), (1.6, 0.60, 0.008), mat('step', (0.74, 0.73, 0.70), 0.9))
    leaf = box('door_leaf_open', (dx + 0.50, WALL_Y + 0.42, 1.10), (0.05, 0.92, 2.12), mat('home_door', (0.30, 0.42, 0.40), 0.5))
    window(bpy.data.objects['home'], 1.3, 1.95, 1.2, 1.4, WALL_Y, shutters=(0.62, 0.72, 0.78))
    window(bpy.data.objects['home'], -4.4, 1.95, 1.2, 1.4, WALL_Y, shutters=(0.62, 0.72, 0.78))
    dressing('street_lamp_01', (2.75, 1.65, 0), 0)
    dressing('potted_plant_02', (-0.35, 1.80, 0), 0.6, height=0.75)
    dressing('planter_box_01', (1.3, 1.92, 0), 0, width=1.1)
    skyline()
    return dict(door_x=dx)


def set_ladder():
    street_base()
    wall_y = 1.55
    pale = (0.93, 0.92, 0.88)
    box('wall', (0, wall_y + 0.4, 5), (24, 0.8, 10), mat('wall_pale', pale, 0.9))
    # the freshly painted part: bright yellow up to a ragged roller edge
    yl = mat('wall_yellow', (1.0, 0.78, 0.02), 0.55)
    box('paint_main', (-3.2, wall_y - 0.004, 2.6), (7.6, 0.008, 5.2), yl)
    rng = np.random.default_rng(2)
    for i in range(9):          # roller strokes at the edge (each on its own thin layer)
        box('stroke', (0.72 + rng.uniform(-0.12, 0.22), wall_y - 0.005 - 0.0006 * i, 0.3 + i * 0.58), (0.5, 0.008, 0.60), yl)
    for i in range(16):
        box('stroke_top', (-6.8 + i * 0.5, wall_y - 0.005 - 0.0006 * i, 5.2 + rng.uniform(-0.05, 0.25)), (0.52, 0.008, 0.5), yl)
    box('plinth', (0, wall_y - 0.04, 0.25), (24, 0.10, 0.5), mat('plinth_g', (0.78, 0.77, 0.74), 0.9))
    window(None, 2.1, 4.6, 1.1, 1.6, wall_y)
    window(None, 2.1, 1.9, 1.1, 1.5, wall_y)
    box('cornice', (0, wall_y - 0.1, 8.2), (24, 0.3, 0.25), mat('cornice', (0.96, 0.95, 0.92), 0.8))
    # drop cloth + spare tins
    box('dropcloth', (-0.6, wall_y - 0.75, 0.006), (3.4, 1.3, 0.012), mat('dropcloth', (0.88, 0.87, 0.82), 0.95))
    b2 = make_ladder_bucket(); b2.location = (-2.0, wall_y - 0.45, 0.012)
    skyline()
    return dict(wall_y=wall_y)


def set_fruit():
    street_base()
    facade('grocer', -8, 8, (0.94, 0.92, 0.86), WALL_Y, 9.0, 3, ground_windows=False, shutters=(0.80, 0.50, 0.42))
    # shop front behind the stand
    box('shop_window', (1.1, WALL_Y - 0.03, 1.55), (3.4, 0.06, 1.9), mat('win_glass', (0.42, 0.56, 0.66), 0.08))
    box('shop_sill', (1.1, WALL_Y - 0.08, 0.55), (3.6, 0.16, 0.12), mat('win_frame', (0.97, 0.97, 0.95), 0.6))
    apple = load_apple()
    stand = make_fruit_stand(apple); stand.location = (1.25, 1.35, 0)
    apple.hide_render = True; apple.location = (0, 0, -5)
    for i, x in enumerate((-2.9, -2.2)):
        c = dressing('planter_box_01', (x, 1.9, 0), 0, width=0.6)
    dressing('street_lamp_01', (-3.4, 1.7, 0), 0)
    skyline()
    cart = make_cart(); cart.location = (-1.2, 0.2, 0)
    return dict(stand=stand, cart=cart, apple=apple)


def set_cafe():
    street_base()
    facade('cafe', -8, 8, (0.95, 0.93, 0.87), WALL_Y, 9.0, 3, ground_windows=False, shutters=(0.55, 0.70, 0.58))
    gl = mat('win_glass', (0.42, 0.56, 0.66), 0.08); fr = mat('cafe_frame', (0.16, 0.34, 0.24), 0.5)
    for x in (-1.6, 1.6):
        box('cafe_window', (x, WALL_Y - 0.03, 1.55), (2.2, 0.06, 2.0), gl)
        box('cafe_win_frame_t', (x, WALL_Y - 0.06, 2.62), (2.4, 0.12, 0.14), fr)
        box('cafe_win_frame_b', (x, WALL_Y - 0.06, 0.50), (2.4, 0.14, 0.14), fr)
        for s in (-1, 1): box('cafe_win_frame_s', (x + s * 1.15, WALL_Y - 0.06, 1.55), (0.12, 0.12, 2.2), fr)
    box('cafe_door', (0, WALL_Y - 0.02, 1.1), (0.9, 0.06, 2.2), fr)
    umb = []
    for x in (-1.75, 1.75):
        u = make_umbrella(); u.location = (x, 1.25, 0); umb.append(u)
        t = dressing('outdoor_table_chair_set_01', (x + 0.1, 1.15, 0), math.pi / 2 if x < 0 else -math.pi / 2)
    skyline()
    return dict(umbrellas=umb)


def set_door():
    street_base()
    wall_y = 1.05                        # he walks close to the shop front
    pale = (0.92, 0.90, 0.93)
    W = 24
    # wall with a real opening for the shop door at x = 0.35
    dx, dw, dh = 0.35, 0.95, 2.15
    wm = mat('wall_shop', pale, 0.9)
    box('wall_l', ((-W / 2 + dx - dw / 2 - 0.09) / 2, wall_y + 0.4, 5), (dx - dw / 2 - 0.09 + W / 2, 0.8, 10), wm)
    box('wall_r', ((W / 2 + dx + dw / 2 + 0.09) / 2, wall_y + 0.4, 5), (W / 2 - dx - dw / 2 - 0.09, 0.8, 10), wm)
    box('wall_top', (dx, wall_y + 0.4, (10 + dh + 0.09) / 2), (dw + 0.18, 0.8, 10 - dh - 0.09), wm)
    box('shop_inside', (dx, wall_y + 1.6, 1.3), (3.0, 0.1, 2.8), mat('shop_inside', (0.30, 0.26, 0.24), 1.0))
    box('shop_floor', (dx, wall_y + 0.9, -0.02), (3.0, 1.6, 0.06), mat('shop_floor', (0.45, 0.36, 0.28), 0.9))
    door, hinge = make_shop_door(width=dw, height=dh); door.location = (dx, wall_y - 0.02, 0)
    gl = mat('win_glass', (0.42, 0.56, 0.66), 0.08); fr = mat('win_frame', (0.97, 0.97, 0.95), 0.6)
    box('shop_window', (-1.9, wall_y - 0.03, 1.55), (2.4, 0.06, 1.8), gl)
    box('shop_window_sill', (-1.9, wall_y - 0.08, 0.60), (2.6, 0.16, 0.10), fr)
    box('shop_sign_band', (-0.6, wall_y - 0.06, 2.75), (5.6, 0.12, 0.5), mat('sign_band', (0.45, 0.12, 0.68), 0.6))
    window(None, -1.9, 5.0, 1.1, 1.6, wall_y); window(None, 1.2, 5.0, 1.1, 1.6, wall_y)
    box('plinth', (-6.5, wall_y - 0.04, 0.25), (11, 0.10, 0.5), mat('plinth_g', (0.78, 0.77, 0.74), 0.9))
    skyline()
    return dict(wall_y=wall_y, door=door, hinge=hinge, door_x=dx)


def set_plaza():
    """open square: pale paving, the old apartment block and the skyline far behind, lots of sky"""
    pav = tiles_mat('paving', (0.82, 0.80, 0.76), (0.68, 0.66, 0.62), size=0.8)
    box('plaza', (0, 8, -0.1), (80, 80, 0.2), pav)
    # (the Old Apartment Building asset renders black after the usdz import, so the far
    #  blocks are the same code-built pale fronts as the streets)
    facade('block_a', -24, -3, (0.93, 0.90, 0.84), 24, 13.0, 4, shutters=(0.62, 0.72, 0.78))
    facade('block_b', 8, 30, (0.88, 0.91, 0.93), 30, 11.0, 4, shutters=None)
    for x, y, s in ((-5.5, 9, 4), (6.0, 11, 7), (-9.5, 15, 9)):
        t = make_tree(seed=s); t.location = (x, y, 0)
    dressing('painted_wooden_bench', (-3.6, 5.2, 0), 0.2, width=1.5)
    dressing('street_lamp_01', (3.9, 5.6, 0), 0)
    # low round fountain basin as the centre piece
    st = mat('stone', (0.84, 0.82, 0.78), 0.8)
    cyl('fountain_wall', (0.5, 7.2, 0.22), 1.7, 0.44, st, seg=40)
    cyl('fountain_water', (0.5, 7.2, 0.40), 1.55, 0.10, mat('water', (0.35, 0.62, 0.75), 0.05), seg=40)
    cyl('fountain_col', (0.5, 7.2, 0.75), 0.18, 1.1, st, seg=16)
    cyl('fountain_bowl', (0.5, 7.2, 1.32), 0.55, 0.12, st, seg=24, r2=0.75)
    skyline(y=120)
    return dict()


def set_stroller(slope=4.0):
    """sloped sidewalk: the world stays flat (mocap floor), the camera is rolled by `slope` degrees
    and the building leans the same amount, so on screen the walls are upright and the street runs downhill to the right"""
    street_base()
    f = facade('hill_house', -9, 9, (0.92, 0.90, 0.85), WALL_Y, 9.6, 3, shutters=(0.70, 0.74, 0.66), door=-3.3, door_c=(0.36, 0.44, 0.50))
    box('under', (0, WALL_Y + 0.4, -1.0), (18, 0.8, 2.0), mat('wall_hill_house', (0.92, 0.90, 0.85), 0.9), f)
    f.rotation_euler = (0, math.radians(-slope), 0)
    planter = dressing('planter_box_01', (0, 0, 0), 0, width=0.9)
    lamp = dressing('street_lamp_01', (2.0, 1.75, 0), 0)
    lamp.rotation_euler = (0, math.radians(-slope), 0)
    skyline()
    return dict(planter=planter, slope=slope)


SETS = dict(opening=set_opening, ladder=set_ladder, fruit=set_fruit, cafe=set_cafe, door=set_door, plaza=set_plaza)
