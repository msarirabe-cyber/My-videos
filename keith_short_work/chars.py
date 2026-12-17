"""Shared character / prop / posing code for the soldier Short (Blender 5.x, bpy).
All posing is done with world-space bone directions (see Poser).
"""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler

ASSETS = os.environ.get('SOLDIER_ASSETS', '')
MARINE_BLEND = os.environ.get('MARINE_BLEND', '')
WORK = os.environ.get('SOLDIER_WORK', '')

FINGERS = ('index', 'middle', 'ring', 'pinky')


def ss(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def nz(v): return Vector(v).normalized()


def Rx(a): return Matrix.Rotation(a, 3, 'X')
def Ry(a): return Matrix.Rotation(a, 3, 'Y')
def Rz(a): return Matrix.Rotation(a, 3, 'Z')


def collect(objs, name):
    col = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(col)
    for o in objs:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    return col


# ------------------------------------------------------------------ posing
class Poser:
    """Pose an armature from world-space bone directions.
    pose = dict(dirs={bone: world dir}, rots={bone: 3x3 rest-axes rotation rel. to parent},
                local={bone: (x, y, z) euler in bone space}, loc=Vector world offset of the root bone)"""

    def __init__(self, arm, root):
        self.arm = arm; self.root = root
        bones = arm.data.bones
        depth = lambda b: 0 if b.parent is None else 1 + depth(b.parent)
        self.order = sorted([b.name for b in bones], key=lambda n: depth(bones[n]))
        self.B = {b.name: b.matrix_local.to_3x3() for b in bones}
        self.d0 = {b.name: (b.tail_local - b.head_local).normalized() for b in bones}
        self.len = {b.name: b.length for b in bones}
        self.head = {b.name: b.head_local.copy() for b in bones}
        mw = arm.matrix_world
        self.Rarm = mw.to_3x3().normalized(); self.S = mw.to_scale()[0]
        for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'

    def world_len(self, b): return self.len[b] * self.S

    def rest_world(self, b): return self.arm.matrix_world @ self.head[b]

    def apply(self, pose, frame=None):
        yaw = pose.get('yaw', 0.0); Ry_ = Rz(yaw)
        def _dir(k, v):
            if isinstance(v, tuple) and len(v) == 2 and v[0] == 'rest':          # flat foot: rest direction (+ pitch delta, toe-down positive)
                r = Ry_ @ (self.Rarm @ self.d0[k]); h = Vector((r.x, r.y, 0)); hl = h.length or 1e-6
                e = math.atan2(r.z, hl) - v[1]
                return h / hl * math.cos(e) + Vector((0, 0, math.sin(e)))
            return Ry_ @ Vector(v)
        dirs = {k: self.Rarm.inverted() @ _dir(k, v) for k, v in pose.get('dirs', {}).items() if k in self.d0}
        dirs.update({k: self.Rarm.inverted() @ Vector(v) for k, v in pose.get('wdirs', {}).items()})
        rots = dict(pose.get('rots', {})); local = pose.get('local', {})
        if yaw: rots[self.root] = Ry_ @ rots.get(self.root, Matrix.Identity(3))
        ups = {k: Ry_ @ Vector(v) for k, v in pose.get('up', {}).items()}
        ups.update({k: Vector(v) for k, v in pose.get('wup', {}).items()})
        Rw = {}
        bones = self.arm.data.bones
        for n in self.order:
            b = bones[n]; B = self.B[n]
            Rp = Rw[b.parent.name] if b.parent else Matrix.Identity(3)
            if n in dirs:
                W = (Rp @ self.d0[n]).rotation_difference(dirs[n].normalized()).to_matrix() @ Rp
                if n in local: W = W @ (B @ Euler(local[n]).to_matrix() @ B.inverted())
            elif n in local:
                W = Rp @ (B @ Euler(local[n]).to_matrix() @ B.inverted())
            else:
                R = rots.get(n, Matrix.Identity(3))
                W = Rp @ (self.Rarm.inverted() @ R @ self.Rarm)
            if n in ups:
                d = (W @ self.d0[n]).normalized()
                zc = W @ (B @ Vector((0, 0, 1)))
                zt = self.Rarm.inverted() @ ups[n]
                zc = (zc - d * zc.dot(d)).normalized(); zt = (zt - d * zt.dot(d)).normalized()
                ang = math.atan2(d.dot(zc.cross(zt)), zc.dot(zt))
                W = Matrix.Rotation(ang, 3, d) @ W
            Rw[n] = W
            q = (B.inverted() @ (Rp.inverted() @ W) @ B).to_quaternion()
            pb = self.arm.pose.bones[n]; pb.rotation_quaternion = q
            if frame is not None: pb.keyframe_insert('rotation_quaternion', frame=frame)
        pr = self.arm.pose.bones[self.root]
        loc = self.Rarm.inverted() @ Vector(pose.get('loc', (0, 0, 0))) / self.S
        pr.location = self.B[self.root].inverted() @ loc
        if frame is not None: pr.keyframe_insert('location', frame=frame)
        self.Rw = Rw

    def bone_world_head(self, b):
        bpy.context.view_layer.update()
        return self.arm.matrix_world @ self.arm.pose.bones[b].head


def two_bone(S, W, l1, l2, pole):
    d = W - S; dist = min(d.length, l1 + l2 - 1e-4); dn = d.normalized()
    a = math.acos(max(-1, min(1, (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist))))
    pn = (pole - dn * pole.dot(dn)).normalized()
    elbow = S + (dn * math.cos(a) + pn * math.sin(a)) * l1
    return (elbow - S).normalized(), (S + dn * dist - elbow).normalized()


def reach(P, pose, side, wrist_target, pole, hand_dir, names=None, max_bend=50.0):
    """Solve shoulder->wrist with IK given the rest of `pose` (applies pose once to find the shoulder)."""
    names = names or (f'upper_arm.{side}', f'forearm.{side}', f'hand.{side}')
    clav = f'clavicle.{side}'
    if clav in P.d0 and names[0] == f'upper_arm.{side}':     # let the collarbone take ~25% of the reach
        pose.setdefault('wdirs', {}).pop(clav, None)
        P.apply(pose)
        C = P.bone_world_head(clav); Sh = P.bone_world_head(names[0])
        rest = (Sh - C).normalized(); want = (Vector(wrist_target) - Sh).normalized()
        pose['wdirs'][clav] = (rest * 0.78 + want * 0.22).normalized()
    P.apply(pose)
    S = P.bone_world_head(names[0])
    ua, fa = two_bone(S, Vector(wrist_target), P.world_len(names[0]), P.world_len(names[1]), Vector(pole))
    hd = nz(hand_dir); ang = fa.angle(hd)                       # human wrist: never bend the hand more than max_bend from the forearm
    if ang > math.radians(max_bend):
        ax = fa.cross(hd)
        hand_dir = (Matrix.Rotation(math.radians(max_bend), 3, ax) @ fa) if ax.length > 1e-6 else fa
    wd = pose.setdefault('wdirs', {})
    wd[names[0]] = ua; wd[names[1]] = fa; wd[names[2]] = nz(hand_dir)
    for n in names: pose['dirs'].pop(n, None)
    return pose


def finger_curl(side, curl, thumb, spread=0.0, names=None):
    """local eulers for finger bones (marine-style names); curl in radians per joint."""
    out = {}
    for fi, f in enumerate(FINGERS):
        for j in (1, 2, 3):
            out[f'{f}{j}.{side}'] = (-curl * (1.0 if j > 1 else 0.85), 0, (fi - 1.5) * spread * (j == 1))
    sgn = 1 if side == 'L' else -1
    for j in (1, 2, 3):
        out[f'thumb{j}.{side}'] = (0, 0, sgn * thumb * (1 if j == 1 else 0.6))
    return out


def gait(phi, w_wk, w_sp, w_st, legs_len, sides=(('L', 1), ('R', -1))):
    """Walk / sprint / stand blend. Returns dirs, rots, drop. Works for marine-layout rigs."""
    dirs, rots = {}, {}
    amp = math.radians(24) * w_wk + math.radians(40) * w_sp
    lean = math.radians(4) * w_wk + math.radians(15) * w_sp
    hs = []
    for sd, sx in sides:
        ph = phi if sx == 1 else phi + math.pi
        th = amp * math.sin(ph)
        if th < 0: th *= 0.6 if w_sp > 0.5 else 0.85
        swing = max(0.0, math.cos(ph - 0.35))
        knee = (math.radians(6) + math.radians(52) * swing ** 1.6) * w_wk + (math.radians(10) + math.radians(110) * swing ** 1.5) * w_sp
        dirs[f'thigh.{sd}'] = nz((sx * 0.05, -math.sin(th), -math.cos(th)))
        dirs[f'shin.{sd}'] = nz((sx * 0.025, -math.sin(th - knee), -math.cos(th - knee)))
        fa = 0.25 * swing * (w_wk + w_sp) - 0.25 * max(0, -math.sin(ph)) * w_sp - 0.12 * max(0.0, math.sin(ph)) * (w_wk + w_sp)
        dorsi = max(0.0, knee - th)                # shin leaning forward over the foot = ankle flexed toes-up
        if dorsi - fa > math.radians(22): fa = dorsi - math.radians(22)      # heel-off: never more than ~22 deg toes-up
        dirs[f'foot.{sd}'] = ('rest', fa)          # flat sole on the ground; toe drops in swing, heel-strike lifts the toe slightly
        hs.append(legs_len[0] * math.cos(th) + legs_len[1] * math.cos(th - knee))
        ka = 0.75 * w_wk + 1.15 * w_sp
        a = -ka * th
        el = math.radians(14) * w_wk + math.radians(88) * w_sp + math.radians(8) * w_st
        dirs[f'upper_arm.{sd}'] = nz((sx * (0.12 + 0.1 * w_sp), -math.sin(a), -math.cos(a)))
        dirs[f'forearm.{sd}'] = nz((sx * 0.03 - sx * 0.25 * w_sp, -math.sin(a + el), -math.cos(a + el)))
        dirs[f'hand.{sd}'] = dirs[f'forearm.{sd}']
    drop = max(hs) - sum(legs_len)
    twist = math.radians(5) * math.sin(phi) * (w_wk + 0.6 * w_sp)
    rots['hips'] = Rz(-twist * 0.6); rots['spine'] = Rx(lean * 0.5); rots['chest'] = Rx(lean * 0.5) @ Rz(twist)
    rots['neck'] = Rx(-lean * 0.45); rots['head'] = Rx(-lean * 0.35)
    return dirs, rots, drop


def stand_pose(extra_drop=0.0):
    dirs = {}
    for sd, sx in (('L', 1), ('R', -1)):
        dirs[f'thigh.{sd}'] = nz((sx * 0.04, 0, -1)); dirs[f'shin.{sd}'] = nz((sx * 0.02, 0.0, -1))
        dirs[f'foot.{sd}'] = ('rest', 0.0)
        dirs[f'upper_arm.{sd}'] = nz((sx * 0.13, 0.02, -1)); dirs[f'forearm.{sd}'] = nz((sx * 0.06, -0.12, -1))
        dirs[f'hand.{sd}'] = nz((sx * 0.02, -0.08, -1))
    return dict(dirs=dirs, rots={}, local={}, loc=Vector((0, 0, extra_drop)))


# ------------------------------------------------------------------ marine
def load_marine(variant='young', name='A'):
    with bpy.data.libraries.load(MARINE_BLEND, link=False) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    for o in objs: o.select_set(False) if o.name in bpy.context.view_layer.objects else None
    col = bpy.data.collections.new(f'Marine_{name}'); bpy.context.scene.collection.children.link(col)
    for o in objs: col.objects.link(o)
    arm = [o for o in objs if o.type == 'ARMATURE'][0]; arm.name = f'Rig_{name}'
    meshes = [o for o in objs if o.type == 'MESH']
    for o in meshes:                                         # private material copies per instance
        for i, m in enumerate(o.data.materials):
            if m: o.data.materials[i] = m.copy()
    fix_jacket_weights(meshes)
    transfer_weights_from_body(meshes, ('Trousers',))
    for o in meshes:                                   # volume-preserving skinning: no collapsed shoulders on big arm rotations
        for md in o.modifiers:
            if md.type == 'ARMATURE': md.use_deform_preserve_volume = True
    if variant == 'old': age_marine(meshes)
    return arm, meshes, col


def fix_jacket_weights(meshes):
    """Sleeveless jacket: it should follow the torso only. Move all arm/hand influence to the chest/clavicles."""
    keep = {'hips', 'spine', 'chest', 'neck', 'clavicle.L', 'clavicle.R'}
    for o in meshes:
        if not o.name.startswith('Jacket'): continue
        names = {g.index: g.name for g in o.vertex_groups}
        for v in o.data.vertices:
            ws = {names[g.group]: g.weight for g in v.groups}
            moved = sum(w for n, w in ws.items() if n not in keep)
            if moved <= 0: continue
            for n in ws:
                if n not in keep: o.vertex_groups[n].remove([v.index])
            side = 'L' if v.co.x > 0 else 'R'
            for n, share in (('chest', 0.75), (f'clavicle.{side}', 0.25)):
                g = o.vertex_groups[n]; g.add([v.index], ws.get(n, 0.0) + moved * share, 'REPLACE')


def transfer_weights_from_body(meshes, prefixes):
    """Clothes follow the skin: copy weights from the 6 nearest body vertices (inverse-distance averaged)."""
    from mathutils import kdtree
    body = [o for o in meshes if o.name.startswith('Vietnam_T_pose')][0]
    kd = kdtree.KDTree(len(body.data.vertices))
    for v in body.data.vertices: kd.insert(v.co, v.index)
    kd.balance()
    bw = [{body.vertex_groups[g.group].name: g.weight for g in v.groups if g.weight > 0} for v in body.data.vertices]
    for o in meshes:
        if not o.name.startswith(prefixes): continue
        for vg in list(o.vertex_groups): vg.remove([v.index for v in o.data.vertices])
        for v in o.data.vertices:
            acc = {}; tot = 0.0
            for co, i, d in kd.find_n(v.co, 6):
                w = 1.0 / (d + 1e-3) ** 2; tot += w
                for n, x in bw[i].items(): acc[n] = acc.get(n, 0.0) + x * w
            for n, x in acc.items():
                x /= tot
                if x < 0.01: continue
                g = o.vertex_groups.get(n) or o.vertex_groups.new(name=n); g.add([v.index], x, 'REPLACE')


def _insert_color_fx(m, fn):
    nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
    if not bs: return
    link = bs.inputs['Base Color'].links
    src = link[0].from_socket if link else None
    out = fn(nt, src, bs)
    if out is not None: nt.links.new(out, bs.inputs['Base Color'])


def age_marine(meshes):
    body = [o for o in meshes if o.name.startswith('Vietnam_T_pose')][0]
    eyes = [o for o in meshes if o.name.startswith('Eyes')][0]
    E = np.array([v.co[:] for v in eyes.data.vertices]) @ np.array(eyes.matrix_world)[:3, :3].T + np.array(eyes.matrix_world)[:3, 3]
    ec = E.mean(0)
    V = np.array([v.co[:] for v in body.data.vertices]) @ np.array(body.matrix_world)[:3, :3].T + np.array(body.matrix_world)[:3, 3]
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    jaw = np.clip((ec[2] - 0.05 - z) / 0.015, 0, 1) * np.clip((z - (ec[2] - 0.125)) / 0.015, 0, 1)
    jaw *= np.clip((ec[1] + 0.04 - y) / 0.03, 0, 1) * np.clip((0.075 - np.abs(x)) / 0.015, 0, 1)
    scalp = np.clip((z - (ec[2] + 0.01)) / 0.02, 0, 1) * (np.abs(x) > 0.055) * (z < ec[2] + 0.09)     # grey temples under the helmet rim
    a = body.data.color_attributes.new('agemask', 'FLOAT_COLOR', 'POINT')
    for i in range(len(V)): a.data[i].color = (float(jaw[i]), float(scalp[i]), 0, 1)

    def skin_fx(nt, src, bs):
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.85; hs.inputs['Value'].default_value = 0.72
        if src: nt.links.new(src, hs.inputs['Color'])
        tan = nt.nodes.new('ShaderNodeMix'); tan.data_type = 'RGBA'; tan.blend_type = 'MULTIPLY'; tan.inputs[0].default_value = 0.35
        nt.links.new(hs.outputs[0], tan.inputs[6]); tan.inputs[7].default_value = (0.85, 0.62, 0.45, 1)
        vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'agemask'
        sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(vc.outputs[0], sep.inputs[0])
        tc = nt.nodes.new('ShaderNodeTexCoord')
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1200; n.inputs['Detail'].default_value = 0
        nt.links.new(tc.outputs['Generated'], n.inputs['Vector'])
        dots = nt.nodes.new('ShaderNodeMath'); dots.operation = 'GREATER_THAN'; dots.inputs[1].default_value = 0.5
        nt.links.new(n.outputs['Fac'], dots.inputs[0])
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; nt.links.new(dots.outputs[0], mm.inputs[0]); nt.links.new(sep.outputs[0], mm.inputs[1])
        st = nt.nodes.new('ShaderNodeMix'); st.data_type = 'RGBA'; nt.links.new(mm.outputs[0], st.inputs[0])
        nt.links.new(tan.outputs[2], st.inputs[6]); st.inputs[7].default_value = (0.16, 0.155, 0.15, 1)
        sh = nt.nodes.new('ShaderNodeMix'); sh.data_type = 'RGBA'
        m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 0.25; nt.links.new(sep.outputs[0], m2.inputs[0])
        nt.links.new(m2.outputs[0], sh.inputs[0]); nt.links.new(st.outputs[2], sh.inputs[6]); sh.inputs[7].default_value = (0.25, 0.2, 0.17, 1)
        gr = nt.nodes.new('ShaderNodeMix'); gr.data_type = 'RGBA'; nt.links.new(sep.outputs[1], gr.inputs[0])
        nt.links.new(sh.outputs[2], gr.inputs[6]); gr.inputs[7].default_value = (0.55, 0.54, 0.52, 1)
        return gr.outputs[2]

    def cloth_fx(nt, src, bs, holes):
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.45; hs.inputs['Value'].default_value = 0.62
        if src: nt.links.new(src, hs.inputs['Color'])
        uv = nt.nodes.new('ShaderNodeUVMap')
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 14; n.inputs['Detail'].default_value = 8
        nt.links.new(uv.outputs[0], n.inputs['Vector'])
        dirt = nt.nodes.new('ShaderNodeMix'); dirt.data_type = 'RGBA'; dirt.blend_type = 'MULTIPLY'
        nt.links.new(n.outputs['Fac'], dirt.inputs[0]); nt.links.new(hs.outputs[0], dirt.inputs[6]); dirt.inputs[7].default_value = (0.35, 0.3, 0.22, 1)
        fade = nt.nodes.new('ShaderNodeMix'); fade.data_type = 'RGBA'; fade.inputs[0].default_value = 0.18
        nt.links.new(dirt.outputs[2], fade.inputs[6]); fade.inputs[7].default_value = (0.55, 0.52, 0.42, 1)
        bs.inputs['Roughness'].default_value = 0.95
        if holes:                                            # ragged tears: alpha cut-outs on noise ridges
            n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 9; n2.inputs['Detail'].default_value = 12
            n2.inputs['Roughness'].default_value = 0.7; nt.links.new(uv.outputs[0], n2.inputs['Vector'])
            th = nt.nodes.new('ShaderNodeMath'); th.operation = 'LESS_THAN'; th.inputs[1].default_value = 0.30
            nt.links.new(n2.outputs['Fac'], th.inputs[0])
            inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
            nt.links.new(th.outputs[0], inv.inputs[1]); nt.links.new(inv.outputs[0], bs.inputs['Alpha'])
            edge = nt.nodes.new('ShaderNodeMath'); edge.operation = 'LESS_THAN'; edge.inputs[1].default_value = 0.34
            nt.links.new(n2.outputs['Fac'], edge.inputs[0])
            fr = nt.nodes.new('ShaderNodeMix'); fr.data_type = 'RGBA'; nt.links.new(edge.outputs[0], fr.inputs[0])
            nt.links.new(fade.outputs[2], fr.inputs[6]); fr.inputs[7].default_value = (0.12, 0.1, 0.07, 1)
            return fr.outputs[2]
        return fade.outputs[2]

    for o in meshes:
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            if o is body: _insert_color_fx(m, skin_fx)
            elif o.name.startswith(('Jacket', 'Trousers')): _insert_color_fx(m, lambda nt, s, b: cloth_fx(nt, s, b, True))
            elif o.name.startswith(('Helmet', 'Pouches', 'Boot')): _insert_color_fx(m, lambda nt, s, b: cloth_fx(nt, s, b, False))
            elif o.name.startswith(('Bullets', 'Metal')):
                bs = m.node_tree.nodes.get('Principled BSDF')
                if bs: bs.inputs['Base Color'].default_value = (0.2, 0.15, 0.08, 1); bs.inputs['Roughness'].default_value = 0.7


# ------------------------------------------------------------------ props
def mat(name, color, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m


def _box(bm, c, s):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']: v.co = Vector((v.co.x * s[0] + c[0], v.co.y * s[1] + c[1], v.co.z * s[2] + c[2]))
    return r['verts']


def _cyl(bm, a, b, r, seg=12):
    a, b = Vector(a), Vector(b); d = b - a
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=d.length)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    for v in res['verts']: v.co = q @ v.co + (a + b) / 2
    return res['verts']


def build_rifle(name='Rifle'):
    """WW2-style semi-auto rifle. Local frame: grip (right hand) at origin, muzzle toward +Y, top +Z. ~1.1 m."""
    wood = mat('RifleWood', (0.09, 0.035, 0.012), 0.45); steel = mat('RifleSteel', (0.05, 0.05, 0.055), 0.4, 1.0)
    sling = mat('RifleSling', (0.16, 0.14, 0.08), 0.9)
    parts = []
    def piece(fn, m):
        bm = bmesh.new(); fn(bm); me = bpy.data.meshes.new(name + 'P'); bm.to_mesh(me); bm.free()
        me.materials.append(m); o = bpy.data.objects.new(name + 'P', me); bpy.context.scene.collection.objects.link(o); parts.append(o)
    piece(lambda bm: (_box(bm, (0, -0.24, -0.03), (0.042, 0.30, 0.09)), _box(bm, (0, -0.06, -0.03), (0.036, 0.1, 0.06)),
                      _box(bm, (0, 0.2, 0.0), (0.04, 0.36, 0.045)), _box(bm, (0, 0.24, 0.035), (0.034, 0.30, 0.02))), wood)
    piece(lambda bm: (_box(bm, (0, 0.03, 0.03), (0.034, 0.16, 0.04)), _cyl(bm, (0, 0.1, 0.035), (0, 0.72, 0.035), 0.0085),
                      _box(bm, (0, 0.71, 0.05), (0.008, 0.012, 0.02)), _box(bm, (0, 0.0, -0.035), (0.012, 0.05, 0.03))), steel)
    piece(lambda bm: _box(bm, (0.026, 0.0, -0.06), (0.004, 0.62, 0.02)), sling)
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join(); r = bpy.context.object; r.name = name
    for f in r.data.polygons: f.use_smooth = False
    bpy.ops.object.select_all(action='DESELECT')
    return r


def place_on(obj, origin, fwd, up):
    f = nz(fwd); u = nz(up); r = f.cross(u).normalized(); u = r.cross(f)
    M = Matrix((r, f, u)).transposed().to_4x4(); M.translation = Vector(origin)
    obj.matrix_world = M


def rifle_grip_pose(P, pose, grip, fwd, up, rifle=None, left=True, frame=None, curl=1.15):
    """Hold the rifle: right hand on the grip, left hand under the handguard; fingers wrapped."""
    f = nz(fwd); u = nz(up); r = f.cross(u).normalized()
    if rifle is not None:
        place_on(rifle, grip, f, u)
        if frame is not None:
            rifle.keyframe_insert('location', frame=frame); rifle.rotation_mode = 'QUATERNION'
            rifle.rotation_quaternion = rifle.matrix_world.to_quaternion(); rifle.keyframe_insert('rotation_quaternion', frame=frame)
    gripP = Vector(grip)
    hand_dir_R = nz(-u * 0.75 + f * 0.45 + r * 0.1)
    wR = gripP - hand_dir_R * 0.075 + r * 0.02 + u * 0.01
    reach(P, pose, 'R', wR, pole=Vector((-1, 0.4, -0.8)), hand_dir=hand_dir_R)
    if left:
        hg = gripP + f * 0.40
        hand_dir_L = nz(-r * 0.55 + f * 0.6 - u * 0.25)
        wL = hg - hand_dir_L * 0.07 - u * 0.03 - r * 0.02
        reach(P, pose, 'L', wL, pole=Vector((1, 0.0, -1)), hand_dir=hand_dir_L)
        pose['local'].update(finger_curl('L', curl, 0.6))
    pose['local'].update(finger_curl('R', curl, 0.7))
    return pose


# ------------------------------------------------------------------ simple auto-rig for the USD characters
def autorig(meshes, name, fingers=False):
    """T-pose humanoid facing -Y: fit marine-layout bones from mesh proportions and bind with automatic weights."""
    for o in meshes:                                   # bake the displayed (skinned) rest shape, then drop the old skeleton
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        for md in list(o.modifiers):
            if md.type == 'ARMATURE':
                try: bpy.ops.object.modifier_apply(modifier=md.name)
                except Exception as e: print('apply fail', o.name, e); o.modifiers.remove(md)
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        for vg in list(o.vertex_groups): o.vertex_groups.remove(vg)
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    V = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in meshes])
    z0, z1 = V[:, 2].min(), V[:, 2].max(); H = z1 - z0
    cx = (V[:, 0].min() + V[:, 0].max()) / 2
    span = V[:, 0].max() - cx
    armv = V[(np.abs(V[:, 0] - cx) > 0.3 * span) & (np.abs(V[:, 0] - cx) < 0.6 * span)]
    az = np.median(armv[:, 2]); ay = np.median(armv[:, 1])
    tors = V[(np.abs(V[:, 2] - (az - 0.08 * H)) < 0.01 * H)]
    tw = np.percentile(np.abs(tors[:, 0] - cx), 97)
    shx = min(tw * 0.82, 0.085 * H)
    tip = span; La = tip - shx; el = shx + 0.416 * La; wr = shx + 0.775 * La
    def yc(zf):
        s = V[np.abs(V[:, 2] - (z0 + zf * H)) < 0.01 * H]; s = s[np.abs(s[:, 0] - cx) < 0.12 * H]
        return float(np.median(s[:, 1])) if len(s) else 0.0
    def legx(zf, sx):
        s = V[np.abs(V[:, 2] - (z0 + zf * H)) < 0.01 * H]; s = s[(s[:, 0] - cx) * sx > 0.01]
        return float(np.median(np.abs(s[:, 0] - cx))) if len(s) else 0.08 * H
    def armz(xr, sx):
        s = V[(np.abs(V[:, 0] - (cx + sx * xr)) < 0.008 * H) & (np.abs(V[:, 2] - az) < 0.06 * H)]
        return (float((s[:, 2].min() + s[:, 2].max()) / 2), float((s[:, 1].min() + s[:, 1].max()) / 2)) if len(s) else (az, ay)
    P = lambda x, y, zf: Vector((cx + x, y, z0 + zf * H))
    J = {'hips': P(0, yc(0.53), 0.53), 'spine': P(0, yc(0.62), 0.62), 'chest': P(0, yc(0.72), 0.72),
         'neck': P(0, yc(0.85), (az - z0) / H + 0.035), 'head': P(0, yc(0.9), (az - z0) / H + 0.075), 'head_end': P(0, yc(0.95), 1.0)}
    for sd, sx in (('L', 1), ('R', -1)):
        zs, ys = armz(shx, sx); ze, ye = armz(el, sx); zw, yw = armz(wr, sx); zt, yt = armz(tip - 0.01 * H, sx)
        J[f'clav.{sd}'] = Vector((cx + sx * 0.02 * H, ys, zs + 0.02 * H)); J[f'shoulder.{sd}'] = Vector((cx + sx * shx, ys, zs))
        J[f'elbow.{sd}'] = Vector((cx + sx * el, ye, ze)); J[f'wrist.{sd}'] = Vector((cx + sx * wr, yw, zw))
        J[f'hand_end.{sd}'] = Vector((cx + sx * tip, yt, zt))
        lx = legx(0.3, sx)
        J[f'hip.{sd}'] = Vector((cx + sx * lx * 0.85, yc(0.5), z0 + 0.5 * H)); J[f'knee.{sd}'] = Vector((cx + sx * legx(0.28, sx), yc(0.28), z0 + 0.28 * H))
        J[f'ankle.{sd}'] = Vector((cx + sx * legx(0.06, sx), yc(0.05) + 0.02 * H, z0 + 0.045 * H))
        J[f'toe.{sd}'] = Vector((cx + sx * legx(0.06, sx), yc(0.05) - 0.07 * H, z0 + 0.01 * H))
    ad = bpy.data.armatures.new(name); arm = bpy.data.objects.new(name, ad); bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT'); eb = ad.edit_bones
    def bone(n, h, t, par=None, con=False, up=(0, -1, 0)):
        b = eb.new(n); b.head = J[h]; b.tail = J[t]
        if par: b.parent = eb[par]; b.use_connect = con
        b.align_roll(Vector(up))
    bone('hips', 'hips', 'spine'); bone('spine', 'spine', 'chest', 'hips', True); bone('chest', 'chest', 'neck', 'spine', True)
    bone('neck', 'neck', 'head', 'chest', True); bone('head', 'head', 'head_end', 'neck', True)
    for sd in ('L', 'R'):
        bone(f'clavicle.{sd}', f'clav.{sd}', f'shoulder.{sd}', 'chest', False, (0, 0, 1))
        bone(f'upper_arm.{sd}', f'shoulder.{sd}', f'elbow.{sd}', f'clavicle.{sd}', True, (0, 0, 1))
        bone(f'forearm.{sd}', f'elbow.{sd}', f'wrist.{sd}', f'upper_arm.{sd}', True, (0, 0, 1))
        bone(f'hand.{sd}', f'wrist.{sd}', f'hand_end.{sd}', f'forearm.{sd}', True, (0, 0, 1))
        bone(f'thigh.{sd}', f'hip.{sd}', f'knee.{sd}', 'hips'); bone(f'shin.{sd}', f'knee.{sd}', f'ankle.{sd}', f'thigh.{sd}', True)
        bone(f'foot.{sd}', f'ankle.{sd}', f'toe.{sd}', f'shin.{sd}', True, (0, 0, 1))
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in meshes:
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        try: bpy.ops.object.parent_set(type='ARMATURE_AUTO')
        except Exception as e: print('autoweight fail', o.name, e)
        # vertices left without weights (bone-heat failure) -> smooth inverse-distance weights over the 2 nearest bones
        miss = [v for v in o.data.vertices if not any(g.weight > 0 for g in v.groups)]
        if miss:
            if not any(m.type == 'ARMATURE' for m in o.modifiers):
                o.parent = arm; md = o.modifiers.new('Armature', 'ARMATURE'); md.object = arm
            segs = [(b.name, np.array(b.head_local[:]), np.array(b.tail_local[:])) for b in ad.bones]
            Pm = np.array([v.co[:] for v in miss])
            D = []
            for _, a_, c_ in segs:
                ab = c_ - a_; t = np.clip(((Pm - a_) @ ab) / (ab @ ab), 0, 1); D.append(np.linalg.norm(Pm - (a_ + t[:, None] * ab), axis=1))
            D = np.stack(D, 1) + 1e-4
            order = np.argsort(D, 1)[:, :2]
            for k, v in enumerate(miss):
                i1, i2 = order[k]; w1, w2 = D[k, i1] ** -4, D[k, i2] ** -4
                for i, w in ((i1, w1 / (w1 + w2)), (i2, w2 / (w1 + w2))):
                    if w < 0.02: continue
                    nm = segs[i][0]; g = o.vertex_groups.get(nm) or o.vertex_groups.new(name=nm); g.add([v.index], float(w), 'REPLACE')
        print('AUTORIG', name, o.name, 'unweighted fixed', len(miss))
    return arm, H


def import_usd_char(path, height, name):
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    if max(p.y for p in pts) - min(p.y for p in pts) > 1.5 * (max(p.z for p in pts) - min(p.z for p in pts)):
        for o in new:                      # this bpy build leaves the model lying along +Y: stand it up (Y -> Z)
            if o.parent is None: o.matrix_world = Matrix.Rotation(math.pi / 2, 4, 'X') @ o.matrix_world
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    zmin = min(p.z for p in pts); zmax = max(p.z for p in pts); s = height / (zmax - zmin)
    for o in new:
        if o.parent is None:
            o.matrix_world = Matrix.Scale(s, 4) @ Matrix.Translation((0, 0, -zmin)) @ o.matrix_world
    bpy.context.view_layer.update()
    arm, H = autorig(meshes, name)
    for o in new:
        if o.type in ('ARMATURE', 'EMPTY') and o != arm and o.name in bpy.data.objects:
            if o.type == 'ARMATURE': bpy.data.objects.remove(o)
    return arm, meshes


# ------------------------------------------------------------------ Dave (old commander)
DAVE_MAP = {'hips': 'Hips', 'spine': 'Spine', 'chest': 'Spine2', 'neck': 'Neck', 'head': 'Head'}
for _sd, _mx in (('L', 'Left'), ('R', 'Right')):
    DAVE_MAP.update({f'clavicle.{_sd}': f'{_mx}Shoulder', f'upper_arm.{_sd}': f'{_mx}Arm', f'forearm.{_sd}': f'{_mx}ForeArm',
                     f'hand.{_sd}': f'{_mx}Hand', f'thigh.{_sd}': f'{_mx}UpLeg', f'shin.{_sd}': f'{_mx}Leg', f'foot.{_sd}': f'{_mx}Foot'})
    for _f, _m in (('index', 'Index'), ('middle', 'Middle'), ('ring', 'Ring'), ('pinky', 'Pinky'), ('thumb', 'Thumb')):
        for _j in (1, 2, 3): DAVE_MAP[f'{_f}{_j}.{_sd}'] = f'{_mx}Hand{_m}{_j}'


def remap(pose, mp):
    out = dict(pose)
    for k in ('dirs', 'rots', 'local'):
        out[k] = {mp.get(b, b): v for b, v in pose.get(k, {}).items()}
    return out


def load_dave(outfit='cardigan'):
    fbx = [os.path.join(ASSETS, 'dave', 'source', f) for f in os.listdir(os.path.join(ASSETS, 'dave', 'source')) if f.endswith('.fbx')][0]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]; arm.name = f'Rig_Dave_{outfit}'
    body = [o for o in new if o.type == 'MESH'][0]
    tex = bpy.data.images.load(os.path.join(WORK, f'dave_{outfit}.jpg'))
    m = body.data.materials[0].copy(); body.data.materials[0] = m
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE': n.image = tex
    bs = m.node_tree.nodes.get('Principled BSDF')
    if bs: bs.inputs['Roughness'].default_value = 0.75; bs.inputs['Specular IOR Level'].default_value = 0.35
    # glasses on the Head bone
    bpy.context.view_layer.update()
    def eye_center(gname):
        gi = body.vertex_groups[gname].index
        pts = [body.matrix_world @ v.co for v in body.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
        return sum(pts, Vector()) / len(pts), max(p.y for p in pts) - min(p.y for p in pts), min(p.y for p in pts)
    eL, _, fyL = eye_center('LeftEye'); eR, _, fyR = eye_center('RightEye')
    eL = Vector((eL.x, min(fyL, fyR) + 0.012, eL.z)); eR = Vector((eR.x, min(fyL, fyR) + 0.012, eR.z))
    print('EYES', eL, eR)
    g = build_glasses(eL, eR)
    attach_to_bone(g, arm, 'Head', Matrix.Identity(4))
    bpy.context.view_layer.update()
    return arm, [body, g]


def build_glasses(eL, eR):
    eL, eR = Vector(eL), Vector(eR); c = (eL + eR) / 2; w = (eL - eR).length
    bm = bmesh.new()
    front = c + Vector((0, -0.028, 0.0))
    for e in (eL, eR):
        ctr = Vector((e.x, front.y, e.z))
        res = bmesh.ops.create_circle(bm, segments=24, radius=0.026)
        verts = res['verts']
        for v in verts: v.co = Vector((v.co.x * 1.12 + ctr.x, ctr.y, v.co.y * 0.82 + ctr.z - 0.003))
    me = bpy.data.meshes.new('GlassesRims'); bm.to_mesh(me); bm.free()
    rims = bpy.data.objects.new('GlassesRims', me); bpy.context.scene.collection.objects.link(rims)
    rims.data.materials.append(mat('GlassFrame', (0.04, 0.03, 0.025), 0.35, 0.3))
    # convert rim loops to tubes
    sk = rims.modifiers.new('wire', 'SKIN')
    for v in rims.data.skin_vertices[0].data: v.radius = (0.0018, 0.0018)
    bm = bmesh.new()
    _cyl(bm, Vector((eR.x + 0.026, front.y, eR.z + 0.004)), Vector((eL.x - 0.026, front.y, eL.z + 0.004)), 0.0017, 8)
    for e, sx in ((eL, 1), (eR, -1)):
        a = Vector((e.x + sx * 0.027, front.y, e.z + 0.006)); b = Vector((e.x + sx * 0.04, front.y + 0.10, e.z + 0.012))
        _cyl(bm, a, b, 0.0015, 8)
    me2 = bpy.data.meshes.new('GlassesArms'); bm.to_mesh(me2); bm.free()
    arms = bpy.data.objects.new('GlassesArms', me2); bpy.context.scene.collection.objects.link(arms)
    arms.data.materials.append(rims.data.materials[0])
    # lenses
    bm = bmesh.new()
    for e in (eL, eR):
        res = bmesh.ops.create_circle(bm, segments=24, radius=0.025, cap_ends=True)
        for v in res['verts']: v.co = Vector((v.co.x * 1.12 + e.x, front.y + 0.001, v.co.y * 0.82 + e.z - 0.003))
    me3 = bpy.data.meshes.new('Lenses'); bm.to_mesh(me3); bm.free()
    lens = bpy.data.objects.new('Lenses', me3); bpy.context.scene.collection.objects.link(lens)
    lm = bpy.data.materials.new('Lens'); lm.use_nodes = True; lb = lm.node_tree.nodes['Principled BSDF']
    lb.inputs['Transmission Weight'].default_value = 1.0; lb.inputs['Roughness'].default_value = 0.02; lb.inputs['IOR'].default_value = 1.5
    lens.data.materials.append(lm)
    bpy.ops.object.select_all(action='DESELECT')
    for o in (rims, arms, lens): o.select_set(True)
    bpy.context.view_layer.objects.active = rims
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.join(); g = bpy.context.object; g.name = 'Glasses'
    bpy.ops.object.select_all(action='DESELECT')
    return g


# ------------------------------------------------------------------ backpack (traveler)
def build_backpack(name='Backpack'):
    """Big hiking pack. Local frame: origin at the wearer's upper back surface, +Y = backward, +Z = up."""
    canvas = mat('PackCanvas', (0.17, 0.2, 0.12), 0.9); dark = mat('PackStrap', (0.05, 0.05, 0.045), 0.8)
    roll = mat('PackRoll', (0.16, 0.13, 0.07), 0.95)
    objs = []
    def add(fn, m, bev=0.0, sub=0):
        bm = bmesh.new(); fn(bm); me = bpy.data.meshes.new(name + 'P'); bm.to_mesh(me); bm.free(); me.materials.append(m)
        o = bpy.data.objects.new(name + 'P', me); bpy.context.scene.collection.objects.link(o)
        if bev: b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 3
        if sub: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = sub
        objs.append(o)
    add(lambda bm: _box(bm, (0, 0.13, -0.18), (0.36, 0.24, 0.6)), canvas, 0.05, 1)
    add(lambda bm: _box(bm, (0, 0.15, 0.13), (0.34, 0.24, 0.09)), canvas, 0.03, 1)
    add(lambda bm: (_box(bm, (0.2, 0.13, -0.25), (0.07, 0.17, 0.26)), _box(bm, (-0.2, 0.13, -0.25), (0.07, 0.17, 0.26)),
                    _box(bm, (0, 0.27, -0.28), (0.24, 0.06, 0.24))), canvas, 0.02, 1)
    add(lambda bm: _cyl(bm, (-0.22, 0.12, 0.24), (0.22, 0.12, 0.24), 0.075, 20), roll)
    add(lambda bm: (_box(bm, (0.09, -0.01, -0.12), (0.05, 0.02, 0.5)), _box(bm, (-0.09, -0.01, -0.12), (0.05, 0.02, 0.5)),
                    _box(bm, (0, -0.0, -0.46), (0.36, 0.03, 0.05))), dark, 0.005)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    for o in objs:
        bpy.context.view_layer.objects.active = o
        for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.object.join(); p = bpy.context.object; p.name = name
    bpy.ops.object.select_all(action='DESELECT')
    return p


def attach_to_bone(obj, arm, bone, world_matrix):
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = bone
    obj.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    obj.matrix_world = world_matrix
    bpy.context.view_layer.update()


def auto_fingers(arm, meshes):
    """Add 3-bone fingers + thumb to an autorig hand (T-pose, palms down, hands along +-X): fingers found by
    clustering the fingertip vertices along Y; hand weights split between palm and fingers by distance."""
    bpy.context.view_layer.update()
    allV = []
    for o in meshes:
        if o.type == 'MESH':
            V = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]); allV.append(V)
    V = np.concatenate(allV)
    bones = {}
    for sd, sx in (('L', 1), ('R', -1)):
        wr = arm.matrix_world @ arm.data.bones[f'hand.{sd}'].head_local
        H = V[(V[:, 0] * sx > abs(wr.x) - 0.005) & (np.abs(V[:, 2] - wr.z) < 0.12) & (np.abs(V[:, 1] - wr.y) < 0.12)]
        if len(H) < 50: print('auto_fingers: no hand verts', sd); continue
        tip = (H[:, 0] * sx).max(); L = tip - abs(wr.x)
        knx = abs(wr.x) + 0.47 * L
        F = H[(H[:, 0] * sx > abs(wr.x) + 0.62 * L)]                       # finger part (beyond the knuckles)
        ys = np.sort(F[:, 1]); lo, hi = np.percentile(ys, 3), np.percentile(ys, 97)
        cent = np.linspace(lo, hi, 4)
        for _ in range(12):                                               # 1-D k-means for 4 fingers
            lab = np.argmin(np.abs(F[:, 1][:, None] - cent[None]), 1)
            cent = np.array([F[lab == i, 1].mean() if (lab == i).any() else cent[i] for i in range(4)])
        order = np.argsort(cent)                                          # -Y (front) = index side for palms-down T-pose
        names = ['index', 'middle', 'ring', 'pinky']
        chains = {}
        for rank, ci in enumerate(order):
            P = F[lab == ci]
            ztip = np.median(P[:, 2]); ytip = cent[ci]
            xt = (P[:, 0] * sx).max()
            chains[names[rank]] = (Vector((sx * knx, ytip, ztip + 0.004)), Vector((sx * xt, ytip, ztip)))
        # thumb: front-most (-Y) verts near the base of the hand
        T = H[(H[:, 0] * sx < abs(wr.x) + 0.6 * L)]
        ty = np.percentile(T[:, 1], 4)
        Tf = T[T[:, 1] < ty + 0.02]
        tbase = Vector((sx * (abs(wr.x) + 0.12 * L), wr.y - 0.015, wr.z - 0.01))
        ttip = Vector((sx * (Tf[:, 0] * sx).max(), float(np.median(Tf[:, 1])), float(np.median(Tf[:, 2]))))
        chains['thumb'] = (tbase, ttip)
        bones[sd] = chains
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT'); eb = arm.data.edit_bones
    inv = arm.matrix_world.inverted()
    segs = {}
    for sd, chains in bones.items():
        segs[sd] = []
        for fn, (a, b) in chains.items():
            prev = f'hand.{sd}'
            segs[sd].append((f'hand.{sd}', (arm.matrix_world @ eb[f'hand.{sd}'].head), a))
            split = (0.0, 0.45, 0.75, 1.0) if fn != 'thumb' else (0.0, 0.4, 0.72, 1.0)
            for i in range(3):
                h, t = a.lerp(b, split[i]), a.lerp(b, split[i + 1])
                nm = f'{fn}{i + 1}.{sd}'; bn = eb.new(nm); bn.head = inv @ h; bn.tail = inv @ t
                bn.parent = eb[prev]; bn.use_connect = i > 0; bn.align_roll(inv.to_3x3() @ Vector((0, 0, 1)))
                segs[sd].append((nm, h, t)); prev = nm
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in meshes:
        if o.type != 'MESH': continue
        M = np.array(o.matrix_world)
        for sd in segs:
            hg = o.vertex_groups.get(f'hand.{sd}')
            if hg is None: continue
            idx, hw = [], []
            for v in o.data.vertices:
                for g in v.groups:
                    if g.group == hg.index and g.weight > 0: idx.append(v.index); hw.append(g.weight)
            if not idx: continue
            idx = np.array(idx); hw = np.array(hw)
            Pv = np.array([o.data.vertices[i].co[:] for i in idx]) @ M[:3, :3].T + M[:3, 3]
            names = [s_[0] for s_ in segs[sd]]
            D = []
            for _, a, b in segs[sd]:
                a = np.array(a[:]); b = np.array(b[:]); ab = b - a
                t = np.clip(((Pv - a) @ ab) / max(1e-9, ab @ ab), 0, 1); D.append(np.linalg.norm(Pv - (a + t[:, None] * ab), axis=1))
            D = np.stack(D, 1) + 1e-4; W = D ** -8; W /= W.sum(1, keepdims=True)
            for n in sorted(set(names)):
                g = o.vertex_groups.get(n) or o.vertex_groups.new(name=n)
                wn = W[:, [i for i, m in enumerate(names) if m == n]].sum(1) * hw
                for i, w in zip(idx, wn):
                    if w > 1e-4: g.add([int(i)], float(w), 'REPLACE')
                    elif n == f'hand.{sd}': g.remove([int(i)])
    print('auto_fingers', {sd: list(ch) for sd, ch in bones.items()})
