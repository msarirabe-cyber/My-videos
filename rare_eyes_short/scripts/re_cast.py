"""rare_eyes_short - the cast. Repo models only; every change is on COPIES of textures (rare_eyes_short/textures/) or
on the loaded copy of a model (the model files are unchanged).
  1 amber eyes      Jake (Canino3d, CC BY): his irises repainted amber (golden copper, darker rim), his own clothes
  2 grey eyes       Rocketbox Female_Adult_04 (MIT) + the POMIYA daisy bob (bought, loaded from the project files only):
                    irises grey
  3 two colours     the teen boy (theskipper, CC BY): his right eye blue, his left eye brown (each eye its own material;
                    the 512 px eye texture upscaled and the irises repainted with fine streaks for the close-up)
  4 six fingers     blonde Jake (same model, hair/brows/stubble blonde, paler skin; as in blue_eyes_short): a sixth finger
                    on his right hand, a copy of his little finger on its outer side with its own three bones, which copy
                    the little finger's bends
  5 subscriber      the teen boy as a crowd copy (teal top) with his phone (Solo's channel page)
  6 left shoulder   Rocketbox Female_Adult_01 (MIT) with her own blonde ponytail and pink shirt"""
import bpy, os, sys, math
import numpy as np
from PIL import Image, ImageFilter
from mathutils import Vector, Matrix
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'rare_eyes_short/scripts', REPO + 'hazel_eyes_short/scripts', REPO + 'blue_eyes_short/scripts',
                REPO + 'one_in_a_million_short/scripts', REPO + 'assets/characters/cc_cast', REPO + 'mocap']
OUT = REPO + 'rare_eyes_short/textures/'
JT = REPO + 'assets/characters/cc_cast/jake/textures/'
TEEN_EYE = REPO + 'assets/characters/teen_boy/textures/AvatarEyes_Color_512.jpg'
AMBER_IN, AMBER_OUT = (0.56, 0.40, 0.10), (0.44, 0.29, 0.07)
GREY = (0.52, 0.52, 0.50)        # Solo Dec 21: plain grey, no blue (was 0.50, 0.55, 0.58)
BLUE = (0.11, 0.33, 0.66)
BROWN = (0.26, 0.13, 0.045)
LIGHT_BLUE = (0.36, 0.58, 0.84)
HAZEL_IN, HAZEL_OUT = (0.46, 0.27, 0.07), (0.27, 0.33, 0.11)


def _sm(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def _lum(f): return 0.2126 * f[..., 0] + 0.7152 * f[..., 1] + 0.0722 * f[..., 2]


def _streaks(ang, seed):
    rnd = np.random.RandomState(seed); s = np.zeros_like(ang)
    for _ in range(22):
        fr = rnd.randint(30, 110); ph = rnd.uniform(0, 6.28); s += np.cos(ang * fr + ph) * rnd.uniform(0.3, 1.0)
    return 0.5 + 0.5 * s / 10.0


def paint_iris(im, cx, cy, rp, ri, inner, outer, seed, rp_new=None):
    """repaint the ring rp..ri (px) of image im (float RGB): a black pupil out to rp_new, colour from inner (by the pupil)
    to outer, fine radial streaks, a dark limbal ring at the edge"""
    h, w = im.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rr = np.hypot(xx - cx, yy - cy); ang = np.arctan2(yy - cy, xx - cx)
    rp = rp_new or rp
    u = _sm(rr, rp + 0.10 * (ri - rp), rp + 0.75 * (ri - rp))
    col = np.asarray(inner)[None, None] * (1 - u[..., None]) + np.asarray(outer)[None, None] * u[..., None]
    st = _streaks(ang, seed)
    col = col * (0.70 + 0.6 * st[..., None])
    limb = _sm(rr, ri - 0.16 * (ri - rp), ri)[..., None]
    col = col * (1 - 0.8 * limb)
    pupil = 1 - _sm(rr, rp - 1.5, rp + 1.5)
    col = col * (1 - pupil[..., None])
    mask = (1 - _sm(rr, ri, ri + 2.5))[..., None]
    return np.clip(im * (1 - mask) + col * mask, 0, 1)


def _measure(im):
    """pupil and iris radius (px) of an eye texture whose iris is centred (Jake's CC eye)"""
    h, w = im.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]; cx, cy = w / 2, h / 2
    rr = np.hypot(xx - cx, yy - cy); lum = _lum(im)
    prof = [lum[(rr >= r) & (rr < r + 1)].mean() for r in range(0, int(w * 0.25))]
    rp = next(r for r, v in enumerate(prof) if v > 0.18)
    ri = next(r for r, v in enumerate(prof) if r > rp and v > 0.70)
    return cx, cy, rp, ri


def textures(force=False):
    os.makedirs(OUT, exist_ok=True)
    for side, seed in (('L', 3), ('R', 4)):
        dst = OUT + f'jake_eye_{side}_amber.png'
        if os.path.exists(dst) and not force: continue
        im = np.asarray(Image.open(JT + f'Std_Eye_{side}_Diffuse.png').convert('RGB')).astype(np.float32) / 255
        cx, cy, rp, ri = _measure(im)
        out = paint_iris(im, cx, cy, rp, ri, AMBER_IN, AMBER_OUT, seed, rp_new=int(round(0.40 * ri)))
        Image.fromarray((out * 255).astype(np.uint8)).save(dst); print('TEX', dst, rp, ri, flush=True)
    # the teen's eye: one shared 512 px texture; his iris is the streaky band along the top (rows 0..113, unwrapped
    # round the eye), the white with veins is the rest. Copies at 2048 px with that band recoloured (streaks kept).
    # Solo (Dec 21): one light blue, one hazel. Hazel = golden brown by the pupil turning green outward, along the band
    for name, col, seed in (('teen_eye_blue', LIGHT_BLUE, 7), ('teen_eye_brown', 'hazel', 8)):
        dst = OUT + name + '.png'
        if os.path.exists(dst) and not force: continue
        src = Image.open(TEEN_EYE).convert('RGB').resize((2048, 2048), Image.LANCZOS)
        im = np.asarray(src).astype(np.float32) / 255
        h, w = im.shape[:2]; yy = np.mgrid[0:h, 0:w][0].astype(np.float32)
        band = (1 - _sm(yy, 112 * 4, 116 * 4))[..., None]
        lum = _lum(im); m = lum[: 110 * 4].mean()
        detail = np.clip(0.62 + (lum - m) * 2.0, 0.2, 1.4)[..., None]
        if isinstance(col, str):
            v = _sm(yy, 10 * 4, 100 * 4)[..., None]
            base = np.asarray(HAZEL_IN)[None, None] * v + np.asarray(HAZEL_OUT)[None, None] * (1 - v)
        else:
            base = np.asarray(col)[None, None]
        tgt = np.clip(base * detail * (1.15 if 'blue' in name else 1.1), 0, 1)
        out = im * (1 - band) + tgt * band
        Image.fromarray((out * 255).astype(np.uint8)).save(dst); print('TEX', dst, flush=True)


def _be_cast():
    import be_cast
    be_cast.OUT = OUT                       # their recoloured copies are written into this video's folder
    return be_cast


# ------------------------------------------------------------------ 1 amber Jake
def load_amber_jake(name='Amber', height=1.80):
    textures(); be = _be_cast()
    be.JAKE_SWAP = {'Std_Eye_L_Diffuse': 'jake_eye_L_amber.png', 'Std_Eye_R_Diffuse': 'jake_eye_R_amber.png'}
    arm, ms = be.load_jake(name, blonde=False, height=height)
    return arm, ms


# ------------------------------------------------------------------ 4 blonde Jake (six fingers); his own grey-blue eyes
def load_blonde_jake(name='Six', height=1.78):
    be = _be_cast()
    be.make_textures()
    be.BLONDE_SWAP = {k: v for k, v in be.BLONDE_SWAP.items() if 'Eye' not in k}
    arm, ms = be.load_jake(name, blonde=True, height=height)
    return arm, ms


# ------------------------------------------------------------------ 2 grey-eyed woman (Rocketbox 04 + daisy bob)
def load_grey_woman(height=1.67, name='Grey'):
    be = _be_cast()
    be.LIGHT_BLUE = GREY
    return be.load_subscriber(height=height, name=name)


# ------------------------------------------------------------------ 3 the teen boy, one blue and one brown eye
def load_hetero_teen(height=1.75, name='Hetero'):
    import hz_cast
    textures()
    root, arm, ms = hz_cast.load_teen(height, name)
    eyes = [o for o in ms if 'eye' in o.name.lower() and 'lash' not in o.name.lower()]
    print('TEEN eye meshes', [o.name for o in eyes], flush=True)
    hb = arm.matrix_world @ arm.data.bones['mixamorig:Head'].head_local
    for o in eyes:
        base = o.data.materials[0]
        mats = {}
        for nm in ('teen_eye_blue', 'teen_eye_brown'):
            m = base.copy(); m.name = 're_' + nm
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and 'eye' in n.image.name.lower():
                    n.image = bpy.data.images.load(OUT + nm + '.png', check_existing=True); n.interpolation = 'Cubic'
            mats[nm] = m
        o.data.materials.clear(); o.data.materials.append(mats['teen_eye_blue']); o.data.materials.append(mats['teen_eye_brown'])
        mw = o.matrix_world
        for p in o.data.polygons:
            # he faces -Y: his right eye is at -X. Right eye blue, left eye brown.
            p.material_index = 0 if (mw @ p.center).x < hb.x else 1
    return root, arm, ms


# ------------------------------------------------------------------ 6 the woman who tries for her left shoulder
def load_shoulder_woman(height=1.68, name='Reach'):
    import om_cast
    rig, body = om_cast.load_woman(height=height, name=name, red=False)
    import hz_cast
    hz_cast.skin_quality(body)
    return rig, body


# ------------------------------------------------------------------ the sixth finger
def six_finger(arm, ms, side='R', gap=0.0155, splay=11.0, scale=0.93):
    """a copy of the little finger beside it, on the outer side of the hand (where an extra finger usually grows):
    new bones X6_1..3 (children of the hand) that copy the little finger's local bends; the copied skin moves with them.
    The copy's root is pulled in and shrunk a little so it grows out of the side of the hand, not floating."""
    B = 'CC_Base_'; P = [f'{B}{side}_Pinky{i}' for i in (1, 2, 3) if f'{B}{side}_Pinky{i}' in arm.data.bones]; R_ = f'{B}{side}_Ring1'; HAND = f'{B}{side}_Hand'
    body = next(o for o in ms if o.name.startswith(B + 'Body'))
    mw = arm.matrix_world
    k1 = mw @ arm.data.bones[P[0]].head_local; kr = mw @ arm.data.bones[R_].head_local
    lat = (k1 - kr); fdir = (mw @ arm.data.bones[P[0]].tail_local - k1).normalized()
    lat = (lat - fdir * lat.dot(fdir)).normalized()                       # sideways, away from the ring finger
    ax = fdir.cross(lat).normalized()                                     # palm normal-ish: the splay axis
    R = Matrix.Rotation(math.radians(splay), 4, ax)
    if (R @ fdir).dot(lat) < 0: R = Matrix.Rotation(-math.radians(splay), 4, ax)
    off = lat * gap
    pivot = k1 - fdir * 0.012                                            # a little back inside the hand
    def xf(p, k=1.0):
        q = p - pivot; q = R @ q * scale; return pivot + q + off * k
    # 1. bones: copies of the pinky chain, moved the same way
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.selected_objects: o.select_set(False)
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones; imw = mw.inverted(); names = []
    par = eb[HAND]
    for i, pn in enumerate(P):
        src = eb[pn]; nb = eb.new(f'X6_{side}{i + 1}')
        nb.head = imw @ xf(mw @ src.head); nb.tail = imw @ xf(mw @ src.tail)
        nb.roll = src.roll; nb.parent = par; nb.use_connect = i > 0; nb.use_deform = True
        par = nb; names.append(nb.name)
    bpy.ops.object.mode_set(mode='OBJECT')
    for pn, nn in zip(P, names):
        c = arm.pose.bones[nn].constraints.new('COPY_ROTATION'); c.target = arm; c.subtarget = pn
        c.owner_space = c.target_space = 'LOCAL'; c.mix_mode = 'REPLACE'
    # 2. skin: the faces of the little finger (pinky weight > 0.5 at every corner), copied into a new object
    me = body.data
    gid = {body.vertex_groups[p].index: k for k, p in enumerate(P) if p in body.vertex_groups}
    def pw(v): return sum(g.weight for g in v.groups if g.group in gid)
    sel = {v.index for v in me.vertices if pw(v) > 0.5}
    faces = [p for p in me.polygons if all(i in sel for i in p.vertices)]
    vids = sorted({i for p in faces for i in p.vertices}); remap = {v: k for k, v in enumerate(vids)}
    bmw = body.matrix_world
    # how far along the finger each vertex is (0 at the knuckle): the root ring stays tucked into the side of the hand
    co = []
    for v in vids:
        p = bmw @ me.vertices[v].co; along = (p - k1).dot(fdir)
        k = float(_sm(np.float32(along), -0.004, 0.022))
        q = xf(p, k)
        q = q.lerp(p, 1 - k) if k < 1 else q                              # the root blends back toward the real pinky
        # pull the root ring a little toward the finger's axis so its edge sits inside the hand's skin
        axis_pt = k1 + fdir * along
        q = q + (axis_pt - q) * (0.18 * (1 - k))
        co.append(bmw.inverted() @ q)
    uvl = me.uv_layers.active
    nm = bpy.data.meshes.new(f'X6_{side}_skin')
    nm.from_pydata([tuple(c) for c in co], [], [[remap[i] for i in p.vertices] for p in faces])
    nm.uv_layers.new(name=uvl.name if uvl else 'UVMap')
    if uvl:
        L = 0
        for fi, p in enumerate(faces):
            for li in p.loop_indices:
                nm.uv_layers[0].data[L].uv = uvl.data[li].uv; L += 1
    for p_new, p in zip(nm.polygons, faces): p_new.material_index = p.material_index; p_new.use_smooth = True
    for m in me.materials: nm.materials.append(m)
    ob = bpy.data.objects.new(f'{body.name}_X6{side}', nm); ob.matrix_world = bmw.copy()
    for c in body.users_collection: c.objects.link(ob)
    # weights: the copy of each pinky group goes to the matching new bone; the hand weight stays on the hand
    vg = {nn: ob.vertex_groups.new(name=nn) for nn in names}; vh = ob.vertex_groups.new(name=HAND)
    hid = body.vertex_groups[HAND].index if HAND in body.vertex_groups else -1
    for v in vids:
        for g in me.vertices[v].groups:
            if g.group in gid: vg[names[gid[g.group]]].add([remap[v]], g.weight, 'REPLACE')
            elif g.group == hid: vh.add([remap[v]], g.weight, 'REPLACE')
    md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    sd = ob.modifiers.new('smooth', 'SUBSURF'); sd.levels = 0; sd.render_levels = 1
    ob.parent = arm; ob.matrix_parent_inverse = arm.matrix_world.inverted()
    ms.append(ob)
    print('SIX FINGER', side, 'faces', len(faces), 'verts', len(vids), flush=True)
    return ob
