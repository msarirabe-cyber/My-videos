"""Big-box store set: Poly Haven CC0 shelves stocked with product boxes, tiled floor,
metal-deck ceiling with long light panels, front wall with glass exit doors.
Layout (metres): store x -20..20, y -14..16; doors centred at x=0 on the front wall y=-14.
Aisles run along Y between gondola rows at x = +-2.6, +-7.8, +-13, +-18.2 (rows from y=-3 to y=15).
Front zone y=-14..-3 is open floor (entrance, checkouts at x>8)."""
import bpy, math, random
from mathutils import Vector

import os
PH = os.path.expanduser('~/work/ph/')
ROW_X = [-18.2, -13.0, -7.8, -2.6, 2.6, 7.8, 13.0, 18.2]
ROW_Y0, ROW_Y1 = -3.0, 15.0
LEVELS = [0.13, 0.64, 1.15, 1.65]
UNIT_W = 1.18          # along the aisle (y)
UNIT_D = 0.60          # one side deep (x)


def tex_mat(name, base, scale=1.0, tint=None, rough_mult=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(suffix, non_color=False):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(PH + base + suffix)
        t.projection = 'BOX'; t.projection_blend = 0.2
        if non_color: t.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    d = img('_diff.jpg')
    if tint:
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0
        nt.links.new(d.outputs['Color'], mix.inputs['A']); mix.inputs['B'].default_value = (*tint, 1)
        nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    else:
        nt.links.new(d.outputs['Color'], b.inputs['Base Color'])
    r = img('_rough.jpg', True)
    mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'MULTIPLY'; mr.inputs[1].default_value = rough_mult
    nt.links.new(r.outputs['Color'], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
    n = img('_nor_gl.jpg', True); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6
    nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def mat(name, col, rough=0.5, metal=0.0, emit=None, ems=0.0, alpha=1.0, trans=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = ems
    if trans:
        b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = 1.45
    return m


def bevel_box(name, size, loc=(0, 0, 0), m=None, bev=0.004, coll=None, segs=2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bev:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bev; md.segments = segs; md.limit_method = 'ANGLE'
    if m: o.data.materials.append(m)
    bpy.ops.object.shade_smooth_by_angle() if hasattr(bpy.ops.object, 'shade_smooth_by_angle') else None
    if coll:
        for c in o.users_collection: c.objects.unlink(o)
        coll.objects.link(o)
    return o


def new_coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


PALETTE = [(0.75, 0.12, 0.1), (0.1, 0.3, 0.7), (0.95, 0.75, 0.1), (0.15, 0.55, 0.2), (0.9, 0.45, 0.1),
           (0.85, 0.85, 0.82), (0.5, 0.15, 0.55), (0.1, 0.6, 0.7), (0.9, 0.3, 0.45), (0.2, 0.2, 0.25)]


def product_mats():
    out = []
    for i, c in enumerate(PALETTE):
        out.append(mat(f'prod_{i}', c, rough=0.45))
    return out


def stocked_unit(name, seed, shelf_src, pmats, hidden):
    """one shelf unit (1.18 x 0.6) stocked with product boxes/bottles, as a collection"""
    rnd = random.Random(seed)
    c = bpy.data.collections.new(name); hidden.children.link(c)
    s = shelf_src.copy(); s.data = shelf_src.data; c.objects.link(s)
    s.location = (0, 0, 0); s.rotation_euler = (0, 0, math.radians(90)); s.scale = (2.0, 1.2, 1.0)
    # shelf: rotated 90 -> model x (0.59*2) runs along world y, model y (0.5*1.2) along world x
    for z in LEVELS:
        y = -UNIT_W / 2 + 0.03
        kind = rnd.random()
        col = pmats[rnd.randrange(len(pmats))]
        while y < UNIT_W / 2 - 0.08:
            if kind < 0.6:
                w = rnd.choice([0.12, 0.16, 0.2, 0.24]); h = rnd.choice([0.18, 0.24, 0.3, 0.36]); d = rnd.choice([0.2, 0.28, 0.4])
                if y + w > UNIT_W / 2 - 0.02: break
                o = bevel_box(f'{name}_b', (d, w - 0.008, h), (UNIT_D / 2 - d / 2 - 0.03, y + w / 2, z + 0.012 + h / 2), col, bev=0.006, coll=c, segs=1)
            else:
                r = rnd.choice([0.035, 0.045, 0.055]); h = rnd.choice([0.2, 0.26, 0.32]); w = 2 * r + 0.01
                if y + w > UNIT_W / 2 - 0.02: break
                for k in range(3):
                    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=r, depth=h,
                        location=(UNIT_D / 2 - 0.05 - r - k * (2 * r + 0.01), y + w / 2, z + 0.012 + h / 2))
                    o = bpy.context.object; o.data.materials.append(col)
                    md = o.modifiers.new('bev', 'BEVEL'); md.width = 0.008; md.segments = 2
                    for cc in o.users_collection: cc.objects.unlink(o)
                    c.objects.link(o)
            y += w
            if rnd.random() < 0.25: col = pmats[rnd.randrange(len(pmats))]
    # the other face of the gondola (mirror side) shares the same shelf: add a back panel
    return c


def build(lite=False):
    scn = bpy.context.scene
    store = new_coll('Store')
    hidden = new_coll('StoreSrc');
    floor_m = tex_mat('floor', 'large_grey_tiles', scale=0.25, tint=(1.05, 1.05, 1.02), rough_mult=0.45)
    ceil_m = tex_mat('ceiling', 'box_profile_metal_sheet', scale=0.5, tint=(0.9, 0.9, 0.92))
    wall_m = tex_mat('wall', 'grey_plaster', scale=0.3, tint=(1.15, 1.15, 1.12))
    blue_m = mat('wall_blue', (0.05, 0.22, 0.55), 0.6)
    # floor / ceiling / walls
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 1, 0)); f = bpy.context.object; f.name = 'Floor'
    f.scale = (44, 34, 1); bpy.ops.object.transform_apply(scale=True); f.data.materials.append(floor_m)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 1, 7.5)); c = bpy.context.object; c.name = 'Ceiling'
    c.scale = (44, 34, 1); bpy.ops.object.transform_apply(scale=True); c.rotation_euler = (math.pi, 0, 0); c.data.materials.append(ceil_m)
    for nm, loc, sz, m in [('WallBack', (0, 17, 3.75), (44, 0.3, 7.5), wall_m), ('WallL', (-21, 1, 3.75), (0.3, 34, 7.5), wall_m),
                           ('WallR', (21, 1, 3.75), (0.3, 34, 7.5), wall_m),
                           ('BandBack', (0, 16.8, 5.2), (44, 0.1, 1.2), blue_m)]:
        bevel_box(nm, sz, loc, m, bev=0, coll=store)
    # front wall with a door opening x -3..3, z 0..3
    for nm, loc, sz in [('FrontL', (-12, -14, 3.75), (18, 0.3, 7.5)), ('FrontR', (12, -14, 3.75), (18, 0.3, 7.5)),
                        ('FrontTop', (0, -14, 5.25), (6, 0.3, 4.5))]:
        bevel_box(nm, sz, loc, wall_m, bev=0, coll=store)
    bevel_box('FrontBand', (44, 0.1, 1.0), (0, -13.8, 4.6), blue_m, bev=0, coll=store)
    # glass doors: aluminium frame + 4 glass panes
    alu = mat('alu', (0.75, 0.76, 0.78), 0.3, 1.0)
    glass = mat('glass', (0.9, 0.95, 0.97), 0.02, trans=1.0)
    for x in (-3.0, -1.5, 0.0, 1.5, 3.0):
        bevel_box('DoorPost', (0.08, 0.12, 3.0), (x, -14, 1.5), alu, bev=0.01, coll=store)
    bevel_box('DoorHead', (6.1, 0.14, 0.12), (0, -14, 3.0), alu, bev=0.01, coll=store)
    bevel_box('DoorSill', (6.1, 0.14, 0.03), (0, -14, 0.015), alu, bev=0.005, coll=store)
    for x in (-2.25, -0.75, 0.75, 2.25):
        bevel_box('DoorGlass', (1.4, 0.02, 2.9), (x, -14, 1.48), glass, bev=0, coll=store)
        bevel_box('DoorBar', (0.9, 0.04, 0.04), (x, -14.06, 1.05), alu, bev=0.01, coll=store)
    # outside: bright parking-lot ground plane
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -30, -0.01)); g = bpy.context.object; g.name = 'Outside'
    g.scale = (80, 30, 1); bpy.ops.object.transform_apply(scale=True)
    g.data.materials.append(tex_mat('asphaltish', 'large_grey_tiles', scale=0.1, tint=(0.55, 0.55, 0.55)))
    # light panels (emissive strips) + area lights
    lm = mat('panel', (1, 1, 1), 0.5, emit=(1, 0.98, 0.94), ems=12.0)
    for x in range(-18, 19, 4):
        for y in range(-12, 17, 6):
            bevel_box('LightPanel', (0.25, 4.0, 0.05), (x, y + 2, 7.2), lm, bev=0, coll=store)
    for x in range(-16, 17, 8):
        for y in (-10, 0, 10):
            bpy.ops.object.light_add(type='AREA', location=(x, y, 7.0)); L = bpy.context.object
            L.data.shape = 'RECTANGLE'; L.data.size = 2.0; L.data.size_y = 6.0; L.data.energy = 2500
            L.data.color = (1.0, 0.97, 0.92)
    # shelves
    bpy.ops.import_scene.gltf(filepath=PH + 'steel_frame_shelves_02/steel_frame_shelves_02.gltf')
    src = bpy.context.selected_objects[0]
    for cc in src.users_collection: cc.objects.unlink(src)
    hidden.objects.link(src)
    pmats = product_mats()
    units = [stocked_unit(f'unit{i}', 100 + i, src, pmats, hidden) for i in range(1 if lite else 5)]
    hidden.hide_render = True; bpy.context.view_layer.layer_collection.children['StoreSrc'].exclude = True
    rows = new_coll('Rows', store)
    n = int((ROW_Y1 - ROW_Y0) / UNIT_W)
    k = 0
    endm = mat('endcap', (0.08, 0.25, 0.6), 0.5)
    for rx in ROW_X:
        for side in (-1, 1):
            for j in range(n):
                y = ROW_Y0 + UNIT_W * (j + 0.5)
                e = bpy.data.objects.new('U', None); e.instance_type = 'COLLECTION'
                e.instance_collection = units[(k * 7 + j * 3) % len(units)]; k += 1
                e.location = (rx + side * UNIT_D / 2, y, 0)
                e.rotation_euler = (0, 0, 0 if side > 0 else math.pi)
                rows.objects.link(e)
        # back panel in the middle of the gondola + blue end caps
        bevel_box('GondolaBack', (0.03, n * UNIT_W, 2.0), (rx, ROW_Y0 + n * UNIT_W / 2, 1.05), wall_m, bev=0, coll=rows)
        for yy in (ROW_Y0 - 0.02, ROW_Y0 + n * UNIT_W + 0.02):
            bevel_box('EndCap', (1.25, 0.04, 2.2), (rx, yy, 1.1), endm, bev=0.01, coll=rows)
    # checkout counters (front right)
    cm = mat('counter', (0.85, 0.86, 0.88), 0.35)
    belt = mat('belt', (0.05, 0.05, 0.05), 0.7)
    for i, x in enumerate((9, 12, 15, 18)):
        bevel_box('Checkout', (0.8, 3.0, 0.9), (x, -8, 0.45), cm, bev=0.02, coll=store)
        bevel_box('Belt', (0.6, 2.0, 0.02), (x, -7.5, 0.91), belt, bev=0.005, coll=store)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=2.2, location=(x + 0.3, -9.2, 1.1)); p = bpy.context.object
        p.data.materials.append(alu)
        bevel_box('LaneLight', (0.22, 0.22, 0.22), (x + 0.3, -9.2, 2.3), mat(f'lane{i}', (0.1, 0.3, 0.8), 0.4, emit=(0.2, 0.4, 1), ems=2), bev=0.02, coll=store)
    # world: bright daylight outside
    w = bpy.data.worlds.new('day'); scn.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.85, 0.9, 1.0, 1); bg.inputs[1].default_value = 1.5
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(55), 0, math.radians(20))); s = bpy.context.object
    s.data.energy = 0.0; s.name = 'Sun'
    return store
