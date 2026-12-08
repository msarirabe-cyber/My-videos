#!/usr/bin/env python3
"""SLIMEY FILMS PS1 logo, owner's look (flat yellow chunky letters, dark olive sides, every letter a little crooked, 'Low Poly Shorts' style):
faceted low-poly letters (1 curve segment, no bevel, heavy vertex snap), flat unlit colours, 15-bit dither, hard alpha edge.
Animation like the Low Poly Shorts logo (NOT a 360): POPS IN from small with a bounce, HOLDS with a PS1 wobble/sway, TURNS edge-on and slides off right.
usage: blender-python logo_slimey.py -- OUT_DIR [N_FRAMES=48]   -> OUT_DIR/logo_0001.png ... (RGBA 540x960)"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
import ps1
from PIL import Image
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; N = int(a[1]) if len(a) > 1 else 48
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, N
FONT = bpy.data.fonts.load('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf')
def line(txt, y):
    cu = bpy.data.curves.new('L' + txt, 'FONT'); cu.body = txt; cu.font = FONT; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.size = 1.15; cu.extrude = 0.3; cu.bevel_depth = 0.0; cu.resolution_u = 1                          # very low poly: straight facets
    o = bpy.data.objects.new('L' + txt, cu); bpy.context.collection.objects.link(o)
    o.rotation_euler = (math.radians(90), 0, 0); o.scale = (0.82, 1.0, 1.0); o.location = (0, 0, y)     # stand up, a bit condensed
    return o
objs = [line('SLIMEY', 0.5), line('FILMS', -0.5)]
bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.convert(target='MESH')
for o in bpy.context.selected_objects: bpy.ops.object.transform_apply(location=True, rotation=True, scale=True) if False else None
bpy.ops.object.join(); tx = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=0.002); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
letters = [o for o in bpy.context.scene.objects if o.type == 'MESH']
# flat yellow face, dark olive sides (object-space normal of the extruded text: faces point along +-Z in the text's own space; after
# transform_apply the faces point along +-Y in world space, so the face test uses the world normal's Y)
m = bpy.data.materials.new('yellow'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'
gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.6
mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'
mixc.inputs[6].default_value = (0.33, 0.27, 0.03, 1); mixc.inputs[7].default_value = (0.95, 0.78, 0.06, 1)     # A = sides (olive), B = face (yellow)
em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0; out = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(geo.outputs['Normal'], sep.inputs[0]); nt.links.new(sep.outputs['Y'], ab.inputs[0]); nt.links.new(ab.outputs[0], gt.inputs[0])
nt.links.new(gt.outputs[0], mixc.inputs[0]); nt.links.new(mixc.outputs[2], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs[0])
rnd = random.Random(7)
pv = bpy.data.objects.new('PIV', None); bpy.context.collection.objects.link(pv)
for o in letters:
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = False
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    o.rotation_euler = (0, rnd.uniform(-0.12, 0.12), rnd.uniform(-0.13, 0.13))                        # crooked letters like the owner's image
    o.location += Vector((rnd.uniform(-0.03, 0.03), 0, rnd.uniform(-0.05, 0.05))); o.scale = (1, 1, 1 + rnd.uniform(-0.07, 0.07))
    o.parent = pv
ps1.wobble(letters, 0.005)                                                                              # heavy PS1 vertex snap
def ss(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
for f in range(1, N + 1):
    k = f - 1; pop = (0.2, 0.7, 1.18, 1.05, 0.98, 1.0)[k] if k < 6 else 1.0
    hold_end = N - 13
    sway = (-16 + 9 * math.sin(k * 0.45)) * (1 if k < hold_end else 0)
    out_u = ss((k - hold_end) / 12.0) if k >= hold_end else 0.0
    pv.rotation_euler = (math.radians(3 * math.sin(k * 0.3)), 0, math.radians(sway + 90 * out_u))
    pv.location = (3.2 * out_u, 0, 0.0); pv.scale = (pop * (1 - 0.25 * out_u),) * 3
    for dp in ('rotation_euler', 'location', 'scale'): pv.keyframe_insert(dp, frame=f)
cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 24; cam.data.clip_start = 0.1; cam.location = (0, -3.9, 0); cam.rotation_euler = (math.radians(90), 0, 0)
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = 8; sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = 270, 480; sc.render.resolution_percentage = 100; sc.render.use_motion_blur = False
sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
for f in range(1, N + 1):
    sc.frame_set(f); tmp = f'{OUT}/_lo.png'; sc.render.filepath = tmp; bpy.ops.render.render(write_still=True)
    im = np.array(Image.open(tmp).convert('RGBA')); rgb = im[..., :3]; al = (im[..., 3] > 128)
    q = ps1.post_array(rgb, (540, 960))
    al2 = np.array(Image.fromarray((al * 255).astype(np.uint8)).resize((540, 960), Image.NEAREST)) > 0
    Image.fromarray(np.dstack([np.asarray(q), (al2 * 255).astype(np.uint8)]), 'RGBA').save(f'{OUT}/logo_{f:04d}.png')
os._exit(0)
