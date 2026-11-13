"""Environment builders: synagogue, dorm interior (room + hallway + stairs), exterior."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from lib import *

# ============================================================== synagogue
SHUL_ROWS = [0.0, 1.2, 2.4, 3.6, 4.8, 6.0]       # seat-front lines (people stand at row+0.5)
SHUL_SEATS_R = [1.45, 2.25, 3.05, 3.85]          # x positions in the right block (mirrored on the left)
EMPTY_SEAT = (4, 0)                              # row index, seat index (right block, aisle seat)

def wall_with_holes(name, axis, coord, span, height, holes, m, thick=0.2):
    """Wall in the plane axis=coord ('x' or 'y'), spanning `span`=(a,b) along the other axis,
    with rectangular holes [(a0,a1,z0,z1)]. Built from boxes."""
    a0, a1 = span
    cuts = sorted(holes)
    pieces = []
    # vertical strips between holes (full height) and spandrels above/below holes
    xs = [a0] + [c for h in cuts for c in (h[0], h[1])] + [a1]
    for i in range(0, len(xs) - 1, 2):
        if xs[i + 1] - xs[i] > 1e-4: pieces.append((xs[i], xs[i + 1], 0, height))
    for h in cuts:
        pieces.append((h[0], h[1], 0, h[2]))
        pieces.append((h[0], h[1], h[3], height))
    objs = []
    for i, (p0, p1, z0, z1) in enumerate(pieces):
        if z1 - z0 < 1e-4: continue
        if axis == 'x':
            o = box_mm(f'{name}_{i}', (coord - thick / 2, p0, z0), (coord + thick / 2, p1, z1), m)
        else:
            o = box_mm(f'{name}_{i}', (p0, coord - thick / 2, z0), (p1, coord + thick / 2, z1), m)
        objs.append(o)
    return objs

def pew(name, x0, x1, y, m_wood, ledge=True):
    """Bench whose seat front edge is at y (people face +y). Returns objects."""
    out = []
    out.append(box_mm(name + '_seat', (x0, y - 0.46, 0.42), (x1, y, 0.47), m_wood, bevel=0.01))
    out.append(box_mm(name + '_back', (x0, y - 0.50, 0.47), (x1, y - 0.44, 0.98), m_wood, bevel=0.01))
    out.append(box_mm(name + '_rail', (x0, y - 0.53, 0.95), (x1, y - 0.41, 0.99), m_wood, bevel=0.008))
    for sx in (x0, x1 - 0.06):
        out.append(box_mm(name + f'_side{sx:.1f}', (sx, y - 0.55, 0.0), (sx + 0.06, y + 0.02, 0.98), m_wood, bevel=0.01))
    if ledge:  # book ledge on the back for the row behind
        out.append(box_mm(name + '_ledge', (x0 + 0.06, y - 0.72, 0.72), (x1 - 0.06, y - 0.50, 0.75), m_wood, bevel=0.005))
        out.append(box_mm(name + '_ledgelip', (x0 + 0.06, y - 0.73, 0.75), (x1 - 0.06, y - 0.71, 0.79), m_wood))
    return out

def build_synagogue():
    m_wall = mat('shul_wall', (0.78, 0.72, 0.6), 0.85)
    m_floor = wood_mat('shul_floor', (0.30, 0.17, 0.08), 3.0, 0.5, planks=True)
    m_wood = wood_mat('shul_pew', (0.30, 0.14, 0.05), 8.0, 0.4)
    m_dark = wood_mat('shul_darkwood', (0.16, 0.07, 0.03), 6.0, 0.4)
    m_ceiling = mat('shul_ceiling', (0.85, 0.82, 0.74), 0.9)
    m_frame = mat('shul_winframe', (0.92, 0.9, 0.85), 0.6)
    m_gold = mat('gold', (0.8, 0.58, 0.2), 0.3, metal=1.0)
    m_curtain = mat('parochet', (0.04, 0.04, 0.12), 0.95)
    m_cloth = mat('bimah_cloth', (0.08, 0.05, 0.22), 0.9)
    X0, X1, Y0, Y1, H = -5.5, 5.5, -3.0, 18.0, 7.5
    box_mm('shul_floor', (X0, Y0, -0.1), (X1, Y1, 0.0), m_floor)
    box_mm('shul_ceiling', (X0, Y0, H), (X1, Y1, H + 0.2), m_ceiling)
    wins = [(y, y + 1.5, 2.3, 6.3) for y in (-1.0, 2.6, 6.2, 9.8, 13.4)]
    for side, xc in (('L', X0 - 0.1), ('R', X1 + 0.1)):
        wall_with_holes('shul_wall' + side, 'x', xc, (Y0, Y1), H, wins, m_wall, thick=0.2)
        for (a, b, z0, z1) in wins:
            xin = xc + (0.11 if side == 'L' else -0.11)
            # frame + mullions (no glass: the bright morning sky shows through)
            for zz in (z0, z1 - 0.06, (z0 + z1) / 2):
                box_mm(f'wf_{side}{a}_{zz:.1f}', (xin - 0.04, a, zz), (xin + 0.04, b, zz + 0.06), m_frame)
            for yy in (a, b - 0.06, (a + b) / 2 - 0.03):
                box_mm(f'wfv_{side}{a}_{yy:.1f}', (xin - 0.04, yy, z0), (xin + 0.04, yy + 0.06, z1), m_frame)
            box_mm(f'sill_{side}{a}', (xin - 0.12, a - 0.05, z0 - 0.06), (xin + 0.12, b + 0.05, z0), m_frame)
    box_mm('shul_backwall', (X0, Y0 - 0.2, 0), (X1, Y0, H), m_wall)
    box_mm('shul_frontwall', (X0, Y1, 0), (X1, Y1 + 0.2, H), m_wall)
    # wainscot
    for side, xc in (('L', X0 + 0.02), ('R', X1 - 0.02)):
        box_mm('wains' + side, (xc - 0.02, Y0, 0), (xc + 0.02, Y1, 1.1), m_dark)
    # pews
    for r, y in enumerate(SHUL_ROWS):
        pew(f'pewR{r}', 1.05, 4.55, y, m_wood)
        pew(f'pewL{r}', -4.55, -1.05, y, m_wood)
    # bimah in the middle
    bx, by = 0.0, 10.2
    box_mm('bimah_base', (bx - 1.7, by - 1.6, 0), (bx + 1.7, by + 1.6, 0.5), m_dark, bevel=0.02)
    for i in range(3):  # steps on the near side
        box_mm(f'bimah_step{i}', (bx - 0.6, by - 1.6 - 0.3 * (3 - i), 0), (bx + 0.6, by - 1.6 - 0.3 * (2 - i), 0.5 * (i + 1) / 3.0 - 0.0), m_dark)
    for (x0, y0, x1, y1) in ((-1.7, -1.6, -0.6, -1.5), (0.6, -1.6, 1.7, -1.5), (-1.7, 1.5, 1.7, 1.6), (-1.7, -1.6, -1.6, 1.6), (1.6, -1.6, 1.7, 1.6)):
        box_mm(f'bimah_rail{x0}{y0}', (bx + x0, by + y0, 1.45), (bx + x1, by + y1, 1.52), m_dark)
        n = int(max(abs(x1 - x0), abs(y1 - y0)) / 0.18)
        for k in range(n + 1):
            t = k / max(1, n)
            px = bx + x0 + (x1 - x0) * t; py = by + y0 + (y1 - y0) * t
            cyl(f'bal{x0}{y0}{k}', 0.022, 0.95, (px if abs(x1 - x0) > 0.2 else bx + (x0 + x1) / 2, py if abs(y1 - y0) > 0.2 else by + (y0 + y1) / 2, 0.5), m_dark, seg=8)
    tbl = box_mm('bimah_table', (bx - 0.75, by - 0.45, 0.5), (bx + 0.75, by + 0.45, 1.5), m_dark)
    cloth = box_mm('bimah_cloth', (bx - 0.8, by - 0.5, 1.38), (bx + 0.8, by + 0.5, 1.52), m_cloth)
    # aron kodesh on the front wall
    box_mm('aron_platform', (-2.2, Y1 - 1.6, 0), (2.2, Y1, 0.5), m_dark)
    for i in range(2):
        box_mm(f'aron_step{i}', (-1.4, Y1 - 1.6 - 0.32 * (2 - i), 0), (1.4, Y1 - 1.6 - 0.32 * (1 - i), 0.25 * (i + 1)), m_dark)
    box_mm('aron_cab', (-1.4, Y1 - 0.6, 0.5), (1.4, Y1, 4.3), m_dark, bevel=0.03)
    box_mm('aron_crown', (-1.6, Y1 - 0.7, 4.3), (1.6, Y1, 4.55), m_dark, bevel=0.03)
    cur = box_mm('parochet', (-1.15, Y1 - 0.64, 0.75), (1.15, Y1 - 0.6, 4.05), m_curtain)
    sb = cur.modifiers.new('folds', 'WAVE'); sb.use_normal = False; sb.height = 0.0
    box_mm('parochet_trim', (-1.15, Y1 - 0.66, 0.75), (1.15, Y1 - 0.64, 0.85), m_gold)
    box_mm('parochet_trim2', (-1.15, Y1 - 0.66, 3.95), (1.15, Y1 - 0.64, 4.05), m_gold)
    for sx in (-1.5, 1.2):
        box_mm(f'aron_col{sx}', (sx, Y1 - 0.75, 0.5), (sx + 0.3, Y1 - 0.45, 4.3), m_dark, bevel=0.02)
    # tablets above the aron
    for sx in (-0.42, 0.02):
        box_mm(f'tablet{sx}', (sx, Y1 - 0.3, 4.6), (sx + 0.4, Y1 - 0.25, 5.4), m_gold, bevel=0.04)
    # ner tamid
    cyl('nertamid_chain', 0.004, 1.7, (0, Y1 - 1.0, 5.8), mat('chain', (0.3, 0.25, 0.15), 0.4, metal=1))
    sphere('nertamid', 0.09, (0, Y1 - 1.0, 5.75), emission_mat('nt_glow', (1.0, 0.25, 0.08), 6.0))
    # chandeliers
    for (cx, cy) in ((0, 3.0), (0, 10.2), (-3.0, 6.0), (3.0, 6.0), (0, 15.0)):
        cyl(f'chand_rod{cx}{cy}', 0.01, 2.2, (cx, cy, H - 2.2), m_gold, seg=6)
        cyl(f'chand_ring{cx}{cy}', 0.45, 0.05, (cx, cy, H - 2.25), m_gold, seg=24)
        for k in range(6):
            a = k * math.pi / 3
            sphere(f'bulb{cx}{cy}{k}', 0.05, (cx + 0.42 * math.cos(a), cy + 0.42 * math.sin(a), H - 2.14), emission_mat('bulb', (1.0, 0.8, 0.55), 8.0), seg=10)
        light(f'chandL{cx}{cy}', 'POINT', (cx, cy, H - 2.4), 60, (1.0, 0.82, 0.6), size=0.4)
    # morning light
    sun = light('shul_sun', 'SUN', (0, 0, 10), 4.5, (1.0, 0.86, 0.66), rot=(math.radians(62), 0, math.radians(-68)), size=0.03)
    sun.data.angle = math.radians(1.5)
    light('shul_fill', 'AREA', (0, 6, H - 0.3), 250, (0.95, 0.9, 0.82), size=8)
    w = world_color((0.95, 0.88, 0.75), 0.7)
    # visible morning sky beyond the windows (bright, warm)
    for side, xc in (('L', X0 - 2.0), ('R', X1 + 2.0)):
        sk = plane('sky_' + side, 24, 9, (xc, 7.5, 4.0), emission_mat('shul_sky', (1.0, 0.93, 0.8), 2.2), rot=(math.pi / 2, 0, math.pi / 2))
        sk.visible_shadow = False
    return dict(aisle_x=0.0)


# ============================================================== dorm interior
ROOM = dict(x0=0.0, x1=3.0, y0=0.0, y1=3.4, h=2.7, door=(0.35, 1.25), door_h=2.08, win=(0.8, 1.8, 0.95, 2.2))
HALL = dict(y0=-1.9, y1=-0.12, x0=-7.0, x1=4.2)
STAIR = dict(n=16, rise=0.17, run=0.35, xtop=-1.0, y0=-1.85, y1=-0.8)
BED = dict(x0=2.02, x1=2.97, y0=1.35, y1=3.35, top=0.52)       # mattress top height filled in by build
TABLE = dict(cx=0.6, cy=2.03, w=0.85, d=0.85, h=0.76)
CLOCK = (2.5, 3.4, 2.02)          # on the back wall, above the head of the bed (faces into the room)

def stair_top_z(i):
    """Top of step i (1..n), step n is the hallway floor level."""
    return -STAIR['rise'] * (STAIR['n'] - i)

def stair_x(i):
    """x-range of step i."""
    x1 = STAIR['xtop'] - STAIR['run'] * (STAIR['n'] - i)
    return (x1 - STAIR['run'], x1)

def build_dorm(variant='night', door_open=0.0, with_partner_chair=True):
    """Builds the third-floor dorm room, hallway and staircase.
    Returns dict of important objects."""
    R = ROOM
    m_wall = mat('dorm_wall', (0.72, 0.7, 0.62), 0.9)
    m_hallwall = mat('hall_wall', (0.62, 0.6, 0.52), 0.9)
    m_floor = wood_mat('dorm_floor', (0.34, 0.22, 0.12), 3.0, 0.55, planks=True)
    m_hallfloor = mat('hall_floor', (0.28, 0.26, 0.24), 0.7)
    m_ceil = mat('dorm_ceiling', (0.8, 0.79, 0.75), 0.95)
    m_trim = mat('trim', (0.32, 0.22, 0.13), 0.5)
    m_door = wood_mat('door', (0.42, 0.26, 0.13), 4.0, 0.45)
    m_metal = mat('brass', (0.75, 0.6, 0.3), 0.25, metal=1.0)
    m_stair = mat('stair', (0.33, 0.3, 0.27), 0.7)
    m_rail = wood_mat('rail', (0.25, 0.13, 0.06), 6.0, 0.4)
    out = {}
    # --- room shell
    box_mm('room_floor', (R['x0'] - 0.15, R['y0'], -0.12), (R['x1'] + 0.15, R['y1'] + 0.15, 0.0), m_floor)
    box_mm('room_ceiling', (R['x0'] - 0.15, R['y0'] - 0.15, R['h']), (R['x1'] + 0.15, R['y1'] + 0.15, R['h'] + 0.15), m_ceil)
    box_mm('room_wallL', (R['x0'] - 0.15, R['y0'] - 0.12, 0), (R['x0'], R['y1'] + 0.15, R['h']), m_wall)
    box_mm('room_wallR', (R['x1'], R['y0'] - 0.12, 0), (R['x1'] + 0.15, R['y1'] + 0.15, R['h']), m_wall)
    wx0, wx1, wz0, wz1 = R['win']
    wall_with_holes('room_wallB', 'y', R['y1'] + 0.075, (R['x0'] - 0.15, R['x1'] + 0.15), R['h'], [(wx0, wx1, wz0, wz1)], m_wall, thick=0.15)
    d0, d1 = R['door']
    wall_with_holes('room_wallF', 'y', -0.06, (HALL['x0'], HALL['x1']), R['h'], [(d0, d1, 0.0, R['door_h'])], m_hallwall, thick=0.12)
    # skirting
    box_mm('skirtL', (R['x0'], R['y0'], 0), (R['x0'] + 0.015, R['y1'], 0.09), m_trim)
    box_mm('skirtR', (R['x1'] - 0.015, R['y0'], 0), (R['x1'], R['y1'], 0.09), m_trim)
    box_mm('skirtB', (R['x0'], R['y1'] - 0.015, 0), (R['x1'], R['y1'], 0.09), m_trim)
    # door casing (both sides)
    for side, yy in (('in', 0.0), ('out', -0.12)):
        box_mm(f'casL_{side}', (d0 - 0.08, yy - 0.015, 0), (d0, yy + 0.015, R['door_h']), m_trim)
        box_mm(f'casR_{side}', (d1, yy - 0.015, 0), (d1 + 0.08, yy + 0.015, R['door_h']), m_trim)
        box_mm(f'casT_{side}', (d0 - 0.08, yy - 0.015, R['door_h']), (d1 + 0.08, yy + 0.015, R['door_h'] + 0.08), m_trim)
    # threshold under the doorway (fills the wall gap so the floor is continuous)
    box_mm('threshold', (d0, -0.125, -0.12), (d1, 0.0, 0.0), m_trim)
    # door: hinge at (d0, -0.03), opens inward (+y) by rotating +z
    hinge = empty('door_hinge', (d0 + 0.01, -0.06, 0.0))
    W = d1 - d0 - 0.02
    slab = box_mm('door_slab', (0, -0.02, 0.005), (W, 0.02, R['door_h'] - 0.01), m_door, bevel=0.004)
    slab.parent = hinge
    for k, (z0, z1) in enumerate(((0.25, 0.95), (1.15, 1.9))):  # panels
        for yy in (-0.022, 0.022):
            box_mm(f'door_panel{k}{yy}', (0.12, yy - 0.004, z0), (W - 0.12, yy + 0.004, z1), m_door).parent = hinge
    knob_pos = (W - 0.08, 0, 0.98)
    for yy, nm in ((-0.065, 'knob_out'), (0.065, 'knob_in')):
        k = sphere(nm, 0.03, (W - 0.08, yy, 0.98), m_metal, seg=16)
        k.parent = hinge
        sh = cyl(nm + '_shaft', 0.009, 0.045, (W - 0.08, (0.02 if yy > 0 else -0.02), 0.98), m_metal, seg=10,
                 rot=(-math.pi / 2 if yy > 0 else math.pi / 2, 0, 0))
        sh.parent = hinge
    box_mm('door_plate_out', (W - 0.11, -0.024, 0.9), (W - 0.05, -0.02, 1.06), m_metal).parent = hinge
    box_mm('door_plate_in', (W - 0.11, 0.02, 0.9), (W - 0.05, 0.024, 1.06), m_metal).parent = hinge
    hinge.rotation_euler.z = door_open
    out['door'] = hinge; out['door_w'] = W
    # --- window: frame, sill, glass, curtains
    m_wframe = mat('winframe', (0.85, 0.84, 0.8), 0.5)
    yb = R['y1']
    box_mm('win_sill', (wx0 - 0.08, yb - 0.08, wz0 - 0.04), (wx1 + 0.08, yb + 0.02, wz0), m_wframe)
    for nm, a, b in (('wl', (wx0 - 0.05, yb - 0.02, wz0), (wx0, yb + 0.15, wz1)), ('wr', (wx1, yb - 0.02, wz0), (wx1 + 0.05, yb + 0.15, wz1)),
                     ('wt', (wx0 - 0.05, yb - 0.02, wz1), (wx1 + 0.05, yb + 0.15, wz1 + 0.05)), ('wm', ((wx0 + wx1) / 2 - 0.025, yb + 0.04, wz0), ((wx0 + wx1) / 2 + 0.025, yb + 0.08, wz1))):
        box_mm('win_' + nm, a, b, m_wframe)
    glass = box_mm('win_glass', (wx0, yb + 0.055, wz0), (wx1, yb + 0.065, wz1), mat('glass', (0.6, 0.65, 0.7), 0.05, alpha=0.18))
    m_curt = mat('curtain', (0.42, 0.36, 0.28), 0.95)
    rod = cyl('curtain_rod', 0.012, (wx1 - wx0) + 0.5, (wx0 - 0.25, yb - 0.12, wz1 + 0.12), m_metal, seg=10, rot=(0, math.pi / 2, 0))
    for ci, (cx0, cx1) in enumerate(((wx0 - 0.22, (wx0 + wx1) / 2), ((wx0 + wx1) / 2, wx1 + 0.22))):
        bm = bmesh.new()
        nx, nz = 24, 12
        verts = []
        for j in range(nz + 1):
            row = []
            for i in range(nx + 1):
                x = cx0 + (cx1 - cx0) * i / nx
                z = (wz1 + 0.11) - (wz1 + 0.11 - (wz0 - 0.12)) * j / nz
                y = yb - 0.12 + 0.035 * math.sin(i * math.pi / 2.0)
                row.append(bm.verts.new((x, y, z)))
            verts.append(row)
        for j in range(nz):
            for i in range(nx):
                bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
        c = mesh_obj(f'curtain{ci}', bm, m_curt, smooth=True)
        c.modifiers.new('sol', 'SOLIDIFY').thickness = 0.008
    # outside: night/dawn backdrop seen through the window
    sky = plane('window_backdrop', 6, 4, (1.3, yb + 2.5, 1.6), emission_mat('backdrop', (0.05, 0.07, 0.14) if variant == 'night' else (0.5, 0.45, 0.4), 0.6), rot=(math.pi / 2, 0, 0))
    # --- furniture from the downloaded dorm model
    parts = dorm_parts()
    bed, tbl, chair, ns = parts['bed'], parts['table'], parts['chair'], parts['nightstand']
    def fit(o, dims, loc, rotz=0.0):
        o.rotation_euler.z = rotz
        bpy.context.view_layer.update()
        mn, mx = bbox_world(o)
        size = mx - mn
        o.scale = (dims[0] / size.x if abs(math.sin(rotz)) < 0.5 else dims[1] / size.x,
                   dims[1] / size.y if abs(math.sin(rotz)) < 0.5 else dims[0] / size.y, dims[2] / size.z)
        if abs(math.sin(rotz)) > 0.5:
            o.scale = (dims[1] / (size.y if False else size.x), dims[0] / size.y, dims[2] / size.z)
        bpy.context.view_layer.update()
        mn, mx = bbox_world(o)
        o.location = Vector(loc) - Vector(((mn.x + mx.x) / 2 - o.location.x, (mn.y + mx.y) / 2 - o.location.y, mn.z - o.location.z))
        bpy.context.view_layer.update()
    # bed long axis is x in the source; rotate so pillow end (source -x) points to +y
    bed.rotation_euler.z = -math.pi / 2
    bpy.context.view_layer.update()
    mn, mx = bbox_world(bed); sz = mx - mn
    bed.scale = (2.0 / sz.y, 0.95 / sz.x, 0.74 / sz.z)  # object-local x is world y after rotation
    bpy.context.view_layer.update()
    mn, mx = bbox_world(bed)
    bed.location += Vector(((BED['x0'] + BED['x1']) / 2 - (mn.x + mx.x) / 2, (BED['y0'] + BED['y1']) / 2 - (mn.y + mx.y) / 2, -mn.z))
    out['bed'] = bed
    mn, mx = bbox_world(tbl); sz = mx - mn
    tbl.scale = (TABLE['w'] / sz.x * tbl.scale.x, TABLE['d'] / sz.y * tbl.scale.y, TABLE['h'] / sz.z * tbl.scale.z)
    bpy.context.view_layer.update(); mn, mx = bbox_world(tbl)
    tbl.location += Vector((TABLE['cx'] - (mn.x + mx.x) / 2, TABLE['cy'] - (mn.y + mx.y) / 2, -mn.z))
    out['table'] = tbl
    # chairs (built here: plain wooden chairs, no arms). Chaim's faces +y, the partner's faces -y
    chairs = [simple_chair('chair_chaim', (TABLE['cx'], TABLE['cy'] - 0.62), facing=1)]
    if with_partner_chair:
        chairs.append(simple_chair('chair_partner', (TABLE['cx'], TABLE['cy'] + 0.62), facing=-1))
    out['chairs'] = chairs
    for o in (chair,):
        bpy.data.objects.remove(o)
    mn, mx = bbox_world(ns); sz = mx - mn
    ns.scale = (0.45 / sz.x, 0.42 / sz.y, 0.55 / sz.z)
    bpy.context.view_layer.update(); mn, mx = bbox_world(ns)
    ns.location += Vector((1.73 - (mn.x + mx.x) / 2, 3.12 - (mn.y + mx.y) / 2, -mn.z))
    out['nightstand'] = ns
    bpy.context.view_layer.update()
    out['bed_top'] = _top_z_at(bed, Vector(((BED['x0'] + BED['x1']) / 2, (BED['y0'] + BED['y1']) / 2)))
    out['table_top'] = _top_z_at(tbl, Vector((TABLE['cx'], TABLE['cy'])))
    out['ns_top'] = _top_z_at(ns, Vector((1.73, 3.12)))
    # bedding: blanket + pillow on the mattress
    # shelf with books over the table
    m_shelf = wood_mat('shelf', (0.3, 0.18, 0.09), 5, 0.5)
    box_mm('shelf', (0.0, 1.55, 1.55), (0.26, 2.55, 1.58), m_shelf)
    for k in range(3):
        box_mm(f'shelf_br{k}', (0.0, 1.6 + k * 0.45, 1.45), (0.2, 1.62 + k * 0.45, 1.55), m_shelf)
    rnd = random.Random(3)
    yb_ = 1.6
    bcols = [(0.35, 0.05, 0.05), (0.06, 0.12, 0.3), (0.12, 0.1, 0.08), (0.2, 0.15, 0.05), (0.05, 0.2, 0.1)]
    while yb_ < 2.5:
        t = rnd.uniform(0.03, 0.06); hgt = rnd.uniform(0.2, 0.28)
        box_mm(f'sbook{yb_:.2f}', (0.03, yb_, 1.58), (0.03 + rnd.uniform(0.15, 0.2), yb_ + t, 1.58 + hgt), mat(f'bk{len(bcols)}{rnd.randint(0,4)}', rnd.choice(bcols), 0.6))
        yb_ += t + 0.004
    # wall clock (front wall, inside)
    out['clock'] = build_clock(CLOCK, facing=-1)
    # desk lamp on the table (switched per shot)
    lamp_base = cyl('lamp_base', 0.07, 0.02, (0.28, 2.33, out['table_top']), mat('lamp_metal', (0.1, 0.1, 0.1), 0.4, metal=0.6))
    cyl('lamp_stem', 0.01, 0.38, (0.28, 2.33, out['table_top'] + 0.02), mat('lamp_metal', (0.1, 0.1, 0.1), 0.4, metal=0.6), seg=8)
    shade = cyl('lamp_shade', 0.13, 0.15, (0.28, 2.33, out['table_top'] + 0.33), mat('lamp_shade', (0.75, 0.55, 0.3), 0.8), r2=0.07)
    out['lamp_shade'] = shade
    # --- hallway
    H = HALL; S = STAIR
    box_mm('hall_floor_main', (S['xtop'], H['y0'], -0.12), (H['x1'], H['y1'], 0.0), m_hallfloor)
    box_mm('hall_floor_strip', (H['x0'], S['y1'], -0.12), (S['xtop'], H['y1'], 0.0), m_hallfloor)
    box_mm('hall_ceiling', (H['x0'], H['y0'] - 0.12, R['h']), (H['x1'], H['y1'], R['h'] + 0.15), m_ceil)
    box_mm('hall_wallS', (H['x0'], H['y0'] - 0.12, -3.0), (H['x1'], H['y0'], R['h']), m_hallwall)
    box_mm('hall_wallE', (H['x1'], H['y0'], 0), (H['x1'] + 0.12, H['y1'], R['h']), m_hallwall)
    box_mm('hall_wallW', (H['x0'] - 0.12, H['y0'], -3.0), (H['x0'], H['y1'], R['h']), m_hallwall)
    box_mm('stairwell_wallN', (H['x0'], S['y1'] - 0.1, -3.0), (S['xtop'], S['y1'], -0.12), m_hallwall)
    box_mm('lower_floor', (H['x0'], H['y0'], -2.84), (S['xtop'], S['y1'], -2.72), m_hallfloor)
    for i in range(1, S['n'] + 1):
        xa, xb = stair_x(i)
        z = stair_top_z(i)
        box_mm(f'step{i}', (xa, S['y0'], z - 0.17 if i > 1 else -2.72), (xb, S['y1'], z), m_stair)
        box_mm(f'nose{i}', (xb - 0.03, S['y0'], z - 0.02), (xb + 0.015, S['y1'], z), m_rail)
    # railing on the stairwell edge (y = y1) along the hallway strip, and along the flight
    box_mm('rail_top', (H['x0'] + 0.3, S['y1'] - 0.03, 0.92), (S['xtop'], S['y1'] + 0.03, 0.97), m_rail)
    for k in range(int((S['xtop'] - H['x0'] - 0.3) / 0.25) + 1):
        x = H['x0'] + 0.3 + k * 0.25
        cyl(f'hbal{k}', 0.014, 0.92, (x, S['y1'] - 0.0, 0.0), m_rail, seg=8)
    # hallway lights
    for k, x in enumerate((-3.5, 0.8, 3.2)):
        box_mm(f'hall_fixture{k}', (x - 0.4, -1.1, R['h'] - 0.05), (x + 0.4, -0.9, R['h']), emission_mat('fluor', (1.0, 0.95, 0.85), 4.0))
    # other doors along the hallway (closed)
    for k, x in enumerate((2.6, -4.6)):
        box_mm(f'hall_door{k}', (x, -0.135, 0.0), (x + 0.9, -0.125, 2.08), m_door)
        sphere(f'hall_knob{k}', 0.03, (x + 0.82, -0.17, 0.98), m_metal, seg=12)
    # number plate on Chaim's door frame
    return out

SEAT_H = 0.46
def simple_chair(name, xy, facing=1):
    """Wooden chair: seat top at SEAT_H, backrest on the side opposite to `facing` (+1 = sitter faces +y)."""
    m = wood_mat('chair_wood', (0.22, 0.12, 0.06), 6, 0.45)
    x, y = xy; w, d = 0.42, 0.42
    root = empty(name, (x, y, 0))
    parts = [box_mm(name + '_seat', (-w / 2, -d / 2, SEAT_H - 0.03), (w / 2, d / 2, SEAT_H), m, bevel=0.006)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            top = SEAT_H - 0.03 if sy == facing else 0.92
            parts.append(box_mm(f'{name}_leg{sx}{sy}', (sx * w / 2 - (0.035 if sx > 0 else 0), sy * d / 2 - (0.035 if sy > 0 else 0), 0),
                                (sx * w / 2 + (0 if sx > 0 else 0.035), sy * d / 2 + (0 if sy > 0 else 0.035), top), m))
    by = -facing * d / 2
    parts.append(box_mm(name + '_back', (-w / 2 + 0.035, by - 0.012 + (0.017 if facing > 0 else -0.017), 0.62), (w / 2 - 0.035, by + 0.012 + (0.017 if facing > 0 else -0.017), 0.88), m, bevel=0.004))
    for p in parts:
        p.location += Vector((x, y, 0))
    # join into one object so it is checked/handled as one prop
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = parts[0]; o.name = name
    bpy.data.objects.remove(root)
    return o

def _top_z_at(o, xy):
    """Highest surface z of object o above point xy (ray cast from above)."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg); mi = o.matrix_world.inverted()
    org = Vector((xy.x, xy.y, 5.0))
    ok, loc, nor, idx = oe.ray_cast(mi @ org, (mi.to_3x3() @ Vector((0, 0, -1))).normalized())
    return (o.matrix_world @ loc).z if ok else None


def build_clock(pos, facing=1):
    """Wall clock; facing=+1 faces +y (wall behind at -y), facing=-1 faces -y."""
    before = set(bpy.data.objects)
    hands = _build_clock_parts((0.0, 0.0, 0.0))
    root = empty('clock_root', pos)
    root.rotation_euler.z = 0.0 if facing > 0 else math.pi
    for o in set(bpy.data.objects) - before:
        if o.parent is None and o is not root: o.parent = root
    return hands

def _build_clock_parts(pos):
    x, y, z = pos
    m_case = mat('clock_case', (0.12, 0.08, 0.05), 0.4)
    m_face = mat('clock_face', (0.92, 0.9, 0.84), 0.6)
    m_hand = mat('clock_hand', (0.02, 0.02, 0.02), 0.5)
    case = cyl('clock_case', 0.17, 0.045, (x, y + 0.0, z), m_case, seg=40, rot=(-math.pi / 2, 0, 0))
    face = cyl('clock_face', 0.15, 0.005, (x, y + 0.045, z), m_face, seg=40, rot=(-math.pi / 2, 0, 0))
    for k in range(12):
        a = k * math.pi / 6
        L = 0.03 if k % 3 == 0 else 0.015
        t = box(f'tick{k}', (0.008 if k % 3 == 0 else 0.004, 0.002, L), (x + 0.125 * math.sin(a), y + 0.051, z + 0.125 * math.cos(a)), m_hand, rot=(0, a, 0))
    hands = {}
    for nm, ln, wd, off in (('hour', 0.075, 0.012, 0.053), ('minute', 0.115, 0.008, 0.056), ('second', 0.125, 0.003, 0.059)):
        piv = empty('clock_' + nm, (x, y + off, z))
        hb = box_mm('clockhand_' + nm, (-wd / 2, -0.0015, -0.015), (wd / 2, 0.0015, ln), m_hand if nm != 'second' else mat('sec', (0.6, 0.05, 0.05), 0.5))
        hb.parent = piv
        hands[nm] = piv
    cyl('clock_pin', 0.006, 0.01, (x, y + 0.055, z), m_hand, seg=10, rot=(-math.pi / 2, 0, 0))
    return hands

def set_clock(hands, f, seconds_total):
    """seconds_total = time of day in seconds (12h). Keyframes the three hands at frame f."""
    h = (seconds_total / 3600.0) % 12; m = (seconds_total / 60.0) % 60; s = seconds_total % 60
    for nm, ang in (('hour', h / 12), ('minute', m / 60), ('second', s / 60)):
        o = hands[nm]; o.rotation_euler = (0, ang * 2 * math.pi, 0); o.keyframe_insert('rotation_euler', frame=f)


# ============================================================== Gemara + candle + props
def gemara(name, loc, rotz=0.0, open_=True, scale=1.0):
    """An open Gemara (large folio) lying on a surface at loc (base z)."""
    from PIL import Image, ImageDraw, ImageFont
    import os
    path = os.path.join(REPO, 'build', 'gemara_page.png')
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        W, H = 600, 840
        im = Image.new('RGB', (W, H), (226, 214, 186)); d = ImageDraw.Draw(im)
        try:
            fbig = ImageFont.truetype('/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf', 30)
            fsm = ImageFont.truetype('/usr/share/fonts/truetype/freefont/FreeSerif.ttf', 13)
            fmid = ImageFont.truetype('/usr/share/fonts/truetype/freefont/FreeSerif.ttf', 18)
        except Exception:
            fbig = fsm = fmid = ImageFont.load_default()
        letters = 'אבגדהוזחטיכלמנסעפצקרשת'
        rnd = random.Random(7)
        def line(n): return ''.join(rnd.choice(letters) if rnd.random() > 0.18 else ' ' for _ in range(n))
        d.text((W / 2, 60), 'גמרא', font=fbig, fill=(30, 22, 15), anchor='mm')
        for yy in range(100, 790, 17):          # side commentaries (small type)
            d.text((40, yy), line(16), font=fsm, fill=(45, 35, 25))
            d.text((W - 190, yy), line(16), font=fsm, fill=(45, 35, 25))
        for yy in range(240, 620, 24):          # central text block
            d.text((215, yy), line(14), font=fmid, fill=(20, 15, 10))
        d.rectangle((205, 230, W - 205, 630), outline=(80, 60, 40), width=2)
        im.save(path)
    m_page = tex_mat('gemara_page', path, rough=0.8)
    m_cover = mat('gemara_cover', (0.22, 0.05, 0.04), 0.5)
    m_edge = mat('gemara_edge', (0.86, 0.8, 0.66), 0.8)
    root = empty(name, loc); root.rotation_euler.z = rotz; root.scale = (scale,) * 3
    W, D, T = 0.29, 0.40, 0.035   # one page block
    for side in (-1, 1):
        cv = box_mm(f'{name}_cover{side}', (0 if side > 0 else -W - 0.012, -D / 2 - 0.01, 0), (W + 0.012 if side > 0 else 0, D / 2 + 0.01, 0.006), m_cover)
        cv.parent = root
        blk = box_mm(f'{name}_block{side}', (0.004 if side > 0 else -W, -D / 2, 0.006), (W if side > 0 else -0.004, D / 2, T), m_edge)
        blk.parent = root
        pg = plane(f'{name}_page{side}', W - 0.01, D - 0.01, (side * W / 2, 0, T + 0.0008), m_page)
        # page UV covers full texture; mirror second page
        pg.parent = root
        if side < 0: pg.scale.x = -1
        # slight page curl near the spine
        cu = box_mm(f'{name}_curl{side}', (side * 0.004 - 0.012 if side > 0 else -0.012, -D / 2, T - 0.004), (0.012, D / 2, T + 0.008), m_edge)
        cu.parent = root
    return root

def candle(name, loc, height=0.16, lit=True):
    """Candle standing in a small holder at loc (base on the surface). Returns (root, flame, light)."""
    root = empty(name, loc)
    m_holder = mat('candle_holder', (0.55, 0.45, 0.3), 0.35, metal=0.8)
    m_wax = mat('wax', (0.93, 0.9, 0.82), 0.5)
    hb = cyl(name + '_dish', 0.05, 0.012, (0, 0, 0), m_holder, seg=24); hb.parent = root
    cup = cyl(name + '_cup', 0.022, 0.03, (0, 0, 0.012), m_holder, seg=16); cup.parent = root
    w = cyl(name + '_wax', 0.017, height, (0, 0, 0.02), m_wax, seg=16); w.parent = root
    wick = cyl(name + '_wick', 0.0015, 0.012, (0, 0, 0.02 + height), mat('wick', (0.02, 0.02, 0.02), 0.9), seg=6); wick.parent = root
    flame = lt = None
    if lit:
        flame = sphere(name + '_flame', 0.009, (0, 0, 0.02 + height + 0.022), emission_mat('flame', (1.0, 0.62, 0.22), 12.0), seg=12, scale=(1, 1, 2.4))
        flame.parent = root
        glow = sphere(name + '_glow', 0.02, (0, 0, 0.02 + height + 0.024), mat('flameglow', (1, 0.5, 0.15), 0.5, emit=(1, 0.55, 0.2), estr=2.0, alpha=0.12), seg=12, scale=(1, 1, 1.8))
        glow.parent = root
        lt = light(name + '_light', 'POINT', (0, 0, 0.02 + height + 0.05), 4.0, (1.0, 0.6, 0.28), size=0.02)
        lt.parent = root
    return root, flame, lt

def flicker(lt, flame, f0, f1, base=4.0, seed=1):
    r = random.Random(seed)
    for f in range(f0, f1 + 1, 2):
        k = 1 + 0.18 * math.sin(f * 0.9 + r.random()) + r.uniform(-0.1, 0.1)
        lt.data.energy = base * k; lt.data.keyframe_insert('energy', frame=f)
        if flame:
            flame.scale = (1, 1, 2.4 * (0.9 + 0.2 * r.random())); flame.keyframe_insert('scale', frame=f)


def police_tape(name, p0, p1, width=0.07, sag=0.03):
    """Yellow tape strip from p0 to p1 (world), text texture, slight sag."""
    from PIL import Image, ImageDraw, ImageFont
    import os
    path = os.path.join(REPO, 'build', 'tape.png')
    if not os.path.exists(path):
        im = Image.new('RGB', (1024, 64), (240, 200, 20)); d = ImageDraw.Draw(im)
        f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', 40)
        x = 10
        while x < 1024:
            d.text((x, 32), 'POLICE LINE  DO NOT CROSS', font=f, fill=(15, 15, 15), anchor='lm'); x += 610
        im.save(path)
    m = tex_mat('tape', path, rough=0.45)
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    n = 24
    d = (p1 - p0).normalized()
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 1e-3: side = Vector((1, 0, 0))
    up = side.cross(d).normalized()
    rows = []
    for i in range(n + 1):
        t = i / n
        c = p0 + (p1 - p0) * t - Vector((0, 0, 1)) * sag * 4 * t * (1 - t)
        twist = 0.15 * math.sin(t * math.pi * 2)
        u = (up * math.cos(twist) + side * math.sin(twist)) * width / 2
        rows.append((bm.verts.new(c - u), bm.verts.new(c + u)))
    for i in range(n):
        f = bm.faces.new((rows[i][0], rows[i + 1][0], rows[i + 1][1], rows[i][1]))
        for lp, (uu, vv) in zip(f.loops, ((i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1))):
            lp[uv].uv = (uu * L / 1.6, vv)
    o = mesh_obj(name, bm, m)
    o.modifiers.new('sol', 'SOLIDIFY').thickness = 0.002
    return o


# ============================================================== exterior
BLD_SCALE = 4.5
HIS_WINDOW = Vector((-0.97 * BLD_SCALE, -0.69 * BLD_SCALE, (1.63 + 2.06) / 2 * BLD_SCALE))  # 3rd floor, front facade
HIS_WIN_SIZE = (0.2 * BLD_SCALE, 0.43 * BLD_SCALE)

def build_exterior(variant='night'):
    objs = _import_building()
    m_asph = mat('asphalt', (0.05, 0.05, 0.055), 0.8)
    m_side = mat('sidewalk', (0.35, 0.34, 0.32), 0.85)
    box_mm('street', (-60, -40, -0.12), (60, -9, -0.02), m_asph)
    box_mm('sidewalk', (-60, -9, -0.12), (60, -6.0, 0.03), m_side)
    box_mm('curb', (-60, -9.15, -0.12), (60, -9.0, 0.06), m_side)
    box_mm('lawn', (-60, -6.0, -0.12), (60, 40, 0.0), mat('lawn', (0.06, 0.09, 0.04), 0.95))
    # neighbouring low buildings for depth
    rnd = random.Random(11)
    for k, x in enumerate((-30, -19, 19, 30)):
        h = rnd.uniform(6, 11)
        box_mm(f'nb{k}', (x - 4.5, -2, 0), (x + 4.5, 8, h), mat(f'nbm{k}', (0.25 + 0.05 * k % 2, 0.16, 0.12), 0.9))
    # trees (simple)
    for k, x in enumerate((-13, 12, -24, 24)):
        cyl(f'trunk{k}', 0.18, 3.2, (x, -7.5, 0.03), mat('bark', (0.12, 0.08, 0.05), 0.9), seg=10)
        sphere(f'crown{k}', 2.0, (x, -7.5, 4.6), mat('leaves', (0.05, 0.12, 0.05) if variant == 'night' else (0.08, 0.16, 0.06), 0.9), seg=16, scale=(1, 1, 1.15))
    # street lamps
    for k, x in enumerate((-8, 8)):
        cyl(f'lamppost{k}', 0.07, 5.0, (x, -8.6, 0.03), mat('post', (0.08, 0.08, 0.08), 0.5, metal=0.5), seg=10)
        sphere(f'lamphead{k}', 0.22, (x, -8.6, 5.1), emission_mat('streetlamp', (1.0, 0.75, 0.45), 18.0 if variant == 'night' else 0.5), seg=12)
        if variant == 'night':
            light(f'streetL{k}', 'POINT', (x, -8.6, 4.8), 900, (1.0, 0.72, 0.42), size=0.3)
    return objs

def _import_building():
    from lib import _import
    objs = _import(BUILDING)
    roots = [o for o in objs if o.parent is None]
    r = empty('building_root')
    for o in roots: o.parent = r
    r.scale = (BLD_SCALE,) * 3
    bpy.context.view_layer.update()
    # drop the model's own ground plate (we build our own street) – keeps nothing floating
    # the model stores every face twice (back to back, opposite normals): Cycles then self-shadows them
    # black. Keep only the copy facing away from the building centre.
    for o in objs:
        if o.type != 'MESH': continue
        me = o.data
        bm = bmesh.new(); bm.from_mesh(me)
        ctr = sum((vv.co for vv in bm.verts), Vector()) / max(1, len(bm.verts))
        seen = {}
        kill = []
        for f in bm.faces:
            key = tuple(sorted(tuple(round(c, 4) for c in vv.co) for vv in f.verts))
            if key in seen:
                g = seen[key]
                out_f = (f.calc_center_median() - ctr).dot(f.normal)
                out_g = (g.calc_center_median() - ctr).dot(g.normal)
                kill.append(f if out_f < out_g else g)
                if out_f >= out_g: seen[key] = f
            else:
                seen[key] = f
        bmesh.ops.delete(bm, geom=list(set(kill)), context='FACES_ONLY')
        bm.to_mesh(me); bm.free()
        if me.has_custom_normals:
            with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o]):
                bpy.ops.mesh.customdata_custom_splitnormals_clear()
    keep = []
    for o in objs:
        if o.type == 'MESH' and o.data.materials and o.data.materials[0].name.startswith('Ground'):
            bpy.data.objects.remove(o)
        else:
            keep.append(o)
    return keep

def remove_glass_at(objs, center, radius=0.6):
    """Delete glass faces of the building near a world point (to open his window)."""
    for o in objs:
        if o.type != 'MESH' or not o.data.materials or not o.data.materials[0].name.startswith('glass'): continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        mw = o.matrix_world
        kill = [f for f in bm.faces if (mw @ f.calc_center_median() - center).length < radius]
        bmesh.ops.delete(bm, geom=kill, context='FACES')
        bm.to_mesh(o.data); bm.free()
