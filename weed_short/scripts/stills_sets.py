"""Checkpoint 1 stills: living room (him on the couch + mess), props close-up, street with house + police car,
and the station-desk props. Usage: python stills_sets.py -- <outdir> [room|props|street|desk ...]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]; os.makedirs(OUT, exist_ok=True)
WHAT = args[1:] or ['room', 'props', 'street', 'desk']
SAMPLES = int(os.environ.get('SAMPLES', 32))


def couch_objs():
    names = ('Object_30', 'Object_7', 'Object_19', 'Object_13')      # sofa, sofa base, its pillows, armchair
    return [bpy.data.objects[n] for n in names]


def room_scene():
    clear(); cam = render_setup((540, 960), SAMPLES)
    daylight(sun_rot=(math.radians(55), 0, math.radians(-30)), sun=2.0, sky=0.45)
    g, objs = living_room()
    area('Window', (1.9, -3.2, 2.9), (1.9, -0.8, 0.8), 600, 3.0, (1.0, 0.97, 0.92))    # soft daylight fill
    c = idiot()
    seq = mocap.Sequence(30); seq.add('sit_down_get_up', start=0.0, end=3.2)
    res = mocap.apply(c['arm'], seq, start_frame=1, at=(1.9, -1.0), heading=0, floor_z=0.057)
    P = mocap.target_fk(res.T, res.M, res.hips)
    f_sit = int(np.argmin(P[:, res.T.map['Hips'], 2]))
    # move so the seated hips sit over the cushion centre (y = -0.62)
    dy = -0.88 - P[f_sit, res.T.map['Hips'], 1]; dx = 1.9 - P[f_sit, res.T.map['Hips'], 0]
    res = mocap.apply(c['arm'], seq, start_frame=1, at=(1.9 + dx, -1.0 + dy), heading=0, floor_z=0.057)
    # lowest the seat of his trousers gets while seated (same measure fit_chair uses)
    parts = mocap.fit_chair(c['arm'], res); seat_top = max(bounds([p])[1].z for p in parts if 'seat' in p.name)
    for p in parts: bpy.data.objects.remove(p)
    dg = bpy.context.evaluated_depsgraph_get()
    ok, loc, *_ = bpy.context.scene.ray_cast(dg, Vector((1.9, -0.88, 2)), Vector((0, 0, -1)))
    sink = loc.z - seat_top - 0.012          # cushion squashes ~1 cm under him
    # couch objects are children of the import hierarchy: move them in world space
    for o in couch_objs():
        o.matrix_world = Matrix.Translation((0, 0, -sink)) @ o.matrix_world
    bpy.context.view_layer.update()
    print(f'couch lowered by {sink * 100:.1f} cm so he sits ON the cushion')
    # mess: chip bag + wrappers on the couch, cans on the table, wrappers on the rug
    cb = crumpled('ChipBag', (0.24, 0.32, 0.06), (0.85, 0.35, 0.05), 0.7, 0.4)
    drop_to(cb, 2.55, -0.85, 1.5)
    for i, (x, y, col) in enumerate([(1.75, -2.2, (0.7, 0.05, 0.05)), (2.05, -2.45, (0.1, 0.3, 0.7))]):
        s = soda_can(f'Can{i}', col); drop_to(s, x, y, 1.5)
    cn = soda_can('CanDown', (0.1, 0.45, 0.15)); cn.rotation_euler = (math.radians(90), 0, 0.7); cn.location = (1.2, -1.55, 0.057 + 0.033)
    for i, (x, y) in enumerate([(1.4, -1.9), (2.4, -1.5), (1.0, -2.6), (2.3, -2.1)]):
        w = crumpled(f'Wrapper{i}', (0.09, 0.05, 0.03), [(0.9, 0.75, 0.1), (0.6, 0.1, 0.5), (0.2, 0.6, 0.85), (0.9, 0.9, 0.9)][i], 0.6, i)
        drop_to(w, x, y, 1.5)
    bag = weed_bag(); bag.location = (2.3, -2.25, 0)
    drop_to(bag, 2.3, -2.25, 1.5, ignore=bag.children); bag.location.z += 0.05; bag.rotation_euler = (math.radians(90), 0, 0.5)
    rep = mocap.check(c['arm'], res, obstacles=couch_objs(), verbose=False)
    print('check (seated frames):', {k: v for k, v in rep.items() if k in ('floor', 'props', 'self', 'joints')})
    bpy.context.scene.frame_set(res.frames[0] + f_sit + 8)
    rim((1.9, -0.62, 1.0), (-0.6, 0.8), 2.2, 220, 0.9)
    return cam, c, res


if 'room' in WHAT:
    cam, c, res = room_scene()
    aim(cam, (1.6, -3.9, 1.35), (1.9, -0.9, 0.85), 22); still(f'{OUT}/room_wide.png')
    aim(cam, (2.3, -2.0, 1.15), (1.9, -0.62, 1.05), 40); still(f'{OUT}/room_idiot_on_couch.png')
    aim(cam, (0.4, -2.6, 2.3), (2.2, -1.2, 0.4), 24); still(f'{OUT}/room_mess.png')

if 'props' in WHAT:
    clear(); cam = render_setup((540, 960), SAMPLES)
    daylight(sun_rot=(math.radians(55), 0, math.radians(-30)), sun=2.0, sky=0.45)
    g, objs = living_room()
    area('Window', (1.9, -3.6, 2.4), (1.9, -2.3, 0.4), 300, 2.0, (1.0, 0.97, 0.92))
    dg = bpy.context.evaluated_depsgraph_get()
    ok, loc, *_ = bpy.context.scene.ray_cast(dg, Vector((1.9, -2.3, 2)), Vector((0, 0, -1))); top = loc.z
    print('coffee table top', top)
    bag = weed_bag(); bag.location = (1.85, -2.32, top + 0.0115); bag.rotation_euler = (math.radians(90), 0, 0.2)
    ph = phone(); ph.location = (2.05, -2.30, top + 0.004); ph.rotation_euler = (math.radians(-90), 0, math.radians(-15))
    hc = handcuffs(); hc.location = (1.66, -2.25, top); hc.rotation_euler = (0, 0, 0.3)
    eb = evidence_bag(); eb.location = (1.9, -2.05, top + 0.0015); eb.rotation_euler = (math.radians(-90), 0, 0)
    rim((1.9, -2.3, top), (0, 1), 1.5, 60, 0.4)
    aim(cam, (1.9, -2.85, top + 0.55), (1.88, -2.22, top), 50); still(f'{OUT}/props_all.png')
    # macro of the sad buds, bag held upright
    bag.rotation_euler = (0, 0, 0); bag.location = (1.85, -2.40, top + 0.052)
    for o in (ph, hc, eb): o.hide_render = True
    aim(cam, (1.88, -2.64, top + 0.075), (1.85, -2.40, top + 0.045), 85); still(f'{OUT}/props_weed_macro.png')

if 'street' in WHAT:
    clear(); cam = render_setup((540, 960), SAMPLES)
    daylight(sun_rot=(math.radians(50), 0, math.radians(30)), sun=2.6, sky=0.5)
    house, hobjs = shabby_house((0, 0, 0), 180, 0.027)
    mn, mx = bounds(hobjs); front_y = mn.y
    grass = plane('Lawn', (90, 60), (0, 0, 0.0), ph_material('grass', 'grass_ground', 0.6, (0.55, 0.85, 0.45)))
    road_y = front_y - 11.0
    plane('Road', (90, 7.5), (0, road_y, 0.012), ph_material('asphalt', 'asphalt_02', 0.25))
    plane('Sidewalk', (90, 1.8), (0, road_y + 4.9, 0.11), ph_material('walk', 'concrete_pavement', 0.5))
    rounded_box('Curb', (90, 0.18, 0.12), (0, road_y + 3.9, 0.06), ph_material('curb', 'concrete_pavement', 1.0), 0.02)
    walk = plane('Path', (1.3, front_y - (road_y + 5.8)), (0.3, (front_y + road_y + 5.8) / 2, 0.02), ph_material('path', 'concrete_pavement', 0.5))
    car, cobjs = police_car((1.5, road_y + 1.6, 0), 90)
    nb, nobjs = neighbor_house((-24, 2, 0), 180, 0.01)
    nmn, nmx = bounds(nobjs); s = 8.0 / (nmx.z - nmn.z); nb.scale = (0.01 * s,) * 3
    ph_model('island_tree_01', (9, front_y - 4, 0), 30, 1.0)
    ph_model('tree_small_02', (-8, front_y - 6, 0), 0, 1.0)
    ph_model('street_lamp_01', (-5, road_y + 5.2, 0.11), 90, 1.0)
    i = idiot(); oa = officer('cool_man', 'OfficerA', 1.83); ob = officer('mr_man_walking', 'OfficerB', 1.80, skin=(0.78, 0.66, 0.58), hair=(0.35, 0.3, 0.28))
    for ch, at, hd in ((i, (0.3, front_y - 0.9), 0), (oa, (-0.7, front_y - 2.6), 160), (ob, (1.4, front_y - 2.9), 200)):
        seq = mocap.Sequence(30); seq.add('idle_still', start=1.0, end=3.0)
        ch['res'] = mocap_apply(ch['arm'], seq, at, hd, start_frame=1, floor_z=0.02)
    bpy.context.scene.frame_set(30)
    print('house', mn, mx, 'car', bounds(cobjs))
    aim(cam, (6, road_y - 2.0, 2.2), (0.5, front_y - 2, 2.5), 20); still(f'{OUT}/street_wide.png')
    aim(cam, (-14, road_y - 8, 16), (0.5, front_y - 4, 0.5), 24); still(f'{OUT}/street_aerial.png')
    rim((0.5, front_y - 2, 1.2), (0, 1), 3, 300, 1.0)
    aim(cam, (2.2, front_y - 7.0, 1.5), (0.5, front_y - 1.8, 1.2), 32); still(f'{OUT}/street_door_officers.png')
    aim(cam, (4.5, road_y - 1.5, 1.4), (1.5, road_y + 1.6, 0.8), 30); still(f'{OUT}/street_police_car.png')

if 'desk' in WHAT:
    clear(); cam = render_setup((540, 960), SAMPLES)
    daylight(sun=1.5, sky=0.5)
    plane('Floor', (20, 20), (0, 0, 0), ph_material('floor', 'concrete_pavement', 0.5))
    d, dobjs = ph_model('metal_office_desk', (0, 0, 0), 0, 1.0)
    dmn, dmx = bounds(dobjs)
    l, lobjs = ph_model('desk_lamp_arm_01', (dmn.x + 0.3, 0.1, dmx.z), 20, 1.0)
    cab, cobjs = ph_model('drawer_cabinet', (dmx.x + 0.5, 0.3, 0), 0, 1.0)
    p = phone(); p.location = (0.15, -0.05, dmx.z + 0.004); p.rotation_euler = (math.radians(90), 0, 0.3)
    aim(cam, (0.5, -2.6, 1.5), (0.2, 0, 0.8), 30); still(f'{OUT}/desk_props.png')
