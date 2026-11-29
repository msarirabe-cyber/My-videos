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
    res.M = hp.upright(res.T, res.M, res.hips)        # owner rule: no sideways lean, ever
    rewrite(res)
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


def soap_mat():
    m = bpy.data.materials.get('Soap')
    if m:
        return m
    m = bpy.data.materials.new('Soap'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.05, 0.22, 0.85, 1)
    b.inputs['Roughness'].default_value = 0.05
    b.inputs['Transmission Weight'].default_value = 0.55
    b.inputs['IOR'].default_value = 1.4
    b.inputs['Coat Weight'].default_value = 0.6
    return m


def head_hit(meshes, p, d=(0, 0, -1)):
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); best = None
    for o in meshes:
        e = o.evaluated_get(dg); t = BVHTree.FromObject(e, dg)
        inv = e.matrix_world.inverted()
        h = t.ray_cast(inv @ Vector(p), (inv.to_3x3() @ Vector(d)).normalized())
        if h[0] is not None:
            w = e.matrix_world @ h[0]; n = (e.matrix_world.to_3x3() @ h[1]).normalized()
            if best is None or (w - Vector(p)).length < (best[0] - Vector(p)).length:
                best = (w, n)
    return best


def soap(cap, meshes):
    """thick blue stream from the spout onto his hair + gel running down the
    hair and over the ears/neck (blobs sit ON the surface, slightly sunk 1 mm)"""
    import bmesh
    hit = head_hit(meshes, cap + Vector((0, 0, -0.005)))
    end = hit[0] if hit else cap + Vector((0, 0, -0.06))
    cu = bpy.data.curves.new('SoapStream', 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(1)
    for bp, p, r in zip(sp.bezier_points, (cap, end), (1.0, 1.6)):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'; bp.radius = r
    cu.bevel_depth = 0.006; cu.bevel_resolution = 4; cu.use_fill_caps = True
    st = bpy.data.objects.new('SoapStream', cu); bpy.context.scene.collection.objects.link(st)
    st.data.materials.append(soap_mat())
    objs = [st]
    # gel puddle + runs: sample points around the impact, project onto the hair/face surface
    rng = np.random.default_rng(5)
    for k in range(10):
        ang = rng.uniform(0, 2 * math.pi); r = rng.uniform(0.0, 0.045)
        probe = Vector(end) + Vector((math.cos(ang) * r, math.sin(ang) * r, 0.25))
        h = head_hit(meshes, probe)
        if not h or h[0].z < end.z - 0.16:
            continue
        p, n = h
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=p + n * 0.002)
        o = bpy.context.object; o.name = 'SoapGel'
        s = rng.uniform(0.012, 0.022)
        o.scale = (s, s, s * 0.35)
        o.rotation_euler = Vector((0, 0, 1)).rotation_difference(n).to_euler()
        if False:
            o.scale = (s * 0.7, s * 0.7, s * 0.3); o.scale.y *= 2.5
        o.data.materials.append(soap_mat()); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
        objs.append(o)
    return objs


def bottle():
    """he holds the jug almost on its side just above/in front of his forehead,
    palms flat on its two sides, fingers wrapped round it (stopped at the surface),
    spout tipped back so the soap lands on his front hair"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    park.build(light='evening', ambulance=False)
    a = chars.make_idiot()
    at = np.array([-0.6, -2.0])
    res = still_pose(a[0], a[1], tuple(at), -90)          # faces -X
    T = res.T; F = range(len(res.M)); f = FR - 1
    res.M = hp.tilt_head_back(T, res.M, res.hips, F, -28)   # bows his head forward to pour onto it
    for sd in ('Left', 'Right'):
        res.M = hp.shrug(T, res.M, res.hips, sd, F, 32)
    rewrite(res); bpy.context.scene.frame_set(FR)
    top = np.array(crown(a[2]))
    half = 0.106 / 2
    fwd = np.array([-0.45, 0.0, 0.89]); fwd /= np.linalg.norm(fwd)   # fingers point forward-up
    P0 = mocap.target_fk(T, res.M, res.hips)[f]
    L = np.linalg.norm(T.H[T.j('LeftForeArm')] - T.H[T.j('LeftArm')]) + np.linalg.norm(T.H[T.j('LeftHand')] - T.H[T.j('LeftForeArm')])

    def wrists(C):
        out = {}
        for sd, sy in (('Left', -1), ('Right', 1)):
            palm_c = C + np.array([0, sy * (half + 0.001), 0])
            out[sd] = palm_c - fwd * 0.045 + np.array([0, sy * 0.014, 0])
        return out
    headm_all = [o for o in a[2] if o.data.materials and any(k in o.data.materials[0].name for k in ('Skin', 'Hair'))]
    hairm = [o for o in a[2] if o.data.materials and 'Hair' in o.data.materials[0].name]
    skinm = [o for o in a[2] if o.data.materials and 'Skin' in o.data.materials[0].name]
    cap_l = np.array([0.056, 0.0, 0.29]); cen_l = np.array([-0.005, 0.0, 0.15])
    # search: highest reachable jug centre + steepest pour whose stream lands on HAIR
    # (not the face) with the spout >= 2.5 cm above it
    C = None; tilt = None; dbg = []
    headpts = body_pts(hairm + skinm)
    jlo = np.array([-0.115, -0.053, 0.0]) - 0.012; jhi = np.array([0.105, 0.053, 0.30]) + 0.012   # jug box + 1.2 cm

    def jug_hits_head(Ct, t):
        Rt = np.array(Matrix.Rotation(math.radians(t), 3, 'Y'))
        loc = (headpts - Ct) @ Rt + cen_l                     # head points in jug-local coords
        return bool(np.any(np.all((loc > jlo) & (loc < jhi), axis=1)))
    for dz in np.arange(0.14, -0.06, -0.01):
        for dx in (0.03, 0.0, -0.03, -0.06, -0.09, -0.12):
            Ct = top + np.array([dx, 0.0, dz])
            w = wrists(Ct)
            if not all(np.linalg.norm(w[sd] - P0[T.j(sd + 'Arm')]) < 0.99 * L for sd in w):
                continue
            for t in range(130, 95, -5):
                Rt = np.array(Matrix.Rotation(math.radians(t), 3, 'Y'))
                cap = Ct + Rt @ (cap_l - cen_l)
                hh = head_hit(hairm, Vector(cap) + Vector((0, 0, 0.5)))
                hs = head_hit(skinm, Vector(cap) + Vector((0, 0, 0.5)))
                if hh is None or (hs is not None and hs[0].z > hh[0].z):
                    dbg.append(('face', round(dz, 2), dx, t)); continue
                dbg.append(('hair', round(dz, 2), dx, t, round(float(cap[2] - hh[0].z), 3)))
                if cap[2] - hh[0].z < 0.018 or jug_hits_head(Ct, t):
                    continue
                C, tilt = Ct, t; break
            if C is not None:
                break
        if C is not None:
            break
    if C is None:
        hs_ = [d for d in dbg if d[0] == 'hair']
        print('NOFIT reach-ok', len(dbg), 'hair', len(hs_), 'best', sorted(hs_, key=lambda d: -d[4])[:5], 'top', np.round(top, 3), 'reach', [d for d in dbg[:3]])
    print('JUG C-top', np.round(C - top, 3), 'tilt', tilt)
    for sd, sy in (('Left', -1), ('Right', 1)):             # facing -X: left hand on -Y
        wrist = wrists(C)[sd]
        res.M = hp.reach(T, res.M, res.hips, sd, wrist, pole=P0[T.j(sd + 'Arm')] + np.array([0.1, sy * 0.6, -0.25]))
        res.M = hp.set_hand(T, res.M, sd, F, fwd, np.array([0, -sy * 1.0, 0]))
    # put the jug exactly between the palms the arms actually reached
    pl, nl = hp.palm_point(T, res.M, res.hips, 'Left', f)
    pr, nr = hp.palm_point(T, res.M, res.hips, 'Right', f)
    mid = (pl + pr) / 2
    print('PALM GAP', round(float(np.linalg.norm(pl - pr)), 3), 'want', round(2 * half, 3), 'mid-C', np.round(mid - C, 3))
    jug, jms = props.detergent()
    R = Matrix.Rotation(math.radians(tilt or 95), 4, 'Y')
    centre_local = Vector((-0.005, 0.0, 0.15))
    yaxis = Vector(pr - pl).normalized()                   # jug thickness along the palm-to-palm line
    Rj = Vector((0, 1, 0)).rotation_difference(yaxis).to_matrix().to_4x4() @ R
    jug.matrix_world = Matrix.Translation(Vector(mid) - (Rj @ centre_local)) @ Rj
    sc = float(np.linalg.norm(pl - pr)) / (2 * half)
    if sc < 1.0:                                           # palms closer than the jug: widen hands, never squash
        print('WARN palms too close', sc)
    bpy.context.view_layer.update()
    body = [o for o in jms if o.data.polygons]
    jmesh = max(body, key=lambda o: len(o.data.polygons))
    # single still frame from here on; fit both hands to the real jug surface
    res.M = res.M[f:f + 1].copy(); res.hips = res.hips[f:f + 1].copy()
    write = lambda: mocap.write_action(T, res.M, res.hips, FR, res.action.name)
    write()
    for sd, push in (('Left', (0, -1, 0)), ('Right', (0, 1, 0))):
        d = hp.fit_hold(T, res, sd, jmesh, push, FR, write)
        print('FIT', sd, 'min clearance', round(float(d), 4))
    rewrite(res); bpy.context.scene.frame_set(FR)
    gl = [o for o in a[2] if o.data.materials and 'IdiotGloves' in [m.name for m in o.data.materials if m]]
    gp = body_pts(a[2])
    for sd in ('Left', 'Right'):
        pp, _ = hp.palm_point(T, res.M, res.hips, sd, 0)
        P = mocap.target_fk(T, res.M, res.hips)[0]
        near = gp[np.linalg.norm(gp - P[T.j(sd + 'Hand')], axis=1) < 0.12]
        print('DBG', sd, 'fk_hand', np.round(P[T.j(sd + 'Hand')], 3), 'palm', np.round(pp, 3), 'mesh_near_mean', np.round(near.mean(0), 3), len(near))
    # scripted check: body vertices inside the jug (signed distance < 0)
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    e = jmesh.evaluated_get(dg); tree = BVHTree.FromObject(e, dg)
    mwj = np.array(e.matrix_world); mwi = np.linalg.inv(mwj)
    lo, hi = props._world_pts(jmesh).min(0) - 0.01, props._world_pts(jmesh).max(0) + 0.01
    for o in a[2]:
        P = body_pts([o]); P = P[np.all((P > lo) & (P < hi), axis=1)]
        sd = np.array([hp._signed(tree, mwi, mwj, q) for q in P]) if len(P) else np.zeros(0)
        print('PEN', o.data.materials[0].name if o.data.materials else o.name, 'near', len(P), 'inside', int((sd < -0.001).sum()), 'worst', round(float(sd.min()), 4) if len(sd) else None)
    for o in []:
        Pj = props._world_pts(o); print('DBG jugmesh', o.name, np.round(Pj.min(0), 3), np.round(Pj.max(0), 3), 'parent', o.parent.name, 'mpi', np.round(np.array(o.matrix_parent_inverse)[:3, 3], 3), 'loc', tuple(round(x, 3) for x in o.location), tuple(round(x, 2) for x in o.rotation_euler))
    print('DBG jug centre', np.round(np.array(jug.matrix_world @ Vector((-0.005, 0, 0.15))), 3), 'mid', np.round(mid, 3))
    headm = [o for o in a[2] if o.data.materials and 'Hair' in o.data.materials[0].name]
    cap_w = jug.matrix_world @ Vector((0.056, 0.0, 0.29))
    soap(cap_w, headm)
    c = Vector(top) + Vector((-0.12, 0, -0.04))
    camera(c + Vector((-1.15, -0.6, -0.25)), c, 40)
    render(OUT + '_bottle.png', SAMPLES)
    camera(Vector(mid) + Vector((0.05, -0.75, 0.02)), Vector(mid), 50)
    render(OUT + '_bottle_hands.png', SAMPLES)
    camera(Vector(mid) + Vector((-0.9, -0.05, -0.15)), Vector(mid) + Vector((0, 0, -0.12)), 45)
    render(OUT + '_bottle_front.png', SAMPLES)
    camera(Vector((at[0] - 2.3, at[1] - 2.8, 1.3)), Vector((at[0], at[1], 1.2)), 30)
    render(OUT + '_bottle_wide.png', SAMPLES)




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
    res.M = hp.upright(T, res.M, res.hips); rewrite(res)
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


if __name__ == '__main__' or True:
    for name, fn in (('shake', shake), ('bottle', bottle), ('wedged', wedged)):
        if WHICH in (name, 'all'):
            fn()
