"""Props built in code (real sizes, bevelled, real materials): paint roller on a 1.2 m extension
pole, plastic paint tray with blue paint, open 1-gallon paint can (no text), wet blue paint material."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix

PAINT = (0.004, 0.10, 0.85)
ROLLER_R = 0.029            # roller cover radius (with nap)
ROLLER_W = 0.23
POLE_TOP = 1.60             # pole end (local z) ; pole = 0.40..1.60 (1.2 m)
GRIP_R_Z = 1.36             # right hand centre on the pole (local z)
GRIP_L_Z = GRIP_R_Z - 0.40  # left hand 40 cm lower
POLE_R = 0.0125


def mat(name, color, rough=0.5, metal=0.0, coat=0.0, bump=None, spec=0.5):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat:
        b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.02
    if bump:
        sc, st = bump
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = sc; nz.inputs['Detail'].default_value = 8
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = st; bp.inputs['Distance'].default_value = 0.002
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def wet_paint():
    """glossy wet blue paint (high specular, clear coat, faint roller stipple)"""
    m = bpy.data.materials.get('wet_paint')
    if m: return m
    m = mat('wet_paint', PAINT, rough=0.12, coat=1.0, bump=(180, 0.08))
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = 0.8
    return m


def _obj(name, bm, material, coll, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    o.data.materials.append(material)
    return o


def lathe(name, prof, material, coll, seg=40, axis='Z', smooth=True):
    """prof: list of (r, z) from bottom to top; closed by caps where r == 0"""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(seg):
            a, b = rings[i][k], rings[i][(k + 1) % seg]
            c, d = rings[i + 1][(k + 1) % seg], rings[i + 1][k]
            try: bm.faces.new((a, b, c, d))
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    o = _obj(name, bm, material, coll, smooth)
    if axis == 'X':
        o.data.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
    return o


def tube(name, pts, r, material, coll, seg=12):
    """swept circle along a polyline (wire)"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu); coll.objects.link(o); o.data.materials.append(material)
    return o


def roller(coll):
    """paint roller; object origin = roller axle centre, local Z = up the pole, local X = axle"""
    root = bpy.data.objects.new('roller', None); coll.objects.link(root); root.empty_display_size = 0.1
    steel = mat('steel_zinc', (0.62, 0.62, 0.6), rough=0.28, metal=1.0)
    alu = mat('alu_pole', (0.78, 0.78, 0.8), rough=0.22, metal=1.0, bump=(600, 0.02))
    plast = mat('plastic_yellow', (0.75, 0.48, 0.02), rough=0.38)
    grey = mat('plastic_grey', (0.08, 0.08, 0.085), rough=0.45)
    # cover: fuzzy nap soaked in blue paint
    cover = mat('roller_cover', (0.006, 0.09, 0.7), rough=0.35, coat=0.6, bump=(900, 0.35))
    w = ROLLER_W / 2
    prof = [(0.0, -w), (ROLLER_R - 0.004, -w), (ROLLER_R, -w + 0.004), (ROLLER_R, w - 0.004), (ROLLER_R - 0.004, w), (0.0, w)]
    c = lathe('roller_cover', prof, cover, coll, seg=48, axis='X'); c.parent = root
    for s in (-1, 1):
        cap = lathe(f'roller_cap{s}', [(0.0, 0), (0.021, 0), (0.021, 0.006), (0.0, 0.006)], grey, coll, seg=32, axis='X')
        cap.parent = root; cap.location = (s * (w + 0.003) - (0.006 if s > 0 else 0) + (0.0 if s > 0 else -0.0), 0, 0)
    # wire frame: axle out of the +x end, up and back to the centre line, into the handle
    pts = [(w + 0.004, 0, 0), (w + 0.022, 0, 0), (w + 0.03, 0, 0.012), (w + 0.03, 0, 0.07), (w - 0.02, 0, 0.15), (0.02, 0, 0.215), (0, 0, 0.235), (0, 0, 0.26)]
    fr = tube('roller_frame', pts, 0.0032, steel, coll); fr.parent = root
    # handle grip with ridges, threaded socket
    prof = [(0.0, 0.25), (0.011, 0.25), (0.0145, 0.262)]
    for k in range(9):
        z = 0.272 + k * 0.014
        prof += [(0.0165, z), (0.0150, z + 0.007)]
    prof += [(0.0165, 0.40), (0.0135, 0.408), (0.0135, 0.425), (0.0, 0.425)]
    h = lathe('roller_handle', prof, plast, coll, seg=28); h.parent = root
    # 1.2 m aluminium extension pole with end cap
    p = lathe('roller_pole', [(0.0, 0.40), (POLE_R, 0.40), (POLE_R, POLE_TOP - 0.03), (0.0, POLE_TOP - 0.03)], alu, coll, seg=24)
    p.parent = root
    ec = lathe('roller_endcap', [(0.0, POLE_TOP - 0.035), (POLE_R + 0.0015, POLE_TOP - 0.035), (POLE_R + 0.0015, POLE_TOP - 0.006),
                                  (POLE_R - 0.002, POLE_TOP), (0.0, POLE_TOP)], grey, coll, seg=24)
    ec.parent = root
    return root


def place_roller(root, axle, u, xaxis=None):
    """axle centre (world), u = pole direction (unit, roller->hands); axle horizontal unless xaxis given"""
    u = Vector(u).normalized()
    if xaxis is None:
        xaxis = Vector((0, 0, 1)).cross(u)
        if xaxis.length < 1e-4: xaxis = Vector((1, 0, 0))
    xaxis = Vector(xaxis); xaxis = (xaxis - xaxis.dot(u) * u).normalized()
    y = u.cross(xaxis)
    R = Matrix((xaxis, y, u)).transposed()
    root.matrix_world = Matrix.LocRotScale(Vector(axle), R.to_quaternion(), Vector((1, 1, 1)))


def _prism(name, prof, x0, x1, material, coll):
    """side profile polygon [(y, z)...] extruded along x from x0 to x1 (closed solid)"""
    bm = bmesh.new()
    vl = [bm.verts.new((x0, y, z)) for y, z in prof]
    f = bm.faces.new(vl)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    vs = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(x1 - x0, 0, 0), verts=vs)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(name, bm, material, coll, smooth=False)


def tray(coll, at, rot=0.0):
    """plastic paint tray 35 x 40 cm: deep well at the low end, ribbed sloped ramp, rim"""
    root = bpy.data.objects.new('tray', None); coll.objects.link(root)
    pl = mat('tray_plastic', (0.42, 0.44, 0.46), rough=0.42)
    W, L, D, t = 0.33, 0.40, 0.07, 0.003
    well = 0.13
    outer = [(-L / 2, 0.0), (-L / 2 + well, 0.0), (L / 2, D - 0.03), (L / 2, D), (-L / 2, D)]
    inner = [(-L / 2 + t, t), (-L / 2 + well - 0.002, t), (L / 2 - t, D - 0.03 + t * 0.6), (L / 2 - t, D + 0.02), (-L / 2 + t, D + 0.02)]
    body = _prism('tray_body', outer, -W / 2, W / 2, pl, coll)
    cav = _prism('tray_cavity', inner, -W / 2 + t, W / 2 - t, pl, coll)
    bo = body.modifiers.new('cut', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = cav; bo.solver = 'EXACT'
    bpy.context.view_layer.objects.active = body
    with bpy.context.temp_override(object=body, active_object=body):
        bpy.ops.object.modifier_apply(modifier='cut')
    bpy.data.objects.remove(cav, do_unlink=True)
    bv = body.modifiers.new('bevel', 'BEVEL'); bv.width = 0.0012; bv.segments = 2; bv.limit_method = 'ANGLE'
    body.parent = root
    # rim lip
    for nm, sc, loc in (('lipL', (0.012, L + 0.012, 0.004), (-W / 2 - 0.004, 0, D - 0.002)), ('lipR', (0.012, L + 0.012, 0.004), (W / 2 + 0.004, 0, D - 0.002)),
                        ('lipF', (W + 0.02, 0.012, 0.004), (0, -L / 2 - 0.004, D - 0.002)), ('lipB', (W + 0.02, 0.012, 0.004), (0, L / 2 + 0.004, D - 0.002))):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0015, segments=2, affect='EDGES')
        o = _obj('tray_' + nm, bm, pl, coll, smooth=False); o.parent = root; o.scale = sc; o.location = loc
    # ribs on the ramp
    ang = math.atan2(D - 0.03, L - well)
    for k in range(6):
        f = 0.15 + k * 0.14
        y = -L / 2 + well + f * (L - well)
        z = f * (D - 0.03) + t + 0.002
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0012, segments=2, affect='EDGES')
        rib = _obj(f'tray_rib{k}', bm, pl, coll, smooth=False); rib.parent = root
        rib.scale = (W - 0.03, 0.006, 0.004); rib.location = (0, y, z); rib.rotation_euler[0] = ang
    # paint pool in the well + smear up the ramp
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=0.5)
    pool = _obj('tray_paint', bm, wet_paint(), coll); pool.parent = root
    pool.scale = (W - 2 * t - 0.001, well + 0.03, 1); pool.location = (0, -L / 2 + (well + 0.03) / 2 + t, 0.026)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=0.5)
    sm = _obj('tray_smear', bm, wet_paint(), coll); sm.parent = root
    sm.scale = (W - 0.07, 0.12, 1); sm.rotation_euler[0] = ang
    f = 0.32; sm.location = (0, -L / 2 + well + f * (L - well), f * (D - 0.03) + t + 0.0008)
    root.location = (*at, 0); root.rotation_euler[2] = rot
    return root


def paint_can(coll, at, rot=0.0):
    """open 1-gallon metal can (16.5 cm dia, 19 cm tall), bail handle, plain label band (no text),
    blue paint surface and drips; lid lying beside it"""
    root = bpy.data.objects.new('can', None); coll.objects.link(root)
    tin = mat('tin', (0.7, 0.7, 0.68), rough=0.25, metal=1.0)
    label = mat('can_label', (0.55, 0.52, 0.45), rough=0.55)
    R, H = 0.0825, 0.19
    body = lathe('can_body', [(0.0, 0.0), (R - 0.004, 0.0), (R, 0.004), (R, 0.012), (R - 0.0015, 0.015), (R - 0.0015, H - 0.016),
                              (R, H - 0.012), (R + 0.002, H - 0.004), (R + 0.002, H), (R - 0.006, H), (R - 0.006, H - 0.008),
                              (R - 0.004, H - 0.012), (R - 0.004, 0.01), (0.0, 0.01)], tin, coll, seg=56)
    body.parent = root
    lb = lathe('can_label', [(R - 0.0012, 0.03), (R - 0.0008, 0.03), (R - 0.0008, H - 0.03), (R - 0.0012, H - 0.03)], label, coll, seg=56)
    lb.parent = root
    # label colour band (plain, no text) - blue stripe shows the paint colour
    st = lathe('can_stripe', [(R - 0.0006, 0.07), (R - 0.0004, 0.07), (R - 0.0004, 0.105), (R - 0.0006, 0.105)], wet_paint(), coll, seg=56)
    st.parent = root
    surf = lathe('can_paint', [(0.0, H - 0.022), (R - 0.004, H - 0.022)], wet_paint(), coll, seg=56); surf.parent = root
    # drips over the rim
    for k, a in enumerate((0.3, 1.4, 2.2)):
        ln = 0.03 + 0.025 * k
        d = lathe(f'can_drip{k}', [(0.0, -ln), (0.004, -ln + 0.004), (0.005, -0.006), (0.006, 0.0), (0.0, 0.002)], wet_paint(), coll, seg=12)
        d.parent = root; d.location = (math.cos(a) * (R + 0.0025), math.sin(a) * (R + 0.0025), H - 0.002)
        d.scale = (1, 0.55, 1); d.rotation_euler[2] = a
    # wire bail handle (semicircle) folded down against the side of the can
    pts = [(math.cos(math.pi * k / 16) * (R + 0.005), 0.0, math.sin(math.pi * k / 16) * 0.12) for k in range(17)]
    bail = tube('can_bail', pts, 0.0018, tin, coll)
    bail.parent = root; bail.location = (0, 0, H - 0.035)
    bail.rotation_euler[0] = math.radians(-100)
    # bail would cut through the can side: bend it out - tilt the ring outward a bit more on the far side
    for k, a in enumerate((0, math.pi)):
        e = lathe(f'can_ear{k}', [(0.0, -0.008), (0.006, -0.008), (0.006, 0.008), (0.0, 0.008)], tin, coll, seg=16, axis='X')
        e.parent = root; e.location = (math.cos(a) * (R + 0.002), 0, H - 0.035); e.scale = (0.4, 1, 1)
    # lid on the floor beside the can (paint side up)
    lid = lathe('can_lid', [(0.0, 0.0), (R - 0.004, 0.0), (R + 0.001, 0.002), (R + 0.001, 0.008), (R - 0.006, 0.008), (R - 0.008, 0.004), (0.0, 0.004)], tin, coll, seg=48)
    lid.parent = root; lid.location = (0.16, 0.06, 0.0)
    lp = lathe('can_lid_paint', [(0.0, 0.0045), (R - 0.012, 0.0045)], wet_paint(), coll, seg=40); lp.parent = lid
    root.location = (*at, 0); root.rotation_euler[2] = rot
    return root


def floor_paint(coll, X0, X1, Y0, Y1, img_name='paint_mask'):
    """the wet paint layer on the floor: plane over the room, alpha from a (sequence) mask image"""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    me = bpy.data.meshes.new('floor_paint'); bm.to_mesh(me); bm.free()
    uv = me.uv_layers.new(name='UVMap')
    for loop in me.loops:
        co = me.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (co.x + 0.5, co.y + 0.5)
    o = bpy.data.objects.new('floor_paint', me); coll.objects.link(o)
    o.scale = (X1 - X0, Y1 - Y0, 1); o.location = ((X0 + X1) / 2, (Y0 + Y1) / 2, 0.0028)
    m = bpy.data.materials.new('floor_paint_mat'); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (*PAINT, 1); b.inputs['Roughness'].default_value = 0.08
    b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.02
    b.inputs['Specular IOR Level'].default_value = 0.8
    t = N.new('ShaderNodeTexImage'); t.name = 'MASK'; t.interpolation = 'Linear'; t.extension = 'CLIP'
    # stipple + edge thickness bump
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 140; nz.inputs['Detail'].default_value = 6
    mx = N.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; L.new(nz.outputs['Fac'], mx.inputs[0]); mx.inputs[1].default_value = 0.25
    L.new(t.outputs['Color'], mx.inputs[2])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25; bp.inputs['Distance'].default_value = 0.003
    L.new(mx.outputs[0], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    L.new(t.outputs['Color'], b.inputs['Alpha'])
    m.blend_method = 'HASHED' if hasattr(m, 'blend_method') else None
    o.data.materials.append(m)
    o.visible_shadow = False
    return o, t
