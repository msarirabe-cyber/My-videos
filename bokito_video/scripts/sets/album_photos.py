"""Bokito video - the 6 album photos: the same gorilla growing from baby to huge silverback in a zoo enclosure,
each photo with a red subscribe button (Solo's ask; red rounded slab, white SUBSCRIBE letters, no real YouTube logo)
standing on the grass beside him and growing with him.
Set = the gorilla_burp_short enclosure (bz_set.build_set: grass, concrete wall, jungle trees, Poly Haven rocks/plants).
Gorilla = bk_cast.gorilla(scale) (repo model, CC BY).
usage: python album_photos.py -- <out_dir> [res_x res_y samples] [only_index]
writes <out_dir>/photo_<n>.png (n = 1..6)."""
import bpy, sys, os, math
from mathutils import Vector, Matrix
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'gorilla_burp_short/scripts', REPO + 'bokito_video/scripts']
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = args[0] if args else '/mnt/project-files/bokito_video/album_photos'
RX, RY, SPP = (int(args[1]), int(args[2]), int(args[3])) if len(args) >= 4 else (1500, 1000, 48)
ONLY = [int(a) for a in args[4].split(',')] if len(args) >= 5 else None
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
import bz_set, bk_cast
S = bz_set.build_set(dense_grass=True)
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.cycles.samples = SPP
sc.view_settings.look = 'AgX - Medium High Contrast'

FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
RED = (0.80, 0.006, 0.006)


def mat(name, col, rough=0.4, spec=0.5, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.15
    return m


M_RED = mat('sub_red', RED, 0.32, coat=0.4)
M_WHITE = mat('sub_white', (0.92, 0.92, 0.92), 0.35)
M_STAND = mat('sub_stand', (0.06, 0.06, 0.065), 0.45)
M_STAND.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.8


def rounded_slab(name, W, H, D, r):
    """rounded rectangle (corner radius r) extruded D, bevelled edges; centred, front face at y=-D/2, upright in XZ."""
    import bmesh
    bm = bmesh.new(); pts = []
    for cx, cz, a0 in ((W / 2 - r, H / 2 - r, 0), (-W / 2 + r, H / 2 - r, 90), (-W / 2 + r, -H / 2 + r, 180), (W / 2 - r, -H / 2 + r, 270)):
        for i in range(9):
            a = math.radians(a0 + i * 90 / 8); pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    vs = [bm.verts.new((x, -D / 2, z)) for x, z in pts]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]: v.co.y += D
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    bv = o.modifiers.new('bev', 'BEVEL'); bv.width = min(D * 0.3, 0.012); bv.segments = 3; bv.limit_method = 'ANGLE'
    for p in me.polygons: p.use_smooth = True
    o.data.materials.append(M_RED)
    return o


def subscribe_button(s):
    """button for gorilla scale s; returns the root empty. Stands on the ground on a small black easel stand:
    the slab's bottom edge rests on two rubber feet, leaning back 9 deg, a strut behind holds it."""
    W, H, D = 1.05 * s, 0.32 * s, 0.07 * s
    root = bpy.data.objects.new('subscribe_root', None); sc.collection.objects.link(root)
    lean = math.radians(9)
    slab = rounded_slab('subscribe_button', W, H, D, H * 0.32)
    # letters: extruded text sitting ON the front face (front face = -Y)
    cu = bpy.data.curves.new('subscribe_txt', 'FONT'); cu.body = 'SUBSCRIBE'
    cu.font = bpy.data.fonts.load(FONT); cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.size = H * 0.42; cu.extrude = D * 0.04; cu.space_character = 1.04
    tx = bpy.data.objects.new('subscribe_txt', cu); sc.collection.objects.link(tx)
    tx.rotation_euler = (math.radians(90), 0, 0)
    tx.location = (0, -D / 2 - cu.extrude, -H * 0.02)
    tx.data.materials.append(M_WHITE)
    # fit text width to 78% of the slab
    bpy.context.view_layer.update()
    tw = tx.dimensions.x
    if tw > 0: cu.size *= (W * 0.78) / tw
    # stand: two feet under the bottom edge + a strut from the back to the ground
    feet = []
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=D * 0.45, depth=D * 0.5, vertices=24)
        ft = bpy.context.active_object; ft.name = 'subscribe_foot'
        ft.rotation_euler = (0, 0, 0); ft.location = (sx * W * 0.3, 0, -H / 2 - D * 0.25)
        ft.data.materials.append(M_STAND); feet.append(ft)
    for o in [slab, tx] + feet: o.parent = root
    # slab assembly leans back (top toward +Y); bottom of feet at z=0
    piv = bpy.data.objects.new('subscribe_lean', None); sc.collection.objects.link(piv); piv.parent = root
    for o in [slab, tx] + feet: o.parent = piv
    piv.location = (0, 0, H / 2 + D * 0.5)
    piv.rotation_euler = (-lean, 0, 0)
    # strut: from the slab's back (2/3 up) down to the ground behind
    top = Vector((0, D / 2, H * 0.15)); rl = Matrix.Rotation(-lean, 4, 'X')
    a = Vector((0, 0, H / 2 + D * 0.5)) + rl @ top
    b = Vector((0, a.y + H * 0.75, 0.0))
    mid = (a + b) / 2; L = (a - b).length
    bpy.ops.mesh.primitive_cylinder_add(radius=D * 0.12, depth=L, vertices=16)
    st = bpy.context.active_object; st.name = 'subscribe_strut'
    st.location = mid; st.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler()
    st.data.materials.append(M_STAND); st.parent = root
    return root


G = bk_cast.gorilla(1.0)
arm = G['arm']; base_scale = arm.scale.copy(); base_rot = arm.rotation_euler.copy()
for im in bpy.data.images:
    if im.name.startswith('Image_0'): im.colorspace_settings.name = 'sRGB'

cam = bpy.data.objects.new('photo_cam', bpy.data.cameras.new('photo_cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 45
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 5.6

# (gorilla scale, spot x, y, heading deg (0 = faces -Y; 180 = faces the camera at +Y), cam side offset, cam height, button side)
PHOTOS = [
    (0.35, -1.2, 3.4, 165, 0.35, 0.75, -1),
    (0.45, -1.6, 3.0, 200, -0.4, 0.95, 1),
    (0.60, -1.1, 2.8, 170, 0.5, 1.15, -1),
    (0.75, -1.8, 2.6, 195, -0.5, 1.30, 1),
    (0.90, -1.3, 2.4, 175, 0.4, 1.45, -1),
    (1.10, -1.6, 2.0, 185, -0.3, 1.60, 1),
]
for n, (s, x, y, hd, cs, ch, bside) in enumerate(PHOTOS, 1):
    if ONLY and n not in ONLY: continue
    arm.scale = base_scale * s
    arm.location = (x, y, bz_set.h(x, y)); arm.rotation_euler = (base_rot.x, base_rot.y, base_rot.z + math.radians(hd))
    btn = subscribe_button(s)
    # button beside the gorilla (photo-right = -X when looking -Y), angled a little toward the camera
    bx, by = x + bside * (-1.05 * s) - bside * 0.1, y + 0.25 * s
    btn.location = (bx, by, bz_set.h(bx, by) - 0.004)
    btn.rotation_euler = (0, 0, math.radians(180 + bside * 12))
    bpy.context.view_layer.update()
    # gorilla height at this scale ~1.85*s; frame gorilla + button
    tgt = Vector((x - bside * 0.45 * s, y, 0.55 * 1.85 * s))
    dist = 2.4 + 3.0 * s
    cam.location = (tgt.x + cs, y + dist, ch)
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.dof.focus_distance = (tgt - cam.location).length
    sc.render.filepath = f'{OUT}/photo_{n}.png'
    bpy.ops.render.render(write_still=True)
    print('WROTE', sc.render.filepath, flush=True)
    for o in list(bpy.data.objects):
        if o.name.startswith('subscribe'): bpy.data.objects.remove(o, do_unlink=True)
sys.stdout.flush(); os._exit(0)
