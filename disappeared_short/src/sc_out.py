"""Scene 9b: dawn run through the city in the rain (skyline behind). Scene 10: night, rain, under a streetlight by a fence, hood up."""
import bpy, math, sys, os
from mathutils import Vector
from common import *
import sets, props, char, mocap, dutil

def skyline_mat():
    """dark facades with scattered lit windows (the Manhattan model has no textures)"""
    m = bpy.data.materials.new('skyline'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.16, 0.18, 0.23, 1); b.inputs['Roughness'].default_value = 0.6
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1.0
    br.inputs['Mortar Size'].default_value = 0.35; br.offset = 0.0
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0, 0, 0, 1); br.inputs['Mortar'].default_value = (0, 0, 0, 1)
    br.inputs['Brick Width'].default_value = 3.0; br.inputs['Row Height'].default_value = 3.6
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    # windows on the facades: use x+y as the horizontal coordinate
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(mp.outputs['Vector'], sep.inputs['Vector'])
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'; nt.links.new(sep.outputs['X'], add.inputs[0]); nt.links.new(sep.outputs['Y'], add.inputs[1])
    cmb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(add.outputs[0], cmb.inputs['X']); nt.links.new(sep.outputs['Z'], cmb.inputs['Y'])
    nt.links.new(cmb.outputs['Vector'], br.inputs['Vector'])
    noise = nt.nodes.new('ShaderNodeTexWhiteNoise'); noise.noise_dimensions = '3D'
    fl = nt.nodes.new('ShaderNodeVectorMath'); fl.operation = 'SNAP'; fl.inputs[1].default_value = (3.0, 3.0, 3.6)
    nt.links.new(mp.outputs['Vector'], fl.inputs[0]); nt.links.new(fl.outputs['Vector'], noise.inputs['Vector'])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.86
    nt.links.new(noise.outputs['Value'], gt.inputs[0])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(br.outputs['Fac'], mul.inputs[0]); nt.links.new(gt.outputs[0], mul.inputs[1])
    up = nt.nodes.new('ShaderNodeMath'); up.operation = 'MULTIPLY'; up.inputs[1].default_value = 1.6
    nt.links.new(mul.outputs[0], up.inputs[0])
    b.inputs['Emission Color'].default_value = (1.0, 0.78, 0.5, 1)
    nt.links.new(up.outputs[0], b.inputs['Emission Strength'])
    return m

def sky_gradient(bottom, top, strength=1.0):
    w = bpy.context.scene.world; nt = w.node_tree
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.5; ramp.color_ramp.elements[0].color = (*bottom, 1)
    ramp.color_ramp.elements[1].position = 0.62; ramp.color_ramp.elements[1].color = (*top, 1)
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength

def build_city(engine='CYCLES', res=(540, 960), samples=24, nframes=150):
    clear(); render_setup(res, engine, samples)
    sky_gradient((0.55, 0.45, 0.42), (0.14, 0.18, 0.28), 1.0)
    r, objs = import_asset('assets/buildings/manhattan/Manhattan.usdz', 'Skyline')
    sm = skyline_mat()
    for o in objs:
        if o.type == 'MESH':
            if 'SAT' in o.name: o.hide_render = True; continue
            o.data.materials.clear(); o.data.materials.append(sm)
    r.scale = (1.6, 1.6, 1.6); r.location = (-3200, 800, -2); r.rotation_euler.z = math.radians(25)
    bpy.context.view_layer.update()
    import bmesh   # keep only the far bank: delete every part of the city model closer than 450 m to the promenade
    for o in objs:
        if o.type != 'MESH' or o.hide_render: continue
        M = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data)
        kill = [f for f in bm.faces if any((M @ v.co).y < 450 for v in f.verts)]
        if kill: bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data)
        bm.free()
    # river between us and the skyline
    water = mat('river', (0.02, 0.025, 0.03), 0.08)
    props.bevel_box('River', (6000, 1400, 1), (0, 720, -3.5), water, 0.1)
    # promenade: wet pavement, curb, railing (built props)
    props.bevel_box('Promenade', (400, 14, 0.3), (0, 2, -0.15), sets.wet_asphalt('wet_pave', (0.09, 0.09, 0.095), 0.6), 0.02)
    rail_m = mat('rail', (0.05, 0.05, 0.055), 0.35, 0.8)
    for z in (0.55, 1.05):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.025, depth=400, location=(0, 8.6, z), rotation=(0, math.radians(90), 0))
        bpy.context.object.data.materials.append(rail_m)
    for i in range(-100, 101):
        props.bevel_box(f'Post{i}', (0.05, 0.05, 1.1), (i * 2.0, 8.6, 0.55), rail_m, 0.01)
    for i, x in enumerate(range(-60, 61, 14)):
        sets.street_lamp((x, 9.3, 0.0), 0, (1.0, 0.75, 0.5), 300, beam=False)
    light('SUN', (0, 0, 10), 1.2, (0.75, 0.8, 1.0), 0.05, rot=(math.radians(80), 0, math.radians(200)), name='DawnSky')
    light('AREA', (0, -6, 5), 700, (0.85, 0.9, 1.0), 8, rot=(math.radians(-55), 0, 0), name='Fill')
    sets.rain((0, 2), (30, 14), 10, 9000, (1, nframes + 30))
    hr, ha, parts = char.import_hero('hoodie', 'Hero')
    char.split_hood(parts, ha).hide_render = True
    hu = char.hood_up(parts, ha, parts['Outfit_Top'].data.materials[0])
    char.tuck_hair(parts, ha, hu)[0].value = 1.0
    seq = mocap.Sequence(); seq.add('run', start=1.2, end=4.4); seq.add('run', start=1.2, end=4.4, blend=0.3); seq.add('run', start=1.2, end=4.4, blend=0.3)   # running the whole shot
    res = mocap.apply(ha, seq, start_frame=1, at=(-8.0, 4.5), heading=90)
    cam = camera(lens=30)
    return dict(cam=cam, hero=ha, hero_res=res)

def build_fence(engine='CYCLES', res=(540, 960), samples=24, nframes=250):
    clear(); render_setup(res, engine, samples)
    world((0.03, 0.045, 0.09), 1.0)
    props.bevel_box('Ground', (80, 40, 0.2), (0, 0, -0.1), sets.wet_asphalt(), 0.01)
    for i in range(-6, 7):
        fr, fo = import_asset('assets/props/ph_modular_chainlink_fence/modular_chainlink_fence.gltf', f'Fence{i}')
        for o in fo:
            if o.type == 'MESH' and o.name.split('.')[0] != 'modular_chainlink_fence_double':
                o.hide_render = True; o.hide_viewport = True
        fr.location = (i * 1.935 + 1.0, 2.2, 0)
    # see-through wire: Poly Haven's wire alpha map (CC0) on the wire material
    import os
    amap = os.path.join(REPO, 'assets/props/ph_modular_chainlink_fence/textures/modular_chainlink_fence_wire_alpha_2k.png')
    img = bpy.data.images.load(amap); img.colorspace_settings.name = 'Non-Color'
    for m in bpy.data.materials:
        if m.name.startswith('modular_chainlink_fence_wire') and m.node_tree:
            nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
            uvn = [n for n in nt.nodes if n.type == 'TEX_IMAGE']
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
            if uvn and uvn[0].inputs['Vector'].links:
                nt.links.new(uvn[0].inputs['Vector'].links[0].from_socket, t.inputs['Vector'])
            nt.links.new(t.outputs['Color'], b.inputs['Alpha'])
    sets.street_lamp((-3.4, 1.9, 0.0), 0, (1.0, 0.85, 0.65), 1800, beam=True)
    light('SUN', (0, 0, 10), 0.6, (0.45, 0.58, 1.0), 0.02, rot=(math.radians(60), 0, math.radians(160)), name='Moonlight')
    light('AREA', (-2.5, 3.5, 2.4), 150, (0.5, 0.6, 1.0), 2, rot=(math.radians(-70), 0, 0), name='Rim')
    sets.rain((0, 0), (16, 12), 10, 7000, (1, nframes + 30))
    hr, ha, parts = char.import_hero('hoodie', 'Hero')
    fab = parts['Outfit_Top'].data.materials[0]
    char.split_hood(parts, ha).hide_render = True
    hu = char.hood_up(parts, ha, fab)
    char.tuck_hair(parts, ha, hu)[0].value = 1.0
    seq = mocap.Sequence(in_place=1.0); seq.add('run_to_stop', start=0.0, end=1.7); seq.add('idle_still', start=0.5, end=8.0, blend=0.4)
    res = mocap.apply(ha, seq, start_frame=1, at=(-4.6, 1.0), heading=60)
    cam = camera(lens=30)
    return dict(cam=cam, hero=ha, hero_res=res)
