"""Inspect the mouse_short assets: object names, sizes, actions.  python inspect.py -- WHICH"""
import bpy, sys, os
from mathutils import Vector
R = '/home/user/My-videos/assets'
which = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
P = {'mouse': f'{R}/animals/mouse/source/mouse.glb', 'anat1': f'{R}/props/human_anatomy/anatomy_stylize.glb',
     'anat2': f'{R}/props/human_anatomy/anatomy_texture.glb', 'apt': f'{R}/buildings/modern_apartment_interior/Modern_apartment_interior.usdz',
     'kid': f'{R}/buildings/kidman_room/Kidman_Room.usdz', 'bed': f'{R}/props/hospital_bed/source/BED ASSEST_2.fbx'}[which]
if P.endswith('.glb'): bpy.ops.import_scene.gltf(filepath=P)
elif P.endswith('.usdz'): bpy.ops.wm.usd_import(filepath=P)
else: bpy.ops.import_scene.fbx(filepath=P)
bpy.context.view_layer.update()
def bb(o):
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [round(min(w[i] for w in ws), 3) for i in range(3)], [round(max(w[i] for w in ws), 3) for i in range(3)]
lo = Vector((1e9,) * 3); hi = -lo
for o in bpy.data.objects:
    if o.type == 'MESH':
        a, b = bb(o); lo = Vector(map(min, lo, a)); hi = Vector(map(max, hi, b))
        if which not in ('apt', 'kid') or os.environ.get('ALL'):
            print('MESH', o.name, len(o.data.vertices), a, b, [m.name for m in o.data.materials][:4])
    elif o.type == 'ARMATURE': print('ARM', o.name, len(o.data.bones), o.scale[:])
print('TOTAL', lo, hi, 'nobj', len(bpy.data.objects))
for a in bpy.data.actions: print('ACTION', a.name, a.frame_range[:])
if which in ('apt', 'kid') and not os.environ.get('ALL'):
    import collections
    for o in bpy.data.objects:
        if o.type == 'MESH':
            a, b = bb(o)
            if any(k in o.name.lower() for k in os.environ.get('KEYS', 'bed,pillow,matt,sign,exit,blanket,lamp,window,door').split(',')):
                print('MESH', o.name, a, b)
os._exit(0)
