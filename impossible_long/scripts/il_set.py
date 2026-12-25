"""impossible_long - the set: ONE bright living room by day ("Living Room" by Carlos Miguel Vieira Maciel, CC BY 4.0,
assets/buildings/living_room) with its open balcony, posters and TV repainted (il_art.py), a ceiling over the room,
the sky (Nishita) outside, a lawn and pine trees below the balcony, and the props built here:
  tall wooden side table (the ring finger hand rests on it)   -> rf_set.tall_table
  straight wooden dining chair (the stand-up beat)            -> chair()
  glass of water (the swallow beat)                           -> glass()
  "Stand mirror" by Jones Studio (CC BY 4.0, assets/props/stand_mirror)  -> mirror()
Room axes (metres): main room x -0.9..4.45, y -5.1..0.1 (couch along y=0, TV wall at y=-5.1); balcony x -3.7..-1.0."""
import bpy, math, os, sys
from mathutils import Vector, Matrix
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'one_in_a_million_short/scripts', REPO + 'ring_finger_short/scripts']
import om_common as C
A = REPO + 'assets/'
TEX = REPO + 'impossible_long/textures/'
FLOOR_Z = 0.0572                        # top of the rug / floor boards (measured on the model)


def _bounds(objs):
    bpy.context.view_layer.update()
    vs = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    return Vector([min(v[i] for v in vs) for i in range(3)]), Vector([max(v[i] for v in vs) for i in range(3)])


def room():
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=A + 'buildings/living_room/Living_Room.usdz')
    objs = [o for o in bpy.data.objects if o not in before]
    root = C.link(bpy.data.objects.new('LR_root', None))
    for o in objs:
        if o.parent is None: o.parent = root
    root.scale = (0.01, 0.01, 0.01); root.location.z = -0.0202      # floor boards at z = 0, the rug top at 0.037
    bpy.context.view_layer.update()
    # repaint posters / TV / console (no real people, films, anime or logos on screen)
    keys = ('lambert12', 'lambert13', 'lambert18', 'lambert27', 'lambert28', 'lambert29', 'lambert30', 'lambert31')
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                base = os.path.splitext(os.path.basename(n.image.filepath or n.image.name))[0]; key = base.split('SG')[0]
                p = TEX + 'lr_%s.png' % key
                if key in keys and os.path.exists(p) and 'baseColor' in base:
                    n.image = bpy.data.images.load(p, check_existing=True); print('REPAINT', m.name, base, flush=True)
    for m in bpy.data.materials:            # the TV glass: glossy black when off
        if m.name.startswith('lambert12') and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED': n.inputs['Roughness'].default_value = 0.15
    meshes = [o for o in objs if o.type == 'MESH']
    for o in meshes:
        for p in o.data.polygons: p.use_smooth = p.use_smooth
    return root, meshes


def ceiling():
    me = bpy.data.meshes.new('il_ceiling')
    me.from_pydata([(-0.95, -5.2, 3.0), (4.5, -5.2, 3.0), (4.5, 0.2, 3.0), (-0.95, 0.2, 3.0)], [], [(3, 2, 1, 0)])
    o = C.link(bpy.data.objects.new('il_ceiling', me))
    m = bpy.data.materials.new('il_ceiling'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.86, 0.85, 0.82, 1); b.inputs['Roughness'].default_value = 0.9
    o.data.materials.append(m); return o


def side_wall():
    """the set is open on its +X side (a cut-away): close it with a plaster wall, a dark skirting board like the other
    walls, and one more calm landscape painting (il_art)"""
    def mat(name, rgb, rough):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        b.inputs['Roughness'].default_value = rough
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 6.0; n.inputs['Detail'].default_value = 8.0
        r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*[c * 0.93 for c in rgb], 1); r.color_ramp.elements[1].color = (*rgb, 1)
        nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Base Color']); return m
    def quad(name, pts, m):
        me = bpy.data.meshes.new(name); me.from_pydata(pts, [], [(0, 1, 2, 3)]); o = C.link(bpy.data.objects.new(name, me)); o.data.materials.append(m); return o
    X = 4.46
    quad('il_wall_x', [(X, 0.15, 0.0), (X, -5.15, 0.0), (X, -5.15, 3.0), (X, 0.15, 3.0)], mat('il_plaster', (0.70, 0.69, 0.66), 0.9))
    sk = mat('il_skirting', (0.06, 0.06, 0.065), 0.5)
    quad('il_skirt_x', [(X - 0.012, 0.15, 0.0), (X - 0.012, -5.15, 0.0), (X - 0.012, -5.15, 0.09), (X - 0.012, 0.15, 0.09)], sk)
    # a framed painting (one of il_art's landscapes, the right way up)
    pm = bpy.data.materials.new('il_paint_x'); pm.use_nodes = True; nt = pm.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX + 'lr_painting_x.png', check_existing=True)
    nt.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.6
    y0, y1, z0, z1 = -3.55, -1.95, 1.25, 2.30
    me = bpy.data.meshes.new('il_paint_x'); me.from_pydata([(X - 0.042, y1, z0), (X - 0.042, y0, z0), (X - 0.042, y0, z1), (X - 0.042, y1, z1)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(); uv = me.uv_layers[0].data
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv[i].uv = c
    o = C.link(bpy.data.objects.new('il_paint_x', me)); o.data.materials.append(pm)
    fr = mat('il_frame', (0.05, 0.05, 0.05), 0.4)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(X - 0.02, (y0 + y1) / 2, (z0 + z1) / 2)); f = bpy.context.object
    f.name = 'il_frame_x'; f.scale = (0.03, y1 - y0 + 0.08, z1 - z0 + 0.08); f.data.materials.append(fr)


def outside():
    """lawn below the balcony (one floor up) and pine trees, so the balcony looks out over a garden"""
    import rf_set
    g = rf_set._plane('il_lawn', -80, 60, -60, 60, -3.2, rf_set.grass_mat())
    pine = rf_set._proto('il_pine', A + 'nature/pine_forest/source/pine.glb', bpy.ops.import_scene.gltf, scale=1.0, keep='pine1')
    for i, (x, y) in enumerate([(-45, -20), (-45, 25), (-80, 0)]):
        rf_set._inst(pine, (x, y, -3.2), i * 1.1, 'il_pine_%d' % i)
    return g


def lights():
    sun = C.sunny_world(1.6)
    # daylight coming in from the balcony side + a soft fill from the ceiling (bright, clean interior)
    C.area('il_fill', (1.8, -2.6, 2.95), (1.8, -2.6, 0.0), 450, 4.0, (1.0, 0.97, 0.93))
    C.area('il_window', (-1.3, -2.6, 1.8), (2.0, -2.6, 1.0), 380, 3.0, (1.0, 0.96, 0.90))
    C.area('il_rim', (3.7, -0.4, 2.6), (1.5, -3.0, 1.0), 170, 2.0, (1.0, 0.95, 0.88))
    return sun


def wood(name='il_wood', tint=(0.42, 0.25, 0.13)):
    import rf_set
    return rf_set.wood_mat(name)


def _box(name, c, s, mat, bev=0.006):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.name = name; o.scale = s
    bpy.ops.object.transform_apply(scale=True)
    m = o.modifiers.new('bev', 'BEVEL'); m.width = bev; m.segments = 3; m.limit_method = 'ANGLE'
    o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    return o


def chair(at, yaw, name='il_chair', seat_top=None, floor=0.0):
    """a straight wooden dining chair, real size (seat 45 cm high, 44 x 42 cm, back 92 cm): legs tapered, bevelled
    edges, a seat board and a back with a top rail and three slats"""
    mat = wood(name + '_wood')
    root = C.link(bpy.data.objects.new(name, None))
    parts = []
    sw, sd = 0.44, 0.42
    sh = (seat_top - floor - 0.028) if seat_top else 0.45
    for sx in (-1, 1):
        for sy in (-1, 1):
            h = sh if sy < 0 else sh + 0.47
            parts.append(_box(name + '_leg', (sx * (sw / 2 - 0.025), sy * (sd / 2 - 0.025), h / 2), (0.036, 0.036, h), mat, 0.004))
    parts.append(_box(name + '_seat', (0, 0, sh + 0.014), (sw, sd, 0.028), mat, 0.006))
    for sx in (-1, 1): parts.append(_box(name + '_rail', (sx * (sw / 2 - 0.025), 0, sh - 0.06), (0.022, sd - 0.05, 0.05), mat, 0.003))
    parts.append(_box(name + '_rail', (0, -(sd / 2 - 0.025), sh - 0.06), (sw - 0.05, 0.022, 0.05), mat, 0.003))
    parts.append(_box(name + '_top', (0, sd / 2 - 0.025, sh + 0.41), (sw - 0.02, 0.03, 0.09), mat, 0.006))
    for k in (-1, 0, 1): parts.append(_box(name + '_slat', (k * 0.12, sd / 2 - 0.025, sh + 0.21), (0.035, 0.018, 0.30), mat, 0.003))
    for p in parts: p.parent = root
    root.location = (at[0], at[1], floor); root.rotation_euler = (0, 0, yaw)
    root['seat_z'] = sh + 0.028
    return root, parts


def glass(name='il_glass'):
    """a drinking glass (8 cm wide, 12 cm tall, 2.5 mm walls, thick base) with water 2/3 up: built by revolving a profile"""
    import bmesh
    prof = [(0.0, 0.0), (0.034, 0.0), (0.037, 0.004), (0.040, 0.12), (0.0375, 0.12), (0.0355, 0.012), (0.0, 0.012)]
    me = bpy.data.meshes.new(name); bm = bmesh.new(); n = 48; rings = []
    for k in range(n):
        a = 2 * math.pi * k / n; rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in prof])
    for k in range(n):
        A_, B_ = rings[k], rings[(k + 1) % n]
        for i in range(len(prof) - 1):
            try: bm.faces.new((A_[i], B_[i], B_[i + 1], A_[i + 1]))
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(me); bm.free()
    o = C.link(bpy.data.objects.new(name, me))
    for p in o.data.polygons: p.use_smooth = True
    gm = bpy.data.materials.new(name + '_glass'); gm.use_nodes = True; b = gm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.95, 0.97, 1.0, 1); b.inputs['Roughness'].default_value = 0.02
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.45
    o.data.materials.append(gm)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.0352, depth=0.07, location=(0, 0, 0.012 + 0.035))
    w = bpy.context.object; w.name = name + '_water'; w.parent = o
    wm = bpy.data.materials.new(name + '_water'); wm.use_nodes = True; b = wm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.85, 0.93, 1.0, 1); b.inputs['Roughness'].default_value = 0.0
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.33
    w.data.materials.append(wm)
    for p in w.data.polygons: p.use_smooth = True
    return o


def mirror(at, yaw, height=1.62, name='il_mirror'):
    """the uploaded stand mirror, scaled to a real 1.62 m, standing on the floor; its glass is a perfect mirror"""
    with bpy.data.libraries.load(A + 'props/stand_mirror/source/stand_mirror.blend') as (src, dst):
        dst.objects = [n for n in src.objects]
    obs = [o for o in dst.objects if o and o.type == 'MESH']
    for o in obs: C.link(o)
    lo, hi = _bounds(obs)
    s = height / (hi.z - lo.z)
    root = C.link(bpy.data.objects.new(name, None))
    for o in obs: o.parent = root; o.matrix_parent_inverse = Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
    root.scale = (s, s, s); root.location = (at[0], at[1], 0.0); root.rotation_euler = (0, 0, yaw)
    for o in obs:
        for m in o.data.materials:
            if m and 'mirror' in m.name.lower():
                m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
                g = nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = 0.0
                g.inputs['Color'].default_value = (0.93, 0.95, 0.96, 1)
                out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(g.outputs[0], out.inputs[0])
    bpy.context.view_layer.update()
    print('MIRROR size', [round((hi[i] - lo[i]) * s, 3) for i in range(3)], flush=True)
    return root, obs


def build():
    r, ms = room(); ceiling(); side_wall(); outside(); sun = lights()
    return dict(room=r, room_meshes=ms, sun=sun)
