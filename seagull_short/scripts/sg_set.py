"""Seagull short - sets, props and animals.
Beach: Poly Haven secluded_beach HDRI + coast_sand_01 (CC0). Jungle: rainforest_trail + forest_leaves_02 (CC0).
Props built in code: gingham picnic blanket, wicker basket, fries carton + fries."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix

ROOT = '/home/user/My-videos'
SET = f'{ROOT}/seagull_short/set'

def _img(path, non_color=False):
    im = bpy.data.images.load(path, check_existing=True)
    if non_color: im.colorspace_settings.name = 'Non-Color'
    return im

def pbr(name, tex, scale=1.0, tint=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale); nt.links.new(tc.outputs['UV'], mp.inputs[0])
    def t(suf, nc):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = _img(f'{SET}/{tex}_{suf}.jpg', nc); nt.links.new(mp.outputs[0], n.inputs[0]); return n
    d = t('diff', False)
    if tint:
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1; nt.links.new(d.outputs[0], mix.inputs[6]); mix.inputs[7].default_value = (*tint, 1)
        nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    else:
        nt.links.new(d.outputs[0], b.inputs['Base Color'])
    r = t('rough', True); nt.links.new(r.outputs[0], b.inputs['Roughness'])
    n = t('nor', True); nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m

def simple(name, col, rough=0.5, metal=0.0, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if sss: b.inputs['Subsurface Weight'].default_value = sss
    return m

def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o

def world(hdri, strength=1.0, rot=0.0):
    sc = bpy.context.scene; w = bpy.data.worlds.new('w'); w.use_nodes = True; nt = w.node_tree
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = _img(f'{SET}/{hdri}.hdr')
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value[2] = rot
    nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
    nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = strength
    sc.world = w

def ground(tex, size=60, scale=12, tint=None, name='ground', shore=None):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=120, y_subdivisions=120, size=size)
    g = bpy.context.object; g.name = name
    # gentle dunes, flat (z=0) inside 4 m of the picnic so feet/blanket sit exactly on z=0
    for v in g.data.vertices:
        r = math.hypot(v.co.x, v.co.y); k = max(0.0, min(1.0, (r - 4) / 6))
        v.co.z = k * (0.25 * math.sin(v.co.x * 0.31) * math.cos(v.co.y * 0.23) + 0.12 * math.sin(v.co.x * 0.9 + v.co.y * 0.5))
        if shore is not None and v.co.y > shore:   # beach slopes down into the water
            v.co.z = min(v.co.z, 0.0) - 0.06 * (v.co.y - shore)
    g.data.materials.append(pbr(name, tex, scale, tint)); bpy.ops.object.shade_smooth()
    return g

def sea(y0=5, size=400):
    """water plane beyond the beach so the horizon is sea, not sand"""
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, y0 + size / 2, -0.15))
    s = bpy.context.object; s.name = 'sea'
    m = bpy.data.materials.new('sea'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.01, 0.07, 0.12, 1); b.inputs['Roughness'].default_value = 0.05
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.5; nz.inputs['Detail'].default_value = 6
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.15
    nt.links.new(nz.outputs[0], bm.inputs['Height']); nt.links.new(bm.outputs[0], b.inputs['Normal'])
    s.data.materials.append(m); return s

def blanket(at=(0, 0), size=(1.9, 1.5), rot=0.0):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=48, size=1, location=(at[0], at[1], 0))
    o = bpy.context.object; o.name = 'blanket'; o.scale = (size[0], size[1], 1); o.rotation_euler[2] = rot
    bpy.ops.object.transform_apply(scale=True)
    random.seed(3)
    for v in o.data.vertices:   # soft wrinkles; the top surface stays 4-8 mm above the sand
        v.co.z = 0.004 + 0.004 * (0.5 + 0.5 * math.sin(v.co.x * 9 + 1.3) * math.sin(v.co.y * 7))
    sol = o.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.003; sol.offset = -1
    o.data.materials.append(pbr('gingham', 'gingham_check', 3.0, tint=(1.0, 0.75, 0.75)))
    bpy.ops.object.shade_smooth(); return o

def _rounded_box(name, sx, sy, sz, bevel, loc, taper=1.0, open_top=False):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z = (v.co.z + 0.5) * sz
        if v.co.z > sz * 0.5: v.co.x *= taper; v.co.y *= taper
    if open_top:
        top = [f for f in bm.faces if f.normal.z > 0.9]; bmesh.ops.delete(bm, geom=top, context='FACES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me)); o.location = loc
    b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 3
    if open_top: s = o.modifiers.new('sol', 'SOLIDIFY'); s.thickness = 0.004
    o.modifiers.new('sub', 'SUBSURF').levels = 1
    return o

def wicker():
    m = bpy.data.materials.new('wicker'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 14; br.inputs['Mortar Size'].default_value = 0.015
    br.inputs['Color1'].default_value = (0.42, 0.26, 0.11, 1); br.inputs['Color2'].default_value = (0.55, 0.36, 0.16, 1)
    br.inputs['Mortar'].default_value = (0.12, 0.07, 0.03, 1); br.offset = 0.5
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.75
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6
    nt.links.new(br.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

def basket(at=(0, 0), rot=0.0):
    body = _rounded_box('basket', 0.46, 0.32, 0.22, 0.02, (at[0], at[1], 0.0), taper=1.06)
    body.data.materials.append(wicker())
    lid = _rounded_box('basket_lid', 0.49, 0.345, 0.025, 0.01, (0, 0, 0.22)); lid.parent = body; lid.data.materials.append(body.data.materials[0])
    # bent-cane handle: half torus over the lid
    bpy.ops.mesh.primitive_torus_add(major_radius=0.16, minor_radius=0.009, major_segments=40, minor_segments=10, location=(0, 0, 0.245), rotation=(math.pi / 2, 0, 0))
    h = bpy.context.object; h.name = 'basket_handle'
    bm = bmesh.new(); bm.from_mesh(h.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.004], context='VERTS'); bm.to_mesh(h.data); bm.free()
    h.parent = body; h.data.materials.append(simple('cane', (0.38, 0.22, 0.09), 0.6)); bpy.ops.object.shade_smooth()
    body.rotation_euler[2] = rot
    return body

def fries(at=(0, 0), rot=0.0, n=26, seed=7):
    """red paper fries scoop with golden fries; returns (carton, [fries])"""
    c = _rounded_box('fries_box', 0.095, 0.055, 0.12, 0.006, (at[0], at[1], 0.006), taper=1.25, open_top=True)
    m = simple('fries_paper', (0.75, 0.05, 0.04), 0.45)
    c.data.materials.append(m)
    gold = bpy.data.materials.new('fry'); gold.use_nodes = True; nt = gold.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.85, 0.55, 0.12, 1); ramp.color_ramp.elements[1].color = (0.98, 0.78, 0.3, 1)
    nt.links.new(nz.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.45; b.inputs['Subsurface Weight'].default_value = 0.2
    random.seed(seed); out = []
    for i in range(n):
        L = random.uniform(0.085, 0.12)
        bpy.ops.mesh.primitive_cube_add(size=1)
        f = bpy.context.object; f.name = f'fry{i:02d}'; f.scale = (0.009, 0.009, L)
        bpy.ops.object.transform_apply(scale=True)
        bv = f.modifiers.new('b', 'BEVEL'); bv.width = 0.0022; bv.segments = 2
        x = random.uniform(-0.035, 0.035); y = random.uniform(-0.018, 0.018)
        f.location = (x, y, 0.07 + L / 2 - 0.035 + random.uniform(-0.01, 0.015))
        f.rotation_euler = (random.uniform(-0.25, 0.25) + y * 4, random.uniform(-0.3, 0.3) - x * 3, random.uniform(0, 3.1))
        f.parent = c; f.data.materials.append(gold); out.append(f)
    c.rotation_euler[2] = rot
    return c, out

def gull(at=(0, 0, 1.2), heading=0.0, wingspan=1.35, frame_offset=0):
    """Seagull (teacherap123, CC BY). Flight-only rig: uses its own 50-frame flap clip, looped.
    heading: degrees, 0 = beak toward +Y."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{ROOT}/assets/animals/seagull/seagull.glb')
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.name.startswith('Icosphere'): o.hide_render = True; o.hide_viewport = True
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    ctrl = link(bpy.data.objects.new('gull', None))
    for o in new:
        if o.parent is None: o.parent = ctrl
    s = wingspan / 2.94; ctrl.scale = (s, s, s); ctrl.location = at
    ctrl.rotation_euler[2] = math.radians(heading)   # model's beak points +Y in armature space
    act = arm.animation_data.action
    for fc in act.fcurves:
        fc.modifiers.new('CYCLES')
    if frame_offset:
        for fc in act.fcurves:
            for k in fc.keyframe_points: k.co[0] += frame_offset; k.handle_left[0] += frame_offset; k.handle_right[0] += frame_offset
    return ctrl, arm

def panther(at=(0, 0, 0), heading=0.0, length=2.0):
    """Black panther (kenchoo, CC BY). Rig 'Panther_Rig' with its own 395-frame clip."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{ROOT}/assets/animals/black_panther/black_panther.glb')
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.name.startswith('Icosphere'): o.hide_render = True; o.hide_viewport = True
    top = [o for o in new if o.parent is None]
    ctrl = link(bpy.data.objects.new('panther', None))
    for o in top: o.parent = ctrl
    ctrl.location = at; ctrl.rotation_euler[2] = math.radians(heading)
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    meshes = [o for o in new if o.type == 'MESH' and not o.hide_render]
    return ctrl, arm, meshes

def bounds(objs):
    dg = bpy.context.evaluated_depsgraph_get(); lo = Vector((1e9,) * 3); hi = -lo
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        for v in me.vertices:
            w = oe.matrix_world @ v.co; lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
        oe.to_mesh_clear()
    return lo, hi

def render_setup(w=540, h=960, samples=32):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.eevee.taa_render_samples = samples; sc.render.fps = 24
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.use_motion_blur = False
    sun = link(bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))); sun.data.energy = 3.0
    sun.data.angle = math.radians(2); sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
    return cam, sun

def aim(cam, loc, tgt, lens):
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
