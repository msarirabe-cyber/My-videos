"""one_in_a_million_short - shared helpers: render setup (Cycles CPU + OIDN, AgX MHC, no motion blur), camera aim, sunny sky."""
import bpy, math, sys
from mathutils import Vector
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'mocap', REPO + 'assets/characters/cc_cast', REPO + 'one_in_a_million_short/scripts']
FPS = 24
def fr(t): return int(round(t * FPS)) + 1

def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o

def render_setup(w=540, h=960, samples=16):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples
    sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 8
    sc.cycles.transmission_bounces = 2; sc.cycles.volume_bounces = 0; sc.render.use_persistent_data = True
    sc.cycles.blur_glossy = 1.0; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.fps = FPS
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.use_motion_blur = False
    cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
    cam.data.clip_start = 0.02; cam.data.clip_end = 3000
    return cam

def aim(cam, loc, tgt, lens, roll=0.0):
    cam.location = loc
    q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y')
    cam.rotation_euler = q.to_euler()
    if roll: cam.rotation_euler.rotate_axis('Z', math.radians(roll))
    cam.data.lens = lens

SUN_ELEV, SUN_AZ = 24.0, 200.0   # deg; sun low in the south-west so it can be in frame when Jake looks up at it

def sun_dir():
    e, a = math.radians(SUN_ELEV), math.radians(SUN_AZ)
    return Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))   # toward the sun

def sunny_world(strength=1.0):
    """Nishita daylight sky with the sun disc visible + a matching sun lamp (bright saturated daylight, one look)"""
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes['Background']; sk = nt.nodes.new('ShaderNodeTexSky'); sk.sky_type = 'NISHITA'
    sk.sun_elevation = math.radians(SUN_ELEV); sk.sun_rotation = math.radians(SUN_AZ)
    sk.sun_disc = True; sk.sun_size = math.radians(1.6); sk.sun_intensity = 0.35; sk.altitude = 300; sk.air_density = 1.2; sk.dust_density = 0.6
    # owner (Dec 15): the sun should be more visible -> for camera rays only, a bigger, brighter disc (the light on
    # the scene is unchanged: every other ray still sees the original sky)
    sk2 = nt.nodes.new('ShaderNodeTexSky'); sk2.sky_type = 'NISHITA'
    for k in ('sun_elevation', 'sun_rotation', 'altitude', 'air_density', 'dust_density'): setattr(sk2, k, getattr(sk, k))
    sk2.sun_disc = True; sk2.sun_size = math.radians(3.0); sk2.sun_intensity = 1.0
    lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(sk.outputs[0], mx.inputs[1]); nt.links.new(sk2.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength * 0.22
    sun = link(bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))); sun.data.energy = 4.0
    sun.data.angle = math.radians(1.5); sun.data.color = (1.0, 0.93, 0.82)
    sun.rotation_euler = (-sun_dir()).to_track_quat('-Z', 'Y').to_euler()
    return sun

def area(name, loc, tgt, energy, size, color=(1, 1, 1)):
    l = link(bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA')))
    l.data.energy = energy; l.data.size = size; l.data.color = color; l.location = loc
    l.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return l

def bounds(objs):
    dg = bpy.context.evaluated_depsgraph_get(); lo = Vector((1e9,) * 3); hi = -lo
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        for v in me.vertices:
            p = oe.matrix_world @ v.co; lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
        oe.to_mesh_clear()
    return lo, hi
