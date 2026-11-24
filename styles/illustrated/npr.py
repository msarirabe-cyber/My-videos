"""Illustrated / graphic-novel NPR look for Blender 4.2 EEVEE (see STYLE.md).

    import npr
    npr.setup_render(res=(720, 1280))
    look = npr.Look(shadow=(.33,.36,.62), mid=(.86,.74,.74), light=(1.08,.98,.9))
    npr.toonify_objects(char_objs, look, kind='char')       # thick outlines, no haze
    npr.toonify_objects(bg_objs, look, kind='bg', haze=...)  # softer, haze with depth
    npr.line_art(char_coll, 'char')   ;  npr.line_art(bg_coll, 'bg')
    ... render ...
    npr.paper_post(path_in, path_out)  # paper grain + soft edge darkening

Every material becomes: Diffuse(white) -> Shader to RGB -> 3 hard tone bands
(Color Ramp, Constant) keeping the light's hue -> x flat base colour ->
screen-space ink hatching in the shadow bands -> (bg) depth haze -> Emission.
"""
import bpy, math
import numpy as np


# ---------------------------------------------------------------- render
def setup_render(res=(720, 1280)):
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE_NEXT'
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.render.film_transparent = False
    s.render.use_motion_blur = False
    s.view_settings.view_transform = 'Standard'   # flat colours, no filmic wash
    s.view_settings.look = 'None'
    s.view_settings.exposure = 0
    s.view_settings.gamma = 1
    e = s.eevee
    e.taa_render_samples = 16
    e.use_shadows = True
    e.shadow_ray_count = 1
    e.shadow_step_count = 6
    try:
        e.use_raytracing = False
    except Exception:
        pass
    s.render.filter_size = 1.0


# ---------------------------------------------------------------- materials
class Look:
    """Tone bands. shadow/mid/light are multipliers on the base colour; the
    light's own hue is kept (warm key, blue ambient) by `hue`."""
    def __init__(self, shadow=(.34, .37, .62), mid=(.85, .76, .78), light=(1.08, .99, .92),
                 t1=0.13, t2=0.42, hue=0.75, hatch_t1=0.13, hatch_t2=0.055,
                 hatch_lines=150, hatch_dark=0.55, haze=(.95, .62, .45), haze_near=8, haze_far=60,
                 haze_max=0.55):
        self.__dict__.update(locals()); del self.__dict__['self']


def _lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def hexcol(h):
    h = h.lstrip('#')
    return tuple(_lin([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]))


def _image_mean(img):
    try:
        px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)
        if len(px) > 200000:
            px = px[:: len(px) // 200000]
        a = px[:, 3] > 0.5
        m = px[a, :3].mean(0) if a.any() else px[:, :3].mean(0)
        if img.colorspace_settings.name == 'sRGB' and not img.is_float:
            m = _lin(m)   # byte pixels[] are stored sRGB-encoded
        return tuple(float(v) for v in m)
    except Exception:
        return (0.5, 0.5, 0.5)


def _tone_group(look, name):
    """node group: in Lit(color) -> out Tone(color), Lum(float)"""
    g = bpy.data.node_groups.get(name)
    if g:
        return g
    g = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    g.interface.new_socket('Lit', in_out='INPUT', socket_type='NodeSocketColor')
    g.interface.new_socket('Tone', in_out='OUTPUT', socket_type='NodeSocketColor')
    g.interface.new_socket('Lum', in_out='OUTPUT', socket_type='NodeSocketFloat')
    N, L = g.nodes, g.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    bw = N.new('ShaderNodeRGBToBW'); L.new(gi.outputs[0], bw.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    el = ramp.color_ramp.elements
    el[0].position = 0.0; el[0].color = (*look.shadow, 1)
    el[1].position = look.t2; el[1].color = (*look.light, 1)
    m = el.new(look.t1); m.color = (*look.mid, 1)
    L.new(bw.outputs[0], ramp.inputs[0])
    # hue of the light = lit / lum, softened, then posterised by the band
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = 0.02
    L.new(bw.outputs[0], mx.inputs[0])
    div = N.new('ShaderNodeMix'); div.data_type = 'RGBA'; div.blend_type = 'DIVIDE'
    div.inputs['Factor'].default_value = 1
    L.new(gi.outputs[0], div.inputs['A']); L.new(mx.outputs[0], div.inputs['B'])
    # quantise the hue a little so it stays flat
    hue = N.new('ShaderNodeMix'); hue.data_type = 'RGBA'; hue.blend_type = 'MIX'
    hue.inputs['Factor'].default_value = look.hue
    hue.inputs['A'].default_value = (1, 1, 1, 1)
    L.new(div.outputs['Result'], hue.inputs['B'])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1
    L.new(ramp.outputs['Color'], mul.inputs['A']); L.new(hue.outputs['Result'], mul.inputs['B'])
    L.new(mul.outputs['Result'], go.inputs['Tone']); L.new(bw.outputs[0], go.inputs['Lum'])
    return g


def _hatch_group(look, name, aspect):
    """node group: in Lum -> out Fac (1 = paper, <1 = ink line).  Screen-space
    diagonal lines in the shadow band, crossed lines in the darkest band."""
    g = bpy.data.node_groups.get(name)
    if g:
        return g
    g = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    g.interface.new_socket('Lum', in_out='INPUT', socket_type='NodeSocketFloat')
    g.interface.new_socket('Strength', in_out='INPUT', socket_type='NodeSocketFloat')
    g.interface.new_socket('Fac', in_out='OUTPUT', socket_type='NodeSocketFloat')
    N, L = g.nodes, g.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Window'], sep.inputs[0])

    def math(op, a, b=None, v=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L.new(x, n.inputs[i])
        return n.outputs[0]
    x = math('MULTIPLY', sep.outputs['X'], 1.0)
    y = math('MULTIPLY', sep.outputs['Y'], 1.0 / aspect)
    k = look.hatch_lines * math_pi2()
    u = math('MULTIPLY', math('ADD', x, y), k / 2 ** 0.5)
    v = math('MULTIPLY', math('SUBTRACT', x, y), k * 0.93 / 2 ** 0.5)
    # thin lines: sin > 0.55
    l1 = math('GREATER_THAN', math('SINE', u), 0.55)
    l2 = math('GREATER_THAN', math('SINE', v), 0.55)
    m1 = math('LESS_THAN', gi.outputs['Lum'], look.hatch_t1)
    m2 = math('LESS_THAN', gi.outputs['Lum'], look.hatch_t2)
    ink = math('MAXIMUM', math('MULTIPLY', l1, m1), math('MULTIPLY', l2, m2))
    ink = math('MULTIPLY', ink, gi.outputs['Strength'])
    fac = math('SUBTRACT', 1.0, math('MULTIPLY', ink, look.hatch_dark))
    L.new(fac, go.inputs['Fac'])
    return g


def math_pi2():
    return 2 * math.pi


def _boost(c, sat=1.35, lift=1.25):
    """illustration colours: more saturated and a little lighter than the photo textures"""
    import colorsys
    r, g, b = [max(0.0, float(v)) ** (1 / 2.2) for v in c]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l = min(0.85, l * lift + 0.04); s = min(1.0, s * sat)
    return tuple(v ** 2.2 for v in colorsys.hls_to_rgb(h, l, s))


def toonify_material(mat, look, kind='char', flat=None, tex_keep=0.45, hatch=1.0,
                     tag='A', aspect=9 / 16, sat=1.35, lift=1.25):
    """Rebuild `mat` as a toon material. flat = override base colour (linear RGB).
    tex_keep = how much of the texture detail survives (0 = flat colour)."""
    if mat is None or not mat.use_nodes:
        return
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    out = next((n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None) or \
        next((n for n in N if n.type == 'OUTPUT_MATERIAL'), None)
    bsdf = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
    if out is None:
        return
    base_link = alpha_link = None
    base_val = (0.6, 0.6, 0.6, 1)
    alpha_val = 1.0
    if bsdf:
        bc = bsdf.inputs['Base Color']
        base_val = tuple(bc.default_value)
        if bc.is_linked:
            base_link = bc.links[0].from_socket
        a = bsdf.inputs['Alpha']
        alpha_val = a.default_value
        if a.is_linked:
            alpha_link = a.links[0].from_socket
    # flat colour = mean of the texture (or the value)
    mean = base_val[:3]
    if base_link is not None:
        img_node = base_link.node if base_link.node.type == 'TEX_IMAGE' else None
        if img_node is None:     # walk back one more step (e.g. through a mix / vertex colour)
            for i in base_link.node.inputs:
                if i.is_linked and i.links[0].from_node.type == 'TEX_IMAGE':
                    img_node = i.links[0].from_node
                    break
        if img_node and img_node.image:
            mean = _image_mean(img_node.image)
    flat_c = flat if flat is not None else _boost(mean, sat, lift)
    # ---- base colour: flat colour mixed with a little texture detail
    rgb = N.new('ShaderNodeRGB'); rgb.outputs[0].default_value = (*flat_c, 1)
    base = rgb.outputs[0]
    if base_link is not None and tex_keep > 0:
        # detail = tex / mean (keeps the flat colour's hue)
        mval = N.new('ShaderNodeRGB'); mval.outputs[0].default_value = (*[max(c, 0.02) for c in mean], 1)
        d = N.new('ShaderNodeMix'); d.data_type = 'RGBA'; d.blend_type = 'DIVIDE'
        d.inputs['Factor'].default_value = 1
        L.new(base_link, d.inputs['A']); L.new(mval.outputs[0], d.inputs['B'])
        bw = N.new('ShaderNodeRGBToBW'); L.new(d.outputs['Result'], bw.inputs[0])
        # posterise detail to 3 steps
        pm = N.new('ShaderNodeMath'); pm.operation = 'MULTIPLY'; pm.inputs[1].default_value = 3
        L.new(bw.outputs[0], pm.inputs[0])
        pr = N.new('ShaderNodeMath'); pr.operation = 'ROUND'; L.new(pm.outputs[0], pr.inputs[0])
        pd = N.new('ShaderNodeMath'); pd.operation = 'DIVIDE'; pd.inputs[1].default_value = 3
        L.new(pr.outputs[0], pd.inputs[0])
        cl = N.new('ShaderNodeClamp'); cl.inputs['Min'].default_value = 0.35; cl.inputs['Max'].default_value = 1.35
        L.new(pd.outputs[0], cl.inputs[0])
        mix = N.new('ShaderNodeMix'); mix.data_type = 'FLOAT'
        mix.inputs['Factor'].default_value = tex_keep
        mix.inputs['A'].default_value = 1.0
        L.new(cl.outputs[0], mix.inputs['B'])
        mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1
        L.new(base, mul.inputs['A'])
        cv = N.new('ShaderNodeCombineColor')
        for i in range(3):
            L.new(mix.outputs['Result'], cv.inputs[i])
        L.new(cv.outputs[0], mul.inputs['B'])
        base = mul.outputs['Result']
    # ---- lighting -> tone bands
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs['Color'].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    tg = N.new('ShaderNodeGroup'); tg.node_tree = _tone_group(look, 'NPR_Tone_' + tag)
    L.new(s2r.outputs['Color'], tg.inputs['Lit'])
    col = N.new('ShaderNodeMix'); col.data_type = 'RGBA'; col.blend_type = 'MULTIPLY'
    col.inputs['Factor'].default_value = 1
    L.new(base, col.inputs['A']); L.new(tg.outputs['Tone'], col.inputs['B'])
    # ---- hatching
    hg = N.new('ShaderNodeGroup'); hg.node_tree = _hatch_group(look, 'NPR_Hatch_' + tag, aspect)
    hg.inputs['Strength'].default_value = hatch
    L.new(tg.outputs['Lum'], hg.inputs['Lum'])
    hm = N.new('ShaderNodeMix'); hm.data_type = 'RGBA'; hm.blend_type = 'MULTIPLY'
    hm.inputs['Factor'].default_value = 1
    L.new(col.outputs['Result'], hm.inputs['A'])
    hc = N.new('ShaderNodeCombineColor')
    for i in range(3):
        L.new(hg.outputs['Fac'], hc.inputs[i])
    L.new(hc.outputs[0], hm.inputs['B'])
    final = hm.outputs['Result']
    # ---- depth haze for backgrounds
    if kind == 'bg':
        cd = N.new('ShaderNodeCameraData')
        mr = N.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = look.haze_near
        mr.inputs['From Max'].default_value = look.haze_far
        mr.inputs['To Max'].default_value = look.haze_max
        L.new(cd.outputs['View Z Depth'], mr.inputs['Value'])
        hz = N.new('ShaderNodeMix'); hz.data_type = 'RGBA'
        L.new(mr.outputs['Result'], hz.inputs['Factor'])
        L.new(final, hz.inputs['A']); hz.inputs['B'].default_value = (*look.haze, 1)
        final = hz.outputs['Result']
    em = N.new('ShaderNodeEmission'); L.new(final, em.inputs['Color'])
    shader = em.outputs[0]
    if alpha_link is not None or alpha_val < 0.999:
        tr = N.new('ShaderNodeBsdfTransparent')
        ms = N.new('ShaderNodeMixShader')
        if alpha_link is not None:
            L.new(alpha_link, ms.inputs['Fac'])
        else:
            ms.inputs['Fac'].default_value = alpha_val
        L.new(tr.outputs[0], ms.inputs[1]); L.new(shader, ms.inputs[2])
        shader = ms.outputs[0]
    for l in list(out.inputs['Surface'].links):
        L.remove(l)
    L.new(shader, out.inputs['Surface'])
    if out.inputs.get('Displacement') and out.inputs['Displacement'].is_linked:
        L.remove(out.inputs['Displacement'].links[0])
    try:
        mat.surface_render_method = 'DITHERED'
    except Exception:
        pass


def toonify_objects(objs, look, kind='char', overrides=None, tag='A', tex_keep=0.45, hatch=1.0,
                    sat=1.35, lift=1.25):
    """overrides: {material name substring: dict(flat=(r,g,b), tex_keep=.., hatch=..)}"""
    done = set()
    overrides = overrides or {}
    for o in objs:
        if o.type != 'MESH':
            continue
        for slot in o.material_slots:
            m = slot.material
            if m is None or m.name in done:
                continue
            kw = dict(flat=None, tex_keep=tex_keep, hatch=hatch, sat=sat, lift=lift)
            for key, ov in overrides.items():
                if key in m.name:
                    kw.update(ov)
            toonify_material(m, look, kind, tag=tag, **kw)
            done.add(m.name)


# ---------------------------------------------------------------- ink lines
def _ink_material(name, color):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        bpy.data.materials.create_gpencil_data(m)
    m.grease_pencil.color = (*color, 1)
    return m


def line_art(coll, name, thickness=4, color=(0.02, 0.015, 0.03), opacity=1.0,
             contour=True, crease=True, crease_deg=140, material_border=True,
             intersection=True, wobble=0.35, inner_only=False, contour_only=False,
             screen_space=False):
    """Grease-pencil Line Art over a collection. Returns the GP object.
    Default = world-space ink (thinner with distance) - the owner picked this look.
    Use two passes per collection: contour_only=True (bold silhouette) and
    inner_only=True (thin folds / features / material borders)."""
    gpd = bpy.data.grease_pencils.new(name)
    gpd.pixel_factor = 1.0
    gpd.stroke_thickness_space = 'SCREENSPACE' if screen_space else 'WORLDSPACE'
    lay = gpd.layers.new('ink')
    lay.use_lights = False
    lay.frames.new(bpy.context.scene.frame_current)
    ink = _ink_material(name + '_ink', color)
    gpd.materials.append(ink)
    ob = bpy.data.objects.new(name, gpd)
    bpy.context.scene.collection.objects.link(ob)
    md = ob.grease_pencil_modifiers.new('lineart', 'GP_LINEART')
    md.source_type = 'COLLECTION'
    md.source_collection = coll
    md.target_layer = 'ink'
    md.target_material = ink
    md.thickness = int(round(thickness))
    md.opacity = opacity
    md.use_contour = contour and not inner_only
    if contour_only:
        crease = material_border = intersection = False
    md.use_loose = False
    md.use_crease = crease
    md.crease_threshold = math.radians(crease_deg)
    md.use_material = material_border
    md.use_intersection = intersection
    md.use_edge_mark = False
    md.use_overlap_edge_type_support = True
    md.use_object_instances = True
    md.use_clip_plane_boundaries = True
    md.chaining_image_threshold = 0.001
    md.smooth_tolerance = 0.0
    if wobble > 0:
        nz = ob.grease_pencil_modifiers.new('wobble', 'GP_NOISE')
        nz.factor = 0.0
        nz.factor_strength = 0.0
        nz.factor_uvs = 0.0
        nz.factor_thickness = wobble
        nz.noise_scale = 0.15
        nz.seed = 3
    return ob


# ---------------------------------------------------------------- world
def world_gradient(top, horizon, ambient, ambient_strength=0.35, horizon_y=0.45, soft=0.35):
    """Camera sees a vertical screen-space gradient; lighting sees a flat ambient."""
    w = bpy.data.worlds.new('NPR_World'); w.use_nodes = True
    bpy.context.scene.world = w
    N, L = w.node_tree.nodes, w.node_tree.links
    N.clear()
    out = N.new('ShaderNodeOutputWorld')
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Window'], sep.inputs[0])
    ramp = N.new('ShaderNodeValToRGB')
    el = ramp.color_ramp.elements
    el[0].position = horizon_y; el[0].color = (*horizon, 1)
    el[1].position = min(1.0, horizon_y + soft); el[1].color = (*top, 1)
    L.new(sep.outputs['Y'], ramp.inputs[0])
    bg_cam = N.new('ShaderNodeBackground'); L.new(ramp.outputs[0], bg_cam.inputs['Color'])
    bg_amb = N.new('ShaderNodeBackground'); bg_amb.inputs['Color'].default_value = (*ambient, 1)
    bg_amb.inputs['Strength'].default_value = ambient_strength
    lp = N.new('ShaderNodeLightPath')
    mx = N.new('ShaderNodeMixShader')
    L.new(lp.outputs['Is Camera Ray'], mx.inputs['Fac'])
    L.new(bg_amb.outputs[0], mx.inputs[1]); L.new(bg_cam.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs['Surface'])
    return w


# ---------------------------------------------------------------- post
def paper_post(src, dst, grain=0.045, vignette=0.22, seed=1):
    """Paper grain + soft edge darkening (numpy, after the render)."""
    from PIL import Image
    im = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
    h, w, _ = im.shape
    rng = np.random.default_rng(seed)
    # paper fibre: coarse + fine noise
    fine = rng.normal(0, 1, (h, w))
    coarse = np.asarray(Image.fromarray((rng.normal(0.5, 0.15, (h // 6 + 1, w // 6 + 1)) * 255)
                                        .clip(0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC),
                        np.float32) / 255 - 0.5
    n = (fine * 0.6 + coarse * 2.0)[..., None]
    im = im * (1 + grain * n)
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / np.sqrt(2)
    im = im * (1 - vignette * np.clip(r - 0.35, 0, 1) ** 1.5 / 0.65 ** 1.5)[..., None]
    Image.fromarray((im.clip(0, 1) * 255).astype(np.uint8)).save(dst)
