"""Shared studio look for the face-rig test: plain wall, key + rim + fill, Poly Haven HDRI, Cycles."""
import bpy, math, os
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
HDRI = os.path.join(HERE, '..', 'hdri', 'studio_small_08_2k.hdr')

def render_settings(w=1080, h=1920, samples=64):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.cycles.max_bounces = 6
    s.cycles.transparent_max_bounces = 16
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.render.use_motion_blur = False
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.render.fps = 30
    s.render.image_settings.file_format = 'PNG'

def _mat(name, col, rough=0.8):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    return m

def stage(wall=(0.10, 0.28, 0.34)):
    """floor + curved backdrop in one plain colour, world HDRI dim (reflections in eyes)"""
    w = bpy.context.scene.world or bpy.data.worlds.new('World')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(HDRI)
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 0.25
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(env.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
    # backdrop: plane bent up behind the character
    bpy.ops.mesh.primitive_plane_add(size=1)
    p = bpy.context.active_object; p.name = 'Backdrop'
    import bmesh
    me = p.data; bm = bmesh.new(); bm.from_mesh(me); bm.clear()
    # profile in YZ: floor from y=-6 to y=2, curve radius 1.5, wall up to z=8
    prof = [(-8, 0)] + [(2 + 1.5 * math.sin(a), 1.5 - 1.5 * math.cos(a)) for a in [i * math.pi / 2 / 12 for i in range(13)]] + [(3.5, 8)]
    rows = []
    for x in (-8, 8):
        rows.append([bm.verts.new((x, y, z)) for y, z in prof])
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    p.data.materials.append(_mat('Backdrop', wall, 0.9))
    return p

def area(name, loc, target, energy, size, color):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size; d.color = color
    o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

def lights(center=(0, 0, 1.6), scale=1.0):
    """key (front-left, warm), rim (behind right + behind left, cool), soft fill (front-right)"""
    cx, cy, cz = center
    area('Key', (cx - 1.6 * scale, cy - 2.2 * scale, cz + 0.9 * scale), center, 170 * scale ** 2, 1.4 * scale, (1.0, 0.93, 0.84))
    area('Fill', (cx + 2.2 * scale, cy - 1.8 * scale, cz + 0.1 * scale), center, 50 * scale ** 2, 2.0 * scale, (0.9, 0.95, 1.0))
    area('RimR', (cx + 1.3 * scale, cy + 1.6 * scale, cz + 0.6 * scale), center, 260 * scale ** 2, 0.8 * scale, (0.8, 0.9, 1.0))
    area('RimL', (cx - 1.3 * scale, cy + 1.6 * scale, cz + 0.4 * scale), center, 160 * scale ** 2, 0.8 * scale, (0.8, 0.9, 1.0))

def camera(loc, target, lens=35, name='Cam'):
    c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_width = 36
    c.clip_start = 0.01
    o = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = o
    return o

def aim(cam, loc, target):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
