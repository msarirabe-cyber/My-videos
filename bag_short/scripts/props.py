"""Props: Poly Haven (CC0) imports + code-built props (real sizes, bevelled, real materials)."""
import bpy, bmesh, math, os
from mathutils import Vector

PH = '/root/ph'
REPO = '/home/user/My-videos'


def mat(name, color, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


def _import_gltf(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def group(name, objs, loc=(0, 0, 0), rot_z=0.0, scale=1.0):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    for o in objs:
        if o.parent is None:
            o.parent = e
    e.location = loc; e.rotation_euler = (0, 0, math.radians(rot_z)); e.scale = (scale,) * 3
    return e


def polyhaven(asset, name=None, loc=(0, 0, 0), rot_z=0.0, scale=1.0):
    d = os.path.join(PH, asset)
    f = [x for x in os.listdir(d) if x.endswith('.gltf')][0]
    objs = _import_gltf(os.path.join(d, f))
    return group(name or asset, objs, loc, rot_z, scale), objs


def till(loc=(0, 0, 0), rot_z=0.0):
    """Poly Haven CashRegister_01 with its labels/stickers/banknote removed (median-cleaned texture)."""
    g, objs = polyhaven('CashRegister_01', 'till', loc, rot_z)
    for o in objs:
        for sl in getattr(o, 'material_slots', []):
            if sl.material and sl.material.use_nodes:
                for n in sl.material.node_tree.nodes:
                    if n.type == 'TEX_IMAGE' and n.image and 'diff' in n.image.name and 'glass' not in n.image.name:
                        n.image = bpy.data.images.load(REPO + '/bag_short/tex/till_clean.jpg')
    return g, objs


def cctv_monitor(screen_image, loc=(0, 0, 0), rot_z=0.0, w=0.42, h=0.34, d=0.36):
    """Grey CRT security monitor: bevelled casing, tapered back, recessed screen showing `screen_image`."""
    case = mat('monitor_case', (0.20, 0.21, 0.23), 0.5)
    parts = []
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, h / 2))
    front = bpy.context.object; front.scale = (w, 0.08, h)
    bv = front.modifiers.new('b', 'BEVEL'); bv.width = 0.015; bv.segments = 3
    parts.append(front)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, (d - 0.08) / 2 + 0.04, h / 2))
    back = bpy.context.object; back.scale = (w * 0.8, d - 0.08, h * 0.8)
    bm = bmesh.new(); bm.from_mesh(back.data)
    for v in bm.verts:
        if v.co.y > 0:
            v.co.x *= 0.6; v.co.z *= 0.6
    bm.to_mesh(back.data); bm.free()
    bv = back.modifiers.new('b', 'BEVEL'); bv.width = 0.02; bv.segments = 3
    parts.append(back)
    for o in parts:
        o.data.materials.append(case)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -0.0405, h / 2 + 0.01), rotation=(math.radians(90), 0, 0))
    scr = bpy.context.object; scr.name = 'cctv_screen'; scr.scale = (w * 0.8, h * 0.72, 1)
    m = bpy.data.materials.new('cctv_screen'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.3
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(screen_image); im.extension = 'CLIP'
    nt.links.new(im.outputs[0], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs['Surface'])
    m['no_toon'] = True; scr.data.materials.append(m); parts.append(scr)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=0.004, location=(w * 0.4, -0.041, 0.035), rotation=(math.radians(90), 0, 0))
    led = bpy.context.object; led.data.materials.append(mat('led', (0.1, 0.9, 0.2))); parts.append(led)
    g = group('cctv_monitor', parts, loc, rot_z)
    return g, parts


def retro_monitor(screen_image=None, loc=(0, 0, 0), rot_z=0.0, height=0.42):
    """Retro TV (assets, CC BY) as a CCTV monitor: no antennas, no brand text, screen = image."""
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=REPO + '/assets/props/retro_tv/Retro_TV.usdz')
    objs = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in objs if o.type == 'MESH']
    for o in meshes:
        if any(k in o.name for k in ('antina', 'brand', 'Text')):
            o.hide_render = True; o.hide_viewport = True
    bpy.context.view_layer.update()
    vis = [o for o in meshes if not o.hide_render]
    pts = [o.matrix_world @ Vector(c) for o in vis for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    s = height / (hi.z - lo.z)
    g = group('cctv_monitor', objs)
    g.scale = (s,) * 3
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in vis for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    g.location = Vector(loc) - Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    g.rotation_euler.z = math.radians(rot_z)
    if screen_image:
        scr = [o for o in meshes if 'screen_0' in o.name and 'base' not in o.name][0]
        m = bpy.data.materials.new('cctv_screen'); m.use_nodes = True
        nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Strength'].default_value = 1.4
        tc = nt.nodes.new('ShaderNodeTexCoord'); im = nt.nodes.new('ShaderNodeTexImage')
        im.image = bpy.data.images.load(screen_image); im.extension = 'CLIP'
        mp = nt.nodes.new('ShaderNodeMapping')
        nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
        g.matrix_world  # noqa
        # screen faces +X in the USD (dims: thin along X) -> use Generated Y/Z as image U/V
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); com = nt.nodes.new('ShaderNodeCombineXYZ')
        nt.links.new(tc.outputs['Generated'], sep.inputs[0])
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
        nt.links.new(sep.outputs['Y'], inv.inputs[1])
        nt.links.new(inv.outputs[0], com.inputs['X']); nt.links.new(sep.outputs['Z'], com.inputs['Y'])
        nt.links.new(com.outputs[0], im.inputs['Vector'])
        nt.links.new(im.outputs[0], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs['Surface'])
        scr.data.materials.clear(); scr.data.materials.append(m)
        m['no_toon'] = True
    return g, objs


def _ring(bm, r, h, segs=40, z=0.0):
    a = [bm.verts.new((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)]
    b = [bm.verts.new((v.co.x, v.co.y, z + h)) for v in a]
    for i in range(segs):
        bm.faces.new((a[i], a[(i + 1) % segs], b[(i + 1) % segs], b[i]))


def handcuffs(loc=(0, 0, 0), rot_z=0.0):
    steel = mat('steel', (0.62, 0.64, 0.68), 0.25, 1.0)
    parts = []
    for k, x in enumerate((-0.06, 0.06)):
        bm = bmesh.new(); _ring(bm, 0.034, 0.011)
        me = bpy.data.meshes.new('cuff'); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(f'cuff{k}', me); bpy.context.scene.collection.objects.link(o)
        o.location = (x, 0, 0)
        so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.005
        bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.0015; bv.segments = 2
        o.data.materials.append(steel); parts.append(o)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x * 0.62, 0, 0.0055))      # lock box
        lb = bpy.context.object; lb.scale = (0.03, 0.02, 0.013)
        bv = lb.modifiers.new('b', 'BEVEL'); bv.width = 0.003; bv.segments = 3
        lb.data.materials.append(steel); parts.append(lb)
    for i in range(3):                                                           # chain links
        bpy.ops.mesh.primitive_torus_add(major_radius=0.007, minor_radius=0.0018, major_segments=16, minor_segments=6,
                                         location=(-0.012 + 0.012 * i, 0, 0.0055),
                                         rotation=(math.radians(90) * (i % 2), 0, 0))
        l = bpy.context.object; l.scale = (1.5, 1, 1); l.data.materials.append(steel); parts.append(l)
    for o in parts:
        for p in getattr(o.data, 'polygons', []):
            p.use_smooth = True
    return group('handcuffs', parts, loc, rot_z), parts


def cell_bars(loc=(0, 0, 0), width=2.4, height=2.5, rot_z=0.0):
    paint = mat('bars_paint', (0.16, 0.17, 0.19), 0.45, 0.6)
    parts = []
    n = int(width / 0.13)
    for i in range(n + 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=height, vertices=16,
                                            location=(-width / 2 + i * width / n, 0, height / 2))
        parts.append(bpy.context.object)
    for z in (0.08, 1.05, height - 0.08):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z))
        b = bpy.context.object; b.scale = (width + 0.06, 0.03, 0.06)
        bv = b.modifiers.new('b', 'BEVEL'); bv.width = 0.006; bv.segments = 2
        parts.append(b)
    for o in parts:
        o.data.materials.append(paint)
        for p in o.data.polygons:
            p.use_smooth = True
    return group('cell_bars', parts, loc, rot_z), parts


def brain_dome(loc=(0, 0, 0)):
    pink = mat('brain', (0.86, 0.52, 0.55), 0.45)
    parts = []
    marble = bpy.data.textures.new('gyri', 'MARBLE')
    marble.marble_type = 'SHARPER'; marble.noise_scale = 0.035; marble.turbulence = 12; marble.noise_depth = 3
    for k, sx in enumerate((-1, 1)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=64, ring_count=32,
                                             location=(sx * 0.031, 0, 0.0))
        h = bpy.context.object; h.name = f'brain_hemi{k}'; h.scale = (0.03, 0.082, 0.055)
        bpy.ops.object.transform_apply(scale=True)
        sub = h.modifiers.new('sub', 'SUBSURF'); sub.levels = 2; sub.render_levels = 3
        d = h.modifiers.new('gyri', 'DISPLACE'); d.texture = marble; d.strength = 0.012; d.texture_coords = 'LOCAL'
        d.mid_level = 0.6
        parts.append(h)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16, location=(0, 0.055, -0.035))
    cb = bpy.context.object; cb.name = 'cerebellum'; cb.scale = (0.05, 0.03, 0.024)
    bpy.ops.object.transform_apply(scale=True)
    wood = bpy.data.textures.new('folia', 'WOOD'); wood.wood_type = 'BANDNOISE'; wood.noise_scale = 0.1; wood.turbulence = 3
    d = cb.modifiers.new('f', 'DISPLACE'); d.texture = wood; d.strength = 0.003; d.texture_coords = 'LOCAL'
    parts.append(cb)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.05, vertices=16, location=(0, 0.03, -0.06),
                                        rotation=(math.radians(-20), 0, 0))
    parts.append(bpy.context.object)
    for o in parts:
        o.data.materials.append(pink)
        for p in o.data.polygons:
            p.use_smooth = True
    brain = group('brain', parts)
    brain.location = (loc[0], loc[1], loc[2] + 0.06 + 0.085)
    # stand: wooden base + small metal post, glass dome
    woodm = mat('dome_wood', (0.36, 0.20, 0.10), 0.5)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.15, depth=0.05, vertices=64, location=(loc[0], loc[1], loc[2] + 0.025))
    base = bpy.context.object; bv = base.modifiers.new('b', 'BEVEL'); bv.width = 0.01; bv.segments = 3
    base.data.materials.append(woodm)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.045, vertices=16, location=(loc[0], loc[1] + 0.03, loc[2] + 0.07))
    post = bpy.context.object; post.data.materials.append(mat('brass', (0.75, 0.55, 0.25), 0.3, 1.0))
    glass = bpy.data.materials.new('dome_glass'); glass.use_nodes = True
    nt = glass.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.2
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.85, 0.95, 1.0, 1)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY_ADD'; mm.inputs[1].default_value = 0.5; mm.inputs[2].default_value = 0.03
    nt.links.new(lw.outputs['Facing'], mm.inputs[0]); nt.links.new(mm.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    glass.surface_render_method = 'BLENDED'; glass['no_toon'] = True
    try:
        glass.lineart.mat_occlusion = 0
    except Exception:
        pass
    bm = bmesh.new()
    R, H = 0.13, 0.2
    rings = []
    for i in range(14):
        t = i / 13
        if t < 0.5:
            z, r = H * t / 0.5, R
        else:
            a = (t - 0.5) / 0.5 * math.pi / 2
            z, r = H + R * math.sin(a), R * math.cos(a) + 1e-4
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * j / 48), r * math.sin(2 * math.pi * j / 48), z)) for j in range(48)])
    for i in range(13):
        for j in range(48):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % 48], rings[i + 1][(j + 1) % 48], rings[i + 1][j]))
    me = bpy.data.meshes.new('dome'); bm.to_mesh(me); bm.free()
    dome = bpy.data.objects.new('glass_dome', me); bpy.context.scene.collection.objects.link(dome)
    dome.location = (loc[0], loc[1], loc[2] + 0.05)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(glass)
    return dict(brain=brain, base=base, post=post, dome=dome)


def crumpled_bag(loc=(0, 0, 0), size=0.12):
    """A scrunched-up clear carrier bag (held in a hand)."""
    import chars
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=size / 2, location=loc)
    o = bpy.context.object; o.name = 'crumpled_bag'; o.scale = (1, 0.8, 1.3)
    t = bpy.data.textures.new('crumple', 'VORONOI'); t.noise_scale = 0.02
    d = o.modifiers.new('c', 'DISPLACE'); d.texture = t; d.strength = 0.03; d.texture_coords = 'LOCAL'
    o.data.materials.append(chars.plastic_material('crumpled_plastic'))
    return o
