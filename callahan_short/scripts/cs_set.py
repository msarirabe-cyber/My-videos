"""Callahan raft Short - world, ocean, models and props built in code.
Sky: Blender Nishita sky (built in). Ocean: Blender Ocean modifier. Props in code: solar still, water tins, food bag, fork, patch."""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix
ROOT = '/home/claude/my-videos'
A = f'{ROOT}/assets'

def mat(name, col, rough=0.5, metal=0.0, alpha=1.0, trans=0.0, ior=1.45, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Alpha'].default_value = alpha
    b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = ior
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m

def render_setup(res=(540, 960), samples=32):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
    sc.cycles.max_bounces = 6; sc.cycles.transmission_bounces = 6
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.use_motion_blur = False; sc.render.film_transparent = False; sc.view_settings.exposure = -0.6

def world(sun_elev=32, sun_rot=150, strength=0.35):
    sc = bpy.context.scene; w = bpy.data.worlds.new('sky'); w.use_nodes = True; nt = w.node_tree
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(sun_elev); sky.sun_rotation = math.radians(sun_rot)
    sky.air_density = 1.0; sky.dust_density = 0.15; sky.ozone_density = 1.2; sky.sun_disc = True
    nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = strength
    sc.world = w
    # key sun (matches the sky sun) + cool fill is the sky itself
    d = bpy.data.lights.new('sun', 'SUN'); d.energy = 2.2; d.angle = math.radians(1.5); d.color = (1.0, 0.95, 0.88)
    o = bpy.data.objects.new('sun', d); sc.collection.objects.link(o)
    az = math.radians(sun_rot); el = math.radians(sun_elev)
    o.rotation_euler = (math.pi / 2 - el, 0, az + math.pi / 2)
    return o

def ocean(size=60, repeat=6, wave_scale=0.12, choppy=0.6, time=1.0, z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, z)); o = bpy.context.object; o.name = 'ocean'
    md = o.modifiers.new('ocean', 'OCEAN'); md.geometry_mode = 'GENERATE'
    md.spatial_size = size; md.repeat_x = repeat; md.repeat_y = repeat; md.resolution = 12
    md.wave_scale = wave_scale; md.choppiness = choppy; md.wind_velocity = 6; md.wave_alignment = 0.3
    md.time = time; md.use_normals = True
    o.location = (-size * repeat / 2, -size * repeat / 2, z)
    m = mat('sea', (0.0, 0.035, 0.11), rough=0.09)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Coat Weight'].default_value = 0.3
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 8
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.08
    nt.links.new(nz.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    o.data.materials.append(m); bpy.ops.object.shade_smooth()
    # far sea out to the horizon
    bpy.ops.mesh.primitive_plane_add(size=6000, location=(0, 0, z - 0.25)); f = bpy.context.object; f.name = 'far_sea'
    f.data.materials.append(m)
    return o

def _bounds(objs):
    lo = Vector((1e9,) * 3); hi = -lo
    for o in objs:
        if o.type != 'MESH': continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi

def usd(path, name, length, axis='y', at=(0, 0, 0), bottom=None, rot_z=0.0):
    """import a USDZ, parent every top object to one empty, scale so its extent along `axis` = length (m),
    centre it at `at` (x,y) and put its lowest point at `bottom` (default at[2])."""
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    bpy.context.view_layer.update()
    lo, hi = _bounds(new); ext = (hi - lo)['xyz'.index(axis)]
    s = length / ext; root.scale = (s, s, s); bpy.context.view_layer.update()
    lo, hi = _bounds(new); c = (lo + hi) / 2
    root.location = Vector((at[0] - c.x, at[1] - c.y, (at[2] if bottom is None else bottom) - lo.z))
    bpy.context.view_layer.update()
    if rot_z:   # rotate about the model's own centre
        piv = bpy.data.objects.new(name + '_pivot', None); bpy.context.scene.collection.objects.link(piv)
        piv.location = (at[0], at[1], 0); bpy.context.view_layer.update()
        mw = root.matrix_world.copy(); root.parent = piv; root.matrix_world = mw
        piv.rotation_euler[2] = rot_z; bpy.context.view_layer.update(); return piv, new
    return root, new

def sailboat(at=(0, 0, 0)):
    return usd(f'{A}/vehicles/sailboat/Sailboat.usdz', 'sailboat', 6.4, 'y', at, bottom=at[2] - 0.9)

def raft(at=(4, 0, 0), squash=0.55, draft=0.17, foam=True):
    """the model's tubes are very tall: squash its height, then sink it so the tubes sit ~draft m into the water
    (a loaded inflatable sits low), with a foam/contact ring where it meets the sea."""
    r, new = usd(f'{A}/vehicles/inflatable_raft/Inflatable_Raft.usdz', 'raft', 2.0, 'x', at, bottom=at[2] - draft)
    r.scale.z *= squash; bpy.context.view_layer.update()
    lo, hi = _bounds(new); r.location.z += (at[2] - draft) - lo.z; bpy.context.view_layer.update()
    if foam:
        lo, hi = _bounds(new); raft_foam((lo + hi) / 2, (hi.x - lo.x) / 2, (hi.y - lo.y) / 2, at[2])
    return r, new

RING0 = 0.76
def raft_foam(c, a, b, z):
    """thin white broken foam ring + darker wet band hugging the raft at the waterline"""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(c.x, c.y, z + 0.03)); o = bpy.context.object; o.name = 'raft_foam'
    o.scale = (a * 2.6, b * 2.6, 1); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m = bpy.data.materials.new('foam'); m.use_nodes = True; nt = m.node_tree; b0 = nt.nodes['Principled BSDF']
    b0.inputs['Base Color'].default_value = (0.95, 0.97, 1.0, 1); b0.inputs['Roughness'].default_value = 0.6
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    def math(op, x, y=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        (nt.links.new(x, n.inputs[0]) if not isinstance(x, (int, float)) else setattr(n.inputs[0], 'default_value', x))
        if y is not None: (nt.links.new(y, n.inputs[1]) if not isinstance(y, (int, float)) else setattr(n.inputs[1], 'default_value', y))
        return n.outputs[0]
    # superellipse distance (rounded rectangle) normalised to the raft outline = 1
    px = math('POWER', math('ABSOLUTE', math('DIVIDE', sep.outputs['X'], a)), 4.0)
    py = math('POWER', math('ABSOLUTE', math('DIVIDE', sep.outputs['Y'], b)), 4.0)
    d = math('POWER', math('ADD', px, py), 0.25)
    ring = math('MULTIPLY', math('GREATER_THAN', d, RING0), math('LESS_THAN', d, RING0 + 0.13))
    fall = math('SUBTRACT', 1.0, math('DIVIDE', math('SUBTRACT', d, RING0), 0.13))
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 18; nz.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    broken = math('GREATER_THAN', math('ADD', nz.outputs['Fac'], math('MULTIPLY', fall, 0.3)), 0.62)
    alpha = math('MULTIPLY', math('MULTIPLY', ring, broken), fall)
    nt.links.new(alpha, b0.inputs['Alpha'])
    m.surface_render_method = 'DITHERED'
    o.data.materials.append(m); o.visible_shadow = False
    return o

def fishing_boat(at=(-20, 10, 0), rot_z=0.0):
    r, new = usd(f'{A}/vehicles/fishing_boat/Fishing_Boat_1.usdz', 'fishing_boat', 8.0, 'y', at, bottom=at[2] - 0.9, rot_z=rot_z)
    notext = f'{A}/vehicles/fishing_boat/Material.002_baseColor_notext.jpg'
    for im in bpy.data.images:
        if 'Material.002_baseColor' in im.name or 'Material.002_baseColor' in im.filepath:
            im.filepath = notext; im.reload()
    return r, new

def fish(at=(4, -1.8, -0.15), length=0.8, rot_z=0.0):
    return usd(f'{A}/animals/bream_fish/Bream_Fish_Dorade_Royale.usdz', 'fish', length, 'y', at, rot_z=rot_z)

def seagull(at=(4, 0, 8), length=0.45):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{A}/animals/seagull/seagull.glb')
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('gull', None); bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    bpy.context.view_layer.update(); lo, hi = _bounds(new); e = max(hi.x - lo.x, hi.y - lo.y)
    s = 1.0 * length / e * 1.0; root.scale = (s, s, s); bpy.context.view_layer.update()   # length = wingspan-ish extent
    lo, hi = _bounds(new); c = (lo + hi) / 2; root.location = Vector(at) - c + root.location
    return root, new

def floor_z(x, y, top=5.0, ignore=('ocean', 'far_sea')):
    """height of the first surface straight down at (x, y), skipping the sea"""
    dg = bpy.context.evaluated_depsgraph_get(); o = Vector((x, y, top))
    for _ in range(10):
        hit, loc, nor, idx, ob, mtx = bpy.context.scene.ray_cast(dg, o, Vector((0, 0, -1)))
        if not hit: return None
        if not any(ob.name.startswith(k) for k in ignore): return loc.z
        o = loc + Vector((0, 0, -0.001))
    return None

# ---------------- props built in code ----------------
def solar_still(at=(5.3, -0.9, 0.0)):
    """Callahan-style inflatable solar still: clear plastic balloon on a floating ring, black wick cloth inside,
    a catch pouch hanging under it, tied to the raft with a line."""
    coll = []
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.28, location=(at[0], at[1], at[2] + 0.24))
    dome = bpy.context.object; dome.name = 'still_dome'; dome.scale = (1, 1, 1.05); bpy.ops.object.shade_smooth()
    dome.data.materials.append(mat('still_plastic', (0.95, 0.98, 1.0), rough=0.05, trans=1.0, ior=1.38)); coll.append(dome)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.27, minor_radius=0.05, location=(at[0], at[1], at[2] + 0.03))
    ring = bpy.context.object; ring.name = 'still_ring'; bpy.ops.object.shade_smooth()
    ring.data.materials.append(mat('still_ring', (0.95, 0.45, 0.05), rough=0.45)); coll.append(ring)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.17, location=(at[0], at[1], at[2] + 0.2))
    wick = bpy.context.object; wick.name = 'still_wick'; wick.scale = (1, 1, 0.85); bpy.ops.object.shade_smooth()
    wick.data.materials.append(mat('wick_cloth', (0.02, 0.02, 0.02), rough=0.95)); coll.append(wick)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.12, radius2=0.03, depth=0.16, location=(at[0], at[1], at[2] - 0.08))
    pouch = bpy.context.object; pouch.name = 'still_pouch'; pouch.rotation_euler = (math.pi, 0, 0); bpy.ops.object.shade_smooth()
    pouch.data.materials.append(mat('pouch', (0.85, 0.9, 0.95), rough=0.15, trans=0.6)); coll.append(pouch)
    # droplets running down inside the dome
    drops = []
    for i, a in enumerate((0.3, 1.4, 2.6, 3.9, 5.0)):
        r = 0.262; z = at[2] + 0.36
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.012, location=(at[0] + r * math.cos(a) * 0.82, at[1] + r * math.sin(a) * 0.82, z))
        d = bpy.context.object; d.name = f'still_drop{i}'; d.scale = (1, 1, 1.5); bpy.ops.object.shade_smooth()
        d.data.materials.append(mat('drop', (0.9, 0.97, 1.0), rough=0.0, trans=1.0, ior=1.33)); drops.append(d)
    return coll, drops

def tin(at, h=0.12, r=0.042, name='tin'):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r, depth=h, location=(at[0], at[1], at[2] + h / 2))
    o = bpy.context.object; o.name = name
    bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = 0.004; bv.segments = 3; bpy.ops.object.shade_smooth()
    o.data.materials.append(mat('tin_metal', (0.62, 0.63, 0.64), rough=0.45, metal=1.0)); return o

def food_bag(at):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(at[0], at[1], at[2] + 0.05)); o = bpy.context.object; o.name = 'food_bag'
    o.scale = (0.2, 0.14, 0.1); bpy.ops.object.transform_apply(scale=True)
    bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = 0.025; bv.segments = 4
    o.data.materials.append(mat('canvas_bag', (0.45, 0.38, 0.22), rough=0.9)); bpy.ops.object.shade_smooth(); return o

def fork(at=(0, 0, 0), rot=(0, 0, 0)):
    """table fork ~19 cm: handle + neck + 4 tines (one mesh)."""
    bm = bmesh.new()
    def box(cx, cy, cz, sx, sy, sz):
        r = bmesh.ops.create_cube(bm, size=1.0)['verts']
        for v in r: v.co = Vector((cx + v.co.x * sx, cy + v.co.y * sy, cz + v.co.z * sz))
    box(0, 0.05, 0, 0.016, 0.10, 0.003)     # handle
    box(0, -0.012, 0, 0.012, 0.03, 0.0025)   # neck
    box(0, -0.035, 0, 0.022, 0.012, 0.0025)  # head
    for i in range(4): box(-0.0085 + i * 0.0057, -0.06, 0, 0.0028, 0.04, 0.0022)  # tines
    me = bpy.data.meshes.new('fork'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('fork', me); bpy.context.scene.collection.objects.link(o)
    bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = 0.0008; bv.segments = 2
    o.location = at; o.rotation_euler = rot
    o.data.materials.append(mat('steel', (0.85, 0.86, 0.88), rough=0.18, metal=1.0)); return o

# ---------------- Callahan's look ----------------
def sail_outfit(arm, meshes, thin=0.012, gaunt=0.45):
    """Sailing clothes on Jake: navy/white striped long-sleeve shirt, khaki shorts (grown from the leg skin like load_cc.swimwear),
    brown boat shoes with white soles. thin: shrink body + clothes along their normals (m), head and neck excluded."""
    import load_cc
    shirt = next(o for o in meshes if 'Shirt' in o.name)
    shorts = load_cc.swimwear(arm, meshes, color=(0.52, 0.43, 0.28))
    shirt.hide_render = False; shirt.hide_viewport = False
    for o in meshes:
        if 'shoes' in o.name.lower(): o.hide_render = False; o.hide_viewport = False
    # striped shirt (rest-pose coordinates so stripes stay on the cloth)
    m = bpy.data.materials.new('breton_shirt'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'MULTIPLY'; mth.inputs[1].default_value = 150.0; nt.links.new(sep.outputs['Y'], mth.inputs[0])
    sn = nt.nodes.new('ShaderNodeMath'); sn.operation = 'SINE'; nt.links.new(mth.outputs[0], sn.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].position = 0.5; ramp.color_ramp.elements[0].color = (0.9, 0.88, 0.82, 1)
    ramp.color_ramp.elements[1].position = 0.62; ramp.color_ramp.elements[1].color = (0.02, 0.05, 0.16, 1)
    mp = nt.nodes.new('ShaderNodeMapRange'); mp.inputs['From Min'].default_value = -1; mp.inputs['From Max'].default_value = 1
    nt.links.new(sn.outputs[0], mp.inputs['Value']); nt.links.new(mp.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.8; b.inputs['Sheen Weight'].default_value = 0.3
    shirt.data.materials.clear(); shirt.data.materials.append(m)
    # boat shoes
    for o in meshes:
        if 'shoes' not in o.name.lower(): continue
        for sl in o.material_slots:
            mm = sl.material
            if not mm or not mm.use_nodes: continue
            bs = next((n for n in mm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not bs: continue
            for l in list(bs.inputs['Base Color'].links): mm.node_tree.links.remove(l)
            bs.inputs['Base Color'].default_value = (0.92, 0.9, 0.85, 1) if 'Sole' in mm.name else (0.24, 0.13, 0.06, 1)
    # thin: displace inward along normals, head/neck/hands kept (vertex group by rest height)
    if thin:
        body = next(o for o in meshes if o.name.startswith('CC_Base_Body'))
        lo, hi = load_cc._bounds([body]); H = hi.z - lo.z; neck = lo.z + 0.83 * H
        for o in [body, shirt, shorts]:
            s = 1.0 / max(o.matrix_world.to_scale())
            mw = o.matrix_world
            ex = {g.index for g in o.vertex_groups if any(k in g.name for k in ('Hand', 'Finger', 'Thumb', 'Index', 'Mid', 'Ring', 'Pinky', 'Foot', 'Toe', 'Ball'))}
            vg = o.vertex_groups.new(name='thin')
            for v in o.data.vertices:
                if (mw @ v.co).z >= neck: continue
                w = 1.0 - min(1.0, sum(g.weight for g in v.groups if g.group in ex))
                if w > 0.01: vg.add([v.index], w, 'REPLACE')
            d = o.modifiers.new('thin', 'DISPLACE'); d.direction = 'NORMAL'; d.strength = -thin * s; d.mid_level = 0.0; d.vertex_group = 'thin'
            # displace must run before the armature so it acts in rest shape
            while o.modifiers.find('thin') > 0: bpy.ops.object.modifier_move_up({'object': o}, modifier='thin') if False else o.modifiers.move(o.modifiers.find('thin'), o.modifiers.find('thin') - 1)
    if gaunt: load_cc.face(meshes, {'Cheek_Suck': gaunt})
    bpy.context.view_layer.update()
    return shorts
