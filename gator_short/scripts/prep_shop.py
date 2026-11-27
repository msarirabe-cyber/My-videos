"""Drive-thru set: real shop model (scaled to metres), logos swapped for a text-free emblem,
drive-thru window + east window opened, interior service area, parking lot."""
import bpy, bmesh, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
reset()
objs = import_any(ASSETS + '/buildings/drive_thru_shopping_center/Shopping_Center.usdz')
root = wrap(objs, 'SHOP')
root.scale = (0.0254,) * 3
bpy.context.view_layer.update()
byname = {o.data.materials[0].name: o for o in objs if o.type == 'MESH'}

# ---- logos: keep only the 3 round badges, re-textured with the made-up emblem; delete every letter
lg = byname['Logos']
bm = bmesh.new(); bm.from_mesh(lg.data); uv = bm.loops.layers.uv.active
CIRC = [(180, 180, 152), (505, 140, 118), (180, 545, 152)]
dele = []
for f in bm.faces:
    u = sum(l[uv].uv.x for l in f.loops) / len(f.loops) * 1024
    v = (1 - sum(l[uv].uv.y for l in f.loops) / len(f.loops)) * 1024
    if not any((u - cx) ** 2 + (v - cy) ** 2 < (r * 1.02) ** 2 for cx, cy, r in CIRC):
        dele.append(f)
bmesh.ops.delete(bm, geom=dele, context='FACES')
bm.to_mesh(lg.data); bm.free()
m = lg.data.materials[0]
for n in m.node_tree.nodes:
    if n.type == 'TEX_IMAGE' and 'baseColor' in n.image.name:
        n.image = bpy.data.images.load(TEX + '/shop/emblem.png')
    if n.type == 'TEX_IMAGE' and 'emissive' in n.image.name.lower():
        pass
print('logo faces deleted', len(dele))
for n in byname['Body'].data.materials[0].node_tree.nodes:
    if n.type == 'TEX_IMAGE' and 'baseColor' in n.image.name:
        n.image = bpy.data.images.load(TEX + '/shop/body_clean.png')

# ---- open the drive-thru window (front, x 4.5-5.63) and the big low east window (y -2.4..-0.21)
gl = byname['Glass']
bm = bmesh.new(); bm.from_mesh(gl.data)
Mw = gl.matrix_world
dele = []
for f in bm.faces:
    c = Mw @ f.calc_center_median()
    if 4.4 < c.x < 5.7 and -3.5 < c.y < -3.3:
        dele.append(f)
    if 9.9 < c.x < 10.1 and -2.45 < c.y < -0.15:
        dele.append(f)
bmesh.ops.delete(bm, geom=dele, context='FACES')
bm.to_mesh(gl.data); bm.free()

# ---- holes in the wall body behind those windows (the wall mesh is solid behind the glass?)
def cut_box(obj, mn, mx):
    bm = bmesh.new(); bm.from_mesh(obj.data); M = obj.matrix_world
    d = [f for f in bm.faces if all(mn[i] < (M @ f.calc_center_median())[i] < mx[i] for i in range(3))]
    bmesh.ops.delete(bm, geom=d, context='FACES'); bm.to_mesh(obj.data); bm.free(); return len(d)
for o in (byname['Body'], byname['Parts']):
    print('cut', o.name, cut_box(o, (4.52, -3.6, 0.83), (5.61, -3.2, 1.76)), cut_box(o, (9.8, -2.38, 0.25), (10.2, -0.23, 2.92)))

S = bpy.context.scene.collection
# remove building geometry that pokes into the interior volume
for o in (byname['Body'], byname['Parts']):
    bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
    d = [f for f in bm.faces if any(all(lo < (M @ v.co)[i] < hi for i, lo, hi in zip(range(3), (3.7, -3.25, 0.2), (9.9, 2.33, 3.15))) for v in f.verts)]
    bmesh.ops.delete(bm, geom=d, context='FACES'); bm.to_mesh(o.data); bm.free(); print('inside cut', len(d))
def add_box(name, c, s, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    o = bpy.context.object; o.name = name; o.scale = s
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 3
    o.data.materials.append(mat); o.parent = None
    return o

# ---- interior service area (inside the shell: x 3.6..9.95, y -3.33..2.4)
FZ = 0.15
tile = mat_tex('in_floor', 'interior_tiles', scale=1.0)
plaster = mat_simple('in_wall', (0.62, 0.5, 0.36), 0.7)
steel = mat_tex('in_steel', 'metal_plate', rough=0.3); steel.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.9
lam = mat_simple('in_laminate', (0.42, 0.13, 0.06), 0.45)
ceil = mat_simple('in_ceiling', (0.85, 0.84, 0.8), 0.8)
lightm = mat_simple('in_lightpanel', (1, 1, 1), 0.5, emit=(1, 0.95, 0.85), emit_str=14)
inner = []
inner.append(add_box('in_floor', (6.8, -0.45, FZ - 0.05), (6.4, 5.8, 0.1), tile))
inner.append(add_box('in_ceiling', (6.8, -0.45, 3.25), (6.4, 5.8, 0.06), ceil))
inner.append(add_box('in_wall_back', (6.8, 2.38, 1.7), (6.4, 0.06, 3.2), plaster))
inner.append(add_box('in_wall_west', (3.62, -0.45, 1.7), (0.06, 5.8, 3.2), plaster))
# front wall inside, with the window opening (x 4.52..5.61, z 0.83..1.76)
def wall_with_hole(name, y, x0, x1, hx0, hx1, hz0, hz1):
    parts = [((x0 + hx0) / 2, hx0 - x0, (FZ + 3.2) / 2, 3.2 - FZ), ((hx1 + x1) / 2, x1 - hx1, (FZ + 3.2) / 2, 3.2 - FZ),
             ((hx0 + hx1) / 2, hx1 - hx0, (FZ + hz0) / 2, hz0 - FZ), ((hx0 + hx1) / 2, hx1 - hx0, (hz1 + 3.2) / 2, 3.2 - hz1)]
    for i, (cx, sx, cz, sz) in enumerate(parts):
        inner.append(add_box('%s_%d' % (name, i), (cx, y, cz), (sx, 0.06, sz), plaster))
wall_with_hole('in_wall_front', -3.30, 3.6, 9.95, 4.52, 5.61, 0.83, 1.76)
# east wall with the low window (y -2.38..-0.23, z 0.25..2.92)
for i, (cy, sy, cz, sz) in enumerate([((-3.33 - 2.38) / 2, 0.95, 1.7, 3.2), ((-0.23 + 2.4) / 2, 2.63, 1.7, 3.2),
                                       ((-2.38 - 0.23) / 2, 2.15, (FZ + 0.25) / 2, 0.25 - FZ + 0.02), ((-2.38 - 0.23) / 2, 2.15, (2.92 + 3.2) / 2, 0.28)]):
    inner.append(add_box('in_wall_east_%d' % i, (9.97, cy, cz), (0.06, sy, sz), plaster))
# window frames (aluminium) for the two openings
alu = mat_simple('alu_frame', (0.55, 0.56, 0.58), 0.35, metal=1.0)
for (c, s) in [((5.065, -3.42, 0.82), (1.17, 0.16, 0.04)), ((5.065, -3.42, 1.77), (1.17, 0.16, 0.04)),
               ((4.49, -3.42, 1.295), (0.04, 0.16, 0.99)), ((5.64, -3.42, 1.295), (0.04, 0.16, 0.99)),
               ((10.0, -1.305, 0.24), (0.16, 2.2, 0.04)), ((10.0, -1.305, 2.93), (0.16, 2.2, 0.04)),
               ((10.0, -2.40, 1.585), (0.16, 0.04, 2.7)), ((10.0, -0.21, 1.585), (0.16, 0.04, 2.7))]:
    inner.append(add_box('frame', c, s, alu, bevel=0.005))
# drive-thru counter under the window and a back counter
inner.append(add_box('counter_front_body', (5.2, -2.95, (FZ + 0.78) / 2), (2.8, 0.62, 0.78 - FZ), lam, bevel=0.01))
inner.append(add_box('counter_front_top', (5.2, -2.97, 0.8), (2.9, 0.7, 0.04), steel, bevel=0.008))
inner.append(add_box('counter_back_body', (5.6, 1.95, (FZ + 0.88) / 2), (3.6, 0.7, 0.88 - FZ), lam, bevel=0.01))
inner.append(add_box('counter_back_top', (5.6, 1.93, 0.9), (3.7, 0.76, 0.04), steel, bevel=0.008))
for i, x in enumerate([4.6, 6.8, 8.6]):
    for y in (-1.6, 1.0):
        inner.append(add_box('light_%d' % i, (x, y, 3.2), (0.6, 0.6, 0.03), lightm))
for o in inner:
    cube_uv(o, 1.0)
# Poly Haven props on the back counter
for mid, loc, rz in [('CoffeeCart_01', (7.9, 1.75, FZ), math.pi)]:
    ob = import_any(TEX + '/models/%s/%s.gltf' % (mid, mid))
    e = wrap(ob, 'prop_' + mid); e.location = loc; e.rotation_euler.z = rz
    inner.append(e)
inside = wrap(inner, 'SHOP_INTERIOR')

# ---- parking lot / road: big asphalt plane under the pad, curb-free
asph = mat_tex('lot_asphalt', 'asphalt_02', scale=1.0)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.0)); lot = bpy.context.object; lot.name = 'LOT'
lot.scale = (160, 160, 1); bpy.ops.object.transform_apply(scale=True)
cube_uv(lot, 3.0); lot.data.materials.append(asph)
save(BUILD + '/shop.blend')
