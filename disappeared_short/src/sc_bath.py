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
    for m in mirror: m.visible_camera = False      # camera sits 'in' the mirror for the POV shots
    ceiling = [o for o in objs if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('CoolGray1')]
    if mood == 'cold':
        world((0.25, 0.28, 0.32), 0.3)
        light('AREA', (3.8, 3.3, 2.75), 140, (0.78, 0.86, 1.0), 0.9, rot=(0, 0, 0), name='CeilingCool')
        light('AREA', (3.8, 4.8, 1.8), 60, (0.7, 0.8, 1.0), 1.2, rot=(math.radians(70), 0, math.radians(180)), name='RimCool')
    else:
        world((0.3, 0.22, 0.12), 0.3)
        light('AREA', (3.8, 4.9, 2.3), 260, (1.0, 0.68, 0.32), 1.0, rot=(math.radians(60), 0, math.radians(180)), name='GoldenBack')
        light('AREA', (3.8, 3.3, 2.75), 60, (1.0, 0.75, 0.45), 0.8, name='CeilingWarm')
        light('POINT', (3.0, 2.6, 2.2), 25, (1.0, 0.7, 0.35), 0.3, name='SconceL')
        light('POINT', (4.6, 2.6, 2.2), 25, (1.0, 0.7, 0.35), 0.3, name='SconceR')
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
