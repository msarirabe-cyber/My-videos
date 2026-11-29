"""swing_short characters (reuses walmart_short/scripts/chars.py helpers).

    import sys; sys.path.insert(0, '<repo>/swing_short/scripts'); import chars
    root, arm, meshes = chars.make_idiot()          # Cool Man: red hooded jacket, jeans
    root, arm, meshes = chars.make_friend_teen(v)   # 0 = friend #1 (bet/bill), 1 = friend #3
    root, arm, meshes = chars.make_friend_girl()    # friend #2 (Dancer girl)
    root, arm, meshes = chars.make_worker()         # park worker (Dancer girl copy, hi-vis + cap)
    root, arm, meshes = chars.make_firefighter(v)   # 0 = A (holds swing), 1 = B (bolt cutter)
    root, arm, meshes = chars.make_medic(v)         # 0, 1 ambulance crew (Teen boy copies)

Each call imports a fresh copy, stands it at the origin facing -Y, feet on z=0,
no animation; bone names map with mocap/mocap.py.
"""
import os, sys, math, zipfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location('walmart_chars', os.path.join(REPO, 'walmart_short', 'scripts', 'chars.py'))
W = _ilu.module_from_spec(_spec); _spec.loader.exec_module(W)   # walmart helpers
sys.modules['walmart_chars'] = W
from walmart_chars import (_import, _normalize, _finish, _fabric, _tint_textured, _add_fabric_bump,
                   _relink_textures, _bsdf, _skin, _hair, _points, _bone, _parent_to_bone,
                   _dominant_group, _girl_hair, _split_head, _assign_by_category, SKINS, HAIRS)

FF_ZIP = os.path.join(REPO, 'assets/characters/firefighter/source/firefighter.zip')
FF_TEX = os.path.join(REPO, 'assets/characters/firefighter/textures')
FF_DIR = os.path.expanduser('~/work/ff')
FF = os.path.join(FF_DIR, 'FireFighter_textures.fbx')


# ---------------------------------------------------------------- the idiot
def make_idiot():
    """Cool Man 1.80 m. NOTE: the model has no arms/legs under his coat and
    jeans, so t-shirt + shorts is impossible without building body parts;
    he wears his hooded jacket recoloured dark red + blue jeans + brown boots."""
    import bpy
    root, arm, meshes, new = _import(W.COOL)
    root.name = 'Idiot'
    keep = []
    for o in meshes:
        mn = o.data.materials[0].name if o.data.materials else ''
        if 'Glasses' in mn:
            bpy.data.objects.remove(o, do_unlink=True); continue
        keep.append(o)
        m = o.data.materials[0].copy(); o.data.materials[0] = m
        if 'Outfit_Top' in mn:
            glove = o.data.materials[0].copy(); glove.name = 'IdiotGloves'   # original dark leather
            _tint_textured(m, (0.36, 0.035, 0.03), rough=0.9); _add_fabric_bump(m, 900); m.name = 'IdiotJacket'
            _split_gloves(o, glove)
        elif 'Outfit_Bottom' in mn:
            _tint_textured(m, (0.06, 0.12, 0.26), rough=0.8); m.name = 'IdiotJeans'
        elif 'Footwear' in mn:
            _tint_textured(m, (0.11, 0.06, 0.03), rough=0.55)
    _normalize(root, arm, keep, 1.80)
    # long coat -> waist-length jacket: drop the skirt below the belt so it can
    # never cut through the bucket seat (and reads as a casual jacket)
    hipz = (arm.matrix_world @ arm.data.bones[_bone(arm, 'Hips')].head_local).z
    for o in keep:
        if o.data.materials and o.data.materials[0].name == 'IdiotJacket':
            _cut_below(o, hipz + 0.07)
    return _finish(root, arm, keep)


def _cut_below(o, z):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    mw = o.matrix_world
    gl = [i for i, m in enumerate(o.data.materials) if m and m.name == 'IdiotGloves']
    kill = [f for f in bm.faces if f.material_index not in gl and (mw @ f.calc_center_median()).z < z]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(o.data); bm.free(); o.data.update()


def _split_gloves(o, glove_mat):
    """Cool Man's fingerless gloves are loose parts of the jacket mesh: give them
    their own (original dark) material so only the jacket is recoloured"""
    me = o.data
    comp = W._components(me)
    mw = np.array(o.matrix_world)
    co = np.array([v.co for v in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]
    zmin, zmax = co[:, 2].min(), co[:, 2].max()
    groups = {}
    for i, c in enumerate(comp):
        groups.setdefault(c, []).append(i)
    width = co[:, 0].max() - co[:, 0].min()
    glove_v = set()
    for c, vs in groups.items():
        p = co[vs]; ctr = p.mean(0)
        # gloves: at the very ends of the A-posed arms (outer 12% of the width)
        if abs(ctr[0] - (co[:, 0].max() + co[:, 0].min()) / 2) > 0.38 * width:
            glove_v.update(vs)
    me.materials.append(glove_mat)
    gi = len(me.materials) - 1
    for p in me.polygons:
        if p.vertices[0] in glove_v:
            p.material_index = gi


# ---------------------------------------------------------------- Teen boy copies
TEEN = [  # name, shirt, pants, shoes, hair, skin, height
    ('Friend1', (0.20, 0.26, 0.11), (0.10, 0.09, 0.08), (0.75, 0.74, 0.70), HAIRS[1], SKINS[3], 1.81),
    ('Friend3', (0.62, 0.42, 0.06), (0.30, 0.25, 0.17), (0.02, 0.02, 0.02), HAIRS[3], SKINS[1], 1.84),
]
MEDIC = [  # navy EMT shirt/pants, black shoes
    ('Medic0', (0.03, 0.05, 0.12), (0.02, 0.025, 0.05), (0.01, 0.01, 0.01), HAIRS[0], SKINS[4], 1.80),
    ('Medic1', (0.03, 0.05, 0.12), (0.02, 0.025, 0.05), (0.01, 0.01, 0.01), HAIRS[1], SKINS[2], 1.83),
]


def _teen(look):
    name, shirt, pants, shoes, hair, skin, height = look
    root, arm, meshes, new = _import(W.TEEN)
    root.name = name
    _relink_textures(meshes, os.path.join(REPO, 'assets/characters/teen_boy/textures'))
    for o in meshes:
        mn = o.data.materials[0].name.split('.')[0] if o.data.materials else ''
        m = o.data.materials[0].copy(); o.data.materials[0] = m
        if mn == 'outfit_top':          # plain fabric: the printed logo must not show
            o.data.materials[0] = _fabric(f'{name}Shirt', shirt, 0.85)
        elif mn == 'outfit_bottom':
            _tint_textured(m, pants, rough=0.8)
        elif mn == 'outfit_shoes':
            _tint_textured(m, shoes, rough=0.4)
        elif mn == 'haircut':
            _tint_textured(m, hair, rough=0.5)
        elif mn in ('AvatarBody', 'AvatarHead'):
            _tint_textured(m, skin, rough=0.5)
    _normalize(root, arm, meshes, height)
    return _finish(root, arm, meshes)


def make_friend_teen(variant=0):
    return _teen(TEEN[int(variant) % len(TEEN)])


def make_medic(variant=0):
    return _teen(MEDIC[int(variant) % len(MEDIC)])


# ---------------------------------------------------------------- Dancer girl copies
def _girl(name, height, skin_c, hair_c, top_c, pants_c, shoe_c, top_mat=None, hsv=(0.5, 0.8, 1.0)):
    import bpy
    root, arm, meshes, new = _import(W.GIRL)
    root.name = name
    body = meshes[0]
    _normalize(root, arm, [body], height)
    dom = _dominant_group(body)
    me = body.data

    def cls(g):
        g = g.replace('mixamorig:', '')
        if g in ('Head', 'HeadTop_End', 'Neck'):
            return 'head'
        if 'Hand' in g:
            return 'hand'
        if g.endswith(('UpLeg', 'Leg')) or g == 'Hips':
            return 'leg'
        if 'Foot' in g or 'Toe' in g:
            return 'foot'
        return 'torso'
    head_v = [i for i, g in enumerate(dom) if cls(g) == 'head']
    eye_v, goggle_v = _girl_eyes_goggles(body, arm)
    hair_of = _girl_hair(body, head_v)
    for i in eye_v:
        hair_of[i] = 'eyeball'
    geo = _split_head(body, head_v, arm, 'mixamorig:Head')
    for i in head_v:
        if hair_of.get(i) is False and geo[i]:
            hair_of[i] = True
    cats = []
    for p in me.polygons:
        cnt = {}
        for i in p.vertices:
            c = cls(dom[i]); cnt[c] = cnt.get(c, 0) + 1
        c = max(cnt, key=cnt.get)
        if c == 'head':
            hv = [hair_of.get(i, False) for i in p.vertices]
            if 'eyeball' in hv:
                cats.append(6); continue
            cats.append(5 if 'eye' in hv else (2 if sum(h is True for h in hv) * 2 > len(hv) else 0))
        elif c == 'hand':
            cats.append(0)
        elif c == 'leg':
            cats.append(3)
        elif c == 'foot':
            cats.append(4)
        else:
            cats.append(1)
    m_skin = _skin(f'Skin{name}', skin_c)
    m_top = top_mat or _fabric(f'Top{name}', top_c, 0.85)
    m_hair = _hair(f'Hair{name}', hair_c)
    m_pants = _fabric(f'Pants{name}', pants_c, 0.8)
    m_shoe, _ = _bsdf(f'Shoes{name}', shoe_c, 0.35, spec=0.5)
    m_eye, _ = _bsdf(f'Eye{name}', (0.03, 0.02, 0.012), 0.15)
    # head/hair/eyes/hands: the model's own painted texture (Sasha3) - no seams
    m_tex = _sasha_mat(f'Head{name}', hsv)
    cats = [0 if c in (0, 2, 5, 6) else c for c in cats]
    _assign_by_category(body, cats, [m_tex, m_top, m_hair, m_pants, m_shoe, m_eye])
    _delete_verts(body, goggle_v)
    return root, arm, body


def make_friend_girl():
    """friend #2: light-blue top, black trousers, white sneakers, dark brown hair"""
    root, arm, body = _girl('Friend2', 1.67, SKINS[0], (0.05, 0.028, 0.015),
                            (0.25, 0.45, 0.70), (0.015, 0.015, 0.018), (0.80, 0.80, 0.78), hsv=(0.5, 0.75, 1.0))
    return _finish(root, arm, [body])


def make_worker():
    """park worker: Dancer girl copy (different skin/hair from friend #2),
    hi-vis yellow-green top with reflective bands, dark green work trousers,
    black boots, dark green work cap"""
    import bpy
    root, arm, body = _girl('Worker', 1.70, SKINS[3], (0.07, 0.04, 0.02),
                            (0.55, 0.80, 0.02), (0.04, 0.07, 0.04), (0.012, 0.012, 0.013), hsv=(0.49, 0.9, 0.72))
    top = [m for m in body.data.materials if m.name.startswith('TopWorker')][0]
    _reflective_bands(top, arm)
    b = [n for n in top.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    b.inputs['Emission Strength'].default_value = 0.0
    # fit the cap over the whole head (skin + hair) but ignore the ponytail:
    # only points within 11 cm (horizontally) of the head bone's axis
    hb = arm.matrix_world @ arm.data.bones['mixamorig:Head'].head_local
    mw = np.array(body.matrix_world)
    co = np.array([v.co for v in body.data.vertices]) @ mw[:3, :3].T + mw[:3, 3]
    hv = sorted({v for p in body.data.polygons if p.material_index in (0, 2) for v in p.vertices})
    hp = co[hv]
    hp = hp[(hp[:, 2] > hb.z + 0.03) & (np.hypot(hp[:, 0] - hb.x, hp[:, 1] - hb.y + 0.035) < 0.115)]
    cap = _ball_cap(arm, hp, 'mixamorig:Head', (0.05, 0.09, 0.05))
    _clear_under_cap(body, cap[0], mat_index=0)
    return _finish(root, arm, [body], cap)


def _ball_cap(arm, p, head_bone, color):
    """baseball/work cap: a dome fitted over the skull + a curved front brim"""
    import bpy, bmesh
    top = p[:, 2].max()
    cx, cy = (p[:, 0].max() + p[:, 0].min()) / 2, (p[:, 1].max() + p[:, 1].min()) / 2
    rx = (p[:, 0].max() - p[:, 0].min()) / 2; ry = (p[:, 1].max() - p[:, 1].min()) / 2
    # skull radius from the upper head points only
    up = p[p[:, 2] > top - 0.6 * rx]
    rx = (up[:, 0].max() - up[:, 0].min()) / 2 + 0.014
    ry = (up[:, 1].max() - up[:, 1].min()) / 2 + 0.014
    rz = rx * 0.95
    zc = top - rz + 0.006                      # dome top just above the hair
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=1.0)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.12], context='VERTS')
    for v in bm.verts:
        v.co.x *= rx; v.co.y *= ry; v.co.z *= rz
    me = bpy.data.meshes.new('CapDome'); bm.to_mesh(me); bm.free()
    dome = bpy.data.objects.new('CapDome', me); bpy.context.scene.collection.objects.link(dome)
    dome.location = (cx, cy, zc)
    sol = dome.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.004; sol.offset = 1
    dome.modifiers.new('sub', 'SUBSURF').levels = 1
    # brim: flattened half-ellipse at the front (-Y), slight downward curve
    bm = bmesh.new()
    n = 24; L = 0.075; Wd = rx * 1.05
    outer = [(math.cos(math.pi * i / n) * Wd, -math.sin(math.pi * i / n) * L) for i in range(n + 1)]
    inner = [(math.cos(math.pi * i / n) * Wd, -math.sin(math.pi * i / n) * 0.004) for i in range(n + 1)]
    vo = [bm.verts.new((x, y - ry * 0.80, -0.012 * (x / Wd) ** 2 - 0.10 * abs(y))) for x, y in outer]
    vi = [bm.verts.new((x, y - ry * 0.80, -0.012 * (x / Wd) ** 2)) for x, y in inner]
    for i in range(n):
        bm.faces.new((vi[i], vo[i], vo[i + 1], vi[i + 1]))
    me = bpy.data.meshes.new('CapBrim'); bm.to_mesh(me); bm.free()
    brim = bpy.data.objects.new('CapBrim', me); bpy.context.scene.collection.objects.link(brim)
    brim.location = (cx, cy, zc - rz * 0.12 + 0.004)
    sol = brim.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.005
    bv = brim.modifiers.new('bev', 'BEVEL'); bv.width = 0.0015; bv.segments = 2
    mat = _fabric('WorkCap', color, 0.85, scale=700)
    for o in (dome, brim):
        o.data.materials.append(mat)
        for f in o.data.polygons:
            f.use_smooth = True
    bpy.context.view_layer.update()
    for o in (dome, brim):
        _parent_to_bone(o, arm, head_bone)
    return [dome, brim]


def _clear_under_cap(body, dome, mat_index):
    """delete head faces (hair strands) above the cap's rim that are not the
    face: everything over the rim line within the dome's footprint (+2 cm)"""
    import bmesh
    from mathutils import Vector
    me = dome.data
    mw = dome.matrix_world
    pts = [mw @ v.co for v in me.vertices]
    zr = min(p.z for p in pts) + 0.004
    cx = sum(p.x for p in pts) / len(pts); cy = sum(p.y for p in pts) / len(pts)
    rx = (max(p.x for p in pts) - min(p.x for p in pts)) / 2 + 0.02
    ry = (max(p.y for p in pts) - min(p.y for p in pts)) / 2 + 0.02
    bm = bmesh.new(); bm.from_mesh(body.data)
    bw = body.matrix_world; kill = []
    for f in bm.faces:
        if f.material_index != mat_index:
            continue
        c = bw @ f.calc_center_median()
        if c.z > zr and ((c.x - cx) / rx) ** 2 + ((c.y - cy) / ry) ** 2 < 1.0:
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(body.data); bm.free(); body.data.update()
    return len(kill)


def _clear_inside(body, objs, mat_index, margin=0.004):
    """delete faces of material `mat_index` whose centre is inside any of objs"""
    import bpy, bmesh
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    trees = []
    for o in objs:
        e = o.evaluated_get(dg)
        trees.append((BVHTree.FromObject(e, dg), e.matrix_world.inverted(), e.matrix_world))
    bm = bmesh.new(); bm.from_mesh(body.data)
    mw = body.matrix_world; kill = []
    for f in bm.faces:
        if f.material_index != mat_index:
            continue
        for v in list(f.verts) + [None]:
            pw = mw @ (v.co if v is not None else f.calc_center_median())
            inside = False
            for t, inv, ow in trees:
                pl = inv @ pw
                hit = t.find_nearest(pl)
                if hit[0] is not None and (pl - hit[0]).dot(hit[1]) < margin:
                    # inside a closed convex-ish shell if behind the nearest face
                    hits = 0
                    from mathutils import Vector
                    d = Vector((0.0, 0.0, 1.0)); o = pl.copy()
                    for _ in range(8):
                        h = t.ray_cast(o, d)
                        if h[0] is None:
                            break
                        hits += 1; o = h[0] + d * 1e-4
                    if hits % 2 == 1 or (pl - hit[0]).length < margin:
                        inside = True; break
            if inside:
                kill.append(f); break
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(body.data); bm.free(); body.data.update()
    return len(kill)


def _sasha_mat(name, hsv):
    import bpy
    m, b = _bsdf(name, (1, 1, 1), 0.5, spec=0.35)
    nt = m.node_tree; N = nt.nodes; L = nt.links
    tex = N.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(os.path.join(REPO, 'assets/characters/dancer_girl/textures/Sasha3_Coat_BaseColor.tga.png'), check_existing=True)
    hs = N.new('ShaderNodeHueSaturation')
    hs.inputs['Hue'].default_value, hs.inputs['Saturation'].default_value, hs.inputs['Value'].default_value = hsv
    L.new(tex.outputs['Color'], hs.inputs['Color']); L.new(hs.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Subsurface Weight'].default_value = 0.1
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.4, 0.25)
    b.inputs['Subsurface Scale'].default_value = 0.01
    return m


def _girl_eyes_goggles(body, arm):
    """Dancer girl: the two flat eye plates (~4.5 cm wide, 97 verts) and the
    aviator goggles parked on her head (a 20 cm band + lenses + rivets)."""
    me = body.data
    comp = W._components(me)
    mw = np.array(body.matrix_world)
    co = np.array([v.co for v in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]
    hb = np.array(arm.matrix_world @ arm.data.bones['mixamorig:Head'].head_local)
    groups = {}
    for i, c in enumerate(comp):
        groups.setdefault(c, []).append(i)
    eyes, gog = [], []
    for c, vs in groups.items():
        if len(vs) > 2000:
            continue
        p = co[vs]; ext = p.max(0) - p.min(0); rel = p.mean(0) - hb
        if 60 < len(vs) < 200 and ext[1] < 0.02 and 0.03 < ext[0] < 0.06 and 0.05 < rel[2] < 0.13:
            eyes += vs
        elif rel[2] > 0.17 and rel[1] < -0.03 and len(vs) < 400:
            gog += vs
    return eyes, gog


def _eyeball_mat(name, body, eye_v):
    """white sclera, brown iris, black pupil - centred on each eye plate"""
    import bpy
    co = np.array([body.data.vertices[i].co for i in eye_v])
    ex = float(np.abs(co[:, 0]).mean()); ez = float(co[:, 2].mean())
    w = float(co[:, 0].max() - co[:, 0].min()) / 2
    m, b = _bsdf(name, (0.85, 0.83, 0.80), 0.12, spec=0.8)
    nt = m.node_tree; N = nt.nodes; L = nt.links
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Object'], sep.inputs['Vector'])
    ax = N.new('ShaderNodeMath'); ax.operation = 'ABSOLUTE'; L.new(sep.outputs['X'], ax.inputs[0])
    dx = N.new('ShaderNodeMath'); dx.operation = 'SUBTRACT'; L.new(ax.outputs[0], dx.inputs[0]); dx.inputs[1].default_value = ex
    dz = N.new('ShaderNodeMath'); dz.operation = 'SUBTRACT'; L.new(sep.outputs['Z'], dz.inputs[0]); dz.inputs[1].default_value = ez
    comb = N.new('ShaderNodeCombineXYZ'); L.new(dx.outputs[0], comb.inputs['X']); L.new(dz.outputs[0], comb.inputs['Y'])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(comb.outputs['Vector'], ln.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); L.new(ln.outputs['Value'], ramp.inputs['Fac'])
    cr = ramp.color_ramp; cr.interpolation = 'EASE'
    r_iris = 0.42 * w / (abs(ex) * 2 + 1e-6)          # ramp works on Fac = distance / 1 (object units)
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.005, 0.004, 0.004, 1)
    cr.elements[1].position = 1.0; cr.elements[1].color = (0.85, 0.83, 0.80, 1)
    # scale distance into 0..1 over the eye radius
    sc = N.new('ShaderNodeMath'); sc.operation = 'DIVIDE'; L.new(ln.outputs['Value'], sc.inputs[0]); sc.inputs[1].default_value = w
    L.new(sc.outputs[0], ramp.inputs['Fac'])
    e1 = cr.elements.new(0.16); e1.color = (0.005, 0.004, 0.004, 1)
    e2 = cr.elements.new(0.20); e2.color = (0.10, 0.05, 0.02, 1)
    e3 = cr.elements.new(0.40); e3.color = (0.16, 0.08, 0.03, 1)
    e4 = cr.elements.new(0.45); e4.color = (0.85, 0.83, 0.80, 1)
    L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m


def _delete_verts(obj, vs):
    import bmesh
    if not vs:
        return
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in vs], context='VERTS')
    bm.to_mesh(obj.data); bm.free(); obj.data.update()


def _points_of(obj, polys):
    mw = np.array(obj.matrix_world)
    vs = sorted({v for i in polys for v in obj.data.polygons[i].vertices})
    co = np.array([obj.data.vertices[i].co for i in vs])
    return co @ mw[:3, :3].T + mw[:3, 3]


def _reflective_bands(mat, arm):
    """two horizontal silver bands around the torso (object-space z)"""
    nt = mat.node_tree; N = nt.nodes; L = nt.links
    b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]
    base = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs['Vector'])
    # Dancer girl object space is in her own units: measure chest/waist band heights at runtime
    zs = []
    import bpy
    sp = arm.data.bones['mixamorig:Spine1'].head_local; sp2 = arm.data.bones['mixamorig:Spine2'].head_local
    obj = [o for o in bpy.data.objects if o.type == 'MESH' and o.find_armature() == arm][0]
    inv = obj.matrix_world.inverted() @ arm.matrix_world
    z1 = (inv @ sp).z; z2 = (inv @ sp2).z
    span = abs(z2 - z1)
    mix_prev = base
    for zc in (z1 - span * 0.1, z2 + span * 0.55):
        lo = N.new('ShaderNodeMath'); lo.operation = 'GREATER_THAN'; lo.inputs[1].default_value = zc - span * 0.12
        hi = N.new('ShaderNodeMath'); hi.operation = 'LESS_THAN'; hi.inputs[1].default_value = zc + span * 0.12
        L.new(sep.outputs['Z'], lo.inputs[0]); L.new(sep.outputs['Z'], hi.inputs[0])
        mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
        L.new(lo.outputs[0], mul.inputs[0]); L.new(hi.outputs[0], mul.inputs[1])
        mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        L.new(mul.outputs[0], mix.inputs['Factor'])
        if mix_prev is not None:
            L.new(mix_prev, mix.inputs['A'])
        mix.inputs['B'].default_value = (0.62, 0.63, 0.65, 1)
        mix_prev = mix.outputs['Result']
    L.new(mix_prev, b.inputs['Base Color'])


# ---------------------------------------------------------------- firefighters
FF_LOOKS = [  # gear tint (multiplies the texture), height
    ((1.0, 1.0, 1.0), 1.84),         # A: original tan turnout gear, yellow helmet
    ((0.22, 0.21, 0.20), 1.79),      # B: dark charcoal gear
]


def _ff_file():
    if not os.path.exists(FF):
        os.makedirs(FF_DIR, exist_ok=True)
        with zipfile.ZipFile(FF_ZIP) as z:
            z.extract('FireFighter_textures.fbx', FF_DIR)
    return FF


def make_firefighter(variant=0):
    import bpy
    v = int(variant)
    tint, height = FF_LOOKS[v % len(FF_LOOKS)]
    root, arm, meshes, new = _import(_ff_file())
    root.name = f'Firefighter{"AB"[v % 2]}'
    _relink_textures(meshes, FF_TEX)
    for o in meshes:
        m = o.data.materials[0].copy(); o.data.materials[0] = m
        if v % 2:
            nt = m.node_tree
            b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
            if b.inputs['Base Color'].links:
                src = b.inputs['Base Color'].links[0].from_socket
                mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
                mix.inputs['Factor'].default_value = 1.0
                nt.links.new(src, mix.inputs['A']); mix.inputs['B'].default_value = (*tint, 1)
                nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    _normalize(root, arm, meshes, height)
    return _finish(root, arm, meshes)


MAKERS = {
    'idiot': lambda v=0: make_idiot(),
    'friend1': lambda v=0: make_friend_teen(0),
    'friend2': lambda v=0: make_friend_girl(),
    'friend3': lambda v=0: make_friend_teen(1),
    'worker': lambda v=0: make_worker(),
    'ffA': lambda v=0: make_firefighter(0),
    'ffB': lambda v=0: make_firefighter(1),
    'medic0': lambda v=0: make_medic(0),
    'medic1': lambda v=0: make_medic(1),
}
