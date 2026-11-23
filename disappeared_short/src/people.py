"""party dancers: Mr Man Walking copies (recoloured) + Dancer girl (re-clothed)"""
import bpy, os, numpy as np
from mathutils import Vector
from common import REPO, world_bounds

def _scale_to(new, height):
    root = [o for o in new if o.parent is None and o.type in ('EMPTY', 'ARMATURE')][0]
    meshes = [o for o in new if o.type == 'MESH' and not o.hide_render]
    mn, mx = world_bounds(meshes)
    s = height / (mx[2] - mn[2]); root.scale = [v * s for v in root.scale]
    bpy.context.view_layer.update()
    mn, mx = world_bounds(meshes)
    root.location -= Vector(((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]))
    bpy.context.view_layer.update()
    return root

def _tint_node(m, rgb_mul):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    links = list(b.inputs['Base Color'].links)
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
    mix.inputs['B'].default_value = (*rgb_mul, 1)
    if links:
        nt.links.new(links[0].from_socket, mix.inputs['A'])
    else:
        mix.inputs['A'].default_value = b.inputs['Base Color'].default_value
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])

def import_mrman(name, shirt=(1, 1, 1), trousers=(1, 1, 1), height=1.80, beard=True):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(REPO, 'assets/characters/mr_man_walking/scene.gltf'))
    new = [o for o in bpy.data.objects if o not in before]
    for o in list(new):
        if o.animation_data: o.animation_data.action = None
        if o.type == 'MESH' and not o.data.materials:
            bpy.data.objects.remove(o, do_unlink=True); new.remove(o); continue
        if o.type == 'MESH':
            mn = o.data.materials[0].name
            if not beard and (mn.startswith('Beardmat') or mn.startswith('Moustachemat')): o.hide_render = True
            if mn.startswith('Eyewearmat'): o.hide_render = True
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    from char import unparent_hips
    unparent_hips(arm)
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    # make copies distinct: tint shirt / trousers materials (copied per character)
    for o in new:
        if o.type != 'MESH': continue
        m = o.data.materials[0]
        if m.name.startswith('Topmat') or m.name.startswith('Bottommat'):
            m2 = m.copy(); o.data.materials[0] = m2
            _tint_node(m2, shirt if m.name.startswith('Topmat') else trousers)
    bpy.context.view_layer.update()
    root = _scale_to(new, height); root.name = name
    return root, arm

def import_girl(name='Girl', top=(0.05, 0.12, 0.10), height=1.66):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(REPO, 'assets/characters/dancer_girl/source/Wave Hip Hop Dance (1).fbx'))
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    if arm.animation_data: arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
    from char import unparent_hips
    unparent_hips(arm)
    me = [o for o in new if o.type == 'MESH'][0]
    T = os.path.join(REPO, 'assets/characters/dancer_girl/textures/Sasha3_Coat_')
    m = bpy.data.materials.new('girl'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    def img(suffix, noncolor=False):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(T + suffix + '.tga.png')
        if noncolor: n.image.colorspace_settings.name = 'Non-Color'
        return n
    bc = img('BaseColor'); rg = img('Roughness', True); nm = img('Normal', True)
    nmap = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nm.outputs['Color'], nmap.inputs['Color']); nt.links.new(nmap.outputs['Normal'], b.inputs['Normal'])
    nt.links.new(rg.outputs['Color'], b.inputs['Roughness'])
    # re-clothe: pink/magenta clothing -> a plain dark top (key on 'pinkness')
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(bc.outputs['Color'], sep.inputs['Color'])
    # pink: R high, B fairly high relative to G  => key = clamp((min(R,B) - G) * 4)
    mn = nt.nodes.new('ShaderNodeMath'); mn.operation = 'MINIMUM'; nt.links.new(sep.outputs['Red'], mn.inputs[0]); nt.links.new(sep.outputs['Blue'], mn.inputs[1])
    sb = nt.nodes.new('ShaderNodeMath'); sb.operation = 'SUBTRACT'; nt.links.new(mn.outputs[0], sb.inputs[0]); nt.links.new(sep.outputs['Green'], sb.inputs[1])
    ml = nt.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.use_clamp = True; ml.inputs[1].default_value = 12.0; nt.links.new(sb.outputs[0], ml.inputs[0])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; nt.links.new(ml.outputs[0], mix.inputs['Factor'])
    nt.links.new(bc.outputs['Color'], mix.inputs['A']); mix.inputs['B'].default_value = (*top, 1)
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    me.data.materials.clear(); me.data.materials.append(m)
    bpy.context.view_layer.update()
    root = arm  # armature is the root here
    _scale_to(new, height); arm.name = name
    return arm, arm
