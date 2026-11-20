"""Props built in code (not in assets/ or Poly Haven): rice, spoon, burlap sack, dump truck, coins,
glass jar, bank-note bundles (generic, no text), hourglass, Earth (NASA Blue Marble, public domain)."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix, noise
import lib_people as P

EARTH_IMG = "/home/user/chess_work/earth_bmng.jpg"


def M(name, col, rough=0.5, metal=0.0, **kw):
    m = P.mat(name, col, rough, metal=metal)
    b = m.node_tree.nodes["Principled BSDF"]
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    return m


# ------------------------------------------------------------------ rice
def rice_mat():
    m = bpy.data.materials.get("Rice")
    if m: return m
    m = M("Rice", (0.93, 0.91, 0.84), 0.45)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 0.35; b.inputs["Subsurface Radius"].default_value = (0.002, 0.002, 0.0015)
    b.inputs["Subsurface Scale"].default_value = 1.0
    return m


def grain_mesh():
    me = bpy.data.meshes.get("Grain")
    if me: return me
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.5)
    for v in bm.verts:
        v.co.x *= 0.0070; v.co.y *= 0.0021; v.co.z *= 0.0019
    me = bpy.data.meshes.new("Grain"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(rice_mat())
    return me


def grains(coll, name, points, rnd=None, lying=True):
    """Individual grains (one mesh) at the given world points, lying flat with random yaw."""
    rnd = rnd or random.Random(1)
    src = grain_mesh(); bm = bmesh.new()
    for p in points:
        yaw = rnd.uniform(0, 2 * math.pi)
        Mx = Matrix.Translation(Vector(p) + Vector((0, 0, 0.00095))) @ Matrix.Rotation(yaw, 4, 'Z')
        if not lying: Mx = Mx @ Matrix.Rotation(rnd.uniform(-1, 1), 4, 'X') @ Matrix.Rotation(rnd.uniform(-1, 1), 4, 'Y')
        tmp = bmesh.new(); tmp.from_mesh(src); bmesh.ops.transform(tmp, matrix=Mx, verts=tmp.verts)
        me_t = bpy.data.meshes.new("t"); tmp.to_mesh(me_t); tmp.free(); bm.from_mesh(me_t); bpy.data.meshes.remove(me_t)
    o = P.new_obj(name, bm, rice_mat(), coll)
    return o


def grains_on_square(center, n, sq=0.06, rnd=None, margin=0.006):
    """n grain positions spread on a chess square (no overlaps for small n, a little heap for big n)."""
    rnd = rnd or random.Random(n)
    pts = []
    half = sq / 2 - margin
    if n <= 64:
        tries = 0
        while len(pts) < n and tries < 5000:
            tries += 1
            p = Vector((rnd.uniform(-half, half) * (0.3 + 0.7 * min(1, n / 16)), rnd.uniform(-half, half) * (0.3 + 0.7 * min(1, n / 16)), 0))
            if all((p - q).length > 0.0075 for q in pts): pts.append(p)
        return [Vector(center) + p for p in pts]
    # small heap
    for i in range(n):
        r = half * math.sqrt(rnd.random()); a = rnd.random() * 2 * math.pi
        h = 0.012 * (1 - r / half) * min(1, n / 400)
        pts.append(Vector(center) + Vector((r * math.cos(a), r * math.sin(a), h * rnd.random())))
    return pts


def heap_mesh(name, coll, center, radius, height, seg=96, rings=40, noise_amp=0.04, seed=0, crater=0.0, flat_top=0.0):
    """Natural rice pile: angle-of-repose cone with a rounded top and gentle noise."""
    bm = bmesh.new(); grid = []
    for j in range(rings + 1):
        t = j / rings; r = radius * t; row = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            x = r * math.cos(a); y = r * math.sin(a)
            u = 1 - t
            h = height * (u ** 1.15) * (1 - 0.35 * (u ** 6)) if t > flat_top else height
            h += noise_amp * height * noise.noise(Vector((x * 0.7 / max(radius, 1e-3) * 6 + seed, y * 6 / max(radius, 1e-3) * 0.7, seed))) * math.sin(math.pi * t)
            row.append(bm.verts.new(Vector(center) + Vector((x, y, max(0.0, h)))))
        grid.append(row)
    ztop = sum(v.co.z for v in grid[1]) / seg                 # centre at the level of the first ring: no spike
    c = bm.verts.new(Vector((center[0], center[1], ztop)))
    for i in range(seg): bm.faces.new((c, grid[1][i], grid[1][(i + 1) % seg]))
    for j in range(1, rings):
        for i in range(seg):
            bm.faces.new((grid[j][i], grid[j + 1][i], grid[j + 1][(i + 1) % seg], grid[j][(i + 1) % seg]))
    o = P.new_obj(name, bm, rice_heap_mat(), coll)
    return o


def rice_heap_mat():
    m = bpy.data.materials.get("RiceHeap")
    if m: return m
    m = M("RiceHeap", (0.90, 0.86, 0.76), 0.55)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 0.2
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 140.0; vor.voronoi_dimensions = '3D'
    st = nt.nodes.new("ShaderNodeMapping"); st.inputs["Scale"].default_value = (1.0, 2.6, 1.0)
    nt.links.new(tc.outputs["Object"], st.inputs["Vector"]); nt.links.new(st.outputs["Vector"], vor.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.9; bp.inputs["Distance"].default_value = 0.002
    nt.links.new(vor.outputs["Distance"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.75, 0.72, 0.64, 1); cr.color_ramp.elements[1].color = (0.95, 0.93, 0.87, 1)
    nt.links.new(vor.outputs["Distance"], cr.inputs["Fac"])
    # large-scale lumps and slight shade variation so big piles don't read as smooth plaster from far away
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9.0; nz.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp2 = nt.nodes.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = 0.35; bp2.inputs["Distance"].default_value = 0.03
    nt.links.new(nz.outputs["Fac"], bp2.inputs["Height"]); nt.links.new(bp2.outputs["Normal"], bp.inputs["Normal"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs["Factor"].default_value = 0.25
    nt.links.new(cr.outputs["Color"], mx.inputs[6]); nt.links.new(nz.outputs["Color"], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return m


def scatter_grains_on(obj, count, seed=0, name=None):
    """Particle-instanced grains over a heap surface (cheap, real 3D grains for close-ups)."""
    ps = obj.modifiers.new(name or "grains", 'PARTICLE_SYSTEM').particle_system
    st = ps.settings; st.type = 'HAIR'; st.count = count; st.hair_length = 1.0; st.use_advanced_hair = True
    st.render_type = 'OBJECT'
    gobj = bpy.data.objects.get("GrainInst")
    if gobj is None:
        gobj = bpy.data.objects.new("GrainInst", grain_mesh()); bpy.context.scene.collection.objects.link(gobj)
        gobj.hide_render = True; gobj.hide_viewport = True; gobj.location = (0, 0, -100)
    st.instance_object = gobj; st.particle_size = 1.0; st.size_random = 0.25
    st.use_rotations = True; st.rotation_mode = 'NOR'; st.phase_factor_random = 2.0; st.rotation_factor_random = 0.15
    st.use_rotation_instance = False
    ps.seed = seed
    return ps


# ------------------------------------------------------------------ spoon
def spoon(coll, name="Spoon"):
    """Brass serving spoon, bowl centred at the origin, handle along -X (grip at x ~ -0.14)."""
    brass = M("Brass", (0.95, 0.70, 0.35), 0.25, 1.0)
    bm = bmesh.new()
    # bowl: half ellipsoid
    N, R = 24, 10
    rows = []
    for j in range(R + 1):
        th = (math.pi / 2) * j / R
        row = []
        for i in range(N):
            a = 2 * math.pi * i / N
            row.append(bm.verts.new((0.036 * math.sin(th) * math.cos(a), 0.026 * math.sin(th) * math.sin(a), -0.012 * math.cos(th) + 0.012)))
        rows.append(row)
    for j in range(R):
        for i in range(N):
            if j == 0: continue
            bm.faces.new((rows[j][i], rows[j][(i + 1) % N], rows[j + 1][(i + 1) % N], rows[j + 1][i]))
    for i in range(1, N - 1): pass
    c = bm.verts.new((0, 0, 0)); [bm.faces.new((c, rows[1][(i + 1) % N], rows[1][i])) for i in range(N)]
    o = P.new_obj(name, bm, brass, coll)
    o.modifiers.new("t", 'SOLIDIFY').thickness = 0.0015
    # handle
    hb = bmesh.new(); prev = None
    for k in range(13):
        t = k / 12; x = -0.034 - 0.16 * t; z = 0.012 + 0.025 * t * t
        w = 0.006 + 0.004 * t
        a = hb.verts.new((x, -w, z)); b = hb.verts.new((x, w, z))
        if prev: hb.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)
    h = P.new_obj(name + "Handle", hb, brass, coll); h.modifiers.new("t", 'SOLIDIFY').thickness = 0.003
    h.parent = o
    return o


# ------------------------------------------------------------------ burlap sack
def burlap_mat():
    m = bpy.data.materials.get("Burlap")
    if m: return m
    m = M("Burlap", (0.42, 0.30, 0.16), 0.95)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w1 = nt.nodes.new("ShaderNodeTexWave"); w1.inputs["Scale"].default_value = 38; w1.bands_direction = 'X'
    w2 = nt.nodes.new("ShaderNodeTexWave"); w2.inputs["Scale"].default_value = 38; w2.bands_direction = 'Z'
    for w in (w1, w2): nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = 'MULTIPLY'
    nt.links.new(w1.outputs["Fac"], mx.inputs[0]); nt.links.new(w2.outputs["Fac"], mx.inputs[1])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8
    nt.links.new(mx.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    # fibre colour variation
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.30, 0.21, 0.11, 1); cr.color_ramp.elements[1].color = (0.55, 0.42, 0.25, 1)
    nt.links.new(mx.outputs[0], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    return m


def sack(coll, name="Sack", h=0.95, r=0.33):
    """Big burlap rice sack (bulging, gathered and tied at the top). Bottom at z=0."""
    bm = bmesh.new(); N = 40; rows = []
    prof = []
    for k in range(17):
        t = k / 16
        if t < 0.08: rr = r * (0.75 + 3.0 * t)
        elif t < 0.72: rr = r * (1.0 + 0.05 * math.sin(math.pi * (t - 0.08) / 0.64))
        else: rr = r * max(0.12, 1.0 - 1.6 * (t - 0.72) ** 0.9)
        prof.append((rr, h * t * 0.86))
    prof += [(r * 0.12, h * 0.88), (r * 0.22, h * 0.95), (r * 0.18, h * 1.0)]
    for rr, z in prof:
        row = []
        for i in range(N):
            a = 2 * math.pi * i / N
            wob = 1 + 0.06 * math.sin(5 * a + z * 9) * (z / h) + 0.04 * math.sin(3 * a - z * 5)
            sag = 1 + 0.12 * max(0.0, 0.35 - z / h)          # heavy grain slumps the bottom outward
            row.append(bm.verts.new((rr * wob * sag * math.cos(a), rr * 0.70 * wob * sag * math.sin(a), z)))
        rows.append(row)
    for a, b in zip(rows[:-1], rows[1:]): P.bridge(bm, a, b)
    bm.faces.new(rows[0][::-1])
    o = P.new_obj(name, bm, burlap_mat(), coll)
    o.modifiers.new("sub", 'SUBSURF').levels = 1
    # rope tie
    rb = bmesh.new(); bmesh.ops.create_cone(rb, cap_ends=False, segments=24, radius1=r * 0.15, radius2=r * 0.15, depth=0.04,
                                           matrix=Matrix.Translation((0, 0, h * 0.885)))
    rope = P.new_obj(name + "Rope", rb, M("Rope", (0.45, 0.35, 0.2), 0.9), coll); rope.parent = o
    rope.modifiers.new("t", 'SOLIDIFY').thickness = 0.015
    return o


# ------------------------------------------------------------------ dump truck
def dump_truck(coll, name="Truck"):
    """Generic modern rigid dump truck (no logos). Origin at ground under the rear axle, facing -Y
    (cab at -Y, bed at +Y). Returns (root, bed_pivot)."""
    paint = M("TruckPaint", (0.85, 0.52, 0.04), 0.4, Coat_Weight=0.5)
    dark = M("TruckDark", (0.04, 0.04, 0.045), 0.6); steel = M("TruckSteel", (0.55, 0.55, 0.55), 0.35, 1.0)
    glass = M("TruckGlass", (0.05, 0.08, 0.1), 0.05); tire = M("Tire", (0.02, 0.02, 0.02), 0.85)
    root = bpy.data.objects.new(name, None); coll.objects.link(root)
    def box(n, c, s, m, parent=root, bev=0.04):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); o = P.new_obj(n, bm, m, coll, smooth=False)
        o.scale = s; o.location = c; o.parent = parent
        if bev: b = o.modifiers.new("b", 'BEVEL'); b.width = bev; b.segments = 2
        return o
    # chassis
    box(name + "Chassis", (0, -1.6, 1.0), (1.0, 6.8, 0.35), dark)
    # cab
    box(name + "Cab", (0, -4.25, 2.05), (2.45, 1.9, 1.75), paint, bev=0.12)
    box(name + "Wind", (0, -5.21, 2.4), (2.1, 0.03, 0.85), glass, bev=0)
    for s in (-1, 1): box(name + f"SideWin{s}", (s * 1.23, -4.25, 2.45), (0.03, 1.2, 0.7), glass, bev=0)
    box(name + "Bumper", (0, -5.25, 0.9), (2.5, 0.25, 0.35), dark)
    box(name + "Grille", (0, -5.22, 1.45), (1.6, 0.05, 0.55), steel, bev=0.01)
    for s in (-1, 1): box(name + f"Light{s}", (s * 1.0, -5.24, 1.45), (0.25, 0.05, 0.18), M("Lamp", (1, 1, 0.9), 0.1), bev=0.01)
    # wheels: front axle y=-4.1, rear tandem y=0.0 and -1.5
    for y in (-4.1, -1.45, 0.0):
        for s in (-1, 1):
            bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.55, radius2=0.55, depth=0.45,
                                                    matrix=Matrix.Rotation(math.pi / 2, 4, 'Y'))
            w = P.new_obj(name + f"Wheel{y}{s}", bm, tire, coll); w.location = (s * 1.05, y, 0.55); w.parent = root
            bm2 = bmesh.new(); bmesh.ops.create_cone(bm2, cap_ends=True, segments=24, radius1=0.3, radius2=0.3, depth=0.47,
                                                     matrix=Matrix.Rotation(math.pi / 2, 4, 'Y'))
            hub = P.new_obj(name + f"Hub{y}{s}", bm2, M("Rim", (0.25, 0.25, 0.27), 0.5, 0.6), coll); hub.location = (s * 1.05, y, 0.55); hub.parent = root
            # fender over each wheel
            fb = bmesh.new(); N = 10
            for k in range(N + 1):
                a = math.pi * k / N
                fb.verts.new((s * 1.05 - 0.27, y + 0.7 * math.cos(a), 0.55 + 0.7 * math.sin(a)))
                fb.verts.new((s * 1.05 + 0.27, y + 0.7 * math.cos(a), 0.55 + 0.7 * math.sin(a)))
            fb.verts.ensure_lookup_table()
            for k in range(N): fb.faces.new((fb.verts[2 * k], fb.verts[2 * k + 1], fb.verts[2 * k + 3], fb.verts[2 * k + 2]))
            fo = P.new_obj(name + f"Fender{y}{s}", fb, dark, coll); fo.modifiers.new("t", 'SOLIDIFY').thickness = 0.02; fo.parent = root
    # tipping bed: pivot at the rear end (y=+1.9, z=1.35)
    piv = bpy.data.objects.new(name + "BedPivot", None); coll.objects.link(piv); piv.parent = root; piv.location = (0, 1.9, 1.35)
    bed = bmesh.new()
    L, W, H, T = 5.4, 2.45, 1.45, 0.06
    # open-topped box with a sloped front: floor, two sides, front wall (no tailgate wall; tailgate separate)
    def slab(c, s):
        tmp = bmesh.new(); bmesh.ops.create_cube(tmp, size=1.0); bmesh.ops.scale(tmp, vec=s, verts=tmp.verts)
        bmesh.ops.translate(tmp, vec=c, verts=tmp.verts); me = bpy.data.meshes.new("t"); tmp.to_mesh(me); tmp.free(); bed.from_mesh(me); bpy.data.meshes.remove(me)
    slab((0, -L / 2, 0.05), (W, L, T))
    for s in (-1, 1): slab((s * W / 2, -L / 2, H / 2), (T, L, H))
    slab((0, -L + 0.03, H / 2 + 0.15), (W, T, H + 0.3))
    bo = P.new_obj(name + "Bed", bed, paint, coll, smooth=False); bo.parent = piv
    gate_piv = bpy.data.objects.new(name + "GatePivot", None); coll.objects.link(gate_piv); gate_piv.parent = piv; gate_piv.location = (0, 0.0, H)
    gb = bmesh.new(); bmesh.ops.create_cube(gb, size=1.0); g = P.new_obj(name + "Gate", gb, paint, coll, smooth=False)
    g.scale = (W, T, H); g.location = (0, 0.02, -H / 2); g.parent = gate_piv
    # cab details: mirrors, steps, roof visor, fuel tank, exhaust stack, bed ribs
    for sd in (-1, 1):
        box(name + f"MirrorArm{sd}", (sd * 1.38, -4.95, 2.6), (0.3, 0.04, 0.04), dark, bev=0.005)
        box(name + f"Mirror{sd}", (sd * 1.55, -4.95, 2.45), (0.06, 0.12, 0.35), dark, bev=0.01)
        box(name + f"Step{sd}", (sd * 1.15, -4.2, 0.75), (0.35, 0.6, 0.05), steel, bev=0.005)
    box(name + "Visor", (0, -5.05, 2.98), (2.4, 0.35, 0.06), dark, bev=0.01)
    box(name + "CabBase", (0, -4.25, 1.25), (2.47, 1.92, 0.25), dark, bev=0.03)
    bmt = bmesh.new(); bmesh.ops.create_cone(bmt, cap_ends=True, segments=24, radius1=0.28, radius2=0.28, depth=1.0, matrix=Matrix.Rotation(math.pi / 2, 4, 'X'))
    tank = P.new_obj(name + "Tank", bmt, steel, coll); tank.location = (1.15, -2.8, 0.85); tank.parent = root
    bme = bmesh.new(); bmesh.ops.create_cone(bme, cap_ends=True, segments=16, radius1=0.07, radius2=0.07, depth=1.6)
    ex = P.new_obj(name + "Exhaust", bme, steel, coll); ex.location = (-1.15, -3.25, 2.4); ex.parent = root
    for k in range(5):
        rb = bmesh.new(); bmesh.ops.create_cube(rb, size=1.0); bmesh.ops.scale(rb, vec=(W + 0.1, 0.08, 0.1), verts=rb.verts)
        bmesh.ops.translate(rb, vec=(0, -0.4 - k * 1.15, H * 0.5), verts=rb.verts)
        ro = P.new_obj(name + f"Rib{k}", rb, paint, coll, smooth=False); ro.parent = piv; ro.scale = (1, 1, 1)
        ro.data.transform(Matrix.Scale(1.0, 4)); 
    # hydraulic ram
    box(name + "Ram", (0, -2.6, 1.6), (0.18, 0.18, 0.9), steel, bev=0.02)
    return root, piv, gate_piv, bo


# ------------------------------------------------------------------ coins / bills / jar
def coin_mesh():
    me = bpy.data.meshes.get("CoinMesh")
    if me: return me
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=0.0125, radius2=0.0125, depth=0.0028)
    # raised rim + face emboss via inset
    top = [f for f in bm.faces if f.normal.z > 0.9]
    r = bmesh.ops.inset_region(bm, faces=top, thickness=0.0012, depth=-0.0004)
    me = bpy.data.meshes.new("CoinMesh"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False
    me.materials.append(M("CoinGold", (1.0, 0.74, 0.30), 0.22, 1.0))
    return me


def coin(coll, name, loc, rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, coin_mesh()); coll.objects.link(o); o.location = loc; o.rotation_euler = rot
    return o


def note_mat():
    m = bpy.data.materials.get("Note")
    if m: return m
    m = M("Note", (0.62, 0.72, 0.58), 0.8)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    # darker border frame + a plain oval (no text, no portrait)
    def edge(axis):
        a = nt.nodes.new("ShaderNodeMath"); a.operation = 'PINGPONG'; a.inputs[1].default_value = 0.5
        nt.links.new(sep.outputs[axis], a.inputs[0]); return a
    ex, ey = edge(0), edge(1)
    mn = nt.nodes.new("ShaderNodeMath"); mn.operation = 'MINIMUM'; nt.links.new(ex.outputs[0], mn.inputs[0]); nt.links.new(ey.outputs[0], mn.inputs[1])
    st = nt.nodes.new("ShaderNodeMapRange"); st.inputs["From Min"].default_value = 0.05; st.inputs["From Max"].default_value = 0.06
    nt.links.new(mn.outputs[0], st.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (0.22, 0.38, 0.25, 1); mx.inputs[7].default_value = (0.66, 0.75, 0.6, 1)
    nt.links.new(st.outputs[0], mx.inputs["Factor"]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return m


def note_bundle(coll, name, n=10, loc=(0, 0, 0), rot_z=0.0, band=True):
    """A small stack of plain green bank notes (156 x 66 mm, no text) with a paper band."""
    bm = bmesh.new()
    for i in range(n):
        tmp = bmesh.new(); bmesh.ops.create_cube(tmp, size=1.0); bmesh.ops.scale(tmp, vec=(0.156, 0.066, 0.0004), verts=tmp.verts)
        bmesh.ops.translate(tmp, vec=(random.uniform(-0.002, 0.002), random.uniform(-0.001, 0.001), 0.0002 + i * 0.00045), verts=tmp.verts)
        me = bpy.data.meshes.new("t"); tmp.to_mesh(me); tmp.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    o = P.new_obj(name, bm, note_mat(), coll, smooth=False)
    o.location = loc; o.rotation_euler = (0, 0, rot_z)
    if band:
        bb = bmesh.new(); bmesh.ops.create_cube(bb, size=1.0); bmesh.ops.scale(bb, vec=(0.03, 0.068, n * 0.00045 + 0.001), verts=bb.verts)
        bmesh.ops.translate(bb, vec=(0, 0, (n * 0.00045) / 2), verts=bb.verts)
        b = P.new_obj(name + "Band", bb, M("Band", (0.85, 0.75, 0.45), 0.6), coll, smooth=False); b.parent = o
    return o


def glass_jar(coll, name="Jar", h=0.26, r=0.09):
    """Wide glass jar, open top, bottom at z=0 (thick walls)."""
    g = M("JarGlass", (0.95, 0.98, 1.0), 0.02, Transmission_Weight=1.0, IOR=1.45)
    bm = bmesh.new(); N = 48; prof = [(r * 0.92, 0.0), (r, 0.01), (r, h * 0.85), (r * 0.9, h * 0.92), (r * 0.9, h)]
    rows = []
    for rr, z in prof:
        rows.append([bm.verts.new((rr * math.cos(2 * math.pi * i / N), rr * math.sin(2 * math.pi * i / N), z)) for i in range(N)])
    for a, b in zip(rows[:-1], rows[1:]): P.bridge(bm, a, b)
    bm.faces.new(rows[0][::-1])
    o = P.new_obj(name, bm, g, coll)
    s = o.modifiers.new("t", 'SOLIDIFY'); s.thickness = 0.005; s.offset = -1
    o["inner_r"] = r - 0.006; o["h"] = h
    return o


# ------------------------------------------------------------------ hourglass
def hourglass(coll, name="Hourglass", h=0.30):
    wood = M("HGWood", (0.25, 0.11, 0.04), 0.45); gl = M("HGGlass", (1, 1, 1), 0.02, Transmission_Weight=1.0, IOR=1.45)
    sand = M("Sand", (0.85, 0.66, 0.38), 0.9)
    root = bpy.data.objects.new(name, None); coll.objects.link(root)
    for z in (0.012, h - 0.012):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.085, radius2=0.085, depth=0.024, matrix=Matrix.Translation((0, 0, z)))
        o = P.new_obj(name + f"Plate{z:.2f}", bm, wood, coll); o.parent = root
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.008, radius2=0.008, depth=h - 0.02,
                                                matrix=Matrix.Translation((0.07 * math.cos(a), 0.07 * math.sin(a), h / 2)))
        o = P.new_obj(name + f"Post{k}", bm, wood, coll); o.parent = root
    # glass: two bulbs joined at a narrow neck
    bm = bmesh.new(); N = 32; rows = []
    for k in range(25):
        t = k / 24; z = 0.025 + (h - 0.05) * t
        rr = 0.006 + 0.052 * abs(math.sin(math.pi * t)) ** 0.7 if abs(t - 0.5) > 0.02 else 0.006
        rr = max(0.006, 0.055 * (abs(t - 0.5) * 2) ** 0.55 * math.sin(math.pi * min(1, (0.5 - abs(t - 0.5)) * 2 + 0.25)))
        rows.append([bm.verts.new((rr * math.cos(2 * math.pi * i / N), rr * math.sin(2 * math.pi * i / N), z)) for i in range(N)])
    for a, b in zip(rows[:-1], rows[1:]): P.bridge(bm, a, b)
    gobj = P.new_obj(name + "Glass", bm, gl, coll); gobj.parent = root
    # sand bodies (scaled over time by the shot): top cone (inverted) and bottom heap
    bt = bmesh.new(); bmesh.ops.create_cone(bt, cap_ends=True, segments=32, radius1=0.045, radius2=0.005, depth=0.07, matrix=Matrix.Translation((0, 0, 0.035)))
    top = P.new_obj(name + "SandTop", bt, sand, coll); top.parent = root; top.location = (0, 0, h / 2 + 0.012)
    bb = bmesh.new(); bmesh.ops.create_cone(bb, cap_ends=True, segments=32, radius1=0.045, radius2=0.004, depth=0.06, matrix=Matrix.Translation((0, 0, 0.03)))
    bot = P.new_obj(name + "SandBottom", bb, sand, coll); bot.parent = root; bot.location = (0, 0, 0.027)
    bs = bmesh.new(); bmesh.ops.create_cone(bs, cap_ends=True, segments=8, radius1=0.0015, radius2=0.0015, depth=h / 2 - 0.03, matrix=Matrix.Translation((0, 0, h / 4)))
    stream = P.new_obj(name + "Stream", bs, sand, coll); stream.parent = root; stream.location = (0, 0, 0.03)
    return root, top, bot, stream


# ------------------------------------------------------------------ Earth
def earth(coll, name="Earth", radius=1.0, rice_cover=0.0):
    """Earth with NASA Blue Marble texture. A 'RiceCover' value (0..1) in the material, keyable via the
    node 'RiceAmt', fades a grainy white rice layer over the land and then the oceans."""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=radius)
    o = P.new_obj(name, bm, None, coll)
    me = o.data; uv = me.uv_layers.new(name="UV")
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co.normalized()
            u = 0.5 + math.atan2(v.y, v.x) / (2 * math.pi); w = 0.5 + math.asin(max(-1, min(1, v.z))) / math.pi
            uv.data[li].uv = (u, w)
    # fix the seam: polys that straddle u=0/1
    for poly in me.polygons:
        us = [uv.data[li].uv[0] for li in poly.loop_indices]
        if max(us) - min(us) > 0.5:
            for li in poly.loop_indices:
                if uv.data[li].uv[0] < 0.5: uv.data[li].uv[0] += 1.0
    m = bpy.data.materials.new("EarthMat"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(EARTH_IMG); tex.extension = 'REPEAT'
    sep = nt.nodes.new("ShaderNodeSeparateColor"); sep.mode = 'HSV'; nt.links.new(tex.outputs["Color"], sep.inputs["Color"])
    # ocean mask: blue hue (0.5..0.75) with some saturation
    h1 = nt.nodes.new("ShaderNodeMapRange"); h1.inputs["From Min"].default_value = 0.45; h1.inputs["From Max"].default_value = 0.52
    nt.links.new(sep.outputs[0], h1.inputs["Value"])
    h2 = nt.nodes.new("ShaderNodeMapRange"); h2.inputs["From Min"].default_value = 0.80; h2.inputs["From Max"].default_value = 0.72
    nt.links.new(sep.outputs[0], h2.inputs["Value"])
    hm = nt.nodes.new("ShaderNodeMath"); hm.operation = 'MULTIPLY'; nt.links.new(h1.outputs[0], hm.inputs[0]); nt.links.new(h2.outputs[0], hm.inputs[1])
    sm = nt.nodes.new("ShaderNodeMapRange"); sm.inputs["From Min"].default_value = 0.15; sm.inputs["From Max"].default_value = 0.3
    nt.links.new(sep.outputs[1], sm.inputs["Value"])
    ocean = nt.nodes.new("ShaderNodeMath"); ocean.operation = 'MULTIPLY'; nt.links.new(hm.outputs[0], ocean.inputs[0]); nt.links.new(sm.outputs[0], ocean.inputs[1])
    amt = nt.nodes.new("ShaderNodeValue"); amt.name = "RiceAmt"; amt.outputs[0].default_value = rice_cover
    # coverage = clamp(amt*2 - ocean*1) with noisy edge
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    a2 = nt.nodes.new("ShaderNodeMath"); a2.operation = 'MULTIPLY'; a2.inputs[1].default_value = 2.2; nt.links.new(amt.outputs[0], a2.inputs[0])
    s1 = nt.nodes.new("ShaderNodeMath"); s1.operation = 'SUBTRACT'; nt.links.new(a2.outputs[0], s1.inputs[0]); nt.links.new(ocean.outputs[0], s1.inputs[1])
    s2 = nt.nodes.new("ShaderNodeMath"); s2.operation = 'SUBTRACT'; nt.links.new(s1.outputs[0], s2.inputs[0]); nt.links.new(nz.outputs["Fac"], s2.inputs[1])
    cov = nt.nodes.new("ShaderNodeMapRange"); cov.inputs["From Min"].default_value = -0.05; cov.inputs["From Max"].default_value = 0.05
    nt.links.new(s2.outputs[0], cov.inputs["Value"])
    # grainy rice colour
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 400; nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.78, 0.76, 0.7, 1); cr.color_ramp.elements[1].color = (0.97, 0.96, 0.92, 1)
    nt.links.new(vor.outputs["Distance"], cr.inputs["Fac"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'
    nt.links.new(cov.outputs[0], mx.inputs["Factor"]); nt.links.new(tex.outputs["Color"], mx.inputs[6]); nt.links.new(cr.outputs["Color"], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.35; rr.inputs["To Max"].default_value = 0.7
    nt.links.new(cov.outputs[0], rr.inputs["Value"]); nt.links.new(rr.outputs[0], b.inputs["Roughness"])
    me.materials.append(m)
    # atmosphere
    ab = bmesh.new(); bmesh.ops.create_uvsphere(ab, u_segments=64, v_segments=32, radius=radius * 1.015)
    atm = P.new_obj(name + "Atmo", ab, None, coll); am = bpy.data.materials.new("Atmo"); am.use_nodes = True
    ant = am.node_tree; ant.nodes.remove(ant.nodes["Principled BSDF"])
    vol = ant.nodes.new("ShaderNodeVolumeScatter"); vol.inputs["Color"].default_value = (0.4, 0.6, 1.0, 1); vol.inputs["Density"].default_value = 4.0 / radius
    ant.links.new(vol.outputs[0], ant.nodes["Material Output"].inputs["Volume"]); atm.data.materials.append(am)
    atm.parent = o
    return o, amt
