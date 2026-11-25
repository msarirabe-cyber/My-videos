"""Illustrated graphic-novel look (styles/illustrated/STYLE.md) for EEVEE.
toonify(mat)  : 3-tone constant ramp + screen-space hatching in the shadow band
lineart(...)  : Grease Pencil Line Art outlines (thick silhouettes, thin creases)
"""
import bpy

WARM = (1.0, 0.86, 0.70)
COOL = (0.42, 0.48, 0.85)


def _base_color_socket(nt):
    """returns (node_socket_or_None, rgba_default) for the material's base colour"""
    for n in nt.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            s = n.inputs['Base Color']
            if s.is_linked:
                return s.links[0].from_socket, None, n
            return None, tuple(s.default_value), n
    return None, (0.6, 0.6, 0.6, 1), None


def toonify(m, color=None, hatch=True, background=False, alpha=None, emission=0.0, skin=False):
    """Replace the material's shading with the flat 3-tone look, keeping its colour/texture."""
    if m is None:
        return
    m.use_nodes = True
    nt = m.node_tree
    src, rgba, bsdf = _base_color_socket(nt)
    alpha_src = None
    if bsdf is not None and bsdf.inputs['Alpha'].is_linked:
        alpha_src = bsdf.inputs['Alpha'].links[0].from_socket
    if color is not None:
        src, rgba = None, (*color[:3], 1)
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL']
    out = out[0] if out else nt.nodes.new('ShaderNodeOutputMaterial')
    for n in list(nt.nodes):           # remove everything but texture inputs feeding the colour
        if n.type in ('BSDF_PRINCIPLED', 'BSDF_DIFFUSE', 'EMISSION', 'MIX_SHADER', 'ADD_SHADER',
                      'NORMAL_MAP', 'BUMP', 'BSDF_TRANSPARENT'):
            nt.nodes.remove(n)
    L = nt.links
    # flatten the texture: posterize-ish (keep hue, lower detail)
    if src is not None:
        hsv = nt.nodes.new('ShaderNodeHueSaturation')
        hsv.inputs['Saturation'].default_value = 1.15
        L.new(src, hsv.inputs['Color'])
        col = hsv.outputs['Color']
    else:
        rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = rgba
        col = rgb.outputs[0]
    diff = nt.nodes.new('ShaderNodeBsdfDiffuse')
    diff.inputs['Color'].default_value = (1, 1, 1, 1)
    s2r = nt.nodes.new('ShaderNodeShaderToRGB')
    L.new(diff.outputs[0], s2r.inputs[0])
    bw = nt.nodes.new('ShaderNodeRGBToBW'); L.new(s2r.outputs['Color'], bw.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.interpolation = 'CONSTANT'
    soft = 0.75 if background else 1.0
    cr.elements[0].position = 0.0;  cr.elements[0].color = (*[c * (0.32 + 0.2 * (1 - soft)) for c in COOL], 1)
    cr.elements[1].position = 0.10; cr.elements[1].color = (*[0.55 + 0.1 * c for c in COOL], 1)
    e = cr.elements.new(0.40); e.color = (*WARM, 1)
    e = cr.elements.new(0.85); e.color = (1.12, 1.02, 0.9, 1)
    if skin:
        cr.interpolation = 'EASE'
        while len(cr.elements) > 2:
            cr.elements.remove(cr.elements[-1])
        cr.elements[0].position = 0.12; cr.elements[0].color = (0.80, 0.72, 0.86, 1)
        cr.elements[1].position = 0.22; cr.elements[1].color = (*WARM, 1)
    L.new(bw.outputs[0], ramp.inputs[0])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    L.new(col, mul.inputs['A']); L.new(ramp.outputs[0], mul.inputs['B'])
    shade = mul.outputs['Result']
    if hatch:
        # screen-space diagonal ink lines, only in the shadow band(s)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = 0.785
        mp.inputs['Scale'].default_value = (1.0, 1.778, 1)
        L.new(tc.outputs['Window'], mp.inputs['Vector'])
        wave = nt.nodes.new('ShaderNodeTexWave'); wave.inputs['Scale'].default_value = 140 if not background else 110
        wave.wave_profile = 'SIN'
        L.new(mp.outputs[0], wave.inputs['Vector'])
        lines = nt.nodes.new('ShaderNodeMath'); lines.operation = 'GREATER_THAN'
        lines.inputs[1].default_value = 0.72
        L.new(wave.outputs['Fac'], lines.inputs[0])
        mask = nt.nodes.new('ShaderNodeMath'); mask.operation = 'LESS_THAN'; mask.inputs[1].default_value = 0.40
        L.new(bw.outputs[0], mask.inputs[0])
        k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; L.new(lines.outputs[0], k.inputs[0]); L.new(mask.outputs[0], k.inputs[1])
        amt = nt.nodes.new('ShaderNodeMath'); amt.operation = 'MULTIPLY'; amt.inputs[1].default_value = 0.6 if not background else 0.3
        L.new(k.outputs[0], amt.inputs[0])
        h = nt.nodes.new('ShaderNodeMix'); h.data_type = 'RGBA'; h.blend_type = 'MIX'
        h.inputs['B'].default_value = (0.03, 0.03, 0.08, 1)
        L.new(amt.outputs[0], h.inputs['Factor']); L.new(shade, h.inputs['A'])
        shade = h.outputs['Result']
    em = nt.nodes.new('ShaderNodeEmission'); L.new(shade, em.inputs['Color'])
    em.inputs['Strength'].default_value = 1.0
    final = em.outputs[0]
    if emission > 0:
        e2 = nt.nodes.new('ShaderNodeEmission'); L.new(col, e2.inputs['Color']); e2.inputs['Strength'].default_value = emission
        add = nt.nodes.new('ShaderNodeAddShader'); L.new(final, add.inputs[0]); L.new(e2.outputs[0], add.inputs[1]); final = add.outputs[0]
    if alpha is not None or alpha_src is not None:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mx = nt.nodes.new('ShaderNodeMixShader')
        if alpha_src is not None and alpha is None:
            L.new(alpha_src, mx.inputs['Fac'])
        else:
            mx.inputs['Fac'].default_value = alpha
        L.new(tr.outputs[0], mx.inputs[1]); L.new(final, mx.inputs[2]); final = mx.outputs[0]
        m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
        try:
            m.surface_render_method = 'BLENDED' if alpha is not None else 'DITHERED'
        except Exception:
            pass
    L.new(final, out.inputs['Surface'])
    return m


def toonify_objects(objs, **kw):
    done = set()
    for o in objs:
        if o.type != 'MESH':
            continue
        for s in o.material_slots:
            if s.material and s.material.name not in done and not s.material.get('no_toon'):
                done.add(s.material.name)
                k = dict(kw)
                if any(x in s.material.name for x in ('Skin', 'Body', 'Eye', 'Teeth')):
                    k['hatch'] = False          # clean faces: no hatch lines on skin
                    k['skin'] = True
                toonify(s.material, **k)


def gp_material(name, color=(0, 0, 0, 1)):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if not m.is_grease_pencil:
        bpy.data.materials.create_gpencil_data(m)
    m.grease_pencil.color = color
    return m


def lineart(name, collection=None, thickness=4, crease=140, opacity=1.0, scene=None, intersection=True):
    """Grease-pencil Line Art over a collection (or the whole scene)."""
    scene = scene or bpy.context.scene
    gp = bpy.data.grease_pencils.new(name)
    lay = gp.layers.new('ink'); lay.frames.new(scene.frame_start)
    gp.stroke_thickness_space = 'SCREENSPACE'
    ob = bpy.data.objects.new(name, gp); scene.collection.objects.link(ob)
    mat = gp_material(name + '_ink'); gp.materials.append(mat)
    md = ob.grease_pencil_modifiers.new('LineArt', 'GP_LINEART')
    if collection is None:
        md.source_type = 'SCENE'
    else:
        md.source_type = 'COLLECTION'; md.source_collection = collection
    md.target_layer = 'ink'; md.target_material = mat
    md.thickness = thickness; md.opacity = opacity
    md.use_crease = True; md.crease_threshold = __import__('math').radians(crease)
    md.use_material = True; md.use_intersection = intersection; md.use_contour = True
    md.use_loose = False
    for a, v in (('use_clip_plane_boundaries', True), ('use_image_boundary_trimming', True), ('use_overlap_edge_type_support', False)):
        if hasattr(md, a):
            setattr(md, a, v)
    try:
        md.use_back_face_culling = False      # single-sided walls must still hide lines behind them
    except Exception:
        pass
    return ob
