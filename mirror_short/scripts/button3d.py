"""Low-poly PS1 3D SUBSCRIBE BUTTON (owner 2026-12-10): chunky red rounded button with white 3D text, a low-poly
arrow cursor slides in and clicks it -> button presses down, turns grey, text changes to SUBSCRIBED.
Generic button (no platform logo). Font Inter Display Black (OFL). Transparent RGBA frames.
usage: button3d.py -- OUT_DIR"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Euler
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
FONT = '/home/user/My-videos/nyshark_short/assets/fonts/InterDisplay-Black.otf'
A, B = 321, 348; CLICK = A + 14
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.frame_start, sc.frame_end = A, B; sc.render.fps = 24
font = bpy.data.fonts.load(FONT)
def emat(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*rgb, 1); e.inputs[1].default_value = 1.0
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0]); return m, e
def keycol(e, f, rgb): e.inputs[0].default_value = (*rgb, 1); e.inputs[0].keyframe_insert('default_value', frame=f)
TOP, eT = emat('btn_top', (0.80, 0.03, 0.03)); SIDE, eS = emat('btn_side', (0.30, 0.0, 0.0))
WHITE, _ = emat('btn_text', (0.95, 0.95, 0.95)); TSIDE, _ = emat('btn_text_side', (0.45, 0.45, 0.48))
for f, top, side in ((CLICK, (0.80, 0.03, 0.03), (0.30, 0.0, 0.0)), (CLICK + 1, (0.30, 0.30, 0.32), (0.10, 0.10, 0.11))):
    keycol(eT, f, top); keycol(eS, f, side)
# button body: rounded box, few bevel segments (low poly), flat shaded
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); me = bpy.data.meshes.new('BTN'); bm.to_mesh(me)
btn = bpy.data.objects.new('BTN', me); sc.collection.objects.link(btn); btn.scale = (3.7, 1.15, 0.45)
bv = btn.modifiers.new('bev', 'BEVEL'); bv.width = 0.32; bv.segments = 2; bv.limit_method = 'NONE'; bv.affect = 'EDGES'
me.materials.append(TOP); me.materials.append(SIDE)
bpy.context.view_layer.objects.active = btn; btn.select_set(True)
bpy.ops.object.transform_apply(scale=True); bpy.ops.object.modifier_apply(modifier='bev'); btn.select_set(False)
for p in me.polygons: p.material_index = 0 if p.normal.z > 0.7 else 1; p.use_smooth = False
def text(body, size):
    cu = bpy.data.curves.new('T', 'FONT'); cu.body = body; cu.font = font; cu.size = size; cu.extrude = 0.06
    cu.resolution_u = 2; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    o = bpy.data.objects.new('T_' + body, cu); sc.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target='MESH'); o.select_set(False)
    o.data.materials.append(WHITE); o.data.materials.append(TSIDE)
    for p in o.data.polygons: p.material_index = 0 if p.normal.z > 0.7 else 1; p.use_smooth = False
    o.location = (0, 0, 0.225 + 0.06); o.parent = btn; return o
t1 = text('SUBSCRIBE', 0.56); t2 = text('SUBSCRIBED', 0.50)
for o, vis in ((t1, (True, False)), (t2, (False, True))):
    for f, v in ((A, vis[0]), (CLICK + 1, vis[1])): o.hide_render = not v; o.keyframe_insert('hide_render', frame=f)
# low-poly arrow cursor (white, black rim), extruded polygon
P = [(0, 0), (0, -1.0), (0.24, -0.76), (0.42, -1.12), (0.56, -1.05), (0.39, -0.70), (0.72, -0.70)]
def poly(name, pts, mat, z0, dz, scale=1.0):
    bm = bmesh.new(); vs = [bm.verts.new((x * scale, y * scale, z0)) for x, y in pts]; fc = bm.faces.new(vs)
    bmesh.ops.reverse_faces(bm, faces=[fc]) if fc.normal.z < 0 else None
    ex = bmesh.ops.extrude_face_region(bm, geom=[fc]); bmesh.ops.translate(bm, vec=(0, 0, dz), verts=[v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = False
    return o
BLK, _ = emat('cur_rim', (0.02, 0.02, 0.02)); CW, _ = emat('cur_white', (0.95, 0.95, 0.95))
cur = bpy.data.objects.new('CURSOR', None); sc.collection.objects.link(cur)
c_rim = poly('CUR_RIM', [(x * 1.18 - 0.03, y * 1.12 + 0.07) for x, y in P], BLK, 0.0, 0.10, 1.0); c_rim.parent = cur
c_in = poly('CUR_IN', P, CW, 0.02, 0.10, 1.0); c_in.parent = cur
cur.scale = (0.9, 0.9, 0.9)
# pop-in of the button (overshoot), cursor slides in from bottom-right, clicks, button presses down
POP = [0.0, 0.6, 1.15, 1.05, 0.97, 1.0]
for k, s in enumerate(POP): btn.scale = (max(s, 1e-3),) * 3; btn.keyframe_insert('scale', frame=A + k)
for f, z in ((CLICK - 1, 0.0), (CLICK, -0.15), (CLICK + 2, -0.15), (CLICK + 4, 0.0)): btn.location.z = z; btn.keyframe_insert('location', frame=f)
for f, p in ((A, (3.6, -3.2, 0.9)), (A + 5, (3.6, -3.2, 0.9)), (CLICK - 1, (0.9, -0.15, 0.9)), (CLICK, (0.9, -0.15, 0.6)),
             (CLICK + 2, (0.9, -0.15, 0.6)), (CLICK + 4, (0.9, -0.15, 0.9)), (B, (1.1, -0.5, 0.9))):
    cur.location = p; cur.keyframe_insert('location', frame=f)
for fc in cur.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'
cur.hide_render = True; cur.keyframe_insert('hide_render', frame=A)
cur.hide_render = False; cur.keyframe_insert('hide_render', frame=A + 5)
for o in (c_rim, c_in):
    o.hide_render = True; o.keyframe_insert('hide_render', frame=A); o.hide_render = False; o.keyframe_insert('hide_render', frame=A + 5)
# PS1 vertex snap
for o in (btn, t1, t2, c_rim, c_in):
    for v in o.data.vertices: v.co = Vector([round(c / 0.03) * 0.03 for c in v.co])
cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
for f in range(A, B + 1):
    u = (f - A) / (B - A)
    cam.location = Vector((-1.6 + 0.5 * u, -3.4 + 0.4 * u, 11.0 - 0.6 * u)); L = cam.location
    cam.rotation_euler = Euler((math.atan2(-L.y, L.z), -math.atan2(-L.x, L.z), 0.0), 'XYZ')
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.use_denoising = False
sc.render.film_transparent = True; sc.render.filter_size = 0.01; sc.render.use_motion_blur = False
sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.render.resolution_x, sc.render.resolution_y = 270, 480; sc.render.resolution_percentage = 100
from PIL import Image
for f in range(A, B + 1):
    sc.frame_set(f); p = OUT + '/lo_%04d.png' % f; sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    a = np.array(Image.open(p).convert('RGBA')); a[..., 3] = np.where(a[..., 3] > 110, 255, 0); a[..., :3] = (a[..., :3] // 8) * 8
    Image.fromarray(a, 'RGBA').resize((540, 960), Image.NEAREST).save(OUT + '/%04d.png' % f)
print('button frames', A, B)
os._exit(0)
