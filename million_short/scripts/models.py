"""Imports the user-provided store models: Gm_Walmart (exterior) and convenience-store interior."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from common import *

WM_SCALE = 6.0
WM_ENTRANCE = Vector((-5.67, -1.86, 0.0))   # model-space centre of the entrance (front faces +X)
INT_OFFSET = Vector((4.5, 2.39, -0.03))   # interior floor top lands at z=0       # interior: front wall outer face at y=-2.0, doorway at x=0
DOOR_W, DOOR_H = 2.2, 2.45                  # cut doorway (world)
DOOR_Y = -2.2                               # plane of the Walmart storefront glass

def _import(path, cname):
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    col = bpy.data.collections.new(cname); bpy.context.scene.collection.children.link(col)
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    root = bpy.data.objects.new(cname + "_root", None); col.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    return root, new, col

def _cutter(name, center, size):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.location = center; o.hide_render = True; o.display_type = 'WIRE'
    return o

def cut_doorway(objs, cutter):
    for o in objs:
        if o.type != 'MESH': continue
        a, b = world_bbox([o])
        c = cutter.location; s = cutter.dimensions / 2
        if a.x > c.x + s.x or b.x < c.x - s.x or a.y > c.y + s.y or b.y < c.y - s.y or a.z > c.z + s.z or b.z < c.z - s.z:
            continue
        m = o.modifiers.new("door", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = cutter; m.solver = 'EXACT'

def import_walmart():
    root, objs, col = _import(A("assets/walmart/Gm_Walmart.usdz"), "WalmartExt")
    M = Matrix.Rotation(math.radians(-90), 4, 'Z') @ Matrix.Scale(WM_SCALE, 4) @ Matrix.Translation(-WM_ENTRANCE)
    root.matrix_world = M
    for o in list(objs):
        if o.name in ("Object_17", "Object_19", "Object_39"):   # WAL*MART letters + entrance glass texture
            objs.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
    mn, mx = world_bbox([o for o in objs if o.type == 'MESH'])
    # carve the Walmart geometry out of the volume the store interior occupies
    vol = _cutter("InteriorVolumeCut", (3.3, 3.0, 2.0), (15.6, 10.2, 4.6))
    for o in objs:
        if o.type != 'MESH': continue
        a, b = world_bbox([o])
        if b.x < -4.5 or a.x > 11.1 or b.y < -2.1 or a.y > 8.1: continue
        m = o.modifiers.new("intcut", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = vol; m.solver = 'EXACT'
    cut = _cutter("DoorCutWM", (0, -2.3, DOOR_H / 2 - 0.05), (DOOR_W, 2.6, DOOR_H + 0.1))
    cut_doorway([o for o in objs if o.type == 'MESH'], cut)
    return dict(root=root, col=col, objs=objs, bbox=(mn, mx))

def import_interior():
    root, objs, col = _import(A("assets/interior/store_interior.usdz"), "StoreInterior")
    root.location = INT_OFFSET
    bpy.context.view_layer.update()
    cut = _cutter("DoorCutInt", (0, -1.85, DOOR_H / 2 - 0.05), (DOOR_W, 0.8, DOOR_H + 0.1))
    cut_doorway([o for o in objs if o.type == 'MESH' and world_bbox([o])[0].y < -1.5], cut)
    ceil = [o for o in objs if o.name.startswith("Object_0") or o.name.startswith("Object_2")]
    return dict(root=root, col=col, objs=objs)
