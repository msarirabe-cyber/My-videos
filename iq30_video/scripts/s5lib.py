"""iq30_video scene 5 (hospital) - sets, cast and built props. Builds on build.py / build34.py / sets34.py / cast34.py.
Sets: hospital interior = Kidman Room (already a 2-bed hospital room) for the operating room AND the ward;
exterior = low poly hospital on a street lined with the Buildings set, the ambulance (white van + stripe) parked crooked."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build34 import *          # noqa
import build, build34, sets34
from cast34 import make_head_mask, _height_scale

KID_SCALE = 0.0185             # Kidman_Room.usdz units -> metres (door 2.1 m, beds 2.1 m long)

# ---------------- cast ----------------
CAST5 = {
    #  role:          (src,     variant,  height, label)
    'surgeon':      ('hs',     'scrubs', 1.80, 'Surgeon - psx_high_school, green scrubs + built surgical cap and mask'),
    'or_patient':   ('male02', 'gown',   1.78, 'Patient on the operating table - psx_male_02, pale gown, under a sheet'),
    'nurse':        ('male02', 'nurse',  1.74, 'Nurse - psx_male_02, ceil-blue scrubs'),
    'ward_patient': ('man',    'gown',   1.72, 'Ward patient (shots 3-4) - psx_man, pale hospital gown'),
    'doctor':       ('hs',     'doctor', 1.84, 'Doctor - psx_high_school, white coat, dark trousers'),
}

def load_role5(role):
    src, var, h, _ = CAST5[role]
    if src == 'man': ensure_misha()
    tex = f'{P}{FOLDER[src]}/faces_{var}/face_neutral.png' if var else None
    arm, meshes = load_extra(src, role, tex_img=tex, variant=var, height=h)
    extra = []
    if role == 'surgeon': extra = make_cap_mask(arm, meshes, role)
    return arm, meshes, extra

FOLDER = {'hs': 'psx_high_school', 'male02': 'psx_male_02', 'man': 'psx_man'}

def _head_shell(arm, meshes, name, keep_fn, offset, material):
    """copy of the character's own head skin (faces chosen by keep_fn(center_world, normal_world, eye_z)), pushed
    `offset` m out along the normals, same armature weights -> follows every move and can't clip (like the ski mask)."""
    src = max(meshes, key=lambda o: len(o.data.vertices))
    hidx = {g.index for g in src.vertex_groups if g.name.endswith(('Head', 'HeadTop_End'))}
    nidx = {g.index for g in src.vertex_groups if g.name.endswith('Neck')}
    def w(v, idx): return sum(g.weight for g in v.groups if g.group in idx)
    me = src.data; M = src.matrix_world
    keep_v = {v.index for v in me.vertices if w(v, hidx) > 0.5 or w(v, nidx) > 0.5}
    pts = [M @ v.co for v in me.vertices if v.index in keep_v]
    top = max(p.z for p in pts); hs = _height_scale(meshes)
    eye_z = top - 0.115 * hs; cx = sum(p.x for p in pts) / len(pts)
    bm = bmesh.new(); bm.from_mesh(me)
    kill = []
    for f in bm.faces:
        if not all(v.index in keep_v for v in f.verts): kill.append(f); continue
        c = M @ f.calc_center_median(); n = (M.to_3x3() @ f.normal).normalized()
        if not keep_fn(c, n, eye_z, top, cx, hs): kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.normal_update()
    for v in bm.verts: v.co += v.normal * (offset / max(1e-6, M.to_scale()[0]))
    nm = bpy.data.meshes.new(name); bm.to_mesh(nm); bm.free()
    o = bpy.data.objects.new(name, nm); bpy.context.scene.collection.objects.link(o)
    o.parent = src.parent; o.matrix_parent_inverse = src.matrix_parent_inverse.copy(); o.matrix_world = src.matrix_world.copy()
    for g in src.vertex_groups: o.vertex_groups.new(name=g.name)
    md = o.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    nm.materials.clear(); nm.materials.append(material)
    for p in nm.polygons: p.use_smooth = False
    return o

def make_cap_mask(arm, meshes, name):
    """surgical cap (covers the hair down to the brow / ear tops) and mask (nose to chin, ear to ear), both built from
    the head's own skin so they sit ON the head, never inside it. Eyes and brows stay visible."""
    capm = mat('scrub_cap', (0.24, 0.48, 0.42), rough=0.95, spec=0.05, img=noise_image('cap_tex', (0.24, 0.48, 0.42), 0.02, 16, 41))
    maskm = mat('surg_mask', (0.62, 0.78, 0.82), rough=0.95, spec=0.05, img=noise_image('mask_tex', (0.62, 0.78, 0.82), 0.015, 16, 42))
    def cap(c, n, eye_z, top, cx, hs):
        front = n.y < -0.35
        return c.z > eye_z + 0.032 * hs if front else c.z > eye_z - 0.005 * hs
    def mask(c, n, eye_z, top, cx, hs):
        return (c.z < eye_z - 0.022 * hs) and (c.z > eye_z - 0.135 * hs) and n.y < 0.15
    a = _head_shell(arm, meshes, name + '_cap', cap, 0.007, capm)
    b = _head_shell(arm, meshes, name + '_mask', mask, 0.005, maskm)
    return [a, b]

# ---------------- interior: Kidman Room ----------------
def load_room():
    objs = build._new_objs(lambda: bpy.ops.wm.usd_import(filepath=A + '/buildings/kidman_room/Kidman_Room.usdz', import_textures_mode='IMPORT_PACK'))
    root = build._root(objs, 'SET_room', KID_SCALE)
    for o in objs:
        if o.type != 'MESH': continue
        for sl in o.material_slots:
            m = sl.material
            if not (m and m.node_tree): continue
            for n in m.node_tree.nodes:
                if n.type == 'UVMAP': n.uv_map = o.data.uv_layers[0].name if o.data.uv_layers else ''
                if n.type == 'TEX_IMAGE': n.interpolation = 'Closest'
            if 'GLASS' not in m.name:
                for l in list(m.node_tree.links):
                    if l.to_socket.name == 'Alpha': m.node_tree.links.remove(l)
    ms = [o for o in objs if o.type == 'MESH']
    by = {o.name.split('_0')[0]: o for o in ms}
    return root, ms, by

def room_lights(strength=1.0):
    """flat white fluorescent hospital light: a grid of cool-white ceiling panels + soft fill."""
    build.world((0.85, 0.88, 0.9), 0.2 * strength)
    Ls = []
    for x in (-2.0, 0.0, 2.0):
        for y in (-1.4, 1.2):
            Ls.append(area((x, y, 2.7), (0, 0, 0), 1.2, 45 * strength, (0.92, 0.96, 1.0)))
    return Ls

def floor_z_at(x, y, z0=2.5):
    dg = bpy.context.evaluated_depsgraph_get()
    hit = bpy.context.scene.ray_cast(dg, Vector((x, y, z0)), Vector((0, 0, -1)))
    return hit[1].z if hit[0] else 0.0

# ---------------- exterior ----------------
def load_hospital(front_mid=(0, 0, 0), facing=0.0, height=None):
    """low poly hospital, front (entrance) facing `facing` deg (0 = -Y)."""
    objs = build34._import(A + '/buildings/low_poly_hospital/PublicBuilding_HospitalC.obj')
    for o in list(objs):
        if o.type == 'MESH' and 'Collider' in o.name: objs.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    build34._fix_textures(objs, A + '/buildings/low_poly_hospital/Textures')
    ms = [o for o in objs if o.type == 'MESH']
    build34._unparent_keep(objs)
    for o in ms:
        mw = o.matrix_world.copy(); o.data.transform(mw); o.matrix_world = Matrix(); o.data.update()
    bpy.context.view_layer.update(); lo, hi = build34._mesh_bounds(ms[0])
    n = 0      # blank the 'HOSPITAL' sign: delete the small letter faces on the sign band (front = +X before turning)
    for o in ms:
        bm = bmesh.new(); bm.from_mesh(o.data)
        reg = [f for f in bm.faces if 2.4 < f.calc_center_median().x - (lo.x + hi.x) / 2 < 5.6 and 9.2 < f.calc_center_median().z - lo.z < 10.75
               and abs(f.calc_center_median().y - (lo.y + hi.y) / 2) < 3.6]
        dead = reg
        if reg:
            vs = [v.co for f in reg for v in f.verts]
            SB = (Vector([min(v[i] for v in vs) for i in range(3)]), Vector([max(v[i] for v in vs) for i in range(3)]))
        bmesh.ops.delete(bm, geom=dead, context='FACES'); n += len(dead); bm.to_mesh(o.data); bm.free()
    print('SIGN faces removed', n)
    # a blank sign plate (no text) where the letters were
    b0, b1 = SB; pb = build34._bev_box(((b1.x - b0.x) + 0.04, (b1.y - b0.y), (b1.z - b0.z)), 0.03, 2)
    bmesh.ops.translate(pb, vec=(b0 + b1) / 2 + Vector((0.02, 0, 0)), verts=pb.verts)
    plate = obj_from_bm(pb, 'HOSP_SIGN_BLANK', mat('sign_blank', (0.78, 0.88, 0.92), rough=0.5)); ms.append(plate)
    root = bpy.data.objects.new('HOSPITAL', None); bpy.context.scene.collection.objects.link(root)
    s = height / (hi.z - lo.z) if height else 1.0
    for o in ms:
        o.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
        o.parent = root
    root.scale = (s,) * 3; root.rotation_euler.z = math.radians(facing); root.location = Vector(front_mid)
    bpy.context.view_layer.update()
    return root, ms

# ---------------- built props ----------------
def steel():
    return mat('steel', (0.75, 0.76, 0.78), rough=0.25, spec=0.8, img=noise_image('steel_tex', (0.75, 0.76, 0.78), 0.03, 16, 51))

def make_fork(name='FORK'):
    """19 cm stainless table fork along +X (handle end at origin): flat rounded handle, neck, 4 tines."""
    bm = bmesh.new()
    prof = [(0.0, 0.010, 0.0022), (0.02, 0.0115, 0.0024), (0.08, 0.0095, 0.0022), (0.115, 0.0042, 0.002), (0.13, 0.0045, 0.0018)]
    rings = []
    for x, wy, tz in prof:
        rings.append([bm.verts.new((x, wy * math.cos(a), tz * math.sin(a))) for a in [k * 2 * math.pi / 8 for k in range(8)]])
    for a, b in zip(rings, rings[1:]):
        for k in range(8): bm.faces.new((a[k], a[(k + 1) % 8], b[(k + 1) % 8], b[k]))
    bm.faces.new(rings[0][::-1])
    # head (palm of the fork) + tines
    g = bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(0.022, 0.024, 0.0026), verts=g['verts'])
    bmesh.ops.translate(bm, vec=(0.14, 0, 0.001), verts=g['verts'])
    for i in range(4):
        g = bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(0.042, 0.0034, 0.0022), verts=g['verts'])
        bmesh.ops.translate(bm, vec=(0.17, (i - 1.5) * 0.0062, 0.003), verts=g['verts'])
    o = obj_from_bm(bm, name, steel())
    for p in o.data.polygons: p.use_smooth = False
    return o

def make_banana(name='BANANA'):
    """19 cm curved banana along +X (stem end at origin), 5-sided cross-section, tapered, yellow with brown tips."""
    img = noise_image('banana_tex', (0.92, 0.78, 0.18), 0.04, 16, 61)
    m = mat('banana', (0.92, 0.78, 0.18), rough=0.55, spec=0.3, img=img)
    tip = mat('banana_tip', (0.22, 0.16, 0.08), rough=0.7)
    bm = bmesh.new(); n = 14; rings = []
    for i in range(n + 1):
        t = i / n; ang = (t - 0.5) * math.radians(70); R = 0.16
        cx, cz = R * math.sin(ang), -R * math.cos(ang) + R      # arc, bulging downward
        r = 0.0045 + 0.0175 * math.sin(math.pi * min(1, t * 1.15)) ** 0.7
        if t > 0.92: r = max(0.004, r * (1 - (t - 0.92) * 8))
        tang = Vector((math.cos(ang), 0, math.sin(ang))); nz = Vector((0, 1, 0)).cross(tang).normalized()
        ring = []
        for k in range(5):
            a = k * 2 * math.pi / 5
            p = Vector((cx, 0, cz)) + Vector((0, 1, 0)) * r * math.cos(a) + nz * r * math.sin(a)
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(5): bm.faces.new((a[k], a[(k + 1) % 5], b[(k + 1) % 5], b[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    o = obj_from_bm(bm, name, m); o.data.materials.append(tip)
    for p in o.data.polygons:
        c = p.center
        if c.x < -0.07 or c.x > 0.075: p.material_index = 1
    # stem
    bm = bmesh.new(); g = bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.004, radius2=0.0035, depth=0.025)
    bmesh.ops.rotate(bm, verts=g['verts'], cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'))
    bmesh.ops.translate(bm, vec=(-0.095, 0, 0.03), verts=g['verts'])
    s = obj_from_bm(bm, name + '_stem', mat('banana_stem', (0.35, 0.3, 0.12), rough=0.8)); s.parent = o
    lo, hi = bbox([o, s]); o.data.transform(Matrix.Translation((-lo.x, 0, 0))); s.location.x -= lo.x
    return o

def make_lollipop(name='LOLLIPOP'):
    """round lollipop: 4 cm red/white swirl candy disc on a 10 cm white paper stick, along +X (stick end at origin)."""
    stick = mat('lolly_stick', (0.95, 0.95, 0.92), rough=0.8)
    bm = bmesh.new(); g = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.0022, radius2=0.0022, depth=0.10)
    bmesh.ops.rotate(bm, verts=g['verts'], cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'))
    bmesh.ops.translate(bm, vec=(0.05, 0, 0), verts=g['verts'])
    o = obj_from_bm(bm, name, stick)
    # swirl texture
    import numpy as np
    px = 32; yy, xx = np.mgrid[0:px, 0:px] / px - 0.5; ang = np.arctan2(yy, xx); rad = np.hypot(xx, yy)
    red = (np.sin(ang * 3 + rad * 40) > 0)
    a = np.where(red[..., None], [0.85, 0.08, 0.1, 1], [0.97, 0.95, 0.92, 1]).astype('float32')
    img = bpy.data.images.new('lolly_swirl', px, px, alpha=True); img.pixels.foreach_set(a[::-1].ravel()); img.pack()
    cm = mat('lolly_candy', (0.85, 0.1, 0.1), rough=0.2, spec=0.6, img=img)
    bm = bmesh.new(); g = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.021, radius2=0.021, depth=0.012)
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / 0.044 + 0.5, l.vert.co.y / 0.044 + 0.5)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if not e.is_boundary], offset=0.004, segments=2, affect='EDGES')
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'))
    bmesh.ops.translate(bm, vec=(0.10 + 0.019, 0, 0), verts=bm.verts)
    c = obj_from_bm(bm, name + '_candy', cm); c.parent = o
    return o

def make_ice_pack(name='ICEPACK'):
    """soft blue gel pack 20 x 14 x 3 cm, pillowed (rounded) - origin at the bottom centre."""
    m = mat('icepack', (0.25, 0.55, 0.9), rough=0.25, spec=0.6, img=noise_image('ice_tex', (0.25, 0.55, 0.9), 0.03, 16, 71))
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(0.2, 0.14, 0.03), verts=bm.verts)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    for v in bm.verts:
        fx = 1 - (2 * v.co.x / 0.2) ** 2; fy = 1 - (2 * v.co.y / 0.14) ** 2
        v.co.z *= 0.35 + 0.65 * max(0, fx * fy) ** 0.5
    bmesh.ops.translate(bm, vec=(0, 0, 0.0105), verts=bm.verts)
    o = obj_from_bm(bm, name, m)
    return o

def make_stool(name='STOOL', seat_h=0.55):
    """round medical stool: chrome column on a 5-star base with casters, black padded seat 38 cm."""
    black = mat('stool_pad', (0.05, 0.05, 0.06), rough=0.5, spec=0.3)
    st = steel(); parts = []
    bm = bmesh.new(); g = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.19, radius2=0.19, depth=0.07)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold and len(e.link_faces) == 2 and abs(e.link_faces[0].normal.z) > 0.9 or False], offset=0.02, segments=3, affect='EDGES')
    bmesh.ops.translate(bm, vec=(0, 0, seat_h - 0.035), verts=bm.verts)
    seat = obj_from_bm(bm, name, black); parts.append(seat)
    bm = bmesh.new(); g = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.025, radius2=0.025, depth=seat_h - 0.14)
    bmesh.ops.translate(bm, vec=(0, 0, 0.08 + (seat_h - 0.14) / 2), verts=bm.verts)
    c = obj_from_bm(bm, name + '_col', st); c.parent = seat; parts.append(c)
    for i in range(5):
        a = i * 2 * math.pi / 5
        bm = bmesh.new(); g = bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(0.27, 0.035, 0.03), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.008, segments=2, affect='EDGES')
        bmesh.ops.translate(bm, vec=(0.135, 0, 0.075), verts=bm.verts); bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(a, 3, 'Z'))
        leg = obj_from_bm(bm, name + '_leg%d' % i, st); leg.parent = seat; parts.append(leg)
        bm = bmesh.new(); g = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.03)
        bmesh.ops.translate(bm, vec=(0.25 * math.cos(a), 0.25 * math.sin(a), 0.03), verts=bm.verts)
        cw = obj_from_bm(bm, name + '_wheel%d' % i, black); cw.parent = seat; parts.append(cw)
    return seat, parts

def make_surgery_lamp(name='OR_LAMP', ceiling_z=2.75, loc=(0, 0), lamp_z=1.95):
    """ceiling-mounted surgical light: ceiling plate, drop tube, bent arm, 60 cm round dish with a glowing face."""
    white = mat('lamp_white', (0.88, 0.89, 0.9), rough=0.35, spec=0.5)
    glow = mat('lamp_glow', (1, 1, 0.97), rough=0.3); b = glow.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (1, 1, 0.96, 1); b.inputs['Emission Strength'].default_value = 3.0
    parts = []
    x, y = loc
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.12, radius2=0.12, depth=0.04)
    bmesh.ops.translate(bm, vec=(x, y, ceiling_z - 0.02), verts=bm.verts); p = obj_from_bm(bm, name + '_plate', white); parts.append(p)
    drop = ceiling_z - 0.04 - (lamp_z + 0.28)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.035, radius2=0.035, depth=drop)
    bmesh.ops.translate(bm, vec=(x, y, ceiling_z - 0.04 - drop / 2), verts=bm.verts); parts.append(obj_from_bm(bm, name + '_tube', white))
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(0.5, 0.06, 0.06), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.02, segments=2, affect='EDGES')
    bmesh.ops.translate(bm, vec=(x + 0.22, y, lamp_z + 0.28), verts=bm.verts); parts.append(obj_from_bm(bm, name + '_arm', white))
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.03, radius2=0.03, depth=0.22)
    bmesh.ops.translate(bm, vec=(x + 0.45, y, lamp_z + 0.17), verts=bm.verts); parts.append(obj_from_bm(bm, name + '_yoke', white))
    # dish: lathe profile
    bm = bmesh.new(); prof = [(0.0, 0.13), (0.12, 0.12), (0.26, 0.06), (0.31, 0.0), (0.3, -0.01), (0.0, -0.01)]
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for a, b2 in zip(vs, vs[1:]): bm.edges.new((a, b2))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=24, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.translate(bm, vec=(x + 0.45, y, lamp_z), verts=bm.verts)
    d = obj_from_bm(bm, name + '_dish', white); parts.append(d)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.26, radius2=0.26, depth=0.004)
    bmesh.ops.translate(bm, vec=(x + 0.45, y, lamp_z - 0.013), verts=bm.verts); parts.append(obj_from_bm(bm, name + '_face', glow))
    for o in parts: o.data.polygons.foreach_set('use_smooth', [False] * len(o.data.polygons))
    return parts

def make_monitor(name='MONITOR', loc=(0, 0, 0), heading=0.0):
    """patient heart monitor on a wheeled pole: grey case with a dark screen showing green ECG / blue / yellow traces
    (pictures only, no numbers or text)."""
    import numpy as np
    grey = mat('mon_case', (0.78, 0.79, 0.8), rough=0.4, spec=0.4); st = steel(); black = mat('mon_black', (0.04, 0.04, 0.05), rough=0.5)
    W_, H_ = 128, 96; a = np.zeros((H_, W_, 4), np.float32); a[..., 3] = 1; a[..., :3] = 0.02
    def trace(row, col, fn):
        for x in range(W_):
            y = int(row + fn(x)); a[max(0, y - 1):y + 1, x, :3] = col
    def ecg(x):
        p = x % 32
        return -14 if p == 10 else (10 if p == 11 else (-3 if 18 < p < 22 else 0))
    trace(22, (0.2, 1.0, 0.3), ecg); trace(52, (0.3, 0.7, 1.0), lambda x: -5 * math.sin(x / 6)); trace(78, (1.0, 0.9, 0.2), lambda x: -4 * abs(math.sin(x / 9)))
    img = bpy.data.images.new(name + '_screen', W_, H_, alpha=True); img.pixels.foreach_set(a[::-1].ravel()); img.pack()
    scr = mat(name + '_scr', (0, 0, 0), rough=0.3, img=img)
    nt = scr.node_tree; b = nt.nodes['Principled BSDF']; t = [n for n in nt.nodes if n.type == 'TEX_IMAGE'][0]
    nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.6
    parts = []
    bm = build34._bev_box((0.34, 0.12, 0.27), 0.015, 2); bmesh.ops.translate(bm, vec=(0, 0, 1.35), verts=bm.verts)
    case = obj_from_bm(bm, name, grey); parts.append(case)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new(p) for p in ((-0.14, -0.0605, 1.25), (0.14, -0.0605, 1.25), (0.14, -0.0605, 1.46), (-0.14, -0.0605, 1.46))]
    f = bm.faces.new(vs)
    for l, uvv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = uvv
    s = obj_from_bm(bm, name + '_screen', scr); s.parent = case; parts.append(s)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.018, radius2=0.018, depth=1.2)
    bmesh.ops.translate(bm, vec=(0, 0.02, 0.65), verts=bm.verts); p = obj_from_bm(bm, name + '_pole', st); p.parent = case; parts.append(p)
    for i in range(5):
        an = i * 2 * math.pi / 5
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(0.26, 0.03, 0.025), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0.13, 0, 0.07), verts=bm.verts); bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(an, 3, 'Z'))
        bmesh.ops.translate(bm, vec=(0, 0.02, 0), verts=bm.verts)
        l = obj_from_bm(bm, name + '_leg%d' % i, st); l.parent = case; parts.append(l)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.028)
        bmesh.ops.translate(bm, vec=(0.24 * math.cos(an), 0.02 + 0.24 * math.sin(an), 0.028), verts=bm.verts)
        w = obj_from_bm(bm, name + '_wheel%d' % i, black); w.parent = case; parts.append(w)
    root = bpy.data.objects.new(name + '_root', None); bpy.context.scene.collection.objects.link(root)
    case.parent = root; root.location = loc; root.rotation_euler.z = heading
    return root, parts

def make_crutch(name='CRUTCH', length=1.32):
    """aluminium underarm crutch along +Z (rubber tip at the origin, underarm pad at `length`): two side rails that
    meet below the hand grip, a single adjustable leg, padded grip at 0.80 m, padded top."""
    al = mat('crutch_alu', (0.72, 0.74, 0.78), rough=0.3, spec=0.7); rub = mat('crutch_rubber', (0.06, 0.06, 0.07), rough=0.8, spec=0.1)
    pad = mat('crutch_pad', (0.12, 0.12, 0.13), rough=0.7, spec=0.2)
    parts = []
    def tube(p0, p1, r, m, nm):
        p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r, radius2=r, depth=d.length)
        R = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix()
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=R); bmesh.ops.translate(bm, vec=(p0 + p1) / 2, verts=bm.verts)
        o = obj_from_bm(bm, nm, m); parts.append(o); return o
    j = 0.48 * length; top = length - 0.03; grip = 0.80 / 1.32 * length
    base = tube((0, 0, 0.04), (0, 0, j + 0.02), 0.011, al, name)
    tube((0, 0, 0), (0, 0, 0.05), 0.02, rub, name + '_tip')
    for sx in (-1, 1):
        tube((0, 0, j), (sx * 0.045, 0, j + 0.12), 0.01, al, name + '_rl%d' % sx)
        tube((sx * 0.045, 0, j + 0.12), (sx * 0.045, 0, top), 0.01, al, name + '_rr%d' % sx)
    tube((-0.05, 0, grip), (0.05, 0, grip), 0.017, pad, name + '_grip')
    bm = build34._bev_box((0.13, 0.05, 0.045), 0.018, 3); bmesh.ops.translate(bm, vec=(0, 0, length - 0.0225), verts=bm.verts)
    parts.append(obj_from_bm(bm, name + '_pad', pad))
    for o in parts[1:]: o.parent = base
    return base, parts

def make_cast(name, length, r0, r1):
    """white plaster leg cast as a tube along +Y from the ankle (origin, radius r0) to below the knee (radius r1),
    lumpy gauze surface, open top rim. Scale Y to wrap it on progressively."""
    img = noise_image('cast_tex', (0.93, 0.93, 0.9), 0.035, 32, 81)
    m = mat('cast_white', (0.93, 0.93, 0.9), rough=0.9, spec=0.1, img=img)
    rnd = random.Random(3)
    bm = bmesh.new(); seg = 12; rows = 9; rings = []
    for i in range(rows):
        t = i / (rows - 1); r = r0 + (r1 - r0) * t ** 0.8
        rings.append([bm.verts.new((r * math.cos(a) * (1 + rnd.uniform(-0.03, 0.03)), t * length, r * math.sin(a) * (1 + rnd.uniform(-0.03, 0.03)))) for a in [k * 2 * math.pi / seg for k in range(seg)]])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    o = obj_from_bm(bm, name, m)
    sol = o.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.008; sol.offset = 1
    return o

def load_hbed(name='OR_BED', length=2.15):
    """the Hospital Bed prop (CC BY Ansh_Singla): origin at the floor centre, long axis along +X."""
    objs = build34._import(A + '/props/hospital_bed/source/BED ASSEST_2.fbx')
    keep = [o for o in objs if o.type == 'MESH' and o.name.startswith('NurbsCurve')]
    for o in objs:
        if o not in keep and o.type == 'MESH': bpy.data.objects.remove(o, do_unlink=True)
    build34._unparent_keep(keep); b = keep[0]; b.name = name
    mw = b.matrix_world.copy(); b.data.transform(mw); b.matrix_world = Matrix(); b.data.update()
    lo, hi = build34._mesh_bounds(b)
    if (hi.y - lo.y) > (hi.x - lo.x): b.data.transform(Matrix.Rotation(math.radians(90), 4, 'Z')); lo, hi = build34._mesh_bounds(b)
    b.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
    b.data.transform(Matrix.Scale(length / (hi.x - lo.x), 4)); b.data.update()
    tex = A + '/props/hospital_bed/textures/'
    for s in b.material_slots:
        m = s.material
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE': n.interpolation = 'Closest'
    return b
