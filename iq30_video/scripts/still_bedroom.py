import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from build import *
args = sys.argv[sys.argv.index('--') + 1:]; OUT, MODE = args[0], args[1]; VIEW = args[2] if len(args) > 2 else 'wide'
bpy.ops.wm.read_factory_settings(use_empty=True)
root, setm = load_set('apt')
# turn the living area into the bedroom corner: hide sofa group, coffee table, rug, armchair
hidden = []
for o in setm:
    lo, hi = bbox([o]); c = (lo + hi) / 2; d = hi - lo
    if o.name != 'Material3.009' and -2.2 < c.x < 1.0 and -1.9 < c.y < 2.2 and hi.z < 1.25 and max(d.x, d.y) < 4.5 and lo.z > -0.5:
        o.hide_render = True; hidden.append(o.name)
print('HIDDEN', len(hidden))
def cut_faces(objs, box, keep_floor=None):
    (x0, x1), (y0, y1), (z0, z1) = box; n = 0
    for o in objs:
        if o.type != 'MESH' or o.hide_render: continue
        mw = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data)
        dead = [f for f in bm.faces if all(x0 < (mw @ v.co).x < x1 and y0 < (mw @ v.co).y < y1 and z0 < (mw @ v.co).z < z1 for v in f.verts)]
        if dead:
            bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(o.data); n += len(dead)
        bm.free()
    return n
print('CUT furniture', cut_faces(setm, ((-2.35, 1.6), (-2.55, 2.0), (0.17, 1.3))))
def face_mat(origin, direction):
    h = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector(origin), Vector(direction).normalized())
    o = h[4]; p = o.data.polygons[h[3]] if o.data.polygons and h[3] < len(o.data.polygons) else None
    return o, (o.material_slots[p.material_index].material if p is not None and o.material_slots else None)
fo, fm = face_mat((-1.0, -0.2, 1.0), (0, 0, -1)); print('FLOORMAT', fo.name, fm.name if fm else None)
print('CUT blinds', cut_faces(setm, ((-2.4, 1.65), (-2.8, -2.5), (0.2, 2.45))))
lo, hi = bbox(setm); print('APT', lo, hi)
floor_z = 0.0375 + 0.0  # apartment floor height (survey: lowest interior surface)
bed_r, bed = load_prop('GothicBed_01'); ns_r, ns = load_prop('ClassicNightstand_01'); cl_r, cl = make_digital_clock()
for r in (bed_r, ns_r): print(r.name, [round(v, 2) for v in (bbox([o for o in r.children_recursive if o.type == 'MESH'])[1] - bbox([o for o in r.children_recursive if o.type == 'MESH'])[0])])
dg = bpy.context.evaluated_depsgraph_get()
def rc(o, d):
    h = bpy.context.scene.ray_cast(dg, Vector(o), Vector(d).normalized()); return (round(h[1].z, 3) if d[2] else tuple(round(v, 2) for v in h[1]), h[4].name if h[0] else None)
print('FLOOR', rc((0, -1, 2), (0, 0, -1)), rc((-1, -1.5, 2), (0, 0, -1)))
for x in (-2.5, -1.5, -0.5, 0.5, 1.5, 2.5, 3.5):
    print('WALL-y', x, rc((x, 0, 1.5), (0, -1, 0)), 'z0.5', rc((x, 0, 0.5), (0, -1, 0)))
for y in (-2, -1, 0, 1):
    print('WALL-x', y, rc((0, y, 1.5), (-1, 0, 0)))
for o in setm:
    if o.name in ('Material3.034', 'Material3.002', 'Material3.036', 'Material3.025', 'Material3.023', 'Material3.003', 'Material3.030', 'Material3.037'): o.hide_render = True   # blinds raised
    lo_, hi_ = bbox([o]); c_ = (lo_ + hi_) / 2
    if -2.3 < c_.x < 1.6 and -2.55 < c_.y < 2.2 and hi_.z < 1.3 and max((hi_ - lo_).x, (hi_ - lo_).y) < 3: o.hide_render = True
for xy in ((-0.6,-1.3),(0.2,-0.6),(0.6,0.2),(-0.9,-0.4),(-1.2,0.6)):
    h=bpy.context.scene.ray_cast(dg, Vector((xy[0],xy[1],2.4)), Vector((0,0,-1)))
    print('HIT',xy,round(h[1].z,2),h[4].name if h[0] else None, h[4].hide_render if h[0] else '', [round(v,2) for v in (bbox([h[4]])[1]-bbox([h[4]])[0])] if h[0] else '')
print('STRIPE', rc((-1.5, -0.2, 1.6), (-1, 0, 0)), rc((-1.5, 0.3, 1.2), (-1, 0, 0)))
def floor_at(x, y):
    h = bpy.context.scene.ray_cast(dg, Vector((x, y, 2.5)), Vector((0, 0, -1)))
    return h[1].z
fz = floor_at(-1.4, -1.75); print('FZ', fz)
bed_r.rotation_euler.z = math.radians(float(os.environ.get('BEDROT', 90)))
bed_r.location = (-1.38, -1.72, 0); bpy.context.view_layer.update()
lo, hi = bbox(bed); bed_r.location.x += (-2.38 - lo.x); bed_r.location.z += fz - lo.z; bpy.context.view_layer.update()
lo, hi = bbox(bed); print('BED', lo, hi)
ns_r.rotation_euler.z = math.radians(-90); ns_r.location = (0, 0, 0); bpy.context.view_layer.update()
l2, h2 = bbox(ns); ns_r.location = (-2.36 - l2.x, hi.y + 0.08 - l2.y, fz - l2.z); bpy.context.view_layer.update()
l2, h2 = bbox(ns); print('NS', l2, h2)
cl_r.rotation_euler.z = math.radians(115); bpy.context.view_layer.update(); l3, h3 = bbox(cl)
cl_r.location = ((l2.x + h2.x) / 2 - (l3.x + h3.x) / 2 + 0.0, (l2.y + h2.y) / 2 - (l3.y + h3.y) / 2, h2.z - l3.z); bpy.context.view_layer.update()
world((0.6, 0.7, 0.85), 0.3)
area((-0.4, -2.45, 1.4), (90, 0, 0), 3.5, 700, (1.0, 0.88, 0.75))      # morning light through the window
area((-0.8, -0.6, 2.05), (0, 0, 0), 2.0, 220, (1.0, 0.95, 0.9))
print('CEIL', rc((-1, -1, 1.5), (0, 0, 1)), rc((0, 0, 1.5), (0, 0, 1)))       # soft ceiling fill
props = bed + ns + cl
if MODE == 'ps1':
    ps1_apply([o for o in setm if not o.hide_render], 128, 0.5); ps1.textures(props, 128); ps1.wobble(bed + ns)   # clock digits too small for vertex snapping
l4, h4 = bbox(cl); cc = (l4 + h4) / 2
if VIEW == 'wide': camera((0.9, 0.9, 1.65), (-1.6, -1.6, 0.6), 18); tag = 'bedroom'
else: camera((cc.x + 0.55, cc.y + 0.25, cc.z + 0.12), (cc.x, cc.y, cc.z - 0.01), 50); tag = 'bedroom_clock'
if MODE == 'raw': render(f'{OUT}/{tag}_raw.png', 960, 540, 16)
else:
    render(f'{OUT}/{tag}_ps1lo.png', 480, 270, 16); ps1.post(f'{OUT}/{tag}_ps1lo.png', f'{OUT}/{tag}_ps1.png', (960, 540))
os._exit(0)
