"""blue_eyes_short - the cast (repo models only, see CREDITS.md):
  Jake        (Canino3d cartoon man, CC BY)  - blue eyes: his own grey-blue iris made a clear blue, pupil a bit smaller
  Blonde Jake (same model)                   - the subscriber: hair, stubble, beard and brows recoloured blonde,
                                                skin a little paler, the same clear blue eyes
  Green-eyed woman (Microsoft Rocketbox Female_Adult_01, MIT) - irises recoloured green, hair dark brown
Everything is done on COPIES of the textures (written to blue_eyes_short/textures/); the models are unchanged."""
from mathutils import Matrix, Vector
import bpy, os, sys, math, colorsys
import numpy as np
from PIL import Image, ImageFilter

REPO = '/home/user/My-videos/'
JT = REPO + 'assets/characters/cc_cast/jake/textures/'
OUT = REPO + 'blue_eyes_short/textures/'
sys.path[:0] = [REPO + 'assets/characters/cc_cast', REPO + 'one_in_a_million_short/scripts', REPO + 'mocap']


def _sm(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def _lum(f): return 0.2126 * f[..., 0] + 0.7152 * f[..., 1] + 0.0722 * f[..., 2]


def _recolor(f, mask, base, gain):
    """pixels under mask take colour `base`, keeping their light/dark detail (luminance x gain)"""
    base = np.asarray(base, np.float32); bl = _lum(base[None, None])[0, 0]
    tgt = np.clip(base[None, None] * (np.clip(_lum(f) * gain, 0, 1.4) / bl)[..., None], 0, 1)
    m = mask[..., None]
    return f * (1 - m) + tgt * m


# ------------------------------------------------------------------ Jake's eyes: clear blue
BLUE = (0.06, 0.36, 0.80)


def jake_eye(src, dst, iris=BLUE):
    im = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
    h, w, _ = im.shape; cy, cx = h / 2, w / 2
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); rr = np.hypot(xx - cx, yy - cy) * (1024.0 / w)
    R_OUT, P_SRC, P_NEW = 117.0, 76.0, 64.0          # iris edge, pupil edge (source), pupil edge (new, a little smaller)
    # radial remap inside the iris so the pupil shrinks and the coloured ring gets wider
    rs = np.where(rr < P_NEW, rr * P_SRC / P_NEW, P_SRC + (rr - P_NEW) * (R_OUT - P_SRC) / (R_OUT - P_NEW))
    rs = np.where(rr < R_OUT, rs, rr)
    k = np.where(rr > 0, rs / np.maximum(rr, 1e-6), 1.0)
    sx = np.clip(cx + (xx - cx) * k, 0, w - 1).astype(int); sy = np.clip(cy + (yy - cy) * k, 0, h - 1).astype(int)
    out = im[sy, sx]
    ring = _sm(rr, P_NEW - 1, P_NEW + 2) * (1 - _sm(rr, R_OUT - 2, R_OUT + 1))
    lum = _lum(out)
    col = np.asarray(iris, np.float32)
    # streaky iris: the source streaks' light/dark around a bright mid-blue, a darker limbal ring at the edge
    detail = np.clip(0.55 + (lum - lum[ring > 0.5].mean()) * 2.2, 0.25, 1.25)
    edge = 1 - 0.45 * _sm(rr, R_OUT - 16, R_OUT - 2) - 0.25 * (1 - _sm(rr, P_NEW + 2, P_NEW + 10))
    tgt = np.clip(col[None, None] * (detail * edge * 1.15)[..., None], 0, 1)
    out = out * (1 - ring[..., None]) + tgt * ring[..., None]
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst)


# ------------------------------------------------------------------ blonde Jake: hair, stubble, beard, brows, paler skin
BLONDE = (0.80, 0.62, 0.34)
PALE = np.array([1.0, 0.84, 0.77], np.float32)


def blonde_hair_cards(src, dst):
    im = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
    m = (_lum(im) > 0.015).astype(np.float32)                       # everything but the black gaps between cards
    out = _recolor(im, m, BLONDE, 2.6)
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst)


def blonde_head(src, dst):
    """beard, stubble on the scalp and brows (darker and browner than the skin) -> blonde; skin -> a little paler.
    The mouth/teeth swatches bottom-left/right are left alone."""
    im = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
    h, w, _ = im.shape; yy, xx = np.mgrid[0:h, 0:w]
    hsv = np.asarray(Image.open(src).convert('RGB').convert('HSV')).astype(np.float32) / 255
    V = hsv[..., 2]; S = hsv[..., 1]
    # skin is light (V ~0.75-0.95); hair is dark brown: a soft mask on darkness, smoothed so the stubble dots blend
    hair = (1 - _sm(V, 0.42, 0.66)) * _sm(S, 0.18, 0.30)
    hair = np.asarray(Image.fromarray((hair * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))) / 255.0
    keep = (yy > 0.80 * h)                                          # lip/teeth/nail swatches at the bottom
    hair[keep] = 0
    lips = ((((xx - 0.50 * w) / (0.075 * w)) ** 2 + ((yy - 0.50 * h) / (0.022 * h)) ** 2) < 1.0)   # lips stay
    hair[lips] = 0
    out = _recolor(im, hair, BLONDE, 1.9)
    skin = (1 - hair)[..., None] * (~keep)[..., None]
    out = out * (1 - 0.35 * skin) + (out * 0.55 + PALE * 0.45) * (0.35 * skin)
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst)


def paler(src, dst):
    im = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
    out = im * 0.75 + (im * 0.55 + PALE * 0.45) * 0.25
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst)


def make_textures(force=False):
    os.makedirs(OUT, exist_ok=True)
    jobs = [(jake_eye, 'Std_Eye_L_Diffuse.png', 'jake_eye_L_blue.png'), (jake_eye, 'Std_Eye_R_Diffuse.png', 'jake_eye_R_blue.png'),
            (blonde_hair_cards, 'Classic_Taper_Diffuse.jpeg', 'blonde_taper.png'),
            (blonde_hair_cards, 'Classic_Taper_Scalp_Diffuse.jpeg', 'blonde_scalp.png'),
            (blonde_head, 'Std_Skin_Head_Diffuse.jpeg', 'blonde_head.png'),
            (paler, 'Std_Skin_Arm_Diffuse.jpeg', 'blonde_arm.png'), (paler, 'Std_Skin_Body_Diffuse.jpeg', 'blonde_body.png'),
            (paler, 'Std_Skin_Leg_Diffuse.jpeg', 'blonde_leg.png')]
    for fn, s, d in jobs:
        if force or not os.path.exists(OUT + d): fn(JT + s, OUT + d); print('TEX', d, flush=True)


# image name (from the FBX) -> our copy
JAKE_SWAP = {'Std_Eye_L_Diffuse': 'jake_eye_L_blue.png', 'Std_Eye_R_Diffuse': 'jake_eye_R_blue.png'}
BLONDE_SWAP = dict(JAKE_SWAP, **{'Classic_Taper_Diffuse': 'blonde_taper.png', 'Classic_Taper_Scalp_Diffuse': 'blonde_scalp.png',
                                 'Std_Skin_Head_Diffuse': 'blonde_head.png', 'Std_Skin_Arm_Diffuse': 'blonde_arm.png',
                                 'Std_Skin_Body_Diffuse': 'blonde_body.png', 'Std_Skin_Leg_Diffuse': 'blonde_leg.png'})


def clear_cornea(ms):
    """the FBX cornea is an opaque copy of the old grey eye texture laid over the eyeball (that is why Jake's eyes read
    grey). Make it a clear wet shell: transparent (lets light and shadow rays through) mixed with a sharp gloss by
    Fresnel, so the iris shows through with a highlight on top."""
    done = set()
    for o in ms:
        for s in o.material_slots:
            m = s.material
            if not m or 'cornea' not in m.name.lower() or m.name in done: continue
            m = m.copy(); s.material = m; done.add(m.name)
            nt = m.node_tree; nt.nodes.clear()
            out = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
            gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.04
            fr = nt.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.38
            mx = nt.nodes.new('ShaderNodeMixShader')
            mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 0.3   # sky haze off the pupil
            nt.links.new(fr.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
            nt.links.new(mx.outputs[0], out.inputs['Surface'])
            m.blend_method = 'HASHED'
    return done


def eye_surface(ms):
    """the eyeball: smooth (subdivided, so the pupil is round, not a jagged cross, in the extreme close-up), less of the
    rough sheen that washed the iris out (the clear cornea carries the shine), no colour-as-normal map"""
    for o in ms:
        if not o.name.startswith('CC_Base_Eye') or 'Occlusion' in o.name: continue
        if not any(md.type == 'SUBSURF' for md in o.modifiers):
            md = o.modifiers.new('BE_eye_smooth', 'SUBSURF'); md.levels = 1; md.render_levels = 2; md.uv_smooth = 'PRESERVE_BOUNDARIES'
        for s in o.material_slots:
            m = s.material
            if not m or not m.name.startswith('Std_Eye_'): continue
            b = m.node_tree.nodes.get('Principled BSDF')
            for l in list(b.inputs['Normal'].links): m.node_tree.links.remove(l)
            b.inputs['Specular IOR Level'].default_value = 0.25; b.inputs['Roughness'].default_value = 0.45
            # the inside of the eyeball (seen through the pupil opening) is black, not the white of the eye
            nt = m.node_tree; img = next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.outputs[0].links and
                                         any(l.to_socket == b.inputs['Base Color'] for l in n.outputs[0].links))
            if not any(n.type == 'NEW_GEOMETRY' for n in nt.nodes):
                geo = nt.nodes.new('ShaderNodeNewGeometry'); mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'
                mixc.inputs['B'].default_value = (0.0, 0.0, 0.0, 1.0)
                nt.links.new(geo.outputs['Backfacing'], mixc.inputs['Factor']); nt.links.new(img.outputs['Color'], mixc.inputs['A'])
                nt.links.new(mixc.outputs['Result'], b.inputs['Base Color'])


def load_jake(name='Jake', blonde=False, height=1.78, at=(0, 0, 0)):
    """Jake (or blonde Jake). Materials using swapped images are made single-user so the two Jakes differ."""
    import load_cc
    make_textures()
    _, arm, ms = load_cc.load(REPO + 'assets/characters/cc_cast/jake/source/Jake.fbx', height, at, name=name)
    swap = BLONDE_SWAP if blonde else JAKE_SWAP
    for o in ms:
        for s in o.material_slots:
            m = s.material
            if not m or not m.use_nodes: continue
            hit = [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name.split('.')[0] in swap]
            if not hit: continue
            m = m.copy(); s.material = m
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and n.image.name.split('.')[0] in swap:
                    # all our copies are colour maps: sRGB (the FBX shares the eye image with a normal-map node,
                    # which had left it as Non-Color -> a grey pupil and a washed-out iris)
                    n.image = bpy.data.images.load(OUT + swap[n.image.name.split('.')[0]], check_existing=True)
                    n.image.colorspace_settings.name = 'sRGB'
                    for l in list(n.outputs[0].links):
                        if l.to_node.type == 'NORMAL_MAP': m.node_tree.links.remove(l)
    clear_cornea(ms)
    eye_surface(ms)
    if blonde:     # the blonde hair cards a touch less glossy than the brown (they read white otherwise)
        for o in ms:
            for s in o.material_slots:
                b = next((n for n in s.material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if s.material and s.material.use_nodes else None
                if b and 'taper' in s.material.name.lower() and not b.inputs['Roughness'].links:
                    b.inputs['Roughness'].default_value = 0.55
    return arm, ms


# ------------------------------------------------------------------ green-eyed woman (Rocketbox)
GREEN = (0.30, 0.52, 0.26)
BROWN = (0.13, 0.085, 0.055)          # dark brown (the first, lighter brown read ginger on her blonde hair)


def woman_textures(force=False):
    import om_cast
    head_o, op_o = OUT + 'woman_green_head_color.png', OUT + 'woman_brown_opacity_color.png'
    if os.path.exists(head_o) and os.path.exists(op_o) and not force: return head_o, op_o
    os.makedirs(OUT, exist_ok=True)
    T = om_cast.TEX
    im = Image.open(T + 'f001_head_color.tga').convert('RGB'); f = np.asarray(im).astype(np.float32) / 255
    hsv = np.asarray(im.convert('HSV')).astype(np.float32)
    H = hsv[..., 0] * 360 / 255; Sa = hsv[..., 1] / 255
    h, w = H.shape; yy, xx = np.mgrid[0:h, 0:w]
    # hair (same mask as om_cast.restyle_textures) -> dark brown
    hue_m = _sm(H, 24.5, 28.5) * (1 - _sm(H, 52, 60)) * _sm(Sa, 0.22, 0.32)
    face = (((xx - 1024) / 600.0) ** 2 + ((yy - 920) / 760.0) ** 2) < 1.0
    strict = _sm(H, 27.5, 30.5) * _sm(Sa, 0.30, 0.40)
    top = 1 - _sm(yy.astype(np.float32), 250, 330)
    loose = _sm(H, 22.5, 25.5) * _sm(Sa, 0.15, 0.25)
    m = np.where(face, np.maximum(strict * hue_m, top * loose), hue_m)
    m[(yy > 1240) & (xx < 760)] = 0
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))) / 255.0
    f = _recolor(f, m, BROWN, 0.30)
    # iris (centre 540,1905, radius 11..38 px): brown -> green, streaks kept, highlights stay white
    cx, cy, r_in, r_out = 540, 1905, 11, 38
    rr = np.hypot(xx - cx, yy - cy)
    im_m = _sm(rr, r_in, r_in + 3) * (1 - _sm(rr, r_out - 3, r_out + 1))
    lum = _lum(f); im_m = im_m * (1 - _sm(lum, 0.55, 0.75))
    gcol = np.asarray(GREEN, np.float32); gl = _lum(gcol[None, None])[0, 0]
    tgt = np.clip(gcol[None, None] * (np.clip(lum * 0.95 + 0.03, 0, 1) / gl)[..., None], 0, 1)
    f = f * (1 - im_m[..., None]) + tgt * im_m[..., None]
    Image.fromarray((np.clip(f, 0, 1) * 255).astype(np.uint8)).save(head_o)
    op = np.asarray(Image.open(T + 'f001_opacity_color.tga').convert('RGBA'))
    rgb = op[..., :3].astype(np.float32) / 255; a = op[..., 3:4]
    o2 = _recolor(rgb, np.ones(rgb.shape[:2], np.float32), BROWN, 0.30)
    br = _recolor(rgb, np.ones(rgb.shape[:2], np.float32), BROWN, 0.24)
    o2[1700:, 1580:] = br[1700:, 1580:]
    Image.fromarray(np.concatenate([(np.clip(o2, 0, 1) * 255).astype(np.uint8), a], -1), 'RGBA').save(op_o)
    print('TEX woman green/brown', flush=True)
    return head_o, op_o


def load_green_woman(height=1.66, name='Green'):
    import om_cast
    rig, body = om_cast.load_woman(height=height, name=name, red=False)
    head_o, op_o = woman_textures()
    for m in body[0].data.materials:
        if not m or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                stem = os.path.basename(n.image.filepath or n.image.name).lower()
                new = head_o if 'head_color' in stem else op_o if 'opacity_color' in stem else None
                if new:
                    cs = n.image.colorspace_settings.name
                    n.image = bpy.data.images.load(new, check_existing=True); n.image.colorspace_settings.name = cs
    return rig, body


# ------------------------------------------------------------------ the blonde subscriber (Rocketbox Female_Adult_04 + POMIYA hair)
RB04 = REPO + 'assets/characters/rocketbox_woman_04/source/'
HAIR_BLEND = '/mnt/project-files/blue_eyes_short/hair_daisy/baked/daisy_baked.blend'   # never in the repo (hair licence)
HAIR_SRC = '/mnt/project-files/blue_eyes_short/hair_daisy/pomiya_hair_floral02_daisy.blend'
HAIR_COL = (0.46, 0.27, 0.075)            # golden blonde, clearly blonder than the strawberry-blonde preview
BROW_COL = (0.48, 0.34, 0.21)             # light golden brown brows
LIGHT_BLUE = (0.36, 0.60, 0.86)


def load_rb(fbx, tex_dir, height=1.68, at=(0, 0, 0), name='Sub'):
    """a Rocketbox woman, like om_cast.load_woman (bones renamed to Mixamo names, facing -Y, feet on z=0), with her
    textures relinked from tex_dir. Returns (rig, [body])"""
    import om_cast
    objs = om_cast._new_objs(lambda: bpy.ops.import_scene.fbx(filepath=fbx))
    rig = [o for o in objs if o.type == 'ARMATURE'][0]; body = [o for o in objs if o.type == 'MESH'][0]
    if rig.animation_data: rig.animation_data_clear()
    for pb in rig.pose.bones: pb.matrix_basis.identity()
    for b in rig.data.bones:
        k = b.name.replace('Bip01 ', '')
        if k in om_cast.RB_NAMES: b.name = om_cast.RB_NAMES[k]
    bpy.context.view_layer.update()
    hd = rig.matrix_world @ rig.data.bones['Head'].head_local
    ns = rig.matrix_world @ rig.data.bones['Bip01 MNose'].head_local
    fw = ns - hd; fw.z = 0; fw.normalize(); yaw = math.atan2(fw.x, -fw.y)
    lo, hi = om_cast.bounds([body]); s = height / (hi[2] - lo[2])
    rig.matrix_world = Matrix.Rotation(-yaw, 4, 'Z') @ Matrix.Scale(s, 4) @ rig.matrix_world
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in (rig, body): o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.context.view_layer.update()
    lo, hi = om_cast.bounds([body])
    rig.location -= Vector((0, 0, lo[2])) + Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0))
    rig.location += Vector(at)
    rig.name = name; body.name = name + '_body'
    files = {f.lower(): f for f in os.listdir(tex_dir)}
    for m in body.data.materials:
        if not m or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                n.inputs['Metallic'].default_value = 0.0
                if not n.inputs['Roughness'].links: n.inputs['Roughness'].default_value = 0.6
            if n.type == 'TEX_IMAGE' and n.image:
                stem = os.path.basename((n.image.filepath or n.image.name).replace('\\', '/')).lower()
                if stem in files and not os.path.exists(bpy.path.abspath(n.image.filepath)):
                    cs = n.image.colorspace_settings.name
                    n.image = bpy.data.images.load(tex_dir + files[stem], check_existing=True); n.image.colorspace_settings.name = cs
    bpy.context.view_layer.update()
    return rig, [body]


def _pale(f, amt):
    """skin-coloured pixels a step paler (toward PALE), hair and dark areas untouched"""
    hsv = np.asarray(Image.fromarray((np.clip(f, 0, 1) * 255).astype(np.uint8)).convert('HSV')).astype(np.float32)
    H = hsv[..., 0] * 360 / 255; Sa = hsv[..., 1] / 255; lum = _lum(f)
    skin = _sm(lum, 0.25, 0.4) * (1 - _sm(Sa, 0.55, 0.7)) * (_sm(H, 0, 4) + (1 - _sm(H, 0, 4))) * (1 - _sm(H, 40, 50))
    tgt = f * (1 - amt) + PALE[None, None] * _lum(f)[..., None] / _lum(PALE[None, None])[..., None] * amt * 1.04
    return f * (1 - skin[..., None]) + tgt * skin[..., None]


def sub_textures(force=False):
    """her head texture with light blue irises and paler skin; her body texture paler (her own hair cards are hidden)"""
    os.makedirs(OUT, exist_ok=True)
    head_o, body_o = OUT + 'sub_head_color.png', OUT + 'sub_body_color.png'
    if os.path.exists(head_o) and os.path.exists(body_o) and not force: return head_o, body_o
    f = np.asarray(Image.open(RB04 + 'textures/f004_head_color.tga').convert('RGB')).astype(np.float32) / 255
    h, w, _ = f.shape; yy, xx = np.mgrid[0:h, 0:w]
    eye = np.hypot(xx - 540, yy - 1905) < 60
    f = np.where(eye[..., None], f, _pale(f, 0.30))
    # iris (centre 540,1905, radius 11..38 px, same layout as Female_Adult_01): grey-green -> light blue
    rr = np.hypot(xx - 540, yy - 1905)
    im_m = _sm(rr, 11, 14) * (1 - _sm(rr, 35, 39))
    lum = _lum(f); im_m = im_m * (1 - _sm(lum, 0.60, 0.80))
    col = np.asarray(LIGHT_BLUE, np.float32); cl = _lum(col[None, None])[0, 0]
    tgt = np.clip(col[None, None] * (np.clip(lum * 1.15 + 0.10, 0, 1) / cl)[..., None], 0, 1)
    f = f * (1 - im_m[..., None]) + tgt * im_m[..., None]
    # eyebrows (x 780..1270, y 474..534): reddish brown -> light golden brown, to go with the blonde hair. Brow hairs =
    # pixels darker than their blurred surroundings (local high-pass), so skin and lids are left alone
    lum = _lum(f)
    blur = np.asarray(Image.fromarray((np.clip(lum, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14))) / 255.0
    X_, Y_ = xx.astype(np.float32), yy.astype(np.float32)
    box = _sm(X_, 780, 800) * (1 - _sm(X_, 1250, 1270)) * _sm(Y_, 474, 486) * (1 - _sm(Y_, 522, 534))
    bm = (box * _sm(blur - lum, 0.035, 0.09)).astype(np.float32)
    bm = np.asarray(Image.fromarray((bm * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))) / 255.0
    lighter = np.clip(f + (blur - lum)[..., None] * 0.5, 0, 1)        # brows less dark against the skin
    f = _recolor(lighter, bm, BROW_COL, 1.0)
    Image.fromarray((np.clip(f, 0, 1) * 255).astype(np.uint8)).save(head_o)
    b = np.asarray(Image.open(RB04 + 'textures/f004_body_color.tga').convert('RGB')).astype(np.float32) / 255
    Image.fromarray((np.clip(_pale(b, 0.30), 0, 1) * 255).astype(np.uint8)).save(body_o)
    print('TEX subscriber', flush=True)
    return head_o, body_o


def hide_rb_hair(body, rig):
    """hide her own hair (the opacity-card faces above the eyebrows / behind the ears); the lashes stay"""
    mats = [i for i, m in enumerate(body.data.materials) if m and 'opacity' in m.name.lower()]
    pb = rig.data.bones
    eyes = (rig.matrix_world @ pb['eye.L'].head_local + rig.matrix_world @ pb['eye.R'].head_local) / 2
    vg = body.vertex_groups.new(name='BE_own_hair'); ids = set()
    mw = body.matrix_world
    for p in body.data.polygons:
        if p.material_index not in mats: continue
        c = mw @ p.center
        if (c - eyes).length > 0.045 or c.z > eyes.z + 0.022:
            ids.update(p.vertices)
    # her own hair is also sculpted into the head shell (bun at the back, volume on top): hide the head faces that the
    # new bob covers (above the brows, and behind the ears down to the neck)
    gi = body.vertex_groups.get('Head')
    fwd = (rig.matrix_world @ pb['Bip01 MNose'].head_local) - (rig.matrix_world @ pb['Head'].head_local); fwd.z = 0; fwd.normalize()
    hc = rig.matrix_world @ pb['Head'].head_local
    for p in body.data.polygons:
        vs = p.vertices
        if not all(any(g.group == gi.index and g.weight > 0.4 for g in body.data.vertices[i].groups) for i in vs): continue
        c = mw @ p.center; f_ = (c - hc).dot(fwd)
        if (c.z > eyes.z + 0.045 and f_ < 0.03) or c.z > eyes.z + 0.095 or (f_ < -0.035 and c.z > eyes.z - 0.05):   # forehead stays
            ids.update(vs)
    vg.add(list(ids), 1.0, 'REPLACE')
    md = body.modifiers.new('BE_hide_own_hair', 'MASK'); md.vertex_group = vg.name; md.invert_vertex_group = True
    print('OWN HAIR hidden verts', len(ids), 'mats', [body.data.materials[i].name for i in mats], flush=True)


def attach_hair(rig, body, fit=None):
    """the POMIYA daisy bob (baked from the geometry-nodes hair; loaded from the project files, never the repo):
    scaled and moved so its scalp sits on her skull, parented to her Head bone, coloured blonder"""
    with bpy.data.libraries.load(HAIR_BLEND, link=False) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    for o in objs: bpy.context.scene.collection.objects.link(o)
    scalp = next(o for o in objs if o.type == 'MESH'); hair = [o for o in objs if o.type == 'CURVES']
    import om_cast
    # her skull: head vertices (weight to Head) above the eyes
    dg = bpy.context.evaluated_depsgraph_get()
    pb = rig.data.bones; mw = rig.matrix_world
    eyes = (mw @ pb['eye.L'].head_local + mw @ pb['eye.R'].head_local) / 2
    hb = mw @ pb['Head'].head_local
    me = body.data                     # rest shape, before her own hair is masked away
    gi = body.vertex_groups.get('Head') or body.vertex_groups.get('Bip01 Head')
    P = []
    hair_mats = {i for i, m in enumerate(body.data.materials) if m and 'opacity' in m.name.lower()}
    skip = {i for p in me.polygons if p.material_index in hair_mats for i in p.vertices}
    for v in me.vertices:
        if v.index in skip: continue
        if any(g.group == gi.index and g.weight > 0.5 for g in v.groups):
            q = body.matrix_world @ v.co
            if q.z > eyes.z - 0.01: P.append(q)
    P = np.array([list(q) for q in P]); lo, hi = P.min(0), P.max(0)
    sv = np.array([list(scalp.matrix_world @ v.co) for v in scalp.data.vertices]); slo, shi = sv.min(0), sv.max(0)
    fit = fit or {}
    # uniform scale from the skull width; tops lined up, x centred, the scalp's front edge on her forehead
    sc_ = (hi[0] - lo[0]) / (shi[0] - slo[0]) * fit.get('k', 1.0)
    sx = sy = sz = sc_
    fore = P[(P[:, 2] > eyes.z + 0.03) & (np.abs(P[:, 0] - eyes.x) < 0.03)]
    fy = fore[:, 1].min() if len(fore) else lo[1]
    cs = np.array([(slo[0] + shi[0]) / 2, slo[1], shi[2]]); ch = np.array([(lo[0] + hi[0]) / 2, fy, hi[2]])
    ch = ch + np.array(fit.get('d', (0.0, -0.004, 0.004)))
    M = Matrix.Translation(Vector(ch)) @ Matrix.Diagonal((sx, sy, sz, 1)) @ Matrix.Translation(Vector(-cs))
    print('HAIR fit scale', round(sx, 3), round(sy, 3), round(sz, 3), 'skull', np.round(lo, 3), np.round(hi, 3), flush=True)
    for o in objs:
        o.matrix_world = M @ o.matrix_world
        o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = 'Head'
    bpy.context.view_layer.update()
    # keep the world placement after bone parenting
    for o in objs:
        pm = rig.matrix_world @ rig.pose.bones['Head'].matrix @ Matrix.Translation((0, rig.data.bones['Head'].length, 0))
        o.matrix_parent_inverse = pm.inverted()
    bpy.context.view_layer.update()
    for m in {s.material for o in hair for s in o.material_slots if s.material}:
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_HAIR_PRINCIPLED':
                n.parametrization = 'COLOR'; n.inputs['Color'].default_value = (*HAIR_COL, 1)
                for k, v in (('Random Roughness', 0.2), ('Random Color', 0.12)):
                    if k in n.inputs: n.inputs[k].default_value = v
    for s in scalp.material_slots:
        m = s.material
        for n in m.node_tree.nodes if m and m.use_nodes else []:
            if n.type == 'BSDF_PRINCIPLED' and not n.inputs['Base Color'].links:
                n.inputs['Base Color'].default_value = (HAIR_COL[0] * 0.8, HAIR_COL[1] * 0.8, HAIR_COL[2] * 0.8, 1)
    return dict(scalp=scalp, hair=hair)


def load_subscriber(height=1.67, name='Sub', fit=None):
    rig, body = load_rb(RB04 + 'Female_Adult_04_facial.fbx', RB04 + 'textures/', height=height, name=name)
    head_o, body_o = sub_textures()
    for m in body[0].data.materials:
        if not m or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                stem = os.path.basename((n.image.filepath or n.image.name).replace('\\', '/')).lower()
                new = head_o if 'head_color' in stem else body_o if 'body_color' in stem else None
                if new:
                    cs = n.image.colorspace_settings.name
                    n.image = bpy.data.images.load(new, check_existing=True); n.image.colorspace_settings.name = cs
    hide_rb_hair(body[0], rig)
    H = attach_hair(rig, body[0], fit)
    return rig, body, H
