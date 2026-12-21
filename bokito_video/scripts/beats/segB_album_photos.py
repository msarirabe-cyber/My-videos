"""Bokito video - the 6 album photos, v2 (Solo, Dec 20: "different scenes"): six different moments of Bokito growing up,
each in its own place, with its own pose and camera, and the red subscribe button (Solo's ask) growing with him.
  1 baby (0.42) squatting in the straw nest - Berlin indoor gorilla house
  2 small one (0.52) by the log climbing frame - Berlin
  3 young one (0.64) crouched behind the Berlin viewing glass, seen from the visitors' corridor
  4 juvenile (0.78) knuckle-walking across the Rotterdam island lawn
  5 big young male (0.92) squatting by a mossy boulder - Rotterdam
  6 full silverback (1.10) standing on the Rotterdam island, low camera
usage: python segB_album_photos.py -- <berlin|rotterdam|all> [res_x res_y spp] [only]   -> album_photos/photo_<n>.png
Old photos (all the same zoo spot) are kept in album_photos/v1_same_spot/."""
import bpy, sys, os, math, shutil
import numpy as np
from mathutils import Vector, Matrix
REPO = '/home/user/My-videos/'
SCR = REPO + 'bokito_video/scripts/'
sys.path[:0] = [SCR, SCR + 'sets', REPO + 'gorilla_burp_short/scripts', REPO + 'mocap']
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
WHICH = args[0] if args else 'all'
RX, RY, SPP = (int(args[1]), int(args[2]), int(args[3])) if len(args) >= 4 else (1500, 1000, 48)
ONLY = [int(a) for a in args[4].split(',')] if len(args) >= 5 else None
OUT = os.environ.get('PHOTO_OUT', '/mnt/project-files/bokito_video/album_photos')
os.makedirs(OUT, exist_ok=True)
old = OUT + '/v1_same_spot'
if not os.path.exists(old):
    os.makedirs(old)
    for n in range(1, 7):
        for k in ('photo', 'print'):
            p = f'{OUT}/{k}_{n}.png'
            if os.path.exists(p): shutil.copy(p, old)

FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
RED = (0.80, 0.006, 0.006)


def mat(name, col, rough=0.4, coat=0.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.15
    b.inputs['Metallic'].default_value = metal
    return m


def rounded_slab(name, W, H, D, r, m_red):
    import bmesh
    sc = bpy.context.scene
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
    o.data.materials.append(m_red)
    return o


def subscribe_button(s, M):
    """the same button as album_photos.py v1: red rounded slab with white SUBSCRIBE letters on a small black easel
    stand, feet on the ground (z = 0 of the returned root), front facing -Y, leaning back 9 deg"""
    sc = bpy.context.scene
    W, H, D = 1.05 * s, 0.32 * s, 0.07 * s
    root = bpy.data.objects.new('subscribe_root', None); sc.collection.objects.link(root)
    lean = math.radians(9)
    slab = rounded_slab('subscribe_button', W, H, D, H * 0.32, M['red'])
    cu = bpy.data.curves.new('subscribe_txt', 'FONT'); cu.body = 'SUBSCRIBE'
    cu.font = bpy.data.fonts.load(FONT, check_existing=True); cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.size = H * 0.42; cu.extrude = D * 0.04; cu.space_character = 1.04
    tx = bpy.data.objects.new('subscribe_txt', cu); sc.collection.objects.link(tx)
    tx.rotation_euler = (math.radians(90), 0, 0); tx.location = (0, -D / 2 - cu.extrude, -H * 0.02)
    tx.data.materials.append(M['white'])
    bpy.context.view_layer.update()
    if tx.dimensions.x > 0: cu.size *= (W * 0.78) / tx.dimensions.x
    feet = []
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=D * 0.45, depth=D * 0.5, vertices=24)
        ft = bpy.context.active_object; ft.name = 'subscribe_foot'
        ft.location = (sx * W * 0.3, 0, -H / 2 - D * 0.25); ft.data.materials.append(M['stand']); feet.append(ft)
    piv = bpy.data.objects.new('subscribe_lean', None); sc.collection.objects.link(piv); piv.parent = root
    for o in [slab, tx] + feet: o.parent = piv
    piv.location = (0, 0, H / 2 + D * 0.5); piv.rotation_euler = (-lean, 0, 0)
    top = Vector((0, D / 2, H * 0.15)); rl = Matrix.Rotation(-lean, 4, 'X')
    a = Vector((0, 0, H / 2 + D * 0.5)) + rl @ top
    b = Vector((0, a.y + H * 0.75, 0.0))
    bpy.ops.mesh.primitive_cylinder_add(radius=D * 0.12, depth=(a - b).length, vertices=16)
    st = bpy.context.active_object; st.name = 'subscribe_strut'
    st.location = (a + b) / 2; st.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler()
    st.data.materials.append(M['stand']); st.parent = root
    return root


def ground_z(x, y, z_from=None, skip=()):
    z_from = ZFROM[0] if z_from is None else z_from
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    o = Vector((x, y, z_from))
    for _ in range(6):
        hit, loc, nrm, idx, ob, mx = sc.ray_cast(dg, o, Vector((0, 0, -1)))
        if not hit: return 0.0
        if ob in skip or ob.name.startswith(('subscribe', 'Bokito')) or 'glass' in ob.name.lower() or 'straw_inst' in ob.name:
            o = loc - Vector((0, 0, 0.001)); continue
        return loc.z
    return loc.z


def heading_to(frm, to):
    d = Vector(to) - Vector(frm)
    return math.degrees(math.atan2(d.x, -d.y))


def clear_photo_objs():
    for o in list(bpy.data.objects):
        if o.name.startswith('subscribe'): bpy.data.objects.remove(o, do_unlink=True)


ZFROM = [6.0]
RIG = []


def clear_view(cam_loc, G, btn):
    """hide small dressing (plants, stray rocks) that stands between the photographer and the gorilla / button"""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); hidden = []
    import mocap
    pts = list(mocap._eval_points([G['ms'][0]], dg, step=40)) + [btn.matrix_world.translation + Vector((0, 0, 0.1))]
    for p in pts:
        o = Vector(cam_loc)
        for _ in range(4):
            d = Vector(p) - o; L = d.length
            hit, loc, n, i, ob, mx = sc.ray_cast(dg, o, d.normalized(), distance=max(0.0, L - 0.08))
            if not hit: break
            if ob.name.startswith(('Bokito', 'subscribe')) or 'glass' in ob.name.lower() or max(ob.dimensions) > 7.0 or ob in hidden: o = loc + d.normalized() * 0.01; continue
            ob.hide_render = True; hidden.append(ob); o = loc + d.normalized() * 0.01
    # also small dressing right in front of the lens (a leaf hanging into the frame)
    cm = bpy.context.scene.camera.matrix_world; fwd = -(cm.to_3x3() @ Vector((0, 0, 1)))
    for ob in bpy.context.scene.objects:
        if ob.type not in ('MESH', 'EMPTY') or ob in hidden or ob.name.startswith(('Bokito', 'subscribe', 'photo_cam')): continue
        if ob.type != 'MESH' or 'glass' in ob.name.lower() or max(ob.dimensions) > 1.6 or not ob.visible_get(): continue
        bc = ob.matrix_world @ (sum((Vector(b) for b in ob.bound_box), Vector()) / 8)
        d = bc - Vector(cam_loc)
        if d.length < 2.2 and d.normalized().dot(fwd) > 0.55: ob.hide_render = True; hidden.append(ob)
    print('photo: hid', [o.name for o in hidden], flush=True)
    return hidden


def shoot(n, G, spot, clip, s, cam_loc, look_h, btn_side, lens, clip_t=(1.0, 3.0), frame=40, cam=None, M=None, fstop=4.0,
          btn_off=None, extra_skip=()):
    """pose the gorilla at spot (x, y) facing the camera, the button beside him, render photo n"""
    import bk_gorilla, mocap
    sc = bpy.context.scene
    arm = G['arm']
    arm.scale = G['base_scale'] * s
    x, y = spot
    fz = ground_z(x, y, skip=extra_skip)
    hd = heading_to((x, y, 0), cam_loc)
    seq = mocap.Sequence(); seq.add(clip, clip_t[0], clip_t[1], blend=0.3)
    arm.location = (x, y, fz)
    bpy.context.view_layer.update()
    res = bk_gorilla.animate(G, seq, at=(x, y), heading=hd, floor=fz)
    sc.frame_set(frame)
    # button beside him, on the ground, turned to the camera
    side = Vector(cam_loc) - Vector((x, y, fz)); side.z = 0; side.normalize()
    lat = side.cross(Vector((0, 0, 1)))
    bo = btn_off if btn_off is not None else (0.95 * s + 0.35, 0.25)
    bp = Vector((x, y, 0)) + lat * btn_side * bo[0] + side * bo[1]
    btn = subscribe_button(s, M)
    btn.location = (bp.x, bp.y, ground_z(bp.x, bp.y, skip=extra_skip) - 0.004)
    btn.rotation_euler = (0, 0, math.radians(heading_to((bp.x, bp.y, 0), cam_loc)))
    bpy.context.view_layer.update()
    tgt = Vector((x, y, fz)) + (bp - Vector((x, y, 0))) * 0.3 + Vector((0, 0, look_h * s))
    tgt.z = fz + look_h * s
    cam.location = cam_loc; cam.data.lens = lens
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (Vector((x, y, fz + 0.6 * s)) - cam.location).length
    hid = clear_view(cam.location, G, btn)
    import bk_gorilla
    if not RIG: RIG.extend(bk_gorilla.light_rig(G, cam, 'segB_photo_bokito'))     # Solo Dec 21: he must read as a gorilla
    sc.render.filepath = f'{OUT}/photo_{n}.png'
    bpy.ops.render.render(write_still=True)
    print('WROTE', sc.render.filepath, flush=True)
    for o in hid: o.hide_render = False
    clear_photo_objs()


def setup(look):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = RX, RY
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
    look(sc)
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.use_motion_blur = False; sc.render.fps = 30
    cam = bpy.data.objects.new('photo_cam', bpy.data.cameras.new('photo_cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_start = 0.05
    M = dict(red=mat('sub_red', RED, 0.32, coat=0.4), white=mat('sub_white', (0.92, 0.92, 0.92), 0.35),
             stand=mat('sub_stand', (0.06, 0.06, 0.065), 0.45, metal=0.8))
    import bk_cast
    G = bk_cast.gorilla(1.0); sc.render.fps = 30
    G['base_scale'] = G['arm'].scale.copy()
    for im in bpy.data.images:
        if im.name.startswith('Image_0'): im.colorspace_settings.name = 'sRGB'
    return cam, M, G


def berlin():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import zoo_berlin as ZB
    Z = ZB.build((0, 0, 0)); cam, M, G = setup(ZB.look); ZFROM[0] = 1.0
    nest = Z['nest']
    if not ONLY or 1 in ONLY:      # baby in the straw nest, low camera kneeling in the straw
        shoot(1, G, (nest.x - 0.1, nest.y + 0.1), 'ape_squat', 0.42, (nest.x + 0.75, nest.y - 1.85, 0.52), 0.45, -1, 40,
              clip_t=(2.0, 4.0), cam=cam, M=M, btn_off=(0.72, 0.1))
    if not ONLY or 2 in ONLY:      # small one by the log climbing frame (logs behind him)
        shoot(2, G, (-3.1, 4.2), 'ape_hunch', 0.52, (-1.6, 1.35, 1.05), 0.55, 1, 38, clip_t=(1.0, 3.0), cam=cam, M=M)
    if not ONLY or 3 in ONLY:      # young one crouched right behind the viewing glass, seen from the visitors' corridor
        gc = Z['glass_center']
        shoot(3, G, (gc.x + 0.6, gc.y + 1.0), 'ape_squat', 0.64, (gc.x - 0.45, gc.y - 1.35, 1.5), 0.45, 1, 32,
              clip_t=(1.0, 3.0), cam=cam, M=M, btn_off=(0.9, 0.2))


def rotterdam():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import zoo_rotterdam as ZR
    Z = ZR.build((0, 0, 0)); cam, M, G = setup(ZR.look)
    def cz(x, y, up): return (x, y, ground_z(x, y) + up)
    if not ONLY or 4 in ONLY:      # juvenile knuckle-walking across the lawn, trees behind
        shoot(4, G, (-3.5, 1.5), 'ape_hunch', 0.78, cz(-0.9, -1.6, 0.85), 0.5, 1, 40, clip_t=(1.0, 3.0), frame=30, cam=cam, M=M)
    if not ONLY or 5 in ONLY:      # big young male squatting by the mossy boulder
        shoot(5, G, (-4.9, -1.2), 'ape_squat', 0.92, cz(-2.3, 0.6, 1.0), 0.45, -1, 36, clip_t=(2.0, 4.0), cam=cam, M=M,
              btn_off=(1.25, 0.3))
    if not ONLY or 6 in ONLY:      # full silverback standing on the island, low camera
        shoot(6, G, (2.0, -2.0), 'ape_crouch', 1.10, cz(3.4, -6.6, 0.55), 0.55, -1, 32, clip_t=(1.0, 3.0), cam=cam, M=M,
              btn_off=(1.55, 0.35))


def tv_video(out=None, n=48, t0=15):
    """the home video she watches on her TV in B2 (Solo/TAKES: a moving video, not a photo): baby Bokito (0.42)
    knuckle-walking across the straw in the Berlin enclosure, filmed like a camcorder through the glass (slow pan)"""
    out = out or '/mnt/project-files/bokito_video/seg_b/tv_video'
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import zoo_berlin as ZB, bk_gorilla, mocap
    Z = ZB.build((0, 0, 0)); cam, M, G = setup(ZB.look); ZFROM[0] = 1.0
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = 640, 480; sc.cycles.samples = 16
    arm = G['arm']; arm.scale = G['base_scale'] * 0.42
    nest = Z['nest']; x, y = nest.x - 0.9, nest.y - 0.4
    gc = Z['glass_center']
    camp = Vector((gc.x - 0.6, gc.y - 0.5, 1.25))
    seq = mocap.Sequence(); seq.add('ape_hunch', 3.6, 6.0, blend=0.3)      # sits hunched, shifts, scratches his head (moving)
    arm.location = (x, y, ground_z(x, y)); bpy.context.view_layer.update()
    bk_gorilla.animate(G, seq, at=(x, y), heading=heading_to((x, y, 0), camp), floor=ground_z(x, y))
    cam.data.lens = 38; cam.data.dof.use_dof = False
    bk_gorilla.light_rig(G, cam, 'segB_tv_bokito')
    for k in range(n):
        f = 1 + k; sc.frame_set(t0 + k)
        hb = arm.matrix_world @ arm.pose.bones['mixamorig:Spine2'].head
        cam.location = camp + Vector((0.004 * k, 0, 0))
        cam.rotation_euler = (hb + Vector((0, 0, 0.05)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'{out}/{f:04d}.png'
        if not os.path.exists(sc.render.filepath): bpy.ops.render.render(write_still=True)
    print('TV video frames', n, out, flush=True)


if WHICH == 'tv': tv_video()
if WHICH in ('berlin', 'all'): berlin()
if WHICH in ('rotterdam', 'all'): rotterdam()
if WHICH in ('prints', 'all'):
    import album; album.make_prints(OUT)
sys.stdout.flush(); os._exit(0)
