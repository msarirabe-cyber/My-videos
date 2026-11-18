"""Main cast - built ONLY from the five models the user uploaded:
  worker    = Mr Man Walking   (blue overalls, cap, safety glasses pushed up)
  ceo       = Man top Model    (dark suit, tie, slicked hair)   - re-rigged from its skin weights
  engineer0-2 = Cool Man       (long coat -> white lab coat, hard hats, 3 hair/colour variations)
  customer  = Dancer girl      (outfit recoloured)
  mascot    = bear from RUNING CHARACTERS
"""
import bpy, os, math
from mathutils import Vector, Matrix, Quaternion
import chars, rig, prep
from prep import recolor, mat, attach, add_cap, add_hardhat, humanoid, build_armature


# ------------------------------------------------------------------ helpers
def mats_of(objs):
    out = {}
    for o in objs:
        if o.type == 'MESH':
            for ms in o.data.materials:
                if ms:
                    out[ms.name] = ms
    return out


def arm_of(objs):
    return next(o for o in objs if o.type == 'ARMATURE')


def recolor_copy(objs, rules):
    """rules: list of (name_prefix, rgb, rough, keep_detail). Copies materials so variations don't share."""
    done = {}
    for o in objs:
        if o.type != 'MESH':
            continue
        for k, ms in enumerate(o.data.materials):
            if not ms:
                continue
            for pre, rgb, rough, kd in rules:
                if pre in ms.name:
                    if ms.name not in done:
                        m2 = ms.copy()
                        recolor(m2, rgb, rough=rough, keep_detail=kd)
                        done[ms.name] = m2
                    o.data.materials[k] = done[ms.name]
                    break


# ------------------------------------------------------------------ WORKER: Mr Man Walking
def worker():
    root, objs = chars.load('mrman')
    recolor_copy(objs, [('Topmat', (0.05, 0.17, 0.45), 0.85, 0.55),       # blue work shirt / overall top
                        ('Bottommat', (0.04, 0.13, 0.36), 0.85, 0.55)])    # blue overall trousers
    c = rig.Char('worker', root, arm_of(objs))
    c.meshes = [o for o in objs if o.type == 'MESH']
    c.top_z = chars.SRC['mrman'][2]
    # eye centres from the glasses lenses, then hide his normal glasses (safety glasses go on the cap)
    gl = next(o for o in c.meshes if any('Eyewear' in m.name for m in o.data.materials if m))
    bpy.context.view_layer.update()
    pts = [gl.matrix_world @ v.co for v in gl.data.vertices]
    for sg, key in ((1, 'eyeL'), (-1, 'eyeR')):
        q = [p for p in pts if sg * p.x > 0.015 and sg * p.x < 0.06]
        cen = sum(q, Vector()) / len(q)
        setattr(c, key, Vector((cen.x, max(p.y for p in q) + 0.012, cen.z)))
    gl.hide_render = True; gl.hide_viewport = True
    remove_nose_cards(c)
    add_cap(c)
    make_wink(c)
    return c


def add_overall_bib(c):
    """Denim bib + straps over the shirt so it reads as overalls."""
    H = c.head
    sp = H['Spine2']; hips = H['Hips']
    m = mat('overall_denim', (0.03, 0.10, 0.30), 0.9)
    # front bib: thin curved plate in front of the chest
    zt, zb = sp.z + 0.08, hips.z + 0.02
    yf = min(H['Spine1'].y, sp.y) - 0.135
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.17, depth=zt - zb, location=(0, yf + 0.17, (zt + zb) / 2))
    bib = bpy.context.active_object; bib.name = 'worker_bib'
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for v in bib.data.vertices:
        v.select = v.co.y > -0.12
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='VERT'); bpy.ops.object.mode_set(mode='OBJECT')
    sol = bib.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.008
    bib.data.materials.append(m)
    for p in bib.data.polygons:
        p.use_smooth = True
    # pocket with SMILEX patch
    bpy.ops.mesh.primitive_plane_add(size=0.09, location=(0, yf - 0.012, sp.z - 0.02), rotation=(math.pi / 2, 0, 0))
    patch = bpy.context.active_object; patch.data.materials.append(mat('teal_patch', (0.0, 0.62, 0.6), 0.5))
    # buttons
    btn = []
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.012, depth=0.01, location=(sx * 0.1, yf - 0.012, zt - 0.02), rotation=(math.pi / 2, 0, 0))
        b = bpy.context.active_object; b.data.materials.append(mat('brass', (0.8, 0.6, 0.2), 0.3, 1.0)); btn.append(b)
    for o in [bib, patch] + btn:
        attach(o, c, 'Spine1')
    c.bib = bib


def remove_nose_cards(c):
    """Small hair-card / teeth islands near the nose show as white blobs (the teeth poke through
    the upper lip and the strand cards are opaque).  Delete just those small islands."""
    import bmesh
    mouth = Vector((0.0, -0.10, 1.59))
    for o in c.meshes:
        if not any(m and m.name.startswith('Bodymat_1') for m in o.data.materials):
            continue
        mw = o.matrix_world
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        uv = bm.loops.layers.uv.active
        seen, kill = set(), []
        for f in bm.faces:
            if f.index in seen:
                continue
            comp, st = [], [f]; seen.add(f.index)
            while st:
                g = st.pop(); comp.append(g)
                for e in g.edges:
                    for h in e.link_faces:
                        if h.index not in seen:
                            seen.add(h.index); st.append(h)
            if len(comp) > 400:
                continue
            cen = sum((mw @ q.calc_center_median() for q in comp), Vector()) / len(comp)
            us = [l[uv].uv for q in comp for l in q.loops]
            mu = sum(u.x for u in us) / len(us); mv = sum(u.y for u in us) / len(us)
            near_mouth = (cen - mouth).length < 0.06
            if near_mouth and (mv < 0.1 or 0.28 < mv < 0.42):
                kill += comp
        print('nose/teeth islands removed:', len(kill))
        bmesh.ops.delete(bm, geom=kill, context='FACES')
        bm.to_mesh(o.data); bm.free()
    # the dark orange eye-lining shell makes the eyes look heavy and squinty -> hide it
    for o in c.meshes:
        if any(m and m.name.startswith('Bodymat_0') for m in o.data.materials):
            o.hide_render = True; o.hide_viewport = True


def make_wink(c):
    """Procedural 'wink' shape key: close the character's LEFT eyelid area onto the eye."""
    body = None
    for o in c.meshes:
        if o.data.materials and any('Bodymat' in (ms.name if ms else '') for ms in o.data.materials) and len(o.data.vertices) > 5000:
            body = o
    if body is None:
        return
    bpy.context.view_layer.update()
    ew = c.eyeL
    el = body.matrix_world.inverted() @ ew
    sc = body.matrix_world.to_scale().x
    r = 0.024 / sc   # eye-socket radius in local units
    if not body.data.shape_keys:
        body.shape_key_add(name='Basis')
    sk = body.shape_key_add(name='wink_L')
    up = body.matrix_world.inverted().to_3x3() @ Vector((0, 0, 1))
    up.normalize()
    fw = body.matrix_world.inverted().to_3x3() @ Vector((0, -1, 0))
    fw.normalize()
    for i, v in enumerate(body.data.vertices):
        d = v.co - el
        h = d.dot(up)
        f = d.dot(fw)
        lat = (d - up * h - fw * f).length
        if f < -0.2 * r or lat > 1.25 * r:
            continue
        if 0.05 * r < h < 1.0 * r:      # upper lid region
            w = (1 - lat / (1.25 * r)) * (1 - abs(h - 0.5 * r) / (0.5 * r))
            w = max(0.0, min(1.0, w * 1.6))
            sk.data[i].co = v.co - up * (h + 0.05 * r) * w + fw * 0.12 * r * w
        elif -0.6 * r < h <= 0.05 * r:   # lower lid squeezes up a little
            w = (1 - lat / (1.25 * r)) * (1 - abs(h + 0.3 * r) / (0.3 * r))
            w = max(0.0, min(1.0, w))
            sk.data[i].co = v.co + up * 0.18 * r * w
    sk.value = 0.0
    c.wink = sk


# ------------------------------------------------------------------ CEO: Man top Model (re-rig)
def joints_from_weights(meshes, sem_of_group):
    """Estimate joint centres from skin weights: joint(P,C) = weighted centroid of verts shared by P and C."""
    acc = {}
    pts_by = {}
    for o in meshes:
        mw = o.matrix_world
        gi = {vg.index: sem_of_group.get(vg.name) for vg in o.vertex_groups}
        for v in o.data.vertices:
            ws = {}
            for g in v.groups:
                s = gi.get(g.group)
                if s:
                    ws[s] = ws.get(s, 0) + g.weight
            if not ws:
                continue
            co = mw @ v.co
            for s, w in ws.items():
                if w > 0.5:
                    pts_by.setdefault(s, []).append(co)
            items = list(ws.items())
            for a in range(len(items)):
                for b in range(a + 1, len(items)):
                    (sa, wa), (sb, wb) = items[a], items[b]
                    w = min(wa, wb)
                    if w < 0.1:
                        continue
                    key = tuple(sorted((sa, sb)))
                    t = acc.setdefault(key, [Vector(), 0.0])
                    t[0] += co * w; t[1] += w
    bnd = {k: v[0] / v[1] for k, v in acc.items() if v[1] > 0}
    return bnd, pts_by


def ceo():
    root, objs = chars.load('topmodel')
    arm_old = arm_of(objs)
    recolor_copy(objs, [('Plaid_Punk_Shirt', (0.07, 0.08, 0.12), 0.55, 0.25),   # dark suit jacket
                        ('Jeans', (0.06, 0.065, 0.09), 0.55, 0.25)])            # suit trousers
    meshes = [o for o in objs if o.type == 'MESH']
    pairs = prep.bake_meshes(meshes)
    # group -> semantic via CC names + parent chain
    parent = {b.name: (b.parent.name if b.parent else None) for b in arm_old.data.bones}

    def sem(n):
        while n is not None:
            k = n
            import re
            k = re.sub(r'_\d+$', '', k)
            if k.startswith('CC_Base_'):
                kk = k[8:]
                if kk in ('JawRoot', 'Teeth02', 'Tongue01', 'Tongue02', 'Tongue03'):
                    return 'Jaw'
                if kk == 'Pelvis':
                    return 'Hips'
                if kk in rig.CC_MAP:
                    return rig.CC_MAP[kk]
            n = parent.get(n)
        return 'Hips'
    news = []
    vgmap = {b.name: sem(b.name) for b in arm_old.data.bones}
    for o, n in pairs:
        prep.remap_groups(o, n, arm_old, vgmap)
        news.append(n)
    for o in objs:
        bpy.data.objects.remove(o)
    bpy.data.objects.remove(root)
    ident = {s: s for s in rig.SEM}
    bnd, pts = joints_from_weights(news, ident)

    def B(a, b):
        return bnd.get(tuple(sorted((a, b))))
    J = {}
    J['Spine'] = B('Hips', 'Spine'); J['Spine1'] = B('Spine', 'Spine1'); J['Spine2'] = B('Spine1', 'Spine2')
    J['Neck'] = B('Spine2', 'Neck'); J['Head'] = B('Neck', 'Head')
    hp = pts['Head']
    J['HeadTop'] = Vector((0, J['Head'].y, max(p.z for p in hp)))
    J['Jaw'] = B('Head', 'Jaw') or J['Head'] + Vector((0, -0.02, 0.02))
    jp = pts.get('Jaw', [J['Head'] + Vector((0, -0.08, -0.04))])
    J['JawEnd'] = min(jp, key=lambda p: p.y)
    for l, S, sg in rig.SIDES:
        J[S + 'Shoulder'] = B('Spine2', S + 'Shoulder')
        J[S + 'Arm'] = B(S + 'Shoulder', S + 'Arm')
        J[S + 'ForeArm'] = B(S + 'Arm', S + 'ForeArm')
        J[S + 'Hand'] = B(S + 'ForeArm', S + 'Hand')
        J[S + 'UpLeg'] = B('Hips', S + 'UpLeg')
        J[S + 'Leg'] = B(S + 'UpLeg', S + 'Leg')
        J[S + 'Foot'] = B(S + 'Leg', S + 'Foot')
        J[S + 'ToeBase'] = B(S + 'Foot', S + 'ToeBase')
        tp = pts.get(S + 'ToeBase', [J[S + 'ToeBase'] + Vector((0, -0.06, 0))])
        te = min(tp, key=lambda p: p.y)
        J[S + 'ToeEnd'] = Vector((te.x, te.y, J[S + 'ToeBase'].z))
        for f in rig.FINGERS:
            J[f'{S}Hand{f}1'] = B(S + 'Hand', f'{S}Hand{f}1')
            J[f'{S}Hand{f}2'] = B(f'{S}Hand{f}1', f'{S}Hand{f}2')
            J[f'{S}Hand{f}3'] = B(f'{S}Hand{f}2', f'{S}Hand{f}3')
            a, b = J[f'{S}Hand{f}2'], J[f'{S}Hand{f}3']
            J[f'{S}Hand{f}4'] = b + (b - a) * 0.85
    J['Hips'] = (J['LeftUpLeg'] + J['RightUpLeg']) / 2 + Vector((0, 0, 0.06))
    missing = [k for k, v in J.items() if v is None]
    if missing:
        print('CEO joints missing', missing)
    joints, par, tails = humanoid(J)
    joints['Jaw'] = J['Jaw']; par['Jaw'] = 'Head'; tails['Jaw'] = J['JawEnd']
    arm = build_armature('ARM_ceo', joints, par, tails)
    root = bpy.data.objects.new('CH_ceo', None); bpy.context.scene.collection.objects.link(root)
    arm.parent = root
    for m in news:
        m.parent = arm
        md = m.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    c = rig.Char('ceo', root, arm)
    c.meshes = news
    c.top_z = J['HeadTop'].z
    add_tie(c)
    return c


def surface_y(c, z0, x0=0.0, dx=0.03, dz=0.02):
    best = None
    for o in c.meshes:
        if o.hide_render:
            continue
        mw = o.matrix_world
        for v in o.data.vertices:
            w = mw @ v.co
            if abs(w.x - x0) < dx and abs(w.z - z0) < dz:
                best = w.y if best is None else min(best, w.y)
    return best


def add_tie(c):
    H = c.head
    n = H['Neck']
    m = mat('tie_red', (0.55, 0.02, 0.03), 0.35)
    ws = mat('shirt_white', (0.92, 0.93, 0.95), 0.6)
    bpy.context.view_layer.update()
    ztop = n.z + 0.015
    pts = []
    for k in range(9):
        z = ztop - k * 0.035
        y = surface_y(c, z) or (n.y - 0.08)
        pts.append((z, y - 0.006))
    me = bpy.data.meshes.new('shirtfront')
    verts = []
    for z, y in pts:
        w = max(0.0, 0.07 - (ztop - z) * 0.25)
        verts += [(-w - 0.004, y + 0.002, z), (w + 0.004, y + 0.002, z)]
    faces = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(pts) - 1)]
    me.from_pydata(verts, [], faces); me.materials.append(ws)
    sf = bpy.data.objects.new('ceo_shirtfront', me); bpy.context.scene.collection.objects.link(sf)
    me2 = bpy.data.meshes.new('tie')
    tv = []
    for k, (z, y) in enumerate(pts):
        w = 0.016 + 0.022 * (k / (len(pts) - 1))
        tv += [(-w, y - 0.004, z), (w, y - 0.004, z)]
    zt, yt = pts[-1]
    tv += [(0.0, yt - 0.004, zt - 0.04)]
    tf = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(pts) - 1)] + [(len(tv) - 3, len(tv) - 2, len(tv) - 1)]
    me2.from_pydata(tv, [], tf); me2.materials.append(m)
    tie = bpy.data.objects.new('ceo_tie', me2); bpy.context.scene.collection.objects.link(tie)
    for o in (sf, tie):
        sol = o.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.004
        attach(o, c, 'Spine2')


# ------------------------------------------------------------------ ENGINEERS: Cool Man x3
ENG = [  # hair, hard hat, trousers, keep glasses
    ((0.03, 0.025, 0.02), (0.95, 0.95, 0.95), (0.06, 0.07, 0.10), True),
    ((0.75, 0.55, 0.22), (1.0, 0.75, 0.05), (0.20, 0.18, 0.15), False),
    ((0.45, 0.12, 0.04), (1.0, 0.38, 0.05), (0.10, 0.14, 0.22), False),
]


def engineer(i):
    root, objs = chars.load('coolman')
    hair, hat, pants, glasses = ENG[i]
    recolor_copy(objs, [('Outfit_Top', (0.93, 0.94, 0.96), 0.7, 0.45),     # white lab coat
                        ('Outfit_Bottom', pants, 0.7, 0.5),
                        ('Hair', hair, 0.6, 0.6)])
    if not glasses:
        for o in objs:
            if o.type == 'MESH' and any('Glasses' in m.name for m in o.data.materials if m):
                o.hide_render = True; o.hide_viewport = True
    c = rig.Char(f'engineer{i}', root, arm_of(objs))
    c.meshes = [o for o in objs if o.type == 'MESH']
    c.top_z = chars.SRC['coolman'][2]
    add_hardhat(c, hat)
    return c


# ------------------------------------------------------------------ CUSTOMER: Dancer girl
def customer(texdir):
    """Dancer girl with her outfit recoloured (pink top -> purple, shorts stay denim)."""
    root, objs = chars.load('dancer')
    from PIL import Image
    import colorsys
    src = None
    for r, ds, fs in os.walk(os.path.join(chars.EXTRA, 'dancer-girl')):
        for f in fs:
            if 'BaseColor' in f:
                src = os.path.join(r, f)
    im = Image.open(src).convert('RGB')
    import numpy as np
    hsv = np.array(im.convert('HSV'))
    hh, ss = hsv[..., 0], hsv[..., 1]
    mask = (ss > 90) & ((hh > 215) | (hh < 4))
    hsv[..., 0][mask] = 185            # pink clothing -> purple
    h, s, v = [Image.fromarray(hsv[..., k]) for k in range(3)]
    out = Image.merge('HSV', (h, s, v)).convert('RGB')
    dst = os.path.join(texdir, 'customer_outfit.png')
    out.save(dst)
    m = bpy.data.materials.new('customer_outfit'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(dst)
    nt.links.new(t.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.6
    d = os.path.dirname(src)
    nf = next((f for f in os.listdir(d) if 'Normal' in f), None)
    if nf:
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(os.path.join(d, nf))
        tn.image.colorspace_settings.name = 'Non-Color'
        nn = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tn.outputs[0], nn.inputs[1]); nt.links.new(nn.outputs[0], b.inputs['Normal'])
    for o in objs:
        if o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(m)
    a = arm_of(objs)
    c = rig.Char('customer', root, a)
    c.meshes = [o for o in objs if o.type == 'MESH']
    return c


class Bear:
    """Mascot with its own simple skeleton (root/spine/head, arm+elbow, leg x2)."""
    def __init__(self):
        c = prep.prep_bear()
        self.root, self.arm, self.offset = c.root, c.arm, c.offset
        self.name = 'bear'
        self.bones = {}
        for b in self.arm.data.bones:
            k = __import__('re').sub(r'_\d+$', '', b.name)
            if k in ('root', 'spine_01', 'head', 'L_arm', 'L_elbow', 'R_arm', 'R_elbow', 'L_leg_01', 'L_leg_02', 'R_leg_01', 'R_leg_02'):
                self.bones[k] = b.name
        for pb in self.arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
        self.Aq = c.Aq

    def pose(self, armL=1.2, armR=1.2, elbowL=0.2, elbowR=0.2, head=(0, 0, 0), spine=(0, 0, 0), frame=None):
        D = {'root': Quaternion(), 'spine_01': rig.eul(spine)}
        D['head'] = D['spine_01'] @ rig.eul(head)
        D['L_arm'] = D['spine_01'] @ rig.rot((0, 1, 0), armL)
        D['L_elbow'] = D['L_arm'] @ rig.rot((0, 0, 1), -elbowL)
        D['R_arm'] = D['spine_01'] @ rig.rot((0, 1, 0), -armR)
        D['R_elbow'] = D['R_arm'] @ rig.rot((0, 0, 1), elbowR)
        par = {'spine_01': 'root', 'head': 'spine_01', 'L_arm': 'spine_01', 'L_elbow': 'L_arm', 'R_arm': 'spine_01', 'R_elbow': 'R_arm'}
        Aq, Aqi = self.Aq, self.Aq.inverted()
        for k, Dk in D.items():
            if k not in self.bones:
                continue
            bn = self.bones[k]
            b = self.arm.data.bones[bn]
            # nearest mapped ancestor
            p = b.parent; Dp = Quaternion()
            inv = {v: kk for kk, v in self.bones.items()}
            while p is not None and p.name not in inv:
                p = p.parent
            if p is not None:
                Dp = D.get(inv[p.name], Quaternion())
            Rr = b.matrix_local.to_quaternion()
            q = Rr.inverted() @ (Aqi @ (Dp.inverted() @ Dk) @ Aq) @ Rr
            pb = self.arm.pose.bones[bn]
            pb.rotation_quaternion = q
            if frame is not None:
                pb.keyframe_insert('rotation_quaternion', frame=frame)


def mascot():
    return Bear()
