"""City sets built from Manhattan.usdz: scaled to real size, procedural facades, sidewalks, water, optional snow."""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix
from lib import *
HERE = os.path.dirname(os.path.abspath(__file__))
A = "/home/user/My-videos/lemon_short/assets"
OFFSET = Vector((0, 20000, 0))     # where the city sits in the lemon world (far from the interior sets)
def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    return m, nt, out
def assign(o, m):
    o.data.materials.clear(); o.data.materials.append(m)

S = 120.0                      # metres per model unit
NY_C = (-8.5258, -3.5933)        # open junction among lower-Manhattan towers -> "Times Square"; giant apple at the origin
MN_C = (19.32, -13.74)           # Brooklyn low-rise street, ~28 model units (3.4 km) from NY_C -> "Minneapolis"
HM = np.load(os.path.join(HERE, 'hm.npy')); HM_R = 0.02; HM_X0, HM_Y0 = -18.0, -19.0


def model_to_world(x, y, c):
    return ((x - c[0]) * S, (y - c[1]) * S)


def world_to_model(X, Y, c):
    return (X / S + c[0], Y / S + c[1])


def _v(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items(): setattr(n, k, v)
    return n


def _math(nt, op, a=None, b=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
    for i, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: nt.links.new(x, n.inputs[i])
    return n.outputs[0]


def _vmath(nt, op, a=None, b=None):
    n = nt.nodes.new('ShaderNodeVectorMath'); n.operation = op
    for i, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (tuple, list)): n.inputs[i].default_value = x
        else: nt.links.new(x, n.inputs[i])
    return n


def _band(nt, x, lo, hi):
    """1 where lo < x < hi (x, lo, hi sockets or floats)."""
    a = _math(nt, 'GREATER_THAN', x, lo); b = _math(nt, 'LESS_THAN', x, hi)
    return _math(nt, 'MULTIPLY', a, b)


def facade_material(snow=False):
    m, nt, out = node_mat('facade_snow' if snow else 'facade')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    P = geo.outputs['Position']; N = geo.outputs['Normal']
    sepN = _v(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(N, sepN.inputs[0])
    sepP = _v(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(P, sepP.inputs[0])
    nz = _math(nt, 'ABSOLUTE', sepN.outputs[2])
    roof = _math(nt, 'GREATER_THAN', nz, 0.6)
    T = _vmath(nt, 'CROSS_PRODUCT', N, (0, 0, 1)); Tn = _vmath(nt, 'NORMALIZE', T.outputs[0])
    u = _vmath(nt, 'DOT_PRODUCT', P, Tn.outputs[0]).outputs['Value']
    v = sepP.outputs[2]
    # per-building random values from a coarse voronoi on xy (cell ~ a building)
    vor = _v(nt, 'ShaderNodeTexVoronoi'); vor.voronoi_dimensions = '2D'; vor.inputs['Scale'].default_value = 1 / 26.0
    vor.inputs['Randomness'].default_value = 1.0
    nt.links.new(P, vor.inputs['Vector'])
    sepR = _v(nt, 'ShaderNodeSeparateColor'); nt.links.new(vor.outputs['Color'], sepR.inputs[0])
    r1, r2, r3 = sepR.outputs[0], sepR.outputs[1], sepR.outputs[2]
    fh = _math(nt, 'ADD', _math(nt, 'MULTIPLY', r2, 0.7), 3.3)
    ws = _math(nt, 'ADD', _math(nt, 'MULTIPLY', r3, 1.4), 2.2)
    fu = _math(nt, 'FRACT', _math(nt, 'DIVIDE', u, ws))
    fv = _math(nt, 'FRACT', _math(nt, 'DIVIDE', v, fh))
    iu = _math(nt, 'FLOOR', _math(nt, 'DIVIDE', u, ws)); iv = _math(nt, 'FLOOR', _math(nt, 'DIVIDE', v, fh))
    glassy = _math(nt, 'GREATER_THAN', r1, 0.72)
    # punched windows vs curtain wall
    w_p = _math(nt, 'MULTIPLY', _band(nt, fu, 0.2, 0.8), _band(nt, fv, 0.28, 0.86))
    w_g = _math(nt, 'MULTIPLY', _band(nt, fu, 0.05, 0.95), _band(nt, fv, 0.1, 0.93))
    win = _v(nt, 'ShaderNodeMix'); win.data_type = 'FLOAT'
    nt.links.new(glassy, win.inputs['Factor']); nt.links.new(w_p, win.inputs[2]); nt.links.new(w_g, win.inputs[3])
    upper = _math(nt, 'GREATER_THAN', v, 4.6)
    store = _math(nt, 'MULTIPLY', _band(nt, v, 0.5, 3.7), _band(nt, fu, 0.06, 0.94))
    winmask = _math(nt, 'MAXIMUM', _math(nt, 'MULTIPLY', win.outputs[0], upper), store)
    winmask = _math(nt, 'MULTIPLY', winmask, _math(nt, 'SUBTRACT', 1.0, roof))
    # wall palette
    pal = _v(nt, 'ShaderNodeValToRGB'); pal.color_ramp.interpolation = 'CONSTANT'
    cols = [(0.0, (0.30, 0.12, 0.08)), (0.22, (0.50, 0.44, 0.35)), (0.42, (0.36, 0.36, 0.37)), (0.58, (0.58, 0.55, 0.5)),
            (0.72, (0.13, 0.16, 0.2)), (0.86, (0.22, 0.26, 0.3))]
    el = pal.color_ramp.elements
    el[0].position, el[0].color = cols[0][0], (*cols[0][1], 1)
    el[1].position, el[1].color = cols[1][0], (*cols[1][1], 1)
    for p, c in cols[2:]:
        e = el.new(p); e.color = (*c, 1)
    nt.links.new(r1, pal.inputs[0])
    noise = _v(nt, 'ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 0.6; nt.links.new(P, noise.inputs['Vector'])
    grime = _v(nt, 'ShaderNodeMix'); grime.data_type = 'RGBA'; grime.blend_type = 'MULTIPLY'
    nt.links.new(pal.outputs[0], grime.inputs[6])
    gm = _v(nt, 'ShaderNodeMapRange'); gm.inputs[3].default_value = 0.75; gm.inputs[4].default_value = 1.1
    nt.links.new(noise.outputs['Fac'], gm.inputs[0])
    gcol = _v(nt, 'ShaderNodeCombineColor'); [nt.links.new(gm.outputs[0], gcol.inputs[i]) for i in range(3)]
    nt.links.new(gcol.outputs[0], grime.inputs[7]); grime.inputs['Factor'].default_value = 1.0
    wall = _v(nt, 'ShaderNodeBsdfPrincipled'); wall.inputs['Roughness'].default_value = 0.85
    nt.links.new(grime.outputs[2], wall.inputs['Base Color'])
    # floor-line ledges (slightly lighter band) on punched facades
    # glass
    glass = _v(nt, 'ShaderNodeBsdfPrincipled')
    glass.inputs['Base Color'].default_value = (0.03, 0.045, 0.06, 1); glass.inputs['Roughness'].default_value = 0.04
    glass.inputs['Specular IOR Level'].default_value = 1.0; glass.inputs['Metallic'].default_value = 0.35
    # a few lit / curtained windows: random per window
    wn = _v(nt, 'ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '4D'
    cmb = _v(nt, 'ShaderNodeCombineXYZ'); nt.links.new(iu, cmb.inputs[0]); nt.links.new(iv, cmb.inputs[1]); nt.links.new(r1, cmb.inputs[2])
    nt.links.new(cmb.outputs[0], wn.inputs['Vector']); nt.links.new(r2, wn.inputs['W'])
    curtain = _math(nt, 'GREATER_THAN', wn.outputs['Value'], 0.7)
    curtain = _math(nt, 'MULTIPLY', curtain, _math(nt, 'SUBTRACT', 1.0, glassy))
    ccol = _v(nt, 'ShaderNodeMix'); ccol.data_type = 'RGBA'
    nt.links.new(curtain, ccol.inputs['Factor']); ccol.inputs[6].default_value = (0.03, 0.045, 0.06, 1); ccol.inputs[7].default_value = (0.5, 0.42, 0.3, 1)
    nt.links.new(ccol.outputs[2], glass.inputs['Base Color'])
    rr = _v(nt, 'ShaderNodeMix'); rr.data_type = 'FLOAT'; nt.links.new(curtain, rr.inputs['Factor']); rr.inputs[2].default_value = 0.04; rr.inputs[3].default_value = 0.7
    nt.links.new(rr.outputs[0], glass.inputs['Roughness'])
    mixw = _v(nt, 'ShaderNodeMixShader'); nt.links.new(winmask, mixw.inputs[0])
    nt.links.new(wall.outputs[0], mixw.inputs[1]); nt.links.new(glass.outputs[0], mixw.inputs[2])
    # roof
    rf = _v(nt, 'ShaderNodeBsdfPrincipled')
    if snow:
        rf.inputs['Base Color'].default_value = (0.86, 0.88, 0.92, 1); rf.inputs['Roughness'].default_value = 0.6
        rf.inputs['Subsurface Weight'].default_value = 0.0
    else:
        rf.inputs['Base Color'].default_value = (0.22, 0.22, 0.22, 1); rf.inputs['Roughness'].default_value = 0.9
    mixr = _v(nt, 'ShaderNodeMixShader'); nt.links.new(roof, mixr.inputs[0])
    nt.links.new(mixw.outputs[0], mixr.inputs[1]); nt.links.new(rf.outputs[0], mixr.inputs[2])
    final = mixr.outputs[0]
    if snow:
        # snow on window sills / ledges: thin white band under each window row
        sill = _math(nt, 'MULTIPLY', _band(nt, fv, 0.22, 0.28), _math(nt, 'MULTIPLY', upper, _math(nt, 'SUBTRACT', 1.0, glassy)))
        sill = _math(nt, 'MULTIPLY', sill, _math(nt, 'SUBTRACT', 1.0, roof))
        sn = _v(nt, 'ShaderNodeBsdfPrincipled'); sn.inputs['Base Color'].default_value = (0.9, 0.92, 0.95, 1); sn.inputs['Roughness'].default_value = 0.6
        mixs = _v(nt, 'ShaderNodeMixShader'); nt.links.new(sill, mixs.inputs[0])
        nt.links.new(final, mixs.inputs[1]); nt.links.new(sn.outputs[0], mixs.inputs[2]); final = mixs.outputs[0]
    nt.links.new(final, out.inputs[0])
    return m


def ground_material(c, snow=False):
    """Asphalt (or snow) with water where the map has no buildings for a long way (rivers)."""
    from scipy import ndimage
    from PIL import Image
    path = os.path.join(HERE, 'tex', 'water_mask.png')
    if not os.path.exists(path):
        dt = ndimage.distance_transform_edt(HM < 0.005) * HM_R
        water = ndimage.binary_opening(dt > 0.6, iterations=3)
        water = ndimage.binary_dilation(water, iterations=28)   # back to the shoreline
        img = (water[::-1] * 255).astype(np.uint8)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Image.fromarray(img).filter(__import__('PIL.ImageFilter', fromlist=['x']).GaussianBlur(1.5)).save(path)
    m, nt, out = node_mat('ground_snow' if snow else 'ground')
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = _v(nt, 'ShaderNodeSeparateXYZ')
    _off = _vmath(nt, 'SUBTRACT', geo.outputs['Position'], tuple(OFFSET)); nt.links.new(_off.outputs[0], sep.inputs[0])
    H, W = HM.shape
    # world -> model -> uv
    ux = _math(nt, 'DIVIDE', _math(nt, 'SUBTRACT', _math(nt, 'ADD', _math(nt, 'DIVIDE', sep.outputs[0], S), c[0]), HM_X0), W * HM_R)
    uy = _math(nt, 'DIVIDE', _math(nt, 'SUBTRACT', _math(nt, 'ADD', _math(nt, 'DIVIDE', sep.outputs[1], S), c[1]), HM_Y0), H * HM_R)
    cmb = _v(nt, 'ShaderNodeCombineXYZ'); nt.links.new(ux, cmb.inputs[0]); nt.links.new(uy, cmb.inputs[1])
    tx = _v(nt, 'ShaderNodeTexImage'); tx.image = bpy.data.images.load(path); tx.image.colorspace_settings.name = 'Non-Color'
    tx.extension = 'EXTEND'; nt.links.new(cmb.outputs[0], tx.inputs[0])
    noise = _v(nt, 'ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 1.5 if not snow else 0.4; noise.inputs['Detail'].default_value = 8
    nt.links.new(geo.outputs['Position'], noise.inputs['Vector'])
    road = _v(nt, 'ShaderNodeBsdfPrincipled')
    rc = _v(nt, 'ShaderNodeMapRange'); nt.links.new(noise.outputs['Fac'], rc.inputs[0])
    if snow:
        rc.inputs[3].default_value = 0.78; rc.inputs[4].default_value = 0.92
        road.inputs['Roughness'].default_value = 0.55; road.inputs['Subsurface Weight'].default_value = 0.0
        road.inputs['Subsurface Radius'].default_value = (0.4, 0.5, 0.7)
    else:
        rc.inputs[3].default_value = 0.035; rc.inputs[4].default_value = 0.075
        road.inputs['Roughness'].default_value = 0.8
    col = _v(nt, 'ShaderNodeCombineColor'); [nt.links.new(rc.outputs[0], col.inputs[i]) for i in range(3)]
    if snow:
        tint = _v(nt, 'ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs['Factor'].default_value = 1
        nt.links.new(col.outputs[0], tint.inputs[6]); tint.inputs[7].default_value = (0.95, 0.97, 1.0, 1)
        nt.links.new(tint.outputs[2], road.inputs['Base Color'])
    else:
        nt.links.new(col.outputs[0], road.inputs['Base Color'])
    bump = _v(nt, 'ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.25 if not snow else 0.5
    n2 = _v(nt, 'ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 40 if not snow else 6
    nt.links.new(geo.outputs['Position'], n2.inputs['Vector']); nt.links.new(n2.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs[0], road.inputs['Normal'])
    water = _v(nt, 'ShaderNodeBsdfPrincipled')
    water.inputs['Base Color'].default_value = (0.03, 0.06, 0.07, 1) if not snow else (0.5, 0.55, 0.6, 1)
    water.inputs['Roughness'].default_value = 0.08 if not snow else 0.3
    wb = _v(nt, 'ShaderNodeBump'); wb.inputs['Strength'].default_value = 0.15
    n3 = _v(nt, 'ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 0.3
    nt.links.new(geo.outputs['Position'], n3.inputs['Vector']); nt.links.new(n3.outputs['Fac'], wb.inputs['Height']); nt.links.new(wb.outputs[0], water.inputs['Normal'])
    mx = _v(nt, 'ShaderNodeMixShader'); nt.links.new(tx.outputs[0], mx.inputs[0])
    nt.links.new(road.outputs[0], mx.inputs[1]); nt.links.new(water.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    return m


def load_city(c, radius=None, snow=False):
    """Import the model, move/scale so model point c is the world origin, crop to radius (m)."""
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=os.path.join(A, 'manhattan', 'Manhattan.usdz'))
    new = [o for o in bpy.data.objects if o not in before]
    T = Matrix.Translation(OFFSET) @ Matrix.Translation((-c[0] * S, -c[1] * S, 0)) @ Matrix.Scale(S, 4)
    meshes = []
    for o in new:
        if o.type == 'MESH' and 'SAT' not in o.name:
            o.data.transform(T @ o.matrix_world)
            meshes.append(o)
    for o in new:
        if o not in meshes: bpy.data.objects.remove(o)
    for o in meshes:
        o.parent = None; o.matrix_world = Matrix()
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    city = bpy.context.active_object; city.name = 'city'
    if radius:
        bm = bmesh.new(); bm.from_mesh(city.data)
        dead = [f for f in bm.faces if (f.calc_center_median().xy - OFFSET.xy).length > radius]
        bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(city.data); bm.free()
    assign(city, facade_material(snow))
    bpy.ops.mesh.primitive_plane_add(size=1, location=OFFSET)
    g = bpy.context.active_object; g.name = 'city_ground'; g.scale = (2 * (radius or 6000) + 2000,) * 2 + (1,)
    assign(g, ground_material(c, snow))
    return city, g


def footprint_raster(city, half=200.0, res=0.25):
    """Rasterize building footprints (top faces) in [-half, half]^2 around the origin. Returns bool grid [y, x]."""
    n = int(2 * half / res)
    grid = np.zeros((n, n), bool)
    me = city.data; me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    tri = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('vertices', tri); tri = tri.reshape(-1, 3)
    T = co[tri]
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    up = np.abs(nrm[:, 2]) > 0.5 * np.linalg.norm(nrm, axis=1)
    T = T[up]
    T = T[(np.abs(T[:, :, :2]) < half + 50).all(axis=(1, 2))]
    from PIL import Image, ImageDraw
    img = Image.new('L', (n, n), 0); d = ImageDraw.Draw(img)
    for t in T:
        d.polygon([((p[0] + half) / res, (p[1] + half) / res) for p in t], fill=255)
    return np.array(img) > 0


def sidewalks(city, half=200.0, res=0.25, width=4.2, height=0.15, snow=False):
    from scipy import ndimage
    from skimage import measure
    fp = footprint_raster(city, half, res)
    pad = int(width / res) + 6
    fpp = np.pad(fp, pad, constant_values=False)
    dtp = ndimage.gaussian_filter(ndimage.distance_transform_edt(~fpp) * res, 1.2)
    dt = dtp[pad:-pad, pad:-pad]
    cs = [c_ - pad for c_ in measure.find_contours(dtp, width)]
    cu = bpy.data.curves.new('sidewalk', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    cu.extrude = height / 2
    for ctr in cs:
        if len(ctr) < 8: continue
        ctr = ctr[::2]
        sp = cu.splines.new('POLY'); sp.points.add(len(ctr) - 1)
        for i, (r, cidx) in enumerate(ctr):
            sp.points[i].co = (cidx * res - half, r * res - half, 0, 1)
        sp.use_cyclic_u = True
    o = bpy.data.objects.new('sidewalk', cu); link(o); o.location.z = height / 2
    if snow:
        m = principled('sidewalk_snow', (0.85, 0.87, 0.9), 0.6)
    else:
        m, nt, out = node_mat('sidewalk')
        b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = 0.8
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1.6
        br.inputs['Color1'].default_value = (0.42, 0.41, 0.39, 1); br.inputs['Color2'].default_value = (0.47, 0.46, 0.44, 1)
        br.inputs['Mortar'].default_value = (0.25, 0.25, 0.25, 1); br.inputs['Mortar Size'].default_value = 0.01
        br.offset = 0.0; br.squash = 1.0
        nt.links.new(geo.outputs['Position'], br.inputs['Vector']); nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
        nt.links.new(b.outputs[0], out.inputs[0])
    o.data.materials.append(m)
    return o, fp, dt


def street_axis(fp, dt, res=0.25, half=200.0, at=(0.0, 0.0)):
    """Direction (unit 2D) of the street through point `at`, by marching free space in 180 directions."""
    best = (0, None)
    for a in np.linspace(0, math.pi, 180, endpoint=False):
        d = np.array([math.cos(a), math.sin(a)])
        L = 0
        for sgn in (1, -1):
            t = 0
            while t < 180:
                p = np.array(at) + sgn * d * t
                i, j = int((p[1] + half) / res), int((p[0] + half) / res)
                if not (0 <= i < fp.shape[0] and 0 <= j < fp.shape[1]) or dt[i, j] < 1.0: break
                t += 1.0
            L += t
        if L > best[0]: best = (L, d)
    return Vector((best[1][0], best[1][1], 0)), best[0]


def mist(color=(0.75, 0.8, 0.86), start=40, depth=700, amount=0.6):
    s = bpy.context.scene
    s.view_layers[0].use_pass_mist = True
    s.world.mist_settings.start = start; s.world.mist_settings.depth = depth; s.world.mist_settings.falloff = 'QUADRATIC'
    s.use_nodes = True
    nt = s.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers'); comp = nt.nodes.new('CompositorNodeComposite')
    mix = nt.nodes.new('CompositorNodeMixRGB'); mix.inputs[2].default_value = (*color, 1)
    mul = nt.nodes.new('CompositorNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = amount
    nt.links.new(rl.outputs['Mist'], mul.inputs[0]); nt.links.new(mul.outputs[0], mix.inputs[0])
    nt.links.new(rl.outputs['Image'], mix.inputs[1]); nt.links.new(mix.outputs[0], comp.inputs[0])
    return mix
