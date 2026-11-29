"""Cool Man's right hand only (rest of the body removed), posed and baked.
build_hand(name, pose) -> object whose local frame is:
   origin = index fingertip, +X = along the index finger toward the tip, +Z = back of the hand (nail side).
pose: 'point' (index straight, others curled, thumb on the middle finger)."""
import bpy, os, math
from mathutils import Vector, Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
GLTF = os.path.join(REPO, 'assets/characters/cool_man/scene.gltf')

SKIN = (0.62, 0.30, 0.20, 1)
CURL = {'Index': (4, 8, 6), 'Middle': (62, 78, 45), 'Ring': (66, 80, 45), 'Pinky': (70, 82, 45)}


def _pb(arm, key):
    for b in arm.pose.bones:
        if b.name.startswith('mixamorig:') and b.name.split(':')[1].rsplit('_', 1)[0] == key:
            return b
    raise KeyError(key)


def _rotate_world(arm, pb, axis_w, ang):
    """rotate pose bone pb about a world axis by ang (radians), in its current pose"""
    bpy.context.view_layer.update()
    M = (arm.matrix_world @ pb.matrix).to_3x3().normalized()
    a_local = (M.inverted() @ axis_w).normalized()
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion(a_local, ang)
    bpy.context.view_layer.update()


def build_hand(name='Hand', pose='point'):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLTF)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    body = [o for o in new if o.type == 'MESH' and o.data.materials and 'Body' in o.data.materials[0].name][0]
    top = [o for o in new if o.type == 'MESH' and o.data.materials and 'Outfit_Top' in o.data.materials[0].name][0]
    mw = arm.matrix_world
    bpy.context.view_layer.update()

    def W(key, end='head'):
        pb = _pb(arm, key); return mw @ (pb.head if end == 'head' else pb.tail)
    hand_h = W('RightHand'); v1 = W('RightHandMiddle1') - hand_h
    v2 = W('RightHandIndex1') - W('RightHandPinky1')
    palm_n = v2.cross(v1).normalized()            # points out of the palm
    # finger curls (toward the palm)
    for f, angs in CURL.items():
        for i, a in enumerate(angs):
            pb = _pb(arm, f'RightHand{f}{i + 1}')
            bpy.context.view_layer.update()
            d = ((mw @ pb.tail) - (mw @ pb.head)).normalized()
            ax = d.cross(palm_n).normalized()
            _rotate_world(arm, pb, ax, math.radians(a))
    # thumb: swing toward the palm and rest on the curled middle finger
    for i, a in enumerate((28, 22, 18)):
        pb = _pb(arm, f'RightHandThumb{i + 1}')
        bpy.context.view_layer.update()
        d = ((mw @ pb.tail) - (mw @ pb.head)).normalized()
        tgt = (W('RightHandMiddle2') - (mw @ pb.head)).normalized()
        ax = d.cross(tgt).normalized()
        _rotate_world(arm, pb, ax, math.radians(a))
    bpy.context.view_layer.update()

    # bake the posed body + top (the top mesh carries the palm/back of the hand), keep only hand + a bit of forearm
    import bmesh
    dg = bpy.context.evaluated_depsgraph_get()
    wrist = W('RightHand'); fdir = (W('RightHand') - W('RightForeArm')).normalized()
    bm = bmesh.new()
    for src in (body, top):
        ev = src.evaluated_get(dg)
        me0 = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
        me0.transform(src.matrix_world)
        keep_bones = {g.index for g in src.vertex_groups if ('RightHand' in g.name)}
        if src is top:   # the glove: keep only the palm/back, drop its finger cuffs (the bare fingers continue inside)
            fing = {g.index for g in src.vertex_groups if ('RightHand' in g.name and g.name.split(':')[1].rsplit('_', 1)[0] != 'RightHand'
                                                               and 'Thumb1' not in g.name)}
            keep_bones = keep_bones
        fore = {g.index for g in src.vertex_groups if 'RightForeArm' in g.name}
        b2 = bmesh.new(); b2.from_mesh(me0)
        dl = b2.verts.layers.deform.active
        kill = []
        for v in b2.verts:
            w = v[dl]; wh = sum(x for k, x in w.items() if k in keep_bones); wf = sum(x for k, x in w.items() if k in fore)
            ok = wh > 0.3 or (wf > 0.3 and (v.co - wrist).dot(fdir) > -0.10)
            if src is top and ok:
                wfing = sum(x for k, x in w.items() if k in fing) if 'fing' in dir() else 0
                pass
            if not ok: kill.append(v)
        bmesh.ops.delete(b2, geom=kill, context='VERTS')
        if src is top:   # pull the glove's finger cuffs inside the bare fingers (no ring steps)
            fing = {g.index for g in src.vertex_groups if 'RightHand' in g.name and g.name.split(':')[1].rsplit('_', 1)[0] != 'RightHand'}
            b2.normal_update()
            for v in b2.verts:
                wf_ = sum(x for k, x in v[dl].items() if k in fing)
                if wf_ > 0.05: v.co += v.normal * 0.0012 * min(1.0, wf_ * 1.6)
            cuff_pts = [v.co.copy() for v in b2.verts if v.is_boundary and sum(x for k, x in v[dl].items() if k in fing) > 0.2]
        b2.to_mesh(me0); b2.free()
        if src is body:
            me = me0
        else:
            tmp = bpy.data.objects.new('tmp', me0); bpy.context.scene.collection.objects.link(tmp)
            meo = bpy.data.objects.new('tmpb', me); bpy.context.scene.collection.objects.link(meo)
            bpy.ops.object.select_all(action='DESELECT'); tmp.select_set(True); meo.select_set(True)
            bpy.context.view_layer.objects.active = meo; bpy.ops.object.join()
            me = meo.data; bpy.data.objects.remove(meo, do_unlink=True)
    bm.free()
    # local frame
    tip = W('RightHandIndex4', 'tail'); base = W('RightHandIndex2')
    X = (tip - base).normalized(); Z = (-palm_n - X * (-palm_n).dot(X)).normalized(); Y = Z.cross(X)
    R = Matrix((X, Y, Z)).transposed().to_4x4()
    # true fingertip = furthest vertex along X near the index tip
    tipv = max((v.co for v in me.vertices if (v.co - tip).length < 0.03), key=lambda c: (c - base).dot(X))
    T = Matrix.Translation(tipv)
    me.transform((T @ R).inverted()); cuff_pts = [(T @ R).inverted() @ c for c in cuff_pts]
    hand = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(hand)
    # fuse glove shell + bare fingers into ONE smooth skin surface (no cuff steps)
    bpy.ops.object.select_all(action='DESELECT'); hand.select_set(True); bpy.context.view_layer.objects.active = hand
    sd = hand.modifiers.new('sd', 'SUBSURF'); sd.levels = 2
    bpy.ops.object.modifier_apply(modifier='sd')
    so = hand.modifiers.new('so', 'SOLIDIFY'); so.thickness = 0.003; so.offset = -1.0
    bpy.ops.object.modifier_apply(modifier='so')
    rm = hand.modifiers.new('rm', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.0005; rm.adaptivity = 0.0
    bpy.ops.object.modifier_apply(modifier='rm')
    sm = hand.modifiers.new('sm', 'LAPLACIANSMOOTH'); sm.lambda_factor = 1.0; sm.iterations = 30
    sm.use_volume_preserve = True
    bpy.ops.object.modifier_apply(modifier='sm')
    # extra smoothing only around the old glove-cuff rims
    from mathutils.kdtree import KDTree
    kd = KDTree(len(cuff_pts))
    for i, c in enumerate(cuff_pts): kd.insert(hand.matrix_world.inverted() @ c if False else c, i)
    kd.balance()
    vg = hand.vertex_groups.new(name='cuff')
    for v in hand.data.vertices:
        co, i, d = kd.find(v.co)
        if d < 0.006: vg.add([v.index], (1 - d / 0.006) ** 0.7, 'REPLACE')
    sm2 = hand.modifiers.new('sm2', 'LAPLACIANSMOOTH'); sm2.lambda_factor = 1.0; sm2.iterations = 80
    sm2.use_volume_preserve = True; sm2.vertex_group = 'cuff'
    bpy.ops.object.modifier_apply(modifier='sm2')
    dc = hand.modifiers.new('dc', 'DECIMATE'); dc.ratio = 0.07
    bpy.ops.object.modifier_apply(modifier='dc')
    for p in hand.data.polygons: p.use_smooth = True
    # clean up the import
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    # skin: a little subsurface for realism
    # the glove part (from the top mesh) becomes bare skin matching the fingers
    skin = bpy.data.materials.new('HandSkin'); skin.use_nodes = True
    nt = skin.node_tree; sb = nt.nodes['Principled BSDF']
    sb.inputs['Base Color'].default_value = SKIN
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 4
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.08
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], sb.inputs['Normal'])
    hand.data.materials.clear(); hand.data.materials.append(skin)
    for m in hand.data.materials:
      b = m.node_tree.nodes.get('Principled BSDF')
      if b:
        b.inputs['Roughness'].default_value = 0.5
        b.inputs['Subsurface Weight'].default_value = 0.15
        b.inputs['Subsurface Radius'].default_value = (0.004, 0.0015, 0.001)
    return hand


def nail_point(hand, back=0.007):
    """world point on the top (nail) surface of the index finger, `back` m behind the tip"""
    dg = bpy.context.evaluated_depsgraph_get(); ev = hand.evaluated_get(dg)
    o = hand.matrix_world @ Vector((-back, 0, 0.05)); d = hand.matrix_world.to_3x3() @ Vector((0, 0, -1))
    inv = hand.matrix_world.inverted()
    ok, loc, nor, idx = ev.ray_cast(inv @ o, (inv.to_3x3() @ d).normalized())
    return (hand.matrix_world @ loc, (hand.matrix_world.to_3x3() @ nor).normalized()) if ok else (None, None)


def add_nail(hand):
    """a thin glossy fingernail on the index fingertip (projected onto the finger surface)"""
    import bmesh
    dg = bpy.context.evaluated_depsgraph_get(); ev = hand.evaluated_get(dg)
    # finger width at the nail
    ws = []
    for y in [i * 0.0005 for i in range(-30, 31)]:
        ok, loc, n, _ = ev.ray_cast(Vector((-0.006, y, 0.05)), Vector((0, 0, -1)))
        if ok and n.z > 0.35: ws.append(y)
    y0, y1 = min(ws), max(ws); yc = (y0 + y1) / 2; hw = (y1 - y0) / 2 * 0.80
    L = 0.0100
    bm = bmesh.new(); nx, ny = 14, 10; grid = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            u = i / nx; v = j / ny * 2 - 1
            x = -0.0026 - L * (1 - u)                     # from the base (u=0) to the free edge (u=1)
            # rounded base (cuticle) and slightly rounded free edge
            shape = 1 - (abs(v) ** 4) * (0.5 if u < 0.5 else 0.25)
            y = yc + v * hw * shape
            ok, loc, n, _ = ev.ray_cast(Vector((x, y, 0.05)), Vector((0, 0, -1)))
            if not ok: continue
            grid[i, j] = bm.verts.new(loc + n * 0.00025)
    for i in range(nx):
        for j in range(ny):
            q = [grid.get(k) for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            if all(q): bm.faces.new(q)
    me = bpy.data.meshes.new('Nail'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    nail = bpy.data.objects.new('Nail', me); bpy.context.scene.collection.objects.link(nail)
    sol = nail.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.0004; sol.offset = 1.0
    nail.parent = hand
    m = bpy.data.materials.new('NailMat'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    gx = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(gx.outputs['Object'], sx.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.0030; mr.inputs['From Max'].default_value = -0.0018
    nt.links.new(sx.outputs['X'], mr.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs['A'].default_value = (0.78, 0.48, 0.42, 1); mx.inputs['B'].default_value = (0.92, 0.86, 0.80, 1)
    nt.links.new(mr.outputs['Result'], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.22; b.inputs['Coat Weight'].default_value = 0.5
    me.materials.append(m)
    return nail
