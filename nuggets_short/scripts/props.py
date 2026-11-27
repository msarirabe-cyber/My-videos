"""small props built in code (real sizes, bevelled, textured)"""
import os as _os; REPO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import bpy, bmesh, math, random, numpy as np
from mathutils import Vector, Matrix
import importlib, sys
sys.path.insert(0, REPO + '/nuggets_short/scripts')
import set as S
T = REPO + '/nuggets_short/tex/'


def tex_mat(name, path, rough=0.5, emission=0.0, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    if emission:
        nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emission
    return m


def uv_box(o):
    bpy.context.view_layer.objects.active = o
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    uv = bm.loops.layers.uv.verify()
    lo = np.array([min(v.co[i] for v in bm.verts) for i in range(3)]); hi = np.array([max(v.co[i] for v in bm.verts) for i in range(3)])
    for f in bm.faces:
        for l in f.loops:
            p = (np.array(l.vert.co) - lo) / np.maximum(hi - lo, 1e-6)
            l[uv].uv = (p[0], p[1])
    bm.to_mesh(me); bm.free()


def plane(name, w, h, loc, material, coll, rot=(0, 0, 0), thick=0.0):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=(w, h, 1), verts=bm.verts)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / w + 0.5, l.vert.co.y / h + 0.5)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.location = loc; o.rotation_euler = rot
    me.materials.append(material)
    if thick:
        s = o.modifiers.new('th', 'SOLIDIFY'); s.thickness = thick; s.offset = 1
    return o


# ------------------------------------------------------------------ phone
def phone(coll):
    body = S.mat('phone_body', (0.015, 0.015, 0.018), 0.35, 0.3)
    scr = tex_mat('phone_screen', T + 'phone_screen.png', 0.05, emission=1.2)
    me = bpy.data.meshes.new('phone'); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.072, 0.15, 0.008), verts=bm.verts); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('phone', me); coll.objects.link(o); me.materials.append(body)
    bv = o.modifiers.new('bv', 'BEVEL'); bv.width = 0.006; bv.segments = 5; bv.limit_method = 'ANGLE'
    for p in me.polygons: p.use_smooth = True
    s = plane('phone_screen', 0.066, 0.142, (0, 0, 0.0041), scr, coll); s.parent = o
    # camera bump on the back
    cb = S.rbox('phone_cam', (0.022, 0.03, 0.0015), (-0.018, 0.05, -0.0045), S.mat('cam_bump', (0.03, 0.03, 0.035), 0.2, 0.5), bevel=0.003, coll=coll, parent=o)
    return o   # local: +Z = screen side, +Y = top end


# ------------------------------------------------------------------ cash, ticket
def cash(coll, at, n=3, rot=0.0):
    m = tex_mat('bill', T + 'bill.png', 0.8)
    root = bpy.data.objects.new('cash', None); coll.objects.link(root); root.location = at; root.rotation_euler[2] = rot
    random.seed(4)
    for i in range(n):
        p = plane(f'bill{i}', 0.156, 0.066, (random.uniform(-0.01, 0.01), random.uniform(-0.008, 0.008), 0.0003 + i * 0.00025), m, coll,
                  rot=(0, 0, math.radians(random.uniform(-9, 9))), thick=0.0001)
        p.parent = root
    return root


def ticket(coll, at, rot=0.0):
    m = tex_mat('ticket', T + 'ticket.png', 0.85)
    o = plane('ticket', 0.105, 0.21, at, m, coll, rot=(0, 0, rot), thick=0.0003)
    return o


# ------------------------------------------------------------------ register (POS + cash drawer)
def register(coll, at, facing_x=-1):
    """at = counter-top point under the drawer centre; the drawer and screen face +X (cashier side)"""
    dark = S.mat('pos_dark', (0.03, 0.03, 0.035), 0.4); grey = S.mat('pos_grey', (0.18, 0.19, 0.2), 0.45, 0.2)
    keym = S.mat('pos_keys', (0.75, 0.75, 0.72), 0.5); scr = S.mat('pos_screen', (0.05, 0.12, 0.18), 0.1)
    b = scr.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (0.2, 0.45, 0.65, 1); b.inputs['Emission Strength'].default_value = 0.6
    root = bpy.data.objects.new('register', None); coll.objects.link(root); root.location = at
    S.rbox('reg_housing', (0.42, 0.42, 0.11), (0, 0, 0.055), dark, 0.006, coll, root)
    drawer = bpy.data.objects.new('reg_drawer', None); coll.objects.link(drawer); drawer.parent = root
    S.rbox('reg_drawer_front', (0.012, 0.40, 0.09), (0.214, 0, 0.05), grey, 0.003, coll, drawer)
    S.rbox('reg_drawer_tray', (0.40, 0.38, 0.06), (0.0, 0, 0.05), S.mat('pos_tray', (0.12, 0.12, 0.13), 0.6), 0.003, coll, drawer)
    for k in range(5):     # coin cups / bill slots inside the tray
        S.rbox(f'reg_slot{k}', (0.30, 0.004, 0.035), (0.03, -0.15 + k * 0.075, 0.075), grey, 0, coll, drawer)
    # terminal on top: stand + angled screen (faces +X) + keypad
    S.rbox('reg_stand', (0.06, 0.08, 0.16), (-0.08, 0, 0.19), grey, 0.004, coll, root)
    s = S.rbox('reg_screen_body', (0.03, 0.30, 0.22), (-0.07, 0, 0.32), dark, 0.006, coll, root, rot=(0, math.radians(-20), 0))
    S.rbox('reg_screen', (0.002, 0.27, 0.19), (0.016, 0, 0), scr, 0, coll, s)
    kp = S.rbox('reg_keypad', (0.16, 0.24, 0.025), (0.12, 0, 0.123), dark, 0.004, coll, root, rot=(0, math.radians(8), 0))
    keys = []
    for i in range(4):
        for j in range(5):
            k = S.rbox(f'reg_key{i}{j}', (0.026, 0.034, 0.008), (-0.054 + i * 0.036, -0.088 + j * 0.044, 0.0155), keym, 0.002, coll, kp)
            keys.append(k)
    root.rotation_euler[2] = 0 if facing_x > 0 else math.pi
    return root, drawer, keys


# ------------------------------------------------------------------ nugget warmer with an EMPTY tray + nugget boxes
def warmer(coll, at):
    steel = S.mat('steel', (0.62, 0.62, 0.63), 0.28, 1.0); dark = S.mat('warm_dark', (0.05, 0.05, 0.05), 0.5)
    lampm = S.mat('heat_lamp', (1.0, 0.55, 0.3), 0.3)
    lb = lampm.node_tree.nodes['Principled BSDF']; lb.inputs['Emission Color'].default_value = (1, 0.45, 0.2, 1); lb.inputs['Emission Strength'].default_value = 3
    root = bpy.data.objects.new('warmer', None); coll.objects.link(root); root.location = at
    S.rbox('warm_base', (0.62, 0.75, 0.12), (0, 0, 0.06), steel, 0.008, coll, root)
    # the hotel pan: an open steel tray, sunk into the base, EMPTY
    me = bpy.data.meshes.new('pan'); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.50, 0.32, 0.065), verts=bm.verts)
    top = [f for f in bm.faces if f.normal.z > 0.9]; bmesh.ops.delete(bm, geom=top, context='FACES')
    bm.to_mesh(me); bm.free()
    pan = bpy.data.objects.new('nugget_pan', me); coll.objects.link(pan); pan.parent = root; pan.location = (0, 0, 0.1 + 0.0325)
    so = pan.modifiers.new('so', 'SOLIDIFY'); so.thickness = 0.003; bv = pan.modifiers.new('bv', 'BEVEL'); bv.width = 0.008; bv.segments = 4
    me.materials.append(steel); [setattr(p, 'use_smooth', True) for p in me.polygons]
    # lip of the pan
    for nm, sz, lc in (('lipA', (0.53, 0.016, 0.006), (0, 0.167, 0.168)), ('lipB', (0.53, 0.016, 0.006), (0, -0.167, 0.168)),
                       ('lipC', (0.016, 0.35, 0.006), (0.257, 0, 0.168)), ('lipD', (0.016, 0.35, 0.006), (-0.257, 0, 0.168))):
        S.rbox('pan_' + nm, sz, lc, steel, 0.002, coll, root)     # rolled rim around the open pan
    # heat-lamp hood above
    for sx in (-0.29, 0.29):
        S.rbox(f'warm_post{sx}', (0.025, 0.025, 0.42), (sx, 0.33, 0.33), steel, 0.004, coll, root)
    hood = S.rbox('warm_hood', (0.66, 0.24, 0.05), (0, 0.22, 0.56), steel, 0.006, coll, root)
    S.rbox('warm_lamp', (0.56, 0.05, 0.01), (0, 0.22, 0.533), lampm, 0.003, coll, root)
    # a few crumbs in the empty pan (it's empty, just greasy)
    crumb = S.mat('crumb', (0.55, 0.32, 0.1), 0.7)
    random.seed(7)
    for i in range(7):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=random.uniform(0.003, 0.006), location=(0, 0, 0))
        c = bpy.context.object; c.name = f'crumb{i}'; c.data.materials.append(crumb)
        for cl in list(c.users_collection): cl.objects.unlink(c)
        coll.objects.link(c); c.parent = root
        c.location = (random.uniform(-0.2, 0.2), random.uniform(-0.12, 0.12), 0.101 + 0.003)
    return root, pan


def nugget_mesh(name, seed):
    random.seed(seed)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1)
    o = bpy.context.object; o.name = name
    o.scale = (0.022 + random.uniform(-0.003, 0.004), 0.016 + random.uniform(-0.002, 0.003), 0.008)
    bpy.ops.object.transform_apply(scale=True)
    d = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new(name + 'tx', 'CLOUDS'); tx.noise_scale = 0.012; d.texture = tx; d.strength = 0.003
    for p in o.data.polygons: p.use_smooth = True
    return o


def nugget_material():
    m = bpy.data.materials.get('nugget')
    if m: return m
    m = bpy.data.materials.new('nugget'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 8
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.45, 0.22, 0.05, 1); cr.color_ramp.elements[1].color = (0.85, 0.55, 0.18, 1)
    nt.links.new(nz.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.6; nt.links.new(nz.outputs[0], bump.inputs['Height']); nt.links.new(bump.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.55
    b.inputs['Subsurface Weight'].default_value = 0.05
    return m


def nugget_box(coll, at, rot=0.0, nuggets=0, name='nugget_box'):
    """red cardboard nugget box (open lid), real size 10 x 7 x 4.5 cm"""
    red = S.mat('box_red', (0.62, 0.04, 0.03), 0.6); inner = S.mat('box_in', (0.8, 0.7, 0.55), 0.8)
    root = bpy.data.objects.new(name, None); coll.objects.link(root); root.location = at; root.rotation_euler[2] = rot
    me = bpy.data.meshes.new(name + '_tray'); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.1, 0.07, 0.045), verts=bm.verts)
    top = [f for f in bm.faces if f.normal.z > 0.9]; bmesh.ops.delete(bm, geom=top, context='FACES')
    for v in bm.verts:
        if v.co.z > 0: v.co.x *= 1.08; v.co.y *= 1.08      # tapered sides
    bm.to_mesh(me); bm.free()
    tr = bpy.data.objects.new(name + '_tray', me); coll.objects.link(tr); tr.parent = root; tr.location = (0, 0, 0.0225)
    tr.modifiers.new('so', 'SOLIDIFY').thickness = 0.0015; me.materials.append(red); me.materials.append(inner)
    lid = S.rbox(name + '_lid', (0.108, 0.075, 0.0015), (0, 0, 0), red, 0.0006, coll, None)
    lid.parent = root; lid.location = (0, 0.04 + 0.037 * math.cos(math.radians(70)), 0.045 + 0.037 * math.sin(math.radians(70)))
    lid.rotation_euler = (math.radians(-70), 0, 0)
    lid.location = (0, 0.0378 + 0.0375 * math.cos(math.radians(70)) * 0, 0.045)
    # rotate lid around the back hinge: place its centre half a lid-depth from the hinge
    a = math.radians(105)
    lid.location = (0, 0.0378 - 0.0375 * math.cos(a), 0.045 + 0.0375 * math.sin(a)); lid.rotation_euler = (a, 0, 0)
    nm = nugget_material()
    for i in range(nuggets):
        n = nugget_mesh(f'{name}_n{i}', i + 11); n.data.materials.append(nm)
        for cl in list(n.users_collection): cl.objects.unlink(n)
        coll.objects.link(n); n.parent = root
        n.location = ((i % 3 - 1) * 0.028, (i // 3 - 0.5) * 0.028, 0.012 + 0.006 * (i // 3)); n.rotation_euler = (0.2 * (i % 2), 0.15, i * 0.9)
    return root
