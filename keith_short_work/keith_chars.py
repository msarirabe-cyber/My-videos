"""Characters for the Keith Short (reuses chars.py posing / autorig)."""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix
from chars import *
from chars import _box, _cyl

KA = os.environ.get('KEITH_ASSETS', '')          # .../keith_short
KW = os.environ.get('KEITH_WORK', '')            # generated textures

BABY_MAP = {'hips': 'CC_Base_Hip', 'spine': 'CC_Base_Waist', 'chest': 'CC_Base_Spine02', 'neck': 'CC_Base_NeckTwist01', 'head': 'CC_Base_Head'}
for _sd in ('L', 'R'):
    BABY_MAP.update({f'clavicle.{_sd}': f'CC_Base_{_sd}_Clavicle', f'upper_arm.{_sd}': f'CC_Base_{_sd}_Upperarm', f'forearm.{_sd}': f'CC_Base_{_sd}_Forearm',
                     f'hand.{_sd}': f'CC_Base_{_sd}_Hand', f'thigh.{_sd}': f'CC_Base_{_sd}_Thigh', f'shin.{_sd}': f'CC_Base_{_sd}_Calf', f'foot.{_sd}': f'CC_Base_{_sd}_Foot'})
    for _f, _m in (('index', 'Index'), ('middle', 'Mid'), ('ring', 'Ring'), ('pinky', 'Pinky'), ('thumb', 'Thumb')):
        for _j in (1, 2, 3): BABY_MAP[f'{_f}{_j}.{_sd}'] = f'CC_Base_{_sd}_{_m}{_j}'


def _new_objs(fn):
    before = set(bpy.data.objects); fn(); return [o for o in bpy.data.objects if o not in before]


def scale_roots(objs, height):
    meshes = [o for o in objs if o.type == 'MESH']
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    z0 = min(p.z for p in pts); z1 = max(p.z for p in pts); s = height / (z1 - z0)
    for o in objs:
        if o.parent is None: o.matrix_world = Matrix.Scale(s, 4) @ Matrix.Translation((0, 0, -z0)) @ o.matrix_world
    bpy.context.view_layer.update()
    return s


# ------------------------------------------------------------------ Keith (baby)
def load_keith(height=0.86):
    objs = _new_objs(lambda: bpy.ops.import_scene.fbx(filepath=os.path.join(KA, 'a', 'baby', 'source', 'babyTpose.fbx')))
    scale_roots(objs, height)
    arm = [o for o in objs if o.type == 'ARMATURE'][0]; arm.name = 'Rig_Keith'
    arm.animation_data_clear()                       # the FBX carries a T-pose action that would override posing
    tex = os.path.join(KA, 'a', 'baby', 'textures')
    for o in objs:
        if o.type != 'MESH': continue
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and not n.image.has_data:
                    cand = os.path.join(tex, n.image.name + '.png')
                    if os.path.exists(cand): n.image = bpy.data.images.load(cand)
            b = m.node_tree.nodes.get('Principled BSDF')
            if b:
                b.inputs['Roughness'].default_value = 0.55
                try: b.inputs['Subsurface Weight'].default_value = 0.15; b.inputs['Subsurface Scale'].default_value = 0.004
                except Exception: pass
        for md in o.modifiers:
            if md.type == 'ARMATURE': md.use_deform_preserve_volume = True
    return arm, [o for o in objs if o.type == 'MESH']


# ------------------------------------------------------------------ outfit shading helpers
def region_mask(obj, name, fn):
    """vertex colour attribute from REST world positions: fn(P) -> (n,) weights"""
    P = np.array([(obj.matrix_world @ v.co)[:] for v in obj.data.vertices])
    w = np.clip(fn(P), 0, 1)
    a = obj.data.color_attributes.get(name) or obj.data.color_attributes.new(name, 'FLOAT_COLOR', 'POINT')
    for i, x in enumerate(w): a.data[i].color = (float(x), float(x), float(x), 1)


def plaid_node(nt, c1, c2, c3, scale=40.0):
    """buffalo/flannel check from Generated coords (sticks to the deforming mesh). returns colour socket."""
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    def band(axis):
        m = nt.nodes.new('ShaderNodeMath'); m.operation = 'MULTIPLY'; m.inputs[1].default_value = scale; nt.links.new(sep.outputs[axis], m.inputs[0])
        s = nt.nodes.new('ShaderNodeMath'); s.operation = 'SINE'; nt.links.new(m.outputs[0], s.inputs[0])
        g = nt.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = 0.0; nt.links.new(s.outputs[0], g.inputs[0])
        return g.outputs[0]
    bx, bz = band('X'), band('Z')
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'; nt.links.new(bx, add.inputs[0]); nt.links.new(bz, add.inputs[1])
    ramp = nt.nodes.new('ShaderNodeMapRange'); ramp.inputs[2].default_value = 2.0; nt.links.new(add.outputs[0], ramp.inputs[0])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
    cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].position = 0.4; cr.color_ramp.elements[1].color = (*c2, 1)
    e = cr.color_ramp.elements.new(0.9); e.color = (*c3, 1)
    nt.links.new(ramp.outputs[0], cr.inputs[0])
    return cr.outputs[0]


def recolor_mat(m, color=None, plaid=None, mask=None, keep_lum=0.6, rough=0.85):
    """replace (or, with mask, partially replace) a material's base colour with a fabric colour/plaid, keeping texture shading."""
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF') or next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    link = b.inputs['Base Color'].links; src = link[0].from_socket if link else None
    if plaid: col = plaid_node(nt, *plaid)
    else:
        rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = (*color, 1); col = rgb.outputs[0]
    out = col
    if src is not None:                                          # modulate by the original texture's luminance (keeps folds/seams)
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, bw.inputs[0])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = keep_lum; mr.inputs[4].default_value = 1.15; nt.links.new(bw.outputs[0], mr.inputs[0])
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


def private_mats(objs):
    for o in objs:
        if o.type == 'MESH':
            for i, m in enumerate(o.data.materials):
                if m: o.data.materials[i] = m.copy()


# ------------------------------------------------------------------ hats
def build_hat(kind='rancher', color=(0.18, 0.12, 0.07)):
    m = mat('Hat_' + kind, color, 0.85)
    if kind == 'knit':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.115)
        o = bpy.context.object; bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context='VERTS'); bm.to_mesh(o.data); bm.free()
        o.scale = (1.0, 1.08, 1.05)
    else:
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.2 if kind == 'rancher' else 0.17, depth=0.012)
        brim = bpy.context.object
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.105, depth=0.12, location=(0, 0, 0.06))
        crown = bpy.context.object
        bpy.ops.object.select_all(action='DESELECT'); brim.select_set(True); crown.select_set(True); bpy.context.view_layer.objects.active = brim
        bpy.ops.object.join(); o = bpy.context.object
        o.scale = (1.0, 1.1, 1.0)
        bev = o.modifiers.new('b', 'BEVEL'); bev.width = 0.01; bev.segments = 3
    for f in o.data.polygons: f.use_smooth = True
    o.data.materials.clear(); o.data.materials.append(m)
    bpy.ops.object.select_all(action='DESELECT')
    return o


def put_hat(arm, P, head_bone, kind, color, lift=0.11, fwd=0.0, scale=1.0):
    bpy.context.view_layer.update()
    h = build_hat(kind, color); h.scale = Vector(h.scale) * scale
    hb = arm.data.bones[head_bone]
    hp = arm.matrix_world @ hb.head_local
    dg = bpy.context.evaluated_depsgraph_get(); ztop = hp.z
    for o in arm.children:
        if o.type != 'MESH' or o is h: continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        for v in me.vertices:
            w = o.matrix_world @ v.co
            if abs(w.x - hp.x) < 0.1 and abs(w.y - hp.y) < 0.12 and w.z > ztop: ztop = w.z
        e.to_mesh_clear()
    sink = {'knit': 0.075, 'rancher': 0.085, 'fedora': 0.07}.get(kind, 0.045)       # crown comes down to just above the brow
    h.location = Vector((hp.x, hp.y + fwd, ztop - sink))
    bpy.context.view_layer.update()
    attach_to_bone(h, arm, head_bone, h.matrix_world.copy())
    return h


# ------------------------------------------------------------------ Allen (father) = Man Player, 1950s rancher
def load_allen(variant='allen'):
    arm, meshes = import_usd_char(os.path.join(KA, 'Man_Player.usdz'), 1.80, 'Rig_' + variant)
    private_mats(meshes); rigid_head(arm, meshes); auto_fingers(arm, meshes)
    P = Poser(arm, 'hips')
    sh = arm.matrix_world @ arm.data.bones['upper_arm.L'].head_local; wr = arm.matrix_world @ arm.data.bones['hand.L'].head_local
    an = arm.matrix_world @ arm.data.bones['foot.L'].head_local; hp = arm.matrix_world @ arm.data.bones['thigh.L'].head_local
    pal = {'allen': ((0.42, 0.03, 0.02), (0.03, 0.02, 0.02), (0.2, 0.02, 0.02)),            # red/black buffalo check
           'searcher_g': ((0.08, 0.16, 0.08), (0.02, 0.03, 0.02), (0.05, 0.09, 0.05))}       # dark green check
    jeans = (0.05, 0.08, 0.16) if variant == 'allen' else (0.12, 0.1, 0.07)
    for o in meshes:
        nm = o.name
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            if 'T_shirt' in nm:
                recolor_mat(m, plaid=pal.get(variant, pal['allen']) + (55.0,))
                if not any(md.type == 'DISPLACE' for md in o.modifiers):
                    dm = o.modifiers.new('Loose', 'DISPLACE'); dm.strength = 0.008; dm.mid_level = 0.0
            elif 'Shorts' in nm: recolor_mat(m, jeans)
            elif nm.startswith('__') and 'Skin_Arm' in m.name:
                region_mask(o, 'sleeve', lambda Pp: np.clip((wr.x - 0.03 - np.abs(Pp[:, 0])) / 0.02, 0, 1))
                recolor_mat(m, plaid=pal.get(variant, pal['allen']) + (55.0,), mask='sleeve')
            elif nm.startswith('__') and 'Skin_Leg' in m.name:
                region_mask(o, 'trouser', lambda Pp: np.clip((Pp[:, 2] - an.z - 0.02) / 0.02, 0, 1))
                recolor_mat(m, jeans, mask='trouser')
    return arm, meshes, P


# ------------------------------------------------------------------ RPM avatars (grandma / grandpa / searcher)
def atlas_variant(src, dst, kind):
    from PIL import Image
    a = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
    H, W, _ = a.shape; mx = a.max(2); mn = a.min(2); sat = np.where(mx > 0, (mx - mn) / (mx + 1e-6), 0); val = mx
    r, g, b = a[..., 0], a[..., 1], a[..., 2]; lum = (0.3 * r + 0.59 * g + 0.11 * b)[..., None]
    yy, xx = np.mgrid[0:H, 0:W] / H
    out = a.copy()
    if kind == 'grandma':
        hair = (sat > 0.2) & (val < 0.42) & (r >= g) & (val > 0.05) & ~((xx > 0.53) & (xx < 0.8) & (yy > 0.12) & (yy < 0.38))
        jeans_area = ((xx < 0.24) & (yy > 0.24) & (yy < 0.72)) | ((xx > 0.45) & (xx < 0.56) & (yy > 0.28) & (yy < 0.75)) | ((xx > 0.53) & (xx < 0.62) & (yy > 0.55))
        white = (sat < 0.12) & (val > 0.55) & ~jeans_area
        grey = (sat < 0.16) & (val > 0.3) & jeans_area
        teal = (b > r * 1.2) & (sat > 0.25)
        red = (r > g * 1.6) & (r > 0.35) & (sat > 0.4) & ((yy > 0.3) & (yy < 0.75))
        out[hair] = (np.clip(lum * 2.0 + 0.25, 0, 1) * np.array([0.92, 0.91, 0.9]))[hair]
        out[white] = (lum * np.array([0.78, 0.5, 0.5]))[white]
        out[grey] = (lum * 1.3 * np.array([0.45, 0.33, 0.25]))[grey]
        out[teal] = (lum * 1.1 * np.array([0.22, 0.25, 0.4]))[teal]
        out[red] = (lum * np.array([0.5, 0.33, 0.2]))[red]
        # paint out the cartoon print on the front of the top (plain blouse)
        from PIL import ImageFilter
        piece = Image.fromarray(((white | ((xx < 0.25) & (yy > 0.68) & (val > 0.04))) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(31)).filter(ImageFilter.MinFilter(31))
        fill = (np.asarray(piece) > 128) & (xx < 0.25) & (yy > 0.68)
        out[fill] = np.array([0.8, 0.52, 0.52]) * 0.78
    elif kind in ('grandpa', 'searcher_d'):
        shirt = (sat < 0.13) & (val > 0.42)
        tie = (r > 0.35) & (r > g * 1.8) & (r > b * 1.8) & (sat > 0.5) & ((xx < 0.3) | ((xx > 0.84) & (yy > 0.7)))
        brown = (sat > 0.25) & (val > 0.08) & (val < 0.5) & (r >= g) & (g >= b * 0.9)
        hair = brown & (((xx > 0.56) & ~((xx > 0.55) & (xx < 0.85) & (yy > 0.25) & (yy < 0.45))) | ((xx > 0.15) & (xx < 0.3) & (yy > 0.18) & (yy < 0.46)))
        pants = (val < 0.25) & (sat < 0.3) & (yy > 0.4) & (xx < 0.6)
        coat = np.array([0.42, 0.3, 0.17]) if kind == 'grandpa' else np.array([0.12, 0.17, 0.3])
        out[hair] = (np.clip(lum * 1.9 + 0.15, 0, 1) * np.array([0.92, 0.91, 0.9]))[hair] if kind == 'grandpa' else out[hair]
        out[shirt] = (lum * 0.9 * coat)[shirt]
        out[tie] = (lum * 0.9 * coat)[tie]
        out[pants] = np.clip(a * 1.3 + np.array([0.06, 0.05, 0.03]), 0, 1)[pants] if kind == 'grandpa' else out[pants]
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst, quality=94)


def load_rpm(kind):
    zipdir = 'catherine-fun' if kind == 'grandma' else 'dave-business'
    srcdir = os.path.join(KA, 'a', zipdir)
    fbx = [os.path.join(srcdir, 'source', f) for f in os.listdir(os.path.join(srcdir, 'source')) if f.endswith('.fbx')][0]
    tex_out = os.path.join(KW, f'{kind}_atlas.jpg')
    if not os.path.exists(tex_out): atlas_variant(os.path.join(srcdir, 'textures', 'Wolf3D_Avatar_DIFFUSE.jpeg'), tex_out, kind)
    objs = _new_objs(lambda: bpy.ops.import_scene.fbx(filepath=fbx))
    arm = [o for o in objs if o.type == 'ARMATURE'][0]; arm.name = 'Rig_' + kind
    body = [o for o in objs if o.type == 'MESH'][0]
    m = body.data.materials[0].copy(); body.data.materials[0] = m
    img = bpy.data.images.load(tex_out)
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE': n.image = img
    b = m.node_tree.nodes.get('Principled BSDF')
    if b: b.inputs['Roughness'].default_value = 0.8
    P = Poser(arm, 'Hips')
    return arm, [body], P


# ------------------------------------------------------------------ IWI searcher (static OBJ -> autorig)
def load_iwi(coat=(0.3, 0.18, 0.08), pants=(0.12, 0.1, 0.08), name='Rig_IWI'):
    d = os.path.join(KA, 'a', 'iwi-male-character-04', 'source', 'IWI-Character-04')
    objs = _new_objs(lambda: bpy.ops.wm.obj_import(filepath=os.path.join(d, 'IWI-Character-04.obj')))
    for ob in objs:
        if ob.parent is None and os.environ.get('IWI_FLIP', '0') == '1': ob.matrix_world = Matrix.Rotation(math.pi, 4, 'Z') @ ob.matrix_world     # this model faces +Y; rigs expect -Y
    scale_roots(objs, 1.78)
    meshes = [o for o in objs if o.type == 'MESH']; private_mats(meshes)
    o = meshes[0]
    for m in o.data.materials:
        nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
        for n in list(nt.nodes):
            if n.type != 'TEX_IMAGE' or not n.image: continue
            fn = os.path.join(d, os.path.basename(n.image.filepath) or n.image.name)
            if os.path.exists(fn): n.image = bpy.data.images.load(fn, check_existing=True)
            if 'diffuse' not in n.image.name and 'normal' not in n.image.name:
                for l in list(n.outputs[0].links): nt.links.remove(l)
            if 'normal' in n.image.name: n.image.colorspace_settings.name = 'Non-Color'
        b.inputs['Roughness'].default_value = 0.8
    V = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]); H = V[:, 2].max()
    span = np.abs(V[:, 0]).max(); wrist = span - 0.105 * H
    region_mask(o, 'sleeve', lambda Pp: np.clip((np.abs(Pp[:, 0]) - 0.13 * H) / 0.02, 0, 1) * np.clip((wrist - np.abs(Pp[:, 0])) / 0.02, 0, 1))
    region_mask(o, 'trouser', lambda Pp: np.clip((Pp[:, 2] - 0.05 * H) / 0.02, 0, 1) * np.clip((0.55 * H - Pp[:, 2]) / 0.02, 0, 1) * (np.abs(Pp[:, 0]) < 0.2 * H))
    for m in o.data.materials:
        if not m: continue
        if m.name.startswith('Top'): recolor_mat(m, coat)
        elif m.name.startswith('Bottom'): recolor_mat(m, pants)
        elif m.name.startswith('Body'):
            recolor_mat(m, coat, mask='sleeve', keep_lum=0.8)
            recolor_mat(m, pants, mask='trouser', keep_lum=0.8)
    arm, H2 = autorig(meshes, name); rigid_head(arm, meshes); auto_fingers(arm, meshes)
    P = Poser(arm, 'hips')
    return arm, meshes, P


# ------------------------------------------------------------------ flashlight with a visible beam
def build_flashlight(name='Flashlight', beam_len=6.0, energy=60, glow=0.18, volume=0.0):
    body = mat('FlashBody', (0.05, 0.06, 0.05), 0.4, 0.8)
    bm = bmesh.new(); _cyl(bm, (0, -0.1, 0), (0, 0.08, 0), 0.018, 16); _cyl(bm, (0, 0.08, 0), (0, 0.13, 0), 0.028, 16)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(body)
    fl = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(fl)
    ld = bpy.data.lights.new(name + 'Spot', 'SPOT'); ld.energy = energy; ld.spot_size = math.radians(28); ld.spot_blend = 0.5
    ld.color = (1.0, 0.86, 0.6); ld.shadow_soft_size = 0.02
    lo = bpy.data.objects.new(name + 'Spot', ld); bpy.context.scene.collection.objects.link(lo); lo.parent = fl
    lo.location = (0, 0.14, 0); lo.rotation_euler = (math.radians(90), 0, 0)     # spot's -Z -> flashlight +Y (out of the lens)
    # visible beam: soft additive cone (emission fading along its length)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.03, radius2=beam_len * math.tan(math.radians(13)), depth=beam_len, end_fill_type='NOTHING')
    cone = bpy.context.object; cone.name = name + 'Beam'
    for v in cone.data.vertices: v.co = Vector((v.co.x, v.co.z + beam_len / 2, -v.co.y)) if False else v.co
    cone.rotation_euler = (math.radians(-90), 0, 0); cone.location = (0, 0.14 + beam_len / 2, 0); cone.parent = fl
    bm_ = bpy.data.materials.new(name + 'BeamMat'); bm_.use_nodes = True; nt = bm_.node_tree
    for n in list(nt.nodes):
        if n.type == 'BSDF_PRINCIPLED': nt.nodes.remove(n)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.88, 0.65, 1)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
    gen = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(gen.outputs['Generated'], sep.inputs[0])
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    f1 = nt.nodes.new('ShaderNodeMath'); f1.operation = 'MULTIPLY'; nt.links.new(sep.outputs['Z'], f1.inputs[0]); nt.links.new(lw.outputs['Facing'], f1.inputs[1])
    f2 = nt.nodes.new('ShaderNodeMath'); f2.operation = 'MULTIPLY'; f2.inputs[1].default_value = 0.35; nt.links.new(f1.outputs[0], f2.inputs[0])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(f2.outputs[0], inv.inputs[1])
    nt.links.new(inv.outputs[0], mix.inputs[0]); nt.links.new(em.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    em.inputs['Strength'].default_value = glow
    if volume > 0:                                   # real light shaft: thin scattering volume inside the cone, no surface
        for n in list(nt.nodes):
            if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
        vs = nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = volume
        vs.inputs['Color'].default_value = (1.0, 0.92, 0.78, 1)
        out = nt.nodes['Material Output']; nt.links.new(vs.outputs[0], out.inputs['Volume'])
    cone.data.materials.append(bm_); cone.visible_shadow = False
    try: cone.visible_diffuse = False; cone.visible_glossy = False
    except Exception: pass
    return fl


def lowest_z(meshes):
    dg = bpy.context.evaluated_depsgraph_get(); z = 1e9
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        n = len(me.vertices)
        if n:
            co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            M = np.array(o.matrix_world); zz = co @ M[2, :3] + M[2, 3]; z = min(z, float(zz.min()))
        e.to_mesh_clear()
    return z


def snap(P, pose, meshes, ground_z=0.0, frame=None):
    """apply pose, then shift the root so the lowest point touches the ground (nothing floats / sinks)."""
    P.apply(pose); bpy.context.view_layer.update()
    dz = ground_z - lowest_z(meshes)
    pose['loc'] = Vector(pose.get('loc', (0, 0, 0))) + Vector((0, 0, dz))
    P.apply(pose, frame=frame)
    return pose


def snap_h(P, pose, meshes, h_fn, frame=None):
    """like snap, but on sloped terrain: the lowest point relative to the ground right under it touches the ground"""
    P.apply(pose); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); best = None
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        zs = [(mw @ v.co) for v in me.vertices]
        e.to_mesh_clear()
        if not zs: continue
        zmin = min(p.z for p in zs)
        for p in zs:
            if p.z < zmin + 0.25:
                d = p.z - h_fn(p.x, p.y)
                if best is None or d < best: best = d
    if best is not None:
        pose['loc'] = Vector(pose.get('loc', (0, 0, 0))) + Vector((0, 0, -best))
    P.apply(pose, frame=frame)
    return pose


def leg_meshes(objs):
    out = []
    for o in objs:
        if o.type != 'MESH': continue
        names = o.name + ' ' + ' '.join(m.name for m in o.data.materials if m)
        if any(k in names for k in ('Boots', 'Shorts', 'Skin_Leg', 'Shoes', 'Bottom', 'Diaper')): out.append(o)
    return out or objs


def rigid_head(arm, meshes, head_bone='head', neck_bone='neck'):
    """everything above the top of the neck follows the head bone 100% (keeps hats/hair locked to the skull)."""
    bpy.context.view_layer.update()
    zc = (arm.matrix_world @ arm.data.bones[head_bone].head_local).z + 0.02
    for o in meshes:
        if o.type != 'MESH': continue
        hg = o.vertex_groups.get(head_bone) or o.vertex_groups.new(name=head_bone)
        for v in o.data.vertices:
            if (o.matrix_world @ v.co).z > zc:
                for g in list(v.groups): o.vertex_groups[g.group].remove([v.index])
                hg.add([v.index], 1.0, 'REPLACE')
