"""phone_short: the smartphone parts, built in code (real sizes, metres).
Phone local frame (children of PhoneRoot): origin = centre of the bottom edge on the back,
X across the width, Y along the length (0..L), Z up through the thickness (back at z=0)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from lib import *

W, L, TH = 0.0715, 0.147, 0.0078      # phone size
R = 0.0095                            # corner radius
WALL = 0.0013                         # frame wall
FLOOR = 0.0010
EPS = 0.00006                         # tiny resting gap (touching, never inside)
BOARD_Z = (FLOOR, FLOOR + 0.0008)
CHIP = 0.0100                         # chip size (fingernail size)
CHIP_H = 0.0010
CHIP_Y = L - 0.040                    # chip centre (local y)
PLATE_H = 0.0016                      # vapor chamber (thicker than real so it reads)
BAT = (0.060, 0.076, 0.0042)          # battery w, l, h
BAT_Y = 0.006 + BAT[1] / 2            # battery centre (local y)
DISP_Z = (0.0062, 0.0070)
GLASS_Z = (0.0070, 0.0078)


# ------------------------------------------------------------------ materials
def materials():
    M = {}
    M['alu'] = mat('Alu', (0.16, 0.165, 0.18), rough=0.28, metal=1.0)
    M['alu_in'] = mat('AluInner', (0.40, 0.41, 0.43), rough=0.45, metal=1.0)
    # brushed look on the frame
    for k in ('alu', 'alu_in'):
        nt = M[k].node_tree; N = nt.nodes; b = N['Principled BSDF']
        tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (4000, 30, 4000)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0; nz.inputs['Detail'].default_value = 6
        nt.links.new(mp.outputs[0], nz.inputs['Vector'])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.22; mr.inputs['To Max'].default_value = 0.40
        nt.links.new(nz.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    M['back'] = mat('BackGlass', (0.035, 0.037, 0.042), rough=0.18, coat=0.6)
    # PCB: dark green with gold traces
    m = mat('PCB', (0.015, 0.09, 0.05), rough=0.45, coat=0.3); nt = m.node_tree; N = nt.nodes; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); br = N.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 700
    br.inputs['Mortar Size'].default_value = 0.006; br.offset = 0.37
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs['A'].default_value = (0.015, 0.09, 0.05, 1); mx.inputs['B'].default_value = (0.30, 0.26, 0.12, 1)
    nt.links.new(br.outputs['Fac'], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    nt.links.new(br.outputs['Fac'], b.inputs['Metallic'])
    M['pcb'] = m
    M['comp'] = mat('Component', (0.06, 0.06, 0.065), rough=0.35)
    M['cap'] = mat('Capacitor', (0.55, 0.42, 0.28), rough=0.4)
    M['solder'] = mat('Solder', (0.8, 0.8, 0.82), rough=0.2, metal=1.0)
    # chip: dark package with a faint die grid + heat glow
    m = mat('Chip', (0.05, 0.055, 0.065), rough=0.22, coat=0.4); nt = m.node_tree; N = nt.nodes; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (5000, 5000, 5000)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    ck = N.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = 1.0
    ck.inputs['Color1'].default_value = (0.05, 0.06, 0.075, 1); ck.inputs['Color2'].default_value = (0.065, 0.075, 0.09, 1)
    nt.links.new(mp.outputs[0], ck.inputs['Vector']); nt.links.new(ck.outputs['Color'], b.inputs['Base Color'])
    heat = node_val(m, 'Heat', 0.0)
    rmp = N.new('ShaderNodeValToRGB'); cr = rmp.color_ramp
    cr.elements[0].color = (0.0, 0.0, 0.0, 1); cr.elements[1].color = (1.0, 0.18, 0.02, 1)
    nt.links.new(heat.outputs[0], rmp.inputs['Fac'])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 18.0
    nt.links.new(heat.outputs[0], mul.inputs[0])
    nt.links.new(rmp.outputs['Color'], b.inputs['Emission Color']); nt.links.new(mul.outputs[0], b.inputs['Emission Strength'])
    M['chip'] = m
    M['silicon'] = mat('Silicon', (0.30, 0.32, 0.40), rough=0.08, metal=0.7)
    M['copper'] = mat('Copper', (0.95, 0.52, 0.33), rough=0.22, metal=1.0)
    M['copper_in'] = mat('CopperInner', (0.70, 0.36, 0.22), rough=0.5, metal=1.0)
    # cover glass: clear, slightly blue edge
    M['glass'] = mat('CoverGlass', (0.92, 0.97, 1.0), rough=0.01, trans=1.0, ior=1.5)
    # display: black glossy with a wallpaper image (procedural) driven by values
    M['disp'] = display_mat()
    M['bat'] = mat('BatteryFoil', (0.62, 0.63, 0.66), rough=0.35, metal=0.8)
    M['bat_label'] = mat('BatteryWrap', (0.025, 0.025, 0.03), rough=0.35, coat=0.3)
    M['plastic'] = mat('AntennaPlastic', (0.12, 0.12, 0.13), rough=0.4)
    M['led'] = emission_mat('LED', (0.1, 1.0, 0.25), 0.0)
    return M


def display_mat():
    m = bpy.data.materials.new('Display'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = N['Principled BSDF']; b.inputs['Base Color'].default_value = (0.01, 0.01, 0.012, 1)
    b.inputs['Roughness'].default_value = 0.25; b.inputs['Coat Weight'].default_value = 0.0
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['Object'], sep.inputs['Vector'])
    on = node_val(m, 'ScreenOn', 0.0)        # overall brightness 0..1
    st = node_val(m, 'ScreenT', 0.0)         # animation time (stutters)
    lit_r = node_val(m, 'LitR', 5.0)         # radius of the lit area around the touch point (m)
    lit_x = node_val(m, 'LitX', 0.0); lit_y = node_val(m, 'LitY', 0.0)
    xr = node_val(m, 'XRay', 0.0)            # see-through amount
    # wallpaper: soft blue -> violet gradient along y + drifting blobs
    gy = N.new('ShaderNodeMapRange'); gy.inputs['From Min'].default_value = 0.0; gy.inputs['From Max'].default_value = L
    Lk.new(sep.outputs['Y'], gy.inputs['Value'])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].color = (0.01, 0.06, 0.45, 1); cr.elements[1].color = (0.35, 0.03, 0.45, 1)
    e = cr.elements.new(0.55); e.color = (0.02, 0.22, 0.75, 1)
    Lk.new(gy.outputs['Result'], ramp.inputs['Fac'])
    comb = N.new('ShaderNodeCombineXYZ'); Lk.new(sep.outputs['X'], comb.inputs['X']); Lk.new(sep.outputs['Y'], comb.inputs['Y'])
    Lk.new(st.outputs[0], comb.inputs['Z'])
    nz = N.new('ShaderNodeTexNoise'); nz.noise_dimensions = '3D'; nz.inputs['Scale'].default_value = 28; nz.inputs['Detail'].default_value = 1.5
    Lk.new(comb.outputs[0], nz.inputs['Vector'])
    blob = N.new('ShaderNodeMapRange'); blob.inputs['From Min'].default_value = 0.45; blob.inputs['From Max'].default_value = 0.75
    blob.inputs['To Min'].default_value = 0.0; blob.inputs['To Max'].default_value = 0.18
    Lk.new(nz.outputs['Fac'], blob.inputs['Value'])
    add = N.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'SCREEN'
    Lk.new(blob.outputs['Result'], add.inputs['Factor']); Lk.new(ramp.outputs['Color'], add.inputs['A'])
    add.inputs['B'].default_value = (0.85, 0.9, 1.0, 1)
    # lit mask: distance from the touch point < LitR (soft edge)
    cxy = N.new('ShaderNodeCombineXYZ'); Lk.new(lit_x.outputs[0], cxy.inputs['X']); Lk.new(lit_y.outputs[0], cxy.inputs['Y'])
    pxy = N.new('ShaderNodeCombineXYZ'); Lk.new(sep.outputs['X'], pxy.inputs['X']); Lk.new(sep.outputs['Y'], pxy.inputs['Y'])
    dist = N.new('ShaderNodeVectorMath'); dist.operation = 'DISTANCE'
    Lk.new(pxy.outputs[0], dist.inputs[0]); Lk.new(cxy.outputs[0], dist.inputs[1])
    sub = N.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; Lk.new(lit_r.outputs[0], sub.inputs[0]); Lk.new(dist.outputs['Value'], sub.inputs[1])
    soft = N.new('ShaderNodeMapRange'); soft.inputs['From Min'].default_value = 0.0; soft.inputs['From Max'].default_value = 0.012
    Lk.new(sub.outputs[0], soft.inputs['Value'])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; Lk.new(soft.outputs['Result'], mul.inputs[0]); Lk.new(on.outputs[0], mul.inputs[1])
    st2 = N.new('ShaderNodeMath'); st2.operation = 'MULTIPLY'; st2.inputs[1].default_value = 0.75
    Lk.new(mul.outputs[0], st2.inputs[0])
    Lk.new(add.outputs['Result'], b.inputs['Emission Color']); Lk.new(st2.outputs[0], b.inputs['Emission Strength'])
    # x-ray: mix with transparent
    out = N['Material Output']; tr = N.new('ShaderNodeBsdfTransparent'); mix = N.new('ShaderNodeMixShader')
    Lk.new(xr.outputs[0], mix.inputs['Fac']); Lk.new(b.outputs[0], mix.inputs[1]); Lk.new(tr.outputs[0], mix.inputs[2])
    Lk.new(mix.outputs[0], out.inputs['Surface'])
    return m


def glass_grid_mat(name='CoverGlass2'):
    """cover glass with an (invisible until 'Grid' > 0) fine wire grid + a 'Zap' glow around the touch point"""
    m = mat(name, (0.92, 0.97, 1.0), rough=0.01, trans=1.0, ior=1.5)
    nt = m.node_tree; N = nt.nodes; Lk = nt.links; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['Object'], sep.inputs['Vector'])
    grid = node_val(m, 'Grid', 0.0); zap = node_val(m, 'Zap', 0.0)
    zx = node_val(m, 'ZapX', 0.0); zy = node_val(m, 'ZapY', 0.0)

    def lines(sock):
        w = N.new('ShaderNodeMath'); w.operation = 'MULTIPLY'; w.inputs[1].default_value = 1 / 0.0009   # 0.9 mm pitch
        Lk.new(sock, w.inputs[0])
        fr = N.new('ShaderNodeMath'); fr.operation = 'FRACT'; Lk.new(w.outputs[0], fr.inputs[0])
        d = N.new('ShaderNodeMath'); d.operation = 'SUBTRACT'; d.inputs[1].default_value = 0.5; Lk.new(fr.outputs[0], d.inputs[0])
        a = N.new('ShaderNodeMath'); a.operation = 'ABSOLUTE'; Lk.new(d.outputs[0], a.inputs[0])
        g = N.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = 0.44; Lk.new(a.outputs[0], g.inputs[0])
        return g.outputs[0]
    lx = lines(sep.outputs['X']); ly = lines(sep.outputs['Y'])
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; Lk.new(lx, mx.inputs[0]); Lk.new(ly, mx.inputs[1])
    # zap falloff around the touch point
    cxy = N.new('ShaderNodeCombineXYZ'); Lk.new(zx.outputs[0], cxy.inputs['X']); Lk.new(zy.outputs[0], cxy.inputs['Y'])
    pxy = N.new('ShaderNodeCombineXYZ'); Lk.new(sep.outputs['X'], pxy.inputs['X']); Lk.new(sep.outputs['Y'], pxy.inputs['Y'])
    dist = N.new('ShaderNodeVectorMath'); dist.operation = 'DISTANCE'
    Lk.new(pxy.outputs[0], dist.inputs[0]); Lk.new(cxy.outputs[0], dist.inputs[1])
    fall = N.new('ShaderNodeMapRange'); fall.inputs['From Min'].default_value = 0.0; fall.inputs['From Max'].default_value = 0.014
    fall.inputs['To Min'].default_value = 1.0; fall.inputs['To Max'].default_value = 0.0
    Lk.new(dist.outputs['Value'], fall.inputs['Value'])
    zf = N.new('ShaderNodeMath'); zf.operation = 'MULTIPLY'; Lk.new(fall.outputs['Result'], zf.inputs[0]); Lk.new(zap.outputs[0], zf.inputs[1])
    zf6 = N.new('ShaderNodeMath'); zf6.operation = 'MULTIPLY'; zf6.inputs[1].default_value = 14.0; Lk.new(zf.outputs[0], zf6.inputs[0])
    base = N.new('ShaderNodeMath'); base.operation = 'MULTIPLY'; base.inputs[1].default_value = 0.5; Lk.new(grid.outputs[0], base.inputs[0])
    tot = N.new('ShaderNodeMath'); tot.operation = 'ADD'; Lk.new(base.outputs[0], tot.inputs[0]); Lk.new(zf6.outputs[0], tot.inputs[1])
    s = N.new('ShaderNodeMath'); s.operation = 'MULTIPLY'; Lk.new(mx.outputs[0], s.inputs[0]); Lk.new(tot.outputs[0], s.inputs[1])
    b.inputs['Emission Color'].default_value = (0.35, 0.75, 1.0, 1)
    Lk.new(s.outputs[0], b.inputs['Emission Strength'])
    return m


# ------------------------------------------------------------------ parts
def build(root, M):
    P = {}
    off = Vector((0, L / 2, 0))

    def own(o, loc=(0, 0, 0)):
        o.parent = root; o.location = Vector(loc); return o

    # tray = metal frame + back (one piece)
    outer = rbox('Tray', W, L, TH - 0.0002, R, M['alu'], bevel=0.0009)
    apply_mods(outer)
    cav = rbox('TrayCav', W - 2 * WALL, L - 2 * WALL, TH, R - WALL, None, z0=FLOOR)
    boolean(outer, cav); bpy.data.objects.remove(cav, do_unlink=True)
    outer.data.materials.append(M['alu_in'])
    # floor faces (inside, facing up, at z=FLOOR) -> inner material
    for p in outer.data.polygons:
        c = p.center
        if abs(c.z - FLOOR) < 1e-5 and p.normal.z > 0.9: p.material_index = 1
    smooth_by_angle(outer, 30)
    P['tray'] = own(outer, off)
    # logic board (top part of the phone) with a few components
    bw, bl = W - 2 * WALL - 0.0016, 0.062
    board = rbox('Board', bw, bl, BOARD_Z[1] - BOARD_Z[0], 0.004, M['pcb'], bevel=0.0002, z0=BOARD_Z[0])
    P['board'] = own(board, (0, L - WALL - 0.0008 - bl / 2, EPS))
    rnd = random.Random(4)
    comps = []
    for i in range(16):
        while True:
            x = rnd.uniform(-bw / 2 + 0.004, bw / 2 - 0.004); y = rnd.uniform(-bl / 2 + 0.004, bl / 2 - 0.004)
            yy = y + P['board'].location.y
            if abs(x) < CHIP / 2 + 0.006 and abs(yy - CHIP_Y) < CHIP / 2 + 0.006: continue     # keep the chip area clear
            if abs(x) < 0.026 and abs(yy - CHIP_Y) < 0.030: continue                            # under the copper plate
            if all(abs(x - cx) > 0.005 or abs(yy - cy) > 0.005 for cx, cy in comps): break
        comps.append((x, yy))
        big = rnd.random() < 0.4
        w_, l_, h_ = (0.004, 0.003, 0.0007) if big else (0.0016, 0.0009, 0.0006)
        c = rbox(f'Comp{i}', w_, l_, h_, 0.0002, M['comp'] if big else M['cap'], bevel=0.0001, z0=BOARD_Z[1])
        own(c, (x, yy, 2 * EPS)); P.setdefault('comps', []).append(c)
    # the chip (package + bright silicon die on top)
    chip = rbox('Chip', CHIP, CHIP, CHIP_H, 0.0006, M['chip'], bevel=0.00015)
    chip.location = (0, 0, 0)
    P['chip'] = chip; chip.parent = root
    P["chip_rest"] = Vector((0, CHIP_Y, BOARD_Z[1] + 2 * EPS))
    chip.location = P['chip_rest']
    # copper vapor chamber plate (hollow: shell + inner cavity, so the cut view shows the inside)
    pw, pl = 0.046, 0.050
    plate = rbox('CopperPlate', pw, pl, PLATE_H, 0.003, M['copper'], bevel=0.0003)
    apply_mods(plate)
    pc = rbox('PlateCav', pw - 0.003, pl - 0.003, PLATE_H - 0.0006, 0.0018, None, z0=0.0003)
    boolean(plate, pc); bpy.data.objects.remove(pc, do_unlink=True)
    plate.data.materials.append(M['copper_in'])
    for p in plate.data.polygons:
        if abs(p.center.x) < pw / 2 - 0.0013 and abs(p.center.y) < pl / 2 - 0.0013: p.material_index = 1
    P['plate'] = own(plate, (0, CHIP_Y, BOARD_Z[1] + CHIP_H + 3 * EPS))
    P['plate_rest'] = Vector((0, CHIP_Y, BOARD_Z[1] + CHIP_H + 3 * EPS))
    # battery pouch
    bat = rbox('Battery', BAT[0], BAT[1], BAT[2], 0.003, M['bat'], bevel=0.0012)
    P['battery'] = own(bat, (0, BAT_Y, FLOOR + EPS)); bat.data.materials[0] = M['bat_label']
    P['bat_rest'] = Vector((0, BAT_Y, FLOOR + EPS))
    # battery protection board with a tiny chip and LED on the battery's top edge
    bms = rbox('BMS', 0.030, 0.0030, 0.0007, 0.0005, M['pcb'], bevel=0.0001, z0=0)
    own(bms, (0, 0.0036, FLOOR + EPS))
    bchip = rbox('BMSChip', 0.0030, 0.0024, 0.0006, 0.0003, M['comp'], bevel=0.0001, z0=0.0007)
    own(bchip, (-0.004, 0.0036, FLOOR + 2 * EPS))
    led = rbox('BMSLed', 0.0012, 0.0008, 0.0004, 0.0002, M['led'], bevel=0.0001, z0=0.0007)
    own(led, (0.003, 0.0036, FLOOR + 2 * EPS))
    P['bms'] = [bms, bchip, led]; P['led'] = led
    # display panel
    disp = rbox('Display', W - 2 * WALL - 0.0004, L - 2 * WALL - 0.0004, DISP_Z[1] - DISP_Z[0], R - WALL, M['disp'], bevel=0.0002, z0=0)
    P['disp'] = own(disp, (0, L / 2, DISP_Z[0])); P['disp_rest'] = Vector((0, L / 2, DISP_Z[0]))
    # cover glass x2 (the first one shatters)
    g1 = rbox('Glass1', W - 0.0006, L - 0.0006, GLASS_Z[1] - GLASS_Z[0], R - 0.0003, M['glass'], bevel=0.0004, z0=0)
    P['glass1'] = own(g1, (0, L / 2, GLASS_Z[0] + EPS))
    g2 = rbox('Glass2', W - 0.0006, L - 0.0006, GLASS_Z[1] - GLASS_Z[0], R - 0.0003, glass_grid_mat(), bevel=0.0004, z0=0)
    P['glass2'] = own(g2, (0, L / 2, GLASS_Z[0] + EPS)); P['glass_rest'] = Vector((0, L / 2, GLASS_Z[0] + EPS))
    # antenna cuts: thin plastic bands across the frame sides (scale-in at "cut")
    P['bands'] = []
    for i, (x, y, rz) in enumerate([(W / 2, 0.018, 0), (-W / 2, 0.018, 0), (W / 2, L - 0.022, 0), (-W / 2, L - 0.022, 0),
                                    (0.020, 0.0, 90), (-0.020, L, 90)]):
        bd = rbox(f'Band{i}', 0.0032, 0.0011, TH - 0.0010, 0.0002, M['plastic'], bevel=0.00015, z0=0.0004)
        bd.rotation_euler.z = math.radians(rz)
        own(bd, (x, y, 0)); P['bands'].append(bd)
    return P


SHARD_MAT = []


def shatter_pieces(src, n=26, seed=3):
    """pre-fracture the glass into n flat shards (2D Voronoi cells of the panel outline, extruded)"""
    rnd = random.Random(seed)
    if not SHARD_MAT: SHARD_MAT.append(mat('Shard', (0.80, 0.90, 0.92), rough=0.03, trans=0.9, ior=1.5))
    h = GLASS_Z[1] - GLASS_Z[0]
    outline = [Vector((x, y)) for x, y in rrect(W - 0.0006, L - 0.0006, R - 0.0003, 4)]
    pts = [Vector((rnd.uniform(-W / 2, W / 2), rnd.uniform(-L / 2, L / 2))) for _ in range(n)]
    def clip(poly, a, nrm):          # keep the side where (p - a).nrm <= 0
        out = []
        for k in range(len(poly)):
            p0, p1 = poly[k], poly[(k + 1) % len(poly)]
            d0, d1 = (p0 - a).dot(nrm), (p1 - a).dot(nrm)
            if d0 <= 0: out.append(p0)
            if (d0 < 0) != (d1 < 0) and abs(d0 - d1) > 1e-12:
                out.append(p0 + (p1 - p0) * (d0 / (d0 - d1)))
        return out
    shards = []
    for i, p in enumerate(pts):
        poly = outline[:]
        for j, q in enumerate(pts):
            if i != j and poly: poly = clip(poly, (p + q) / 2, (q - p).normalized())
        if len(poly) < 3: continue
        c2 = sum(poly, Vector((0, 0))) / len(poly)
        poly = [c2 + (v - c2) * 0.985 for v in poly]          # hairline cracks between pieces
        o = prism(f'Shard{i}', [(v.x - c2.x, v.y - c2.y) for v in poly], -h / 2, h / 2, SHARD_MAT[0])
        o['c'] = (c2.x, c2.y, h / 2)
        shards.append(o)
    return shards
