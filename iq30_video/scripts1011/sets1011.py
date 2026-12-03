"""iq30 scenes 10-11 sets.
Scene 10: the convenience store (store.py) + 2 built checkout lanes (props1011.make_checkout).
Scene 11: a street lined with the Buildings set on BOTH sides (sets34 helpers), a wide sidewalk (x>0 side)
with a sidewalk cafe: high bistro tables + stools in front of the shop fronts."""
import bpy, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, HERE + '/../scripts')
from sets34 import road_strip, sidewalk, ground_plane, building_row, ROAD_W, CURB_H
from build import cut_faces
import store, props1011 as P

# ---------------- scene 10 ----------------
# Owner 2026-12-02: no new-built checkouts - use the store's OWN counter + register, and copy it for the 2nd lane.
# The store's checkout unit (counter with candy rack + register) is cut out of the room mesh, copied, and the copy
# placed 2.4 m to the -X side as a parallel lane. Cashiers stand on the +X side (register keys face +X), customers -X.
UNIT_BOX = ((4.6, 5.76), (-0.56, 2.06), (-0.01, 2.2))
DRAWER_BOX = ((5.15, 5.68), (-0.5, 0.02), (0.87, 0.966))      # the register's base slab = its cash drawer
LANE_SHIFT = -2.4
REG_A = (5.42, -0.24); REG_B = (5.42 + LANE_SHIFT, -0.24)      # register centres
COUNTER_Z = 0.875
def _split(src, box, name):
    """move the faces of `src` lying fully inside box into a new object (same materials/UVs); returns it."""
    import bmesh
    (x0, x1), (y0, y1), (z0, z1) = box; mw = src.matrix_world
    inside = lambda f: all(x0 < (mw @ v.co).x < x1 and y0 < (mw @ v.co).y < y1 and z0 < (mw @ v.co).z < z1 for v in f.verts)
    me = src.data.copy(); bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not inside(f)], context='FACES'); bm.to_mesh(me); bm.free()
    bm = bmesh.new(); bm.from_mesh(src.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if inside(f)], context='FACES'); bm.to_mesh(src.data); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.matrix_world = mw.copy()
    return o

def _open_drawer_tray(o):
    """make the drawer slab an open tray: drop its upward faces, thin walls inward (store geometry, no new parts)."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); mw = o.matrix_world.to_3x3()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if (mw @ f.normal).normalized().z > 0.7 and f.calc_center_median().length > -1
                                and (o.matrix_world @ f.calc_center_median()).z > 0.95], context='FACES')
    bm.to_mesh(o.data); bm.free()
    md = o.modifiers.new('tray', 'SOLIDIFY'); md.thickness = 0.006 / max(1e-6, o.matrix_world.to_scale()[0]); md.offset = 1.0

def build_store():
    objs = store.load_store(); room = objs[0]
    unit = _split(room, UNIT_BOX, 'COUNTER_A')
    lanes = {}
    for k, sh in (('A', 0.0), ('B', LANE_SHIFT)):
        u = unit if k == 'A' else unit.copy()
        if k == 'B':
            u.data = unit.data.copy(); u.name = 'COUNTER_B'; bpy.context.scene.collection.objects.link(u)
            u.location.x += sh
        bpy.context.view_layer.update()
        box = ((DRAWER_BOX[0][0] + sh, DRAWER_BOX[0][1] + sh), DRAWER_BOX[1], DRAWER_BOX[2])
        dr = _split(u, box, 'DRAWER_' + k); _open_drawer_tray(dr)
        lanes[k] = (u, [u, dr], dr)
    bpy.context.view_layer.update()
    return objs + [l[0] for l in lanes.values()] + [l[2] for l in lanes.values()], lanes

# ---------------- scene 11 ----------------
WALK_L = 3.6; WALK_R = 6.0          # sidewalk widths: left (x<0), right (x>0, the cafe side)
def build_street11(seed=21):
    objs = []
    objs.append(road_strip('ROAD11', 'dashed', (0, 0), 0, 80, ROAD_W))
    objs.append(sidewalk('WALK11_L', (-(ROAD_W / 2 + WALK_L / 2), 0), 0, 80, WALK_L))
    objs.append(sidewalk('WALK11_R', (ROAD_W / 2 + WALK_R / 2, 0), 0, 80, WALK_R))
    objs.append(ground_plane((0, 0), 300, -0.02))
    bl = building_row((-(ROAD_W / 2 + WALK_L), -40), (0, 1), 80, 90, seed=seed)
    br = building_row((ROAD_W / 2 + WALK_R, -40), (0, 1), 80, -90, seed=seed + 5)
    # raise buildings onto the sidewalk top
    for o in bl + br:
        r = o.parent
        if r and abs(r.location.z) < 1e-6: r.location.z = CURB_H
    return objs, bl + br

CAFE_X = ROAD_W / 2 + WALK_R - 1.6     # table line, 1.6 m in front of the shop fronts
CAFE_TABLES = [(CAFE_X, y) for y in (-4.5, -1.5, 1.5, 4.5)]
def build_cafe():
    parts = []; tables = []
    for i, (x, y) in enumerate(CAFE_TABLES):
        t, tp = P.make_cafe_table('CAFE_T%d' % i); t.location = (x, y, CURB_H); parts += tp; tables.append(t)
        for j, dy in enumerate((-0.62, 0.62)):
            s, sp = P.make_stool('CAFE_S%d%d' % (i, j)); s.location = (x + 0.45, y + dy, CURB_H); parts += sp
        c, cp = P.make_cup('CAFE_C%d' % i); c.location = (x - 0.08, y + 0.1, CURB_H + 1.05); parts += cp
    return tables, parts
