"""Sets for the Invisible Statue short.

HALL  : "Throne room - Medieval Fantasy Challenge" (assets/, CC BY) emptied of its
        figures/throne/benches and re-surfaced as an elegant Italian auction hall
        (marble floor, cream plaster, red velvet, gold), Poly Haven chairs,
        chandeliers, frames, plants.
APART : "Modern apartment interior" (assets/, CC BY); coffee table + armchair
        removed to leave the empty square on the rug. Placed far away (x+200).
"""
import bpy, bmesh, math, os, numpy as np
from mathutils import Vector, Matrix

REPO = '/home/user/My-videos/'
PH = REPO + 'invisible_short/polyhaven/'
HALL_S = 0.6 * 0.01          # cm -> m, then shrink the giant hall to 60 %
APT_OFF = Vector((200.0, 0.0, 0.0))


# ---------------------------------------------------------------- helpers
def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c


def move_to(objs, c):
    for o in objs:
        for u in list(o.users_collection):
            u.objects.unlink(o)
        c.objects.link(o)


def pbr(name, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, sheen=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if coat: b.inputs['Coat Weight'].default_value = coat
    return m


def tex_mat(name, tex, scale=1.0, tint=None, rough_mul=1.0, coat=0.0, box=True, bump=1.0):
    """Poly Haven texture set, box-projected in object space (scale = tiles per m)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    d = PH + 'tex/' + tex + '/'
    def img(suffix, cs):
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(d + f'{tex}_{suffix}_1k.jpg', check_existing=True)
        n.image.colorspace_settings.name = cs
        if box:
            n.projection = 'BOX'; n.projection_blend = 0.25
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
        return n
    dif = img('diff', 'sRGB')
    out = dif.outputs['Color']
    if tint:
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = 1.0; mx.inputs[7].default_value = (*tint, 1)
        nt.links.new(out, mx.inputs[6]); out = mx.outputs[2]
    nt.links.new(out, b.inputs['Base Color'])
    r = img('rough', 'Non-Color')
    if rough_mul != 1.0:
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = rough_mul
        nt.links.new(r.outputs['Color'], mm.inputs[0]); nt.links.new(mm.outputs[0], b.inputs['Roughness'])
    else:
        nt.links.new(r.outputs['Color'], b.inputs['Roughness'])
    n = img('nor_gl', 'Non-Color'); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = bump
    nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    if coat: b.inputs['Coat Weight'].default_value = coat
    return m


def import_ph(aid, c, loc=(0, 0, 0), rot_z=0.0, scale=1.0, name=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=PH + f'{aid}/{aid}_1k.gltf')
    new = [o for o in bpy.data.objects if o not in before]
    move_to(new, c)
    root = bpy.data.objects.new(name or aid, None); c.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rot_z); root.scale = (scale,) * 3
    return root, new


def dup_ph(root, c, loc, rot_z=0.0, name=None):
    """Linked duplicate of an imported Poly Haven hierarchy."""
    nr = bpy.data.objects.new(name or root.name + '_d', None); c.objects.link(nr)
    for ch in root.children:
        o = ch.copy(); c.objects.link(o); o.parent = nr
    nr.location = loc; nr.rotation_euler = (0, 0, rot_z); nr.scale = root.scale
    return nr


def bounds(objs):
    bpy.context.view_layer.update()
    pts = []
    for o in objs:
        if o.type == 'MESH':
            pts += [o.matrix_world @ Vector(cn) for cn in o.bound_box]
    a = np.array(pts)
    return a.min(0), a.max(0)


def hier_meshes(root):
    out = []
    def rec(o):
        if o.type == 'MESH': out.append(o)
        for c in o.children: rec(c)
    rec(root)
    return out


# ---------------------------------------------------------------- HALL
def _classify_faces(obj, img, mats):
    """Re-surface a palette-textured low-poly mesh by the texture colour under
    each face: cream walls -> plaster, red -> velvet red, gold -> gold metal,
    horizontal faces at floor level -> marble tiles."""
    me = obj.data
    W, H = img.size
    pix = np.array(img.pixels[:]).reshape(H, W, 4)[:, :, :3]
    uv = me.uv_layers.active.data
    mw = obj.matrix_world; nmw = mw.to_3x3().inverted().transposed()
    slots = {}
    for k, m in mats.items():
        me.materials.append(m); slots[k] = len(me.materials) - 1
    for p in me.polygons:
        us = np.array([uv[li].uv for li in p.loop_indices]).mean(0)
        c = pix[int(np.clip(us[1], 0, 0.999) * H), int((us[0] % 1.0) * W)]
        z = (mw @ p.center)[2]
        n = (nmw @ p.normal).normalized()
        r, g, b = c
        if n.z > 0.9 and z < 0.05:
            k = 'carpet' if (r > 0.35 and g < 0.2) else 'floor'
        elif r > 0.4 and g < 0.22 and b < 0.22:
            k = 'red'
        elif r > 0.55 and g > 0.4 and b < 0.25:
            k = 'gold'
        elif n.z > 0.9 and z < 1.0:
            k = 'stone'
        else:
            k = 'plaster'
        p.material_index = slots[k]


def _loose_parts(bm):
    seen = set(); parts = []
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        if v.index in seen: continue
        stack = [v]; part = []; seen.add(v.index)
        while stack:
            a = stack.pop(); part.append(a)
            for e in a.link_edges:
                w = e.other_vert(a)
                if w.index not in seen:
                    seen.add(w.index); stack.append(w)
        parts.append(part)
    return parts


def _strip_parts(o):
    """Remove the medieval benches/tables in the nave and the throne-set on the dais."""
    bm = bmesh.new(); bm.from_mesh(o.data); mw = o.matrix_world
    kill = []
    for part in _loose_parts(bm):
        ps = np.array([mw @ q.co for q in part]); mn, mx = ps.min(0), ps.max(0); sz = mx - mn
        nave = abs((mn[0] + mx[0]) / 2) < 7.5 and -12.5 < mn[1] and mx[1] < 4.9 and mx[2] < 1.3 and sz[2] > 0.08
        dais = abs((mn[0] + mx[0]) / 2) < 3.5 and 4.5 < mn[1] and mx[1] < 9.5 and mn[2] > 0.15 and mx[2] < 2.6 and max(sz[0], sz[1]) < 2.5
        small = abs((mn[0] + mx[0]) / 2) < 7.5 and mx[1] < 10 and mx[2] < 2.6 and max(sz) < 0.6
        if nave or dais or small:
            kill += part
    if kill:
        bmesh.ops.delete(bm, geom=list(set(kill)), context='VERTS'); bm.to_mesh(o.data)
    bm.free()


def build_hall():
    c = coll('HALL')
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=REPO + 'assets/buildings/throne_room/Throne_room.usdz', scale=HALL_S)
    new = [o for o in bpy.data.objects if o not in before]
    move_to(new, c)
    keep = {'Object_14', 'Object_15', 'Object_16', 'Object_17'}
    meshes = []
    for o in new:
        if o.type == 'MESH':
            if o.name not in keep:
                bpy.data.objects.remove(o, do_unlink=True)
            else:
                meshes.append(o)
    bpy.context.view_layer.update()
    for o in meshes:
        _strip_parts(o)
    img = next(i for i in bpy.data.images if i.name.startswith('Material__225'))
    k = meshes[0].matrix_world.to_scale()[0]  # object space -> metres
    mats = {
        'floor': tex_mat('hall_marble_floor', 'marble_01', 0.35 * k, tint=(0.95, 0.93, 0.88), rough_mul=0.25, coat=0.4),
        'stone': tex_mat('hall_marble_steps', 'marble_01', 0.6 * k, tint=(0.92, 0.9, 0.85), rough_mul=0.5),
        'plaster': tex_mat('hall_plaster', 'plastered_wall_02', 0.35 * k, tint=(0.85, 0.76, 0.62)),
        'red': tex_mat('hall_velvet', 'velour_velvet', 1.2 * k, tint=(0.16, 0.01, 0.014)),
        'carpet': tex_mat('hall_carpet', 'velour_velvet', 1.5 * k, tint=(0.12, 0.006, 0.009)),
        'gold': pbr('hall_gold', (0.83, 0.6, 0.25), 0.3, 1.0),
    }
    for o in meshes:
        o.data.materials.clear()
        _classify_faces(o, img, mats)
    lo, hi = bounds(meshes)
    return dict(coll=c, meshes=meshes, lo=lo, hi=hi)


def seat_rows(c, front_y, rows=4, per_side=3, aisle=1.3, dx=0.62, dy=1.05, x0=0.0):
    """Rows of Poly Haven dining chairs facing +Y with a centre aisle."""
    src, objs = import_ph('dining_chair_02', c, name='chair_src')
    lo, hi = bounds(objs)
    s = 0.92 / (hi[2] - lo[2])
    src.scale = (s, s, s); bpy.context.view_layer.update()
    lo, hi = bounds(objs)
    # chair model faces -Y? compute facing from backrest: back is the tall side
    chairs = []
    for r in range(rows):
        for side in (-1, 1):
            for i in range(per_side):
                x = x0 + side * (aisle / 2 + 0.3 + i * dx)
                y = front_y - r * dy
                ch = dup_ph(src, c, (x, y, 0), math.pi, name=f'chair_{r}_{side}_{i}')
                chairs.append(ch)
    src.hide_render = True
    for o in objs: o.hide_render = True; o.hide_viewport = True
    # seat top height + seat centre offset (model space, scaled)
    best = None
    for o in objs:
        mw = o.matrix_world
        for p in o.data.polygons:
            n = (mw.to_3x3() @ p.normal).normalized()
            z = (mw @ p.center).z
            if n.z > 0.8 and 0.3 < z - lo[2] < 0.6 and (best is None or z > best[0]):
                best = (z, mw @ p.center)
    seat_z = best[0] - lo[2]
    seat_off = Vector((best[1].x - src.location.x, best[1].y - src.location.y, 0))
    return chairs, dict(src=src, seat_z=seat_z, seat_off=seat_off)


def chandeliers(c, pts, z):
    src, objs = import_ph('Chandelier_01', c, name='chand_src')
    lo, hi = bounds(objs)
    s = 1.3 / (hi[2] - lo[2])
    src.scale = (s,) * 3
    out = []
    for i, (x, y) in enumerate(pts):
        d = dup_ph(src, c, (x, y, z), 0, name=f'chandelier_{i}')
        out.append(d)
        bpy.ops.object.light_add(type='POINT', location=(x, y, z + 0.35))
        L = bpy.context.object; L.data.energy = 180; L.data.color = (1.0, 0.82, 0.6); L.data.shadow_soft_size = 0.4
        move_to([L], c)
    for o in objs: o.hide_render = True; o.hide_viewport = True
    return out


# ---------------------------------------------------------------- APARTMENT
def build_apartment():
    c = coll('APART')
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=REPO + 'assets/buildings/modern_apartment_interior/Modern_apartment_interior.usdz', scale=0.01)
    new = [o for o in bpy.data.objects if o not in before]
    move_to(new, c)
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == 'MESH']
    # owner: no couch (sofa + its armchair = one object)
    for nm in ('Material3.010',):
        o = bpy.data.objects.get(nm)
        if o:
            meshes.remove(o); new.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    # two coincident copies of the room shell: keep one
    sh = bpy.data.objects.get('Material2')
    if sh:
        meshes.remove(sh); new.remove(sh); bpy.data.objects.remove(sh, do_unlink=True)
    # the export doubles every face back-to-back (Cycles then shadows the
    # surface with its own twin -> black): merge verts, drop duplicate faces
    for o in meshes:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.05)   # object units = cm
        seen = {}; dup = []
        for f in bm.faces:
            key = tuple(sorted(v.index for v in f.verts))
            if key in seen: dup.append(f)
            else: seen[key] = f
        if dup: bmesh.ops.delete(bm, geom=dup, context='FACES')
        bm.to_mesh(o.data); bm.free()
    # remove the coffee table + the armchair + side table pieces on the rug
    # (rest-of-room furniture stays): loose parts inside the clear zone
    zone = ((-1.62, 0.95), (-1.45, 0.62), (0.16, 1.2))
    for o in meshes:
        bb = [o.matrix_world @ Vector(cn) for cn in o.bound_box]
        if max(p.z for p in bb) < 0.17:
            continue   # rug / floor
        bm = bmesh.new(); bm.from_mesh(o.data)
        mw = o.matrix_world
        bm.verts.ensure_lookup_table()
        seen = set(); kill = []
        for v in bm.verts:
            if v.index in seen: continue
            stack = [v]; part = []
            seen.add(v.index)
            while stack:
                a = stack.pop(); part.append(a)
                for e in a.link_edges:
                    w = e.other_vert(a)
                    if w.index not in seen:
                        seen.add(w.index); stack.append(w)
            ps = np.array([mw @ q.co for q in part])
            mn, mx = ps.min(0), ps.max(0)
            if (mn[0] > zone[0][0] and mx[0] < zone[0][1] and mn[1] > zone[1][0] and mx[1] < zone[1][1]
                    and mn[2] > zone[2][0] - 0.05 and mx[2] < zone[2][1]):
                kill += part
        if kill:
            bmesh.ops.delete(bm, geom=list(set(kill)), context='VERTS')
            bm.to_mesh(o.data)
        bm.free()
    # the model is very dark-toned: lift its textures toward a bright daylight look
    done = set()
    for o in meshes:
        for m in o.data.materials:
            if not m or m.name in done or not m.use_nodes: continue
            done.add(m.name)
            nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            for n in nt.nodes:
                if n.type == 'UVMAP':
                    n.uv_map = ''          # imported names don't match the mesh's UV layer
            l = b.inputs['Base Color'].links
            if not l: continue
            src = l[0].from_socket
            g = nt.nodes.new('ShaderNodeGamma'); g.inputs['Gamma'].default_value = 1.0
            nt.links.new(src, g.inputs['Color'])
            br = nt.nodes.new('ShaderNodeBrightContrast'); br.inputs['Bright'].default_value = 0.0
            nt.links.new(g.outputs['Color'], br.inputs['Color']); nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
            if b.inputs['Roughness'].default_value < 0.05 and not b.inputs['Roughness'].links:
                b.inputs['Roughness'].default_value = 0.25
    # the outer shell (walls/ceiling/floor) imports with a black 1-px texture:
    # re-surface it by face direction
    floor_m = tex_mat('apt_parquet', 'herringbone_parquet', 0.9 * 0.01, tint=(0.95, 0.85, 0.72), rough_mul=0.6, coat=0.2)
    wall_m = tex_mat('apt_wall', 'painted_plaster_wall', 0.8 * 0.01, tint=(0.93, 0.91, 0.87))
    ceil_m = pbr('apt_ceiling', (0.88, 0.87, 0.85), 0.8)
    for nm in ('Material2', 'Material2.001'):
        o = bpy.data.objects.get(nm)
        if not o: continue
        o.data.materials.clear()
        for m in (floor_m, wall_m, ceil_m): o.data.materials.append(m)
        nmw = o.matrix_world.to_3x3().inverted().transposed()
        for p in o.data.polygons:
            n = (nmw @ p.normal).normalized(); z = (o.matrix_world @ p.center).z
            p.material_index = 0 if (n.z > 0.7 and z < 0.3) else (2 if abs(n.z) > 0.7 else 1)
    # ceiling slab (the removed shell copy carried the ceiling)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-0.0, 0.0, 2.535))
    cl = bpy.context.object; cl.name = 'apt_ceiling_slab'; cl.scale = (11.8, 9.2, 1)
    cl.data.materials.append(ceil_m); move_to([cl], c); new.append(cl)
    root = bpy.data.objects.new('APART_root', None); c.objects.link(root)
    for o in new:
        if o.parent is None and o is not root:
            o.parent = root
    root.location = APT_OFF
    bpy.context.view_layer.update()
    return dict(coll=c, meshes=meshes, floor_z=0.15, square_c=APT_OFF + Vector((-0.35, -0.42, 0.155)))
