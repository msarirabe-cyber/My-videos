"""Scenes 6-8 sets: loaders that import each model at real-world scale and return its objects + bounds."""
import bpy, math, random
from mathutils import Vector, Matrix
from common import *


def _import(kind, path):
    before = set(bpy.data.objects)
    if kind == 'usd':
        bpy.ops.wm.usd_import(filepath=path)
    elif kind == 'obj':
        bpy.ops.wm.obj_import(filepath=path)
    elif kind == 'blend':
        with bpy.data.libraries.load(path) as (s, d):
            d.objects = s.objects
        for o in d.objects:
            if o:
                bpy.context.scene.collection.objects.link(o)
    return [o for o in bpy.data.objects if o not in before]


def bounds(objs):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


def place(objs, scale, floor_to=0.0, center=True, loc=(0, 0, 0), rot_z=0.0):
    """Parent all roots to one empty, scale, put the lowest point on floor_to, centre in XY."""
    root = bpy.data.objects.new('SetRoot', None)
    bpy.context.scene.collection.objects.link(root)
    for o in objs:
        if o.parent is None:
            o.parent = root
    root.scale = (scale, scale, scale)
    bpy.context.view_layer.update()
    mn, mx = bounds(objs)
    c = (mn + mx) / 2
    root.location = (-c.x if center else 0, -c.y if center else 0, floor_to - mn.z)
    bpy.context.view_layer.update()
    root.rotation_euler.z = rot_z
    root.location += Vector(loc)
    bpy.context.view_layer.update()
    return root


def podium(loc=(0, 0, 0), rot_z=0.0, height=1.15):
    objs = _import('usd', A + 'props/podium/Podium.usdz')
    mn, mx = bounds(objs)
    return place(objs, height / (mx.z - mn.z), loc=loc, rot_z=rot_z), objs


def rocket(loc=(0, 0, 0), height=28.0, keep_side=1):
    """The file holds two toy rockets merged per material; keep one (the porthole one, +y side)."""
    import bmesh
    objs = _import('usd', A + 'props/rocket_toy/Rocket_Toy.usdz')
    bpy.context.view_layer.update()
    for o in objs:
        if o.type != 'MESH':
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        mw = o.matrix_world
        bad = [v for v in bm.verts if (mw @ v.co).y * keep_side < 0]
        bmesh.ops.delete(bm, geom=bad, context='VERTS')
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()
    mn, mx = bounds(objs)
    return place(objs, height / (mx.z - mn.z), loc=loc), objs


def restaurant(height=3.0):
    objs = _import('usd', A + 'buildings/restaurant_interior/Low_Poly_Restaurant_Interior_Scene.usdz')
    # the file wraps the diorama in a 24-poly backdrop box: drop it
    for o in list(objs):
        if o.type == 'MESH' and len(o.data.polygons) < 30 and o.name.startswith('Object_2'):
            objs.remove(o)
            bpy.data.objects.remove(o)
    mn, mx = bounds(objs)
    return place(objs, height / (mx.z - mn.z)), objs


def salon():
    objs = _import('obj', A + 'buildings/beauty_salon/source/salon_inner/Salon_OLD_EDIT.obj')
    m = salon_mat()
    for o in objs:
        if o.type == 'MESH':
            o.data.materials.clear()
            o.data.materials.append(m)
    return place(objs, 0.01), objs


def salon_blank_tex():
    """No text, no real faces/brands: flatten newspapers, magazine covers, label boxes, tins and the
    framed portraits in the salon atlas into plain colour blocks."""
    from PIL import Image, ImageFilter
    out = os.path.join(TEXCACHE, 'salon_blank.jpg')
    if os.path.exists(out):
        return out
    im = Image.open(A + 'buildings/beauty_salon/textures/sa_salon_base.jpg').convert('RGB')
    k = im.width / 768.0
    for x0, y0, x1, y1 in [(0, 0, 205, 268), (205, 0, 458, 332), (458, 0, 768, 122), (498, 145, 585, 470),
                           (10, 520, 240, 730), (480, 690, 560, 745), (620, 120, 715, 300)]:
        box = tuple(int(v * k) for v in (x0, y0, x1, y1))
        reg = im.crop(box)
        w, h = reg.size
        reg = reg.filter(ImageFilter.GaussianBlur(40)).resize((max(1, w // 120), max(1, h // 120)), Image.BILINEAR)
        im.paste(reg.resize((w, h), Image.NEAREST), box[:2])
    im.save(out, quality=92)
    return out


def salon_mat():
    m = bpy.data.materials.new('SalonPBR')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(salon_blank_tex(), check_existing=True)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    r = nt.nodes.new('ShaderNodeTexImage')
    r.image = bpy.data.images.load(A + 'buildings/beauty_salon/textures/sa_salon_rough.png', check_existing=True)
    r.image.colorspace_settings.name = 'Non-Color'
    nt.links.new(r.outputs['Color'], b.inputs['Roughness'])
    return m


def gym(height_rack=2.3):
    objs = _import('blend', A + 'props/gym_equipment/source/equipment.blend')
    objs = [o for o in objs if o.type in ('MESH', 'EMPTY')]
    mn, mx = bounds(objs)
    return place(objs, height_rack / (mx.z - mn.z)), objs


def buildings_raw():
    objs = _import('usd', A + 'buildings/elbolillo_buildings/Buildings.usdz')
    return place(objs, 0.05, center=False), objs


def low_road():
    objs = _import('usd', A + 'buildings/low_road/Low_road.usdz')
    return objs


def street(length=110.0, road_half=5.0, walk=2.5, seed=2):
    """Street lined with the Buildings set on BOTH sides (shopfronts facing the road), road along X.
    Returns (objs, info). Copies share mesh data; each row alternates the 11 building types."""
    _, objs = buildings_raw()
    groups = {}
    for o in objs:
        if o.type == 'MESH':
            groups.setdefault(o.parent.name, []).append(o)
    rnd = random.Random(seed)
    kinds = sorted(groups)
    out = []
    for side in (1, -1):
        x = -length / 2
        k = 0 if side > 0 else 5
        while x < length / 2:
            g = groups[kinds[k % len(kinds)]]
            k += 1
            mn, mx = bounds(g)
            w = mx.x - mn.x
            par = bpy.data.objects.new('Bld', None)
            bpy.context.scene.collection.objects.link(par)
            for o in g:
                c = o.copy()
                bpy.context.scene.collection.objects.link(c)
                c.parent = par
                c.matrix_parent_inverse.identity()
                c.matrix_basis = o.matrix_world.copy()
                c.matrix_basis.translation -= Vector(((mn.x + mx.x) / 2, mn.y, 0))
                out.append(c)
            # shopfront (min y) faces the road
            if side > 0:
                par.location = (x + w / 2, road_half + walk, 0)
            else:
                par.location = (x + w / 2, -(road_half + walk), 0)
                par.rotation_euler.z = math.pi
            x += w + rnd.uniform(0.3, 1.5)
    blank_shop_signs(objs)
    # hide the original layout
    for o in objs:
        o.hide_render = True
        o.hide_viewport = True
    # road + raised sidewalks + curbs, tiled from the low_road model's own surface tiles
    road = ground_strip(length, road_half, walk)
    return out, road


def ground_strip(length, road_half, walk):
    tiles = {o.data.materials[0].name: o for o in low_road() if o.type == 'MESH'}
    keep = []

    def strip(mat_name, width, y0, z, along=6.0):
        src = tiles[mat_name]
        o = src.copy()
        o.data = src.data.copy()
        bpy.context.scene.collection.objects.link(o)
        o.parent = None
        # tile mesh: lanes run along its local Y; scale so its local X width = `width`, lay it along world X
        xs = [v.co.x for v in o.data.vertices]
        ys = [v.co.y for v in o.data.vertices]
        tw, tl = max(xs) - min(xs), max(ys) - min(ys)
        s = width / tw
        o.matrix_world = Matrix.Identity(4)
        o.rotation_euler = (0, 0, math.pi / 2)
        o.scale = (s, s, s)
        bpy.context.view_layer.update()
        n = int(length / (tl * s)) + 2
        ar = o.modifiers.new('arr', 'ARRAY')
        ar.count = n
        ar.relative_offset_displace = (0, 1, 0)
        bpy.context.view_layer.update()
        mn, mx = bounds([o])
        o.location.x -= (mn.x + mx.x) / 2
        o.location.y += y0 - (mn.y + mx.y) / 2
        o.location.z += z - mx.z
        keep.append(o)
        return o

    strip('Material_002', 2 * road_half, 0.0, 0.0)
    for sd in (1, -1):
        strip('Material_004', walk, sd * (road_half + walk / 2), 0.15)
        # curb: bevelled concrete bar along the sidewalk edge
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, sd * (road_half + 0.06), 0.075))
        c = bpy.context.object
        c.scale = (length + 20, 0.12, 0.15)
        bv = c.modifiers.new('b', 'BEVEL')
        bv.width = 0.02
        bv.segments = 2
        c.data.materials.append(mat('Curb', (0.55, 0.55, 0.53), rough=0.8))
        keep.append(c)
    for o in tiles.values():
        o.hide_render = True
        o.hide_viewport = True
    return keep


def blank_shop_signs(objs):
    """No real names/brands: shop textures get their sign band (bottom of the flipped photo) blurred into
    plain colour boards and the windows pixelated so no poster text is readable."""
    from PIL import Image, ImageFilter
    import tempfile
    done = {}
    for o in objs:
        if o.type != 'MESH' or 'Shops' not in o.name:
            continue
        for m in o.data.materials:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image:
                    key = n.image.name
                    if key not in done:
                        tmp = os.path.join(TEXCACHE, 'src_' + key.replace('.', '_') + '.png')
                        n.image.filepath_raw = tmp
                        n.image.file_format = 'PNG'
                        n.image.save()
                        im = Image.open(tmp).convert('RGB')
                        W, H = im.size
                        cut = int(H * 0.56)
                        top = im.crop((0, 0, W, cut)).resize((W // 6, cut // 6), Image.BILINEAR).resize((W, cut), Image.NEAREST)
                        band = im.crop((0, cut, W, H)).filter(ImageFilter.GaussianBlur(14))
                        band = band.resize((max(1, W // 32), max(1, (H - cut) // 32)), Image.BILINEAR).resize((W, H - cut), Image.NEAREST)
                        im.paste(top, (0, 0))
                        im.paste(band, (0, cut))
                        dst = os.path.join(TEXCACHE, 'blank_' + key.replace('.', '_') + '.png')
                        im.save(dst)
                        done[key] = bpy.data.images.load(dst)
                    n.image = done[key]
