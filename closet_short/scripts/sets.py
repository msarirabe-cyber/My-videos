"""other sets: office (Poly Haven desk/chair/notepads + plaster room), neighborhood (built in code with
Poly Haven CC0 textures, electricity poles and trees), bathroom (Bathroom Interior, Oguz Kaya, CC BY)"""
from lib import *
import props

OFFICE_AT = Vector((40.0, 0.0, 0.0))
TOWN_AT = Vector((0.0, 80.0, 0.0))
BATH_AT = Vector((-40.0, 0.0, 0.0))

def office(c):
    o = OFFICE_AT
    pl = tex('office_wall', 'white_plaster_02', 0.7, 'world', tint=(0.85, 0.87, 0.9))
    fl = tex('office_floor', 'grey_tiles', 1.0, 'world', tint=(0.7, 0.72, 0.75))
    box('of_floor', o + Vector((0, 0, -0.01)), (8, 8, 0.02), fl, c)
    # back wall with a real window opening (sky/city HDRI behind)
    box('of_wall_b1', o + Vector((-2.35, 1.6, 1.4)), (3.3, 0.1, 2.8), pl, c)
    box('of_wall_b2', o + Vector((3.35, 1.6, 1.4)), (3.3, 0.1, 2.8), pl, c)
    box('of_wall_b3', o + Vector((0.5, 1.6, 0.45)), (2.4, 0.1, 0.9), pl, c)
    box('of_wall_b4', o + Vector((0.5, 1.6, 2.45)), (2.4, 0.1, 0.7), pl, c)
    fr = flat('of_frame', (0.55, 0.56, 0.58), 0.3, 0.8)
    for x in (-0.7, 0.5, 1.7): box('of_mull', o + Vector((x, 1.6, 1.5)), (0.05, 0.08, 1.2), fr, c)
    for z in (0.9, 2.1): box('of_mull_h', o + Vector((0.5, 1.6, z)), (2.4, 0.08, 0.05), fr, c)
    box('of_wall_l', o + Vector((-2.2, 0, 1.4)), (0.1, 8, 2.8), pl, c)
    box('of_ceil', o + Vector((0, 0, 2.8)), (8, 8, 0.05), flat('of_ceil', (0.9, 0.9, 0.9), 0.8), c)
    # window strip on the back wall (bright daylight)
    desk, _ = props.ph_model('metal_office_desk', c=c, loc=o + Vector((0, 0.4, 0)), rot_z=0, name='office_desk')
    chair, _ = props.ph_model('modern_arm_chair_01', c=c, loc=o + Vector((0, -0.45, 0)), rot_z=math.pi, name='office_chair')
    pads, _ = props.ph_model('office_notepads', c=c, loc=o + Vector((-0.55, 0.45, 0.79)), scale=0.55, name='notepads')
    lap, _ = props.ph_model('classic_laptop', c=c, loc=o + Vector((0.35, 0.6, 0.79)), rot_z=math.pi, scale=0.5, name='laptop')
    plant, _ = props.ph_model('potted_plant_01', c=c, loc=o + Vector((-1.7, 1.2, 0)), name='office_plant')
    # a second desk behind (other workers' area, empty)
    d2, _ = props.ph_model('metal_office_desk', c=c, loc=o + Vector((2.6, 0.4, 0)), rot_z=0, name='office_desk2')
    lights = []
    for x in (-1, 1.5):
        ld = bpy.data.lights.new('of_lamp', 'AREA'); ld.energy = 220; ld.size = 1.2; ld.color = (0.95, 0.97, 1.0)
        L = bpy.data.objects.new('of_lamp', ld); c.objects.link(L); L.location = o + Vector((x, 0, 2.7)); lights.append(L)
    return dict(desk=desk, chair=chair, desk_top=0.79, at=o)

def _hip_roof(name, cx, cy, w, d, z, h, overhang, mat, c):
    me = bpy.data.meshes.new(name); ob = bpy.data.objects.new(name, me)
    W, D = w / 2 + overhang, d / 2 + overhang
    r = max(0.0, (w - d) / 2) if w >= d else 0.0
    ridge = [(-r, 0, h), (r, 0, h)] if w >= d else [(0, -(d - w) / 2, h), (0, (d - w) / 2, h)]
    verts = [(-W, -D, 0), (W, -D, 0), (W, D, 0), (-W, D, 0), *ridge]
    if w >= d: faces = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]
    else: faces = [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)]
    me.from_pydata(verts, [], faces); me.update()
    ob.location = (cx, cy, z); me.materials.append(mat); c.objects.link(ob)
    sol = ob.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.08
    return ob

def jp_house(name, cx, cy, w, d, floors, c, wall_tint=(0.95, 0.93, 0.88), roof_tint=(0.55, 0.57, 0.62), rnd=None, door=True, fy=-1):
    """a typical small Japanese suburban house: plaster walls, hip roof of grey tiles, framed windows,
    a balcony on two-storey houses, an outdoor air-con unit. Front faces -Y."""
    import random; rnd = rnd or random.Random(0)
    wall = tex(f'hw_{wall_tint}', 'white_plaster_02', 0.5, 'world', tint=wall_tint)
    roof = tex(f'roof_{roof_tint}', 'grey_roof_tiles', 0.6, 'world', tint=roof_tint)
    glass = flat('house_glass', (0.12, 0.15, 0.18), 0.04, 0.3)
    frame = flat('house_frame', (0.6, 0.6, 0.58), 0.35, 0.7)
    curt = flat('curtain', (0.85, 0.8, 0.68), 0.9)
    H = 2.8 * floors
    objs = [box(name + '_body', (cx, cy, H / 2), (w, d, H), wall, c)]
    objs.append(box(name + '_base', (cx, cy, 0.2), (w + 0.04, d + 0.04, 0.4), flat('house_base', (0.35, 0.35, 0.34), 0.8), c))
    objs.append(_hip_roof(name + '_roof', cx, cy, w, d, H, 1.3 if floors == 2 else 1.1, 0.55, roof, c))
    if floors == 2:
        objs.append(_hip_roof(name + '_eave', cx, cy, w, d, 2.8, 0.25, 0.45, roof, c))
    for f in range(floors):
        for side in (-1, 1):
            for k in (-1, 1):
                if f == 0 and side == fy and k == 1 and door: continue
                x = cx + k * w * 0.27; y = cy + side * (d / 2 + 0.005); z = 1.45 + 2.8 * f
                ww, wh = (1.4, 1.1) if f == 0 else (1.2, 0.95)
                objs.append(box(name + '_fr', (x, y, z), (ww + 0.08, 0.05, wh + 0.08), frame, c))
                objs.append(box(name + '_gl', (x, y + side * 0.02, z), (ww, 0.04, wh), glass, c))
                objs.append(box(name + '_mull', (x, y + side * 0.04, z), (0.03, 0.03, wh), frame, c))
                if rnd.random() < 0.5:
                    objs.append(box(name + '_cu', (x - ww * 0.3, y - side * 0.01, z), (ww * 0.35, 0.02, wh * 0.95), curt, c))
    if floors == 2:   # balcony on the front
        objs.append(box(name + '_balc', (cx - w * 0.15, cy + fy * (d / 2 + 0.45), 2.9), (w * 0.5, 0.9, 0.12), frame, c))
        for i in range(9):
            objs.append(box(name + '_rail', (cx - w * 0.15 - w * 0.25 + i * w * 0.0625, cy + fy * (d / 2 + 0.88), 3.35), (0.03, 0.03, 0.9), frame, c))
        objs.append(box(name + '_railt', (cx - w * 0.15, cy + fy * (d / 2 + 0.88), 3.8), (w * 0.5, 0.05, 0.05), frame, c))
    # air-con outdoor unit (Poly Haven exterior_aircon_unit, CC0)
    r, _ = props_ph('exterior_aircon_unit', c, (cx + w / 2 + 0.35, cy + rnd.uniform(-1, 1), 0.0), -math.pi / 2)
    return objs

def props_ph(asset, c, loc, rot):
    return import_gltf(f'{PH}/{asset}/{asset}.gltf', c=c, loc=loc, rot_z=rot, name=asset)

def block_wall(name, x0, y0, x1, y1, c, h=1.2):
    m = tex('blockwall', 'concrete_tiles' if os.path.exists(PH + '/concrete_tiles') else 'grey_tiles', 1.2, 'world', tint=(0.75, 0.74, 0.7))
    L = math.hypot(x1 - x0, y1 - y0); ang = math.atan2(y1 - y0, x1 - x0)
    return box(name, ((x0 + x1) / 2, (y0 + y1) / 2, h / 2), (L, 0.15, h), m, c, rot_z=ang)

def town(c, seed=3):
    """a quiet Fukuoka suburb street, 2008. The man's house sits at TOWN_AT, front door facing -Y (the street)."""
    import random; rnd = random.Random(seed)
    T = TOWN_AT
    road = tex('road', 'asphalt_02', 0.35, 'world', tint=(0.75, 0.75, 0.75))
    lot = tex('lot', 'concrete_tiles', 0.5, 'world', tint=(0.55, 0.56, 0.57))
    box('ground', T + Vector((0, 0, -0.06)), (200, 200, 0.06), lot, c)
    box('road', T + Vector((0, -6.0, -0.02)), (200, 4.5, 0.04), road, c)
    box('road2', T + Vector((0, 15.5, -0.02)), (200, 4.0, 0.04), road, c)
    box('cross_road', T + Vector((14.0, 0, -0.021)), (4.0, 200, 0.04), road, c)
    for s_ in (-1, 1):
        box(f'line{s_}', T + Vector((0, -6.0 + s_ * 2.05, 0.002)), (200, 0.1, 0.004), flat('line', (0.9, 0.9, 0.88), 0.6), c)
    houses = {}
    houses['man'] = jp_house('man_house', T.x, T.y, 7.0, 6.0, 1, c, (0.93, 0.9, 0.84), (0.42, 0.44, 0.5), rnd)
    door_mat = tex('door_wood', 'japanese_cedar_planks', 1.5, 'object', tint=(0.6, 0.45, 0.3), rough=0.45)
    box('man_house_door', T + Vector((1.7, -3.02, 1.02)), (0.9, 0.05, 2.04), door_mat, c)
    box('man_house_doorframe', T + Vector((1.7, -3.0, 1.05)), (1.05, 0.03, 2.15), flat('door_frame', (0.12, 0.09, 0.07), 0.5), c)
    box('man_house_handle', T + Vector((2.0, -3.06, 1.0)), (0.12, 0.02, 0.025), flat('chrome', (0.8, 0.8, 0.8), 0.2, 1.0), c)
    box('man_house_lamp', T + Vector((2.35, -3.04, 2.15)), (0.14, 0.06, 0.2), flat('porch', (1, 0.9, 0.7), emit=(1, 0.85, 0.6), estr=2), c)
    box('man_step', T + Vector((1.7, -3.3, 0.06)), (1.3, 0.6, 0.12), tex('step', 'grey_tiles', 2.0, 'world'), c)
    box('man_path', T + Vector((1.7, -3.65, 0.01)), (1.2, 0.5, 0.02), tex('step', 'grey_tiles', 2.0, 'world'), c)
    block_wall('mw1', T.x - 4.5, T.y - 3.9, T.x + 0.9, T.y - 3.9, c)
    block_wall('mw2', T.x + 2.5, T.y - 3.9, T.x + 4.5, T.y - 3.9, c)
    i = 0
    for yy, front in ((0.0, -1), (-12.5, 1), (10.0, 1), (23.0, -1), (-24.0, -1)):
        x = -60.0
        while x < 60:
            w = rnd.uniform(6.5, 8.5); d = rnd.uniform(6, 7.5)
            xx = x + w / 2
            x += w + rnd.uniform(1.2, 2.5)
            if yy == 0.0 and abs(xx) < 6: continue
            if abs(xx - 14) < 6: continue                     # cross road
            fl = rnd.choice([1, 2, 2, 2])
            tint = rnd.choice([(0.95, 0.93, 0.88), (0.88, 0.86, 0.8), (0.82, 0.8, 0.75), (0.93, 0.9, 0.86), (0.78, 0.74, 0.66)])
            rt = rnd.choice([(0.42, 0.44, 0.5), (0.3, 0.32, 0.38), (0.5, 0.42, 0.38), (0.36, 0.4, 0.46)])
            objs = jp_house(f'h{i}', T.x + xx, T.y + yy, w, d, fl, c, tint, rt, rnd, fy=front)
            yw = T.y + yy + front * (d / 2 + 0.9)
            if abs(yy) < 13: block_wall(f'bw{i}', T.x + xx - w / 2, yw, T.x + xx + w / 2 - 1.4, yw, c)
            i += 1
    for xx in (-22, -4.5, 13, 30):
        props.ph_model('modular_electricity_poles', c=c, loc=T + Vector((xx, -8.5, 0)), name=f'pole{xx}')
    for xx, yy in ((-13, -1.5), (5.5, 1.5), (-30, -13), (23, -14), (-5, 10.5), (31, 9)):
        props.ph_model('tree_small_02', c=c, loc=T + Vector((xx, yy, 0)), scale=0.8, name=f'tree{xx}')
    return houses

def bathroom(c):
    root, new = import_gltf(REPO + '/assets/buildings/bathroom_interior/scene.gltf', c=c, name='bathroom')
    root.location = BATH_AT
    return root, new
