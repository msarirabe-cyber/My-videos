"""skyscraper_short sets: sky, skyscraper, street, distant towers.

    import sets; sets.reset(); sets.world(); B = sets.skyscraper(); sets.street(); sets.skyline()

Units: metres, Z up. The skyscraper is scaled so its roof edge is ~305 m (1,000 ft).
The hero face of the roof ledge faces -Y; LEDGE (x, y, z) is the top outer edge
of the roof cap on that face.
"""
import os, math
import numpy as np
import bpy
from mathutils import Vector, Matrix

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
SKY_OBJ = os.path.join(REPO, 'assets/buildings/skyscraper/Skyscraper.obj')
TEX = os.path.join(REPO, 'assets/buildings/skyscraper/textures')
PH = os.path.expanduser('~/work/ph')
NYC = os.path.join(REPO, 'assets/buildings/nyc_manhattan/scene.gltf')
# Manhattan model (truekit, CC BY 4.0): ~175 m per model unit (17 State St ~1.0 unit tall = 165-180 m; Battery Park to Smith Houses ~10.7 units = 1.9 km).
NYC_SCALE = 175.0
# the block replaced by his tower (model units): north of Battery Park, east of the old Custom House
SITE = (1.50, 1.79, -3.12, -2.72)
SITE_ORIGIN = (1.645, -2.943)       # model point that becomes world (0, 0)

ROOF_TARGET = 305.0      # m  (1,000 ft): top of the lower block's parapet band (local z 360.8, front y 4.16)
SCALE = ROOF_TARGET / 360.8
HANG_X_LOCAL = -21.75    # he hangs here: on the straight front (corner chamfer starts at x -22.7), clear of the entrance canopy (|x| < 19.8) so he falls to the sidewalk
# building local (import) coords -> world: centre the footprint on x=0, y=+cy
CY = 31.0
LEDGE = None              # filled by skyscraper()


def reset(engine='CYCLES'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = engine
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 16
    sc.cycles.use_denoising = True
    sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Base Contrast'
    sc.render.fps = 30
    return sc


def world(strength=1.0, rot=0.0):
    w = bpy.data.worlds.new('Sky'); bpy.context.scene.world = w
    w.use_nodes = True; nt = w.node_tree; N = nt.nodes; L = nt.links
    N.clear()
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value[2] = math.radians(rot)
    env = N.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(os.path.join(PH, 'sky.exr'))
    bg = N.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = strength
    out = N.new('ShaderNodeOutputWorld')
    L.new(tc.outputs['Generated'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], env.inputs['Vector'])
    L.new(env.outputs['Color'], bg.inputs['Color']); L.new(bg.outputs['Background'], out.inputs['Surface'])
    # sun matching the HDRI's sun direction roughly + warm key
    sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 4.0; sun.angle = math.radians(1.5)
    sun.color = (1.0, 0.95, 0.88)
    so = bpy.data.objects.new('Sun', sun); bpy.context.scene.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), 0, math.radians(-35))
    return w


def _img(path, colorspace='sRGB'):
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = colorspace
    return im


def textured(name, diff, nor=None, rough=None, scale=1.0, rough_val=0.8, tint=None, box=False, obj_space=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    L.new(tc.outputs['Object' if (box or obj_space) else 'UV'], mp.inputs['Vector'])

    def tex(path, cs):
        t = N.new('ShaderNodeTexImage'); t.image = _img(path, cs)
        if box:
            t.projection = 'BOX'; t.projection_blend = 0.2
        L.new(mp.outputs['Vector'], t.inputs['Vector'])
        return t
    d = tex(diff, 'sRGB')
    col = d.outputs['Color']
    if tint is not None:
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = 1.0
        L.new(col, mx.inputs['A']); mx.inputs['B'].default_value = (*tint, 1)
        col = mx.outputs['Result']
    L.new(col, b.inputs['Base Color'])
    if rough:
        r = tex(rough, 'Non-Color'); L.new(r.outputs['Color'], b.inputs['Roughness'])
    else:
        b.inputs['Roughness'].default_value = rough_val
    if nor:
        n = tex(nor, 'Non-Color'); nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.8
        L.new(n.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def glass_mat(name='WindowGlass'):
    """dark reflective curtain-wall glass with faint mullion grid"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.03, 0.06, 0.09, 1)
    b.inputs['Metallic'].default_value = 0.6
    b.inputs['Roughness'].default_value = 0.06
    b.inputs['Specular IOR Level'].default_value = 0.8
    # window grid: brick texture in object space = mullions
    tc = N.new('ShaderNodeTexCoord')
    br = N.new('ShaderNodeTexBrick')
    br.offset = 0.0; br.squash = 1.0
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Mortar Size'].default_value = 0.035
    br.inputs['Brick Width'].default_value = 1.8
    br.inputs['Row Height'].default_value = 3.6
    br.inputs['Color1'].default_value = (0.04, 0.07, 0.10, 1)
    br.inputs['Color2'].default_value = (0.03, 0.055, 0.085, 1)
    br.inputs['Mortar'].default_value = (0.30, 0.31, 0.32, 1)
    mp = N.new('ShaderNodeMapping')
    # project the facade: use x+y as horizontal, z vertical
    sep = N.new('ShaderNodeSeparateXYZ'); comb = N.new('ShaderNodeCombineXYZ'); add = N.new('ShaderNodeMath')
    L.new(tc.outputs['Object'], sep.inputs['Vector'])
    L.new(sep.outputs['X'], add.inputs[0]); L.new(sep.outputs['Y'], add.inputs[1])
    L.new(add.outputs['Value'], comb.inputs['X']); L.new(sep.outputs['Z'], comb.inputs['Y'])
    L.new(comb.outputs['Vector'], br.inputs['Vector'])
    L.new(br.outputs['Color'], b.inputs['Base Color'])
    mr = N.new('ShaderNodeMapRange')  # mullions: rough, non-metal
    L.new(br.outputs['Fac'], mr.inputs['Value'])
    mr.inputs['To Min'].default_value = 0.6; mr.inputs['To Max'].default_value = 0.0
    L.new(mr.outputs['Result'], b.inputs['Metallic'])
    return m


def skyscraper(name='Skyscraper', loc=(0, 0, 0), scale=1.0, rot_z=0.0):
    """import the owner's skyscraper. Returns the parent empty."""
    global LEDGE
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=SKY_OBJ)
    objs = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    mats = {}
    if 'SkyWalls' not in bpy.data.materials:
        # concrete facade; Wall textures are 4k photos of rough concrete
        mats['Walls'] = textured('SkyWalls', os.path.join(TEX, 'Wall1.jpeg'), scale=0.25, rough_val=0.85, box=True)
        mats['Walls2'] = textured('SkyWalls2', os.path.join(TEX, 'Wall2.jpeg'), scale=0.25, rough_val=0.8, box=True)
        mats['Windows'] = glass_mat()
        mats['Sidewalk'] = textured('SkySidewalk', os.path.join(TEX, 'Sidewalk.jpeg'), scale=0.33, rough_val=0.9, box=True)
    else:
        mats = {'Walls': bpy.data.materials['SkyWalls'], 'Walls2': bpy.data.materials['SkyWalls2'],
                'Windows': bpy.data.materials['WindowGlass'], 'Sidewalk': bpy.data.materials['SkySidewalk']}
    for o in objs:
        if o.type != 'MESH':
            continue
        for i, m in enumerate(o.data.materials):
            key = m.name.split('.')[0] if m else 'Walls'
            o.data.materials[i] = mats.get(key, mats['Walls'])
        if any(m and m.name == 'SkySidewalk' for m in o.data.materials):
            o.hide_render = True; o.hide_viewport = True
        for p in o.data.polygons:
            p.use_smooth = False
        o.parent = root
        o.location = (o.location[0], o.location[1] - CY, o.location[2])
        o.name = name + '_' + o.name
    for o in [o for o in objs if o.type != 'MESH']:
        bpy.data.objects.remove(o, do_unlink=True)
    s = SCALE * scale
    root.scale = (s, s, s)
    root.rotation_euler[2] = rot_z
    root.location = loc
    bpy.context.view_layer.update()
    if name == 'Skyscraper':
        # parapet band (Cube.001): front edge at local y 4.16, top z 360.81 (top is ~0.45 m deep in world metres);
        # the floor bands below sit 0.26 m further back, the floating crown slab is 2.5 m above, 0.95 m back
        LEDGE = Vector((HANG_X_LOCAL * s, (4.16 - CY) * s, 360.81 * s)) + Vector(loc)
    return root


def city():
    """import the Manhattan model, scale to metres, cut out the site block, put the street level at z=0.
    Returns (root, ground_z_model)."""
    import bmesh
    from mathutils.bvhtree import BVHTree
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=NYC)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    x0, x1, y0, y1 = SITE
    # street level: ray-cast down at points on the streets around the block
    probes = [(xx, y0 - 0.03) for xx in np.linspace(x0, x1, 7)] + [(x0 - 0.025, yy) for yy in np.linspace(y0, y1, 5)] + \
             [(x1 + 0.025, yy) for yy in np.linspace(y0, y1, 5)]
    hits = []
    for o in meshes:
        mw = o.matrix_world; inv = mw.inverted()
        me = o.data
        # delete faces whose centre lies in the site block (the building being replaced)
        bm = bmesh.new(); bm.from_mesh(me)
        bm.transform(mw)
        kill = [f for f in bm.faces if x0 < f.calc_center_median().x < x1 and y0 < f.calc_center_median().y < y1]
        bmesh.ops.delete(bm, geom=kill, context='FACES')
        tree = BVHTree.FromBMesh(bm)
        for (px, py) in probes:
            h = tree.ray_cast(Vector((px, py, 5.0)), Vector((0, 0, -1)))
            if h[0] is not None:
                hits.append(h[0].z)
        bm.transform(inv); bm.to_mesh(me); bm.free()
    gz = float(np.median(hits)) if hits else -1.2
    print('city street z (model):', gz, 'from', len(hits), 'hits', np.round(np.sort(hits), 3))
    root = bpy.data.objects.new('Manhattan', None); bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    root.scale = (NYC_SCALE,) * 3
    root.location = (-SITE_ORIGIN[0] * NYC_SCALE, -SITE_ORIGIN[1] * NYC_SCALE, -gz * NYC_SCALE)
    for o in meshes:
        for m in o.data.materials:
            if m and m.use_nodes:
                b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
                if b:
                    b[0].inputs['Roughness'].default_value = 0.85
                    b[0].inputs['Specular IOR Level'].default_value = 0.3
    # harbour water around the island
    wm = bpy.data.materials.new('Harbor'); wm.use_nodes = True
    wb = wm.node_tree.nodes['Principled BSDF']
    wb.inputs['Base Color'].default_value = (0.02, 0.05, 0.07, 1); wb.inputs['Roughness'].default_value = 0.12
    n = wm.node_tree.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 0.05
    bp = wm.node_tree.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15
    wm.node_tree.links.new(n.outputs['Fac'], bp.inputs['Height']); wm.node_tree.links.new(bp.outputs['Normal'], wb.inputs['Normal'])
    plane('Harbor', 30000, 30000, (0, 0, -6.0), wm)
    bpy.context.view_layer.update()
    return root, gz


def site_patch():
    """sidewalk + plaza where the old block was (his tower stands on it), at street level z=0"""
    x0, x1, y0, y1 = SITE
    s = NYC_SCALE
    wx0, wx1 = (x0 - SITE_ORIGIN[0]) * s, (x1 - SITE_ORIGIN[0]) * s
    wy0, wy1 = (y0 - SITE_ORIGIN[1]) * s, (y1 - SITE_ORIGIN[1]) * s
    side = bpy.data.materials.get('SkySidewalk') or textured('SkySidewalk', os.path.join(TEX, 'Sidewalk.jpeg'), scale=0.33, box=True)
    bpy.ops.mesh.primitive_cube_add(size=1, location=((wx0 + wx1) / 2, (wy0 + wy1) / 2, -0.12))
    o = bpy.context.object; o.name = 'SitePlaza'; o.scale = (wx1 - wx0 + 1.0, wy1 - wy0 + 1.0, 0.24)
    bpy.ops.object.transform_apply(scale=True)
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.05; bv.segments = 2
    o.data.materials.append(side)
    return (wx0, wx1, wy0, wy1)


def plane(name, size_x, size_y, loc, mat):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = (size_x, size_y, 1)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    return o


def street():
    """road along X in front of the tower (-Y side), sidewalks, curbs"""
    asph = textured('Asphalt', os.path.join(PH, 'asphalt_02_diff.jpg'), os.path.join(PH, 'asphalt_02_nor_gl.jpg'),
                    os.path.join(PH, 'asphalt_02_rough.jpg'), scale=0.25, box=True)
    conc = textured('Concrete', os.path.join(PH, 'concrete_floor_02_diff.jpg'), os.path.join(PH, 'concrete_floor_02_nor_gl.jpg'),
                    os.path.join(PH, 'concrete_floor_02_rough.jpg'), scale=0.2, box=True)
    side = bpy.data.materials.get('SkySidewalk') or textured('SkySidewalk', os.path.join(TEX, 'Sidewalk.jpeg'), scale=0.33, box=True)
    # ground plaza under/around the tower (sidewalk tiles)
    plane('Plaza', 400, 220, (0, 60, 0.0), side)
    # road strip in front: y from -30 to -16 (lowered 15 cm), sidewalk y -16 .. tower front
    road = plane('Road', 1200, 16, (0, -24.0, -0.15), asph)
    plane('FarSidewalk', 1200, 10, (0, -37.0, 0.0), side)
    plane('FarGround', 1200, 900, (0, -490.0, -0.05), conc)
    plane('SideGround', 1200, 900, (0, 590.0, -0.05), conc)
    # curbs (bevelled)
    for y in (-16.0, -32.0):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, y, -0.075))
        c = bpy.context.object; c.name = 'Curb'; c.scale = (1200, 0.3, 0.15)
        bpy.ops.object.transform_apply(scale=True)
        bv = c.modifiers.new('bev', 'BEVEL'); bv.width = 0.03; bv.segments = 2
        c.data.materials.append(conc)
    # lane markings (paint)
    paint = bpy.data.materials.new('Paint'); paint.use_nodes = True
    pb = paint.node_tree.nodes['Principled BSDF']; pb.inputs['Base Color'].default_value = (0.8, 0.8, 0.75, 1)
    pb.inputs['Roughness'].default_value = 0.6
    for x in np.arange(-300, 300, 9.0):
        plane('Dash', 4.0, 0.15, (x, -24.0, -0.145), paint)
    return road


def skyline():
    """distant copies of the tower (shorter/taller, rotated) so the height reads"""
    rng = np.random.default_rng(3)
    spots = []
    for i in range(26):
        ang = rng.uniform(0, 2 * np.pi); d = rng.uniform(130, 520)
        x, y = d * np.cos(ang), d * np.sin(ang)
        if abs(y + 24) < 30 and abs(x) < 200:      # keep the road in front clear
            continue
        if any((x - a) ** 2 + (y - b) ** 2 < 70 ** 2 for a, b in spots):
            continue
        spots.append((x, y))
        sc = rng.uniform(0.25, 0.75)
        skyscraper(f'Tower{i}', loc=(x, y, 0), scale=sc, rot_z=rng.uniform(0, np.pi))
    return spots


def camera(name='Cam', loc=(0, -10, 2), look=(0, 0, 1), lens=35):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.02; cd.clip_end = 5000
    co = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(co)
    co.location = loc
    look_at(co, look)
    bpy.context.scene.camera = co
    return co


def look_at(obj, target, roll=0.0):
    d = Vector(target) - obj.location
    q = d.to_track_quat('-Z', 'Y')
    obj.rotation_euler = (q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')).to_euler()


def render(path, w=540, h=960, samples=16):
    sc = bpy.context.scene
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
