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
LANE_A = (3.6, -2.7)        # register end of checkout A (counter runs toward -X)
LANE_B = (6.3, -2.75)       # checkout B
def build_store():
    objs = store.load_store()
    # clear the corner where checkout B goes (a floor sign + candy stand baked into the shell)
    cut_faces(objs, ((5.6, 6.9), (-3.95, -2.15), (0.005, 2.2)))
    lanes = {}
    for k, (x, y) in (('A', LANE_A), ('B', LANE_B)):
        root, parts, drawer = P.make_checkout('CHECKOUT_' + k)
        root.location = (x, y, 0.0); lanes[k] = (root, parts, drawer)
    bpy.context.view_layer.update()
    return objs, lanes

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
