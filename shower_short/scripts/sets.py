"""Set loaders for the shower short. Each load_*() imports one model into the
current scene, scaled to metres, floor at z=0, everything under one root empty
(returned). Move/rotate the root to place the set."""
import bpy, os, zipfile, numpy as np
from mathutils import Vector

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS = os.path.join(REPO, "assets")
TEX = os.path.join(REPO, "shower_short", "tex")


def _extract(usdz, name):
    """unzip the USDZ textures to a stable folder (Blender's own temp copy vanishes)"""
    d = os.path.join(TEX, name)
    if not os.path.isdir(d):
        os.makedirs(d)
        with zipfile.ZipFile(usdz) as z:
            for n in z.namelist():
                if not n.endswith(".usdc"):
                    with open(os.path.join(d, os.path.basename(n)), "wb") as f:
                        f.write(z.read(n))
    return d


def _import(path, name):
    before = set(bpy.data.objects); imgs = set(bpy.data.images); mats = set(bpy.data.materials)
    if path.endswith(".usdz"):
        d = _extract(path, name)
        bpy.ops.wm.usd_import(filepath=path)
        for im in bpy.data.images:
            if im not in imgs and im.filepath:
                p = os.path.join(d, os.path.basename(im.filepath))
                if os.path.exists(p):
                    im.filepath = p; im.reload()
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    newm = [m for m in bpy.data.materials if m not in mats]
    for o in new:
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    new = [o for o in new if o.name in bpy.data.objects.keys() or True]
    new = [o for o in bpy.data.objects if o not in before]
    return new, newm


def bounds(objs):
    pts = []
    for o in objs:
        if o.type != 'MESH' or not len(o.data.vertices): continue
        co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
        mw = np.array(o.matrix_world)
        pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])
    p = np.concatenate(pts)
    return p.min(0), p.max(0)


def _root(new, name, scale, origin=None, floor=None, rot_z=0.0):
    """parent everything under one empty; origin = model-space point (in model units,
    after import) that becomes the root's (0,0,0)."""
    bpy.context.view_layer.update()
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    tops = [o for o in new if o.parent is None or o.parent not in new]
    mn, mx = bounds(new)
    if origin is None:
        origin = ((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2])
    if floor is not None:
        origin = (origin[0], origin[1], floor)
    root.location = origin
    bpy.context.view_layer.update()
    for o in tops:
        mw = o.matrix_world.copy(); o.parent = root; o.matrix_world = mw
    bpy.context.view_layer.update()
    root.location = (0, 0, 0); root.scale = (scale,) * 3; root.rotation_euler = (0, 0, rot_z)
    bpy.context.view_layer.update()
    root["meshes"] = [o.name for o in new if o.type == 'MESH']
    return root


def meshes(root):
    return [o for o in root.children_recursive if o.type == 'MESH']


def find(root, key):
    """mesh objects under root whose name starts with key"""
    return [o for o in meshes(root) if o.name.split('.')[0] == key or o.name == key or o.name.startswith(key)]


def _bsdf(m):
    if not m.use_nodes: return None
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED': return n
    return None


def _opaque(m):
    b = _bsdf(m)
    if not b: return
    a = b.inputs['Alpha']
    for l in list(a.links): m.node_tree.links.remove(l)
    a.default_value = 1.0
    m.blend_method = 'OPAQUE'


def _glass(m, color=(0.8, 0.9, 0.95), alpha=0.25, rough=0.05):
    b = _bsdf(m)
    if not b: return
    for k in ('Base Color', 'Alpha', 'Roughness'):
        for l in list(b.inputs[k].links): m.node_tree.links.remove(l)
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Alpha'].default_value = alpha
    b.inputs['Roughness'].default_value = rough
    m.blend_method = 'BLEND'


def _plain(m, color, rough=0.5, metallic=0.0):
    b = _bsdf(m)
    if not b: return
    for k in ('Base Color', 'Alpha'):
        for l in list(b.inputs[k].links): m.node_tree.links.remove(l)
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Alpha'].default_value = 1.0
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic
    m.blend_method = 'OPAQUE'


def _names(objs):
    out = set()
    for o in objs:
        try: out.add(o.name)
        except ReferenceError: pass
    return out


def _by_mat(new, matname):
    return [o for o in new if o.type == 'MESH' and o.data.materials and o.data.materials[0]
            and o.data.materials[0].name.split('.')[0] == matname]


# ---------------------------------------------------------------- living room
def load_living_room():
    """8.2 x 5.4 m open set (no ceiling, walls only on -Y (brick, TV) and +Y... see notes).
    root origin = centre of the footprint, floor z=0."""
    new, mats = _import(os.path.join(ASSETS, "buildings/living_room/Living_Room.usdz"), "living_room")
    for m in mats:
        _opaque(m)
        n = m.name.split('.')[0]
        if n == 'lambert12SG':              # TV: the screen showed a real streaming-service page
            _plain(m, (0.01, 0.012, 0.016), rough=0.15)
        if n in ('lambert28SG', 'lambert29SG', 'lambert30SG', 'lambert31SG'):
            pass
    dead = [o for mn_ in ('lambert28SG', 'lambert29SG', 'lambert30SG', 'lambert31SG')   # real film posters
            for o in _by_mat(new, mn_)]
    new = [o for o in new if o not in dead]
    for o in dead:
        bpy.data.objects.remove(o, do_unlink=True)
    root = _root(new, "living_room", 0.01)
    names = {'tv': 'lambert12SG', 'tv_stand': 'lambert16SG', 'sofa': 'lambert9SG', 'armchair': 'lambert11SG',
             'coffee_table': 'lambert10SG', 'rug': 'lambert15SG', 'painting': 'lambert18SG',
             'side_table': 'lambert22SG', 'railing': 'Gradelambert1SG', 'walls': 'Chairlambert5SG',
             'floor': 'lambert21SG', 'deck_chairs': 'Chairlambert4SG'}
    for k, v in names.items():
        root[k] = [o.name for o in _by_mat(new, v)]
    return root


# ---------------------------------------------------------------- apartment
def load_apartment():
    new, mats = _import(os.path.join(ASSETS, "buildings/modern_apartment_interior/Modern_apartment_interior.usdz"), "apartment")
    for m in mats:
        b = _bsdf(m)
        if not b: continue
        n = m.name.split('.')[0]
        if b.inputs['Roughness'].default_value < 0.35:
            b.inputs['Roughness'].default_value = 0.45
    # 'material_1' meshes are black back-face duplicates of every surface: remove them
    for o in _by_mat(new, 'material_1'):
        bpy.data.objects.remove(o, do_unlink=True)
    new = [o for o in new if o.name in bpy.data.objects and bpy.data.objects[o.name] == o] if False else \
          [o for o in bpy.data.objects if o in set(bpy.data.objects) and o.name in _names(new)]
    floor = [o for o in _by_mat(new, 'auto_35')][0]
    fz = bounds([floor])[0][2]
    root = _root(new, "apartment", 0.011, origin=(0.0, 0.0, fz))
    return root


# ---------------------------------------------------------------- bathroom
def _dedupe_faces(objs, dist=2e-5):
    """weld vertices and delete coincident duplicate faces (they self-shadow black in Cycles)"""
    import bmesh
    for o in objs:
        if o.type != 'MESH': continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
        seen = {}; kill = []
        for f in bm.faces:
            k = frozenset(v.index for v in f.verts)
            if k in seen: kill.append(f)
            else: seen[k] = f
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='FACES')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data); bm.free(); o.data.update()


def _one_sided(m):
    nt = m.node_tree
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    if not out.inputs['Surface'].links: return
    src = out.inputs['Surface'].links[0].from_socket
    geo = nt.nodes.new('ShaderNodeNewGeometry'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(geo.outputs['Backfacing'], mix.inputs[0])
    nt.links.new(src, mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    m.use_backface_culling = True


def _fix_normals(objs, angle=0.6):
    """drop broken custom normals, recalc outward, smooth below `angle` rad"""
    import bmesh
    for o in objs:
        if o.type != 'MESH': continue
        me = o.data
        for an in ('custom_normal',):
            if an in me.attributes: me.attributes.remove(me.attributes[an])
        bm = bmesh.new(); bm.from_mesh(me)
        for e in bm.edges:
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(3.14) < angle
        for f in bm.faces: f.smooth = True
        bm.to_mesh(me); bm.free(); me.update()


def _join(objs, name):
    objs = [o for o in objs if o.type == 'MESH']
    if not objs: return None
    if len(objs) > 1:
        with bpy.context.temp_override(active_object=objs[0], selected_objects=objs,
                                       selected_editable_objects=objs, object=objs[0]):
            bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


def _top_group(o):
    p = o
    while p.parent and not p.name.startswith('group_'):
        p = p.parent
    return p.name if p.name.startswith('group_') else None


def _chain(o):
    out = []; p = o
    while p.parent:
        out.append(p.parent.name); p = p.parent
    return out


BATH_SCALE = 0.9


def load_bathroom(frost_top=1.45):
    """Bathroom, interior 2.0 x 3.0 m, ceiling 2.53 m. Root origin = room centre, floor z=0.
    +Y end = shower (behind a glass wall at y=0.60), -Y end = vanity + mirror, toilet on the -X wall,
    door in the +X wall (pivot empty root['door'], rotate its Z: + opens outward (+X), - inward).
    frost_top: glass is frosted from the floor up to this height (m); None = clear glass."""
    import collections
    new, mats = _import(os.path.join(ASSETS, "buildings/bathroom_interior/scene.gltf"), "bathroom")
    bpy.context.view_layer.update()
    # spec-gloss import leaves IOR=1000 on everything (mirror-like walls): reset
    for m in mats:
        b = _bsdf(m)
        if not b: continue
        b.inputs['IOR'].default_value = 1.45
        b.inputs['Specular Tint'].default_value = (1, 1, 1, 1)
        b.inputs['Roughness'].default_value = max(b.inputs['Roughness'].default_value, 0.25)
        n = m.name
        if n == 'Mirror':
            b.inputs['Base Color'].default_value = (0.9, 0.9, 0.9, 1); b.inputs['Metallic'].default_value = 1.0
            b.inputs['Roughness'].default_value = 0.02
        elif n in ('Silver', 'chrome_blurry', 'Material_79'):
            b.inputs['Base Color'].default_value = (0.75, 0.75, 0.76, 1); b.inputs['Metallic'].default_value = 1.0
            b.inputs['Roughness'].default_value = 0.22
        elif n.startswith('DOURADO') or n.startswith('8bcf'):
            b.inputs['Metallic'].default_value = 0.8; b.inputs['Roughness'].default_value = 0.3
        elif n in ('Glass_Pure', 'vidro_difusor'):
            _glass(m, alpha=0.12, rough=0.05)
    # SketchUp export: most faces exist twice, coincident, with the front material on one copy
    # ('Material2*') and the back material on the other ('Material3*') -> z-fighting. Keep one
    # copy per pair: the one with the "real" finish (mirror > ceramic/metal/tiles > plain greys).
    def pri(o):
        m = o.data.materials[0] if o.data.materials else None
        n = m.name if m else ''
        if n == 'Mirror': return 10
        if n.startswith('Glass') or n.startswith('vidro'): return 8
        if n in ('Cream_Ceramic', 'CoolGray1', 'Silver', 'chrome_blurry'): return 6
        if m and any(nd.type == 'TEX_IMAGE' for nd in m.node_tree.nodes): return 5
        if n.startswith('edge_color'): return 0
        if n == 'Gray8': return 1
        if n in ('Gray7', 'material', 'Material_2_0'): return 2
        return 3
    twins = collections.defaultdict(list)
    for o in new:
        if o.type == 'MESH' and len(o.data.vertices):
            lo, hi = bounds([o])
            twins[(len(o.data.vertices), tuple(np.round(lo, 3)), tuple(np.round(hi, 3)))].append(o)
    dead = set()
    for k, v in twins.items():
        if len(v) < 2: continue
        v.sort(key=lambda o: (-pri(o), o.name))
        for o in v[1:]:
            dead.add(o.name)
    for n in dead:
        bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    new = [o for o in bpy.data.objects if o.name in _names(new) and o.name not in dead]
    # light panels
    lm = bpy.data.materials.new("bath_light"); lm.use_nodes = True
    lb = _bsdf(lm); lb.inputs['Emission Color'].default_value = (1.0, 0.86, 0.68, 1)
    lb.inputs['Emission Strength'].default_value = 6.0
    G = collections.defaultdict(list)
    for o in new:
        if o.type != 'MESH': continue
        ch = _chain(o)
        if any(c.startswith('V-Ray_Rectangle_Light') for c in ch):
            o.data.materials.clear(); o.data.materials.append(lm)
            G['bath_lights'].append(o); continue
        g = _top_group(o)
        if g is None:
            g = 'misc_' + (ch[0] if ch else 'x')
            for c in ch[:3]:
                if c.startswith('Obj_000003') or c.startswith('Componente_21') or c.startswith('instance_2'):
                    g = 'misc_plants'
        G[g].append(o)
    glass = sorted(G.pop('group_102'), key=lambda o: bounds([o])[0][0])
    parts = {}
    for g, objs in G.items():
        parts[g] = _join(objs, "bath_" + g)
    parts['glass_fixed'], parts['glass_door'] = glass
    glass[0].name = "bath_glass_fixed"; glass[1].name = "bath_glass_door"
    new = [o for o in bpy.data.objects if o.name in _names(new)]
    _dedupe_faces(new)
    root = _root(new, "bathroom", BATH_SCALE, origin=(3.675, 3.675, 0.003))
    S = BATH_SCALE
    # door pivot (hinge on the +Y edge of the leaf)
    piv = bpy.data.objects.new("bath_door", None); bpy.context.scene.collection.objects.link(piv)
    piv.parent = root; piv.location = (1.152 / 1.0, 0.301, 0.0)
    bpy.context.view_layer.update()
    for g in ('group_97', 'group_98', 'misc__0'):
        o = parts.get(g)
        if o:
            mw = o.matrix_world.copy(); o.parent = piv; o.matrix_world = mw
    # shower door pivot (hinge at the +X wall)
    sp = bpy.data.objects.new("bath_shower_door", None); bpy.context.scene.collection.objects.link(sp)
    sp.parent = root; sp.location = (1.109, 0.670, 0.0)
    bpy.context.view_layer.update()
    mw = glass[1].matrix_world.copy(); glass[1].parent = sp; glass[1].matrix_world = mw
    if frost_top is not None:
        fm = bpy.data.materials.new("bath_glass_frosted"); fm.use_nodes = True
        nt = fm.node_tree; b = _bsdf(fm)
        b.inputs['Base Color'].default_value = (0.86, 0.9, 0.92, 1); b.inputs['Roughness'].default_value = 0.55
        geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        ramp = nt.nodes.new('ShaderNodeMapRange')
        ramp.inputs['From Min'].default_value = frost_top - 0.04; ramp.inputs['From Max'].default_value = frost_top + 0.04
        ramp.inputs['To Min'].default_value = 0.88; ramp.inputs['To Max'].default_value = 0.10
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
        out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
        nt.links.new(geo.outputs['Position'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ramp.inputs['Value'])
        nt.links.new(ramp.outputs['Result'], mix.inputs[0])
        nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(b.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])
        fm.blend_method = 'BLEND'
        for o in glass:
            o.data.materials.clear(); o.data.materials.append(fm)
    names = {'door': piv, 'shower_door': sp, 'glass_fixed': glass[0], 'glass_door': glass[1],
             'door_leaf': parts.get('group_97'), 'door_handle': parts.get('group_98'),
             'shell': parts.get('group_3'), 'roof_slab': parts.get('group_41'), 'ceiling': parts.get('group_1'),
             'shower_head': parts.get('group_85'), 'towel_bar': parts.get('group_0'),
             'mirror': parts.get('group_14'), 'lights': parts.get('bath_lights'),
             'wall_px_tiles': parts.get('group_20'), 'wall_mx_tiles': parts.get('group_17'),
             'door_niche': parts.get('group_91'), 'door_frame_wall': parts.get('group_94')}
    for k, v in names.items():
        if v: root[k] = v.name
    return root


# ---------------------------------------------------------------- house
HOUSE_SCALE = 0.012


def load_house():
    """Two-storey suburban house shell. Root origin = footprint centre, ground z=0.
    Front (porch + door) faces +X. root['door'] = front door leaf (origin at hinge;
    imported ~63 deg open outward; rotation_euler.z = root['door_closed_rz'] closes it)."""
    import math, bmesh
    new, mats = _import(os.path.join(ASSETS, "buildings/suburban_house/Suburban_House.usdz"), "house")
    for m in mats:
        if 'Glass' in m.name:
            _glass(m, color=(0.55, 0.65, 0.75), alpha=0.35, rough=0.05)
        else:
            _opaque(m)
    root = _root(new, "house", HOUSE_SCALE, rot_z=-math.radians(11.627))
    misc = [o for o in new if o.type == 'MESH' and 'Misc' in o.name][0]
    try:
        M = misc.matrix_world
        bm = bmesh.new(); bm.from_mesh(misc.data)
        lo = (3.66, -0.36, 1.40); hi = (4.64, 0.20, 3.46)
        def inside(v):
            p = M @ v.co
            return all(lo[i] <= p[i] <= hi[i] for i in range(3))
        sel = [f for f in bm.faces if all(inside(v) for v in f.verts) and any((M @ v.co).x > 3.9 for v in f.verts)]
        if sel:
            idx = {f.index for f in sel}
            bm.free()
            me2 = misc.data.copy()
            door = bpy.data.objects.new("house_door", me2); bpy.context.scene.collection.objects.link(door)
            door.parent = misc.parent; door.matrix_world = M.copy()
            for me, keep in ((misc.data, False), (me2, True)):
                b = bmesh.new(); b.from_mesh(me)
                kill = [f for f in b.faces if (f.index in idx) != keep]
                bmesh.ops.delete(b, geom=kill, context='FACES'); b.to_mesh(me); b.free()
            # move origin to the hinge
            bpy.context.view_layer.update()
            hinge = Vector((3.71, -0.30, 1.40))
            local = door.matrix_world.inverted() @ hinge
            for v in me2.vertices: v.co -= local
            mw = door.matrix_world.copy(); mw.translation = hinge
            door.matrix_world = mw
            bpy.context.view_layer.update()
            root['door'] = door.name
            root['door_closed_rz'] = door.rotation_euler.z + math.radians(63.4)
    except Exception as e:
        print("house door split failed:", e)
    for k in ('Roof', 'Siding', 'Glass', 'Misc', 'Inside'):
        root[k.lower()] = [o.name for o in new if o.type == 'MESH' and k in o.name]
    return root


# ---------------------------------------------------------------- police car
def load_police_car():
    """Crown-Vic style patrol car, 5.4 m long, nose toward -Y, wheels on z=0.
    Root origin = centre of the footprint. Markings are generic ("POLICE", "911", "507")."""
    new, mats = _import(os.path.join(ASSETS, "vehicles/police_car_modern/Police_car.usdz"), "police_car")
    for m in mats:
        n = m.name.split('.')[0]
        if n in ('body', 'wheel', 'brake', 'roof_lights'):
            _opaque(m)
        if n == 'glass':
            _glass(m, color=(0.05, 0.06, 0.07), alpha=0.45, rough=0.03)
    root = _root(new, "police_car", 5.4 / 6.705)
    root.scale = (0.01 * 5.4 / 6.705,) * 3
    bpy.context.view_layer.update()
    for k in ('Body', 'Wheel_Ft_L', 'Wheel_Ft_R', 'Wheel_Bk_L', 'Wheel_Bk_R', 'Roof_light_bar', 'roof_lights',
              'windows_glass', 'interior'):
        hit = [o.name for o in new if o.type == 'MESH' and k in o.name and 'Brake' not in o.name]
        if hit: root[k.lower()] = hit[0]
    return root
