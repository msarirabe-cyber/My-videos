"""hazel_eyes_short cast:
  the red-haired, HAZEL-eyed woman = Microsoft Rocketbox Female_Adult_01 (MIT), as in one_in_a_million_short (om_cast:
    blonde -> copper red hair), but her irises recoloured to hazel (golden-brown round the pupil, green-olive outside,
    darker limbal ring) on copies of her textures in hazel_eyes_short/textures/ (the model itself is unchanged)
  the teen boy = assets/characters/teen_boy (CC BY 4.0), the one with the nose clip
Quality (Solo: "go higher quality"): both heroes get a render-only Subdivision level 1 and skin with a little
subsurface scattering, so faces and silhouettes are smooth at 1080x1920 close-ups."""
import bpy, os, sys, math
import numpy as np
from PIL import Image, ImageFilter
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'one_in_a_million_short/scripts', REPO + 'walmart_short/scripts', REPO + 'mocap']
import om_cast
OUT = REPO + 'hazel_eyes_short/textures/'
_sm = om_cast._smooth


def hazel_textures(force=False):
    os.makedirs(OUT, exist_ok=True)
    head_o, op_o = OUT + 'woman_hazel_head_color.png', OUT + 'woman_hazel_opacity_color.png'
    if os.path.exists(head_o) and os.path.exists(op_o) and not force: return head_o, op_o
    TEX = om_cast.TEX
    im = Image.open(TEX + 'f001_head_color.tga').convert('RGB'); rgb = np.asarray(im)
    hsv = np.asarray(im.convert('HSV')).astype(np.float32)
    H = hsv[..., 0] * 360 / 255; Sa = hsv[..., 1] / 255
    h, w = H.shape; yy, xx = np.mgrid[0:h, 0:w]
    hue_m = _sm(H, 24.5, 28.5) * (1 - _sm(H, 52, 60)) * _sm(Sa, 0.22, 0.32)
    face = (((xx - 1024) / 600.0) ** 2 + ((yy - 920) / 760.0) ** 2) < 1.0
    strict = _sm(H, 27.5, 30.5) * _sm(Sa, 0.30, 0.40)
    top = 1 - _sm(yy.astype(np.float32), 250, 330)
    loose = _sm(H, 22.5, 25.5) * _sm(Sa, 0.15, 0.25)
    m = np.where(face, np.maximum(strict * hue_m, top * loose), hue_m)
    # the hairline band round the top of the face oval kept pale blonde roots (they showed as a blonde patch in close-ups):
    # above the brows, any yellowish (hue > ~26 deg) pixel with a little saturation is hair
    band = (yy < 620) & ~((xx > 700) & (xx < 1350) & (yy > 440))
    m = np.where(face & band, np.maximum(m, _sm(H, 25.0, 28.0) * _sm(Sa, 0.08, 0.16)), m)
    m[(yy > 1240) & (xx < 760)] = 0
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))) / 255.0
    out = om_cast._to_red(rgb, m)
    # iris -> hazel: keep the iris streaks (luminance), colour by radius. Pupil, white and the light glints untouched.
    cx, cy, r_in, r_out = 540, 1905, 11, 38
    rr = np.hypot(xx - cx, yy - cy)
    iris = _sm(rr, r_in, r_in + 3) * (1 - _sm(rr, r_out - 3, r_out + 1))
    f = out.astype(np.float32) / 255
    lum = 0.2126 * f[..., 0] + 0.7152 * f[..., 1] + 0.0722 * f[..., 2]
    gold = np.array([0.55, 0.33, 0.11], np.float32)       # amber-brown round the pupil
    green = np.array([0.42, 0.43, 0.20], np.float32)      # olive green outside
    limb = np.array([0.16, 0.18, 0.08], np.float32)       # darker ring at the edge
    u = _sm(rr, r_in + 13, r_out - 4)[..., None]          # 0 at the pupil (gold-brown), 1 out in the thin green ring
    v = _sm(rr, r_out - 7, r_out - 1)[..., None]
    col = gold[None, None] * (1 - u) + green[None, None] * u
    col = col * (1 - v) + limb[None, None] * v
    cl = 0.2126 * col[..., 0] + 0.7152 * col[..., 1] + 0.0722 * col[..., 2]
    tgt = np.clip(col * (np.clip(lum * 0.9 + 0.03, 0, 1) / np.maximum(cl, 1e-4))[..., None] * 0.95, 0, 1)
    iris = iris * (1 - _sm(lum, 0.36, 0.50))                # the painted light glints stay white
    mm = iris[..., None]
    out = np.clip((f * (1 - mm) + tgt * mm) * 255, 0, 255).astype(np.uint8)
    Image.fromarray(out).save(head_o)
    # hair cards: the same copper red as one_in_a_million (om_cast), brows a darker auburn
    op = np.asarray(Image.open(TEX + 'f001_opacity_color.tga').convert('RGBA'))
    a = op[..., 3:4]; rgbo = op[..., :3]
    m2 = np.ones(rgbo.shape[:2], np.float32); m2[1700:, 1580:] = 0.0
    o2 = om_cast._to_red(rgbo, m2)
    br = (om_cast._to_red(rgbo, np.ones_like(m2)).astype(np.float32) * 0.65).astype(np.uint8)
    o2[1700:, 1580:] = br[1700:, 1580:]
    Image.fromarray(np.concatenate([o2, a], -1), 'RGBA').save(op_o)
    print('HAZEL textures', head_o, op_o, flush=True)
    return head_o, op_o


def skin_quality(meshes, sss=0.08, radius=(0.9, 0.35, 0.2), subdiv=True, spec=0.4, rough=0.55):
    """render-only smoothing + a touch of subsurface scattering on skin materials (not hair, eyes, clothes)"""
    for o in meshes:
        if o.type != 'MESH': continue
        if subdiv and not any(m.type == 'SUBSURF' for m in o.modifiers):
            s = o.modifiers.new('hq_subdiv', 'SUBSURF'); s.levels = 0; s.render_levels = 1
            s.quality = 3; s.uv_smooth = 'PRESERVE_BOUNDARIES'; s.boundary_smooth = 'PRESERVE_CORNERS'
        for p in o.data.polygons: p.use_smooth = True
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            nm = m.name.lower()
            if not any(k in nm for k in ('skin', 'head', 'body', 'f001')): continue
            if any(k in nm for k in ('opacity', 'hair', 'eye', 'lash', 'teeth', 'tongue', 'shirt', 'pants')): continue
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    n.inputs['Subsurface Weight'].default_value = sss
                    n.inputs['Subsurface Radius'].default_value = radius
                    n.inputs['Subsurface Scale'].default_value = 0.01
                    if not n.inputs['Roughness'].links: n.inputs['Roughness'].default_value = rough
                    n.inputs['Specular IOR Level'].default_value = spec
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE': n.interpolation = 'Cubic'


def load_woman(height=1.68, name='Hazel'):
    head_o, op_o = hazel_textures()
    rig, body = om_cast.load_woman(height=height, name=name, red=False)
    for o in body:
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image:
                    stem = os.path.basename(n.image.filepath or n.image.name).lower()
                    new = head_o if 'head_color' in stem else op_o if 'opacity_color' in stem else None
                    if new:
                        cs = n.image.colorspace_settings.name
                        n.image = bpy.data.images.load(new, check_existing=True); n.image.colorspace_settings.name = cs
    skin_quality(body)
    return rig, body


# ------------------------------------------------------------------ the teen boy (hero) and his nose clip
def load_teen(height=1.75, name='Teen'):
    """the teen boy as a hero: his own head/body textures (white teeth), a plain navy t-shirt (no print), dark jeans"""
    import chars, om_common as C
    root, arm, meshes, new = chars._import(chars.TEEN)
    chars._relink_textures(meshes, REPO + 'assets/characters/teen_boy/textures')
    for o in meshes:
        mn = o.data.materials[0].name.split('.')[0] if o.data.materials else ''
        if mn == 'outfit_top': o.data.materials[0] = chars._fabric('hero_tee', (0.07, 0.17, 0.30), 0.85)
        elif mn == 'outfit_bottom': o.data.materials[0] = chars._fabric('hero_jeans', (0.06, 0.07, 0.11), 0.8)
    chars._normalize(root, arm, meshes, height)
    chars._finish(root, arm, meshes)
    root.name = name
    sharpen_hair_alpha(meshes)
    skin_quality([o for o in meshes if o.name.startswith(('AvatarHead', 'AvatarBody'))], spec=0.25, rough=0.62)
    for o in meshes:
        for m in o.data.materials:
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'TEX_IMAGE': n.interpolation = 'Cubic'
    return root, arm, meshes


def sharpen_hair_alpha(meshes, lo=0.35, hi=0.7):
    """the hair cards' soft alpha edges showed as a grey fuzz against a bright sky: remap alpha so strands stay solid
    and only the very edge fades"""
    for o in meshes:
        for m in o.data.materials:
            if not m or not m.use_nodes or 'hair' not in m.name.lower(): continue
            nt = m.node_tree
            for n in list(nt.nodes):
                if n.type != 'BSDF_PRINCIPLED' or not n.inputs['Alpha'].links: continue
                lk = n.inputs['Alpha'].links[0]; src = lk.from_socket
                mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = lo
                mr.inputs['From Max'].default_value = hi; mr.clamp = True
                nt.links.remove(lk); nt.links.new(src, mr.inputs['Value']); nt.links.new(mr.outputs['Result'], n.inputs['Alpha'])
                print('HAIR alpha sharpened', m.name, flush=True)


def _head_pts(head, dg=None):
    dg = dg or bpy.context.evaluated_depsgraph_get(); ev = head.evaluated_get(dg); me = ev.to_mesh()
    P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
    Mw = np.array(ev.matrix_world); P = P @ Mw[:3, :3].T + Mw[:3, 3]; ev.to_mesh_clear(); return P


def nose_clip(arm, meshes):
    """a swimmer's nose clip: two soft dark rubber pads pressed on the sides of his nose wings (touching the skin,
    0.3-0.8 mm), joined by a thin blue plastic band that arches round the front of the nose 3+ mm clear of the skin.
    Built in his REST pose (call before any mocap; he faces -Y, upright) from the head mesh with a BVH, then parented
    to the head bone, so it moves with his head."""
    from mathutils import Vector, Matrix
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; bpy.context.view_layer.update()
    head = [o for o in meshes if o.name.startswith('AvatarHead')][0]
    eyes = [o for o in meshes if 'Eyeball' in o.name]
    P = _head_pts(head)
    ec = sum((Vector(np.array(_head_pts(e)).mean(0)) for e in eyes), Vector()) / len(eyes)
    xc, ez = ec.x, ec.z
    reg = (np.abs(P[:, 0] - xc) < 0.008) & (P[:, 2] < ez - 0.02) & (P[:, 2] > ez - 0.075)
    i = np.argmin(np.where(reg, P[:, 1], 9.0)); tip = P[i]
    za = tip[2] - 0.002                                   # mid-height of the nose wings, above the nostril openings
    slab = np.abs(P[:, 2] - za) < 0.004
    def front_y(x):                       # frontmost skin (min y) at this x in the slab
        b = slab & (np.abs(P[:, 0] - x) < 0.0012)
        return P[b, 1].min() if b.any() else 9.0
    wing = {}
    for sgn in (-1, 1):
        x = 0.0
        while x < 0.03 and front_y(xc + sgn * x) < tip[1] + 0.017: x += 0.0005
        wing[sgn] = x
    print('NOSE tip', [round(float(v), 4) for v in tip], 'eyes centre', [round(v, 4) for v in ec], 'wing half widths', wing, flush=True)
    dg = bpy.context.evaluated_depsgraph_get(); ev = head.evaluated_get(dg)
    bvh = BVHTree.FromObject(ev, dg)
    Mi = head.matrix_world.inverted(); Mw = head.matrix_world
    def surf(p):                         # nearest skin point and distance (world)
        loc, nrm, idx, d = bvh.find_nearest(Mi @ p); return Mw @ loc, d
    rub = bpy.data.materials.new('clip_rubber'); rub.use_nodes = True; b = rub.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.045, 0.05, 0.055, 1); b.inputs['Roughness'].default_value = 0.55
    pl = bpy.data.materials.new('clip_plastic'); pl.use_nodes = True; b = pl.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.02, 0.22, 0.75, 1); b.inputs['Roughness'].default_value = 0.25
    b.inputs['Coat Weight'].default_value = 0.4
    parts = []; pad_c = {}
    yp = tip[1] + 0.012                                   # pads ~1.1 cm back from the tip, on the nose wings
    for sgn in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0)
        o = bpy.context.object; o.name = f'clip_pad_{"L" if sgn > 0 else "R"}'
        o.scale = (0.0028, 0.0085, 0.0068); bpy.ops.object.transform_apply(scale=True)
        o.data.materials.append(rub)
        for p_ in o.data.polygons: p_.use_smooth = True
        # start well outside the wing and move in until the pad's inner face is 0.5 mm from the skin
        x = wing[sgn] + 0.010
        for _ in range(400):
            c = Vector((xc + sgn * x, yp, za))
            inner = c - Vector((sgn * 0.0028, 0, 0))
            q, d = surf(inner)
            if d < 0.0005 or (q - inner).x * sgn > 0: break      # touching, or the skin is already past the face
            x -= 0.0001
        o.location = c; pad_c[sgn] = c; parts.append(o)
        print('NOSE pad', sgn, 'x', round(x, 4), 'skin gap mm', round(d * 1000, 2), flush=True)
    # band: pad to pad round the front of the nose, kept >= 3 mm off the skin
    cu = bpy.data.curves.new('clip_band', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0015; cu.bevel_resolution = 4
    sp = cu.splines.new('BEZIER'); n = 11; sp.bezier_points.add(n - 1)
    band = bpy.data.objects.new('clip_band', cu); sc.collection.objects.link(band); cu.materials.append(pl)
    # the band: up from each pad and OVER the front of the nose (like a real swimmer's clip), 2.5 mm off the skin.
    # Each point: its (x, z) on an arch from pad to pad, its depth found by a ray from in front onto the nose surface.
    zt = tip[2] + 0.017                                    # height where the band crosses the nose ridge
    pts = []
    for k in range(n):
        a_ = math.pi * k / (n - 1)
        xa = pad_c[-1].x * (1 + math.cos(a_)) / 2 + pad_c[1].x * (1 - math.cos(a_)) / 2
        za_ = za + 0.003 + (zt - za - 0.003) * math.sin(a_) ** 0.7
        o_l = Mi @ Vector((xa, tip[1] - 0.05, za_)); d_l = (Mi.to_3x3() @ Vector((0, 1, 0))).normalized()
        hit, nrm_, idx_, dist_ = bvh.ray_cast(o_l, d_l, 0.2)
        ys = (Mw @ hit).y - 0.0025 if hit is not None else yp
        p = Vector((xa, min(ys, yp - 0.0015) if 0 < k < n - 1 else yp - 0.001, za_))
        for _ in range(60):                                       # make sure it is 2.5 mm clear everywhere
            q, d = surf(p)
            if d >= 0.0025: break
            p = p + (p - q).normalized() * 0.0003
        pts.append(p)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    root = bpy.data.objects.new('nose_clip', None); sc.collection.objects.link(root)
    for o in parts + [band]:
        o.parent = root
    hb = arm.pose.bones['mixamorig:Head']
    root.parent = arm; root.parent_type = 'BONE'; root.parent_bone = 'mixamorig:Head'
    bpy.context.view_layer.update()
    root.matrix_world = Matrix.Identity(4)                 # keep the clip where it was built, now carried by the head
    bpy.context.view_layer.update()
    dmin = min(surf(p)[1] for p in pts)
    print('NOSE band min skin gap', round(dmin * 1000, 1), 'mm  (pads at z', round(za, 3), 'band top z', round(zt, 3), ')', flush=True)
    return root
