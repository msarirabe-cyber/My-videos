"""Sticker pass: in-scene subscribe buttons (red, no words) as thin decals on walls/table; every other
object is a holdout so the render is the button exactly as seen (with occlusion by him / props).
    python decal_pass.py -- seg.blend outdir f0 f1"""
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); out, f0, f1 = a[1], int(a[2]), int(a[3])
USE = [int(i) for i in a[4].split(',')] if len(a) > 4 else None
VID = '/home/user/My-videos/oven_phone_short'
# (centre, normal, up, width) - world metres
SPOTS = [((2.562, 3.85, 1.05), (1, 0, 0), (0, 0, 1), 0.24),      # bathroom wall, right of the flush plate
         ((2.95, -1.50, 0.7722), (0, 0, 1), (0, 1, 0), 0.20),    # desk top, left of the laptop
         ((3.05, 2.698, 1.10), (0, -1, 0), (0, 0, 1), 0.22),     # kitchen tiles above the oven
         ((4.20, 2.698, 1.40), (0, -1, 0), (0, 0, 1), 0.24)]     # kitchen tiles, right of the oven
sc = bpy.context.scene
for o in bpy.data.objects:
    if o.type in ('MESH', 'CURVE', 'VOLUME', 'META', 'FONT'):
        o.is_holdout = True
img = bpy.data.images.load(VID + '/build/sub_button.png')
m = bpy.data.materials.new('sub_decal'); m.use_nodes = True; nt = m.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
outn = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(tx.outputs['Color'], em.inputs['Color']); nt.links.new(tx.outputs['Alpha'], mx.inputs[0])
nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], outn.inputs[0])
m.blend_method = 'BLEND'
for i, (c, n, up, w) in enumerate(SPOTS):
    if USE is not None and i not in USE:
        continue
    me = bpy.data.meshes.new(f'sub{i}'); h = w * 300 / 780
    n = Vector(n); up = Vector(up); rt = up.cross(n).normalized()
    c = Vector(c) + n * 0.0015
    vs = [c - rt * w / 2 - up * h / 2, c + rt * w / 2 - up * h / 2, c + rt * w / 2 + up * h / 2, c - rt * w / 2 + up * h / 2]
    me.from_pydata([tuple(v) for v in vs], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for li, co in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[li].uv = co
    o = bpy.data.objects.new(f'SubSticker{i}', me); sc.collection.objects.link(o); me.materials.append(m)
sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.0
sc.render.film_transparent = True
sc.cycles.samples = 2; sc.cycles.use_denoising = False
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 720, 1280, 100
os.makedirs(out, exist_ok=True)
for f in range(f0, f1 + 1):
    sc.frame_set(f); sc.render.filepath = f'{out}/f{f:04d}.png'; bpy.ops.render.render(write_still=True)
