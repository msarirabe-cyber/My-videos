"""Prepare characters: re-rig, recolour clothing, add props (caps, hard hats...)."""
import bpy, math, os, sys
from mathutils import Vector, Matrix
import chars, rig

# ---------------------------------------------------------------- materials
def mat(name, rgb, rough=0.5, metal=0.0, emit=None, emit_str=0.0, alpha=1.0, trans=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_str
    if trans:
        b.inputs['Transmission Weight'].default_value = trans
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    return m


def recolor(m, rgb, strength=1.0, rough=None, keep_detail=1.0):
    """Recolour a textured material: base = luminance(texture) * rgb."""
    if not m or not m.use_nodes:
        return
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None:
        return
    inp = b.inputs['Base Color']
    col = nt.nodes.new('ShaderNodeRGB'); col.outputs[0].default_value = (*rgb, 1)
    if inp.is_linked:
        src = inp.links[0].from_socket
        bw = nt.nodes.new('ShaderNodeRGBToBW')
        nt.links.new(src, bw.inputs[0])
        # normalise brightness a bit so dark textures still take the colour
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs[1].default_value = 0.0; mr.inputs[2].default_value = 0.6
        mr.inputs[3].default_value = 1.0 - 0.55 * keep_detail; mr.inputs[4].default_value = 1.0
        nt.links.new(bw.outputs[0], mr.inputs[0])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1.0
        nt.links.new(mr.outputs[0], mix.inputs[6]); nt.links.new(col.outputs[0], mix.inputs[7])
        nt.links.new(mix.outputs[2], inp)
    else:
        inp.default_value = (*rgb, 1)
    if rough is not None:
        if b.inputs['Roughness'].is_linked:
            nt.links.remove(b.inputs['Roughness'].links[0])
        b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = 0.0 if not b.inputs['Metallic'].is_linked else b.inputs['Metallic'].default_value


# ---------------------------------------------------------------- armature build
def build_armature(name, joints, parent_of, tails):
    ad = bpy.data.armatures.new(name)
    ao = bpy.data.objects.new(name, ad)
    bpy.context.scene.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ao.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = {}
    for n, h in joints.items():
        b = ad.edit_bones.new(n)
        b.head = h
        b.tail = tails[n]
        b.roll = 0
        eb[n] = b
    for n, p in parent_of.items():
        if p:
            eb[n].parent = eb[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    return ao


def humanoid(J):
    """J: semantic -> head position (both sides).  Returns parent map and tails."""
    par = {'Hips': None, 'Spine': 'Hips', 'Spine1': 'Spine', 'Spine2': 'Spine1', 'Neck': 'Spine2', 'Head': 'Neck'}
    tails = {'Hips': J['Spine'], 'Spine': J['Spine1'], 'Spine1': J['Spine2'], 'Spine2': J['Neck'],
             'Neck': J['Head'], 'Head': J['HeadTop']}
    for l, S, sg in rig.SIDES:
        par.update({S + 'Shoulder': 'Spine2', S + 'Arm': S + 'Shoulder', S + 'ForeArm': S + 'Arm',
                    S + 'Hand': S + 'ForeArm', S + 'UpLeg': 'Hips', S + 'Leg': S + 'UpLeg',
                    S + 'Foot': S + 'Leg', S + 'ToeBase': S + 'Foot'})
        tails.update({S + 'Shoulder': J[S + 'Arm'], S + 'Arm': J[S + 'ForeArm'], S + 'ForeArm': J[S + 'Hand'],
                      S + 'Hand': J[S + 'HandMiddle1'], S + 'UpLeg': J[S + 'Leg'], S + 'Leg': J[S + 'Foot'],
                      S + 'Foot': J[S + 'ToeBase'], S + 'ToeBase': J[S + 'ToeEnd']})
        for f in rig.FINGERS:
            for i in (1, 2, 3):
                n = f'{S}Hand{f}{i}'
                par[n] = S + 'Hand' if i == 1 else f'{S}Hand{f}{i-1}'
                tails[n] = J[f'{S}Hand{f}{i+1}']
    joints = {k: J[k] for k in par}
    return joints, par, tails


def mirror_joints(JL):
    J = {}
    for k, v in JL.items():
        v = Vector(v)
        if k.startswith('L:'):
            J['Left' + k[2:]] = v
            J['Right' + k[2:]] = Vector((-v.x, v.y, v.z))
        else:
            J[k] = v
    return J


# ---------------------------------------------------------------- worker (Man Player)
WORKER_J = {
    'Hips': (0, 0.042, 0.981), 'Spine': (0, 0.026, 1.057), 'Spine1': (0, 0.015, 1.12), 'Spine2': (0, 0.027, 1.24),
    'Neck': (0, 0.077, 1.514), 'Head': (0, 0.063, 1.591), 'HeadTop': (0, 0.04, 1.80),
    'L:Shoulder': (0.057, 0.065, 1.451), 'L:Arm': (0.176, 0.097, 1.454), 'L:ForeArm': (0.433, 0.094, 1.449),
    'L:Hand': (0.679, 0.094, 1.449),
    'L:HandIndex1': (0.773, 0.06, 1.453), 'L:HandIndex2': (0.812, 0.06, 1.451), 'L:HandIndex3': (0.838, 0.06, 1.45), 'L:HandIndex4': (0.86, 0.06, 1.449),
    'L:HandMiddle1': (0.774, 0.081, 1.455), 'L:HandMiddle2': (0.819, 0.08, 1.453), 'L:HandMiddle3': (0.848, 0.081, 1.452), 'L:HandMiddle4': (0.872, 0.081, 1.45),
    'L:HandRing1': (0.773, 0.099, 1.452), 'L:HandRing2': (0.815, 0.099, 1.451), 'L:HandRing3': (0.842, 0.1, 1.45), 'L:HandRing4': (0.864, 0.1, 1.449),
    'L:HandPinky1': (0.77, 0.116, 1.447), 'L:HandPinky2': (0.801, 0.116, 1.447), 'L:HandPinky3': (0.821, 0.117, 1.447), 'L:HandPinky4': (0.84, 0.117, 1.446),
    'L:HandThumb1': (0.698, 0.072, 1.442), 'L:HandThumb2': (0.737, 0.031, 1.442), 'L:HandThumb3': (0.761, 0.02, 1.442), 'L:HandThumb4': (0.783, 0.008, 1.442),
    'L:UpLeg': (0.091, 0.042, 0.959), 'L:Leg': (0.083, 0.040, 0.521), 'L:Foot': (0.074, 0.06, 0.07),
    'L:ToeBase': (0.089, -0.081, 0.038), 'L:ToeEnd': (0.095, -0.14, 0.03),
}
# original USD joint -> semantic (anything not listed inherits from its parent)
WORKER_VG = {
    'n32': 'Hips', 'n35': 'LeftUpLeg', 'n37': 'LeftLeg', 'n39': 'LeftFoot', 'n41': 'LeftToeBase', 'n43': 'LeftToeBase',
    'n65': 'RightUpLeg', 'n71': 'RightLeg', 'n73': 'RightFoot', 'n75': 'RightToeBase', 'n87': 'RightToeBase',
    'n95': 'Spine', 'n97': 'Spine1', 'n99': 'Spine2', 'n101': 'Neck', 'n105': 'Head',
    'n213': 'Spine2', 'n217': 'Spine2',
    'n117': 'LeftShoulder', 'n119': 'LeftArm', 'n121': 'LeftForeArm', 'n129': 'LeftHand',
    'n165': 'RightShoulder', 'n167': 'RightArm', 'n173': 'RightForeArm', 'n181': 'RightHand',
}
for _S, _ch in (('Left', {'Middle': 131, 'Index': 137, 'Ring': 143, 'Pinky': 149, 'Thumb': 155}),
                ('Right', {'Middle': 183, 'Ring': 189, 'Thumb': 195, 'Index': 201, 'Pinky': 207})):
    for _f, _n in _ch.items():
        for _i in range(3):
            WORKER_VG[f'n{_n + 2*_i}'] = f'{_S}Hand{_f}{_i+1}'


def bake_meshes(objs):
    """Return static copies (world space) of skinned meshes, keeping vertex groups."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in objs:
        if o.type != 'MESH':
            continue
        e = o.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg)
        me.transform(o.matrix_world)
        no = bpy.data.objects.new(o.name, me)
        bpy.context.scene.collection.objects.link(no)
        if len(no.vertex_groups) == 0:
            for vg in o.vertex_groups:
                no.vertex_groups.new(name=vg.name)
        out.append((o, no))
    return out


def remap_groups(old, new, arm_old, vgmap):
    """Merge per-vertex weights of old joints into semantic groups."""
    parent = {b.name: (b.parent.name if b.parent else None) for b in arm_old.data.bones}

    def sem(n):
        while n is not None:
            if n in vgmap:
                return vgmap[n]
            n = parent.get(n)
        return 'Hips'
    idx2sem = {vg.index: sem(vg.name) for vg in new.vertex_groups}
    acc = []
    for v in new.data.vertices:
        d = {}
        for g in v.groups:
            s = idx2sem.get(g.group)
            if s:
                d[s] = d.get(s, 0) + g.weight
        acc.append(d)
    for vg in list(new.vertex_groups):
        new.vertex_groups.remove(vg)
    groups = {}
    for i, d in enumerate(acc):
        tot = sum(d.values()) or 1
        if not d:
            d = {'Hips': 1.0}; tot = 1
        for s, w in d.items():
            if s not in groups:
                groups[s] = new.vertex_groups.new(name=s)
            groups[s].add([i], w / tot, 'REPLACE')


def finish_char(name, meshes, J):
    joints, par, tails = humanoid(J)
    arm = build_armature('ARM_' + name, joints, par, tails)
    root = bpy.data.objects.new('CH_' + name, None)
    bpy.context.scene.collection.objects.link(root)
    arm.parent = root
    for m in meshes:
        m.parent = arm
        md = m.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    return root, arm


def prep_worker():
    root, objs = chars.load('worker', rest=False)
    arm_old = next(o for o in objs if o.type == 'ARMATURE')
    pairs = bake_meshes([o for o in objs if o.type == 'MESH'])
    news = []
    for o, n in pairs:
        remap_groups(o, n, arm_old, WORKER_VG)
        news.append(n)
    for o in objs:
        bpy.data.objects.remove(o)
    bpy.data.objects.remove(root)
    J = mirror_joints(WORKER_J)
    root, arm = finish_char('worker', news, J)
    # ---- clothing: blue factory overalls, black work boots
    blue = (0.05, 0.16, 0.42)
    for m in news:
        for ms in m.data.materials:
            if ms is None:
                continue
            if ms.name.startswith('T_shirt'):
                recolor(ms, blue, rough=0.85, keep_detail=0.6)
            elif ms.name.startswith('Classic_Shorts'):
                recolor(ms, (0.04, 0.13, 0.36), rough=0.85, keep_detail=0.6)
            elif ms.name.startswith('Std_Skin_Leg'):
                recolor(ms, (0.04, 0.13, 0.36), rough=0.9, keep_detail=0.2)
            elif ms.name.startswith('Boots'):
                recolor(ms, (0.10, 0.08, 0.06), rough=0.6)
    c = rig.Char('worker', root, arm)
    add_cap(c)
    return c


# ---------------------------------------------------------------- props on heads
def attach(obj, c, sem):
    """Parent obj (already placed in char space at rest) to a bone, keep transform."""
    bpy.context.view_layer.update()
    mw = c.root.matrix_world.inverted()  # obj given in char space; root at origin now
    obj.parent = c.arm
    obj.parent_type = 'BONE'
    obj.parent_bone = c.map[sem]
    bpy.context.view_layer.update()
    pb = c.arm.pose.bones[c.map[sem]]
    bone_world = c.arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.length, 0))
    obj.matrix_parent_inverse = bone_world.inverted()


def head_metrics(c):
    h = c.head['Head']; top = c.tail['Head']
    return h, top


def add_cap(c, color=(0.05, 0.16, 0.42)):
    h, top = head_metrics(c)
    crown_z = top.z - 0.02
    cy = h.y - 0.005
    r = 0.105
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=32, ring_count=16, location=(0, cy, crown_z - 0.07))
    cap = bpy.context.active_object; cap.name = c.name + '_cap'
    cap.scale = (1.0, 1.12, 0.78)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for v in cap.data.vertices:
        v.select = v.co.z < -0.002
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='VERT'); bpy.ops.object.mode_set(mode='OBJECT')
    sol = cap.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.008
    cap.data.materials.append(mat('cap_' + c.name, color, 0.8))
    # brim
    bpy.ops.mesh.primitive_cylinder_add(radius=0.085, depth=0.008, location=(0, cy - 0.11, crown_z - 0.07))
    brim = bpy.context.active_object; brim.name = c.name + '_brim'
    brim.scale = (1.05, 0.75, 1); brim.rotation_euler = (math.radians(-8), 0, 0)
    brim.data.materials.append(mat('cap_' + c.name, color, 0.8))
    # SMILEX patch
    bpy.ops.mesh.primitive_plane_add(size=0.05, location=(0, cy - r * 1.1 + 0.012, crown_z - 0.03))
    patch = bpy.context.active_object; patch.rotation_euler = (math.radians(75), 0, 0); patch.scale = (1.4, 0.6, 1)
    patch.data.materials.append(mat('teal_patch', (0.0, 0.62, 0.6), 0.5))
    # safety glasses pushed up on the cap
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, cy - r * 1.02, crown_z - 0.005))
    gl = bpy.context.active_object; gl.name = c.name + '_glasses'
    gl.scale = (0.15, 0.012, 0.035); gl.rotation_euler = (math.radians(-35), 0, 0)
    bev = gl.modifiers.new('b', 'BEVEL'); bev.width = 0.005; bev.segments = 3
    gl.data.materials.append(mat('safety_glass', (0.75, 0.9, 1.0), 0.05, alpha=0.45))
    for o in (cap, brim, patch, gl):
        for p in o.data.polygons:
            p.use_smooth = True
        attach(o, c, 'Head')


def add_hardhat(c, color):
    h, top = head_metrics(c)
    crown_z = top.z - 0.015
    cy = h.y - 0.0
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, segments=32, ring_count=16, location=(0, cy, crown_z - 0.07))
    hat = bpy.context.active_object; hat.name = c.name + '_hardhat'
    hat.scale = (1.0, 1.12, 0.95)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for v in hat.data.vertices:
        v.select = v.co.z < -0.001
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='VERT'); bpy.ops.object.mode_set(mode='OBJECT')
    sol = hat.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.01
    m = mat('hardhat_' + str(color), color, 0.25)
    hat.data.materials.append(m)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=0.008, location=(0, cy - 0.01, crown_z - 0.075))
    brim = bpy.context.active_object; brim.scale = (0.85, 1.05, 1); brim.data.materials.append(m)
    for o in (hat, brim):
        for p in o.data.polygons:
            p.use_smooth = True
        attach(o, c, 'Head')


# ---------------------------------------------------------------- engineers (IWI OBJ, auto-rigged)
ENG_J = {
    'Hips': (0, 0.0, 0.96), 'Spine': (0, 0.0, 1.05), 'Spine1': (0, 0.0, 1.15), 'Spine2': (0, 0.0, 1.27),
    'Neck': (0, 0.02, 1.50), 'Head': (0, 0.02, 1.58), 'HeadTop': (0, 0.0, 1.80),
    'L:Shoulder': (0.05, 0.03, 1.43), 'L:Arm': (0.17, 0.065, 1.425), 'L:ForeArm': (0.45, 0.07, 1.42),
    'L:Hand': (0.72, 0.07, 1.418),
    'L:HandIndex1': (0.81, 0.04, 1.40), 'L:HandIndex2': (0.85, 0.04, 1.392), 'L:HandIndex3': (0.88, 0.04, 1.388), 'L:HandIndex4': (0.91, 0.04, 1.385),
    'L:HandMiddle1': (0.81, 0.063, 1.40), 'L:HandMiddle2': (0.855, 0.063, 1.392), 'L:HandMiddle3': (0.89, 0.063, 1.388), 'L:HandMiddle4': (0.925, 0.063, 1.385),
    'L:HandRing1': (0.805, 0.083, 1.40), 'L:HandRing2': (0.848, 0.083, 1.392), 'L:HandRing3': (0.88, 0.083, 1.388), 'L:HandRing4': (0.91, 0.083, 1.385),
    'L:HandPinky1': (0.80, 0.10, 1.40), 'L:HandPinky2': (0.835, 0.10, 1.393), 'L:HandPinky3': (0.86, 0.10, 1.39), 'L:HandPinky4': (0.885, 0.10, 1.388),
    'L:HandThumb1': (0.745, 0.035, 1.405), 'L:HandThumb2': (0.785, 0.005, 1.392), 'L:HandThumb3': (0.815, -0.015, 1.386), 'L:HandThumb4': (0.84, -0.028, 1.382),
    'L:UpLeg': (0.09, 0.0, 0.94), 'L:Leg': (0.09, 0.0, 0.52), 'L:Foot': (0.09, 0.03, 0.08),
    'L:ToeBase': (0.09, -0.09, 0.03), 'L:ToeEnd': (0.09, -0.14, 0.02),
}

ENG_STYLE = [  # hair colour, hard-hat colour, trousers
    ((0.03, 0.025, 0.02), (0.95, 0.95, 0.95), (0.08, 0.08, 0.09)),
    ((0.55, 0.38, 0.16), (1.0, 0.75, 0.05), (0.12, 0.10, 0.08)),
    ((0.30, 0.09, 0.03), (1.0, 0.38, 0.05), (0.05, 0.07, 0.13)),
]


def prep_engineer(i):
    root0, objs = chars.load('engineer')
    o = objs[0]
    bpy.context.view_layer.update()
    o.data.transform(o.matrix_world)
    o.parent = None
    o.matrix_world = Matrix()
    bpy.data.objects.remove(root0)
    o.name = f'engineer{i}_body'
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bm.to_mesh(o.data); bm.free()
    J = mirror_joints(ENG_J)
    joints, par, tails = humanoid(J)
    arm = build_armature(f'ARM_engineer{i}', joints, par, tails)
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    o.select_set(True); arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    # any vertex left without weights -> nearest bone by distance
    fix_unweighted(o, arm)
    root = bpy.data.objects.new(f'CH_engineer{i}', None)
    bpy.context.scene.collection.objects.link(root)
    arm.parent = root
    hair, hat, pants = ENG_STYLE[i]
    newmats = []
    for ms in o.data.materials:
        m2 = ms.copy(); m2.name = f'eng{i}_{ms.name}'
        clean_obj_material(m2)
        if ms.name.startswith('Top'):
            recolor(m2, (0.92, 0.93, 0.95), rough=0.7, keep_detail=0.25)
        elif ms.name.startswith('Bottom'):
            recolor(m2, pants, rough=0.75, keep_detail=0.4)
        elif ms.name.startswith('Hair'):
            recolor(m2, hair, rough=0.6, keep_detail=0.5)
        elif ms.name.startswith('Shoes'):
            recolor(m2, (0.05, 0.05, 0.05), rough=0.4)
        newmats.append(m2)
    for k, m2 in enumerate(newmats):
        o.data.materials[k] = m2
    c = rig.Char(f'engineer{i}', root, arm)
    add_hardhat(c, hat)
    return c


def fix_unweighted(o, arm):
    names = [b.name for b in arm.data.bones]
    segs = [(b.name, b.head_local, b.tail_local) for b in arm.data.bones if 'Hand' not in b.name or b.name.endswith('Hand')]
    missing = [v for v in o.data.vertices if not any(g.weight > 1e-4 for g in v.groups)]
    if not missing:
        return
    print('unweighted', len(missing))
    for v in missing:
        best, bd = None, 1e9
        for n, h, t in segs:
            ab = t - h
            u = max(0, min(1, (v.co - h).dot(ab) / ab.length_squared))
            d = (v.co - (h + ab * u)).length
            if d < bd:
                best, bd = n, d
        vg = o.vertex_groups.get(best) or o.vertex_groups.new(name=best)
        vg.add([v.index], 1.0, 'REPLACE')


def clean_obj_material(m):
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    for inp in b.inputs:
        if inp.is_linked and inp.name not in ('Base Color', 'Normal'):
            nt.links.remove(inp.links[0])
    dif = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and '_diffuse' in n.image.name), None)
    if dif:
        nt.links.new(dif.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.55
    b.inputs['Metallic'].default_value = 0.0
    try:
        b.inputs['Specular IOR Level'].default_value = 0.4
    except KeyError:
        pass


# ---------------------------------------------------------------- the five extra models, re-dressed
def _mats(objs):
    out = {}
    for o in objs:
        if o.type == 'MESH':
            for ms in o.data.materials:
                if ms:
                    out[ms.name] = ms
    return out


def _arm(objs):
    return next(o for o in objs if o.type == 'ARMATURE')


def prep_coolman():
    root, objs = chars.load('coolman')
    for n, ms in _mats(objs).items():
        if 'Outfit_Top' in n:
            recolor(ms, (0.0, 0.40, 0.38), rough=0.6, keep_detail=0.7)     # teal SMILEX work jacket
        elif 'Outfit_Bottom' in n:
            recolor(ms, (0.05, 0.08, 0.16), rough=0.7, keep_detail=0.6)    # navy work trousers
    c = rig.Char('coolman', root, _arm(objs))
    add_hardhat(c, (0.95, 0.95, 0.95))
    return c


def prep_mrman():
    root, objs = chars.load('mrman')
    for n, ms in _mats(objs).items():
        if n.startswith('Topmat'):
            recolor(ms, (0.95, 0.42, 0.05), rough=0.7, keep_detail=0.6)    # hi-vis orange shirt
        elif n.startswith('Bottommat'):
            recolor(ms, (0.35, 0.30, 0.20), rough=0.8, keep_detail=0.6)    # khaki trousers
    c = rig.Char('mrman', root, _arm(objs))
    return c


def prep_topmodel():
    root, objs = chars.load('topmodel')
    for n, ms in _mats(objs).items():
        if n.startswith('Plaid_Punk_Shirt'):
            recolor(ms, (0.85, 0.88, 0.9), rough=0.7, keep_detail=0.35)    # plain light shirt
        elif n.startswith('Jeans'):
            recolor(ms, (0.05, 0.16, 0.42), rough=0.85, keep_detail=0.5)   # blue work trousers
    a = _arm(objs)
    a.data.pose_position = 'POSE'
    return Actor('topmodel', root, a)


def prep_dancer():
    root, objs = chars.load('dancer')
    d = os.path.join(chars.EXTRA, 'dancer-girl', 'textures')
    if not os.path.isdir(d):
        d = next(os.path.join(r, '') for r, ds, fs in os.walk(os.path.join(chars.EXTRA, 'dancer-girl')) if any('BaseColor' in f for f in fs))
    m = bpy.data.materials.new('dancer_outfit'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    def tex(key, nonc=False):
        f = next(f for f in os.listdir(d) if key in f)
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(d, f))
        if nonc:
            t.image.colorspace_settings.name = 'Non-Color'
        return t
    bc = tex('BaseColor'); nt.links.new(bc.outputs[0], b.inputs['Base Color'])
    rg = tex('Roughness', True); nt.links.new(rg.outputs[0], b.inputs['Roughness'])
    nm = tex('Normal', True); nn = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nm.outputs[0], nn.inputs[1]); nt.links.new(nn.outputs[0], b.inputs['Normal'])
    for o in objs:
        if o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(m)
    recolor(m, (0.0, 0.55, 0.52), keep_detail=0.8)   # teal SMILEX outfit
    a = _arm(objs)
    a.data.pose_position = 'POSE'
    cands = [x for x in bpy.data.actions if 'mixamo.com' in x.name and x.frame_range[1] > 300]
    act = cands[-1] if cands else None
    print('dancer action', act.name if act else None)
    ac = Actor('dancer', root, a)
    ac.dance = act
    return ac


def prep_bear():
    root, objs = chars.load('runner')
    # keep only the bear costume; drop the small character, sword and ground plane
    keep = []
    for o in list(objs):
        if o.type == 'MESH':
            mn = [ms.name for ms in o.data.materials if ms]
            if not any(x.startswith('Material_204') for x in mn):
                bpy.data.objects.remove(o); objs.remove(o); continue
            keep.append(o)
    used = set()
    for o in keep:
        used |= {vg.name for vg in o.vertex_groups}
    for o in keep:
        for ms in o.data.materials:
            pass
    # re-normalise height on remaining meshes
    mn, mx = chars.mesh_bbox(keep)
    s = 1.95 / (mx.z - mn.z)
    root.scale = root.scale * s
    root.location = (0, 0, 0)
    bpy.context.view_layer.update()
    mn, mx = chars.mesh_bbox(keep)
    root.location = (-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)
    bpy.context.view_layer.update()
    root.location = (0, 0, 0) if False else root.location
    c = rig.Char('bear', root, _arm(objs), only=used)
    c.offset = Vector(root.location)
    return c


class Actor:
    """Character driven by its own baked action (built-in pose / dance clip)."""
    def __init__(self, name, root, arm):
        self.name, self.root, self.arm = name, root, arm

    def set_action(self, act_name, frame_offset=0, speed=1.0):
        act = act_name if not isinstance(act_name, str) else bpy.data.actions.get(act_name) or sorted([a for a in bpy.data.actions if a.name.startswith(act_name)], key=lambda a: -a.frame_range[1])[0]
        ad = self.arm.animation_data or self.arm.animation_data_create()
        ad.action = None
        tr = ad.nla_tracks.new()
        st = tr.strips.new(act.name[:50], int(frame_offset), act)
        st.scale = 1.0 / speed
        st.extrapolation = 'HOLD'
        return st
