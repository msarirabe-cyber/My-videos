"""Convert the Yak42 VRML (assets/vehicles/yak42/source/yak42.zip -> Yak42.wrl, gzip) into a .blend.
Blender 4.2 no longer ships the X3D/VRML importer, so this is a minimal VRML97 reader: Transform
(translation/rotation/scale/center, children), Shape, Material (diffuseColor, transparency), ImageTexture,
IndexedFaceSet (coord, coordIndex, texCoord, texCoordIndex), DEF/USE. VRML is Y-up -> Blender Z-up.
Livery: the textures carry airline lettering, so the fuselage/tail/wings get a plain generic livery
(white top, grey belly, a blue cheat line) instead of their textures (asset note: no real airline name).
usage: python wrl2blend.py -- in.wrl out.blend"""
import bpy, re, sys, math, os
from mathutils import Matrix, Vector

src, dst = sys.argv[sys.argv.index('--') + 1:][:2]
txt = open(src, encoding='latin-1').read()
txt = re.sub(r'#[^\n]*', '', txt)
TOK = re.findall(r'"[^"]*"|[\[\]{}]|[^\s,\[\]{}]+', txt)
pos = 0
def peek(): return TOK[pos] if pos < len(TOK) else None
def nxt():
    global pos; t = TOK[pos]; pos += 1; return t
DEFS = {}

def read_mf():
    """[ numbers ] or a single value -> list of floats/strings"""
    if peek() == '[':
        nxt(); out = []
        while peek() != ']': out.append(nxt())
        nxt(); return out
    return [nxt()]

def read_node():
    t = nxt()
    if t == 'USE': return DEFS[nxt()]
    name = None
    if t == 'DEF': name = nxt(); t = nxt()
    node = {'type': t, 'f': {}}
    if name: DEFS[name] = node
    assert nxt() == '{', t
    while peek() != '}':
        k = nxt()
        if k in ('children',):
            if peek() == '[':
                nxt(); ch = []
                while peek() != ']': ch.append(read_node())
                nxt()
            else: ch = [read_node()]
            node['f'][k] = ch
        elif k in ('appearance', 'material', 'texture', 'geometry', 'coord', 'texCoord', 'normal', 'color', 'textureTransform') and peek() != '[':
            node['f'][k] = read_node()
        elif k in ('ROUTE',):
            nxt(); nxt(); nxt()
        else:
            v = read_mf() if peek() == '[' else None
            if v is None:   # SF values: read numbers until next key-looking token
                v = []
                while peek() not in ('}',) and (re.match(r'^[-+0-9.eE]+$', peek()) or peek() in ('TRUE', 'FALSE') or peek().startswith('"')) :
                    v.append(nxt())
                    if v[-1] in ('TRUE', 'FALSE') or v[-1].startswith('"'): break
            node['f'][k] = v
    nxt(); return node

roots = []
while pos < len(TOK):
    t = peek()
    if t in ('ROUTE',): nxt(); nxt(); nxt(); nxt(); continue
    try: roots.append(read_node())
    except Exception as e: print('stop parse', e, pos); break

bpy.ops.wm.read_factory_settings(use_empty=True)
TEXDIR = os.path.dirname(src)
LIVERY = {'fuzel': 'body', 'kil': 'tail', 'krilo_left': 'wing', 'krilo_right': 'wing', 'kil_rul': 'tail', 'gor_oper': 'wing', 'color_top': 'body', 'color_boot': 'belly'}
mats = {}
def plain(kind):
    if kind in mats: return mats[kind]
    m = bpy.data.materials.new('yak_' + kind); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    col = {'body': (0.92, 0.93, 0.95), 'tail': (0.15, 0.3, 0.65), 'wing': (0.7, 0.72, 0.75), 'belly': (0.6, 0.62, 0.65)}[kind]
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.35
    mats[kind] = m; return m

def material(app):
    if app is None: return plain('wing')
    mt = app['f'].get('material'); tx = app['f'].get('texture')
    if tx is not None:
        url = tx['f'].get('url', ['""'])[0].strip('"')
        stem = os.path.splitext(url)[0]
        if stem in LIVERY: return plain(LIVERY[stem])
        key = 'tex_' + url
        if key not in mats:
            m = bpy.data.materials.new('yak_' + stem); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
            ti = m.node_tree.nodes.new('ShaderNodeTexImage'); p = os.path.join(TEXDIR, url)
            if os.path.exists(p): ti.image = bpy.data.images.load(p); ti.interpolation = 'Closest'; m.node_tree.links.new(ti.outputs[0], b.inputs['Base Color'])
            mats[key] = m
        return mats[key]
    if mt is not None:
        dc = [float(x) for x in mt['f'].get('diffuseColor', ['0.6', '0.6', '0.6'])]; tr = float(mt['f'].get('transparency', ['0'])[0])
        key = 'col_%s_%g' % (dc, tr)
        if key not in mats:
            m = bpy.data.materials.new('yak_col'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
            b.inputs['Base Color'].default_value = (*dc, 1)
            if tr > 0.05: b.inputs['Base Color'].default_value = (0.1, 0.15, 0.2, 1); b.inputs['Roughness'].default_value = 0.05
            mats[key] = m
        return mats[key]
    return plain('wing')

def tf(node):
    f = node['f']
    T = Matrix.Translation([float(x) for x in f.get('translation', [0, 0, 0])])
    r = [float(x) for x in f.get('rotation', [0, 0, 1, 0])]
    R = Matrix.Rotation(r[3], 4, Vector(r[:3]).normalized() if Vector(r[:3]).length > 0 else Vector((0, 0, 1)))
    s = [float(x) for x in f.get('scale', [1, 1, 1])]
    C = Matrix.Translation([float(x) for x in f.get('center', [0, 0, 0])])
    return T @ C @ R @ Matrix.Diagonal((*s, 1)) @ C.inverted()

count = [0]
def build(node, M):
    t = node['type']
    if t in ('Transform', 'Group'):
        Mi = M @ tf(node) if t == 'Transform' else M
        for c in node['f'].get('children', []): build(c, Mi)
    elif t == 'Shape':
        g = node['f'].get('geometry')
        if not g or g['type'] != 'IndexedFaceSet': return
        P = [float(x) for x in g['f']['coord']['f']['point']]; P = [Vector(P[i:i + 3]) for i in range(0, len(P), 3)]
        ci = [int(x) for x in g['f'].get('coordIndex', [])]
        faces = []; cur = []
        for i in ci:
            if i < 0:
                if len(cur) >= 3: faces.append(cur)
                cur = []
            else: cur.append(i)
        if len(cur) >= 3: faces.append(cur)
        Y2Z = Matrix.Rotation(math.radians(90), 4, 'X')
        me = bpy.data.meshes.new('yak'); me.from_pydata([(Y2Z @ M @ p)[:] for p in P], [], faces)
        tc = g['f'].get('texCoord')
        if tc is not None:
            UV = [float(x) for x in tc['f']['point']]; UV = [(UV[i], UV[i + 1]) for i in range(0, len(UV), 2)]
            ti = [int(x) for x in g['f'].get('texCoordIndex', [])] or ci
            seq = [i for i in ti if i >= 0]
            uvl = me.uv_layers.new(name='UVMap'); k = 0
            for li in range(len(me.loops)):
                if k < len(seq) and seq[k] < len(UV): uvl.data[li].uv = UV[seq[k]]
                k += 1
        me.validate(); me.materials.append(material(node['f'].get('appearance')))
        o = bpy.data.objects.new('yak_part', me); bpy.context.scene.collection.objects.link(o); count[0] += 1
        for p in me.polygons: p.use_smooth = True

for r in roots: build(r, Matrix())
print('PARTS', count[0])
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=dst)
os._exit(0)
