"""stills-checkpoint close-ups: handshake, bottle grip, wedged in the swing
usage: python closeups.py -- WHICH SAMPLES OUTPREFIX     (WHICH = shake|bottle|wedged|all)"""
import bpy, sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import chars, props, park, handpose as hp
import mocap
from mathutils import Vector, Matrix

if len(sys.argv) >= 3 and sys.argv[-3] in ('shake', 'bottle', 'wedged', 'all'):
    WHICH, SAMPLES, OUT = sys.argv[-3], int(sys.argv[-2]), sys.argv[-1]
else:                       # imported as a library (preview.py / scene.py)
    WHICH, SAMPLES, OUT = None, 16, '/tmp/cu'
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
    """SIDE POUR (owner OK'd option): he bows his head a little, holds the jug at
    his left side by the handle (left hand) with his right hand under its bottom,
    and tips it over so the spout pours onto the top of his head. Every hand is
    fitted to the real jug surface (no vertex inside); the jug clears his head."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    park.build(light='evening', ambulance=False)
    a = chars.make_idiot()
    at = np.array([-0.6, -2.0])
    res = still_pose(a[0], a[1], tuple(at), -90)          # faces -X; his left side faces the camera (-Y)
    T = res.T; F = range(len(res.M)); f = FR - 1
    res.M = hp.tilt_head_back(T, res.M, res.hips, F, -18)   # bows his head a little (level sideways)
    for sd in ('Left', 'Right'):
        res.M = hp.shrug(T, res.M, res.hips, sd, F, 22)       # shoulders lift as the arms rise
    rewrite(res); bpy.context.scene.frame_set(FR)
    top = np.array(crown(a[2]))
    hairm = [o for o in a[2] if o.data.materials and 'Hair' in o.data.materials[0].name]
    skinm = [o for o in a[2] if o.data.materials and 'Skin' in o.data.materials[0].name]
    jack = [o for o in a[2] if o.data.materials and o.data.materials[0].name == 'IdiotJacket']
    P0 = mocap.target_fk(T, res.M, res.hips)[f]
    L = np.linalg.norm(T.H[T.j('LeftForeArm')] - T.H[T.j('LeftArm')]) + np.linalg.norm(T.H[T.j('LeftHand')] - T.H[T.j('LeftForeArm')])
    headpts = body_pts(hairm + skinm)
    jp = body_pts(jack); body_y = P0[T.j('Hips')][1]
    torso = jp[(np.abs(jp[:, 1] - body_y) < 0.20) & (jp[:, 2] > P0[T.j('Hips')][2])]
    obstacles = np.concatenate([headpts, torso])
    JS = 0.72          # 1.7-litre detergent jug (21 cm tall) - the 5 l one is beyond this rig's reach
    cap_l = np.array([0.056, 0.0, 0.29]) * JS; cen_l = np.array([-0.005, 0.0, 0.15]) * JS
    handle_l = np.array([-0.072, 0.0, 0.262]) * JS; bottom_l = np.array([-0.005, 0.0, 0.0]) * JS
    BLO = np.array([-0.115, -0.053, 0.0]) * JS; BHI = np.array([0.105, 0.053, 0.30]) * JS
    jlo = BLO - 0.010; jhi = BHI + 0.010
    base = np.array(Matrix.Rotation(math.radians(90), 3, 'Z'))       # jug x (handle->cap) -> world +Y (toward his head)

    def orient(alpha):
        return np.array(Matrix.Rotation(math.radians(alpha), 3, 'X')) @ base

    best = None; cnt = {}
    def k_(n):
        cnt[n] = cnt.get(n, 0) + 1
    for alpha in range(-60, -125, -5):
        Rj = orient(alpha)
        for dy in np.arange(-0.12, -0.30, -0.02):
            for dz in np.arange(-0.14, 0.12, 0.02):
                for dx in (-0.05, -0.02, 0.01):
                    Cc = top + np.array([dx, dy, dz])
                    cap = Cc + Rj @ (cap_l - cen_l)
                    hh = head_hit(hairm, Vector(cap) + Vector((0, 0, 0.5)))
                    if hh is None:
                        k_('nohair'); continue
                    hs = head_hit(skinm, Vector(cap) + Vector((0, 0, 0.5)))
                    if hs is not None and hs[0].z > hh[0].z:
                        k_('skin'); continue
                    clr = cap[2] - hh[0].z
                    if clr < 0.02 or clr > 0.12:
                        k_('clr'); continue
                    loc = (obstacles - Cc) @ Rj + cen_l
                    if np.any(np.all((loc > jlo) & (loc < jhi), axis=1)):
                        k_('hit'); continue
                    hw = Cc + Rj @ (handle_l - cen_l)
                    rs = (P0[T.j('RightArm')] - Cc) @ Rj + cen_l          # right shoulder in jug-local
                    nl = np.clip(rs, BLO, BHI)
                    bw = Cc + Rj @ (nl - cen_l)
                    rl = np.linalg.norm(hw - P0[T.j('LeftArm')]); rr = np.linalg.norm(bw - P0[T.j('RightArm')])
                    if rl < 0.95 * L + 0.06:
                        cnt['left_ok'] = cnt.get('left_ok', 0) + 1; cnt['best_rr'] = min(cnt.get('best_rr', 9), round(float(rr), 3))
                    if max(rl, rr) > 0.95 * L + 0.06:
                        k_('reach'); cnt['best_reach'] = min(cnt.get('best_reach', 9), round(float(max(rl, rr)), 3)); continue
                    score = max(rl, rr)
                    if best is None or score < best[0]:
                        best = (score, Cc, alpha, clr, nl)
    print('CNT', cnt, 'L', round(float(L), 3))
    print('SIDE', None if best is None else (round(best[0], 3), np.round(best[1] - top, 3), best[2], round(best[3], 3)))
    _, Cc, alpha, clr, nl = best
    Rj = orient(alpha)
    jug, jms = props.detergent()
    jug.matrix_world = Matrix.Translation(Vector(Cc - Rj @ cen_l)) @ Matrix(Rj).to_4x4() @ Matrix.Scale(JS, 4)
    bpy.context.view_layer.update()
    jmesh = max(jms, key=lambda o: len(o.data.polygons))
    J = lambda v: Rj @ np.asarray(v, float)
    hw = Cc + J(handle_l - cen_l); bw = Cc + J(bottom_l - cen_l)
    # left hand: on top of the handle bar, palm down onto it, fingers across the bar (jug y)
    l_palm = -J([0, 0, 1.0]); l_fwd = J([0, 1.0, 0])
    # right hand: flat on the jug face nearest to it (palm onto that face)
    ax = np.argmax(np.abs((nl - (BLO + BHI) / 2) / ((BHI - BLO) / 2)))
    nrm_l = np.zeros(3); nrm_l[ax] = np.sign((nl - (BLO + BHI) / 2)[ax])
    r_palm = -J(nrm_l)
    r_fwd = J([1.0, 0, 0]) if ax != 0 else J([0, 0, 1.0])
    bw = Cc + J(nl - cen_l)
    wl = hw - l_palm * 0.025 - l_fwd * 0.045
    wr = bw - r_palm * 0.016 - r_fwd * 0.05
    res.M = hp.reach(T, res.M, res.hips, 'Left', wl, pole=P0[T.j('LeftArm')] + np.array([0.15, -0.5, -0.3]))
    res.M = hp.reach(T, res.M, res.hips, 'Right', wr, pole=P0[T.j('RightArm')] + np.array([-0.2, 0.3, -0.5]))
    res.M = hp.set_hand(T, res.M, 'Left', F, l_fwd, l_palm)
    res.M = hp.set_hand(T, res.M, 'Right', F, r_fwd, r_palm)
    res.M = res.M[f:f + 1].copy(); res.hips = res.hips[f:f + 1].copy()
    write = lambda: mocap.write_action(T, res.M, res.hips, FR, res.action.name)
    write()
    for sd, push in (('Left', -l_palm), ('Right', -r_palm)):
        d = hp.fit_hold(T, res, sd, jmesh, push, FR, write)
        print('FIT', sd, 'min clearance', round(float(d), 4))
    bpy.context.scene.frame_set(FR)
    # scripted check: body vertices inside the jug
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    e = jmesh.evaluated_get(dg); tree = BVHTree.FromObject(e, dg)
    mwj = np.array(e.matrix_world); mwi = np.linalg.inv(mwj)
    lo, hi = props._world_pts(jmesh).min(0) - 0.01, props._world_pts(jmesh).max(0) + 0.01
    for o in a[2]:
        P = body_pts([o]); P = P[np.all((P > lo) & (P < hi), axis=1)]
        sd = np.array([hp._signed(tree, mwi, mwj, q) for q in P]) if len(P) else np.zeros(0)
        print('PEN', o.data.materials[0].name if o.data.materials else o.name, 'inside', int((sd < -0.0005).sum()), 'worst', round(float(sd.min()), 4) if len(sd) else None)
    cap_w = Vector(tuple(Cc + J(cap_l - cen_l)))
    soap(cap_w, hairm)
    c = Vector(top) + Vector((0.0, -0.12, -0.10))
    camera(c + Vector((-0.55, -1.05, 0.05)), c, 40)
    render(OUT + '_bottle.png', SAMPLES)
    camera(c + Vector((0.05, -0.75, 0.10)), c + Vector((0, -0.05, 0.05)), 45)
    render(OUT + '_bottle_side.png', SAMPLES)
    camera(Vector((at[0] - 2.0, at[1] - 3.0, 1.3)), Vector((at[0], at[1], 1.15)), 30)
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


def tuck_jacket(jacket, seat, margin=0.02):
    """wedged rider: the jacket hem is tucked INTO the bucket - delete the hem faces that would
    drape over the rim (posed position below rim+margin inside the seat footprint)"""
    import bmesh
    dg = bpy.context.evaluated_depsgraph_get()
    e = jacket.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
    sp = np.array([seat.matrix_world @ v.co for v in seat.data.vertices])
    lo, hi = sp.min(0) - margin, sp.max(0) + margin
    rim = sp[:, 2].max()
    kill = set()
    for p in me.polygons:
        c = mw @ p.center
        if c.z < rim + margin and lo[0] < c.x < hi[0] and lo[1] < c.y < hi[1]:
            kill.add(p.index)
    e.to_mesh_clear()
    gl = [i for i, m in enumerate(jacket.data.materials) if m and m.name.startswith('IdiotGloves')]
    bm = bmesh.new(); bm.from_mesh(jacket.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill if bm.faces[i].material_index not in gl], context='FACES')
    bm.to_mesh(jacket.data); bm.free(); jacket.data.update()
    return len(kill)


def keep_outside(meshes, targets, offset=0.0012):
    """cloth/skin collision for the wedged rider: a Shrinkwrap in OUTSIDE mode per target
    (bucket, chains) on his jeans/jacket/skin - it only moves vertices that would end up
    INSIDE the target, to just outside its surface"""
    for o in meshes:
        if o.type != 'MESH':
            continue
        for t in targets:
            m = o.modifiers.new(f'out_{t.name}', 'SHRINKWRAP')
            m.target = t; m.wrap_method = 'NEAREST_SURFACEPOINT'; m.wrap_mode = 'OUTSIDE'; m.offset = offset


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
    sw['hang_half'] = float(os.environ.get('HANG', 0.62))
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
    seat = props.bucket_seat(color=sw['color'], w=w, d=d_b, holes=hl, leg_r=0.11)
    props.hang_seat(sw, seat, 0.42)
    bpy.context.view_layer.update()
    # hands wrap the two front chains at ~chest height
    res.hips = res.hips + off; res.M = res.M
    P = mocap.target_fk(T, res.M, res.hips)
    F = range(len(res.M))
    grips = []
    for sd, ch in zip(('Left', 'Right'), _front_chains(sw)):
        p0 = np.array(ch.matrix_world.translation)
        d = np.array(ch.matrix_world.to_3x3() @ Vector((0, 0, -1)))
        L = ch.dimensions.z
        tz = 1.02
        t = (p0[2] - tz) / max(-d[2], 1e-6)
        g = p0 + d * t
        out = np.array([np.sign(g[0] - hip[0] - off[0]), 0, 0])
        # real grip on a vertical chain: hand on the INSIDE of the chain, palm facing it,
        # fingers horizontal (forward) wrapping round it, elbow down and in (never across the chain)
        fwd_h = np.array([0.0, -1.0, 0.0])
        wrist = g - out * (0.006 + 0.016) - fwd_h * 0.085      # chain lies across the BASE of the fingers
        sh = P[f, T.j(sd + 'Arm')]
        res.M = hp.reach(T, res.M, res.hips, sd, wrist, pole=sh - out * 0.45 + np.array([0, -0.05, -0.55]))   # elbows in at his sides, inside the chains
        res.M = hp.set_hand(T, res.M, sd, F, fwd_h, out)
        grips.append((sd, ch, -out))
    # auto-grip on the still frame (UPDATES 2026-11-29): palm onto the chain, fingers curl until they touch
    one = type('R', (), {})(); one.T = T; one.M = res.M[f:f + 1].copy(); one.hips = res.hips[f:f + 1].copy(); one.action = res.action
    w1 = lambda: hp.write_exact(one, FR)
    w1()
    for sd, ch, push in grips:
        d = hp.fit_hold(T, one, sd, ch, push, FR, w1, clearance=0.009, curl_fingers=False)
        r = hp.grip_joints(T, one, sd, ch, FR, w1, clearance=0.007)
        w1(); bpy.context.scene.frame_set(FR)
        pb = T.arm.pose.bones[T.bnames[T.j(sd + 'HandIndex2')]]
        print('AFTERGRIP', sd, [round(x, 3) for x in pb.rotation_quaternion], 'FR', FR, 'f', f)
    for k in range(len(res.M)):
        res.M[k] = one.M[0]
    rewrite(res)
    bpy.context.scene.frame_set(FR); bpy.context.view_layer.update()
    for bn in ('LeftHandIndex1', 'LeftHandIndex2', 'LeftHandIndex3'):
        i_ = T.j(bn); pb = T.arm.pose.bones[T.bnames[i_]]
        print('FINGER', bn, T.bnames[i_], 'posed quat', [round(x, 3) for x in pb.rotation_quaternion], 'M one vs res', np.round(np.abs(one.M[0, i_] - res.M[f, i_]).max(), 4), 'frame', FR, 'act', T.arm.animation_data.action.name)
    a[0].location = (0, 0, 0)          # offsets now live in the action (hips)
    bpy.context.scene.frame_set(FR)
    bpy.context.scene.frame_set(FR)
    print('TUCK', tuck_jacket([o for o in a[2] if o.name == 'Object_17'][0], sw['seat']))
    keep_outside([o for o in a[2] if o.name in ('Object_13', 'Object_17')], [sw['seat']] + list(sw['chains']), offset=0.005)
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    def wtree(o):
        eo = o.evaluated_get(dg); me = eo.to_mesh(); mw = eo.matrix_world
        vs = [mw @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]; eo.to_mesh_clear()
        return BVHTree.FromPolygons(vs, ps)
    bt = [(o.name, wtree(o)) for o in a[2]]
    jk = body_pts([o for o in a[2] if o.name == 'Object_17'])
    for z0 in (0.8, 0.85, 0.9, 0.95, 1.0):
        band = jk[(jk[:, 2] > z0) & (jk[:, 2] < z0 + 0.05)]
        if len(band):
            print('JACKET z', z0, 'x', round(float(band[:, 0].min()), 3), round(float(band[:, 0].max()), 3), 'y', round(float(band[:, 1].min()), 3), round(float(band[:, 1].max()), 3))
    for ch in sw['chains']:
        e = ch.evaluated_get(dg); me = e.to_mesh(); cw = np.array([e.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear()
        sel = cw[(cw[:, 2] > 0.85) & (cw[:, 2] < 0.95)]
        print('CHAINPOS', ch.name, 'x', np.round(sel[:, 0].mean(), 3), 'y', np.round(sel[:, 1].mean(), 3))
    for ch in list(sw['chains']) + [sw['seat']]:
        ct = wtree(ch)
        hits = {}
        for n, t in bt:
            ov = t.overlap(ct)
            if ov:
                ob = [o for o in a[2] if o.name == n][0]
                eo = ob.evaluated_get(dg); me = eo.to_mesh(); mw = eo.matrix_world
                zs = [(mw @ me.polygons[i].center).z for i, _ in ov]
                if 'Bucket' in ch.name:
                    so = sw['seat'].matrix_world.inverted()
                    pts = np.array([list(so @ (mw @ me.polygons[i].center)) for i, _ in ov])
                    print('BUCKETHIT', n, 'seat-local x', np.round(np.percentile(pts[:, 0], [0, 50, 100]), 3), 'y', np.round(np.percentile(pts[:, 1], [0, 50, 100]), 3), 'z', np.round(np.percentile(pts[:, 2], [0, 50, 100]), 3))
                eo.to_mesh_clear()
                hits[n] = (len(ov), round(min(zs), 2), round(max(zs), 2))
                if 'Bucket' in ch.name:
                    cs = np.array([list(mw @ me.polygons[i].center) for i, _ in ov[:400:20]]) if False else None
        print('CHAIN overlap tris', ch.name, hits)
    c = Vector((top.x, top.y - 0.1, 0.75))
    camera(c + Vector((0.9, -1.4, 0.35)), c, 40)
    render(OUT + '_wedged.png', SAMPLES)
    camera(c + Vector((-1.6, -2.6, 0.6)), c + Vector((0, 0, 0.3)), 28)
    render(OUT + '_wedged_wide.png', SAMPLES)
    for sd, ch, push in grips:
        Pq = mocap.target_fk(T, one.M, one.hips)[0]; hpnt = Vector(tuple(Pq[T.j(sd + 'Hand')]))
        for i, off in enumerate((Vector((0, -0.35, 0.05)), Vector((float(-push[0]) * 0.35, -0.12, 0.1)), Vector((0, 0.05, 0.38)))):
            camera(hpnt + off, hpnt + Vector((0, -0.05, 0.0)), 50)
            render(OUT + f'_grip{sd}{i}.png', SAMPLES, 720, 720)


if __name__ == '__main__' or True:
    for name, fn in (('shake', shake), ('bottle', bottle), ('wedged', wedged)):
        if WHICH in (name, 'all'):
            fn()
