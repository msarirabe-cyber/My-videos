"""props: Poly Haven CC0 models where they exist, the rest built in code"""
from lib import *

def security_cam(c, loc, yaw_deg, pitch_deg=-30, name='seccam'):
    """Poly Haven security_camera_01 (CC0). Lens points along local -Y in the source; we aim it."""
    root, new = ph_model('security_camera_01', c=c, name=name)
    root.location = loc; root.rotation_euler = (math.radians(-pitch_deg) * 0 , 0, math.radians(yaw_deg))
    return root, new

def cable(c, pts, name='cable', r=0.004):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    o = bpy.data.objects.new(name, cu); c.objects.link(o)
    cu.materials.append(flat('cable', (0.85, 0.85, 0.83), 0.5))
    return o

def screen_mat(name, image_path=None, strength=2.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = 0.15
    if image_path:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(image_path, check_existing=True)
        uv = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(uv.outputs['UV'], t.inputs['Vector'])
        nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
    else:
        b.inputs['Emission Color'].default_value = (0.6, 0.7, 0.75, 1)
    b.inputs['Emission Strength'].default_value = strength
    return m

def flip_phone(c, image_path=None, name='phone'):
    """2008 flip phone, built in code (no CC0/CC BY one available). Origin = hinge; lower half along -Y.
    returns root, lid pivot (rotate X to open/close), screen material"""
    body = flat('phone_body', (0.025, 0.03, 0.045), 0.35, 0.3)
    keys = flat('phone_keys', (0.55, 0.57, 0.6), 0.35, 0.5)
    root = bpy.data.objects.new(name, None); c.objects.link(root)
    L, W, T = 0.095, 0.048, 0.011
    low = [box('ph_low', (0, -L / 2, -T / 2), (W, L, T), body, bevel=0.003)]
    for i in range(4):
        for j in range(3):
            low.append(box(f'k{i}{j}', ((j - 1) * 0.013, -0.04 - i * 0.012, 0.0005), (0.010, 0.008, 0.002), keys, bevel=0.0008))
    low.append(box('kn', (0, -0.018, 0.0005), (0.022, 0.012, 0.002), keys, bevel=0.001))
    lo = join(low, name + '_low'); link(lo, c); lo.parent = root
    hinge = cyl('ph_hinge', (0, 0, 0), 0.007, W, body, axis='X'); link(hinge, c); hinge.parent = root
    lid = bpy.data.objects.new(name + '_lid', None); c.objects.link(lid); lid.parent = root
    up = box('ph_up', (0, L / 2, -T / 2 + 0.0015), (W, L, T - 0.003), body, bevel=0.003); link(up, c); up.parent = lid
    sm = screen_mat(name + '_screen', image_path)
    scr = bpy.data.objects.new(name + '_scr', bpy.data.meshes.new(name + '_scr'))
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    for v in bm.verts: v.co = Vector((v.co.x * 0.040, v.co.y * 0.052 + L / 2 + 0.005, 0.0003))
    bm.to_mesh(scr.data); bm.free(); scr.data.materials.append(sm); c.objects.link(scr); scr.parent = lid
    uv = scr.data.uv_layers.new()
    for loop in scr.data.loops:
        co = scr.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = ((co.x / 0.040) + 0.5, ((co.y - L / 2 - 0.005) / 0.052) + 0.5)
    # small outer display + light on the closed lid (lights up when buzzing)
    out = box('ph_ext', (0, L * 0.7, -T + 0.0012), (0.022, 0.016, 0.0006), flat('ph_ext', (0.02, 0.02, 0.03), 0.2), c)
    out.parent = lid
    lid['open_deg'] = 160
    return root, lid, sm, out

def briefcase(c, name='briefcase'):
    lea = flat('leather', (0.035, 0.022, 0.015), 0.6)
    met = flat('clasp', (0.7, 0.65, 0.5), 0.25, 1.0)
    parts = [box('bc', (0, 0, 0.16), (0.42, 0.1, 0.31), lea, bevel=0.015)]
    parts.append(box('bh', (0, 0, 0.345), (0.13, 0.025, 0.02), lea, bevel=0.006))
    parts.append(box('bh1', (-0.055, 0, 0.325), (0.02, 0.02, 0.03), lea))
    parts.append(box('bh2', (0.055, 0, 0.325), (0.02, 0.02, 0.03), lea))
    for s in (-1, 1): parts.append(box('cl', (s * 0.12, 0.051, 0.28), (0.03, 0.004, 0.02), met))
    o = join(parts, name); link(o, c)
    return o   # origin at bottom centre; handle top at z=0.355

def flashlight(c, name='torch', on=True):
    """Poly Haven small_plastic_torch (CC0) + a spot light at its lens (+Y)"""
    root, new = ph_model('small_plastic_torch', c=c, name=name)
    L = None
    if on:
        ld = bpy.data.lights.new(name + '_beam', 'SPOT'); ld.energy = 60; ld.spot_size = math.radians(35); ld.spot_blend = 0.6
        ld.color = (1.0, 0.95, 0.85); ld.shadow_soft_size = 0.02
        L = bpy.data.objects.new(name + '_beam', ld); c.objects.link(L); L.parent = root
        L.location = (0, 0.12, 0); L.rotation_euler = (-math.pi / 2, 0, 0)   # spot points along -Z -> rotate to +Y
    return root, L

def mattress_set(c, x0, x1, y0, y1, z):
    """thin mattress, water bottles, towel inside the upper closet (built in code; PH terry_cloth texture)"""
    mat = tex('mattress', 'terry_cloth', 3.0, 'object', tint=(0.62, 0.66, 0.72), rough=0.95)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    m = box('mattress', (cx, cy, z + 0.03), (x1 - x0 - 0.12, y1 - y0 - 0.2, 0.06), mat, c, bevel=0.025)
    bl = tex('blanket', 'terry_cloth', 3.0, 'object', tint=(0.55, 0.5, 0.42), rough=1.0)
    blanket = box('blanket', (cx + 0.05, cy + 0.15, z + 0.075), (x1 - x0 - 0.25, 0.9, 0.03), bl, c, bevel=0.012)
    pet = flat('pet', (0.9, 0.95, 0.97), 0.05, trans=0.9); cap = flat('bluecap', (0.1, 0.3, 0.8), 0.4)
    water = flat('water', (0.8, 0.9, 1.0), 0.02, trans=1.0)
    bottles = []
    for i, (dx, dy, lie) in enumerate([(0.0, 0.0, False), (0.09, 0.02, False), (0.03, 0.11, True), (0.15, 0.08, False)]):
        b = join([cyl('wb', (0, 0, 0.11), 0.035, 0.22, pet), cyl('wn', (0, 0, 0.235), 0.015, 0.03, pet),
                  cyl('wc', (0, 0, 0.255), 0.016, 0.015, cap), cyl('ww', (0, 0, 0.08 if i % 2 else 0.05), 0.033, 0.16 if i % 2 else 0.1, water)], f'water_{i}')
        link(b, c)
        if lie:
            b.rotation_euler = (math.pi / 2, 0, 0.4); b.location = (x1 - 0.2 + dx, y0 + 0.12 + dy, z + 0.035)
        else:
            b.location = (x1 - 0.12 - dx, y0 + 0.08 + dy, z)
        bottles.append(b)
    tw = tex('towel', 'terry_cloth', 4.0, 'object', tint=(0.95, 0.95, 0.9), rough=1.0)
    towel = box('towel', (x1 - 0.18, y1 - 0.22, z + 0.02), (0.22, 0.3, 0.04), tw, c, bevel=0.015)
    return dict(mattress=m, blanket=blanket, bottles=bottles, towel=towel)

def police_cap(c, name='cap'):
    navy = flat('navy_cap', (0.02, 0.03, 0.08), 0.5); blk = flat('visor', (0.01, 0.01, 0.01), 0.15)
    gold = flat('badge', (0.8, 0.65, 0.2), 0.25, 1.0)
    crown = cyl(name + '_crown', (0, 0, 0.045), 0.105, 0.09, navy, verts=32)
    top = cyl(name + '_top', (0.0, 0.0, 0.095), 0.12, 0.012, navy, verts=32)
    band = cyl(name + '_band', (0, 0, 0.018), 0.107, 0.036, blk, verts=32)
    vis = cyl(name + '_visor', (0, -0.09, 0.006), 0.075, 0.008, blk, verts=24); vis.scale = (1.0, 0.65, 1.0)
    bad = cyl(name + '_badge', (0, -0.105, 0.05), 0.015, 0.004, gold, verts=12, axis='Y')
    o = join([crown, top, band, vis, bad], name); link(o, c)
    return o   # origin = bottom centre of the cap, visor toward -Y
