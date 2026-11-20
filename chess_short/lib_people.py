"""Characters, accessories, props and posing tools for the Franz Reichelt short."""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Quaternion
import lib_char as C

# ---------------------------------------------------------------- materials
def mat(name, col, rough=0.6, metal=0.0, sheen=0.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    return m


def recolor(mesh_obj, tint, sat=0.15, val=0.5, rough=None):
    """Keep the texture detail, but desaturate it and multiply by a tint colour."""
    for slot in mesh_obj.material_slots:
        m = slot.material.copy(); slot.material = m
        nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        inp = b.inputs["Base Color"]
        src = inp.links[0].from_socket if inp.links else None
        hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat
        hs.inputs["Value"].default_value = val
        mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
        mul.inputs["Factor"].default_value = 1.0; mul.inputs[7].default_value = (*tint, 1)
        if src:
            nt.links.new(src, hs.inputs["Color"])
        else:
            hs.inputs["Color"].default_value = inp.default_value
        nt.links.new(hs.outputs[0], mul.inputs[6]); nt.links.new(mul.outputs[2], inp)
        if rough is not None:
            r = b.inputs["Roughness"]
            for lk in list(r.links): nt.links.remove(lk)
            r.default_value = rough


def solid_cloth(mesh_obj, col, rough=0.8, scale=900, bump=0.15):
    """Replace a texture with a plain wool colour + fine weave bump (removes modern prints like shirt stripes)."""
    for slot in mesh_obj.material_slots:
        m = slot.material.copy(); slot.material = m
        nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        for lk in list(b.inputs["Base Color"].links): nt.links.remove(lk)
        b.inputs["Base Color"].default_value = (*col, 1)
        for lk in list(b.inputs["Roughness"].links): nt.links.remove(lk)
        b.inputs["Roughness"].default_value = rough
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        if not b.inputs["Normal"].links: nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])


def flatten_hair(hair_obj, skin_obj, offset=0.006):
    """Pomade look: shrinkwrap the hair close to the skull (keeps the model's own hairline)."""
    sw = hair_obj.modifiers.new("slick", 'SHRINKWRAP'); sw.target = skin_obj
    sw.wrap_method = 'NEAREST_SURFACEPOINT'; sw.wrap_mode = 'OUTSIDE_SURFACE'; sw.offset = offset
    sm = hair_obj.modifiers.new("slick_smooth", 'SMOOTH'); sm.iterations = 3; sm.factor = 0.5
    bpy.context.view_layer.update()


def silk_mat():
    m = mat("Silk", (0.80, 0.74, 0.62), rough=0.32, sheen=0.6)
    return m


def link(o, coll):
    for c in list(o.users_collection): c.objects.unlink(o)
    coll.objects.link(o)


def new_obj(name, bm, material, coll, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    if material: o.data.materials.append(material)
    for p in o.data.polygons: p.use_smooth = smooth
    return o


def parent_to_bone(o, arm, bone_name):
    mw = o.matrix_world.copy()
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = bone_name
    bpy.context.view_layer.update()
    o.matrix_world = mw


# ---------------------------------------------------------------- posing
def _to_arm_dir(arm, v):
    return (arm.matrix_world.inverted().to_3x3() @ v).normalized()


def aim(arm, pbone, direction, up=None):
    """Rotate pose bone so its +Y axis points along a WORLD direction (rest-pose independent).
    If up is given, twist so the bone's +Z points as close as possible to that world direction."""
    bpy.context.view_layer.update()
    M = pbone.matrix.copy()
    R = M.to_3x3()
    y = R.col[1].normalized(); d = _to_arm_dir(arm, direction)
    R = y.rotation_difference(d).to_matrix() @ R
    if up is not None:
        u = _to_arm_dir(arm, up); u = (u - d * u.dot(d))
        if u.length > 1e-6:
            u.normalize(); z = R.col[2].normalized()
            ang = math.atan2(d.dot(z.cross(u)), z.dot(u))
            R = Matrix.Rotation(ang, 3, d) @ R
    N = R.to_4x4(); N.translation = M.translation
    pbone.matrix = N
    bpy.context.view_layer.update()


def wpos(arm, pbone, tail=False):
    bpy.context.view_layer.update()
    return arm.matrix_world @ (pbone.tail if tail else pbone.head)


def two_bone_ik(arm, upper, lower, end, target, pole):
    S = wpos(arm, upper); E0 = wpos(arm, lower); H0 = wpos(arm, end)
    l1 = (E0 - S).length; l2 = (H0 - E0).length
    T = Vector(target); d = min((T - S).length, (l1 + l2) * 0.995)
    dST = (T - S).normalized(); T = S + dST * d
    a = (l1 * l1 + d * d - l2 * l2) / (2 * d); h = math.sqrt(max(l1 * l1 - a * a, 0))
    p = Vector(pole) - S; pp = p - dST * p.dot(dST)
    pp = pp.normalized() if pp.length > 1e-6 else Vector((0, 0, -1))
    E = S + dST * a + pp * h
    aim(arm, upper, E - S); aim(arm, lower, T - E)
    return E


def curl_finger(arm, side, finger, angles, axis='X'):
    ax = Vector((1, 0, 0)) if axis == 'X' else Vector((0, 0, 1))
    for i, a in enumerate(angles):
        try:
            b = C.pb(arm, f"{side}Hand{finger}{i + 1}")
        except KeyError:
            continue
        b.rotation_mode = 'QUATERNION'
        b.rotation_quaternion = b.rotation_quaternion @ Quaternion(ax, math.radians(a))
    bpy.context.view_layer.update()


def fist(arm, side, amount=1.0, sign=1, thumb=(30, 35, 30)):
    reset_fingers(arm, side)
    for f in ("Index", "Middle", "Ring", "Pinky"):
        curl_finger(arm, side, f, [sign * amount * x for x in (75, 85, 60)])
    curl_finger(arm, side, "Thumb", [sign * amount * x for x in thumb], axis='X')   # wraps over the fingers


def palm_center(arm, side):
    k = [wpos(arm, C.pb(arm, f"{side}Hand{f}1")) for f in ("Index", "Middle", "Ring", "Pinky")]
    w = wpos(arm, C.pb(arm, f"{side}Hand"))
    c = sum(k, Vector()) / 4
    return (c + w) / 2, (k[0] - k[3]).normalized(), (c - w).normalized()


def body_frame(arm):
    """(left, forward) unit vectors of the character, from its hips (works for any facing)."""
    l = (wpos(arm, C.pb(arm, "LeftUpLeg")) - wpos(arm, C.pb(arm, "RightUpLeg"))); l.z = 0; l.normalize()
    f = l.cross(Vector((0, 0, 1))).normalized()
    return l, f


def arms_down(arm, out=0.12, fwd=0.04, bend=0.18):
    """Natural relaxed arms (any facing)."""
    L, Fw = body_frame(arm); Z = Vector((0, 0, 1))
    for side, s in (("Left", 1), ("Right", -1)):
        up = C.pb(arm, f"{side}Arm"); lo = C.pb(arm, f"{side}ForeArm"); hd = C.pb(arm, f"{side}Hand")
        aim(arm, up, L * (s * out) + Fw * fwd - Z)
        aim(arm, lo, L * (s * out * 0.4) + Fw * (fwd + bend) - Z)
        aim(arm, hd, L * (s * out * 0.2) + Fw * (fwd + bend * 0.8) - Z)


def relax_fingers(arm, sign=1):
    for side, sg in (("Left", sign), ("Right", -sign)):
        for f in ("Index", "Middle", "Ring", "Pinky"):
            curl_finger(arm, side, f, [sg * x for x in (18, 22, 12)])
        curl_finger(arm, side, "Thumb", [sg * 8, sg * 8, 0], axis='X')


# ---------------------------------------------------------------- hats / headgear
def head_points(ch, zmin):
    pts = []
    for o in ch["meshes"]:
        if not o.visible_get(): continue
        mn = o.material_slots[0].material.name if o.material_slots else ""
        if any(k in mn for k in ("Hair", "Skin", "Bodymat", "Body")):
            pts += [w for w in C.eval_verts(o) if w.z > zmin]
    return pts


def _ellipse_fit(pts, cx, cy, margin):
    rx = max(abs(p.x - cx) for p in pts) + margin
    ry = max(abs(p.y - cy) for p in pts) + margin
    return rx, ry


def lathe_ring(bm, rx, ry, z, n=40, cx=0, cy=0):
    return [bm.verts.new((cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n), z)) for i in range(n)]


def bridge(bm, a, b):
    n = len(a)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))


def make_hat(ch, kind, coll, color=(0.03, 0.03, 0.035)):
    """kind: 'bowler', 'kepi', 'flatcap'. Fitted to the head so no hair pokes through."""
    arm = ch["arm"]; hb = C.pb(arm, "Head")
    top = max(p.z for p in head_points(ch, 0))
    base_z = {"bowler": top - 0.085, "kepi": top - 0.075, "flatcap": top - 0.07}[kind]
    pts = head_points(ch, base_z)
    cx = sum(p.x for p in pts) / len(pts); cy = sum(p.y for p in pts) / len(pts)
    rx, ry = _ellipse_fit(pts, cx, cy, 0.006)
    bm = bmesh.new(); rings = []
    if kind == "bowler":
        prof = [(1.0, 0.0), (1.0, 0.04), (0.97, 0.075), (0.88, 0.105), (0.68, 0.128), (0.38, 0.14), (0.0, 0.143)]
        for f, dz in prof: rings.append(lathe_ring(bm, rx * f + 1e-4, ry * f + 1e-4, base_z + dz, cx=cx, cy=cy))
        brim_in = lathe_ring(bm, rx, ry, base_z, cx=cx, cy=cy)
        brim_out = lathe_ring(bm, rx * 1.38, ry * 1.32, base_z + 0.012, cx=cx, cy=cy)
        brim_lip = lathe_ring(bm, rx * 1.42, ry * 1.36, base_z + 0.02, cx=cx, cy=cy)
        for a, b in zip(rings[:-1], rings[1:]): bridge(bm, a, b)
        bridge(bm, brim_out, brim_in); bridge(bm, brim_lip, brim_out)
    elif kind == "kepi":
        prof = [(1.0, 0.0), (0.95, 0.05), (0.88, 0.095), (0.85, 0.098)]
        for f, dz in prof: rings.append(lathe_ring(bm, rx * f, ry * f, base_z + dz, cx=cx, cy=cy - 0.014 * dz / 0.095))
        for a, b in zip(rings[:-1], rings[1:]): bridge(bm, a, b)
        bm.faces.new(rings[-1][::-1])
    elif kind == "flatcap":
        prof = [(1.0, 0.0), (1.08, 0.022), (1.14, 0.04), (1.05, 0.055), (0.6, 0.064), (0.2, 0.067)]
        for f, dz in prof: rings.append(lathe_ring(bm, rx * f, ry * f * 1.12, base_z + dz, cx=cx, cy=cy - 0.03 * dz / 0.067))
        for a, b in zip(rings[:-1], rings[1:]): bridge(bm, a, b)
        bm.faces.new(rings[-1][::-1])
    o = new_obj(ch["name"] + "_" + kind, bm, mat(kind + "Mat", color, 0.6), coll)
    sol = o.modifiers.new("thick", 'SOLIDIFY'); sol.thickness = 0.004; sol.offset = 1
    objs = [o]
    if kind in ("kepi", "flatcap"):   # visor
        vb = bmesh.new(); n = 12
        front = []
        for i in range(n + 1):
            a = math.radians(-150 + 120 * i / n)    # front arc (character faces -Y)
            x = cx + rx * math.cos(a); y = cy + ry * math.sin(a)
            x2 = cx + rx * 1.0 * math.cos(a); y2 = cy + (ry + 0.055) * math.sin(a)
            front.append((vb.verts.new((x, y, base_z + 0.004)), vb.verts.new((x2, y2, base_z - 0.012))))
        for (a1, b1), (a2, b2) in zip(front[:-1], front[1:]): vb.faces.new((a1, a2, b2, b1))
        v = new_obj(ch["name"] + "_visor", vb, mat("Visor", (0.01, 0.01, 0.01), 0.3), coll)
        s2 = v.modifiers.new("thick", 'SOLIDIFY'); s2.thickness = 0.004
        objs.append(v)
    if kind == "kepi":   # red band + badge for a Paris agent
        bb = bmesh.new(); r0 = lathe_ring(bb, rx * 1.003, ry * 1.003, base_z + 0.0, cx=cx, cy=cy)
        r1 = lathe_ring(bb, rx * 0.99, ry * 0.99, base_z + 0.025, cx=cx, cy=cy)
        bridge(bb, r0, r1)
        objs.append(new_obj(ch["name"] + "_kepiband", bb, mat("KepiBand", (0.35, 0.03, 0.03), 0.5), coll))
    tilt = {"bowler": 3, "kepi": 5, "flatcap": 9}[kind]
    pivot = Vector((cx, cy + ry, base_z))      # tip forward around the back edge (front comes down)
    R = (Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(-tilt), 4, 'X') @ Matrix.Translation(-pivot))
    for x in objs: x.matrix_world = R @ x.matrix_world
    bpy.context.view_layer.update()
    for x in objs: parent_to_bone(x, arm, hb.name)
    return objs


def make_collar(ch, coll, col, top_obj):
    """Standing tunic collar: a band around the neck, ray-cast onto the skin + 4 mm."""
    arm = ch["arm"]; nb = C.pb(arm, "Neck"); skin = find_mesh(ch, "Bodymat_1")
    bvh = coat_bvh(skin); n0 = wpos(arm, nb)
    sbm = bmesh.new(); prev = None; first = None; N = 40
    for k in range(N):
        ang = 2 * math.pi * k / N; d = Vector((math.cos(ang), math.sin(ang), 0))
        col_v = []
        for z in (n0.z - 0.035, n0.z + 0.03):
            hit = bvh.ray_cast(Vector((n0.x, n0.y, z)) + d * 0.4, -d)
            p = hit[0] + d * 0.006 if hit[0] else Vector((n0.x, n0.y, z)) + d * 0.07
            col_v.append(sbm.verts.new(p))
        if prev: sbm.faces.new((prev[0], col_v[0], col_v[1], prev[1]))
        else: first = col_v
        prev = col_v
    sbm.faces.new((prev[0], first[0], first[1], prev[1]))
    o = new_obj(ch["name"] + "_collar", sbm, mat("Collar", col, 0.8), coll)
    o.modifiers.new("t", 'SOLIDIFY').thickness = 0.004
    parent_to_bone(o, arm, nb.name)
    return o


def mask_ears(skin, nose):
    """The ears are hidden under the cap's ear flaps; remove them so thin ear tips can't poke through."""
    me = skin.data; vg = skin.vertex_groups.new(name="ears")
    ws = C.eval_verts(skin); mw_inv = skin.matrix_world.inverted()
    head = [w for w in ws if abs(w.z - nose.z) < 0.06 and w.z > nose.z - 0.06]
    ids = []
    for i, w in enumerate(ws):
        if abs(w.x) > 0.066 and abs(w.z - (nose.z + 0.005)) < 0.045 and nose.y + 0.07 < w.y < nose.y + 0.19:
            ids.append(i)
    vg.add(ids, 1.0, 'REPLACE')
    m = skin.modifiers.new("hide_ears", 'MASK'); m.vertex_group = "ears"; m.invert_vertex_group = True
    bpy.context.view_layer.update()
    return len(ids)


def make_leather_cap(ch, coll, nose):
    """1910s aviator leather cap: snug skull, oval face opening, ear flaps, centre seam."""
    arm = ch["arm"]; hb = C.pb(arm, "Head")
    skin = find_mesh(ch, "Skin")
    ch["ears_masked"] = mask_ears(skin, nose)
    pts = [w for w in C.eval_verts(skin) if w.z > nose.z - 0.12]
    top = max(p.z for p in pts)
    cy = (max(p.y for p in pts if p.z > nose.z) + min(p.y for p in pts if p.z > nose.z)) / 2
    rx = max(abs(p.x) for p in pts if p.z > nose.z - 0.02) + 0.008
    ryb = max(p.y for p in pts) - cy + 0.008; ryf = cy - min(p.y for p in pts if p.z > nose.z + 0.04) + 0.006
    rz = top + 0.008 - (nose.z - 0.10); cz = nose.z - 0.10
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=56, v_segments=40, radius=1.0)
    for v in bm.verts:
        if v.co.z < 0:   # lower half: straight sides down to the jaw
            v.co = Vector((v.co.x * rx, cy + v.co.y * (ryb if v.co.y > 0 else ryf), cz + v.co.z * 0.02))
        else:
            v.co = Vector((v.co.x * rx, cy + v.co.y * (ryb if v.co.y > 0 else ryf), cz + v.co.z * rz))
    oz = nose.z - 0.012; orx = 0.062; orz = 0.082
    kill = []
    for f in bm.faces:
        c = f.calc_center_median()
        face_open = c.y < cy - 0.015 and (c.x / orx) ** 2 + ((c.z - oz) / orz) ** 2 < 1.0
        under = c.z < cz + 0.004
        nape = c.y > cy + 0.02 and c.z < nose.z - 0.045
        if face_open or under or nape: kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    o = new_obj(ch["name"] + "_leathercap", bm, leather_mat(), coll)
    sw = o.modifiers.new("fit", 'SHRINKWRAP'); sw.target = skin; sw.wrap_method = 'NEAREST_SURFACEPOINT'
    sw.wrap_mode = 'OUTSIDE_SURFACE'; sw.offset = 0.007
    o.modifiers.new("sm", 'SMOOTH').iterations = 6
    o.modifiers.new("sub", 'SUBSURF').levels = 1
    sol = o.modifiers.new("thick", 'SOLIDIFY'); sol.thickness = 0.005; sol.offset = 1
    parts = [o]
    # centre seam (front to back over the crown)
    cu = bpy.data.curves.new(ch["name"] + "_capseam", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.004
    bvh = coat_bvh(o); seam_pts = []
    for k in range(25):
        ang = math.radians(55 + 115 * k / 24)          # from the forehead edge over the crown to the back
        d = Vector((0, -math.cos(ang), math.sin(ang)))
        hit = bvh.ray_cast(Vector((0, cy, cz)) + d * 0.4, -d)
        if hit[0]: seam_pts.append(hit[0] + d * 0.002)   # only points that lie on the cap
    sp = cu.splines.new('POLY'); sp.points.add(len(seam_pts) - 1)
    for p_, q in zip(sp.points, seam_pts): p_.co = (q.x, q.y, q.z, 1)
    seam = bpy.data.objects.new(ch["name"] + "_capseam", cu); coll.objects.link(seam); seam.data.materials.append(leather_mat()); parts.append(seam)
    # chin strap from flap to flap under the chin
    cu2 = bpy.data.curves.new(ch["name"] + "_chinstrap", 'CURVE'); cu2.dimensions = '3D'; cu2.bevel_depth = 0.006
    cu2.bevel_resolution = 2
    sp2 = cu2.splines.new('BEZIER'); sp2.bezier_points.add(2)
    chin = min([w for w in pts if abs(w.x) < 0.015 and w.y < cy], key=lambda w: w.z)
    for bp, q in zip(sp2.bezier_points, [Vector((-rx + 0.004, cy - 0.01, cz + 0.006)), Vector((0, chin.y + 0.012, chin.z - 0.008)), Vector((rx - 0.004, cy - 0.01, cz + 0.006))]):
        bp.co = q; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    pass   # chin strap removed: from the side it read as a drooping mustache strand
    for x in parts: parent_to_bone(x, arm, hb.name)
    return parts


def make_mustache(ch, coll, lip, width=0.085, color=(0.02, 0.014, 0.01)):
    """Thick dark 1912 mustache: tapered curve over the upper lip, ends turned slightly down."""
    arm = ch["arm"]; hb = C.pb(arm, "Head")
    cu = bpy.data.curves.new(ch["name"] + "_mustache", 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 0.0085; cu.bevel_resolution = 4; cu.resolution_u = 12
    sp = cu.splines.new('BEZIER'); n = 5; sp.bezier_points.add(n - 1)
    xs = [-1, -0.55, 0, 0.55, 1]; rad = [0.35, 1.0, 0.85, 1.0, 0.35]
    for i, bp in enumerate(sp.bezier_points):
        x = xs[i] * width / 2
        y = lip.y - 0.004 + 0.032 * (xs[i] ** 2)
        z = lip.z + 0.006 - 0.014 * (xs[i] ** 4) + (0.002 if i == 2 else 0)
        bp.co = (x, y, z); bp.handle_left_type = bp.handle_right_type = 'AUTO'; bp.radius = rad[i]
    o = bpy.data.objects.new(ch["name"] + "_mustache", cu); coll.objects.link(o)
    o.data.materials.append(mat("MustacheHair", color, 0.5))
    o.scale = (1, 0.75, 1.0)
    parent_to_bone(o, arm, hb.name)
    return o


def leather_mat():
    m = mat("Leather", (0.035, 0.018, 0.009), 0.5)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 180
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def hair_mat():
    m = mat("SlickHair", (0.012, 0.009, 0.007), 0.28)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
    wv.inputs["Scale"].default_value = 260; wv.inputs["Distortion"].default_value = 3
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, math.radians(90), math.radians(90))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35
    nt.links.new(wv.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def make_slick_hair(ch, coll, nose):
    """Slicked-back pomaded hair: a thin glossy shell over the skull with a hairline, combed lines running back."""
    arm = ch["arm"]; hb = C.pb(arm, "Head")
    skin = find_mesh(ch, "Skin")
    pts = [w for w in C.eval_verts(skin) if w.z > nose.z - 0.02]
    top = max(p.z for p in pts)
    cy = (max(p.y for p in pts) + min(p.y for p in pts)) / 2
    rx = max(abs(p.x) for p in pts if p.z > nose.z + 0.02) + 0.004
    ryb = max(p.y for p in pts) - cy + 0.006; ryf = cy - min(p.y for p in pts if p.z > nose.z + 0.06) + 0.004
    rz = 0.115; cz = top + 0.012 - rz
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=28, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * rx, cy + v.co.y * (ryb if v.co.y > 0 else ryf), cz + v.co.z * rz))
    hairline = nose.z + 0.075
    kill = []
    for f in bm.faces:
        c = f.calc_center_median()
        front = c.y < cy - 0.01
        side_ok = c.z > nose.z + 0.02 + 0.03 * max(0, -(c.y - cy) / ryf)
        if (front and c.z < hairline and abs(c.x) < rx * 0.8) or (not side_ok and c.y < cy + 0.02) or c.z < nose.z - 0.035:
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    o = new_obj(ch["name"] + "_slickhair", bm, hair_mat(), coll)
    sw = o.modifiers.new("fit", 'SHRINKWRAP'); sw.target = skin; sw.wrap_method = 'NEAREST_SURFACEPOINT'
    sw.wrap_mode = 'OUTSIDE_SURFACE'; sw.offset = 0.0025
    sm = o.modifiers.new("smooth", 'SMOOTH'); sm.iterations = 4; sm.factor = 0.6
    sol = o.modifiers.new("thick", 'SOLIDIFY'); sol.thickness = 0.003; sol.offset = 1
    parent_to_bone(o, arm, hb.name)
    return o


def coat_bvh(obj):
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); e = obj.evaluated_get(dg); me = e.to_mesh()
    vs = [e.matrix_world @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]
    e.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs)


def bvh_union(objs):
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); vs = []; fs = []
    for obj in objs:
        e = obj.evaluated_get(dg); me = e.to_mesh(); off = len(vs)
        vs += [e.matrix_world @ v.co for v in me.vertices]; fs += [tuple(i + off for i in p.vertices) for p in me.polygons]
        e.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs)


def make_silk_pack(ch, coll, coat_obj):
    """Big folded silk fabric attached across the shoulders and down the back.
    The back surface is found by ray casting onto the coat; the silk sits 1.5 cm behind it plus its folds."""
    arm = ch["arm"]; sb = C.pb(arm, "Spine2")
    bvh = coat_bvh(coat_obj)
    z0, z1, hw = 0.98, 1.40, 0.20; nx, nz = 60, 36
    ys = [[None] * (nx + 1) for _ in range(nz + 1)]
    for j in range(nz + 1):
        z = z0 + (z1 - z0) * j / nz
        for i in range(nx + 1):
            x = (-hw + 2 * hw * i / nx) * (1 - 0.10 * j / nz)
            hit = bvh.ray_cast(Vector((x, 0.6, z)), Vector((0, -1, 0)))
            ys[j][i] = (x, hit[0].y if hit[0] else None)
    # fill holes with row max, dilate (max filter) for safety, then smooth
    grid_y = []
    for j in range(nz + 1):
        row = [y for _, y in ys[j] if y is not None]; rm = max(row) if row else 0.15
        grid_y.append([y if y is not None else rm for _, y in ys[j]])
    for _ in range(2):
        g2 = [[max(grid_y[jj][ii] for jj in range(max(0, j - 2), min(nz, j + 2) + 1) for ii in range(max(0, i - 2), min(nx, i + 2) + 1))
               for i in range(nx + 1)] for j in range(nz + 1)]
        grid_y = g2
    for _ in range(3):
        grid_y = [[sum(grid_y[jj][ii] for jj in range(max(0, j - 1), min(nz, j + 1) + 1) for ii in range(max(0, i - 1), min(nx, i + 1) + 1)) /
                   len([1 for jj in range(max(0, j - 1), min(nz, j + 1) + 1) for ii in range(max(0, i - 1), min(nx, i + 1) + 1)])
                   for i in range(nx + 1)] for j in range(nz + 1)]
    bm = bmesh.new(); vv = []
    folds = 9
    for j in range(nz + 1):
        z = z0 + (z1 - z0) * j / nz; t = j / nz; row = []
        for i in range(nx + 1):
            u = i / nx; x = ys[j][i][0]
            pleat = 0.5 - 0.5 * math.cos(u * 2 * math.pi * folds)          # 0..1 accordion pleats
            depth = 0.045 * (0.7 + 0.3 * math.sin(t * 5 + u * 3))        # slightly irregular
            bulge = 0.06 * math.sin(math.pi * u) * math.sin(math.pi * min(1, t * 1.2))  # rounded bundle
            row.append(bm.verts.new((x, grid_y[j][i] + 0.015 + pleat * depth + bulge, z)))
        vv.append(row)
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((vv[j][i], vv[j][i + 1], vv[j + 1][i + 1], vv[j + 1][i]))
    roll_pts = [Vector((vv[nz][i].co.x, vv[nz][i].co.y + 0.012, vv[nz][i].co.z + 0.01)) for i in range(0, nx + 1, 3)]
    o = new_obj(ch["name"] + "_silk", bm, silk_mat(), coll)
    sol = o.modifiers.new("thick", 'SOLIDIFY'); sol.thickness = 0.005; sol.offset = 1   # grows outward (away from body)
    o.modifiers.new("sub", 'SUBSURF').levels = 1
    # gathered, rolled top edge of the silk (lies across the shoulder blades)
    cu = bpy.data.curves.new(ch["name"] + "_silkroll", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.022; cu.bevel_resolution = 4
    sp = cu.splines.new('POLY'); sp.points.add(len(roll_pts) - 1)
    for p_, q in zip(sp.points, roll_pts): p_.co = (q.x, q.y, q.z, 1)
    roll = bpy.data.objects.new(ch["name"] + "_silkroll", cu); coll.objects.link(roll); roll.data.materials.append(silk_mat())
    straps = [roll]
    for x in [o] + straps: parent_to_bone(x, arm, sb.name)
    return [o] + straps


def add_buttons_and_belt(ch, coll, top_obj, n=5, brass=True, belt=True):
    """Brass buttons down the front and a leather belt, placed by ray casting onto the tunic."""
    arm = ch["arm"]; sb = C.pb(arm, "Spine1")
    bvh = coat_bvh(top_obj)
    bm_mat = mat("BrassButton", (0.6, 0.42, 0.15), 0.3, metal=1.0) if brass else mat("Btn", (0.01, 0.01, 0.01), 0.4)
    objs = []
    zs = [1.42 - i * 0.075 for i in range(n)]
    for i, z in enumerate(zs):
        hit = bvh.ray_cast(Vector((0, -0.6, z)), Vector((0, 1, 0)))
        if not hit[0]: continue
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.009)
        for v in bm.verts: v.co.y *= 0.5
        b = new_obj(ch["name"] + f"_btn{i}", bm, bm_mat, coll); b.location = hit[0] + Vector((0, -0.004, 0)); objs.append(b)
    if belt:
        bz = 1.04; sbm = bmesh.new(); prev = None; first = None; N = 48
        for k in range(N):
            ang = 2 * math.pi * k / N; d = Vector((math.cos(ang), math.sin(ang), 0))
            hit = bvh.ray_cast(Vector((0, 0, bz)) + d * 0.6, -d)
            p = hit[0] + d * 0.004 if hit[0] else d * 0.17 + Vector((0, 0, bz))
            a = sbm.verts.new((p.x, p.y, bz - 0.025)); b = sbm.verts.new((p.x, p.y, bz + 0.025))
            if prev: sbm.faces.new((prev[0], a, b, prev[1]))
            else: first = (a, b)
            prev = (a, b)
        sbm.faces.new((prev[0], first[0], first[1], prev[1]))
        bt = new_obj(ch["name"] + "_belt", sbm, mat("BeltLeather", (0.01, 0.008, 0.006), 0.35), coll)
        bt.modifiers.new("t", 'SOLIDIFY').thickness = 0.005; objs.append(bt)
    for o in objs: parent_to_bone(o, arm, sb.name)
    return objs


# ---------------------------------------------------------------- characters
def find_mesh(ch, key):
    for o in ch["meshes"]:
        if o.material_slots and key in o.material_slots[0].material.name: return o
    return None


def make_franz(coll, mode="normal", name="Franz"):
    ch = C.import_char("/home/user/My-videos/assets/characters/cool_man/scene.gltf", 1.75, name)
    for o in ch["meshes"] + [ch["arm"]] + [x for x in bpy.data.objects if x.parent and x.parent.name.startswith(name)]:
        pass
    C.clear_anim(ch["arm"])
    arms_down(ch["arm"], out=0.10, fwd=0.03, bend=0.15)
    relax_fingers(ch["arm"])
    g = find_mesh(ch, "Glasses"); g.hide_render = True; g.hide_viewport = True
    hair = find_mesh(ch, "Hair"); top = find_mesh(ch, "Outfit_Top"); bot = find_mesh(ch, "Outfit_Bottom")
    shoe = find_mesh(ch, "Footwear")
    recolor(hair, (0.025, 0.018, 0.012), sat=0, val=0.3, rough=0.35)
    if mode == "normal":
        recolor(top, (0.09, 0.09, 0.10), sat=0.05, val=0.55)
        recolor(bot, (0.07, 0.07, 0.075), sat=0.05, val=0.6)
        recolor(shoe, (0.05, 0.04, 0.035), sat=0.1, val=0.6)
    else:
        recolor(top, (0.42, 0.22, 0.10), sat=0.1, val=0.75)
        recolor(bot, (0.38, 0.20, 0.09), sat=0.1, val=0.75)
        recolor(shoe, (0.06, 0.04, 0.03), sat=0.1, val=0.6)
    bpy.context.view_layer.update()
    skin = find_mesh(ch, "Skin")
    ws = C.eval_verts(skin)
    nose = min([w for w in ws if w.z > 1.45], key=lambda w: w.y)
    lipc = [w for w in ws if abs(w.x) < 0.012 and nose.z - 0.035 < w.z < nose.z - 0.015]
    lip = min(lipc, key=lambda w: w.y)
    extras = [make_mustache(ch, coll, lip)]
    flatten_hair(hair, skin, 0.004)
    hair.modifiers['slick_smooth'].iterations = 8
    hair.data.materials.clear(); hair.data.materials.append(hair_mat())
    if mode == "suit":
        hair.hide_render = True; hair.hide_viewport = True
        extras += make_leather_cap(ch, coll, nose)
        extras += make_silk_pack(ch, coll, top)
    ch["extras"] = extras; ch["meshes_all"] = ch["meshes"]
    for o in [ch["root"]] + [x for x in bpy.data.objects if x.name.startswith(name)]:
        if o.name in bpy.context.scene.collection.objects: link(o, coll)
    return ch


def make_mrman(coll, name, top_tint, bottom_tint, height=1.75, hat=None, hat_color=(0.03, 0.03, 0.035),
               beard=True, moustache=True, skin_val=1.0, solid=False):
    ch = C.import_char("/home/user/My-videos/assets/characters/mr_man_walking/scene.gltf", height, name)
    C.clear_anim(ch["arm"])
    ew = find_mesh(ch, "Eyewear"); ew.hide_render = True; ew.hide_viewport = True
    if not beard:
        b = find_mesh(ch, "Beard"); b.hide_render = True; b.hide_viewport = True
    if not moustache:
        m = find_mesh(ch, "Moustache"); m.hide_render = True; m.hide_viewport = True
    if solid:
        solid_cloth(find_mesh(ch, "Topmat"), top_tint); solid_cloth(find_mesh(ch, "Bottommat"), bottom_tint)
    else:
        recolor(find_mesh(ch, "Topmat"), top_tint, sat=0.05, val=0.55)
        recolor(find_mesh(ch, "Bottommat"), bottom_tint, sat=0.05, val=0.6)
    if hat:
        flatten_hair(find_mesh(ch, "Hairmat"), find_mesh(ch, "Bodymat_1"), 0.006)
    recolor(find_mesh(ch, "Shoesmat"), (0.05, 0.04, 0.035), sat=0.1, val=0.7)
    arms_down(ch["arm"])
    relax_fingers(ch["arm"])
    ch["extras"] = []
    if hat:
        ch["extras"] += make_hat(ch, hat, coll, hat_color)
    return ch


# ---------------------------------------------------------------- props
def make_baton(coll, length=0.55, r=0.017):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r, radius2=r * 0.92, depth=length)
    return new_obj("Baton", bm, mat("BatonWhite", (0.85, 0.84, 0.8), 0.35), coll)


def place_in_fist(obj, arm, side, along_offset=0.0, out=0.0):
    c, across, fingers = palm_center(arm, side)
    z = across.normalized()
    x = fingers.cross(z).normalized(); y = z.cross(x)
    R = Matrix((x, y, z)).transposed()
    # put the object's axis (local Z) across the palm, slightly in from the palm into the curled fingers
    pos = c + fingers * 0.035 + x * out + z * along_offset
    obj.matrix_world = Matrix.Translation(pos) @ R.to_4x4()
    bpy.context.view_layer.update()


def make_film_camera(coll):
    """1912 wooden hand-crank film camera (box body, lens, two side magazines, crank) on a wooden tripod.
    Returns (objects, crank_handle_world_pos_fn). Camera origin = tripod head; lens faces local -Y."""
    wood = mat("CamWood", (0.10, 0.05, 0.02), 0.4)
    brass = mat("Brass", (0.55, 0.38, 0.14), 0.3, metal=1.0)
    black = mat("CamBlack", (0.015, 0.015, 0.015), 0.4)
    objs = []
    def boxo(name, c, s, m, bevel=0.004):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts: v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
        o = new_obj(name, bm, m, coll, smooth=False); o.location = c
        if bevel: bv = o.modifiers.new("b", 'BEVEL'); bv.width = bevel; bv.segments = 2
        objs.append(o); return o
    def cyl(name, c, r, d, m, rot=(0, 0, 0), seg=24):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=d)
        o = new_obj(name, bm, m, coll); o.location = c; o.rotation_euler = rot; objs.append(o); return o
    H = 1.30  # tripod head height
    root = bpy.data.objects.new("FilmCamera", None); coll.objects.link(root)
    boxo("CamBody", (0, 0, H + 0.17), (0.20, 0.36, 0.30), wood)
    boxo("CamPlate", (0, 0, H + 0.01), (0.20, 0.30, 0.02), wood, 0)
    cyl("CamLensHood", (0, -0.21, H + 0.18), 0.045, 0.07, black, rot=(math.radians(90), 0, 0))
    cyl("CamLensRing", (0, -0.18, H + 0.18), 0.052, 0.02, brass, rot=(math.radians(90), 0, 0))
    cyl("CamMagFront", (0, -0.07, H + 0.39), 0.11, 0.07, wood, rot=(0, math.radians(90), 0))
    cyl("CamMagBack", (0, 0.10, H + 0.39), 0.11, 0.07, wood, rot=(0, math.radians(90), 0))
    cyl("CamViewfinder", (-0.115, -0.08, H + 0.27), 0.012, 0.12, brass, rot=(math.radians(90), 0, 0))   # on the side away from the crank
    # crank on the camera's right side (+X); arm radius 0.09, handle sticking out along +X
    crank_axis = Vector((0.135, 0.04, H + 0.17))          # shaft sticks out 7 cm, so the fist stays clear of the box
    hub = cyl("CamCrankHub", crank_axis, 0.016, 0.07, brass, rot=(0, math.radians(90), 0))
    crank = bpy.data.objects.new("CrankPivot", None); crank.location = crank_axis; coll.objects.link(crank)
    ca = boxo("CamCrankArm", (0.175, 0.04, H + 0.17 - 0.045), (0.012, 0.018, 0.10), brass, 0.002)
    ch = cyl("CamCrankHandle", (0.215, 0.04, H + 0.17 - 0.09), 0.011, 0.07, wood, rot=(0, math.radians(90), 0))
    for o in (hub, ca, ch):
        o.location = o.location - crank_axis; o.parent = crank
    # tripod
    for k in range(3):
        a = math.radians(90 + 120 * k)
        foot = Vector((0.42 * math.cos(a), 0.42 * math.sin(a), 0.0)); head = Vector((0.05 * math.cos(a), 0.05 * math.sin(a), H))
        d = head - foot; L = d.length
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts: v.co = Vector((v.co.x * 0.035, v.co.y * 0.022, v.co.z * L))
        leg = new_obj(f"TripodLeg{k}", bm, wood, coll, smooth=False)
        leg.location = (foot + head) / 2
        leg.rotation_mode = 'QUATERNION'; leg.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
        objs.append(leg)
    for o in objs + [crank]:
        if o.parent is None: o.parent = root
    return root, crank, ch


def make_dummy(coll, name="Dummy", pose="sit"):
    """Tailor's mannequin (wooden head, padded linen body) wearing a mini parachute suit.
    pose='sit': seated on the floor at z=0 (local), legs forward. pose='stand': standing, feet at z=0. Faces -Y."""
    linen = mat("Linen", (0.45, 0.38, 0.28), 0.8)
    woodh = mat("DummyWood", (0.25, 0.14, 0.06), 0.5)
    suit = mat("DummySuit", (0.055, 0.03, 0.015), 0.85)
    silk = silk_mat()
    root = bpy.data.objects.new(name, None); coll.objects.link(root)
    parts = []
    def ell(nm, c, r, m, rot=(0, 0, 0)):
        nm = f"{name}_{nm}"
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1)
        for v in bm.verts: v.co = Vector((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2]))
        o = new_obj(nm, bm, m, coll); o.location = c; o.rotation_euler = rot; o.parent = root; parts.append(o); return o
    def limb(nm, a, b, r0, r1, m):
        a = Vector(a); b = Vector(b); d = b - a; nm0 = nm; nm = f"{name}_{nm}"
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r0, radius2=r1, depth=d.length)
        o = new_obj(nm, bm, m, coll); o.location = (a + b) / 2
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(d.normalized())
        o.parent = root; parts.append(o)
        ell(nm0 + "_j", a, (r0 * 1.02,) * 3, m)
        return o
    # seated on floor (z=0), facing -Y, legs straight forward  /  standing
    hip_z = 0.11 if pose == "sit" else 0.86
    ell("D_pelvis", (0, 0, hip_z + 0.06), (0.17, 0.12, 0.10), suit)
    ell("D_torso", (0, 0.01, hip_z + 0.33), (0.17, 0.11, 0.24), suit)
    ell("D_chest", (0, 0.0, hip_z + 0.46), (0.19, 0.115, 0.13), suit)
    limb("D_neck", (0, 0.01, hip_z + 0.56), (0, 0.01, hip_z + 0.64), 0.045, 0.04, linen)
    ell("D_head", (0, 0.0, hip_z + 0.74), (0.085, 0.10, 0.115), woodh)
    for s in (-1, 1):
        if pose == "sit":
            limb(f"D_thigh{s}", (s * 0.09, 0.0, hip_z), (s * 0.10, -0.42, 0.075), 0.075, 0.06, suit)
            limb(f"D_shin{s}", (s * 0.10, -0.42, 0.075), (s * 0.105, -0.82, 0.055), 0.058, 0.045, suit)
            ell(f"D_foot{s}", (s * 0.105, -0.86, 0.075), (0.045, 0.05, 0.075), woodh)
            limb(f"D_uarm{s}", (s * 0.2, 0.0, hip_z + 0.50), (s * 0.26, 0.04, hip_z + 0.24), 0.05, 0.042, suit)
            limb(f"D_farm{s}", (s * 0.26, 0.04, hip_z + 0.24), (s * 0.27, 0.08, 0.045), 0.042, 0.035, suit)
            ell(f"D_hand{s}", (s * 0.27, 0.08, 0.035), (0.03, 0.045, 0.035), woodh)
        else:
            limb(f"D_thigh{s}", (s * 0.09, 0.0, hip_z), (s * 0.10, 0.0, 0.47), 0.075, 0.06, suit)
            limb(f"D_shin{s}", (s * 0.10, 0.0, 0.47), (s * 0.105, 0.0, 0.10), 0.058, 0.045, suit)
            ell(f"D_foot{s}", (s * 0.105, -0.04, 0.045), (0.045, 0.075, 0.045), woodh)
            limb(f"D_uarm{s}", (s * 0.2, 0.0, hip_z + 0.50), (s * 0.24, 0.02, hip_z + 0.23), 0.05, 0.042, suit)
            limb(f"D_farm{s}", (s * 0.24, 0.02, hip_z + 0.23), (s * 0.25, 0.0, hip_z - 0.03), 0.042, 0.035, suit)
            ell(f"D_hand{s}", (s * 0.25, 0.0, hip_z - 0.07), (0.035, 0.03, 0.045), woodh)
    # mini folded silk on the back
    bm = bmesh.new(); nx, nz = 20, 12; g = []
    for j in range(nz + 1):
        z = hip_z + 0.2 + 0.36 * j / nz; row = []
        for i in range(nx + 1):
            u = i / nx; x = -0.15 + 0.3 * u
            y = 0.125 + 0.012 * (0.5 + 0.5 * math.sin(u * math.pi * 10)) + 0.03 * (1 - (2 * u - 1) ** 2)
            row.append(bm.verts.new((x, y, z)))
        g.append(row)
    for j in range(nz):
        for i in range(nx): bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
    sk = new_obj(f"{name}_D_silk", bm, silk, coll); sk.modifiers.new("t", 'SOLIDIFY').thickness = 0.005; sk.parent = root; parts.append(sk)
    return root, parts


# ---------------------------------------------------------------- grips
def reset_fingers(arm, side):
    for f in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
        for i in range(1, 4):
            try:
                b = C.pb(arm, f"{side}Hand{f}{i}")
            except KeyError:
                continue
            b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()


def grip_center(arm, side):
    k = wpos(arm, C.pb(arm, f"{side}HandMiddle1")); t = wpos(arm, C.pb(arm, f"{side}HandMiddle3"))
    k2 = wpos(arm, C.pb(arm, f"{side}HandRing1")); t2 = wpos(arm, C.pb(arm, f"{side}HandRing3"))
    return (k + t + k2 + t2) / 4


def knuckle_axis(arm, side):
    return (wpos(arm, C.pb(arm, f"{side}HandIndex1")) - wpos(arm, C.pb(arm, f"{side}HandPinky1"))).normalized()


def twist_hand(arm, side, across_dir):
    hd = C.pb(arm, f"{side}Hand")
    ax = (wpos(arm, hd, True) - wpos(arm, hd)).normalized()
    cur = knuckle_axis(arm, side); want = Vector(across_dir).normalized()
    cur = (cur - ax * cur.dot(ax)).normalized(); want = (want - ax * want.dot(ax)).normalized()
    ang = math.atan2(ax.dot(cur.cross(want)), cur.dot(want))
    M = hd.matrix.copy(); a_arm = _to_arm_dir(arm, ax)
    R = Matrix.Rotation(ang, 3, a_arm) @ M.to_3x3(); N = R.to_4x4(); N.translation = M.translation
    hd.matrix = N; bpy.context.view_layer.update()


def grip(arm, side, target, finger_dir, across_dir, pole, sign, amount=1.0, iters=14):
    """Put a closed fist around a bar/handle at `target` whose axis is `across_dir`."""
    up = C.pb(arm, f"{side}Arm"); lo = C.pb(arm, f"{side}ForeArm"); hd = C.pb(arm, f"{side}Hand")
    target = Vector(target); fd = Vector(finger_dir).normalized()
    wt = target - fd * 0.09
    for _ in range(iters):
        reset_fingers(arm, side)
        two_bone_ik(arm, up, lo, hd, wt, pole)
        aim(arm, hd, fd)
        twist_hand(arm, side, across_dir)
        fist(arm, side, amount, sign)
        gc = grip_center(arm, side)
        corr = target - gc
        if corr.length > 0.1: corr = corr.normalized() * 0.1
        corr = corr * 0.8
        wt = wt + corr
    return (grip_center(arm, side) - target).length


def rest_hand_on(arm, side, target, finger_dir, pole, sign, iters=5):
    """Open relaxed hand resting with the palm centre on a surface point."""
    up = C.pb(arm, f"{side}Arm"); lo = C.pb(arm, f"{side}ForeArm"); hd = C.pb(arm, f"{side}Hand")
    target = Vector(target); fd = Vector(finger_dir).normalized(); wt = target - fd * 0.06
    for _ in range(iters):
        reset_fingers(arm, side)
        two_bone_ik(arm, up, lo, hd, wt, pole)
        aim(arm, hd, fd)
        for f in ("Index", "Middle", "Ring", "Pinky"):
            curl_finger(arm, side, f, [sign * x for x in (12, 15, 8)])
        c, _, _ = palm_center(arm, side)
        wt = wt + (target - c)
    return (palm_center(arm, side)[0] - target).length


# ---------------------------------------------------------------- natural hand orientation
def _roll(arm, pbone, base, axis_world, ang):
    a = _to_arm_dir(arm, axis_world)
    R = Matrix.Rotation(ang, 3, a) @ base.to_3x3(); N = R.to_4x4(); N.translation = base.translation
    pbone.matrix = N; bpy.context.view_layer.update()


def palm_normal(arm, side):
    """Direction the palm faces, measured from where the curled fingers go."""
    w = wpos(arm, C.pb(arm, f"{side}Hand")); k = wpos(arm, C.pb(arm, f"{side}HandMiddle1"))
    t = wpos(arm, C.pb(arm, f"{side}HandMiddle3"))
    fd = (k - w).normalized(); v = t - k; v = v - fd * v.dot(fd)
    return v.normalized() if v.length > 1e-6 else Vector((0, 0, -1))


def orient_hand(arm, side, finger_dir, palm_dir, sign, curl=(1.0,), fixed_roll=None):
    """Point the hand along finger_dir with the palm facing palm_dir. The roll is split
    50/50 between forearm and wrist and the smallest roll is preferred (no twisted wrists)."""
    lo = C.pb(arm, f"{side}ForeArm"); hd = C.pb(arm, f"{side}Hand")
    fd = Vector(finger_dir).normalized(); pd = Vector(palm_dir); pd = (pd - fd * pd.dot(fd)).normalized()
    base_lo = lo.matrix.copy(); hd.rotation_mode = 'QUATERNION'; base_hq = hd.rotation_quaternion.copy()
    lo_ax = (wpos(arm, lo, True) - wpos(arm, lo)).normalized()
    best = None
    cands = [fixed_roll] if fixed_roll is not None else [2 * math.pi * k / 24 for k in range(-12, 12)]
    for a in cands:
        hd.rotation_quaternion = base_hq
        lo.matrix = base_lo; bpy.context.view_layer.update()
        _roll(arm, lo, base_lo, lo_ax, a * 0.5)
        aim(arm, hd, fd)
        _roll(arm, hd, hd.matrix.copy(), fd, a * 0.5)
        if fixed_roll is not None:
            best = (0, a); break
        fist(arm, side, 1.0, sign)
        score = palm_normal(arm, side).dot(pd) - 0.25 * abs(a) / math.pi
        if best is None or score > best[0]: best = (score, a)
    a = best[1]
    hd.rotation_quaternion = base_hq
    lo.matrix = base_lo; bpy.context.view_layer.update()
    _roll(arm, lo, base_lo, lo_ax, a * 0.5)
    aim(arm, hd, fd)
    _roll(arm, hd, hd.matrix.copy(), fd, a * 0.5)
    reset_fingers(arm, side)
    return a


def grip_bar(arm, side, target, bar_axis, finger_dir, palm_dir, pole, sign, amount=1.0, iters=10, fixed_roll=None, out=None):
    """Closed fist around a bar/handle (axis bar_axis) at target, palm facing palm_dir."""
    up = C.pb(arm, f"{side}Arm"); lo = C.pb(arm, f"{side}ForeArm"); hd = C.pb(arm, f"{side}Hand")
    target = Vector(target); ax = Vector(bar_axis).normalized()
    fd = Vector(finger_dir); fd = (fd - ax * fd.dot(ax)).normalized()
    pd = Vector(palm_dir); pd = (pd - ax * pd.dot(ax) - fd * pd.dot(fd)).normalized()
    wt = target - fd * 0.08 - pd * 0.02
    for _ in range(iters):
        reset_fingers(arm, side)
        two_bone_ik(arm, up, lo, hd, wt, pole)
        a_ = orient_hand(arm, side, fd, pd, sign, fixed_roll=fixed_roll)
        if out is not None: out["roll"] = a_
        fist(arm, side, amount, sign)
        corr = target - grip_center(arm, side)
        if corr.length > 0.1: corr = corr.normalized() * 0.1
        wt = wt + corr * 0.8
    return (grip_center(arm, side) - target).length


def flat_hand_on(arm, side, target, finger_dir, pole, sign, palm_dir=Vector((0, 0, -1)), iters=8, lift=0.018, fixed_roll=None, out=None):
    """Relaxed open hand lying on a surface: palm centre `lift` above target, palm facing palm_dir."""
    up = C.pb(arm, f"{side}Arm"); lo = C.pb(arm, f"{side}ForeArm"); hd = C.pb(arm, f"{side}Hand")
    target = Vector(target) - Vector(palm_dir).normalized() * lift
    fd = Vector(finger_dir).normalized(); wt = target - fd * 0.06
    for _ in range(iters):
        reset_fingers(arm, side)
        two_bone_ik(arm, up, lo, hd, wt, pole)
        a_ = orient_hand(arm, side, fd, palm_dir, sign, fixed_roll=fixed_roll)
        if out is not None: out["roll"] = a_
        for f in ("Index", "Middle", "Ring", "Pinky"):
            curl_finger(arm, side, f, [sign * x for x in (10, 14, 8)])
        curl_finger(arm, side, "Thumb", [sign * 10, sign * 8, 0], axis='X')
        c, _, _ = palm_center(arm, side)
        corr = target - c
        if corr.length > 0.1: corr = corr.normalized() * 0.1
        wt = wt + corr * 0.8
    return (palm_center(arm, side)[0] - target).length
