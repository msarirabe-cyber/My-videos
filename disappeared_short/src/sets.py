"""set builders. Each returns a dict of useful objects/positions."""
import bpy, math, random
from mathutils import Vector
from common import *

# ---------------------------------------------------------------- club
def neon_sign(text='THE LAST EXIT', loc=(0, 0, 0), size=0.55, coll=None):
    """flickering red neon letters on a dark metal backing board"""
    bpy.ops.object.text_add(location=loc)
    t = bpy.context.object; t.name = 'NeonText'
    t.data.body = text; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'
    t.data.size = size; t.data.extrude = 0.012; t.data.bevel_depth = 0.008; t.data.bevel_resolution = 3
    t.rotation_euler = (math.radians(90), 0, 0)
    m = emission_mat('neon_red', (1.0, 0.05, 0.04), 14.0)
    t.data.materials.append(m)
    # backing board with rounded edges
    bpy.ops.mesh.primitive_cube_add(size=1, location=(loc[0], loc[1] + 0.05, loc[2]))
    b = bpy.context.object; b.name = 'NeonBoard'; b.scale = (size * 7.6, 0.05, size * 1.6)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bv = b.modifiers.new('bev', 'BEVEL'); bv.width = 0.02; bv.segments = 3
    b.data.materials.append(mat('board', (0.03, 0.03, 0.035), 0.4, 0.8))
    # two short brackets fixing it to the wall/roof
    for dx in (-size * 3, size * 3):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.025, depth=0.5, location=(loc[0] + dx, loc[1] + 0.3, loc[2] - size * 0.8))
        p = bpy.context.object; p.rotation_euler = (math.radians(90), 0, 0); p.data.materials.append(b.data.materials[0])
    glow = light('POINT', (loc[0], loc[1] - 0.6, loc[2]), 120, (1, 0.08, 0.05), 1.5, name='NeonGlow')
    return t, m, glow

def flicker(neon_mat, glow, f0, f1, seed=3):
    """neon flicker: mostly on, short irregular dips"""
    rnd = random.Random(seed)
    em = neon_mat.node_tree.nodes['Emission'].inputs[1]
    f = f0
    while f < f1:
        on = 14.0
        em.default_value = on; em.keyframe_insert('default_value', frame=f)
        glow.data.energy = 120; glow.data.keyframe_insert('energy', frame=f)
        f += rnd.randint(8, 40)
        if rnd.random() < 0.7:
            for k, v in ((0, 14), (1, 2.5), (2, 12), (3, 1.5), (5, 14)):
                em.default_value = v; em.keyframe_insert('default_value', frame=f + k)
                glow.data.energy = 120 * v / 14; glow.data.keyframe_insert('energy', frame=f + k)
            f += 6
    for fc in list(neon_mat.node_tree.animation_data.action.fcurves) + list(glow.data.animation_data.action.fcurves):
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

def build_club():
    root, objs = import_asset('assets/buildings/barranco_bar/source/bar_end.fbx', 'Club')
    for o in objs:
        if o.type == 'MESH':
            for ms in o.material_slots:
                m = ms.material
                if m and m.node_tree:
                    b = m.node_tree.nodes.get('Principled BSDF')
                    if b: b.inputs['Roughness'].default_value = max(0.45, b.inputs['Roughness'].default_value)
    return root, objs

# ---------------------------------------------------------------- outdoors
def wet_asphalt(name='wet_asphalt', base=(0.03, 0.03, 0.035), wet=0.6):
    m = mat(name, base, 0.4); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.0; n.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    fine = nt.nodes.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 400; nt.links.new(tc.outputs['Object'], fine.inputs['Vector'])
    # puddles: low roughness where the big noise is high
    rr = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(n.outputs['Fac'], rr.inputs[0])
    rr.inputs[1].default_value = 0.45; rr.inputs[2].default_value = 0.6
    rr.inputs[3].default_value = 0.45; rr.inputs[4].default_value = 0.6 - wet * 0.58
    nt.links.new(rr.outputs[0], b.inputs['Roughness'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15; bp.inputs['Distance'].default_value = 0.002
    nt.links.new(fine.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    cm = nt.nodes.new('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.blend_type = 'MULTIPLY'; cm.inputs['Factor'].default_value = 0.5
    cm.inputs['A'].default_value = (*base, 1); nt.links.new(fine.outputs['Color'], cm.inputs['B']); nt.links.new(cm.outputs['Result'], b.inputs['Base Color'])
    return m

def rain(center, size=(14, 10), top=9.0, count=6000, frames=(1, 900), speed=9.0, seed=1, name='Rain'):
    """falling rain streaks (thin elongated drops), no motion blur needed"""
    import props
    bpy.ops.mesh.primitive_plane_add(size=1, location=(center[0], center[1], top))
    em = bpy.context.object; em.name = name + 'Emitter'; em.scale = (size[0], size[1], 1)
    em.show_instancer_for_render = False; em.show_instancer_for_viewport = False   # hide the plane, keep its drops
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.0022, depth=0.38, location=(0, 0, -50))
    drop = bpy.context.object; drop.name = name + 'Drop'
    dm = bpy.data.materials.new('raindrop'); dm.use_nodes = True; b = dm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.8, 0.85, 0.95, 1); b.inputs['Roughness'].default_value = 0.1
    b.inputs['Transmission Weight'].default_value = 0.6; b.inputs['Emission Color'].default_value = (0.6, 0.7, 0.9, 1); b.inputs['Emission Strength'].default_value = 2.0
    b.inputs['Alpha'].default_value = 0.55
    drop.data.materials.append(dm); drop.visible_shadow = False
    drop.hide_render = True    # the source drop itself (parked below ground) never renders; its instances do
    ps = em.modifiers.new(name, 'PARTICLE_SYSTEM').particle_system
    st = ps.settings; st.count = count; st.frame_start = frames[0] - 60; st.frame_end = frames[1]
    st.lifetime = int(top / speed * 30) + 10; st.emit_from = 'FACE'; st.use_emit_random = True
    st.normal_factor = -speed; st.factor_random = 0.05; st.effector_weights.gravity = 0.0
    st.render_type = 'OBJECT'; st.instance_object = drop; st.particle_size = 1.0; st.size_random = 0.3
    st.use_rotations = False   # streaks stay vertical (straight-down rain)
    st.physics_type = 'NEWTON'; st.use_die_on_collision = False
    ps.seed = seed
    ps.point_cache.frame_start = frames[0] - 60   # pre-roll: rain is already falling on the first frame
    # cylinder axis is Z; align it to velocity: rotation_mode VEL aligns +X, so rotate the drop mesh
    return em, drop

def street_lamp(loc, rot_z=0.0, color=(1.0, 0.72, 0.42), power=900, beam=True, scale=1.2):
    root, objs = import_asset('assets/props/ph_street_lamp_01/street_lamp_01.gltf', 'StreetLamp')
    root.location = loc; root.rotation_euler.z = rot_z; root.scale = (scale,) * 3
    for o in objs:
        if o.type == 'MESH':
            for ms in o.material_slots:
                if ms.material and 'glass' in ms.material.name:
                    b = ms.material.node_tree.nodes.get('Principled BSDF')
                    b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = 25
    h = 3.6 * scale
    L = light('SPOT', (loc[0], loc[1], loc[2] + h - 0.75), power, color, 0.12, name='LampSpot', spot=(95, 0.5))
    L.rotation_euler = (0, 0, 0)
    light('POINT', (loc[0], loc[1], loc[2] + h - 0.75), 60, color, 0.15, name='LampBulb')
    for o in objs:
        if o.type == 'MESH': o.visible_shadow = False
    if beam:   # soft visible light cone (thin volume)
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=2.6, radius2=0.18, depth=h - 0.8, location=(loc[0], loc[1], loc[2] + (h - 0.8) / 2))
        c = bpy.context.object; c.name = 'LampBeam'
        vm = bpy.data.materials.new('beam'); vm.use_nodes = True; nt = vm.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial'); vs = nt.nodes.new('ShaderNodeVolumeScatter')
        vs.inputs['Density'].default_value = 0.012; nt.links.new(vs.outputs[0], out.inputs['Volume'])
        c.data.materials.append(vm); c.visible_shadow = False
    return root, L

def apartment_row(xs, y, rot_z, scale=0.075):
    out = []
    for i, x in enumerate(xs):
        r, objs = import_asset('assets/buildings/old_apartment_building/Old_Apartment_Building.usdz', f'Apt{i}')
        for o in objs:
            if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('glass'):
                gm = bpy.data.materials.get('apt_window') or emission_mat('apt_window', (1.0, 0.75, 0.45), 0.0)
                o.data.materials[0] = mat('apt_glass', (0.02, 0.025, 0.03), 0.08, 0.3)
            if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('Ground'):
                o.hide_render = True
        r.scale = (scale,) * 3; r.location = (x, y, 0); r.rotation_euler.z = rot_z
        out.append(r)
    return out
