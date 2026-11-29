"""turkey_short beat 7 (13.90-17.10): the family on the front lawn - 100% mocap.

    /root/bpyenv/bin/python turkey_short/scripts/family.py [stills|blend]

PROMPT.md "FAMILY STAGING": wife = `sad` (calm section), grandma = `idle_still`,
kid = `idle_still`, idiot = `walk_sad` -> `sad` (calm section). Nothing hand-keyed
on the bodies: on top of the clips only smoothing, the upright fix (no sideways
neck/head lean, owner 2026-11-29) and small head turns/shakes (allowed).
"""
import os, sys, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'mocap'))
sys.path.insert(0, os.path.join(REPO, 'walmart_short', 'scripts'))
import bpy
from mathutils import Vector, Matrix
import mocap
import chars as C

FPS = 30
BEAT0 = 13.90                 # beat start in the video (s)
LEAD = 0.5                    # extra seconds simulated before the beat (blend-in room)
N = int(round((3.2 + LEAD + 0.4) * FPS))
PH = os.path.expanduser('~/work/ph')
KID_GLB = os.environ.get('KID_GLB', '/tmp/claude-0/b/boy/source/saeedd.glb')
OUT = os.path.join(REPO, 'turkey_short', 'stills')

HOUSE_S = 0.031               # house model units -> metres (garage door ~2.5 m wide)


def heading_to(src, dst):
    d = np.array(dst[:2]) - np.array(src[:2])
    return math.degrees(math.atan2(d[0], -d[1]))


# ------------------------------------------------------------------ set
def tex_mat(name, base, scale, rough_scale=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; Nn = nt.nodes; L = nt.links
    b = Nn['Principled BSDF']
    tc = Nn.new('ShaderNodeTexCoord'); mp = Nn.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    L.new(tc.outputs['Generated' if False else 'Object'], mp.inputs['Vector'])
    def img(suffix, color):
        p = os.path.join(PH, f'{base}_{suffix}.jpg')
        if not os.path.exists(p):
            return None
        t = Nn.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True)
        if not color:
            t.image.colorspace_settings.name = 'Non-Color'
        L.new(mp.outputs['Vector'], t.inputs['Vector'])
        return t
    d = img('diff', True)
    if d: L.new(d.outputs['Color'], b.inputs['Base Color'])
    r = img('rough', False)
    if r: L.new(r.outputs['Color'], b.inputs['Roughness'])
    n = img('nor_gl', False)
    if n:
        nm = Nn.new('ShaderNodeNormalMap'); L.new(n.outputs['Color'], nm.inputs['Color'])
        L.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def build_set():
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=os.path.join(REPO, 'assets/buildings/suburban_shabby_house/Suburban_shabby_house.usdz'))
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None]
    house = bpy.data.objects.new('House', None); bpy.context.scene.collection.objects.link(house)
    for o in roots:
        o.parent = house
    house.scale = (HOUSE_S,) * 3
    bpy.context.view_layer.update()
    ms = [o for o in new if o.type == 'MESH']
    lo, hi = C._points(ms).min(0), C._points(ms).max(0)
    # front of the house at y=0, floor of the model on z=0
    house.location = (-(lo[0] + hi[0]) / 2, -lo[1], -lo[2] + 0.0)
    bpy.context.view_layer.update()
    # ground: lawn everywhere, concrete driveway in front of the garage
    lawn = tex_mat('Lawn', 'aerial_grass_rock', 0.35)
    conc = tex_mat('Concrete', 'concrete_floor_worn_001', 0.4)
    bpy.ops.mesh.primitive_plane_add(size=120, location=(0, -30, 0)); g = bpy.context.object; g.name = 'Lawn'
    g.data.materials.append(lawn)
    gx = garage_x(ms)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(gx, -6.0, 0.02)); d = bpy.context.object; d.name = 'Driveway'
    d.scale = (3.6, 12.4, 0.04); bpy.ops.object.transform_apply(scale=True)
    bv = d.modifiers.new('bev', 'BEVEL'); bv.width = 0.015; bv.segments = 2
    d.data.materials.append(conc)
    return ms, gx


def garage_x(ms):
    """x of the garage door centre: the most recessed spot along the front at door height"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    trees = []
    for o in ms:
        e = o.evaluated_get(dg); trees.append((BVHTree.FromObject(e, dg), e.matrix_world.copy()))
    xs = np.linspace(-6, 6, 241); depth = []
    for x in xs:
        best = 1e9
        for t, mw in trees:
            inv = mw.inverted()
            h = t.ray_cast(inv @ Vector((x, -10, 1.2)), (inv.to_3x3() @ Vector((0, 1, 0))).normalized())
            if h[0] is not None:
                best = min(best, (mw @ h[0]).y)
        depth.append(best)
    depth = np.array(depth)
    front = depth[depth < 1e8].min()
    # garage = the widest run of the front-most wall section (the garage juts out)
    sel = np.abs(depth - front) < 0.6
    runs, s = [], None
    for i, v in enumerate(sel):
        if v and s is None: s = i
        if (not v or i == len(sel) - 1) and s is not None:
            runs.append((s, i)); s = None
    a, b = max(runs, key=lambda r: r[1] - r[0])
    print('garage front y', front, 'x', xs[a], xs[b])
    return float((xs[a] + xs[b]) / 2)


def sky_and_sun():
    scn = bpy.context.scene
    w = bpy.data.worlds.new('Sky'); scn.world = w; w.use_nodes = True
    nt = w.node_tree
    p = os.path.join(PH, 'sky.exr')
    if os.path.exists(p):
        env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(p)
        nt.links.new(env.outputs['Color'], nt.nodes['Background'].inputs['Color'])
    nt.nodes['Background'].inputs['Strength'].default_value = 1.0
    sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 3.5; sun.angle = math.radians(1.5)
    so = bpy.data.objects.new('Sun', sun); scn.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), 0, math.radians(-35))


# ------------------------------------------------------------------ cast
def dancer(name, height, top, bottom, hair, skin, shoes):
    root, arm, meshes, new = C._import(C.GIRL)
    root.name = name
    if arm.animation_data and arm.animation_data.action:
        act = arm.animation_data.action; arm.animation_data.action = None; bpy.data.actions.remove(act)
    body = meshes[0]
    C._normalize(root, arm, [body], height)
    # reuse the walmart split (skin / top / hair / legs / feet / eyes) with new fabrics
    tmp_root, tmp_arm, tmp_meshes = root, arm, [body]
    dom = C._dominant_group(body)
    def cls(g):
        g = g.replace('mixamorig:', '')
        if g in ('Head', 'HeadTop_End', 'Neck'): return 'head'
        if 'Hand' in g: return 'hand'
        if g.endswith(('UpLeg', 'Leg')) or g == 'Hips': return 'leg'
        if 'Foot' in g or 'Toe' in g: return 'foot'
        return 'torso'
    head_v = [i for i, g in enumerate(dom) if cls(g) == 'head']
    hair_of = C._girl_hair(body, head_v)
    geo = C._split_head(body, head_v, arm, 'mixamorig:Head')
    for i in head_v:
        if hair_of.get(i) is False and geo[i]:
            hair_of[i] = True
    cats = []
    for p in body.data.polygons:
        cnt = {}
        for i in p.vertices:
            c = cls(dom[i]); cnt[c] = cnt.get(c, 0) + 1
        c = max(cnt, key=cnt.get)
        if c == 'head':
            hv = [hair_of.get(i, False) for i in p.vertices]
            cats.append(5 if 'eye' in hv else (2 if sum(h is True for h in hv) * 2 > len(hv) else 0))
        elif c == 'hand': cats.append(0)
        elif c == 'leg': cats.append(3)
        elif c == 'foot': cats.append(4)
        else: cats.append(1)
    mats = [C._skin(name + 'Skin', skin), C._fabric(name + 'Top', top, 0.9, scale=700),
            C._hair(name + 'Hair', hair), C._fabric(name + 'Bottom', bottom, 0.85),
            C._bsdf(name + 'Shoes', shoes, 0.35, spec=0.5)[0], C._bsdf(name + 'Eye', (0.03, 0.02, 0.012), 0.15)[0]]
    C._assign_by_category(body, cats, mats)
    return C._finish(root, arm, [body])


def glasses(arm, meshes, height):
    """thin metal reading glasses resting on the nose bridge (small built prop)"""
    head = C._bone_head_world(arm, 'mixamorig:Head')
    s = height / 1.58
    z = head[2] + 0.085 * s
    hit = C._surface_point(meshes, (head[0], head[1] - 1.0, z), (0, 1, 0))
    y = hit[1][1] - 0.012
    gold, _ = C._bsdf('GlassFrame', (0.55, 0.45, 0.30), 0.3, metal=1.0)
    lens = bpy.data.materials.new('Lens'); lens.use_nodes = True
    lb = lens.node_tree.nodes['Principled BSDF']; lb.inputs['Transmission Weight'].default_value = 1.0
    lb.inputs['Roughness'].default_value = 0.02; lb.inputs['IOR'].default_value = 1.5
    objs = []
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.019 * s, minor_radius=0.0013 * s,
                                         location=(head[0] + sx * 0.031 * s, y, z), rotation=(math.pi / 2, 0, 0))
        r = bpy.context.object; r.scale = (1.0, 0.78, 1.0); r.data.materials.append(gold); objs.append(r)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0185 * s, depth=0.0012 * s,
                                            location=(head[0] + sx * 0.031 * s, y, z), rotation=(math.pi / 2, 0, 0))
        l = bpy.context.object; l.scale = (1.0, 0.78, 1.0); l.data.materials.append(lens); objs.append(l)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0011 * s, depth=0.024 * s, location=(head[0], y, z + 0.004 * s),
                                        rotation=(0, math.pi / 2, 0))
    br = bpy.context.object; br.data.materials.append(gold); objs.append(br)
    for o in objs:
        o.name = 'Glasses'; C._parent_to_bone(o, arm, 'mixamorig:Head')
    return objs


def bun(arm, meshes, color, height):
    """grey hair bun at the back of the head (small built prop, hair material)"""
    head = C._bone_head_world(arm, 'mixamorig:Head')
    s = height / 1.58
    z = head[2] + 0.12 * s
    hit = C._surface_point(meshes, (head[0], head[1] + 1.0, z), (0, -1, 0))
    p = hit[1]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.042 * s, location=(p[0], p[1] + 0.022 * s, p[2]), segments=32, ring_count=16)
    o = bpy.context.object; o.name = 'HairBun'; o.scale = (1.0, 0.75, 0.85)
    tex = bpy.data.textures.new('bunwave', 'WOOD'); tex.wood_type = 'RINGNOISE'; tex.noise_scale = 0.02
    disp = o.modifiers.new('d', 'DISPLACE'); disp.texture = tex; disp.strength = 0.004 * s
    o.modifiers.new('s', 'SUBSURF').levels = 1
    for f in o.data.polygons: f.use_smooth = True
    o.data.materials.append(C._hair('BunHair', color))
    C._parent_to_bone(o, arm, 'mixamorig:Head')
    return o


def apron(arm, meshes, height):
    """canvas kitchen apron over the t-shirt (small built prop on the chest/hips)"""
    return []   # added in the garage beats' cast file; beat 7 framing hides the front of him


def make_cast():
    cast = {}
    # idiot: Cool Man (PROMPT fallback until assets/characters/cast exists), t-shirt + jeans
    r, a, m = C.make_idiot()
    for o in m:
        mn = o.data.materials[0].name
        if mn.startswith('HoodieGrey'):
            o.data.materials[0] = C._tint_textured(bpy.data.materials[mn].copy(), (0.42, 0.10, 0.08), rough=0.9)
    r.name = 'Idiot'; C._rest(a)
    cast['idiot'] = (r, a, m, 1.75)
    # wife: Dancer girl, burgundy sweater, charcoal trousers, flats
    cast['wife'] = dancer('Wife', 1.66, (0.30, 0.04, 0.06), (0.05, 0.05, 0.06), (0.10, 0.055, 0.03),
                          C.SKINS[4], (0.03, 0.02, 0.015)) + (1.66,)
    # grandma: re-clothed Dancer copy, grey hair + bun, glasses, beige cardigan, long brown skirt
    r, a, m = dancer('Grandma', 1.58, (0.55, 0.45, 0.33), (0.16, 0.10, 0.07), (0.50, 0.50, 0.50),
                     C.SKINS[0], (0.04, 0.03, 0.025))
    m = m + glasses(a, m, 1.58) + [bun(a, m, (0.50, 0.50, 0.50), 1.58)]
    cast['grandma'] = (r, a, m, 1.58)
    # kid: Young Boy, navy sweater/collared shirt + khakis
    C.KID = KID_GLB
    C.KID_LOOKS.insert(0, ((0.05, 0.09, 0.22), (0.45, 0.36, 0.22), C.HAIRS[0], C.SKINS[0]))
    r, a, m = C.make_kid(0)
    C._normalize(r, a, [o for o in m if o.type == 'MESH' and any(md.type == 'ARMATURE' for md in o.modifiers)], 1.28)
    r.name = 'Kid'
    cast['kid'] = (r, a, m, 1.28)
    return cast


# ------------------------------------------------------------------ motion post-processing
def orthonormal(M):
    u, _, vt = np.linalg.svd(M)
    R = u @ vt
    bad = np.linalg.det(R) < 0
    if bad.any():
        u[bad, :, -1] *= -1; R = u @ vt
    return R


def descendants(T, i):
    d = {i}
    for j in T.order:
        if T.parent[j] in d:
            d.add(j)
    return d


def smooth_motion(res, sigma=1.6):
    """Gaussian smoothing of every bone rotation + hips (jitter scan)."""
    M = mocap.smooth(res.M.reshape(len(res.M), -1), sigma).reshape(res.M.shape)
    res.M = orthonormal(M)
    res.hips = mocap.smooth(res.hips, sigma)


def upright(res):
    """remove the sideways (left/right) lean of spine, neck and head on every frame"""
    T = res.T; M = res.M
    for bone in ('Spine', 'Spine1', 'Spine2', 'Neck', 'Head'):
        ib = T.j(bone)
        if ib is None:
            continue
        P = mocap.target_fk(T, M, res.hips)
        side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
        side[:, 2] = 0; side /= np.linalg.norm(side, axis=1, keepdims=True)
        fwd = np.cross(side, [0, 0, 1.0])
        v = M[:, ib, :, 1]                                     # bone direction (world)
        ang = np.arctan2((v * side).sum(1), v[:, 2])
        R = np.stack([mocap.rot_axis(fwd[f], ang[f]) for f in range(len(M))])
        v2 = np.einsum('fij,fj->fi', R, v)
        if np.abs((v2 * side).sum(1)).mean() > np.abs((v * side).sum(1)).mean():
            R = np.swapaxes(R, 1, 2)
        for i in descendants(T, ib):
            M[:, i] = R @ M[:, i]
    res.M = M


def head_turn(res, f0, f1, yaw=0.0, pitch=0.0, shake=0.0, shake_cycles=1.0):
    """small eased head/neck turn (allowed on top of mocap): yaw/pitch held from
    f0->f1 ramp; shake = slow left-right head shake of +-shake degrees."""
    T = res.T; M = res.M
    t = np.arange(len(M))
    ramp = np.clip((t - f0) / max(f1 - f0, 1), 0, 1); ramp = ramp * ramp * (3 - 2 * ramp)
    P = mocap.target_fk(T, M, res.hips)
    side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
    side[:, 2] = 0; side /= np.linalg.norm(side, axis=1, keepdims=True)
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        ib = T.j(bone)
        if ib is None:
            continue
        a_yaw = np.radians(yaw * share) * ramp
        a_pitch = np.radians(pitch * share) * ramp
        if shake:
            w = np.where((t >= f0) & (t <= f1), np.sin((t - f0) / max(f1 - f0, 1) * 2 * math.pi * shake_cycles), 0)
            env = np.where((t >= f0) & (t <= f1), np.sin((t - f0) / max(f1 - f0, 1) * math.pi), 0)
            a_yaw = a_yaw + np.radians(shake * share) * w * env
        R = np.stack([mocap.rot_axis([0, 0, 1.0], a_yaw[f]) @ mocap.rot_axis(side[f], -a_pitch[f]) for f in range(len(M))])
        for i in descendants(T, ib):
            M[:, i] = R @ M[:, i]
    res.M = M


def write_exact(res, start):
    """rewrite the action and correct any posed-vs-FK hips drift (memory: posed-hips-drift)"""
    T = res.T
    mocap.write_action(T, res.M, res.hips, start, res.action.name)
    arm = T.arm; hb = T.bnames[T.map['Hips']]
    probe = [0, len(res.M) // 3, 2 * len(res.M) // 3, len(res.M) - 1]
    got = []
    for f in probe:
        bpy.context.scene.frame_set(start + f)
        got.append(np.array(arm.matrix_world @ arm.pose.bones[hb].head))
    got = np.array(got); want = res.hips[probe]
    err = np.linalg.norm(got - want, axis=1).max()
    if err > 0.003:
        off = (want - got).mean(0)
        res.hips2 = res.hips + off
        mocap.write_action(T, res.M, res.hips + off, start, res.action.name)
        print(f'   hips drift {err*100:.1f} cm -> offset {off}')
    return err


# ------------------------------------------------------------------ staging
def stage(cast, gx):
    """positions from PROMPT FAMILY STAGING (metres, house front at y=0, garage at x=gx)"""
    drive_edge = gx - 1.8
    idiot_end = (drive_edge + 0.1, -6.2)
    # family on the lawn, a loose line 50-70 cm apart, facing the idiot / the garage
    fam_c = np.array([drive_edge - 2.6, -7.6])
    look = np.array(idiot_end) * 0.6 + np.array([gx, -0.5]) * 0.4
    hd = heading_to(fam_c, look)
    right = np.array([math.cos(math.radians(hd)), math.sin(math.radians(hd))])      # character's right
    # heading 0 faces -Y; the character's right is then -X ... rotate (-1,0) by hd
    right = np.array([-math.cos(math.radians(hd)), -math.sin(math.radians(hd))])
    pos = {'grandma': fam_c - right * 0.75, 'wife': fam_c, 'kid': fam_c + right * 0.62}
    out = {}
    # wife: sad, calm opening section, slowed (still breathing/settling, no walking)
    seq = mocap.Sequence(FPS); seq.add('sad', start=0.0, end=1.95, speed=0.5)
    out['wife'] = (seq, pos['wife'], hd + 4)
    seq = mocap.Sequence(FPS); seq.add('idle_still', start=1.0, end=1.0 + N / FPS)
    out['grandma'] = (seq, pos['grandma'], hd + 8)
    seq = mocap.Sequence(FPS); seq.add('idle_still', start=6.0, end=6.0 + N / FPS)
    out['kid'] = (seq, pos['kid'], hd - 6)
    # idiot: walk_sad in from the driveway, then sad (calm opening section)
    seq = mocap.Sequence(FPS)
    seq.add('walk_sad', start=0.6, end=2.6)
    seq.add('sad', start=0.0, end=1.95, speed=0.6, blend=0.5)
    out['idiot'] = (seq, idiot_end, None)
    return out, fam_c


def run(mode='stills'):
    C.clear() if hasattr(C, 'clear') else None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.fps = FPS
    ms, gx = build_set()
    sky_and_sun()
    cast = make_cast()
    plan, fam_c = stage(cast, gx)
    start = 1
    results = {}
    for k in ('wife', 'grandma', 'kid', 'idiot'):
        root, arm, meshes, h = cast[k]
        seq, at, hd = plan[k]
        if k == 'idiot':
            # walk path: start on the driveway nearer the garage, end at idiot_end facing the family
            res0 = mocap.apply(arm, seq, start_frame=start, at=(0, 0), heading=0)
            end_off = res0.hips[-1, :2] - res0.hips[0, :2]
            walk_dir = end_off / np.linalg.norm(end_off)
            # want: final facing = toward family; walking direction roughly toward them too
            want_hd = heading_to(at, fam_c)
            got_hd = math.degrees(mocap.yaw_of(res0.M[-1, res0.T.map['Hips']] @ res0.T.R[res0.T.map['Hips']].T))
            hd = want_hd - got_hd
            Rz = mocap.rot_axis('Z', math.radians(hd))
            off = (Rz @ np.array([end_off[0], end_off[1], 0]))[:2]
            start_at = (at[0] - off[0], at[1] - off[1])
            res = mocap.apply(arm, seq, start_frame=start, at=start_at, heading=hd)
        else:
            res = mocap.apply(arm, seq, start_frame=start, at=tuple(at), heading=hd)
        smooth_motion(res)
        upright(res)
        results[k] = res
    # head turns on top of mocap (beat starts LEAD s in; family reacts 0.2 s after the idiot arrives)
    b0 = int(LEAD * FPS)
    arrive = b0 + int(1.3 * FPS)
    head_turn(results['wife'], arrive + 6, arrive + 6 + 45, shake=7, shake_cycles=1.0)
    head_turn(results['grandma'], arrive + 10, arrive + 10 + 48, shake=6, shake_cycles=1.0)
    head_turn(results['kid'], b0, b0 + 14, pitch=14)                     # looks up at the smoke
    head_turn(results['kid'], arrive + 6, arrive + 20, pitch=-14, yaw=-12)  # then at his dad
    for k, res in results.items():
        smooth_motion(res, 1.0)
        e = write_exact(res, start)
        print(k, 'frames', res.frames, 'drift', round(e * 100, 2), 'cm')
    reports = {}
    for k, res in results.items():
        root, arm, meshes, h = cast[k]
        reports[k] = mocap.check(arm, res, obstacles=[], every=3, verbose=False)
        print(k, {kk: (v if not isinstance(v, (list, dict)) else len(v)) for kk, v in reports[k].items()})
    scn.frame_start = 1; scn.frame_end = N
    if mode == 'blend':
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join('/tmp/claude-0/b', 'family.blend'))
    return cast, results, gx, fam_c, b0


def camera(loc, target, lens=35):
    scn = bpy.context.scene
    cam = scn.camera
    if cam is None:
        cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd)
        scn.collection.objects.link(cam); scn.camera = cam
    cam.data.lens = lens
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return cam


if __name__ == '__main__':
    mode = sys.argv[-1] if sys.argv[-1] in ('stills', 'blend') else 'stills'
    cast, results, gx, fam_c, b0 = run(mode)
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'; scn.cycles.samples = 48; scn.cycles.use_denoising = True
    scn.render.resolution_x, scn.render.resolution_y = 720, 1280
    scn.view_settings.view_transform = 'AgX'
    os.makedirs(OUT, exist_ok=True)
    fc = Vector((fam_c[0], fam_c[1], 1.1))
    idi = results['idiot'].hips[-1]
    mid = (Vector(fc) + Vector((idi[0], idi[1], 1.1))) / 2
    shots = [
        ('family_wide', b0 + 40, (mid.x - 1.0, mid.y - 6.0, 1.7), (mid.x, mid.y, 1.0), 28),
        ('family_front', b0 + 70, (fc.x + 2.6, fc.y + 3.2, 1.55), (fc.x, fc.y, 1.15), 35),
        ('family_close', b0 + 70, (fc.x + 1.2, fc.y + 2.0, 1.5), (fc.x, fc.y, 1.3), 50),
        ('idiot_arrive', b0 + 25, (idi[0] + 1.5, idi[1] - 3.0, 1.5), (idi[0], idi[1], 1.1), 35),
    ]
    for name, f, loc, tgt, lens in shots:
        scn.frame_set(f); camera(loc, tgt, lens)
        scn.render.filepath = os.path.join(OUT, f'b7_{name}.png')
        bpy.ops.render.render(write_still=True)
