"""scene 2B stills checkpoint: key framings of every shot, cast sheet, props sheet - raw and PS1.
usage: python still2b.py -- OUT WHAT MODE    WHAT in city | brain | cast | props ; MODE raw | ps1"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from build2b import *
from cast34 import load_role
import mocap
args = sys.argv[sys.argv.index('--') + 1:]; OUT, WHAT, MODE = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 24
F = 30   # pose frame
dg = lambda: bpy.context.evaluated_depsgraph_get()
def down(x, y, z=30.0):
    h = sc.ray_cast(dg(), Vector((x, y, z)), Vector((0, 0, -1))); return h[1].z if h[0] else 0.0
def ss(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def bone(arm, c): return [b.name for b in arm.pose.bones if mocap.canonical(b.name) == c][0]
def wpos(arm, c, tail=False):
    pb = arm.pose.bones[bone(arm, c)]; return arm.matrix_world @ (pb.tail if tail else pb.head)
def clip(name, a, b, **kw):
    def f():
        q = mocap.Sequence(fps=24); q.add(name, start=a, end=b, **kw); return q
    return f
def put_char(role_or_arm, seq_fn, at, fwd, floor_z):
    arm, ms, ex = load_role(role_or_arm) if isinstance(role_or_arm, str) else role_or_arm
    apply_facing(arm, seq_fn, 1, at, fwd, floor_z); upright(arm, range(1, F + 12))
    sc.frame_set(F); lo, hi = eval_bbox(ms)
    return arm, ms, ex, round(hi.z - lo.z, 3)
def fist(arm, side='Right'):
    for n in [b.name for b in arm.pose.bones if ('Fingers_' + side[0]) in b.name or (side + 'Hand' in b.name and b.name != bone(arm, side + 'Hand'))]:
        b_ = arm.pose.bones[n]; b_.rotation_mode = 'XYZ'; b_.rotation_euler = (math.radians(65), 0, 0)
def ik(arm, side, target, pole):
    fa = bone(arm, side + 'ForeArm'); t = bpy.data.objects.new('IKT', None); p = bpy.data.objects.new('IKP', None)
    for o in (t, p): sc.collection.objects.link(o)
    t.location = target; p.location = pole
    c = arm.pose.bones[fa].constraints.new('IK'); c.target = t; c.pole_target = p; c.chain_count = 2; c.pole_angle = math.radians(-90)
    bpy.context.view_layer.update(); return c
shots = []    # (name, cam_loc, look, lens)
props_ps1 = []

def daylight():
    world((0.62, 0.72, 0.9), 0.9); sun((48, 0, 160), 3.2, (1.0, 0.93, 0.82))

if WHAT == 'city':
    city = build_city(); bath = bath_in_building(); facade_window_glass(city['set'], bath['win_box'])
    leaves = split_front_door(city['set'])
    R = bath['R']
    # ---------- shot 1 start: him in the bathroom brushing, grinning, facing the open window ----------
    bfz = down(-0.88, -2.0, 6.5)
    you = load_role('you')
    arm, ms, ex, h_you = put_char(you, clip('drink_coffee', 1.25, 4.4), (-0.88, -1.95), (0, -1, 0), bfz)
    side, fwd, hip = body_axes(arm, F)
    hb = arm.pose.bones[bone(arm, 'Head')]; mouth = arm.matrix_world @ (hb.head + (hb.tail - hb.head) * 0.25) + fwd * 0.1 + Vector((0, 0, -0.035))
    ik(arm, 'Right', mouth + side * 0.16 + Vector((0, 0, -0.02)), mouth + side * 0.7 + Vector((0, 0, -0.15)) - fwd * 0.1)
    fist(arm); sc.frame_set(F)
    tb = make_toothbrush('TB'); hp = wpos(arm, 'RightHand'); ht = wpos(arm, 'RightHand', True)
    grip = hp + (ht - hp) * 0.5; x = -side; z = -fwd; y = z.cross(x)
    tb.matrix_world = Matrix.Translation(grip + side * 0.04) @ Matrix((x, y, z)).transposed().to_4x4(); props_ps1.append(tb)
    faces.key(ms, F, 'big grin')
    H = wpos(arm, 'Head')
    shots.append(('s1a_face', H + Vector((0.05, -0.55, 0.06)), H + Vector((0, 0, 0.02)), 30))
    shots.append(('s1b_window', H + Vector((0.0, -2.2, 0.15)), H + Vector((0, 0, 0)), 30))
    # ---------- shot 1 end: crane up over the street, the dumb things ----------
    gz = 0.035
    lp, lpp = make_lamp_post('LAMPPOST', (6.0, -13.9, gz), 0.0); props_ps1 += lpp
    walker = put_char('driver_red', clip('walk', 0.4, 2.0), (5.25, -13.0), (1, 0, 0), gz)       # walks into the lamp post
    car_h = load_car('coupe66', 'CAR_HOSE', color=(0.75, 0.2, 0.15), loc=(-9.0, -21.3, 0.012), heading=math.radians(-90))
    hoser = put_char('driver_brown', clip('idle_still', 0.5, 3.0), (-9.0, -23.7), (0, 1, 0), gz)
    a2 = hoser[0]; s2, f2, h2 = body_axes(a2, F)
    noz = wpos(a2, 'RightShoulder') + f2 * 0.45 + Vector((0, 0, -0.22))
    ik(a2, 'Right', noz, h2 + s2 * 0.6 + Vector((0, 0, 0.2)) - f2 * 0.2); fist(a2); sc.frame_set(F)
    hand = wpos(a2, 'RightHand'); handt = wpos(a2, 'RightHand', True)
    tip = hand + (handt - hand) * 0.6 + f2 * 0.05
    hose, nz = make_hose('HOSE', [(-10.4, -26.45, 0.55), (-10.4, -26.3, 0.04), (-10.2, -25.2, 0.04), (-9.6, -24.4, 0.04), (-9.3, -24.0, 0.3), (tip.x - f2.x * 0.12, tip.y - f2.y * 0.12, tip.z - 0.06), tuple(tip)])
    stream = make_water_stream('WATER', tip + f2 * 0.13, f2 + Vector((0, 0, 0.35)), 4.0)
    dogw = put_char('driver_rlp', clip('walk_stumble', 0.3, 2.2), (-14.0, -12.8), (1, 0, 0), gz)   # the dog walks HIM
    dog = build34._import(A + '/animals/german_shepherd/German_Shepherd.usdz')
    dogm = [o for o in dog if o.type == 'MESH']; droot = build._root(dog, 'DOG', 1.0)
    lo, hi = bbox(dogm); s_ = 0.62 / (hi.z - lo.z); droot.scale = (s_,) * 3; bpy.context.view_layer.update()
    lo, hi = bbox(dogm); droot.location += Vector((-11.9 - (lo.x + hi.x) / 2, -12.8 - (lo.y + hi.y) / 2, gz - lo.z)); bpy.context.view_layer.update()
    lo, hi = bbox(dogm); print('DOG', lo, hi)
    traffic = [load_car('wagon', 'CAR_T1', color=(0.2, 0.35, 0.7), loc=(12.0, -16.6, 0.012), heading=math.radians(-90)),
               load_car('coupe2', 'CAR_T2', color=(0.85, 0.8, 0.3), loc=(-22.0, -20.4, 0.012), heading=math.radians(90))]
    shots.append(('s1c_aerial', Vector((-4.0, -2.0, 21.0)), Vector((-2.0, -17.5, 0.0)), 22))
    # ---------- shot 3: bathroom door (bonk on the door frame) ----------
    shots.append(('s3_bathdoor', R @ Vector((3.0, 2.6, 1.6)), R @ Vector((4.97, 3.0, 1.4)), 18))
    # ---------- shot 4: over the shoulder at the front door -> the street ----------
    for hgn, o in leaves: hgn.rotation_euler.z = math.radians(-82 if hgn.name.endswith('L') else 82)
    you4 = load_role('you')
    a4, m4, e4, _ = put_char(you4, clip('idle_still', 0.5, 3.0), (-0.95, -1.75), (0, -1, 0), 0.03)
    sidecar = load_car('wagon', 'CAR_SIDEWALK', color=(0.25, 0.55, 0.3), loc=(-6.5, -12.4, 0.035), heading=math.radians(-90))
    conem = put_char('driver_blue', clip('walk', 0.4, 2.0), (3.6, -11.6), (-1, 0, 0), gz)
    sc.frame_set(F); hl, hh = eval_bbox(conem[1])
    cone, cparts = make_cone('CONE_HAT', 0.46); hc = wpos(conem[0], 'Head')
    cone.location = (hc.x, hc.y, hh.z - 0.46 * 0.42); props_ps1 += cparts
    H4 = wpos(a4, 'Head')
    shots.append(('s4_door', H4 + Vector((0.32, 1.05, 0.12)), Vector((-1.6, -13.0, 1.2)), 22))
    print('HEIGHTS you', h_you, 'lamp', walker[3], 'hose', hoser[3], 'dogwalker', dogw[3], 'cone', conem[3])
    daylight()
    area(tuple(R @ Vector((3.7, 3.7, 2.6))), (0, 0, 0), 1.6, 90, (1.0, 0.93, 0.85))
    area(tuple(R @ Vector((3.6, 2.6, 1.8))), (0, 0, 0), 0.6, 0, (1, 1, 1))
    allsets = city
elif WHAT == 'brain':
    bath = bath_in_building(window_frame=False)
    you = load_role('you'); bfz = down(-0.88, -2.0, 6.5)
    arm, ms, ex, _ = put_char(you, clip('idle_still', 0.5, 3.0), (-0.88, -1.95), (0, -1, 0), bfz)
    sc.frame_set(F); faces.key(ms, F, 'big grin')
    hb = arm.pose.bones[bone(arm, 'Head')]; Hh = arm.matrix_world @ hb.head; Ht = arm.matrix_world @ hb.tail
    up = (Ht - Hh).normalized(); centre = Hh + up * 0.085 + Vector((0, -0.01, 0))
    xray_head(ms)
    sk = make_skull('SKULL', 0.155); sk.location = centre + Vector((0, -0.005, 0)); sk.rotation_euler.z = 0
    br, bparts = make_brain('BRAIN', 0.15); br.location = centre + Vector((0, 0.0, 0.012)); br.rotation_euler.z = math.radians(180)
    br2, bparts2 = make_brain('PEANUT', 0.15); br2.scale = (0.2,) * 3; br2.location = centre + Vector((0.01, 0.0, -0.045)); br2.rotation_euler = (0.4, 0.3, math.radians(200))
    for o in bparts2: o.hide_render = True
    world((0.02, 0.04, 0.09), 1.0); area(tuple(centre + Vector((0.4, -0.6, 0.5))), (50, 0, 30), 1.0, 60, (0.9, 0.95, 1.0))
    area(tuple(centre + Vector((-0.3, 0.6, 0.2))), (-100, 0, 0), 1.0, 40, (0.6, 0.8, 1.0))
    for o in bath['set']: o.hide_render = True
    shots.append(('s2a_brain', centre + Vector((0.12, -0.5, 0.04)), centre, 50))
    props_ps1 += bparts + bparts2 + [sk]
    allsets = None
elif WHAT in ('cast', 'props'):
    fl = mat('floor', (0.35, 0.33, 0.3), rough=0.8); bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(fl)
    if WHAT == 'cast':
        roles = [('you', 'You (psx_walk_cycle_man)'), ('driver_red', 'lamp-post walker'), ('driver_brown', 'hose man'), ('driver_rlp', 'dog walker'), ('driver_blue', 'cone-hat man')]
        for i, (r, _) in enumerate(roles):
            x = (i - 2) * 0.95
            arm, ms, ex, h = put_char(r, clip('idle_still', 0.5, 3.0), (x, 0.0), (0, -1, 0), 0.0); print('HEIGHT', r, h)
            if r == 'driver_blue':
                hl, hh = eval_bbox(ms); c, cp = make_cone('CONE_HAT', 0.46); hc = wpos(arm, 'Head'); c.location = (hc.x, hc.y, hh.z - 0.46 * 0.42); props_ps1 += cp
        dog = build34._import(A + '/animals/german_shepherd/German_Shepherd.usdz'); dogm = [o for o in dog if o.type == 'MESH']; droot = build._root(dog, 'DOG', 1.0)
        lo, hi = bbox(dogm); s_ = 0.62 / (hi.z - lo.z); droot.scale = (s_,) * 3; bpy.context.view_layer.update()
        lo, hi = bbox(dogm); droot.location += Vector((3.0 - (lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)); droot.rotation_euler.z = 0.6
        shots.append(('cast_front', Vector((0.4, -7.2, 1.05)), Vector((0.4, 0, 0.9)), 32))
    else:
        lp, lpp = make_lamp_post('LAMPPOST', (-2.0, 0.6, 0.0)); c, cp = make_cone('CONE', 0.7); c.location = (-0.6, 0, 0)
        hose, nz = make_hose('HOSE', [(-0.1, 0.4, 0.02), (0.3, 0.2, 0.02), (0.5, -0.1, 0.02), (0.3, -0.3, 0.02), (0.1, -0.2, 0.02), (0.2, 0.05, 0.02), (0.5, 0.1, 0.25), (0.6, 0.1, 0.5)])
        br, bp = make_brain('BRAIN', 0.15); br.location = (1.1, 0, 0.12)
        br2, bp2 = make_brain('PEANUT', 0.15); br2.scale = (0.2,) * 3; br2.location = (1.4, 0, 0.03)
        sk = make_skull('SKULL', 0.155); sk.location = (1.8, 0, 0.12)
        props_ps1 += lpp + cp + bp + bp2 + [sk, nz]
        shots.append(('props', Vector((0.0, -4.2, 1.5)), Vector((0.0, 0, 0.9)), 30))
        shots.append(('props_close', Vector((1.4, -0.75, 0.45)), Vector((1.45, 0, 0.1)), 40))
    world((0.6, 0.68, 0.8), 0.7); sun((50, 0, 30), 2.5); area((0, -3, 3), (40, 0, 0), 5, 300)
    allsets = None

sc.frame_set(F)
if MODE == 'ps1':
    if allsets: city_ps1(allsets)
    ps1.textures(props_ps1, 32)
for name, loc, look, lens in shots:
    camera(tuple(loc), tuple(look), lens); sc.frame_set(F)
    if MODE == 'raw': render(f'{OUT}/{name}_raw.png', 960, 540, 16)
    else:
        render(f'{OUT}/{name}_lo.png', 480, 270, 16); ps1.post(f'{OUT}/{name}_lo.png', f'{OUT}/{name}_ps1.png', (960, 540))
os._exit(0)
