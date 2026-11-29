"""stills-checkpoint close-ups: handshake, bottle grip, wedged in the swing
usage: python closeups.py -- WHICH SAMPLES OUTPREFIX     (WHICH = shake|bottle|wedged|all)"""
import bpy, sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import chars, props, park, handpose as hp
import mocap
from mathutils import Vector, Matrix

WHICH, SAMPLES, OUT = sys.argv[-3], int(sys.argv[-2]), sys.argv[-1]
FR = 30          # frame of the idle clip used for the pose


def still_pose(root, arm, at, heading, clip='idle_still'):
    # mocap.apply needs the rig standing at `at` already (else turned rigs land elsewhere)
    root.location = (at[0], at[1], 0); bpy.context.view_layer.update()
    seq = mocap.Sequence(fps=30); seq.add(clip, end=2.0)
    res = mocap.apply(arm, seq, at=at, heading=heading)
    return res


def rewrite(res):
    mocap.write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)


def camera(loc, target, lens):
    scn = bpy.context.scene
    cam = scn.camera
    if cam is None:
        cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam); scn.camera = cam
    cam.data.lens = lens
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def render(path, samples, w=1080, h=1920):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'; scn.cycles.samples = samples; scn.cycles.use_denoising = True
    scn.render.resolution_x = w; scn.render.resolution_y = h; scn.render.resolution_percentage = 50
    scn.view_settings.view_transform = 'AgX'; scn.render.use_motion_blur = False
    scn.frame_set(FR)
    scn.render.filepath = path; bpy.ops.render.render(write_still=True)


def shake():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    park.build(light='evening', ambulance=False)
    meet = np.array([0.6, -2.0, 1.02])            # in front of the swing, on the mulch
    a = chars.make_idiot()        # faces -Y
    b = chars.make_friend_teen(0)
    ra = still_pose(a[0], a[1], (meet[0] + 0.13, meet[1] + 0.34), 0)
    rb = still_pose(b[0], b[1], (meet[0] - 0.13, meet[1] - 0.34), 180)
    F = range(len(ra.M))
    # wrists: idiot's from +Y side, friend's from -Y side; palms face each other (x)
    for res, sy, px in ((ra, 1, 1.0), (rb, -1, -1.0)):
        T = res.T
        wrist = meet + np.array([-0.026 * px, 0.062 * sy, 0.0])
        res.M = hp.reach(T, res.M, res.hips, 'Right', wrist)
        fwd = np.array([0.25 * px, -1.0 * sy, -0.08])
        res.M = hp.set_hand(T, res.M, 'Right', F, fwd, np.array([px, 0.0, 0.0]))
        res.M = hp.curl(T, res.M, 'Right', F, (28, 40, 26), thumb=(5, 25, 18))
        rewrite(res)
        print('WRIST', np.round(hp.hand_pos(T, res.M, res.hips, 'Right')[FR - 1] - wrist, 3))
    camera(meet + np.array([0.75, -0.25, 0.20]), meet, 55)
    render(OUT + '_handshake.png', SAMPLES)
    camera(meet + np.array([2.2, -0.9, 0.55]), meet + np.array([0, 0, 0.25]), 32)
    render(OUT + '_handshake_wide.png', SAMPLES)


if WHICH in ('shake', 'all'):
    shake()


def crown(meshes):
    """highest point of the head (hair) at the current frame"""
    dg = bpy.context.evaluated_depsgraph_get()
    best = None
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.array([e.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear()
        i = co[:, 2].argmax()
        if best is None or co[i, 2] > best[2]:
            best = co[i]
    return best


def bottle():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    park.build(light='evening', ambulance=False)
    a = chars.make_idiot()
    at = np.array([0.0, -1.2])                      # ~1 m in front of the swing
    res = still_pose(a[0], a[1], tuple(at), -90)    # faces -X, side-on to a camera at -Y
    T = res.T; F = range(len(res.M))
    bpy.context.scene.frame_set(FR)
    top = crown(a[2])
    jug, jms = props.detergent()
    # jug tipped 100 deg: body held in front of/above his forehead, spout back over his crown
    R = Matrix.Rotation(math.radians(100), 4, 'Y')
    cap_local = Vector((0.075, 0.0, 0.29))
    cap_w = Vector(top) + Vector((-0.04, 0.0, 0.03))
    jug.matrix_world = Matrix.Translation(cap_w - (R @ cap_local)) @ R
    bpy.context.view_layer.update()
    J = jug.matrix_world
    grip = np.array(J @ Vector((0.0, 0.0, 0.17)))       # hands around the middle of the jug
    half = 0.053 + 0.012                                  # half thickness + palm
    for sd in ('Left', 'Right'):
        res.M = hp.shrug(T, res.M, res.hips, sd, F, 25)
    # he faces -X: his left hand is on the -Y side, right on +Y; fingers forward-up, palms in
    wl = grip + np.array([0.05, -half, -0.05]); wr = grip + np.array([0.05, half, -0.05])
    P0 = mocap.target_fk(T, res.M, res.hips)[FR - 1]
    for sd, w_ in (('Left', wl), ('Right', wr)):
        sh = P0[T.j(sd + 'Arm')]
        print('REACH', sd, 'dist', round(float(np.linalg.norm(w_ - sh)), 3))
    # elbows wide out to the sides (and a bit forward) so the arms clear the head
    res.M = hp.reach(T, res.M, res.hips, 'Left', wl, pole=P0[T.j('Left' + 'Arm')] + np.array([-0.1, -0.6, -0.1]))
    res.M = hp.reach(T, res.M, res.hips, 'Right', wr, pole=P0[T.j('Right' + 'Arm')] + np.array([-0.1, 0.6, -0.1]))
    res.M = hp.set_hand(T, res.M, 'Left', F, np.array([-0.7, 0.15, 0.7]), np.array([0, 1.0, 0]))
    res.M = hp.set_hand(T, res.M, 'Right', F, np.array([-0.7, -0.15, 0.7]), np.array([0, -1.0, 0]))
    res.M = hp.curl(T, res.M, 'Left', F, (20, 25, 15), thumb=(5, 10, 10))
    res.M = hp.curl(T, res.M, 'Right', F, (20, 25, 15), thumb=(5, 10, 10))
    rewrite(res)
    for s, tgt in (('Left', wl), ('Right', wr)):
        print('HAND', s, np.round(hp.hand_pos(T, res.M, res.hips, s)[FR - 1] - tgt, 3))
    c = Vector(top) + Vector((-0.05, 0, 0.0))
    camera(c + Vector((-0.95, -0.75, -0.15)), c, 40)
    render(OUT + '_bottle.png', SAMPLES)
    camera(Vector((at[0] - 2.2, at[1] - 2.6, 1.3)), Vector((at[0], at[1], 1.25)), 30)
    render(OUT + '_bottle_wide.png', SAMPLES)


if WHICH in ('bottle', 'all'):
    bottle()


def body_pts(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        mw = np.array(e.matrix_world)
        co = np.array([v.co for v in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]
        out.append(co); e.to_mesh_clear()
    return np.concatenate(out)


def _front_chains(sw):
    """the two chains from the bucket's FRONT eyes (-Y), ordered (+X, -X) = his (left, right)"""
    ch = sorted(sw['chains'], key=lambda o: o.matrix_world.translation.y)  # hanger y is equal; use the tip
    tips = []
    for o in sw['chains']:
        d = o.matrix_world.to_3x3() @ Vector((0, 0, -1))
        tip = o.matrix_world.translation + d * o.dimensions.z
        tips.append((tip.y, -tip.x, o))
    front = sorted(tips, key=lambda t: t[0])[:2]
    return [o for _, _, o in sorted(front, key=lambda t: t[1])]


def wedged():
    global FR
    bpy.ops.wm.read_factory_settings(use_empty=True)
    info = park.build(light='evening', ambulance=False)
    sw = info['swing']
    a = chars.make_idiot()
    a[0].location = (0, 0, 0); bpy.context.view_layer.update()
    seq = mocap.Sequence(fps=30); seq.add('get_up_from_chair', end=0.8)
    res = mocap.apply(a[1], seq, at=(0, 0), heading=0, plant_feet=False)
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    f = int(np.argmin(res.hips[:, 2])); FR = res.frames[0] + f
    # knees bent up a little more than on a chair: rotate thighs 12 deg up
    bpy.context.scene.frame_set(FR)
    pts = body_pts(a[2])
    hip = P[f, T.j('Hips')]
    jeans = [o for o in a[2] if o.data.materials and o.data.materials[0].name == 'IdiotJeans']
    jp = body_pts(jeans)
    near = jp[(jp[:, 2] < hip[2] + 0.02) & (jp[:, 1] > hip[1] - 0.10)]
    butt_z = near[:, 2].min()
    hw = near[:, 0].max() - near[:, 0].min()              # hip width (jeans)
    # thigh line -> where it crosses the bucket's front wall
    d_b = 0.30
    holes = []
    for sd in ('Left', 'Right'):
        h0 = P[f, T.j(sd + 'UpLeg')]; k0 = P[f, T.j(sd + 'Leg')]
        holes.append((h0, k0))
    print('HIPW', round(float(hw), 3), 'butt', round(float(butt_z), 3), 'hip', np.round(hip, 3))
    for h0, k0 in holes:
        print('THIGH', np.round(h0, 3), np.round(k0, 3))
    np.save('/tmp/claude-0/prev/wedge_dbg.npy', np.array([hip, *[x for hk in holes for x in hk]]))
    # bucket: inner width = hip width (tight), outer +2 x wall
    w = hw + 2 * 0.014 + 0.004
    seat_bottom = butt_z - 0.014 - 0.002 - 0.0               # floor thickness below the butt
    # move the character so his pelvis is over the bucket centre (bucket at top.x, top.y)
    top = sw['top']
    dx, dy = top.x - hip[0], top.y + 0.02 - hip[1]
    a[0].location = (dx, dy, 0.42 - seat_bottom); bpy.context.view_layer.update()
    off = np.array([dx, dy, 0.42 - seat_bottom])
    hl = []
    for h0, k0 in holes:
        h0 = h0 + off; k0 = k0 + off
        y_wall = top.y - d_b * 0.42
        t = (y_wall - h0[1]) / (k0[1] - h0[1])
        p = h0 + t * (k0 - h0)
        v = k0 - h0; tilt = math.degrees(math.atan2(-v[1], -v[2]))     # from vertical, toward -Y
        hl.append((p[0] - top.x, p[2] - 0.42, tilt))
        print('HOLE', np.round(p, 3), round(tilt, 1))
    seat = props.bucket_seat(color=sw['color'], w=w, d=d_b, holes=hl, leg_r=0.085)
    props.hang_seat(sw, seat, 0.42)
    bpy.context.view_layer.update()
    # hands wrap the two front chains at ~chest height
    res.hips = res.hips + off; res.M = res.M
    P = mocap.target_fk(T, res.M, res.hips)
    F = range(len(res.M))
    for sd, ch in zip(('Left', 'Right'), sorted([o for o in sw['chains']], key=lambda o: -o.matrix_world.translation.x)[:2] if False else _front_chains(sw)):
        p0 = np.array(ch.matrix_world.translation)
        d = np.array(ch.matrix_world.to_3x3() @ Vector((0, 0, -1)))
        L = ch.dimensions.z
        tz = 1.02
        t = (p0[2] - tz) / max(-d[2], 1e-6)
        g = p0 + d * t
        out = np.array([np.sign(g[0] - hip[0] - off[0]), 0, 0])
        wrist = g + np.array([0, 0, -0.07]) + out * 0.03
        sh = P[f, T.j(sd + 'Arm')]
        res.M = hp.reach(T, res.M, res.hips, sd, wrist, pole=sh + out * 0.5 + np.array([0, 0.3, -0.3]))
        res.M = hp.set_hand(T, res.M, sd, F, np.array([0, -0.2, 1.0]), -out + np.array([0, -0.4, 0]))
        res.M = hp.curl(T, res.M, sd, F, (60, 70, 50), thumb=(20, 40, 30))
    rewrite(res)
    a[0].location = (0, 0, 0)          # offsets now live in the action (hips)
    bpy.context.scene.frame_set(FR)
    c = Vector((top.x, top.y - 0.1, 0.75))
    camera(c + Vector((0.9, -1.4, 0.35)), c, 40)
    render(OUT + '_wedged.png', SAMPLES)
    camera(c + Vector((-1.6, -2.6, 0.6)), c + Vector((0, 0, 0.3)), 28)
    render(OUT + '_wedged_wide.png', SAMPLES)


if WHICH in ('wedged', 'all'):
    wedged()
