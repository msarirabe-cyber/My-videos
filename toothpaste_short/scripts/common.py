import bpy, math
from mathutils import Vector


def render_setup(w=720, h=1280, samples=8):
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE'
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.fps = 30
    e = s.eevee
    e.taa_render_samples = samples
    e.shadow_resolution_scale = 1.0
    e.shadow_ray_count = 1
    e.shadow_step_count = 2
    s.view_settings.view_transform = 'AgX'
    try:
        s.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    s.view_settings.exposure = -0.9
    for o in s.objects:
        if o.type == 'LIGHT' and o.data.type in ('AREA', 'POINT'):
            o.data.use_shadow = False
    return s


def camera(name='CAM', lens=26):
    s = bpy.context.scene
    cam = bpy.data.objects.get(name)
    if not cam:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        s.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.clip_start = 0.02
    cam.data.clip_end = 600
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.sensor_height = 24
    s.camera = cam
    return cam


def look_at(cam, loc, target, roll=0.0):
    cam.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    q = d.to_track_quat('-Z', 'Y')
    cam.rotation_mode = 'XYZ'
    e = q.to_euler('XYZ', cam.rotation_euler)
    if roll:
        e.rotate_axis('Z', roll)
    cam.rotation_euler = e
