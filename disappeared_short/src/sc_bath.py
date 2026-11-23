"""Bathroom mirror: scene 7 (cold grey, ashamed, pulls hood up at ~59.5 s) and scene 12 (warm golden, hood up, calm)"""
import bpy, math, sys, os
from mathutils import Vector
from common import *
import props, char, mocap, dutil

HERO_AT = (3.82, 3.08)          # standing in front of the vanity, facing the mirror (-Y)
MIRROR_Y = 2.11

def build(mood='cold', engine='CYCLES', res=(540, 960), samples=24, hood=False):
    clear(); render_setup(res, engine, samples)
    root, objs = import_asset('assets/buildings/bathroom_interior/scene.gltf', 'Bathroom')
    mirror = [o for o in objs if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('Mirror')]
    for m in mirror:   # true mirror, 3 mm in front of the wood panel it was coplanar with
        m.location.y += 0.003 / max(m.matrix_world.to_scale().y, 1e-6) if m.parent is None else 0
        if m.parent is not None:
            mw = m.matrix_world.copy(); mw.translation.y += 0.003; m.matrix_world = mw
        mm = bpy.data.materials.new('true_mirror'); mm.use_nodes = True; b = mm.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (0.92, 0.93, 0.94, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.02
        m.data.materials[0] = mm
    for mt in bpy.data.materials:      # the model's wall panels glow warm (emission 2.2): switch that off, our lights do the work
        b = mt.node_tree.nodes.get('Principled BSDF') if mt.node_tree else None
        if b and mt.name.split('.')[0] in ('material', 'CoolGray1'): b.inputs['Emission Strength'].default_value = 0.0      # camera sits 'in' the mirror for the POV shots
    ceiling = [o for o in objs if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('CoolGray1')]
    if mood == 'cold':
        world((0.25, 0.28, 0.32), 0.3)
        light('AREA', (3.8, 3.3, 2.75), 140, (0.78, 0.86, 1.0), 0.9, rot=(0, 0, 0), name='CeilingCool')
        light('AREA', (3.8, 4.8, 1.8), 60, (0.7, 0.8, 1.0), 1.2, rot=(math.radians(70), 0, math.radians(180)), name='RimCool')
    else:
        # golden light from behind him (rim on the hood and shoulders); front kept low so his face sits in the hood's shadow
        world((0.22, 0.15, 0.07), 0.12)
        light('AREA', (3.8, 4.9, 2.3), 320, (1.0, 0.66, 0.30), 1.0, rot=(math.radians(60), 0, math.radians(180)), name='GoldenBack')
        light('AREA', (3.8, 4.1, 2.8), 5, (1.0, 0.72, 0.40), 0.8, name='CeilingWarm')
        light('POINT', (3.0, 2.6, 2.2), 3, (1.0, 0.7, 0.35), 0.3, name='SconceL')
        light('POINT', (4.6, 2.6, 2.2), 3, (1.0, 0.7, 0.35), 0.3, name='SconceR')
    for o in bpy.data.objects:      # light sources never show up as white squares in the mirror
        if o.type == 'LIGHT': o.visible_glossy = False
    hr, ha, parts = char.import_hero('hoodie', 'Hero')
    fab = parts['Outfit_Top'].data.materials[0]
    hd = char.split_hood(parts, ha)
    hu = char.hood_up(parts, ha, fab)
    tk, _ = char.tuck_hair(parts, ha, hu)
    sad = char.add_sad_face(parts)
    cam = camera(lens=35)
    return dict(cam=cam, hero=ha, parts=parts, hood_down=hd, hood_up=hu, sad=sad, tuck=tk)

def set_hood(d, up, frame=None):
    d['hood_up'].hide_render = not up; d['hood_down'].hide_render = up
    d['tuck'].value = 1.0 if up else 0.0
    if frame is not None:
        d['tuck'].keyframe_insert('value', frame=frame)
        d['hood_up'].keyframe_insert('hide_render', frame=frame); d['hood_down'].keyframe_insert('hide_render', frame=frame)
