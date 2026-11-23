"""Build each restyled character. Every builder returns the char dict."""
from chars import *

_M = {}
def M(key, fn):
    try:
        _M[key].name
    except (KeyError, ReferenceError):
        _M[key] = fn()
    return _M[key]


def ermine():
    m = bpy.data.materials.new('ermine'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 28
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.08; mr.inputs['From Max'].default_value = 0.12
    nt.links.new(vo.outputs['Distance'], mr.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs['A'].default_value = (0.02, 0.02, 0.02, 1); mx.inputs['B'].default_value = (0.92, 0.9, 0.85, 1)
    nt.links.new(mr.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 900; n.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.003
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.9; b.inputs['Sheen Weight'].default_value = 0.6
    return m


def gem(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.05
    b.inputs['Transmission Weight'].default_value = 0.6; b.inputs['IOR'].default_value = 1.77
    return m


def flour_fabric(name, color, flour_attr='flour'):
    """fabric with white flour dust where the colour attribute `flour` is set"""
    m = fabric(name, color)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = flour_attr
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 60; n.inputs['Detail'].default_value = 10
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.45; mr.inputs['From Max'].default_value = 0.7
    nt.links.new(n.outputs['Fac'], mr.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(mr.outputs[0], mul.inputs[0]); nt.links.new(at.outputs['Fac'], mul.inputs[1])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    if src: nt.links.new(src, mx.inputs['A'])
    else: mx.inputs['A'].default_value = (*color, 1)
    mx.inputs['B'].default_value = (0.9, 0.88, 0.84, 1)
    mul2 = nt.nodes.new('ShaderNodeMath'); mul2.operation = 'MULTIPLY'; mul2.inputs[1].default_value = 0.85
    nt.links.new(mul.outputs[0], mul2.inputs[0])
    nt.links.new(mul2.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    return m


def flour_mask(o, fn):
    """per-vertex flour amount 0..1 from fn(world_co)"""
    mw = o.matrix_world
    if 'flour' in o.data.color_attributes:
        o.data.color_attributes.remove(o.data.color_attributes['flour'])
    ca = o.data.color_attributes.new('flour', 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(o.data.vertices):
        f = fn(mw @ v.co); ca.data[i].color = (f, f, f, 1)


def leather(name, col):
    return pbr(name, col, rough=0.55, noise=0.25, noise_scale=120, bump=0.08)


def hair_tint(objs, col):
    for o in objs:
        m = o.data.materials[0]
        nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        l = b.inputs['Base Color'].links
        if l:
            h = nt.nodes.new('ShaderNodeMix'); h.data_type = 'RGBA'; h.blend_type = 'MULTIPLY'; h.inputs['Factor'].default_value = 1.0
            nt.links.new(l[0].from_socket, h.inputs['A']); h.inputs['B'].default_value = (*col, 1)
            nt.links.new(h.outputs[2], b.inputs['Base Color'])


# ======================================================================= KING
def king(at=(0, 0, 0)):
    c = import_mrman('King', height=1.76, at=at)
    p = c['part']
    hide(p.get('Eyewear', []))
    red = M('robe_red', lambda: fabric('robe_red', (0.3, 0.008, 0.012), rough=0.55))
    red.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = 0.25
    gold_m = M('gold', lambda: gold('gold'))
    set_mat(p['Top'], red)
    set_mat(p['Bottom'], M('hose_red', lambda: fabric('hose_red', (0.22, 0.02, 0.03))))
    set_mat(p['Shoes'], M('king_shoes', lambda: leather('king_shoes', (0.12, 0.05, 0.03))))
    # belly: push the robe out (clothing only, bones untouched)
    hips = bone_head(c, 'Hips')[0]; sp = bone_head(c, 'Spine1')[0]
    belly = Vector((hips.x, hips.y - 0.14, (hips.z + sp.z) / 2 + 0.03))
    for o in p['Top'] + p['Bottom']:
        inflate(o, belly, 0.30, 0.07)
    # floor-length robe from the chest down (spine-skinned at the top, legs below)
    ank = bone_head(c, 'LeftFoot')[0]
    shz = bone_head(c, 'LeftArm')[0].z
    robe = skirt(c, 'King_robe', red, z_top=shz - 0.11, z_bottom=ank.z - 0.02, flare=0.16, margin=0.014, rings=22)
    # smooth ermine stole round the neck, resting on the shoulders
    nk = bone_head(c, 'Neck')[0]
    P = np.array([tuple(o.matrix_world @ v.co) for o in p['Top'] for v in o.data.vertices])
    def rad_at(z, a):
        sl = P[np.abs(P[:, 2] - z) < 0.012]
        d = np.array([math.cos(a), math.sin(a)])
        rel = sl[:, :2] - np.array([nk.x, nk.y])
        proj = rel @ d; perp = np.abs(rel @ np.array([-d[1], d[0]]))
        m = (proj > 0) & (perp < 0.035)
        return proj[m].max() if m.any() else 0.08
    seg = 56; top_z = max(nk.z, shz) + 0.05; rings_z = list(np.linspace(top_z, shz - 0.07, 6))
    def stole(bm):
        rows = []
        for k, z in enumerate(rings_z):
            row = []
            for j in range(seg):
                a = 2 * math.pi * j / seg
                r = min(rad_at(z, a), 0.23) + 0.016 + 0.004 * k
                row.append(bm.verts.new((nk.x + r * math.cos(a), nk.y + r * math.sin(a), z)))
            rows.append(row)
        for k in range(len(rows) - 1):
            for j in range(seg):
                bm.faces.new((rows[k][j], rows[k][(j + 1) % seg], rows[k + 1][(j + 1) % seg], rows[k + 1][j]))
    st = solid_prop('King_stole', stole, M('ermine', ermine))
    m_ = st.modifiers.new('s', 'SOLIDIFY'); m_.thickness = 0.022; m_.offset = 1
    m_ = st.modifiers.new('sub', 'SUBSURF'); m_.levels = 2
    attach(st, c, 'Spine2')
    crown(c, gold_m, M('ruby', lambda: gem('ruby', (0.6, 0.02, 0.04))), M('sapphire', lambda: gem('sapphire', (0.03, 0.1, 0.6))),
          M('velvet', lambda: fabric('velvet', (0.3, 0.01, 0.02))))
    for side in ('Left', 'Right'):
        ring(c, side + 'HandRing1', gold_m); ring(c, side + 'HandIndex1', gold_m)
    return c


# ======================================================================= BAKER
def baker(at=(0, 0, 0)):
    c = import_cool('Baker', height=1.80, at=at)
    p = c['part']
    hide(p.get('Glasses', []))
    tunic = M('baker_tunic', lambda: flour_fabric('baker_tunic', (0.24, 0.14, 0.07)))
    hips = bone_head(c, 'Hips')[0]
    for o in p['Outfit_Top']:
        o.data.materials[0] = tunic
        flour_mask(o, lambda w: 0.6 * min(1.0, max(0.0, (abs(w.x - hips.x) - 0.3) / 0.15)))
    set_mat(p['Outfit_Bottom'], M('baker_trousers', lambda: fabric('baker_trousers', (0.12, 0.09, 0.06))))
    set_mat(p['Outfit_Footwear'], M('baker_boots', lambda: leather('baker_boots', (0.16, 0.09, 0.05))))
    apron = M('apron', lambda: fabric('apron', (0.72, 0.69, 0.62), rough=0.9))
    chest = bone_head(c, 'Spine2')[0].z
    knee = bone_head(c, 'LeftLeg')[0].z
    waist = hips.z + 0.1
    def wfn(z):
        if z > waist + 0.06:     # bib
            return 0.12
        if z > waist:
            return 0.12 + (waist + 0.06 - z) / 0.06 * 0.08
        return 0.2 + (waist - z) * 0.06
    panel(c, p['Outfit_Top'] + p['Outfit_Bottom'], 'Baker_apron', apron, None, (knee + 0.02, chest + 0.12), wfn)
    # baker's cap: soft white linen cap on the head
    PS = np.array([tuple(o.matrix_world @ v.co) for o in p['Skin'] for v in o.data.vertices])
    PH = np.array([tuple(o.matrix_world @ v.co) for o in p['Hair'] + p['Skin'] for v in o.data.vertices])
    hb = bone_head(c, 'Head')[0]
    near = PS[np.hypot(PS[:, 0] - hb.x, PS[:, 1] - hb.y) < 0.15]
    zr = near[:, 2].max() - 0.075
    sl = PH[(np.abs(PH[:, 2] - zr) < 0.012) & (np.hypot(PH[:, 0] - hb.x, PH[:, 1] - hb.y) < 0.18)]
    cx, cy = sl[:, 0].mean(), sl[:, 1].mean(); r = np.percentile(np.hypot(sl[:, 0] - cx, sl[:, 1] - cy), 99) + 0.006
    prof = [(r, -0.012), (r + 0.003, 0.0), (r + 0.004, 0.035), (r + 0.002, 0.04), (r * 1.1, 0.065), (r * 1.13, 0.09), (r * 1.03, 0.115), (r * 0.65, 0.13), (0.0, 0.134)]
    def lathe(bm):
        seg = 48; rings = []
        for (rr, z) in prof:
            rings.append([bm.verts.new((cx + rr * math.cos(2 * math.pi * j / seg) * (1 + 0.03 * math.sin(6 * 2 * math.pi * j / seg) * (z > 0.05)),
                                        cy + rr * math.sin(2 * math.pi * j / seg), zr + z)) for j in range(seg)])
        for k in range(len(rings) - 1):
            for j in range(seg):
                bm.faces.new((rings[k][j], rings[k][(j + 1) % seg], rings[k + 1][(j + 1) % seg], rings[k + 1][j]))
    cap = solid_prop('Baker_cap', lathe, apron)
    s = cap.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.004
    sub = cap.modifiers.new('sub', 'SUBSURF'); sub.levels = 1
    attach(cap, c, 'Head')
    return c


# ======================================================================= TOWNSPEOPLE
TUNICS = [((0.17, 0.24, 0.12), (0.2, 0.15, 0.09), (0.6, 0.55, 0.45)),   # green tunic, brown hose
          ((0.45, 0.3, 0.1), (0.13, 0.13, 0.12), (0.25, 0.17, 0.1)),    # ochre tunic, grey hose
          ((0.16, 0.2, 0.28), (0.25, 0.2, 0.14), (0.15, 0.1, 0.07))]    # slate blue tunic


def townsman(i, at=(0, 0, 0)):
    c = import_mrman('Townsman%d' % i, height=[1.75, 1.72, 1.8][i % 3], at=at)
    p = c['part']
    hide(p.get('Eyewear', []))
    tc, hc, hair = TUNICS[i % 3]
    tun = M('tunic%d' % i, lambda: fabric('tunic%d' % i, tc))
    set_mat(p['Top'], tun)
    set_mat(p['Bottom'], M('hose%d' % i, lambda: fabric('hose%d' % i, hc)))
    set_mat(p['Shoes'], M('shoe%d' % i, lambda: leather('shoe%d' % i, (0.14, 0.09, 0.05))))
    if i % 3 == 0: hide(p.get('Beard', []))
    hair_tint(p.get('Hair', []) + p.get('Beard', []) + p.get('Moustache', []), hair)
    hips = bone_head(c, 'Hips')[0]; knee = bone_head(c, 'LeftLeg')[0]
    # tunic skirt to mid-thigh
    skirt(c, c['name'] + '_hem', tun, z_top=hips.z + 0.04, z_bottom=(hips.z + knee.z) / 2 - 0.02, flare=0.05, margin=0.022, rings=8)
    # leather belt
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.018, location=(hips.x, hips.y, hips.z + 0.06))
    bt = bpy.context.object; bt.data.materials.append(M('belt', lambda: leather('belt', (0.1, 0.06, 0.03)))); bpy.ops.object.shade_smooth()
    P = np.array([tuple(o.matrix_world @ v.co) for o in p['Top'] for v in o.data.vertices])
    sl = P[np.abs(P[:, 2] - bt.location.z) < 0.02]; sl = sl[np.abs(sl[:, 0] - hips.x) < 0.3]
    bt.scale = (np.abs(sl[:, 0] - hips.x).max() + 0.03, np.abs(sl[:, 1] - hips.y).max() + 0.03, 0.6)
    attach(bt, c, 'Hips')
    return c


def modern_man(at=(0, 0, 0)):
    c = import_mrman('ModernMan', height=1.78, at=at)
    p = c['part']
    hide(p.get('Eyewear', []) + p.get('Beard', []))
    set_mat(p['Top'], M('tshirt', lambda: fabric('tshirt', (0.3, 0.3, 0.27), rough=0.8)))
    jeans = M('jeans', lambda: fabric('jeans', (0.06, 0.11, 0.22), rough=0.75, scale=1400))
    set_mat(p['Bottom'], jeans)
    return c


# ======================================================================= TOWNSWOMAN
def _woman_texture():
    out = VID + '/tex/sasha_basecolor_medieval.png'
    if not os.path.exists(out):
        from PIL import Image
        import colorsys
        im = np.asarray(Image.open(DTEX + 'Sasha3_Coat_BaseColor.tga.png').convert('RGB')).astype(np.float32) / 255
        import numpy as _np
        r, g, b = im[..., 0], im[..., 1], im[..., 2]
        mx = im.max(-1); mn = im.min(-1); s = (mx - mn) / (mx + 1e-6)
        # pink / lilac / magenta (shoes, top, headband): b > g and r > g strongly
        pinkish = (r - g > 0.18) & (b - g > 0.05) & (s > 0.25)
        lilac = (b > g + 0.08) & (r > g + 0.05) & (mx > 0.6)
        mask = pinkish | lilac
        H_, W_ = mask.shape
        yy, xx = _np.mgrid[0:H_, 0:W_]
        # keep the face (lips) untouched: face island of the atlas, left-middle area
        face = (xx > 0.04 * W_) & (xx < 0.22 * W_) & (yy > 0.42 * H_) & (yy < 0.6 * H_)
        mask &= ~face
        lum = (0.3 * r + 0.59 * g + 0.11 * b)[..., None]
        brown = _np.array([0.32, 0.2, 0.11]) * (0.5 + lum)
        im2 = im.copy(); im2[mask] = brown[mask]
        os.makedirs(os.path.dirname(out), exist_ok=True)
        Image.fromarray((im2.clip(0, 1) * 255).astype(_np.uint8)).save(out)
    return out


def townswoman(at=(0, 0, 0)):
    c = import_dancer('Townswoman', height=1.66, at=at)
    body = c['meshes'][0]
    # the FBX has a few stray vertices with no skin weights (they stay at the origin): delete them
    bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
    dl = bm.verts.layers.deform.active
    loose = [v for v in bm.verts if dl is None or sum(v[dl].values()) < 1e-6]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS'); bm.to_mesh(body.data)
    bm.free()
    # brown shoes / no pink top in the texture
    tx = _woman_texture()
    for n in body.data.materials[0].node_tree.nodes:
        if n.type == 'TEX_IMAGE' and 'BaseColor' in n.image.name:
            n.image = bpy.data.images.load(tx, check_existing=True)
    dress = M('dress', lambda: fabric('dress', (0.3, 0.2, 0.13)))
    scarf = M('scarf', lambda: fabric('scarf', (0.2, 0.3, 0.36)))
    hips = bone_head(c, 'Hips')[0]; ank = bone_head(c, 'LeftFoot')[0]
    shz = bone_head(c, 'LeftArm')[0].z
    top = shell_groups(body, 'Woman_bodice', dress, ['Spine', 'Hips', 'Shoulder', 'LeftArm', 'RightArm', 'ForeArm', 'UpLeg'],
                       offset=0.009, extra=lambda w, n: w.z > hips.z - 0.12)
    c['meshes'].append(top)
    skirt(c, 'Woman_skirt', dress, z_top=hips.z + 0.04, z_bottom=ank.z + 0.03, flare=0.16, margin=0.03, rings=16)
    hb = bone_head(c, 'Head')[0]; ht = bone_head(c, 'HeadTop_End')[0]
    brow = hb.z + (ht.z - hb.z) * 0.62
    chin = hb.z - 0.01
    sc = head_scarf(c, body, scarf, hb, ht, brow, chin)
    c['meshes'].append(sc)
    return c


def head_scarf(c, body, mat, hb, ht, brow, chin):
    """a cloth hood fitted around the head + hair (every direction: outermost head vertex
    + 1.5 cm), open at the face, falling to the neck. Skinned to the head."""
    dom = dominant_groups(body); mw = body.matrix_world
    P = np.array([tuple(mw @ v.co) for i, v in enumerate(body.data.vertices) if 'Head' in dom[i]])
    ctr = np.array([hb.x, hb.y + 0.005, (brow + hb.z) / 2 + 0.02])
    D = P - ctr; R = np.linalg.norm(D, axis=1); U = D / R[:, None]
    nu, nv = 48, 28
    verts = []; grid = {}
    for i in range(nv + 1):
        th = math.pi * i / nv                        # 0 top .. pi bottom
        for j in range(nu):
            ph = 2 * math.pi * j / nu
            d = np.array([math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)])
            near = U @ d > math.cos(math.radians(14))
            r = (R[near].max() if near.any() else 0.09) + 0.015
            p = ctr + d * r
            # below the jaw the cloth drapes straight down to the neck instead of closing in
            if p[2] < chin - 0.02:
                continue
            grid[(i, j)] = len(verts); verts.append(p)
    faces = []
    for i in range(nv):
        for j in range(nu):
            q = [(i, j), (i, (j + 1) % nu), (i + 1, (j + 1) % nu), (i + 1, j)]
            if not all(k in grid for k in q): continue
            cen = np.mean([verts[grid[k]] for k in q], 0)
            # face opening: front, between chin and just above the brow
            if cen[1] < ctr[1] - 0.03 and chin - 0.03 < cen[2] < brow + 0.015 and abs(cen[0] - ctr[0]) < 0.075:
                continue
            faces.append(tuple(grid[k] for k in q))
    me = bpy.data.meshes.new('Woman_scarf'); o = bpy.data.objects.new('Woman_scarf', me)
    bpy.context.scene.collection.objects.link(o)
    used = sorted({i for f in faces for i in f}); remap = {old: new for new, old in enumerate(used)}
    verts = [verts[i] for i in used]; faces = [tuple(remap[i] for i in f) for f in faces]   # no loose vertices
    me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    for pl in me.polygons: pl.use_smooth = True
    me.materials.append(mat)
    g = o.vertex_groups.new(name=bone(c, 'Head')); g.add(list(range(len(verts))), 1.0, 'REPLACE')
    sm = o.modifiers.new('smooth', 'SMOOTH'); sm.iterations = 6; sm.factor = 0.6
    sol = o.modifiers.new('solid', 'SOLIDIFY'); sol.thickness = 0.004; sol.offset = 1
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = c['arm']
    with bpy.context.temp_override(object=o):
        bpy.ops.object.modifier_move_to_index(modifier='arm', index=0)
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 1
    return o
