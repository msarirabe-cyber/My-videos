"""Import + restyle the characters (models from assets/ only)."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix
from lib import *
import mocap

MRMAN = A + 'characters/mr_man_walking/scene.gltf'
COOL = A + 'characters/cool_man/scene.gltf'
DANCER = A + 'characters/dancer_girl/source/Wave Hip Hop Dance (1).fbx'
DTEX = A + 'characters/dancer_girl/textures/'


def _finish(objs, name, height, at, heading):
    arm = [o for o in objs if o.type == 'ARMATURE'][0]
    root = arm
    while root.parent is not None:
        root = root.parent
    for o in objs:
        if o.type == 'MESH' and not any(m.type == 'ARMATURE' for m in o.modifiers) and o.parent is None:
            o.hide_render = True; o.hide_viewport = True     # glTF bone-shape helpers
        if o.animation_data:
            o.animation_data.action = None
    meshes = [o for o in objs if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    mn, mx = bounds(meshes)
    s = height / (mx[2] - mn[2])
    root.scale = [v * s for v in root.scale]
    bpy.context.view_layer.update()
    mn, mx = bounds(meshes); c = (mn + mx) / 2
    root.location = root.location + Vector((at[0] - c[0], at[1] - c[1], at[2] - mn[2]))
    bpy.context.view_layer.update()
    root.name = name
    return dict(name=name, root=root, arm=arm, meshes=meshes, objs=objs)


def import_mrman(name, height=1.78, at=(0, 0, 0)):
    objs = new_objs(lambda: bpy.ops.import_scene.gltf(filepath=MRMAN))
    for o in objs:   # make materials unique per copy so recolours don't leak
        if o.type == 'MESH':
            for i, m in enumerate(o.data.materials):
                if m: o.data.materials[i] = m.copy()
            o.data = o.data.copy()
    c = _finish(objs, name, height, at, 0)
    c['part'] = {}
    for o in c['meshes']:
        mn = o.data.materials[0].name.split('.')[0] if o.data.materials else ''
        for k in ['Body', 'Eyewear', 'Moustache', 'Beard', 'Hair', 'Bottom', 'Shoes', 'Top']:
            if mn.startswith(k + 'mat'):
                c['part'].setdefault(k, []).append(o)
    return c


def import_cool(name, height=1.80, at=(0, 0, 0)):
    objs = new_objs(lambda: bpy.ops.import_scene.gltf(filepath=COOL))
    c = _finish(objs, name, height, at, 0)
    c['part'] = {}
    for o in c['meshes']:
        mn = o.data.materials[0].name if o.data.materials else ''
        for k in ['Body', 'Outfit_Bottom', 'Outfit_Footwear', 'Outfit_Top', 'Hair', 'Glasses', 'Eye', 'Skin', 'Teeth']:
            if mn.startswith('Wolf3D_' + k + '.'):
                c['part'].setdefault(k, []).append(o)
    return c


def import_dancer(name, height=1.66, at=(0, 0, 0)):
    objs = new_objs(lambda: bpy.ops.import_scene.fbx(filepath=DANCER))
    m = bpy.data.materials.new('sasha'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    def tex(f, cs='sRGB'):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(DTEX + f, check_existing=True)
        t.image.colorspace_settings.name = cs; return t
    bc = tex('Sasha3_Coat_BaseColor_med.png' if os.path.exists(DTEX + 'Sasha3_Coat_BaseColor_med.png') else 'Sasha3_Coat_BaseColor.tga.png')
    nt.links.new(bc.outputs[0], b.inputs['Base Color'])
    r = tex('Sasha3_Coat_Roughness.tga.png', 'Non-Color'); nt.links.new(r.outputs[0], b.inputs['Roughness'])
    nm = tex('Sasha3_Coat_Normal.tga.png', 'Non-Color'); nn = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(nm.outputs[0], nn.inputs['Color']); nt.links.new(nn.outputs[0], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = 0.0
    for o in objs:
        if o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(m)
    c = _finish(objs, name, height, at, 0)
    c['part'] = {'Body': c['meshes']}
    return c


def set_mat(objs, mat):
    for o in objs:
        for i in range(max(1, len(o.data.materials))):
            if len(o.data.materials) > i: o.data.materials[i] = mat
            else: o.data.materials.append(mat)


def hide(objs):
    for o in objs:
        o.hide_render = True; o.hide_viewport = True


def bone(c, key):
    for b in c['arm'].data.bones:
        if b.name.split(':')[-1].split('_')[0] == key or b.name.endswith(':' + key) or b.name == key:
            return b.name
    for b in c['arm'].data.bones:
        if key in b.name:
            return b.name
    raise KeyError(key)


def attach(obj, c, bone_key):
    """parent a prop to a bone keeping its current world transform"""
    arm = c['arm']; bn = bone(c, bone_key)
    if obj.type == 'MESH' and any(abs(x - 1) > 1e-6 for x in obj.scale):
        sc = obj.scale.copy(); obj.data.transform(Matrix.Diagonal((*sc, 1))); obj.scale = (1, 1, 1)
        bpy.context.view_layer.update()
    mw = obj.matrix_world.copy()
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = bn
    bpy.context.view_layer.update()
    obj.matrix_world = mw


def bone_head(c, key):
    arm = c['arm']; pb = arm.pose.bones[bone(c, key)]
    return arm.matrix_world @ pb.head, arm.matrix_world @ pb.tail


def pose_idle(c, clip='idle_standing', t=2.0, heading=0.0, at=None, extra=None):
    seq = mocap.Sequence(fps=30)
    seq.add(clip, start=t, end=t + 1.0)
    root = c['root']
    res = mocap.apply(c['arm'], seq, start_frame=1, at=at, heading=heading)
    bpy.context.scene.frame_set(1)
    return res


# ---------------------------------------------------------------- clothing helpers
def shell(src, name, mat, faces_fn, offset=0.008, solid=0.0):
    """duplicate the faces of a skinned mesh chosen by faces_fn(world_center, world_normal)
    and push them out along the normals: clothing that deforms with the same skin weights"""
    me = src.data.copy(); o = src.copy(); o.data = me; o.name = name
    for col in src.users_collection:
        col.objects.link(o)
    mw = src.matrix_world
    bm = bmesh.new(); bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    kill = [f for f in bm.faces if not faces_fn(mw @ f.calc_center_median(), (mw.to_3x3() @ f.normal).normalized())]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.normal_update()
    s = mw.to_3x3().to_scale()[0]
    for v in bm.verts:
        v.co += v.normal * (offset / s)
    bm.to_mesh(me); bm.free()
    me.materials.clear(); me.materials.append(mat)
    if solid:
        m = o.modifiers.new('solid', 'SOLIDIFY'); m.thickness = solid / s; m.offset = 1
        # keep armature first
    for m in o.modifiers:
        pass
    return o


def inflate(obj, center, radius, amount, axis=None):
    """push verts near `center` (world) outward from it - for a belly under the robe"""
    mw = obj.matrix_world; inv = mw.inverted(); s = mw.to_3x3().to_scale()[0]
    c = Vector(center)
    for v in obj.data.vertices:
        w = mw @ v.co
        d = (w - c)
        if axis is not None:
            d = Vector((d.x * axis[0], d.y * axis[1], d.z * axis[2]))
        dist = d.length
        if dist < radius:
            f = 0.5 + 0.5 * math.cos(math.pi * dist / radius)
            n = (mw.to_3x3() @ v.normal).normalized()
            v.co += (inv.to_3x3() @ (n * amount * f))


# ---------------------------------------------------------------- restyle
def dominant_groups(o):
    names = {g.index: g.name for g in o.vertex_groups}
    dom = []
    for v in o.data.vertices:
        best, bw = '', 0.0
        for g in v.groups:
            if g.weight > bw:
                best, bw = names.get(g.group, ''), g.weight
        dom.append(best)
    return dom


def shell_groups(src, name, mat, keep, offset=0.008, extra=None):
    """shell clothing from the faces whose verts are dominated by bones in `keep`
    (substring match), optionally filtered by extra(world_center, world_normal)"""
    dom = dominant_groups(src)
    mw = src.matrix_world

    def fn_factory(bm):
        pass
    me = src.data.copy(); o = src.copy(); o.data = me; o.name = name
    for col in src.users_collection:
        col.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    kill = []
    for f in bm.faces:
        ok = all(any(k in dom[v.index] for k in keep) for v in f.verts)
        if ok and extra is not None:
            ok = extra(mw @ f.calc_center_median(), (mw.to_3x3() @ f.normal).normalized())
        if not ok:
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.normal_update()
    s = mw.to_3x3().to_scale()[0]
    for v in bm.verts:
        v.co += v.normal * (offset / s)
    bm.to_mesh(me); bm.free()
    me.materials.clear(); me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return o


def skirt(c, name, mat, z_top, z_bottom, flare=0.08, margin=0.025, rings=14, seg=40, thick=0.006):
    """a skirt / robe tube from z_top down to z_bottom (world, rest pose), sized from the
    body cross-section, skinned to the hips and thighs so it follows the legs"""
    arm = c['arm']
    body = [o for o in c['meshes'] if o.visible_get() or not o.hide_render]
    # sample body cross sections
    pts = []
    for o in c['meshes']:
        if o.hide_render: continue
        mw = o.matrix_world
        co = np.array([tuple(mw @ v.co) for v in o.data.vertices])
        pts.append(co)
    P = np.concatenate(pts)
    hips = arm.matrix_world @ arm.pose.bones[bone(c, 'Hips')].head
    cx, cy = hips.x, hips.y
    lu = arm.matrix_world @ arm.pose.bones[bone(c, 'LeftUpLeg')].head
    ru = arm.matrix_world @ arm.pose.bones[bone(c, 'RightUpLeg')].head
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    verts = []; faces = []
    zs = np.linspace(z_top, z_bottom, rings)
    radii = []
    for i, z in enumerate(zs):
        sl = P[np.abs(P[:, 2] - z) < 0.03]
        # only legs/torso (exclude hands hanging in A/T pose: within 0.35 m of the centre)
        sl = sl[np.abs(sl[:, 0] - cx) < 0.32]
        t = i / (rings - 1)
        if len(sl):
            rx = max(np.abs(sl[:, 0] - cx).max(), 0.12); ry_f = max(cy - sl[:, 1].min(), 0.08); ry_b = max(sl[:, 1].max() - cy, 0.08)
        else:
            rx, ry_f, ry_b = radii[-1]
        if radii:
            rx = max(rx, radii[-1][0]); ry_f = max(ry_f, radii[-1][1]); ry_b = max(ry_b, radii[-1][2])
        radii.append((rx, ry_f, ry_b))
        fl = flare * t * t
        for j in range(seg):
            a = 2 * math.pi * j / seg
            sx, sy = math.cos(a), math.sin(a)
            ry = ry_b if sy > 0 else ry_f
            # small folds
            fold = 0.006 * t * math.sin(a * 9)
            verts.append((cx + sx * (rx + margin + fl + fold), cy + sy * (ry + margin + fl + fold), z))
    for i in range(rings - 1):
        for j in range(seg):
            a = i * seg + j; b = i * seg + (j + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    # weights
    gh = o.vertex_groups.new(name=bone(c, 'Hips'))
    gl = o.vertex_groups.new(name=bone(c, 'LeftUpLeg')); gr = o.vertex_groups.new(name=bone(c, 'RightUpLeg'))
    gll = o.vertex_groups.new(name=bone(c, 'LeftLeg')); grl = o.vertex_groups.new(name=bone(c, 'RightLeg'))
    knee_z = (arm.matrix_world @ arm.pose.bones[bone(c, 'LeftLeg')].head).z
    hz = hips.z
    sz = [(arm.matrix_world @ arm.pose.bones[bone(c, k)].head).z for k in ('Spine', 'Spine1', 'Spine2')]
    for idx, v in enumerate(me.vertices):
        i = idx // seg
        t = (min(z_top, hips.z) - v.co.z) / max(1e-6, (min(z_top, hips.z) - knee_z))   # 0 at hips, 1 at knee
        t = min(max(t, 0), 1.6)
        side = (v.co.x - cx) / max(1e-6, abs(lu.x - cx))      # +1 at one leg, -1 at other
        sl = 1 / (1 + math.exp(-side * 3.0))                  # weight toward the leg on this side
        lx_is_left = lu.x > cx
        legw = min(1.0, t) * 0.55
        shin = max(0.0, t - 1.0) * 0.4
        wl = (sl if lx_is_left else 1 - sl); wr = 1 - wl
        hw = max(0.0, 1 - legw - shin)
        # above the hips: follow the spine (robes that start at the chest)
        if v.co.z > hz + 0.04:
            ch = [(bone(c, 'Hips'), hz), (bone(c, 'Spine'), sz[0]), (bone(c, 'Spine1'), sz[1]), (bone(c, 'Spine2'), sz[2])]
            for k in range(len(ch) - 1):
                (b0, z0), (b1, z1) = ch[k], ch[k + 1]
                if v.co.z <= z1 or k == len(ch) - 2:
                    t2 = min(max((v.co.z - z0) / max(1e-6, z1 - z0), 0), 1)
                    g0 = o.vertex_groups.get(b0) or o.vertex_groups.new(name=b0)
                    g1 = o.vertex_groups.get(b1) or o.vertex_groups.new(name=b1)
                    g0.add([idx], 1 - t2, 'REPLACE'); g1.add([idx], t2, 'REPLACE')
                    break
            continue
        gh.add([idx], hw, 'REPLACE')
        gl.add([idx], legw * wl, 'REPLACE'); gr.add([idx], legw * wr, 'REPLACE')
        if shin > 0:
            gll.add([idx], shin * wl, 'REPLACE'); grl.add([idx], shin * wr, 'REPLACE')
    sol = o.modifiers.new('solid', 'SOLIDIFY'); sol.thickness = thick; sol.offset = 1
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = arm
    bpy.ops.object.select_all(action='DESELECT')
    # move armature before solidify
    with bpy.context.temp_override(object=o):
        bpy.ops.object.modifier_move_to_index(modifier='arm', index=0)
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    c['meshes'].append(o)
    return o


def solid_prop(name, mesh_fn, mat):
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new(); mesh_fn(bm); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return o


def crown(c, mat_gold, mat_gem_r, mat_gem_b, mat_velvet):
    hb, ht = bone_head(c, 'Head')
    top = bone_head(c, 'HeadTop_End')[0]
    # head radius from the hair/body verts around the top of the head
    P = []
    for o in c['meshes']:
        if o.hide_render: continue
        mw = o.matrix_world
        P += [tuple(mw @ v.co) for v in o.data.vertices]
    P = np.array(P)
    zr = P[:, 2].max() - 0.06
    sl = P[np.abs(P[:, 2] - zr) < 0.012]
    cx, cy = sl[:, 0].mean(), sl[:, 1].mean()
    r = np.percentile(np.hypot(sl[:, 0] - cx, sl[:, 1] - cy), 97) + 0.006
    H = 0.085

    def band(bm):
        seg = 64; ring = []
        for k in range(4):
            z = [0, 0.004, H * 0.5, H * 0.55][k]
            rr = r + [0.0, 0.004, 0.004, 0.0][k]
            ring.append([bm.verts.new((rr * math.cos(2 * math.pi * j / seg), rr * math.sin(2 * math.pi * j / seg), z)) for j in range(seg)])
        # points
        pts = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            ph = (j % 8) / 8.0
            hz = H * 0.55 + H * 0.5 * max(0, 1 - abs(ph - 0.5) * 4) ** 1.2
            pts.append(bm.verts.new((r * math.cos(a), r * math.sin(a), hz)))
        ring.append(pts)
        for k in range(len(ring) - 1):
            for j in range(seg):
                bm.faces.new((ring[k][j], ring[k][(j + 1) % seg], ring[k + 1][(j + 1) % seg], ring[k + 1][j]))
    o = solid_prop('crown', band, mat_gold)
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.004; s.offset = -1
    b = o.modifiers.new('b', 'BEVEL'); b.width = 0.0015; b.segments = 2
    o.location = (cx, cy, zr - 0.02)
    parts = [o]
    # velvet cap inside
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 0.97, location=(cx, cy, zr + 0.01), segments=32, ring_count=16)
    cap = bpy.context.object; cap.name = 'crown_cap'; cap.scale = (1, 1, 0.75); cap.data.materials.append(mat_velvet)
    bpy.ops.object.shade_smooth(); parts.append(cap)
    # gems around the band
    for j in range(8):
        a = 2 * math.pi * (j + 0.5) / 8
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.008, location=(cx + (r + 0.005) * math.cos(a), cy + (r + 0.005) * math.sin(a), zr - 0.02 + H * 0.28), segments=16, ring_count=8)
        g = bpy.context.object; g.scale = (1, 1, 1.3); g.data.materials.append(mat_gem_r if j % 2 else mat_gem_b)
        bpy.ops.object.shade_smooth(); parts.append(g)
        # ball on each point
        a2 = 2 * math.pi * (j * 8 + 4) / 64
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0065, location=(cx + r * math.cos(a2), cy + r * math.sin(a2), zr - 0.02 + H * 1.07), segments=16, ring_count=8)
        bb = bpy.context.object; bb.data.materials.append(mat_gold); bpy.ops.object.shade_smooth(); parts.append(bb)
    for p in parts:
        attach(p, c, 'Head')
    return parts


def ring(c, finger_key, mat, gem=None):
    h, t = bone_head(c, finger_key)
    d = (t - h); L = d.length
    p = h + d * 0.45
    bpy.ops.mesh.primitive_torus_add(major_radius=0.0105, minor_radius=0.0028, location=p)
    o = bpy.context.object; o.name = 'ring'
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    o.data.materials.append(mat); bpy.ops.object.shade_smooth()
    attach(o, c, finger_key)
    return o


def panel(c, srcs, name, mat, xr, zr, width_fn, offset=0.012, nx=24, nz=30, front=True):
    """clean cloth panel (apron) projected onto the front of the clothing meshes.
    width_fn(z) -> half width at height z (world, rest pose). Skin weights copied from the
    nearest vertex of the source meshes so it deforms with the body."""
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    dg = bpy.context.evaluated_depsgraph_get()
    trees = []
    for s in srcs:
        e = s.evaluated_get(dg); me = e.to_mesh()
        mw = s.matrix_world
        vs = [mw @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]
        trees.append(BVHTree.FromPolygons(vs, fs)); e.to_mesh_clear()
    hips = bone_head(c, 'Hips')[0]
    verts = []; grid = {}; missed = []
    zs = np.linspace(zr[1], zr[0], nz)
    for i, z in enumerate(zs):
        hw = width_fn(z)
        for j, u in enumerate(np.linspace(-1, 1, nx)):
            x = hips.x + u * hw
            o = Vector((x, hips.y - 1.0, z)); d = Vector((0, 1, 0))
            best = None
            for t in trees:
                h = t.ray_cast(o, d)
                if h[0] is not None and (best is None or h[3] < best[3]):
                    best = h
            miss = best is None
            p = Vector((x, 0.0, z)) if miss else best[0] + Vector((0, -offset, 0))
            grid[(i, j)] = len(verts); verts.append(p); missed.append(miss)
    # below the crotch an apron hangs flat across the legs: use the frontmost point of the row
    crotch = hips.z - 0.04
    for i, z in enumerate(zs):
        row = [grid[(i, j)] for j in range(nx) if (i, j) in grid]
        ys = [verts[k].y for k in row if not missed[k]]
        if not ys:
            continue
        for k in row:
            if z < crotch or missed[k]:
                verts[k].y = min(ys) - (0.01 * max(0, crotch - z))
    faces = []
    for i in range(nz - 1):
        for j in range(nx - 1):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            if all(k in grid for k in q):
                faces.append(tuple(grid[k] for k in q))
    # smooth the depth (y) a little so folds in the coat don't show as dents
    V = np.array([tuple(v) for v in verts])
    for _ in range(3):
        Y = V[:, 1].copy()
        for (i, j), k in grid.items():
            nb = [grid[q] for q in [(i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)] if q in grid]
            Y[k] = min(V[k, 1], (V[k, 1] + V[nb, 1].mean()) / 2) if nb else V[k, 1]
        V[:, 1] = Y
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.from_pydata([tuple(v) for v in V], [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    # weights from nearest source vertex
    allv = []; kd_src = []
    for s in srcs:
        mw = s.matrix_world; names = {g.index: g.name for g in s.vertex_groups}
        dom = dominant_groups(s)
        for i, v in enumerate(s.data.vertices):
            # only torso / leg skin (an apron must not follow the sleeves)
            if not any(k in dom[i] for k in ('Spine', 'Hips', 'UpLeg')): continue
            ws = [(names[g.group], g.weight) for g in v.groups if g.group in names and any(k in names[g.group] for k in ('Spine', 'Hips', 'UpLeg', 'Leg'))]
            if ws: allv.append(((mw @ v.co), ws))
    kd = KDTree(len(allv))
    for i, (p, _) in enumerate(allv): kd.insert(p, i)
    kd.balance()
    for vi, v in enumerate(me.vertices):
        acc = {}
        for (co, idx, dist) in kd.find_n(v.co, 6):
            for n, w in allv[idx][1]:
                acc[n] = acc.get(n, 0) + w / (dist + 1e-3)
        tot = sum(acc.values()) or 1
        for n, w in acc.items():
            g = o.vertex_groups.get(n) or o.vertex_groups.new(name=n)
            g.add([vi], w / tot, 'REPLACE')
    sol = o.modifiers.new('solid', 'SOLIDIFY'); sol.thickness = 0.003; sol.offset = 1
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = c['arm']
    with bpy.context.temp_override(object=o):
        bpy.ops.object.modifier_move_to_index(modifier='arm', index=0)
    c['meshes'].append(o)
    return o
