"""Two looks from ONE Cycles render (identical animation/camera, rendered once):
  real/  - realistic 3D game look: the normal Combined image.
  ink/   - illustrated graphic-novel look (styles/illustrated/STYLE.md), built in the
           compositor from the same render's passes: 3 hard light tones (blue shadow,
           warm light), cross-hatching in the shadow bands, pinkish skin, paper grain,
           plus Grease Pencil Line Art ink outlines rendered in a second view layer.
"""
import bpy, math, os
import numpy as np

SKIN_KEYS = ('Skin', 'Body', 'cashier_skin')


def tag_skin():
    """shader AOV 'skin' = 1 on skin materials (no effect on the realistic image)"""
    for m in bpy.data.materials:
        if not m.use_nodes or not any(k in m.name for k in SKIN_KEYS) or m.get('aov'):
            continue
        a = m.node_tree.nodes.new('ShaderNodeOutputAOV'); a.aov_name = 'skin'; a.inputs['Value'].default_value = 1.0
        m['aov'] = 1


def hatch_image(w, h, path):
    """two crossed diagonal ink-line layers as an RGB image: R = '/' lines, G = '\\' lines"""
    if os.path.exists(path):
        return bpy.data.images.load(path, check_existing=True)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    p = 7.0
    a = ((x + y) % p < 1.6).astype(np.float32)
    b = ((x - y) % p < 1.6).astype(np.float32)
    img = np.zeros((h, w, 4), np.float32); img[..., 0] = a; img[..., 1] = b; img[..., 3] = 1
    im = bpy.data.images.new('hatch', w, h); im.pixels = img[::-1].ravel()
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    return im


def lineart(name, coll, thickness, opacity=1.0, crease=140, target_coll=None):
    gp = bpy.data.grease_pencils.new(name)
    o = bpy.data.objects.new(name, gp); (target_coll or bpy.context.scene.collection).objects.link(o)
    layer = gp.layers.new('ink'); layer.frames.new(0)
    m = bpy.data.materials.new(name + '_ink'); bpy.data.materials.create_gpencil_data(m)
    m.grease_pencil.color = (0.01, 0.01, 0.02, 1.0); gp.materials.append(m)
    md = o.grease_pencil_modifiers.new('lineart', 'GP_LINEART')
    md.source_type = 'COLLECTION'; md.source_collection = coll
    md.target_layer = 'ink'; md.target_material = m
    md.thickness = thickness; md.opacity = opacity
    md.use_crease = True; md.crease_threshold = math.radians(crease)
    md.use_material = True; md.use_intersection = False; md.use_contour = True
    md.smooth_tolerance = 0.1
    return o


def setup(out_dir, char_colls, set_colls, bag_coll, res=(720, 1280), samples=24):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transparent_max_bounces = 16; sc.cycles.transmission_bounces = 4
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.render.fps = 30; sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'
    sc.render.film_transparent = False
    tag_skin()
    # ---- view layer 1: the scene (passes for the ink look)
    vl = sc.view_layers[0]; vl.name = 'main'
    for p in ('use_pass_diffuse_direct', 'use_pass_diffuse_indirect', 'use_pass_diffuse_color',
              'use_pass_glossy_direct', 'use_pass_glossy_indirect', 'use_pass_glossy_color',
              'use_pass_transmission_direct', 'use_pass_transmission_indirect', 'use_pass_transmission_color',
              'use_pass_emit', 'use_pass_environment', 'use_pass_normal'):
        setattr(vl, p, True)
    vl.cycles.denoising_store_passes = True
    if 'skin' not in [a.name for a in vl.aovs]:
        a = vl.aovs.add(); a.name = 'skin'; a.type = 'VALUE'
    # ---- view layer 2: only the ink lines (everything else held out, 1 sample)
    inkc = bpy.data.collections.get('ink') or bpy.data.collections.new('ink')
    if inkc.name not in sc.collection.children: sc.collection.children.link(inkc)
    lineart('InkChars', char_colls[0], 4, 1.0, 120, inkc)
    for i, c in enumerate(char_colls[1:]):
        lineart(f'InkChars{i}', c, 4, 1.0, 120, inkc)
    for i, c in enumerate(set_colls):
        lineart(f'InkSet{i}', c, 2, 0.85, 150, inkc)
    if bag_coll:
        lineart('InkBag', bag_coll, 2, 0.7, 175, inkc)
    vi = sc.view_layers.get('ink') or sc.view_layers.new('ink')
    vi.samples = 1; vi.use_pass_combined = True
    for lc in vi.layer_collection.children:
        lc.holdout = lc.name != 'ink'
    for lc in vl.layer_collection.children:
        if lc.name == 'ink': lc.exclude = True
    compositor(out_dir, res)


def compositor(out_dir, res):
    sc = bpy.context.scene; sc.use_nodes = True; nt = sc.node_tree; nt.nodes.clear()
    N = nt.nodes.new; L = nt.links.new
    rl = N('CompositorNodeRLayers'); rl.layer = 'main'
    ri = N('CompositorNodeRLayers'); ri.layer = 'ink'
    O = rl.outputs

    def add(a, b):
        n = N('CompositorNodeMixRGB'); n.blend_type = 'ADD'; n.inputs[0].default_value = 1; L(a, n.inputs[1]); L(b, n.inputs[2]); return n.outputs[0]

    def mul(a, b, fac=1.0):
        n = N('CompositorNodeMixRGB'); n.blend_type = 'MULTIPLY'; n.inputs[0].default_value = fac; L(a, n.inputs[1])
        if isinstance(b, tuple): n.inputs[2].default_value = b
        else: L(b, n.inputs[2])
        return n.outputs[0]

    def math_(op, a, b=None, v=None):
        n = N('CompositorNodeMath'); n.operation = op; L(a, n.inputs[0])
        if b is not None: L(b, n.inputs[1])
        if v is not None: n.inputs[1].default_value = v
        return n.outputs[0]

    # light reaching diffuse surfaces (denoised), its brightness and its colour
    light = add(O['DiffDir'], O['DiffInd'])
    dn = N('CompositorNodeDenoise'); dn.prefilter = 'ACCURATE'
    L(light, dn.inputs['Image']); L(O['Denoising Normal'], dn.inputs['Normal'])
    bl = N('CompositorNodeBlur'); bl.filter_type = 'GAUSS'; bl.size_x = bl.size_y = 2; L(dn.outputs[0], bl.inputs[0])
    light = bl.outputs[0]
    bw = N('CompositorNodeRGBToBW'); L(light, bw.inputs[0]); lum = bw.outputs[0]
    ramp = N('CompositorNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.10, 0.13, 0.30, 1)     # shadow: deep blue
    cr.elements[1].position = 0.05; cr.elements[1].color = (0.40, 0.40, 0.52, 1)    # mid
    e = cr.elements.new(0.22); e.color = (1.0, 0.95, 0.86, 1)                       # light
    e = cr.elements.new(0.75); e.color = (1.35, 1.25, 1.10, 1)                      # hot spots
    L(lum, ramp.inputs[0])
    # hue of the light (warm shop light vs blue night), normalised
    den = math_('ADD', lum, v=0.03)
    hue = N('CompositorNodeMixRGB'); hue.blend_type = 'DIVIDE'; hue.inputs[0].default_value = 1
    L(light, hue.inputs[1]); L(den, hue.inputs[2])
    hue_s = N('CompositorNodeMixRGB'); hue_s.inputs[0].default_value = 0.3; hue_s.inputs[1].default_value = (1, 1, 1, 1); L(hue.outputs[0], hue_s.inputs[2])
    tone = mul(ramp.outputs[0], hue_s.outputs[0])
    # albedo: a touch more saturated, skin pushed pink via the 'skin' AOV
    hs = N('CompositorNodeHueSat'); hs.inputs['Saturation'].default_value = 1.15; L(O['DiffCol'], hs.inputs['Image'])
    pink = mul(hs.outputs[0], (1.0, 0.80, 0.84, 1))
    sk = N('CompositorNodeMixRGB'); L(O['skin'], sk.inputs[0]); L(hs.outputs[0], sk.inputs[1]); L(pink, sk.inputs[2])
    diffuse = mul(sk.outputs[0], tone)
    # other light: highlights (flattened), see-through (bag/glass), lamps, sky
    gloss = mul(add(O['GlossDir'], O['GlossInd']), O['GlossCol'])
    gl = N('CompositorNodeMixRGB'); gl.blend_type = 'MULTIPLY'; gl.inputs[0].default_value = 1; gl.inputs[2].default_value = (0.5, 0.5, 0.5, 1); L(gloss, gl.inputs[1])
    trans = mul(add(O['TransDir'], O['TransInd']), O['TransCol'])
    img = add(add(add(add(diffuse, gl.outputs[0]), trans), O['Emit']), O['Env'])
    # cross-hatching in the shadow band, crossed in the darkest band
    hi = N('CompositorNodeImage'); hi.image = hatch_image(res[0], res[1], os.path.join(out_dir, '..', 'hatch.png'))
    sep = N('CompositorNodeSeparateColor'); L(hi.outputs[0], sep.inputs[0])
    m1 = math_('LESS_THAN', lum, v=0.05); m2 = math_('LESS_THAN', lum, v=0.012)
    h1 = math_('MULTIPLY', sep.outputs[0], m1); h2 = math_('MULTIPLY', sep.outputs[1], m2)
    h = math_('MAXIMUM', h1, h2); h = math_('MULTIPLY', h, v=0.6)
    hat = N('CompositorNodeMixRGB'); L(h, hat.inputs[0]); L(img, hat.inputs[1]); hat.inputs[2].default_value = (0.0, 0.0, 0.01, 1)
    # paper grain
    tex = bpy.data.textures.get('paper') or bpy.data.textures.new('paper', 'NOISE')
    tx = N('CompositorNodeTexture'); tx.texture = tex
    gr = N('CompositorNodeMixRGB'); gr.blend_type = 'SOFT_LIGHT'; gr.inputs[0].default_value = 0.05
    L(hat.outputs[0], gr.inputs[1]); L(tx.outputs['Color'], gr.inputs[2])
    # ink lines on top
    ao = N('CompositorNodeAlphaOver'); L(gr.outputs[0], ao.inputs[1]); L(ri.outputs['Image'], ao.inputs[2])
    comp = N('CompositorNodeComposite'); L(O['Image'], comp.inputs[0])
    fo = N('CompositorNodeOutputFile'); fo.base_path = out_dir; fo.format.file_format = 'PNG'; fo.format.color_mode = 'RGB'
    fo.file_slots.clear(); fo.file_slots.new('real/'); L(O['Image'], fo.inputs[0])
    fi = N('CompositorNodeOutputFile'); fi.base_path = out_dir; fi.format.file_format = 'PNG'; fi.format.color_mode = 'RGB'
    fi.format.color_management = 'OVERRIDE'; fi.format.view_settings.view_transform = 'Standard'
    fi.file_slots.clear(); fi.file_slots.new('ink/'); L(ao.outputs[0], fi.inputs[0])
    return fo
