"""hazel_eyes_short - the main man (Solo, Dec 20: the hazel-eyed redhead is now a man, shirtless the whole video, with
three nipples). He is Jake (CC BY 4.0, "Free Cartoon Game Man Character (Rigged)" by Canino3d), changed on copies of his
textures in hazel_eyes_short/textures/ (the model files are unchanged):
  - hair, beard stubble and brows recoloured to a natural copper red
  - irises repainted hazel (amber-brown round the pupil, olive-green outside, dark limbal ring)
  - shirt off; a normal pair of nipples painted on his chest (his own texture has none) and a small third one on the
    milk line under his left nipple (the usual place for a supernumerary nipple), with a light bump so they read in light
  - his hand and finger bones renamed to the Mixamo names the phone code uses (mocap maps both), plus a small
    non-deforming tip bone on each finger (the phone grip and the tap IK need three joints)"""
import bpy, os, sys, math
import numpy as np
from PIL import Image, ImageFilter
from mathutils import Vector, Matrix
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'assets/characters/cc_cast', REPO + 'mocap', REPO + 'one_in_a_million_short/scripts', REPO + 'blue_eyes_short/scripts']
SRC = REPO + 'assets/characters/cc_cast/jake/textures/'
OUT = REPO + 'hazel_eyes_short/textures/'
CC = 'CC_Base_'
COPPER = np.array([0.50, 0.19, 0.08], np.float32)


def _sm(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def _lum(f): return 0.2126 * f[..., 0] + 0.7152 * f[..., 1] + 0.0722 * f[..., 2]


def _copper(f, m, gain=1.0):
    """recolour to copper at the same luminance (the strand detail stays), mask m (0..1)"""
    bl = _lum(COPPER)
    tgt = np.clip(COPPER[None, None] * (np.clip(_lum(f) * gain, 0, 1) / bl)[..., None], 0, 1)
    return f * (1 - m[..., None]) + tgt * m[..., None]


def textures(force=False):
    os.makedirs(OUT, exist_ok=True)
    names = dict(hair=OUT + 'man_hair_diffuse.png', scalp=OUT + 'man_scalp_diffuse.png', head=OUT + 'man_head_diffuse.png',
                 eyeL=OUT + 'man_eye_L.png', eyeR=OUT + 'man_eye_R.png')
    if all(os.path.exists(p) for p in names.values()) and not force: return names
    for k, src in (('hair', 'Classic_Taper_Diffuse.jpeg'), ('scalp', 'Classic_Taper_Scalp_Diffuse.jpeg')):
        f = np.asarray(Image.open(SRC + src).convert('RGB')).astype(np.float32) / 255
        out = _copper(f, np.ones(f.shape[:2], np.float32), gain=1.05)
        Image.fromarray((out * 255).astype(np.uint8)).save(names[k])
    # head: stubble, beard and brows are the brown, darker-than-skin pixels; mouth/teeth patches at the bottom kept
    f = np.asarray(Image.open(SRC + 'Std_Skin_Head_Diffuse.jpeg').convert('RGB')).astype(np.float32) / 255
    h, w = f.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]
    skin = np.array([0.93, 0.60, 0.48], np.float32)
    d = np.sqrt(((f - skin[None, None]) ** 2).sum(-1))
    m = _sm(d, 0.16, 0.30) * (1 - _sm(f[..., 0] - f[..., 2], 0.42, 0.55))     # not the saturated red mouth patches
    m[yy > int(0.80 * h)] = 0
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))) / 255.0
    out = _copper(f, m, gain=0.95)
    Image.fromarray((out * 255).astype(np.uint8)).save(names['head'])
    # eyes: the iris ring is the blue-grey band round the dark pupil in the middle of the texture
    for side in ('L', 'R'):
        im = np.asarray(Image.open(SRC + f'Std_Eye_{side}_Diffuse.png').convert('RGB')).astype(np.float32) / 255
        h, w = im.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]; cx, cy = w / 2, h / 2
        rr = np.hypot(xx - cx, yy - cy)
        lum = _lum(im)
        # measure: pupil = dark core, iris = up to where it turns into the pale white
        prof = [lum[(rr >= r) & (rr < r + 1)].mean() for r in range(0, int(w * 0.25))]
        rp = next(r for r, v in enumerate(prof) if v > 0.18)
        ri = next(r for r, v in enumerate(prof) if r > rp and v > 0.70)
        ang = np.arctan2(yy - cy, xx - cx)
        rnd = np.random.RandomState(5 if side == 'L' else 6)
        streak = np.zeros_like(rr)
        for k in range(18):
            fr = rnd.randint(30, 90); ph = rnd.uniform(0, 6.28); streak += np.cos(ang * fr + ph) * rnd.uniform(0.3, 1.0)
        streak = 0.5 + 0.5 * streak / 9.0
        # the source pupil is wide (0.65 of the iris) and grey: paint a smaller, black pupil (0.42) and fill the rest
        rp0 = rp; rp = int(round(0.42 * ri))
        u = _sm(rr, rp + 0.10 * (ri - rp), rp + 0.60 * (ri - rp))
        gold = np.array([0.42, 0.20, 0.05]); green = np.array([0.24, 0.30, 0.09]); limb = np.array([0.04, 0.05, 0.02])
        col = gold[None, None] * (1 - u[..., None]) + green[None, None] * u[..., None]
        v = _sm(rr, ri - 0.14 * (ri - rp), ri)[..., None]
        col = col * (1 - v) + limb[None, None] * v
        col = col * (0.75 + 0.5 * streak[..., None])
        mask = (_sm(rr, rp - 1, rp + 2) * (1 - _sm(rr, ri, ri + 2)))[..., None]
        out = np.clip(im * (1 - mask) + col * mask, 0, 1)
        pup = (1 - _sm(rr, rp - 1.5, rp + 1.5))[..., None]
        out = out * (1 - pup) + 0.012 * pup
        Image.fromarray((out * 255).astype(np.uint8)).save(names['eye' + side])
        print('EYE', side, 'pupil r', rp, 'iris r', ri, flush=True)
    print('MAN textures', names, flush=True)
    return names


def _set_tex(mat, new_path, match):
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and match in os.path.basename(n.image.filepath):
            cs = n.image.colorspace_settings.name
            n.image = bpy.data.images.load(new_path, check_existing=True); n.image.colorspace_settings.name = cs
            n.interpolation = 'Cubic'


# ------------------------------------------------------------------ nipples (painted on a copy of his body texture)
NIPPLES = [(+0.098, 1.302, 1.0, 1.0), (-0.098, 1.302, 1.0, 1.0), (+0.080, 1.222, 0.62, 0.80)]   # (x, z, size, shade)
# rest pose, H 1.78, facing -Y. x + is his left. The third one: ~8 cm under his left nipple and 1.8 cm toward the
# middle; v2 (Solo picked it, Dec 20): about 60 % of the size (was 40 %) and darker (colours x0.80, fuller areola).


def _uv_at(body, p, dg):
    """the UV under world point p on the body, by a ray from in front (the body faces -Y)"""
    from mathutils.bvhtree import BVHTree
    ev = body.evaluated_get(dg); me = ev.to_mesh()
    bvh = BVHTree.FromObject(ev, dg)
    Mi = body.matrix_world.inverted()
    o = Mi @ Vector((p.x, p.y - 1.0, p.z)); d = (Mi.to_3x3() @ Vector((0, 1, 0))).normalized()
    hit, nrm, idx, dist = bvh.ray_cast(o, d, 1e5)          # local units may be cm
    if hit is None: ev.to_mesh_clear(); return None, None, None
    me.calc_loop_triangles()
    uvl = me.uv_layers.active.data
    poly = me.polygons[idx]
    # barycentric over the polygon's triangles
    from mathutils.geometry import intersect_point_tri, barycentric_transform
    best = None
    for tri in me.loop_triangles:
        if tri.polygon_index != idx: continue
        a, b, c = (me.vertices[v].co for v in tri.vertices)
        q = intersect_point_tri(hit, a, b, c)
        if q is not None or best is None:
            ua, ub, uc = (Vector((*uvl[l].uv, 0)) for l in tri.loops)
            uv = barycentric_transform(hit, a, b, c, ua, ub, uc)
            best = (uv.x % 1.0, uv.y % 1.0)                 # CC bodies use UDIM tiles (u 1..2): the tile's own 0..1
            if q is not None: break
    mat_i = poly.material_index; wh = body.matrix_world @ hit
    ev.to_mesh_clear()
    return best, mat_i, wh


SKIN_SSS, SKIN_SAT, SKIN_VAL = 0.05, 0.80, 0.94      # v2 (Dec 20): his skin read very pink, almost glowing, in the
                                                      # eye close-up: less subsurface glow, less saturated, a bit darker


def tone_skin(body):
    """a Hue/Saturation node between each skin texture and the shader's base colour"""
    for m in body.data.materials:
        if not m or not m.use_nodes or not m.name.startswith('Std_Skin_'): continue
        nt = m.node_tree; bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf is None or not bsdf.inputs['Base Color'].links or any(n.name == 'hz_tone' for n in nt.nodes): continue
        src = bsdf.inputs['Base Color'].links[0].from_socket
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.name = 'hz_tone'
        hs.inputs['Saturation'].default_value = SKIN_SAT; hs.inputs['Value'].default_value = SKIN_VAL
        nt.links.new(src, hs.inputs['Color']); nt.links.new(hs.outputs['Color'], bsdf.inputs['Base Color'])


def paint_nipples(body, force=False):
    """three nipples on a copy of Std_Skin_Body (diffuse) + a height map for a light bump. Areola darker, pinker brown,
    soft edge; nipple a small raised dot in the middle. Returns (diffuse path, bump path)"""
    dif_o, bmp_o = OUT + 'man_body_diffuse.png', OUT + 'man_body_bump.png'
    dg = bpy.context.evaluated_depsgraph_get()
    spots = []
    for x, z, s, dk in NIPPLES:
        uv, mi, wh = _uv_at(body, Vector((x, 0.0, z)), dg)
        spots.append((uv, mi, wh, s, dk))
        print('NIPPLE', (x, z, s), 'uv', uv and tuple(round(v, 4) for v in uv), 'mat', body.data.materials[mi].name if mi is not None else None,
              'hit', wh and tuple(round(v, 3) for v in wh), flush=True)
    if os.path.exists(dif_o) and os.path.exists(bmp_o) and not force: return dif_o, bmp_o, spots
    f = np.asarray(Image.open(SRC + 'Std_Skin_Body_Diffuse.jpeg').convert('RGB')).astype(np.float32) / 255
    H, W = f.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]
    bump = np.zeros((H, W), np.float32)
    # texture pixels per metre near the chest: measure from the two normal nipples (19.6 cm apart)
    (u0, v0), (u1, v1) = spots[0][0], spots[1][0]
    ppm = math.hypot((u0 - u1) * W, (v0 - v1) * H) / 0.196
    areola = np.array([0.70, 0.42, 0.36], np.float32); nip = np.array([0.60, 0.34, 0.29], np.float32)
    for (uv, mi, wh, s, dk) in spots:
        if uv is None: continue
        ar_c, nip_c = areola * dk, nip * dk
        cx, cy = uv[0] * W, (1 - uv[1]) * H
        r = np.hypot(xx - cx, yy - cy) / ppm                     # metres from the centre on the skin
        ra = 0.0150 * s; rn = 0.0045 * s ** 0.7
        a = (1 - _sm(r, ra * 0.80, ra * 1.12)) * (0.92 if dk >= 1 else 0.98)   # areola, soft edge
        n = 1 - _sm(r, rn * 0.6, rn * 1.1)                        # nipple
        bumpy = 0.25 * np.clip(np.sin(np.arctan2(yy - cy, xx - cx) * 9) * 0.5 + 0.5, 0, 1) * a * (r > rn) * 0.4
        f = f * (1 - a[..., None]) + (f * 0.25 + ar_c[None, None] * 0.75) * a[..., None]
        f = f * (1 - n[..., None]) + nip_c[None, None] * n[..., None]
        bump = np.maximum(bump, n * 1.0 + a * 0.12 + bumpy)
    Image.fromarray((np.clip(f, 0, 1) * 255).astype(np.uint8)).save(dif_o)
    Image.fromarray((np.clip(bump, 0, 1) * 255).astype(np.uint8)).save(bmp_o)
    print('NIPPLES painted, px per m', round(ppm, 1), flush=True)
    return dif_o, bmp_o, spots


def _add_bump(mat, bump_path, strength=0.35, dist=0.004):
    nt = mat.node_tree; N = nt.nodes; L = nt.links
    bsdf = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tex = N.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(bump_path, check_existing=True)
    tex.image.colorspace_settings.name = 'Non-Color'; tex.interpolation = 'Cubic'
    uvsrc = next((n for n in N if n.type == 'TEX_IMAGE' and n.inputs['Vector'].links), None)
    if uvsrc: L.new(uvsrc.inputs['Vector'].links[0].from_socket, tex.inputs['Vector'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = dist
    L.new(tex.outputs['Color'], bp.inputs['Height'])
    if bsdf.inputs['Normal'].links:
        L.new(bsdf.inputs['Normal'].links[0].from_socket, bp.inputs['Normal'])
    L.new(bp.outputs['Normal'], bsdf.inputs['Normal'])


# ------------------------------------------------------------------ bones: Mixamo hand names + tip bones
FING = {'Index': 'Index', 'Mid': 'Middle', 'Ring': 'Ring', 'Pinky': 'Pinky', 'Thumb': 'Thumb'}


def rename_hands(arm):
    for s, S in (('L', 'Left'), ('R', 'Right')):
        arm.data.bones[f'{CC}{s}_Hand'].name = f'{S}Hand'
        for cf, mf in FING.items():
            for j in (1, 2):
                b = arm.data.bones.get(f'{CC}{s}_{cf}{j}')
                if b: b.name = f'{S}Hand{mf}{j}'
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.view_layer.objects: o.select_set(o is arm)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    for S in ('Left', 'Right'):
        for mf in FING.values():
            p = eb.get(f'{S}Hand{mf}2')
            if p is None: continue
            t = eb.new(f'{S}Hand{mf}3'); t.head = p.tail; t.tail = p.tail + (p.tail - p.head).normalized() * 0.012
            t.roll = p.roll; t.parent = p; t.use_connect = True; t.use_deform = False
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()


def load(height=1.80, name='Man'):
    import load_cc
    tx = textures()
    _, arm, ms = load_cc.load(REPO + 'assets/characters/cc_cast/jake/source/Jake.fbx', height, (0, 0, 0), name=name)
    body = next(o for o in ms if o.type == 'MESH' and o.name.startswith(CC + 'Body'))
    for o in ms:
        if o.type == 'MESH' and 'shirt' in o.name.lower():
            o.hide_render = True; o.hide_viewport = True             # shirtless (Solo, Dec 20)
    for o in ms:
        if o.type != 'MESH': continue
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            if m.name.startswith('Classic_Taper_Scalp'): _set_tex(m, tx['scalp'], 'Classic_Taper_Scalp_Diffuse')
            elif m.name.startswith('Classic_Taper'): _set_tex(m, tx['hair'], 'Classic_Taper_Diffuse')
            elif m.name.startswith('Std_Skin_Head'): _set_tex(m, tx['head'], 'Std_Skin_Head_Diffuse')
            elif m.name.startswith('Std_Eye_L'): _set_tex(m, tx['eyeL'], 'Std_Eye_L_Diffuse')
            elif m.name.startswith('Std_Eye_R'): _set_tex(m, tx['eyeR'], 'Std_Eye_R_Diffuse')
    import be_cast
    be_cast.clear_cornea(ms); be_cast.eye_surface(ms)          # the FBX cornea is an opaque grey shell over the iris
    dif, bmp, spots = paint_nipples(body)
    for m in body.data.materials:
        if m and m.name.startswith('Std_Skin_Body'):
            _set_tex(m, dif, 'Std_Skin_Body_Diffuse'); _add_bump(m, bmp)
    import hz_cast
    hz_cast.skin_quality([body], sss=SKIN_SSS, spec=0.35, rough=0.55, subdiv=False)
    tone_skin(body)
    rename_hands(arm)
    return dict(arm=arm, ms=ms, body=body, nipples=spots)
