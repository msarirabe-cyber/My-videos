"""import + restyle the 3 characters for the nuggets short"""
import os as _os; REPO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import bpy, numpy as np, math
from mathutils import Vector, Matrix
A = REPO + '/assets/characters/'


def _new(fn):
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def bounds(meshes):
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    p = np.concatenate(pts); return p.min(0), p.max(0)


def _finish(new, name, height, at, heading):
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    root = arm
    while root.parent is not None: root = root.parent
    for o in new:
        if o.animation_data: o.animation_data.action = None
        if o.type == 'MESH' and not o.modifiers and o.parent is None:
            o.hide_render = True; o.hide_viewport = True
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    meshes = [o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    bpy.context.view_layer.update()
    lo, hi = bounds(meshes)
    s = height / (hi[2] - lo[2]); root.scale = [v * s for v in root.scale]
    bpy.context.view_layer.update()
    lo, hi = bounds(meshes); c = (lo + hi) / 2
    root.location = root.location + Vector((at[0] - c[0], at[1] - c[1], -lo[2]))
    bpy.context.view_layer.update()
    if heading:
        piv = Matrix.Translation(Vector((at[0], at[1], 0)))
        root.matrix_world = piv @ Matrix.Rotation(math.radians(heading), 4, 'Z') @ piv.inverted() @ root.matrix_world
    root.name = name + '_root'; arm.name = name + '_arm'
    for o in meshes:
        o.name = name + '_' + o.name
    bpy.context.view_layer.update()
    return root, arm, meshes


def img(path):
    return bpy.data.images.load(path, check_existing=True)


def principled(name, color=None, tex=None, rough=0.6, normal=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    if tex:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(tex)
        nt.links.new(t.outputs[0], b.inputs['Base Color'])
    elif color:
        b.inputs['Base Color'].default_value = (*color, 1)
    if normal:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(normal); t.image.colorspace_settings.name = 'Non-Color'
        n = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], b.inputs['Normal'])
    return m


def face_groups(mesh, arm, rule):
    """per-face integer class from the dominant bone weights of its verts"""
    vg = {g.index: g.name.split(':')[-1] for g in mesh.vertex_groups}
    nv = len(mesh.data.vertices)
    dom = [''] * nv
    for v in mesh.data.vertices:
        if v.groups:
            g = max(v.groups, key=lambda g: g.weight); dom[v.index] = vg.get(g.group, '')
    co = np.array([v.co for v in mesh.data.vertices])
    out = np.zeros(len(mesh.data.polygons), dtype=int)
    for p in mesh.data.polygons:
        names = [dom[i] for i in p.vertices]
        out[p.index] = rule(names, co[list(p.vertices)].mean(0))
    return out


def tint_node(nt, base_out, color, strength=1.0):
    """keep the texture's shading detail but replace its colour"""
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(base_out, bw.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(bw.outputs[0], mr.inputs[0])
    mr.inputs[1].default_value = 0.0; mr.inputs[2].default_value = 1.0; mr.inputs[3].default_value = 0.55; mr.inputs[4].default_value = 1.25
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = strength
    mix.inputs[6].default_value = (*color, 1)
    nt.links.new(mr.outputs[0], mix.inputs[7])
    # MULTIPLY: A * B with A=color B=value
    mix.inputs[6].default_value = (*color, 1)
    return mix.outputs[2]


def relink(meshes, folder):
    import os
    have = set(os.listdir(folder))
    for o in meshes:
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            for n in list(m.node_tree.nodes):
                if n.type == 'TEX_IMAGE' and n.image:
                    fn = os.path.basename(n.image.filepath).split('.png.')[0]
                    if fn.endswith('.001'): fn = fn[:-4]
                    if fn in have:
                        n.image.filepath = folder + fn; n.image.reload()
                    elif not n.image.has_data:
                        m.node_tree.nodes.remove(n)


# ---------------------------------------------------------------- the woman
def woman(name='woman', at=(0, 0), heading=0, shirt=(0.32, 0.035, 0.05), jeans=(0.035, 0.06, 0.14), hair=(0.12, 0.07, 0.04), height=1.66):
    new = _new(lambda: bpy.ops.import_scene.fbx(filepath=A + 'dancer_girl/source/Wave Hip Hop Dance (1).fbx'))
    root, arm, meshes = _finish(new, name, height, at, heading)
    body = meshes[0]
    T = A + 'dancer_girl/textures/Sasha3_Coat_'
    # classes: 0 = original texture (skin/face/eyes), 1 = hoodie/top, 2 = jeans, 3 = shoes keep, 4 = hair
    def rule(names, c):
        n = names[0] if len(set(names)) == 1 else max(set(names), key=names.count)
        if any(k in n for k in ('Spine', 'Hips', 'Shoulder')) and 'Hips' not in n:
            return 1
        if n == 'Hips':
            return 2
        if n.endswith('Arm') and 'Fore' not in n:
            return 1
        if 'ForeArm' in n:
            return 1          # long sleeves (hoodie)
        if 'UpLeg' in n or n.endswith('Leg'):
            return 2
        return 0
    cls = face_groups(body, arm, rule)
    m = bpy.data.materials.new(name + '_mat'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.55
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(T + 'BaseColor.tga.png')
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img(T + 'Normal.tga.png'); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs[0].default_value = 0.5
    nt.links.new(tn.outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    # cloth class attribute
    at_ = body.data.attributes.new('cls', 'FLOAT', 'FACE'); at_.data.foreach_set('value', cls.astype(float))
    an = nt.nodes.new('ShaderNodeAttribute'); an.attribute_name = 'cls'
    # hue-detect hair (yellowish) and pink bits from texture
    sep = nt.nodes.new('ShaderNodeSeparateColor'); sep.mode = 'HSV'; nt.links.new(t.outputs[0], sep.inputs[0])
    # fabric noise
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 400; nz.inputs['Detail'].default_value = 2
    def col(c, amt=0.12):
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = amt
        mx.inputs[6].default_value = (*c, 1); nt.links.new(nz.outputs['Color'], mx.inputs[7]); return mx.outputs[2]
    shirt_c = col(shirt); jeans_c = col(jeans, 0.25)
    # hair recolor: texture hue in yellow band & sat>0.25 & value>.3 on class 0 -> hair colour; pink (hue ~0.9) -> hair tie dark
    def cmp(inp, op, v):
        mth = nt.nodes.new('ShaderNodeMath'); mth.operation = op; nt.links.new(inp, mth.inputs[0]); mth.inputs[1].default_value = v; return mth.outputs[0]
    def mul(a, bb):
        mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'MULTIPLY'; nt.links.new(a, mth.inputs[0]); nt.links.new(bb, mth.inputs[1]); return mth.outputs[0]
    yellow = mul(mul(cmp(sep.outputs[0], 'GREATER_THAN', 0.08), cmp(sep.outputs[0], 'LESS_THAN', 0.16)), cmp(sep.outputs[1], 'GREATER_THAN', 0.28))
    pink = mul(cmp(sep.outputs[0], 'GREATER_THAN', 0.78), cmp(sep.outputs[1], 'GREATER_THAN', 0.35))
    hair_c = nt.nodes.new('ShaderNodeMix'); hair_c.data_type = 'RGBA'; hair_c.blend_type = 'MULTIPLY'; hair_c.inputs[0].default_value = 1
    nt.links.new(t.outputs[0], hair_c.inputs[6]); hair_c.inputs[7].default_value = (hair[0] * 3.0, hair[1] * 3.0, hair[2] * 3.0, 1)
    tie = (0.05, 0.05, 0.06)
    cur = t.outputs[0]
    def mix(fac, a, bcol):
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(fac, mx.inputs[0]); nt.links.new(a, mx.inputs[6])
        if isinstance(bcol, tuple): mx.inputs[7].default_value = (*bcol, 1)
        else: nt.links.new(bcol, mx.inputs[7])
        return mx.outputs[2]
    cur = mix(yellow, cur, hair_c.outputs[2])
    cur = mix(pink, cur, tie)
    is1 = mul(cmp(an.outputs['Fac'], 'GREATER_THAN', 0.5), cmp(an.outputs['Fac'], 'LESS_THAN', 1.5))
    is2 = mul(cmp(an.outputs['Fac'], 'GREATER_THAN', 1.5), cmp(an.outputs['Fac'], 'LESS_THAN', 2.5))
    cur = mix(is1, cur, shirt_c)
    cur = mix(is2, cur, jeans_c)
    nt.links.new(cur, b.inputs['Base Color'])
    body.data.materials.clear(); body.data.materials.append(m)
    return root, arm, meshes


# ---------------------------------------------------------------- teen boy (cashier / customer)
def teen(name='cashier', at=(0, 0), heading=0, shirt=(0.62, 0.025, 0.02), pants=(0.05, 0.05, 0.06), height=1.74):
    new = _new(lambda: bpy.ops.import_scene.fbx(filepath=A + 'teen_boy/source/protagonist.fbx'))
    root, arm, meshes = _finish(new, name, height, at, heading)
    relink(meshes, A + 'teen_boy/textures/')
    for o in meshes:
        if 'outfit_top' in o.name or 'outfit_bottom' in o.name:
            mt = o.data.materials[0].copy(); o.data.materials[0] = mt
            nt = mt.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
            lk = b.inputs['Base Color'].links
            src = lk[0].from_socket if lk else None
            c = shirt if 'top' in o.name else pants
            # plain fabric colour (the source t-shirt has a printed graphic - not used)
            nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 300; nz.inputs['Detail'].default_value = 3
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 0.15
            mx.inputs[6].default_value = (*c, 1); nt.links.new(nz.outputs['Color'], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
            b.inputs['Roughness'].default_value = 0.8
    return root, arm, meshes


# ---------------------------------------------------------------- police officer
def officer(name='officer', at=(0, 0), heading=0, height=1.82):
    new = _new(lambda: bpy.ops.import_scene.gltf(filepath=A + 'cool_man/scene.gltf'))
    root, arm, meshes = _finish(new, name, height, at, heading)
    navy = (0.025, 0.035, 0.08)
    for o in meshes:
        mn = o.data.materials[0].name if o.data.materials else ''
        if 'Glasses' in mn:
            o.hide_render = True; o.hide_viewport = True
        if 'Outfit_Top' in mn or 'Outfit_Bottom' in mn:
            mt = o.data.materials[0].copy(); o.data.materials[0] = mt
            nt = mt.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
            lk = b.inputs['Base Color'].links; src = lk[0].from_socket if lk else None
            c = navy if 'Top' in mn else (0.02, 0.025, 0.05)
            if src:
                bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, bw.inputs[0])
                cr = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(bw.outputs[0], cr.inputs[0]); cr.inputs[3].default_value = 0.6; cr.inputs[4].default_value = 1.4
                mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
                mx.inputs[6].default_value = (*c, 1); nt.links.new(cr.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
            else:
                b.inputs['Base Color'].default_value = (*c, 1)
            b.inputs['Roughness'].default_value = 0.7
    return root, arm, meshes
