"""Checkpoint 1: props in the illustrated look (one image per prop + a sheet)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import look, toon, props, chars
OUT = '/home/user/My-videos/bag_short/stills/props'; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
look.setup((720, 720), 12); look.world_night(strength=0.8)
bpy.ops.mesh.primitive_plane_add(size=40); fl = bpy.context.object
fl.data.materials.append(props.mat('table', (0.30, 0.22, 0.16), 0.6))
P = {}
P['till'] = props.till((0, 0, 0))
P['cctv_camera'] = props.polyhaven('security_camera_01', 'cctv', (2, 0, 0.0))
P['cctv_monitor'] = props.cctv_monitor('/home/user/My-videos/bag_short/tex/cctv_face.png', (4, 0, 0))
P['shelf_bottles'] = props.polyhaven('Shelf_01', 'shelf', (6, 0, 0))
b = props.polyhaven('wine_bottles_01', 'bottles', (6, 0, 0))
P['handcuffs'] = props.handcuffs((8, 0, 0.004), 20)
P['cell_bars'] = props.cell_bars((10.5, 0, 0), 2.0, 2.4)
P['brain_dome'] = props.brain_dome((14, 0, 0))
P['magnifier'] = props.polyhaven('magnifying_glass_01', 'magnifier', (14.3, -0.1, 0))
props.crumpled_bag((16, 0, 0.065))
bpy.context.view_layer.update()
# put the bottles on the shelf's top board
import numpy as np
from mathutils import Vector
def bounds(root):
    obs = [o for o in root.children_recursive if o.type == 'MESH' and not o.hide_render]
    pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])
lo, hi = bounds(P['shelf_bottles'][0]); print('shelf', lo, hi)
blo, bhi = bounds(b[0]); print('bottles', blo, bhi)
print('cctv', bounds(P['cctv_camera'][0])); print('till', bounds(P['till'][0])); print('mag', bounds(P['magnifier'][0]))
toon.toonify_objects([o for o in bpy.data.objects if o.type == 'MESH' and o != fl])
toon.toonify(fl.material_slots[0].material, background=True)
toon.lineart('ink', thickness=3)
look.light('SUN', (0, 0, 10), (0.6, 1, 0), 0.5, (0.55, 0.65, 1.0), name='moon')
look.light('SUN', (0, 0, 10), (-1, -1.2, 0), 1.6, (1.0, 0.75, 0.5), name='warm')
cam = look.camera(); s = bpy.context.scene
shots = {'till': ((0, 0, 0.15), 0.9), 'cctv_camera': ((2, 0, 0.12), 0.8), 'cctv_monitor': ((4, 0, 0.2), 1.0),
         'shelf_bottles': ((6, 0, 0.9), 2.8), 'handcuffs': ((8, 0, 0.0), 0.35), 'cell_bars': ((10.5, 0, 1.2), 3.6),
         'brain_dome': ((14.1, 0, 0.16), 0.95), 'crumpled_bag': ((16, 0, 0.06), 0.4)}
for k, (t, d) in shots.items():
    look.aim(cam, (t[0] + d * 0.35, t[1] - d * 0.85, t[2] + d * 0.4), t, lens=40)
    s.render.filepath = f'{OUT}/{k}.png'; bpy.ops.render.render(write_still=True)
