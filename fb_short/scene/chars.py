"""Import + dress the two allowed character models.
cool_man.zip       -> Jonathan Parker
mr_man_walking.zip -> dad, mom, son, cop1, cop2 (separate imports, re-dressed)
"""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix
from rig import Rig, all_children, short

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'work', 'assets')


def import_gltf(path, tag):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in list(new):
        if o.name.startswith('Icosphere'):
            bpy.data.objects.remove(o)
    new = [o for o in bpy.data.objects if o not in before]
    root = [o for o in new if o.parent is None][0]
    root.name = tag + '_root'
    col = bpy.data.collections.new(tag)
    bpy.context.scene.collection.children.link(col)
    for o in new:
        for c in o.users_collection:
            c.objects.unlink(o)
        col.objects.link(o)
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    arm.name = tag + '_arm'
    acts = {}
    if arm.animation_data:
        for t in arm.animation_data.nla_tracks:
            for s in t.strips:
                if s.action:
                    acts[s.action.name] = s.action
        if arm.animation_data.action:
            acts[arm.animation_data.action.name] = arm.animation_data.action
        import re as _re
        acts = {_re.sub(r'\.\d{3}$', '', k): v for k, v in acts.items()}
        arm.animation_data.action = None
        for t in list(arm.animation_data.nla_tracks):
            arm.animation_data.nla_tracks.remove(t)
    meshes = [o for o in new if o.type == 'MESH']
    for m in meshes:
        m.name = tag + '_' + m.data.materials[0].name.split('.')[0]
    return root, arm, meshes, acts


def scale_to(root, meshes, height):
    bpy.context.view_layer.update()
    zs = [(o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box]
    h = max(zs) - min(zs)
    root.scale = root.scale * (height / h)
    bpy.context.view_layer.update()


def mesh_by_mat(meshes, key):
    return [m for m in meshes if key.lower() in m.data.materials[0].name.lower()]


def tint_material(mat, color, mix=0.85, rough=None, keep_tex=True):
    """Re-color a material: base = mix(texture, color) * color-ish, keeps normal maps."""
    nt = mat.node_tree
    bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    link = bsdf.inputs['Base Color'].links
    src = link[0].from_socket if link else None
    if src is not None and keep_tex:
        bw = nt.nodes.new('ShaderNodeRGBToBW')
        nt.links.new(src, bw.inputs[0])
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type = 'RGBA'
        mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1.0
        # texture luminance (boosted) * target color: keeps folds/weave detail
        ramp = nt.nodes.new('ShaderNodeMapRange')
        nt.links.new(bw.outputs[0], ramp.inputs[0])
        ramp.inputs['From Min'].default_value = 0.0
        ramp.inputs['From Max'].default_value = 0.8
        ramp.inputs['To Min'].default_value = 1.0 - mix
        ramp.inputs['To Max'].default_value = 1.0
        nt.links.new(ramp.outputs[0], mul.inputs[6])
        mul.inputs[7].default_value = (*color, 1)
        nt.links.new(mul.outputs[2], bsdf.inputs['Base Color'])
    else:
        for l in list(link):
            nt.links.remove(l)
        bsdf.inputs['Base Color'].default_value = (*color, 1)
    if rough is not None:
        for l in list(bsdf.inputs['Roughness'].links):
            nt.links.remove(l)
        bsdf.inputs['Roughness'].default_value = rough
    # glTF spec-gloss materials can carry odd specular; tame it
    if 'Specular IOR Level' in bsdf.inputs and not bsdf.inputs['Specular IOR Level'].links:
        bsdf.inputs['Specular IOR Level'].default_value = 0.3


def darken_texture(mat, mult):
    """Multiply the base-color texture by a color (keeps all texture detail)."""
    nt = mat.node_tree
    bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    src = bsdf.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    mx.blend_type = 'MULTIPLY'
    mx.inputs['Factor'].default_value = 1.0
    nt.links.new(src, mx.inputs[6])
    mx.inputs[7].default_value = (*mult, 1)
    nt.links.new(mx.outputs[2], bsdf.inputs['Base Color'])


def plain_mat(name, color, rough=0.6, metal=0.0, emit=None, emit_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_strength
    return m


def knit_mat(name, color, scale=180.0, bump=0.25):
    """Knitted fabric (sweater/beanie/cardigan): color + fine wave bump."""
    m = plain_mat(name, color, rough=0.9)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w = nt.nodes.new('ShaderNodeTexWave')
    w.inputs['Scale'].default_value = scale
    w.inputs['Distortion'].default_value = 2.0
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = bump
    nt.links.new(w.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def verts_weighted_to(obj, bone_keys, thresh=0.5):
    idx = {g.index: g.name for g in obj.vertex_groups}
    out = []
    for v in obj.data.vertices:
        w = sum(g.weight for g in v.groups if any(k in short(idx[g.group]) for k in bone_keys))
        if w >= thresh:
            out.append(v.index)
    return out


def assign_material_to_verts(obj, vids, mat):
    obj.data.materials.append(mat)
    mi = len(obj.data.materials) - 1
    vs = set(vids)
    for p in obj.data.polygons:
        if sum(1 for v in p.vertices if v in vs) * 2 >= len(p.vertices):
            p.material_index = mi


def delete_verts(obj, vids):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in vids], context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()


def attach_to_bone(obj, arm, bone_short, rig_world_scale=1.0):
    """Parent obj to a bone keeping its current world transform."""
    bname = [b.name for b in arm.data.bones if short(b.name) == bone_short][0]
    bpy.context.view_layer.update()
    mw = obj.matrix_world.copy()
    obj.parent = arm
    obj.parent_type = 'BONE'
    obj.parent_bone = bname
    bpy.context.view_layer.update()
    obj.matrix_world = mw
    return obj


def bone_world(arm, bone_short):
    bpy.context.view_layer.update()
    pb = [p for p in arm.pose.bones if short(p.name) == bone_short][0]
    return arm.matrix_world @ pb.matrix


def shrink_sleeves(top, arm):
    """Pull forearm-weighted verts toward the forearm bone axis (skinny bare arm)."""
    bpy.context.view_layer.update()
    idx = {g.index: g.name for g in top.vertex_groups}
    mwi = top.matrix_world.inverted()
    for side in ('Left', 'Right'):
        b = [x for x in arm.data.bones if short(x.name) == side + 'ForeArm'][0]
        h = arm.matrix_world @ b.head_local
        t = arm.matrix_world @ b.tail_local
        ax = (t - h).normalized()
        for v in top.data.vertices:
            w = sum(g.weight for g in v.groups if short(idx[g.group]) in (side + 'ForeArm', side + 'Hand'))
            if w < 0.3:
                continue
            p = top.matrix_world @ v.co
            proj = h + ax * (p - h).dot(ax)
            off = p - proj
            v.co = mwi @ (proj + off * 0.72)


def link_to(col_name, obj):
    col = bpy.data.collections[col_name]
    for c in obj.users_collection:
        c.objects.unlink(obj)
    col.objects.link(obj)


# --------------------------------------------------------------------------- props on people

def make_beanie(tag, head_m, head_top, r):
    """Knit beanie sitting on the head: a squashed hemisphere with a folded cuff."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1)
    o = bpy.context.object
    o.name = tag + '_beanie'
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.12], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    sol = o.modifiers.new('s', 'SOLIDIFY')
    sol.thickness = 0.06
    o.modifiers.new('sub', 'SUBSURF').levels = 1
    o.data.materials.append(knit_mat(tag + '_beanie_mat', (0.018, 0.018, 0.02), scale=260, bump=0.35))
    bpy.ops.object.shade_smooth()
    return o


def head_info(meshes, arm):
    """Center/radii of the head from skin verts weighted to the Head bone (rest pose, world)."""
    bpy.context.view_layer.update()
    pts = []
    for m in meshes:
        if m.name.endswith('_removed'):
            continue
        mn = m.data.materials[0].name.lower()
        if not ('skin' in mn or 'bodymat' in mn or 'body' in mn):
            continue
        idx = {g.index: g.name for g in m.vertex_groups}
        for v in m.data.vertices:
            w = sum(g.weight for g in v.groups if short(idx[g.group]) in ('Head', 'HeadTop_End'))
            if w > 0.6:
                pts.append(m.matrix_world @ v.co)
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return (lo + hi) / 2, (hi - lo) / 2, lo, hi


def make_dome(name, center, radii, cut_z=-0.1, thick=0.012):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=1)
    o = bpy.context.object
    o.name = name
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < cut_z], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    o.scale = radii
    o.location = center
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    sol = o.modifiers.new('s', 'SOLIDIFY')
    sol.thickness = thick
    sol.offset = 1
    bpy.ops.object.shade_smooth()
    return o


def add_beanie(tag, meshes, arm):
    c, r, lo, hi = head_info(meshes, arm)
    hair = [m for m in meshes if 'hair' in m.data.materials[0].name.lower()][0]
    bpy.context.view_layer.update()
    hv = [hair.matrix_world @ v.co for v in hair.data.vertices]
    hlo = Vector([min(p[i] for p in hv) for i in range(3)])
    hhi = Vector([max(p[i] for p in hv) for i in range(3)])
    hc = (hlo + hhi) / 2
    bottom = c.z + r.z * 0.22           # just above the eyebrows
    top = hhi.z + 0.012
    rad = Vector(((hhi.x - hlo.x) / 2 * 0.99, (hhi.y - hlo.y) / 2 * 1.0, (top - bottom) * 0.97))
    # hair under the knit cap is never seen: drop it so no strand pokes through
    mwi = hair.matrix_world
    delete_verts(hair, [v.index for v in hair.data.vertices if (mwi @ v.co).z > bottom + 0.03])
    cen = Vector((hc.x, hc.y, bottom))
    o = make_dome(tag + '_beanie', cen, rad, cut_z=0.0, thick=0.008)
    o.data.materials.append(knit_mat(tag + '_beanie_mat', (0.02, 0.02, 0.023), scale=300, bump=0.5))
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.05, major_segments=48, minor_segments=10)
    cuff = bpy.context.object
    cuff.name = tag + '_beanie_cuff'
    cuff.scale = (rad.x * 1.0, rad.y * 1.0, 0.5 * rad.x)
    cuff.location = cen + Vector((0, 0, 0.012))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    cuff.data.materials.append(o.data.materials[0])
    bpy.ops.object.shade_smooth()
    # tip it back a little: lower over the back of the head
    piv = Vector((hc.x, hc.y, bottom))
    for x in (o, cuff):
        x.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-10), 4, 'X') @ Matrix.Translation(-piv) @ x.matrix_world
        bpy.context.view_layer.update()
        attach_to_bone(x, arm, 'Head')
        link_to(tag, x)
    return o


def add_long_hair(tag, meshes, arm, color):
    """Shoulder-length hair shell behind/around the head (re-styling the model)."""
    c, r, lo, hi = head_info(meshes, arm)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1)
    o = bpy.context.object
    o.name = tag + '_longhair'
    bm = bmesh.new()
    bm.from_mesh(o.data)
    # keep back + sides, open the face
    kill = [v for v in bm.verts if v.co.y < -0.25 and v.co.z < 0.55]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    for v in bm.verts:
        if v.co.z < 0:  # stretch the lower half down to the shoulders, flare out a bit
            v.co.z *= 2.9
            v.co.x *= 1.0 + 0.12 * (-v.co.z)
            v.co.y = v.co.y * 0.85 + 0.12
    bm.to_mesh(o.data)
    bm.free()
    o.scale = (r.x * 1.2, r.y * 1.16, r.z * 1.05)
    o.location = (c.x, c.y + r.y * 0.06, c.z + r.z * 0.12)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    sol = o.modifiers.new('s', 'SOLIDIFY')
    sol.thickness = 0.02
    sol.offset = 1
    o.modifiers.new('sub', 'SUBSURF').levels = 1
    m = plain_mat(tag + '_hairmat', color, rough=0.5)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    w = nt.nodes.new('ShaderNodeTexWave')
    w.wave_type = 'BANDS'
    w.bands_direction = 'X'
    w.inputs['Scale'].default_value = 60
    w.inputs['Distortion'].default_value = 6
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    mapr = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(w.outputs['Fac'], mapr.inputs[0])
    mapr.inputs['To Min'].default_value = 0.6
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1
    mix.inputs[6].default_value = (*color, 1)
    nt.links.new(mapr.outputs[0], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.3
    nt.links.new(w.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    attach_to_bone(o, arm, 'Head')
    link_to(tag, o)
    return o


def add_cap(tag, meshes, arm):
    """Navy police patrol cap: straight band fitted round the head, flat slightly flared crown,
    stiff black visor at the front, gold badge on the front of the crown."""
    c, r, lo, hi = head_info(meshes, arm)
    hair = [m for m in meshes if 'hair' in m.data.materials[0].name.lower()][0]
    bpy.context.view_layer.update()
    bottom = c.z + r.z * 0.22           # sits just above the eyebrows, level all round
    # fit the band around everything (hair + skin) above the band line
    pts = []
    for m in meshes:
        if m.name.endswith('_removed') or m.hide_render:
            continue
        mn = m.data.materials[0].name.lower()
        if not ('hair' in mn or 'skin' in mn or 'bodymat' in mn or 'body' in mn):
            continue
        mw = m.matrix_world
        for v in m.data.vertices:
            p = mw @ v.co
            if bottom - 0.005 < p.z < hi.z + 0.05 and abs(p.x - c.x) < r.x * 1.6 and abs(p.y - c.y) < r.y * 1.6:
                pts.append(p)
    plo = Vector([min(p[i] for p in pts) for i in range(3)])
    phi = Vector([max(p[i] for p in pts) for i in range(3)])
    cx, cy = (plo.x + phi.x) / 2, (plo.y + phi.y) / 2
    rx, ry = (phi.x - plo.x) / 2 + 0.006, (phi.y - plo.y) / 2 + 0.006
    top = max(phi.z, hi.z) + 0.018
    # hair under the cap is never seen
    mwi = hair.matrix_world
    delete_verts(hair, [v.index for v in hair.data.vertices if (mwi @ v.co).z > bottom + 0.02])
    N = 48
    bm = bmesh.new()
    rings = [(bottom, 1.0), (bottom + (top - bottom) * 0.55, 1.0), (top - 0.008, 1.09), (top, 1.08)]
    vs = []
    for z, k in rings:
        vs.append([bm.verts.new((cx + rx * k * math.cos(2 * math.pi * i / N), cy + ry * k * math.sin(2 * math.pi * i / N), z))
                   for i in range(N)])
    for j in range(len(vs) - 1):
        for i in range(N):
            bm.faces.new((vs[j][i], vs[j][(i + 1) % N], vs[j + 1][(i + 1) % N], vs[j + 1][i]))
    bm.faces.new(vs[-1])
    me = bpy.data.meshes.new(tag + '_cap')
    bm.to_mesh(me)
    bm.free()
    crown = bpy.data.objects.new(tag + '_cap', me)
    bpy.context.scene.collection.objects.link(crown)
    sol = crown.modifiers.new('s', 'SOLIDIFY')
    sol.thickness = 0.006
    sol.offset = -1
    crown.modifiers.new('bev', 'BEVEL').width = 0.003
    for poly in me.polygons:
        poly.use_smooth = True
    navy = plain_mat(tag + '_capmat', (0.012, 0.018, 0.05), rough=0.6)
    me.materials.append(navy)
    # black hat band strip
    bm = bmesh.new()
    vb = [[bm.verts.new((cx + rx * 1.004 * math.cos(2 * math.pi * i / N), cy + ry * 1.004 * math.sin(2 * math.pi * i / N), z))
           for i in range(N)] for z in (bottom, bottom + 0.022)]
    for i in range(N):
        bm.faces.new((vb[0][i], vb[0][(i + 1) % N], vb[1][(i + 1) % N], vb[1][i]))
    me2 = bpy.data.meshes.new(tag + '_capband')
    bm.to_mesh(me2)
    bm.free()
    band = bpy.data.objects.new(tag + '_capband', me2)
    bpy.context.scene.collection.objects.link(band)
    band.modifiers.new('s', 'SOLIDIFY').thickness = 0.003
    blk = plain_mat(tag + '_brimmat', (0.008, 0.008, 0.01), rough=0.25)
    me2.materials.append(blk)
    # visor: front half-ring from the band line, reaching ~6 cm out, angled down
    bm = bmesh.new()
    inner, outer = [], []
    M = 20
    for i in range(M + 1):
        a_ = math.pi + math.pi * i / M          # front half (-Y side)
        ca, sa = math.cos(a_), math.sin(a_)
        ext = 0.062 * max(0.0, -sa) ** 0.6     # deepest at the middle, tapering to the sides
        inner.append(bm.verts.new((cx + rx * ca, cy + ry * sa, bottom + 0.002)))
        outer.append(bm.verts.new((cx + (rx + ext * 0.5) * ca, cy + (ry + ext) * sa, bottom + 0.002 - ext * 0.42)))
    for i in range(M):
        bm.faces.new((inner[i], inner[i + 1], outer[i + 1], outer[i]))
    me3 = bpy.data.meshes.new(tag + '_capbrim')
    bm.to_mesh(me3)
    bm.free()
    brim = bpy.data.objects.new(tag + '_capbrim', me3)
    bpy.context.scene.collection.objects.link(brim)
    brim.modifiers.new('s', 'SOLIDIFY').thickness = 0.005
    for poly in me3.polygons:
        poly.use_smooth = True
    me3.materials.append(blk)
    # badge on the front of the crown
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.02, depth=0.005)
    badge = bpy.context.object
    badge.name = tag + '_capbadge'
    zb = bottom + (top - bottom) * 0.55
    badge.rotation_euler = (math.radians(90), 0, 0)
    badge.location = (cx, cy - ry * 1.02 - 0.004, zb)
    badge.data.materials.append(plain_mat(tag + '_gold', (0.8, 0.6, 0.2), rough=0.25, metal=1.0))
    # mesh coords above are rest-pose: parent to the Head bone in its rest position
    prev = arm.data.pose_position
    arm.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    for x in (crown, band, brim, badge):
        attach_to_bone(x, arm, 'Head')
        link_to(tag, x)
    arm.data.pose_position = prev
    bpy.context.view_layer.update()


def add_chest_badge(tag, meshes, arm):
    """Gold shield badge on the left chest + duty belt."""
    top = mesh_by_mat(meshes, 'uniform') or mesh_by_mat(meshes, 'Topmat')
    t = top[0]
    vs = [t.matrix_world @ v.co for v in t.data.vertices]
    zmax = max(v.z for v in vs)
    chest = [v for v in vs if v.x > 0.07 and v.x < 0.13 and abs(v.z - (zmax - 0.2)) < 0.03]
    fy = min(v.y for v in chest)
    bpy.ops.mesh.primitive_cylinder_add(vertices=7, radius=0.03, depth=0.006)
    b = bpy.context.object
    b.name = tag + '_badge'
    b.rotation_euler = (math.radians(90), 0, 0)
    b.location = (0.1, fy - 0.004, zmax - 0.2)
    b.data.materials.append(bpy.data.materials.get(tag + '_gold') or plain_mat(tag + '_gold', (0.8, 0.6, 0.2), rough=0.25, metal=1.0))
    attach_to_bone(b, arm, 'Spine2')
    link_to(tag, b)


def make_sack(name):
    """Burlap burglar sack: lumpy body + gathered neck + tie."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1)
    o = bpy.context.object
    o.name = name
    bm = bmesh.new()
    bm.from_mesh(o.data)
    import random
    rnd = random.Random(4)
    for v in bm.verts:
        z = v.co.z
        if z > 0.55:  # gather toward neck
            k = (z - 0.55) / 0.45
            s = 1 - 0.82 * k
            v.co.x *= s
            v.co.y *= s
            v.co.z = 0.55 + (z - 0.55) * 1.9
        v.co.z *= 1.0
        v.co += v.normal * (rnd.random() * 0.06)
    bm.to_mesh(o.data)
    bm.free()
    o.modifiers.new('sub', 'SUBSURF').levels = 1
    m = plain_mat(name + '_mat', (0.36, 0.27, 0.15), rough=0.95)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    w = nt.nodes.new('ShaderNodeTexNoise')
    w.inputs['Scale'].default_value = 140
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.4
    nt.links.new(w.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    # rope tie around the neck
    bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.045, location=(0, 0, 1.12))
    t = bpy.context.object
    t.name = name + '_tie'
    t.data.materials.append(plain_mat(name + '_rope', (0.2, 0.15, 0.09), rough=0.95))
    t.parent = o
    return o


# --------------------------------------------------------------------------- characters

def add_jaw(meshes, arm):
    """'jaw' shape key on the Cool Man head + teeth: lower jaw rotates open (mouth-open reaction)."""
    c, r, lo, hi = head_info(meshes, arm)
    bpy.context.view_layer.update()
    teeth = [m for m in meshes if 'teeth' in m.data.materials[0].name.lower()][0]
    tz = [(teeth.matrix_world @ v.co).z for v in teeth.data.vertices]
    mouth_z = (min(tz) + max(tz)) / 2 - 0.002          # between the lips, from the model's own teeth
    pivot = Vector((c.x, c.y + 0.3 * r.y, mouth_z + 0.03))
    R = Matrix.Rotation(math.radians(11), 4, 'X')
    for m in meshes:
        mn = m.data.materials[0].name.lower()
        if not ('skin' in mn or 'teeth' in mn):
            continue
        idx = {g.index: g.name for g in m.vertex_groups}
        if not m.data.shape_keys:
            m.shape_key_add(name='Basis')
        k = m.shape_key_add(name='jaw', from_mix=False)
        mw = m.matrix_world
        mwi = mw.inverted()
        for v in m.data.vertices:
            w = sum(g.weight for g in v.groups if short(idx[g.group]) in ('Head', 'HeadTop_End', 'Neck'))
            p = mw @ v.co
            if w < 0.3 or p.y > c.y + 0.25 * r.y:
                continue
            # falloff: full below the mouth line, fading 1.5 cm above it, fading toward the neck
            a = min(1.0, max(0.0, (mouth_z + 0.002 - p.z) / 0.008))
            a *= min(1.0, max(0.0, (p.z - (lo.z - 0.02)) / 0.04))
            if 'teeth' in mn:
                a = 1.0 if p.z < mouth_z + 0.004 else 0.0
            if a <= 0:
                continue
            q = pivot + (R @ (p - pivot))
            k.data[v.index].co = mwi @ p.lerp(q, a)


def load_parker(beanie=True):
    root, arm, meshes, acts = import_gltf(os.path.join(ASSETS, 'cool_man', 'scene.gltf'), 'parker')
    scale_to(root, meshes, 1.80)
    for m in meshes:
        n = m.name.lower()
        mat = m.data.materials[0]
        if 'glasses' in n:
            m.hide_render = True
            m.hide_viewport = True
            m.name = 'parker_glasses_removed'
        elif 'outfit_top' in n:
            tint_material(mat, (0.022, 0.022, 0.026), mix=0.75, rough=0.85)
        elif 'outfit_bottom' in n:
            tint_material(mat, (0.03, 0.03, 0.035), mix=0.7)
        elif 'footwear' in n:
            tint_material(mat, (0.03, 0.028, 0.026), mix=0.6)
        elif 'body' in n:
            # gloves: everything driven by the hand + finger bones
            vids = verts_weighted_to(m, ['Hand'], 0.5)
            assign_material_to_verts(m, vids, plain_mat('glove', (0.012, 0.012, 0.014), rough=0.55))
        elif 'hair' in n:
            tint_material(mat, (0.05, 0.035, 0.025), mix=0.5)
    if beanie:
        add_beanie('parker', meshes, arm)
    add_jaw(meshes, arm)
    rig = Rig(arm, root)
    return rig, meshes, acts


def load_mrman(tag, kind):
    root, arm, meshes, acts = import_gltf(os.path.join(ASSETS, 'mr_man', 'scene.gltf'), tag)
    h = {'dad': 1.80, 'mom': 1.68, 'son': 1.70, 'cop1': 1.83, 'cop2': 1.80}[kind]
    scale_to(root, meshes, h)
    if kind == 'mom':
        # slimmer frame
        root.scale = (root.scale[0] * 0.92, root.scale[1] * 0.94, root.scale[2])
    if kind == 'son':
        root.scale = (root.scale[0] * 0.94, root.scale[1] * 0.95, root.scale[2])

    def get(key):
        r = mesh_by_mat(meshes, key)
        return r[0] if r else None
    beard, mous, eyew = get('Beardmat'), get('Moustachemat'), get('Eyewearmat')
    top, bottom, shoes, hair = get('Topmat'), get('Bottommat'), get('Shoesmat'), get('Hairmat')
    skin = [m for m in meshes if m.data.materials[0].name.startswith('Bodymat')]

    def hide(o):
        o.hide_render = True
        o.hide_viewport = True
        o.name = o.name + '_removed'
    if kind == 'dad':
        top.data.materials[0] = knit_mat(tag + '_sweater', (0.12, 0.2, 0.09), scale=220, bump=0.3)
        tint_material(bottom.data.materials[0], (0.42, 0.33, 0.2), mix=0.6)   # khakis
    elif kind == 'mom':
        hide(beard); hide(mous); hide(eyew)
        top.data.materials[0] = knit_mat(tag + '_cardigan', (0.55, 0.22, 0.32), scale=200, bump=0.3)
        # open cardigan front: a cream top shows down the middle
        bpy.context.view_layer.update()
        mw = top.matrix_world
        zs = [(mw @ v.co).z for v in top.data.vertices]
        zt = max(zs)
        vids = [v.index for v in top.data.vertices
                if abs((mw @ v.co).x) < 0.06 and (mw @ v.co).y < 0.0 and (mw @ v.co).z < zt - 0.05]
        assign_material_to_verts(top, vids, plain_mat(tag + '_innertop', (0.8, 0.76, 0.66), rough=0.8))
        tint_material(bottom.data.materials[0], (0.08, 0.12, 0.26), mix=0.7)  # dark jeans
        tint_material(hair.data.materials[0], (0.16, 0.08, 0.035), mix=0.6)
    elif kind == 'son':
        hide(beard); hide(mous); hide(eyew)
        # short sleeves: drop sleeve verts below the elbow
        top.data.materials[0] = plain_mat(tag + '_tshirt', (0.62, 0.03, 0.03), rough=0.8)
        vids = verts_weighted_to(top, ['ForeArm', 'Hand'], 0.3)
        # shrink the lower sleeve onto the arm and give it skin: bare forearms
        idx = {g.index: g.name for g in top.vertex_groups}
        for v in top.data.vertices:
            if v.index in set(vids):
                pass
        assign_material_to_verts(top, vids, plain_mat(tag + '_armskin', (0.56, 0.36, 0.26), rough=0.55))
        shrink_sleeves(top, arm)
        tint_material(bottom.data.materials[0], (0.1, 0.16, 0.33), mix=0.6)   # jeans
        tint_material(hair.data.materials[0], (0.22, 0.13, 0.06), mix=0.6)
    elif kind in ('cop1', 'cop2'):
        hide(beard)
        hide(eyew)
        if kind == 'cop2':
            hide(mous)
        top.data.materials[0] = plain_mat(tag + '_uniform', (0.015, 0.025, 0.07), rough=0.7)
        tint_material(bottom.data.materials[0], (0.015, 0.022, 0.06), mix=0.5)
        tint_material(shoes.data.materials[0], (0.02, 0.02, 0.02), mix=0.4)
        if kind == 'cop2':
            # darker skin on the body/face texture only (eyes + lashes untouched)
            for s in skin:
                if s.data.materials[0].name.startswith('Bodymat_1'):
                    darken_texture(s.data.materials[0], (0.55, 0.4, 0.32))
        add_cap(tag, meshes, arm)
        add_chest_badge(tag, meshes, arm)
    if kind == 'mom':
        add_long_hair(tag, meshes, arm, (0.13, 0.065, 0.03))
    rig = Rig(arm, root)
    return rig, meshes, acts
