"""Load, scale, re-dress the four characters of stickshift_short.
Every loader returns (root, arm, meshes) standing at `at`, facing -Y, rest pose."""
import bpy, os, math, numpy as np
from mathutils import Vector, Matrix

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
A = os.path.join(REPO, 'assets', 'characters')


def _new_objs(before):
    return [o for o in bpy.data.objects if o not in before]


def mesh_bounds(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world)
        pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    p = np.concatenate(pts)
    return p.min(0), p.max(0)


def _rest(arm):
    if arm.animation_data:
        arm.animation_data.action = None
        for t in list(arm.animation_data.nla_tracks):
            arm.animation_data.nla_tracks.remove(t)
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()


def _fit(root, arm, meshes, height, at):
    _rest(arm)
    for o in [root] + list(root.children_recursive):
        if o.animation_data:
            o.animation_data.action = None
    mn, mx = mesh_bounds(meshes)
    s = height / (mx[2] - mn[2])
    root.scale = [v * s for v in root.scale]
    bpy.context.view_layer.update()
    mn, mx = mesh_bounds(meshes)
    c = (mn + mx) / 2
    root.location = root.location + Vector((at[0] - c[0], at[1] - c[1], -mn[2]))
    bpy.context.view_layer.update()


def _top(o):
    while o.parent is not None:
        o = o.parent
    return o


def _coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def _move_to(objs, coll):
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)


def fabric(name, color, rough=0.85, bump=0.15, scale=900.0):
    """knit/cotton cloth material (fine noise bump), not a flat colour"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Sheen Weight'].default_value = 0.3
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = 2
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = bump
    nt.links.new(n.outputs['Fac'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    # slight colour variation
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['Factor'].default_value = 0.12
    mix.inputs[6].default_value = (*color, 1); mix.inputs[7].default_value = (*[c * 0.6 for c in color], 1)
    nt.links.new(n.outputs['Fac'], mix.inputs[0]); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    mix.clamp_factor = True
    return m


def tint_material(mat, color, amount=1.0):
    """multiply the base colour of a textured material toward `color`"""
    nt = mat.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    lk = b.inputs['Base Color'].links
    if not lk:
        b.inputs['Base Color'].default_value = (*color, 1); return
    src = lk[0].from_socket
    hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value = 0.0
    nt.links.new(src, hsv.inputs['Color'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = amount
    nt.links.new(hsv.outputs['Color'], mul.inputs[6]); mul.inputs[7].default_value = (*color, 1)
    nt.links.new(mul.outputs[2], b.inputs['Base Color'])


# --------------------------------------------------------------------------
def load_teen(at=(0, 0), height=1.72, shirt=(0.10, 0.32, 0.12), name='Teen'):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(A, 'teen_boy', 'source', 'protagonist.fbx'))
    new = _new_objs(before)
    arm = [o for o in new if o.type == 'ARMATURE'][0]; root = _top(arm)
    meshes = [o for o in new if o.type == 'MESH']
    _relink(new, os.path.join(A, 'teen_boy', 'textures'))
    for o in meshes:
        if o.name.startswith('outfit_top'):
            tint_material(o.material_slots[0].material, shirt)
    root.name = name
    _fit(root, arm, meshes, height, at)
    _move_to(new, _coll(name))
    return root, arm, meshes


def load_coolman(at=(0, 0), height=1.82, hoodie=(0.55, 0.06, 0.05), name='CoolMan'):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(A, 'cool_man', 'scene.gltf'))
    new = _new_objs(before)
    for o in new:
        if o.type == 'MESH' and not o.modifiers and o.parent is None:
            bpy.data.objects.remove(o)
    new = _new_objs(before)
    arm = [o for o in new if o.type == 'ARMATURE'][0]; root = _top(arm)
    meshes = [o for o in new if o.type == 'MESH']
    for o in meshes:
        for s in o.material_slots:
            if s.material and 'Outfit_Top' in s.material.name:
                tint_material(s.material, hoodie)
            if s.material and 'Glasses' in s.material.name:
                o.hide_render = True; o.hide_viewport = True
    meshes = [o for o in meshes if not o.hide_render]
    root.name = name
    _fit(root, arm, meshes, height, at)
    _move_to(_new_objs(before), _coll(name))
    return root, arm, meshes


def _relink(objs, texdir):
    files = os.listdir(texdir)
    for img in bpy.data.images:
        if img.filepath and not os.path.exists(bpy.path.abspath(img.filepath)):
            base = os.path.basename(img.filepath)
            if base in files:
                img.filepath = os.path.join(texdir, base); img.reload()


def load_fool(at=(0, 0), height=1.80, hoodie=(0.33, 0.35, 0.38), name='Fool'):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(A, 'the_fool', 'source', 'The Fool Character Model.fbx'))
    new = _new_objs(before)
    arm = [o for o in new if o.type == 'ARMATURE'][0]; root = _top(arm)
    for o in new:
        if o.animation_data:
            o.animation_data_clear()
    ren = {'spine': 'Hips', 'spine.001': 'Spine', 'spine.002': 'Spine1', 'spine.003': 'Spine2',
           'spine.004': 'Neck', 'spine.006': 'Head'}
    for b in arm.data.bones:
        if b.name in ren:
            b.name = ren[b.name]
    td = os.path.join(A, 'the_fool', 'textures')
    for img in bpy.data.images:
        n = img.name
        for key, f in (('BaseColor', 'Material_Base.png'), ('Normal', 'Material_Norm.png'),
                       ('Roughness', 'Material_Roug.png'), ('Metallic', 'Material_Meta.png')):
            if 'Fool' in n and key in n:
                img.filepath = os.path.join(td, 'The_Fool_Character_Model_(1)_' + f); img.reload()
        if 'Teeth' in n:
            img.filepath = os.path.join(td, 'Teeth_Base_Color.png'); img.reload()
    meshes = [o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    for o in new:
        if o.type == 'MESH' and o not in meshes:
            pass
    root.name = name
    _fit(root, arm, meshes + [o for o in new if o.type == 'MESH' and o not in meshes], height, at)
    _move_to(new, _coll(name))
    return root, arm, meshes


GRANNY_MAP = {
    'bone_db92cd3d': 'Root', 'bone_feeaf0f3': 'Hips',
    'bone_6a65cc37': 'LeftUpLeg', 'bone_04ae55dc': 'LeftLeg', 'bone_ad5e73e4': 'LeftFoot', 'bone_dfe410e7': 'LeftToeBase',
    'bone_3a39aaba': 'RightUpLeg', 'bone_b4f3afff': 'RightLeg', 'bone_388ebe27': 'RightFoot', 'bone_8c60e1bb': 'RightToeBase',
    'bone_863b532c': 'Spine', 'bone_7d5a66f0': 'Spine1', 'bone_70194029': 'Spine2',
    'bone_809453bc': 'Neck', 'bone_fe1db489': 'Head',
    'bone_14def6ff': 'LeftShoulder', 'bone_7ba38a61': 'LeftArm', 'bone_a4b661d7': 'LeftForeArm',
    'bone_e3e99c0f': 'LeftForeArmTwistX', 'bone_8918c9ca': 'LeftHand',
    'bone_5916426d': 'RightShoulder', 'bone_cbfe7042': 'RightArm', 'bone_f732908b': 'RightForeArm',
    'bone_4228d295': 'RightForeArmTwistX', 'bone_1cc80409': 'RightHand',
    'bone_c1b0b717': 'SkirtBack', 'bone_dff7e712': 'SkirtFront', 'bone_c8328c79': 'Broom',
}
_FING = {'cd3d70b4': 'Thumb', '1e19b164': 'Index', '8a7e9806': 'Middle', 'bfc2f281': 'Ring', '5c617780': 'Pinky',
         'ea93a4d7': 'Thumb', '39b76507': 'Index', '2bbfd69c': 'Middle', '93103ac5': 'Ring', '7bcfa3e3': 'Pinky'}


def load_granny(at=(0, 0), height=1.58, name='Granny'):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(REPO, 'stickshift_short', 'old_woman', 'source', 'Old Woman with Broom.glb'))
    new = _new_objs(before)
    for o in new:
        if o.type == 'MESH' and not o.modifiers:
            bpy.data.objects.remove(o)
    new = _new_objs(before)
    arm = [o for o in new if o.type == 'ARMATURE'][0]; root = _top(arm)
    for o in new:
        if o.animation_data:
            o.animation_data_clear()
    for b in arm.data.bones:
        h = b.name.replace('bone_', '')
        if h in _FING:
            side = 'Left' if b.head_local.x > 0 else 'Right'
            chain = [b] + list(b.children_recursive)
            for i, c in enumerate(chain):
                c.name = f'{side}Hand{_FING[h]}{i + 1}'
    for b in arm.data.bones:
        if b.name in GRANNY_MAP:
            b.name = GRANNY_MAP[b.name]
    meshes = [o for o in new if o.type == 'MESH']
    # remove the broom: every vertex mostly weighted to the Broom bone
    for o in meshes:
        vg = o.vertex_groups.get('Broom')
        if vg:
            import bmesh
            bm = bmesh.new(); bm.from_mesh(o.data)
            dl = bm.verts.layers.deform.active
            kill = [v for v in bm.verts if dl and v[dl].get(vg.index, 0) > 0.5]
            bmesh.ops.delete(bm, geom=kill, context='VERTS')
            bm.to_mesh(o.data); bm.free()
    root.name = name
    _fit(root, arm, meshes, height, at)
    _move_to(_new_objs(before), _coll(name))
    return root, arm, meshes


# --------------------------------------------------------------------------
# The Fool: natural skin, brown hair, brown eyes, hoodie-blue cotton top
def _skin_mat(src_mat, name, tone=(0.80, 0.56, 0.44)):
    m = src_mat.copy(); m.name = name
    tint_material(m, tone, 1.0)
    nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    b.inputs['Subsurface Weight'].default_value = 0.15
    b.inputs['Subsurface Radius'].default_value = (0.5, 0.25, 0.15)
    b.inputs['Subsurface Scale'].default_value = 0.01
    b.inputs['Roughness'].default_value = 0.55
    for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
    b.inputs['Metallic'].default_value = 0.0
    for l in list(b.inputs['Metallic'].links): nt.links.remove(l)
    return m


def humanize_fool(o, arm, skin=(0.80, 0.56, 0.44), hair=(0.12, 0.07, 0.04), top=(0.05, 0.09, 0.22)):
    import bmesh
    me = o.data
    base = o.material_slots[0].material
    img = [n.image for n in base.node_tree.nodes if n.type == 'TEX_IMAGE' and 'Base' in n.image.filepath][0]
    W, H = img.size
    px = np.array(img.pixels[:]).reshape(H, W, 4)[..., :3]
    skin_m = _skin_mat(base, 'FoolSkin', skin)
    hand_m = fabric('FoolHandSkin', skin, rough=0.5, bump=0.03, scale=300)
    hb_ = hand_m.node_tree.nodes['Principled BSDF']; hb_.inputs['Sheen Weight'].default_value = 0
    hb_.inputs['Subsurface Weight'].default_value = 0.15; hb_.inputs['Subsurface Scale'].default_value = 0.01
    me.materials.append(hand_m); ihand = len(me.materials) - 1
    hair_m = fabric('FoolHair', hair, rough=0.6, bump=0.4, scale=400)
    top_m = fabric('FoolHoodie', top, rough=0.9, bump=0.2)
    for m in (skin_m, hair_m, top_m):
        me.materials.append(m)
    iskin, ihair, itop = [me.materials.find(n) for n in (skin_m.name, hair_m.name, top_m.name)]
    gi = {g.index: g.name for g in o.vertex_groups}
    skin_bones = {'Head', 'Neck', 'Jaw', 'hand.L', 'hand.R', 'spine.005', 'Eyeball.L', 'Eyeball.R'}
    uv = me.uv_layers.active.data
    # eye height for hair split
    eye = arm.matrix_world @ arm.data.bones['Eyeball.L'].head_local
    eye_local = o.matrix_world.inverted() @ eye
    head_bone = arm.data.bones['Head']
    for p in me.polygons:
        u = np.mean([uv[l].uv[0] for l in p.loop_indices]); v = np.mean([uv[l].uv[1] for l in p.loop_indices])
        c = px[int(np.clip(v, 0, 0.999) * H), int(np.clip(u, 0, 0.999) * W)]
        mx, mn = c.max(), c.min(); sat = (mx - mn) / (mx + 1e-6)
        # dominant bone
        w = {}
        for vi in p.vertices:
            for g in me.vertices[vi].groups:
                w[gi.get(g.group)] = w.get(gi.get(g.group), 0) + g.weight
        dom = max(w, key=w.get) if w else None
        if p.material_index != 0:
            continue
        if dom in skin_bones and sat < 0.25 and mx > 0.35:
            # hair = top/back of the skull above the eyes
            z = p.center.z
            if dom == 'Head' and (p.center - eye_local).z > 0.045 * (1 / o.matrix_world.to_scale()[2]) and p.normal.z > -0.2:
                p.material_index = ihair
            elif dom in ('hand.L', 'hand.R'):
                hb_ = arm.data.bones[dom]
                hd = (hb_.tail_local - hb_.head_local).normalized()
                cw = arm.matrix_world.inverted() @ (o.matrix_world @ p.center)
                # faces before the wrist belong to the sleeve cuff
                p.material_index = ihand if (cw - hb_.head_local).dot(hd) > 0.012 / arm.matrix_world.to_scale()[0] else itop
            else:
                p.material_index = iskin
        elif c[2] > c[0] * 1.3 and c[2] > 0.15:      # blue denim -> hoodie cotton
            p.material_index = itop
        elif dom not in skin_bones and sat < 0.25 and mx > 0.18 and dom and not dom.startswith(('thigh', 'shin', 'foot', 'toe', 'heel', 'pelvis')):
            p.material_index = itop                      # sherpa collar -> hoodie collar
    for m in bpy.data.materials:
        if m.name.startswith('Eye: Iris'):
            m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.18, 0.10, 0.05, 1)


# --------------------------------------------------------------------------
# finger bones for a rig that has none (The Fool): 3-bone chain per finger,
# found by k-means on the hand's finger vertices, weights split by projection
def add_fingers(o, arm, hand='hand.L', side='Left'):
    me = o.data
    vg = o.vertex_groups.get(hand)
    mwi = np.array(arm.matrix_world.inverted() @ o.matrix_world)   # mesh -> armature space
    hb = arm.data.bones[hand]
    h0 = np.array(hb.head_local); h1 = np.array(hb.tail_local)
    ax = (h1 - h0) / np.linalg.norm(h1 - h0)
    ids, P, Wt = [], [], []
    for v in me.vertices:
        w = 0
        for g in v.groups:
            if g.group == vg.index: w = g.weight
        if w > 0.3:
            co = mwi[:3, :3] @ np.array(v.co) + mwi[:3, 3]
            ids.append(v.index); P.append(co); Wt.append(w)
    P = np.array(P); ids = np.array(ids)
    t = (P - h0) @ ax
    L = t.max()
    # palm plane basis: lateral = direction of largest spread of the knuckle band
    band = P[(t > 0.35 * L) & (t < 0.6 * L)]
    q = band - band.mean(0); q -= np.outer(q @ ax, ax)
    _, _, vt = np.linalg.svd(q, full_matrices=False)
    lat = vt[0]; nrm = np.cross(ax, lat)
    # fingers = connected pieces of the hand mesh beyond a knuckle line
    pos = {int(i): k for k, i in enumerate(ids)}
    adj = {k: [] for k in range(len(ids))}
    for e in me.edges:
        a_, b_ = e.vertices
        if a_ in pos and b_ in pos:
            adj[pos[a_]].append(pos[b_]); adj[pos[b_]].append(pos[a_])
    # split (seam) vertices at the same spot count as connected
    keyd = {}
    for kk in range(len(ids)):
        keyd.setdefault(tuple(np.round(P[kk] * 2000).astype(int)), []).append(kk)
    for grp in keyd.values():
        for x in grp[1:]:
            adj[grp[0]].append(x); adj[x].append(grp[0])
    dbg = []
    best = None
    for tk in np.arange(0.40, 0.80, 0.02):
        sel = set(np.where(t > tk * L)[0].tolist()); comps = []; seen = set()
        for s0 in sel:
            if s0 in seen: continue
            st = [s0]; comp = []; seen.add(s0)
            while st:
                x = st.pop(); comp.append(x)
                for y in adj[x]:
                    if y in sel and y not in seen: seen.add(y); st.append(y)
            if len(comp) >= 6: comps.append(comp)
        dbg.append((round(tk, 2), len(comps), sorted(len(c) for c in comps)))
        if len(comps) == 2 and min(len(c) for c in comps) >= 15:
            best = comps; break
    if best is None:
        raise RuntimeError(f'fingers not separable on {hand}: {dbg}')
    thumb_c, block = sorted(best, key=len)
    # the four fingers sit side by side: 1-D k-means on the lateral coordinate
    block = np.array(block)
    la = (P[block] - h0) @ lat
    cen = np.quantile(la, [0.125, 0.375, 0.625, 0.875])
    for _ in range(50):
        lb = np.argmin(np.abs(la[:, None] - cen[None]), 1)
        cen = np.array([la[lb == i].mean() if np.any(lb == i) else cen[i] for i in range(4)])
    best = [list(thumb_c)] + [block[lb == i].tolist() for i in range(4)]
    k = 5
    lab = np.full(len(ids), -1)
    for ci, comp in enumerate(best): lab[comp] = ci
    fmask = lab >= 0
    F = P[fmask]; Fid = ids[fmask]; lab = lab[fmask]
    info = []
    for i in range(k):
        Q = F[lab == i]; tt = (Q - h0) @ ax
        info.append((i, tt.mean(), (Q.mean(0) - h0) @ lat, len(Q)))
    print('finger clusters', side, round(tk, 2), [(r[0], round(r[1] / L, 2), round(r[2], 3), r[3]) for r in info])
    thumb = min(info, key=lambda r: r[1])[0]
    rest = sorted([r for r in info if r[0] != thumb], key=lambda r: r[2])
    thumb_lat = [r[2] for r in info if r[0] == thumb][0]
    if abs(rest[0][2] - thumb_lat) > abs(rest[-1][2] - thumb_lat):
        rest = rest[::-1]
    # palm normal from the thumb side (left hand: dir x thumb; right hand: thumb x dir)
    tc = F[lab == thumb].mean(0) - h0; tside = tc - (tc @ ax) * ax
    tside /= np.linalg.norm(tside)
    nrm = np.cross(ax, tside) if side == 'Left' else np.cross(tside, ax)
    nrm /= np.linalg.norm(nrm)
    arm[side + '_palm'] = [float(x) for x in nrm]; arm[side + '_fdir'] = [float(x) for x in ax]
    names = {thumb: 'Thumb'}
    for nm, r in zip(('Index', 'Middle', 'Ring', 'Pinky'), rest):
        names[r[0]] = nm
    bpy.context.view_layer.objects.active = arm
    for ob in bpy.context.selected_objects: ob.select_set(False)
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    chains = {}
    for i, nm in names.items():
        Q = F[lab == i]; Qid = Fid[lab == i]
        c = Q.mean(0); u, s, vt = np.linalg.svd(Q - c, full_matrices=False)
        d = vt[0]
        if d @ ax < 0 and nm != 'Thumb': d = -d
        if nm == 'Thumb' and d @ ((c - h0)) < 0: d = -d
        pr = (Q - c) @ d
        root = c + d * pr.min(); tip = c + d * pr.max()
        if nm != 'Thumb':        # chain starts a bit inside the knuckle
            root = root - d * 0.15 * np.linalg.norm(tip - root)
        segs = [0, 0.45, 0.75, 1.0]
        par = eb[hand]; bl = []
        for j in range(3):
            b = eb.new(f'{side}Hand{nm}{j + 1}')
            b.head = root + (tip - root) * segs[j]; b.tail = root + (tip - root) * segs[j + 1]
            b.parent = par; b.use_connect = j > 0
            b.align_roll(nrm.tolist())
            par = b; bl.append(b.name)
        chains[nm] = (bl, root, tip, Qid)
    bpy.ops.object.mode_set(mode='OBJECT')
    # weights
    co_all = {v.index: mwi[:3, :3] @ np.array(v.co) + mwi[:3, 3] for v in me.vertices if v.index in set(ids.tolist())}
    segs = [0, 0.45, 0.75, 1.0]
    for nm, (bl, root, tip, Qid) in chains.items():
        gs = [o.vertex_groups.get(b) or o.vertex_groups.new(name=b) for b in bl]
        d = tip - root; Ln = np.linalg.norm(d); d /= Ln
        for vi in Qid:
            s = np.clip((co_all[vi] - root) @ d / Ln, 0, 1)
            hw = [g.weight for g in me.vertices[vi].groups if g.group == vg.index][0]
            # smooth split between neighbouring segments
            ws = []
            for j in range(3):
                mid = (segs[j] + segs[j + 1]) / 2; half = (segs[j + 1] - segs[j]) / 2 + 0.08
                ws.append(max(0.0, 1 - abs(s - mid) / half))
            ws = np.array(ws); ws = ws / (ws.sum() + 1e-9)
            keep = np.clip(1 - s / 0.18, 0, 1) if nm != 'Thumb' else np.clip(1 - s / 0.12, 0, 1)
            vg.add([int(vi)], hw * keep, 'REPLACE')
            for g, w in zip(gs, ws):
                if w > 0: g.add([int(vi)], hw * (1 - keep) * w, 'REPLACE')
    return chains


def curl(arm, side, amounts, spread=None):
    """amounts: dict finger -> (deg1, deg2, deg3) closing toward the palm.
    Uses each bone's local X axis (roll aligned to the palm normal)."""
    sgn = 1
    for f, degs in amounts.items():
        for j, d in enumerate(degs):
            pb = arm.pose.bones.get(f'{side}Hand{f}{j + 1}')
            if pb is None: continue
            pb.rotation_mode = 'XYZ'
            pb.rotation_euler = (math.radians(d) * sgn, 0, 0)
