"""ring_finger_short - the cast (seven NEW people for this Short; repo models only, restyled on COPIES of textures in
ring_finger_short/textures/ or on the loaded copy; model files unchanged). Left to right:
  TNG  tongue to nose     Jake (Canino3d, CC BY) blonde, green shirt; tongue keys from one_in_a_million_short/om_tongue
  GRY  grey eyes          Rocketbox Female_Adult_04 (MIT) + POMIYA daisy bob dyed near-black (bought; project files only)
  GRN  green eyes         Rocketbox Female_Adult_01 (MIT), hair dyed black, navy shirt, irises green
  HET  two colours        the teen boy (theskipper, CC BY), orange tee: right eye blue, left eye brown
  NIP  three nipples      Jake shirtless, dark brown hair, a small third nipple under his left one (hazel_eyes_short/hz_man)
  SUB  subscriber         the dancer girl (vaess, CC BY), red top, black hair, phone with Solo's channel page
  RNG  ring finger        the teen boy as a second person (grey tee, light brown hair), right hand flat on the table"""
import bpy, os, sys, math
import numpy as np
from PIL import Image, ImageFilter
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'ring_finger_short/scripts', REPO + 'rare_eyes_short/scripts', REPO + 'hazel_eyes_short/scripts',
                REPO + 'blue_eyes_short/scripts', REPO + 'one_in_a_million_short/scripts', REPO + 'assets/characters/cc_cast',
                REPO + 'mocap', REPO + 'walmart_short/scripts']
OUT = REPO + 'ring_finger_short/textures/'
os.makedirs(OUT, exist_ok=True)
GREY = (0.52, 0.52, 0.50)
GREEN = (0.20, 0.50, 0.22)
BLUE = (0.16, 0.42, 0.78)
BROWN = (0.24, 0.12, 0.045)
BLACK_HAIR = (0.13, 0.085, 0.055)


def _lum(f): return 0.2126 * f[..., 0] + 0.7152 * f[..., 1] + 0.0722 * f[..., 2]


def tint(meshes, keys, rgb, name, blend='MULTIPLY', fac=1.0):
    """multiply the base colour of every material whose name has one of keys by rgb (a new single-user copy)"""
    n_ = 0
    for o in meshes:
        if o.type != 'MESH': continue
        for s in o.material_slots:
            m = s.material
            if not m or not m.use_nodes or not any(k.lower() in m.name.lower() for k in keys): continue
            m = m.copy(); m.name = name; s.material = m; nt = m.node_tree
            b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if b is None: continue
            src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
            mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = blend; mx.inputs[0].default_value = fac
            mx.inputs[2].default_value = (*rgb, 1)
            if src: nt.links.new(src, mx.inputs[1])
            else: mx.inputs[1].default_value = b.inputs['Base Color'].default_value
            nt.links.new(mx.outputs[0], b.inputs['Base Color']); n_ += 1
    print('TINT', name, n_, flush=True)


# ------------------------------------------------------------------ TNG blonde Jake, green shirt, tongue keys
def load_tongue_jake(name='Tongue'):
    import be_cast, om_tongue
    be_cast.OUT = OUT; be_cast.make_textures()
    arm, ms = be_cast.load_jake(name, blonde=True, height=1.78)
    tint(ms, ['lambert3SG', 'shirt'], (0.20, 0.55, 0.26), 'rf_tng_shirt')
    # the tip goes a little further up than in one_in_a_million_short, so it visibly touches the underside of the nose tip
    om_tongue.PATH_NOSE = om_tongue.PATH_NOSE[:-1] + [(-0.0600, 1.5790), (-0.0612, 1.5880), (-0.0625, 1.5935)]
    tg = om_tongue.build(arm, ms)
    return arm, ms


# ------------------------------------------------------------------ GRY Rocketbox 04 + daisy bob dyed near-black
def load_grey_woman(height=1.67, name='Grey'):
    import be_cast
    be_cast.OUT = OUT; be_cast.LIGHT_BLUE = GREY
    be_cast.HAIR_COL = (0.10, 0.055, 0.028); be_cast.BROW_COL = (0.09, 0.06, 0.04)
    return be_cast.load_subscriber(height=height, name=name)


# ------------------------------------------------------------------ GRN Rocketbox 01, black hair, navy shirt, green eyes
def _navy_body():
    import om_cast
    dst = OUT + 'grn_body_color.png'
    if os.path.exists(dst): return dst
    im = Image.open(om_cast.TEX + 'f001_body_color.tga').convert('RGB')
    f = np.asarray(im).astype(np.float32) / 255; hsv = np.asarray(im.convert('HSV')).astype(np.float32)
    H = hsv[..., 0] * 360 / 255; S = hsv[..., 1] / 255
    pink = ((H > 315) | (H < 6)) & (S > 0.22)
    m = np.asarray(Image.fromarray((pink * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))) / 255.0
    navy = np.array([0.05, 0.08, 0.20], np.float32); bl = _lum(navy)
    tgt = np.clip(navy[None, None] * (np.clip(_lum(f) * 0.9, 0, 1) / bl)[..., None] * 0.55, 0, 1)
    out = f * (1 - m[..., None]) + tgt * m[..., None]
    Image.fromarray((out * 255).astype(np.uint8)).save(dst); print('TEX', dst, flush=True); return dst


def load_green_woman(height=1.66, name='Green'):
    import be_cast
    be_cast.OUT = OUT; be_cast.GREEN = GREEN; be_cast.BROWN = BLACK_HAIR
    rig, body = be_cast.load_green_woman(height=height, name=name)
    nb = _navy_body()
    for m in body[0].data.materials:
        if not m or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image and 'body_color' in os.path.basename(n.image.filepath or n.image.name).lower():
                cs = n.image.colorspace_settings.name; n.image = bpy.data.images.load(nb, check_existing=True)
                n.image.colorspace_settings.name = cs
    import hz_cast
    hz_cast.skin_quality(body)
    return rig, body


# ------------------------------------------------------------------ HET teen, orange tee, right eye blue, left brown
def teen_eye_textures():
    import re_cast
    src = Image.open(re_cast.TEEN_EYE).convert('RGB').resize((2048, 2048), Image.LANCZOS)
    for name, col in (('teen_eye_blue', BLUE), ('teen_eye_brown', BROWN)):
        dst = OUT + name + '.png'
        if os.path.exists(dst): continue
        im = np.asarray(src).astype(np.float32) / 255
        h, w = im.shape[:2]; yy = np.mgrid[0:h, 0:w][0].astype(np.float32)
        band = (1 - re_cast._sm(yy, 112 * 4, 116 * 4))[..., None]
        lum = _lum(im); m = lum[: 110 * 4].mean()
        detail = np.clip(0.62 + (lum - m) * 2.0, 0.2, 1.4)[..., None]
        tgt = np.clip(np.asarray(col)[None, None] * detail * 1.12, 0, 1)
        Image.fromarray(((im * (1 - band) + tgt * band) * 255).astype(np.uint8)).save(dst); print('TEX', dst, flush=True)


def load_teen_tee(height, name, tee, jeans=(0.06, 0.07, 0.11), hair=None, skin=None):
    import hz_cast, chars
    root, arm, ms = hz_cast.load_teen(height, name)
    for o in ms:
        for i, m in enumerate(o.data.materials):
            if m and m.name.startswith('hero_tee'): o.data.materials[i] = chars._fabric(name + '_tee', tee, 0.85)
            elif m and m.name.startswith('hero_jeans'): o.data.materials[i] = chars._fabric(name + '_jeans', jeans, 0.8)
    if hair: tint(ms, ['hair'], hair, name + '_hair', blend='MIX', fac=0.75)
    if skin: tint(ms, ['head', 'body'], skin, name + '_skin')
    return root, arm, ms


def load_hetero_teen(height=1.75, name='Hetero'):
    teen_eye_textures()
    root, arm, ms = load_teen_tee(height, name, (0.62, 0.24, 0.05))
    eyes = [o for o in ms if 'eye' in o.name.lower() and 'lash' not in o.name.lower()]
    hb = arm.matrix_world @ arm.data.bones['mixamorig:Head'].head_local
    for o in eyes:
        base = o.data.materials[0]; mats = {}
        for nm in ('teen_eye_blue', 'teen_eye_brown'):
            m = base.copy(); m.name = 'rf_' + nm
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and 'eye' in n.image.name.lower():
                    n.image = bpy.data.images.load(OUT + nm + '.png', check_existing=True); n.interpolation = 'Cubic'
            mats[nm] = m
        o.data.materials.clear(); o.data.materials.append(mats['teen_eye_blue']); o.data.materials.append(mats['teen_eye_brown'])
        mw = o.matrix_world
        for p in o.data.polygons: p.material_index = 0 if (mw @ p.center).x < hb.x else 1     # his right (-X) blue
    return root, arm, ms


# ------------------------------------------------------------------ NIP shirtless Jake, dark brown hair, third nipple
def load_nipple_man(height=1.80, name='Nip'):
    import hz_man
    hz_man.OUT = OUT + 'nip_'
    # the third nipple a bit bigger and darker than in hazel_eyes_short so it reads at phone size
    hz_man.NIPPLES = [(+0.098, 1.302, 1.0, 1.0), (-0.098, 1.302, 1.0, 1.0), (0.0, 1.290, 0.85, 0.62)]   # Solo: the third one centred between the other two
    hz_man.COPPER = np.array([0.075, 0.045, 0.028], np.float32)
    _cop = hz_man._copper
    hz_man._copper = lambda f, m, gain=1.0: _cop(f, m, gain * 0.75)
    try:
        return hz_man.load(height=height, name=name)
    finally:
        hz_man._copper = _cop


# ------------------------------------------------------------------ SUB the dancer girl, red top, black hair
def load_sub_girl(height=1.68, name='SubGirl'):
    import om_crowd as CR
    root, arm, ms = CR.load_girl(height, v=0)
    for o in ms:
        for i, m in enumerate(o.data.materials):
            if not m: continue
            if m.name.startswith('crowd_top'):
                import chars; o.data.materials[i] = chars._fabric('sub_top', (0.55, 0.06, 0.07), 0.85)
            elif m.name.startswith('crowd_pants'):
                import chars; o.data.materials[i] = chars._fabric('sub_pants', (0.05, 0.06, 0.10), 0.8)
    for b in arm.data.bones:
        if b.name.startswith('mixamorig:'): b.name = b.name[10:]
    root.name = name
    return root, arm, ms


# ------------------------------------------------------------------ RNG teen, grey tee, light brown hair
def matte_skin(ms, rough=0.62, spec=0.22):
    """Solo: he's too shiny. Skin rougher and less specular (eyes, lashes and teeth untouched)."""
    done = set()
    for o in ms:
        if any(w in o.name.lower() for w in ('eye', 'lash', 'teeth', 'tongue', 'tear')): continue
        for m in o.data.materials:
            if not m or not m.use_nodes or m.name in done: continue
            done.add(m.name)
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    r = n.inputs['Roughness']
                    for l in list(r.links): m.node_tree.links.remove(l)
                    r.default_value = max(r.default_value, rough)
                    for key in ('Specular IOR Level', 'Specular'):
                        if key in n.inputs:
                            si = n.inputs[key]
                            for l in list(si.links): m.node_tree.links.remove(l)
                            si.default_value = min(si.default_value, spec); break
                    if 'Coat Weight' in n.inputs: n.inputs['Coat Weight'].default_value = 0.0
    print('MATTE', sorted(done), flush=True)


def load_ring_teen(height=1.76, name='Ring'):
    r = load_teen_tee(height, name, (0.40, 0.41, 0.42), jeans=(0.16, 0.13, 0.09), hair=(0.55, 0.36, 0.18), skin=(0.80, 0.66, 0.55))
    matte_skin(r[2])
    return r


# ------------------------------------------------------------------ RNG v4 (Solo, Dec 24): the Character Creator man, who has
# real hands, restyled so he reads as a new person: short dark hair, grey tee-like shirt, matte skin
def load_ring_man(height=1.80, name='Ring'):
    import be_cast, hz_man
    be_cast.OUT = OUT; be_cast.make_textures()
    arm, ms = be_cast.load_jake(name, height=height)
    tint(ms, ['lambert3SG', 'shirt'], (0.42, 0.43, 0.45), 'rf_rng_shirt', blend='MIX', fac=0.85)
    tint(ms, ['Classic_Taper'], (0.045, 0.032, 0.024), 'rf_rng_hair', blend='MIX', fac=0.92)
    hd = bpy.data.images.load(shaved_head(), check_existing=True)
    for o in ms:
        if o.type != 'MESH': continue
        for sl in o.material_slots:
            m = sl.material
            if not m or not m.use_nodes or not m.name.startswith('Std_Skin_Head'): continue
            m = m.copy(); m.name = 'rf_rng_head'; sl.material = m
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and n.image.name.startswith('Std_Skin_Head_Diffuse'): n.image = hd
    tint(ms, ['lambert4', 'lambert5'], (0.10, 0.11, 0.14), 'rf_rng_pants')
    matte_skin([o for o in ms if o.type == 'MESH' and o.name.startswith('CC_Base_Body')], rough=0.70, spec=0.18)
    hz_man.rename_hands(arm)
    return None, arm, ms


def shaved_head(dst=None):
    """Jake's head texture with the beard and moustache taken off (skin filled in from around it), and the scalp
    stubble left: the ring-trick man is clean-shaven so he doesn't read as the bearded nipple man"""
    from PIL import ImageFilter
    import be_cast
    dst = dst or OUT + 'rng_head_shaved.png'
    if os.path.exists(dst): return dst
    src = be_cast.JT + 'Std_Skin_Head_Diffuse.jpeg'
    img = Image.open(src).convert('RGB'); im = np.asarray(img).astype(np.float32) / 255
    h, w, _ = im.shape; yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    hsv = np.asarray(img.convert('HSV')).astype(np.float32) / 255
    V, Sa = hsv[..., 2], hsv[..., 1]
    sm = be_cast._sm
    box = sm(yy, 0.40, 0.44) * (1 - sm(yy, 0.80, 0.85)) * sm(xx, 0.23, 0.28) * (1 - sm(xx, 0.72, 0.77))
    lum = be_cast._lum(im)
    cheek = im[int(0.36 * h):int(0.40 * h), int(0.33 * w):int(0.40 * w)].reshape(-1, 3)
    skin = np.median(cheek, 0); sl = be_cast._lum(skin[None, None])[0, 0]
    lips = (im[..., 0] - im[..., 1] > 0.20) & (lum > sl * 0.55)
    hair = (1 - sm(lum / sl, 0.90, 1.02)) * (~lips)
    from scipy.ndimage import gaussian_filter, maximum_filter
    m = gaussian_filter(maximum_filter(np.clip(hair * 2.0, 0, 1), 15), 6) * box
    m = np.clip(m, 0, 1)
    wgt = ((hair < 0.05) & (box > 0.01) & ~lips).astype(np.float32) + 1e-5
    sk = np.stack([gaussian_filter(im[..., c] * wgt, 40) for c in range(3)], -1) / gaussian_filter(wgt, 40)[..., None]
    sk = 0.25 * sk + 0.75 * skin[None, None]
    out = im * (1 - m[..., None]) + sk * m[..., None]
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst); print('TEX', dst, flush=True)
    return dst
