"""Real assets for the liquidity short: repo models (CC BY) + Poly Haven (CC0).

ASSETS dir layout (made by fetch_assets.sh):
  ph/models/<id>/<id>.gltf, ph/textures/<id>/<id>_{Diffuse,nor_gl,Rough}.jpg, ph/hdri/*.hdr
  repo/Jungle_Trees.usdz, repo/Old_Apartment_Building.usdz, repo/Manhattan.usdz
"""
import bpy, math, os
from mathutils import Vector, Matrix
import liq_scene as L

ASSETS = None


def set_root(d):
    global ASSETS
    ASSETS = d


# ------------------------------------------------------------ materials
_tm = {}


def tex_mat(tid, scale=1.0, tint=None, rough=None, hsv=None):
    key = (tid, scale, tint, hsv)
    if key in _tm:
        return _tm[key]
    d = os.path.join(ASSETS, 'ph', 'textures', tid)
    m = bpy.data.materials.new(f'tx_{tid}'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

    def img(kind, non_color=False):
        p = os.path.join(d, f'{tid}_{kind}.jpg')
        if not os.path.exists(p):
            return None
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(p, check_existing=True)
        n.projection = 'BOX'; n.projection_blend = 0.2
        if non_color:
            n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
        return n
    dif = img('Diffuse')
    if dif:
        if tint:
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1.0; mix.inputs[7].default_value = (*tint, 1)
            nt.links.new(dif.outputs['Color'], mix.inputs[6]); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
        elif hsv:
            hs = nt.nodes.new('ShaderNodeHueSaturation')
            hs.inputs['Hue'].default_value, hs.inputs['Saturation'].default_value, hs.inputs['Value'].default_value = hsv
            nt.links.new(dif.outputs['Color'], hs.inputs['Color']); nt.links.new(hs.outputs['Color'], b.inputs['Base Color'])
        else:
            nt.links.new(dif.outputs['Color'], b.inputs['Base Color'])
    r = img('Rough', True)
    if r and rough is None:
        nt.links.new(r.outputs['Color'], b.inputs['Roughness'])
    elif rough is not None:
        b.inputs['Roughness'].default_value = rough
    n = img('nor_gl', True)
    if n:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6
        nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    _tm[key] = m
    return m


def world_hdri(strength=0.9, rot_deg=0):
    scn = bpy.context.scene
    w = bpy.data.worlds.new('hdri'); scn.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(os.path.join(ASSETS, 'ph', 'hdri', 'qwantani_noon_puresky_2k.hdr'))
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot_deg))
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(40), math.radians(8), math.radians(25)))
    sun = bpy.context.object; sun.name = 'Sun'; sun.data.energy = 3.0; sun.data.angle = math.radians(1.0)
    sun.data.color = (1.0, 0.96, 0.9)
    return sun


# ------------------------------------------------------------ importing
def _bounds(objs):
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in objs:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c); mn = Vector(map(min, mn, p)); mx = Vector(map(max, mx, p))
    return mn, mx


def import_asset(path, name, keep=None, drop=None, flip_v=None):
    """import gltf/usdz, return (root empty, meshes). keep: substrings of mesh names to keep."""
    before = set(bpy.data.objects)
    if path.endswith('.usdz') or path.endswith('.usdc'):
        bpy.ops.wm.usd_import(filepath=path)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    if keep:
        for o in list(new):
            if o.type == 'MESH' and not any(k in o.name for k in keep):
                new.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    if drop:
        for o in list(new):
            if o.type == 'MESH' and any(k in o.name for k in drop):
                new.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    if 'Old_Apartment' in path:  # its full-facade 'glass' shell renders as a black mirror: drop it
        for o in list(new):
            if o.type == 'MESH' and any(m and m.name.startswith('glass') for m in o.data.materials):
                new.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    meshes = [o for o in new if o.type == 'MESH']
    if flip_v is None:
        flip_v = 'Old_Apartment' in path
    if 'Old_Apartment' in path:  # imported normals point inward: clear custom normals, recalc outward
        for o in meshes:
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
            try:
                bpy.ops.mesh.customdata_custom_splitnormals_clear()
            except Exception:
                pass
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.mesh.remove_doubles(threshold=0.001)   # coincident back-to-back faces -> one face
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
            import bmesh as _bm
            bm = _bm.new(); bm.from_mesh(o.data); seen = {}; kill = []
            for f in bm.faces:
                k = tuple(sorted(v.index for v in f.verts))
                if k in seen: kill.append(f)
                else: seen[k] = f
            _bm.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free()
            print('apt dedupe', o.name, len(kill))
    if 'Old_Apartment' in path:  # repaint: its wall tile is near-black; lift it to a warm light plaster
        for o in meshes:
            for m in o.data.materials:
                if m and m.name.startswith('Material') and not m.get('repainted'):
                    m['repainted'] = 1; nt = m.node_tree; b = nt.nodes['Principled BSDF']
                    l = [l for l in b.inputs['Base Color'].links]
                    if l:
                        src = l[0].from_socket; nt.links.remove(l[0])
                        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = 2.6
                        hs.inputs['Saturation'].default_value = 0.8
                        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'SCREEN'
                        mix.inputs['Factor'].default_value = 0.35; mix.inputs[7].default_value = (0.75, 0.62, 0.5, 1)
                        nt.links.new(src, hs.inputs['Color']); nt.links.new(hs.outputs['Color'], mix.inputs[6])
                        nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    if path.endswith('.usdz'):  # usdz textures: load them from an extracted copy of the archive
        import zipfile
        xd = path[:-5] + '_x'
        if not os.path.isdir(xd):
            zipfile.ZipFile(path).extractall(xd)
        files = {}
        for r, _, fs in os.walk(xd):
            for f in fs:
                files[f] = os.path.join(r, f)
        for o in meshes:
            for m in o.data.materials:
                if m and m.use_nodes:
                    for n in m.node_tree.nodes:
                        if n.type == 'TEX_IMAGE' and n.image:
                            bn = os.path.basename(n.image.filepath) or n.image.name
                            if bn in files:
                                cs = n.image.colorspace_settings.name
                                n.image = bpy.data.images.load(files[bn], check_existing=True)
                                n.image.colorspace_settings.name = cs
    for o in meshes:  # USD import: point UV Map nodes at the mesh's real UV layer
        if not o.data.uv_layers:
            continue
        uv = o.data.uv_layers[0].name
        for m in o.data.materials:
            if m and m.use_nodes:
                nt = m.node_tree
                for n in list(nt.nodes):
                    if n.type == 'UVMAP':
                        n.uv_map = uv
                        if flip_v and not n.get('flipped'):
                            n['flipped'] = 1
                            mp = nt.nodes.new('ShaderNodeMapping')
                            mp.inputs['Scale'].default_value = (1, -1, 1); mp.inputs['Location'].default_value = (0, 1, 0)
                            for l in list(n.outputs['UV'].links):
                                to = l.to_socket; nt.links.remove(l); nt.links.new(mp.outputs['Vector'], to)
                            nt.links.new(n.outputs['UV'], mp.inputs['Vector'])
    root = bpy.data.objects.new(name, None); L.link(root)
    for o in meshes:
        mw = o.matrix_world.copy(); o.parent = root; o.matrix_world = mw
    for o in new:
        if o.type != 'MESH' and o.name in bpy.data.objects and o is not root:
            if not o.children:
                bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
    return root, meshes


def place(root, meshes, at, height=None, length=None, width=None, scale=None, rot_z=0.0, center=True):
    """scale (uniform) and move so the asset's bottom-center sits at `at`."""
    mn, mx = _bounds(meshes); size = mx - mn
    if scale is None:
        if height: scale = height / size.z
        elif length: scale = length / max(size.x, size.y)
        elif width: scale = width / size.x
        else: scale = 1.0
    c = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)) if center else Vector((0, 0, mn.z))
    for o in meshes:
        mw = o.matrix_world.copy()
        o.matrix_world = Matrix.Translation(-c) @ mw
    root.scale = (scale,) * 3; root.rotation_euler = (0, 0, rot_z); root.location = at
    bpy.context.view_layer.update()
    return root


def ph(mid, at, name=None, keep=None, drop=None, **kw):
    r, ms = import_asset(os.path.join(ASSETS, 'ph', 'models', mid, f'{mid}.gltf'), name or mid, keep, drop)
    place(r, ms, at, **kw)
    return r, ms


def repo(fname, at, name=None, keep=None, **kw):
    r, ms = import_asset(os.path.join(ASSETS, 'repo', fname), name or fname, keep)
    place(r, ms, at, **kw)
    return r, ms


def palm(name, at, height=9.0, idx=3, rot_z=0.0):
    r, ms = repo('Jungle_Trees.usdz', at, name, keep=[f'Palm_Tree_{idx}_'], height=height, rot_z=rot_z)
    return r


def bottom_z(meshes):
    return _bounds(meshes)[0].z


def top_z(meshes):
    return _bounds(meshes)[1].z
