"""1912 Paris around the Eiffel Tower (built in code).
Orientation: -Y = south-east (Champ de Mars, Ecole Militaire), +Y = north-west (Seine, Trocadero),
+X = north-east. Tower at the origin. Units: metres."""
import bpy, bmesh, math, random
from mathutils import Vector

HAZE = (0.30, 0.33, 0.37)


# ---------------------------------------------------------------- materials (all with distance haze)
def _haze_wrap(m, haze_dist=4200.0):
    """Mix the surface shader toward the overcast sky colour with camera distance (aerial perspective)."""
    nt = m.node_tree; n = nt.nodes; l = nt.links
    out = n["Material Output"]; surf = out.inputs["Surface"].links[0].from_socket
    cd = n.new("ShaderNodeCameraData")
    div = n.new("ShaderNodeMath"); div.operation = 'DIVIDE'; div.inputs[1].default_value = -haze_dist
    l.new(cd.outputs["View Distance"], div.inputs[0])
    ex = n.new("ShaderNodeMath"); ex.operation = 'EXPONENT'; l.new(div.outputs[0], ex.inputs[0])
    inv = n.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    l.new(ex.outputs[0], inv.inputs[1])
    cl = n.new("ShaderNodeMath"); cl.operation = 'MULTIPLY'; cl.inputs[1].default_value = 0.85; cl.use_clamp = True
    l.new(inv.outputs[0], cl.inputs[0])
    em = n.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*HAZE, 1); em.inputs["Strength"].default_value = 1.0
    mix = n.new("ShaderNodeMixShader")
    l.new(cl.outputs[0], mix.inputs[0]); l.new(surf, mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs["Surface"])
    return m


def _pbsdf(name, col, rough=0.8, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def mat_facade():
    """Cream limestone with rows of tall dark windows (from per-face UVs in metres: u along wall, v height)."""
    m = bpy.data.materials.new("Facade"); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links; b = n["Principled BSDF"]
    uv = n.new("ShaderNodeUVMap")
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(uv.outputs["UV"], sep.inputs[0])

    def wave(socket, period, lo, hi):
        d = n.new("ShaderNodeMath"); d.operation = 'DIVIDE'; d.inputs[1].default_value = period; l.new(socket, d.inputs[0])
        f = n.new("ShaderNodeMath"); f.operation = 'FRACT'; l.new(d.outputs[0], f.inputs[0])
        a = n.new("ShaderNodeMath"); a.operation = 'GREATER_THAN'; a.inputs[1].default_value = lo; l.new(f.outputs[0], a.inputs[0])
        c = n.new("ShaderNodeMath"); c.operation = 'LESS_THAN'; c.inputs[1].default_value = hi; l.new(f.outputs[0], c.inputs[0])
        mm = n.new("ShaderNodeMath"); mm.operation = 'MULTIPLY'; l.new(a.outputs[0], mm.inputs[0]); l.new(c.outputs[0], mm.inputs[1])
        return mm.outputs[0]
    wu = wave(sep.outputs["X"], 3.1, 0.30, 0.70)          # window columns every 3.1 m
    wv = wave(sep.outputs["Y"], 3.3, 0.28, 0.85)          # one window row per 3.3 m storey
    above = n.new("ShaderNodeMath"); above.operation = 'GREATER_THAN'; above.inputs[1].default_value = 4.2
    l.new(sep.outputs["Y"], above.inputs[0])              # ground floor: shop fronts (no window pattern)
    w1 = n.new("ShaderNodeMath"); w1.operation = 'MULTIPLY'; l.new(wu, w1.inputs[0]); l.new(wv, w1.inputs[1])
    win = n.new("ShaderNodeMath"); win.operation = 'MULTIPLY'; l.new(w1.outputs[0], win.inputs[0]); l.new(above.outputs[0], win.inputs[1])
    shop = n.new("ShaderNodeMath"); shop.operation = 'LESS_THAN'; shop.inputs[1].default_value = 3.6
    l.new(sep.outputs["Y"], shop.inputs[0])
    # stone colour varies per building (object random is per object; use noise on world position instead)
    tc = n.new("ShaderNodeTexCoord")
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.02; l.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.30, 0.26, 0.20, 1); ramp.color_ramp.elements[1].color = (0.42, 0.37, 0.29, 1)
    l.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    c1 = n.new("ShaderNodeMix"); c1.data_type = 'RGBA'; l.new(win.outputs[0], c1.inputs["Factor"])
    l.new(ramp.outputs["Color"], c1.inputs[6]); c1.inputs[7].default_value = (0.03, 0.035, 0.04, 1)
    c2 = n.new("ShaderNodeMix"); c2.data_type = 'RGBA'; l.new(shop.outputs[0], c2.inputs["Factor"])
    l.new(c1.outputs[2], c2.inputs[6]); c2.inputs[7].default_value = (0.09, 0.06, 0.045, 1)
    l.new(c2.outputs[2], b.inputs["Base Color"])
    r = n.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = 0.85; r.inputs["To Max"].default_value = 0.2
    l.new(win.outputs[0], r.inputs["Value"]); l.new(r.outputs["Result"], b.inputs["Roughness"])
    return _haze_wrap(m)


def mat_zinc():
    m = _pbsdf("ZincRoof", (0.07, 0.08, 0.095), 0.45, 0.5)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    # frost on the roofs
    geo = nt.nodes.new("ShaderNodeNewGeometry"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.5; mr.inputs["To Max"].default_value = 0.2
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; nt.links.new(mr.outputs["Result"], mx.inputs["Factor"])
    mx.inputs[6].default_value = (0.07, 0.08, 0.095, 1); mx.inputs[7].default_value = (0.35, 0.37, 0.4, 1)
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return _haze_wrap(m)


# ---------------------------------------------------------------- geometry helpers
class MeshBuilder:
    def __init__(self):
        self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new("UVMap")

    def quad(self, pts, uvs=None):
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs)
        if uvs:
            for lp, u in zip(f.loops, uvs): lp[self.uv].uv = u
        return f

    def poly(self, pts):
        return self.bm.faces.new([self.bm.verts.new(p) for p in pts])

    def obj(self, name, material, coll, smooth=False):
        me = bpy.data.meshes.new(name); self.bm.to_mesh(me); self.bm.free()
        o = bpy.data.objects.new(name, me); coll.objects.link(o); o.data.materials.append(material)
        return o


def _rect(cx, cy, w, d, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    out = []
    for px, py in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)):
        out.append(Vector((cx + px * ca - py * sa, cy + px * sa + py * ca)))
    return out


def building(walls, roofs, corners, h, mansard=5.0, inset=2.4, z0=0.0, rnd=None):
    """Box with UV'd walls + a zinc mansard roof (steep lower slope, flat top) and chimney stacks."""
    n = len(corners)
    for i in range(n):
        a = corners[i]; b = corners[(i + 1) % n]; L = (b - a).length
        walls.quad([(a.x, a.y, z0), (b.x, b.y, z0), (b.x, b.y, z0 + h), (a.x, a.y, z0 + h)],
                   [(0, 0), (L, 0), (L, h), (0, h)])
    c = sum(corners, Vector((0.0, 0.0))) / n
    top = [c + (p - c) * max(0.1, 1 - inset / max((p - c).length, 0.1)) for p in corners]
    for i in range(n):
        a, b = corners[i], corners[(i + 1) % n]; ta, tb = top[i], top[(i + 1) % n]
        roofs.quad([(a.x, a.y, z0 + h), (b.x, b.y, z0 + h), (tb.x, tb.y, z0 + h + mansard), (ta.x, ta.y, z0 + h + mansard)])
    roofs.poly([(p.x, p.y, z0 + h + mansard) for p in top])
    if rnd:   # chimney stacks along the ridge
        for k in range(rnd.randint(2, 5)):
            t = rnd.uniform(0.15, 0.85); p = top[0] + (top[1] - top[0]) * t + (top[3] - top[0]) * rnd.uniform(0.1, 0.9)
            s = rnd.uniform(0.6, 1.0); hz = z0 + h + mansard; ch = rnd.uniform(1.8, 3.0)
            pts = [p + Vector((dx, dy)) for dx, dy in ((-s, -0.4), (s, -0.4), (s, 0.4), (-s, 0.4))]
            for i in range(4):
                a, b = pts[i], pts[(i + 1) % 4]
                walls.quad([(a.x, a.y, hz - 1), (b.x, b.y, hz - 1), (b.x, b.y, hz + ch), (a.x, a.y, hz + ch)],
                           [(0, 0), (0.5, 0), (0.5, 0.5), (0, 0.5)])
            roofs.poly([(q.x, q.y, hz + ch) for q in pts])


def city_block(walls, roofs, cx, cy, w, d, ang, rnd, depth=14.0):
    """Perimeter block of Haussmann buildings around an inner courtyard; lots of varying width/height."""
    ca, sa = math.cos(ang), math.sin(ang)
    def tw(px, py): return Vector((cx + px * ca - py * sa, cy + px * sa + py * ca))
    # front & back rows along w, side rows along d (between them)
    for side in (-1, 1):
        x = -w / 2
        while x < w / 2 - 1:
            lw = min(rnd.uniform(14, 24), w / 2 - x)
            y0 = side * d / 2; y1 = side * (d / 2 - depth)
            pts = [tw(x, y0), tw(x + lw, y0), tw(x + lw, y1), tw(x, y1)]
            if side > 0: pts = pts[::-1]
            building(walls, roofs, pts, rnd.choice((17.5, 18.5, 19.5, 20.5, 21.5)), rnd=rnd)
            x += lw
    for side in (-1, 1):
        y = -d / 2 + depth
        while y < d / 2 - depth - 1:
            lw = min(rnd.uniform(14, 22), d / 2 - depth - y)
            x0 = side * w / 2; x1 = side * (w / 2 - depth)
            pts = [tw(x0, y), tw(x0, y + lw), tw(x1, y + lw), tw(x1, y)]
            if side < 0: pts = pts[::-1]
            building(walls, roofs, pts, rnd.choice((17.5, 18.5, 19.5, 20.5)), rnd=rnd)
            y += lw


# ---------------------------------------------------------------- zones kept free of houses
CHAMP = (-125, 125, -1010, 130)           # Champ de Mars park (x0,x1,y0,y1)
SEINE_Y = (165, 320)                       # river band (straight here, curving further out)
TROCA_GARDEN = (-260, 260, 320, 560)


def seine_center(x):
    return 242 + 0.00012 * x * x - 0.05 * x * (abs(x) > 900)


def free_zone(x, y, r=0):
    if CHAMP[0] - r < x < CHAMP[1] + r and CHAMP[2] - r < y < CHAMP[3] + r: return True
    sc = seine_center(x)
    if abs(y - sc) < 95 + r: return True
    if TROCA_GARDEN[0] - r < x < TROCA_GARDEN[1] + r and TROCA_GARDEN[2] - r < y < TROCA_GARDEN[3] + 120 + r: return True
    if -360 - r < x < 360 + r and -1180 - r < y < -1010 + r: return True     # Ecole Militaire grounds
    if (x - 780) ** 2 + (y + 1250) ** 2 < (260 + r) ** 2: return True       # Invalides esplanade
    if (x - 1130) ** 2 + (y - 1130) ** 2 < (110 + r) ** 2: return True      # Etoile
    return False


def build_city(coll, radius=3200, seed=7):
    rnd = random.Random(seed)
    walls = MeshBuilder(); roofs = MeshBuilder()
    pitch = 105.0
    n = int(radius / pitch)
    count = 0
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x = i * pitch + rnd.uniform(-8, 8); y = j * pitch + rnd.uniform(-8, 8)
            r = math.hypot(x, y)
            if r > radius or r < 220: continue
            # districts: street grids turn slowly across the city (Paris is not one grid)
            ang = 0.35 * math.sin(x / 900.0) + 0.3 * math.cos(y / 1100.0) + 0.6 * (x > 700 and y > 600)
            w = rnd.uniform(80, 90); d = rnd.uniform(70, 80)
            if free_zone(x, y, 45): continue
            city_block(walls, roofs, x, y, w, d, ang, rnd)
            count += 1
    wo = walls.obj("Paris_Facades", mat_facade(), coll)
    ro = roofs.obj("Paris_Roofs", mat_zinc(), coll)
    print("city blocks", count, "faces", len(wo.data.polygons) + len(ro.data.polygons))
    return [wo, ro]


# ---------------------------------------------------------------- ground, river, park, trees
def build_ground(coll):
    objs = []
    # streets / pavements everywhere
    bpy.ops.mesh.primitive_plane_add(size=9000, location=(0, 0, -0.02))
    g = bpy.context.active_object; g.name = "Paris_Streets"
    for c in g.users_collection: c.objects.unlink(g)
    coll.objects.link(g); g.data.materials.append(_haze_wrap(_pbsdf("Cobbles", (0.045, 0.045, 0.047), 0.85))); objs.append(g)
    # Champ de Mars frosty lawns with gravel alleys
    m = bpy.data.materials.new("ChampLawn"); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links; b = n["Principled BSDF"]
    tc = n.new("ShaderNodeNewGeometry"); sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Position"], sep.inputs[0])
    ax = n.new("ShaderNodeMath"); ax.operation = 'ABSOLUTE'; l.new(sep.outputs["X"], ax.inputs[0])
    alley = n.new("ShaderNodeMath"); alley.operation = 'GREATER_THAN'; alley.inputs[1].default_value = 85; l.new(ax.outputs[0], alley.inputs[0])
    mid = n.new("ShaderNodeMath"); mid.operation = 'LESS_THAN'; mid.inputs[1].default_value = 9; l.new(ax.outputs[0], mid.inputs[0])
    gr0 = n.new("ShaderNodeMath"); gr0.operation = 'MAXIMUM'; l.new(alley.outputs[0], gr0.inputs[0]); l.new(mid.outputs[0], gr0.inputs[1])
    dv = n.new("ShaderNodeMath"); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = 130; l.new(sep.outputs["Y"], dv.inputs[0])
    fr = n.new("ShaderNodeMath"); fr.operation = 'FRACT'; l.new(dv.outputs[0], fr.inputs[0])
    cp = n.new("ShaderNodeMath"); cp.operation = 'LESS_THAN'; cp.inputs[1].default_value = 0.07; l.new(fr.outputs[0], cp.inputs[0])
    gr = n.new("ShaderNodeMath"); gr.operation = 'MAXIMUM'; l.new(gr0.outputs[0], gr.inputs[0]); l.new(cp.outputs[0], gr.inputs[1])
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.08; nz.inputs["Detail"].default_value = 10
    l.new(tc.outputs["Position"], nz.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.028, 0.045, 0.016, 1); ramp.color_ramp.elements[1].color = (0.13, 0.145, 0.15, 1)
    ramp.color_ramp.elements[0].position = 0.5; ramp.color_ramp.elements[1].position = 0.85
    l.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    mx = n.new("ShaderNodeMix"); mx.data_type = 'RGBA'; l.new(gr.outputs[0], mx.inputs["Factor"])
    l.new(ramp.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (0.16, 0.145, 0.125, 1)
    l.new(mx.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.9
    _haze_wrap(m)
    bpy.ops.mesh.primitive_plane_add(size=1, location=((CHAMP[0] + CHAMP[1]) / 2, (CHAMP[2] + CHAMP[3]) / 2, 0.0))
    p = bpy.context.active_object; p.name = "ChampDeMars"; p.scale = (CHAMP[1] - CHAMP[0], CHAMP[3] - CHAMP[2], 1)
    for c in p.users_collection: c.objects.unlink(p)
    coll.objects.link(p); p.data.materials.append(m); objs.append(p)
    # the Seine: a curving band of cold grey water between stone quays
    water = _haze_wrap(_pbsdf("Seine", (0.06, 0.075, 0.08), 0.08))
    quay = _haze_wrap(_pbsdf("Quay", (0.45, 0.41, 0.34), 0.85))
    wb = MeshBuilder(); qb = MeshBuilder()
    xs = list(range(-4500, 4501, 60))
    for x0, x1 in zip(xs[:-1], xs[1:]):
        c0, c1 = seine_center(x0), seine_center(x1)
        wb.quad([(x0, c0 - 72, -4), (x1, c1 - 72, -4), (x1, c1 + 72, -4), (x0, c0 + 72, -4)])
        for s in (-1, 1):
            qb.quad([(x0, c0 + s * 72, -4), (x1, c1 + s * 72, -4), (x1, c1 + s * 72, 0.0), (x0, c0 + s * 72, 0.0)])
            qb.quad([(x0, c0 + s * 72, 0.0), (x1, c1 + s * 72, 0.0), (x1, c1 + s * 90, 0.0), (x0, c0 + s * 90, 0.0)])
    objs.append(wb.obj("Seine", water, coll)); objs.append(qb.obj("Quays", quay, coll))
    return objs


def build_trees(coll, seed=11):
    """Bare February trees (trunk + a few branch cones) in rows along the Champ de Mars and the quays."""
    rnd = random.Random(seed)
    bark = _haze_wrap(_pbsdf("Bark", (0.035, 0.03, 0.026), 0.9))
    twigs = bpy.data.materials.new("Twigs"); twigs.use_nodes = True
    nt = twigs.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.02, 0.017, 0.014, 1)
    b.inputs["Roughness"].default_value = 0.9
    tc = nt.nodes.new("ShaderNodeTexCoord"); vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.feature = 'DISTANCE_TO_EDGE'
    vo.inputs["Scale"].default_value = 1.6; nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    th = nt.nodes.new("ShaderNodeMath"); th.operation = 'LESS_THAN'; th.inputs[1].default_value = 0.07
    nt.links.new(vo.outputs["Distance"], th.inputs[0]); nt.links.new(th.outputs[0], b.inputs["Alpha"])   # thin branch network
    _haze_wrap(twigs)
    tb = MeshBuilder(); cb = bmesh.new()
    spots = []
    for side in (-1, 1):
        for row in (92, 104, 116):
            for y in range(int(CHAMP[2]) + 20, int(CHAMP[3]) - 140, 11):
                spots.append((side * row + rnd.uniform(-1, 1), y + rnd.uniform(-1.5, 1.5)))
    for x in range(-3000, 3001, 12):
        for s in (-1, 1):
            p = (x + rnd.uniform(-2, 2), seine_center(x) + s * 84)
            if not (-60 < x < 60): spots.append(p)
    for (x, y) in spots:
        h = rnd.uniform(9, 13)
        tb.quad([(x - 0.25, y, 0), (x + 0.25, y, 0), (x + 0.15, y, h * 0.55), (x - 0.15, y, h * 0.55)])
        tb.quad([(x, y - 0.25, 0), (x, y + 0.25, 0), (x, y + 0.15, h * 0.55), (x, y - 0.15, h * 0.55)])
        geom = bmesh.ops.create_icosphere(cb, subdivisions=1, radius=1.0)
        r = rnd.uniform(3.2, 4.4)
        for v in geom["verts"]:
            v.co = Vector((x + v.co.x * r, y + v.co.y * r, h * 0.62 + v.co.z * h * 0.42))
    t = tb.obj("Tree_Trunks", bark, coll)
    me = bpy.data.meshes.new("Tree_Crowns"); cb.to_mesh(me); cb.free()
    c = bpy.data.objects.new("Tree_Crowns", me); coll.objects.link(c); c.data.materials.append(twigs)
    return [t, c]


# ---------------------------------------------------------------- landmarks
def _box(mb, cx, cy, w, d, h, z0=0.0, ang=0.0):
    pts = _rect(cx, cy, w, d, ang)
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]; L = (b - a).length
        mb.quad([(a.x, a.y, z0), (b.x, b.y, z0), (b.x, b.y, z0 + h), (a.x, a.y, z0 + h)], [(0, 0), (L, 0), (L, h), (0, h)])
    mb.poly([(p.x, p.y, z0 + h) for p in pts])


def _dome(bm, cx, cy, z0, r, h, seg=32, rings=10, lantern=0.0):
    prev = None
    for k in range(rings + 1):
        t = k / rings; rr = r * math.cos(t * math.pi / 2) if k < rings else 0.02; z = z0 + h * math.sin(t * math.pi / 2)
        ring = [bm.verts.new((cx + rr * math.cos(2 * math.pi * i / seg), cy + rr * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)]
        if prev:
            for i in range(seg): bm.faces.new((prev[i], prev[(i + 1) % seg], ring[(i + 1) % seg], ring[i]))
        prev = ring


def _cyl(bm, cx, cy, z0, r, h, seg=32):
    a = [bm.verts.new((cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
    b = [bm.verts.new((cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z0 + h)) for i in range(seg)]
    for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.faces.new(b)


def build_landmarks(coll):
    stone = mat_facade(); zinc = mat_zinc()
    gold = _haze_wrap(_pbsdf("Gilt", (0.75, 0.55, 0.2), 0.3, 1.0))
    white = _haze_wrap(_pbsdf("Travertine", (0.75, 0.73, 0.68), 0.8))
    lead = _haze_wrap(_pbsdf("LeadDome", (0.16, 0.18, 0.2), 0.5, 0.4))
    S = MeshBuilder(); R = MeshBuilder(); objs = []
    # Ecole Militaire: long classical front with a central square dome, closing the Champ de Mars
    _box(S, 0, -1060, 420, 40, 20)
    _box(S, 0, -1060, 70, 46, 27)
    R.poly([(-210, -1080, 20), (210, -1080, 20), (210, -1040, 20), (-210, -1040, 20)])
    em = bmesh.new(); _dome(em, 0, -1060, 27, 18, 16, seg=4, rings=6)
    me = bpy.data.meshes.new("EcoleDome"); em.to_mesh(me); em.free(); o = bpy.data.objects.new("EcoleDome", me)
    coll.objects.link(o); o.data.materials.append(lead); objs.append(o)
    # Palais du Trocadero (1878): rotunda + two tall towers + curved wings, across the river
    tb = bmesh.new()
    _cyl(tb, 0, 640, 0, 38, 32); _dome(tb, 0, 640, 32, 38, 18)
    for s in (-1, 1):
        _cyl(tb, s * 52, 645, 0, 6.5, 74, seg=12); _dome(tb, s * 52, 645, 74, 6.5, 8, seg=12)
    for k in range(18):   # curved wings
        for s in (-1, 1):
            a0 = math.radians(10 + k * 5); a1 = math.radians(15 + k * 5)
            p0 = Vector((s * 210 * math.sin(a0), 640 - 120 * (1 - math.cos(a0)))); p1 = Vector((s * 210 * math.sin(a1), 640 - 120 * (1 - math.cos(a1))))
            S.quad([(p0.x, p0.y - 8, 0), (p1.x, p1.y - 8, 0), (p1.x, p1.y - 8, 16), (p0.x, p0.y - 8, 16)], [(0, 0), (11, 0), (11, 16), (0, 16)])
            R.quad([(p0.x, p0.y - 8, 16), (p1.x, p1.y - 8, 16), (p1.x, p1.y + 8, 18), (p0.x, p0.y + 8, 18)])
    me = bpy.data.meshes.new("Trocadero"); tb.to_mesh(me); tb.free(); o = bpy.data.objects.new("Trocadero", me)
    coll.objects.link(o); o.data.materials.append(white); objs.append(o)
    # Pont d'Iena: from the tower to the Trocadero
    _box(S, 0, 242, 35, 190, 1.2, z0=6.0)
    for k in range(-2, 3):
        _box(S, 0, 242 + k * 34, 30, 5, 6, z0=-4)
    # Les Invalides: courtyard building + the gilded dome on a tall drum
    for dx, dy, w, d in ((0, -1170, 200, 26), (0, -1350, 200, 26), (-100, -1260, 26, 200), (100, -1260, 26, 200)):
        _box(S, 780 + dx, dy, w, d, 20)
    ib = bmesh.new()
    _cyl(ib, 780, -1420, 0, 30, 46, seg=40); _cyl(ib, 780, -1420, 46, 22, 14, seg=40)
    me = bpy.data.meshes.new("InvalidesDrum"); ib.to_mesh(me); ib.free(); o = bpy.data.objects.new("InvalidesDrum", me)
    coll.objects.link(o); o.data.materials.append(white); objs.append(o)
    gb = bmesh.new(); _dome(gb, 780, -1420, 60, 22, 30, seg=40); _cyl(gb, 780, -1420, 90, 3.5, 12, seg=12)
    me = bpy.data.meshes.new("InvalidesDome"); gb.to_mesh(me); gb.free(); o = bpy.data.objects.new("InvalidesDome", me)
    coll.objects.link(o); o.data.materials.append(gold); objs.append(o)
    # Arc de Triomphe
    for s in (-1, 1):
        _box(S, 1130 + s * 16, 1130, 13, 22, 36, ang=math.radians(45))
    _box(S, 1130, 1130, 45, 22, 14, z0=36, ang=math.radians(45))
    # Sacre-Coeur on the Montmartre hill (far north-east)
    hb = bmesh.new()
    for k in range(9):
        r0 = 900 - k * 100; r1 = 900 - (k + 1) * 100
        z0 = 130 * (1 - (r0 / 900) ** 2); z1 = 130 * (1 - (max(r1, 1) / 900) ** 2)
        seg = 40
        a = [hb.verts.new((3600 + r0 * math.cos(2 * math.pi * i / seg), 3300 + r0 * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
        b = [hb.verts.new((3600 + max(r1, 1) * math.cos(2 * math.pi * i / seg), 3300 + max(r1, 1) * math.sin(2 * math.pi * i / seg), z1)) for i in range(seg)]
        for i in range(seg): hb.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    me = bpy.data.meshes.new("Montmartre"); hb.to_mesh(me); hb.free(); o = bpy.data.objects.new("Montmartre", me)
    coll.objects.link(o); o.data.materials.append(_haze_wrap(_pbsdf("Hill", (0.12, 0.12, 0.1), 0.9))); objs.append(o)
    sb = bmesh.new()
    _cyl(sb, 3600, 3300, 128, 22, 30, seg=24); _dome(sb, 3600, 3300, 158, 16, 26, seg=24)
    for dx, dy in ((-24, -10), (24, -10), (-24, 18), (24, 18)):
        _cyl(sb, 3600 + dx, 3300 + dy, 128, 6, 26, seg=12); _dome(sb, 3600 + dx, 3300 + dy, 154, 6, 8, seg=12)
    _cyl(sb, 3600, 3335, 128, 7, 60, seg=12)
    me = bpy.data.meshes.new("SacreCoeur"); sb.to_mesh(me); sb.free(); o = bpy.data.objects.new("SacreCoeur", me)
    coll.objects.link(o); o.data.materials.append(_haze_wrap(_pbsdf("SacreWhite", (0.85, 0.84, 0.8), 0.7))); objs.append(o)
    objs.append(S.obj("Landmark_Stone", stone, coll)); objs.append(R.obj("Landmark_Roofs", zinc, coll))
    return objs


def build_paris(coll):
    objs = build_ground(coll)
    objs += build_city(coll)
    objs += build_trees(coll)
    objs += build_landmarks(coll)
    return objs
