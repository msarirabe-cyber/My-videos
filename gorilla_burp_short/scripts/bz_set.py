"""Gorilla burp Short - the SET (environment only): a zoo gorilla habitat in bright daylight.

build_set() builds into the CURRENT scene (does not reset the file) and returns a dict:
  sun, sky_world, ground, wall, cap, walkway, railing (list), rocks (list), log, obstacles (list of meshes characters
  may touch: ground, wall face/cap, walkway, rocks + log near the action).
Layout follows bz_layout.py (HOW-TO version): wall face x=+1.0 facing -X, top z=3.0, along Y -25..25, with the keepers'
service doorway at y=GATE_Y (2.1 m tall, green steel door standing open flat along the wall on the -Y side, on a rubber
door stop; dim 3.4 m concrete passage behind with a bulkhead lamp and a closed grey door). Enclosure ground z=0 (x<1).
Grass is trampled flat (<= 2 cm stubble) where Jake's body touches (trample_dist < 0) and short (<= 4 cm) in the gorilla
arc (arc_dist < 0); free() keeps dressing off Jake's landing/run/stop/stroll, the arc (r 4.6 round ARC_C), the gorillas'
approach corridors G_START -> G_SLOT and the doorway approach. Extra dict keys: door, door_frame, threshold, passage,
passage_light, back_door. tree line y=-14..-22 and x=-14..-20; far fence at y=-22.

Assets (all local, nothing downloaded):
  Poly Haven CC0 (panther_short/set/ph): boulder_01, rock_moss_set_01, shrub_02, fern_02, calathea_orbifolia_01,
    pachira_aquatica_01, modular_chainlink_fence.  Poly Haven CC0 (seagull_short/set): forest_leaves_02 textures.
  "Jungle Trees" (https://skfb.ly/6UWEB) by rhcreations, CC BY 4.0 (assets/nature/jungle_trees) - the tree line.
  Built in code: concrete wall + coping (procedural concrete), steel railing, paved walkway, fallen log (bark from
  Poly Haven pachira_aquatica_01), grass clumps (instanced blades), ground shading. Sky = Blender Nishita sky + sun lamp.
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import bz_layout as L

ROOT = '/home/user/My-videos' if os.path.isdir('/home/user/My-videos/panther_short') else '/tmp/work/g'
PH = f'{ROOT}/panther_short/set/ph'
SGSET = f'{ROOT}/seagull_short/set'
NAT = f'{ROOT}/assets/nature'

SUN_ELEV = 58.0      # degrees above the horizon
SUN_AZ = 120.0       # sun position, degrees CCW from +X: up behind the camera's right when the camera looks -Y
                     # (lights the gorillas' faces in the ring shots and the wall face; shadows fall toward -Y/+X)

# ---------------------------------------------------------------- helpers
def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o

def img(path, nc=False):
    im = bpy.data.images.load(path, check_existing=True)
    if nc: im.colorspace_settings.name = 'Non-Color'
    return im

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
    e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1) if len(stops[0][1]) == 3 else stops[0][1]
    e[1].position, e[1].color = stops[-1][0], (*stops[-1][1], 1) if len(stops[-1][1]) == 3 else stops[-1][1]
    for p, c in stops[1:-1]:
        x = e.new(p); x.color = (*c, 1) if len(c) == 3 else c
    nt.links.new(src, r.inputs[0]); return r

def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes['Principled BSDF']

def hidden_coll(name):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    lc = bpy.context.view_layer.layer_collection.children[c.name]; lc.exclude = True
    return c

def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- layout: zones the set keeps clear (bz_layout HOW-TO)
def _slot(n):
    a, r = L.G_SLOT[n]; a = math.radians(a)
    return (L.ARC_C[0] + r * math.cos(a), L.ARC_C[1] + r * math.sin(a))
G_NAMES = ('G1', 'G2', 'G3', 'G4', 'G5')                                  # same order as L.G_START
SLOTS = {n: _slot(n) for n in G_NAMES}
GATE_C = (L.WALL_X, 0.5 * (L.GATE_Y[0] + L.GATE_Y[1]))                  # doorway centre at the wall face
JAKE_SEGS = [(L.JAKE_GETUP, L.JAKE_STOP), (L.JAKE_STOP, L.GATE_IN), (L.GATE_IN, (L.WALL_X + 0.6, L.GATE_IN[1]))]
G_SEGS = [(L.G_START[i], SLOTS[n]) for i, n in enumerate(G_NAMES)]       # gorillas' approach paths
TRAILS = [(L.G_START[0], (-1.5, -14.0)), (L.G_START[1], (-5.0, -13.0)), ((-2.8, -4.3), (-5.0, -13.0)), (L.G_START[3], (-11.0, 1.5))]
ACTION = [(L.JAKE_LAND, L.JAKE_STOP), (L.JAKE_STOP, L.GATE_IN), (L.JAKE_STOP, (-3.6, 1.6)), (L.JAKE_LAND, (0.0, -6.0))]  # camera work area

def seg_dist(p, a, b):
    p, a, b = Vector(p[:2]), Vector(a), Vector(b); ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared)); return (p - (a + t * ab)).length

def trample_dist(x, y):
    """< 0 inside the ground Jake's body touches: lying at JAKE_LAND (r 1.2), the run, standing/crouching at JAKE_STOP (r 1.0),
    the stroll to and through the doorway (half width 0.6)"""
    d = min(math.hypot(x - L.JAKE_LAND[0], y - L.JAKE_LAND[1]) - 1.2, math.hypot(x - L.JAKE_STOP[0], y - L.JAKE_STOP[1]) - 1.0)
    for a, b in JAKE_SEGS: d = min(d, seg_dist((x, y), a, b) - 0.6)
    return d

def arc_dist(x, y):
    """< 0 inside the band where the gorillas sit (radius 2.0-4.0 round ARC_C, angles 125-305 deg) and 1 m round each slot"""
    dx, dy = x - L.ARC_C[0], y - L.ARC_C[1]; r = math.hypot(dx, dy)
    ang = math.degrees(math.atan2(dy, dx)) % 360.0
    da = max(0.0, 125.0 - ang, ang - 305.0) * math.pi / 180.0 * r
    d = max(abs(r - 3.0) - 1.0, da)
    for p in SLOTS.values(): d = min(d, math.dist((x, y), p) - 1.0)
    return d

def free(x, y, r=0.0, corridor=0.9):
    """True if a thing of radius r at (x,y) keeps out of every clear zone: Jake's landing/run/stop/stroll, the gorilla arc,
    the gorillas' approach corridors (half width 0.9), the doorway approach and the wall base"""
    if x > L.WALL_X - 0.3 - r: return False
    if math.hypot(x - L.ARC_C[0], y - L.ARC_C[1]) < 4.6 + r: return False
    if math.hypot(x - L.JAKE_LAND[0], y - L.JAKE_LAND[1]) < 2.4 + r: return False
    if any(seg_dist((x, y), a, b) < 1.2 + r for a, b in JAKE_SEGS): return False
    if x > -2.2 - r and L.GATE_Y[0] - 1.6 - r < y < L.GATE_Y[1] + 1.6 + r: return False
    return all(seg_dist((x, y), a, b) > corridor + r for a, b in G_SEGS)

# ---------------------------------------------------------------- ground height
MOUNDS = [(-11.0, 6.5, 4.5, 0.55), (-10.0, -6.0, 3.5, 0.35), (-9.5, 15.0, 5.0, 0.7)]
def h(x, y):
    """ground height. z=0 everywhere the characters move (x>-9 and -18<y<10); gentle mounds and rise elsewhere"""
    z = 0.0
    for cx, cy, r, hh in MOUNDS:
        d = math.hypot(x - cx, y - cy)
        if d < r: z += hh * 0.5 * (1 + math.cos(math.pi * d / r))
    z += 0.12 * max(0.0, -y - 22.5) + 0.10 * max(0.0, -x - 21.0)        # land rises gently beyond the fence
    if x > -9.0 and -18.0 < y < 10.0: z = 0.0
    return z

# ---------------------------------------------------------------- world + sun
def sky_and_sun():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('bz_sky'); w.use_nodes = True; nt = w.node_tree
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    sky.sun_disc = False; sky.sun_elevation = math.radians(SUN_ELEV); sky.sun_rotation = math.radians(SUN_AZ - 90.0)
    sky.altitude = 200.0; sky.air_density = 1.0; sky.dust_density = 0.6; sky.ozone_density = 1.0
    bg = nt.nodes['Background']; bg.inputs['Strength'].default_value = 0.17   # v2 brighter sky fill
    nt.links.new(sky.outputs[0], bg.inputs[0]); sc.world = w
    sun = link(bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')))
    sun.data.energy = 4.6; sun.data.angle = math.radians(0.8); sun.data.color = (1.0, 0.955, 0.89)
    el, az = math.radians(SUN_ELEV), math.radians(SUN_AZ)
    to_sun = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    sun.rotation_euler = (-to_sun).to_track_quat('-Z', 'Y').to_euler()
    sun.location = (0, 0, 20)
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast'   # v2: more open shadows so faces read
    sc.view_settings.exposure = 0.15
    return sun, w

# ---------------------------------------------------------------- ground (mesh + dirt/grass maps + material)
def ground():
    X0, X1, Y0, Y1, STEP = -48.0, 1.6, -48.0, 30.0, 0.33
    nx, ny = int((X1 - X0) / STEP), int((Y1 - Y0) / STEP)
    bm = bmesh.new(); verts = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = X0 + i * (X1 - X0) / nx, Y0 + j * (Y1 - Y0) / ny
            verts.append(bm.verts.new((x, y, h(x, y))))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            bm.faces.new((verts[a], verts[a + 1], verts[a + nx + 2], verts[a + nx + 1]))
    me = bpy.data.meshes.new('ground'); bm.to_mesh(me); bm.free()
    g = link(bpy.data.objects.new('ground', me))
    for p in me.polygons: p.use_smooth = True
    # per-vertex maps: dirt (bare trampled soil), grass density, grass height
    dirt = me.attributes.new('dirt', 'FLOAT', 'POINT'); gw = me.attributes.new('grass_w', 'FLOAT', 'POINT')
    gh = me.attributes.new('grass_h', 'FLOAT', 'POINT')
    me.attributes.new('trample', 'FLOAT', 'POINT'); me.attributes.new('grass_s', 'FLOAT', 'POINT')
    A = me.attributes; dirt, gw, gh, tra, gsc = A['dirt'], A['grass_w'], A['grass_h'], A['trample'], A['grass_s']   # re-fetch: new layers move the old ones
    for k, v in enumerate(me.vertices):
        x, y = v.co.x, v.co.y
        n = noise.noise(Vector((x * 0.16, y * 0.16, 1.7))) + 0.45 * noise.noise(Vector((x * 0.5, y * 0.5, 4.1)))
        d = smoothstep(0.30, 0.55, n)                                     # scattered bare patches
        ne = 0.5 + 0.5 * noise.noise(Vector((x * 0.9, y * 0.9, 7.7)))      # ragged, natural zone edges (outward only)
        # Jake's zones: grass trampled flat (blades <= 1.5 cm). Dilated 0.38 m so the 0.33 m mesh interpolation never lets
        # taller grass into the zone itself.
        t = 1.0 - smoothstep(0.0, 0.35, trample_dist(x, y) - 0.38 - 0.25 * ne)
        a = 1.0 - smoothstep(0.0, 0.6, arc_dist(x, y) - 0.5 - 0.25 * ne)    # gorilla arc: short grass (<= 4 cm)
        d = max(d, 0.32 * a * smoothstep(0.1, 0.5, n + 0.35))             # a little worn soil where the gorillas sit
        d = max(d, smoothstep(0.45, 0.95, x) * (0.75 + 0.25 * noise.noise(Vector((x, y * 0.7, 9.0)))))   # worn strip along the wall base
        tr = min(seg_dist((x, y), a_, b_) for a_, b_ in TRAILS) + 0.25 * noise.noise(Vector((x * 0.8, y * 0.8, 3.3)))
        d = max(d, 0.85 * (1 - smoothstep(0.15, 0.55, tr)))                # worn trails toward the trees
        d = max(0.0, min(1.0, d))
        dirt.data[k].value = d; tra.data[k].value = t
        w_ = (1.0 - smoothstep(0.3, 0.6, d)) * (1.0 + 0.3 * t)             # dense flattened 2 cm stubble where trampled
        if x > 0.75: w_ = 0.0
        if y < -22.4 or x < -40: w_ *= 0.45
        # level of detail (render speed): full density where the cameras work, thinner but bigger clumps far away
        da = min(seg_dist((x, y), p, q) for p, q in ACTION)
        f = 1.0 - 0.4 * smoothstep(4.0, 12.0, da) - 0.25 * smoothstep(12.0, 24.0, da) - 0.15 * smoothstep(24.0, 36.0, da)
        if y < -17.5: f *= 0.7                                             # under the tree line shrubs hide the ground
        gw.data[k].value = w_ * f
        gsc.data[k].value = 1.0 + 0.5 * (1.0 - f)                          # bigger clumps keep the far carpet closed
        rr = min(math.hypot(x - L.ARC_C[0], y - L.ARC_C[1]), math.hypot(x - L.JAKE_LAND[0], y - L.JAKE_LAND[1]))
        hh = 0.45 + 0.55 * smoothstep(3.0, 8.0, rr)                       # shortish (grazed) grass round the action
        if y < -12.5: hh *= 1.0 + 0.35 * smoothstep(-12.5, -15.0, y)       # longer under the trees
        hh = hh * (1 - a) + min(hh, 0.13) * a                              # 0.22 m clump * 1.35 max * 0.13 = 3.9 cm
        hh = hh * (1 - t) + 0.065 * t                                      # 0.22 * 1.35 * 0.065 = 1.9 cm stubble
        gh.data[k].value = hh
    # material: grass soil base + bare dirt (Poly Haven forest_leaves_02 detail) by the 'dirt' map
    m, nt, b = new_mat('bz_ground')
    tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.33, 0.33, 0.33)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    def tex(suf, nc):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(f'{SGSET}/forest_leaves_02_{suf}.jpg', nc); nt.links.new(mp.outputs[0], n.inputs[0]); return n
    dif, rou, nor = tex('diff', False), tex('rough', True), tex('nor', True)
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'dirt'
    nz = node(nt, 'ShaderNodeTexNoise', Scale=2.5, Detail=8.0, Roughness=0.6); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    soil = mixc(nt, dif.outputs[0], (0.30, 0.22, 0.14), 0.7, 'MULTIPLY')            # dry brown soil with leaf litter
    soil = mixc(nt, soil, (0.16, 0.115, 0.07), nz.outputs['Fac'], 'MIX')
    grass_base = mixc(nt, (0.028, 0.05, 0.012), (0.06, 0.075, 0.02), nz.outputs['Fac'])  # green-brown soil under the blades
    gb = mixc(nt, grass_base, dif.outputs[0], 0.12, 'OVERLAY')
    nb = math_(nt, 'MULTIPLY', at.outputs['Fac'], 1.0)
    edge = node(nt, 'ShaderNodeTexNoise', Scale=9.0, Detail=6.0); nt.links.new(tc.outputs['Object'], edge.inputs['Vector'])
    f = math_(nt, 'ADD', nb, math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', edge.outputs['Fac'], 0.5), 0.6))
    f = math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', f, 0.38), 4.0, clamp=True)
    base = mixc(nt, gb, soil, f)
    # trampled zone: blades pressed flat (green + yellowed streaks) with soil showing through, ragged edge
    tat = nt.nodes.new('ShaderNodeAttribute'); tat.attribute_name = 'trample'
    smp = node(nt, 'ShaderNodeMapping'); smp.inputs['Scale'].default_value = (1.0, 2.5, 1.0)
    nt.links.new(tc.outputs['Object'], smp.inputs[0])
    stk = node(nt, 'ShaderNodeTexNoise', Scale=7.0, Detail=8.0, Roughness=0.65); nt.links.new(smp.outputs[0], stk.inputs['Vector'])
    flat = mixc(nt, (0.04, 0.06, 0.016), (0.12, 0.115, 0.05), math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', stk.outputs['Fac'], 0.45), 2.5, clamp=True))
    flat = mixc(nt, flat, dif.outputs[0], 0.15, 'OVERLAY')
    flat = mixc(nt, flat, soil, math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', nz.outputs['Fac'], 0.5), 2.0, clamp=True))
    tf = math_(nt, 'ADD', tat.outputs['Fac'], math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', edge.outputs['Fac'], 0.5), 0.8))
    tf = math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', tf, 0.25), 2.2, clamp=True)
    nt.links.new(mixc(nt, base, flat, tf), b.inputs['Base Color'])
    nt.links.new(rou.outputs[0], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.8
    nt.links.new(nor.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    b.inputs['Specular IOR Level'].default_value = 0.3
    me.materials.append(m)
    return g

# ---------------------------------------------------------------- grass (instanced blade clumps, geometry nodes)
def grass_clump(name, seed, blades=14):
    random.seed(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); SEG = 4
    for k in range(blades):
        a = random.uniform(0, 2 * math.pi); r0 = random.uniform(0, 0.05)
        base = Vector((r0 * math.cos(a), r0 * math.sin(a), -0.01))
        H = 0.22 * random.uniform(0.45, 1.0); W = random.uniform(0.0045, 0.0075)
        lean = random.uniform(0.15, 0.55); d = Vector((math.cos(a + random.uniform(-0.6, 0.6)), math.sin(a + random.uniform(-0.6, 0.6)), 0))
        side = Vector((-d.y, d.x, 0)); twist = random.uniform(-0.4, 0.4)
        rows = []
        for s in range(SEG + 1):
            t = s / SEG; c = base + d * (lean * H * t * t) + Vector((0, 0, H * t * (1 - 0.25 * lean * t)))
            sd = (side * math.cos(twist * t) + d * math.sin(twist * t)) * (W * (1 - t ** 1.6) * 0.5 + 0.0002)
            rows.append((bm.verts.new(c - sd), bm.verts.new(c + sd), t))
        for s in range(SEG):
            (a0, b0, t0), (a1, b1, t1) = rows[s], rows[s + 1]
            f = bm.faces.new((a0, b0, b1, a1))
            for lp, uvv in zip(f.loops, ((0, t0), (1, t0), (1, t1), (0, t1))): lp[uv].uv = uvv
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return bpy.data.objects.new(name, me)

def grass_material():
    m, nt, b = new_mat('bz_grass')
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    col = ramp(nt, oi.outputs['Random'], [(0.0, (0.055, 0.12, 0.022)), (0.45, (0.09, 0.17, 0.03)), (0.75, (0.16, 0.2, 0.05)),
                                         (0.9, (0.25, 0.24, 0.09)), (1.0, (0.36, 0.31, 0.15))])
    uvn = nt.nodes.new('ShaderNodeUVMap'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uvn.outputs[0], sep.inputs[0])
    dark = mixc(nt, (0.35, 0.35, 0.35), (1, 1, 1), math_(nt, 'POWER', sep.outputs['Y'], 0.6))
    base = mixc(nt, col.outputs[0], dark, 1.0, 'MULTIPLY')
    nt.links.new(base, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.55; b.inputs['Specular IOR Level'].default_value = 0.35
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(mixc(nt, base, (1.3, 1.4, 0.8), 1.0, 'MULTIPLY'), tr.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.28
    out = nt.nodes['Material Output']
    nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m

def grass(ground_obj, density=110.0):
    lib = hidden_coll('bz_grass_lib'); gm = grass_material()
    for i in range(4):
        o = grass_clump(f'grass_clump_{i}', 11 + i, blades=30 + 5 * i); lib.objects.link(o); o.data.materials.append(gm)
    ng = bpy.data.node_groups.new('bz_grass_scatter', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; Lk = ng.links.new
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    dist = N.new('GeometryNodeDistributePointsOnFaces'); dist.distribute_method = 'RANDOM'; dist.inputs['Seed'].default_value = 3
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
    rs = N.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'; rs.inputs[2].default_value = 0.65; rs.inputs[3].default_value = 1.35
    sm = N.new('ShaderNodeMath'); sm.operation = 'MULTIPLY'
    Lk(rs.outputs[1], sm.inputs[0]); Lk(ah.outputs['Attribute'], sm.inputs[1])
    Lk(dist.outputs['Points'], iop.inputs['Points']); Lk(ci.outputs[0], iop.inputs['Instance'])
    asz = N.new('GeometryNodeInputNamedAttribute'); asz.data_type = 'FLOAT'; asz.inputs['Name'].default_value = 'grass_s'
    sm2 = N.new('ShaderNodeMath'); sm2.operation = 'MULTIPLY'; Lk(sm.outputs[0], sm2.inputs[0]); Lk(asz.outputs['Attribute'], sm2.inputs[1])
    Lk(ri.outputs[2], iop.inputs['Instance Index']); Lk(rr.outputs[0], iop.inputs['Rotation']); Lk(sm2.outputs[0], iop.inputs['Scale'])
    j = N.new('GeometryNodeJoinGeometry'); Lk(gi.outputs[0], j.inputs[0]); Lk(iop.outputs[0], j.inputs[0]); Lk(j.outputs[0], go.inputs[0])
    md = ground_obj.modifiers.new('grass', 'NODES'); md.node_group = ng
    return lib

# ---------------------------------------------------------------- concrete wall, coping, walkway, railing
def bevel_box(name, x0, x1, y0, y1, z0, z1, bev=0.02, segs=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 if v.co.x < 0 else x1; v.co.y = y0 if v.co.y < 0 else y1; v.co.z = z0 if v.co.z < 0 else z1
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me))
    if bev:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bev; b.segments = segs; b.limit_method = 'ANGLE'
    return o

def concrete_material(name='bz_concrete', grime=True):
    m, nt, b = new_mat(name)
    tc = node(nt, 'ShaderNodeTexCoord'); P = tc.outputs['Object']
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(P, sep.inputs[0])
    Y, Z = sep.outputs['Y'], sep.outputs['Z']
    big = node(nt, 'ShaderNodeTexNoise', Scale=0.45, Detail=4.0, Roughness=0.55); nt.links.new(P, big.inputs['Vector'])
    mid = node(nt, 'ShaderNodeTexNoise', Scale=4.0, Detail=10.0, Roughness=0.6); nt.links.new(P, mid.inputs['Vector'])
    fine = node(nt, 'ShaderNodeTexNoise', Scale=60.0, Detail=6.0, Roughness=0.7); nt.links.new(P, fine.inputs['Vector'])
    col = mixc(nt, (0.19, 0.182, 0.165), (0.30, 0.29, 0.265), big.outputs['Fac'])
    cb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(math_(nt, 'ADD', Y, 25.0), cb.inputs[0]); nt.links.new(Z, cb.inputs[1])
    pb = nt.nodes.new('ShaderNodeTexBrick'); pb.offset = 0.0; pb.inputs['Scale'].default_value = 1.0
    pb.inputs['Brick Width'].default_value = 6.0; pb.inputs['Row Height'].default_value = 1.2; pb.inputs['Mortar Size'].default_value = 0.0
    pb.inputs['Bias'].default_value = 0.0; pb.inputs['Color1'].default_value = (0.74, 0.74, 0.73, 1); pb.inputs['Color2'].default_value = (1.15, 1.13, 1.08, 1)
    nt.links.new(cb.outputs[0], pb.inputs['Vector'])
    col = mixc(nt, col, pb.outputs['Color'], 1.0, 'MULTIPLY')
    col = mixc(nt, col, (0.15, 0.145, 0.135), math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', mid.outputs['Fac'], 0.45), 0.9, clamp=True))
    col = mixc(nt, col, fine.outputs['Color'], 0.08, 'OVERLAY')
    # horizontal pour/lift lines every 1.2 m and vertical expansion joints every 6 m
    lift = math_(nt, 'PINGPONG', Z, 0.6)                                   # 0 at each 1.2 m line
    liftl = math_(nt, 'LESS_THAN', lift, 0.006)
    jy = math_(nt, 'PINGPONG', math_(nt, 'ADD', Y, 25.0), 3.0)
    joint = math_(nt, 'LESS_THAN', jy, 0.008)
    # form-tie holes: grid 0.9 m (y) x 0.6 m (z), 12 mm round
    fy = math_(nt, 'SUBTRACT', math_(nt, 'FRACT', math_(nt, 'DIVIDE', math_(nt, 'ADD', Y, 0.45), 0.9)), 0.5)
    fz = math_(nt, 'SUBTRACT', math_(nt, 'FRACT', math_(nt, 'DIVIDE', math_(nt, 'ADD', Z, 0.3), 0.6)), 0.5)
    rad = math_(nt, 'SQRT', math_(nt, 'ADD', math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', fy, fy), 0.81), math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', fz, fz), 0.36)))
    hole = math_(nt, 'LESS_THAN', rad, 0.011)
    dark = math_(nt, 'MAXIMUM', math_(nt, 'MAXIMUM', liftl, joint), hole)
    col = mixc(nt, col, (0.07, 0.068, 0.064), math_(nt, 'MULTIPLY', dark, 0.85))
    if grime:
        # rain streaks running down from the coping, strongest near the top
        st = nt.nodes.new('ShaderNodeTexNoise'); st.inputs['Scale'].default_value = 1.0; st.inputs['Detail'].default_value = 6.0
        sc = nt.nodes.new('ShaderNodeMapping'); sc.inputs['Scale'].default_value = (9.0, 9.0, 0.35); nt.links.new(P, sc.inputs[0]); nt.links.new(sc.outputs[0], st.inputs['Vector'])
        streak = math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', st.outputs['Fac'], 0.47), 3.0, clamp=True)
        topf = math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', Z, 0.6), 0.45, clamp=True)
        col = mixc(nt, col, (0.10, 0.098, 0.09), math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', streak, topf), 0.75))
        # damp soil splash + algae along the base (0-0.7 m)
        mo = node(nt, 'ShaderNodeTexNoise', Scale=3.0, Detail=8.0); nt.links.new(P, mo.inputs['Vector'])
        basef = math_(nt, 'SUBTRACT', 1.0, math_(nt, 'MULTIPLY', math_(nt, 'ADD', Z, math_(nt, 'MULTIPLY', mo.outputs['Fac'], 0.5)), 1.4), clamp=True)
        col = mixc(nt, col, (0.075, 0.07, 0.045), math_(nt, 'MULTIPLY', basef, 0.8))
    nt.links.new(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.9; b.inputs['Specular IOR Level'].default_value = 0.35
    hgt = math_(nt, 'ADD', math_(nt, 'MULTIPLY', fine.outputs['Fac'], 0.6), math_(nt, 'MULTIPLY', mid.outputs['Fac'], 0.4))
    hgt = math_(nt, 'SUBTRACT', hgt, math_(nt, 'MULTIPLY', dark, 0.8))
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.004
    nt.links.new(hgt, bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

def paving_material():
    m, nt, b = new_mat('bz_paving')
    tc = node(nt, 'ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1.0; br.inputs['Mortar Size'].default_value = 0.004
    br.inputs['Brick Width'].default_value = 0.6; br.inputs['Row Height'].default_value = 0.3; br.offset = 0.5
    br.inputs['Color1'].default_value = (0.2, 0.19, 0.175, 1); br.inputs['Color2'].default_value = (0.25, 0.24, 0.22, 1)
    br.inputs['Mortar'].default_value = (0.08, 0.075, 0.07, 1)
    nz = node(nt, 'ShaderNodeTexNoise', Scale=25.0, Detail=8.0)
    nt.links.new(tc.outputs['Object'], br.inputs['Vector']); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nt.links.new(mixc(nt, br.outputs['Color'], nz.outputs['Color'], 0.15, 'OVERLAY'), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.3
    nt.links.new(br.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

def steel_material():
    m, nt, b = new_mat('bz_railing_steel')
    nz = node(nt, 'ShaderNodeTexNoise', Scale=40.0, Detail=6.0)
    nt.links.new(mixc(nt, (0.035, 0.038, 0.04), (0.06, 0.062, 0.064), nz.outputs['Fac']), b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 0.75; b.inputs['Roughness'].default_value = 0.42
    rr = math_(nt, 'ADD', 0.34, math_(nt, 'MULTIPLY', nz.outputs['Fac'], 0.16)); nt.links.new(rr, b.inputs['Roughness'])
    return m

def tube(name, p0, p1, r, verts=20, cap=True):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=cap, segments=verts, radius1=r, radius2=r, depth=d.length)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me)); o.location = (p0 + p1) / 2
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    if cap:
        bv = o.modifiers.new('bev', 'BEVEL'); bv.width = r * 0.25; bv.segments = 2; bv.limit_method = 'ANGLE'
    return o

def wall_and_railing():
    Y0, Y1 = -25.0, 25.0; T = L.WALL_TOP
    conc = concrete_material(); cap_m = concrete_material('bz_coping', grime=False)
    WX, (gy0, gy1) = L.WALL_X, L.GATE_Y
    wall = boxes_obj('wall', [(WX, WX + 0.45, Y0, gy0, -0.4, T - 0.16), (WX, WX + 0.45, gy1, Y1, -0.4, T - 0.16),
                              (WX, WX + 0.45, gy0, gy1, DOOR_H, T - 0.16)])          # doorway 1.2 x 2.1 m, lintel above
    wall.data.materials.append(conc)
    cap = bevel_box('wall_cap', L.WALL_X, L.WALL_X + 0.45, Y0, Y1, T - 0.16, T, bev=0.018, segs=3)   # flush with the face
    cap.data.materials.append(cap_m)
    walk = bevel_box('walkway', L.WALL_X + 0.45, L.WALL_X + 7.0, Y0, Y1, T - 0.6, T - 0.005, bev=0.0)
    walk.data.materials.append(paving_material())
    steel = steel_material(); rail = []
    RX = L.WALL_X + 0.17; R = 0.0242; HT = 1.05
    y = Y0 + 0.4
    while y < Y1:
        p = tube(f'rail_post', (RX, y, T + 0.008), (RX, y, T + HT - R), R); rail.append(p)
        bp = bevel_box('rail_base', RX - 0.065, RX + 0.065, y - 0.065, y + 0.065, T, T + 0.008, bev=0.003, segs=2); rail.append(bp)
        for dx, dy in ((-0.045, -0.045), (0.045, -0.045), (-0.045, 0.045), (0.045, 0.045)):   # anchor bolts
            bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=5, radius=0.009, location=(RX + dx, y + dy, T + 0.008))
            bo = bpy.context.object; bo.scale.z = 0.6; bo.name = 'rail_bolt'; rail.append(bo)
        y += 1.8
    rail.append(tube('rail_top', (RX, Y0 + 0.1, T + HT - R), (RX, Y1 - 0.1, T + HT - R), R))
    rail.append(tube('rail_mid', (RX, Y0 + 0.1, T + 0.52), (RX, Y1 - 0.1, T + 0.52), 0.017))
    for o in rail:
        o.data.materials.clear(); o.data.materials.append(steel)
    return wall, cap, walk, rail

# ---------------------------------------------------------------- keepers' service doorway: steel frame, open door, passage
DOOR_H = 2.1
def boxes_obj(name, boxes, bev=0.0, segs=2):
    """one mesh object (origin at the world origin) made of several axis-aligned boxes (x0,x1,y0,y1,z0,z1)"""
    bm = bmesh.new()
    for x0, x1, y0, y1, z0, z1 in boxes:
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r['verts']:
            v.co.x = x0 if v.co.x < 0 else x1; v.co.y = y0 if v.co.y < 0 else y1; v.co.z = z0 if v.co.z < 0 else z1
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me))
    if bev:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bev; b.segments = segs; b.limit_method = 'ANGLE'
    return o

def paint_material(name, col, wear=1.0):
    """painted steel, slightly worn: uneven sun-faded paint, chips to bare steel, rust + grime toward the floor"""
    m, nt, b = new_mat(name)
    tc = node(nt, 'ShaderNodeTexCoord'); P = tc.outputs['Object']
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(P, sep.inputs[0]); Z = sep.outputs['Z']
    big = node(nt, 'ShaderNodeTexNoise', Scale=1.6, Detail=6.0, Roughness=0.6); nt.links.new(P, big.inputs['Vector'])
    chip = node(nt, 'ShaderNodeTexNoise', Scale=11.0, Detail=12.0, Roughness=0.72); nt.links.new(P, chip.inputs['Vector'])
    fine = node(nt, 'ShaderNodeTexNoise', Scale=140.0, Detail=4.0); nt.links.new(P, fine.inputs['Vector'])
    low = math_(nt, 'SUBTRACT', 1.0, math_(nt, 'MULTIPLY', Z, 2.4), clamp=True)          # 1 at the floor -> 0 at 42 cm
    paint = mixc(nt, col, tuple(min(1.0, c * 1.45) for c in col), math_(nt, 'MULTIPLY', big.outputs['Fac'], 1.2, clamp=True))
    paint = mixc(nt, paint, fine.outputs['Color'], 0.07, 'OVERLAY')
    chipm = math_(nt, 'GREATER_THAN', math_(nt, 'ADD', chip.outputs['Fac'], math_(nt, 'MULTIPLY', low, 0.14 * wear)), 0.69)
    rust = mixc(nt, (0.15, 0.07, 0.03), (0.075, 0.045, 0.028), big.outputs['Fac'])
    metal = mixc(nt, (0.26, 0.26, 0.255), rust, math_(nt, 'MULTIPLY', low, 1.6, clamp=True))
    c = mixc(nt, paint, metal, chipm)
    c = mixc(nt, c, (0.055, 0.045, 0.03), math_(nt, 'MULTIPLY', low, math_(nt, 'MULTIPLY', big.outputs['Fac'], 0.85)))   # soil splash
    nt.links.new(c, b.inputs['Base Color'])
    nt.links.new(math_(nt, 'MULTIPLY', chipm, math_(nt, 'SUBTRACT', 1.0, low)), b.inputs['Metallic'])
    nt.links.new(math_(nt, 'ADD', math_(nt, 'ADD', 0.46, math_(nt, 'MULTIPLY', big.outputs['Fac'], 0.12)), math_(nt, 'MULTIPLY', low, 0.3)), b.inputs['Roughness'])
    hgt = math_(nt, 'ADD', math_(nt, 'MULTIPLY', chipm, -1.0), math_(nt, 'MULTIPLY', fine.outputs['Fac'], 0.15))
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.4; bp.inputs['Distance'].default_value = 0.0006
    nt.links.new(hgt, bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

def stainless_material():
    m, nt, b = new_mat('bz_stainless')
    nz = node(nt, 'ShaderNodeTexNoise', Scale=30.0, Detail=8.0)
    nt.links.new(mixc(nt, (0.42, 0.42, 0.41), (0.55, 0.55, 0.54), nz.outputs['Fac']), b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.32
    return m

def door_leaf(name, at, rot, W, H, paint, steel, handle=True, hinges=True):
    """steel door leaf hung on a vertical hinge axis at `at` (x,y), rotated `rot` about Z. Local: leaf along +Y
    (0.035..0.035+W), 50 mm thick along +X (0.005..0.055); the +X face carries the lever handle and kick plate."""
    root = link(bpy.data.objects.new(name, None)); root.location = (at[0], at[1], 0.0); root.rotation_euler[2] = rot
    parts = []
    leaf = bevel_box(name + '_leaf', 0.005, 0.055, 0.035, 0.035 + W, 0.015, 0.015 + H, bev=0.004, segs=2)
    leaf.data.materials.append(paint); parts.append(leaf)
    st = []
    if handle:
        yh, zh = 0.035 + W - 0.075, 1.02
        st.append(bevel_box(name + '_plate', 0.055, 0.062, yh - 0.027, yh + 0.027, zh - 0.175, zh + 0.055, bev=0.003, segs=2))
        st.append(tube(name + '_rose', (0.0615, yh, zh), (0.074, yh, zh), 0.021))
        st.append(tube(name + '_neck', (0.073, yh, zh), (0.118, yh, zh), 0.0095))
        st.append(tube(name + '_lever', (0.109, yh + 0.008, zh), (0.109, yh - 0.128, zh), 0.0105))
        st.append(tube(name + '_lock', (0.0615, yh, zh - 0.12), (0.067, yh, zh - 0.12), 0.0135))
        st.append(bevel_box(name + '_kick', 0.055, 0.0565, 0.055, 0.035 + W - 0.02, 0.04, 0.30, bev=0.0007, segs=1))
    if hinges:
        for zc in (0.24, 1.05, 1.86):
            st.append(tube(name + '_knuckle', (0, 0, zc - 0.065), (0, 0, zc + 0.065), 0.012))
            st.append(bevel_box(name + '_hplate', 0.0008, 0.005, 0.0, 0.105, zc - 0.06, zc + 0.06, bev=0.001, segs=1))
    for o in st:
        o.data.materials.clear(); o.data.materials.append(steel); parts.append(o)
    for o in parts: o.parent = root
    return root, parts

def doorway_and_passage(conc):
    """steel frame lining the opening, the door standing open ~176 deg into the enclosure flat along the wall face (on a
    rubber door stop), a dim 3.4 m concrete service passage behind with a bulkhead lamp and a closed steel door at its end"""
    WX, (gy0, gy1) = L.WALL_X, L.GATE_Y; D = 0.45; H = DOOR_H
    green = paint_material('bz_door_paint', (0.020, 0.052, 0.036)); grey = paint_material('bz_door_paint_grey', (0.11, 0.115, 0.115), wear=0.5)
    steel = stainless_material()
    F, C = 0.06, 0.07                     # frame jamb width, face casing width
    frame = boxes_obj('door_frame', [
        (WX - 0.02, WX + D, gy0, gy0 + F, 0.0, H - F), (WX - 0.02, WX + D, gy1 - F, gy1, 0.0, H - F), (WX - 0.02, WX + D, gy0, gy1, H - F, H),
        (WX - 0.02, WX, gy0 - C, gy0, 0.0, H), (WX - 0.02, WX, gy1, gy1 + C, 0.0, H), (WX - 0.02, WX, gy0 - C, gy1 + C, H, H + C)],
        bev=0.003, segs=2)
    frame.data.materials.append(green)
    W = (gy1 - gy0) - 2 * F - 0.01; hx, hy = WX - 0.032, gy0 + F - 0.035
    rot = math.radians(90.0 + 86.0)       # swung open into the enclosure, lying back along the wall face
    door, dparts = door_leaf('service_door', (hx, hy), rot, W, H - F - 0.025, green, steel)
    hw = []
    for zc in (0.24, 1.05, 1.86):        # hinge leaves screwed to the frame face
        hw.append(bevel_box('hinge_fplate', WX - 0.024, WX - 0.02, hy - 0.04, hy + 0.012, zc - 0.06, zc + 0.06, bev=0.001, segs=1))
    # rubber-tipped door stop on the wall where the open leaf rests
    ca, sa = math.cos(rot), math.sin(rot); ly = 0.035 + W - 0.06
    px, py = hx + 0.005 * ca - ly * sa, hy + 0.005 * sa + ly * ca
    zst = 0.9
    hw.append(tube('door_stop_base', (WX + 0.001, py, zst), (WX - 0.012, py, zst), 0.03))
    hw.append(tube('door_stop_stem', (WX - 0.011, py, zst), (px + 0.03, py, zst), 0.013))
    for o in hw: o.data.materials.clear(); o.data.materials.append(steel)
    rub, _, rb = new_mat('bz_rubber'); rb.inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1); rb.inputs['Roughness'].default_value = 0.75
    tip = tube('door_stop_tip', (px + 0.031, py, zst), (px + 0.0015 + 0.024 * abs(math.tan(rot)), py, zst), 0.022)
    tip.data.materials.append(rub); hw.append(tip)
    # threshold + passage (floor, side walls, ceiling under the walkway, back wall)
    X1 = WX + D + 3.4
    thr = boxes_obj('door_threshold', [(WX - 0.01, WX + D, gy0 + F, gy1 - F, -0.2, 0.012)], bev=0.004, segs=2)
    floor = boxes_obj('passage_floor', [(WX + D, X1 + 0.25, gy0 - 0.4, gy1 + 0.4, -0.3, 0.012)])
    walls = boxes_obj('passage_walls', [(WX + D, X1, gy0 - 0.4, gy0, 0.0, 2.34), (WX + D, X1, gy1, gy1 + 0.4, 0.0, 2.34),
                                        (X1, X1 + 0.25, gy0 - 0.4, gy1 + 0.4, 0.0, 2.34), (WX + D, X1 + 0.25, gy0 - 0.4, gy1 + 0.4, 2.34, L.WALL_TOP - 0.6)])
    pc = concrete_material('bz_passage_concrete', grime=True)
    for o in (thr, floor, walls): o.data.materials.append(pc if o is not thr else conc)
    # bulkhead lamp on the far side wall, dim warm light
    lx = X1 - 0.7
    base = boxes_obj('bulkhead_base', [(lx - 0.13, lx + 0.13, gy1 - 0.06, gy1, 1.9, 2.06)], bev=0.022, segs=4)
    lens = boxes_obj('bulkhead_lens', [(lx - 0.105, lx + 0.105, gy1 - 0.085, gy1 - 0.05, 1.92, 2.04)], bev=0.015, segs=4)
    bm_, bnt, bb = new_mat('bz_bulkhead'); bb.inputs['Base Color'].default_value = (0.05, 0.05, 0.05, 1); bb.inputs['Roughness'].default_value = 0.5
    base.data.materials.append(bm_)
    lm, lnt, lb = new_mat('bz_bulkhead_lens'); lb.inputs['Base Color'].default_value = (0.9, 0.85, 0.75, 1)
    lb.inputs['Emission Color'].default_value = (1.0, 0.82, 0.6, 1); lb.inputs['Emission Strength'].default_value = 4.0
    lens.data.materials.append(lm)
    lamp = link(bpy.data.objects.new('passage_light', bpy.data.lights.new('passage_light', 'POINT')))
    lamp.data.energy = 18.0; lamp.data.color = (1.0, 0.8, 0.58); lamp.data.shadow_soft_size = 0.08
    lamp.location = (lx, gy1 - 0.16, 1.98)
    lamp.visible_camera = False; lamp.visible_glossy = False
    # closed grey steel door at the end of the passage (in its frame on the back wall)
    BW = 0.95; byc = 0.5 * (gy0 + gy1)
    bframe = boxes_obj('back_door_frame', [(X1 - 0.05, X1, byc - BW / 2 - 0.07, byc - BW / 2, 0.0, 2.04),
                                           (X1 - 0.05, X1, byc + BW / 2, byc + BW / 2 + 0.07, 0.0, 2.04),
                                           (X1 - 0.05, X1, byc - BW / 2 - 0.07, byc + BW / 2 + 0.07, 2.04, 2.1)], bev=0.003)
    bframe.data.materials.append(grey)
    bdoor, bparts = door_leaf('back_door', (X1 + 0.005, byc + (BW - 0.01) / 2 + 0.035), math.pi, BW - 0.01, 2.02, grey, steel, hinges=False)
    return dict(door=door, door_parts=dparts, frame=frame, hardware=hw, threshold=thr, passage=[floor, walls, base, lens, bframe] + bparts,
                lamp=lamp, back_door=bdoor)

# ---------------------------------------------------------------- model libraries (baked to origin, instanced)
def _bake(objs, cname, base_mode='min', norm_h=None):
    """copy meshes with world transforms applied into a hidden collection, the base centred at the origin"""
    c = hidden_coll(cname); pts = []
    for o in objs:
        pts += [o.matrix_world @ v.co for v in o.data.vertices]
    zmin = min(p.z for p in pts); zmax = max(p.z for p in pts)
    low = [p for p in pts if p.z < zmin + 0.06 * (zmax - zmin)]
    cx = sum(p.x for p in low) / len(low); cy = sum(p.y for p in low) / len(low)
    s = 1.0 / (zmax - zmin) if norm_h else 1.0
    z0 = zmin if base_mode == 'min' else 0.0
    for o in objs:
        me = o.data.copy(); me.transform(o.matrix_world)
        me.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-cx, -cy, -z0)))
        n = bpy.data.objects.new(o.name + '_lib', me); c.objects.link(n)
    return c

def inst(coll, at, rot=0.0, s=1.0, name=None):
    e = link(bpy.data.objects.new(name or coll.name + '_i', None))
    e.instance_type = 'COLLECTION'; e.instance_collection = coll
    e.location = at; e.rotation_euler[2] = rot; e.scale = (s, s, s)
    return e

def import_ph(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{PH}/{name}/{name}.gltf')
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    return new

def ph_libs():
    libs = {}
    tmp = []
    for name, parts in (('shrub_02', 'abcd'), ('fern_02', 'abcd'), ('calathea_orbifolia_01', 'abcde'), ('pachira_aquatica_01', 'abcd')):
        objs = import_ph(name); tmp += objs; by = {o.name: o for o in objs}
        for k in parts:
            sel = [o for n, o in by.items() if o.type == 'MESH' and n.startswith(name) and n.endswith('_' + k)]
            libs[f'{name}_{k}'] = _bake(sel, f'lib_{name}_{k}', base_mode='zero')
    objs = import_ph('boulder_01'); tmp += objs
    libs['boulder_01'] = _bake([o for o in objs if o.type == 'MESH'], 'lib_boulder_01', base_mode='zero')
    objs = import_ph('rock_moss_set_01'); tmp += objs
    for o in objs:
        if o.type == 'MESH': libs[o.name] = _bake([o], f'lib_{o.name}', base_mode='zero')
    for o in tmp: bpy.data.objects.remove(o, do_unlink=True)
    return libs

def tree_libs():
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=f'{NAT}/jungle_trees/Jungle_Trees.usdz')
    new = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update()
    by = {o.name: o for o in new}
    groups = {'jt4': ['Jungle_Tree_4_0', 'Jungle_Tree_4_1'], 'jt5': ['Jungle_Tree_5_0', 'Jungle_Tree_5_1'],
              'jt6': ['Jungle_Tree_6_0', 'Jungle_Tree_6_1'], 'jt7': ['Jungle_Tree_7_Leaves_0', 'Jungle_Tree_7_Main_0']}
    libs = {}
    for k, names in groups.items():
        objs = [by[n] for n in names]
        bark = [o for o in objs if 'Bark' in o.material_slots[0].material.name]
        # base = the trunk's lowest point; normalise to unit height (scaled per instance)
        pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
        bpts = [o.matrix_world @ v.co for o in bark for v in o.data.vertices]
        zb = min(p.z for p in bpts); zt = max(p.z for p in pts)
        low = [p for p in bpts if p.z < zb + 0.05 * (zt - zb)]
        cx = sum(p.x for p in low) / len(low); cy = sum(p.y for p in low) / len(low)
        c = hidden_coll(f'lib_{k}'); s = 1.0 / (zt - zb)
        for o in objs:
            me = o.data.copy(); me.transform(o.matrix_world)
            me.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-cx, -cy, -zb)))
            n = bpy.data.objects.new(o.name + '_lib', me); c.objects.link(n)
        libs[k] = c
    for m in bpy.data.materials:       # leaf cards: alpha-clip so Cycles renders them crisp and fast
        if m.name.startswith(('Jungle_Tree', 'Palm_Tree', 'Grass_Material')) and m.node_tree:
            m.blend_method = 'CLIP' if hasattr(m, 'blend_method') else None
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED': n.inputs['Roughness'].default_value = 0.6
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    return libs

# ---------------------------------------------------------------- fallen log (built: bark from Poly Haven pachira)
def log_prop(at, rot, length=3.4, r=0.24):
    bm = bmesh.new(); SEG, RING = 24, 18; random.seed(7)
    rings = []
    for i in range(SEG + 1):
        t = i / SEG; x = (t - 0.5) * length
        rr = r * (1.08 - 0.16 * t) * (1 + 0.04 * math.sin(t * 9))
        bend = 0.06 * math.sin(t * math.pi)
        ring = []
        for k in range(RING):
            a = 2 * math.pi * k / RING
            wob = 1 + 0.05 * noise.noise(Vector((t * 6, math.cos(a) * 1.5, math.sin(a) * 1.5)))
            ring.append(bm.verts.new((x, bend + rr * wob * math.cos(a), rr * wob * math.sin(a))))
        rings.append(ring)
    for i in range(SEG):
        for k in range(RING):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % RING], rings[i + 1][(k + 1) % RING], rings[i + 1][k]))
    ends = [bm.faces.new(list(reversed(rings[0]))), bm.faces.new(rings[-1])]
    bmesh.ops.inset_region(bm, faces=ends, thickness=0.03, depth=-0.01)
    me = bpy.data.meshes.new('log'); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new('log', me))
    for p in me.polygons: p.use_smooth = True
    # unwrap: cylindrical projection
    uvl = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = (math.atan2(v.z, v.y) / (2 * math.pi) * 1.6, v.x / 1.0)
    m, nt, b = new_mat('bz_log_bark')
    tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1.0, 1.0)
    nt.links.new(tc.outputs['UV'], mp.inputs[0])
    T = f'{PH}/pachira_aquatica_01/textures/pachira_aquatica_01_bark'
    d = nt.nodes.new('ShaderNodeTexImage'); d.image = img(T + '_diff_1k.jpg'); nt.links.new(mp.outputs[0], d.inputs[0])
    n_ = nt.nodes.new('ShaderNodeTexImage'); n_.image = img(T + '_nor_gl_1k.jpg', True); nt.links.new(mp.outputs[0], n_.inputs[0])
    nt.links.new(mixc(nt, d.outputs[0], (0.55, 0.45, 0.36), 1.0, 'MULTIPLY'), b.inputs['Base Color'])   # weathered brown-grey
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.5
    nt.links.new(n_.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.85
    me.materials.append(m)
    zmin = min(v.co.z for v in me.vertices)
    o.location = (at[0], at[1], h(at[0], at[1]) - zmin - 0.04)      # sunk 4 cm into the soil
    o.rotation_euler[2] = rot
    return o

# ---------------------------------------------------------------- far fence (Poly Haven chainlink)
def far_fence(y=-22.0, x0=-30.0, x1=L.WALL_X):
    objs = import_ph('modular_chainlink_fence'); lib = {o.name: o for o in objs}
    for o in objs: o.hide_render = True; o.hide_viewport = True
    pan, post = lib['modular_chainlink_fence_double'], lib['modular_chainlink_fence_post']
    m = bpy.data.materials['modular_chainlink_fence_wire']; nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    dif = next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'diff' in n.image.name)
    al = nt.nodes.new('ShaderNodeTexImage'); al.image = img(f'{PH}/modular_chainlink_fence/textures/wire_alpha_2k.png', True)
    nt.links.new(dif.inputs['Vector'].links[0].from_socket, al.inputs['Vector']); nt.links.new(al.outputs['Color'], b.inputs['Alpha'])
    root = link(bpy.data.objects.new('far_fence', None)); x = x0
    while x + 1.95 <= x1 + 0.01:
        z = h(x + 1.0, y)
        c = pan.copy(); link(c); c.hide_render = c.hide_viewport = False; c.parent = root
        c.location = pan.location + Vector((x + 1.95, y, z))
        p = post.copy(); link(p); p.hide_render = p.hide_viewport = False; p.parent = root
        p.location = post.location + Vector((x + 1.0, y - 1.0, z))
        x += 1.95
    return root

# ---------------------------------------------------------------- dressing
def dressing(ph, trees):
    random.seed(21); placed = []
    def put(lib, x, y, rot, s, r):
        if not free(x, y, r): return None
        for (px, py, pr) in placed:
            if math.hypot(px - x, py - y) < 0.6 * (pr + r): return None
        placed.append((x, y, r)); return inst(lib, (x, y, h(x, y)), rot, s)
    rocks = []
    # hero rocks: a mossy boulder group left of the ring, a boulder by the wall, rocks at the mound
    for lib, x, y, rot, s, r in ((ph['boulder_01'], -7.6, -4.6, 0.7, 1.35, 1.3), (ph['rock_moss_set_01_rock04'], -9.6, -7.2, 1.9, 1.0, 1.2),
                                 (ph['boulder_01'], -2.7, 9.8, 2.4, 1.1, 1.1), (ph['rock_moss_set_01_rock02'], -10.5, 5.5, 0.3, 1.0, 1.4),
                                 (ph['rock_moss_set_01_rock06'], -6.2, 9.2, 4.0, 0.9, 1.1), (ph['rock_moss_set_01_rock05'], 0.0, -21.0, 0.5, 1.0, 1.0),
                                 (ph['boulder_01'], -11.5, -15.0, 1.1, 1.6, 1.4), (ph['rock_moss_set_01_rock01'], -16.5, -3.0, 1.1, 1.1, 1.8)):
        e = put(lib, x, y, rot, s, r)
        if e: rocks.append(e)
        else: print('ROCK skipped (clear zone/corridor)', lib.name, x, y)
    # tree line: big trees behind y=-17 (in front of the gorillas' end points only where corridors allow), and along x=-14..-20
    tk = list(trees.values()); tree_objs = []
    spots = []
    for i in range(26):
        spots.append((random.uniform(-22, 0.0), random.uniform(-18.5, -21.8)))
    for i in range(12):
        spots.append((random.uniform(-17.5, -21.0), random.uniform(-14, 22)))
    for i in range(22):
        spots.append((random.uniform(-40, 0.0), random.uniform(-24, -36)))   # beyond the fence
    for i in range(12):
        spots.append((random.uniform(-24, -40), random.uniform(-20, 25)))
    for (x, y) in spots:
        if not free(x, y, 0.8): continue
        if any(math.hypot(px - x, py - y) < 3.2 for (px, py, _) in placed): continue
        placed.append((x, y, 1.6))
        H = random.uniform(7.0, 10.0) if y > -23 and x > -16 else random.uniform(10.0, 15.0)
        tree_objs.append(inst(random.choice(tk), (x, y, h(x, y) - 0.15), random.uniform(0, 6.28), H))
    # understorey: shrubs and small trees (pachira) forming the edge of the tree line + clumps around the habitat
    shrubs = [ph[f'shrub_02_{k}'] for k in 'abcd']; pach = [ph[f'pachira_aquatica_01_{k}'] for k in 'cd']
    small = [ph[f'fern_02_{k}'] for k in 'bc'] + [ph[f'calathea_orbifolia_01_{k}'] for k in 'abc']
    for i in range(130):
        x, y = random.uniform(-24, 0.4), random.uniform(-14.0, -22.0)
        if random.random() < 0.45: x, y = random.uniform(-14.0, -21.0), random.uniform(-14, 22)
        if random.random() < 0.55: put(random.choice(shrubs), x, y, random.uniform(0, 6.28), random.uniform(1.1, 1.6), 1.0)
        else: put(random.choice(pach), x, y, random.uniform(0, 6.28), random.uniform(1.8, 2.6), 0.9)
    for i in range(40):     # a row of shrubs along the front edge of the tree line (gaps where the gorillas walk in)
        x = -24.0 + i * 0.65 + random.uniform(-0.2, 0.2); y = random.uniform(-17.2, -19.6)
        if x > 0.3: break
        if random.random() < 0.7: put(random.choice(shrubs), x, y, random.uniform(0, 6.28), random.uniform(1.2, 1.7), 0.9)
        else: put(random.choice(pach), x, y, random.uniform(0, 6.28), random.uniform(2.0, 2.8), 0.8)
    for i in range(55):     # loose clumps around the open habitat (outside clear zone/corridors)
        x, y = random.uniform(-13, 0.2), random.uniform(-13, 14)
        put(random.choice(shrubs + pach + small), x, y, random.uniform(0, 6.28), random.uniform(0.9, 1.4), 0.8)
    for i in range(160):
        x, y = random.uniform(-22, 0.4), random.uniform(-21, 16)
        put(random.choice(small), x, y, random.uniform(0, 6.28), random.uniform(1.0, 1.6), 0.35)
    for e in tree_objs:          # beyond the far fence / far left: camera rays only (render speed; their shadows land on nothing we see)
        if e.location.y < -23.0 or e.location.x < -23.0:
            e.visible_shadow = e.visible_diffuse = e.visible_glossy = e.visible_transmission = False
    print('DRESSING placed', len(placed), 'trees', len(tree_objs))
    return rocks, tree_objs

# ---------------------------------------------------------------- render settings
def render_settings():
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles
    cy.device = 'CPU'; cy.samples = 32; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
    cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.transparent_max_bounces = 8
    cy.volume_bounces = 0; cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.sample_clamp_direct = 0.0; cy.sample_clamp_indirect = 8.0
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.04
    sc.render.use_motion_blur = False
    sc.render.resolution_x, sc.render.resolution_y = 540, 960; sc.render.resolution_percentage = 100
    sc.render.threads_mode = 'AUTO'; sc.render.use_persistent_data = True   # keeps the BVH between frames

# ---------------------------------------------------------------- entry point
def build_set(dense_grass=True):
    render_settings()
    sun, world = sky_and_sun()
    g = ground(); grass(g, density=300.0 if dense_grass else 40.0)
    wall, cap, walk, rail = wall_and_railing()
    dw = doorway_and_passage(bpy.data.materials['bz_concrete'])
    ph = ph_libs(); trees = tree_libs()
    rocks, tree_objs = dressing(ph, trees)
    log = log_prop((-9.8, -1.6), math.radians(68))
    if not free(log.location.x, log.location.y, 1.8): print('WARNING log near a corridor')
    fence = far_fence()
    near = [o for o in rocks if math.dist(o.location[:2], L.ARC_C) < 12.0]
    obstacles = [g, wall, cap, walk, dw['frame'], dw['threshold']] + dw['passage'][:2] + dw['door_parts'] + near + [log]
    return dict(sun=sun, sky_world=world, ground=g, wall=wall, cap=cap, walkway=walk, railing=rail,
                rocks=rocks, trees=tree_objs, log=log, fence=fence, obstacles=obstacles,
                door=dw['door'], door_frame=dw['frame'], threshold=dw['threshold'], passage=dw['passage'],
                passage_light=dw['lamp'], back_door=dw['back_door'])
