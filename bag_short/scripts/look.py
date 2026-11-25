"""Shared render settings + night lighting for the illustrated look."""
import bpy, math
from mathutils import Vector
import toon


def setup(res=(720, 1280), samples=12):
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE_NEXT'
    e = s.eevee
    e.taa_render_samples = samples
    for a, v in (('use_raytracing', False), ('use_gtao', False), ('use_bloom', False),
                 ('use_motion_blur', False), ('use_shadows', True)):
        if hasattr(e, a):
            setattr(e, a, v)
    s.render.use_motion_blur = False
    s.render.resolution_x, s.render.resolution_y = res
    s.render.fps = 30
    s.view_settings.view_transform = 'Standard'
    s.view_settings.look = 'None'
    s.render.film_transparent = False
    s.grease_pencil_settings.antialias_threshold = 0.6
    return s


def world_night(top=(0.03, 0.05, 0.16), bottom=(0.10, 0.12, 0.28), strength=1.0, ambient=0.25):
    s = bpy.context.scene
    w = bpy.data.worlds.new('night'); s.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (*bottom, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (*top, 1)
    nt.links.new(sep.outputs['Z'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    # the camera sees the full sky colour, but it only lights the scene a little
    # (so the toon shadow bands stay readable)
    dim = nt.nodes.new('ShaderNodeBackground'); dim.inputs['Strength'].default_value = strength * ambient
    nt.links.new(ramp.outputs[0], dim.inputs['Color'])
    lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
    nt.links.new(dim.outputs[0], mx.inputs[1]); nt.links.new(bg.outputs[0], mx.inputs[2])
    out = nt.nodes['World Output']; nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return w


def world_sunset():
    return world_night(top=(0.35, 0.45, 0.75), bottom=(0.98, 0.58, 0.34), strength=1.0, ambient=0.12)


def light(kind, loc, target, energy, color, size=0.3, name=None):
    d = bpy.data.lights.new(name or kind, kind)
    d.energy = energy; d.color = color
    if kind in ('AREA',):
        d.size = size
    if kind in ('POINT', 'SPOT'):
        d.shadow_soft_size = size
    if kind == 'SUN':
        d.angle = math.radians(1.5)
    o = bpy.data.objects.new(name or kind, d); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def aim(cam, eye, target, lens=35, roll=0.0):
    cam.location = eye
    q = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y')
    cam.rotation_euler = q.to_euler()
    if roll:
        cam.rotation_euler.rotate_axis('Z', math.radians(roll))
    cam.data.lens = lens


def camera():
    s = bpy.context.scene
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); s.collection.objects.link(cam)
    s.camera = cam; cam.data.clip_start = 0.03; cam.data.sensor_width = 36
    return cam


def compositor_grain(strength=0.05):
    """paper grain + slight edge darkening"""
    s = bpy.context.scene; s.use_nodes = True
    nt = s.node_tree; nt.nodes.clear()
    rl = nt.nodes.new('CompositorNodeRLayers'); comp = nt.nodes.new('CompositorNodeComposite')
    # vignette
    el = nt.nodes.new('CompositorNodeEllipseMask'); el.width = 0.95; el.height = 0.95
    bl = nt.nodes.new('CompositorNodeBlur'); bl.size_x = bl.size_y = 120; bl.use_relative = False
    nt.links.new(el.outputs[0], bl.inputs[1] if len(bl.inputs) > 1 else bl.inputs[0])
    mx = nt.nodes.new('CompositorNodeMixRGB'); mx.blend_type = 'MULTIPLY'
    mx.inputs[0].default_value = 0.35
    nt.links.new(rl.outputs['Image'], mx.inputs[1])
    nt.links.new(bl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], comp.inputs['Image'])
    return nt
