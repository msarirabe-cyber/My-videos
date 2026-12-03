"""scenes 3-4 stills: each set raw + with the PS1 look pass (same pass as scene 2: ps1.py).
usage: still34_sets.py -- OUT SET MODE    SET in street corner highway bank lot crash ; MODE raw|ps1"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from sets34 import *
from cast34 import load_role, fit_watch
args = sys.argv[sys.argv.index('--') + 1:]; OUT, SET, MODE = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
CAR_S = 1.5
def car(kind, name, color, x, y, hd):
    c = load_car(kind, name, color, loc=(x, y, 0.0), heading=math.radians(hd)); c.scale = (CAR_S,) * 3; return c

def ground_z(x, y):
    dg = bpy.context.evaluated_depsgraph_get()
    hit = bpy.context.scene.ray_cast(dg, Vector((x, y, 50)), Vector((0, 0, -1)))
    return hit[1].z if hit[0] else 0.0

def person(role, x, y, hd, z=None, frames=40):
    z = ground_z(x, y) if z is None else z
    arm, ms, ex = load_role(role)
    pose_idle(arm, (x, y), hd); upright(arm, [20]); bpy.context.scene.frame_set(20)
    lo, hi = eval_bbox(ms); arm.location.z += z - lo.z; bpy.context.view_layer.update()
    return arm, ms, ex

chars, props, setm = [], [], []
day = True
if SET in ('street', 'corner', 'bank', 'lot', 'crash'):
    st = build_street(); setm = st['ground'] + st['buildings'] + st['apt']
    # one-way arrows: traffic flows toward -Y; he drives the wrong way (+Y)
    for i, y in enumerate(range(-20, 120, 14)):
        if abs(y - CROSS_Y) < 8: continue
        for lx in (-1.75, 1.75): props.append(make_arrow('ARROW_%d_%g' % (i, lx), (lx, y, 0.0), math.radians(180), 3.6, 1.0))
    SIGN = (ROAD_W / 2 + 0.6, CROSS_Y + ROAD_W / 2 + 0.6)     # corner where the -Y traffic arrives; face looks +Y
    sign, sp = make_stop_sign('STOPSIGN', (SIGN[0], SIGN[1], CURB_H), math.radians(180)); props += sp
    bank = place_bank(st); setm += bank
    props.append(lot_ground((st['front_x'] + 10, LOT_Y), (20, LOT_W)))
if SET == 'highway':
    hw = build_highway(); setm = hw['deck'] + hw['ground'] + hw['buildings']

if SET == 'street':
    world((0.62, 0.72, 0.9), 0.9); sun((48, 0, 150), 3.2, (1.0, 0.94, 0.84))
    you_car = car('coupe66', 'YOU_CAR', (0.15, 0.45, 0.4), 1.75, -14, 180)   # model nose = -Y at heading 0
    for i, (k, col, x, y) in enumerate((('wagon', (0.75, 0.7, 0.2), -1.8, 6), ('coupe2', (0.2, 0.3, 0.7), 1.9, 16), ('coupe66', (0.8, 0.8, 0.8), -1.7, 28), ('wagon', (0.6, 0.15, 0.1), 1.6, 40))):
        props.append(car(k, 'TRAFFIC_%d' % i, col, x, y, 0))
    props.append(you_car)
    cam = camera((4.0, -26.0, 4.2), (0.5, 6, 1.0), 22)
elif SET == 'corner':
    world((0.62, 0.72, 0.9), 0.9); sun((48, 0, 150), 3.2, (1.0, 0.94, 0.84))
    sx_, sy_ = SIGN
    for i, (r, dx, dy, hd) in enumerate((('biz_navy', -0.2, 1.7, -10), ('biz_grey', 0.75, 1.9, 0), ('biz_black', 1.65, 1.6, 12))):
        a, ms, ex = person(r, sx_ + dx, sy_ + dy, hd, CURB_H)
        w, parts, rad = fit_watch(a, ms, 'Left', r + '_watch'); chars += ms + ex + parts
    VIEW = args[3] if len(args) > 3 else 'a'
    if VIEW == 'a': cam = camera((0.3, sy_ - 3.5, 1.5), (sx_ + 0.7, sy_ + 1.6, 1.4), 26)        # fronts of the three men
    else: cam = camera((sx_ + 0.7, sy_ + 4.2, 1.0), (sx_, sy_, 2.15), 28); SET = 'corner_b'    # past their shoulders to the blank sign
elif SET == 'highway':
    world((0.62, 0.72, 0.9), 0.9); sun((48, 0, 150), 3.2, (1.0, 0.94, 0.84))
    lx = hw['lane_x'][0]
    for i, (r, dx) in enumerate((('walker_yellow', -0.45), ('walker_green', 0.45))):
        a, ms, ex = person(r, lx + dx, 40.0, 180); chars += ms + ex
    props.append(car('coupe2', 'HW_CAR', (0.7, 0.7, 0.72), lx - 2.6, 58, 0))
    cam = camera((lx + 1.8, 33.0, 1.7), (lx, 40.5, 1.1), 26)
elif SET == 'bank':
    world((0.62, 0.72, 0.9), 0.9); sun((48, 0, 210), 3.2, (1.0, 0.94, 0.84))
    a, ms, ex = person('bank_thief', -ROAD_W / 2 - 1.2, BANK_Y + 2.0, 90, CURB_H); chars += ms + ex
    for i in range(3):
        rl, rp = make_toilet_roll('ROLL_%d' % i); rl.location = (-ROAD_W / 2 - 0.7 + 0.2 * i, BANK_Y + 1.4 + 0.1 * i, CURB_H + 0.0575)
        rl.rotation_euler = (math.radians(90), 0, math.radians(30 * i)); props += rp
    cam = camera((-0.5, BANK_Y - 6.0, 1.5), (-6.5, BANK_Y + 1.2, 2.4), 24)
elif SET == 'lot':
    world((0.62, 0.72, 0.9), 0.9); sun((48, 0, 150), 3.2, (1.0, 0.94, 0.84))
    lx = st['front_x'] + 10
    sc = load_scarecrow(2.6, (lx, LOT_Y, 0.0), math.radians(90)); props.append(sc)
    props.append(make_grass('GRASS', (19, LOT_W - 1), 4, (0.45, 1.0), 2))
    props[-1].location = (lx, LOT_Y, 0.0)
    # back row of buildings behind the lot, facing the street
    setm += building_row((st['front_x'] + 21, LOT_Y - 20), (0, 1), 40, -90, seed=77)
    cam = camera((ROAD_W / 2 + 2.6, LOT_Y - 3.5, 1.5), (lx, LOT_Y, 1.5), 26)

if SET == 'crash':
    world((0.62, 0.72, 0.9), 0.9); sun((48, 0, 150), 3.2, (1.0, 0.94, 0.84))
    Y = 30.0
    def wreck(kind, name, col, x, y, hd, hit_local, depth=0.45, radius=1.1, flip=False):
        c = car(kind, name, col, x, y, hd); bpy.context.view_layer.update()
        if flip:
            c.rotation_euler.y = math.radians(180); bpy.context.view_layer.update()
            lo, hi = bbox([c]); c.location.z -= lo.z; bpy.context.view_layer.update()
        p = c.matrix_world @ Vector(hit_local); crumple(c, p, radius, depth, seed=len(name)); props.append(c); return c
    # two cars nose-to-nose (head-on), one T-boned, one flipped on its roof, one wrapped around a pole
    a1 = wreck('wagon', 'WRECK_A', (0.75, 0.7, 0.2), -1.5, Y, 20, (0, -1.6, 0.55))
    a2 = wreck('coupe2', 'WRECK_B', (0.2, 0.3, 0.7), -0.9, Y - 4.6, 200, (0, -1.6, 0.5))
    tb = wreck('coupe66', 'WRECK_C', (0.8, 0.8, 0.8), 1.8, Y + 7.0, 90, (0.55, 0.0, 0.5), 0.3, 1.1)
    tb2 = wreck('wagon', 'WRECK_D', (0.6, 0.15, 0.1), 1.6 - 3.2, Y + 7.3, 0 + 90 - 90 + 270, (0, -1.6, 0.55))
    fl = wreck('coupe2', 'WRECK_E', (0.3, 0.6, 0.3), 1.9, Y - 9.0, 160, (0, 0.0, 0.85), 0.2, 1.4, flip=True)
    pole_x, pole_y = ROAD_W / 2 + 0.35, Y + 15.0
    pm = mat('pole_metal', (0.55, 0.56, 0.58), rough=0.35, spec=0.6)
    bmp = bmesh.new(); g = bmesh.ops.create_cone(bmp, cap_ends=True, segments=12, radius1=0.12, radius2=0.09, depth=7.0)
    bmesh.ops.translate(bmp, vec=(0, 0, 3.5), verts=g['verts']); pole = obj_from_bm(bmp, 'LAMP_POLE', pm); pole.location = (pole_x, pole_y, CURB_H); props.append(pole)
    wp = wreck('coupe66', 'WRECK_F', (0.55, 0.1, 0.45), pole_x - 0.25, pole_y - 2.75, 180 - 8, (0, -2.5 / CAR_S * 0 - 1.65, 0.55), 0.75, 1.0)
    for i, (x, y) in enumerate(((-1.2, Y - 2.3), (1.6, Y + 6.0), (2.2, pole_y - 0.5))):
        gl = make_glass_shards('GLASS_%d' % i, 70, (1.6, 1.2), i); gl.location = (x, y, 0.0); props.append(gl)
    bu = make_bumper('BUMPER'); bu.location = (0.6, Y + 2.2, 0.07); bu.rotation_euler.z = math.radians(35); props.append(bu)
    for i, (x, y) in enumerate(((-1.2, Y - 2.4), (pole_x - 0.4, pole_y - 1.0))):
        props.append(make_steam('STEAM_%d' % i, (x, y, 0.9)))
    for r, x, y, hd in (('driver_red', -3.0, Y - 1.0, 60), ('driver_blue', 3.2, Y + 9.0, 210), ('driver_brown', 3.6, Y - 7.5, 120)):
        a, ms, ex = person(r, x, y, hd); chars += ms + ex
    cam = camera((-3.2, Y - 14.0, 4.2), (0.3, Y + 2.5, 0.4), 22)

def rset(objs):
    return [o for o in objs if o.type == 'MESH']
if MODE == 'ps1':
    ps1_apply(rset(setm + props), 128, 0.5)
    ps1.wobble(chars)
cam.data.clip_end = 800
name = f'{OUT}/set_{SET}'
if MODE == 'raw': render(name + '_raw.png', 960, 540, 16)
else:
    render(name + '_ps1lo.png', 480, 270, 16); ps1.post(name + '_ps1lo.png', name + '_ps1.png', (960, 540))
os._exit(0)
