"""Bokito video - SET road_truck (2005: Bokito's crate on a truck on a Dutch road, Yvonne's car right behind it).

build(origin=(0, 0, 0)) builds everything into a new collection 'road_truck', offset by origin, and returns a dict:
  truck        root empty of the truck rig (tractor + trailer + crate). Drives toward +Y. Animate its location.y.
  car          root empty of the car rig. Drives toward +Y, right behind the truck. Animate its location.y.
  truck_wheels / trailer_wheels / car_wheels   wheel pivot empties (children of the roots). Spin them about their
               LOCAL X axis (rotation_euler.x); forward roll = negative X rotation (driving +Y). Radii in *_wheel_radius.
  road_axis    (start, end) world points on the centre of the right-hand lane (z = road top), start -> end = driving direction
  driver_seat  world point on the driver's seat cushion where the pelvis rests (car at its build position)
  driver_seat_empty  the same point as an empty parented to the car root (moves with the car)
  steering_wheel     dict(center, radius, normal, empty): rim centre, rim radius (m), unit axis pointing from the wheel
                     toward the driver; the empty is parented to the car root
  windshield   the car's front glass object (clear thin glass, camera can look through it)
  crate        the crate object (root of the crate parts), kingpin (world point), deck_top_z (world z of the trailer deck)
  road, ground, water objects
Front of the set = -Y (the car side). Units metres, Z up. look(scene) sets the sky, sun and colour management.

Models (all local):
  "Semi Truck Baked" (https://skfb.ly/oPnQ6) by 3DE_Study, CC BY 4.0 - the tractor unit (and copies of its rear dual
     wheels on the trailer axles).
  "Generic 70s Police Cruiser (+ Civillian Sedan)" (https://skfb.ly/oPXZM) by TapeREC, CC BY 4.0 - the car: light bar,
     roof speakers and roof antenna removed, police livery replaced by plain silver paint, clear glass.
  "Pine Forest" (https://skfb.ly/6Rpur) by fangzhangmnm, CC BY 4.0 - distant woods.
  Poly Haven shrub_02 (CC0) - bushes along the ditches.
  Built in code: road (asphalt, white lines), verges, ditches with water, fields, delineator posts, the flatbed trailer
  deck/frame/axles/landing legs/lights (the repo has no trailer model - see road_truck.md), the wooden animal crate,
  ratchet straps, grass (same blade-clump method as gorilla_burp_short/scripts/bz_set.py).
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise

ROOT = '/home/user/My-videos'
AS = f'{ROOT}/assets'
PH = f'{ROOT}/panther_short/set/ph'

TRUCK_S = 0.0106          # truck file units -> m (tyre 99.3 units -> 1.05 m, length 6.0 m, height 3.2 m)
CAR_S = 0.0059            # car file units -> m (tyre 111.6 units -> 0.66 m, length 5.6 m)
ROAD_HALF = 3.75          # asphalt half width (two 3.5 m lanes + edge strips)
LANE_X = 1.75             # centre of the right-hand lane (traffic drives toward +Y)
Y0, Y1 = -1200.0, 1200.0  # road length
TRUCK_Y = 30.0            # truck root (ground under the tractor's middle) at build time
GAP = 9.0                 # metres from the trailer's rear to the car's front bumper at build time
SUN_ELEV, SUN_AZ = 48.0, 250.0   # sun high, from behind-left of the car (-Y, -X side); azimuth CCW from +X


# ---------------------------------------------------------------- small helpers
def _link(o, coll):
    coll.objects.link(o); return o

def node(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n

def mixc(nt, a, b, fac, blend='MIX'):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = blend
    for s, v in ((0, fac), (6, a), (7, b)):
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, m.inputs[s])
        else: m.inputs[s].default_value = v if s == 0 else (*v, 1) if len(v) == 3 else v
    return m.outputs[2]

def math_(nt, op, a, b=0.0, clamp=False):
    m = nt.nodes.new('ShaderNodeMath'); m.operation = op; m.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, m.inputs[i])
        else: m.inputs[i].default_value = v
    return m.outputs[0]

def ramp(nt, src, stops):
    r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1)
    e[1].position, e[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        x = e.new(p); x.color = (*c, 1)
    nt.links.new(src, r.inputs[0]); return r

def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes['Principled BSDF']

def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def _sub_coll(parent, name, hidden=False):
    c = bpy.data.collections.new(name); parent.children.link(c)
    if hidden:
        def find(lc):
            if lc.collection == c: return lc
            for ch in lc.children:
                r = find(ch)
                if r: return r
        lc = find(bpy.context.view_layer.layer_collection)
        if lc: lc.exclude = True
    return c

def _empty(name, coll, loc=(0, 0, 0), parent=None, size=0.3):
    e = bpy.data.objects.new(name, None); e.empty_display_size = size; coll.objects.link(e)
    if parent: e.parent = parent
    e.location = loc
    return e

def _import(op, path, coll):
    """import into coll (temporarily active) and return the new objects"""
    vl = bpy.context.view_layer
    def find(lc):
        if lc.collection == coll: return lc
        for ch in lc.children:
            r = find(ch)
            if r: return r
    old = vl.active_layer_collection; vl.active_layer_collection = find(vl.layer_collection)
    before = set(bpy.data.objects)
    op(filepath=path)
    vl.active_layer_collection = old
    new = [o for o in bpy.data.objects if o not in before]
    vl.update()
    return new

def _bake(objs, M):
    """apply world matrix (and M) into the mesh data of every mesh, unparent, delete the empties. Returns the meshes."""
    meshes = [o for o in objs if o.type == 'MESH']
    mws = {o: o.matrix_world.copy() for o in meshes}
    for o in meshes:
        if o.data.users > 1: o.data = o.data.copy()
        o.parent = None
        o.data.transform(M @ mws[o]); o.matrix_world = Matrix.Identity(4)
    for o in objs:
        if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
    return meshes

def _bbox(objs):
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    return mn, mx

def _loose_parts(me):
    """list of vertex-index lists, one per connected part"""
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); seen = set(); parts = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen.add(v.index); comp = []
        while st:
            x = st.pop(); comp.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        parts.append(comp)
    bm.free(); return parts

def _delete_verts(me, idx):
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in idx], context='VERTS'); bm.to_mesh(me); bm.free()

def _pivot(o, name, coll, parent):
    """give mesh object o a pivot empty at its bbox centre (axes = parent axes); returns the empty"""
    mn, mx = _bbox([o]); c = (mn + mx) / 2
    o.data.transform(Matrix.Translation(-c))
    e = _empty(name, coll, size=0.4)
    e.matrix_world = Matrix.Translation(c)
    pw = parent.matrix_world.copy(); e.parent = parent; e.matrix_parent_inverse = pw.inverted()
    o.parent = e; o.matrix_parent_inverse = Matrix.Identity(4); o.location = (0, 0, 0)
    return e, (mx.z - mn.z) / 2

def _parent_keep(o, parent):
    mw = o.matrix_world.copy(); o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted(); o.matrix_world = mw


# ---------------------------------------------------------------- bmesh builders
def _box(bm, x0, x1, y0, y1, z0, z1, attr=None, val=0.0):
    vs = [bm.verts.new((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    out = []
    for f in fs:
        face = bm.faces.new([vs[i] for i in f]); out.append(face)
        if attr is not None: face[attr] = val
    return out

def _cyl(bm, p0, p1, r, n=16, cap=True):
    p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).normalized()
    a = d.orthogonal().normalized(); b = d.cross(a)
    r0 = [bm.verts.new(p0 + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r) for k in range(n)]
    r1 = [bm.verts.new(p1 + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r) for k in range(n)]
    for k in range(n):
        bm.faces.new((r0[k], r0[(k + 1) % n], r1[(k + 1) % n], r1[k]))
    if cap:
        bm.faces.new(list(reversed(r0))); bm.faces.new(r1)

def _obj(name, bm, mat, coll, parent=None, bevel=0.0, smooth=False):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = _link(bpy.data.objects.new(name, me), coll)
    if isinstance(mat, (list, tuple)):
        for m in mat: me.materials.append(m)
    elif mat: me.materials.append(mat)
    if bevel:
        b = o.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
        b.harden_normals = False
    if parent: o.parent = parent
    return o


# ---------------------------------------------------------------- materials
def _materials():
    M = {}
    # asphalt: dark grey, mottled, fine aggregate, darker wheel tracks
    m, nt, b = new_mat('rt_asphalt'); tc = node(nt, 'ShaderNodeTexCoord'); P = tc.outputs['Object']
    n1 = node(nt, 'ShaderNodeTexNoise', Scale=0.35, Detail=6.0, Roughness=0.6); nt.links.new(P, n1.inputs['Vector'])
    n2 = node(nt, 'ShaderNodeTexNoise', Scale=6.0, Detail=10.0, Roughness=0.7); nt.links.new(P, n2.inputs['Vector'])
    vo = node(nt, 'ShaderNodeTexVoronoi', Scale=180.0); nt.links.new(P, vo.inputs['Vector'])
    base = mixc(nt, (0.050, 0.050, 0.052), (0.085, 0.084, 0.082), n1.outputs['Fac'])
    base = mixc(nt, base, (0.13, 0.125, 0.12), math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', vo.outputs['Distance'], 0.3), 1.6, clamp=True))
    base = mixc(nt, base, (0.03, 0.03, 0.03), math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', n2.outputs['Fac'], 0.55), 0.8, clamp=True))
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(P, sep.inputs[0])
    ax = math_(nt, 'ABSOLUTE', sep.outputs['X'])
    # wheel tracks of both lanes at |x| = 0.85 and 2.65 (lane centre 1.75 +- 0.9)
    tr = math_(nt, 'MINIMUM', math_(nt, 'ABSOLUTE', math_(nt, 'SUBTRACT', ax, 0.85)), math_(nt, 'ABSOLUTE', math_(nt, 'SUBTRACT', ax, 2.65)))
    trf = math_(nt, 'SUBTRACT', 1.0, math_(nt, 'MULTIPLY', tr, 2.2, clamp=True))
    base = mixc(nt, base, (0.035, 0.035, 0.036), math_(nt, 'MULTIPLY', trf, 0.45))
    nt.links.new(base, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.88; b.inputs['Specular IOR Level'].default_value = 0.35
    bump = node(nt, 'ShaderNodeBump', Strength=0.25, Distance=0.004); nt.links.new(vo.outputs['Distance'], bump.inputs['Height'])
    nt.links.new(bump.outputs[0], b.inputs['Normal']); M['asphalt'] = m
    # white road paint, slightly worn
    m, nt, b = new_mat('rt_paint'); tc = node(nt, 'ShaderNodeTexCoord')
    nz = node(nt, 'ShaderNodeTexNoise', Scale=3.0, Detail=8.0); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nt.links.new(mixc(nt, (0.78, 0.78, 0.76), (0.55, 0.55, 0.53), math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', nz.outputs['Fac'], 0.45), 2.0, clamp=True)), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.6; M['paint'] = m
    # gravel strip
    m, nt, b = new_mat('rt_gravel'); tc = node(nt, 'ShaderNodeTexCoord')
    vo = node(nt, 'ShaderNodeTexVoronoi', Scale=60.0); nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    nt.links.new(mixc(nt, (0.16, 0.15, 0.13), (0.32, 0.30, 0.27), vo.outputs['Distance']), b.inputs['Base Color'])
    bump = node(nt, 'ShaderNodeBump', Strength=0.5, Distance=0.01); nt.links.new(vo.outputs['Distance'], bump.inputs['Height'])
    nt.links.new(bump.outputs[0], b.inputs['Normal']); b.inputs['Roughness'].default_value = 0.9; M['gravel'] = m
    # ground: grassland, parcels of slightly different greens (by large voronoi cells), soil in the ditch slopes
    m, nt, b = new_mat('rt_ground'); tc = node(nt, 'ShaderNodeTexCoord'); P = tc.outputs['Object']
    cell = node(nt, 'ShaderNodeTexVoronoi', Scale=0.008); nt.links.new(P, cell.inputs['Vector'])
    sepc = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(cell.outputs['Color'], sepc.inputs[0])
    pcol = ramp(nt, sepc.outputs[0], [(0.0, (0.048, 0.10, 0.02)), (0.25, (0.07, 0.125, 0.024)), (0.5, (0.09, 0.14, 0.03)),
                                       (0.75, (0.115, 0.15, 0.04)), (0.9, (0.15, 0.16, 0.06)), (1.0, (0.16, 0.15, 0.08))])
    n1 = node(nt, 'ShaderNodeTexNoise', Scale=0.6, Detail=8.0, Roughness=0.65); nt.links.new(P, n1.inputs['Vector'])
    n2 = node(nt, 'ShaderNodeTexNoise', Scale=14.0, Detail=6.0); nt.links.new(P, n2.inputs['Vector'])
    g = mixc(nt, pcol.outputs[0], (0.045, 0.085, 0.018), math_(nt, 'MULTIPLY', n1.outputs['Fac'], 0.6))
    g = mixc(nt, g, (0.13, 0.16, 0.05), math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', n2.outputs['Fac'], 0.5), 0.6, clamp=True))
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'soil'
    soil = mixc(nt, (0.10, 0.075, 0.05), (0.06, 0.045, 0.03), n2.outputs['Fac'])
    nt.links.new(mixc(nt, g, soil, at.outputs['Fac']), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.92; b.inputs['Specular IOR Level'].default_value = 0.3
    bump = node(nt, 'ShaderNodeBump', Strength=0.3, Distance=0.02); nt.links.new(n2.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs[0], b.inputs['Normal']); M['ground'] = m
    # ditch water: dark green-brown, glossy, small ripples
    m, nt, b = new_mat('rt_water'); tc = node(nt, 'ShaderNodeTexCoord')
    nt.links.new(mixc(nt, (0.012, 0.022, 0.012), (0.02, 0.03, 0.015), 0.5), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.12; b.inputs['Specular IOR Level'].default_value = 0.4
    nz = node(nt, 'ShaderNodeTexNoise', Scale=2.5, Detail=4.0); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    bump = node(nt, 'ShaderNodeBump', Strength=0.08, Distance=0.02); nt.links.new(nz.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs[0], b.inputs['Normal']); M['water'] = m
    # painted steel (trailer frame): dark grey, satin, light road grime toward the bottom
    m, nt, b = new_mat('rt_steel_paint'); tc = node(nt, 'ShaderNodeTexCoord')
    nz = node(nt, 'ShaderNodeTexNoise', Scale=4.0, Detail=8.0); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nt.links.new(mixc(nt, (0.035, 0.037, 0.04), (0.06, 0.055, 0.05), nz.outputs['Fac']), b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 0.4; b.inputs['Roughness'].default_value = 0.5; M['steel'] = m
    # galvanised steel (crate corners, rails, fittings)
    m, nt, b = new_mat('rt_galv'); tc = node(nt, 'ShaderNodeTexCoord')
    nz = node(nt, 'ShaderNodeTexNoise', Scale=25.0, Detail=6.0); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nt.links.new(mixc(nt, (0.42, 0.43, 0.44), (0.58, 0.59, 0.60), nz.outputs['Fac']), b.inputs['Base Color'])
    nt.links.new(math_(nt, 'ADD', math_(nt, 'MULTIPLY', nz.outputs['Fac'], 0.25), 0.25), b.inputs['Roughness'])
    b.inputs['Metallic'].default_value = 1.0; M['galv'] = m
    # rubber
    m, nt, b = new_mat('rt_rubber'); b.inputs['Base Color'].default_value = (0.018, 0.018, 0.018, 1); b.inputs['Roughness'].default_value = 0.75; M['rubber'] = m
    # lamp lenses
    for k, col in (('red', (0.45, 0.01, 0.008)), ('amber', (0.75, 0.28, 0.02)), ('clear', (0.8, 0.8, 0.8))):
        m, nt, b = new_mat('rt_lens_' + k); b.inputs['Base Color'].default_value = (*col, 1)
        b.inputs['Roughness'].default_value = 0.15; b.inputs['Coat Weight'].default_value = 1.0; M['lens_' + k] = m
    # wood: per-plank colour variation from the 'plank' face attribute, grain along local Y (crate: fresh pine, deck: oiled hardwood)
    for k, c0, c1, c2 in (('pine', (0.52, 0.37, 0.21), (0.40, 0.27, 0.14), (0.62, 0.47, 0.29)),
                          ('deck', (0.20, 0.13, 0.075), (0.13, 0.085, 0.05), (0.26, 0.18, 0.10))):
        m, nt, b = new_mat('rt_wood_' + k); tc = node(nt, 'ShaderNodeTexCoord')
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'plank'; at.attribute_type = 'GEOMETRY'
        mp = node(nt, 'ShaderNodeMapping'); nt.links.new(tc.outputs['Object'], mp.inputs[0])
        mp.inputs['Scale'].default_value = (14.0, 1.2, 1.2) if k == 'deck' else (1.2, 1.2, 14.0)
        off = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(math_(nt, 'MULTIPLY', at.outputs['Fac'], 37.0), off.inputs[0])
        nt.links.new(math_(nt, 'MULTIPLY', at.outputs['Fac'], 11.0), off.inputs[1])
        va = nt.nodes.new('ShaderNodeVectorMath'); va.operation = 'ADD'; nt.links.new(mp.outputs[0], va.inputs[0]); nt.links.new(off.outputs[0], va.inputs[1])
        wv = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X' if k == 'deck' else 'Z', Scale=3.0, Distortion=6.0, Detail=4.0)
        nt.links.new(va.outputs[0], wv.inputs['Vector'])
        nz = node(nt, 'ShaderNodeTexNoise', Scale=6.0, Detail=10.0); nt.links.new(va.outputs[0], nz.inputs['Vector'])
        col = mixc(nt, c0, c1, math_(nt, 'MULTIPLY', wv.outputs['Fac'], 0.55))
        col = mixc(nt, col, c2, math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', at.outputs['Fac'], 0.5), 1.2, clamp=True))
        col = mixc(nt, col, c1, math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', nz.outputs['Fac'], 0.5), 0.8, clamp=True))
        nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.7 if k == 'pine' else 0.6
        bump = node(nt, 'ShaderNodeBump', Strength=0.15, Distance=0.002); nt.links.new(wv.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs[0], b.inputs['Normal']); M['wood_' + k] = m
    # ratchet strap webbing (orange polyester) with woven bump
    m, nt, b = new_mat('rt_strap'); tc = node(nt, 'ShaderNodeTexCoord')
    nz = node(nt, 'ShaderNodeTexNoise', Scale=400.0, Detail=2.0); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    b.inputs['Base Color'].default_value = (0.62, 0.17, 0.02, 1); b.inputs['Roughness'].default_value = 0.6
    b.inputs['Sheen Weight'].default_value = 0.3
    bump = node(nt, 'ShaderNodeBump', Strength=0.2, Distance=0.0005); nt.links.new(nz.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs[0], b.inputs['Normal']); M['strap'] = m
    # white post plastic
    m, nt, b = new_mat('rt_post'); b.inputs['Base Color'].default_value = (0.75, 0.75, 0.73, 1); b.inputs['Roughness'].default_value = 0.4; M['post'] = m
    # car paint (plain silver metallic) and clear thin glass
    m, nt, b = new_mat('rt_car_paint'); b.inputs['Base Color'].default_value = (0.50, 0.52, 0.54, 1)
    b.inputs['Metallic'].default_value = 0.85; b.inputs['Roughness'].default_value = 0.28; b.inputs['Coat Weight'].default_value = 0.8
    b.inputs['Coat Roughness'].default_value = 0.05; M['car_paint'] = m
    m = bpy.data.materials.new('rt_car_glass'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (0.93, 0.96, 0.95, 1)
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.02
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.12
    mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lw.outputs['Fresnel'], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    M['car_glass'] = m
    return M


# ---------------------------------------------------------------- landscape
def _h(x):
    """cross-section of the land (z) at signed distance x from the road centre line"""
    ax = abs(x)
    if ax <= ROAD_HALF: return 0.0
    if ax <= 4.3: return -0.06 * smoothstep(ROAD_HALF, 4.3, ax)
    if ax <= 8.2: return -0.06 - 0.30 * smoothstep(4.3, 8.2, ax)
    if ax <= 9.4: return -0.36 - 0.74 * smoothstep(8.2, 9.4, ax)          # ditch bank
    if ax <= 10.6: return -1.10                                             # ditch bottom (under the water)
    if ax <= 11.8: return -1.10 + 0.75 * smoothstep(10.6, 11.8, ax)        # far bank
    return -0.35

def _xs():
    xs = []
    x = -60.0
    while x <= 60.0001:
        xs.append(round(x, 3)); ax = abs(x)
        x += 0.25 if ax < 13.0 else (0.5 if ax < 20 else 1.5)
    return xs

def _landscape(coll, M, origin):
    # near strip: verges, ditches, start of the fields (+-60 m)
    xs = _xs(); ys = []; y = Y0
    while y <= Y1 + 0.001:
        ys.append(y); y += 1.5 if abs(y) < 260 else 6.0
    bm = bmesh.new(); grid = []
    for y in ys:
        row = []
        for x in xs:
            z = _h(x)
            if abs(x) > ROAD_HALF + 0.3:   # tiny natural unevenness (never under the road)
                z += 0.025 * noise.noise(Vector((x * 0.4, y * 0.4, 3.3))) * smoothstep(ROAD_HALF + 0.3, 5.0, abs(x))
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            if xs[i] >= -ROAD_HALF and xs[i + 1] <= ROAD_HALF: continue   # the road slab covers this
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    me = bpy.data.meshes.new('rt_ground_near'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    near = _link(bpy.data.objects.new('rt_ground_near', me), coll); me.materials.append(M['ground'])
    soil = me.attributes.new('soil', 'FLOAT', 'POINT'); gw = me.attributes.new('grass_w', 'FLOAT', 'POINT')
    gh = me.attributes.new('grass_h', 'FLOAT', 'POINT')
    A = me.attributes; soil, gw, gh = A['soil'], A['grass_w'], A['grass_h']
    for k, v in enumerate(me.vertices):
        x, y = v.co.x, v.co.y; ax = abs(x)
        n = noise.noise(Vector((x * 0.7, y * 0.7, 5.1)))
        s = 0.0
        if 4.3 > ax > ROAD_HALF: s = 0.55                                   # worn soil next to the gravel edge
        if 9.0 < ax < 11.0: s = 0.85                                         # wet mud at the waterline
        soil.data[k].value = max(0.0, min(1.0, s + 0.2 * n))
        w = 0.0 if ax < 3.95 or (9.25 < ax < 10.75) else 1.0                # no grass on the road, gravel edge or in the water
        if abs(y) > 200: w *= 0.0                                            # grass blades only where the cameras work
        elif abs(y) > 140: w *= 1.0 - smoothstep(140, 200, abs(y))
        far = smoothstep(14.0, 40.0, ax)
        gw.data[k].value = w * (1.0 - 0.75 * far) * (1.0 - smoothstep(45.0, 58.0, ax))
        hh = 0.75 if ax < 8.2 else (1.25 if ax < 12.0 else 0.6)              # mown verge, longer grass on the ditch banks, grazed pasture
        gh.data[k].value = hh * (1.0 + 0.25 * n)
    # far plane (fields to the horizon)
    bm = bmesh.new(); R = 4000.0; X = xs[-1]     # a frame around the near strip (no hole-filling over the ditches)
    for (xa, xb, ya, yb) in ((-R, -X, -R, R), (X, R, -R, R), (-X, X, -R, Y0), (-X, X, Y1, R)):
        bm.faces.new([bm.verts.new((x, y, -0.37)) for (x, y) in ((xa, ya), (xb, ya), (xb, yb), (xa, yb))])
    far = _obj('rt_ground_far', bm, M['ground'], coll)
    # road slab
    bm = bmesh.new(); xs_r = [-ROAD_HALF, -2.65, -0.85, 0.85, 2.65, ROAD_HALF]
    ys_r = [Y0 + i * 6.0 for i in range(int((Y1 - Y0) / 6.0) + 1)]
    g = [[bm.verts.new((x, y, 0.0)) for x in xs_r] for y in ys_r]
    for j in range(len(ys_r) - 1):
        for i in range(len(xs_r) - 1): bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
    for side in (0, -1):   # small vertical edge down to the gravel
        xe = xs_r[side]; s = 1 if side == 0 else -1
        for j in range(len(ys_r) - 1):
            a, bb = g[j][side], g[j + 1][side]
            c = bm.verts.new((xe, ys_r[j + 1], -0.07)); d = bm.verts.new((xe, ys_r[j], -0.07))
            bm.faces.new((a, d, c, bb) if s == 1 else (a, bb, c, d))
    road = _obj('rt_road', bm, M['asphalt'], coll)
    # gravel edge strips (between asphalt and verge)
    bm = bmesh.new()
    for s in (-1, 1):
        xa, xb = s * ROAD_HALF, s * 4.3
        for j in range(len(ys_r) - 1):
            y0, y1 = ys_r[j], ys_r[j + 1]
            q = [bm.verts.new((xa, y0, -0.035)), bm.verts.new((xb, y0, _h(xb) + 0.005)), bm.verts.new((xb, y1, _h(xb) + 0.005)), bm.verts.new((xa, y1, -0.035))]
            bm.faces.new(q if s == 1 else list(reversed(q)))
    _obj('rt_gravel', bm, M['gravel'], coll)
    # white lines: solid edge lines (0.15 m) and a dashed centre line (3 m dash, 9 m gap, 0.10 m) - Dutch style, no text
    bm = bmesh.new(); z = 0.002
    for xc, w in ((-ROAD_HALF + 0.25, 0.15), (ROAD_HALF - 0.25, 0.15)):
        vs = [bm.verts.new((xc - w / 2, Y0, z)), bm.verts.new((xc + w / 2, Y0, z)), bm.verts.new((xc + w / 2, Y1, z)), bm.verts.new((xc - w / 2, Y1, z))]
        bm.faces.new(vs)
    y = Y0
    while y < Y1 - 3:
        vs = [bm.verts.new((-0.05, y, z)), bm.verts.new((0.05, y, z)), bm.verts.new((0.05, y + 3.0, z)), bm.verts.new((-0.05, y + 3.0, z))]
        bm.faces.new(vs); y += 12.0
    _obj('rt_lines', bm, M['paint'], coll)
    # ditch water
    bm = bmesh.new()
    for s in (-1, 1):
        xa, xb = s * 9.05, s * 10.95   # (far ditches below get a rougher copy of the material)
        vs = [bm.verts.new((xa, Y0, -0.78)), bm.verts.new((xb, Y0, -0.78)), bm.verts.new((xb, Y1, -0.78)), bm.verts.new((xa, Y1, -0.78))]
        bm.faces.new(vs if s == 1 else list(reversed(vs)))
    water = _obj('rt_water', bm, M['water'], coll)
    # far ditches between the fields (parallel to the road and across it): rougher, so they read as dark lines in the distance
    bm = bmesh.new()
    fw = M['water'].copy(); fw.name = 'rt_water_far'
    fw.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.4
    fw.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.25
    for xc in (-310, -190, -95, 95, 185, 300):
        vs = [bm.verts.new((xc - 0.6, -3500, -0.355)), bm.verts.new((xc + 0.6, -3500, -0.355)), bm.verts.new((xc + 0.6, 3500, -0.355)), bm.verts.new((xc - 0.6, 3500, -0.355))]
        bm.faces.new(vs)
    for yc in (-620, -330, -120, 140, 410, 700, 980, 1300, 1700):
        for s in (-1, 1):
            vs = [bm.verts.new((s * 62.0, yc - 0.6, -0.355)), bm.verts.new((s * 3500.0, yc - 0.6, -0.355)), bm.verts.new((s * 3500.0, yc + 0.6, -0.355)), bm.verts.new((s * 62.0, yc + 0.6, -0.355))]
            bm.faces.new(vs if s == 1 else list(reversed(vs)))
    _obj('rt_water_far', bm, fw, coll)
    return near, far, road, water


def _grass(ground, coll, density=60.0):
    lib = _sub_coll(coll, 'rt_grass_lib', hidden=True)
    m, nt, b = new_mat('rt_grass')
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    col = ramp(nt, oi.outputs['Random'], [(0.0, (0.05, 0.12, 0.02)), (0.5, (0.08, 0.16, 0.03)), (0.85, (0.12, 0.19, 0.04)), (1.0, (0.2, 0.22, 0.08))])
    uvn = nt.nodes.new('ShaderNodeUVMap'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uvn.outputs[0], sep.inputs[0])
    dark = mixc(nt, (0.35, 0.35, 0.35), (1, 1, 1), math_(nt, 'POWER', sep.outputs['Y'], 0.6))
    base = mixc(nt, col.outputs[0], dark, 1.0, 'MULTIPLY')
    nt.links.new(base, b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.55
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(mixc(nt, base, (1.3, 1.4, 0.8), 1.0, 'MULTIPLY'), tr.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.28; out = nt.nodes['Material Output']
    nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    for i in range(4):
        random.seed(31 + i); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); SEG = 4
        for k in range(30 + 6 * i):
            a = random.uniform(0, 2 * math.pi); r0 = random.uniform(0, 0.06)
            base_p = Vector((r0 * math.cos(a), r0 * math.sin(a), -0.01))
            H = 0.22 * random.uniform(0.45, 1.0); W = random.uniform(0.0045, 0.0075)
            lean = random.uniform(0.15, 0.55); d = Vector((math.cos(a + random.uniform(-0.6, 0.6)), math.sin(a + random.uniform(-0.6, 0.6)), 0))
            side = Vector((-d.y, d.x, 0)); tw = random.uniform(-0.4, 0.4); rows = []
            for s in range(SEG + 1):
                t = s / SEG; c = base_p + d * (lean * H * t * t) + Vector((0, 0, H * t * (1 - 0.25 * lean * t)))
                sd = (side * math.cos(tw * t) + d * math.sin(tw * t)) * (W * (1 - t ** 1.6) * 0.5 + 0.0002)
                rows.append((bm.verts.new(c - sd), bm.verts.new(c + sd), t))
            for s in range(SEG):
                (a0, b0, t0), (a1, b1, t1) = rows[s], rows[s + 1]
                f = bm.faces.new((a0, b0, b1, a1))
                for lp, uvv in zip(f.loops, ((0, t0), (1, t0), (1, t1), (0, t1))): lp[uv].uv = uvv
        me = bpy.data.meshes.new(f'rt_grass_clump_{i}'); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        o = bpy.data.objects.new(f'rt_grass_clump_{i}', me); lib.objects.link(o); me.materials.append(m)
    ng = bpy.data.node_groups.new('rt_grass_scatter', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; Lk = ng.links.new
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    dist = N.new('GeometryNodeDistributePointsOnFaces'); dist.distribute_method = 'RANDOM'; dist.inputs['Seed'].default_value = 5
    aw = N.new('GeometryNodeInputNamedAttribute'); aw.data_type = 'FLOAT'; aw.inputs['Name'].default_value = 'grass_w'
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = density
    Lk(aw.outputs['Attribute'], mul.inputs[0]); Lk(mul.outputs[0], dist.inputs['Density']); Lk(gi.outputs[0], dist.inputs['Mesh'])
    ah = N.new('GeometryNodeInputNamedAttribute'); ah.data_type = 'FLOAT'; ah.inputs['Name'].default_value = 'grass_h'
    ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = lib
    ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    iop = N.new('GeometryNodeInstanceOnPoints'); iop.inputs['Pick Instance'].default_value = True
    ri = N.new('FunctionNodeRandomValue'); ri.data_type = 'INT'; ri.inputs['Min'].default_value = 0; ri.inputs['Max'].default_value = 3
    rr = N.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'
    rr.inputs['Min'].default_value = (-0.12, -0.12, 0.0); rr.inputs['Max'].default_value = (0.12, 0.12, 6.283)
    rs = N.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'; rs.inputs[2].default_value = 0.7; rs.inputs[3].default_value = 1.3
    sm = N.new('ShaderNodeMath'); sm.operation = 'MULTIPLY'; Lk(rs.outputs[1], sm.inputs[0]); Lk(ah.outputs['Attribute'], sm.inputs[1])
    Lk(dist.outputs['Points'], iop.inputs['Points']); Lk(ci.outputs[0], iop.inputs['Instance'])
    Lk(ri.outputs[2], iop.inputs['Instance Index']); Lk(rr.outputs[0], iop.inputs['Rotation']); Lk(sm.outputs[0], iop.inputs['Scale'])
    j = N.new('GeometryNodeJoinGeometry'); Lk(gi.outputs[0], j.inputs[0]); Lk(iop.outputs[0], j.inputs[0]); Lk(j.outputs[0], go.inputs[0])
    md = ground.modifiers.new('grass', 'NODES'); md.node_group = ng
    return lib


def _vegetation(coll):
    """distant woods (Pine Forest patches), shrubs along the ditches, white delineator posts"""
    lib = _sub_coll(coll, 'rt_veg_lib', hidden=True)
    new = _import(bpy.ops.import_scene.gltf, f'{AS}/nature/pine_forest/source/pine.glb', lib)
    keep = [o for o in new if not o.name.startswith(('obj1', 'obj2'))]
    for o in new:
        if o not in keep: bpy.data.objects.remove(o, do_unlink=True)
    pine_c = _sub_coll(lib, 'rt_lib_pinewood')
    for o in keep:
        for c in list(o.users_collection): c.objects.unlink(o)
        pine_c.objects.link(o)
    shrub_new = _import(bpy.ops.import_scene.gltf, f'{PH}/shrub_02/shrub_02.gltf', lib)
    shrubs = []
    for k, o1 in enumerate([o for o in shrub_new if o.type == 'MESH']):   # each mesh of shrub_02 is one bush variant
        sel = [o1]
        c = _sub_coll(lib, f'rt_lib_shrub_{k}')
        mn, mx = _bbox(sel)
        for o in sel:
            me = o.data.copy(); me.transform(o.matrix_world); me.transform(Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)))
            n = bpy.data.objects.new(o.name + '_lib', me); c.objects.link(n)
        shrubs.append(c)
    for o in shrub_new: bpy.data.objects.remove(o, do_unlink=True)
    def inst(c, at, rot, s, name):
        e = bpy.data.objects.new(name, None); e.instance_type = 'COLLECTION'; e.instance_collection = c
        e.location = at; e.rotation_euler = (0, 0, rot); e.scale = (s, s, s); coll.objects.link(e); return e
    random.seed(9); out = []
    # woods: 50 m pine patches, 110-600 m from the road, both sides (never on the road strip)
    spots = [(-95, 160), (-150, 40), (-210, 330), (-120, -140), (-330, 620), (-260, -60), (-460, 900), (-170, 1100),
             (110, 90), (150, 380), (240, 210), (130, -170), (300, 700), (420, 480), (210, 1000), (520, -60), (-560, 300), (640, 900)]
    for i, (x, y) in enumerate(spots):
        out.append(inst(pine_c, (x, y, -0.37), random.uniform(0, 6.28), random.uniform(0.85, 1.2), f'rt_wood_{i}'))
    # shrubs on the outer ditch banks, in loose groups (keep the inner verge clear for the camera)
    if shrubs and False:
        for i in range(70):
            s = random.choice((-1, 1)); x = s * random.uniform(12.2, 16.0); y = random.uniform(-180, 180)
            if random.random() < 0.5 and out:
                y = random.uniform(-180, 180)
            out.append(inst(random.choice(shrubs), (x, y, _h(x) - 0.02), random.uniform(0, 6.28), random.uniform(1.0, 1.8), f'rt_shrub_{i}'))
    return out


def _posts(coll, M):
    """white delineator posts every 50 m on both verges (red reflector on the face toward the traffic, no text)"""
    bm = bmesh.new(); bmr = bmesh.new()
    for y in range(int(Y0) + 10, int(Y1), 50):
        for s in (-1, 1):
            x = s * 4.9; z0 = _h(x) - 0.25          # 25 cm in the ground, 1.0 m above it
            _box(bm, x - 0.05, x + 0.05, y - 0.06, y + 0.06, z0, z0 + 1.25)
            fy = y - 0.06 if s > 0 else y + 0.06    # right verge faces -Y traffic, left verge faces +Y traffic
            zr = z0 + 1.07
            if s > 0: _box(bmr, x - 0.03, x + 0.03, fy - 0.004, fy, zr, zr + 0.12)
            else: _box(bmr, x - 0.03, x + 0.03, fy, fy + 0.004, zr, zr + 0.12)
    _obj('rt_posts', bm, M['post'], coll, bevel=0.01)
    _obj('rt_post_reflectors', bmr, M['lens_red'], coll)


# ---------------------------------------------------------------- truck (tractor from assets + trailer built in code)
def _truck(coll, M):
    root = _empty('truck', coll, size=2.0)
    objs = _import(bpy.ops.wm.usd_import, f'{AS}/vehicles/semi_truck/Semi_Truck_Baked.usdz', coll)
    meshes = _bake(objs, Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Scale(TRUCK_S, 4))
    mn, mx = _bbox(meshes); T = Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
    for o in meshes: o.data.transform(T)
    wheels = []
    for o in meshes:
        n = o.name.lower()
        if 'tire' in n or 'wheel' in n:
            tag = ('F' if 'front' in n else ('R1' if 'set_1' in n else 'R2')) + ('L' if ('left' in n or '_l_' in n) else 'R')
            e, r = _pivot(o, f'truck_wheel_{tag}', coll, root); wheels.append(e); o.name = f'truck_wheel_mesh_{tag}'
        else:
            o.parent = root
    # fifth wheel (from the file: centre y=192, top z=131 file units) -> kingpin point
    fy = -192.0 * TRUCK_S - (mn.y + mx.y) / 2; fz = 131.0 * TRUCK_S - mn.z
    cab_back = -13.6 * TRUCK_S - (mn.y + mx.y) / 2
    rear_sets = [o for o in meshes if 'R1' in o.name or 'R2' in o.name]
    # exact top of the fifth wheel: highest tractor vertex within 0.6 m of the kingpin (excluding the cab, which is ahead)
    top = 0.0
    for o in meshes:
        if o in rear_sets or o.parent != root: continue
        for v in o.data.vertices:
            if abs(v.co.x) < 0.6 and abs(v.co.y - fy) < 0.6: top = max(top, v.co.z)
    fz = top + 0.0015                       # the coupler plate rests on it (1.5 mm)
    return root, meshes, wheels, Vector((0.0, fy, fz)), cab_back, rear_sets, (mx.z - mn.z)


def _trailer(coll, M, root, kingpin, cab_back, rear_sets):
    """European flatbed semi-trailer, 12.0 x 2.55 m, tri-axle (wheels = copies of the tractor's real dual wheels)"""
    W = 1.275; LEN = 12.0
    yf = kingpin.y + 1.15; assert yf < cab_back - 0.45, 'trailer front too close to the cab'
    yr = yf - LEN; zb = kingpin.z           # underside of the coupler plate rests ON the fifth wheel
    DECK = zb + 0.24                        # deck top
    parts = []
    # ---- deck planks (oiled hardwood), lengthwise, 15 cm wide, 4 mm gaps
    bm = bmesh.new(); pl = bm.faces.layers.float.new('plank'); random.seed(4)
    n = 16; pw = (2 * W - 0.16) / n
    for i in range(n):
        x0 = -W + 0.08 + i * pw + 0.002; x1 = x0 + pw - 0.004
        y = yr + 0.04; seg = 0
        while y < yf - 0.05:   # boards in lengths of 4-6 m with butt joints
            L = min(random.uniform(4.0, 6.0), yf - 0.04 - y)
            _box(bm, x0, x1, y, y + L - 0.003, DECK - 0.04, DECK, pl, random.random()); y += L; seg += 1
    attr_mesh = _obj('trailer_deck', bm, M['wood_deck'], coll, parent=root, bevel=0.003)
    _mv_attr(attr_mesh)
    parts.append(attr_mesh)
    # ---- frame: outer side rails (C-channel look), front header, rear sill, crossmembers, two main I-beams
    bm = bmesh.new()
    for s in (-1, 1):
        xo = s * W
        _box(bm, min(xo, xo - s * 0.08), max(xo, xo - s * 0.08), yr, yf, DECK - 0.20, DECK + 0.005)     # side rail web+flanges as a solid
        # stake pockets every 0.6 m on the outside of the rail
        y = yr + 0.5
        while y < yf - 0.3:
            _box(bm, min(xo, xo + s * 0.03), max(xo, xo + s * 0.03), y - 0.05, y + 0.05, DECK - 0.16, DECK - 0.01); y += 0.6
    _box(bm, -W, W, yf - 0.08, yf, DECK - 0.20, DECK + 0.005)          # front header
    _box(bm, -W, W, yr, yr + 0.10, DECK - 0.24, DECK + 0.005)           # rear sill
    y = yr + 0.3
    while y < yf - 0.2:     # crossmembers under the deck
        _box(bm, -W + 0.06, W - 0.06, y - 0.04, y + 0.04, DECK - 0.16, DECK - 0.04); y += 0.4
    # main beams: shallow over the fifth wheel, deep (0.48) behind it, tapering back up near the rear
    gx = 0.33; gooseneck_end = kingpin.y - 1.6
    for s in (-1, 1):
        x0, x1 = s * gx - 0.06, s * gx + 0.06
        _box(bm, x0, x1, gooseneck_end, yf - 0.08, zb, DECK - 0.04)                   # over the coupler: 0.20 deep
        prof = [(gooseneck_end, zb), (gooseneck_end - 1.0, DECK - 0.52), (yr + 1.0, DECK - 0.52), (yr + 0.1, DECK - 0.24)]
        for (ya, za), (yb, zb_) in zip(prof[:-1], prof[1:]):
            # web as a quad strip with thickness, bottom flange box
            v = [bm.verts.new((x, yy, zz)) for x in (x0 + 0.05, x1 - 0.05) for (yy, zz) in ((ya, za), (yb, zb_), (yb, DECK - 0.04), (ya, DECK - 0.04))]
            bm.faces.new((v[0], v[1], v[2], v[3])); bm.faces.new((v[7], v[6], v[5], v[4]))
            bm.faces.new((v[0], v[4], v[5], v[1]))
            fl = [bm.verts.new((x, yy, zz)) for (yy, zz) in ((ya, za), (yb, zb_)) for x in (x0, x1)]
            fl2 = [bm.verts.new((x, yy, zz + 0.025)) for (yy, zz) in ((ya, za), (yb, zb_)) for x in (x0, x1)]
            bm.faces.new((fl[0], fl[1], fl[3], fl[2])); bm.faces.new((fl2[2], fl2[3], fl2[1], fl2[0]))
            bm.faces.new((fl[0], fl[2], fl2[2], fl2[0])); bm.faces.new((fl[1], fl2[1], fl2[3], fl[3]))
    # coupler plate (flat steel plate resting on the fifth wheel) + kingpin
    _box(bm, -0.9, 0.9, gooseneck_end, yf - 0.08, zb, zb + 0.02)
    _cyl(bm, (0, kingpin.y, zb - 0.07), (0, kingpin.y, zb), 0.045, 20)
    # landing gear: two legs 3.3 m behind the kingpin, retracted (feet 0.32 m above the road), cross brace, crank
    yl = kingpin.y - 3.3
    for s in (-1, 1):
        xl = s * 0.62
        _box(bm, xl - 0.065, xl + 0.065, yl - 0.065, yl + 0.065, 0.62, DECK - 0.52)           # outer tube
        _box(bm, xl - 0.05, xl + 0.05, yl - 0.05, yl + 0.05, 0.40, 0.62)                         # inner tube
        _box(bm, xl - 0.12, xl + 0.12, yl - 0.13, yl + 0.13, 0.32, 0.37)                         # sand shoe
        _box(bm, xl - 0.015, xl + 0.015, yl - 0.25, yl + 0.065, DECK - 0.9, DECK - 0.52)        # diagonal brace (simplified gusset)
    _box(bm, -0.62, 0.62, yl - 0.025, yl + 0.025, 0.95, 1.0)                                    # cross brace
    _cyl(bm, (0.62, yl + 0.02, 0.98), (1.05, yl + 0.02, 0.98), 0.012, 10)                       # crank shaft
    _cyl(bm, (1.05, yl + 0.02, 0.98), (1.05, yl + 0.02, 0.78), 0.012, 10)                       # crank arm
    # axles (beam across, under the wheels' centres) + suspension hangers
    ax_y = [yr + 1.35 + k * 1.31 for k in range(3)]
    rw = rear_sets[0] if rear_sets else None
    wr = 0.525
    for y in ax_y:
        _cyl(bm, (-0.42, y, wr), (0.42, y, wr), 0.075, 16)
        for s in (-1, 1):
            _box(bm, s * gx - 0.05, s * gx + 0.05, y + 0.08, y + 0.22, wr - 0.04, DECK - 0.52)      # hanger
            _box(bm, s * gx - 0.06, s * gx + 0.06, y - 0.55, y + 0.25, wr - 0.10, wr - 0.04)        # trailing arm
    # side underrun guards (two aluminium-look rails) between landing gear and the first axle
    gy0, gy1 = ax_y[-1] + 0.75, yl - 0.35
    for s in (-1, 1):
        for zz in (0.55, 0.92):
            _box(bm, s * (W - 0.05) - 0.02, s * (W - 0.05) + 0.02, gy0, gy1, zz, zz + 0.10)
        for yy in (gy0 + 0.1, (gy0 + gy1) / 2, gy1 - 0.1):
            _box(bm, s * (W - 0.07) - 0.02, s * (W - 0.07) + 0.02, yy - 0.03, yy + 0.03, 0.55, DECK - 0.20)
    # rear underride bar + its two posts
    _box(bm, -1.1, 1.1, yr - 0.02, yr + 0.10, 0.44, 0.56)
    for s in (-1, 1): _box(bm, s * 0.75 - 0.05, s * 0.75 + 0.05, yr + 0.02, yr + 0.12, 0.56, DECK - 0.24)
    # mudguard brackets
    frame = _obj('trailer_frame', bm, M['steel'], coll, parent=root, bevel=0.006); parts.append(frame)
    # mudguards (black plastic half-shells over the tandem/tri-axle wheels) and mud flaps
    bm = bmesh.new()
    for s in (-1, 1):
        xin, xout = s * 0.40, s * (W + 0.05)
        ya, yb = ax_y[0] - 0.68, ax_y[-1] + 0.68
        _box(bm, min(xin, xout), max(xin, xout), ya, yb, DECK - 0.215, DECK - 0.205)        # flat mudguard under the deck edge
        _box(bm, min(s * 0.45, s * 1.30), max(s * 0.45, s * 1.30), ya - 0.012, ya, 0.22, DECK - 0.21)  # mud flap behind the last axle
    flaps = _obj('trailer_mudflaps', bm, M['rubber'], coll, parent=root); parts.append(flaps)
    # lamps: rear clusters (red, amber), side markers (amber)
    bmr, bma = bmesh.new(), bmesh.new()
    for s in (-1, 1):
        _box(bmr, s * 0.82 - 0.14, s * 0.82 + 0.14, yr - 0.045, yr - 0.02, 0.465, 0.535)
        _box(bma, s * 0.99 - 0.025, s * 0.99 + 0.025, yr - 0.045, yr - 0.02, 0.465, 0.535)
        y = yr + 1.0
        while y < yf - 0.5:
            _box(bma, s * (W + 0.03) - 0.012, s * (W + 0.03) + 0.012, y - 0.04, y + 0.04, DECK - 0.14, DECK - 0.09); y += 2.4
    parts.append(_obj('trailer_lamps_red', bmr, M['lens_red'], coll, parent=root, bevel=0.005))
    parts.append(_obj('trailer_lamps_amber', bma, M['lens_amber'], coll, parent=root, bevel=0.004))
    # wheels: linked copies of the tractor's real dual-wheel sets (meshes centred on their pivots)
    twheels = []
    if rw:
        for k, y in enumerate(ax_y):
            for s, src in ((-1, [o for o in rear_sets if o.name.endswith('L')]), (1, [o for o in rear_sets if o.name.endswith('R')])):
                if not src: continue
                srcm = src[0]; xw = s * 0.87
                e = _empty(f'trailer_wheel_{k}{"L" if s < 0 else "R"}', coll, size=0.4)
                e.parent = root; e.location = (xw, y, wr)
                o = bpy.data.objects.new(f'trailer_wheel_mesh_{k}{"L" if s < 0 else "R"}', srcm.data); coll.objects.link(o); o.parent = e
                twheels.append(e)
    return dict(parts=parts, deck_top=DECK, yf=yf, yr=yr, axles=ax_y, wheels=twheels, wheel_r=wr, W=W)


def _mv_attr(o):
    """the 'plank' face attribute must be readable by the shader: make sure it exists as a FLOAT face attribute"""
    if 'plank' not in o.data.attributes:
        o.data.attributes.new('plank', 'FLOAT', 'FACE')


def _crate(coll, M, root, cy, deck, yr):
    """wooden animal transport crate (2.2 x 1.5 x 1.8 m): pine boards on a timber frame, steel corner angles, drilled
    air holes, a barred window in the front and back, skids underneath; two orange ratchet straps to the side rails"""
    L, Wc, H = 2.2, 1.5, 1.8
    x0, x1, y0, y1 = -Wc / 2, Wc / 2, cy - L / 2, cy + L / 2
    zf = deck + 0.10                      # crate floor bottom (on 3 skids)
    crate = _empty('crate', coll, (0, cy, deck), parent=root, size=1.0)
    bm = bmesh.new(); pl = bm.faces.layers.float.new('plank'); random.seed(12)
    for xs in (-0.6, 0.0, 0.6):            # skids along Y, resting ON the deck
        _box(bm, xs - 0.05, xs + 0.05, y0 + 0.02, y1 - 0.02, deck + 0.0008, zf, pl, random.random())
    _box(bm, x0, x1, y0, y1, zf, zf + 0.04, pl, random.random())                         # floor
    # frame posts at the corners and in the middle of the long sides (inside the boards)
    t = 0.025; P = 0.08
    for (px, py) in ((x0 + t, y0 + t), (x1 - t - P, y0 + t), (x0 + t, y1 - t - P), (x1 - t - P, y1 - t - P), (x0 + t, cy - P / 2), (x1 - t - P, cy - P / 2)):
        _box(bm, px, px + P, py, py + P, zf + 0.04, zf + H - t, pl, random.random())
    # wall boards 0.14 high, 12 mm gaps (ventilation), long sides (x = x0, x1) and short ends (y = y0, y1)
    win_z = (zf + 0.95, zf + 1.45)
    z = zf + 0.04; k = 0
    while z + 0.14 <= zf + H - t + 0.001:
        za, zb = z, z + 0.14
        for xs in ((x0, x0 + t), (x1 - t, x1)):
            _box(bm, xs[0], xs[1], y0, y1, za, zb, pl, random.random())
        inwin = za < win_z[1] and zb > win_z[0]
        for ys in ((y0, y0 + t), (y1 - t, y1)):
            if inwin:   # leave the window opening in the middle (0.6 m wide)
                _box(bm, x0 + t, -0.30, ys[0], ys[1], za, zb, pl, random.random()); _box(bm, 0.30, x1 - t, ys[0], ys[1], za, zb, pl, random.random())
            else:
                _box(bm, x0 + t, x1 - t, ys[0], ys[1], za, zb, pl, random.random())
        z += 0.152; k += 1
    ztop = zf + H
    for i in range(10):   # lid boards across X
        ya = y0 + i * (L / 10) + 0.003; _box(bm, x0, x1, ya, ya + L / 10 - 0.006, ztop - t, ztop, pl, random.random())
    for ya in (y0 + 0.02, cy - 0.04, y1 - 0.1):   # lid battens on top
        _box(bm, x0 + 0.05, x1 - 0.05, ya, ya + 0.08, ztop, ztop + 0.03, pl, random.random())
    wood = _obj('crate_wood', bm, M['wood_pine'], coll, parent=crate, bevel=0.003)
    wood.location = (0, -cy, -deck)
    # air holes: 3 rows of 3.5 cm holes on each long side = dark discs set into the board face (bored holes, dark inside)
    bmh = bmesh.new()
    for s, xf in ((-1, x0 - 0.0005), (1, x1 + 0.0005)):
        for zr in (zf + 0.48, zf + 0.78, zf + 1.38):
            for i in range(9):
                yy = y0 + 0.22 + i * (L - 0.44) / 8
                if abs(yy - cy) < 0.09: continue
                r = 0.0175; ring = []
                for a in range(14):
                    ang = 2 * math.pi * a / 14
                    ring.append(bmh.verts.new((xf, yy + r * math.cos(ang), zr + 0.07 + r * math.sin(ang))))
                bmh.faces.new(ring if s > 0 else list(reversed(ring)))
    mh, nt, b = new_mat('rt_hole'); b.inputs['Base Color'].default_value = (0.005, 0.004, 0.003, 1); b.inputs['Roughness'].default_value = 1.0
    holes = _obj('crate_air_holes', bmh, mh, coll, parent=crate); holes.location = (0, -cy, -deck)
    # steel: corner angles on the 4 vertical edges + top/bottom edges, window bars, lifting eyes
    bms = bmesh.new(); A = 0.06; tt = 0.004
    for (cx, cyy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        xa, ya = cx - sx * tt, cyy - sy * tt
        _box(bms, min(xa, xa + sx * (A + tt)), max(xa, xa + sx * (A + tt)), min(ya, ya + sy * tt), max(ya, ya + sy * tt), zf, ztop + 0.003)
        _box(bms, min(xa, xa + sx * tt), max(xa, xa + sx * tt), min(ya, ya + sy * (A + tt)), max(ya, ya + sy * (A + tt)), zf, ztop + 0.003)
    for zz in (zf, ztop - 0.05):   # horizontal edge bands around the crate
        _box(bms, x0 - tt, x1 + tt, y0 - tt, y0, zz, zz + 0.05); _box(bms, x0 - tt, x1 + tt, y1, y1 + tt, zz, zz + 0.05)
        _box(bms, x0 - tt, x0, y0, y1, zz, zz + 0.05); _box(bms, x1, x1 + tt, y0, y1, zz, zz + 0.05)
    for yb, sgn in ((y0 + 0.012, -1), (y1 - 0.012, 1)):   # window bars (5 vertical round bars) in the end openings
        for i in range(5):
            xx = -0.24 + i * 0.12
            _cyl(bms, (xx, yb, win_z[0] - 0.02), (xx, yb, win_z[1] + 0.02), 0.011, 10)
        _box(bms, -0.31, 0.31, yb - 0.012, yb + 0.012, win_z[0] - 0.03, win_z[0]); _box(bms, -0.31, 0.31, yb - 0.012, yb + 0.012, win_z[1], win_z[1] + 0.03)
    for (lx, ly) in ((x0 + 0.15, y0 + 0.15), (x1 - 0.15, y0 + 0.15), (x0 + 0.15, y1 - 0.15), (x1 - 0.15, y1 - 0.15)):
        _box(bms, lx - 0.05, lx + 0.05, ly - 0.05, ly + 0.05, ztop, ztop + 0.008)
        _cyl(bms, (lx, ly - 0.03, ztop + 0.04), (lx, ly + 0.03, ztop + 0.04), 0.035, 12, cap=False)
    steel = _obj('crate_steel', bms, M['galv'], coll, parent=crate, bevel=0.002); steel.location = (0, -cy, -deck)
    # the inside behind the window: dark straw-lined interior seen through the bars (a back plate just inside each end)
    bmi = bmesh.new()
    _box(bmi, x0 + t + 0.01, x1 - t - 0.01, y0 + t + 0.01, y1 - t - 0.01, zf + 0.045, zf + 0.05)
    mi, nt, b = new_mat('rt_crate_inside'); b.inputs['Base Color'].default_value = (0.09, 0.07, 0.04, 1); b.inputs['Roughness'].default_value = 0.95
    ins = _obj('crate_inside', bmi, mi, coll, parent=crate); ins.location = (0, -cy, -deck)
    # straps: from the side rail hook up to the crate's top edge, over the lid battens, down the other side
    straps = []
    for k, ys in enumerate((yr + 5.0, yr + 6.2)):          # midway between two stake pockets (pockets every 0.6 m from yr + 0.5)
        bmt = bmesh.new(); w = 0.05; th = 0.003; off = 0.007
        pts = [(-1.24, deck + 0.009), (x0 - off, ztop + off), (x1 + off, ztop + off), (1.24, deck + 0.009)]
        # hop over the lid battens? battens at y0+0.02..+0.10, cy-0.04..+0.04, y1-0.1..y1-0.02: straps at y0+0.45 / y1-0.45 miss them
        prev = None
        for (px, pz) in pts:
            a = bmt.verts.new((px, ys - w / 2, pz)); b_ = bmt.verts.new((px, ys + w / 2, pz))
            if prev: bmt.faces.new((prev[0], prev[1], b_, a))
            prev = (a, b_)
        st = _obj(f'crate_strap_{k}', bmt, M['strap'], coll, parent=crate); st.location = (0, -cy, -deck)
        sol = st.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = th; sol.offset = 1.0
        straps.append(st)
        # ratchet buckle on the right-hand diagonal + hooks at both rails
        bmr = bmesh.new()
        dx, dz = (1.24 - (x1 + off)), (deck - (ztop + off)); ln = math.hypot(dx, dz)
        u = 0.55; bx, bz = x1 + off + dx * u, ztop + off + dz * u
        nx, nz = -dz / ln, dx / ln   # outward normal of the strap diagonal
        _box(bmr, bx - 0.05, bx + 0.05, ys - 0.045, ys + 0.045, bz - 0.04, bz + 0.04)
        bmk = bmesh.new()
        for hx in (-1.24, 1.24):   # J-hooks: over the rail top, down its outer face, a lip under its bottom flange
            g = 1 if hx > 0 else -1; xo = g * 1.275
            _box(bmk, min(hx, xo + g * 0.017), max(hx, xo + g * 0.017), ys - 0.025, ys + 0.025, deck + 0.006, deck + 0.012)
            _box(bmk, min(xo + g * 0.002, xo + g * 0.017), max(xo + g * 0.002, xo + g * 0.017), ys - 0.025, ys + 0.025, deck - 0.215, deck + 0.012)
            _box(bmk, min(xo - g * 0.03, xo + g * 0.017), max(xo - g * 0.03, xo + g * 0.017), ys - 0.025, ys + 0.025, deck - 0.227, deck - 0.215)
        hk = _obj(f'crate_strap_hooks_{k}', bmk, M['galv'], coll, parent=crate, bevel=0.003); hk.location = (0, -cy, -deck)
        rb = _obj(f'crate_ratchet_{k}', bmr, M['galv'], coll, parent=crate, bevel=0.006); rb.location = (0, -cy, -deck)
        # tilt the buckle box along the strap: rotate around its own centre in the XZ plane
        ang = math.atan2(dz, dx)
        rb.data.transform(Matrix.Translation((bx, 0, bz)) @ Matrix.Rotation(-ang, 4, 'Y') @ Matrix.Translation((-bx, 0, -bz)))
        rb.data.transform(Matrix.Translation((nx * 0.045, 0, nz * 0.045)))
    return crate, dict(size=(Wc, L, H), top=ztop)


# ---------------------------------------------------------------- car (civilian sedan from the 70s cruiser file)
def _car(coll, M):
    root = _empty('car', coll, size=2.0)
    objs = _import(bpy.ops.wm.usd_import, f'{AS}/vehicles/police_cruiser_70s/Generic_70s_Police_Cruiser.usdz', coll)
    meshes = _bake(objs, Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Scale(CAR_S, 4))
    by = {}
    for o in meshes:
        mat = o.data.materials[0].name if o.data.materials else ''
        by.setdefault(mat, []).append(o)
    roof = 121.7 * CAR_S + 0.004            # top of the body shell (file z 121.7)
    removed = 0
    for o in meshes:
        me = o.data; kill = []
        for part in _loose_parts(me):
            zs = [me.vertices[i].co.z for i in part]
            xs = [me.vertices[i].co.x for i in part]; ys = [me.vertices[i].co.y for i in part]
            if min(zs) > roof - 0.02 and o.data.materials and o.data.materials[0].name != 'Sedan_Body':
                kill += part; continue                                   # light bar, speakers, lamps on the roof
            if o.data.materials and o.data.materials[0].name.startswith('Plastic') and max(abs(min(xs)), abs(max(xs))) > 0.8:
                kill += part; continue                                   # A-pillar police spotlight
            if (max(zs) - min(zs)) > 0.25 and (max(xs) - min(xs)) < 0.03 and (max(ys) - min(ys)) < 0.03:
                kill += part; continue                                   # whip antenna
        if kill: _delete_verts(me, kill); removed += len(kill)
    print('road_truck: car police parts removed (verts):', removed)
    mn, mx = _bbox(meshes)
    T = Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
    for o in meshes: o.data.transform(T)
    # plain silver paint instead of the police livery (keep the model's normal map for panel lines)
    for o in meshes:
        for i, m in enumerate(o.data.materials):
            if m and m.name.startswith('Sedan_Body'):
                pm = M['car_paint'].copy(); pm.name = 'rt_car_paint_body'
                for n in m.node_tree.nodes:
                    if n.type == 'NORMAL_MAP':
                        nm = pm.node_tree.nodes.new('ShaderNodeNormalMap'); ti = pm.node_tree.nodes.new('ShaderNodeTexImage')
                        src_img = n.inputs['Color'].links[0].from_node.image if n.inputs['Color'].is_linked else None
                        if src_img:
                            ti.image = src_img; ti.image.colorspace_settings.name = 'Non-Color'
                            uvn = pm.node_tree.nodes.new('ShaderNodeUVMap')
                            pm.node_tree.links.new(uvn.outputs[0], ti.inputs[0])
                            pm.node_tree.links.new(ti.outputs[0], nm.inputs['Color'])
                            pm.node_tree.links.new(nm.outputs[0], pm.node_tree.nodes['Principled BSDF'].inputs['Normal'])
                o.data.materials[i] = pm
    # clear glass on the windows (keep the lamp lenses' own material)
    for o in meshes:
        if not o.data.materials or not o.data.materials[0].name.startswith('GlassLights'): continue
        me = o.data; me.materials.append(M['car_glass']); gi = len(me.materials) - 1
        vparts = _loose_parts(me); vpart = {}
        for k, p in enumerate(vparts):
            for i in p: vpart[i] = k
        cz = [sum(me.vertices[i].co.z for i in p) / len(p) for p in vparts]
        cy_ = [sum(me.vertices[i].co.y for i in p) / len(p) for p in vparts]
        win_parts = {k for k in range(len(vparts)) if cz[k] > 0.95 and abs(cy_[k]) < 1.9}
        for poly in me.polygons:
            if vpart[poly.vertices[0]] in win_parts: poly.material_index = gi
        o.name = 'car_glass_and_lamps'
    # wheels: split the single wheel mesh into its 4 wheels, each on a pivot
    wheels = []; wheel_r = 0.33; gone = []
    for o in meshes:
        if not o.data.materials or not o.data.materials[0].name.startswith('Wheels'): continue
        for sx in (-1, 1):
            for sy in (-1, 1):
                me = o.data.copy(); keep = []
                bm = bmesh.new(); bm.from_mesh(me)
                dele = [v for v in bm.verts if (v.co.x > 0) != (sx > 0) or (v.co.y > 0) != (sy > 0)]
                bmesh.ops.delete(bm, geom=dele, context='VERTS'); bm.to_mesh(me); bm.free()
                tag = ('F' if sy > 0 else 'B') + ('L' if sx < 0 else 'R')
                w = bpy.data.objects.new(f'car_wheel_mesh_{tag}', me); coll.objects.link(w)
                e, wheel_r = _pivot(w, f'car_wheel_{tag}', coll, root); wheels.append(e)
        gone.append(o)
    meshes = [o for o in meshes if o not in gone]
    for o in gone: bpy.data.objects.remove(o, do_unlink=True)
    for o in meshes:
        if o.parent is None: o.parent = root
    # steering wheel rim: the ring of the Interior mesh in front of the driver (file: x 30..109, y -123..-101, z 15..54)
    sw = None
    for o in meshes:
        if not o.data.materials or not o.data.materials[0].name.startswith('Interior'): continue
        me = o.data; best = []
        for part in _loose_parts(me):
            pts = [me.vertices[i].co for i in part]
            c = sum(pts, Vector()) / len(pts)
            if c.x < -0.15 and 0.3 < c.y < 1.2 and 0.85 < c.z < 1.1:
                ext = max((p - c).length for p in pts)
                if 0.15 < ext < 0.35: best.append((part, c, ext))
        if best:
            allp = [me.vertices[i].co.copy() for part, c, e in best for i in part]
            c = sum(allp, Vector()) / len(allp)
            import numpy as np
            A_ = np.array([[p.x - c.x, p.y - c.y, p.z - c.z] for p in allp]); w_, v_ = np.linalg.eigh(A_.T @ A_)
            nrm = Vector(v_[:, 0]).normalized()
            if nrm.y > 0: nrm = -nrm                     # point from the wheel toward the driver (driver sits at -Y of it)
            r = sum(((p - c) - nrm * (p - c).dot(nrm)).length for p in allp) / len(allp)
            sw = dict(center=c, radius=r, normal=nrm)
    return root, meshes, wheels, wheel_r, sw


def _driver_seat(car_root, sw, meshes):
    """find the seat cushion and backrest under/behind the steering wheel by ray casts"""
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    inter = [o for o in meshes if o.data.materials and o.data.materials[0].name.startswith('Interior')]
    x = sw['center'].x
    def ray(o_, d_):
        best = None
        for ob in inter:
            mi = ob.matrix_world.inverted(); ok, loc, n_, idx = ob.ray_cast(mi @ o_, (mi.to_3x3() @ d_).normalized())
            if ok:
                w = ob.matrix_world @ loc
                if best is None or (w - o_).length < (best - o_).length: best = w
        return best
    y_back = None
    for z in (0.95, 1.0, 1.05):
        hb = ray(Vector((x, sw['center'].y - 0.05, z)), Vector((0, -1, 0)))
        if hb is not None: y_back = hb.y if y_back is None else max(y_back, hb.y)
    ys = (y_back + 0.18) if y_back is not None else sw['center'].y - 0.55
    hc = ray(Vector((x, ys, 1.3)), Vector((0, 0, -1)))
    zc = hc.z if hc is not None else 0.55
    return Vector((x, ys, zc)), y_back


# ---------------------------------------------------------------- build
def build(origin=(0, 0, 0)):
    O = Vector(origin)
    sc = bpy.context.scene
    coll = bpy.data.collections.new('road_truck'); sc.collection.children.link(coll)
    M = _materials()
    near, far, road, water = _landscape(coll, M, O)
    _grass(near, coll)
    veg = _vegetation(coll)
    _posts(coll, M)
    # truck rig
    troot, tmeshes, twheels, kingpin, cab_back, rear_sets, theight = _truck(coll, M)
    tr = _trailer(coll, M, troot, kingpin, cab_back, rear_sets)
    crate_y = tr['yr'] + 5.6
    crate, cinfo = _crate(coll, M, troot, crate_y, tr['deck_top'], tr['yr'])
    # car rig
    croot, cmeshes, cwheels, cwr, sw = _car(coll, M)
    bpy.context.view_layer.update()
    seat, y_back = _driver_seat(croot, sw, cmeshes) if sw else (Vector((-0.4, -0.5, 0.55)), None)
    cmn, cmx = _bbox([o for o in cmeshes if o.type == 'MESH'])
    car_front = cmx.y
    seat_e = _empty('car_driver_seat', coll, seat, parent=croot, size=0.15)
    dg = bpy.context.evaluated_depsgraph_get()
    ok, loc, n_, i_, ob_, m_ = sc.ray_cast(dg, seat + Vector((0, 0, 0.3)), Vector((0, 0, 1)))
    headroom = (loc.z - seat.z) if ok else None          # seat cushion to the headliner straight above the seat point
    sw_e = None
    if sw:
        sw_e = _empty('car_steering_wheel', coll, sw['center'], parent=croot, size=0.12)
        sw_e.rotation_euler = sw['normal'].to_track_quat('Z', 'Y').to_euler()
    # place the rigs on the right-hand lane
    troot.location = O + Vector((LANE_X, TRUCK_Y, 0.0))
    car_y = TRUCK_Y + tr['yr'] - GAP - car_front
    croot.location = O + Vector((LANE_X, car_y, 0.0))
    # move all static set objects by the origin
    for o in coll.objects:
        if o.parent is None and o not in (troot, croot): o.location = o.location + O
    bpy.context.view_layer.update()
    windshield = next((o for o in cmeshes if o.name == 'car_glass_and_lamps'), None)
    out = dict(
        truck=troot, car=croot, truck_wheels=twheels, trailer_wheels=tr['wheels'], car_wheels=cwheels,
        truck_wheel_radius=0.525, trailer_wheel_radius=tr['wheel_r'], car_wheel_radius=cwr,
        road_axis=(O + Vector((LANE_X, Y0 + 20, 0.0)), O + Vector((LANE_X, Y1 - 20, 0.0))),
        driver_seat=seat_e.matrix_world.translation.copy(), driver_seat_empty=seat_e,
        steering_wheel=dict(center=sw_e.matrix_world.translation.copy() if sw_e else None, radius=sw['radius'] if sw else None,
                            normal=(croot.matrix_world.to_3x3() @ sw['normal']).normalized() if sw else None, empty=sw_e),
        windshield=windshield, crate=crate, kingpin=troot.matrix_world @ kingpin,
        deck_top_z=O.z + tr['deck_top'], road=road, ground=near, ground_far=far, water=water, collection=coll,
        car_meshes=cmeshes, truck_meshes=tmeshes + tr['parts'], seat_to_headliner=headroom,
    )
    print('road_truck: seat cushion to headliner %s m' % (round(headroom, 3) if headroom else None))
    print('road_truck: trailer deck z %.3f, car front y %.2f, driver seat %s, steering wheel %s r=%.3f, seat back y %s'
          % (tr['deck_top'], car_front, tuple(round(v, 3) for v in seat), tuple(round(v, 3) for v in sw['center']) if sw else None,
             sw['radius'] if sw else -1, y_back))
    return out


def look(scene):
    """bright saturated daylight: Nishita sky + sun (strength ~4), AgX Medium High Contrast"""
    w = bpy.data.worlds.new('rt_sky'); w.use_nodes = True; nt = w.node_tree
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'; sky.sun_disc = False
    sky.sun_elevation = math.radians(SUN_ELEV); sky.sun_rotation = math.radians(SUN_AZ - 90.0)
    sky.altitude = 100.0; sky.air_density = 1.0; sky.dust_density = 0.5; sky.ozone_density = 1.0
    bg = nt.nodes['Background']; bg.inputs['Strength'].default_value = 0.2
    nt.links.new(sky.outputs[0], bg.inputs[0]); scene.world = w
    sun = bpy.data.objects.new('rt_sun', bpy.data.lights.new('rt_sun', 'SUN')); scene.collection.objects.link(sun)
    sun.data.energy = 4.0; sun.data.angle = math.radians(0.8); sun.data.color = (1.0, 0.96, 0.9)
    el, az = math.radians(SUN_ELEV), math.radians(SUN_AZ)
    to_sun = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    sun.rotation_euler = (-to_sun).to_track_quat('-Z', 'Y').to_euler()
    scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.0
    return sun
