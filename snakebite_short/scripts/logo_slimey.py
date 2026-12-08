#!/usr/bin/env python3
"""SLIMEY FILMS PS1 logo: chunky gold/silver 3D text (two lines, vertical 9:16), animated like the 'Low Poly Shorts' logo in the owner's reference
short (NOT a 360 spin): it POPS IN from small with a bounce, HOLDS with a little PS1 wobble/sway, then TURNS edge-on and slides off to the right. PS1 pass: low-poly text, vertex snap, 270x480 render with
alpha, 15-bit dither, nearest upscale, hard (non-antialiased) alpha edge.
usage: blender-python logo_slimey.py -- OUT_DIR [N_FRAMES=48]   -> OUT_DIR/logo_0001.png ... (RGBA 540x960)"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
import ps1
from PIL import Image
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; N = int(a[1]) if len(a) > 1 else 48
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, N
FONT = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
cu = bpy.data.curves.new('LOGO', 'FONT'); cu.body = 'SLIMEY\nFILMS'; cu.font = FONT; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
cu.size = 1.0; cu.extrude = 0.13; cu.bevel_depth = 0.022; cu.bevel_resolution = 1; cu.resolution_u = 2; cu.space_line = 0.92
tx = bpy.data.objects.new('LOGO', cu); bpy.context.collection.objects.link(tx)
tx.rotation_euler = (math.radians(90), 0, 0)                  # stand the text up, facing the camera (-Y side)
bpy.context.view_layer.objects.active = tx; tx.select_set(True); bpy.ops.object.convert(target='MESH')
tx = bpy.context.view_layer.objects.active
# gold -> silver -> gold vertical gradient (object-space Z), like the logo image
m = bpy.data.materials.new('gold'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange')
mr.inputs[1].default_value = -1.1; mr.inputs[2].default_value = 1.1
cr = nt.nodes.new('ShaderNodeValToRGB')
for pos, col in ((0.0, (0.62, 0.36, 0.05, 1)), (0.22, (1.0, 0.78, 0.2, 1)), (0.46, (1.0, 0.93, 0.62, 1)), (0.5, (0.86, 0.88, 0.9, 1)),
                 (0.62, (1.0, 0.86, 0.32, 1)), (1.0, (0.62, 0.38, 0.06, 1))):
    el = cr.color_ramp.elements[0] if (pos == 0.0) else (cr.color_ramp.elements[1] if pos == 1.0 else cr.color_ramp.elements.new(pos))
    el.position = pos; el.color = col
bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Metallic'].default_value = 0.55; bs.inputs['Roughness'].default_value = 0.4
em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 0.75; mix = nt.nodes.new('ShaderNodeAddShader'); out = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(tc.outputs['Object'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs[0]); nt.links.new(mr.outputs[0], cr.inputs[0])
nt.links.new(cr.outputs[0], bs.inputs['Base Color']); nt.links.new(cr.outputs[0], em.inputs['Color'])
nt.links.new(bs.outputs[0], mix.inputs[0]); nt.links.new(em.outputs[0], mix.inputs[1]); nt.links.new(mix.outputs[0], out.inputs[0])
tx.data.materials.clear(); tx.data.materials.append(m)
for p in tx.data.polygons: p.use_smooth = False                # faceted, PS1
# the spin: an empty at the origin
pv = bpy.data.objects.new('PIV', None); bpy.context.collection.objects.link(pv); tx.parent = pv
tx.location = (0, 0, 0)
ps1.wobble([tx], 0.012)
def ss(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
for f in range(1, N + 1):
    k = f - 1; pop = (0.2, 0.7, 1.18, 1.05, 0.98, 1.0)[k] if k < 6 else 1.0
    hold_end = N - 13
    sway = 12 * math.sin(k * 0.45) * (1 if k < hold_end else 0)                       # the little wobble while it sits
    out_u = ss((k - hold_end) / 12.0) if k >= hold_end else 0.0
    yaw = sway + 90 * out_u                                                          # turns edge-on as it leaves
    pv.rotation_euler = (math.radians(3 * math.sin(k * 0.3)), 0, math.radians(yaw))
    pv.location = (3.2 * out_u, 0, 0.0); pv.scale = (pop * (1 - 0.25 * out_u),) * 3
    for dp in ('rotation_euler', 'location', 'scale'): pv.keyframe_insert(dp, frame=f)
cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 24; cam.data.clip_start = 0.1; cam.location = (0, -4.5, 0); cam.rotation_euler = (math.radians(90), 0, 0)
for loc, en in (((-3, -5, 4), 900), ((4, -4, -1), 500), ((0, 4, 3), 600)):
    L = bpy.data.objects.new('L', bpy.data.lights.new('L', 'POINT')); L.data.energy = en; L.location = loc; bpy.context.collection.objects.link(L)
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
