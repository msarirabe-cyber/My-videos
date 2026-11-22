"""Characters for the Shower Burglar: Timothy (muscular_man, rigged), Mr Man variants, German shepherds."""
import bpy, bmesh, math, sys, os, numpy as np
from mathutils import Vector, Matrix
REPO = "/home/user/My-videos/"
sys.path.insert(0, REPO + "mocap"); sys.path.insert(0, REPO + "mocap/examples")


def append_objects(blend):
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = list(src.objects)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.name not in bpy.context.scene.collection.all_objects:
            bpy.context.scene.collection.objects.link(o)
    return new


def principled(name, color, rough=0.6, metal=0.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = spec
    return m


def cloth_mat(name, color, color2=None, scale=900.0, bump=0.25, rough=0.85):
    """woven fabric: fine weave bump + slight colour variation"""
    m = principled(name, color, rough, spec=0.2)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = scale; w.inputs['Distortion'].default_value = 1.5
    w.bands_direction = 'DIAGONAL'
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 60; n.inputs['Detail'].default_value = 6
    mix = nt.nodes.new('ShaderNodeMixRGB'); mix.inputs[1].default_value = (*color, 1)
    c2 = color2 or tuple(min(1, c * 1.35 + 0.02) for c in color); mix.inputs[2].default_value = (*c2, 1)
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'MULTIPLY'
    nt.links.new(tc.outputs['Object'], w.inputs['Vector']); nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    nt.links.new(w.outputs['Fac'], add.inputs[0]); nt.links.new(n.outputs['Fac'], add.inputs[1])
    nt.links.new(add.outputs[0], mix.inputs[0]); nt.links.new(mix.outputs[0], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.002
    nt.links.new(w.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def terry_mat(name, color=(0.93, 0.93, 0.9)):
    m = principled(name, color, 0.95, spec=0.1)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 450
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 12; n.inputs['Detail'].default_value = 4
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.003
    bp2 = nt.nodes.new('ShaderNodeBump'); bp2.inputs['Strength'].default_value = 0.35; bp2.inputs['Distance'].default_value = 0.02
    nt.links.new(tc.outputs['Object'], v.inputs['Vector']); nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    nt.links.new(v.outputs['Distance'], bp.inputs['Height']); nt.links.new(n.outputs['Fac'], bp2.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], bp2.inputs['Normal']); nt.links.new(bp2.outputs['Normal'], b.inputs['Normal'])
    return m


# ------------------------------------------------------------------ Timothy
def _shell(body, arm, name, keep, offset, smooth_iters, mat, solid=0.004, post=None, cuts=(), ratio=0.22):
    """a clothing layer made from the body surface: copy the region (clean cut edges), simplify + relax it so
    muscles don't show through, push it out, keep the skin weights"""
    o = body.copy(); o.data = body.data.copy(); o.name = name
    bpy.context.scene.collection.objects.link(o)
    for m in list(o.modifiers):
        if m.type != 'ARMATURE': o.modifiers.remove(m)
    bm = bmesh.new(); bm.from_mesh(o.data)
    for co, no in cuts:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=1e-5)
    dead = [f for f in bm.faces if not keep(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(o.data); bm.free()
    bpy.context.view_layer.objects.active = o
    dm = o.modifiers.new('dec', 'DECIMATE'); dm.ratio = ratio
    while o.modifiers[0].name != 'dec': bpy.ops.object.modifier_move_up(modifier='dec')
    bpy.ops.object.modifier_apply(modifier='dec')
    bm = bmesh.new(); bm.from_mesh(o.data)
    for _ in range(smooth_iters):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * (offset(v.co) if callable(offset) else offset)
    if post: post(bm)
    bm.to_mesh(o.data); bm.free()
    o.data.materials.clear(); o.data.materials.append(mat)
    sm = o.modifiers.new('solid', 'SOLIDIFY'); sm.thickness = solid; sm.offset = -1
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    for nm in ('sub', 'solid'):
        while o.modifiers[0].name != nm: bpy.ops.object.modifier_move_up(modifier=nm)
    for p in o.data.polygons: p.use_smooth = True
    return o


def _mask(body, name, test):
    vg = body.vertex_groups.new(name=name)
    ids = [v.index for v in body.data.vertices if test(v.co)]
    vg.add(ids, 1.0, 'REPLACE')
    m = body.modifiers.new(name, 'MASK'); m.vertex_group = name; m.invert_vertex_group = True
    return m


def load_timothy(outfit='hoodie', name='Timothy'):
    """outfit: 'hoodie' (dark hoodie, hood up, jeans, sneakers-free bare? -> socks), 'towel', 'robe' (towel + robe), 'bare' (shorts)"""
    new = append_objects(REPO + "assets/characters/muscular_man/muscular_man_rigged.blend")
    arm = [o for o in new if o.type == 'ARMATURE'][0]; body = [o for o in new if o.type == 'MESH'][0]
    arm.name = name; body.name = name + "_Body"
    parts = {'body': body}
    inarm = lambda c: abs(c.x) > 0.20 and c.z > 1.05
    if outfit == 'hoodie':
        hood_mat = cloth_mat(name + "_hoodie", (0.035, 0.04, 0.05), scale=700, bump=0.3)
        jeans_mat = cloth_mat(name + "_jeans", (0.045, 0.075, 0.16), (0.10, 0.15, 0.27), scale=1100, bump=0.35, rough=0.8)
        def keep_top(c):
            if abs(c.x) > 0.635: return False                       # hands stay bare
            if inarm(c): return True
            return 0.86 < c.z < 1.49 and abs(c.x) <= 0.33
        def off_top(c):
            if inarm(c): return 0.022
            return 0.034 if c.z < 1.2 else 0.026                     # looser at the belly/hem
        parts['hoodie'] = _shell(body, arm, name + "_Hoodie", keep_top, off_top, 12, hood_mat, solid=0.006, cuts=[((0,0,0.86),(0,0,1)),((0,0,1.49),(0,0,1)),((0.635,0,0),(1,0,0)),((-0.635,0,0),(1,0,0))])
        def keep_leg(c):
            return 0.085 < c.z < 0.99 and abs(c.x) < 0.30 and not inarm(c)
        parts['jeans'] = _shell(body, arm, name + "_Jeans", keep_leg, lambda c: 0.018 if c.z > 0.62 else 0.026, 14, jeans_mat, solid=0.005, cuts=[((0,0,0.085),(0,0,1)),((0,0,0.99),(0,0,1))])
        _mask(body, 'under_clothes', lambda c: (0.11 < c.z < 1.46 and abs(c.x) < 0.60) and not (abs(c.x) > 0.60))
        parts['hood'] = _hood(arm, name, hood_mat)
        parts['shoes'] = _sneakers(arm, body, name)
    if outfit in ('towel', 'robe'):
        parts['towel'] = _towel(arm, body, name)
        _mask(body, 'under_towel', lambda c: 0.645 < c.z < 1.005 and abs(c.x) < 0.30 and not inarm(c))
        wet = body.data.materials[0]
        b = wet.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.28
        if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 0.35; b.inputs['Coat Roughness'].default_value = 0.08
    if outfit == 'robe':
        robe_mat = terry_mat(name + "_robe", (0.55, 0.68, 0.80))
        def keep_robe(c):
            if abs(c.x) > 0.60: return False
            if inarm(c): return True
            return 0.50 < c.z < 1.49 and abs(c.x) <= 0.33
        parts['robe'] = _shell(body, arm, name + "_Robe", keep_robe, lambda c: 0.034 if not inarm(c) else 0.026, 14, robe_mat, solid=0.008, cuts=[((0,0,0.50),(0,0,1)),((0,0,1.49),(0,0,1)),((0.60,0,0),(1,0,0)),((-0.60,0,0),(1,0,0))])
    for o in parts.values():
        if o is not body and o.parent is None: o.parent = arm
    return arm, parts


def _weights_from(body, o, arm):
    """copy skin weights from the body to a new garment (nearest surface)"""
    for g in body.vertex_groups:
        if g.name.startswith('mixamorig') and g.name not in o.vertex_groups: o.vertex_groups.new(name=g.name)
    dt = o.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = body; dt.use_vert_data = True
    dt.data_types_verts = {'VGROUP_WEIGHTS'}; dt.vert_mapping = 'POLYINTERP_NEAREST'
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='dt')
    am = o.modifiers.new('Armature', 'ARMATURE'); am.object = arm; am.use_deform_preserve_volume = True
    o.parent = arm


def _hood(arm, name, mat):
    """hood worn up: an egg-shaped shell around the head with a face opening, rigid on the head bone"""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
    cx, cy, cz = 0.0, 0.035, 1.665
    for v in bm.verts:
        x, y, z = v.co
        # egg: wider at the back/top, tapering to the neck, long enough to cover the quiff
        v.co = Vector((cx + x * 0.118, cy + y * (0.150 if y > 0 else 0.150), cz + z * (0.168 if z > 0 else 0.215)))
    dead = [v for v in bm.verts if (v.co.y < cy - 0.075 and 1.50 < v.co.z < 1.775 and abs(v.co.x) < 0.086) or v.co.z < 1.475]
    bmesh.ops.delete(bm, geom=dead, context='VERTS')
    # drape: the lower rim widens onto the shoulders
    for v in bm.verts:
        if v.co.z < 1.56:
            k = (1.56 - v.co.z) / 0.085
            v.co.x *= 1 + 0.35 * k; v.co.y = cy + (v.co.y - cy) * (1 + 0.15 * k) + 0.012 * k
    me = bpy.data.meshes.new(name + "_Hood"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name + "_Hood", me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    sm = o.modifiers.new('solid', 'SOLIDIFY'); sm.thickness = 0.012; sm.offset = 1
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    vg = o.vertex_groups.new(name='mixamorig:Head'); vn = o.vertex_groups.new(name='mixamorig:Spine2')
    for v in me.vertices:
        w = min(1.0, max(0.0, (v.co.z - 1.49) / 0.07))
        vg.add([v.index], w, 'REPLACE'); vn.add([v.index], 1 - w, 'REPLACE')
    am = o.modifiers.new('Armature', 'ARMATURE'); am.object = arm
    o.parent = arm
    return o


def _towel(arm, body, name):
    """white bath towel wrapped round the waist: waist to just above the knee, rolled top edge, overlapping flap"""
    co = np.empty(len(body.data.vertices) * 3); body.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    cy = 0.03
    zs = np.linspace(1.02, 0.62, 16); nseg = 56
    bm = bmesh.new(); rings = []
    prev_r = None
    for zi, z in enumerate(zs):
        band = co[(np.abs(co[:, 2] - z) < 0.03) & (np.abs(co[:, 0]) < 0.30)]
        ang = np.arctan2(band[:, 1] - cy, band[:, 0]); rad = np.hypot(band[:, 0], band[:, 1] - cy)
        ring = []; rr = []
        for k in range(nseg):
            a = -math.pi + 2 * math.pi * k / nseg
            d = np.abs((ang - a + math.pi) % (2 * math.pi) - math.pi)
            # wrap: the towel spans the widest point near this direction (a convex wrap round both legs)
            m = d < 0.5
            r = (rad[m] * np.cos(d[m])).max() if m.any() else 0.15
            rr.append(r)
        rr = np.array(rr)
        for _ in range(3): rr = np.maximum(rr, (np.roll(rr, 1) + np.roll(rr, -1)) / 2)   # convex-ish
        t = zi / (len(zs) - 1)
        rr = rr + 0.012 + 0.016 * t                                           # hangs away from the legs lower down
        if prev_r is not None: rr = np.maximum(rr, prev_r * 0.985)            # never tucks in under itself
        prev_r = rr
        for k in range(nseg):
            a = -math.pi + 2 * math.pi * k / nseg
            fold = 0.004 * math.sin(a * 9 + zi * 0.3) * t                     # soft vertical folds
            r = rr[k] + fold
            ring.append(bm.verts.new((r * math.cos(a), cy + r * math.sin(a), z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(nseg):
            a, b = rings[i][k], rings[i][(k + 1) % nseg]; c, d = rings[i + 1][(k + 1) % nseg], rings[i + 1][k]
            bm.faces.new((a, b, c, d))
    # rolled top edge: a small torus-like roll just under the top ring
    me = bpy.data.meshes.new(name + "_Towel"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name + "_Towel", me); bpy.context.scene.collection.objects.link(o)
    mat = terry_mat(name + "_terry"); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    # flap + roll built as separate small pieces joined in
    bm = bmesh.new(); bm.from_mesh(me)
    top = [v for v in bm.verts if abs(v.co.z - zs[0]) < 1e-4]
    # roll
    ext = bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if all(abs(v.co.z - zs[0]) < 1e-4 for v in e.verts)])
    nv = [g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)]
    for v in nv:
        d = Vector((v.co.x, v.co.y - cy, 0)).normalized(); v.co += d * 0.016; v.co.z -= 0.012
    ext = bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if all(v in nv for v in e.verts)])
    nv2 = [g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)]
    for v in nv2:
        d = Vector((v.co.x, v.co.y - cy, 0)).normalized(); v.co -= d * 0.004; v.co.z -= 0.03
    bm.normal_update(); bm.to_mesh(me); bm.free()
    sm = o.modifiers.new('solid', 'SOLIDIFY'); sm.thickness = 0.007; sm.offset = 1
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    _weights_from(body, o, arm)
    # the towel is one wrap: blend each thigh's weight toward the hips so it swings like a skirt, not two trouser legs
    g = {n: o.vertex_groups.get('mixamorig:' + n) for n in ('Hips', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg', 'Spine')}
    for v in o.data.vertices:
        w = {}
        for ge in v.groups:
            w[o.vertex_groups[ge.group].name] = ge.weight
        t = min(1.0, max(0.0, (1.02 - v.co.z) / 0.40))
        leg = 0.82 * t ** 0.8
        k = min(1.0, max(-1.0, v.co.x / 0.08))
        for gg in list(o.vertex_groups): gg.remove([v.index])
        g['Hips'].add([v.index], 1 - leg, 'REPLACE')
        g['LeftUpLeg'].add([v.index], leg * (0.5 + 0.5 * k), 'REPLACE'); g['RightUpLeg'].add([v.index], leg * (0.5 - 0.5 * k), 'REPLACE')
    return o


def _sneakers(arm, body, name):
    """dark socks/sneaker layer over the feet (he broke in wearing shoes): shell of the foot, thicker sole"""
    mat = principled(name + "_shoe", (0.02, 0.02, 0.022), 0.6)
    sole = principled(name + "_sole", (0.75, 0.75, 0.72), 0.7)
    def keep(c): return c.z < 0.135
    def post(bm):
        for v in bm.verts:
            v.co.z = max(v.co.z, 0.002)          # flat sole, never below the floor
    o = _shell(body, arm, name + "_Shoes", keep, lambda c: 0.014, 6, mat, solid=0.004, post=post, cuts=[((0,0,0.135),(0,0,1))], ratio=0.35)
    return o


# ------------------------------------------------------------------ Mr Man variants
def load_mrman(variant='homeowner', name=None, height=1.78):
    import scene_utils
    root, arm, meshes = scene_utils.import_character(REPO + "assets/characters/mr_man_walking/scene.gltf", height=height)
    name = name or variant
    root.name = name; arm.name = name + "_Rig"
    by = {}
    for o in meshes:
        by[o.data.materials[0].name.split('.')[0]] = o
        o.name = name + "_" + o.data.materials[0].name.split('.')[0]
    for o in meshes:                       # private materials for this copy
        for i, m in enumerate(o.data.materials):
            o.data.materials[i] = m.copy()

    def tint(o, color, keep=0.35, gain=1.0):
        """recolour a garment: its own fabric shading (luma) x a new colour"""
        m = o.data.materials[0]; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        l = b.inputs['Base Color'].links[0]; src = l.from_socket
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, bw.inputs[0])
        mp = nt.nodes.new('ShaderNodeMapRange'); mp.inputs[3].default_value = 1 - keep; mp.inputs[4].default_value = 1 + keep
        nt.links.new(bw.outputs[0], mp.inputs[0])
        mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
        mx.inputs[1].default_value = (*[c * gain for c in color], 1); nt.links.new(mp.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], b.inputs['Base Color'])

    def skin(color):
        for o in meshes:
            if o.data.materials[0].name.startswith('Bodymat'):
                m = o.data.materials[0]; nt = m.node_tree; b = nt.nodes['Principled BSDF']
                l = b.inputs['Base Color'].links[0]; src = l.from_socket
                mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
                nt.links.new(src, mx.inputs[1]); mx.inputs[2].default_value = (*color, 1); nt.links.new(mx.outputs[0], b.inputs['Base Color'])

    def hide(key):
        for k, o in by.items():
            if k.startswith(key): o.hide_render = True; o.hide_viewport = True
    extras = {}
    if variant == 'homeowner':
        hide('Beardmat'); hide('Moustachemat')
        tint(by['Topmat'], (0.62, 0.74, 0.90), keep=0.55, gain=1.25)        # light-blue button-up
        tint(by['Bottommat'], (0.50, 0.42, 0.30), keep=0.4, gain=1.3)       # khaki trousers
    elif variant == 'officer1':
        hide('Eyewearmat'); hide('Beardmat')
        tint(by['Topmat'], (0.016, 0.022, 0.05), keep=0.2); tint(by['Bottommat'], (0.013, 0.017, 0.038), keep=0.2); extras = _police_gear(arm, meshes, name)
        tint(by['Shoesmat'], (0.02, 0.02, 0.02), keep=0.3)
    elif variant == 'officer2':
        hide('Eyewearmat'); hide('Beardmat'); hide('Moustachemat')
        tint(by['Topmat'], (0.016, 0.022, 0.05), keep=0.2); tint(by['Bottommat'], (0.013, 0.017, 0.038), keep=0.2); extras = _police_gear(arm, meshes, name)
        tint(by['Shoesmat'], (0.02, 0.02, 0.02), keep=0.3)
        skin((0.62, 0.50, 0.42)); tint(by['Hairmat'], (0.03, 0.025, 0.02), keep=0.5)
    by['extras'] = extras
    return root, arm, meshes, by


# ------------------------------------------------------------------ dogs
def load_dog(variant='a', name=None):
    new = append_objects(REPO + "assets/animals/german_shepherd/german_shepherd_rigged.blend")
    arm = [o for o in new if o.type == 'ARMATURE'][0]; meshes = [o for o in new if o.type == 'MESH']
    name = name or ('Dog_' + variant); arm.name = name
    coat = {'a': (1.0, 1.0, 1.0), 'b': (0.72, 0.62, 0.55), 'police': (1.08, 0.98, 0.86)}[variant]
    done = {}
    for o in meshes:
        o.name = name + "_" + o.name.split('.')[0].replace('Dog', '')
        for i, m in enumerate(o.data.materials):
            if m.name not in done:
                c = m.copy(); done[m.name] = c
                if 'mouth' not in m.name and coat != (1, 1, 1):
                    nt = c.node_tree; b = nt.nodes['Principled BSDF']; l = b.inputs['Base Color'].links[0]; src = l.from_socket
                    mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
                    nt.links.new(src, mx.inputs[1]); mx.inputs[2].default_value = (*coat, 1); nt.links.new(mx.outputs[0], b.inputs['Base Color'])
            o.data.materials[i] = done[m.name]
    body = [o for o in meshes if 'Body' in o.name][0]
    extras = {'collar': _dog_collar(arm, body, name, (0.45, 0.07, 0.05) if variant == 'a' else (0.05, 0.16, 0.42) if variant == 'b' else (0.03, 0.03, 0.03))}
    if variant == 'police':
        extras['vest'] = _dog_vest(arm, body, name)
    return arm, meshes, extras


def _dog_ring(body, y, pad, nseg=40):
    co = np.empty(len(body.data.vertices) * 3); body.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    return co


def _dog_collar(arm, body, name, color):
    """leather collar round the neck with a metal buckle and tag"""
    co = np.empty(len(body.data.vertices) * 3); body.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    b1 = arm.data.bones['neck2']; c = np.array(b1.head_local) * 0.55 + np.array(b1.tail_local) * 0.45
    ax = np.array(b1.tail_local) - np.array(b1.head_local); ax /= np.linalg.norm(ax)
    rel = co - c; t = rel @ ax; band = np.abs(t) < 0.02
    perp = rel[band] - np.outer(t[band], ax)
    cen = perp.mean(0); c = c + cen; perp = perp - cen
    e1 = np.cross(ax, [1, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
    ang = np.arctan2(perp @ e2, perp @ e1); rad = np.hypot(perp @ e1, perp @ e2)
    bm = bmesh.new(); nseg = 36; w = 0.016; rings = [[], []]
    for k in range(nseg):
        a = -math.pi + 2 * math.pi * k / nseg
        d = np.abs((ang - a + math.pi) % (2 * math.pi) - math.pi); m = d < 0.35
        r = (np.percentile(rad[m], 90) if m.any() else 0.07) + 0.016      # sits on top of the fur
        p = c + (e1 * math.cos(a) + e2 * math.sin(a)) * r
        rings[0].append(bm.verts.new(p - ax * w)); rings[1].append(bm.verts.new(p + ax * w))
    for k in range(nseg):
        bm.faces.new((rings[0][k], rings[0][(k + 1) % nseg], rings[1][(k + 1) % nseg], rings[1][k]))
    me = bpy.data.meshes.new(name + "_Collar"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name + "_Collar", me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(principled(name + "_collar", color, 0.5))
    for p in me.polygons: p.use_smooth = True
    sm = o.modifiers.new('solid', 'SOLIDIFY'); sm.thickness = 0.004; sm.offset = 1
    bv = o.modifiers.new('bev', 'BEVEL'); bv.width = 0.0012; bv.segments = 2
    # tag
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.013, depth=0.002)
    tag = bpy.context.object; tag.name = name + "_Tag"; tag.data.materials.append(principled(name + "_tag", (0.9, 0.75, 0.3), 0.25, metal=1.0))
    front = c + (e1 * 0 + e2 * 0)
    low = min(range(nseg), key=lambda k: rings[0][k].co.z if False else 0)
    pts = np.array([v.co for v in me.vertices]); lowp = pts[np.argmin(pts[:, 2] + 0.3 * pts[:, 1])]
    tag.location = Vector(lowp) + Vector((0, -0.004, -0.014)); tag.rotation_euler = (math.radians(80), 0, 0)
    bvt = tag.modifiers.new('bev', 'BEVEL'); bvt.width = 0.0006
    for ob in (o, tag):
        ob.parent = arm; ob.parent_type = 'BONE'; ob.parent_bone = 'neck2'
        ob.matrix_world = ob.matrix_world   # keep
        mw = ob.matrix_world.copy(); bpy.context.view_layer.update()
        ob.matrix_parent_inverse = (arm.matrix_world @ arm.pose.bones['neck2'].matrix @ Matrix.Translation((0, arm.data.bones['neck2'].length, 0))).inverted()
        ob.matrix_world = mw
    return o


def _dog_vest(arm, body, name):
    """K9 harness-vest: a fitted shell over the chest and back with girth straps and a reflective stripe (no lettering)"""
    black = cloth_mat(name + "_vest", (0.015, 0.016, 0.02), scale=1400, bump=0.4, rough=0.7)
    nt = black.node_tree; b = nt.nodes['Principled BSDF']
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'rest'
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uv.outputs[0], sep.inputs[0])
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'COMPARE'; m1.inputs[1].default_value = 0.555; m1.inputs[2].default_value = 0.011
    nt.links.new(sep.outputs[1], m1.inputs[0])
    mx = nt.nodes.new('ShaderNodeMixRGB'); mx.inputs[2].default_value = (0.8, 0.82, 0.85, 1)
    old = b.inputs['Base Color'].links[0].from_socket
    nt.links.new(old, mx.inputs[1]); nt.links.new(m1.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[0], b.inputs['Base Color'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = 0.7; mr.inputs[4].default_value = 0.3
    nt.links.new(m1.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
    o = body.copy(); o.data = body.data.copy(); o.name = name + "_Vest"; bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data)
    for co, no in [((0, -0.22, 0), (0, 1, 0)), ((0, 0.12, 0), (0, 1, 0)), ((0, 0, 0.47), (0, 0, 1)), ((0, -0.17, 0), (0, 1, 0)), ((0, -0.11, 0), (0, 1, 0)), ((0, 0.02, 0), (0, 1, 0)), ((0, 0.075, 0), (0, 1, 0))]:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=1e-5)
    def keep(c):
        if not (-0.22 < c.y < 0.12): return False
        if c.z > 0.47: return True                      # back + flanks
        return c.z > 0.37 and (-0.17 < c.y < -0.11 or 0.02 < c.y < 0.075)   # two girth straps under the chest/belly
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context='FACES')
    for _ in range(8):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    for v in bm.verts: v.co += v.normal * 0.024
    uvl = bm.loops.layers.uv.new('rest')
    for f in bm.faces:
        for l in f.loops: l[uvl].uv = (l.vert.co.y, l.vert.co.z)
    bm.to_mesh(o.data); bm.free()
    o.data.materials.clear(); o.data.materials.append(black)
    for p in o.data.polygons: p.use_smooth = True
    sm = o.modifiers.new('solid', 'SOLIDIFY'); sm.thickness = 0.008; sm.offset = 1
    bpy.context.view_layer.objects.active = o
    while o.modifiers[0].type != 'SOLIDIFY': bpy.ops.object.modifier_move_up(modifier='solid')
    o.parent = arm
    return o


def _rest_points(meshes):
    pts = []
    for o in meshes:
        if o.hide_render: continue
        co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
        mw = np.array(o.matrix_world); pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])
    return np.concatenate(pts)


def _bone_parent(ob, arm, bone):
    mw = ob.matrix_world.copy()
    ob.parent = arm; ob.parent_type = 'BONE'; ob.parent_bone = bone
    bpy.context.view_layer.update()
    ob.matrix_world = mw


def _police_gear(arm, meshes, name):
    """duty belt (buckle, pouches, holster shape), metal badge on the chest, plain shoulder patches. No lettering."""
    P = _rest_points([m for m in meshes if 'Top' in m.name or 'Bottom' in m.name])
    hips = [b for b in arm.data.bones if 'Hips' in b.name][0].name; sp2 = [b for b in arm.data.bones if 'Spine2' in b.name][0].name
    H = (arm.matrix_world @ arm.data.bones[hips].head_local)
    zb = H.z + 0.045
    band = P[(np.abs(P[:, 2] - zb) < 0.03) & (np.abs(P[:, 0]) < 0.3)]
    c = np.array([band[:, 0].mean(), (band[:, 1].min() + band[:, 1].max()) / 2, zb])
    ang = np.arctan2(band[:, 1] - c[1], band[:, 0] - c[0]); rad = np.hypot(band[:, 0] - c[0], band[:, 1] - c[1])
    leather = principled(name + "_belt", (0.012, 0.012, 0.012), 0.45)
    bm = bmesh.new(); nseg = 48; rings = [[], []]; rr = []
    for k in range(nseg):
        a = -math.pi + 2 * math.pi * k / nseg
        d = np.abs((ang - a + math.pi) % (2 * math.pi) - math.pi); m = d < 0.3
        rr.append((rad[m] * np.cos(d[m])).max() + 0.006 if m.any() else 0.15)
    rr = np.array(rr)
    for _ in range(2): rr = (np.roll(rr, 1) + rr * 2 + np.roll(rr, -1)) / 4
    for k in range(nseg):
        a = -math.pi + 2 * math.pi * k / nseg
        p = c + np.array([math.cos(a), math.sin(a), 0]) * rr[k]
        rings[0].append(bm.verts.new(p - [0, 0, 0.026])); rings[1].append(bm.verts.new(p + [0, 0, 0.026]))
    for k in range(nseg):
        bm.faces.new((rings[0][k], rings[0][(k + 1) % nseg], rings[1][(k + 1) % nseg], rings[1][k]))
    me = bpy.data.meshes.new(name + "_Belt"); bm.to_mesh(me); bm.free()
    belt = bpy.data.objects.new(name + "_Belt", me); bpy.context.scene.collection.objects.link(belt); me.materials.append(leather)
    sm = belt.modifiers.new('solid', 'SOLIDIFY'); sm.thickness = 0.006; sm.offset = 1
    bv = belt.modifiers.new('bev', 'BEVEL'); bv.width = 0.002; bv.segments = 2
    for p in me.polygons: p.use_smooth = True
    out = [belt]
    def pouch(a_deg, size, mat, rad_extra=0.012, zoff=-0.015):
        a = math.radians(a_deg); k = int(round((a + math.pi) / (2 * math.pi) * nseg)) % nseg
        p = c + np.array([math.cos(a), math.sin(a), 0]) * (rr[k] + rad_extra + size[1] / 2)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(p[0], p[1], p[2] + zoff)); ob = bpy.context.object
        ob.scale = size; ob.rotation_euler = (0, 0, a - math.pi / 2); bpy.ops.object.transform_apply(scale=True)
        b = ob.modifiers.new('bev', 'BEVEL'); b.width = min(size) * 0.3; b.segments = 4
        ob.data.materials.append(mat); ob.name = name + "_Pouch"
        for pl in ob.data.polygons: pl.use_smooth = True
        out.append(ob); return ob
    steel = principled(name + "_steel", (0.75, 0.75, 0.78), 0.25, metal=1.0)
    pouch(-90, (0.05, 0.008, 0.04), steel, rad_extra=0.004, zoff=0)            # buckle (front)
    pouch(-140, (0.06, 0.035, 0.085), leather)                                   # cuff case
    pouch(-25, (0.055, 0.04, 0.13), leather, zoff=-0.05)                         # holster (left... plain shape)
    pouch(160, (0.07, 0.03, 0.07), leather)                                      # radio pouch
    for ob in out: _bone_parent(ob, arm, hips)
    # badge: bevelled shield
    gold = principled(name + "_badge", (0.95, 0.72, 0.25), 0.22, metal=1.0)
    S = (arm.matrix_world @ arm.data.bones[sp2].head_local)
    zc = S.z + 0.10; xc = 0.095
    near = P[(np.abs(P[:, 2] - zc) < 0.02) & (np.abs(P[:, 0] - xc) < 0.02)]
    yf = near[:, 1].min() - 0.004
    bm = bmesh.new()
    prof = [(0, -0.030), (0.018, -0.016), (0.022, 0.004), (0.02, 0.022), (0.008, 0.026), (0, 0.03), (-0.008, 0.026), (-0.02, 0.022), (-0.022, 0.004), (-0.018, -0.016)]
    vs = [bm.verts.new((xc + x, yf, zc + z)) for x, z in prof]; f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for g in ext['geom']:
        if isinstance(g, bmesh.types.BMVert): g.co.y -= 0.004
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name + "_Badge"); bm.to_mesh(me); bm.free()
    badge = bpy.data.objects.new(name + "_Badge", me); bpy.context.scene.collection.objects.link(badge); me.materials.append(gold)
    b = badge.modifiers.new('bev', 'BEVEL'); b.width = 0.0015; b.segments = 3
    _bone_parent(badge, arm, sp2); out.append(badge)
    return out
