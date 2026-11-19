"""Characters for 'The Man Who Sued Himself': Robert (Man Player), the judge (Dave business RPM), the guard (IWI)."""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix
from chars import *
from chars import _box, _cyl
from keith_chars import region_mask, recolor_mat, private_mats, rigid_head, load_iwi, _new_objs, KA

SW = os.environ.get('SUED_WORK', '')

FLANNEL = ((0.32, 0.025, 0.02), (0.025, 0.03, 0.07), (0.14, 0.02, 0.03))     # red / navy flannel check
JEANS = (0.045, 0.075, 0.16)
ORANGE = (0.95, 0.3, 0.03)


def flannel_node(nt, c1, c2, c3, period=0.085):
    """flannel check in OBJECT space (metres) so shirt and sleeves line up: wide bands + thin stripes"""
    tc = nt.nodes.new('ShaderNodeAttribute'); tc.attribute_name = 'restpos'
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Vector'], sep.inputs[0])
    def band(axis, per, duty):
        m = nt.nodes.new('ShaderNodeMath'); m.operation = 'MULTIPLY'; m.inputs[1].default_value = 1.0 / per; nt.links.new(sep.outputs[axis], m.inputs[0])
        fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; nt.links.new(m.outputs[0], fr.inputs[0])
        g = nt.nodes.new('ShaderNodeMath'); g.operation = 'LESS_THAN'; g.inputs[1].default_value = duty; nt.links.new(fr.outputs[0], g.inputs[0])
        return g.outputs[0]
    hx = nt.nodes.new('ShaderNodeMath'); hx.operation = 'ADD'
    ax = nt.nodes.new('ShaderNodeMath'); ax.operation = 'ADD'; nt.links.new(sep.outputs['X'], ax.inputs[0]); nt.links.new(sep.outputs['Y'], ax.inputs[1])
    sep2 = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(ax.outputs[0], sep2.inputs[0]); nt.links.new(sep.outputs['Z'], sep2.inputs[2])
    sep3 = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(sep2.outputs[0], sep3.inputs[0])
    def band2(sock, per, duty):
        m = nt.nodes.new('ShaderNodeMath'); m.operation = 'MULTIPLY'; m.inputs[1].default_value = 1.0 / per; nt.links.new(sock, m.inputs[0])
        fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; nt.links.new(m.outputs[0], fr.inputs[0])
        g = nt.nodes.new('ShaderNodeMath'); g.operation = 'LESS_THAN'; g.inputs[1].default_value = duty; nt.links.new(fr.outputs[0], g.inputs[0])
        return g.outputs[0]
    bv = band2(sep3.outputs['X'], period, 0.45); bh = band2(sep3.outputs['Z'], period, 0.45)
    tv = band2(sep3.outputs['X'], period / 3.0, 0.12); th = band2(sep3.outputs['Z'], period / 3.0, 0.12)
    nt.links.new(bv, hx.inputs[0]); nt.links.new(bh, hx.inputs[1])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
    cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].position = 0.4; cr.color_ramp.elements[1].color = (*c3, 1)
    e = cr.color_ramp.elements.new(0.9); e.color = (*c2, 1)
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[2].default_value = 2.0; nt.links.new(hx.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], cr.inputs[0])
    tl = nt.nodes.new('ShaderNodeMath'); tl.operation = 'MAXIMUM'; nt.links.new(tv, tl.inputs[0]); nt.links.new(th, tl.inputs[1])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(tl.outputs[0], mx.inputs[0]); nt.links.new(cr.outputs[0], mx.inputs[6])
    mx.inputs[7].default_value = (0.75, 0.62, 0.3, 1)
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 0.35; nt.links.new(tl.outputs[0], mul.inputs[0]); nt.links.new(mul.outputs[0], mx.inputs[0])
    return mx.outputs[2]


def recolor2(m, color=None, flannel=None, mask=None, keep_lum=0.6, rough=0.85, gain=1.0):
    """like keith recolor_mat but the flannel is in object space and the colour can be scaled (gain)"""
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    link_ = b.inputs['Base Color'].links; src = link_[0].from_socket if link_ else None
    if flannel: col = flannel_node(nt, *flannel)
    else:
        rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = (*[c * gain for c in color], 1); col = rgb.outputs[0]
    out = col
    if src is not None:
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, bw.inputs[0])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = keep_lum; mr.inputs[4].default_value = 1.1; nt.links.new(bw.outputs[0], mr.inputs[0])
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
        nt.links.new(col, mul.inputs[6]); nt.links.new(mr.outputs[0], mul.inputs[7]); out = mul.outputs[2]
    if mask:
        vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = mask
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(vc.outputs[0], mx.inputs[0])
        if src is not None: nt.links.new(src, mx.inputs[6])
        nt.links.new(out, mx.inputs[7]); out = mx.outputs[2]
    nt.links.new(out, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    try: b.inputs['Specular IOR Level'].default_value = 0.25
    except Exception: pass


def lit_inside(m, k=0.55):
    """the inside (back faces) of a garment shows its fabric colour instead of a dark hole"""
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
    geo = nt.nodes.new('ShaderNodeNewGeometry'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = k
    if src is not None: nt.links.new(src, em.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(geo.outputs['Backfacing'], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])


def _stubble(m, mask):
    """darken the lower face with a fine speckle (stubble) inside a vertex-colour mask"""
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
    if src is None: return
    nz_ = nt.nodes.new('ShaderNodeTexNoise'); nz_.inputs['Scale'].default_value = 900.0; nz_.inputs['Detail'].default_value = 2.0
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.42; cr.color_ramp.elements[1].position = 0.6
    cr.color_ramp.elements[0].color = (0.55, 0.5, 0.47, 1); cr.color_ramp.elements[1].color = (0.93, 0.9, 0.88, 1)
    nt.links.new(nz_.outputs['Fac'], cr.inputs[0])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
    nt.links.new(src, mul.inputs[6]); nt.links.new(cr.outputs[0], mul.inputs[7])
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = mask
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    nt.links.new(vc.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[6]); nt.links.new(mul.outputs[2], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])


def _sk(o, name):
    if not o.data.shape_keys: o.shape_key_add(name='Basis', from_mix=False)
    return o.shape_key_add(name=name, from_mix=False)


def face_rig(meshes):
    """procedural face shape keys on the Man Player head (rest space, before the armature):
    cross (eyes turned to the nose), jaw (mouth open), tongue (tongue out), brows (raised), smile, sad."""
    by = {o.name: o for o in meshes}
    head = next(o for o in meshes if o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('Std_Skin_Head'))
    eyes = [o for o in meshes if 'Eye_Std' in o.name or 'Cornea' in o.name]
    def cen(o):
        V = np.array([v.co[:] for v in o.data.vertices]); return Vector(V.mean(0)), V
    ups = [o for o in meshes if 'Upper_Teeth' in o.name]; los = [o for o in meshes if 'Lower_Teeth' in o.name]
    tongue = next((o for o in meshes if o.data.materials and o.data.materials[0] and 'Tongue' in o.data.materials[0].name), None)
    eL = cen(next(o for o in eyes if o.name.endswith('Eye_L_0')))[0]; eR = cen(next(o for o in eyes if o.name.endswith('Eye_R_0')))[0]
    ec = (eL + eR) / 2
    ut = cen(ups[0])[1]; lt = cen(los[0])[1]
    mouth = Vector(((ut[:, 0].mean()), ut[:, 1].min(), (ut[:, 2].min() + lt[:, 2].max()) / 2))     # front of the teeth, between the rows
    pivot = Vector((0.0, ec.y + 0.085, mouth.z + 0.035))                                             # jaw hinge (below / in front of the ear)
    F = dict(eyeL=eL, eyeR=eR, mouth=mouth, pivot=pivot)
    # --- cross-eyed
    for o in eyes:
        c, _ = cen(o); ang = math.radians(-36 if c.x > 0 else 36)
        k = _sk(o, 'cross'); R = Matrix.Rotation(ang, 3, 'Z')
        for i, v in enumerate(o.data.vertices): k.data[i].co = c + R @ (v.co - c)
        k2 = _sk(o, 'up'); R2 = Matrix.Rotation(math.radians(-14), 3, 'X')                        # rolled up (vacant stare at the wall)
        for i, v in enumerate(o.data.vertices): k2.data[i].co = c + R2 @ (v.co - c)
    # --- jaw open (head skin, lower teeth, tongue)
    jaw_ang = math.radians(13); RJ = Matrix.Rotation(jaw_ang, 3, 'X')             # +X rotation swings the chin down/back for a -Y facing head
    def jaw_w(p):
        if p.y > pivot.y + 0.01: return 0.0
        dz = mouth.z - p.z
        w = min(1.0, max(0.0, (dz + 0.002) / 0.012))                                 # lower lip and below
        w *= min(1.0, max(0.0, (0.07 - abs(p.x)) / 0.025))                           # not the cheeks behind the jaw line
        w *= min(1.0, max(0.0, (p.z - (mouth.z - 0.13)) / 0.03))                     # fade out down the neck
        return w
    for o in [head] + los + ([tongue] if tongue else []):
        k = _sk(o, 'jaw')
        for i, v in enumerate(o.data.vertices):
            w = 1.0 if o is not head else jaw_w(v.co)
            p = pivot + RJ @ (v.co - pivot)
            k.data[i].co = v.co.lerp(p, w)
    if tongue:
        k = _sk(tongue, 'tongue'); T = np.array([v.co[:] for v in tongue.data.vertices]); ymin = T[:, 1].min(); ymax = T[:, 1].max()
        for i, v in enumerate(tongue.data.vertices):
            p = pivot + RJ @ (v.co - pivot)
            f = (ymax - v.co.y) / max(1e-6, ymax - ymin)                              # tip moves most
            k.data[i].co = p + Vector((0, -0.03 * f - 0.006, -0.012 * f))
    # --- brows up / smile / sad (head skin)
    def brow_w(p): return max(0.0, 1 - abs(p.z - (ec.z + 0.03)) / 0.022) * (1.0 if abs(p.x) < 0.065 else 0.0) * (p.y < ec.y + 0.01)
    def corner_w(p, side):
        cx = side * 0.026; d = math.sqrt((p.x - cx) ** 2 + ((p.z - mouth.z) * 1.4) ** 2)
        return max(0.0, 1 - d / 0.018) * (p.y < mouth.y + 0.03)
    for name, fn in (('brows', lambda p: Vector((0, 0, 0.007)) * brow_w(p)),
                     ('smile', lambda p: Vector((math.copysign(0.004, p.x), 0.003, 0.006)) * max(corner_w(p, 1), corner_w(p, -1))),
                     ('sad', lambda p: Vector((0, 0, -0.006)) * max(corner_w(p, 1), corner_w(p, -1)) + Vector((0, 0, 0.005)) * brow_w(p) * max(0.0, 1 - abs(p.x) / 0.03))):
        k = _sk(head, name)
        for i, v in enumerate(head.data.vertices): k.data[i].co = v.co + fn(v.co)
    return F


def set_face(meshes, frame=None, **vals):
    """set face shape keys by name on every mesh that has them (cross, up, jaw, tongue, brows, smile, sad)"""
    for o in meshes:
        sk = o.data.shape_keys
        if not sk: continue
        for k in sk.key_blocks[1:]:
            v = vals.get(k.name, 0.0); k.value = v
            if frame is not None: k.keyframe_insert('value', frame=frame)


def rigid_head_safe(arm, meshes, head_bone='head'):
    """keith rigid_head, tolerant of stale vertex-group indices"""
    bpy.context.view_layer.update()
    zc = (arm.matrix_world @ arm.data.bones[head_bone].head_local).z + 0.02
    for o in meshes:
        if o.type != 'MESH': continue
        hg = o.vertex_groups.get(head_bone) or o.vertex_groups.new(name=head_bone)
        n = len(o.vertex_groups)
        for v in o.data.vertices:
            if (o.matrix_world @ v.co).z > zc:
                for gi in [g.group for g in v.groups]:
                    if gi < n: o.vertex_groups[gi].remove([v.index])
                hg.add([v.index], 1.0, 'REPLACE')


def slim_sleeves(meshes):
    """close the gap between the T-shirt sleeves and the arm (the dark inside of the sleeve showed at the shoulder)"""
    sh = next((o for o in meshes if 'T_shirt' in o.name), None)
    ar = next((o for o in meshes if o.data.materials and o.data.materials[0] and 'Skin_Arm' in o.data.materials[0].name), None)
    if not sh or not ar: return
    A = np.array([v.co[:] for v in ar.data.vertices])
    xs = 0.16
    for v in sh.data.vertices:
        p = v.co
        if abs(p.x) < xs: continue
        side = 1 if p.x > 0 else -1
        sl = A[(np.abs(A[:, 0] - p.x) < 0.012) & (A[:, 0] * side > 0)]
        if len(sl) < 6: continue
        c = sl[:, 1:].mean(0); r_arm = np.percentile(np.linalg.norm(sl[:, 1:] - c, axis=1), 85)
        d = Vector((p.y - c[0], p.z - c[1])); r = d.length
        k = min(1.0, (abs(p.x) - xs) / 0.05)
        r_new = r + (max(r_arm + 0.005, r * 0.55) - r) * k
        if r > 1e-6: d *= r_new / r
        v.co.y, v.co.z = c[0] + d.x, c[1] + d.y


def slim_shorts(meshes):
    """pull the wide shorts legs in so they read as long trousers over the (masked) leg skin"""
    sh = next((o for o in meshes if 'Shorts' in o.name), None); lg = next((o for o in meshes if o.data.materials and o.data.materials[0] and 'Skin_Leg' in o.data.materials[0].name), None)
    if not sh or not lg: return
    L = np.array([v.co[:] for v in lg.data.vertices])
    for v in sh.data.vertices:
        p = v.co
        if p.z > 0.86: continue
        side = 1 if p.x > 0 else -1
        sl = L[(np.abs(L[:, 2] - min(p.z, 0.64)) < 0.02) & (L[:, 0] * side > 0)]
        if len(sl) < 5: continue
        c = sl[:, :2].mean(0); r_leg = np.percentile(np.linalg.norm(sl[:, :2] - c, axis=1), 80)
        d = Vector((p.x - c[0], p.y - c[1])); r = d.length
        k = min(1.0, (0.86 - p.z) / 0.12)
        r_new = r + (max(r_leg + 0.008, r * 0.6) - r) * k
        if r > 1e-6: d *= r_new / r
        v.co.x, v.co.y = c[0] + d.x, c[1] + d.y


def load_robert(outfit='flannel', name=None):
    """Robert = Man Player: 1990s wrinkled flannel shirt + jeans, messy hair, stubble; or an orange prison jumpsuit."""
    arm, meshes = import_usd_char(os.path.join(KA, 'Man_Player.usdz'), 1.80, name or 'Rig_Robert_' + outfit)
    private_mats(meshes)
    for o in meshes:                                   # rest positions (world, metres) for cloth patterns that must not swim
        a = o.data.attributes.new('restpos', 'FLOAT_VECTOR', 'POINT')
        for i, v in enumerate(o.data.vertices): a.data[i].vector = o.matrix_world @ v.co
    F = face_rig(meshes)
    slim_shorts(meshes); slim_sleeves(meshes)
    rigid_head_safe(arm, meshes); auto_fingers(arm, meshes)
    P = Poser(arm, 'hips')
    wr = arm.matrix_world @ arm.data.bones['hand.L'].head_local; an = arm.matrix_world @ arm.data.bones['foot.L'].head_local
    shirt = dict(flannel=FLANNEL) if outfit == 'flannel' else dict(color=ORANGE)
    pants = JEANS if outfit == 'flannel' else ORANGE
    for o in meshes:
        nm = o.name
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            if 'T_shirt' in nm:
                recolor2(m, keep_lum=0.75, **shirt); lit_inside(m)
                dm = o.modifiers.new('Wrinkles', 'DISPLACE'); dm.strength = 0.006; dm.mid_level = 0.5
                tx = bpy.data.textures.new('wrinkle', 'CLOUDS'); tx.noise_scale = 0.05; dm.texture = tx; dm.texture_coords = 'GLOBAL'
                o.modifiers.move(len(o.modifiers) - 1, 0)
            elif 'Shorts' in nm: recolor2(m, pants, keep_lum=0.97, gain=0.68); lit_inside(m)
            elif 'Boots' in nm and outfit == 'prison': recolor_mat(m, (0.9, 0.88, 0.85), keep_lum=0.4)       # white canvas slip-ons
            elif 'Skin_Body' in m.name:                      # torso skin that pokes through the shirt takes the shirt colour
                nkz = (arm.matrix_world @ arm.data.bones['neck'].head_local).z - 0.04
                region_mask(o, 'undershirt', lambda Pp: np.clip((nkz - Pp[:, 2]) / 0.02, 0, 1))
                recolor2(m, mask='undershirt', keep_lum=0.75, **shirt)
            elif 'Skin_Arm' in m.name:
                region_mask(o, 'sleeve', lambda Pp: np.clip((wr.x - 0.03 - np.abs(Pp[:, 0])) / 0.02, 0, 1))
                recolor2(m, mask='sleeve', keep_lum=0.9, gain=0.8, **shirt)
            elif 'Skin_Leg' in m.name:
                region_mask(o, 'trouser', lambda Pp: np.clip((Pp[:, 2] - an.z - 0.02) / 0.02, 0, 1))
                recolor2(m, pants, mask='trouser', keep_lum=0.97, gain=1.0)
            elif 'Skin_Head' in m.name:
                mz = F['mouth'].z
                region_mask(o, 'stubble', lambda Pp: 0.8 * np.clip((mz + 0.004 - Pp[:, 2]) / 0.012, 0, 1) * np.clip((Pp[:, 2] - (mz - 0.075)) / 0.015, 0, 1)
                            * np.clip((F['pivot'].y + 0.005 - Pp[:, 1]) / 0.02, 0, 1))
                _stubble(m, 'stubble')
            elif 'hair' in m.name.lower():
                b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
                tx = bpy.data.textures.new('messy', 'CLOUDS'); tx.noise_scale = 0.03
                dm = o.modifiers.new('Messy', 'DISPLACE'); dm.texture = tx; dm.strength = 0.018; dm.mid_level = 0.35; dm.texture_coords = 'GLOBAL'
                o.modifiers.move(len(o.modifiers) - 1, 0)
    return arm, meshes, P, F


# ------------------------------------------------------------------ the judge (RPM Dave, black robe, grey hair, glasses)
def judge_atlas(src, dst):
    from PIL import Image
    a = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
    H, W, _ = a.shape; mx = a.max(2); mn = a.min(2); sat = np.where(mx > 0, (mx - mn) / (mx + 1e-6), 0); val = mx
    r, g, b = a[..., 0], a[..., 1], a[..., 2]; lum = (0.3 * r + 0.59 * g + 0.11 * b)[..., None]
    yy, xx = np.mgrid[0:H, 0:W] / H
    out = a.copy()
    shirt = (sat < 0.13) & (val > 0.42)
    tie = (r > 0.35) & (r > g * 1.8) & (r > b * 1.8) & (sat > 0.5) & ((xx < 0.3) | ((xx > 0.84) & (yy > 0.7)))
    brown = (sat > 0.25) & (val > 0.08) & (val < 0.5) & (r >= g) & (g >= b * 0.9)
    hair = brown & (((xx > 0.56) & ~((xx > 0.55) & (xx < 0.85) & (yy > 0.25) & (yy < 0.45))) | ((xx > 0.15) & (xx < 0.3) & (yy > 0.18) & (yy < 0.46)))
    robe = np.array([0.05, 0.05, 0.06])
    out[shirt] = (lum * 0.12 + 0.015)[shirt] * np.array([1, 1, 1.1])
    out[tie] = robe + 0.0 * lum[tie]
    out[hair] = (np.clip(lum * 1.5 + 0.18, 0, 1) * np.array([0.66, 0.66, 0.68]))[hair]
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst, quality=94)


JUDGE_MAP = DAVE_MAP


def load_judge():
    srcdir = os.path.join(KA, 'a', 'dave-business')
    fbx = [os.path.join(srcdir, 'source', f) for f in os.listdir(os.path.join(srcdir, 'source')) if f.endswith('.fbx')][0]
    tex = os.path.join(SW, 'judge_atlas.jpg')
    if not os.path.exists(tex): judge_atlas(os.path.join(srcdir, 'textures', 'Wolf3D_Avatar_DIFFUSE.jpeg'), tex)
    objs = _new_objs(lambda: bpy.ops.import_scene.fbx(filepath=fbx))
    arm = [o for o in objs if o.type == 'ARMATURE'][0]; arm.name = 'Rig_Judge'; arm.animation_data_clear()
    body = [o for o in objs if o.type == 'MESH'][0]; body.name = 'JudgeBody'
    m = body.data.materials[0].copy(); body.data.materials[0] = m
    img = bpy.data.images.load(tex)
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE': n.image = img
    b = m.node_tree.nodes.get('Principled BSDF')
    if b: b.inputs['Roughness'].default_value = 0.75
    bpy.context.view_layer.update()
    def eye_center(gname):
        gi = body.vertex_groups[gname].index
        pts = [body.matrix_world @ v.co for v in body.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
        return sum(pts, Vector()) / len(pts), min(p.y for p in pts)
    eL, fyL = eye_center('LeftEye'); eR, fyR = eye_center('RightEye')
    eL = Vector((eL.x, min(fyL, fyR) + 0.012, eL.z)); eR = Vector((eR.x, min(fyL, fyR) + 0.012, eR.z))
    g = build_glasses(eL, eR); g.name = 'JudgeGlasses'
    attach_to_bone(g, arm, 'Head', Matrix.Identity(4))
    P = Poser(arm, 'Hips')
    return arm, [body, g], P


def judge_robe(arm, body):
    """loose black robe shell over the torso and arms: the body mesh's clothing pushed out a little, wide sleeves"""
    bpy.context.view_layer.update()
    me = body.data.copy(); o = bpy.data.objects.new('JudgeRobe', me); bpy.context.scene.collection.objects.link(o)
    o.matrix_world = body.matrix_world.copy()
    for vg in body.vertex_groups: o.vertex_groups.new(name=vg.name)
    V = np.array([(body.matrix_world @ v.co)[:] for v in me.vertices]); H = V[:, 2].max()
    hand = arm.matrix_world @ arm.data.bones['LeftHand'].head_local
    neck = arm.matrix_world @ arm.data.bones['Neck'].head_local
    keep = (V[:, 2] < neck.z - 0.02) & (V[:, 2] > 0.28 * H) & (np.abs(V[:, 0]) < abs(hand.x) - 0.04)
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index]], context='VERTS')
    bm.to_mesh(me); bm.free()
    if me.shape_keys:
        o.shape_key_clear()
    sol = o.modifiers.new('Shell', 'SOLIDIFY'); sol.thickness = 0.012; sol.offset = 1.0; sol.use_even_offset = True
    sm = o.modifiers.new('Smooth', 'SMOOTH'); sm.factor = 0.6; sm.iterations = 4
    am = o.modifiers.new('Armature', 'ARMATURE'); am.object = arm; o.modifiers.move(len(o.modifiers) - 1, 0)
    rm = mat('JudgeRobe', (0.025, 0.025, 0.03), 0.6)
    o.data.materials.clear(); o.data.materials.append(rm)
    for f in me.polygons: f.use_smooth = True
    mw = o.matrix_world.copy(); o.parent = arm; o.matrix_world = mw
    return o


def load_guard():
    os.environ['IWI_FLIP'] = '1'
    return load_iwi(coat=(0.1, 0.13, 0.22), pants=(0.07, 0.08, 0.11), name='Rig_Guard')


def rpm_fingers(side, curl, thumb=0.5, c1=None):
    """RPM (judge) finger curl: the fingers close about +X local; thumb folds in about +Z/+X"""
    mx = 'Right' if side == 'R' else 'Left'; out = {}
    for f in ('Index', 'Middle', 'Ring', 'Pinky'):
        for j in (1, 2, 3): out[f'{mx}Hand{f}{j}'] = ((c1 if (c1 is not None and j == 1) else curl), 0, 0)
    sg = 1 if side == 'R' else -1
    out[f'{mx}HandThumb1'] = (thumb * 0.3, 0, sg * thumb * 0.5); out[f'{mx}HandThumb2'] = (thumb * 0.6, 0, 0); out[f'{mx}HandThumb3'] = (thumb * 0.5, 0, 0)
    return out
