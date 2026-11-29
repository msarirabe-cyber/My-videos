"""turkey_short set: suburban house with an OPEN garage, driveway, lawn, garage interior.

    import set as S; info = S.build()      # inside a fresh bpy scene

World layout (metres): garage door bottom-centre at the origin, the garage front
wall on the plane y=0, the garage interior toward +y (x -2.6..2.7, y 0..3.85),
the street toward -y. The main house front sits ~1.8 m behind the garage front,
to the left (-x); the front lawn is left of the driveway.

House = assets/buildings/suburban_shabby_house (CC BY, Simlion). Its garage is a
hollow shell: the door faces are moved up under the ceiling (an open roll-up
door) and the inside is lined (drywall/plywood) + Poly Haven CC0 props.
"""
import os, math
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PH = os.path.expanduser('~/work/ph')
HOUSE = os.path.join(REPO, 'assets/buildings/suburban_shabby_house/Suburban_shabby_house.usdz')
S = 0.033                                   # imported units -> metres (door 3.0 x 2.1 m)
DOOR_C = np.array([35.85, -126.5, -0.2])    # door bottom centre in imported units
DOOR = dict(x0=-1.51, x1=1.51, z1=2.11)    # door opening (metres)
INSIDE = dict(x0=-2.60, x1=2.72, y0=0.06, y1=3.84, ceil=2.70)
FRYER_AT = (0.35, 1.35)                     # where the fryer stands (garage floor)


# ------------------------------------------------------------------ materials
def tex_mat(name, base, scale=1.0, tint=None, bump=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale,) * 3
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(suffix, color):
        p = os.path.join(PH, f'{base}_{suffix}.jpg')
        if not os.path.exists(p):
            return None
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True)
        t.projection = 'BOX'; t.projection_blend = 0.3
        if not color:
            t.image.colorspace_settings.name = 'Non-Color'
        L.new(mp.outputs['Vector'], t.inputs['Vector'])
        return t
    d = img('diff', True)
    if d:
        if tint:
            mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1.0; mix.inputs['B'].default_value = (*tint, 1)
            L.new(d.outputs['Color'], mix.inputs['A']); L.new(mix.outputs['Result'], b.inputs['Base Color'])
        else:
            L.new(d.outputs['Color'], b.inputs['Base Color'])
    r = img('rough', False)
    if r: L.new(r.outputs['Color'], b.inputs['Roughness'])
    n = img('nor_gl', False)
    if n:
        nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = bump
        L.new(n.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def slab(name, x0, x1, y0, y1, z0, z1, mat, bevel=0.01):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.object; o.name = name; o.scale = (x1 - x0, y1 - y0, z1 - z0)
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new('bev', 'BEVEL'); bv.width = bevel; bv.segments = 2
    o.data.materials.append(mat)
    return o


# ------------------------------------------------------------------ house
def import_house():
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=HOUSE)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('House', None); bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            mw = o.matrix_world.copy(); o.parent = root; o.matrix_world = mw
    root.scale = (S,) * 3
    root.location = Vector(-S * DOOR_C)
    bpy.context.view_layer.update()
    return root, [o for o in new if o.type == 'MESH']


def open_door(meshes):
    """move the garage door faces (panel + window frames/glass) up under the ceiling: an open roll-up door"""
    door_bm = bmesh.new(); uv_dst = door_bm.loops.layers.uv.new('UVMap')
    mats = []
    for o in meshes:
        mw = o.matrix_world; me = o.data
        co = np.array([mw @ v.co for v in me.vertices])
        sel = []
        for p in me.polygons:
            c = co[list(p.vertices)]
            if (np.abs(c[:, 1]) < 0.06).all() and (c[:, 0] > DOOR['x0'] - 0.02).all() and \
               (c[:, 0] < DOOR['x1'] + 0.02).all() and (c[:, 2] < DOOR['z1'] + 0.02).all():
                sel.append(p.index)
        if not sel:
            continue
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        uv_src = bm.loops.layers.uv.active
        vmap = {}
        for i in sel:
            f = bm.faces[i]; vs = []
            for v in f.verts:
                if v.index not in vmap:
                    vmap[v.index] = door_bm.verts.new(mw @ v.co)
                vs.append(vmap[v.index])
            try:
                nf = door_bm.faces.new(vs)
            except ValueError:
                continue
            mname = me.materials[f.material_index].name
            if mname not in mats:
                mats.append(mname)
            nf.material_index = mats.index(mname)
            if uv_src is not None:
                for l2, l1 in zip(nf.loops, f.loops):
                    l2[uv_dst].uv = l1[uv_src].uv
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in sel], context='FACES')
        bm.to_mesh(me); bm.free()
    dme = bpy.data.meshes.new('GarageDoor'); door_bm.to_mesh(dme); door_bm.free()
    for m in mats:
        dme.materials.append(bpy.data.materials[m])
    door = bpy.data.objects.new('GarageDoorOpen', dme); bpy.context.scene.collection.objects.link(door)
    # rotate about the top edge so it lies flat just under the ceiling, rolled in
    piv = Vector((0, 0.05, DOOR['z1'] + 0.12))
    door.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Translation(-piv) @ \
        Matrix.Translation((0, 0, 0.12))
    sol = door.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.04
    return door


def garage_interior():
    I = INSIDE
    wall = tex_mat('Drywall', 'painted_plaster_wall', 0.6, tint=(0.92, 0.90, 0.86))
    ply = tex_mat('Plywood', 'plywood', 0.7)
    conc = tex_mat('GarageFloor', 'concrete_floor_worn_001', 0.5, tint=(0.85, 0.85, 0.85))
    objs = [slab('GarageFloor', I['x0'], I['x1'], -0.02, I['y1'], -0.04, 0.012, conc, 0.004),
            slab('WallL', I['x0'] - 0.02, I['x0'], I['y0'], I['y1'], 0.0, I['ceil'], wall, 0),
            slab('WallR', I['x1'], I['x1'] + 0.02, I['y0'], I['y1'], 0.0, I['ceil'], wall, 0),
            slab('WallBack', I['x0'], I['x1'], I['y1'] - 0.02, I['y1'], 0.0, I['ceil'], ply, 0),
            slab('Ceiling', I['x0'], I['x1'], I['y0'], I['y1'], I['ceil'], I['ceil'] + 0.02, wall, 0),
            # front wall inside face around the door opening
            slab('FrontL', I['x0'], DOOR['x0'], 0.0, I['y0'], 0.0, I['ceil'], wall, 0),
            slab('FrontR', DOOR['x1'], I['x1'], 0.0, I['y0'], 0.0, I['ceil'], wall, 0),
            slab('Header', DOOR['x0'], DOOR['x1'], 0.0, I['y0'], DOOR['z1'], I['ceil'], wall, 0)]
    # ceiling light fixture (warm bulb) - interior fill
    lt = bpy.data.lights.new('GarageBulb', 'AREA'); lt.energy = 120; lt.size = 0.5
    lt.color = (1.0, 0.86, 0.68)
    lo = bpy.data.objects.new('GarageBulb', lt); bpy.context.scene.collection.objects.link(lo)
    lo.location = (0.0, 2.0, I['ceil'] - 0.05)
    return objs


def import_gltf(name, loc, rot_z=0.0, scale=1.0):
    p = os.path.join(PH, name, name + '.gltf')
    if not os.path.exists(p):
        print('missing', p); return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    root.rotation_euler.z = math.radians(rot_z); root.scale = (scale,) * 3
    bpy.context.view_layer.update()
    ms = [o for o in new if o.type == 'MESH']
    zmin = min((o.matrix_world @ Vector(c)).z for o in ms for c in o.bound_box)
    root.location = (loc[0], loc[1], loc[2] - zmin)
    bpy.context.view_layer.update()
    return ms


def garage_props():
    I = INSIDE
    props = {}
    props['shelf'] = import_gltf('Shelf_01', (I['x0'] + 0.25, 2.3, 0.012), 90)
    props['shelf2'] = import_gltf('Shelf_01', (I['x0'] + 0.25, 1.0, 0.012), 90)
    props['bench'] = import_gltf('WoodenTable_03', (-0.6, I['y1'] - 0.45, 0.012), 0)
    props['chest'] = import_gltf('metal_tool_chest', (I['x1'] - 0.45, I['y1'] - 0.45, 0.012), 180)
    props['ladder'] = import_gltf('ladder_sectioned_01', (I['x1'] - 0.2, 1.6, 0.012), 90)
    props['bin'] = import_gltf('metal_trash_can', (I['x1'] - 0.35, 0.55, 0.012), 0)
    props['box1'] = import_gltf('cardboard_box_01', (0.9, I['y1'] - 0.35, 0.012), 10)
    props['box2'] = import_gltf('cardboard_box_01', (1.35, I['y1'] - 0.4, 0.012), -6)
    props['jerry'] = import_gltf('metal_jerrycan_green', (-1.9, I['y1'] - 0.3, 0.012), 30)
    props['barrel'] = import_gltf('Barrel_02', (I['x1'] - 0.45, 2.6, 0.012), 0)
    return props


def outside():
    lawn = tex_mat('Lawn', 'aerial_grass_rock', 0.18, tint=(0.55, 0.95, 0.45))
    conc = tex_mat('Driveway', 'concrete_floor_worn_001', 0.3)
    road = tex_mat('Road', 'asphalt_02', 0.25)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -15, -0.005)); g = bpy.context.object
    g.name = 'Lawn'; g.scale = (80, 60, 1); bpy.ops.object.transform_apply(scale=True); g.data.materials.append(lawn)
    drive = slab('Driveway', -1.75, 1.75, -11.5, 0.02, -0.04, 0.012, conc, 0.006)
    street = slab('Street', -40, 40, -19, -12.5, -0.06, 0.0, road, 0)
    trees = import_gltf('island_tree_01', (-9.5, -9.0, 0), 40, 1.0) + import_gltf('island_tree_01', (8.5, -6.0, 0), 200, 0.9)
    shrubs = import_gltf('shrub_01', (-3.2, -2.4, 0), 0) + import_gltf('shrub_02', (3.4, -0.8, 0), 80) + \
        import_gltf('shrub_01', (-6.4, -2.6, 0), 120)
    return [g, drive, street] + trees + shrubs


def sky_sun(sun_strength=4.0):
    scn = bpy.context.scene
    w = bpy.data.worlds.new('Sky'); scn.world = w; w.use_nodes = True
    nt = w.node_tree
    p = os.path.join(PH, 'sky.exr')
    if os.path.exists(p):
        env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(p, check_existing=True)
        mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
        mp.inputs['Rotation'].default_value[2] = math.radians(140)
        nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
        nt.links.new(env.outputs['Color'], nt.nodes['Background'].inputs['Color'])
    nt.nodes['Background'].inputs['Strength'].default_value = 0.9
    sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = sun_strength; sun.angle = math.radians(1.2)
    sun.color = (1.0, 0.93, 0.82)
    so = bpy.data.objects.new('Sun', sun); scn.collection.objects.link(so)
    so.rotation_euler = (math.radians(52), 0, math.radians(-38))
    return so


def look():
    scn = bpy.context.scene
    scn.view_settings.view_transform = 'AgX'
    try:
        scn.view_settings.look = 'AgX - Punchy'
    except TypeError:
        scn.view_settings.look = 'Punchy'
    scn.render.use_motion_blur = False


def build():
    root, hm = import_house()
    door = open_door(hm)
    inside = garage_interior()
    props = garage_props()
    out = outside()
    sun = sky_sun()
    look()
    return dict(house=root, house_meshes=hm, door=door, inside=inside, props=props, outside=out, sun=sun,
                fryer_at=FRYER_AT, inside_box=INSIDE, door_box=DOOR)


if __name__ == '__main__':
    import sys
    bpy.ops.wm.read_factory_settings(use_empty=True)
    info = build()
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'; scn.cycles.samples = 32; scn.cycles.use_denoising = True
    scn.render.resolution_x, scn.render.resolution_y = 540, 960
    cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd); scn.collection.objects.link(cam); scn.camera = cam
    out = os.path.join(REPO, 'turkey_short', 'stills'); os.makedirs(out, exist_ok=True)
    ONLY = sys.argv[-1]
    for name, loc, tgt, lens in [('set_front', (2.5, -12, 2.2), (-1.0, 0, 2.2), 24),
                                 ('set_garage_in', (0.4, -3.2, 1.6), (0.2, 1.5, 1.0), 20),
                                 ('set_lawn', (-1.0, -12.5, 1.6), (-4.0, -4, 1.0), 26)]:
        if ONLY.startswith('set_') and ONLY != name: continue
        cam.location = loc; cd.lens = lens
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        scn.render.filepath = os.path.join(out, name + '.png'); bpy.ops.render.render(write_still=True)
