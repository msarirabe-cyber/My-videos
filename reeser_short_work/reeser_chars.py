"""Mary Reeser Short: the landlady (Catherine RPM avatar recoloured to a 1951 day dress + skinned skirt)."""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix
from chars import Poser, DAVE_MAP, remap, stand_pose, mat
from keith_chars import _new_objs, leg_meshes, lowest_z

RA = os.environ.get('REESER_ASSETS', '')      # .../reeser_short
RW = os.environ.get('REESER_WORK', '')        # generated textures

DRESS = np.array([0.36, 0.47, 0.62])          # soft cornflower blue cotton
DOT = np.array([0.93, 0.92, 0.86])            # small cream polka dots
SHOE = np.array([0.16, 0.09, 0.05])           # brown leather pumps
STOCK = (0.62, 0.42, 0.33)                    # nylon stockings over skin


def _boxes(xx, yy, boxes):
    m = np.zeros_like(xx, bool)
    for x0, x1, y0, y1 in boxes: m |= (xx > x0) & (xx < x1) & (yy > y0) & (yy < y1)
    return m


TOP = [(0.0, 0.27, 0.69, 1.0), (0.25, 0.44, 0.43, 0.74)]
JEANS = [(0.0, 0.235, 0.24, 0.71), (0.42, 0.56, 0.27, 0.74), (0.54, 0.665, 0.56, 0.98)]
SHOES = [(0.24, 0.44, 0.22, 0.39), (0.54, 0.73, 0.33, 0.56), (0.2, 0.25, 0.46, 0.7)]
BEANIE = [(0.23, 0.42, 0.09, 0.25), (0.64, 0.84, 0.61, 0.76)]


def landlady_atlas(src, dst, shoe_mask=None):
    from PIL import Image, ImageFilter
    a = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
    H, W, _ = a.shape; mx = a.max(2); mn = a.min(2); sat = np.where(mx > 0, (mx - mn) / (mx + 1e-6), 0); val = mx
    lum = (0.3 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2])
    yy, xx = np.mgrid[0:H, 0:W] / H
    out = a.copy()
    # shading of the cloth without its print: heavy blur of luminance, normalised
    sh = np.asarray(Image.fromarray((lum * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))) / 255.0
    cloth = (_boxes(xx, yy, TOP) | _boxes(xx, yy, JEANS)) & (val > 0.05) & (sat < 0.3)
    shade = np.clip(0.55 + 0.6 * sh, 0.5, 1.15)[..., None]
    gx, gy = (xx * 2048 / 26.0) % 1.0, (yy * 2048 / 26.0) % 1.0
    dots = (((gx - 0.5) ** 2 + (gy - 0.5) ** 2) < 0.09)[..., None]
    fabric = np.where(dots, DOT, DRESS) * shade
    out[cloth] = fabric[cloth]
    shoes = (np.asarray(shoe_mask.resize((W, H))) > 128) if shoe_mask is not None else (_boxes(xx, yy, SHOES) & (val > 0.03))
    beanie = _boxes(xx, yy, BEANIE) & (a[..., 2] > a[..., 0] * 1.15)       # (the blue pieces are the T-shirt sleeves)
    hair = (sat > 0.2) & (val < 0.45) & (a[..., 0] >= a[..., 1]) & (val > 0.05) & ~cloth & ~_boxes(xx, yy, [(0.53, 0.8, 0.12, 0.38)])
    hc = np.array([0.33, 0.27, 0.22])              # greying brown, set hair
    out[hair] = (np.clip(lum * 1.6, 0, 1)[..., None] * hc / 0.35)[hair].clip(0, 1)
    out[beanie] = fabric[beanie]                                             # short dress sleeves
    out[shoes] = (np.clip(0.25 + 0.35 * lum, 0, 1)[..., None] * SHOE / 0.3)[shoes].clip(0, 1)
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst, quality=94)
    return Image.fromarray((_boxes(xx, yy, JEANS) & (val > 0.05)).astype(np.uint8) * 255)


def _skirt(arm, body, P, name='Skirt'):
    """flared calf-length skirt built around the rest-pose hips/legs, skinned to Hips + both UpLegs"""
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    hips = mw @ arm.data.bones['Hips'].head_local
    kneeL = mw @ arm.data.bones['LeftLeg'].head_local; kneeR = mw @ arm.data.bones['RightLeg'].head_local
    footL = mw @ arm.data.bones['LeftFoot'].head_local
    keep = {g.index for g in body.vertex_groups if g.name in ('Hips', 'Spine', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg')}
    co = np.array([body.matrix_world @ v.co for v in body.data.vertices
                   if sum(g.weight for g in v.groups if g.group in keep) > 0.5])             # torso + legs only (not the hanging arms)
    top = hips.z + 0.07; knee = 0.5 * (kneeL.z + kneeR.z); hem = knee - 0.33 * (knee - footL.z)
    cx, cy = hips.x, hips.y
    rings, seg = 16, 40
    bm = bmesh.new(); verts = []; meta = []
    for i in range(rings + 1):
        u = i / rings; z = top + (hem - top) * u
        band = co[np.abs(co[:, 2] - z) < 0.03]
        if len(band) < 10 or z < knee + 0.05:
            band = co[np.abs(co[:, 2] - max(z, knee + 0.05)) < 0.03]
        mg = 0.006 + 0.028 * min(1.0, u / 0.22)                       # hug the waist at the top, ease out below
        ex = np.abs(band[:, 0] - cx).max() + mg; ey = np.abs(band[:, 1] - cy).max() + mg * 1.25
        if i:
            ex = max(ex, prev[0]); ey = max(ey, prev[1])             # never narrower below
        fl = -0.012 * (1 - min(1.0, u / 0.25)) + 0.075 * max(0.0, (u - 0.15) / 0.85) ** 1.2               # gentle A-line flare
        prev = (ex, ey)
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            v = bm.verts.new((cx + (ex + fl) * math.cos(a), cy + (ey + fl) * math.sin(a), z)); ring.append(v); meta.append((u, math.cos(a)))
        verts.append(ring)
    for i in range(rings):
        for k in range(seg):
            bm.faces.new((verts[i][k], verts[i][(k + 1) % seg], verts[i + 1][(k + 1) % seg], verts[i + 1][k]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    sk = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(sk)
    m = bpy.data.materials.new('DressSkirt'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 45; vor.inputs['Randomness'].default_value = 0.0
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.3
    nt.links.new(vor.outputs['Distance'], lt.inputs[0])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; nt.links.new(lt.outputs[0], mix.inputs[0])
    mix.inputs[6].default_value = (*(DRESS * 0.62), 1); mix.inputs[7].default_value = (*(DOT * 0.7), 1)
    nt.links.new(mix.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
    me.materials.append(m)
    sol = sk.modifiers.new('Thick', 'SOLIDIFY'); sol.thickness = 0.006; sol.offset = 1.0
    # skin: hips at the waist, sides follow their own thigh, front/back blend both thighs
    vgH = sk.vertex_groups.new(name='Hips'); vgL = sk.vertex_groups.new(name='LeftUpLeg'); vgR = sk.vertex_groups.new(name='RightUpLeg')
    sideL = 1 if (mw @ arm.data.bones['LeftUpLeg'].head_local).x > cx else -1
    for v, (u, c) in zip(me.vertices, meta):
        leg = min(1.0, max(0.0, (u - 0.1) / 0.55)) * 0.95
        s = 0.5 + 0.5 * c * sideL                                    # 1 = left side, 0 = right side
        vgH.add([v.index], 1.0 - leg, 'REPLACE'); vgL.add([v.index], leg * s, 'REPLACE'); vgR.add([v.index], leg * (1 - s), 'REPLACE')
    am = sk.modifiers.new('Arm', 'ARMATURE'); am.object = arm
    sk.modifiers.move(1, 0)                                          # armature before solidify
    sk.parent = arm; sk.matrix_parent_inverse = arm.matrix_world.inverted()
    return sk, (top, hem, knee)


def _stockings(body, arm, jeans_img, knee_z):
    """corner colour attribute = 1 on the trouser-leg UVs below the knee -> shader shows stockings there"""
    me = body.data; uv = me.uv_layers.active.data
    J = np.asarray(jeans_img) > 128; Hh, Ww = J.shape
    attr = me.color_attributes.new('stock', 'FLOAT_COLOR', 'CORNER')
    zs = np.array([(body.matrix_world @ v.co).z for v in me.vertices])
    for li, lp in enumerate(me.loops):
        u, v = uv[li].uv; px = min(Ww - 1, max(0, int(u * Ww))); py = min(Hh - 1, max(0, int((1 - v) * Hh)))
        s = 1.0 if (J[py, px] and zs[lp.vertex_index] < knee_z + 0.02) else 0.0
        attr.data[li].color = (s, s, s, 1)
    m = me.materials[0]; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    src = b.inputs['Base Color'].links[0].from_socket
    ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'stock'
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(ca.outputs['Color'], mix.inputs[0]); nt.links.new(src, mix.inputs[6]); mix.inputs[7].default_value = (*STOCK, 1)
    nt.links.new(mix.outputs[2], b.inputs['Base Color'])


def _uv_mask(body, groups, size=1024, wmin=0.5):
    """rasterise the UV triangles of faces skinned to the given bones"""
    from PIL import Image, ImageDraw
    me = body.data; uv = me.uv_layers.active.data; idx = {g.index for g in body.vertex_groups if g.name in groups}
    vw = [sum(g.weight for g in v.groups if g.group in idx) for v in me.vertices]
    im = Image.new('L', (size, size), 0); d = ImageDraw.Draw(im)
    for f in me.polygons:
        if min(vw[i] for i in f.vertices) < wmin: continue
        d.polygon([(uv[l].uv[0] * size, (1 - uv[l].uv[1]) * size) for l in f.loop_indices], fill=255)
    return im


def load_landlady():
    srcdir = os.path.join(RA, 'a', 'catherine-fun')
    fbx = [os.path.join(srcdir, 'source', f) for f in os.listdir(os.path.join(srcdir, 'source')) if f.endswith('.fbx')][0]
    tex_out = os.path.join(RW, 'landlady_atlas.jpg'); jpath = os.path.join(RW, 'landlady_jeansmask.png')
    from PIL import Image
    objs = _new_objs(lambda: bpy.ops.import_scene.fbx(filepath=fbx))
    arm = [o for o in objs if o.type == 'ARMATURE'][0]; arm.name = 'Rig_Landlady'
    body = [o for o in objs if o.type == 'MESH'][0]; body.name = 'Landlady'
    if not (os.path.exists(tex_out) and os.path.exists(jpath)):
        landlady_atlas(os.path.join(srcdir, 'textures', 'Wolf3D_Avatar_DIFFUSE.jpeg'), tex_out, _uv_mask(body, ('LeftFoot', 'LeftToeBase', 'RightFoot', 'RightToeBase'))).save(jpath)
    jeans = Image.open(jpath)
    m = body.data.materials[0].copy(); body.data.materials[0] = m
    img = bpy.data.images.load(tex_out)
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE': n.image = img
    b = m.node_tree.nodes.get('Principled BSDF')
    if b: b.inputs['Roughness'].default_value = 0.8
    P = Poser(arm, 'Hips')
    bpy.context.view_layer.update()
    knee = 0.5 * ((arm.matrix_world @ arm.data.bones['LeftLeg'].head_local).z + (arm.matrix_world @ arm.data.bones['RightLeg'].head_local).z)
    _stockings(body, arm, jeans, knee)
    sk, dims = _skirt(arm, body, P)
    return arm, [body], P, sk, dims


class Landlady:
    """Person-compatible wrapper (keith_crowd.walk works with it)"""
    def __init__(self, name='Landlady'):
        self.name = name
        self.arm, self.meshes, self.P, self.skirt, self.skirt_dims = load_landlady()
        self.map = DAVE_MAP; self.heads = self.meshes; self.hat = None; self.light = None; self.light_side = None
        self.P.apply(remap(stand_pose(), self.map)); bpy.context.view_layer.update()
        m = self.map
        self.legs = (self.P.world_len(m['thigh.L']), self.P.world_len(m['shin.L']))
        self.armlen = self.P.world_len(m['upper_arm.L']) + self.P.world_len(m['forearm.L'])
        self.feet = self.meshes
        self.ankle_h = (self.arm.matrix_world @ self.arm.pose.bones[m['foot.L']].head).z - lowest_z(self.feet)
        self.grip_curl = 1.3

    def hips_xy(self):
        return (self.arm.matrix_world @ self.arm.data.bones[self.map['hips']].head_local) * Vector((1, 1, 0))


def arms_out(pose, amount=0.34):
    """canonical-pose tweak: hold the hanging arms a little away from the full skirt"""
    for sd, sx in (('L', 1), ('R', -1)):
        for b in (f'upper_arm.{sd}', f'forearm.{sd}'):
            if b in pose['dirs']:
                pose['dirs'][b] = (Vector(pose['dirs'][b]) + Vector((sx * amount, 0, 0))).normalized()


def skirt_pokes(L, rings=16, seg=40, margin=0.004):
    """count body vertices (legs, hands) that are outside the skirt within its height range (current frame)"""
    dg = bpy.context.evaluated_depsgraph_get()
    sk = L.skirt.evaluated_get(dg); sm = sk.to_mesh(); M = sk.matrix_world
    R = np.array([M @ sm.vertices[i].co for i in range((rings + 1) * seg)]).reshape(rings + 1, seg, 3)
    sk.to_mesh_clear()
    body0 = L.meshes[0]
    if not hasattr(L, '_legv'):
        lg = {g.index for g in body0.vertex_groups if g.name in ('Hips', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg')}
        ag = {g.index for g in body0.vertex_groups if 'Arm' in g.name or 'Hand' in g.name}
        L._legv = np.array([sum(g.weight for g in v.groups if g.group in lg) > 0.5 for v in body0.data.vertices])
        L._armv = np.array([sum(g.weight for g in v.groups if g.group in ag) > 0.5 for v in body0.data.vertices])
    body = body0.evaluated_get(dg); bm = body.to_mesh(); MB = body.matrix_world
    P = np.array([MB @ v.co for v in bm.vertices]); body.to_mesh_clear()
    zr = R[:, :, 2].mean(1)                     # ring heights (descending)
    band = (P[:, 2] < zr[0] - 0.03) & (P[:, 2] > zr[-1] + 0.01)
    bad = 0; worst = 0.0; arm_in = 0
    for p, is_leg, is_arm in zip(P[band], L._legv[band], L._armv[band]):
        i = int(np.clip(np.searchsorted(-zr, -p[2]), 1, rings))
        w_ = (zr[i - 1] - p[2]) / max(1e-6, zr[i - 1] - zr[i])               # interpolate between the rings above and below
        ring = R[i - 1] * (1 - w_) + R[i] * w_
        c = ring[:, :2].mean(0); d = p[:2] - c; ang = math.atan2(d[1], d[0])
        rv = ring[:, :2] - c; ra = np.arctan2(rv[:, 1], rv[:, 0]); k = np.argmin(np.abs((ra - ang + np.pi) % (2 * np.pi) - np.pi))
        out = np.linalg.norm(d) - np.linalg.norm(rv[k])
        if is_leg and out + margin > 0: bad += 1; worst = max(worst, out + margin)      # leg through the skirt
        if is_arm and out < -0.01 and p[2] < zr[0] - 0.09: arm_in += 1; L._armpts = getattr(L, '_armpts', []) + [(p.copy(), out)]; worst_arm = min(getattr(L, '_wa', 0.0), out); L._wa = worst_arm      # hand/arm inside the skirt
    return bad, round(float(worst), 3), arm_in


def bake_skirt_cache(L, first, last, path, rings=16, seg=40, margin=0.02):
    """per frame: take the armature-deformed skirt and push each ring out wherever a leg would poke through
    (radial, smoothed round the ring and between rings); baked to a PC2 point cache that replaces the armature deform"""
    import struct
    sk = L.skirt; sol = sk.modifiers.get('Thick'); sol.show_viewport = False; sol.show_render = False
    body = L.meshes[0]
    if not hasattr(L, '_legv'): skirt_pokes(L)
    legidx = np.where(L._legv)[0]; armidx = np.where(L._armv)[0]
    n = (rings + 1) * seg; frames = []
    for g in range(first, last + 1):
        bpy.context.scene.frame_set(g); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        se = sk.evaluated_get(dg); sm = se.to_mesh(); M = sk.matrix_world
        R = np.array([M @ sm.vertices[i].co for i in range(n)]).reshape(rings + 1, seg, 3); se.to_mesh_clear()
        be = body.evaluated_get(dg); bm = be.to_mesh(); MB = body.matrix_world; bm2 = bm
        P = np.array([MB @ bm.vertices[int(i)].co for i in legidx])
        A_ = np.array([MB @ bm2.vertices[int(i)].co for i in armidx]) if len(armidx) else np.zeros((0, 3))
        out = R.copy(); delta = np.zeros((rings + 1, seg)); squeeze = np.zeros((rings + 1, seg)); legreq = np.zeros((rings + 1, seg))
        for i in range(1, rings + 1):
            z = R[i, :, 2].mean(); c = R[i, :, :2].mean(0)
            band = P[np.abs(P[:, 2] - z) < 0.035]
            if not len(band): continue
            d = band[:, :2] - c; ang = np.arctan2(d[:, 1], d[:, 0]); rad = np.linalg.norm(d, axis=1)
            rv = R[i, :, :2] - c; ra = np.arctan2(rv[:, 1], rv[:, 0]); rr = np.linalg.norm(rv, axis=1)
            for k in range(seg):
                w = np.abs((ang - ra[k] + np.pi) % (2 * np.pi) - np.pi) < math.radians(18)
                if w.any(): legreq[i, k] = rad[w].max() + margin; delta[i, k] = max(0.0, legreq[i, k] - rr[k])
            ab = A_[np.abs(A_[:, 2] - z) < 0.045] if len(A_) else A_
            if len(ab) and i > 2:
                d2 = ab[:, :2] - c; ang2 = np.arctan2(d2[:, 1], d2[:, 0]); rad2 = np.linalg.norm(d2, axis=1)
                for k in range(seg):
                    w = np.abs((ang2 - ra[k] + np.pi) % (2 * np.pi) - np.pi) < math.radians(15)
                    if w.any(): squeeze[i, k] = max(0.0, rr[k] - (rad2[w].min() - 0.02))
        for _ in range(2):                                            # smooth round the ring and between rings
            delta = np.maximum(delta, 0.5 * delta + 0.25 * (np.roll(delta, 1, 1) + np.roll(delta, -1, 1)))
            dv = delta.copy(); dv[1:-1] = np.maximum(delta[1:-1], 0.5 * delta[1:-1] + 0.25 * (delta[:-2] + delta[2:])); delta = dv
        be.to_mesh_clear()
        for _ in range(2):
            squeeze = np.maximum(squeeze, 0.5 * squeeze + 0.25 * (np.roll(squeeze, 1, 1) + np.roll(squeeze, -1, 1)))
        for i in range(rings + 1):
            c = R[i, :, :2].mean(0); rv = R[i, :, :2] - c; rr = np.linalg.norm(rv, axis=1, keepdims=True)
            # legs win: the fabric is pressed in by a hand only as far as the legs inside allow
            newr = np.maximum(rr[:, 0] + delta[i] - squeeze[i], np.maximum(legreq[i], 0.6 * rr[:, 0]))
            newr = np.where(delta[i] > 0, rr[:, 0] + delta[i], newr)
            out[i, :, :2] = c + rv / np.maximum(rr, 1e-6) * newr[:, None]
        Mi = np.array(M.inverted())
        loc = out.reshape(-1, 3) @ Mi[:3, :3].T + Mi[:3, 3]
        frames.append(loc.astype(np.float32))
    with open(path, 'wb') as f:
        f.write(b'POINTCACHE2\0'); f.write(struct.pack('<iiffi', 1, n, float(first), 1.0, len(frames)))
        for fr in frames: f.write(fr.tobytes())
    am = sk.modifiers.get('Arm')
    if am: sk.modifiers.remove(am)
    mc = sk.modifiers.new('Cache', 'MESH_CACHE'); mc.cache_format = 'PC2'; mc.filepath = path
    mc.frame_start = float(first); mc.frame_scale = 1.0; mc.deform_mode = 'OVERWRITE'
    mc.forward_axis = 'POS_Y'; mc.up_axis = 'POS_Z'
    while sk.modifiers[0] != mc: bpy.ops.object.modifier_move_up({'object': sk}, modifier=mc.name) if False else sk.modifiers.move(sk.modifiers.find(mc.name), 0)
    sol.show_viewport = True; sol.show_render = True
    return path
