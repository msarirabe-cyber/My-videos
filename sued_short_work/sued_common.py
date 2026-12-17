"""shared render / camera / light helpers for the Sued Short"""
import bpy, math, os
from mathutils import Vector, Matrix

ASSETS = os.environ.get('SUED_ASSETS', ''); SW = os.environ.get('SUED_WORK', ''); KA = os.environ.get('KEITH_ASSETS', '')


def link(o): bpy.context.scene.collection.objects.link(o); return o


def render_setup(res, samples):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast' if False else 'None'
    sc.render.use_persistent_data = True
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 4
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
    sc.render.fps = 30


def cam_obj(lens=30, name='Cam'):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.01
    if os.environ.get('WIDE_K'): cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36 * float(os.environ['WIDE_K'])
    o = bpy.data.objects.new(name, cd); link(o); bpy.context.scene.camera = o
    return o


def aim(cam, loc, tgt, roll=0.0):
    cam.location = loc; q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y'); cam.rotation_euler = (q.to_matrix() @ Matrix.Rotation(roll, 3, 'Z')).to_euler()


def world_hdr(name, strength, rot=0.0):
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes['Background']; env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(os.path.join(KA, name))
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value[2] = rot
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0])
    bg.inputs['Strength'].default_value = strength
    return w


def world_color(c, strength=1.0):
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (*c, 1); bg.inputs['Strength'].default_value = strength
    return w


def area(name, loc, tgt, energy, size, color=(1, 1, 1), size_y=None):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.size = size; ld.color = color
    if size_y: ld.shape = 'RECTANGLE'; ld.size_y = size_y
    o = bpy.data.objects.new(name, ld); link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def point(name, loc, energy, radius=0.05, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'POINT'); ld.energy = energy; ld.shadow_soft_size = radius; ld.color = color
    o = bpy.data.objects.new(name, ld); link(o); o.location = loc; return o


def spot(name, loc, tgt, energy, size_deg=60, blend=0.4, color=(1, 1, 1), radius=0.05):
    ld = bpy.data.lights.new(name, 'SPOT'); ld.energy = energy; ld.spot_size = math.radians(size_deg); ld.spot_blend = blend; ld.color = color
    ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld); link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def sun(energy, direction, color=(1, 1, 1), angle=3.0):
    ld = bpy.data.lights.new('Sun', 'SUN'); ld.energy = energy; ld.color = color; ld.angle = math.radians(angle)
    o = bpy.data.objects.new('Sun', ld); link(o)
    o.rotation_euler = Vector(direction).normalized().to_track_quat('-Z', 'Y').to_euler()
    return o
