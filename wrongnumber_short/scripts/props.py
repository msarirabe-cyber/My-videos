"""built-in-code props (real sizes): phones, sports duffel bag with zip + two handles, clear zip bag of dried herb."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix, noise
import lib


# ------------------------------------------------------------------ phone
def phone(name, bubbles=()):
    """15 x 7.2 x 0.8 cm black phone, screen faces local +Z, long side local Y (top = +Y).
    bubbles: list of (key, img, x, y, w) in screen metres -> emissive bubble planes (keyed later)"""
    ph = lib.device(name, 0.072, 0.150, 0.008, 0.009, 0.0035, lib.TEX + 'screen_chat.png', emit=2.2, body_rgb=(0.04, 0.04, 0.05))
    ph['bubbles'] = []
    for key, img, x, y, w in bubbles:
        h = w * 100 / 450.0
        m = bubble_mat(name + '_' + key, lib.TEX + img)
        b = lib.screen_plane(name + '_' + key, w, h, m, 0.0042 + 0.0002)
        b.location = (x, y, 0)
        b.parent = ph
        ph['bubbles'] = list(ph['bubbles']) + [b.name]
    return ph


def bubble_mat(name, path):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    em.inputs['Strength'].default_value = 2.2
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.extension = 'CLIP'
    nt.links.new(t.outputs['Color'], em.inputs['Color'])
    nt.links.new(t.outputs['Alpha'], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    m.blend_method = 'HASHED'
    return m


def key_bubble(obj, f_in, dur=6):
    """bubble whooshes up from below into place, scaling 0.3->1 (keyed on scale + offset)"""
    y = obj.location.y
    obj.scale = (0.001,) * 3; obj.keyframe_insert('scale', frame=f_in - 1)
    obj.location.y = y - 0.03; obj.keyframe_insert('location', frame=f_in - 1)
    for k in range(dur + 1):
        t = k / dur
        e = 1 - (1 - t) ** 3
        obj.scale = (0.3 + 0.7 * e,) * 3
        obj.location.y = y - 0.03 * (1 - e)
        obj.keyframe_insert('scale', frame=f_in + k); obj.keyframe_insert('location', frame=f_in + k)


# ------------------------------------------------------------------ herb bag
def herb_bag(name, L=0.30, W=0.22, H=0.075):
    """clear zip bag (30 x 22 cm) stuffed with green dried herb buds, zip strip along the top edge"""
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    # herb filling: lumpy pillow (a cube rounded + noise displace)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=14, use_grid_fill=True)
    for v in bm.verts:
        p = v.co.copy()
        # round it into a pillow
        x, y, z = p.x * 2, p.y * 2, p.z * 2
        r = max(abs(x), abs(y))
        p.z *= (1 - 0.65 * r ** 4)
        v.co = Vector((p.x * (L - 0.03), p.y * (W - 0.035), p.z * H))
        n = noise.noise(Vector((v.co.x * 22, v.co.y * 22, v.co.z * 22))) + 0.5 * noise.noise(Vector((v.co.x * 60, v.co.y * 60, 3.0)))
        v.co += Vector((0, 0, 1)) * 0.011 * n * (1 if v.co.z > 0 else -0.2)
    me = bpy.data.meshes.new(name + '_herb'); bm.to_mesh(me); bm.free()
    herb = lib._obj(name + '_herb', me)
    for p in me.polygons: p.use_smooth = True
    sub = herb.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    herb.data.materials.append(herb_mat(name))
    herb.parent = root; herb.location.z = H / 2 + 0.004
    # clear bag around it (thin, slightly larger), zip strip
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=6, use_grid_fill=True)
    for v in bm.verts:
        x, y, z = v.co.x * 2, v.co.y * 2, v.co.z * 2
        r = max(abs(x), abs(y))
        zz = z * (1 - 0.8 * r ** 6)
        v.co = Vector((x * L / 2, y * W / 2, zz * (H / 2 + 0.006)))
    me = bpy.data.meshes.new(name + '_plastic'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    bag = lib._obj(name + '_plastic', me)
    bag.data.materials.append(plastic_mat(name))
    bag.parent = root; bag.location.z = H / 2 + 0.004
    zp = lib.box_obj(name + '_zip', (0, W / 2 - 0.012, H / 2 + 0.006), (L * 0.98, 0.010, 0.004), lib.mat(name + '_zipm', (0.75, 0.82, 0.9), 0.25, alpha=1.0), bevel=0.0015)
    zp.parent = bag
    root['parts'] = [herb.name, bag.name, zp.name]
    return root


def herb_mat(name):
    m = bpy.data.materials.new(name + '_herbm'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 70
    noi = nt.nodes.new('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 90; noi.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector']); nt.links.new(tc.outputs['Object'], noi.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    cr = ramp.color_ramp
    cr.elements[0].position = 0.3; cr.elements[0].color = (0.035, 0.06, 0.012, 1)
    cr.elements[1].position = 0.72; cr.elements[1].color = (0.16, 0.24, 0.05, 1)
    e = cr.elements.new(0.985); e.color = (0.42, 0.24, 0.07, 1)                 # orange hairs
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'ADD'
    nt.links.new(noi.outputs['Fac'], mx.inputs[0]); nt.links.new(vor.outputs['Distance'], mx.inputs[1])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 0.55
    nt.links.new(mx.outputs[0], mul.inputs[0]); nt.links.new(mul.outputs[0], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.9; bump.inputs['Distance'].default_value = 0.004
    nt.links.new(vor.outputs['Distance'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.85
    return m


def plastic_mat(name):
    m = bpy.data.materials.new(name + '_plasticm'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.95, 0.97, 1.0, 1)
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.12
    b.inputs['IOR'].default_value = 1.2
    b.inputs['Alpha'].default_value = 0.35
    m.blend_method = 'BLEND'
    return m


# ------------------------------------------------------------------ duffel bag
def duffel(name, L=0.56, D=0.30, color=(0.012, 0.013, 0.016), open_amt=0.0, carried=False):
    """sports duffel lying along local X: barrel 56 x 30 cm, flat-ish bottom, zip along the top with an
    opening (open_amt 0..1 via shape key 'open'), two webbing handles over the top, end panels with piping.
    Origin at the bottom centre. Handles meet above the top at handle_top (local)."""
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    R = D / 2
    segs, rings = 48, 28
    bm = bmesh.new()
    rows = []
    for i in range(rings + 1):
        x = -L / 2 + L * i / rings
        # ends are rounded in: radius shrinks near the ends
        t = abs(x) / (L / 2)
        rk = math.sqrt(max(0.0, 1 - max(0, (t - 0.86) / 0.14) ** 2)) * 0.12 + 0.88 if t > 0.86 else 1.0
        row = []
        for j in range(segs):
            a = 2 * math.pi * j / segs - math.pi / 2         # a=-pi/2 -> bottom
            y = math.cos(a) * R * rk
            z = (math.sin(a) + 1) * R * rk * 0.95 + R * (1 - rk) * 0.95
            if z < 0.035: z = 0.035 * 0.6 + z * 0.4             # flatter bottom
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)
    top_j = segs // 4      # a = 0 ... -> j where a = pi/2 (top) is segs/2
    top_j = segs // 2
    gap = []               # faces along the top between j = top_j-1..top_j (the zip line) -> removed (opening)
    for i in range(rings):
        for j in range(segs):
            jn = (j + 1) % segs
            f = bm.faces.new((rows[i][j], rows[i][jn], rows[i + 1][jn], rows[i + 1][j]))
            if j == top_j - 1 and 2 <= i <= rings - 2:
                gap.append(f)
            if j == top_j and 2 <= i <= rings - 2:
                gap.append(f)
    # end caps
    for i, rev in ((0, True), (rings, False)):
        c = bm.verts.new((rows[i][0].co.x, 0, R * 0.95))
        for j in range(segs):
            jn = (j + 1) % segs
            vs = (rows[i][j], rows[i][jn], c) if not rev else (c, rows[i][jn], rows[i][j])
            bm.faces.new(vs)
    bmesh.ops.delete(bm, geom=gap, context='FACES_ONLY')
    bm.normal_update()
    me = bpy.data.meshes.new(name + '_body'); bm.to_mesh(me); bm.free()
    body = lib._obj(name + '_body', me)
    for p in me.polygons: p.use_smooth = True
    body.parent = root
    # shape keys: basis = closed (lips pulled together), 'open' = lips spread apart
    sk0 = body.shape_key_add(name='Basis')
    sko = body.shape_key_add(name='open')
    zc = R * 0.95
    half = math.pi / segs * 2          # half of the deleted strip (2 segments wide)
    A0 = math.radians(80)
    for v in me.vertices:
        co = v.co.copy()
        a = math.atan2(co.y, co.z - zc)          # 0 at the top, +- towards the sides
        if abs(a) > A0 or abs(a) < 1e-6:
            continue
        r = math.hypot(co.y, co.z - zc)
        env = math.sin(math.pi * min(1, max(0, (co.x + L / 2 * 0.86) / (L * 0.86)))) ** 0.7
        sg = 1 if a > 0 else -1
        u = (abs(a) - half) / (A0 - half)            # 0 at the lip, 1 at A0
        if u < 0: u = 0
        def at(gap, sag):
            aa = sg * (gap + u * (A0 - gap))
            rr = r * (1 - sag * (1 - u) ** 2)
            return Vector((co.x, math.sin(aa) * rr, zc + math.cos(aa) * rr))
        g_closed = half * (1 - env) + 0.012 * env
        sk0.data[v.index].co = at(g_closed, 0.0)
        sko.data[v.index].co = at(half * (1 - env) + math.radians(48) * env, 0.22 * env)
    sko.value = open_amt
    sol = body.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.004; sol.offset = -1
    body.modifiers.new('ws', 'WEIGHTED_NORMAL') if False else None
    fab = lib.fabric(name + '_nylon', color, 0.55, 260, 0.35)
    lining = lib.mat(name + '_lining', (0.02, 0.02, 0.025), 0.8)
    body.data.materials.append(fab); body.data.materials.append(lining)
    sol.material_offset = 1
    # zip tapes + teeth along both lips (follow the lip with shape key -> use a curve hooked? keep simple:
    # dark tape strips modelled as part of the mesh edge via a second solidify rim material)
    sol.material_offset_rim = 1
    # piping around both ends
    pip = lib.mat(name + '_piping', (0.55, 0.56, 0.58), 0.5)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=R * 0.88, minor_radius=0.006, major_segments=48, minor_segments=8,
                                         location=(sx * L / 2 * 0.995, 0, R * 0.95), rotation=(0, math.pi / 2, 0))
        t = bpy.context.object; t.name = name + '_piping'; t.data.materials.append(pip); t.parent = root
        for p in t.data.polygons: p.use_smooth = True
    # handles: two webbing loops from the bag sides up to a grip wrap above the top
    hm = lib.fabric(name + '_web', (0.02, 0.02, 0.025), 0.7, 500, 0.4)
    wrap_m = lib.fabric(name + '_wrap', (0.06, 0.06, 0.07), 0.6, 300, 0.5)
    handles = []
    for side in (-1, 1):
        cu = bpy.data.curves.new(name + '_hcurve', 'CURVE'); cu.dimensions = '3D'
        sp = cu.splines.new('BEZIER')
        # strap ends sit ON the bag surface (radius R + strap half-thickness), not inside it
        ang = math.radians(40); y0 = side * (R + 0.0045) * math.sin(ang); z0 = R * 0.95 + (R + 0.0045) * math.cos(ang)
        if open_amt > 0.5 and not carried:     # open bag lying down: the handles flop down over the sides
            pts = [(-0.14, y0, z0), (0, side * (R + 0.035), R * 1.05), (0.14, y0, z0)]
        else:                                  # straps up; a flat top run where the hand holds them
            pts = [(-0.14, y0, z0), (-0.045, side * 0.0050, 2 * R + 0.13), (0.045, side * 0.0050, 2 * R + 0.13), (0.14, y0, z0)]
        sp.bezier_points.add(len(pts) - 1)
        for k, p in enumerate(pts):
            bp = sp.bezier_points[k]; bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
        if len(pts) == 4:      # flat top: horizontal tangents at the two top points (no overshoot across the middle)
            for k, sx in ((1, -1), (2, 1)):
                bp = sp.bezier_points[k]; bp.handle_left_type = bp.handle_right_type = 'FREE'
                x_, y_, z_ = pts[k]
                bp.handle_left = (x_ - 0.03, y_, z_); bp.handle_right = (x_ + 0.03, y_, z_)
            for k in (0, 3):
                bp = sp.bezier_points[k]; bp.handle_left_type = bp.handle_right_type = 'FREE'
                x_, y_, z_ = pts[k]
                bp.handle_left = (x_, y_, z_ + 0.05); bp.handle_right = (x_, y_, z_ + 0.05)
        cu.bevel_mode = 'PROFILE' if False else 'ROUND'
        cu.extrude = 0.0; cu.bevel_depth = 0.0042; cu.bevel_resolution = 3     # round webbing cord
        h = lib._obj(name + '_handle', cu); h.data.materials.append(hm)
        piv = bpy.data.objects.new(name + '_hpivot%s' % ('L' if side > 0 else 'R'), None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = root; piv.location = (0, y0, z0)
        h.parent = piv; h.location = (0, -y0, -z0)
        handles.append(h)
    # grip wrap holding both handles together at the top
    bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=0.11, vertices=20, location=(0, 0, 2 * R + 0.125), rotation=(0, math.pi / 2, 0))
    g = bpy.context.object; g.name = name + '_grip'; g.data.materials.append(wrap_m); g.parent = root
    g.hide_render = True; g.hide_viewport = True          # no wrap: the two straps meet in the hand
    for p in g.data.polygons: p.use_smooth = True
    md = g.modifiers.new('bev', 'BEVEL'); md.width = 0.004; md.segments = 2
    # zip pull (metal tab) at one end of the zip line
    zp = lib.rounded_slab(name + '_pull', 0.012, 0.035, 0.003, 0.004)
    zp.data.materials.append(lib.mat(name + '_metal', (0.7, 0.7, 0.72), 0.3, 1.0))
    zp.location = (L / 2 * 0.84, 0.0, 2 * R * 0.95 + 0.006); zp.rotation_euler = (math.radians(70), 0, math.radians(90)); zp.parent = root
    root['body'] = body.name
    root['grip'] = g.name
    root['pull'] = zp.name
    root['R'] = R
    root['grip_local'] = (0.0, 0.0, 2 * R + 0.125)
    return root


def set_open(root, value, frame=None):
    body = bpy.data.objects[root['body']]
    kb = body.data.shape_keys.key_blocks['open']
    kb.value = value
    if frame is not None:
        kb.keyframe_insert('value', frame=frame)


def flop_handles(root, f0, f1):
    """handles fall open to the sides (the grip wrap is undone) between frames f0..f1"""
    R = root['R']
    for sd, sg in (('L', 1), ('R', -1)):
        pv = bpy.data.objects[root.name + '_hpivot' + sd]
        pv.rotation_euler.x = 0; pv.keyframe_insert('rotation_euler', frame=f0)
        pv.rotation_euler.x = -sg * math.radians(100); pv.keyframe_insert('rotation_euler', frame=f1)



def glow(mat_owner_root, f0, dur=15, color=(0.7, 1.0, 0.35), strength=0.45):
    """soft highlight pulse on the herb (the named object) for ~0.5 s"""
    herb = bpy.data.objects[mat_owner_root.name + '_herb']
    m = herb.data.materials[0]
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (*color, 1)
    for f, v in ((f0 - 1, 0.0), (f0 + dur // 3, strength), (f0 + 2 * dur // 3, strength), (f0 + dur, 0.0)):
        b.inputs['Emission Strength'].default_value = v
        b.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
