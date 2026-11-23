"""Shared helpers for the inflation Short (Blender 4.2 bpy)."""
import bpy, math, os, sys, numpy as np
from mathutils import Vector, Matrix, Euler

REPO = '/home/user/My-videos'
VID = REPO + '/inflation_short'
A = REPO + '/assets/'
PH = VID + '/polyhaven/'
sys.path.insert(0, REPO + '/mocap')


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def new_objs(fn):
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def group(objs, name, loc=(0, 0, 0), rot_z=0.0, scale=1.0):
    """parent all top-level objs under an empty and place it"""
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    for o in objs:
        if o.parent is None:
            o.parent = e
    e.location = loc; e.rotation_euler = (0, 0, math.radians(rot_z)); e.scale = (scale,) * 3
    bpy.context.view_layer.update()
    return e


def import_usdz(path, name, loc=(0, 0, 0), rot_z=0.0, scale=0.01):
    objs = new_objs(lambda: bpy.ops.wm.usd_import(filepath=path))
    return group(objs, name, loc, rot_z, scale), objs


def import_gltf(path, name, loc=(0, 0, 0), rot_z=0.0, scale=1.0):
    objs = new_objs(lambda: bpy.ops.import_scene.gltf(filepath=path))
    return group(objs, name, loc, rot_z, scale), objs


def bounds(objs):
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in objs:
        if o.type != 'MESH':
            continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world)
        pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    p = np.concatenate(pts)
    return p.min(0), p.max(0)


def render_setup(res=(540, 960), samples=32, engine='CYCLES'):
    scn = bpy.context.scene
    scn.render.engine = engine
    scn.cycles.device = 'CPU'
    scn.cycles.samples = samples
    scn.cycles.use_denoising = True
    scn.cycles.max_bounces = 6
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.resolution_percentage = 100
    scn.render.fps = 30
    scn.render.use_motion_blur = False
    scn.view_settings.view_transform = 'AgX'
    scn.view_settings.look = 'AgX - Punchy'
    scn.view_settings.exposure = -0.35
    scn.render.film_transparent = False
    return scn


def daylight(strength=1.0, sun_rot=(math.radians(50), 0, math.radians(35)), sun_energy=4.0, warm=(1.0, 0.92, 0.78)):
    scn = bpy.context.scene
    w = bpy.data.worlds.new('sky'); scn.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(PH + 'kloofendal_48d_partly_cloudy_puresky_2k.hdr', check_existing=True)
    nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    sd = bpy.data.lights.new('Sun', 'SUN'); sd.energy = sun_energy; sd.color = warm; sd.angle = math.radians(1.5)
    s = bpy.data.objects.new('Sun', sd); scn.collection.objects.link(s); s.rotation_euler = sun_rot
    return s


def area(name, loc, target, energy=300, size=2.0, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size; l.color = color
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def camera(name='Cam', lens=35):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); bpy.context.scene.collection.objects.link(c)
    c.data.lens = lens; c.data.sensor_width = 36; c.data.clip_start = 0.02; c.data.clip_end = 500
    bpy.context.scene.camera = c
    return c


def look(cam, loc, target, roll=0.0):
    cam.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    cam.rotation_euler = (q @ Euler((0, 0, math.radians(roll))).to_quaternion()).to_euler() if roll else q.to_euler()


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- materials
def pbr(name, color, rough=0.5, metal=0.0, noise=0.0, noise_scale=40.0, bump=0.0, sheen=0.0):
    """Principled material with optional colour variation + bump (fabric/wood/metal look)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen
    if noise or bump:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = noise_scale; n.inputs['Detail'].default_value = 8
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        if noise:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = noise
            nt.links.new(n.outputs['Fac'], mx.inputs['B']); mx.inputs['A'].default_value = (*color, 1)
            # remap so multiply brightens/darkens around 1
            mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.7; mr.inputs['To Max'].default_value = 1.25
            nt.links.new(n.outputs['Fac'], mr.inputs['Value'])
            cr = nt.nodes.new('ShaderNodeCombineColor')
            for i in range(3):
                nt.links.new(mr.outputs[0], cr.inputs[i])
            nt.links.new(cr.outputs[0], mx.inputs['B'])
            nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        if bump:
            bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.002
            nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


def fabric(name, color, rough=0.85, scale=900.0):
    """woven cloth: fine wave texture bump + slight colour variation"""
    m = pbr(name, color, rough=rough, noise=0.6, noise_scale=12.0, sheen=0.3)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w1 = nt.nodes.new('ShaderNodeTexWave'); w1.inputs['Scale'].default_value = scale; w1.bands_direction = 'X'
    w2 = nt.nodes.new('ShaderNodeTexWave'); w2.inputs['Scale'].default_value = scale; w2.bands_direction = 'Y'
    for w in (w1, w2):
        nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'
    nt.links.new(w1.outputs['Fac'], ad.inputs[0]); nt.links.new(w2.outputs['Fac'], ad.inputs[1])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15; bp.inputs['Distance'].default_value = 0.0005
    nt.links.new(ad.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


def gold(name='gold', dull=0.0):
    c = (1.0, 0.71, 0.29)
    g = (0.45, 0.45, 0.43)
    col = tuple(c[i] * (1 - dull) + g[i] * dull for i in range(3))
    return pbr(name, col, rough=0.18 + 0.45 * dull, metal=1.0 - 0.3 * dull, noise=0.15, noise_scale=80, bump=0.05)
