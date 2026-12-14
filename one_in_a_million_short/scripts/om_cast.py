"""one_in_a_million_short: the red-haired, blue-eyed woman (Microsoft Rocketbox Female_Adult_01, MIT) and helpers.
Her hair is recoloured from blonde to natural copper red and her irises from brown to blue, by editing copies of her
textures (the model itself is unchanged). Loader adapted from croc_short's load_rb_mom (bones renamed to Mixamo names)."""
import bpy, os, sys, math, numpy as np
from mathutils import Vector, Matrix
from PIL import Image

REPO = '/home/user/My-videos/'
TEX = REPO + 'assets/characters/rocketbox_woman/source/textures/'
OUT = REPO + 'one_in_a_million_short/textures/'
sys.path.insert(0, REPO + 'mocap'); import mocap

RB_NAMES = {'Pelvis': 'Hips', 'Spine': 'Spine', 'Spine1': 'Spine1', 'Spine2': 'Spine2', 'Neck': 'Neck', 'Head': 'Head',
            'LEye': 'eye.L', 'REye': 'eye.R'}
for _s, _S in (('L', 'Left'), ('R', 'Right')):
    RB_NAMES.update({f'{_s} Clavicle': f'{_S}Shoulder', f'{_s} UpperArm': f'{_S}Arm', f'{_s} Forearm': f'{_S}ForeArm',
                     f'{_s} Hand': f'{_S}Hand', f'{_s} Thigh': f'{_S}UpLeg', f'{_s} Calf': f'{_S}Leg', f'{_s} Foot': f'{_S}Foot',
                     f'{_s} Toe0': f'{_S}ToeBase'})
    for _n, _f in enumerate(('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')):
        RB_NAMES[f'{_s} Finger{_n}'] = f'{_S}Hand{_f}1'
        RB_NAMES[f'{_s} Finger{_n}1'] = f'{_S}Hand{_f}2'
        RB_NAMES[f'{_s} Finger{_n}2'] = f'{_S}Hand{_f}3'

RED_HUE = 14 / 360.0        # natural copper red (not orange, not pink)


def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def _to_red(rgb, mask):
    """blonde -> copper red, keeping the hair strands' light and dark (luminance) so the detail stays."""
    import colorsys
    f = rgb.astype(np.float32) / 255.0
    lum = 0.2126 * f[..., 0] + 0.7152 * f[..., 1] + 0.0722 * f[..., 2]
    # target colour at that luminance: copper (0.62, 0.22, 0.09) scaled; blonde is light, so darken a little (red hair is darker)
    base = np.array([0.50, 0.17, 0.075], np.float32); bl = 0.2126 * base[0] + 0.7152 * base[1] + 0.0722 * base[2]
    tgt = base[None, None, :] * (np.clip(lum * 0.55, 0, 1) / bl)[..., None]
    tgt = np.clip(tgt, 0, 1)
    m = mask[..., None]
    return np.clip((f * (1 - m) + tgt * m) * 255, 0, 255).astype(np.uint8)


def restyle_textures(force=False):
    os.makedirs(OUT, exist_ok=True)
    head_o, op_o = OUT + 'woman_red_head_color.png', OUT + 'woman_red_opacity_color.png'
    if os.path.exists(head_o) and os.path.exists(op_o) and not force: return head_o, op_o
    # head atlas: hair around the face, ponytail pieces bottom-right, eye bottom-left
    im = Image.open(TEX + 'f001_head_color.tga').convert('RGB'); rgb = np.asarray(im)
    hsv = np.asarray(im.convert('HSV')).astype(np.float32)
    H = hsv[..., 0] * 360 / 255; Sa = hsv[..., 1] / 255; V = hsv[..., 2] / 255
    h, w = H.shape; yy, xx = np.mgrid[0:h, 0:w]
    hue_m = _smooth(H, 24.5, 28.5) * (1 - _smooth(H, 52, 60)) * _smooth(Sa, 0.22, 0.32)
    # skin area (face, ears, neck): only very hair-coloured pixels count there (the hairline)
    face = (((xx - 1024) / 600.0) ** 2 + ((yy - 920) / 760.0) ** 2) < 1.0
    strict = _smooth(H, 27.5, 30.5) * _smooth(Sa, 0.30, 0.40)
    # forehead hairline (top of the face oval): blonde roots there are paler and less saturated
    top = 1 - _smooth(yy.astype(np.float32), 250, 330)
    loose = _smooth(H, 22.5, 25.5) * _smooth(Sa, 0.15, 0.25)
    m = np.where(face, np.maximum(strict * hue_m, top * loose), hue_m)
    # dark hair-shadow pixels near the hair (hue unreliable when dark): include by being next to hair
    dark = (V < 0.30) & (~face)
    m = np.maximum(m, dark * 0.0)
    # bottom-left block (mouth inside, teeth, eye) is never hair
    m[(yy > 1240) & (xx < 760)] = 0
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(__import__('PIL.ImageFilter', fromlist=['x']).GaussianBlur(2))) / 255.0
    out = _to_red(rgb, m)
    # iris: brown -> blue, keeping its streaks; pupil and white untouched
    cx, cy, r_in, r_out = 540, 1905, 11, 38
    rr = np.hypot(xx - cx, yy - cy)
    im_mask = _smooth(rr, r_in, r_in + 3) * (1 - _smooth(rr, r_out - 3, r_out + 1))
    f = out.astype(np.float32) / 255
    lum = 0.2126 * f[..., 0] + 0.7152 * f[..., 1] + 0.0722 * f[..., 2]
    blue = np.array([0.20, 0.45, 0.80], np.float32); bl = 0.2126 * blue[0] + 0.7152 * blue[1] + 0.0722 * blue[2]
    tgt = np.clip(blue[None, None] * (np.clip(lum * 0.95 + 0.02, 0, 1) / bl)[..., None], 0, 1)
    im_mask = im_mask * (1 - _smooth(lum, 0.55, 0.75))     # the eye's light reflections stay white
    mm = im_mask[..., None]
    out = np.clip((f * (1 - mm) + tgt * mm) * 255, 0, 255).astype(np.uint8)
    Image.fromarray(out).save(head_o)
    # hair cards atlas (RGBA): every visible pixel is hair, except the eyebrow swatch bottom-right
    op = np.asarray(Image.open(TEX + 'f001_opacity_color.tga').convert('RGBA'))
    a = op[..., 3:4]; rgbo = op[..., :3]
    m2 = np.ones(rgbo.shape[:2], np.float32)
    m2[1700:, 1580:] = 0.0                                 # brows: made a darker auburn below
    o2 = _to_red(rgbo, m2)
    br = _to_red(rgbo, np.ones_like(m2)); br = (br.astype(np.float32) * 0.65).astype(np.uint8)
    o2[1700:, 1580:] = br[1700:, 1580:]
    Image.fromarray(np.concatenate([o2, a], -1), 'RGBA').save(op_o)
    print('RESTYLED', head_o, op_o, flush=True)
    return head_o, op_o


def _new_objs(fn):
    before = set(bpy.data.objects); fn(); return [o for o in bpy.data.objects if o not in before]


def bounds(meshes):
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    p = np.concatenate(pts); return p.min(0), p.max(0)


def load_woman(height=1.68, at=(0, 0, 0), name='Red', red=True):
    """Rocketbox Female_Adult_01 with bones renamed to Mixamo names, facing -Y, on z=0. Returns (rig, [body])."""
    objs = _new_objs(lambda: bpy.ops.import_scene.fbx(filepath=REPO + 'assets/characters/rocketbox_woman/source/Female_Adult_01_facial.fbx'))
    rig = [o for o in objs if o.type == 'ARMATURE'][0]; body = [o for o in objs if o.type == 'MESH'][0]
    if rig.animation_data: rig.animation_data_clear()
    for pb in rig.pose.bones: pb.matrix_basis.identity()
    for b in rig.data.bones:
        k = b.name.replace('Bip01 ', '')
        if k in RB_NAMES: b.name = RB_NAMES[k]
    bpy.context.view_layer.update()
    hd = rig.matrix_world @ rig.data.bones['Head'].head_local
    ns = rig.matrix_world @ rig.data.bones['Bip01 MNose'].head_local
    fw = ns - hd; fw.z = 0; fw.normalize(); yaw = math.atan2(fw.x, -fw.y)
    lo, hi = bounds([body]); s = height / (hi[2] - lo[2])
    rig.matrix_world = Matrix.Rotation(-yaw, 4, 'Z') @ Matrix.Scale(s, 4) @ rig.matrix_world
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in (rig, body): o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.context.view_layer.update()
    lo, hi = bounds([body])
    rig.location -= Vector((0, 0, lo[2])) + Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0))
    rig.location += Vector(at)
    rig.name = name; body.name = name + '_body'
    head_o, op_o = restyle_textures() if red else (None, None)
    for m in body.data.materials:
        if not m or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                n.inputs['Metallic'].default_value = 0.0
                if not n.inputs['Roughness'].links: n.inputs['Roughness'].default_value = 0.6
            if red and n.type == 'TEX_IMAGE' and n.image:
                stem = os.path.basename(n.image.filepath or n.image.name).lower()
                new = head_o if 'head_color' in stem else op_o if 'opacity_color' in stem else None
                if new:
                    cs = n.image.colorspace_settings.name
                    n.image = bpy.data.images.load(new, check_existing=True); n.image.colorspace_settings.name = cs
    bpy.context.view_layer.update()
    return rig, [body]
