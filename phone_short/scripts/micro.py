"""phone_short: the macro / 'inside' sets, each in its own place far from the workshop.
M1 (x=1000): the chip surface - an endless city of switches; violet light carving through a stencil; a giant hair.
M2 (x=2000): the glass surface in the hot salt bath - small particles swapped for bigger ones.
M3 (x=3000): the battery's thin layers - the plastic separator slides in; a hair for scale."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from lib import *

M1 = Vector((1000, 0, 0)); M2 = Vector((2000, 0, 0)); M3 = Vector((3000, 0, 0))


def dome(name, center, r, c_top, c_bot, strength=1.0):
    """inverted sphere backdrop with a vertical gradient (its own 'sky')"""
    o = uv_sphere(name, r, center, seg=48, rings=24)
    for p in o.data.polygons: p.flip()
    m = bpy.data.materials.new(name + 'Mat'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    N.remove(N['Principled BSDF'])
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['Object'], sep.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -r * 0.2; mr.inputs['From Max'].default_value = r * 0.6
    Lk.new(sep.outputs['Z'], mr.inputs['Value'])
    rp = N.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (*c_bot, 1); rp.color_ramp.elements[1].color = (*c_top, 1)
    Lk.new(mr.outputs['Result'], rp.inputs['Fac'])
    e = N.new('ShaderNodeEmission'); e.inputs['Strength'].default_value = strength
    Lk.new(rp.outputs['Color'], e.inputs['Color'])
    # visible to the camera only (doesn't light the set)
    lp = N.new('ShaderNodeLightPath'); mix = N.new('ShaderNodeMixShader'); tr = N.new('ShaderNodeBsdfTransparent')
    Lk.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac']); Lk.new(tr.outputs[0], mix.inputs[1]); Lk.new(e.outputs[0], mix.inputs[2])
    Lk.new(mix.outputs[0], N['Material Output'].inputs['Surface'])
    o.data.materials.append(m)
    o.visible_shadow = False
    return o


def area(name, loc, target, energy, size, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size; l.color = color
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def hair_mat():
    m = bpy.data.materials.new('Hair'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = 0.35; b.inputs['Coat Weight'].default_value = 0.4
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
    wv.inputs['Scale'].default_value = 3.0; wv.inputs['Distortion'].default_value = 6.0; wv.inputs['Detail'].default_value = 3
    Lk.new(tc.outputs['Object'], wv.inputs['Vector'])
    rp = N.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (0.09, 0.05, 0.03, 1); rp.color_ramp.elements[1].color = (0.28, 0.17, 0.09, 1)
    Lk.new(wv.outputs['Fac'], rp.inputs['Fac']); Lk.new(rp.outputs['Color'], b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; Lk.new(wv.outputs['Fac'], bp.inputs['Height'])
    Lk.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def hair(name, r, length, m):
    o = cylinder(name, r, length, m, verts=48)
    o.data.transform(Matrix.Rotation(math.pi / 2, 4, 'Y'))       # axis along X
    return o


# ------------------------------------------------------------------ M1: switch city
def build_m1():
    S = {}
    # ground (silicon)
    gm = mat('SiliconFloor', (0.10, 0.11, 0.15), rough=0.18, metal=0.6)
    g = rbox('M1Floor', 900, 900, 0.5, 1, gm, z0=-0.5); g.location = M1
    # switch blocks: rows of transistors (one block + 2 arrays)
    bmat = bpy.data.materials.new('Switch'); bmat.use_nodes = True; nt = bmat.node_tree; N = nt.nodes; Lk = nt.links
    b = N['Principled BSDF']; b.inputs['Base Color'].default_value = (0.42, 0.45, 0.55, 1)
    b.inputs['Metallic'].default_value = 0.85; b.inputs['Roughness'].default_value = 0.25
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Position'], sep.inputs['Vector'])
    tv = node_val(bmat, 'RowT', 0.0); on = node_val(bmat, 'RowsOn', 0.0)
    # rows light up: a wave travelling along y, on every other row band
    a1 = N.new('ShaderNodeMath'); a1.operation = 'MULTIPLY'; a1.inputs[1].default_value = 0.08; Lk.new(sep.outputs['Y'], a1.inputs[0])
    a2 = N.new('ShaderNodeMath'); a2.operation = 'SUBTRACT'; Lk.new(a1.outputs[0], a2.inputs[0]); Lk.new(tv.outputs[0], a2.inputs[1])
    s = N.new('ShaderNodeMath'); s.operation = 'SINE'; Lk.new(a2.outputs[0], s.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; Lk.new(geo.outputs['Position'], nz.inputs['Vector'])
    ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'; Lk.new(s.outputs[0], ad.inputs[0]); Lk.new(nz.outputs['Fac'], ad.inputs[1])
    gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 1.05; Lk.new(ad.outputs[0], gt.inputs[0])
    mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; Lk.new(gt.outputs[0], mu.inputs[0]); Lk.new(on.outputs[0], mu.inputs[1])
    mu2 = N.new('ShaderNodeMath'); mu2.operation = 'MULTIPLY'; mu2.inputs[1].default_value = 5.0; Lk.new(mu.outputs[0], mu2.inputs[0])
    b.inputs['Emission Color'].default_value = (0.25, 0.85, 1.0, 1)
    Lk.new(mu2.outputs[0], b.inputs['Emission Strength'])
    S['switch_mat'] = bmat
    blk = rbox('SwitchBlock', 1.0, 2.2, 0.9, 0.12, bmat, bevel=0.08)
    a = blk.modifiers.new('ax', 'ARRAY'); a.count = 150; a.relative_offset_displace = (1.8, 0, 0)
    a2m = blk.modifiers.new('ay', 'ARRAY'); a2m.count = 90; a2m.relative_offset_displace = (0, 1.45, 0)
    blk.location = M1 + Vector((-135, -95, 0))
    # gate lines across the rows (the 'wires' between switches)
    lm = mat('Metal1', (0.85, 0.62, 0.35), rough=0.3, metal=1.0)
    ln = rbox('GateLine', 0.35, 290, 0.25, 0.1, lm, bevel=0.05)
    a = ln.modifiers.new('ax', 'ARRAY'); a.count = 150; a.use_relative_offset = False; a.use_constant_offset = True
    a.constant_offset_displace = (1.8, 0, 0)
    ln.location = M1 + Vector((-134.1, 46, 0))
    dome('M1Dome', M1, 600, (0.02, 0.03, 0.08), (0.20, 0.24, 0.36), 1.0)
    S['key'] = area('M1Key', M1 + Vector((-30, -60, 80)), M1, 2.2e5, 60, (0.85, 0.9, 1.0))
    S['fill'] = area('M1Fill', M1 + Vector((60, 40, 40)), M1, 6.0e4, 60, (0.6, 0.7, 1.0))
    # stencil (mask) plate with slots + violet beams (beat 4)
    sm = mat('Stencil', (0.55, 0.57, 0.62), rough=0.3, metal=0.9)
    st = rbox('Stencil', 46, 60, 0.6, 1.0, sm, bevel=0.15)
    apply_mods(st)
    slots = []
    for i in range(6):
        for j in range(5):
            c = rbox(f'Slot{i}_{j}', 1.4, 7.0, 3, 0.4, None, z0=-1)
            c.location = (-15 + i * 6.0, -20 + j * 10.0, 0); slots.append(c)
    for c in slots:
        boolean(st, c); bpy.data.objects.remove(c, do_unlink=True)
    st.location = M1 + Vector((0, 20, 14))
    S['stencil'] = st
    bm_ = emission_mat('Beam', (0.55, 0.15, 1.0), 3.0, alpha=0.45)
    beams = []
    for i in range(6):
        for j in range(5):
            bb = rbox(f'Beam{i}_{j}', 1.3, 6.8, 14.0, 0.3, bm_, z0=0)
            bb.location = M1 + Vector((-15 + i * 6.0, 20 - 20 + j * 10.0, 0.9))
            bb.visible_shadow = False
            beams.append(bb)
    S['beams'] = beams
    # glowing etched spots where the beams hit (on the block tops)
    em = emission_mat('EtchGlow', (0.75, 0.35, 1.0), 0.0)
    glows = []
    for i in range(6):
        for j in range(5):
            gg = rbox(f'Etch{i}_{j}', 1.6, 7.2, 0.06, 0.4, em, z0=0)
            gg.location = M1 + Vector((-15 + i * 6.0, j * 10.0, 0.905)); gg.visible_shadow = False
            glows.append(gg)
    S['etch_mat'] = em; S['etch'] = glows
    S['beam_mat'] = bm_
    l = bpy.data.lights.new('BeamLight', 'AREA'); l.energy = 0; l.size = 40; l.color = (0.6, 0.25, 1.0)
    S['beam_light'] = link(bpy.data.objects.new('BeamLight', l)); S['beam_light'].location = M1 + Vector((0, 20, 13.5))
    # giant hair (70 um vs ~20 nm lines -> shown huge)
    hm = hair_mat(); S['hair_mat'] = hm
    h = hair('HairM1', 9.0, 400, hm); S['hair'] = h
    return S


# ------------------------------------------------------------------ M2: ions in the glass
def build_m2():
    S = {}
    small = mat('SodiumIon', (0.55, 0.62, 0.70), rough=0.25, metal=0.2, coat=0.5)
    big = mat('PotassiumIon', (1.0, 0.62, 0.20), rough=0.25, coat=0.5, emit=(1.0, 0.45, 0.1), estr=0.4)
    frame = mat('SilicaNet', (0.75, 0.85, 0.95), rough=0.05, trans=0.6, ior=1.45)
    dome('M2Dome', M2, 120, (0.45, 0.12, 0.02), (0.08, 0.02, 0.01), 1.0)
    S['key'] = area('M2Key', M2 + Vector((-8, -14, 16)), M2, 6.0e3, 10, (1.0, 0.85, 0.7))
    S['fill'] = area('M2Fill', M2 + Vector((10, 6, 8)), M2, 2.5e3, 10, (1.0, 0.5, 0.2))
    # glass network: a grid of silica nodes (small clear spheres) with sodium in the gaps; top surface z=0
    nx, ny, nz = 9, 9, 4
    sp = 1.6
    nodes = []
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                o = uv_sphere(f'Si{i}_{j}_{k}', 0.33, M2 + Vector(((i - nx / 2 + 0.5) * sp, (j - ny / 2 + 0.5) * sp, -k * sp - 0.4)), frame, 16, 8)
                nodes.append(o)
    # sodium ions in the top layer gaps (they leave), potassium arrives
    rnd = random.Random(2)
    S['na'] = []; S['k'] = []
    for i in range(nx - 1):
        for j in range(ny - 1):
            p = M2 + Vector(((i - nx / 2 + 1) * sp, (j - ny / 2 + 1) * sp, -0.4 - 0.15))
            na = uv_sphere(f'Na{i}_{j}', 0.42, p, small, 20, 10)
            kk = uv_sphere(f'K{i}_{j}', 0.62, p + Vector((rnd.uniform(-2, 2), rnd.uniform(-2, 2), 6 + rnd.uniform(0, 3))), big, 20, 10)
            S['na'].append((na, p)); S['k'].append((kk, p, kk.location.copy(), rnd.uniform(0, 0.6)))
    # deeper sodium (stays)
    for i in range(nx - 1):
        for j in range(ny - 1):
            for k in (1, 2):
                uv_sphere(f'NaD{i}_{j}_{k}', 0.42, M2 + Vector(((i - nx / 2 + 1) * sp, (j - ny / 2 + 1) * sp, -0.4 - 0.15 - k * sp)), small, 16, 8)
    S['frame_mat'] = frame
    return S


# ------------------------------------------------------------------ M3: battery layers
def build_m3():
    S = {}
    dome('M3Dome', M3, 120, (0.06, 0.07, 0.09), (0.20, 0.22, 0.26), 1.0)
    S['key'] = area('M3Key', M3 + Vector((-6, -18, 10)), M3, 7.0e3, 12, (1.0, 0.95, 0.9))
    S['rim'] = area('M3Rim', M3 + Vector((8, 14, 6)), M3, 3.0e3, 10, (0.7, 0.8, 1.0))
    # stack (side view along -y): from bottom: copper foil, anode (black), [gap for separator], cathode (dark grey), aluminium foil
    cu = mat('CuFoil', (0.95, 0.52, 0.33), rough=0.25, metal=1.0)
    an = mat('Anode', (0.03, 0.03, 0.035), rough=0.75)
    ca = mat('Cathode', (0.22, 0.22, 0.24), rough=0.7)
    al = mat('AlFoil', (0.80, 0.81, 0.83), rough=0.25, metal=1.0)
    sep = mat('Separator', (0.95, 0.96, 1.0), rough=0.15, trans=0.75, ior=1.4)
    for p in (an, ca):   # grainy look
        nt = p.node_tree; N = nt.nodes; nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 25
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], N['Principled BSDF'].inputs['Normal'])
    Wd, Dp = 40.0, 12.0
    z = 0.0
    S['layers'] = []
    for name, m, h in [('Cu', cu, 0.35), ('An', an, 1.6)]:
        o = rbox('L' + name, Wd, Dp, h, 0.05, m, bevel=0.03, z0=0); o.location = M3 + Vector((0, 0, z)); z += h
        S['layers'].append(o)
    S['gap_z'] = z
    z += 0.70                                     # room for the separator
    for name, m, h in [('Ca', ca, 1.6), ('Al', al, 0.35)]:
        o = rbox('L' + name, Wd, Dp, h, 0.05, m, bevel=0.03, z0=0); o.location = M3 + Vector((0, 0, z)); z += h
        S['layers'].append(o)
    S['top_z'] = z
    # the plastic separator (thinner than a hair) - slides in along x
    so = rbox('LSep', Wd, Dp, 0.30, 0.05, sep, bevel=0.03, z0=0)
    so.location = M3 + Vector((-Wd - 2, 0, S['gap_z'] + 0.20)); S['sep'] = so; S['sep_rest'] = M3 + Vector((0, 0, S['gap_z'] + 0.20))
    # resting supports so the upper layers don't float: thin spacer ribs at the far edge (hidden behind)
    hm = hair_mat()
    h = hair('HairM3', 0.55, 160, hm)          # diameter 1.1 vs separator 0.30 -> ~3.5x thicker
    S['hair'] = h
    return S
