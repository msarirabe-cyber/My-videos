"""debug renders of the guard at frames: quick.py f1,f2,... [dist] [height] [side_deg]"""
import bpy, os, sys, math, numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else sys.argv[1:]
frs = [int(x) for x in args[0].split(',')]
dist = float(args[1]) if len(args) > 1 else 2.4
hgt = float(args[2]) if len(args) > 2 else 1.1
side = float(args[3]) if len(args) > 3 else 20
blend = args[4] if len(args) > 4 else 'museum_anim.blend'
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', blend))
sc = bpy.context.scene; sc.cycles.samples = 12; sc.render.resolution_x, sc.render.resolution_y = 300, 533
G = bpy.data.objects['Guard']
cam = bpy.data.objects.new('QC', bpy.data.cameras.new('QC')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 30
out = []
for f in frs:
    sc.frame_set(f)
    hp = G.matrix_world @ G.pose.bones['Hips'].head
    l = G.matrix_world @ G.pose.bones['thigh.L'].head; r = G.matrix_world @ G.pose.bones['thigh.R'].head
    rt = (r - l); rt.z = 0; rt.normalize(); fw = Vector((0, 0, 1)).cross(rt)
    a = math.radians(side); d = fw * math.cos(a) + rt * math.sin(a)
    cam.location = hp + d * dist + Vector((0, 0, hgt - hp.z + 0.0))
    tgt = Vector((hp.x, hp.y, hgt - 0.1))
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    p = os.path.join(HERE, '..', 'build', 'q', f'q_{f:04d}.png'); sc.render.filepath = p
    bpy.ops.render.render(write_still=True); out.append(p)
from PIL import Image
ims = [Image.open(p).convert('RGB') for p in out]
W = Image.new('RGB', (300 * len(ims), 533))
for i, im in enumerate(ims): W.paste(im, (i * 300, 0))
W.save(os.path.join(HERE, '..', 'build', 'q', 'sheet.jpg'))
