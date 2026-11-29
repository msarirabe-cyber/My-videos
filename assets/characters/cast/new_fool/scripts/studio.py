"""Shared neutral studio for New Fool stills (same lights/camera for The Fool reference and the MakeHuman New Fool,
so compare.png is a fair side-by-side).  Floor + soft grey world + key/fill/two rim lights, Cycles CPU, AgX, no motion blur."""
import bpy, math, os
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "..", "textures")


def render_settings(w=720, h=1280, samples=48):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Base Contrast'
    sc.cycles.max_bounces = 6
    sc.render.image_settings.file_format = 'PNG'


def stage(floor_rgb=(0.36, 0.36, 0.38), world_rgb=(0.55, 0.6, 0.68), world_strength=0.55):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs[0].default_value = (*world_rgb, 1); bg.inputs[1].default_value = world_strength

    def light(name, loc, energy, size, color=(1, 1, 1), target=(0, 0, 1.4)):
        L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.size = size; L.color = color
        o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
        return o
    light('Key', (1.8, -2.6, 2.6), 330, 2.5, (1, 0.96, 0.9))
    light('Fill', (-2.4, -2.0, 1.6), 150, 3.0, (0.9, 0.95, 1))
    light('Rim', (0.4, 2.8, 2.4), 420, 1.5)
    light('Rim2', (-1.5, 2.4, 1.5), 200, 1.5)
    bpy.ops.mesh.primitive_plane_add(size=30)
    f = bpy.context.object; f.name = 'Floor'
    m = bpy.data.materials.new('floor'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*floor_rgb, 1); b.inputs['Roughness'].default_value = 0.7
    f.data.materials.append(m)
    return f


def camera(target, dist, yaw_deg, height, lens=50, name='Cam'):
    """camera orbiting `target` at yaw (0 = in front, character faces -Y; 90 = from the character's left)"""
    sc = bpy.context.scene
    o = bpy.data.objects.get(name)
    if o is None:
        c = bpy.data.cameras.new(name)
        o = bpy.data.objects.new(name, c); sc.collection.objects.link(o)
    o.data.lens = lens; o.data.sensor_width = 36
    t = Vector(target); a = math.radians(yaw_deg)
    o.location = t + Vector((math.sin(a) * dist, -math.cos(a) * dist, height - t.z))
    o.rotation_euler = (t - o.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = o
    return o


VIEWS = {'front': 0, '34': 35, 'side': 90, 'back': 180}


def body_cam(view, hips_xy=(0, 0)):
    return camera((hips_xy[0], hips_xy[1], 0.92), 5.2, VIEWS[view], 1.0, 50)


def head_cam(view, head_center):
    hc = Vector(head_center)
    return camera(hc, 0.95, VIEWS[view], hc.z + 0.02, 60)
