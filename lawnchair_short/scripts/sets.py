"""Sets and big models: lawn chair, vehicles, houses, street/backyard, living room, sky."""
from lib import *
import vrml, props, chars, mocap, random

def lawn_chair(name='lawn_chair', webbing=True):
    r, new = imp(A + '/props/lawn_chair/source/Chair fbx.fbx', name)
    ms = meshes(r)
    alu = new_mat('chair_alu', (.78, .79, .8), rough=.3, metal=1)
    for o in ms:
        for i, m in enumerate(o.data.materials):
            if m and ('Leather' in m.name):
                m2 = m.copy(); o.data.materials[i] = m2; b = bsdf(m2)
                for l in list(b.inputs['Base Color'].links): m2.node_tree.links.remove(l)
                # 1980s folding-chair webbing: green / white straps from the cushion's own coords
                nt = m2.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sx.inputs[0])
                def band(sock, f):
                    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = f; nt.links.new(sock, mu.inputs[0])
                    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; nt.links.new(mu.outputs[0], fr.inputs[0])
                    lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = .5; nt.links.new(fr.outputs[0], lt.inputs[0]); return lt.outputs[0]
                mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(band(sx.outputs['X'], 4), mx.inputs[0])
                mx.inputs[6].default_value = (.08, .38, .16, 1); mx.inputs[7].default_value = (.92, .92, .88, 1)
                nt.links.new(mx.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .8
            elif m and ('Paint' in m.name or 'Bending' in m.name):
                o.data.materials[i] = alu
    r['seat_top'] = .565; return r

def seat(arm, chair, clip='tv_channel_surf', t=2.0, dur=.2, at=(0, 0, 0), heading=0, start_frame=1, seq=None, squash=.012):
    """mocap-seated character + the real chair fitted under him (chair scaled a few % so the seat meets the body, feet stay on the floor)"""
    if seq is None:
        seq = mocap.Sequence(fps=30); seq.add(clip, start=t, end=t + dur)
    res = mocap.apply(arm, seq, start_frame=start_frame, at=(at[0], at[1]), heading=heading, floor_z=at[2])
    bpy.context.scene.frame_set(start_frame); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); hb = None
    for pb in arm.pose.bones:
        if mocap.canonical(pb.name) == 'Hips': hb = pb
    H = arm.matrix_world @ hb.head
    butt = 1e9
    for o in mocap.body_meshes(arm):
        e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); p = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]; e.to_mesh_clear()
        near = p[(np.linalg.norm(p[:, :2] - np.array(H)[:2], axis=1) < .13) & (p[:, 2] > H.z - .25)]
        if len(near): butt = min(butt, near[:, 2].min())
    s = (butt - at[2] + squash) / chair['seat_top']
    chair.scale = (s, s, s); a = math.radians(heading)
    fwd = Vector((math.sin(a), -math.cos(a), 0))
    chair.rotation_euler = (0, 0, a); chair.location = Vector((H.x, H.y, at[2])) - fwd * (.10 * s)
    return res, s

def jet(name='jet', gear=True):
    """Yak42 repainted plain white with a generic blue cheat-line; no airline name, no registration"""
    inner = vrml.load(WORK + '/yak/Yak42.wrl', A + '/vehicles/yak42/textures', name + '_in')
    r = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(r); inner.parent = r
    white = new_mat('jet_white', (.93, .94, .95), rough=.28, coat=.5)
    m = bpy.data.materials.new('jet_fuselage'); m.use_nodes = True; nt = m.node_tree; b = bsdf(m); b.inputs['Roughness'].default_value = .28; b.inputs['Coat Weight'].default_value = .5
    glass = new_mat('jet_glass', (.02, .03, .05), rough=.05, spec=1, coat=1); metal = new_mat('jet_metal', (.6, .62, .64), rough=.3, metal=1)
    tyre = new_mat('jet_tyre', (.03, .03, .03), rough=.8)
    bpy.context.view_layer.update()
    for o in meshes(r):
        nm = o.data.materials[0].name if o.data.materials else ''
        par = o.parent.name if o.parent else ''
        if 'kabina' in o.name or 'kabina' in par: assign(o, glass)
        elif 'koleso' in nm or 'Torus' in o.name: assign(o, tyre)
        elif nm.startswith('col') and 'fuzel' not in o.name and 'Line' not in o.name: assign(o, metal)
        elif 'dvig' in nm and 'korp' not in nm: assign(o, metal)
        else: assign(o, white)
    normalise(r, length=36.4, axis=1)
    # blue cheat line + window band on the fuselage, from world Z at rest (object coords of the wrapper)
    lo, hi = wbounds(meshes(r))
    fz = [o for o in meshes(r) if o.name.startswith('fuzel')]
    flo, fhi = wbounds(fz); zc = (flo[2] + fhi[2]) / 2
    tc = nt.nodes.new('ShaderNodeNewGeometry'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Position'], sx.inputs[0])
    # NOTE world position: fine for stills / jets flying level; baked to object coords in the animation build
    def rng(lo_, hi_):
        a_ = nt.nodes.new('ShaderNodeMath'); a_.operation = 'GREATER_THAN'; a_.inputs[1].default_value = lo_; nt.links.new(sx.outputs['Z'], a_.inputs[0])
        b_ = nt.nodes.new('ShaderNodeMath'); b_.operation = 'LESS_THAN'; b_.inputs[1].default_value = hi_; nt.links.new(sx.outputs['Z'], b_.inputs[0])
        c_ = nt.nodes.new('ShaderNodeMath'); c_.operation = 'MULTIPLY'; nt.links.new(a_.outputs[0], c_.inputs[0]); nt.links.new(b_.outputs[0], c_.inputs[1]); return c_.outputs[0]
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(rng(zc - .02, zc + .30), mx.inputs[0]); mx.inputs[6].default_value = (.93, .94, .95, 1); mx.inputs[7].default_value = (.05, .16, .45, 1)
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    for o in fz:
        if len(o.data.polygons) > 100: assign(o, m)
    # cabin windows: small dark rounded panes along the stripe
    wm = new_mat('jet_window', (.02, .03, .05), rough=.08, spec=1)
    if not gear:
        for o in meshes(r):
            l, h = wbounds([o])
            if h[2] < flo[2] + .25 or ('Torus' in o.name) or ('koleso' in (o.data.materials[0].name)): o.hide_render = True
    r['fus_z'] = float(zc); return wrap(r)

def truck(name='truck'):
    r, new = imp(A + '/vehicles/semi_truck/Semi_Truck_Baked.usdz', name); normalise(r, length=2.55, axis=0); return wrap(r)

def police_car(name='police_car'):
    r, new = imp(A + '/vehicles/police_cruiser_70s/Generic_70s_Police_Cruiser.usdz', name); normalise(r, length=5.5, axis=1); return wrap(r)

def house(kind='a', name='house', color=None, yaw=0.0):
    p = {'a': '/buildings/suburban_house/Suburban_House.usdz', 'b': '/buildings/suburban_shabby_house/Suburban_shabby_house.usdz'}[kind]
    r, new = imp(A + p, name); normalise(r, **({'length': 12.5, 'axis': 0} if kind == 'a' else {'length': 10, 'axis': 1}))
    if color:
        for o in meshes(r):
            for i, m in enumerate(o.data.materials):
                if m and (m.name.startswith('Siding') or m.name.startswith('HouseBase')):
                    m2 = m.copy(); o.data.materials[i] = m2; tint(m2, color, sat=0.0, val=1.7)
    w = bpy.data.objects.new(name + '_w', None); bpy.context.scene.collection.objects.link(w); r.parent = w; w.rotation_euler = (0, 0, yaw); return w

def tv(name='retro_tv'):
    r, new = imp(A + '/props/retro_tv/Retro_TV.usdz', name)
    for o in list(meshes(r)):
        if 'brand' in o.name.lower(): bpy.data.objects.remove(o)        # no brand names / text on screen
    normalise(r, length=.62, axis=1); return wrap(r)

def living_room(name='living_room'):
    r, new = imp(A + '/buildings/living_room/Living_Room.usdz', name)
    plain = {}
    for o in list(meshes(r)):
        mn = o.data.materials[0].name if o.data.materials else ''
        if mn in ('lambert28SG', 'lambert29SG', 'lambert30SG', 'lambert31SG', 'lambert12SG', 'lambert18SG', 'lambert13SG'):   # + modern game console   # film posters / flat-screen TV / wall art: real brands, not 1982
            bpy.data.objects.remove(o)
    normalise(r, height=2.7); return wrap(r)

def tex_mat(name, file, scale, rough=.9, tintc=None):
    m = new_mat(name, (.5, .5, .5), rough=rough); nt = m.node_tree
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{WORK}/ph/tex/{file}.jpg', check_existing=True)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], bsdf(m).inputs['Base Color'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .4; nt.links.new(t.outputs[0], b.inputs['Height']); nt.links.new(b.outputs[0], bsdf(m).inputs['Normal'])
    if tintc: tint(m, tintc, sat=1.0, val=1.0)
    return m

def grass_mat():
    return tex_mat('lawn', 'leafy_grass', .45, tintc=(.55, 1.0, .45))

def asphalt():
    return tex_mat('asphalt', 'asphalt_02', .3, rough=.85)

def plane(name, size, loc, mat):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc); o = bpy.context.object; o.name = name; o.scale = (size[0], size[1], 1); bpy.ops.object.transform_apply(scale=True); assign(o, mat); return o

HOUSE_COLS = [(.85, .78, .55), (.6, .75, .8), (.9, .9, .85), (.8, .6, .5), (.65, .78, .6), (.9, .82, .7), (.75, .7, .85), (.82, .82, .62)]

def neighborhood(seed=5, with_poles=True, streets=(-2, -1, 0, 1, 2), lots=range(-8, 9)):
    """Larry's suburb: parallel streets along X every 74 m (street 0 at y=0), houses on both sides of every street,
    fenced backyards between the rows, palms, power poles on street 0, ocean far to -Y. Larry's lot: x=0, +Y side of street 0."""
    rnd = random.Random(seed); out = {}
    plane('ground', (1600, 1600), (0, 0, -.02), grass_mat())
    walk = props.noise_bump(new_mat('sidewalk', (.55, .54, .5), rough=.9), 200, .3); line = new_mat('roadline', (.85, .7, .15), rough=.7)
    road = asphalt(); lot = 20.0; SP = 74.0; houses = []; protos = {}; x0 = lots[0] * lot - 30; x1 = lots[-1] * lot + 30; L = x1 - x0; xc = (x0 + x1) / 2
    def proto(kind, ci):
        if (kind, ci) not in protos:
            protos[(kind, ci)] = house(kind, f'houseproto_{kind}{ci}', HOUSE_COLS[ci]); protos[(kind, ci)].location = (0, 0, -500)
        return protos[(kind, ci)]
    dash = plane('dash', (3, .14), (0, 0, .004), line); drive = plane('drive', (3.2, 9), (0, 0, .006), walk)
    fproto = props.fence(lot, 1.8, 'fenceproto', seed=3); fside = props.fence(14, 1.8, 'fenceside', seed=4)
    palms = [props.palm(rnd.uniform(9, 14), 'palmproto', seed=rnd.randrange(999), lean=rnd.uniform(.1, .8)) for _ in range(6)]
    pal = []; fm = []
    for sidx in streets:
        ys = sidx * SP
        plane('road', (L, 8), (xc, ys, 0), road)
        for sy in (-1, 1): plane('walk', (L, 1.6), (xc, ys + sy * 5.0, .012), walk)
        for i in range(int(L / 9)):
            d = dash.copy(); bpy.context.scene.collection.objects.link(d); d.location = (x0 + 4 + i * 9, ys, .004)
        for row, sy in enumerate((1, -1)):
            for i in lots:
                x = i * lot; kind = 'a' if (i + row + sidx) % 2 == 0 else 'b'
                h = dup(proto(kind, rnd.randrange(len(HOUSE_COLS))), f'house_{sidx}_{row}_{i}')
                h.rotation_euler = (0, 0, {'a': (math.pi if sy > 0 else 0), 'b': (0 if sy > 0 else math.pi)}[kind]); h.location = (x, ys + sy * 15.5, 0); houses.append(h)
                d = drive.copy(); bpy.context.scene.collection.objects.link(d); d.location = (x + 6.5, ys + sy * 10.3, .006)
                if sy > 0:
                    f = fproto.copy(); bpy.context.scene.collection.objects.link(f); f.location = (x - lot / 2, ys + sy * 37, 0); fm.append(f)       # back fence (shared with the row behind)
                f = fside.copy(); bpy.context.scene.collection.objects.link(f); f.rotation_euler = (0, 0, math.pi / 2); f.location = (x - lot / 2 + .5, ys + (23 if sy > 0 else -37), 0); fm.append(f)
                if rnd.random() < .7:
                    p = palms[rnd.randrange(6)].copy(); bpy.context.scene.collection.objects.link(p); p.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
                    p.location = (x + 9.3 + rnd.uniform(-1, 1), ys + sy * 6.4, 0); pal.append(p)
    for o in [dash, drive, fproto, fside] + palms: o.location = (0, 0, -500)
    for cx in (x0 + 4, x1 - 4): plane('crossroad', (8, (streets[-1] - streets[0]) * SP + 100), (cx, (streets[0] + streets[-1]) * SP / 2, .001), road)
    out['houses'] = houses; out['fences'] = fm; out['yard'] = (0, 30, 0); out['palms'] = pal
    if with_poles:
        poles = []; wm = new_mat('wire', (.03, .03, .03), rough=.5)
        for i in range(-6, 7):
            p = props.power_pole('pole'); p.location = (i * 28.0, -6.6, 0); p.rotation_euler = (0, 0, math.pi / 2); poles.append(p)
        bpy.context.view_layer.update(); wires = []
        for a, b in zip(poles[:-1], poles[1:]):
            for q in a['wire_points']:
                pa = a.matrix_world @ Vector(q); pb = b.matrix_world @ Vector(q); wires.append(props.wire(pa, pb, .55, .009, 'wire', wm))
        out['poles'] = poles; out['wires'] = wires
    sea = new_mat('ocean', (.02, .12, .22), rough=.08, spec=1); plane('ocean', (6000, 3000), (0, -1900, .0), sea)
    sand = new_mat('sand', (.75, .68, .5), rough=.95); plane('beach', (6000, 60), (0, -380, -.01), sand)
    return out

def hdri(name='kloofendal_48d_partly_cloudy_puresky', strength=1.0, rot=0.0):
    s = bpy.context.scene; w = bpy.data.worlds.new('hdri'); s.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); e = nt.nodes.new('ShaderNodeTexEnvironment')
    e.image = bpy.data.images.load(f'{WORK}/ph/{name}_2k.hdr'); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    mp.inputs['Rotation'].default_value = (0, 0, rot); nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength; nt.links.new(bg.outputs[0], out.inputs[0])

def cloud_layer(z=0.0, size=40000, name='clouds'):
    """white cloud deck seen from above: big displaced plane with soft holes"""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=220, size=size, location=(0, 0, z)); o = bpy.context.object; o.name = name
    tex = bpy.data.textures.new('cl', 'CLOUDS'); tex.noise_scale = size / 28; tex.noise_depth = 4
    md = o.modifiers.new('d', 'DISPLACE'); md.texture = tex; md.strength = size / 110; md.texture_coords = 'OBJECT'
    m = new_mat('cloud', (1, 1, 1), rough=1.0, spec=0.0); nt = m.node_tree; b = bsdf(m)
    b.inputs['Subsurface Weight'].default_value = 1; b.inputs['Subsurface Radius'].default_value = (300, 300, 300); b.inputs['Emission Color'].default_value = (1, 1, 1, 1); b.inputs['Emission Strength'].default_value = .25
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 11; n.inputs['Detail'].default_value = 8; n.inputs['Roughness'].default_value = .6
    tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Generated'], n.inputs[0])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .40; cr.color_ramp.elements[1].position = .52
    nt.links.new(n.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Alpha'])
    assign(o, m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def _bvh(objs):
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); V = []; F = []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world; n = len(V)
        V += [mw @ v.co for v in me.vertices]; F += [[n + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)

def rest_on(obj, obstacles, start_drop=.15, step=.003, gap=.004, max_up=.6):
    """drop `obj` straight down onto `obstacles` (real evaluated meshes, exact triangle test): returns with it resting on top, touching nothing"""
    bpy.context.view_layer.update(); tree = _bvh(obstacles); z0 = obj.location.z
    def hits(z):
        obj.location.z = z; bpy.context.view_layer.update(); return len(_bvh([obj]).overlap(tree))
    z = z0 - start_drop
    while z < z0 + max_up and hits(z): z += step        # rise out of anything it starts inside
    while z > z0 - 1.0 and not hits(z - step): z -= step  # then settle down until first contact
    obj.location.z = z + gap; bpy.context.view_layer.update()
    return hits(obj.location.z)

def intersections(a_objs, b_objs):
    bpy.context.view_layer.update(); return len(_bvh(a_objs).overlap(_bvh(b_objs)))
