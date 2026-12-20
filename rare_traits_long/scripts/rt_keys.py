"""rare_traits_long - key-shot stills (wide 16:9) for Solo's OK, before any animation.
   blender: python rt_keys.py -- <out_dir> <shot> [W H SAMP]
   shots: num25 (the "1 in 25" number rising behind the tall man, then standing over the 25)
          opening (the long line of people, Jake at its front)   tooth (Jake's open mouth, a back tooth missing)"""
import bpy, sys, os, math, time, random
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'rare_traits_long/scripts', REPO + 'blue_eyes_short/scripts', REPO + 'one_in_a_million_short/scripts',
                REPO + 'walmart_short/scripts', REPO + 'mocap']
import om_common as C, be_set, mocap, rt_cast, rt_numbers as NUM
import om_crowd as CR
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
OUT, SHOT = a[0], a[1]
W, H, SAMP = (int(a[2]), int(a[3]), int(a[4])) if len(a) > 4 else (1920, 1080, 24)
FR = 40

t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
cam = C.render_setup(W, H, SAMP); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, 120
cam.data.clip_end = 3000
be_set.build((0, -5))
print('SET', round(time.time() - t0, 1), flush=True)
import be_scene


def person(load, clip, off, at, heading):
    root, arm, ms = load()
    seq = mocap.Sequence(fps=24); seq.add(clip, start=off, end=off + 6.0, blend=0.0)
    if arm.name.startswith('Jake') or 'CC_Base_Hip' in arm.pose.bones: res = rt_cast.apply_cc(arm, seq, at, heading)
    else: res = mocap.apply(arm, seq, start_frame=1, at=at, heading=heading)
    try: be_scene.fix_knees(res)
    except Exception as e: print('knees skip', e)
    return arm, ms, res


EXTRA = [lambda: rt_cast.teen('redhair'), lambda: rt_cast.teen('donor'), lambda: rt_cast.teen('both'), lambda: rt_cast.teen('twin'),
         lambda: rt_cast.teen('nurse'), lambda: rt_cast.woman('f07'), lambda: rt_cast.woman('f03'), lambda: rt_cast.woman('f11'),
         lambda: rt_cast.woman('f12'), lambda: rt_cast.woman('blonde01')]


def protos(n_poses=2, seed=3):
    """posed static copies of the cast (collections used as instances): realistic extras, no cartoon dancer"""
    rnd = random.Random(seed); out = []
    for k, load in enumerate(EXTRA):
        root, arm, ms = load()
        for p in range(n_poses):
            CR.idle(arm, ('idle_standing', 'idle_still')[(k + p) % 2], rnd.uniform(0.5, 3.0), 4)
            sc.frame_set(2)
            coll = bpy.data.collections.new(f'proto_{k}_{p}'); CR._snapshot(ms, coll, coll.name); out.append(coll)
        for o in set(ms) | {arm, root} | set(root.children_recursive):
            if o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)
    print('PROTOS', len(out), round(time.time() - t0, 1), flush=True)
    return out


_last = [None]


def instance(protos, i, x, y, yaw, rnd):
    o = bpy.data.objects.new(f'ex_{i:03d}', None)
    while True:                                   # never the same person twice in a row
        k = rnd.randrange(len(protos))
        if _last[0] is None or k // 2 != _last[0] // 2: break
    _last[0] = k
    o.instance_type = 'COLLECTION'; o.instance_collection = protos[k]
    o.location = (x, y, 0); o.rotation_euler = (0, 0, math.radians(yaw)); sc.collection.objects.link(o)
    return o


def render(name, loc, tgt, lens, frame=FR):
    sc.frame_set(frame); C.aim(cam, loc, tgt, lens)
    sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
    print('RENDER', name, round(time.time() - t0, 1), flush=True)


if SHOT == 'num25':
    TM = (0.0, 13.0)
    person(lambda: rt_cast.teen('tall'), 'idle_standing', 0.5, TM, 0.0)
    P = protos(); rnd = random.Random(25)
    pts = CR.spots(40, -3.4, 3.4, 12.2, 16.8, spacing=0.95, keep_out=[(TM[0], TM[1], 0.8), (0.0, 11.0, 1.6)], seed=25)[:24]
    for i, (x, y) in enumerate(pts): instance(P, i, x, y, rnd.uniform(-25, 25), rnd)
    num = NUM.make('1 in 25', (0.0, 18.9, 0.0), height=4.2, yaw=0.0)   # tall enough to read over 25 heads
    NUM.key_rise(num, 20, None, rise=0.9)
    # the moment it rises (camera still close on the tall man), then standing over the 25 as the camera pulls back
    render('num25_rising', (0.9, 9.6, 1.75), (0.0, 13.0, 2.35), 28, frame=30)
    render('num25_up', (0.0, 3.2, 3.3), (0.0, 15.6, 2.0), 24, frame=FR + 10)
elif SHOT == 'opening':
    # a long queue across the sunny north side of the square, everyone facing west toward its front; Jake at the front
    J = (-11.0, 14.0)
    jarm, jms, _ = person(lambda: rt_cast.jake('Jake'), 'idle_still', 1.0, J, 270.0)
    P = protos(); rnd = random.Random(1)
    sc.frame_set(FR); bpy.context.view_layer.update()
    print('JAKE head', tuple(round(v, 2) for v in jarm.matrix_world @ jarm.pose.bones['CC_Base_Head'].matrix.translation),
          [o.name for o in jms][:3], flush=True)
    for i in range(16):
        x = J[0] + 0.85 * (i + 1) + rnd.uniform(-0.08, 0.08); y = J[1] + rnd.uniform(-0.12, 0.12)
        instance(P, i, x, y, -90.0 + rnd.uniform(-12, 12), rnd)
    render('opening_line', (5.0, 10.2, 1.8), (-7.5, 14.0, 1.35), 30)
    render('opening_jake', (-12.4, 12.1, 1.78), (-11.0, 14.0, 1.66), 30)
elif SHOT == 'tooth':
    J = (0.0, 13.0)
    arm, ms, res = person(lambda: rt_cast.jake('Jake'), 'idle_still', 1.0, J, 0.0)
    import rt_tooth
    gap = rt_tooth.pull_molar(ms, rank=int(os.environ.get('RANK', '2')))
    # the other side's rearmost lower molar (still there) mirrors the gap: the middle of the lower jaw's back row
    rt_tooth.open_wide(ms, FR, jaw_deg=24.0, amount=1.0)
    sc.frame_set(FR); bpy.context.view_layer.update()
    g = rt_tooth.posed(arm, 'CC_Base_Teeth02', gap)
    mid = rt_tooth.posed(arm, 'CC_Base_Teeth02', Vector((0.0, gap.y - 0.03, gap.z - 0.01)))   # middle of the lower arch
    head = arm.matrix_world @ arm.pose.bones['CC_Base_Head'].matrix.translation
    print('GAP', tuple(round(x, 3) for x in g), 'HEAD', tuple(round(x, 3) for x in head), flush=True)
    # close: above and in front of the chin, looking down into the open mouth at the gap
    G, FL, FU = rt_tooth.gap_view(ms)
    hb = arm.pose.bones['CC_Base_Head']; H0 = arm.matrix_world @ hb.bone.matrix_local.translation
    fwd = rt_tooth.posed(arm, 'CC_Base_Head', H0 + Vector((0, -0.1, 0))) - rt_tooth.posed(arm, 'CC_Base_Head', H0)
    lft = rt_tooth.posed(arm, 'CC_Base_Head', H0 + Vector((0.1, 0, 0))) - rt_tooth.posed(arm, 'CC_Base_Head', H0)
    fwd.normalize(); lft.normalize(); up = Vector((0, 0, 1)); side = -lft; M = (FL + FU) / 2
    print('FWD', tuple(round(x, 2) for x in fwd), flush=True)
    print('GV', tuple(round(x, 3) for x in G), tuple(round(x, 3) for x in FL), tuple(round(x, 3) for x in FU), flush=True)
    TV = os.environ.get('TV', 'a')
    VIEWS = {'g': (tuple(M + fwd * 0.16 + up * 0.06 + side * 0.03), tuple(G), 38),
             'h': (tuple(M + fwd * 0.20 + up * 0.08 + side * 0.06), tuple((G + M) / 2), 45),
             'd': (tuple(M + fwd * 0.15 + up * 0.10 + side * 0.03), tuple(G), 38),
             'e': (tuple(M + fwd * 0.17 + up * 0.13 + side * 0.05), tuple(G), 45),
             'f': (tuple(M + fwd * 0.14 + up * 0.15), tuple(G + Vector((0, 0, 0)) * 1.0), 40),'a': ((g.x - 0.05, g.y - 0.17, g.z + 0.10), (g.x - 0.004, g.y, g.z), 45),
             'b': ((g.x - 0.08, g.y - 0.14, g.z + 0.07), (g.x - 0.01, g.y + 0.005, g.z), 50),
             'c': ((mid.x - 0.03, mid.y - 0.21, mid.z + 0.075), (mid.x + 0.004, mid.y + 0.01, mid.z - 0.004), 40)}
    l, t_, ln = VIEWS[TV]
    render('tooth_close' + os.environ.get('SUF', ''), l, t_, ln)
    if os.environ.get('CLOSE_ONLY'): os._exit(0)
    render('tooth_pullback' + os.environ.get('SUF', ''), (mid.x + 1.0, mid.y - 3.4, mid.z + 0.15), (mid.x, mid.y, mid.z - 0.55), 32)
os._exit(0)
