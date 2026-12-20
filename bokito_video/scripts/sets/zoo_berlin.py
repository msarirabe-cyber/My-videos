"""Bokito video - SET zoo_berlin: Berlin Zoo gorilla house, 1996 (indoor). Baby Bokito is born here.

build(origin=(x, y, z)) -> dict. Local layout (metres, Z up; the visitors/camera side is -Y):
  enclosure   x -5.5..5.5, y 0.2..8.5, floor z = 0 (concrete slab covered with straw), ceiling z = 5.5 with two
              skylights (x -3.4..-0.9 and 0.9..3.4, y 3.0..6.0); walls: cream ceramic tiles to 2.4 m, warm plaster above.
  glass front y -0.15..0.2 wall line: concrete kerb z 0..0.45, three thick (6 cm) laminated panes (front face
              y = -0.03) between dark steel mullions at x = +-1.75 and +-5.3; centre pane x -1.75..1.75, z 0.45..2.75;
              concrete lintel above.
  visitors'   y -3.2..-0.15, x -8..8, dark slate floor z = 0, ceiling z = 2.9 (dim downlights), dark green-grey
  corridor    back wall with a wooden handrail (z 0.9) on steel brackets.
  furniture   log climbing frame (4 posts, 2 beam levels, a diagonal, 2 hanging ropes) at x -4.6..-1.7, y 4.6..7.8;
              plank sleeping shelf on the right wall y 4.2..7.4, z 1.6; closed steel keeper hatch in the back wall at x 3.6.
              The nest (a shallow straw ring, r 1.1) is at (0, 2.5); the space round it and the view from the glass
              to it are kept clear.
Anchors (world): nest, glass_center, visitor_spot, glass (the centre pane object); also glass_panes (all three),
floor_objects (meshes a character may touch), corridor_floor, frame_logs.
look(scene): world sky + sun (for the skylights), AgX Medium High Contrast. Nothing scene-wide is set in build().
"""
import bpy, math, random, sys, os
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import zoo_kit as K
B = K.B

X0, X1 = -5.5, 5.5          # enclosure inner walls
YB = 8.5                    # back wall inner face
HC = 5.5                    # enclosure ceiling height
YG = -0.03                  # glass front face
GT = 0.06                   # glass thickness
GZ0, GZ1 = 0.45, 2.75       # glass bottom/top
MUL = (-5.3, -1.75, 1.75, 5.3)
CY0 = -3.2; CX0, CX1 = -8.0, 8.0; CH = 2.9   # corridor
NEST = (0.0, 2.5)
SKY = ((-3.4, -0.9), (0.9, 3.4)); SKY_Y = (3.0, 6.0)


# ---------------------------------------------------------------- materials
def tile_material(name='zb_tiles', col=(0.50, 0.45, 0.36), size=0.2):
    """glazed square ceramic tiles 15 x 15 cm, light grout, a little grime toward the floor"""
    m, nt, b = K.new_mat(name)
    tc = K.node(nt, 'ShaderNodeTexCoord'); P = tc.outputs['Object']
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(P, sep.inputs[0])
    uvx = K.math_(nt, 'ADD', sep.outputs['X'], sep.outputs['Y'])          # walls run along X or Y: one coordinate works for both
    cb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(uvx, cb.inputs[0]); nt.links.new(sep.outputs['Z'], cb.inputs[1])
    br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.0; br.inputs['Scale'].default_value = 1.0
    br.inputs['Brick Width'].default_value = size; br.inputs['Row Height'].default_value = size; br.inputs['Mortar Size'].default_value = 0.0035
    br.inputs['Mortar Smooth'].default_value = 0.3; br.inputs['Bias'].default_value = 0.0
    br.inputs['Color1'].default_value = (*col, 1); br.inputs['Color2'].default_value = (*[c * 0.94 for c in col], 1)
    br.inputs['Mortar'].default_value = (0.42, 0.40, 0.36, 1)
    nt.links.new(cb.outputs[0], br.inputs['Vector'])
    nz = K.node(nt, 'ShaderNodeTexNoise', Scale=3.0, Detail=6.0); nt.links.new(P, nz.inputs['Vector'])
    low = K.math_(nt, 'SUBTRACT', 1.0, K.math_(nt, 'MULTIPLY', sep.outputs['Z'], 1.1), clamp=True)
    c = K.mixc(nt, br.outputs['Color'], (0.22, 0.18, 0.12), K.math_(nt, 'MULTIPLY', low, K.math_(nt, 'MULTIPLY', nz.outputs['Fac'], 1.1), clamp=True))
    st = nt.nodes.new('ShaderNodeTexNoise'); st.inputs['Scale'].default_value = 1.0; st.inputs['Detail'].default_value = 6.0
    smp = nt.nodes.new('ShaderNodeMapping'); smp.inputs['Scale'].default_value = (7.0, 7.0, 0.4); nt.links.new(P, smp.inputs[0]); nt.links.new(smp.outputs[0], st.inputs['Vector'])
    c = K.mixc(nt, c, (0.25, 0.21, 0.15), K.math_(nt, 'MULTIPLY', K.math_(nt, 'SUBTRACT', st.outputs['Fac'], 0.5), 1.4, clamp=True))
    nt.links.new(c, b.inputs['Base Color'])
    # glaze: glossy tile faces, matte grout
    nt.links.new(K.math_(nt, 'ADD', 0.16, K.math_(nt, 'MULTIPLY', br.outputs['Fac'], 0.6)), b.inputs['Roughness'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.002
    nt.links.new(K.math_(nt, 'SUBTRACT', 1.0, br.outputs['Fac']), bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


def plaster_material(name, col, rough=0.9):
    m, nt, b = K.new_mat(name)
    tc = K.node(nt, 'ShaderNodeTexCoord'); P = tc.outputs['Object']
    nz = K.node(nt, 'ShaderNodeTexNoise', Scale=1.2, Detail=5.0); nt.links.new(P, nz.inputs['Vector'])
    fn = K.node(nt, 'ShaderNodeTexNoise', Scale=90.0, Detail=4.0); nt.links.new(P, fn.inputs['Vector'])
    c = K.mixc(nt, col, tuple(x * 0.85 for x in col), nz.outputs['Fac'])
    nt.links.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15; bp.inputs['Distance'].default_value = 0.002
    nt.links.new(fn.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


def slate_floor_material():
    """dark slate tiles 40 x 40 cm, satin, for the visitors' corridor"""
    m, nt, b = K.new_mat('zb_corridor_floor')
    tc = K.node(nt, 'ShaderNodeTexCoord'); P = tc.outputs['Object']
    br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.0; br.inputs['Scale'].default_value = 1.0
    br.inputs['Brick Width'].default_value = 0.4; br.inputs['Row Height'].default_value = 0.4; br.inputs['Mortar Size'].default_value = 0.003
    br.inputs['Color1'].default_value = (0.045, 0.045, 0.048, 1); br.inputs['Color2'].default_value = (0.06, 0.058, 0.06, 1)
    br.inputs['Mortar'].default_value = (0.02, 0.02, 0.02, 1); nt.links.new(P, br.inputs['Vector'])
    nz = K.node(nt, 'ShaderNodeTexNoise', Scale=6.0, Detail=10.0); nt.links.new(P, nz.inputs['Vector'])
    nt.links.new(K.mixc(nt, br.outputs['Color'], nz.outputs['Color'], 0.12, 'OVERLAY'), b.inputs['Base Color'])
    nt.links.new(K.math_(nt, 'ADD', 0.32, K.math_(nt, 'MULTIPLY', nz.outputs['Fac'], 0.2)), b.inputs['Roughness'])
    return m


def slab_material():
    """old concrete floor under the straw (dirty, a few damp patches)"""
    m, nt, b = K.new_mat('zb_floor_slab')
    tc = K.node(nt, 'ShaderNodeTexCoord'); P = tc.outputs['Object']
    nz = K.node(nt, 'ShaderNodeTexNoise', Scale=1.5, Detail=8.0); nt.links.new(P, nz.inputs['Vector'])
    fn = K.node(nt, 'ShaderNodeTexNoise', Scale=40.0, Detail=6.0); nt.links.new(P, fn.inputs['Vector'])
    c = K.mixc(nt, (0.22, 0.19, 0.14), (0.33, 0.28, 0.2), nz.outputs['Fac'])
    c = K.mixc(nt, c, fn.outputs['Color'], 0.1, 'OVERLAY')
    nt.links.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
    return m


def rope_material():
    m, nt, b = K.new_mat('zb_rope')
    tc = K.node(nt, 'ShaderNodeTexCoord')
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'
    wv.inputs['Scale'].default_value = 18.0; wv.inputs['Distortion'].default_value = 1.5
    nt.links.new(tc.outputs['UV'], wv.inputs['Vector'])
    nt.links.new(K.mixc(nt, (0.30, 0.24, 0.15), (0.48, 0.40, 0.27), wv.outputs['Fac']), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.9
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.8
    nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


# ---------------------------------------------------------------- pieces
def floor_and_straw():
    """enclosure floor: a gently uneven straw bed mesh (z ~ 0..2 cm) with the nest ring at NEST; straw instanced on top.
    'straw_w' thins the straw toward the walls/kerb so the concrete shows at the edges, like a real bedded floor."""
    nx, ny = 88, 66; xs0, xs1, ys0, ys1 = X0, X1, 0.2, YB
    verts, faces, wts = [], [], []
    def hgt(x, y):
        d = math.hypot(x - NEST[0], y - NEST[1])
        ring = 0.16 * math.exp(-((d - 0.95) / 0.32) ** 2) + 0.05 * math.exp(-(d / 0.6) ** 2)   # raised rim, shallow hollow
        bumps = 0.012 * (1 + K.noise.noise(Vector((x * 1.3, y * 1.3, 2.0))))
        return ring + bumps
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = xs0 + (xs1 - xs0) * i / nx; y = ys0 + (ys1 - ys0) * j / ny
            verts.append((x, y, hgt(x, y)))
            edge = min(x - X0, X1 - x, YB - y, y - 0.2)
            w = K.smoothstep(0.22, 0.7, edge) * (0.75 + 0.25 * K.noise.noise(Vector((x * 0.8, y * 0.8, 5.0))))
            d = math.hypot(x - NEST[0], y - NEST[1])
            w = min(1.6, w + 0.6 * math.exp(-((d - 0.9) / 0.5) ** 2))       # thicker straw on the nest rim
            wts.append(max(0.0, w))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    bed = K.mesh_obj('zb_straw_bed', verts, faces)
    at = bed.data.attributes.new('straw_w', 'FLOAT', 'POINT')
    for k, w in enumerate(wts): at.data[k].value = w
    # bed surface itself: matted straw colour (what shows between the stalks)
    m, nt, b = K.new_mat('zb_straw_bed')
    tc = K.node(nt, 'ShaderNodeTexCoord'); mp = K.node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 6, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    nz = K.node(nt, 'ShaderNodeTexNoise', Scale=14.0, Detail=10.0, Roughness=0.7); nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    aw = nt.nodes.new('ShaderNodeAttribute'); aw.attribute_name = 'straw_w'
    straw = K.mixc(nt, (0.30, 0.22, 0.10), (0.52, 0.40, 0.18), nz.outputs['Fac'])
    conc = K.mixc(nt, (0.2, 0.18, 0.14), (0.28, 0.25, 0.2), nz.outputs['Fac'])
    nt.links.new(K.mixc(nt, conc, straw, K.math_(nt, 'MULTIPLY', aw.outputs['Fac'], 2.5, clamp=True)), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.8
    bed.data.materials.append(m)
    K.straw_scatter(bed, density=2200.0, layers=((0.0, 1.0), (0.010, 0.85), (0.020, 0.6), (0.032, 0.35)), weight_attr='straw_w')
    slab = K.box('zb_floor_slab', X0 - 0.3, X1 + 0.3, -0.15, YB + 0.3, -0.3, -0.002, mat=slab_material(), bev=0)
    return bed, slab


def shell(conc):
    tiles = tile_material(); plaster = plaster_material('zb_plaster', (0.40, 0.35, 0.28))
    ceil_m = plaster_material('zb_ceiling', (0.55, 0.53, 0.5))
    T = 0.3
    objs = []
    # back + side walls, tiled lower band (2.4 m) and plaster above
    for nm, x0, x1, y0, y1 in (('zb_wall_back', X0 - T, X1 + T, YB, YB + T), ('zb_wall_left', X0 - T, X0, 0.2, YB),
                               ('zb_wall_right', X1, X1 + T, 0.2, YB)):
        objs.append(K.box(nm + '_tiles', x0, x1, y0, y1, -0.002, 2.4, mat=tiles, bev=0))
        objs.append(K.box(nm + '_upper', x0, x1, y0, y1, 2.4, HC, mat=plaster, bev=0))
    # ceiling slab with two skylight openings
    (a0, a1), (b0, b1) = SKY; y0, y1 = SKY_Y
    boxes = [(X0 - T, X1 + T, -0.15, y0, HC, HC + 0.35), (X0 - T, X1 + T, y1, YB + T, HC, HC + 0.35),
             (X0 - T, a0, y0, y1, HC, HC + 0.35), (a1, b0, y0, y1, HC, HC + 0.35), (b1, X1 + T, y0, y1, HC, HC + 0.35)]
    ceil = B.boxes_obj('zb_ceiling', boxes); ceil.data.materials.append(ceil_m); objs.append(ceil)
    # skylight upstands, steel glazing bars and glass on top
    steel = B.steel_material(); sky_glass, _ = K.glass_material('zb_skylight_glass', smudge=0.05)
    sky = []
    for (s0, s1) in SKY:
        up = B.boxes_obj('zb_skylight_curb', [(s0 - 0.12, s0, y0, y1, HC + 0.35, HC + 0.8), (s1, s1 + 0.12, y0, y1, HC + 0.35, HC + 0.8),
                                             (s0 - 0.12, s1 + 0.12, y0 - 0.12, y0, HC + 0.35, HC + 0.8), (s0 - 0.12, s1 + 0.12, y1, y1 + 0.12, HC + 0.35, HC + 0.8)])
        up.data.materials.append(ceil_m); objs.append(up)
        g = K.box('zb_skylight_pane', s0 - 0.06, s1 + 0.06, y0 - 0.06, y1 + 0.06, HC + 0.8, HC + 0.812, mat=sky_glass, bev=0); sky.append(g)
        for k in range(1, 4):
            yy = y0 + (y1 - y0) * k / 4
            objs.append(K.box('zb_skylight_bar', s0, s1, yy - 0.025, yy + 0.025, HC + 0.74, HC + 0.8, mat=steel, bev=0.004))
    # front wall: kerb, mullions, lintel (enclosure side tiled/plaster like the room; corridor side dark)
    corr_wall = plaster_material('zb_corridor_wall', (0.10, 0.12, 0.11), rough=0.85)
    objs.append(K.box('zb_kerb', X0 - T, X1 + T, -0.15, 0.2, -0.002, GZ0, mat=conc, bev=0.012))
    objs.append(K.box('zb_lintel', X0 - T, X1 + T, -0.15, 0.2, GZ1, CH, mat=conc, bev=0.012))
    objs.append(K.box('zb_front_upper', X0 - T, X1 + T, 0.0, 0.2, CH, HC, mat=plaster, bev=0))
    objs.append(K.box('zb_front_end_l', X0 - T, MUL[0] - 0.06, -0.15, 0.2, GZ0, GZ1, mat=conc, bev=0.012))
    objs.append(K.box('zb_front_end_r', MUL[3] + 0.06, X1 + T, -0.15, 0.2, GZ0, GZ1, mat=conc, bev=0.012))
    frame_m = B.paint_material('zb_frame_paint', (0.035, 0.04, 0.042), wear=0.2)
    for mx in MUL:
        objs.append(K.box('zb_mullion', mx - 0.06, mx + 0.06, YG - 0.06, YG + GT + 0.06, GZ0, GZ1, mat=frame_m, bev=0.004))
    # head and sill channels (the panes sit 2 cm into them)
    objs.append(K.box('zb_sill_channel', MUL[0], MUL[3], YG - 0.03, YG + GT + 0.03, GZ0, GZ0 + 0.05, mat=frame_m, bev=0.003))
    objs.append(K.box('zb_head_channel', MUL[0], MUL[3], YG - 0.03, YG + GT + 0.03, GZ1 - 0.05, GZ1, mat=frame_m, bev=0.003))
    gm, _ = K.glass_material('zb_glass', smudge=0.17)
    panes = []
    for i, (p0, p1) in enumerate(zip(MUL[:-1], MUL[1:])):
        W = p1 - p0 - 0.12 + 0.04       # 2 cm into each mullion channel
        panes.append(K.glass_panel(f'zb_glass_{"LCR"[i]}', (p0 + p1) / 2, YG, GZ0 + 0.03, W, GZ1 - GZ0 - 0.06, T=GT, mat=gm))
    # visitors' corridor
    floor = K.box('zb_corridor_floor', CX0, CX1, CY0, -0.15, -0.3, 0.0, mat=slate_floor_material(), bev=0)
    objs.append(K.box('zb_corridor_ceiling', CX0, CX1, CY0 - 0.2, -0.15, CH, CH + 0.2, mat=ceil_m, bev=0))
    objs.append(K.box('zb_corridor_back', CX0 - 0.2, CX1 + 0.2, CY0 - 0.25, CY0, -0.002, CH, mat=corr_wall, bev=0))
    for nm, x0, x1 in (('zb_corridor_end_l', CX0 - 0.25, CX0), ('zb_corridor_end_r', CX1, CX1 + 0.25)):
        objs.append(K.box(nm, x0, x1, CY0, -0.15, -0.002, CH, mat=corr_wall, bev=0))
    objs.append(K.box('zb_corridor_front_l', CX0, X0 - T, -0.15, 0.2, -0.002, CH, mat=corr_wall, bev=0))
    objs.append(K.box('zb_corridor_front_r', X1 + T, CX1, -0.15, 0.2, -0.002, CH, mat=corr_wall, bev=0))
    # skirting
    objs.append(K.box('zb_skirting', CX0, CX1, CY0, CY0 + 0.015, 0.0, 0.1, mat=frame_m, bev=0.002))
    # wooden handrail on the corridor back wall (round 5 cm rail on steel brackets, 0.9 m)
    wood = K.wood_material('zb_rail_wood', peeled=1.0)
    rail = K.log_between('zb_handrail', (CX0 + 0.3, CY0 + 0.085, 0.9), (CX1 - 0.3, CY0 + 0.085, 0.9), 0.025, wood, seed=3, taper=0.0, ring=16)
    objs.append(rail)
    x = CX0 + 0.8
    while x < CX1 - 0.5:
        objs.append(K.tube('zb_rail_bracket', (x, CY0 + 0.001, 0.9 - 0.045), (x, CY0 + 0.085, 0.9 - 0.045), 0.008, mat=steel))
        objs.append(K.tube('zb_rail_bracket_up', (x, CY0 + 0.085, 0.9 - 0.05), (x, CY0 + 0.085, 0.9 - 0.024), 0.008, mat=steel))
        objs.append(K.tube('zb_rail_rose', (x, CY0 - 0.001, 0.9 - 0.045), (x, CY0 + 0.008, 0.9 - 0.045), 0.03, mat=steel))
        x += 1.5
    return objs, panes, sky, floor


def climbing_frame():
    """log climbing frame: 4 posts on steel foot plates, 2 levels of beams, one diagonal, two hanging ropes"""
    wood = K.wood_material('zb_log_wood', peeled=0.3); steel = B.steel_material(); rope = rope_material()
    logs = []; R = 0.14
    posts = [(-4.6, 4.6), (-1.8, 4.9), (-4.5, 7.8), (-1.7, 7.6)]
    for i, (x, y) in enumerate(posts):
        logs.append(K.log_between(f'zb_post_{i}', (x, y, 0.0), (x, y, 4.1 + 0.15 * (i % 2)), R, wood, seed=10 + i, taper=0.08))
        K.box('zb_post_plate', x - 0.22, x + 0.22, y - 0.22, y + 0.22, -0.002, 0.012, mat=steel, bev=0.004)
    def beam(i, a, b, z, r=0.11):
        (ax, ay), (bx, by) = posts[a], posts[b]
        d = Vector((bx - ax, by - ay, 0)).normalized()
        p0 = Vector((ax, ay, z)) + d * (R * 0.55); p1 = Vector((bx, by, z)) - d * (R * 0.55)   # ends bedded into the posts
        logs.append(K.log_between(f'zb_beam_{i}', p0, p1, r, wood, seed=30 + i, taper=0.1))
    beam(0, 0, 1, 1.9); beam(1, 2, 3, 1.9); beam(2, 0, 2, 2.3); beam(3, 1, 3, 2.3)
    beam(4, 0, 1, 3.6); beam(5, 2, 3, 3.6); beam(6, 1, 3, 3.9, r=0.1)
    # diagonal from the floor beside post 1 up to the top of post 0 (a climbing log)
    p0 = Vector((-0.9, 4.0, 0.0)); top = Vector((-1.8 + 0.1, 4.9 - 0.1, 3.3))      # top end notched against post 1
    logs.append(K.log_between('zb_diagonal', p0, top, 0.12, wood, seed=44, taper=0.15))
    # two thick ropes hanging from the top beams (knotted ends just above the straw)
    for k, (x, y) in enumerate(((-3.2, 4.75), (-3.1, 7.7))):
        zt = 3.6 - 0.11 * 0.95
        r = K.tube(f'zb_rope_{k}', (x, y, zt), (x, y, 0.75 + 0.1 * k), 0.022, mat=rope, verts=12); logs.append(r)
        kn = bpy.data.objects.new('zb_rope_knot', bpy.data.meshes.new('zb_rope_knot')); K.link(kn)
        import bmesh
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=0.045); bm.to_mesh(kn.data); bm.free()
        kn.scale = (1, 1, 1.3); kn.location = (x, y, 0.75 + 0.1 * k); kn.data.materials.append(rope)
        for p in kn.data.polygons: p.use_smooth = True
        logs.append(kn)
    # plank sleeping shelf on the right side wall (y 4.2..7.4, z 1.6), on two steel brackets
    planks = []
    for k in range(5):
        x1 = X1 - k * 0.18
        planks.append(K.box('zb_shelf_plank', x1 - 0.17, x1 - 0.005, 4.2, 7.4, 1.55, 1.6, mat=wood, bev=0.008))
    for y in (4.6, 7.0):
        B.boxes_obj('zb_shelf_bracket', [(X1 - 0.9, X1, y - 0.04, y + 0.04, 1.47, 1.55), (X1 - 0.06, X1, y - 0.04, y + 0.04, 0.9, 1.47)]).data.materials.append(steel)
    return logs, planks


def keeper_hatch(conc):
    """closed steel keeper's slide door in the back wall (x 3.0..4.2), recessed frame"""
    paint = B.paint_material('zb_hatch_paint', (0.07, 0.085, 0.075), wear=0.6)
    frame = B.boxes_obj('zb_hatch_frame', [(2.9, 3.0, YB - 0.06, YB, 0.0, 2.1), (4.2, 4.3, YB - 0.06, YB, 0.0, 2.1),
                                           (2.9, 4.3, YB - 0.06, YB, 2.1, 2.2)], bev=0.005)
    frame.data.materials.append(B.steel_material())
    leaf = K.box('zb_hatch_leaf', 3.0, 4.2, YB - 0.05, YB - 0.01, 0.0, 2.1, mat=paint, bev=0.004)
    for z in (0.5, 1.05, 1.6):
        K.box('zb_hatch_rib', 3.05, 4.15, YB - 0.07, YB - 0.05, z - 0.03, z + 0.03, mat=paint, bev=0.004)
    return [frame, leaf]


def lights():
    """skylight daylight (area lights filling each opening, plus the real sun/sky through the glass) and dim warm
    downlights in the visitors' corridor"""
    out = []
    for (s0, s1) in SKY:
        L = bpy.data.lights.new('zb_skylight_fill', 'AREA'); L.shape = 'RECTANGLE'; L.size = s1 - s0; L.size_y = SKY_Y[1] - SKY_Y[0]
        L.energy = 260.0; L.color = (0.93, 0.96, 1.0)
        o = K.link(bpy.data.objects.new('zb_skylight_fill', L)); o.location = ((s0 + s1) / 2, sum(SKY_Y) / 2, HC + 0.3)
        o.visible_camera = False; out.append(o)
    # soft bounce off the tiled walls so the nest isn't harsh
    L = bpy.data.lights.new('zb_room_bounce', 'AREA'); L.shape = 'RECTANGLE'; L.size = 8.0; L.size_y = 5.0; L.energy = 120.0
    L.color = (1.0, 0.92, 0.8)
    o = K.link(bpy.data.objects.new('zb_room_bounce', L)); o.location = (0, 4.0, HC - 0.05); o.visible_camera = False; out.append(o)
    for x in (-5.0, 0.0, 5.0):
        L = bpy.data.lights.new('zb_corridor_down', 'SPOT'); L.energy = 60.0; L.spot_size = math.radians(80); L.spot_blend = 0.6
        L.color = (1.0, 0.82, 0.6); L.shadow_soft_size = 0.05
        o = K.link(bpy.data.objects.new('zb_corridor_down', L)); o.location = (x, CY0 + 1.0, CH - 0.03); out.append(o)
        K.tube('zb_downlight_trim', (x, CY0 + 1.0, CH - 0.004), (x, CY0 + 1.0, CH + 0.001), 0.07, mat=B.stainless_material())
    return out


def build(origin=(0.0, 0.0, 0.0)):
    with K.Capture('zoo_berlin', origin) as cap:
        conc = B.concrete_material('zb_concrete', grime=False)
        bed, slab = floor_and_straw()
        objs, panes, sky, cfloor = shell(conc)
        logs, planks = climbing_frame()
        hatch = keeper_hatch(conc)
        ls = lights()
    w = cap.w
    return dict(
        collection=cap.coll, root=cap.root,
        nest=w((NEST[0], NEST[1], 0.05)),                         # nest hollow (straw surface ~5 cm; rim 0.16 m at r 0.95)
        glass_center=w((0.0, YG + GT / 2, (GZ0 + GZ1) / 2)),
        visitor_spot=w((0.0, YG - 0.4, 0.0)),
        glass=panes[1], glass_panes=panes,
        corridor_floor=cfloor, straw_bed=bed,
        floor_objects=[bed, slab, cfloor] + logs + planks,
        frame_logs=logs, lights=ls,
    )


def look(scene):
    """world sky + sun so daylight falls through the skylights; AgX Medium High Contrast; a touch of exposure for the
    indoor room"""
    sun, w = K.daylight_look(scene, sun_elev=62.0, sun_az=200.0, sun_strength=4.0, sky_strength=0.3, exposure=0.0)
    return sun
