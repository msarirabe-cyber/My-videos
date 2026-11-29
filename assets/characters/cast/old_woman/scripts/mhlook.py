"""Semi-realistic game look for the MakeHuman man (style/REFERENCE_STYLE.md):
skin with subsurface + roughness variation + Poly Haven micro detail, glossy eyes,
solid-colour tee (MakeHuman logo removed), denim jeans, key + rim + fill light.
Textures: MakeHuman system assets (CC0) + Poly Haven (CC0), see ../ASSETS.md."""
import os, bpy, math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "..", "textures")
SHIRT_RGB = (0.025, 0.13, 0.055)       # forest green, one clear solid colour
HAIR_RGB = (0.035, 0.022, 0.014)      # dark brown


def img(name, colour=True):
    p = os.path.join(TEX, name)
    im = bpy.data.images.load(p, check_existing=True)
    im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    return im


def _new(nt, t, loc=(0, 0), **kw):
    n = nt.nodes.new(t); n.location = loc
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def _fresh(mat):
    nt = mat.node_tree
    nt.nodes.clear()
    out = _new(nt, 'ShaderNodeOutputMaterial', (900, 0))
    bs = _new(nt, 'ShaderNodeBsdfPrincipled', (600, 0))
    nt.links.new(bs.outputs[0], out.inputs[0])
    return nt, bs


def _tex(nt, image, loc, uv_scale=None, proj=None):
    t = _new(nt, 'ShaderNodeTexImage', loc, image=image)
    if uv_scale:
        uv = _new(nt, 'ShaderNodeTexCoord', (loc[0] - 400, loc[1]))
        mp = _new(nt, 'ShaderNodeMapping', (loc[0] - 200, loc[1]))
        mp.inputs['Scale'].default_value = (uv_scale, uv_scale, uv_scale)
        nt.links.new(uv.outputs['UV'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
    return t


def skin_material(mat, diffuse_name, part="body"):
    """Principled skin: MakeHuman CC0 diffuse, random-walk SSS, noisy roughness,
    Poly Haven leather_white normal tiled very small as pore/micro detail."""
    nt, bs = _fresh(mat)
    d = _tex(nt, img(diffuse_name), (-300, 300))
    # slight warm/saturation lift so it does not read grey
    hsv = _new(nt, 'ShaderNodeHueSaturation', (0, 300))
    hsv.inputs['Saturation'].default_value = 1.08
    hsv.inputs['Value'].default_value = 1.0
    nt.links.new(d.outputs[0], hsv.inputs['Color'])
    base = hsv.outputs[0]
    if part == "lips":
        mix = _new(nt, 'ShaderNodeMix', (200, 300), data_type='RGBA', blend_type='MULTIPLY')
        mix.inputs['Factor'].default_value = 0.15
        mix.inputs[7].default_value = (0.75, 0.42, 0.40, 1)
        nt.links.new(base, mix.inputs[6]); base = mix.outputs[2]
    nt.links.new(base, bs.inputs['Base Color'])
    bs.inputs['Subsurface Weight'].default_value = 0.22
    bs.inputs['Subsurface Radius'].default_value = (1.0, 0.38, 0.22)
    bs.inputs['Subsurface Scale'].default_value = 0.012
    bs.subsurface_method = 'RANDOM_WALK_SKIN'
    bs.inputs['Specular IOR Level'].default_value = 0.45
    bs.inputs['Coat Weight'].default_value = 0.04 if part != "lips" else 0.15
    bs.inputs['Coat Roughness'].default_value = 0.3
    # roughness variation: noise (T-zone-ish blotches) + leather micro roughness
    noise = _new(nt, 'ShaderNodeTexNoise', (-300, -100))
    noise.inputs['Scale'].default_value = 40.0
    noise.inputs['Detail'].default_value = 4.0
    lr = _tex(nt, img("leather_white_rough_2k.jpg", False), (-300, -350), uv_scale=14.0)
    mixr = _new(nt, 'ShaderNodeMix', (0, -200), data_type='FLOAT')
    mixr.inputs['Factor'].default_value = 0.5
    nt.links.new(noise.outputs['Fac'], mixr.inputs[2]); nt.links.new(lr.outputs[0], mixr.inputs[3])
    rmap = _new(nt, 'ShaderNodeMapRange', (200, -200))
    rmap.inputs['To Min'].default_value = 0.38 if part != "lips" else 0.28
    rmap.inputs['To Max'].default_value = 0.58 if part != "lips" else 0.40
    nt.links.new(mixr.outputs[0], rmap.inputs[0]); nt.links.new(rmap.outputs[0], bs.inputs['Roughness'])
    # micro normal
    ln = _tex(nt, img("leather_white_nor_gl_2k.jpg", False), (-300, -650), uv_scale=14.0)
    nm = _new(nt, 'ShaderNodeNormalMap', (200, -500))
    nm.inputs['Strength'].default_value = 0.18
    nt.links.new(ln.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
    return mat


def eye_material(mat, iris_name):
    """MakeHuman high-poly eyes: eyeball + a cornea shell whose UVs sit in the
    texture's alpha=0 corner. Eyeball: iris texture, wet coat. Cornea: clear + glossy."""
    nt, bs = _fresh(mat)
    out = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0]
    t = _tex(nt, img(iris_name), (-300, 200))
    nt.links.new(t.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.3
    bs.inputs['Coat Weight'].default_value = 0.6
    bs.inputs['Coat Roughness'].default_value = 0.02
    cor = _new(nt, 'ShaderNodeBsdfPrincipled', (300, -300))
    cor.inputs['Base Color'].default_value = (1, 1, 1, 1)
    cor.inputs['Roughness'].default_value = 0.0
    cor.inputs['Transmission Weight'].default_value = 1.0
    cor.inputs['IOR'].default_value = 1.0          # no refraction offset, just the wet reflection
    cor.inputs['Specular IOR Level'].default_value = 0.8
    mix = _new(nt, 'ShaderNodeMixShader', (750, 0))
    nt.links.new(t.outputs['Alpha'], mix.inputs[0])
    nt.links.new(cor.outputs[0], mix.inputs[1]); nt.links.new(bs.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])


def shirt_jeans_material(mat, diffuse_name, normal_name):
    """male_casualsuit06 atlas: tee in the top of the UV square, jeans in the bottom.
    Tee -> solid colour + Poly Haven cotton_jersey (drops the MakeHuman logo).
    Jeans -> MakeHuman denim texture + Poly Haven denim_fabric_03 weave."""
    nt, bs = _fresh(mat)
    uv = _new(nt, 'ShaderNodeTexCoord', (-1200, 0))
    sep = _new(nt, 'ShaderNodeSeparateXYZ', (-1000, 0))
    nt.links.new(uv.outputs['UV'], sep.inputs[0])
    mask = _new(nt, 'ShaderNodeMath', (-800, 0), operation='GREATER_THAN')
    mask.inputs[1].default_value = 0.57                     # 1 = tee, 0 = jeans
    nt.links.new(sep.outputs['Y'], mask.inputs[0])
    d = _tex(nt, img(diffuse_name), (-800, 400))
    # tee colour: solid colour x a little of the jersey texture's shading
    cj = _tex(nt, img("cotton_jersey_diff_2k.jpg"), (-800, 700), uv_scale=12.0)
    bw = _new(nt, 'ShaderNodeRGBToBW', (-500, 700))
    nt.links.new(cj.outputs[0], bw.inputs[0])
    shade = _new(nt, 'ShaderNodeMapRange', (-300, 700))
    shade.inputs['To Min'].default_value = 0.85; shade.inputs['To Max'].default_value = 1.1
    nt.links.new(bw.outputs[0], shade.inputs[0])
    tee = _new(nt, 'ShaderNodeMix', (-100, 700), data_type='RGBA', blend_type='MULTIPLY')
    tee.inputs['Factor'].default_value = 1.0
    tee.inputs[6].default_value = (*SHIRT_RGB, 1)
    nt.links.new(shade.outputs[0], tee.inputs[7])
    # jeans: MH texture overlaid with denim weave
    dn = _tex(nt, img("denim_fabric_03_diff_2k.jpg"), (-800, 100), uv_scale=10.0)
    jeans = _new(nt, 'ShaderNodeMix', (-300, 300), data_type='RGBA', blend_type='OVERLAY')
    jeans.inputs['Factor'].default_value = 0.45
    nt.links.new(d.outputs[0], jeans.inputs[6]); nt.links.new(dn.outputs[0], jeans.inputs[7])
    col = _new(nt, 'ShaderNodeMix', (200, 400), data_type='RGBA')
    nt.links.new(mask.outputs[0], col.inputs['Factor'])
    nt.links.new(jeans.outputs[2], col.inputs[6]); nt.links.new(tee.outputs[2], col.inputs[7])
    nt.links.new(col.outputs[2], bs.inputs['Base Color'])
    # roughness / sheen
    r = _new(nt, 'ShaderNodeMix', (200, 0), data_type='FLOAT')
    r.inputs[2].default_value = 0.78; r.inputs[3].default_value = 0.88
    nt.links.new(mask.outputs[0], r.inputs['Factor']); nt.links.new(r.outputs[0], bs.inputs['Roughness'])
    bs.inputs['Sheen Weight'].default_value = 0.3
    bs.inputs['Sheen Roughness'].default_value = 0.5
    # normals: MH garment normal (folds) + fabric weave
    mhn = _tex(nt, img(normal_name, False), (-800, -300))
    n1 = _new(nt, 'ShaderNodeNormalMap', (-500, -300))
    n1.inputs['Strength'].default_value = 0.8
    nt.links.new(mhn.outputs[0], n1.inputs['Color'])
    cjn = _tex(nt, img("cotton_jersey_nor_gl_2k.jpg", False), (-800, -600), uv_scale=12.0)
    dnn = _tex(nt, img("denim_fabric_03_nor_gl_2k.jpg", False), (-800, -900), uv_scale=10.0)
    wn = _new(nt, 'ShaderNodeMix', (-500, -700), data_type='RGBA')
    nt.links.new(mask.outputs[0], wn.inputs['Factor'])
    nt.links.new(dnn.outputs[0], wn.inputs[6]); nt.links.new(cjn.outputs[0], wn.inputs[7])
    n2 = _new(nt, 'ShaderNodeNormalMap', (-300, -700))
    n2.inputs['Strength'].default_value = 0.6
    nt.links.new(wn.outputs[2], n2.inputs['Color'])
    # combine: weave normal fed as the "normal" of the fold normal map is not possible ->
    # simple blend of the two world normals
    vm = _new(nt, 'ShaderNodeVectorMath', (-100, -500), operation='ADD')
    nt.links.new(n1.outputs[0], vm.inputs[0]); nt.links.new(n2.outputs[0], vm.inputs[1])
    vn = _new(nt, 'ShaderNodeVectorMath', (100, -500), operation='NORMALIZE')
    nt.links.new(vm.outputs[0], vn.inputs[0]); nt.links.new(vn.outputs[0], bs.inputs['Normal'])


def hair_material(mat, diffuse_name, normal_name):
    nt, bs = _fresh(mat)
    d = _tex(nt, img(diffuse_name), (-500, 200))
    bw = _new(nt, 'ShaderNodeRGBToBW', (-200, 200))
    nt.links.new(d.outputs[0], bw.inputs[0])
    mr = _new(nt, 'ShaderNodeMapRange', (0, 200))
    mr.inputs['To Min'].default_value = 0.55; mr.inputs['To Max'].default_value = 1.5
    nt.links.new(bw.outputs[0], mr.inputs[0])
    m = _new(nt, 'ShaderNodeMix', (200, 200), data_type='RGBA', blend_type='MULTIPLY')
    m.inputs['Factor'].default_value = 1.0; m.inputs[6].default_value = (*HAIR_RGB, 1)
    nt.links.new(mr.outputs[0], m.inputs[7]); nt.links.new(m.outputs[2], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.68
    bs.inputs['Specular IOR Level'].default_value = 0.22
    bs.inputs['Sheen Weight'].default_value = 0.4
    bs.inputs['Sheen Tint'].default_value = (0.6, 0.5, 0.4, 1)
    bs.inputs['Anisotropic'].default_value = 0.6
    nt.links.new(d.outputs['Alpha'], bs.inputs['Alpha'])     # strand cards
    mat.blend_method = 'HASHED'
    n = _tex(nt, img(normal_name, False), (-500, -200))
    nm = _new(nt, 'ShaderNodeNormalMap', (0, -200)); nm.inputs['Strength'].default_value = 0.6
    nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])


def simple_material(mat, diffuse_name, rough=0.6, tint=None):
    nt, bs = _fresh(mat)
    d = _tex(nt, img(diffuse_name), (-300, 200))
    src = d.outputs[0]
    if tint:
        m = _new(nt, 'ShaderNodeMix', (0, 200), data_type='RGBA', blend_type='MULTIPLY')
        m.inputs['Factor'].default_value = 1.0; m.inputs[7].default_value = (*tint, 1)
        nt.links.new(src, m.inputs[6]); src = m.outputs[2]
    nt.links.new(src, bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = rough
    if d.image and d.image.depth in (32, 64):
        nt.links.new(d.outputs['Alpha'], bs.inputs['Alpha'])
    return bs


def apply_look():
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        n = o.name
        for s in o.material_slots:
            m = s.material
            if m is None:
                continue
            m.use_nodes = True
            if n == "MH_Man":
                part = m.name.split(".")[-1]
                skin_material(m, "young_lightskinned_male_diffuse.png", "lips" if part == "lips" else "body")
            elif "high-poly" in n:
                eye_material(m, "brown_eye.png")
            elif "casualsuit06" in n:
                shirt_jeans_material(m, "male_casualsuit06_diffuse.png", "male_casualsuit06_normal.png")
            elif "short02" in n:
                hair_material(m, "short02_diffuse.png", "short02_normal.png")
            elif "shoes06" in n:
                simple_material(m, "shoes06_diffuse.png", 0.55)
            elif "eyebrow" in n:
                bs = simple_material(m, "eyebrow001.png", 0.7, tint=(0.35, 0.28, 0.24))
                m.blend_method = 'HASHED'
            elif "eyelashes" in n:
                bs = simple_material(m, "eyelashes01.png", 0.6, tint=(0.2, 0.2, 0.2))
                m.blend_method = 'HASHED'
            elif "teeth" in n:
                simple_material(m, "teeth.png", 0.25)
            elif "tongue" in n:
                simple_material(m, "tongue01_diffuse.png", 0.35)
    # subdivision 2 on the body for close-ups
    for o in bpy.data.objects:
        for md in getattr(o, 'modifiers', []):
            if md.type == 'SUBSURF':
                md.render_levels = 2
    body = bpy.data.objects["MH_Man"]
    if not any(md.type == 'SUBSURF' for md in body.modifiers):
        md = body.modifiers.new("Subdiv", 'SUBSURF'); md.levels = 1; md.render_levels = 2


def stage(wall=(0.05, 0.12, 0.14)):
    """seamless cyclorama backdrop + key/rim/fill + dim Poly Haven HDRI"""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("W") if not sc.world else sc.world
    sc.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(os.path.join(TEX, "studio_small_09_2k.hdr"), check_existing=True)
    nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.2
    # camera rays see a plain dark backdrop colour (the HDRI has a lit EXIT sign - no text in any frame)
    lp = nt.nodes.new('ShaderNodeLightPath')
    plain = nt.nodes.new('ShaderNodeBackground'); plain.inputs[0].default_value = (0.03, 0.06, 0.07, 1)
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
    nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(plain.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    # cyclorama: floor + curved wall
    bpy.ops.mesh.primitive_plane_add(size=1)
    cyc = bpy.context.object; cyc.name = "Backdrop"
    me = cyc.data
    import bmesh
    bm = bmesh.new()
    prof = []
    R = 1.5
    for i in range(0, 13):
        a = math.radians(90 * i / 12)
        prof.append((3.0 - R + R * math.sin(a), R - R * math.cos(a)))
    prof = [(-6.0, 0.0)] + prof + [(3.0, 6.0)]
    cols = []
    for x in (-8.0, 8.0):
        cols.append([bm.verts.new((x, y, z)) for (y, z) in prof])
    for k in range(len(prof) - 1):
        bm.faces.new((cols[0][k], cols[1][k], cols[1][k + 1], cols[0][k + 1]))
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.new("Backdrop"); mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs['Base Color'].default_value = (*wall, 1); b.inputs['Roughness'].default_value = 0.8
    me.materials.append(mat)

    def area(name, loc, target, energy, size, col):
        L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.size = size; L.color = col
        L.shape = 'DISK'
        o = bpy.data.objects.new(name, L); sc.collection.objects.link(o)
        o.location = loc
        d = Vector(target) - Vector(loc)
        o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        return o
    # character faces -Y. key: front-left, above; rim: behind-right + behind-left; fill: front-right low
    area("Key", (-1.6, -2.4, 2.4), (0, 0, 1.4), 260, 1.4, (1.0, 0.93, 0.85))
    area("Fill", (2.0, -2.2, 1.3), (0, 0, 1.2), 45, 2.0, (0.85, 0.92, 1.0))
    area("RimR", (1.4, 1.8, 2.3), (0, 0, 1.4), 450, 0.8, (0.9, 0.95, 1.0))
    area("RimL", (-1.5, 1.6, 2.0), (0, 0, 1.3), 260, 0.8, (1.0, 0.95, 0.9))
    area("WallGlow", (0, 2.4, 0.3), (0, 3.0, 2.0), 90, 3.0, (0.7, 0.9, 1.0))


def render_settings(w=1080, h=1920, samples=96):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
    sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.film_transparent = False
    sc.cycles.max_bounces = 8
    sc.render.image_settings.file_format = 'PNG'


def camera(loc, target, lens=50):
    sc = bpy.context.scene
    cam = sc.camera
    if cam is None:
        cd = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cd)
        sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = lens
    cam.data.sensor_width = 36
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return cam
