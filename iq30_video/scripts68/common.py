"""Shared helpers for iq30 scenes 6-8 stills (Blender 4.2 bpy).
Characters, recolors, daylight rig, PS1 pass, render."""
import bpy, os, math, mathutils
from mathutils import Vector

REPO = '/home/user/My-videos'
A = REPO + '/assets/'
PSX = A + 'characters/psx/'
OUT = REPO + '/iq30_video/stills68'
TEXCACHE = REPO + '/iq30_video/scripts68/_tex'
os.makedirs(OUT, exist_ok=True)
os.makedirs(TEXCACHE, exist_ok=True)

CHARS = {
    'm02': (PSX + 'psx_male_02/source/Walking.fbx', PSX + 'psx_male_02/textures/Male_Jacket.png'),
    'walk': (PSX + 'psx_walk_cycle_man/source/Player walk.fbx', PSX + 'psx_walk_cycle_man/textures/Vitalik_edit_2.png'),
    'hs': (PSX + 'psx_high_school/source/Sketchfab_2020_12_11_17_17_43.fbx', PSX + 'psx_high_school/textures/HS_CHARA_TEXTURE.jpg'),
    # psx_man ships as a .rar: unpacked on demand (needs `unar`) into scripts68/_src
    'man': (REPO + '/iq30_video/scripts68/_src/misha/Smoking.fbx', PSX + 'psx_man/textures/Misha.png'),
}
if not os.path.exists(CHARS['man'][0]):
    os.makedirs(REPO + '/iq30_video/scripts68/_src', exist_ok=True)
    os.system('cd %s/iq30_video/scripts68/_src && unar -q -f %spsx_man/source/misha.rar' % (REPO, PSX))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    return sc


def new_objs(fn):
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def nearest_all():
    """PS1: every image texture sampled with nearest-neighbour (no smoothing)."""
    for m in bpy.data.materials:
        if m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE':
                    n.interpolation = 'Closest'


def set_tex(mesh, path):
    img = bpy.data.images.load(path, check_existing=True)
    for m in mesh.data.materials:
        m.use_nodes = True
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        tex = next((n for n in nt.nodes if n.type == 'TEX_IMAGE'), None)
        if tex is None:
            tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = img
        tex.interpolation = 'Closest'
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = 0.85
        for k in ('Specular IOR Level', 'Specular'):
            if k in bsdf.inputs:
                bsdf.inputs[k].default_value = 0.2


def load_char(key, name, loc=(0, 0, 0), rot_z=0.0, height=None, tex=None):
    """Import a PSX character; return (armature, mesh). Built-in animation removed (mocap only)."""
    fbx, deftex = CHARS[key]
    objs = new_objs(lambda: bpy.ops.import_scene.fbx(filepath=fbx, automatic_bone_orientation=False))
    arm = next(o for o in objs if o.type == 'ARMATURE')
    mesh = next(o for o in objs if o.type == 'MESH')
    if arm.animation_data:
        arm.animation_data.action = None
    for o in objs:
        o.name = name + '_' + o.type.lower()
    # (copy materials so each copy can carry its own recolor)
    mesh.data.materials[0] = mesh.data.materials[0].copy()
    set_tex(mesh, tex or deftex)
    bpy.context.view_layer.update()
    if height:
        zs = [(mesh.matrix_world @ Vector(c)).z for c in mesh.bound_box]
        s = height / (max(zs) - min(zs))
        arm.scale = [v * s for v in arm.scale]
    arm.location = (0, 0, 0)
    bpy.context.view_layer.update()
    me = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    zmin = min((mesh.matrix_world @ v.co).z for v in me.vertices)
    arm.location = (loc[0], loc[1], loc[2] - zmin)
    arm.rotation_euler.z = rot_z
    bpy.context.view_layer.update()
    return arm, mesh


def recolor(src, out_name, hue=0.0, sat=1.0, val=1.0, keep_skin=True, tint=None, region=None, huesel=None):
    """Make a re-clothed texture: shift clothes colours, keep skin (and very dark hair/eyes).
    region = list of (x0,y0,x1,y1) in 0..1 UV (image coords, y down) limited to; else whole image."""
    from PIL import Image
    import colorsys
    out = os.path.join(TEXCACHE, out_name + '.png')
    im = Image.open(src).convert('RGB')
    W, H = im.size
    px = im.load()
    for y in range(H):
        for x in range(W):
            if region and not any(r[0] * W <= x < r[2] * W and r[1] * H <= y < r[3] * H for r in region):
                continue
            r, g, b = [c / 255 for c in px[x, y]]
            h, s, v = colorsys.rgb_to_hsv(r, g, b)
            if huesel and not (huesel[0] <= h <= huesel[1] and s > 0.2):
                continue
            if keep_skin and (0.0 <= h <= 0.11 or h > 0.95) and 0.15 < s < 0.65 and v > 0.35:
                continue  # skin
            if tint is not None:
                th, ts, tv = colorsys.rgb_to_hsv(*tint)
                h, s, v = th, ts * (0.6 + 0.4 * s), min(1, tv * (0.35 + v))
            else:
                h = (h + hue) % 1.0
                s = min(1, s * sat)
                v = min(1, v * val)
            r, g, b = colorsys.hsv_to_rgb(h, s, v)
            px[x, y] = (int(r * 255), int(g * 255), int(b * 255))
    im.save(out)
    return out


def daylight(strength=3.5, sun_rot=(math.radians(50), 0, math.radians(35)), sky=(0.55, 0.7, 0.95), sky_str=0.9):
    w = bpy.data.worlds.new('W')
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs[0].default_value = (*sky, 1)
    bg.inputs[1].default_value = sky_str
    sd = bpy.data.lights.new('Sun', 'SUN')
    sd.energy = strength
    sd.angle = math.radians(3)
    so = bpy.data.objects.new('Sun', sd)
    so.rotation_euler = sun_rot
    bpy.context.scene.collection.objects.link(so)
    return so


def area(name, loc, target, energy=200, size=2.0, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA')
    l.energy = energy
    l.size = size
    l.color = color
    o = bpy.data.objects.new(name, l)
    o.location = loc
    bpy.context.scene.collection.objects.link(o)
    look_at(o, target)
    return o


def look_at(obj, target, roll=0.0):
    d = Vector(target) - Vector(obj.location)
    q = d.to_track_quat('-Z', 'Y')
    obj.rotation_euler = q.to_euler()
    if roll:
        obj.rotation_euler.rotate_axis('Z', roll)


def camera(loc, target, lens=35, name='Cam'):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.005
    co = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(co)
    co.location = loc
    look_at(co, target)
    bpy.context.scene.camera = co
    return co


def mat(name, color, rough=0.6, metal=0.0, sss=0.0, trans=0.0, emit=None, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (1.0, 0.4, 0.25)
        b.inputs['Subsurface Scale'].default_value = 0.004
    if trans:
        b.inputs['Transmission Weight'].default_value = trans
    if emit:
        b.inputs['Emission Color'].default_value = (*emit[0], 1)
        b.inputs['Emission Strength'].default_value = emit[1]
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    return m


def render(path, res=(960, 540), samples=24, ps1=True, ps1_scale=2):
    """Render raw at res; if ps1, also write <path>_ps1.png: rendered at res/ps1_scale,
    colour-banded with ordered dither, nearest-neighbour upscaled."""
    sc = bpy.context.scene
    sc.cycles.samples = samples
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    if ps1:
        nearest_all()
        # PS1 textures: shrink every texture to <= 128 px (nearest sampling set above)
        for img in bpy.data.images:
            try:
                w, h = img.size
                if w > 128 and h > 0 and img.source == 'FILE':
                    img.scale(128, max(1, int(128 * h / w)))
            except Exception:
                pass
        lo = path.replace('.png', '_lo.png')
        sc.render.resolution_x, sc.render.resolution_y = res[0] // ps1_scale, res[1] // ps1_scale
        sc.render.filepath = lo
        bpy.ops.render.render(write_still=True)
        ps1_pass(lo, path.replace('.png', '_ps1.png'), res)
        os.remove(lo)


BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def ps1_pass(src, dst, size, levels=32):
    """15-bit-ish colour (32 levels/channel) with 4x4 ordered dither, then nearest upscale."""
    from PIL import Image
    im = Image.open(src).convert('RGB')
    W, H = im.size
    px = im.load()
    step = 255 / (levels - 1)
    for y in range(H):
        for x in range(W):
            d = (BAYER[y % 4][x % 4] / 16 - 0.5) * step
            px[x, y] = tuple(int(round(min(255, max(0, c + d)) / step) * step) for c in px[x, y])
    im.resize(size, Image.NEAREST).save(dst)


def side_by_side(a, b, dst, labels=None):
    from PIL import Image
    ia, ib = Image.open(a), Image.open(b)
    out = Image.new('RGB', (ia.width + ib.width + 8, max(ia.height, ib.height)), (20, 20, 20))
    out.paste(ia, (0, 0))
    out.paste(ib, (ia.width + 8, 0))
    out.save(dst)


def grid(paths, dst, cols=2, cell=(960, 540), pad=6):
    from PIL import Image
    rows = (len(paths) + cols - 1) // cols
    out = Image.new('RGB', (cols * cell[0] + (cols - 1) * pad, rows * cell[1] + (rows - 1) * pad), (20, 20, 20))
    for i, p in enumerate(paths):
        im = Image.open(p).convert('RGB').resize(cell)
        out.paste(im, ((i % cols) * (cell[0] + pad), (i // cols) * (cell[1] + pad)))
    out.save(dst)
