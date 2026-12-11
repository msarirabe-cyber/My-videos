"""Mouse short - sets, props, animals, X-ray materials.
Living room (night): Modern apartment interior (CC BY, USDZ in cm -> x0.01). Jake sleeps on the sofa (the model has no bedroom).
ER: Kidman Room (CC BY, x0.0175 so the door is 2 m) + Hospital Bed (CC BY). The ER set is placed so the bed mattress top
sits exactly where the sofa seat is: the camera passes through Jake's X-rayed body while the sets swap (no cut).
Built in code (small props only): esophagus + stomach (X-ray organs), endoscope tube with a camera tip."""
import bpy, math, os
from mathutils import Vector, Matrix

ROOT = '/home/user/My-videos'
A = f'{ROOT}/assets'
SEAT_Z = 0.570          # sofa seat top (raycast)

def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o

def coll(name):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c

def simple(name, col, rough=0.5, metal=0.0, emit=None, es=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    return m

def _import(path, c):
    before = set(bpy.data.objects)
    if path.endswith('.usdz'): bpy.ops.wm.usd_import(filepath=path)
    elif path.endswith('.glb') or path.endswith('.gltf'): bpy.ops.import_scene.gltf(filepath=path, guess_original_bind_pose=False)
    else: bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for uc in list(o.users_collection): uc.objects.unlink(o)
        c.objects.link(o)
    return new

def _wrap(new, name, c, scale, loc=(0, 0, 0), rotz=0.0):
    root = link(bpy.data.objects.new(name, None), c)
    for o in new:
        if o.parent is None: o.parent = root
    root.scale = (scale,) * 3; root.location = loc; root.rotation_euler[2] = rotz
    bpy.context.view_layer.update(); return root

def living_room():
    c = coll('living')
    new = _import(f'{A}/buildings/modern_apartment_interior/Modern_apartment_interior.usdz', c)
    root = _wrap(new, 'apartment', c, 0.01)
    for o in new:          # no ceiling / roof (camera looks down into the room)
        if o.type == 'MESH':
            zmin = min((o.matrix_world @ Vector(b)).z for b in o.bound_box)
            if o.name == 'Material2.001' or zmin > 2.2: o.hide_render = True
    return c, root, new

def er_room(bed_top=(0.0, 0.0, SEAT_Z), heading=0.0):
    """Kidman room + hospital bed; bed long axis along world X (head at -X), mattress top at bed_top"""
    c = coll('er')
    new = _import(f'{A}/buildings/kidman_room/Kidman_Room.usdz', c)
    room = _wrap(new, 'kidman', c, 0.0175)
    for o in new:
        if o.type == 'MESH' and any(k in o.name for k in ('Main_1m_0', 'Main_61m_0', 'Main_Light_OFF', 'Main_2m_0')):
            o.hide_render = True                                    # ceiling + outer shell
        if o.type == 'MESH' and any(k in o.name for k in ('Main_70m_0', 'Main_42m_0')):
            o.hide_render = True                                    # EXIT sign / decal (no readable text)
    bnew = _import(f'{A}/props/hospital_bed/source/BED ASSEST_2.fbx', c)
    bed = _wrap(bnew, 'hbed', c, 1.0)
    bm = [o for o in bnew if o.type == 'MESH' and len(o.data.vertices) > 100][0]
    lo, hi = bounds([bm]); s = 2.15 / (hi.x - lo.x)      # 2.15 m long
    bed.scale = (s, s, s); bpy.context.view_layer.update()
    lo, hi = bounds([bm])
    # mattress top: highest hit in the middle of the bed
    dg = bpy.context.evaluated_depsgraph_get(); ctr = (lo + hi) / 2
    hit = bpy.context.scene.ray_cast(dg, Vector((ctr.x, ctr.y, hi.z + 1)), Vector((0, 0, -1)))
    top = hit[1].z if hit[0] else hi.z
    return c, room, bed, bm, (lo, hi, top)

def bounds(objs):
    dg = bpy.context.evaluated_depsgraph_get(); lo = Vector((1e9,) * 3); hi = -lo
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        for v in me.vertices:
            w = oe.matrix_world @ v.co; lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
        oe.to_mesh_clear()
    return lo, hi

def mouse(c, length=0.09):
    """the owner's rigged mouse; body+head about 9 cm (tail extra). returns (ctrl empty, armature, meshes, actions)"""
    new = _import(f'{A}/animals/mouse/source/mouse.glb', c)
    for o in new:
        if o.name.startswith('Icosphere'): o.hide_render = True; o.hide_viewport = True
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    ms = [o for o in new if o.type == 'MESH' and not o.hide_render]
    top = [o for o in new if o.parent is None and not o.name.startswith('Icosphere')]
    ctrl = link(bpy.data.objects.new('mouse_ctrl', None), c)
    for o in top: o.parent = ctrl
    acts = {k: next(a for a in bpy.data.actions if k in a.name) for k in ('idol', 'jump', 'run')}
    arm.animation_data.action = acts['idol']
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    lo, hi = bounds(ms[:1])
    # body (without the tail) is about 45% of the full nose-to-tail length
    s = length / (0.45 * (hi - lo).length); ctrl.scale = (s, s, s)
    bpy.context.view_layer.update()
    return ctrl, arm, ms, acts

# ---------------------------------------------------------------- X-ray
def xray_setup(meshes, prop_owner, prop='xray', tint=(0.25, 0.6, 1.0), skin=('Body',)):
    """every material of `meshes` gets a mix to a see-through glowing-blue X-ray shader, driven by prop_owner[prop] (0..1)"""
    done = set()
    for o in meshes:
        for s in o.material_slots:
            m = s.material
            if not m or m.name in done or not m.use_nodes: continue
            is_skin = 'Body' in o.name and not any(k in m.name.lower() for k in ('eye', 'teeth', 'tongue', 'nail', 'lash', 'tear', 'occlusion'))
            done.add(m.name); nt = m.node_tree
            out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
            src = out.inputs['Surface'].links[0].from_socket if out.inputs['Surface'].links else None
            if src is None: continue
            lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
            em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*tint, 1); em.inputs['Strength'].default_value = 1.2 if is_skin else 0.0
            tr = nt.nodes.new('ShaderNodeBsdfTransparent')
            mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'POWER'; mt.inputs[1].default_value = 2.5
            nt.links.new(lw.outputs['Facing'], mt.inputs[0])
            mx1 = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(mt.outputs[0], mx1.inputs[0])
            nt.links.new(tr.outputs[0], mx1.inputs[1]); nt.links.new(em.outputs[0], mx1.inputs[2])
            mx2 = nt.nodes.new('ShaderNodeMixShader'); mx2.name = 'XRAYMIX'
            nt.links.new(src, mx2.inputs[1]); nt.links.new(mx1.outputs[0], mx2.inputs[2]); nt.links.new(mx2.outputs[0], out.inputs['Surface'])
            fc = mx2.inputs[0].driver_add('default_value'); d = fc.driver; d.type = 'AVERAGE'
            v = d.variables.new(); v.type = 'SINGLE_PROP'; v.targets[0].id_type = 'OBJECT'; v.targets[0].id = prop_owner
            v.targets[0].data_path = f'["{prop}"]'
            m.surface_render_method = 'DITHERED'
            m.use_transparent_shadow = True

def organ_mat(name, col, a=0.85):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.25
    b.inputs['Subsurface Weight'].default_value = 0.3; b.inputs['Coat Weight'].default_value = 0.6
    b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = 0.35
    b.inputs['Alpha'].default_value = a; m.surface_render_method = 'DITHERED'
    return m

def tube_curve(name, pts, radii, c, mat, res=16):
    """smooth tube through world points `pts` with per-point radius"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 6
    cu.resolution_u = res; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p, r in zip(sp.bezier_points, pts, radii):
        bp.co = p; bp.radius = r; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = link(bpy.data.objects.new(name, cu), c); o.data.materials.append(mat)
    return o

def stomach(c, top, mat):
    """J-shaped stomach bag: a fat tapered tube curving from the cardia (top) down and across to the pylorus.
    `top` = (origin, down, across, out) world vectors from Jake's torso (down = toward his feet, across = toward his right)."""
    o0, dn, ac, ou = top
    P = [o0 - dn * 0.01, o0 + dn * 0.03 - ac * 0.03, o0 + dn * 0.09 - ac * 0.045, o0 + dn * 0.15 - ac * 0.02, o0 + dn * 0.175 + ac * 0.04, o0 + dn * 0.15 + ac * 0.09, o0 + dn * 0.12 + ac * 0.115]
    R = [0.017, 0.05, 0.07, 0.065, 0.045, 0.025, 0.014]
    return tube_curve('stomach', P, R, c, mat, res=20)

def blanket(c, objs, x0, x1, y0, y1, step=0.02, lift=0.012, name='blanket'):
    """a soft blanket draped over `objs` (his body + the sofa): a grid dropped straight down onto them, smoothed so it
    bridges like cloth but never dips into what it covers; bevelled thickness, fabric material"""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); V, F = [], []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); n = len(V)
        V += [oe.matrix_world @ v.co for v in me.vertices]; F += [[n + i for i in pl.vertices] for pl in me.polygons]; oe.to_mesh_clear()
    bvh = BVHTree.FromPolygons(V, F)
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    H = np.zeros((nx, ny)); base = np.zeros((nx, ny))
    for i in range(nx):
        for j in range(ny):
            h = bvh.ray_cast(Vector((x0 + i * step, y0 + j * step, 3.0)), Vector((0, 0, -1)))
            base[i, j] = (h[0].z if h[0] else 0.0) + lift
    H[:] = base
    for _ in range(25):                     # cloth bridging: relax toward neighbours, never below the surface
        P = np.pad(H, 1, mode='edge'); A = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 4
        H = np.maximum(base, 0.5 * H + 0.5 * A)
    me = bpy.data.meshes.new(name)
    verts = [(x0 + i * step, y0 + j * step, H[i, j]) for i in range(nx) for j in range(ny)]
    faces = [(i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1) for i in range(nx - 1) for j in range(ny - 1)]
    me.from_pydata(verts, [], faces); me.update()
    o = link(bpy.data.objects.new(name, me), c)
    for pl in me.polygons: pl.use_smooth = True
    so = o.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.008; so.offset = 1
    o.modifiers.new('sub', 'SUBSURF').levels = 1
    m = bpy.data.materials.new('blanket'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.30, 0.34, 0.46, 1); b.inputs['Roughness'].default_value = 0.9
    b.inputs['Sheen Weight'].default_value = 0.5
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 220; bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.15
    nt.links.new(nz.outputs[0], bm.inputs['Height']); nt.links.new(bm.outputs[0], b.inputs['Normal'])
    o.data.materials.append(m)
    return o

def bathroom(offset):
    c = coll('bath')
    new = _import(f'{A}/buildings/bathroom_interior/scene.gltf', c)
    root = _wrap(new, 'bathroom', c, 1.0, loc=offset)
    for o in new:
        if o.type == 'MESH' and min((o.matrix_world @ Vector(b)).z for b in o.bound_box) > offset[2] + 2.7: o.hide_render = True   # ceiling
    return c, root, new
