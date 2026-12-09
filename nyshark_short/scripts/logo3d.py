"""SLIMEY FILMS channel logo (owner 2026-12-09, reference image: chunky yellow 3D letters, dark olive extrusion, each
letter slightly tilted) - built as LOW-POLY PS1 3D text: few curve segments, flat shading, nearest-neighbour upscale,
vertex snap. Font: Inter Display Black (SIL OFL 1.1, assets/fonts). Renders transparent RGBA frames that titles.py
lays over picture frames A..B.  usage: logo3d.py -- OUT_DIR"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Euler
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '..', 'assets', 'fonts', 'InterDisplay-Black.otf')
A, B = 250, 273                       # picture frames (after the last word, as the shark crashes down)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.frame_start, sc.frame_end = A, B; sc.render.fps = 24
font = bpy.data.fonts.load(FONT)

def emat(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*rgb, 1); e.inputs[1].default_value = 1.0
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0]); return m
FRONT = emat('logo_front', (0.80, 0.56, 0.035))       # golden yellow face
SIDE_L = emat('logo_side_l', (0.10, 0.08, 0.012))      # olive extrusion, darker on the left/under sides
SIDE_D = emat('logo_side_d', (0.17, 0.14, 0.022))

rng = np.random.default_rng(7)
letters = []
def word(text, y, size, cond=0.86):
    xs = []; objs = []
    for ch in text:
        cu = bpy.data.curves.new('L_' + ch, 'FONT'); cu.body = ch; cu.font = font; cu.size = size
        cu.extrude = 0.26 * size; cu.resolution_u = 2; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
        o = bpy.data.objects.new('L_' + ch, cu); sc.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.convert(target='MESH'); o.select_set(False)
        o.scale.x = cond
        me = o.data; me.materials.append(FRONT); me.materials.append(SIDE_L); me.materials.append(SIDE_D)
        for p in me.polygons:
            n = p.normal
            p.material_index = 0 if n.z > 0.7 else (2 if (n.x > 0.3 or n.y > 0.3) else 1)
            p.use_smooth = False
        w = (max(v.co.x for v in me.vertices) - min(v.co.x for v in me.vertices)) * cond
        objs.append((o, w))
    gap = 0.07 * size; tot = sum(w for _, w in objs) + gap * (len(objs) - 1); x = -tot / 2
    for o, w in objs:
        o.location = (x + w / 2, y, 0); x += w + gap
        o.rotation_euler = Euler((math.radians(rng.uniform(-9, 9)), math.radians(rng.uniform(-9, 9)),
                                  math.radians(rng.uniform(-5, 5))))
        letters.append(o)
word('SLIMEY', 0.62, 1.25)
word('FILMS', -0.62, 1.25)
# letters stand up facing the camera (text is in XY, extruded along Z -> face +Z toward a camera on +Z)
cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
# PS1 vertex snap on the letters (camera-space grid is overkill: a world grid of 0.02 is enough at this size)
for o in letters:
    for v in o.data.vertices: v.co = Vector([round(c / 0.02) * 0.02 for c in v.co])
# animation: letters pop in one after another (0.08 s apart) with an overshoot, then the camera keeps a slow drift
POP = [0.0, 0.55, 1.18, 1.06, 0.97, 1.0]
for i, o in enumerate(letters):
    s0 = o.scale.copy(); d = int(i * 1.2)
    for k, s in enumerate(POP):
        o.scale = s0 * max(s, 0.001); o.keyframe_insert('scale', frame=A + d + k)
    o.scale = s0 * 0.001; o.keyframe_insert('scale', frame=A)
for f in range(A, B + 1):
    u = (f - A) / (B - A)
    cam.location = Vector((-1.9 + 0.6 * u, -2.4 + 0.4 * u, 11.0 - 0.8 * u))     # low-left: shows the olive extrusion
    L = cam.location                                                       # aim at the logo centre, no roll
    cam.rotation_euler = Euler((math.atan2(-L.y + 0.05, L.z), -math.atan2(-L.x + 0.1, L.z), 0.0), 'XYZ')
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.use_denoising = False
sc.render.film_transparent = True; sc.render.filter_size = 0.01; sc.render.use_motion_blur = False
sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.render.resolution_x, sc.render.resolution_y = 270, 480; sc.render.resolution_percentage = 100
from PIL import Image
for f in range(A, B + 1):
    sc.frame_set(f); p = OUT + '/lo_%04d.png' % f; sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    im = Image.open(p).convert('RGBA'); a = np.array(im)
    a[..., 3] = np.where(a[..., 3] > 110, 255, 0)                       # hard PS1 edges (no soft alpha)
    rgb = (a[..., :3] // 8) * 8                                           # 15-bit colour like the PS1
    a[..., :3] = rgb
    Image.fromarray(a, 'RGBA').resize((540, 960), Image.NEAREST).save(OUT + '/%04d.png' % f)
print('logo frames', A, B)
os._exit(0)
