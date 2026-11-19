"""Shared set/character library for the Apple short (Blender 4.5, Cycles CPU)."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
A = os.path.join(ROOT, 'assets')
FPS = 30

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
    s.cycles.samples = 16; s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.cycles.max_bounces = 4; s.cycles.diffuse_bounces = 2; s.cycles.glossy_bounces = 2
    s.cycles.transmission_bounces = 2; s.cycles.transparent_max_bounces = 8
    s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = 0.05
    s.render.fps = FPS
    s.render.resolution_x, s.render.resolution_y = 720, 1280
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Punchy'
    s.render.film_transparent = False
    return s

def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    return m, nt, out

def principled(name, col, rough=0.5, metal=0.0, emit=None, estr=0.0, alpha=1.0):
    m, nt, out = node_mat(name)
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (*col[:3], 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit[:3], 1); b.inputs['Emission Strength'].default_value = estr
    b.inputs['Alpha'].default_value = alpha
    nt.links.new(b.outputs[0], out.inputs[0])
    return m

def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o

def assign(o, m):
    o.data.materials.clear(); o.data.materials.append(m)

# ---------------------------------------------------------------- sky / light
def daylight(sun_elev=48, sun_rot=35, strength=1.0):
    s = bpy.context.scene
    w = bpy.data.worlds.new('sky'); s.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(sun_elev); sky.sun_rotation = math.radians(sun_rot)
    sky.air_density = 1.0; sky.dust_density = 1.5; sky.sun_intensity = 0.6
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 0.35 * strength
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(sky.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); link(sun)
    sun.data.energy = 4.2 * strength; sun.data.angle = math.radians(1.5); sun.data.color = (1, 0.96, 0.9)
    sun.rotation_euler = Euler((math.radians(90 - sun_elev), 0, math.radians(sun_rot + 180)))
    return sun

def overcast():
    s = bpy.context.scene
    w = bpy.data.worlds.new('gray'); s.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    g = nt.nodes.new('ShaderNodeTexGradient'); g.gradient_type = 'LINEAR'
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (0.62, 0.64, 0.67, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (0.80, 0.82, 0.85, 1)
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; mr.inputs[2].default_value = 1
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 1.1
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs[2], mr.inputs[0])
    nt.links.new(mr.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
    sun = bpy.data.objects.new('skyfill', bpy.data.lights.new('skyfill', 'SUN')); link(sun)
    sun.data.energy = 0.6; sun.data.angle = math.radians(40); sun.data.color = (0.85, 0.9, 1.0)
    sun.rotation_euler = Euler((math.radians(30), 0, math.radians(200)))
    return sun

# ---------------------------------------------------------------- characters
def import_gltf(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.name.startswith('Icosphere')]:
        new.remove(o); bpy.data.objects.remove(o)
    return new
