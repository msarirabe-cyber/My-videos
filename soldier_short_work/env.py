"""Environment builders for the soldier Short: night world, ocean, sand, jungle scatter, boat, splash."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix
from chars import mat, _box, _cyl, ASSETS

JUNGLE_PARTS = {
    'palm2': ('Palm_Tree_2_Main_0', 'Palm_Tree_2_Leaves_0'), 'palm3': ('Palm_Tree_3_Main_0', 'Palm_Tree_3_Leaves_0'),
    'palm4': ('Palm_Tree_4_Main_0', 'Palm_Tree_4_Leaves_0'), 'palm5': ('Palm_Tree_5_Main_0', 'Palm_Tree_5_Leaves_0'),
    'jt4': ('Jungle_Tree_4_0', 'Jungle_Tree_4_1'), 'jt5': ('Jungle_Tree_5_0', 'Jungle_Tree_5_1'),
    'jt6': ('Jungle_Tree_6_0', 'Jungle_Tree_6_1'), 'jt7': ('Jungle_Tree_7_Main_0', 'Jungle_Tree_7_Leaves_0'),
    'rock1': ('Rock_1_0',), 'rock2': ('Rock_2_0',), 'rock3': ('Rock_3_0',), 'grass': ('Grass_0',),
}
PALMS = ['palm2', 'palm3', 'palm4', 'palm5']; BROAD = ['jt4', 'jt5', 'jt6', 'jt7']; ROCKS = ['rock1', 'rock2', 'rock3']


def night_world(strength=0.6, hdr='qwantani_night_puresky_4k.hdr', rot=0.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(ASSETS, hdr))
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    mp.inputs['Rotation'].default_value = (0, 0, rot)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], env.inputs['Vector'])
    bg = nt.nodes['Background']; nt.links.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    return w


def moon(energy=0.9, rot=(50, 0, -140), color=(0.62, 0.74, 1.0)):
    ld = bpy.data.lights.new('Moon', 'SUN'); ld.energy = energy; ld.color = color; ld.angle = math.radians(1.0)
    o = bpy.data.objects.new('Moon', ld); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot]
    return o


def point_light(name, loc, energy, color=(1.0, 0.55, 0.2), radius=0.05):
    ld = bpy.data.lights.new(name, 'POINT'); ld.energy = energy; ld.color = color; ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(o); o.location = loc
    return o


def ocean(size=200.0, res=10, wave_scale=0.6, choppy=0.6, loc=(0, 0, 0), frames=200, spatial=20.0):
    bpy.ops.mesh.primitive_plane_add(size=2, location=loc); o = bpy.context.object; o.name = 'Ocean'
    md = o.modifiers.new('Ocean', 'OCEAN')
    md.geometry_mode = 'GENERATE'; md.size = 1.0; md.spatial_size = int(spatial); md.repeat_x = md.repeat_y = max(1, int(size / spatial))
    md.resolution = res; md.wave_scale = wave_scale; md.choppiness = choppy; md.wind_velocity = 6
    md.time = 0.0
    md.keyframe_insert('time', frame=1); md.time = frames / 30.0; md.keyframe_insert('time', frame=frames + 1)
    if o.animation_data and o.animation_data.action:
        try:
            for fc in o.animation_data.action.fcurves:
                for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        except Exception: pass
    o.location = (loc[0] - size / 2, loc[1] - size / 2, loc[2])
    m = bpy.data.materials.new('Sea'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.005, 0.02, 0.03, 1); b.inputs['Roughness'].default_value = 0.14
    b.inputs['IOR'].default_value = 1.33; b.inputs['Transmission Weight'].default_value = 0.3
    o.data.materials.append(m)
    return o


def sand_plane(size, loc, height_fn=None, res=120, name='Sand', color=(0.38, 0.32, 0.22)):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=res, y_subdivisions=res, size=size, location=loc)
    o = bpy.context.object; o.name = name
    if height_fn:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co; v.co.z = height_fn(w.x, w.y) - loc[2]
    for f in o.data.polygons: f.use_smooth = True
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3; n.inputs['Detail'].default_value = 8
    cr = nt.nodes.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = (color[0] * 0.75, color[1] * 0.75, color[2] * 0.75, 1); cr.color_ramp.elements[1].color = (*color, 1)
    nt.links.new(n.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.9
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 60
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.3
    nt.links.new(n2.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    o.data.materials.append(m)
    return o


_JCACHE = {}


def jungle_assets():
    """Import the Jungle Trees pack once; return {name: collection} with each item's origin at its base."""
    if _JCACHE: return _JCACHE
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=os.path.join(ASSETS, 'Jungle_Trees.usdz'))
    new = [o for o in bpy.data.objects if o not in before]
    lib = bpy.data.collections.new('JungleLib'); bpy.context.scene.collection.children.link(lib)
    lib.hide_render = True; lib.hide_viewport = True
    bylabel = {o.name: o for o in new if o.type == 'MESH'}
    for key, parts in JUNGLE_PARTS.items():
        objs = [bylabel[p] for p in parts if p in bylabel]
        if not objs: continue
        pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
        trunk = objs[0]
        tp = [trunk.matrix_world @ Vector(c) for c in trunk.bound_box]
        base = Vector(((min(p.x for p in tp) + max(p.x for p in tp)) / 2, (min(p.y for p in tp) + max(p.y for p in tp)) / 2, min(p.z for p in pts)))
        col = bpy.data.collections.new('J_' + key); lib.children.link(col)
        for o in objs:
            c = o.copy(); c.data = o.data.copy(); c.parent = None
            c.matrix_world = Matrix.Translation(-base) @ o.matrix_world
            col.objects.link(c)
        _JCACHE[key] = col
    for o in new:
        if o.name in bpy.data.objects: bpy.data.objects.remove(o)
    return _JCACHE


def instance(key, loc, rot_z=0.0, scale=1.0, name=None):
    col = jungle_assets()[key]
    e = bpy.data.objects.new(name or ('I_' + key), None); e.instance_type = 'COLLECTION'; e.instance_collection = col
    e.location = loc; e.rotation_euler = (0, 0, rot_z); e.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(e)
    return e


def scatter(n, region_fn, ground_fn, keys, scale=(4, 6), seed=1, min_dist=0.0, tilt=0.0):
    rnd = random.Random(seed); placed = []
    tries = 0
    while len(placed) < n and tries < n * 50:
        tries += 1
        x, y = region_fn(rnd)
        if min_dist and any((x - a) ** 2 + (y - b) ** 2 < min_dist ** 2 for a, b in placed): continue
        placed.append((x, y))
        e = instance(rnd.choice(keys), (x, y, ground_fn(x, y) - 0.05), rnd.uniform(0, 6.28), rnd.uniform(*scale))
        if tilt: e.rotation_euler.x = rnd.uniform(-tilt, tilt); e.rotation_euler.y = rnd.uniform(-tilt, tilt)
    return placed


def build_boat(name='Boat'):
    """Small wooden dinghy: half ellipsoid hull, bow toward +Y, keel at z=0, ~3.6 m long."""
    wood = mat('BoatWood', (0.09, 0.055, 0.03), 0.75); dark = mat('BoatDark', (0.04, 0.03, 0.02), 0.9)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0, location=(0, 0, 0))
    hull = bpy.context.object; hull.name = name
    bm = bmesh.new(); bm.from_mesh(hull.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.02], context='VERTS')
    for v in bm.verts:
        y = v.co.y
        v.co.x *= 0.68 * (1 - 0.35 * max(0, y) ** 2)        # narrower, pointed bow
        v.co.y *= 1.8; v.co.z = (v.co.z + 0.0) * 0.55 + 0.55
    bm.to_mesh(hull.data); bm.free()
    for f in hull.data.polygons: f.use_smooth = True
    sol = hull.modifiers.new('t', 'SOLIDIFY'); sol.thickness = 0.035; sol.offset = 1
    hull.data.materials.append(wood)
    bm = bmesh.new()
    for y in (-0.7, 0.35): _box(bm, (0, y, 0.38), (1.15, 0.24, 0.04))
    _box(bm, (0, 1.2, 0.48), (0.55, 0.45, 0.04))
    me2 = bpy.data.meshes.new(name + 'Seats'); bm.to_mesh(me2); bm.free(); me2.materials.append(dark)
    seats = bpy.data.objects.new(name + 'Seats', me2); bpy.context.scene.collection.objects.link(seats); seats.parent = hull
    return hull


def splash(loc, frame, count=900, speed=3.2, name='Splash'):
    """Droplet burst + expanding foam ring at `frame`."""
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_circle_add(radius=0.35, fill_type='NGON', location=loc); em = bpy.context.object; em.name = name + 'Emit'
    em.hide_render = True
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(0, 0, -50)); drop = bpy.context.object; drop.name = name + 'Drop'
    water = bpy.data.materials.new('Droplet'); water.use_nodes = True; wb = water.node_tree.nodes['Principled BSDF']
    wb.inputs['Base Color'].default_value = (0.8, 0.9, 1, 1); wb.inputs['Transmission Weight'].default_value = 0.6
    wb.inputs['Roughness'].default_value = 0.05; wb.inputs['Emission Color'].default_value = (0.5, 0.65, 0.8, 1); wb.inputs['Emission Strength'].default_value = 0.6
    drop.data.materials.append(water)
    md = em.modifiers.new('P', 'PARTICLE_SYSTEM'); ps = md.particle_system.settings
    ps.count = count; ps.frame_start = frame; ps.frame_end = frame + 4; ps.lifetime = 40; ps.lifetime_random = 0.5
    ps.normal_factor = speed; ps.factor_random = speed * 0.6; ps.object_align_factor = (0, 0, speed * 0.4)
    ps.render_type = 'OBJECT'; ps.instance_object = drop; ps.particle_size = 0.03; ps.size_random = 0.7
    ps.emit_from = 'FACE'; ps.use_emit_random = True
    em.show_instancer_for_render = False
    # foam ring
    bpy.ops.mesh.primitive_circle_add(radius=1.0, fill_type='NGON', location=(loc[0], loc[1], loc[2] + 0.03)); ring = bpy.context.object; ring.name = name + 'Ring'
    ring.scale = (0.3, 0.3, 1); ring.keyframe_insert('scale', frame=frame)
    ring.scale = (2.2, 2.2, 1); ring.keyframe_insert('scale', frame=frame + 30)
    fm = bpy.data.materials.new('Foam'); fm.use_nodes = True; fb = fm.node_tree.nodes['Principled BSDF']
    fb.inputs['Base Color'].default_value = (0.7, 0.78, 0.85, 1); fb.inputs['Roughness'].default_value = 0.6
    fnz = fm.node_tree.nodes.new('ShaderNodeTexNoise'); fnz.inputs['Scale'].default_value = 9; fnz.inputs['Detail'].default_value = 10
    frm = fm.node_tree.nodes.new('ShaderNodeMapRange'); frm.inputs[1].default_value = 0.5; frm.inputs[2].default_value = 0.65
    fm.node_tree.links.new(fnz.outputs['Fac'], frm.inputs[0])
    fmul = fm.node_tree.nodes.new('ShaderNodeMath'); fmul.operation = 'MULTIPLY'
    fm.node_tree.links.new(frm.outputs[0], fmul.inputs[0])
    fm.node_tree.links.new(fmul.outputs[0], fb.inputs['Alpha'])
    alpha_sock = fmul.inputs[1]
    for fr, v in ((max(1, frame - 1), 0.0), (frame + 3, 0.8), (frame + 34, 0.0)):
        alpha_sock.default_value = v; alpha_sock.keyframe_insert('default_value', frame=fr)
    ring.data.materials.append(fm)
    return em


def render_settings(res=(540, 960), samples=16, exposure=0.0):
    sc = bpy.context.scene
    eng = os.environ.get('ENGINE', 'CYCLES')
    sc.render.use_motion_blur = False
    sc.render.use_persistent_data = True                      # keep BVH/textures between frames
    if eng == 'EEVEE':
        sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = max(8, samples)
        try: sc.eevee.use_shadows = True; sc.eevee.use_raytracing = False
        except Exception: pass
    else:
        sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.denoising_prefilter = 'FAST'
    except Exception: pass
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 12; sc.cycles.volume_bounces = 0
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
    sc.render.fps = 30
