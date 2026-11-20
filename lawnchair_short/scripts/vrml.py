"""Minimal VRML97 reader for the Yak42 (.wrl, 3ds Max export): Transform tree + textured IndexedFaceSets."""
import re, gzip, os, bpy
from mathutils import Matrix, Vector, Quaternion
TOK = re.compile(r'"[^"]*"|[\[\]{}]|[^\s,\[\]{}]+')
def load(path, texdir, name='jet'):
    raw = open(path, 'rb').read()
    if raw[:2] == b'\x1f\x8b': raw = gzip.decompress(raw)
    txt = re.sub(r'#[^\n]*', '', raw.decode('latin1'))
    t = TOK.findall(txt); n = len(t); pos = [0]; defs = {}
    def node():
        i = pos[0]; dname = None
        if t[i] == 'DEF': dname = t[i + 1]; i += 2
        if t[i] == 'USE': pos[0] = i + 2; return defs.get(t[i + 1])
        typ = t[i]; assert t[i + 1] == '{', (typ, t[i:i + 4]); i += 2; pos[0] = i
        nd = {'type': typ, 'name': dname}
        if dname: defs[dname] = nd
        while t[pos[0]] != '}':
            f = t[pos[0]]; pos[0] += 1
            if f == 'ROUTE': pos[0] += 3; continue
            if f in ('children',):
                nd[f] = nodes_list()
            elif f in ('appearance', 'material', 'texture', 'geometry', 'coord', 'texCoord', 'normal', 'color', 'textureTransform'):
                nx = t[pos[0]]
                if nx == 'NULL': nd[f] = None; pos[0] += 1
                elif nx == '[' or re.match(r'^[-+]?[\d.]', nx): nd[f] = values()
                else: nd[f] = node()
            else:
                nd[f] = values()
        pos[0] += 1; return nd
    def nodes_list():
        out = []
        if t[pos[0]] == '[':
            pos[0] += 1
            while t[pos[0]] != ']': out.append(node())
            pos[0] += 1
        else: out.append(node())
        return out
    def values():
        out = []
        if t[pos[0]] == '[':
            pos[0] += 1
            while t[pos[0]] != ']': out.append(t[pos[0]]); pos[0] += 1
            pos[0] += 1; return out
        # single-line field: read tokens until next identifier that is not numeric / string / bool
        while pos[0] < n:
            x = t[pos[0]]
            if x[0] == '"' or x in ('TRUE', 'FALSE') or re.match(r'^[-+]?[\d.]', x): out.append(x); pos[0] += 1
            else: break
        return out
    top = []
    while pos[0] < n:
        if t[pos[0]] == 'ROUTE': pos[0] += 4; continue
        top.append(node())
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    mats = {}
    def fl(v): return [float(x) for x in v]
    def build(nd, parent):
        if nd is None: return
        if nd['type'] in ('Transform', 'Group'):
            o = bpy.data.objects.new(nd['name'] or 'grp', None); bpy.context.scene.collection.objects.link(o); o.parent = parent
            M = Matrix.Identity(4)
            if 'translation' in nd: M = Matrix.Translation(fl(nd['translation'])) @ M
            R = Matrix.Identity(4); S = Matrix.Identity(4)
            if 'rotation' in nd:
                r = fl(nd['rotation']); R = Quaternion(Vector(r[:3]), r[3]).to_matrix().to_4x4() if Vector(r[:3]).length > 0 else R
            if 'scale' in nd:
                s = fl(nd['scale']); S = Matrix.Diagonal((*s, 1))
            if 'scaleOrientation' in nd:
                r = fl(nd['scaleOrientation']); SO = Quaternion(Vector(r[:3]), r[3]).to_matrix().to_4x4(); S = SO @ S @ SO.inverted()
            o.matrix_local = M @ R @ S
            for c in nd.get('children', []): build(c, o)
        elif nd['type'] == 'Shape':
            g = nd.get('geometry')
            if not g or g['type'] != 'IndexedFaceSet' or not g.get('coord'): return
            pts = fl(g['coord']['point']); verts = [pts[i:i + 3] for i in range(0, len(pts), 3)]
            def polys(key):
                out = []; cur = []
                for x in g.get(key, []):
                    x = int(x)
                    if x == -1:
                        out.append(cur); cur = []
                    else: cur.append(x)
                if cur: out.append(cur)
                return out
            faces = polys('coordIndex'); tfaces = polys('texCoordIndex')
            keep = [i for i, f in enumerate(faces) if len(f) >= 3 and len(set(f)) == len(f)]
            me = bpy.data.meshes.new((parent.name if parent else 'm')); me.from_pydata(verts, [], [faces[i] for i in keep])
            tc = g.get('texCoord')
            if tc:
                uv = fl(tc['point']); uvs = [uv[i:i + 2] for i in range(0, len(uv), 2)]
                if not tfaces: tfaces = faces
                layer = me.uv_layers.new(name='UVMap'); k = 0
                for pi, i in enumerate(keep):
                    for j in tfaces[i]:
                        layer.data[k].uv = uvs[j] if j < len(uvs) else (0, 0); k += 1
            me.update()
            ap = nd.get('appearance') or {}; tex = (ap.get('texture') or {}).get('url', [None])[0]
            mm = ap.get('material') or {}; col = tuple(fl(mm.get('diffuseColor', ['.8', '.8', '.8'])))
            key = (tex, col, mm.get('transparency', ['0'])[0])
            if key not in mats:
                m = bpy.data.materials.new((tex or 'col').strip('"')); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
                b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.35
                if tex:
                    p = os.path.join(texdir, tex.strip('"'))
                    if os.path.exists(p):
                        tn = m.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(p)
                        m.node_tree.links.new(tn.outputs[0], b.inputs['Base Color'])
                mats[key] = m
            me.materials.append(mats[key])
            for p in me.polygons: p.use_smooth = True
            o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent
    for nd in top:
        if nd and nd['type'] in ('Transform', 'Group', 'Shape'): build(nd, root)
    root.rotation_euler = (1.5708, 0, 0)     # VRML is Y-up
    return root
