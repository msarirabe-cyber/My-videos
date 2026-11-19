# Shots 4-13 (exec'd inside shots.py: shares its globals: sc, cam, FIRST, LAST, T, key_cam, rot_off, carry, ...)
import bmesh as _bm
from chars import _box, _cyl

WORK = os.path.dirname(os.path.abspath(__file__))


def tex_plane(name, img, w, h, rough=0.85, alpha=False):
    bm = _bm.new()
    vs = [bm.verts.new((x * w / 2, 0, z * h / 2)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs); uv = bm.loops.layers.uv.new('UVMap')
    for lp, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uv].uv = c
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(WORK, img))
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    try: b.inputs['Subsurface Weight'].default_value = 0.0
    except Exception: pass
    sol = o.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.0015
    me.materials.append(m)
    return o


def jungle_set(seed=31, clear=((0, 0, 3.0),), extent=22, n=70, hdr_strength=0.12, moon_rot=(50, 0, 160), moon_e=1.4, dawn=False):
    ground = lambda x, y: 0.12 * math.sin(x * 0.4 + seed) * math.cos(y * 0.33)
    if dawn:
        night_world(0.9, hdr='evening_road_01_puresky_4k.hdr', rot=1.0)
        moon(3.2, (82, 0, 60), (1.0, 0.72, 0.45))
    else:
        night_world(hdr_strength, rot=1.4 + seed * 0.1); moon(moon_e, moon_rot)
    sand_plane(120, (0, 0, 0), ground, res=60, name='JungleFloor', color=(0.09, 0.07, 0.04) if not dawn else (0.16, 0.12, 0.07))
    jungle_assets()
    def region(r):
        while True:
            x, y = r.uniform(-extent, extent), r.uniform(-extent, extent)
            if all((x - cx) ** 2 + (y - cy) ** 2 > cr ** 2 for cx, cy, cr in clear): return x, y
    scatter(n, region, ground, BROAD * 2 + PALMS, (3.0, 5.0), seed=seed, min_dist=1.8)
    scatter(int(n * 0.6), region, ground, ['grass'] * 2 + ROCKS, (0.8, 1.5), seed=seed + 1)
    return ground


def cam_fill(energy=6, color=(0.6, 0.72, 1.0), off=(0.25, 0.3, 0.1)):
    fl = bpy.data.lights.new('CamFill', 'AREA'); fl.energy = energy; fl.size = 0.8; fl.color = color
    o = bpy.data.objects.new('CamFill', fl); sc.collection.objects.link(o); o.parent = cam; o.location = off
    return o


def sling_rifle(arm, rifle):
    """Rifle slung diagonally across the back."""
    bpy.context.view_layer.update()
    pb = arm.pose.bones['chest']; M = arm.matrix_world @ pb.matrix
    c = M.translation
    back = (M.to_3x3() @ Vector((0, 0, 1))).normalized()          # chest bone local Z ~ back (roll -Y up)
    place_on(rifle, c + Vector((0, 0.16, -0.05)), nz((0.55, 0.0, 0.85)), nz((0, 1, 0)))
    attach_to_bone(rifle, arm, 'chest', rifle.matrix_world.copy())


def marine(variant, name, yaw):
    arm, meshes, col = load_marine(variant, name); P = Poser(arm, 'hips')
    legs = (P.world_len('thigh.L'), P.world_len('shin.L'))
    return arm, P, legs


def salute_pose(P, pose, s):
    """blend the right arm into a salute (s 0..1); pose already contains the rest."""
    if s <= 0: return
    P.apply(pose)
    head = P.bone_world_head('head'); yaw = pose.get('yaw', 0.0)
    brow = head + rot_off((-0.06, -0.115, 0.115), yaw); hd = rot_off(nz((0.8, -0.15, 0.55)), yaw)
    tmp = dict(dirs=dict(pose['dirs']), rots=pose['rots'], local=pose['local'], loc=pose['loc'], yaw=yaw, wdirs={})
    reach(P, tmp, 'R', brow - hd * P.world_len('hand.R'), rot_off(Vector((-1, -0.35, -0.6)), yaw), hd)
    base = {k: (Rz(yaw) @ pose['dirs'][k]) if k in pose['dirs'] else tmp['wdirs'][k] for k in ('upper_arm.R', 'forearm.R', 'hand.R')}
    pose.setdefault('wdirs', {})
    for k in ('upper_arm.R', 'forearm.R', 'hand.R'):
        pose['wdirs'][k] = (base[k] * (1 - s) + tmp['wdirs'][k] * s).normalized(); pose['dirs'].pop(k, None)
    pose['local'].update({kk: tuple(v * (1 - s) for v in val) for kk, val in finger_curl('R', 0.3, 0.2).items()})
    if s > 0.5: pose.setdefault('wup', {})['hand.R'] = rot_off(nz((-0.45, -0.55, 0.7)), yaw)


def aim_pose(P, pose, rifle, frame, raise_k, yaw):
    """Rifle raised from low ready (k=0) to shouldered aim (k=1), pointing along the facing direction."""
    P.apply(pose)
    hip = P.bone_world_head('hips')
    fwd = rot_off((0, -1, 0), yaw)
    low_grip = hip + rot_off((-0.16, -0.3, 0.12), yaw); aim_grip = hip + rot_off((-0.14, -0.28, 0.52), yaw)
    grip = low_grip.lerp(aim_grip, raise_k)
    f = (rot_off(nz((0.75, -0.6, 0.25)), yaw)).lerp(fwd, raise_k).normalized()
    u = Vector((0, 0, 1)); u = (u - f * u.dot(f)).normalized()
    place_on(rifle, grip, f, u)
    rifle.rotation_mode = 'QUATERNION'; rifle.rotation_quaternion = rifle.matrix_world.to_quaternion()
    rifle.keyframe_insert('location', frame=frame); rifle.keyframe_insert('rotation_quaternion', frame=frame)
    r = f.cross(u).normalized()
    hR = nz(-u * 0.8 + f * 0.35)
    reach(P, pose, 'R', grip - hR * 0.07 + r * 0.02, rot_off((-1, 0.3, -0.6), yaw), hR)
    hg = grip + f * 0.36
    hL = nz(-u * 0.6 + f * 0.5 - r * 0.2)
    reach(P, pose, 'L', hg - hL * 0.07 - u * 0.03, rot_off((0.7, 0.3, -1), yaw), hL)
    pose['local'].update(finger_curl('L', 1.15, 0.6)); pose['local'].update(finger_curl('R', 1.15, 0.7))
    pose['rots']['head'] = Rx(math.radians(-6) * raise_k)


# ======================================================================= 4: newspaper on the base wall
def shot4():
    night_world(0.1, rot=2.0); moon(0.8, (40, 0, 120))
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=os.path.join(ASSETS, 'Army_Base.usdz'))
    for o in [o for o in bpy.data.objects if o not in before and o.parent is None]:
        o.matrix_world = Matrix.Translation((2.0, 6.0, 0)) @ Matrix.Rotation(math.radians(200), 4, 'Z') @ Matrix.Scale(2.6, 4) @ o.matrix_world
    sand_plane(80, (0, 0, 0), None, res=4, name='Yard', color=(0.12, 0.1, 0.07))
    wood = mat('Planks', (0.16, 0.1, 0.06), 0.85)
    bm = _bm.new()
    for k in range(12): _box(bm, (-1.6 + k * 0.29, 0.06, 1.25), (0.28, 0.06, 2.5))
    _box(bm, (0, 0.01, 2.45), (3.6, 0.1, 0.12)); _box(bm, (0, 0.01, 0.4), (3.6, 0.1, 0.12))
    me = bpy.data.meshes.new('Wall'); bm.to_mesh(me); bm.free(); me.materials.append(wood)
    wall = bpy.data.objects.new('Wall', me); sc.collection.objects.link(wall)
    paper = tex_plane('Newspaper', 'newspaper.png', 0.52, 0.74, 0.8)
    paper.location = (0.05, -0.012, 1.55); paper.rotation_euler = (math.radians(1.5), 0, math.radians(-1.5))
    for x, z in ((-0.24, 1.9), (0.24, 1.9), (-0.23, 1.2), (0.25, 1.21)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.009, location=(x + 0.05, -0.02, z)); bpy.context.object.data.materials.append(mat('Pin', (0.5, 0.04, 0.03), 0.3))
    point_light('Bulb', (0.3, -0.55, 2.35), 28, (1.0, 0.55, 0.22), 0.04)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035, location=(0.3, -0.55, 2.35)); bulb = bpy.context.object
    em = bpy.data.materials.new('BulbGlow'); em.use_nodes = True; eb = em.node_tree.nodes['Principled BSDF']
    eb.inputs['Emission Color'].default_value = (1, 0.6, 0.25, 1); eb.inputs['Emission Strength'].default_value = 30; bulb.data.materials.append(em)
    for g in range(FIRST, LAST + 1):
        k = (T(g) - 7.4) / 3.4
        loc = Vector((-0.75 + 1.1 * k, -2.0 - 0.1 * k, 1.5 + 0.05 * k))
        key_cam(cam, g, loc, Vector((0.05 + 0.1 * k, 0, 1.55)), roll=0.0)


# ======================================================================= 5: plane over the jungle, leaflets falling
def shot5():
    ground = jungle_set(seed=41, clear=((0, 0, 4.0), (0, 8, 5.0)), n=80, hdr_strength=0.16, moon_e=1.0)
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=os.path.join(ASSETS, 'WW2_Italian_Airplane_Fighter_Macchi.usdz'))
    new = [o for o in bpy.data.objects if o not in before]
    camo = bpy.data.materials.new('PlaneCamo'); camo.use_nodes = True; nt = camo.node_tree; b = nt.nodes['Principled BSDF']
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.5
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
    cr.color_ramp.elements[0].color = (0.36, 0.3, 0.18, 1); cr.color_ramp.elements[1].position = 0.55; cr.color_ramp.elements[1].color = (0.12, 0.15, 0.08, 1)
    nt.links.new(n.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.6
    for o in new:
        if o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(camo)
    root = bpy.data.objects.new('PlaneRoot', None); sc.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    root.scale = (7, 7, 7)
    for g in range(FIRST - 2, LAST + 3):
        u = (T(g) - 10.7) / 3.0
        root.location = (-75 + 150 * u, 15, 17 - 2 * u)
        root.rotation_euler = (math.radians(-6), math.radians(-4), math.radians(-3))
        root.keyframe_insert('location', frame=g); root.keyframe_insert('rotation_euler', frame=g)
    point_light('NavLight', (0, 0, 0), 0, (1, 0.3, 0.2))
    # leaflets: deterministic keyed flutter
    leaf = tex_plane('LeafletSrc', 'leaflet.png', 0.3, 0.42, 0.7)
    leaf.hide_render = True; leaf.location = (0, 0, -50)
    lb = leaf.data.materials[0].node_tree.nodes['Principled BSDF']; lb.inputs['Emission Color'].default_value = (0.75, 0.8, 0.9, 1); lb.inputs['Emission Strength'].default_value = 0.25
    rnd = random.Random(5)
    for i in range(260):
        L = bpy.data.objects.new(f'Leaflet{i}', leaf.data); sc.collection.objects.link(L)
        L.modifiers.new('s', 'SOLIDIFY').thickness = 0.001
        x0, y0 = rnd.uniform(-10, 10), rnd.uniform(1, 18); z0 = rnd.uniform(3, 30) + 4
        vs = rnd.uniform(1.4, 2.6); ph = rnd.uniform(0, 6.3); amp = rnd.uniform(0.4, 1.2); spin = rnd.uniform(1.5, 4)
        for g in range(FIRST, LAST + 1, 2):
            tt = T(g) - 10.7
            L.location = (x0 + amp * math.sin(tt * 2.2 + ph), y0 + 0.5 * math.cos(tt * 1.7 + ph), z0 - vs * tt + 0.25 * math.sin(tt * 4 + ph))
            L.rotation_euler = (1.2 * math.sin(tt * spin + ph), 0.9 * math.cos(tt * spin * 0.8 + ph), tt * spin * 0.6 + ph)
            L.keyframe_insert('location', frame=g); L.keyframe_insert('rotation_euler', frame=g)
    for g in range(FIRST, LAST + 1):
        k = ss(10.7, 13.7, T(g)) * 0.7 + (T(g) - 10.7) / 3.0 * 0.3
        el = math.radians(10 + 58 * k)
        loc = Vector((0.2, 0.0, 0.35 + 0.2 * k))
        tgt = loc + Vector((0.15 * math.sin(k), math.cos(el), math.sin(el)))
        key_cam(cam, g, loc, tgt, roll=0.0)


# ======================================================================= 6: picks up a leaflet, reads, crumples
def shot6():
    cam_fill(6)
    ground = jungle_set(seed=61, clear=((0, 0, 2.5),), n=60)
    point_light('Warm', (1.2, -1.0, 2.2), 30, (1.0, 0.5, 0.2), 0.3)
    arm, P, legs = marine('young', 'A', 0)
    rifle = build_rifle(); yaw = math.radians(-15)
    for i in range(14):                                       # leaflets on the ground
        L = tex_plane(f'Ground{i}', 'leaflet.png', 0.15, 0.21, 0.7); L.location = (random.Random(i).uniform(-1.5, 1.5), random.Random(i + 9).uniform(-1.5, 1.0), 0.03)
        L.rotation_euler = (math.radians(90), 0, random.Random(i).uniform(0, 6))
    held = tex_plane('Held', 'leaflet.png', 0.15, 0.21, 0.7)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.045); ball = bpy.context.object; ball.name = 'Crumpled'
    d = ball.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('crum', 'VORONOI'); tx.noise_scale = 0.02; d.texture = tx; d.strength = 0.02
    ball.data.materials.append(mat('PaperBall', (0.75, 0.72, 0.62), 0.8))
    for g in range(FIRST, LAST + 1):
        t = T(g); lt = t - 13.7
        pose = stand_pose(); pose['yaw'] = yaw
        bend = 1 - ss(0.0, 0.55, lt)
        pose['rots'] = {'spine': Rx(0.35 * bend), 'chest': Rx(0.25 * bend), 'neck': Rx(0.2 - 0.35 * ss(0.5, 0.9, lt)), 'head': Rx(0.25 * bend + 0.2)}
        for sd, sx in (('L', 1), ('R', -1)):
            pose['dirs'][f'thigh.{sd}'] = nz((sx * 0.05, -0.35 * bend, -1)); pose['dirs'][f'shin.{sd}'] = nz((sx * 0.02, 0.45 * bend, -1))
        drop = -0.1 * bend
        pose['loc'] = Vector((0, 0, drop))
        P.apply(pose)
        head = P.bone_world_head('head')
        low = P.bone_world_head('hips') + rot_off((-0.18, -0.35, -0.35), yaw)
        read = head + rot_off((-0.05, -0.32, -0.12), yaw)
        k = ss(0.2, 0.75, lt)
        w = low.lerp(read, k)
        hd = rot_off(nz((0.35, -0.5, 0.4 + 0.4 * k)), yaw)
        reach(P, pose, 'R', w - hd * 0.07, rot_off((-1, 0.2, -0.8), yaw), hd)
        pose['wup'] = {'hand.R': rot_off(nz((0.0, 0.6, 0.6)), yaw)}
        crum = ss(1.35, 1.65, lt)
        pose['local'].update(finger_curl('R', 0.35 + 1.0 * crum, 0.4 + 0.4 * crum))
        pose['local'].update(finger_curl('L', 0.4, 0.2))
        P.apply(pose, frame=g)
        hand = P.bone_world_head('hand.R')
        hm = (arm.matrix_world @ arm.pose.bones['hand.R'].matrix)
        palm = hm @ Vector((0, 0.09, -0.02))
        face = (head - palm).normalized()
        place_on(held, palm + face * 0.02, rot_off(nz((1, 0.1, 0)), yaw), face)
        held.matrix_world = held.matrix_world @ Matrix.Rotation(math.radians(90), 4, 'X')
        held.rotation_mode = 'QUATERNION'; held.rotation_quaternion = held.matrix_world.to_quaternion(); held.location = held.matrix_world.translation
        s = 1 - crum; held.scale = (max(0.001, s), 1, max(0.001, 0.4 + 0.6 * s))
        held.keyframe_insert('location', frame=g); held.keyframe_insert('rotation_quaternion', frame=g); held.keyframe_insert('scale', frame=g)
        ball.location = palm; ball.scale = (max(0.001, crum),) * 3
        ball.keyframe_insert('location', frame=g); ball.keyframe_insert('scale', frame=g)
        k2 = ss(13.7, 15.8, t)
        cpos = (palm + rot_off((0.35, -0.55, -0.05), yaw)).lerp(head + rot_off((0.25, -0.75, 0.05), yaw), k2)
        key_cam(cam, g, cpos, palm.lerp(head + Vector((0, 0, 0.05)), k2))
    sc.frame_set(FIRST); sling_rifle(arm, rifle)


# ======================================================================= 7: sprint through the jungle
def shot7():
    ground = lambda x, y: 0.1 * math.sin(x * 0.4) * math.cos(y * 0.3)
    night_world(0.12, rot=1.7); moon(1.4, (50, 0, 200))
    sand_plane(140, (0, -20, 0), ground, res=60, name='JungleFloor', color=(0.09, 0.07, 0.04))
    jungle_assets()
    scatter(70, lambda r: (-r.uniform(1.8, 18), r.uniform(-40, 8)), ground, BROAD * 2 + PALMS, (3.0, 5.0), seed=71, min_dist=1.8)
    scatter(50, lambda r: (r.uniform(4.0, 18), r.uniform(-40, 8)), ground, BROAD * 2 + PALMS, (3.0, 5.0), seed=73, min_dist=1.8)
    scatter(18, lambda r: (r.uniform(1.0, 1.6), r.uniform(-40, 8)), ground, ['grass'], (0.5, 0.8), seed=72)
    cam_fill(14); point_light('Rim', (0, 0, 0), 0)
    arm, P, legs = marine('young', 'A', 0)
    rifle = build_rifle()
    phi = 0.0; y = 0.0
    for g in range(FIRST, LAST + 1):
        t = T(g)
        if g > FIRST: phi += 2 * math.pi * 1.55 / FPS; y -= 5.2 / FPS
        dirs, rots, drop = gait(phi, 0.0, 1.0, 0.0, legs)
        look = math.radians(70) * ss(16.2, 16.5, t) * (1 - ss(16.75, 17.0, t))
        rots['neck'] = rots.get('neck', Matrix.Identity(3)) @ Rz(look * 0.4); rots['head'] = rots.get('head', Matrix.Identity(3)) @ Rz(look * 0.6)
        pose = dict(dirs=dirs, rots=rots, local={}, loc=Vector((0, y, drop)))
        for sd in ('L', 'R'): pose['local'].update(finger_curl(sd, 1.35, 0.75))
        P.apply(pose, frame=g)
        hip = P.bone_world_head('hips')
        key_cam(cam, g, Vector((2.6, hip.y - 0.5, 1.3 + 0.04 * math.sin(phi * 2))), Vector((0, hip.y - 0.15, 1.05)), roll=0.02 * math.sin(phi))
    sc.frame_set(FIRST); sling_rifle(arm, rifle)


# ======================================================================= 8: face in the rain, young -> old (rendered twice: 8a, 8b)
def shot8(variant):
    cam_fill(6)
    ground = jungle_set(seed=81, clear=((0, 0, 2.0),), n=50, hdr_strength=0.08, moon_e=1.0)
    point_light('Warm', (-0.9, -1.0, 1.9), 4, (1.0, 0.5, 0.2), 0.3)
    arm, P, legs = marine(variant, variant, 0)
    for o in arm.children:                                   # wet look
        for m in o.data.materials:
            b = m.node_tree.nodes.get('Principled BSDF') if m and m.use_nodes else None
            if b and o.name.startswith('Vietnam'): b.inputs['Roughness'].default_value = 0.5
    for g in range(FIRST, LAST + 1):
        t = T(g)
        pose = stand_pose(); pose['rots'] = {'head': Rx(math.radians(-3)) @ Rz(math.radians(8) * math.sin(t * 0.8))}
        pose['loc'] = Vector((0, 0, -0.005 * math.sin(t * 2)))
        P.apply(pose, frame=g)
        head = P.bone_world_head('head') + Vector((0, 0, 0.1))
        k = ss(17.3, 19.3, t)
        key_cam(cam, g, head + Vector((0.12, -1.15 + 0.3 * k, 0.02)), head + Vector((0, 0, -0.02)))


# ======================================================================= 9-11 common set: B in a clearing, D arriving
def clearing():
    ground = jungle_set(seed=91, clear=((0, 0, 5.0), (0, -6, 2.0)), n=80, hdr_strength=0.2, moon_e=1.8, moon_rot=(45, 0, 200))
    point_light('Warm', (1.6, 1.2, 2.0), 45, (1.0, 0.5, 0.2), 0.3)
    fl = bpy.data.lights.new('BFill', 'AREA'); fl.energy = 60; fl.size = 2.0; fl.color = (0.55, 0.68, 1.0)
    fo = bpy.data.objects.new('BFill', fl); sc.collection.objects.link(fo); fo.location = (-0.8, -2.5, 2.4)
    fo.rotation_euler = (Vector((0, 0, 1.2)) - fo.location).to_track_quat('-Z', 'Y').to_euler()
    return ground


def leaves_screen(center, yaw, open_k):
    """big foreground leaves pushed aside (open_k 0..1)."""
    out = []
    for i, (dx, dz, side) in enumerate(((-0.25, 1.45, -1), (0.2, 1.6, 1), (-0.1, 1.15, -1), (0.3, 1.25, 1))):
        o = instance('jt6', Vector(center) + rot_off((dx, 0, 0), yaw) + Vector((0, 0, dz - 1.4)), 0, 0.9, name=f'Leaf{i}')
        out.append((o, side))
    return out


def shot9():
    cam_fill(6)
    clearing()
    B, PB, legsB = marine('old', 'B', 0); rifleB = build_rifle('RifleB')
    D, PD = None, None
    Darm, Dm = import_usd_char(os.path.join(ASSETS, 'Man_Player.usdz'), 1.78, 'Rig_D'); PD = Poser(Darm, 'hips')
    PD.apply(stand_pose()); bpy.context.view_layer.update()
    ch = PD.bone_world_head('chest')
    pack = build_backpack(); attach_to_bone(pack, Darm, 'chest', Matrix.Translation((0, ch.y + 0.16, ch.z + 0.08)))
    yawB = 0.0; yawD = math.pi
    leaves = []
    rnd = random.Random(9)
    for i in range(5):
        side = -1 if i % 2 == 0 else 1
        o = instance('jt6', Vector((side * 0.35, -3.6, 0.0)), rnd.uniform(0, 6), 0.75, name=f'Leaf{i}'); leaves.append((o, side))
    for g in range(FIRST, LAST + 1):
        t = T(g); lt = t - 19.3
        # D (traveler) walks slowly toward B and pushes the leaves aside
        push = ss(0.2, 1.1, lt)
        dy = -4.6 + 0.5 * ss(0, 2.0, lt)
        pd = stand_pose(); pd['yaw'] = yawD; pd['loc'] = Vector((0, dy, 0))
        PD.apply(pd)
        for sd, sx in (('L', 1), ('R', -1)):
            sh = PD.bone_world_head(f'upper_arm.{sd}')
            tgt = sh + rot_off((sx * (0.15 + 0.45 * push), -0.45 + 0.1 * push, -0.05 - 0.15 * push), yawD)
            reach(PD, pd, sd, tgt, rot_off((sx, 0.3, -1), yawD), rot_off(nz((sx * push, -1, 0.2)), yawD))
        PD.apply(pd, frame=g)
        for o, side in leaves:
            o.rotation_euler = (0, side * 0.9 * push, o.rotation_euler.z); o.keyframe_insert('rotation_euler', frame=g)
        # B raises his rifle
        rk = ss(0.9, 1.9, lt)
        pb = stand_pose(); pb['loc'] = Vector((0, 0, 0))
        aim_pose(PB, pb, rifleB, g, rk, yawB)
        PB.apply(pb, frame=g)
        dh = PD.bone_world_head('head')
        k = ss(19.3, 22.3, t)
        cpos = dh + rot_off((-0.32 + 0.05 * k, 0.55 - 0.45 * k, 0.12), yawD)
        key_cam(cam, g, cpos, PB.bone_world_head('head').lerp(Vector((0, 0, 1.4)), 0.3))


def shot10():
    cam_fill(6)
    clearing()
    B, PB, legsB = marine('old', 'B', 0); rifleB = build_rifle('RifleB')
    Darm, Dm = import_usd_char(os.path.join(ASSETS, 'Man_Player.usdz'), 1.78, 'Rig_D'); PD = Poser(Darm, 'hips')
    PD.apply(stand_pose()); bpy.context.view_layer.update()
    ch = PD.bone_world_head('chest')
    pack = build_backpack(); attach_to_bone(pack, Darm, 'chest', Matrix.Translation((0, ch.y + 0.16, ch.z + 0.08)))
    yawD = math.pi; rnd = random.Random(10)
    for g in range(FIRST, LAST + 1):
        t = T(g); lt = t - 22.3
        pd = stand_pose(); pd['yaw'] = yawD; pd['loc'] = Vector((0, -3.3, 0))
        for sd, sx in (('L', 1), ('R', -1)):
            pd['dirs'][f'upper_arm.{sd}'] = nz((sx * 0.75, -0.05, 0.25)); pd['dirs'][f'forearm.{sd}'] = nz((sx * 0.08, -0.15, 1))
            pd['dirs'][f'hand.{sd}'] = nz((sx * 0.05, -0.1, 1))
        PD.apply(pd, frame=g)
        pb = stand_pose()
        aim_pose(PB, pb, rifleB, g, 0.85, 0.0)
        shake = math.sin(lt * 2 * math.pi * 1.8) * math.radians(22) * ss(0.2, 0.5, lt) * (1 - ss(1.5, 1.9, lt))
        pb['rots']['head'] = Rz(shake) @ Rx(math.radians(-4)); pb['rots']['neck'] = Rz(shake * 0.4)
        PB.apply(pb, frame=g)
        dh = PD.bone_world_head('head')
        jit = Vector((rnd.gauss(0, 0.006), rnd.gauss(0, 0.004), rnd.gauss(0, 0.006)))
        cpos = dh + Vector((0.5, -0.95, 0.02)) + jit
        key_cam(cam, g, cpos, PB.bone_world_head('head') + Vector((0, 0, -0.05)), roll=rnd.gauss(0, 0.008))


def shot11():
    cam_fill(18)
    clearing()
    B, PB, legsB = marine('old', 'B', 0); rifleB = build_rifle('RifleB')
    for g in range(FIRST, LAST + 1):
        t = T(g); lt = t - 24.3
        up = ss(0.1, 0.7, lt)
        pb = stand_pose()
        carry(PB, pb, 0.0, rifleB, g, height=0.12, curl=1.0, fwd_dist=0.3)
        pb['rots'] = {'neck': Rx(-0.35 * up), 'head': Rx(-0.4 * up)}
        PB.apply(pb, frame=g)
        head = PB.bone_world_head('head')
        k = ss(24.3, 26.3, t)
        cam.data.lens = 35 + 25 * k; cam.data.keyframe_insert('lens', frame=g)
        key_cam(cam, g, head + Vector((0.6, -2.2 + 0.4 * k, -0.55)), head + Vector((0, 0, 0.35 + 0.35 * k)))


# ======================================================================= 12: bookshop
def shot12():
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0.05
    floor = mat('Floor', (0.12, 0.07, 0.04), 0.6); wallm = mat('WallPaint', (0.35, 0.28, 0.2), 0.9); shelfm = mat('Shelf', (0.15, 0.08, 0.035), 0.6)
    bm = _bm.new(); _box(bm, (0, 0, -0.05), (8, 8, 0.1)); me = bpy.data.meshes.new('Floor'); bm.to_mesh(me); bm.free(); me.materials.append(floor)
    sc.collection.objects.link(bpy.data.objects.new('Floor', me))
    bm = _bm.new(); _box(bm, (0, 1.6, 1.5), (8, 0.1, 3)); _box(bm, (-3.0, 0, 1.5), (0.1, 8, 3)); _box(bm, (0, 0, 3.05), (8, 8, 0.1))
    me = bpy.data.meshes.new('Walls'); bm.to_mesh(me); bm.free(); me.materials.append(wallm); sc.collection.objects.link(bpy.data.objects.new('Walls', me))
    rnd = random.Random(12)
    bookmats = [mat(f'Book{i}', c, 0.6) for i, c in enumerate(((0.4, 0.06, 0.05), (0.06, 0.16, 0.3), (0.08, 0.22, 0.1), (0.5, 0.35, 0.08), (0.3, 0.1, 0.25),
                                                                 (0.55, 0.45, 0.32), (0.1, 0.1, 0.1), (0.45, 0.2, 0.06)))]
    def shelf_unit(x0, y0, width, rotz=0.0, name='Shelf'):
        bm = _bm.new()
        for k in range(6): _box(bm, (0, 0, 0.12 + k * 0.42), (width, 0.32, 0.03))
        _box(bm, (-width / 2, 0, 1.15), (0.04, 0.32, 2.3)); _box(bm, (width / 2, 0, 1.15), (0.04, 0.32, 2.3)); _box(bm, (0, 0.15, 1.15), (width, 0.02, 2.3))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(shelfm)
        o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
        bks = {i: _bm.new() for i in range(len(bookmats))}
        for k in range(5):
            x = -width / 2 + 0.05
            while x < width / 2 - 0.06:
                bw = rnd.uniform(0.025, 0.06); bh = rnd.uniform(0.22, 0.34); bd = rnd.uniform(0.18, 0.25)
                if rnd.random() < 0.06: x += 0.05; continue
                _box(bks[rnd.randrange(len(bookmats))], (x + bw / 2, 0.02, 0.135 + k * 0.42 + bh / 2), (bw * 0.95, bd, bh)); x += bw
        for i, b in bks.items():
            me = bpy.data.meshes.new(f'{name}Books{i}'); b.to_mesh(me); b.free(); me.materials.append(bookmats[i])
            bo = bpy.data.objects.new(f'{name}Books{i}', me); sc.collection.objects.link(bo); bo.parent = o
        o.location = (x0, y0, 0); o.rotation_euler = (0, 0, rotz)
        return o
    for i, x in enumerate((-2.0, -0.7, 0.6, 1.9)): shelf_unit(x, 1.38, 1.25, 0, f'Back{i}')
    for i, x in enumerate((-2.1, -1.05, 1.65)): shelf_unit(x, -1.25, 0.4, math.pi, f'Front{i}')     # foreground shelves the camera dollies past
    bm = _bm.new(); _box(bm, (2.1, -0.2, 0.5), (0.6, 1.6, 1.0)); _box(bm, (2.1, -0.2, 1.02), (0.7, 1.7, 0.05))
    me = bpy.data.meshes.new('Counter'); bm.to_mesh(me); bm.free(); me.materials.append(shelfm); sc.collection.objects.link(bpy.data.objects.new('Counter', me))
    point_light('Lamp', (0.2, -0.2, 2.6), 160, (1.0, 0.62, 0.3), 0.15); point_light('Lamp2', (2.1, -0.3, 1.6), 40, (1.0, 0.55, 0.25), 0.05)
    bpy.ops.mesh.primitive_cone_add(radius1=0.25, radius2=0.08, depth=0.22, location=(0.2, -0.2, 2.75)); shade = bpy.context.object
    shade.data.materials.append(mat('Shade', (0.5, 0.35, 0.12), 0.6))
    arm, objs = load_dave('cardigan'); P = Poser(arm, 'Hips')
    book = bpy.data.objects.new('HeldBook', None)
    bm = _bm.new(); _box(bm, (0, 0, 0), (0.035, 0.18, 0.26)); me = bpy.data.meshes.new('HeldBook'); bm.to_mesh(me); bm.free(); me.materials.append(bookmats[0])
    book = bpy.data.objects.new('HeldBook', me); sc.collection.objects.link(book)
    yaw = math.pi                                          # Dave faces the back shelves (+Y)
    slot = Vector((0.35, 1.25, 1.42))
    for g in range(FIRST, LAST + 1):
        t = T(g); lt = t - 26.3
        pose = stand_pose(); pose['yaw'] = yaw; pose['loc'] = Vector((0.3, 0.75, 0))
        put = ss(0.1, 1.2, lt); look = ss(1.9, 2.3, lt)
        pose['rots'] = {DAVE_MAP['neck']: Rz(math.radians(150) * look * 0.35) @ Rx(-0.15 * look), DAVE_MAP['head']: Rz(math.radians(150) * look * 0.45),
                        DAVE_MAP['chest']: Rz(math.radians(60) * look * 0.4)}
        pose = remap(pose, DAVE_MAP); pose['yaw'] = yaw
        P.apply(pose)
        start = P.bone_world_head(DAVE_MAP['hips']) + rot_off((-0.15, -0.3, 0.35), yaw)
        w = start.lerp(slot - Vector((0, 0.12, 0)), put) if lt < 1.35 else (slot - Vector((0, 0.12, 0))).lerp(start + Vector((0, 0, -0.35)), ss(1.35, 1.9, lt))
        hd = nz((0.0, 1.0, 0.25))
        reach(P, pose, 'R', w - hd * 0.06, Vector((-1, 0, -1)), hd, names=(DAVE_MAP['upper_arm.R'], DAVE_MAP['forearm.R'], DAVE_MAP['hand.R']))
        if look > 0:                                        # startled: hands come up a little
            for sd, sx in (('L', 1),):
                pose['wdirs'][DAVE_MAP[f'forearm.{sd}']] = nz((sx * 0.3, -0.3 - 0.5 * look, -1 + 1.3 * look))
        P.apply(pose, frame=g)
        bp = slot if lt >= 1.2 else w + hd * 0.06
        book.location = bp; book.keyframe_insert('location', frame=g)
        k = (t - 26.3) / 3.0
        key_cam(cam, g, Vector((-0.5 + 1.5 * k, -2.35, 1.55)), Vector((0.1 + 0.35 * k, 0.9, 1.45)))


# ======================================================================= 13: dawn: order, salute, rifle handed over
def shot13():
    jungle_set(seed=131, clear=((0, 0, 4.5),), n=90, dawn=True)
    B, PB, legsB = marine('old', 'B', 0); rifleB = build_rifle('RifleB')
    Carm, Cobjs = load_dave('suit'); PC = Poser(Carm, 'Hips')
    order = tex_plane('Order', 'order.png', 0.2, 0.28, 0.8)
    yawB = -math.pi / 2; yawC = math.pi / 2
    for g in range(FIRST, LAST + 1):
        t = T(g); lt = t - 29.3
        # C reads the order (0-1.6), then lowers it
        pc = remap(stand_pose(), DAVE_MAP); pc['yaw'] = yawC; pc['loc'] = Vector((-0.75, 0, 0))
        read = 1 - ss(1.6, 2.2, lt)
        pc['rots'] = {DAVE_MAP['head']: Rx(0.35 * read), DAVE_MAP['neck']: Rx(0.15 * read)}
        PC.apply(pc)
        chest = PC.bone_world_head(DAVE_MAP['chest'])
        pp = chest + rot_off((0, -0.32, 0.05 - 0.35 * (1 - read)), yawC)
        for sd, sx in (('L', 1), ('R', -1)):
            reach(PC, pc, sd, pp + rot_off((sx * 0.1, 0.06, -0.08), yawC), rot_off((sx, 0.3, -1), yawC), rot_off(nz((-sx * 0.3, -0.4, 0.6)), yawC),
                  names=(DAVE_MAP[f'upper_arm.{sd}'], DAVE_MAP[f'forearm.{sd}'], DAVE_MAP[f'hand.{sd}']))
        PC.apply(pc, frame=g)
        place_on(order, pp, rot_off(nz((1, 0, 0)), yawC), rot_off(nz((0, -0.5 * read - 0.1, 1)), yawC))
        order.matrix_world = order.matrix_world @ Matrix.Rotation(math.radians(-70 * read - 10), 4, 'X')
        order.rotation_mode = 'QUATERNION'; order.rotation_quaternion = order.matrix_world.to_quaternion(); order.location = order.matrix_world.translation
        order.keyframe_insert('location', frame=g); order.keyframe_insert('rotation_quaternion', frame=g)
        # B: attention -> salute (1.6-3.3) -> hands the rifle over with both hands (3.5-)
        pb = stand_pose(); pb['yaw'] = yawB; pb['loc'] = Vector((0.75, 0, 0))
        sal = ss(1.6, 2.0, lt) * (1 - ss(3.0, 3.3, lt))
        give = ss(3.5, 4.4, lt)
        if give > 0:
            carry(PB, pb, yawB, rifleB, g, height=0.18 + 0.2 * give, curl=1.1, fwd_dist=0.3 + 0.25 * give)
        else:
            sling = rifleB
            carry(PB, pb, yawB, rifleB, g, height=-0.15, curl=1.0, fwd_dist=0.22)
            pb['wdirs'] = {k: v for k, v in pb.get('wdirs', {}).items() if not k.endswith('.R')}
            pb.get('wup', {}).pop('hand.R', None)
            for k in list(pb['local']):
                if k.endswith('.R'): pb['local'].pop(k)
            pb['dirs'].update({'upper_arm.R': nz((-0.13, 0.02, -1)), 'forearm.R': nz((-0.06, -0.12, -1)), 'hand.R': nz((-0.02, -0.08, -1))})
            salute_pose(PB, pb, sal)
        PB.apply(pb, frame=g)
        k = (t - 29.3) / 6.4
        key_cam(cam, g, Vector((0.2, -6.4 + 1.6 * k, 1.45 - 0.05 * k)), Vector((0, 0, 1.15)))


SHOTS_B = {'4': shot4, '5': shot5, '6': shot6, '7': shot7, '8a': lambda: shot8('young'), '8b': lambda: shot8('old'),
           '9': shot9, '10': shot10, '11': shot11, '12': shot12, '13': shot13}


# ======================================================================= 9-11 as ONE continuous take (19.3 - 26.3 s)
def spline_cam(keys, t):
    """keys: [(time, pos, target)] -> smooth Catmull-Rom interpolation"""
    ts = [k[0] for k in keys]
    i = max(0, min(len(keys) - 2, sum(1 for x in ts if x <= t) - 1))
    t0, t1 = ts[i], ts[i + 1]; u = min(1, max(0, (t - t0) / (t1 - t0)))
    def cr(idx):
        p0 = Vector(keys[max(0, i - 1)][idx]); p1 = Vector(keys[i][idx]); p2 = Vector(keys[i + 1][idx]); p3 = Vector(keys[min(len(keys) - 1, i + 2)][idx])
        return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    return cr(1), cr(2)


def shot9_long():
    cam_fill(8)
    clearing()
    B, PB, legsB = marine('old', 'B', 0); rifleB = build_rifle('RifleB')
    Darm, Dm = import_usd_char(os.path.join(ASSETS, 'Man_Player.usdz'), 1.78, 'Rig_D'); PD = Poser(Darm, 'hips')
    PD.apply(stand_pose()); bpy.context.view_layer.update()
    ch = PD.bone_world_head('chest')
    pack = build_backpack(); attach_to_bone(pack, Darm, 'chest', Matrix.Translation((0, ch.y + 0.16, ch.z + 0.08)))
    yawD = math.pi
    rnd = random.Random(9); leaves = []
    for i in range(5):
        side = -1 if i % 2 == 0 else 1
        o = instance('jt6', Vector((side * 0.35, -3.6, 0.0)), rnd.uniform(0, 6), 0.75, name=f'Leaf{i}'); leaves.append((o, side))
    BH = Vector((0, 0, 1.62))
    keys = [(19.25, (0.33, -5.05, 1.78), (0.0, 0.0, 1.45)),
            (21.3, (0.42, -4.55, 1.7), (0.0, 0.0, 1.5)),
            (22.6, (0.95, -4.95, 1.75), (0.0, 0.0, 1.55)),
            (23.6, (1.35, -4.25, 1.6), (0.0, 0.0, 1.55)),
            (24.6, (1.4, -2.2, 1.1), (0.0, 0.0, 1.65)),
            (25.4, (0.85, -1.3, 0.85), (0.0, 0.0, 2.1)),
            (26.45, (0.6, -1.15, 0.8), (0.0, 0.1, 2.55))]
    for g in range(FIRST, LAST + 1):
        t = T(g); lt = t - 19.3
        # ---- D: push the leaves (0-1.1), then raise both hands (2.4-2.9) and hold
        push = ss(0.2, 1.1, lt); hands = ss(2.4, 2.9, lt)
        dy = -4.6 + 0.5 * ss(0, 2.0, lt)
        pd = stand_pose(); pd['yaw'] = yawD; pd['loc'] = Vector((0, dy, 0))
        PD.apply(pd)
        for sd, sx in (('L', 1), ('R', -1)):
            sh = PD.bone_world_head(f'upper_arm.{sd}')
            tgt = sh + rot_off((sx * (0.15 + 0.45 * push), -0.45 + 0.1 * push, -0.05 - 0.15 * push), yawD)
            reach(PD, pd, sd, tgt, rot_off((sx, 0.3, -1), yawD), rot_off(nz((sx * push, -1, 0.2)), yawD))
            if hands > 0:
                for k, v in ((f'upper_arm.{sd}', rot_off(nz((sx * 0.75, -0.05, 0.25)), yawD)), (f'forearm.{sd}', rot_off(nz((sx * 0.08, -0.15, 1)), yawD)),
                             (f'hand.{sd}', rot_off(nz((sx * 0.05, -0.1, 1)), yawD))):
                    pd['wdirs'][k] = (pd['wdirs'][k] * (1 - hands) + v * hands).normalized()
        PD.apply(pd, frame=g)
        for o, side in leaves:
            o.rotation_euler = (0, side * 0.9 * push, o.rotation_euler.z); o.keyframe_insert('rotation_euler', frame=g)
        # ---- B: raise rifle (0.9-1.9), shake head (3.2-4.6), lower it a little and look up (5.0-5.6)
        rk = 0.55 * ss(0.9, 1.9, lt) * (1 - 0.6 * ss(4.9, 5.4, lt))
        pb = stand_pose()
        aim_pose(PB, pb, rifleB, g, rk, 0.0)
        shake = math.sin((lt - 3.2) * 2 * math.pi * 1.8) * math.radians(22) * ss(3.2, 3.5, lt) * (1 - ss(4.3, 4.6, lt))
        up = ss(5.0, 5.6, lt)
        pb['rots']['head'] = Rz(shake) @ Rx(math.radians(-4) * (1 - up) - 0.42 * up); pb['rots']['neck'] = Rz(shake * 0.4) @ Rx(-0.32 * up)
        PB.apply(pb, frame=g)
        # ---- one camera, always moving (handheld wobble while the rifle is on him)
        pos, tgt = spline_cam(keys, t)
        hh = ss(22.2, 22.6, t) * (1 - ss(24.2, 24.6, t))
        jit = Vector((rnd.gauss(0, 0.005), rnd.gauss(0, 0.003), rnd.gauss(0, 0.005))) * hh
        cam.data.lens = 32 + 10 * ss(24.6, 26.3, t); cam.data.keyframe_insert('lens', frame=g)
        key_cam(cam, g, pos + jit, tgt, roll=rnd.gauss(0, 0.006) * hh)


SHOTS_B['9'] = shot9_long


# sweeping versions of 12 and 13: add an arc to the existing moves
_old12, _old13 = shot12, shot13
def shot12_sweep():
    _old12()
    for g in range(FIRST, LAST + 1):
        k = (T(g) - 26.3) / 3.0
        a = math.radians(-18 + 36 * k)
        pos = Vector((-0.6 + 1.7 * k, -2.35 + 0.35 * math.sin(math.pi * k), 1.45 + 0.25 * k))
        key_cam(cam, g, pos, Vector((0.35 + 0.2 * k, 0.9, 1.5)), roll=0.03 * math.sin(math.pi * k))
SHOTS_B['12'] = shot12_sweep


def shot13_sweep():
    _old13()
    for g in range(FIRST, LAST + 1):
        k = (T(g) - 29.2) / 6.5; k2 = k * k * (3 - 2 * k) * 0.7 + k * 0.3
        a = math.radians(-35 + 55 * k2); d = 6.6 - 2.4 * k2
        pos = Vector((math.sin(a) * d, -math.cos(a) * d, 1.9 - 0.45 * k2))
        key_cam(cam, g, pos, Vector((0, 0, 1.15 + 0.05 * k2)))
SHOTS_B['13'] = shot13_sweep
