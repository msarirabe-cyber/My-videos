"""Shot 8 (space pull-out on "one in twenty four million"): a procedural Earth under the square, a cloud shell with a gap
over the square, a thin blue atmosphere rim, and a world that fades from daylight sky to black with stars as the
camera climbs. A small warm light dot marks the square from 14.2 s (the one subscriber in 24 million).
The Earth is scaled down (radius R) so the climb fits in one second; its top touches z=0 at the square."""
import bpy, math
from mathutils import Vector
import om_common as C

R = 2500.0


def _mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree.nodes, m.node_tree.links


def earth():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=R, location=(0, 0, -R - 0.6))
    e = bpy.context.object; e.name = 'earth'; bpy.ops.object.shade_smooth()
    m, N, L = _mat('earth'); b = N['Principled BSDF']; b.inputs['Roughness'].default_value = 0.8
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2
    nz.inputs['Detail'].default_value = 12; nz.inputs['Roughness'].default_value = 0.6; nz.noise_dimensions = '3D'
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / R,) * 3
    L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs[0], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); e_ = cr.color_ramp.elements
    e_[0].position = 0.50; e_[0].color = (0.01, 0.06, 0.20, 1)                      # deep ocean
    e_[1].position = 0.56; e_[1].color = (0.20, 0.30, 0.12, 1)                      # land
    x = e_.new(0.53); x.color = (0.03, 0.14, 0.33, 1)                                  # shallow water
    y = e_.new(0.66); y.color = (0.42, 0.36, 0.22, 1)                                  # dry land
    L.new(nz.outputs['Fac'], cr.inputs['Fac'])
    # the land round the square is land (not sea): mix to a grey-green town colour within ~1.2 km of the top
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = R * 0.89; mr.inputs['From Max'].default_value = R * 0.97
    L.new(sep.outputs['Z'], mr.inputs['Value'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['B'].default_value = (0.32, 0.33, 0.27, 1)
    L.new(mr.outputs['Result'], mx.inputs['Factor']); L.new(cr.outputs['Color'], mx.inputs['A'])
    # seen from the dive the land round the square reads as town from above: blocks of roofs with streets between
    bk = N.new('ShaderNodeTexBrick'); bk.offset = 0.5; bk.squash = 1.0
    bk.inputs['Scale'].default_value = 0.035; bk.inputs['Mortar Size'].default_value = 0.05
    bk.inputs['Mortar Smooth'].default_value = 0.05; bk.inputs['Bias'].default_value = 0.0
    bk.inputs['Color1'].default_value = (0.075, 0.075, 0.072, 1); bk.inputs['Color2'].default_value = (0.105, 0.095, 0.088, 1)
    bk.inputs['Mortar'].default_value = (0.045, 0.045, 0.048, 1)
    L.new(tc.outputs['Object'], bk.inputs['Vector'])
    rn = N.new('ShaderNodeTexNoise'); rn.inputs['Scale'].default_value = 0.08; rn.inputs['Detail'].default_value = 4
    L.new(tc.outputs['Object'], rn.inputs['Vector'])
    rm = N.new('ShaderNodeMix'); rm.data_type = 'RGBA'; rm.blend_type = 'OVERLAY'; rm.inputs['Factor'].default_value = 0.35
    L.new(bk.outputs['Color'], rm.inputs['A']); L.new(rn.outputs['Color'], rm.inputs['B'])
    L.new(rm.outputs['Result'], mx.inputs['B'])
    L.new(mx.outputs['Result'], b.inputs['Base Color'])
    e.data.materials.append(m)
    # make sure the square itself is land (the paving sits on it): a soft green-grey disc round the top
    return e


def clouds():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=80, radius=R + 40, location=(0, 0, -R - 0.6))
    c = bpy.context.object; c.name = 'clouds'; bpy.ops.object.shade_smooth()
    m, N, L = _mat('clouds'); out = N['Material Output']; N.remove(N['Principled BSDF'])
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / R,) * 3
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5.0; nz.inputs['Detail'].default_value = 10
    L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs[0], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.52; cr.color_ramp.elements[1].position = 0.68
    L.new(nz.outputs['Fac'], cr.inputs['Fac'])
    # gap over the square: alpha fades to 0 within ~420 m of the top
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    gap = N.new('ShaderNodeMapRange'); gap.inputs['From Min'].default_value = R - 60; gap.inputs['From Max'].default_value = R - 25
    gap.inputs['To Min'].default_value = 1.0; gap.inputs['To Max'].default_value = 0.0
    L.new(sep.outputs['Z'], gap.inputs['Value'])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    L.new(cr.outputs['Color'], mul.inputs[0]); L.new(gap.outputs['Result'], mul.inputs[1])
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs['Color'].default_value = (0.95, 0.95, 0.95, 1)
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    L.new(mul.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(dif.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0]); c.data.materials.append(m)
    c.visible_shadow = False
    return c


def atmosphere():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=R * 1.025, location=(0, 0, -R - 0.6))
    a = bpy.context.object; a.name = 'atmosphere'; bpy.ops.object.shade_smooth()
    m, N, L = _mat('atmosphere'); out = N['Material Output']; N.remove(N['Principled BSDF'])
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 3.0
    L.new(lw.outputs['Facing'], pw.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.3, 0.55, 1.0, 1); em.inputs['Strength'].default_value = 1.5
    tr = N.new('ShaderNodeBsdfTransparent'); ad = N.new('ShaderNodeAddShader'); mx = N.new('ShaderNodeMixShader')
    L.new(pw.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0]); a.data.materials.append(m)
    a.visible_shadow = False; a.visible_diffuse = False; a.visible_glossy = False
    m.surface_render_method = 'BLENDED' if hasattr(m, 'surface_render_method') else None
    return a


def space_world(sc, t0, t1):
    """mix the daylight sky into black with stars between frames t0..t1 (camera ray stars, not baked into a sphere)"""
    w = sc.world; nt = w.node_tree; N = nt.nodes; L = nt.links
    bg = N['Background']; out = N['World Output']
    lp = N.new('ShaderNodeLightPath')
    tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 420
    vo.feature = 'F1'; L.new(tc.outputs['Generated'], vo.inputs['Vector'])
    st = N.new('ShaderNodeMapRange'); st.inputs['From Min'].default_value = 0.0; st.inputs['From Max'].default_value = 0.035
    st.inputs['To Min'].default_value = 3.0; st.inputs['To Max'].default_value = 0.0
    L.new(vo.outputs['Distance'], st.inputs['Value'])
    cut = N.new('ShaderNodeMath'); cut.operation = 'POWER'; cut.inputs[1].default_value = 4.0
    L.new(st.outputs['Result'], cut.inputs[0])
    sbg = N.new('ShaderNodeBackground'); L.new(cut.outputs[0], sbg.inputs['Strength'])
    sbg.inputs['Color'].default_value = (1, 1, 1, 1)
    # stars only to the camera; lighting from the sky goes away too (the sun lamp still lights the Earth)
    cam_only = N.new('ShaderNodeMixShader'); blk = N.new('ShaderNodeBackground'); blk.inputs['Strength'].default_value = 0.0
    L.new(lp.outputs['Is Camera Ray'], cam_only.inputs[0]); L.new(blk.outputs[0], cam_only.inputs[1]); L.new(sbg.outputs[0], cam_only.inputs[2])
    mx = N.new('ShaderNodeMixShader'); mx.name = 'to_space'
    L.new(bg.outputs[0], mx.inputs[1]); L.new(cam_only.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    return mx


def key_space(mx, keys):
    for f, v in keys:
        mx.inputs[0].default_value = v; mx.inputs[0].keyframe_insert('default_value', frame=f)


def light_dot(at=(0, 0, 4.0)):
    """the warm dot on the square seen from space (a small emissive ball that grows with the camera height)"""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.0, location=at)
    d = bpy.context.object; d.name = 'you_dot'
    m, N, L = _mat('you_dot'); out = N['Material Output']; N.remove(N['Principled BSDF'])
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.82, 0.35, 1); em.inputs['Strength'].default_value = 120
    L.new(em.outputs[0], out.inputs[0]); d.data.materials.append(m)
    d.visible_shadow = False; d.visible_diffuse = False; d.visible_glossy = False
    return d
