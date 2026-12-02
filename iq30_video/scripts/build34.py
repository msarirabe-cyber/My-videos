"""iq30_video scenes 3-4 - vehicles, outdoor sets, extras and built props (Blender 4.2 bpy).
Builds on build.py (scene 2): same PS1 pass (ps1.py), same faces (assets/characters/psx/faces.py)."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import *          # noqa  (mat, obj_from_bm, noise_image, load_char, camera, render, ps1, faces, upright ...)
import build

TEX_DIRS = {}

def _fix_textures(objs, tex_dir, mapping=None):
    """Relink missing (0x0) images / add a texture to untextured materials from tex_dir.
    mapping: {material-name-substring: texture file}; otherwise match by file stem, else the only file."""
    files = [f for f in os.listdir(tex_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg')) and 'normal' not in f.lower() and 'ao_' not in f.lower()]
    for o in objs:
        for s in o.material_slots:
            m = s.material
            if not m: continue
            m.use_nodes = True; nt = m.node_tree
            pick = None
            if mapping:
                for k, v in mapping.items():
                    if k.lower() in m.name.lower(): pick = v
            if pick is None:
                for f in files:
                    st = os.path.splitext(f)[0].lower()[:5]
                    if st and st in m.name.lower(): pick = f
            if pick is None and len(files) == 1: pick = files[0]
            if pick is None: continue
            img = bpy.data.images.load(os.path.join(tex_dir, pick), check_existing=True)
            tis = [n for n in nt.nodes if n.type == 'TEX_IMAGE']
            if tis:
                for t in tis:
                    if t.image is None or t.image.size[0] == 0: t.image = img
                    t.interpolation = 'Closest'
            else:
                b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
                if not b: continue
                t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Closest'
                nt.links.new(t.outputs[0], b[0].inputs['Base Color'])
            for n in nt.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    n.inputs['Specular IOR Level'].default_value = min(n.inputs['Specular IOR Level'].default_value, 0.3)
                    if 'Metallic' in n.inputs: n.inputs['Metallic'].default_value = 0.0

def _import(path):
    ext = path.lower().rsplit('.', 1)[1]
    if ext == 'fbx': return build._new_objs(lambda: bpy.ops.import_scene.fbx(filepath=path))
    if ext in ('glb', 'gltf'): return build._new_objs(lambda: bpy.ops.import_scene.gltf(filepath=path))
    if ext == 'usdz': return build._new_objs(lambda: bpy.ops.wm.usd_import(filepath=path, import_textures_mode='IMPORT_PACK'))
    raise ValueError(path)

def _unparent_keep(objs):
    for o in objs:
        if o.parent:
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw

# ---------------- vehicles ----------------
CAR_NAMES = {'wagon': '4Wagon', 'coupe2': 'coup2', 'coupe66': 'coup66'}
def load_car(kind, name, color=None, loc=(0, 0, 0), heading=0.0):
    """kind in wagon / coupe2 / coupe66. Each car is re-centred (origin = centre of the floor, nose along +Y).
    color: (r,g,b) tint multiplied over the body paint (keeps the photo texture's detail)."""
    objs = _import(A + '/vehicles/lowpoly_cars/source/characters.fbx')
    _fix_textures(objs, A + '/vehicles/lowpoly_cars/textures_blank', {'4Wagon': '4WagonDiff.jpg', 'coupCar2': 'coupCar2hj.jpg', 'coupe66': 'coupe66.jpg'})
    keep = [o for o in objs if o.type == 'MESH' and CAR_NAMES[kind] in o.name]
    for o in objs:
        if o not in keep: bpy.data.objects.remove(o, do_unlink=True)
    car = keep[0]; car.name = name
    lo, hi = bbox([car]); c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    # bake world transform, then move the mesh so the origin sits at the bottom centre
    mw = car.matrix_world.copy(); car.data.transform(mw); car.matrix_world = Matrix()
    car.data.transform(Matrix.Translation(-c)); car.data.update()
    # make the material unique and tintable
    m = car.material_slots[0].material.copy(); car.material_slots[0].material = m
    if color is not None: tint(m, color)
    car.location = loc; car.rotation_euler.z = heading
    return car

def tint(m, color, strength=1.0):
    nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    l = b.inputs['Base Color'].links
    if not l: b.inputs['Base Color'].default_value = (*color, 1); return
    src = l[0].from_socket
    # saturated paint pixels -> new colour; greys/glass/tyres keep their value
    hsv = nt.nodes.new('ShaderNodeSeparateColor'); hsv.mode = 'HSV'; nt.links.new(src, hsv.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0.12; mr.inputs[2].default_value = 0.30
    nt.links.new(hsv.outputs[1], mr.inputs[0])
    val = nt.nodes.new('ShaderNodeMath'); val.operation = 'MULTIPLY'; val.inputs[1].default_value = 1.4
    nt.links.new(hsv.outputs[2], val.inputs[0])
    col = nt.nodes.new('ShaderNodeMix'); col.data_type = 'RGBA'; col.blend_type = 'MULTIPLY'
    col.inputs[0].default_value = 1.0; col.inputs[7].default_value = (*color, 1)
    cv = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(val.outputs[0], cv.inputs[0]); nt.links.new(val.outputs[0], cv.inputs[1]); nt.links.new(val.outputs[0], cv.inputs[2])
    nt.links.new(cv.outputs[0], col.inputs[6])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(mr.outputs[0], mix.inputs[0]); nt.links.new(src, mix.inputs[6]); nt.links.new(col.outputs[2], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs['Base Color'])

def load_bus(loc=(0, 0, 0), heading=0.0):
    objs = _import(A + '/vehicles/ps1_bus/source/Bus.glb'); bus = [o for o in objs if o.type == 'MESH'][0]
    _unparent_keep(objs); bus.name = 'BUS'
    for n in bus.material_slots[0].material.node_tree.nodes:
        if n.type == 'TEX_IMAGE':
            n.interpolation = 'Closest'
            n.image = bpy.data.images.load(A + '/vehicles/ps1_bus/textures_blank/Bus_0.jpeg', check_existing=True)   # blank dest sign + plates
    bus.location = loc; bus.rotation_euler.z = heading
    return bus

def load_van(name='VAN', ambulance=False, loc=(0, 0, 0), heading=0.0):
    objs = _import(A + '/vehicles/white_van_ps1/source/van_ps1.fbx')
    _fix_textures(objs, A + '/vehicles/white_van_ps1/textures_blank')
    van = [o for o in objs if o.type == 'MESH'][0]; van.name = name
    mw = van.matrix_world.copy(); van.data.transform(mw); van.matrix_world = Matrix()
    lo, hi = _mesh_bounds(van); van.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
    # the van model is ~7 m long: real box van ~5.4 m -> scale to real size
    s = 5.4 / (hi.x - lo.x); van.data.transform(Matrix.Scale(s, 4))
    if ambulance: make_ambulance(van)
    van.location = loc; van.rotation_euler.z = heading
    return van

def _mesh_bounds(o):
    import numpy as np
    co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    return Vector(co.min(0)), Vector(co.max(0))

def make_ambulance(van):
    """red stripe band along both sides + roof light bar (no text)."""
    lo, hi = _mesh_bounds(van); L = hi.x - lo.x; W = hi.y - lo.y; H = hi.z
    red = mat('amb_red', (0.75, 0.05, 0.04), rough=0.5)
    parts = []
    for side in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=(L * 0.97, 0.008, 0.22), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.003, segments=1, affect='EDGES')
        bmesh.ops.translate(bm, vec=((lo.x + hi.x) / 2, side * (W / 2 + 0.004), H * 0.42), verts=bm.verts)
        s = obj_from_bm(bm, van.name + '_stripe', red); s.parent = van; parts.append(s)
    lb_base = mat('amb_bar', (0.12, 0.12, 0.13), rough=0.4)
    lens_r = mat('amb_lens_r', (1.0, 0.08, 0.05), rough=0.2); lens_r.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 0.05, 0.03, 1)
    lens_r.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.0
    lens_b = mat('amb_lens_w', (0.95, 0.95, 1.0), rough=0.2)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(0.30, 1.25, 0.06), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.015, segments=2, affect='EDGES')
    front_x = hi.x - 0.9
    bmesh.ops.translate(bm, vec=(front_x, 0, H + 0.03), verts=bm.verts)
    bar = obj_from_bm(bm, van.name + '_lightbar', lb_base); bar.parent = van; parts.append(bar)
    for i, y in enumerate((-0.45, -0.15, 0.15, 0.45)):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(0.24, 0.26, 0.08), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.02, segments=2, affect='EDGES')
        bmesh.ops.translate(bm, vec=(front_x, y, H + 0.10), verts=bm.verts)
        l = obj_from_bm(bm, van.name + '_lens%d' % i, lens_r if i in (0, 3) else lens_b); l.parent = van; parts.append(l)
    return parts

# ---------------- sets ----------------
def load_bank():
    objs = _import(A + '/buildings/low_poly_bank/source/Banca.fbx')
    _fix_textures(objs, A + '/buildings/low_poly_bank/textures')
    for o in list(objs):           # blank the bank's sign: remove the 3D letters
        if o.type == 'MESH' and o.name.startswith('Text'): objs.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    for o in objs:
        if o.type == 'MESH' and o.name.startswith('VETRI'):
            o.material_slots[0].material = mat('bank_glass', (0.25, 0.35, 0.42), rough=0.1, spec=0.6)
    return [o for o in objs if o.type == 'MESH']

def load_road():
    objs = _import(A + '/buildings/low_road/Low_road.usdz')
    root = build._root(objs, 'SET_road', 0.01)
    for o in objs:
        if o.type != 'MESH': continue
        for sl in o.material_slots:
            if sl.material and sl.material.node_tree:
                for n in sl.material.node_tree.nodes:
                    if n.type == 'UVMAP': n.uv_map = o.data.uv_layers[0].name if o.data.uv_layers else ''
                    if n.type == 'TEX_IMAGE': n.interpolation = 'Closest'
    return root, [o for o in objs if o.type == 'MESH']

def load_bridge():
    objs = _import(A + '/buildings/modular_bridge/source/bridge roads.glb'); _unparent_keep(objs)
    return [o for o in objs if o.type == 'MESH']

def load_scarecrow(height=1.9, loc=(0, 0, 0), heading=0.0):
    objs = _import(A + '/props/scarecrow/source/scarecrow.fbx')
    _fix_textures(objs, A + '/props/scarecrow/textures')
    sc = [o for o in objs if o.type == 'MESH'][0]; sc.name = 'SCARECROW'
    mw = sc.matrix_world.copy(); sc.data.transform(mw); sc.matrix_world = Matrix()
    lo, hi = bbox([sc]); sc.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
    sc.data.transform(Matrix.Scale(height / (hi.z - lo.z), 4))
    sc.location = loc; sc.rotation_euler.z = heading
    return sc

# ---------------- extras (re-clothed copies of the PSX characters) ----------------
P = A + '/characters/psx/'
EXTRA_SRC = {
    'man': ('/tmp/claude-0/x/misha/Smoking.fbx', P + 'psx_man/textures/Misha.png', 'psx_man'),
    'hs': (P + 'psx_high_school/source/Sketchfab_2020_12_11_17_17_43.fbx', P + 'psx_high_school/textures/HS_CHARA_TEXTURE.jpg', 'psx_high_school'),
    'male02': (P + 'psx_male_02/source/Walking.fbx', P + 'psx_male_02/textures/Male_Jacket.png', 'psx_male_02'),
    'rlp': (P + 'psx_rigged_low_poly/source/rigged character low poly.blend', None, None),
}

def ensure_misha():
    if not os.path.exists(EXTRA_SRC['man'][0]):
        os.makedirs('/tmp/claude-0/x/misha', exist_ok=True)
        os.system('cd /tmp/claude-0/x/misha && unrar x -y "%s" >/dev/null' % (P + 'psx_man/source/misha.rar'))

def load_extra(src, name, tex_img=None, variant=None, face=True, height=1.78):
    """src in EXTRA_SRC. tex_img: a recoloured texture (PIL-made file path) for the outfit.
    Returns arm, meshes. Face switch uses the same approved face sheets (recoloured identically)."""
    if src == 'man': ensure_misha()
    f, base, folder = EXTRA_SRC[src]
    if f.endswith('.blend'):
        before = set(bpy.data.objects)
        with bpy.data.libraries.load(f) as (src_d, dst):
            dst.objects = [n for n in src_d.objects]
        objs = [o for o in dst.objects if o is not None and not o.name.startswith('cs_') and o.type in ('MESH', 'ARMATURE')]
        for o in objs: bpy.context.scene.collection.objects.link(o)
    else:
        objs = _import(f)
    meshes = [o for o in objs if o.type == 'MESH']; arm = [o for o in objs if o.type == 'ARMATURE'][0]
    arm.name = name
    for o in meshes: o.name = name + '_' + o.name
    if base:
        img = bpy.data.images.load(tex_img or base, check_existing=False)
        img.name = name + '_tex'
        for o in meshes:
            for s in o.material_slots:
                m = s.material.copy(); s.material = m; m.use_nodes = True; nt = m.node_tree
                ti = [n for n in nt.nodes if n.type == 'TEX_IMAGE']
                if not ti:
                    t = nt.nodes.new('ShaderNodeTexImage'); b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
                    nt.links.new(t.outputs[0], b.inputs['Base Color']); ti = [t]
                for t in ti: t.image = img; t.interpolation = 'Closest'
                for n in nt.nodes:
                    if n.type == 'BSDF_PRINCIPLED':
                        n.inputs['Specular IOR Level'].default_value = 0.0; n.inputs['Roughness'].default_value = 1.0
                        if n.inputs['Alpha'].is_linked: nt.links.remove(n.inputs['Alpha'].links[0])
                        n.inputs['Alpha'].default_value = 1.0
        if face and folder in faces.BASE_TEX:
            faces.setup(meshes, folder, base_image=img, variant=variant)
    if height: scale_to(arm, meshes, height)
    return arm, meshes


def eval_bbox(meshes):
    import numpy as np
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        if n:
            co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            M = np.array(o.matrix_world); pts.append(co @ M[:3, :3].T + M[:3, 3])
        e.to_mesh_clear()
    P_ = np.concatenate(pts); return Vector(P_.min(0)), Vector(P_.max(0))

def scale_to(arm, meshes, height):
    """uniform-scale the character (BEFORE mocap) to a standing height in metres (UPDATES 2026-11-29 scan 2)."""
    lo, hi = eval_bbox(meshes); h = hi.z - lo.z
    arm.scale = arm.scale * (height / h); bpy.context.view_layer.update()

# ---------------- built props ----------------
def _bev_box(size, bevel=0.01, segs=2):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segs, affect='EDGES')
    return bm

def make_arrow(name, loc, heading, length=4.0, width=1.0, mat_=None):
    """white one-way arrow painted on asphalt (flat decal 2 mm above the road), pointing along heading."""
    m = mat_ or mat('road_paint', (0.88, 0.88, 0.84), rough=0.8, spec=0.1)
    shaft_w = width * 0.32; head_l = length * 0.35
    pts = [(-shaft_w / 2, -length / 2), (shaft_w / 2, -length / 2), (shaft_w / 2, length / 2 - head_l), (width / 2, length / 2 - head_l),
           (0, length / 2), (-width / 2, length / 2 - head_l), (-shaft_w / 2, length / 2 - head_l)]
    bm = bmesh.new(); vs = [bm.verts.new((x, y, 0.0)) for x, y in pts]; bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    o = obj_from_bm(bm, name, m); o.location = (loc[0], loc[1], loc[2] + 0.004); o.rotation_euler.z = heading
    for p in o.data.polygons: p.use_smooth = False
    return o

def make_stop_sign(name='STOPSIGN', loc=(0, 0, 0), heading=0.0):
    """blank red octagon (75 cm across, white 4 cm border) on a 2.4 m galvanised pole with a base flange."""
    red = mat('sign_red', (0.62, 0.03, 0.03), rough=0.45, spec=0.4)
    white = mat('sign_white', (0.9, 0.9, 0.88), rough=0.5)
    metal = mat('pole_metal', (0.55, 0.56, 0.58), rough=0.35, spec=0.6)
    bm = bmesh.new()
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.032, radius2=0.032, depth=2.55)
    bmesh.ops.translate(bm, vec=(0, 0, 1.275), verts=g['verts'])
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.08, radius2=0.06, depth=0.04)
    bmesh.ops.translate(bm, vec=(0, 0, 0.02), verts=g['verts'])
    pole = obj_from_bm(bm, name, metal); pole.location = loc; pole.rotation_euler.z = heading
    def octa(r, t, y, m_):
        bm = bmesh.new()
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r, radius2=r, depth=t)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(22.5), 3, 'Z'), verts=g['verts'])
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'), verts=g['verts'])
        bmesh.ops.translate(bm, vec=(0, y, 2.25), verts=g['verts'])
        o = obj_from_bm(bm, name + '_face', m_); o.parent = pole
        for p in o.data.polygons: p.use_smooth = False
        return o
    back = octa(0.375 / math.cos(math.radians(22.5)), 0.006, -0.040, metal)
    border = octa(0.375 / math.cos(math.radians(22.5)), 0.004, -0.045, white)
    face = octa(0.335 / math.cos(math.radians(22.5)), 0.004, -0.049, red)
    return pole, [pole, back, border, face]

def make_watch(name='WATCH'):
    """wristwatch: 38 mm round case, 18 mm strap ring (radius ~3.2 cm, fits a wrist). Origin = ring centre, ring axis = X."""
    strap = mat('watch_strap', (0.12, 0.08, 0.05), rough=0.6)
    case = mat('watch_case', (0.75, 0.74, 0.7), rough=0.25, spec=0.8)
    dial = mat('watch_dial', (0.92, 0.9, 0.84), rough=0.4)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=False, segments=16, radius=0.032)
    ring = bm.verts[:]
    ext = bmesh.ops.extrude_edge_only(bm, edges=bm.edges[:])
    for v in ext['geom']:
        if isinstance(v, bmesh.types.BMVert): v.co.z += 0.018
    bmesh.ops.translate(bm, vec=(0, 0, -0.009), verts=bm.verts)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.003)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'), verts=bm.verts)
    o = obj_from_bm(bm, name, strap)
    bm = bmesh.new()
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.019, radius2=0.017, depth=0.009)
    bmesh.ops.translate(bm, vec=(0, 0, 0.032 + 0.0045), verts=g['verts'])
    c = obj_from_bm(bm, name + '_case', case); c.parent = o
    bm = bmesh.new()
    g = bmesh.ops.create_circle(bm, cap_ends=True, segments=16, radius=0.0155)
    bmesh.ops.translate(bm, vec=(0, 0, 0.032 + 0.0092), verts=g['verts'])
    # two hands (thin black bars) on the dial
    for ang, ln in ((60, 0.011), (200, 0.008)):
        h = bmesh.ops.create_cube(bm, size=1)['verts']
        bmesh.ops.scale(bm, vec=(0.0012, ln, 0.0004), verts=h)
        bmesh.ops.translate(bm, vec=(0, ln / 2, 0), verts=h)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(ang), 3, 'Z'), verts=h)
        bmesh.ops.translate(bm, vec=(0, 0, 0.032 + 0.0095), verts=h)
    d = obj_from_bm(bm, name + '_dial', dial); d.parent = o
    blk = mat('watch_hand', (0.02, 0.02, 0.02)); d.data.materials.append(blk)
    for p in d.data.polygons: p.material_index = 1 if len(p.vertices) == 4 else 0
    return o, [o, c, d]

def make_ski_mask(name='SKIMASK'):
    """knitted black balaclava shell, ~1 cm thick, with an eye slot. Fitted to a head later (shrinkwrap)."""
    img = noise_image('knit_tex', (0.05, 0.05, 0.055), 0.025, 32, 11)
    m = mat('knit_black', (0.05, 0.05, 0.055), rough=0.95, spec=0.05, img=img)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=0.105)
    for v in bm.verts: v.co.y *= 1.08; v.co.z *= 1.22
    kill = [f for f in bm.faces if f.calc_center_median().z < -0.10]
    eye = [f for f in bm.faces if f.calc_center_median().y < -0.07 and 0.0 < f.calc_center_median().z < 0.055 and abs(f.calc_center_median().x) < 0.075]
    bmesh.ops.delete(bm, geom=list(set(kill + eye)), context='FACES')
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.008)
    return obj_from_bm(bm, name, m)

def make_toilet_roll(name='ROLL'):
    """11 cm wide, 11.5 cm diameter roll with a 4 cm cardboard core."""
    paper = mat('tp_paper', (0.93, 0.93, 0.9), rough=0.85, spec=0.1)
    card = mat('tp_core', (0.55, 0.42, 0.28), rough=0.8)
    bm = bmesh.new()
    prof = [(0.02, -0.055), (0.0575, -0.055), (0.0585, -0.052), (0.0585, 0.052), (0.0575, 0.055), (0.02, 0.055)]
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for a, b2 in zip(vs, vs[1:]): bm.edges.new((a, b2))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=16, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    o = obj_from_bm(bm, name, paper)
    bm = bmesh.new()
    g = bmesh.ops.create_cone(bm, cap_ends=False, segments=16, radius1=0.02, radius2=0.02, depth=0.11)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=-0.0015)
    c = obj_from_bm(bm, name + '_core', card); c.parent = o
    return o, [o, c]

def make_sack(name='SACK'):
    """bulging burlap sack (~55 cm tall, 40 cm wide) gathered at a tied neck; origin at the neck (the grip point)."""
    img = noise_image('burlap_tex', (0.55, 0.45, 0.3), 0.06, 32, 5)
    m = mat('burlap', (0.55, 0.45, 0.3), rough=0.95, spec=0.05, img=img)
    rnd = random.Random(4)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.2)
    for v in bm.verts:
        z = v.co.z
        if z > 0.08:                     # gather toward the neck
            t = (z - 0.08) / 0.12; v.co.x *= (1 - 0.82 * t); v.co.y *= (1 - 0.82 * t); v.co.z = 0.08 + t * 0.22
        v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.008
        v.co.z *= 1.05
    # bulges where rolls push the cloth
    for c in ((0.12, 0.08, -0.03), (-0.1, 0.1, 0.02), (0.05, -0.14, -0.06)):
        for v in bm.verts:
            d = (v.co - Vector(c)).length
            if d < 0.1: v.co += v.co.normalized() * 0.03 * (1 - d / 0.1)
    bmesh.ops.translate(bm, vec=(0, 0, -0.30), verts=bm.verts)   # neck at origin
    o = obj_from_bm(bm, name, m)
    # tie: a small rope ring around the neck
    rope = mat('rope', (0.42, 0.33, 0.2), rough=0.9)
    bm = bmesh.new()
    g = bmesh.ops.create_cone(bm, cap_ends=False, segments=12, radius1=0.04, radius2=0.038, depth=0.025)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.008)
    bmesh.ops.translate(bm, vec=(0, 0, -0.03), verts=bm.verts)
    t = obj_from_bm(bm, name + '_tie', rope); t.parent = o
    return o, [o, t]

def make_knife(name='KNIFE'):
    """kitchen knife, 31 cm: 19 cm steel blade with a curved edge, black riveted handle. Origin = handle centre, blade along +X."""
    steel = mat('knife_steel', (0.78, 0.8, 0.82), rough=0.2, spec=0.9)
    black = mat('knife_handle', (0.05, 0.05, 0.05), rough=0.45)
    rivet = mat('knife_rivet', (0.7, 0.7, 0.7), rough=0.3, spec=0.8)
    bm = bmesh.new()
    prof = [(0.0, 0.0), (0.0, 0.042)] + [(0.19 * t, 0.042 * (1 - t ** 2.2)) for t in [k / 10 for k in range(1, 11)]]
    top = [(x, 0.042 - 0.002 * x / 0.19) for x in [0.19 * k / 10 for k in range(0, 10)]]
    pts = [(0.0, 0.0)] + [(0.19 * k / 10, -0.0 - 0.0) for k in range(1, 1)]
    outline = [(x, 0.0 if x < 0.12 else 0.042 * ((x - 0.12) / 0.07) ** 1.6) for x in [0.19 * k / 12 for k in range(13)]]
    outline += [(x, 0.042) for x in [0.19 * k / 12 for k in range(11, -1, -1)]]
    vs = [bm.verts.new((x, 0, z - 0.021)) for x, z in outline]
    f = bm.faces.new(vs); r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in r['geom']:
        if isinstance(v, bmesh.types.BMVert): v.co.y += 0.002
    bmesh.ops.translate(bm, vec=(0.065, -0.001, 0), verts=bm.verts)
    blade = obj_from_bm(bm, name + '_blade', steel)
    for p in blade.data.polygons: p.use_smooth = False
    bm = bmesh.new()
    prof = [(-0.06, 0.009, 0.012), (-0.05, 0.011, 0.014), (0.0, 0.0105, 0.0135), (0.055, 0.0095, 0.0125), (0.065, 0.008, 0.019)]
    rings = []
    for x, ry, rz in prof:
        rings.append([bm.verts.new((x, ry * math.cos(a), rz * math.sin(a))) for a in [k * 2 * math.pi / 10 for k in range(10)]])
    for a, b2 in zip(rings, rings[1:]):
        for k in range(10): bm.faces.new((a[k], a[(k + 1) % 10], b2[(k + 1) % 10], b2[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    h = obj_from_bm(bm, name, black)
    blade.parent = h
    bm = bmesh.new()
    for x in (-0.035, 0.0, 0.035):
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.003, radius2=0.003, depth=0.0225)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'), verts=g['verts'])
        bmesh.ops.translate(bm, vec=(x, 0, 0), verts=g['verts'])
    rv = obj_from_bm(bm, name + '_rivets', rivet); rv.parent = h
    return h, [h, blade, rv]

def make_stretcher(name='STRETCHER'):
    """ambulance stretcher: 1.95 x 0.56 m mattress at 0.85 m on an aluminium frame, X-legs, 4 castor wheels."""
    alu = mat('alu', (0.72, 0.73, 0.75), rough=0.3, spec=0.8)
    pad = mat('stretcher_pad', (0.10, 0.22, 0.45), rough=0.6, spec=0.2)
    rub = mat('rubber', (0.04, 0.04, 0.04), rough=0.7)
    white = mat('sheet_white', (0.88, 0.89, 0.9), rough=0.8)
    L, W, H = 1.95, 0.56, 0.78
    root = obj_from_bm(_bev_box((L, W, 0.04), 0.012), name, alu); root.location = (0, 0, 0)
    root.data.transform(Matrix.Translation((0, 0, H)))
    parts = [root]
    m = obj_from_bm(_bev_box((L - 0.05, W - 0.04, 0.1), 0.04, 3), name + '_mattress', pad); m.data.transform(Matrix.Translation((0, 0, H + 0.07))); m.parent = root; parts.append(m)
    sh = obj_from_bm(_bev_box((0.9, W - 0.02, 0.012), 0.005), name + '_sheet', white); sh.data.transform(Matrix.Translation((-0.35, 0, H + 0.125))); sh.parent = root; parts.append(sh)
    # side rails
    for y in (-W / 2 - 0.02, W / 2 + 0.02):
        bm = bmesh.new(); g = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.014, radius2=0.014, depth=L * 0.75)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'), verts=g['verts'])
        bmesh.ops.translate(bm, vec=(0, y, H + 0.16), verts=g['verts'])
        for x in (-L * 0.33, L * 0.33):
            g = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.012, radius2=0.012, depth=0.14)
            bmesh.ops.translate(bm, vec=(x, y, H + 0.09), verts=g['verts'])
        r = obj_from_bm(bm, name + '_rail', alu); r.parent = root; parts.append(r)
    # X legs + base frame + wheels
    bm = bmesh.new()
    for y in (-W / 2 + 0.04, W / 2 - 0.04):
        for s in (-1, 1):
            g = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.016, radius2=0.016, depth=math.hypot(1.2, H - 0.18))
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(s * math.atan2(1.2, H - 0.18), 3, 'Y'), verts=g['verts'])
            bmesh.ops.translate(bm, vec=(0, y, (H - 0.02 + 0.16) / 2), verts=g['verts'])
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.018, radius2=0.018, depth=1.45)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'), verts=g['verts'])
        bmesh.ops.translate(bm, vec=(0, y, 0.15), verts=g['verts'])
    for x in (-0.7, 0.7):
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.018, radius2=0.018, depth=W - 0.08)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'), verts=g['verts'])
        bmesh.ops.translate(bm, vec=(x, 0, 0.15), verts=g['verts'])
    lg = obj_from_bm(bm, name + '_legs', alu); lg.parent = root; parts.append(lg)
    bm = bmesh.new()
    for x in (-0.7, 0.7):
        for y in (-W / 2 + 0.04, W / 2 - 0.04):
            g = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.05, radius2=0.05, depth=0.035)
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'), verts=g['verts'])
            bmesh.ops.translate(bm, vec=(x, y, 0.05), verts=g['verts'])
            g = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.01, radius2=0.01, depth=0.06)
            bmesh.ops.translate(bm, vec=(x, y, 0.11), verts=g['verts'])
    wh = obj_from_bm(bm, name + '_wheels', rub); wh.parent = root; parts.append(wh)
    for o in parts: o.data.update()
    return root, parts

def make_bumper(name='BUMPER', color=(0.75, 0.75, 0.77)):
    """dropped bumper bar, 1.6 m, slightly bent, chrome-ish with a black rubber strip."""
    chrome = mat('bumper_chrome', color, rough=0.25, spec=0.8)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(1.6, 0.12, 0.14), verts=bm.verts)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).x) > 1], cuts=8)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.02, segments=2, affect='EDGES')
    for v in bm.verts: v.co.y += 0.12 * (v.co.x / 0.8) ** 2 + (0.06 * max(0, v.co.x - 0.3))   # wrapped ends + bend
    o = obj_from_bm(bm, name, chrome)
    return o

def make_glass_shards(name='GLASS', n=60, area_=(1.2, 0.8), seed=3):
    """scatter of small flat glass chips lying ON the ground (z = 1-4 mm)."""
    g = mat('glass_chip', (0.75, 0.85, 0.9), rough=0.05, spec=0.9)
    rnd = random.Random(seed); bm = bmesh.new()
    for _ in range(n):
        s = rnd.uniform(0.01, 0.035); cx, cy = rnd.gauss(0, area_[0] / 3), rnd.gauss(0, area_[1] / 3)
        vs = []
        for k in range(rnd.choice((3, 4, 5))):
            a = k / 4 * 2 * math.pi + rnd.uniform(-0.4, 0.4); r = s * rnd.uniform(0.5, 1.0)
            vs.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), 0.002)))
        bm.faces.new(vs)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.002)
    o = obj_from_bm(bm, name, g)
    for p in o.data.polygons: p.use_smooth = False
    return o

def make_grass(name='GRASS', size=(14, 10), density=9, height=(0.6, 1.1), seed=2, clear=None):
    """tall-grass field from PS1-style crossed blade clumps (low poly, 2-tone). clear=(x,y,r) leaves a gap."""
    rnd = random.Random(seed)
    img = noise_image('grass_tex', (0.42, 0.45, 0.18), 0.07, 16, 9)
    m = mat('tall_grass', (0.42, 0.45, 0.18), rough=0.9, spec=0.05, img=img)
    m2 = mat('dry_grass', (0.62, 0.56, 0.3), rough=0.9, spec=0.05, img=noise_image('dry_tex', (0.62, 0.56, 0.3), 0.06, 16, 10))
    bm = bmesh.new()
    n = int(size[0] * size[1] * density)
    for _ in range(n):
        x = rnd.uniform(-size[0] / 2, size[0] / 2); y = rnd.uniform(-size[1] / 2, size[1] / 2)
        if clear and math.hypot(x - clear[0], y - clear[1]) < clear[2]: continue
        h = rnd.uniform(*height)
        for k in range(3):
            a = rnd.uniform(0, math.pi); lean = Vector((rnd.uniform(-0.15, 0.15), rnd.uniform(-0.15, 0.15), 0))
            d = Vector((math.cos(a), math.sin(a), 0)) * 0.05
            v0 = bm.verts.new(Vector((x, y, 0)) - d); v1 = bm.verts.new(Vector((x, y, 0)) + d)
            v2 = bm.verts.new(Vector((x, y, h)) + lean * h)
            f = bm.faces.new((v0, v1, v2)); f.material_index = 1 if rnd.random() < 0.35 else 0
    o = obj_from_bm(bm, name, m); o.data.materials.append(m2)
    for p in o.data.polygons: p.use_smooth = False
    return o

def make_steam(name='STEAM', loc=(0, 0, 0)):
    """soft white steam puff: a few smooth low-poly spheres, unlit white at low alpha (reads as vapour, never as a
    solid grey object)."""
    m = bpy.data.materials.get('steam')
    if m is None:
        m = bpy.data.materials.new('steam'); m.use_nodes = True; nt = m.node_tree
        for n in list(nt.nodes): nt.nodes.remove(n)
        out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mix = nt.nodes.new('ShaderNodeMixShader'); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
        em.inputs[0].default_value = (0.95, 0.95, 0.95, 1); em.inputs[1].default_value = 1.0
        # edges more transparent than the middle (soft puff); overall ~25 % opaque
        mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'MULTIPLY_ADD'; mt.inputs[1].default_value = 0.55; mt.inputs[2].default_value = 0.45
        nt.links.new(lw.outputs['Facing'], mt.inputs[0]); nt.links.new(mt.outputs[0], mix.inputs[0])
        nt.links.new(em.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
        nt.links.remove(mix.inputs[0].links[0]); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
        sc_ = nt.nodes.new('ShaderNodeMath'); sc_.operation = 'MULTIPLY'; sc_.inputs[1].default_value = 0.28
        nt.links.new(lw.outputs['Facing'], inv.inputs[1]); nt.links.new(inv.outputs[0], sc_.inputs[0])
        one = nt.nodes.new('ShaderNodeMath'); one.operation = 'SUBTRACT'; one.inputs[0].default_value = 1.0; nt.links.new(sc_.outputs[0], one.inputs[1])
        nt.links.new(one.outputs[0], mix.inputs[0])
        if hasattr(m, 'surface_render_method'): m.surface_render_method = 'BLENDED'
        m.use_backface_culling = True
    rnd = random.Random(8); bm = bmesh.new()
    for k in range(6):
        g = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rnd.uniform(0.12, 0.25))
        bmesh.ops.translate(bm, vec=(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), 0.15 + k * 0.12), verts=g['verts'])
    o = obj_from_bm(bm, name, m); o.location = loc
    o.visible_shadow = False if hasattr(o, 'visible_shadow') else None
    return o

def crumple(obj, point, radius=0.6, depth=0.18, seed=1, direction=None):
    """dent the body at an impact point: vertices within radius are pushed inward (along -normal or direction),
    plus a little random crumple. Keeps the mesh closed; done as a shape key so it can be animated."""
    me = obj.data
    inv0 = obj.matrix_world.inverted(); p0 = inv0 @ Vector(point)
    if not me.shape_keys:                    # low-poly body: add vertices around the impact so it can crumple
        bm = bmesh.new(); bm.from_mesh(me)
        for _ in range(2):
            es = [e for e in bm.edges if min((v.co - p0).length for v in e.verts) < radius * 1.3]
            bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True)
        bm.to_mesh(me); bm.free(); me.update()
        obj.shape_key_add(name='Basis')
    k = obj.shape_key_add(name='crash%d' % len(me.shape_keys.key_blocks)); rnd = random.Random(seed)
    inv = obj.matrix_world.inverted(); p = inv @ Vector(point)
    dvec = None if direction is None else (inv.to_3x3() @ Vector(direction)).normalized()
    for v in me.vertices:
        d = (v.co - p).length
        if d < radius:
            f = (1 - d / radius) ** 1.5
            push = (dvec if dvec is not None else -v.normal) * depth * f
            jitter = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * depth * 0.08 * f
            k.data[v.index].co = v.co + push + jitter
    k.value = 1.0
    return k
