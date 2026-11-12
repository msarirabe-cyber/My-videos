"""Keith Short environments: snowy terrain, falling snow, pines, fence, cows, barn, skies."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix
from chars import mat, _box, _cyl
from keith_chars import KA, _new_objs


def world_hdr(hdr, strength, rot=0.0):
    sc = bpy.context.scene; w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(KA, hdr))
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value = (0, 0, rot)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], nt.nodes['Background'].inputs['Color']); nt.nodes['Background'].inputs['Strength'].default_value = strength


def world_grey(strength=0.9):
    """soft grey winter daylight: vertical gradient sky built in code"""
    sc = bpy.context.scene; w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.45; cr.color_ramp.elements[0].color = (0.78, 0.79, 0.8, 1)
    cr.color_ramp.elements[1].position = 0.75; cr.color_ramp.elements[1].color = (0.56, 0.6, 0.66, 1)
    nt.links.new(sep.outputs['Z'], cr.inputs[0]); nt.links.new(cr.outputs[0], nt.nodes['Background'].inputs['Color'])
    nt.nodes['Background'].inputs['Strength'].default_value = strength


def sun(energy, rot, color=(1, 1, 1), angle=5.0):
    ld = bpy.data.lights.new('Sun', 'SUN'); ld.energy = energy; ld.color = color; ld.angle = math.radians(angle)
    o = bpy.data.objects.new('Sun', ld); bpy.context.scene.collection.objects.link(o); o.rotation_euler = [math.radians(a) for a in rot]
    return o


def snow_material(bare=0.18, name='Snow'):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 0.35; n.inputs['Detail'].default_value = 8; n.inputs['Roughness'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    patch = nt.nodes.new('ShaderNodeMapRange'); patch.inputs[1].default_value = 0.5 + 0.5 * (1 - bare) - 0.06; patch.inputs[2].default_value = 0.5 + 0.5 * (1 - bare)
    nt.links.new(n.outputs['Fac'], patch.inputs[0])
    earth = nt.nodes.new('ShaderNodeRGB'); earth.outputs[0].default_value = (0.09, 0.08, 0.05, 1)
    snowc = nt.nodes.new('ShaderNodeRGB'); snowc.outputs[0].default_value = (0.72, 0.75, 0.8, 1)
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; nt.links.new(patch.outputs[0], mix.inputs[0])
    nt.links.new(snowc.outputs[0], mix.inputs[6]); nt.links.new(earth.outputs[0], mix.inputs[7]); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.55
    try: b.inputs['Subsurface Weight'].default_value = 0.25; b.inputs['Subsurface Radius'].default_value = (0.4, 0.55, 0.9); b.inputs['Subsurface Scale'].default_value = 0.03
    except Exception: pass
    vn = nt.nodes.new('ShaderNodeTexNoise'); vn.inputs['Scale'].default_value = 25; nt.links.new(tc.outputs['Object'], vn.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25; nt.links.new(vn.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def terrain(size, loc, h_fn, res=160, name='Snowfield', bare=0.18):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=res, y_subdivisions=res, size=size, location=loc)
    o = bpy.context.object; o.name = name
    for v in o.data.vertices:
        w = o.matrix_world @ v.co; v.co.z = h_fn(w.x, w.y) - loc[2]
    for f in o.data.polygons: f.use_smooth = True
    o.data.materials.append(snow_material(bare))
    return o


def falling_snow(center, size=(30, 30), height=12, count=6000, first=1, last=400, name='Snowfall', speed=0.9, flake=0.012):
    """gently falling snow already in the air on frame 1"""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(center[0], center[1], center[2] + height)); em = bpy.context.object; em.name = name
    em.scale = (size[0], size[1], 1); em.hide_render = False; em.show_instancer_for_render = False
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1, location=(0, 0, -100)); fl = bpy.context.object; fl.name = name + 'Flake'
    m = bpy.data.materials.new('Flake'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (1, 1, 1, 1); b.inputs['Emission Color'].default_value = (0.9, 0.93, 1, 1); b.inputs['Emission Strength'].default_value = 0.4
    fl.data.materials.append(m)
    md = em.modifiers.new('Snow', 'PARTICLE_SYSTEM'); ps = md.particle_system.settings
    pre = int(height / speed * 30) + 30
    ps.count = count; ps.frame_start = first - pre; ps.frame_end = last; ps.lifetime = pre + 20
    ps.normal_factor = -speed; ps.factor_random = 0.25; ps.brownian_factor = 0.25; ps.effector_weights.gravity = 0.0
    ps.render_type = 'OBJECT'; ps.instance_object = fl; ps.particle_size = flake; ps.size_random = 0.6
    ps.use_rotations = True; ps.rotation_factor_random = 1.0
    md.particle_system.point_cache.frame_start = first - pre; md.particle_system.point_cache.frame_end = last
    return em


_PINE = {}


def pine_collection():
    if 'col' in _PINE: return _PINE['col']
    objs = _new_objs(lambda: bpy.ops.import_scene.gltf(filepath=os.path.join(KA, 'a', 'pine-forest', 'source', 'pine.glb')))
    col = bpy.data.collections.new('PineLib')          # not linked to the scene: only its instances render
    for o in objs:
        if o.type == 'MESH' and o.name.startswith('pine'):
            for c in list(o.users_collection): c.objects.unlink(o)
            col.objects.link(o)
            for m in o.data.materials:          # snow-dusted dark needles
                if m and m.use_nodes:
                    b = m.node_tree.nodes.get('Principled BSDF')
                    if b: b.inputs['Roughness'].default_value = 0.8
        else:
            bpy.data.objects.remove(o)                   # skybox sphere / ground disc that came with the file
    _PINE['col'] = col
    return col


def pines(loc, rot=0.0, scale=1.0, h_fn=None):
    col = pine_collection()
    e = bpy.data.objects.new('Pines', None); e.instance_type = 'COLLECTION'; e.instance_collection = col
    z = h_fn(loc[0], loc[1]) - 0.3 if h_fn else loc[2]
    e.location = (loc[0], loc[1], z); e.rotation_euler = (0, 0, rot); e.scale = (scale,) * 3
    bpy.context.scene.collection.objects.link(e); return e


def fence(points, h_fn, name='Fence'):
    wood = mat('FenceWood', (0.14, 0.09, 0.055), 0.85)
    bm = bmesh.new()
    pts = [Vector(p) for p in points]
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int((b - a).length / 2.2))
        for i in range(n + 1):
            p = a.lerp(b, i / n); z0 = h_fn(p.x, p.y)
            _box(bm, (p.x, p.y, z0 + 0.55), (0.1, 0.1, 1.25))
        for hz in (0.45, 0.9):
            za, zb = h_fn(a.x, a.y) + hz, h_fn(b.x, b.y) + hz
            _cyl(bm, (a.x, a.y, za), (b.x, b.y, zb), 0.035, 6)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(wood)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


_COW = {}


def cow(loc, rot, h_fn, sway_frames=None, name='Cow'):
    if 'col' not in _COW:
        d = os.path.join(KA, 'a', 'cow', 'source', 'cow')
        objs = _new_objs(lambda: bpy.ops.wm.obj_import(filepath=os.path.join(d, 'cow.obj')))
        o = [x for x in objs if x.type == 'MESH'][0]
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        V = np.array([v.co[:] for v in o.data.vertices]); s = 1.45 / (V[:, 2].max() - V[:, 2].min())
        for v in o.data.vertices: v.co = Vector(((v.co.x - V[:, 0].mean()) * s, (v.co.y - V[:, 1].mean()) * s, (v.co.z - V[:, 2].min()) * s))
        tex = os.path.join(KA, 'a', 'cow', 'textures')
        m = bpy.data.materials.new('CowMat'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(tex, 'Cow_tornado_cow_material_BaseColor.png'))
        nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
        nm = nt.nodes.new('ShaderNodeTexImage'); nm.image = bpy.data.images.load(os.path.join(tex, 'Cow_tornado_cow_material_Normal.png')); nm.image.colorspace_settings.name = 'Non-Color'
        nmap = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nm.outputs['Color'], nmap.inputs['Color']); nt.links.new(nmap.outputs[0], b.inputs['Normal'])
        o.data.materials.clear(); o.data.materials.append(m)
        col = bpy.data.collections.new('CowLib'); bpy.context.scene.collection.children.link(col); col.hide_render = True; col.hide_viewport = True
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o); _COW['col'] = col
    e = bpy.data.objects.new(name, None); e.instance_type = 'COLLECTION'; e.instance_collection = _COW['col']
    bpy.context.scene.collection.objects.link(e)
    e.location = (loc[0], loc[1], h_fn(loc[0], loc[1]) - 0.02); e.rotation_euler = (0, 0, rot)
    if sway_frames:                                      # no rig: small whole-body sway / breathing
        ph = random.Random(int(loc[0] * 10)).uniform(0, 6.28)
        for g in range(sway_frames[0], sway_frames[1] + 1, 3):
            t = g / 30
            e.rotation_euler = (0.012 * math.sin(t * 1.3 + ph), 0.01 * math.sin(t * 0.9 + ph), rot + 0.02 * math.sin(t * 0.5 + ph))
            e.keyframe_insert('rotation_euler', frame=g)
    return e


def barn(loc, rot, ground_z):
    """Barn with its diorama dirt slab removed: slab top/sides outside the walls are deleted and the barn is set so the
    slab's top surface sits exactly at snow level (props that stood on the slab now stand on the snow)."""
    objs = _new_objs(lambda: bpy.ops.wm.usd_import(filepath=os.path.join(KA, 'the_free_cars_barn.usdz')))
    meshes = [o for o in objs if o.type == 'MESH']
    bpy.context.view_layer.update()
    # work in the barn's native frame first
    allv = []
    for o in meshes:
        co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        M = np.array(o.matrix_world); allv.append(co @ M[:3, :3].T + M[:3, 3])
    V = np.concatenate(allv)
    wall = V[(V[:, 2] > 0.9) & (V[:, 2] < 1.6)]
    x0, x1 = np.percentile(wall[:, 0], 1), np.percentile(wall[:, 0], 99); y0, y1 = np.percentile(wall[:, 1], 1), np.percentile(wall[:, 1], 99)
    # slab top height: up-facing surface outside the walls
    tops = []
    for o in meshes:
        M = o.matrix_world
        for fi, f in enumerate(o.data.polygons):
            if fi % 5: continue
            c = M @ f.center; n = (M.to_3x3() @ f.normal).normalized()
            if n.z > 0.8 and c.z < 0.8 and not (x0 < c.x < x1 and y0 < c.y < y1): tops.append(c.z)
    slab = float(np.median(tops)) if tops else 0.25
    margin = 0.15
    for o in meshes:
        bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world; R = M.to_3x3()
        dead = []
        for f in bm.faces:
            c = M @ f.calc_center_median(); n = (R @ f.normal).normalized()
            outside = not (x0 - margin < c.x < x1 + margin and y0 - margin < c.y < y1 + margin)
            if not outside: continue
            if c.z < slab + 0.06 and n.z > 0.6: dead.append(f)            # slab top (dirt) -> replaced by our snow
            elif c.z < slab - 0.02 and abs(n.z) < 0.5: dead.append(f)     # slab side walls
            elif c.z < slab - 0.02 and n.z < -0.5: dead.append(f)         # slab underside
        bmesh.ops.delete(bm, geom=dead, context='FACES')
        # leftover slab crumbs / grass strips: low flat loose pieces outside the walls (props like barrels/pallets are taller and kept)
        bm.verts.ensure_lookup_table(); seen = set(); kill = []
        for v in bm.verts:
            if v.index in seen: continue
            stack = [v]; isl = []; seen.add(v.index)
            while stack:
                x = stack.pop(); isl.append(x)
                for e in x.link_edges:
                    y = e.other_vert(x)
                    if y.index not in seen: seen.add(y.index); stack.append(y)
            P = [M @ x.co for x in isl]
            zmin = min(p.z for p in P); zmax = max(p.z for p in P)
            cx = sum(p.x for p in P) / len(P); cy = sum(p.y for p in P) / len(P)
            outside = not (x0 - margin < cx < x1 + margin and y0 - margin < cy < y1 + margin)
            if outside and zmax < slab + 0.14: kill.extend(isl)
        if kill: bmesh.ops.delete(bm, geom=kill, context='VERTS')
        bm.to_mesh(o.data); bm.free()
    print('BARN slab top', round(slab, 3), 'walls', round(x0, 2), round(x1, 2), round(y0, 2), round(y1, 2))
    for o in objs:
        if o.parent is None:
            o.matrix_world = Matrix.Translation((loc[0], loc[1], ground_z - slab)) @ Matrix.Rotation(rot, 4, 'Z') @ o.matrix_world
    bpy.context.view_layer.update()
    return meshes, (x0, x1, y0, y1)


def render_settings(res, samples):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 12
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.use_motion_blur = False; sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = float(os.environ.get('EXPO', '-0.6'))
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92; sc.render.fps = 30


# ------------------------------------------------------------------ tiny footprints pressed into the snow
def trail_prints(path_x, y0, y1, step=0.21, lateral=0.055, seed=5):
    """toddler steps along x = path_x(y): list of (x, y, heading_angle, side)"""
    rng = random.Random(seed); out = []; y = y0; i = 0
    while y < y1:
        x = path_x(y); dx = (path_x(y + 0.05) - x) / 0.05
        ang = math.atan2(dx, 1.0) + rng.uniform(-0.12, 0.12)
        sd = 1 if i % 2 else -1
        nx, ny = math.cos(ang), -math.sin(ang)                      # lateral unit (right of travel)
        out.append((x + sd * lateral * nx + rng.uniform(-0.01, 0.01), y + sd * lateral * ny, ang, sd))
        y += step * rng.uniform(0.9, 1.1); i += 1
    return out


def _print_depth(px, py, prints, L=0.115, W=0.05):
    """depth (m) of the imprint at points px, py (numpy): heel + sole ellipse and 5 toe dots"""
    d = np.zeros_like(px)
    for x, y, ang, sd in prints:
        c, s = math.cos(ang), math.sin(ang)
        u = (px - x) * s + (py - y) * c                              # along the foot (+ = toes)
        v = (px - x) * c - (py - y) * s                              # across
        near = (np.abs(u) < 0.12) & (np.abs(v) < 0.08)
        if not near.any(): continue
        uu, vv = u[near], v[near]
        sole = 1 - ((uu - 0.0) / (L * 0.42)) ** 2 - (vv / (W * (0.42 + 0.18 * np.clip(uu / L + 0.3, 0, 1)))) ** 2
        dep = np.clip(sole * 2.2, 0, 1) ** 0.6 * 0.016
        for k in range(5):                                            # toes: big toe on the inner side
            tu = L * 0.55 - abs(k - 0.4 * (1 - sd)) * 0.004 - k * 0.0025
            tv = (-sd) * (W * 0.42) + sd * k * W * 0.2
            r = 0.0095 - k * 0.001
            t = 1 - ((uu - tu) ** 2 + (vv - tv) ** 2) / (r * r)
            dep = np.maximum(dep, np.clip(t * 2.5, 0, 1) ** 0.6 * 0.012)
        d[near] = np.maximum(d[near], dep)
    return d


def print_strip(prints, path_x, y0, y1, h_fn, width=0.42, res=0.008, name='PrintStrip', origin=(0, 20, 0)):
    """high-res snow strip along the trail with the footprints carved in. Its centre sits 3 mm above the field and its
    edges tuck 4 mm under it (no visible seam); origin = the terrain object's location so the snow texture lines up."""
    nu = int(width / res) + 1; nv = int((y1 - y0) / res) + 1
    us = np.linspace(-width / 2, width / 2, nu); ys = np.linspace(y0, y1, nv)
    Y, U = np.meshgrid(ys, us, indexing='ij')
    X = np.array([path_x(y) for y in ys])[:, None] + U
    Z = np.vectorize(h_fn)(X, Y) + 0.003
    edge = np.clip((width / 2 - np.abs(U)) / 0.08, 0, 1)
    Z = Z - _print_depth(X, Y, prints) * edge - 0.007 * (1 - edge) ** 1.5    # edges dip under the field
    verts = (np.stack([X, Y, Z], -1) - np.array(origin)).reshape(-1, 3)
    faces = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts.tolist(), [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = origin
    field = bpy.data.objects.get('Snowfield')
    o.data.materials.append(field.data.materials[0] if field and field.data.materials else snow_material(0.0, name + 'Snow'))
    return o


def print_decals(prints, h_fn, name='PrintDecals'):
    """far-away prints: small dark-blue sunken ovals (cheap)"""
    bm = bmesh.new()
    for x, y, ang, sd in prints:
        c, s = math.cos(ang), math.sin(ang); vs = []
        for k in range(10):
            a = 2 * math.pi * k / 10; u = 0.055 * math.cos(a) + 0.01; v = 0.026 * math.sin(a)
            px, py = x + u * s + v * c, y + u * c - v * s
            vs.append(bm.verts.new((px, py, h_fn(px, py) + 0.002)))
        bm.faces.new(vs)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat('PrintShadow', (0.28, 0.33, 0.44), 0.9))
    return o


_ONE = {}


def pine_single():
    """one tree cut out of the pine-forest patch (trunk + the branch cards nearest to it), base at the origin.
    returns (collection for instancing, info dict: height, crown radius, lowest branch height, trunk radius)"""
    if 'col' in _ONE: return _ONE['col'], _ONE['info']
    src = pine_collection().objects[0]
    me = src.data
    import collections
    # loose parts
    adj = collections.defaultdict(list)
    for e in me.edges: a, b = e.vertices; adj[a].append(b); adj[b].append(a)
    seen = [False] * len(me.vertices); parts = []
    for i in range(len(me.vertices)):
        if seen[i]: continue
        st = [i]; seen[i] = True; comp = []
        while st:
            x = st.pop(); comp.append(x)
            for y in adj[x]:
                if not seen[y]: seen[y] = True; st.append(y)
        parts.append(comp)
    V = np.array([v.co[:] for v in me.vertices])
    trunks = [p for p in parts if len(p) >= 60]
    tc = np.array([V[p][:, :2].mean(0) for p in trunks])
    pick = int(np.argmin(np.linalg.norm(tc, axis=1)))                 # the trunk nearest the patch centre
    owner = {}
    for p in parts:
        c = V[p][:, :2].mean(0); owner_i = int(np.argmin(np.linalg.norm(tc - c, axis=1)))
        if owner_i == pick: owner.setdefault('keep', []).extend(p)
    keep = sorted(set(owner['keep'])); remap_ = {o: n for n, o in enumerate(keep)}
    base = np.array([tc[pick][0], tc[pick][1], V[trunks[pick]][:, 2].min()])
    nv = (V[keep] - base).tolist()
    faces = []
    for poly in me.polygons:
        if all(v in remap_ for v in poly.vertices): faces.append([remap_[v] for v in poly.vertices])
    nm = bpy.data.meshes.new('PineOne'); nm.from_pydata(nv, [], faces); nm.update()
    # carry UVs
    if me.uv_layers:
        uvl = nm.uv_layers.new(); src_uv = me.uv_layers.active.data; k = 0
        for poly in me.polygons:
            if all(v in remap_ for v in poly.vertices):
                for li in poly.loop_indices:
                    uvl.data[k].uv = src_uv[li].uv; k += 1
    for m in me.materials: nm.materials.append(m)
    ob = bpy.data.objects.new('PineOne', nm)
    col = bpy.data.collections.new('PineOneLib'); col.objects.link(ob)
    A = np.array(nv); r = np.hypot(A[:, 0], A[:, 1])
    trunk_local = np.array(nv)[[remap_[v] for v in trunks[pick]]]
    info = dict(height=float(A[:, 2].max()), crown=float(r.max()), low_branch=float(A[r > 0.35][:, 2].min()) if (r > 0.35).any() else 0.0,
                trunk_r=float(np.hypot(trunk_local[:, 0], trunk_local[:, 1]).max()))
    _ONE['col'] = col; _ONE['info'] = info
    return col, info


def tree(loc, h_fn, scale=1.0, rot=0.0):
    col, info = pine_single()
    e = bpy.data.objects.new('Tree', None); e.instance_type = 'COLLECTION'; e.instance_collection = col
    e.location = (loc[0], loc[1], h_fn(loc[0], loc[1]) - 0.05); e.rotation_euler = (0, 0, rot); e.scale = (scale,) * 3
    bpy.context.scene.collection.objects.link(e); return e


# ------------------------------------------------------------------ ranch day (grass) — contrasts with the snowy wilderness
def world_sky(strength=1.0):
    """clear blue afternoon sky built in code (horizon haze -> blue zenith)"""
    sc = bpy.context.scene; w = bpy.data.worlds.new('WSky'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = 0.48; e[0].color = (0.82, 0.84, 0.8, 1); e[1].position = 0.8; e[1].color = (0.22, 0.42, 0.8, 1)
    nt.links.new(sep.outputs['Z'], cr.inputs[0]); nt.links.new(cr.outputs[0], nt.nodes['Background'].inputs['Color'])
    nt.nodes['Background'].inputs['Strength'].default_value = strength


def grass_material(name='Grass'):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 0.25; n.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = 0.35; e[0].color = (0.05, 0.11, 0.02, 1); e[1].position = 0.72; e[1].color = (0.17, 0.17, 0.05, 1)
    nt.links.new(n.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    vn = nt.nodes.new('ShaderNodeTexNoise'); vn.inputs['Scale'].default_value = 40; nt.links.new(tc.outputs['Object'], vn.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.4; nt.links.new(vn.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def _blade_material():
    m = bpy.data.materials.new('GrassBlade'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    oi = nt.nodes.new('ShaderNodeObjectInfo'); cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.06, 0.16, 0.025, 1); e[1].position = 1.0; e[1].color = (0.24, 0.24, 0.06, 1)
    nt.links.new(oi.outputs['Random'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.6
    try: b.inputs['Transmission Weight'].default_value = 0.15
    except Exception: pass
    return m


def grass_clump(seed=1, blades=9):
    """one clump of curved tapered blades (instanced thousands of times)"""
    rng = random.Random(seed); bm = bmesh.new()
    for _ in range(blades):
        a = rng.uniform(0, 2 * math.pi); r0 = rng.uniform(0, 0.025); h = rng.uniform(0.07, 0.15); lean = rng.uniform(0.15, 0.5); w = 0.0045
        base = Vector((math.cos(a) * r0, math.sin(a) * r0, 0)); d = Vector((math.cos(a), math.sin(a), 0)); side = Vector((-d.y, d.x, 0))
        segs = 4; prev = None
        for k in range(segs + 1):
            u = k / segs; p = base + d * (lean * h * u * u) + Vector((0, 0, h * u)); ww = w * (1 - u) + 0.0004
            pair = (bm.verts.new(p - side * ww), bm.verts.new(p + side * ww))
            if prev: bm.faces.new((prev[0], prev[1], pair[1], pair[0]))
            prev = pair
    me = bpy.data.meshes.new('GrassClump'); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    o = bpy.data.objects.new('GrassClump', me); bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(_blade_material()); o.hide_render = True; o.location = (0, 0, -50)
    return o


def grass_field(center, size, h_fn, density=110, mask=None, res=140, name='GrassField'):
    """instanced grass clumps over a patch conformed to the terrain; mask(x, y) -> 0..1 thins/removes grass"""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=res, y_subdivisions=res, size=size, location=(center[0], center[1], 0))
    o = bpy.context.object; o.name = name
    vg = o.vertex_groups.new(name='grassmask')
    for v in o.data.vertices:
        w = o.matrix_world @ v.co; v.co.z = h_fn(w.x, w.y) - 0.005
        vg.add([v.index], float(mask(w.x, w.y)) if mask else 1.0, 'REPLACE')
    clump = grass_clump()
    mod = o.modifiers.new('Grass', 'NODES'); ng = bpy.data.node_groups.new('GrassGN', 'GeometryNodeTree'); mod.node_group = ng
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; L = ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    dist = N.new('GeometryNodeDistributePointsOnFaces'); dist.distribute_method = 'RANDOM'; dist.inputs['Density'].default_value = density; dist.inputs['Seed'].default_value = 3
    na = N.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT'; na.inputs['Name'].default_value = 'grassmask'
    L.new(gi.outputs[0], dist.inputs['Mesh']); L.new(na.outputs['Attribute'], dist.inputs[5])
    inst = N.new('GeometryNodeInstanceOnPoints'); oi = N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = clump
    rr = N.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'; rr.inputs[0].default_value = (-0.12, -0.12, 0); rr.inputs[1].default_value = (0.12, 0.12, 6.283)
    rs = N.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'; rs.inputs[0].default_value = 0.6; rs.inputs[1].default_value = 1.5
    L.new(dist.outputs['Points'], inst.inputs['Points']); L.new(oi.outputs['Geometry'], inst.inputs['Instance'])
    L.new(rr.outputs[0], inst.inputs['Rotation']); L.new(rs.outputs[0], inst.inputs['Scale'])
    L.new(inst.outputs[0], go.inputs[0])
    return o
