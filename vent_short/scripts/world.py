"""the sets: store building (real model) + street, interior, roof vent, duct, ladder; night / morning light"""
import bpy, bmesh, math, os, glob
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import *
import props as P

PH = A + '/polyhaven'
STORE = {}


def pbr(name, tex, scale=1.0, tint=None, rough_mul=1.0, metal=0.0, obj_coords=False):
    d = PH + '/textures/' + tex
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object' if obj_coords else 'UV'], mp.inputs['Vector'])
    def img(f, cs):
        p = glob.glob(d + '/' + f + '.*')
        if not p: return None
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(p[0], check_existing=True)
        n.image.colorspace_settings.name = cs
        if obj_coords: n.projection = 'BOX'; n.projection_blend = 0.2
        nt.links.new(mp.outputs[0], n.inputs[0]); return n
    c = img('diff', 'sRGB')
    if c:
        if tint:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs[0].default_value = 1.0; mx.inputs[7].default_value = (*tint, 1)
            nt.links.new(c.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        else:
            nt.links.new(c.outputs[0], b.inputs['Base Color'])
    r = img('rough', 'Non-Color')
    if r:
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = rough_mul
        nt.links.new(r.outputs[0], mm.inputs[0]); nt.links.new(mm.outputs[0], b.inputs['Roughness'])
    n = img('nor', 'Non-Color')
    if n:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = metal
    return m


def ph_model(aid, name=None, scale=1.0, at=(0, 0, 0), rot_z=0.0, floor=True):
    g = glob.glob(PH + f'/models/{aid}/*.gltf')[0]
    objs = import_any(g)
    root = group(objs, name or aid)
    root.scale = (scale,) * 3; bpy.context.view_layer.update()
    mn, mx = bounds(objs)
    root.rotation_euler.z = math.radians(rot_z); bpy.context.view_layer.update()
    mn, mx = bounds(objs); c = (mn + mx) / 2
    root.location += Vector((at[0] - c.x, at[1] - c.y, at[2] - mn.z if floor else at[2] - c.z))
    bpy.context.view_layer.update()
    return root, objs


def ray_z(objs, x, y, z0=50.0):
    best = None
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type != 'MESH' or o.hide_render: continue
        bvh = BVHTree.FromObject(o, dg)
        mwi = o.matrix_world.inverted()
        orig = mwi @ Vector((x, y, z0)); dirn = (mwi.to_3x3() @ Vector((0, 0, -1))).normalized()
        hit = bvh.ray_cast(orig, dirn)
        if hit[0] is not None:
            z = (o.matrix_world @ hit[0]).z
            best = z if best is None else max(best, z)
    return best


# ------------------------------------------------------------------ store
def store():
    objs = import_any(A + '/buildings/building_interior_effect/source/maya2sketchfab.fbx')
    relink_textures(A + '/buildings/building_interior_effect/textures')
    root = normalize(objs, 'store', height=11.0)
    by = {o.name: o for o in objs}
    # no text / no real people / no fake photo rooms
    for k in ('pCube8', 'pCube9', 'pPlane4', 'pCube10', 'pCube11', 'pCube12', 'pCube13'):
        by[k].hide_render = True; by[k].hide_viewport = True
    room = mat('upper_rooms', (0.05, 0.045, 0.04), 0.9)
    for k in ('pCube1', 'pCube2', 'pCube4', 'pCube5', 'pCube6', 'pCube7', 'pCube14', 'pCube15'):
        by[k].data.materials.clear(); by[k].data.materials.append(room)
    by['pPlane3'].data.materials.clear(); by['pPlane3'].data.materials.append(pbr('roof_gravel', 'tarred_gravel', 14.0, obj_coords=True))
    by['pCube3'].data.materials.clear(); by['pCube3'].data.materials.append(pbr('sidewalk', 'concrete_pavement', 9.0, obj_coords=True))
    STORE.update(objs=objs, by=by, root=root)
    STORE['floor_z'] = 0.4                         # top of the shop floor slab (pCube16)
    STORE['walk_z'] = 0.34                         # sidewalk top (pCube3)
    STORE['roof_z'] = ray_z([by['pPlane3']], 0.0, 0.0)
    return root


def street():
    road = P.rbox('road', (80, 60, 0.1), 0.0, pbr('asphalt', 'asphalt_02', 0.1, obj_coords=True), 0)
    road.location = (0, 0, 0.19 - 0.05)
    lamps = []
    for x in (-9.0, 8.0):
        r, objs = ph_model('street_lamp_01', 'lamp', 1.1, (x, -7.3, 0.34))
        mn, mx = bounds(objs)
        l = light('POINT', (x, -7.3, mx.z - 0.45), 220, (1.0, 0.62, 0.3), size=0.12, name='lamp_light')
        lamps.append(l)
    return lamps


# ------------------------------------------------------------------ interior
def interior():
    fz = STORE['floor_z']
    tiles = pbr('floor_tiles', 'floor_tiles_06', 0.7, obj_coords=True)
    fl = P.rbox('shop_floor', (9.3, 9.3, 0.02), 0.0, tiles, 0); fl.location = (0, 0, fz + 0.01)
    STORE['floor_z'] = fz = fz + 0.02
    # walls inside the shell behind the shop (back + sides above windows are the model)
    plaster = pbr('plaster', 'plastered_wall', 0.4, tint=(0.95, 0.93, 0.88), obj_coords=True)
    back = P.rbox('back_wall', (9.3, 0.08, 3.2), 0.0, plaster, 0); back.location = (0, 4.45, fz + 1.6)
    # drop ceiling: tiles in a white T-bar grid
    cz = STORE['ceil_z'] = fz + 2.3
    ceil_m = acoustic_tile()
    tbar = mat('tbar', (0.85, 0.85, 0.84), 0.4, 0.3)
    tiles_o = []
    n = 15; s = 0.6
    hole = STORE.setdefault('ceiling_hole', set())
    for i in range(n):
        for j in range(n):
            x = (i - n / 2 + 0.5) * s; y = (j - n / 2 + 0.5) * s
            t = P.rbox(f'ctile_{i}_{j}', (s - 0.025, s - 0.025, 0.016), 0.003, ceil_m, 0)
            t.location = (x, y, cz + 0.008); tiles_o.append(t)
    for i in range(n + 1):
        a = P.rbox(f'tbar_x{i}', (n * s, 0.024, 0.03), 0.0, tbar, 0); a.location = (0, (i - n / 2) * s, cz + 0.012)
        b = P.rbox(f'tbar_y{i}', (0.024, n * s, 0.03), 0.0, tbar, 0); b.location = ((i - n / 2) * s, 0, cz + 0.012)
    STORE['ceiling_tiles'] = tiles_o
    # fluorescent fixtures in some tiles
    fixtures = []
    for x, y in ((-1.8, -1.8), (1.8, -1.8), (-1.8, 1.8), (1.8, 1.8), (0, -3.0)):
        r, objs = ph_model('mounted_fluorescent_lights', 'fluo', 1.0, (x, y, cz - 0.04), floor=True)
        fixtures.append((x, y, r))
    STORE['fixtures'] = fixtures
    # shelving aisles with goods
    shelves = []
    for row, y in enumerate((0.6, 2.4)):
        for k, x in enumerate((-3.0, -1.8, -0.6, 0.6, 1.8, 3.0)):
            r, objs = ph_model('steel_frame_shelves_01', f'shelf_{row}_{k}', 0.1, (x, y, fz), rot_z=0)
            shelves.append(r)
    STORE['shelves'] = shelves
    # counter + register near the front window
    wood = pbr('counter_top', 'floor_tiles_06', 1.0)
    body = mat('counter_body', (0.13, 0.14, 0.15), 0.5)
    c1 = P.rbox('counter', (2.2, 0.7, 0.95), 0.015, body, 1); c1.location = (2.4, -2.6, fz + 0.475)
    c2 = P.rbox('counter_top', (2.3, 0.78, 0.04), 0.01, mat('counter_lam', (0.55, 0.42, 0.28), 0.35), 1); c2.location = (2.4, -2.6, fz + 0.97)
    ph_model('CashRegister_01', 'register', 1.0, (2.7, -2.6, fz + 0.99), rot_z=180)
    for i, (x, y) in enumerate(((-3.9, 3.7), (-3.5, 3.8), (3.8, 3.6))):
        ph_model('cardboard_box_01', f'box{i}', 1.0, (x, y, fz), rot_z=17 * i)
    stock_shelves(shelves)
    return tiles_o


def acoustic_tile():
    m = bpy.data.materials.new('acoustic_tile'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.82, 0.82, 0.8, 1); b.inputs['Roughness'].default_value = 0.95
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 4
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35
    nt.links.new(nz.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


def stock_shelves(shelves):
    """fill the shelves with goods: real Poly Haven models (cans, cartons, boxes, crates)"""
    import random
    rnd = random.Random(4)
    src_food, fobjs = ph_model('long_life_food', 'food_src', 1.0, (0, 0, -50))
    src_box, bobjs = ph_model('cardboard_box_01', 'box_src', 0.45, (0, 0, -50))
    items = [o for o in fobjs + bobjs if o.type == 'MESH']
    for sh in shelves:
        mn, mx = bounds([c for c in sh.children_recursive if c.type == 'MESH'])
        # shelf boards: measured heights of the steel frame shelf (fraction of height)
        for lvl in (0.035, 0.27, 0.5, 0.73):
            z = mn.z + (mx.z - mn.z) * lvl + 0.03
            x = mn.x + 0.08
            while x < mx.x - 0.12:
                src = rnd.choice(items)
                o = src.copy(); bpy.context.scene.collection.objects.link(o); o.parent = None
                o.matrix_world = src.matrix_world.copy()
                bpy.context.view_layer.update()
                omn, omx = bounds([o])
                d = Vector((x - omn.x, (mn.y + mx.y) / 2 - (omn.y + omx.y) / 2, z - omn.z))
                o.location += d; bpy.context.view_layer.update()
                x += (omx.x - omn.x) + 0.03 + rnd.random() * 0.04
                if (omx.z - omn.z) > (mx.z - mn.z) * 0.2: o.hide_render = True
    for o in fobjs + bobjs: o.hide_render = True


def neighbors():
    """neighbouring shops: copies of the same real building model, façade tinted so they read as different buildings.
    East side keeps a 6 m alley for the access ladder."""
    out = []
    for k, (x, tint) in enumerate(((-10.35, (0.62, 0.42, 0.36)), (16.0, (0.7, 0.72, 0.75)))):
        objs = import_any(A + '/buildings/building_interior_effect/source/maya2sketchfab.fbx')
        relink_textures(A + '/buildings/building_interior_effect/textures')
        r = normalize(objs, f'neighbor{k}', height=11.0 + 1.2 * k, at=(x, 0.0, 0.0))
        dark = mat(f'nb_room{k}', (0.03, 0.03, 0.03), 0.9)
        for o in objs:
            if o.type != 'MESH': continue
            base = o.name.split('.')[0]
            if base in ('pCube8', 'pCube9', 'pPlane4'):
                o.hide_render = True; o.hide_viewport = True; continue
            if base in ('pCube1', 'pCube2', 'pCube4', 'pCube5', 'pCube6', 'pCube7', 'pCube14', 'pCube15', 'pCube10', 'pCube11', 'pCube12', 'pCube13', 'pCube16'):
                o.data.materials.clear(); o.data.materials.append(dark); continue
            m = o.data.materials[0] if o.data.materials else None
            if m and base.startswith('pPlane') and m.use_nodes:
                m2 = m.copy(); nt = m2.node_tree; bs = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
                lk = bs.inputs['Base Color'].links
                if lk:
                    src = lk[0].from_socket
                    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
                    mx.inputs[7].default_value = (*tint, 1)
                    nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], bs.inputs['Base Color'])
                o.data.materials[0] = m2
        out.append((r, objs))
    return out


# ------------------------------------------------------------------ duct (code-built, riveted galvanized sheet metal)
def galv():
    """galvanized sheet steel: light grey metal with a faint mottled spangle pattern"""
    m = bpy.data.materials.get('galv_steel')
    if m: return m
    m = bpy.data.materials.new('galv_steel'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 18
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.56, 0.58, 0.6, 1); ramp.color_ramp.elements[1].color = (0.7, 0.72, 0.74, 1)
    nt.links.new(vo.outputs['Distance'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 0.85; b.inputs['Roughness'].default_value = 0.38
    return m


def duct(name, x0, x1, y, z_bottom, w, h, w2=None, h2=None, narrow_at=None, cut_near=False):
    """straight rectangular duct along +x. Optional reducer from (w,h) to (w2,h2) at x=narrow_at.
    Returns walls dict; the near wall (−y side) is separate so X-ray shots can make it see-through."""
    m = galv(); seam = mat(name + '_seam', (0.55, 0.56, 0.57), 0.35, 1.0)
    w2 = w2 or w; h2 = h2 or h
    L = 0.4  # reducer length
    def prof(x):
        if narrow_at is None or x <= narrow_at: return w, h
        if x >= narrow_at + L: return w2, h2
        t = (x - narrow_at) / L; t = t * t * (3 - 2 * t)
        return w + (w2 - w) * t, h + (h2 - h) * t
    xs = [x0]
    if narrow_at is not None:
        xs += [narrow_at + L * k / 8 for k in range(9)]
    xs.append(x1); xs = sorted(set(xs))
    walls = {}
    th = 0.0012
    for side in ('bottom', 'top', 'near', 'far'):
        me = bpy.data.meshes.new(f'{name}_{side}'); bm = bmesh.new(); prev = None
        for x in xs:
            ww, hh = prof(x)
            # walls stay centred in y, bottom stays flat
            if side == 'bottom': a, b = (x, y - ww / 2, z_bottom), (x, y + ww / 2, z_bottom)
            elif side == 'top': a, b = (x, y + ww / 2, z_bottom + hh), (x, y - ww / 2, z_bottom + hh)
            elif side == 'near': a, b = (x, y - ww / 2, z_bottom + hh), (x, y - ww / 2, z_bottom)
            else: a, b = (x, y + ww / 2, z_bottom), (x, y + ww / 2, z_bottom + hh)
            va, vb = bm.verts.new(a), bm.verts.new(b)
            if prev: bm.faces.new((prev[0], prev[1], vb, va))
            prev = (va, vb)
        bm.normal_update(); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(f'{name}_{side}', me); bpy.context.scene.collection.objects.link(o)
        so = o.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.0015; so.offset = 1.0   # metal grows outward
        o.data.materials.append(m); walls[side] = o
    # flanged joints every 1.2 m + rivet rows
    rivets = []
    x = x0 + 0.6
    while x < x1 - 0.1:
        ww, hh = prof(x)
        fr = P.rbox(f'{name}_flange', (0.035, ww + 0.03, hh + 0.03), 0.004, seam, 1)
        # hollow frame: inner hole by boolean
        cut = P.rbox(f'{name}_fcut', (0.1, ww + 0.002, hh + 0.002), 0.0, None, 0)
        fr.location = cut.location = (x, y, z_bottom + hh / 2)
        bo = fr.modifiers.new('hole', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'
        cut.hide_render = True; cut.hide_viewport = True
        for dz in (0.1, 0.5, 0.9):
            for sy in (-1, 1):
                r = P.uv_sphere(f'{name}_rivet', 0.0045, 10, 6); r.scale = (1, 1, 0.5)
                r.location = (x + 0.04, y + sy * (ww / 2 + 0.0015), z_bottom + hh * dz)
                r.rotation_euler = (math.radians(90), 0, 0); r.data.materials.append(seam); rivets.append(r)
        walls.setdefault('flanges', []).append(fr)
        x += 1.2
    walls['rivets'] = rivets
    walls['prof'] = prof
    return walls


def xray(o):
    """see-through duct wall for the X-ray cutaway: faint metal edge, body visible inside"""
    m = bpy.data.materials.new(o.name + '_xray'); m.use_nodes = True
    nt = m.node_tree; out = nt.nodes['Material Output']; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.7, 0.72, 0.74, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.3
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = 0.045
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(b.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
    o.data.materials.clear(); o.data.materials.append(m)
    o.visible_shadow = False
    return m


# ------------------------------------------------------------------ roof: AC unit + vent with screwed grate
def roof_unit(at):
    """packaged rooftop AC unit: steel cabinet, louvred side panels, round fan guard on top"""
    rz = at[2]
    body = mat('ac_body', (0.72, 0.72, 0.68), 0.45, 0.2)
    dark = mat('ac_dark', (0.05, 0.05, 0.05), 0.5, 0.5)
    parts = []
    cab = P.rbox('ac_cabinet', (2.2, 1.3, 1.05), 0.02, body, 1); cab.location = (at[0], at[1], rz + 0.12 + 0.525); parts.append(cab)
    rail = P.rbox('ac_rail', (2.3, 1.4, 0.12), 0.01, mat('ac_curb', (0.3, 0.3, 0.3), 0.6, 0.6), 1); rail.location = (at[0], at[1], rz + 0.06); parts.append(rail)
    for k in range(14):   # louvres on the front panel
        l = P.rbox('ac_louvre', (1.1, 0.03, 0.025), 0.004, body, 1)
        l.location = (at[0] - 0.45, at[1] - 0.66, rz + 0.3 + k * 0.05); l.rotation_euler.x = math.radians(35); parts.append(l)
    rec = P.rbox('ac_louvre_back', (1.15, 0.01, 0.75), 0.0, dark, 0); rec.location = (at[0] - 0.45, at[1] - 0.645, rz + 0.62); parts.append(rec)
    ring = P.cyl('ac_fan_ring', 0.42, 0.12, 48, body); ring.location = (at[0] + 0.45, at[1], rz + 1.22); parts.append(ring)
    hole = P.cyl('ac_fan_hole', 0.39, 0.12, 48, dark); hole.location = (at[0] + 0.45, at[1], rz + 1.235); parts.append(hole)
    for k in range(6):   # wire fan guard
        g = P.cyl('ac_guard', 0.006, 0.8, 8, dark); g.rotation_euler = (0, math.radians(90), math.radians(30 * k))
        g.location = (at[0] + 0.45, at[1], rz + 1.29); parts.append(g)
    for k in range(4):
        b = P.rbox('ac_blade', (0.32, 0.09, 0.012), 0.01, mat('ac_blade_m', (0.25, 0.25, 0.25), 0.4, 0.6), 1)
        b.rotation_euler = (math.radians(15), 0, math.radians(45 + 90 * k)); a = math.radians(45 + 90 * k)
        b.location = (at[0] + 0.45 + 0.17 * math.cos(a), at[1] + 0.17 * math.sin(a), rz + 1.24); parts.append(b)
    return parts


def roof_vent(at, facing_deg=0.0, w=0.66, h=0.62, L=2.4, base=0.02, grate_on=True):
    """vent the idiot crawls into: galvanized duct box on the roof, open end with a louvred grate held by 4 screws.
    Opening faces -Y rotated by facing_deg. Returns dict with grate root + screws + duct walls."""
    x, y, rz = at
    m = galv()
    curb = P.rbox('vent_curb', (w + 0.5, L + 1.4, 0.02), 0.006, mat('vent_curb_m', (0.35, 0.35, 0.34), 0.7), 1)   # flashing pad in front of the vent
    curb.location = (x, y + L / 2 - 0.65, rz + 0.01)
    walls = duct('vent', -L / 2, L / 2, 0.0, 0.0, w, h)   # built along x at origin, then rotated
    root = bpy.data.objects.new('vent', None); bpy.context.scene.collection.objects.link(root)
    for k, o in walls.items():
        if isinstance(o, list):
            for oo in o: oo.parent = root
        elif hasattr(o, 'parent'): o.parent = root
    root.rotation_euler.z = math.radians(90 + facing_deg)
    root.location = (x, y + L / 2, rz + base)
    # end cap at the back (+y end)
    cap = P.rbox('vent_cap', (w + 0.004, 0.004, h + 0.004), 0.0, m, 0); cap.location = (x, y + L, rz + base + h / 2)
    # grate: frame + angled louvres, sits on the open end at y
    gr = bpy.data.objects.new('grate', None); bpy.context.scene.collection.objects.link(gr)
    gm = mat('grate_m', (0.78, 0.79, 0.8), 0.35, 1.0)
    fw = 0.035
    for (sx, sz, lx, lz) in ((w + 0.04, fw, 0, h / 2 + 0.02 - fw / 2), (w + 0.04, fw, 0, -h / 2 - 0.02 + fw / 2),
                             (fw, h + 0.04, w / 2 + 0.02 - fw / 2, 0), (fw, h + 0.04, -w / 2 - 0.02 + fw / 2, 0)):
        f = P.rbox('grate_frame', (sx, 0.02, sz), 0.004, gm, 1); f.location = (lx, 0, lz); f.parent = gr
    nl = 11
    for k in range(nl):
        l = P.rbox('grate_louvre', (w - 0.03, 0.035, 0.004), 0.0015, gm, 1)
        l.location = (0, 0.005, -h / 2 + 0.05 + k * (h - 0.08) / (nl - 1)); l.rotation_euler.x = math.radians(40); l.parent = gr
    screws = []
    sm = mat('screw_m', (0.55, 0.55, 0.53), 0.3, 1.0)
    for sx in (-1, 1):
        for sz in (-1, 1):
            s = P.cyl('screw', 0.008, 0.006, 16, sm); s.rotation_euler.x = math.radians(90)
            s.location = (sx * (w / 2 + 0.002), -0.014, sz * (h / 2 + 0.002)); s.parent = gr
            slot = P.rbox('screw_slot', (0.012, 0.002, 0.0018), 0.0, mat('slot', (0.05, 0.05, 0.05), 0.5), 0)
            slot.location = (0, -0.0035, 0); slot.parent = s; slot.rotation_euler.x = math.radians(-90)
            screws.append(s)
    gr.location = (x, y - 0.011, rz + base + h / 2)
    if not grate_on:      # taken off: lying flat on the roof beside the opening
        gr.rotation_euler = (math.radians(-90), 0, math.radians(12)); gr.location = (x - w / 2 - 0.55, y - 0.35, rz + 0.026)
    return {'root': root, 'walls': walls, 'grate': gr, 'screws': screws, 'mouth': Vector((x, y, rz + base)), 'w': w, 'h': h}


def wall_ladder(rung_x, y, z0, z1, wall_x, rung_z=None, spacing=0.3, name='ladder', width=0.46):
    """galvanized fixed access ladder on the east wall (+x side). Rungs sit where the mocap
    feet step (rung_z = heights of rung tops) and continue with the same spacing up to z1;
    rails run 1.1 m past the roof edge; stand-off brackets every 2.4 m back to the wall."""
    m = mat(name + '_steel', (0.6, 0.61, 0.6), 0.35, 1.0)
    parts = []
    r = 0.016
    zs = list(rung_z or [])
    if not zs: zs = [z0 + spacing]
    while zs[0] - spacing > z0 + spacing * 0.6: zs.insert(0, zs[0] - spacing)
    while zs[-1] + spacing < z1: zs.append(zs[-1] + spacing)
    cx = rung_x - r            # rung centre just under/behind the ball of the foot
    for sy in (-width / 2, width / 2):
        rl = P.rbox(name + '_rail', (0.012, 0.06, z1 - z0 + 1.1), 0.003, m, 1)
        rl.location = (cx, y + sy + (0.006 if sy > 0 else -0.006), (z0 + z1 + 1.1) / 2); parts.append(rl)
    for zz in zs:
        rg = P.cyl(name + '_rung', r, width, 16, m); rg.rotation_euler.x = math.radians(90)
        rg.location = (cx, y, zz - r); parts.append(rg)
    zb = z0 + 0.5
    while zb < z1 + 0.6:
        for sy in (-width / 2, width / 2):
            d = cx - wall_x
            b = P.rbox(name + '_bracket', (d, 0.012, 0.05), 0.003, m, 1); b.location = (wall_x + d / 2, y + sy, zb); parts.append(b)
        zb += 2.4
    return parts, zs


# ------------------------------------------------------------------ light
def night(strength=0.12):
    w = bpy.data.worlds.new('night'); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(PH + '/hdris/moonlit_golf.hdr', check_existing=True)
    tint = nt.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = 1
    tint.inputs[7].default_value = (0.55, 0.7, 1.0, 1)
    nt.links.new(env.outputs[0], tint.inputs[6]); nt.links.new(tint.outputs[2], nt.nodes['Background'].inputs[0])
    nt.nodes['Background'].inputs[1].default_value = strength
    # what the camera sees: a deep blue night sky gradient (lighting still comes from the HDRI)
    sky = nt.nodes.new('ShaderNodeBackground'); tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs['Z'], ramp.inputs[0])
    ramp.color_ramp.elements[0].position = 0.5; ramp.color_ramp.elements[0].color = (0.035, 0.055, 0.12, 1)
    ramp.color_ramp.elements[1].position = 0.85; ramp.color_ramp.elements[1].color = (0.006, 0.01, 0.03, 1)
    nt.links.new(ramp.outputs[0], sky.inputs[0]); sky.inputs[1].default_value = 1.0
    lp = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0])
    nt.links.new(nt.nodes['Background'].outputs[0], mix.inputs[1]); nt.links.new(sky.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes['World Output'].inputs['Surface'])
    moon = light('SUN', (0, 0, 30), 0.35, (0.55, 0.68, 1.0), rot=(math.radians(50), 0, math.radians(-35)), name='moon')
    moon.data.angle = math.radians(1.0)
    return moon


def morning(strength=1.0):
    w = bpy.data.worlds.new('morning'); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(PH + '/hdris/qwantani_morning_puresky.hdr', check_existing=True)
    nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = strength
    sun = light('SUN', (0, 0, 30), 3.5, (1.0, 0.9, 0.78), rot=(math.radians(62), 0, math.radians(-40)), name='sun')
    return sun


def police_car(at, rot_z=0.0):
    objs = import_any(A + '/vehicles/police_car_modern/Police_car.usdz')
    img = bpy.data.images.load(REPO + '/vent_short/assets_mod/police_body_baseColor_notext.jpg', check_existing=True)
    for m in bpy.data.materials:
        if m.name.startswith('body') and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and 'baseColor' in n.image.name: n.image = img
    return normalize(objs, 'police_car', length=5.2, axis='y', at=at, rot_z=rot_z), objs


def fire_truck(at, rot_z=0.0):
    objs = import_any(A + '/vehicles/fire_truck/source/fire truck.glb')
    mn, mx = bounds(objs)
    ax = 'x' if (mx.x - mn.x) > (mx.y - mn.y) else 'y'
    return normalize(objs, 'fire_truck', length=10.0, axis=ax, at=at, rot_z=rot_z), objs
