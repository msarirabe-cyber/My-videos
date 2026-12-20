"""Bokito video - SET zoo_rotterdam: Rotterdam Zoo (Blijdorp) outdoor gorilla island, 2005-2007, bright daylight.

build(origin=(x, y, z)) -> dict. Local layout (metres, Z up; visitors/camera side = -Y):
  path        paved visitors' path x -26..26, y -14.0..-10.4, z = 0; granite edging, lawn strip, hedge, trees and
              3 park lamps behind it (y < -14); two wooden benches on the lawn edge facing the island (x -9.5 and 8.5).
  moat wall   concrete wall y -10.4..-10.0 from the moat bottom (z -1.9) to a waist-high parapet (coping top z 1.05)
              with a steel lean-rail on short posts; at the window section (x -3.5..3.5) it rises to z 3.2.
  window      thick laminated glass, 4.0 x 2.2 m, 5 cm (front face y = -10.225), bottom z 0.3, in a dark steel frame;
              faint green edges, faint reflections, a few faint hand prints (RESEARCH.md "glass").
  moat        water 4 m wide (y -10.0..-6.0) on both sides of the window (|x| > 3.5), surface z = -0.9, murky green,
              gentle ripples; island bank = low rough stone edge (top z ~0.08) with a wet/algae line.
              NARROW POINT: round x = 10 the island bulges out and the moat is only ~2.4 m wide (the leap).
  window      at the window the moat is interrupted: a grassy spur of the island (x -3.5..3.5) runs right up to the
  spur        glass, closed off from the water by concrete side walls (x = +-3.5), so a gorilla can sit at the glass.
  island      grass with worn earth near the glass and along a trail, gentle rise toward the back, boulders and mossy
              rocks, shrubs, ferns and a tree line (y > 6); a clear lawn between the glass, the spur and the narrow point.
Anchors (world): glass_center, glass, visitor_spot, gorilla_spot, moat_jump_from, moat_jump_to, path_walk_from,
path_walk_to, water; extras: moat_splash (water surface mid-moat at the narrow point), path_land (on the path behind
the parapet at the narrow point), parapet_top (coping top at the narrow point), walk_surfaces, island_ground.
look(scene): Nishita sky + sun (strength 4) from behind the visitors' left, AgX Medium High Contrast.
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import zoo_kit as K
B = K.B

XW = 26.0                     # half length of the path / moat run
PY0, PY1 = -14.0, -10.4       # path
WY0, WY1 = -10.4, -10.0       # moat wall (path side)
WIN = 3.5                     # window section |x| < WIN
GW, GH, GT, GZ0 = 4.0, 2.2, 0.05, 0.3
GY = -10.225                  # glass front face
WATER_Z = -0.45; BOTTOM_Z = -1.6; PARA_Z = 1.05; WIN_TOP = 3.2
NARROW_X = 10.0


def bank_y(x):
    """island edge (y) along the moat: 4 m from the wall, bulging out to 2.4 m wide at the narrow point"""
    return -6.0 - 1.6 * math.exp(-((x - NARROW_X) / 1.6) ** 2)


def h(x, y):
    """island ground height (y > bank). Flat (0..8 cm undulation) in front, rising gently to ~1.8 m at the back"""
    z = 0.04 * (1 + noise.noise(Vector((x * 0.35, y * 0.35, 1.0))))
    z += 1.6 * K.smoothstep(3.0, 22.0, y) * (0.8 + 0.2 * noise.noise(Vector((x * 0.1, y * 0.1, 3.0))))
    for cx, cy, r, hh in ((-14.0, 8.0, 6.0, 0.9), (15.0, 10.0, 5.0, 0.7), (-4.0, 14.0, 5.0, 0.6)):
        d = math.hypot(x - cx, y - cy)
        if d < r: z += hh * 0.5 * (1 + math.cos(math.pi * d / r))
    if y < -5.0 and abs(x) < WIN: z = 0.02 * (1 + noise.noise(Vector((x * 0.6, y * 0.6, 2.0))))  # level spur at the glass
    return z


def seg_dist(p, a, b):
    p, a, b = Vector(p), Vector(a), Vector(b); ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared)); return (p - (a + t * ab)).length


def xboxes(name, boxes, mat, bev=0.0, segs=2):
    """boxes (x0,x1,y0,y1,z0,z1) in set coordinates, built in a frame turned 90 deg about Z so the procedural concrete
    (form-tie holes, lift lines and expansion joints laid out along object Y) runs along walls that run along X"""
    o = B.boxes_obj(name, [(y0, y1, -x1, -x0, z0, z1) for x0, x1, y0, y1, z0, z1 in boxes], bev=bev, segs=segs)
    o.rotation_euler[2] = math.pi / 2; o.data.materials.append(mat)
    return o


CLEAR = [((0.0, -9.2), (0.0, -2.0), 2.6), ((-2.5, -7.0), (NARROW_X, -6.4), 1.6), ((NARROW_X, -7.0), (NARROW_X, -1.0), 2.4)]
def clear(x, y, r=0.0):
    """True if (x, y) keeps out of the action zones: the spur and the approach to the glass, the run from the glass to
    the narrow point, and the take-off area at the narrow point"""
    return all(seg_dist((x, y), a, b) > w + r for a, b, w in CLEAR)


# ---------------------------------------------------------------- ground (island + lawn behind the path)
def ground():
    STEP = 0.3
    bm = bmesh.new()
    dirt_l = bm.verts.layers.float.new('dirt'); gw_l = bm.verts.layers.float.new('grass_w')
    gh_l = bm.verts.layers.float.new('grass_h'); gs_l = bm.verts.layers.float.new('grass_s')
    def grid(x0, x1, y0, y1, zf, keep, attrs):
        nx, ny = int((x1 - x0) / STEP), int((y1 - y0) / STEP)
        vs = {}
        for j in range(ny + 1):
            for i in range(nx + 1):
                x, y = x0 + i * (x1 - x0) / nx, y0 + j * (y1 - y0) / ny
                v = bm.verts.new((x, y, zf(x, y))); vs[i, j] = v
                d, w, hh, s = attrs(x, y)
                v[dirt_l], v[gw_l], v[gh_l], v[gs_l] = d, w, hh, s
        for j in range(ny):
            for i in range(nx):
                cx, cy = x0 + (i + 0.5) * (x1 - x0) / nx, y0 + (j + 0.5) * (y1 - y0) / ny
                if keep(cx, cy): bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
    def island_attrs(x, y):
        n = noise.noise(Vector((x * 0.2, y * 0.2, 1.7))) + 0.4 * noise.noise(Vector((x * 0.6, y * 0.6, 4.1)))
        d = K.smoothstep(0.35, 0.65, n) * 0.8                                         # scattered bare patches
        g = math.hypot((x - 0.0) / 1.6, (y + 9.0) / 1.1)                             # worn sitting spot at the glass
        d = max(d, 0.9 * (1 - K.smoothstep(0.6, 1.4, g + 0.25 * noise.noise(Vector((x * 1.5, y * 1.5, 7.0))))))
        tr = min(seg_dist((x, y), (0.0, -8.5), (2.0, -3.0)), seg_dist((x, y), (2.0, -3.0), (9.0, -6.0)),
                 seg_dist((x, y), (2.0, -3.0), (-3.0, 5.0))) + 0.3 * noise.noise(Vector((x * 0.9, y * 0.9, 3.3)))
        d = max(d, 0.75 * (1 - K.smoothstep(0.2, 0.6, tr)))                         # worn trails
        d = max(d, 0.8 * (1 - K.smoothstep(0.0, 0.6, y - bank_y(x) - 0.2)) if abs(x) > WIN else 0.0)   # trampled bank edge
        w = (1 - K.smoothstep(0.3, 0.6, d))
        near = min(math.hypot(x, y + 8.0), math.hypot(x - NARROW_X, y + 6.5))
        f = 1.0 - 0.45 * K.smoothstep(8.0, 20.0, near) - 0.2 * K.smoothstep(20.0, 30.0, near)
        hh = 0.42 + 0.4 * K.smoothstep(4.0, 12.0, near)
        return d, w * f, hh, 1.0 + 0.6 * (1 - f)
    def lawn_attrs(x, y):
        n = noise.noise(Vector((x * 0.3, y * 0.3, 9.0)))
        return 0.15 * K.smoothstep(0.4, 0.7, n), 0.85, 0.32, 1.25            # mown lawn
    def keep_island(x, y):
        if abs(x) < WIN or abs(x) > XW + 0.3: return y > WY1 - 0.01
        return y > bank_y(x) + 0.12
    grid(-34.0, 34.0, WY1 - 0.02, 34.0, h, keep_island, island_attrs)
    grid(-34.0, 34.0, -26.0, PY0 + 0.02, lambda x, y: 0.01 * (1 + noise.noise(Vector((x * 0.4, y * 0.4, 6.0)))) - 0.02,
         lambda x, y: True, lawn_attrs)
    me = bpy.data.meshes.new('zr_ground'); bm.to_mesh(me); bm.free()
    # bmesh float layers become point attributes with the same names
    g = K.link(bpy.data.objects.new('zr_ground', me))
    for p in me.polygons: p.use_smooth = True
    # material: soil/leaf litter where 'dirt', green-brown soil under the grass elsewhere
    m, nt, b = K.new_mat('zr_ground')
    tc = K.node(nt, 'ShaderNodeTexCoord'); mp = K.node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.33, 0.33, 0.33)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    def tex(suf, nc):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = K.img(f'{B.SGSET}/forest_leaves_02_{suf}.jpg', nc); nt.links.new(mp.outputs[0], n.inputs[0]); return n
    dif, rou, nor = tex('diff', False), tex('rough', True), tex('nor', True)
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'dirt'
    nz = K.node(nt, 'ShaderNodeTexNoise', Scale=2.5, Detail=8.0, Roughness=0.6); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    soil = K.mixc(nt, dif.outputs[0], (0.32, 0.24, 0.15), 0.7, 'MULTIPLY')
    soil = K.mixc(nt, soil, (0.17, 0.12, 0.075), nz.outputs['Fac'], 'MIX')
    gb = K.mixc(nt, K.mixc(nt, (0.03, 0.055, 0.014), (0.06, 0.08, 0.022), nz.outputs['Fac']), dif.outputs[0], 0.12, 'OVERLAY')
    edge = K.node(nt, 'ShaderNodeTexNoise', Scale=9.0, Detail=6.0); nt.links.new(tc.outputs['Object'], edge.inputs['Vector'])
    f = K.math_(nt, 'ADD', at.outputs['Fac'], K.math_(nt, 'MULTIPLY', K.math_(nt, 'SUBTRACT', edge.outputs['Fac'], 0.5), 0.6))
    f = K.math_(nt, 'MULTIPLY', K.math_(nt, 'SUBTRACT', f, 0.38), 4.0, clamp=True)
    nt.links.new(K.mixc(nt, gb, soil, f), b.inputs['Base Color'])
    nt.links.new(rou.outputs[0], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.8
    nt.links.new(nor.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    b.inputs['Specular IOR Level'].default_value = 0.3
    me.materials.append(m)
    return g


# ---------------------------------------------------------------- moat: water, bottom, island stone bank
def moat(conc):
    out = {}
    # water: one mesh, both arms, surface z = WATER_Z, from the wall face to 5 cm inside the stone bank
    bm = bmesh.new(); STEP = 0.25
    for sgn in (-1, 1):
        xs = [sgn * (WIN + 0.0) + sgn * i * STEP for i in range(int((XW - WIN) / STEP) + 1)]
        xs = sorted(xs)
        cols = []
        for x in xs:
            y0, y1 = WY1, bank_y(x) + 0.05
            cols.append([bm.verts.new((x, y0 + (y1 - y0) * k / 8, WATER_Z)) for k in range(9)])
        for a, c in zip(cols[:-1], cols[1:]):
            for k in range(8): bm.faces.new((a[k], c[k], c[k + 1], a[k + 1]))
    me = bpy.data.meshes.new('zr_water'); bm.to_mesh(me); bm.free()
    water = K.link(bpy.data.objects.new('zr_water', me)); me.materials.append(K.water_material('zr_moat_water'))
    for p in me.polygons: p.use_smooth = True
    out['water'] = water
    # muddy bottom (slopes from the stone bank down to the wall foot)
    bot = B.boxes_obj('zr_moat_bottom', [(-XW, -WIN, WY1 - 0.01, -5.0, BOTTOM_Z - 0.3, BOTTOM_Z), (WIN, XW, WY1 - 0.01, -5.0, BOTTOM_Z - 0.3, BOTTOM_Z)])
    mm, nt, b = K.new_mat('zr_mud'); b.inputs['Base Color'].default_value = (0.05, 0.045, 0.03, 1); b.inputs['Roughness'].default_value = 0.6
    bot.data.materials.append(mm)
    # island bank: rough stone edge following bank_y, face from the bottom to just above the grass
    stone = K.stone_material('zr_bank_stone', wet_below=WATER_Z)
    for sgn in (-1, 1):
        bm = bmesh.new(); STEP = 0.2
        xs = sorted(sgn * WIN + sgn * i * STEP for i in range(int((XW - WIN) / STEP) + 1))
        prof = [(-0.10, BOTTOM_Z), (-0.07, WATER_Z - 0.35), (-0.04, WATER_Z + 0.12), (0.0, -0.12), (0.05, 0.05), (0.18, 0.09), (0.32, 0.06), (0.45, -0.03)]
        cols = []
        for x in xs:
            yb = bank_y(x); col = []
            for k, (dy, z) in enumerate(prof):
                n1 = noise.noise(Vector((x * 2.2, z * 2.2 + k, 3.0))); n2 = noise.noise(Vector((x * 7.0, z * 7.0, 5.0 + k)))
                jy = 0.06 * n1 + 0.02 * n2 if 0 < k < len(prof) - 1 else 0.0
                jz = (0.04 * n1 + 0.015 * n2) if k >= 3 else 0.0
                col.append(bm.verts.new((x, yb + dy + jy, z + jz + (h(x, yb + 0.45) if k >= 3 else 0.0))))
            cols.append(col)
        for a, c in zip(cols[:-1], cols[1:]):
            for k in range(len(prof) - 1):
                f = bm.faces.new((a[k], c[k], c[k + 1], a[k + 1]) if sgn > 0 else (c[k], a[k], a[k + 1], c[k + 1]))
        me = bpy.data.meshes.new('zr_bank'); bm.to_mesh(me); bm.free()
        o = K.link(bpy.data.objects.new(f'zr_bank_{"LR"[sgn > 0]}', me)); me.materials.append(stone)
        for p in me.polygons: p.use_smooth = True
        sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
        out.setdefault('bank', []).append(o)
    # concrete side walls of the window spur (where the moat ends), coping just above the grass
    sides = []
    for sgn in (-1, 1):
        x0, x1 = (WIN, WIN + 0.3) if sgn > 0 else (-WIN - 0.3, -WIN)
        y_end = bank_y(sgn * (WIN + 0.15)) + 0.3
        sides.append(K.box(f'zr_spur_wall_{"LR"[sgn > 0]}', x0, x1, WY1 - 0.005, y_end, BOTTOM_Z - 0.3, 0.12, mat=conc, bev=0.015))
        xe = (XW, XW + 0.3) if sgn > 0 else (-XW - 0.3, -XW)
        sides.append(K.box(f'zr_moat_end_{"LR"[sgn > 0]}', xe[0], xe[1], WY1 - 0.005, bank_y(sgn * XW) + 0.3, BOTTOM_Z - 0.3, 0.12, mat=conc, bev=0.015))
    out['spur_walls'] = sides
    out['bottom'] = bot
    return out


# ---------------------------------------------------------------- path side: wall, parapet, window, rail, path, benches, lamps
def path_side(conc, steel):
    objs = {}
    cap_m = B.concrete_material('zr_coping', grime=False)
    XE = XW + 8.0
    walls = xboxes('zr_moat_wall', [
        (-XW, -WIN, WY0, WY1, BOTTOM_Z - 0.3, PARA_Z - 0.1), (WIN, XW, WY0, WY1, BOTTOM_Z - 0.3, PARA_Z - 0.1),     # parapet runs
        (-XE, -XW, WY0, WY1, -0.3, PARA_Z - 0.1), (XW, XE, WY0, WY1, -0.3, PARA_Z - 0.1),                     # past the moat ends
        (-WIN, WIN, WY0, WY1, BOTTOM_Z - 0.3, GZ0),                                                           # under the glass
        (-WIN, -GW / 2, WY0, WY1, GZ0, WIN_TOP - 0.12), (GW / 2, WIN, WY0, WY1, GZ0, WIN_TOP - 0.12),           # beside it
        (-GW / 2, GW / 2, WY0, WY1, GZ0 + GH, WIN_TOP - 0.12)], conc)
    objs['wall'] = walls
    caps = [xboxes('zr_coping_l', [(-XE, -WIN, WY0 - 0.04, WY1 + 0.04, PARA_Z - 0.1, PARA_Z)], cap_m, bev=0.015, segs=3),
            xboxes('zr_coping_r', [(WIN, XE, WY0 - 0.04, WY1 + 0.04, PARA_Z - 0.1, PARA_Z)], cap_m, bev=0.015, segs=3),
            xboxes('zr_coping_win', [(-WIN - 0.04, WIN + 0.04, WY0 - 0.04, WY1 + 0.04, WIN_TOP - 0.12, WIN_TOP)], cap_m, bev=0.015, segs=3)]
    objs['coping'] = caps
    # window frame: dark steel reveal lining + glazing beads; glass sits 2 cm into the frame channel
    frame_m = B.paint_material('zr_frame_paint', (0.03, 0.035, 0.035), wear=0.15)
    fr = B.boxes_obj('zr_window_frame', [
        (-GW / 2, -GW / 2 + 0.06, WY0, WY1, GZ0, GZ0 + GH), (GW / 2 - 0.06, GW / 2, WY0, WY1, GZ0, GZ0 + GH),
        (-GW / 2, GW / 2, WY0, WY1, GZ0, GZ0 + 0.06), (-GW / 2, GW / 2, WY0, WY1, GZ0 + GH - 0.06, GZ0 + GH),
        # beads either side of the glass
        (-GW / 2 + 0.06, GW / 2 - 0.06, GY - 0.025, GY - 0.003, GZ0 + 0.06, GZ0 + 0.09),
        (-GW / 2 + 0.06, GW / 2 - 0.06, GY + GT + 0.003, GY + GT + 0.025, GZ0 + 0.06, GZ0 + 0.09),
        (-GW / 2 + 0.06, GW / 2 - 0.06, GY - 0.025, GY - 0.003, GZ0 + GH - 0.09, GZ0 + GH - 0.06),
        (-GW / 2 + 0.06, GW / 2 - 0.06, GY + GT + 0.003, GY + GT + 0.025, GZ0 + GH - 0.09, GZ0 + GH - 0.06),
        (-GW / 2 + 0.06, -GW / 2 + 0.09, GY - 0.025, GY - 0.003, GZ0 + 0.09, GZ0 + GH - 0.09),
        (GW / 2 - 0.09, GW / 2 - 0.06, GY - 0.025, GY - 0.003, GZ0 + 0.09, GZ0 + GH - 0.09),
        (-GW / 2 + 0.06, -GW / 2 + 0.09, GY + GT + 0.003, GY + GT + 0.025, GZ0 + 0.09, GZ0 + GH - 0.09),
        (GW / 2 - 0.09, GW / 2 - 0.06, GY + GT + 0.003, GY + GT + 0.025, GZ0 + 0.09, GZ0 + GH - 0.09)], bev=0.002)
    fr.data.materials.append(frame_m); objs['frame'] = fr
    gm, _ = K.glass_material('zr_glass', smudge=0.15)
    glass = K.glass_panel('zr_glass', 0.0, GY, GZ0 + 0.04, GW - 0.08, GH - 0.08, T=GT, mat=gm); objs['glass'] = glass
    # steel lean-rail on the parapet coping (posts every 2 m, rail 1.22 m), not over the window section
    rail = []
    for sgn in (-1, 1):
        xa, xb = sgn * (WIN + 0.3), sgn * (XW - 0.3)
        rail.append(K.tube('zr_rail', (xa, (WY0 + WY1) / 2, PARA_Z + 0.17), (xb, (WY0 + WY1) / 2, PARA_Z + 0.17), 0.024, mat=steel))
        n = int(abs(xb - xa) / 2.0)
        for i in range(n + 1):
            x = xa + (xb - xa) * i / n
            rail.append(K.tube('zr_rail_post', (x, (WY0 + WY1) / 2, PARA_Z), (x, (WY0 + WY1) / 2, PARA_Z + 0.17 - 0.02), 0.016, mat=steel))
            rail.append(K.box('zr_rail_foot', x - 0.05, x + 0.05, (WY0 + WY1) / 2 - 0.05, (WY0 + WY1) / 2 + 0.05, PARA_Z, PARA_Z + 0.008, mat=steel, bev=0.002))
    objs['rail'] = rail
    # path (pavers) + granite edging + lawn edge
    path = K.box('zr_path', -XW - 8, XW + 8, PY0, WY0, -0.3, 0.0, mat=clinker_material(), bev=0)
    objs['path'] = path
    gran = K.new_mat('zr_granite')
    nz = K.node(gran[1], 'ShaderNodeTexNoise', Scale=60.0, Detail=6.0)
    gran[1].links.new(K.mixc(gran[1], (0.22, 0.21, 0.2), (0.4, 0.39, 0.37), nz.outputs['Fac']), gran[2].inputs['Base Color'])
    gran[2].inputs['Roughness'].default_value = 0.7
    objs['edging'] = K.box('zr_edging', -XW - 8, XW + 8, PY0 - 0.1, PY0, -0.3, 0.025, mat=gran[0], bev=0.008)
    # benches on the lawn edge, facing the island (+Y)
    benches = []
    for bx in (-9.5, 8.5):
        benches += bench(bx, PY0 - 0.75, steel)
    objs['benches'] = benches
    return objs


def clinker_material():
    """Dutch fired-clay pavers (klinkers) 21 x 10 cm in running bond: red-brown to purple-grey, sand joints, a little wear"""
    m, nt, b = K.new_mat('zr_clinkers')
    tc = K.node(nt, 'ShaderNodeTexCoord'); P = tc.outputs['Object']
    br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.5; br.inputs['Scale'].default_value = 1.0
    br.inputs['Brick Width'].default_value = 0.21; br.inputs['Row Height'].default_value = 0.105; br.inputs['Mortar Size'].default_value = 0.004
    br.inputs['Mortar Smooth'].default_value = 0.4; br.inputs['Bias'].default_value = 0.0
    br.inputs['Color1'].default_value = (0.20, 0.075, 0.045, 1); br.inputs['Color2'].default_value = (0.13, 0.065, 0.055, 1)
    br.inputs['Mortar'].default_value = (0.22, 0.19, 0.14, 1); nt.links.new(P, br.inputs['Vector'])
    nz = K.node(nt, 'ShaderNodeTexNoise', Scale=30.0, Detail=8.0); nt.links.new(P, nz.inputs['Vector'])
    big = K.node(nt, 'ShaderNodeTexNoise', Scale=0.4, Detail=4.0); nt.links.new(P, big.inputs['Vector'])
    c = K.mixc(nt, br.outputs['Color'], nz.outputs['Color'], 0.18, 'OVERLAY')
    c = K.mixc(nt, c, (0.16, 0.13, 0.11), K.math_(nt, 'MULTIPLY', big.outputs['Fac'], 0.45))       # worn/dusty patches
    nt.links.new(c, b.inputs['Base Color'])
    nt.links.new(K.math_(nt, 'ADD', 0.62, K.math_(nt, 'MULTIPLY', br.outputs['Fac'], 0.3)), b.inputs['Roughness'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; bp.inputs['Distance'].default_value = 0.004
    nt.links.new(K.math_(nt, 'SUBTRACT', 1.0, br.outputs['Fac']), bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


def far_land():
    """flat meadow beyond the set (no grass instances) so no horizon gap shows, as 4 rectangles round the set area"""
    m, nt, b = K.new_mat('zr_far_meadow')
    tc = K.node(nt, 'ShaderNodeTexCoord'); nz = K.node(nt, 'ShaderNodeTexNoise', Scale=0.15, Detail=6.0)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    fn = K.node(nt, 'ShaderNodeTexNoise', Scale=3.0, Detail=8.0); nt.links.new(tc.outputs['Object'], fn.inputs['Vector'])
    c = K.mixc(nt, (0.035, 0.06, 0.016), (0.07, 0.085, 0.025), nz.outputs['Fac']); c = K.mixc(nt, c, fn.outputs['Color'], 0.1, 'OVERLAY')
    nt.links.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.9
    R = 400.0
    o = B.boxes_obj('zr_far_land', [(-R, -34.0, -R, R, -0.3, -0.03), (34.0, R, -R, R, -0.3, -0.03),
                                    (-34.0, 34.0, 34.0, R, -0.3, 1.5), (-34.0, 34.0, -R, -26.0, -0.3, -0.03)])
    o.data.materials.append(m)
    return o


def bench(cx, cy, steel):
    """park bench 1.8 m: two cast-steel side frames, 3 seat slats (seat top 0.45 m) and 2 back slats, facing +Y"""
    wood = B.new_mat('zr_bench_wood')
    m, nt, b = wood
    tc = K.node(nt, 'ShaderNodeTexCoord'); mp = K.node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.3, 8.0, 8.0)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    gr = K.node(nt, 'ShaderNodeTexNoise', Scale=5.0, Detail=10.0, Roughness=0.6); nt.links.new(mp.outputs[0], gr.inputs['Vector'])
    nt.links.new(K.mixc(nt, (0.16, 0.09, 0.045), (0.28, 0.17, 0.09), gr.outputs['Fac']), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.6
    paint = B.paint_material('zr_bench_paint', (0.02, 0.05, 0.035), wear=0.4)
    out = []
    L = 1.8
    for sx in (-L / 2 + 0.12, L / 2 - 0.12):
        x = cx + sx
        # leg frame: front leg, back leg (raked), seat rail, back upright, armrest
        out.append(K.box('zr_bench_leg_f', x - 0.025, x + 0.025, cy + 0.2, cy + 0.26, 0.0, 0.42, mat=paint, bev=0.006))
        out.append(K.box('zr_bench_leg_b', x - 0.025, x + 0.025, cy - 0.24, cy - 0.18, 0.0, 0.42, mat=paint, bev=0.006))
        out.append(K.box('zr_bench_rail', x - 0.025, x + 0.025, cy - 0.24, cy + 0.26, 0.38, 0.42, mat=paint, bev=0.006))
        up = K.box('zr_bench_upright', x - 0.025, x + 0.025, -0.03, 0.03, 0.0, 0.48, mat=paint, bev=0.006)
        up.location = (0, cy - 0.21, 0.42); up.rotation_euler[0] = math.radians(14)
        out.append(up)
        out.append(K.box('zr_bench_arm', x - 0.03, x + 0.03, cy - 0.15, cy + 0.27, 0.64, 0.68, mat=paint, bev=0.008))
        out.append(K.box('zr_bench_arm_post', x - 0.022, x + 0.022, cy + 0.2, cy + 0.25, 0.42, 0.64, mat=paint, bev=0.005))
    for k in range(3):
        y0 = cy - 0.22 + k * 0.165
        out.append(K.box('zr_bench_seat', cx - L / 2, cx + L / 2, y0, y0 + 0.145, 0.42, 0.455, mat=m, bev=0.006))
    for k in range(2):
        s = K.box('zr_bench_back', cx - L / 2, cx + L / 2, -0.07, 0.07, -0.016, 0.016, mat=m, bev=0.006)
        zz = 0.62 + k * 0.17
        s.data.transform(Matrix.Rotation(math.radians(-76), 4, 'X'))
        s.location = (0, cy - 0.21 - math.sin(math.radians(14)) * (zz - 0.42) / math.cos(math.radians(14)) + 0.025 + 0.017, zz)
        out.append(s)
    return out


def lamps():
    objs = K.B.import_ph('street_lamp_01'); lib = [o for o in objs if o.type == 'MESH']
    out = []
    base = lib[0]
    for i, x in enumerate((-17.0, -4.5, 13.5)):
        o = base if i == 0 else base.copy()
        if i: K.link(o)
        o.location = (x, PY0 - 0.6, 0.0)
        out.append(o)
    for o in objs:
        if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
    return out


# ---------------------------------------------------------------- dressing: rocks, shrubs, trees
def dressing(ground_obj):
    ph = B.ph_libs(); trees = B.tree_libs()
    random.seed(31); placed = []
    def put(lib, x, y, rot, s, r, sink=0.0):
        if not clear(x, y, r): return None
        if y < bank_y(x) + 0.6 + r and abs(x) > WIN - 0.5: return None
        if abs(x) < WIN + 0.5 and y < -4.0: return None
        for (px, py, pr) in placed:
            if math.hypot(px - x, py - y) < 0.6 * (pr + r): return None
        placed.append((x, y, r)); return B.inst(lib, (x, y, h(x, y) - sink), rot, s)
    rocks = []
    for lib, x, y, rot, s, r in ((ph['boulder_01'], -6.5, -2.5, 0.7, 1.5, 1.4), (ph['rock_moss_set_01_rock04'], -9.0, 0.5, 1.9, 1.2, 1.3),
                                 (ph['boulder_01'], 5.0, 3.0, 2.4, 1.2, 1.2), (ph['rock_moss_set_01_rock02'], -12.5, 4.5, 0.3, 1.1, 1.5),
                                 (ph['rock_moss_set_01_rock06'], 14.5, 2.0, 4.0, 1.0, 1.2), (ph['rock_moss_set_01_rock05'], -2.5, 6.5, 0.5, 1.1, 1.1),
                                 (ph['boulder_01'], 17.5, -3.5, 1.1, 1.3, 1.3), (ph['rock_moss_set_01_rock01'], -17.5, -2.0, 1.1, 1.2, 1.6)):
        e = put(lib, x, y, rot, s, r, sink=0.08)
        if e: rocks.append(e)
        else: print('ROCK skipped', lib.name, x, y)
    tk = list(trees.values()); tree_objs = []
    spots = [(random.uniform(-30, 30), random.uniform(8, 30)) for _ in range(60)]
    spots += [(random.uniform(-70, 70), random.uniform(34, 70)) for _ in range(60)]            # woods beyond the enclosure
    spots += [(sg * random.uniform(36, 70), random.uniform(-40, 34)) for sg in (-1, 1) for _ in range(30)]
    spots += [(-34.0 + 6.5 * i + random.uniform(-1.5, 1.5), random.uniform(-31.0, -27.0)) for i in range(11)]   # a row behind the path lawn, far
    spots += [(-31.0 + 6.5 * i + random.uniform(-1.5, 1.5), random.uniform(-38.0, -34.0)) for i in range(10)]   # enough back that their shadows stay off it
    for (x, y) in spots:
        if not clear(x, y, 1.0): continue
        if any(math.hypot(px - x, py - y) < 3.4 for (px, py, _) in placed): continue
        placed.append((x, y, 1.7))
        H = random.uniform(8.0, 13.0) if y > 0 else random.uniform(7.0, 9.0)
        far = y > 34 or abs(x) > 34
        zz = (1.5 if y > 34 and abs(x) < 34 else -0.03) if far else (h(x, y) if y > -10 else 0.0)
        if far: H = random.uniform(10.0, 16.0)
        tree_objs.append(B.inst(random.choice(tk), (x, y, zz - 0.15), random.uniform(0, 6.28), H))
    for (x, y) in ((-12.0, 1.5), (13.0, -1.5), (-15.0, -4.5)):      # a few nearer trees on the island
        if clear(x, y, 1.0) and all(math.hypot(px - x, py - y) > 2.5 for (px, py, _) in placed):
            placed.append((x, y, 1.5)); tree_objs.append(B.inst(random.choice(tk), (x, y, h(x, y) - 0.15), random.uniform(0, 6.28), random.uniform(7.0, 9.5)))
    shrubs = [ph[f'shrub_02_{k}'] for k in 'abcd']; pach = [ph[f'pachira_aquatica_01_{k}'] for k in 'cd']
    small = [ph[f'fern_02_{k}'] for k in 'bc'] + [ph[f'calathea_orbifolia_01_{k}'] for k in 'abc']
    for i in range(140):                                  # shrub belt at the foot of the tree line + clumps
        x, y = random.uniform(-30, 30), random.uniform(5.0, 12.0)
        if random.random() < 0.3: x, y = random.uniform(-30, 30), random.uniform(-4.0, 5.0)
        if random.random() < 0.6: put(random.choice(shrubs), x, y, random.uniform(0, 6.28), random.uniform(1.1, 1.7), 1.0)
        else: put(random.choice(pach), x, y, random.uniform(0, 6.28), random.uniform(1.8, 2.6), 0.9)
    for i in range(90):
        x, y = random.uniform(-26, 26), random.uniform(-5.0, 14.0)
        put(random.choice(small), x, y, random.uniform(0, 6.28), random.uniform(1.0, 1.6), 0.35)
    # hedge behind the path lawn (shrubs in a row), keeping the benches and lamps free
    hedge = []
    for row, yy in enumerate((-17.4, -18.3)):
        for i in range(95):
            x = -33.0 + i * 0.7 + random.uniform(-0.2, 0.2); y = yy + random.uniform(-0.25, 0.25)
            lib = random.choice(pach) if random.random() < 0.6 else random.choice(shrubs)
            sc = random.uniform(2.4, 3.2) if lib in pach else random.uniform(2.0, 2.6)
            hedge.append(B.inst(lib, (x, y, 0.0), random.uniform(0, 6.28), sc))
    for i in range(160):                                  # shrub belt along the island's back/side edges hides where the set ends
        if random.random() < 0.5: x, y = random.uniform(-34, 34), random.uniform(28.0, 33.5)
        else: x, y = random.choice((-1, 1)) * random.uniform(29.0, 33.5), random.uniform(-9.5, 33.0)
        if abs(x) < XW + 0.5 and y < -4.0: continue
        hedge.append(B.inst(random.choice(pach + shrubs), (x, y, h(x, y)), random.uniform(0, 6.28), random.uniform(2.2, 3.2)))
    for e in tree_objs:          # far trees: camera rays only
        if e.location.y > 22 or abs(e.location.x) > 34 or e.location.y < -26:
            e.visible_shadow = e.visible_diffuse = e.visible_glossy = e.visible_transmission = False
    print('DRESSING placed', len(placed), 'trees', len(tree_objs), 'behind path', sum(1 for e in tree_objs if e.location.y < -20))
    return rocks, tree_objs


def build(origin=(0.0, 0.0, 0.0), dense_grass=True):
    with K.Capture('zoo_rotterdam', origin) as cap:
        conc = B.concrete_material('zr_concrete'); steel = B.steel_material()
        g = ground(); B.grass(g, density=240.0 if dense_grass else 40.0)
        m = moat(conc)
        p = path_side(conc, steel)
        lp = lamps(); far_land()
        rocks, trees = dressing(g)
    w = cap.w
    yb = bank_y(NARROW_X)
    return dict(
        collection=cap.coll, root=cap.root,
        glass_center=w((0.0, GY + GT / 2, GZ0 + GH / 2)), glass=p['glass'],
        visitor_spot=w((0.0, GY - 0.35, 0.0)),
        gorilla_spot=w((0.0, GY + GT + 1.0, h(0.0, GY + GT + 1.0))),
        moat_jump_from=w((NARROW_X, yb + 0.35, h(NARROW_X, yb + 0.45) + 0.08)),
        moat_jump_to=w((NARROW_X, (WY0 + WY1) / 2, PARA_Z)),
        moat_splash=w((NARROW_X, (WY1 + yb) / 2, WATER_Z)),
        parapet_top=w((NARROW_X, (WY0 + WY1) / 2, PARA_Z)),
        path_land=w((NARROW_X, WY0 - 0.6, 0.0)),
        path_walk_from=w((-1.5, -12.2, 0.0)), path_walk_to=w((-13.5, -12.2, 0.0)),
        water=m['water'], island_ground=g,
        walk_surfaces=[g, p['path'], p['edging']] + m['bank'] + m['spur_walls'] + p['coping'],
        rocks=rocks, trees=trees, benches=p['benches'], lamps=lp,
    )


def look(scene):
    """bright saturated daylight: Nishita sky + sun strength 4, sun from the visitors' left, a little behind (side light on
    faces on both sides of the glass; the window wall's shadow stays short), AgX Medium High Contrast"""
    sun, w = K.daylight_look(scene, sun_elev=55.0, sun_az=200.0, sun_strength=4.0, sky_strength=0.2, exposure=0.0)
    return sun
