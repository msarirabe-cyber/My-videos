"""restaurant set: FAST FOOD INTERIOR (DMPBGS, CC BY) scaled to real size + exterior"""
import os as _os; REPO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix
R = REPO + '/'
SC = 0.015            # usd cm -> m, x1.5 (model is built ~2/3 real size)
COUNTER_Z = 0.9785    # top of the front counter (ray-cast)
BACK_Z = 0.93         # top of the back (kitchen) counter


def wbox(o):
    bb = np.array([o.matrix_world @ Vector(c) for c in o.bound_box]); return bb.min(0), bb.max(0)


def _img_node(mat, path):
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and 'baseColor' in (n.image.name if n.image else ''):
            n.image = bpy.data.images.load(path, check_existing=True); return n


def cut_verts(objs, lo, hi):
    for o in objs:
        mw = o.matrix_world; inv = mw.inverted()
        bm = bmesh.new(); bm.from_mesh(o.data)
        kill = [v for v in bm.verts if all(lo[i] <= (mw @ v.co)[i] <= hi[i] for i in range(3))]
        bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free()


def build():
    sc = bpy.context.scene
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=R + 'assets/buildings/fast_food_interior/FAST_FOOD_INTERIOR.usdz')
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('SET', None); sc.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    root.scale = (SC,) * 3
    bpy.context.view_layer.update()
    # bake the transforms into the meshes (so BVH / checks see real size)
    for o in new:
        if o.type == 'MESH':
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    bpy.context.view_layer.update()
    for o in new:
        if o.type == 'MESH':
            o.data = o.data.copy() if o.data.users > 1 else o.data
            o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
    meshes = [o for o in new if o.type == 'MESH']
    for o in [o for o in new if o.type != 'MESH']:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.objects.remove(root, do_unlink=True)
    col = bpy.data.collections.new('restaurant'); sc.collection.children.link(col)
    for o in meshes:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    # no readable text / logos: menu boards and posters get text-free textures, arcade cabinet removed
    for m in bpy.data.materials:
        if m.name == 'Material_044': _img_node(m, R + 'nuggets_short/tex/menu_board.jpg')
        if m.name == 'Material_035': _img_node(m, R + 'nuggets_short/tex/Material.035_baseColor_blur.jpg')
        if m.name in ('Material_036', 'Material_010'): _img_node(m, R + 'nuggets_short/tex/Material.036_baseColor_blur.jpg')
    for o in meshes:
        if o.name.startswith('arcade') or o.name.startswith('Cube_085_Material_043') or o.name.startswith('_Mesh_Material_002'):
            o.hide_render = True; o.hide_viewport = True
    # window glass: clear
    for m in bpy.data.materials:
        if m.name == 'Material_023':
            b = m.node_tree.nodes.get('Principled BSDF') or [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
            b.inputs['Alpha'].default_value = 0.06; b.inputs['Roughness'].default_value = 0.02
    # stools where she stands: removed
    cut_verts([o for o in meshes if o.name.startswith('Cylinder_020')], (-1.0, -1.25, -0.1), (0.0, 1.0, 1.2))
    # front door opening (y = +6.1 wall) + glass double door
    wall = [o for o in meshes if o.name.startswith('Cube_079')]
    door_lo, door_hi = (-3.36, 5.9, -0.2), (-2.10, 6.3, 2.42)
    for o in wall:
        bx = bpy.data.objects.new('cutter', bpy.data.meshes.new('cutter'))
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(bx.data); bm.free()
        bx.location = [(a + b) / 2 for a, b in zip(door_lo, door_hi)]; bx.scale = [b - a for a, b in zip(door_lo, door_hi)]
        col.objects.link(bx)
        md = o.modifiers.new('door', 'BOOLEAN'); md.object = bx; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'
        bpy.context.view_layer.objects.active = o
        with bpy.context.temp_override(object=o, active_object=o):
            bpy.ops.object.modifier_apply(modifier='door')
        bpy.data.objects.remove(bx, do_unlink=True)
    return col, meshes


def mat(name, color, rough=0.5, metal=0.0, alpha=1.0, trans=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Alpha'].default_value = alpha
    b.inputs['Transmission Weight'].default_value = trans
    return m


def rbox(name, size, loc, material, bevel=0.004, coll=None, parent=None, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o)
    o.location = loc; o.rotation_euler = rot
    if bevel:
        b = o.modifiers.new('bv', 'BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'
    me.materials.append(material)
    for p in me.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o


def glass_door(coll):
    """aluminium-framed glass double door in the opening; returns the right leaf pivot (it swings in)"""
    alu = mat('alu', (0.55, 0.56, 0.58), 0.3, 1.0)
    glass = mat('door_glass', (0.9, 0.95, 0.95), 0.02, 0.0, 1.0, 1.0)
    x0, x1, y, h = -3.36, -2.10, 6.07, 2.42
    rbox('door_head', (x1 - x0, 0.1, 0.08), ((x0 + x1) / 2, y, h - 0.04), alu, coll=coll)
    leaves = []
    w = (x1 - x0) / 2
    for i, (hx, sgn) in enumerate(((x0, 1), (x1, -1))):
        piv = bpy.data.objects.new(f'door_pivot{i}', None); coll.objects.link(piv); piv.location = (hx, y, 0)
        cx = sgn * w / 2
        for nm, sz, lc in (('stile_a', (0.06, 0.05, h - 0.1), (sgn * 0.03, 0, (h - 0.1) / 2)),
                           ('stile_b', (0.06, 0.05, h - 0.1), (sgn * (w - 0.03), 0, (h - 0.1) / 2)),
                           ('rail_b', (w, 0.05, 0.14), (cx, 0, 0.07)), ('rail_t', (w, 0.05, 0.06), (cx, 0, h - 0.13))):
            rbox(f'door{i}_{nm}', sz, lc, alu, coll=coll, parent=piv)
        rbox(f'door{i}_glass', (w - 0.1, 0.012, h - 0.3), (cx, 0, 0.14 + (h - 0.3) / 2), glass, bevel=0, coll=coll, parent=piv)
        # push bar
        rbox(f'door{i}_bar', (w * 0.6, 0.03, 0.035), (cx, -0.06, 1.05), alu, coll=coll, parent=piv)
        leaves.append(piv)
    return leaves


def exterior(coll):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('world'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(R + 'assets/nature/polyhaven/suburban_parking_area_2k.hdr', check_existing=True)
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
    mp.inputs['Rotation'].default_value[2] = math.radians(90)
    nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 1.0
    # asphalt lot outside, slightly below the shop floor
    me = bpy.data.meshes.new('lot'); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30); bm.to_mesh(me); bm.free()
    lot = bpy.data.objects.new('lot', me); coll.objects.link(lot); lot.location = (-10, 10, -0.05)
    m = bpy.data.materials.new('asphalt'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (12, 12, 12)
    nt.links.new(tc.outputs['UV'], mp.inputs[0])
    P = R + 'assets/nature/polyhaven/asphalt_01_'
    for f, inp in (('diff', 'Base Color'), ('rough', 'Roughness'), ('nor_gl', 'Normal')):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(P + f + '_1k.jpg', check_existing=True)
        nt.links.new(mp.outputs[0], t.inputs[0])
        if f == 'diff': nt.links.new(t.outputs[0], b.inputs[inp])
        else:
            t.image.colorspace_settings.name = 'Non-Color'
            if f == 'rough': nt.links.new(t.outputs[0], b.inputs[inp])
            else:
                nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    me.materials.append(m)
    return lot


def police_car(coll, at=(-10.6, 2.0), heading=0.0):
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=R + 'assets/vehicles/police_car_modern/Police_car.usdz')
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('CAR', None); coll.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
        for c in list(o.users_collection): c.objects.unlink(o)
        coll.objects.link(o)
    bpy.context.view_layer.update()
    ms = [o for o in new if o.type == 'MESH']
    for o in ms:              # no lettering / numbers on the car
        for m in o.data.materials:
            if m and m.name.startswith('body') and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'TEX_IMAGE' and n.image and 'baseColor' in n.image.name:
                        n.image = bpy.data.images.load(R + 'nuggets_short/tex/car_body_notext.jpg', check_existing=True)
    pts = np.concatenate([np.array([o.matrix_world @ Vector(c) for c in o.bound_box]) for o in ms])
    lo, hi = pts.min(0), pts.max(0); dims = hi - lo
    L = max(dims[0], dims[1]); s = 4.9 / L
    root.scale = (s, s, s); bpy.context.view_layer.update()
    pts = np.concatenate([np.array([o.matrix_world @ Vector(c) for c in o.bound_box]) for o in ms])
    lo, hi = pts.min(0), pts.max(0); c = (lo + hi) / 2
    root.location = (at[0] - c[0], at[1] - c[1], -0.05 - lo[2])
    long_axis_x = (hi - lo)[0] > (hi - lo)[1]
    car = bpy.data.objects.new('CAR_ctrl', None); coll.objects.link(car); car.location = (at[0], at[1], 0)
    bpy.context.view_layer.update()
    mw = root.matrix_world.copy(); root.parent = car; root.matrix_world = mw
    car.rotation_euler[2] = math.radians(heading)
    return car, ms, long_axis_x


def lights(coll):
    out = {}
    def area(name, loc, rot, size, energy, color=(1, 0.97, 0.92), shape='RECTANGLE', sy=None):
        l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size; l.color = color
        if sy: l.shape = shape; l.size_y = sy
        o = bpy.data.objects.new(name, l); coll.objects.link(o); o.location = loc; o.rotation_euler = rot; out[name] = o
        return o
    area('ceil_counter', (0.9, 0.5, 3.4), (0, 0, 0), 2.5, 900, sy=6, shape='RECTANGLE')
    area('ceil_room', (-3.5, 0.5, 3.4), (0, 0, 0), 3.0, 900, sy=7, shape='RECTANGLE')
    area('kitchen', (2.9, 1.0, 3.0), (0, 0, 0), 0.8, 300, sy=5, shape='RECTANGLE')
    return out
