"""Characters for asleep_short.  All people are real rigged models from assets/characters:
  burglar, dad, cop  <- cool_man (re-clothed / recolored)
  mom                <- dancer_girl (pajamas + robe)
  kid                <- teen_boy (pajamas)
Clothing add-ons (beanie, cap, robe, gloves) are fitted to each model's own head/body."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'mocap'))
CH = os.path.join(REPO, 'assets', 'characters')


# ---------------------------------------------------------------- helpers
def nodes_of(m):
    return m.node_tree.nodes, m.node_tree.links


def bsdf_of(m):
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            return n


def base_link(m):
    nt = m.node_tree
    b = bsdf_of(m)
    lk = b.inputs['Base Color'].links
    return (lk[0].from_socket if lk else None), b


def mesh_points(objs, eval=True):
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in objs:
        e = o.evaluated_get(dg) if eval else o
        me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world)
        out.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    return np.concatenate(out) if out else np.zeros((0, 3))


def bvh_of(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        tmp = bmesh.new(); tmp.from_mesh(me); tmp.transform(e.matrix_world)
        me2 = bpy.data.meshes.new('tmp'); tmp.to_mesh(me2); tmp.free()
        bm.from_mesh(me2); bpy.data.meshes.remove(me2); e.to_mesh_clear()
    t = BVHTree.FromBMesh(bm); bm.free()
    return t


def tint_material(m, mode, color=(0, 0, 0), val=1.0, sat=1.0, keep=0.35):
    """recolor a texture-based material but keep its folds/shading.
    mode 'hsv': hue/sat/val on the texture.  mode 'color': luminance of texture * color."""
    nt = m.node_tree
    src, b = base_link(m)
    if src is None:
        b.inputs['Base Color'].default_value = (*color, 1); return
    if mode == 'hsv':
        h = nt.nodes.new('ShaderNodeHueSaturation')
        h.inputs['Saturation'].default_value = sat; h.inputs['Value'].default_value = val
        nt.links.new(src, h.inputs['Color']); nt.links.new(h.outputs['Color'], b.inputs['Base Color'])
    else:
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, bw.inputs[0])
        # normalise: lum around mid-grey -> 1, keep some variation
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 0.6
        mr.inputs['To Min'].default_value = 1 - keep; mr.inputs['To Max'].default_value = 1 + keep * 0.6
        nt.links.new(bw.outputs[0], mr.inputs['Value'])
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1.0
        mul.inputs[6].default_value = (*color, 1)
        nt.links.new(mr.outputs[0], mul.inputs[7])
        nt.links.new(mul.outputs[2], b.inputs['Base Color'])


def plaid_node(m, c1, c2, c3, scale=18.0, uvsrc=None, shade_src=None, keep=0.3):
    """plaid fabric (two crossing stripe sets) on the material's UVs, shaded by the old texture."""
    nt = m.node_tree; b = bsdf_of(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['UV'], sep.inputs[0])
    def stripes(sock, sc, width):
        mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'MULTIPLY'; mth.inputs[1].default_value = sc
        nt.links.new(sock, mth.inputs[0])
        fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; nt.links.new(mth.outputs[0], fr.inputs[0])
        lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = width
        nt.links.new(fr.outputs[0], lt.inputs[0]); return lt.outputs[0]
    sx = stripes(sep.outputs['X'], scale, 0.32); sy = stripes(sep.outputs['Y'], scale, 0.32)
    tx = stripes(sep.outputs['X'], scale * 2, 0.12); ty = stripes(sep.outputs['Y'], scale * 2, 0.12)
    def mix(a, bcol, fac):
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        if isinstance(a, tuple): mx.inputs[6].default_value = (*a, 1)
        else: nt.links.new(a, mx.inputs[6])
        mx.inputs[7].default_value = (*bcol, 1)
        nt.links.new(fac, mx.inputs['Factor']); return mx.outputs[2]
    col = mix(c1, c2, sx)
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'MULTIPLY'; add.inputs[1].default_value = 0.6
    nt.links.new(sy, add.inputs[0])
    col = mix(col, c2, add.outputs[0])
    tt = nt.nodes.new('ShaderNodeMath'); tt.operation = 'MAXIMUM'
    nt.links.new(tx, tt.inputs[0]); nt.links.new(ty, tt.inputs[1])
    col = mix(col, c3, tt.outputs[0])
    src, _ = base_link(m)
    if src is not None:
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, bw.inputs[0])
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Max'].default_value = 0.55; mr.inputs['To Min'].default_value = 1 - keep; mr.inputs['To Max'].default_value = 1 + keep * 0.4
        nt.links.new(bw.outputs[0], mr.inputs['Value'])
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
        nt.links.new(col, mul.inputs[6]); nt.links.new(mr.outputs[0], mul.inputs[7]); col = mul.outputs[2]
    nt.links.new(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    return col


def new_mat(name, color, rough=0.6, metal=0.0, sheen=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen
    return m


def knit_mat(name, color, rib=7.0):
    m = new_mat(name, color, 0.95, sheen=0.15)
    nt = m.node_tree; b = bsdf_of(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'X'
    w.inputs['Scale'].default_value = rib; w.inputs['Distortion'].default_value = 0.0
    nt.links.new(tc.outputs['UV'], w.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.12
    nt.links.new(w.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 400
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['Factor'].default_value = 0.15
    mx.inputs[6].default_value = (*color, 1); mx.inputs[7].default_value = (color[0] * 1.3, color[1] * 1.3, color[2] * 1.3, 1)
    nt.links.new(nz.outputs['Fac'], mx.inputs['Factor']); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    return m


def rest_pose(arm):
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()


def bone_child(obj, arm, bone):
    """parent obj to a bone, keeping its current world transform"""
    mw = obj.matrix_world.copy()
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = bone
    bpy.context.view_layer.update()
    obj.matrix_world = mw


def find_bone(arm, key):
    for b in arm.data.bones:
        n = b.name.split(':')[-1]
        n = n.rsplit('_', 1)[0] if n.rsplit('_', 1)[-1].isdigit() else n
        if n == key:
            return b.name
    return None


class Char:
    pass


def _import(path):
    before = set(bpy.data.objects)
    if path.endswith('.fbx'):
        bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=False)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.animation_data:
            o.animation_data.action = None
    return new


def _finish(c, new, height, prefix):
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    root = arm
    while root.parent is not None:
        root = root.parent
    for o in new:
        if o.type == 'MESH' and not any(m.type == 'ARMATURE' for m in o.modifiers) and o.parent is None:
            o.hide_render = True; o.hide_viewport = True
        if o.type == 'EMPTY' or o.type == 'MESH':
            pass
        o.name = prefix + '_' + o.name
    rest_pose(arm)
    meshes = [o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    p = mesh_points(meshes)
    s = height / (p[:, 2].max() - p[:, 2].min())
    root.scale = [v * s for v in root.scale]
    bpy.context.view_layer.update()
    p = mesh_points(meshes)
    c0 = (p.min(0) + p.max(0)) / 2
    root.location = root.location + Vector((-c0[0], -c0[1], -p[:, 2].min()))
    bpy.context.view_layer.update()
    c.arm, c.root, c.meshes, c.new, c.name = arm, root, meshes, new, prefix
    c.mats = {}
    for o in meshes:
        for i, m in enumerate(o.data.materials):
            if m is None: continue
            m2 = m.copy(); m2.name = prefix + '_' + m.name.split('.')[0]
            o.data.materials[i] = m2
            c.mats[m2.name] = m2
    return c


def mat_by(c, key):
    for k, m in c.mats.items():
        if key.lower() in k.lower():
            return m


def obj_by(c, matkey):
    for o in c.meshes:
        if o.data.materials and o.data.materials[0] and matkey.lower() in o.data.materials[0].name.lower():
            return o


# ---------------------------------------------------------------- head-fitted clothing
def head_frame(c):
    """centre / size of the skull from the head skin + hair in rest pose"""
    skin = obj_by(c, 'skin') or obj_by(c, 'AvatarHead')
    hair = obj_by(c, 'hair') or obj_by(c, 'haircut')
    pts = mesh_points([o for o in (skin, hair) if o])
    top = pts[:, 2].max()
    return skin, hair, pts, top


def projected_shell(c, targets, center, radii, offset, keep_fn, name, mat, segs=(64, 40), thick=0.004):
    """UV sphere whose vertices are pushed out onto targets (+offset) along rays from center."""
    bvh = bvh_of(targets)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs[0], v_segments=segs[1], radius=1.0)
    C = Vector(center)
    for v in bm.verts:
        d = Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2])).normalized()
        start = C + d * 0.5
        hit = bvh.ray_cast(start, -d, 0.5)
        if hit[0] is not None:
            r = (hit[0] - C).length + offset(v.co)
        else:
            r = (Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2]))).length + offset(v.co)
        # never inside: also check the closest surface point
        v.co = C + d * r
    kill = [v for v in bm.verts if not keep_fn(v.co - C)]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    # relax a bit
    for _ in range(2):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    sol = ob.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = thick; sol.offset = 1.0
    sub = ob.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    return ob


def head_center(c):
    skin, hair, pts, top = head_frame(c)
    hp = pts[pts[:, 2] > top - 0.24]
    cx, cy = (hp[:, 0].min() + hp[:, 0].max()) / 2, (hp[:, 1].min() + hp[:, 1].max()) / 2
    eyes = [o for o in c.meshes if o.data.materials and o.data.materials[0] and 'eye' in o.data.materials[0].name.lower()]
    eye_z = mesh_points(eyes)[:, 2].mean() if eyes else top - 0.12
    return skin, hair, Vector((cx, cy + 0.01, eye_z)), hp


def head_shell(c, name, mat, cut_elev, offset, rows=26, cols=72, thick=0.005, uv_scale=1.0):
    """hat shell over the skull: rows from the cut line (elevation per azimuth) up to the crown.
    every vertex is projected onto the head/hair surface (+offset) along a ray from the head centre."""
    skin, hair, C, hp = head_center(c)
    bvh = bvh_of([o for o in (skin, hair) if o])
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new()
    R = np.zeros((rows + 1, cols)); D = {}
    for i in range(rows + 1):
        t = i / rows
        for j in range(cols):
            a = 2 * math.pi * j / cols
            e0 = cut_elev(a)
            e = min(e0 + (math.pi / 2 - e0) * t, math.radians(89.0))
            d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
            hit = bvh.ray_cast(C + d * 0.4, -d, 0.4)
            R[i, j] = (hit[0] - C).length if hit[0] is not None else 0.1
            D[i, j] = (d, offset(a, t, e))
    # smooth the radius field (hair cards are spiky) but never go below the surface
    Rs = R.copy()
    for _ in range(12):
        Rp = np.pad(Rs, ((1, 1), (0, 0)), mode='edge')
        Rs = (Rp[:-2] + Rp[2:] + np.roll(Rs, 1, 1) + np.roll(Rs, -1, 1) + 2 * Rs) / 6
        Rs = np.maximum(Rs, R)
    grid = []
    for i in range(rows + 1):
        row = []
        for j in range(cols):
            d, o = D[i, j]
            row.append(bm.verts.new(C + d * (Rs[i, j] + o)))
        grid.append(row)
    top = bm.verts.new(C + Vector((0, 0, 1)) * ((bvh.ray_cast(C + Vector((0, 0, 0.4)), Vector((0, 0, -1)), 0.4)[0] - C).length + offset(0, 1, math.pi / 2)))
    for i in range(rows):
        for j in range(cols):
            f = bm.faces.new((grid[i][j], grid[i][(j + 1) % cols], grid[i + 1][(j + 1) % cols], grid[i + 1][j]))
            for k, (ii, jj) in enumerate(((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                f.loops[k][uvl].uv = (jj / cols * uv_scale, ii / rows)
    for j in range(cols):
        f = bm.faces.new((grid[rows][j], grid[rows][(j + 1) % cols], top))
        for k, jj in enumerate((j, j + 1, j)):
            f.loops[k][uvl].uv = (jj / cols * uv_scale, 1.0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    sol = ob.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = thick; sol.offset = 1.0
    sub = ob.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
    return ob, C


def _lerp_az(a, front, side, back):
    f = math.cos(a)                 # 1 front, -1 back
    if f >= 0:
        return side + (front - side) * f
    return side + (back - side) * (-f)


def add_beanie(c, color=(0.014, 0.014, 0.016)):
    cut = lambda a: math.radians(_lerp_az(a, 15, 2, -28))
    def off(a, t, e):
        cuff = 0.0045 if t < 0.17 else 0.0
        slouch = 0.012 * max(0.0, (t - 0.6) / 0.4) ** 1.5
        return 0.0075 + cuff + slouch
    m = knit_mat(c.name + '_beanie', color)
    ob, C = head_shell(c, c.name + '_beanie', m, cut, off, thick=0.005, uv_scale=1.0)
    bone_child(ob, c.arm, find_bone(c.arm, 'Head'))
    c.beanie = ob
    skin, hair, _, _ = head_center(c)
    if hair:
        hair.hide_render = True; hair.hide_viewport = True
    return ob


def add_cap(c, color=(0.015, 0.02, 0.05)):
    """generic police-style baseball cap (no text, plain gold patch)"""
    cut = lambda a: math.radians(_lerp_az(a, 26, 12, -6))
    def off(a, t, e):
        return 0.007 + 0.012 * max(0.0, (t - 0.35) / 0.65) ** 2
    m = new_mat(c.name + '_cap', color, 0.7, sheen=0.2)
    ob, C = head_shell(c, c.name + '_cap', m, cut, off, thick=0.004)
    # visor: starts at the front edge of the crown and sticks out forward
    me = ob.data
    vs = np.array([v.co[:] for v in me.vertices])
    rim = vs[np.abs(vs[:, 2] - (C.z + math.sin(math.radians(26)) * 0.1)) < 0.03]
    front_y = vs[vs[:, 2] < C.z + 0.04][:, 1].min() if (vs[:, 2] < C.z + 0.04).any() else vs[:, 1].min()
    zr = C.z + 0.10 * math.sin(math.radians(26)) + 0.004
    bm = bmesh.new()
    rows, cols, w = 6, 18, 0.088
    grid = []
    for i in range(rows + 1):
        r = []
        for j in range(cols + 1):
            t = j / cols * 2 - 1
            depth = (i / rows) * 0.072 * (1 - 0.45 * t * t)
            x = C.x + t * w * (1 - 0.12 * i / rows)
            y = front_y + 0.018 + 0.03 * t * t - depth
            z = zr - depth * 0.22 - 0.016 * t * t
            r.append(bm.verts.new((x, y, z)))
        grid.append(r)
    for i in range(rows):
        for j in range(cols):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    vme = bpy.data.meshes.new('visor'); bm.to_mesh(vme); bm.free()
    vis = bpy.data.objects.new(c.name + '_visor', vme); bpy.context.scene.collection.objects.link(vis)
    vme.materials.append(m)
    s = vis.modifiers.new('t', 'SOLIDIFY'); s.thickness = 0.005
    sb = vis.modifiers.new('s', 'SUBSURF'); sb.levels = 1
    for p in vme.polygons: p.use_smooth = True
    # plain gold patch on the front of the crown
    bvh = bvh_of([ob]); d = Vector((0, -1, 0.45)).normalized()
    hit = bvh.ray_cast(C + d * 0.3, -d, 0.3)
    loc = hit[0] + hit[1] * 0.002 if hit[0] else C + d * 0.11
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.016, depth=0.002, location=loc)
    patch = bpy.context.object; patch.name = c.name + '_cap_badge'
    patch.rotation_euler = hit[1].to_track_quat('Z', 'Y').to_euler() if hit[0] else (0, 0, 0)
    patch.data.materials.append(new_mat('gold', (0.8, 0.6, 0.2), 0.3, 1.0))
    head = find_bone(c.arm, 'Head')
    for o in (ob, vis, patch):
        bone_child(o, c.arm, head)
    skin, hair, _, _ = head_center(c)
    if hair:
        hair.hide_render = True; hair.hide_viewport = True
    c.cap = ob
    return ob


# ---------------------------------------------------------------- face shapes for Cool Man (no morphs in the file)
def cool_face_keys(c):
    """sculpt shape keys on the Wolf3D head: eyesClosed, eyesHalf, mouthOpen, smile, squint.
    Done procedurally around the eye centres / jaw pivot, in rest pose."""
    skin = obj_by(c, 'skin'); teeth = obj_by(c, 'teeth')
    eyes = [o for o in c.meshes if 'eye' in o.data.materials[0].name.lower()]
    # work in the mesh's local coordinates
    inv = skin.matrix_world.inverted()
    ec = [inv @ Vector(mesh_points([e]).mean(0)) for e in eyes]
    er = [float(np.linalg.norm(mesh_points([e]) - mesh_points([e]).mean(0), axis=1).max()) for e in eyes]
    me = skin.data
    if not me.shape_keys:
        skin.shape_key_add(name='Basis')
    co = np.array([v.co[:] for v in me.vertices])
    # local axes: figure out 'up' and 'front' in local space
    up = (inv.to_3x3() @ Vector((0, 0, 1))).normalized()
    fw = (inv.to_3x3() @ Vector((0, -1, 0))).normalized()
    side = up.cross(fw).normalized()
    U, F, S = np.array(up), np.array(fw), np.array(side)

    def key(name, fn):
        k = skin.shape_key_add(name=name, from_mix=False)
        new = fn(co.copy())
        k.data.foreach_set('co', new.ravel())
        return k

    def lids(p, amount_up, amount_lo):
        out = p.copy()
        for e, r in zip(ec, er):
            E = np.array(e)
            d = p - E
            dist = np.linalg.norm(d, axis=1)
            u = d @ U; f = d @ F; s = d @ S
            near = (dist < r * 2.2) & (f > -r * 0.2)
            # weight: strongest at the lid rim (just outside the eyeball)
            w = np.clip(1 - np.abs(dist - r * 1.05) / (r * 1.1), 0, 1) * near
            w *= np.clip(1 - np.abs(s) / (r * 1.6), 0, 1) ** 0.5
            w *= np.clip(1 - (u - r * 0.55) / (r * 0.3), 0, 1)      # brows stay put
            w *= np.clip(1 - (-u - r * 0.85) / (r * 0.35), 0, 1)
            for sel, ang in ((u > -r * 0.05, amount_up), (u <= -r * 0.05, -amount_lo)):
                a = np.radians(ang) * w * sel
                # rotate (u, f) about the side axis through the eye centre
                cu = u * np.cos(a) - f * np.sin(a)
                cf = u * np.sin(a) + f * np.cos(a)
                out = out + (np.outer(cu - u, U) + np.outer(cf - f, F)) * sel[:, None]
                u2 = u  # noqa
            # keep lid outside the eyeball
        return out
    key('eyesClosed', lambda p: lids(p, 48, 14))
    key('eyesHalf', lambda p: lids(p, 26, 6))

    # mouth: find the mouth line from the teeth
    tc = inv @ Vector(mesh_points([teeth]).mean(0)) if teeth else None
    T = np.array(tc)
    pivot = T - U * 0.0 - F * 0.075 + U * 0.025   # behind and above the mouth (jaw hinge)

    def jaw(p, ang):
        d = p - T
        u = d @ U; f = d @ F; s = d @ S
        below = np.clip((-u + 0.002) / 0.012, 0, 1)            # lower lip and below
        front = np.clip((f + 0.07) / 0.04, 0, 1)
        lat = np.clip(1 - (np.abs(s) - 0.035) / 0.03, 0, 1)
        neck = np.clip(1 - (-u - 0.06) / 0.04, 0, 1)
        w = below * front * lat * neck
        a = np.radians(ang) * w
        q = p - pivot
        qu = q @ U; qf = q @ F
        nu = qu * np.cos(a) - qf * np.sin(a)
        nf = qu * np.sin(a) + qf * np.cos(a)
        return p + np.outer(nu - qu, U) + np.outer(nf - qf, F)
    key('mouthOpen', lambda p: jaw(p, 15))

    def smile(p, amt):
        d = p - T
        u = d @ U; f = d @ F; s = d @ S
        corner = np.exp(-((np.abs(s) - 0.024) ** 2) / (2 * 0.009 ** 2)) * np.exp(-(u ** 2) / (2 * 0.012 ** 2))
        cheek = np.exp(-((np.abs(s) - 0.03) ** 2) / (2 * 0.014 ** 2)) * np.exp(-((u - 0.02) ** 2) / (2 * 0.012 ** 2)) * 0.35
        front = (f > -0.05)
        w = (corner + cheek) * front
        return p + np.outer(w * amt, U) + np.outer(w * amt * 0.5 * np.sign(s), S) - np.outer(w * amt * 0.3, F)
    key('smile', lambda p: smile(p, 0.009))
    # teeth follow the jaw for the lower set
    if teeth:
        tinv = teeth.matrix_world.inverted()
        tme = teeth.data
        teeth.shape_key_add(name='Basis')
        tco = np.array([v.co[:] for v in tme.vertices])
        # transform pivot into teeth space
        P = np.array(tinv @ (skin.matrix_world @ Vector(pivot)))
        TT = np.array(tinv @ (skin.matrix_world @ Vector(T)))
        U2 = np.array((tinv.to_3x3() @ skin.matrix_world.to_3x3() @ Vector(U)).normalized())
        F2 = np.array((tinv.to_3x3() @ skin.matrix_world.to_3x3() @ Vector(F)).normalized())
        low = ((tco - TT) @ U2) < 0
        a = np.radians(15) * low
        q = tco - P; qu = q @ U2; qf = q @ F2
        nu = qu * np.cos(a) - qf * np.sin(a); nf = qu * np.sin(a) + qf * np.cos(a)
        k = teeth.shape_key_add(name='mouthOpen', from_mix=False)
        k.data.foreach_set('co', (tco + np.outer(nu - qu, U2) + np.outer(nf - qf, F2)).ravel())
    c.face = skin; c.teeth = teeth
    # the stretched band between the lips (jaw weight in transition) is the mouth opening: darken it,
    # scaled by a material value keyed together with the mouthOpen shape key
    d = co - T
    u = d @ U; f = d @ F; s_ = d @ S
    below = np.clip((-u + 0.002) / 0.012, 0, 1)
    front = np.clip((f + 0.07) / 0.04, 0, 1)
    lat = np.clip(1 - (np.abs(s_) - 0.02) / 0.012, 0, 1)
    band = np.clip(1 - np.abs(below - 0.45) / 0.3, 0, 1) * front * lat
    attr = skin.data.color_attributes.new('mouth', 'FLOAT_COLOR', 'POINT')
    for i in range(len(co)):
        v = float(min(1.0, band[i] * 1.6))
        attr.data[i].color = (v, v, v, 1)
    m = skin.data.materials[0]; nt = m.node_tree; b = bsdf_of(m)
    src, _ = base_link(m)
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'mouth'
    val = nt.nodes.new('ShaderNodeValue'); val.name = 'mouth_open'; val.outputs[0].default_value = 0.0
    ml = nt.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'
    nt.links.new(at.outputs['Fac'], ml.inputs[0]); nt.links.new(val.outputs[0], ml.inputs[1])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (0.05, 0.01, 0.012, 1)
    nt.links.new(ml.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    c.mouth_val = val


def set_face(c, frame=None, **vals):
    """vals: eyesClosed, eyesHalf, mouthOpen, smile (0..1). keyframes if frame given."""
    objs = [c.face] + ([c.teeth] if getattr(c, 'teeth', None) else [])
    for o in objs:
        if not o or not o.data.shape_keys: continue
        kb = o.data.shape_keys.key_blocks
        for k, v in vals.items():
            if k in kb:
                kb[k].value = v
                if frame is not None:
                    kb[k].keyframe_insert('value', frame=frame)
    if 'mouthOpen' in vals and getattr(c, 'mouth_val', None):
        c.mouth_val.outputs[0].default_value = vals['mouthOpen']
        if frame is not None:
            c.mouth_val.outputs[0].keyframe_insert('default_value', frame=frame)


# ---------------------------------------------------------------- the five people
def cool_man(prefix, height):
    c = Char()
    new = _import(os.path.join(CH, 'cool_man', 'scene.gltf'))
    return _finish(c, new, height, prefix)


def make_burglar():
    c = cool_man('burglar', 1.80)
    tint_material(mat_by(c, 'Outfit_Top'), 'color', (0.018, 0.018, 0.02), keep=0.5)          # black hoodie-jacket
    tint_material(mat_by(c, 'Outfit_Bottom'), 'color', (0.02, 0.026, 0.045), keep=0.45)  # dark jeans
    tint_material(mat_by(c, 'Footwear'), 'color', (0.03, 0.028, 0.026), keep=0.5)
    g = obj_by(c, 'Glasses'); g.hide_render = True; g.hide_viewport = True
    black_gloves(c)
    add_beanie(c)
    cool_face_keys(c)
    return c


def black_gloves(c):
    """full black gloves: the hands of the Body mesh (past the wrist) become black leather"""
    body = obj_by(c, 'Wolf3D_Body')
    m = mat_by(c, 'Wolf3D_Body')
    vg_names = [g.name for g in body.vertex_groups]
    hand_groups = {body.vertex_groups[n].index for n in vg_names if 'Hand' in n}
    me = body.data
    col = me.color_attributes.new('glove', 'FLOAT_COLOR', 'POINT')
    for v in me.vertices:
        w = sum(g.weight for g in v.groups if g.group in hand_groups)
        w = min(1.0, max(0.0, (w - 0.25) / 0.5))
        col.data[v.index].color = (w, w, w, 1)
    nt = m.node_tree; b = bsdf_of(m)
    src, _ = base_link(m)
    attr = nt.nodes.new('ShaderNodeAttribute'); attr.attribute_name = 'glove'
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (0.012, 0.012, 0.014, 1)
    nt.links.new(attr.outputs['Fac'], mx.inputs['Factor'])
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = 0.6; r.inputs['To Max'].default_value = 0.35
    nt.links.new(attr.outputs['Fac'], r.inputs['Value']); nt.links.new(r.outputs[0], b.inputs['Roughness'])


def make_dad():
    c = cool_man('dad', 1.82)
    plaid_node(mat_by(c, 'Outfit_Top'), (0.05, 0.08, 0.16), (0.30, 0.06, 0.06), (0.55, 0.55, 0.5), scale=34)   # plaid robe
    plaid_node(mat_by(c, 'Outfit_Bottom'), (0.05, 0.08, 0.16), (0.30, 0.06, 0.06), (0.55, 0.55, 0.5), scale=40)  # pajama pants
    tint_material(mat_by(c, 'Footwear'), 'color', (0.25, 0.17, 0.11), keep=0.3)       # brown house shoes
    tint_material(mat_by(c, 'Hair'), 'color', (0.33, 0.30, 0.27), keep=0.5)           # greying hair
    cool_face_keys(c)
    return c


def make_cop():
    c = cool_man('cop', 1.83)
    tint_material(mat_by(c, 'Outfit_Top'), 'color', (0.012, 0.018, 0.05), keep=0.5)    # navy uniform jacket
    tint_material(mat_by(c, 'Outfit_Bottom'), 'color', (0.01, 0.014, 0.035), keep=0.4)
    tint_material(mat_by(c, 'Footwear'), 'hsv', sat=0.1, val=0.25)
    g = obj_by(c, 'Glasses'); g.hide_render = True; g.hide_viewport = True
    add_cap(c)
    # chest badge: plain gold shield (no text)
    top = obj_by(c, 'Outfit_Top')
    p = mesh_points([top])
    chest = p[(p[:, 2] > 1.28) & (p[:, 2] < 1.36) & (p[:, 0] > 0.06) & (p[:, 0] < 0.12)]
    if len(chest):
        y = chest[:, 1].min() - 0.004
        bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=0.028, depth=0.004, location=(0.09, y, 1.33), rotation=(math.pi / 2, 0, 0))
        b = bpy.context.object; b.name = 'cop_badge'
        bv = b.modifiers.new('bv', 'BEVEL'); bv.width = 0.0015; bv.segments = 2
        b.data.materials.append(new_mat('cop_gold', (0.85, 0.62, 0.22), 0.25, 1.0))
        bone_child(b, c.arm, find_bone(c.arm, 'Spine2'))
    return c


def make_mom():
    c = Char()
    new = _import(os.path.join(CH, 'dancer_girl', 'source', 'Wave Hip Hop Dance (1).fbx'))
    _finish(c, new, 1.66, 'mom')
    body = c.meshes[0]
    tex = os.path.join(CH, 'dancer_girl', 'textures')
    m = bpy.data.materials.new('mom_body'); m.use_nodes = True
    nt = m.node_tree; b = bsdf_of(m)
    def img(n, cs='sRGB'):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(tex, n), check_existing=True)
        t.image.colorspace_settings.name = cs; return t
    bc = img('Sasha3_Coat_BaseColor.tga.png'); ro = img('Sasha3_Coat_Roughness.tga.png', 'Non-Color')
    nm = img('Sasha3_Coat_Normal.tga.png', 'Non-Color')
    nmap = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nm.outputs[0], nmap.inputs['Color'])
    nt.links.new(nmap.outputs[0], b.inputs['Normal']); nt.links.new(ro.outputs[0], b.inputs['Roughness'])
    # pajama mask from the skin weights: torso, arms to the wrist, legs to the ankle
    vg = {g.index: g.name for g in body.vertex_groups}
    me = body.data
    col = me.color_attributes.new('pj', 'FLOAT_COLOR', 'POINT')
    skin_keys = ('Head', 'Neck', 'Hand', 'Foot', 'Toe', 'Thumb', 'Index', 'Middle', 'Ring', 'Pinky', 'Eye')
    for v in me.vertices:
        tot = sum(g.weight for g in v.groups) or 1
        s = sum(g.weight for g in v.groups if any(k in vg.get(g.group, '') for k in skin_keys)) / tot
        f = 1.0 if s < 0.35 else 0.0
        col.data[v.index].color = (f, f, f, 1)
    attr = nt.nodes.new('ShaderNodeAttribute'); attr.attribute_name = 'pj'
    # soft lilac pajama fabric with a small dot print
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 90
    nt.links.new(tc.outputs['UV'], vor.inputs['Vector'])
    dots = nt.nodes.new('ShaderNodeMath'); dots.operation = 'LESS_THAN'; dots.inputs[1].default_value = 0.07
    nt.links.new(vor.outputs['Distance'], dots.inputs[0])
    fab = nt.nodes.new('ShaderNodeMix'); fab.data_type = 'RGBA'
    fab.inputs[6].default_value = (0.22, 0.13, 0.32, 1); fab.inputs[7].default_value = (0.92, 0.9, 0.95, 1)
    nt.links.new(dots.outputs[0], fab.inputs['Factor'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    nt.links.new(bc.outputs[0], mx.inputs[6]); nt.links.new(fab.outputs[2], mx.inputs[7])
    nt.links.new(attr.outputs['Fac'], mx.inputs['Factor'])
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Sheen Weight'].default_value = 0.3
    me.materials.clear(); me.materials.append(m)
    c.mats = {'mom_body': m}
    add_robe(c, body)
    return c


def add_robe(c, body):
    """short bath robe: a shell over the torso, upper arms and hips, skinned with the body's weights"""
    vg = {g.index: g.name for g in body.vertex_groups}
    keys = ('Spine', 'Hips', 'Shoulder', 'LeftArm', 'RightArm', 'UpLeg')
    bpy.context.view_layer.update()
    p = mesh_points([body], eval=False)
    mw = body.matrix_world
    zs = (mw @ Vector((0, 0, 0)))
    hip_z = None
    me = body.data
    sel = np.zeros(len(me.vertices), bool)
    # crotch height in world space
    wp = np.array([(mw @ v.co)[:] for v in me.vertices])
    H = wp[:, 2].max()
    crotch = H * 0.47
    for v in me.vertices:
        tot = sum(g.weight for g in v.groups) or 1
        s = sum(g.weight for g in v.groups if any(k in vg.get(g.group, '') for k in keys + ('ForeArm',))) / tot
        z = wp[v.index, 2]
        if s > 0.6 and z > crotch + 0.05 and z < H * 0.83 and wp[v.index, 2] > 0:
            sel[v.index] = True
    # open V neckline at the front
    for i, q in enumerate(wp):
        if q[2] > H * 0.74 and q[1] < -0.02 and abs(q[0]) < 0.06 + (q[2] - H * 0.74) * 0.9:
            sel[i] = False
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    dl = bm.verts.layers.deform.verify()
    keep_faces = [f for f in bm.faces if all(sel[v.index] for v in f.verts)]
    kill = [f for f in bm.faces if f not in set(keep_faces)]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    ws = body.matrix_world.to_scale().x
    for v in bm.verts:
        v.co = v.co + v.normal * (0.014 / ws)
    rm = bpy.data.meshes.new('mom_robe'); bm.to_mesh(rm); bm.free()
    robe = bpy.data.objects.new('mom_robe', rm); bpy.context.scene.collection.objects.link(robe)
    robe.parent = body.parent; robe.matrix_parent_inverse = body.matrix_parent_inverse.copy()
    robe.matrix_basis = body.matrix_basis.copy()
    for g in body.vertex_groups:
        robe.vertex_groups.new(name=g.name)
    am = robe.modifiers.new('arm', 'ARMATURE'); am.object = c.arm
    sol = robe.modifiers.new('t', 'SOLIDIFY'); sol.thickness = 0.007 / ws; sol.offset = 1
    sub = robe.modifiers.new('s', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    for pl in rm.polygons: pl.use_smooth = True
    m = new_mat('mom_robe', (0.55, 0.32, 0.36), 0.95, sheen=0.6)    # fluffy beige robe
    nt = m.node_tree; b = bsdf_of(m)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 600
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.3
    nt.links.new(nz.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    rm.materials.append(m)
    c.robe = robe
    c.meshes.append(robe)
    legv = np.zeros(len(me.vertices), bool)
    for v in me.vertices:
        tot = sum(g.weight for g in v.groups) or 1
        lw = sum(g.weight for g in v.groups if any(k in vg.get(g.group, '') for k in ('Hips', 'UpLeg', 'Spine'))) / tot
        legv[v.index] = lw > 0.5
    # (a knee-length skirt part was tried and clipped with the legs - hip-length robe instead)


def add_robe_skirt(c, body, wp, H, crotch, mat):
    """the lower robe: a loose tube from the waist to just below the knees around BOTH legs,
    skinned to hips + thighs (left/right by side) so the legs can walk inside it"""
    ws = body.matrix_world.to_scale().x
    top_z, bot_z = crotch + 0.12, H * 0.25
    rings, segs = 14, 48
    bm = bmesh.new(); dl = bm.verts.layers.deform.verify()
    gi = {g.name: g.index for g in body.vertex_groups}
    def gname(k):
        for n in gi:
            if n.endswith(k): return gi[n]
    HIPS, LUL, RUL = gname('Hips'), gname('LeftUpLeg'), gname('RightUpLeg')
    grid = []
    for i in range(rings + 1):
        t = i / rings
        z = top_z + (bot_z - top_z) * t
        band = wp[np.abs(wp[:, 2] - z) < 0.03]
        cx = 0.0; cy = band[:, 1].mean() if len(band) else 0.0
        rx = (np.abs(band[:, 0]).max() if len(band) else 0.18) + 0.022 + 0.02 * t
        ry = ((band[:, 1].max() - band[:, 1].min()) / 2 if len(band) else 0.1) + 0.03 + 0.015 * t
        row = []
        for j in range(segs):
            a = 2 * math.pi * j / segs
            x = cx + math.sin(a) * rx; y = cy - math.cos(a) * ry
            # front opening of the robe: tiny overlap flap, keep closed
            v = bm.verts.new(Vector((x, y, z)))
            side = max(-1, min(1, x / (rx * 0.6)))
            wl = 0.5 + 0.5 * side; wr = 1 - wl
            leg = min(1.0, t * 1.6)
            v[dl][HIPS] = 1 - leg
            v[dl][LUL] = leg * wl          # +x is the character's left
            v[dl][RUL] = leg * wr
            row.append(v)
        grid.append(row)
    for i in range(rings):
        for j in range(segs):
            bm.faces.new((grid[i][j], grid[i][(j + 1) % segs], grid[i + 1][(j + 1) % segs], grid[i + 1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # to the body's local space
    inv = body.matrix_world.inverted()
    for v in bm.verts:
        v.co = inv @ v.co
    me = bpy.data.meshes.new('mom_robe_skirt'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('mom_robe_skirt', me); bpy.context.scene.collection.objects.link(ob)
    ob.parent = body.parent; ob.matrix_parent_inverse = body.matrix_parent_inverse.copy(); ob.matrix_basis = body.matrix_basis.copy()
    for g in body.vertex_groups:
        ob.vertex_groups.new(name=g.name)
    am = ob.modifiers.new('arm', 'ARMATURE'); am.object = c.arm
    sol = ob.modifiers.new('t', 'SOLIDIFY'); sol.thickness = 0.007 / ws; sol.offset = 1
    sub = ob.modifiers.new('s', 'SUBSURF'); sub.levels = 1
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    # sash belt
    c.skirt = ob
    c.meshes.append(ob)


def make_kid():
    c = Char()
    new = _import(os.path.join(CH, 'teen_boy', 'source', 'protagonist.fbx'))
    _finish(c, new, 1.56, 'kid')
    tex = os.path.join(CH, 'teen_boy', 'textures')
    for o in c.meshes:
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            for n in list(m.node_tree.nodes):
                if n.type == 'TEX_IMAGE' and n.image:
                    base = os.path.basename(n.image.filepath.replace('\\', '/'))
                    f = os.path.join(tex, base)
                    if os.path.exists(f):
                        n.image = bpy.data.images.load(f, check_existing=True)
                    else:     # normal maps are not in the bundle - drop them
                        for l in list(n.outputs[0].links):
                            to = l.to_node
                            m.node_tree.links.remove(l)
                            if to.type == 'NORMAL_MAP':
                                for l2 in list(to.outputs[0].links): m.node_tree.links.remove(l2)
                        if 'Teeth' in m.name:
                            bsdf_of(m).inputs['Base Color'].default_value = (0.85, 0.82, 0.76, 1)
            if 'Eyelashes' in m.name:
                b = bsdf_of(m); b.inputs['Base Color'].default_value = (0.03, 0.02, 0.015, 1)
    plaid_node(mat_by(c, 'outfit_top'), (0.30, 0.52, 0.70), (0.90, 0.92, 0.95), (0.15, 0.25, 0.45), scale=12)
    plaid_node(mat_by(c, 'outfit_bottom'), (0.30, 0.52, 0.70), (0.90, 0.92, 0.95), (0.15, 0.25, 0.45), scale=12)
    tint_material(mat_by(c, 'outfit_shoes'), 'color', (0.20, 0.22, 0.30), keep=0.3)
    c.face = obj_by(c, 'AvatarHead')
    return c


def kid_face(c, frame=None, **vals):
    for o in c.meshes:
        if o.data.shape_keys:
            kb = o.data.shape_keys.key_blocks
            for k, v in vals.items():
                if k in kb:
                    kb[k].value = v
                    if frame is not None: kb[k].keyframe_insert('value', frame=frame)
