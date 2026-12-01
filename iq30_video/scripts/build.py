"""iq30_video scene 2 - sets, props, characters (Blender 4.2 bpy)."""
import bpy, bmesh, math, os, sys, mathutils
from mathutils import Vector, Matrix
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'assets/characters/psx')); sys.path.insert(0, os.path.join(REPO, 'mocap')); sys.path.insert(0, os.path.dirname(__file__))
import faces, ps1
A = os.path.join(REPO, 'assets')

def _new_objs(fn):
    before = set(bpy.data.objects); fn(); return [o for o in bpy.data.objects if o not in before]

def _root(objs, name, scale):
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for o in objs:
        if o.parent is None: o.parent = root
    root.scale = (scale,) * 3; bpy.context.view_layer.update()
    return root

def bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])

def load_set(name):
    if name == 'apt':
        objs = _new_objs(lambda: bpy.ops.wm.usd_import(filepath=A + '/buildings/modern_apartment_interior/Modern_apartment_interior.usdz', import_textures_mode='IMPORT_PACK')); s = 0.01
    elif name == 'bath':
        objs = _new_objs(lambda: bpy.ops.import_scene.gltf(filepath=A + '/buildings/bathroom_interior/scene.gltf')); s = 1.0
    elif name == 'street':
        objs = _new_objs(lambda: bpy.ops.wm.usd_import(filepath=A + '/buildings/old_apartment_building/Old_Apartment_Building.usdz', import_textures_mode='IMPORT_PACK')); s = 0.05
    root = _root(objs, 'SET_' + name, s)
    for o in objs:   # USD import names a UV map Cycles can't find -> use the mesh's own UV
        if o.type != 'MESH': continue
        for sl in o.material_slots:
            if sl.material and sl.material.node_tree:
                for n in sl.material.node_tree.nodes:
                    if n.type == 'UVMAP': n.uv_map = o.data.uv_layers[0].name if o.data.uv_layers else ''
                for l in list(sl.material.node_tree.links):
                    if l.to_socket.name == 'Alpha': sl.material.node_tree.links.remove(l)
    return root, [o for o in objs if o.type == 'MESH']

def load_prop(name, scale=1.0):
    d = A + '/props/' + name
    f = [x for x in os.listdir(d) if x.endswith('.gltf')][0]
    objs = _new_objs(lambda: bpy.ops.import_scene.gltf(filepath=d + '/' + f))
    root = _root(objs, 'PROP_' + name, scale)
    return root, [o for o in objs if o.type == 'MESH']

def ground(root, objs, z=0.0):
    """move root so the lowest point sits on z"""
    lo, hi = bbox(objs); root.location.z += z - lo.z; bpy.context.view_layer.update()

# ---------------- characters ----------------
CHARS = {
    'you': ('psx_walk_cycle_man', 'Player walk.fbx', 'Vitalik_edit_2.png'),
    'roommate': ('psx_male_02', 'Walking.fbx', 'Male_Jacket.png'),
}
def load_char(key):
    folder, fbx, tex = CHARS[key]
    objs = _new_objs(lambda: bpy.ops.import_scene.fbx(filepath=f'{A}/characters/psx/{folder}/source/{fbx}'))
    img = bpy.data.images.load(f'{A}/characters/psx/{folder}/textures/{tex}', check_existing=True)
    meshes = [o for o in objs if o.type == 'MESH']
    for o in meshes:
        for s in o.material_slots:
            m = s.material; m.use_nodes = True; nt = m.node_tree
            ti = [n for n in nt.nodes if n.type == 'TEX_IMAGE']
            if not ti:
                t = nt.nodes.new('ShaderNodeTexImage'); b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
                nt.links.new(t.outputs[0], b.inputs['Base Color']); ti = [t]
            for t in ti: t.image = img; t.interpolation = 'Closest'
            for n in nt.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    n.inputs['Specular IOR Level'].default_value = 0.0; n.inputs['Roughness'].default_value = 1.0
    if folder in faces.BASE_TEX: faces.setup(meshes, folder, base_image=img)
    arm = [o for o in objs if o.type == 'ARMATURE'][0]
    return arm, meshes, objs

def pose_idle(arm, at, heading, frames=40, clip='idle_still'):
    import mocap
    seq = mocap.Sequence(fps=24); seq.add(clip, start=0.5, end=0.5 + frames / 24)
    return mocap.apply(arm, seq, start_frame=1, at=at, heading=heading)

# ---------------- materials / built props ----------------
def mat(name, color, rough=0.6, spec=0.3, img=None, alpha=1.0, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; b.inputs['Transmission Weight'].default_value = 0.6
    if img is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Closest'
        m.node_tree.links.new(t.outputs[0], b.inputs['Base Color'])
    return m

def noise_image(name, base, var, px=32, seed=0):
    import numpy as np
    r = np.random.default_rng(seed); n = r.normal(0, 1, (px, px, 1)) * var
    a = np.clip(np.array(base)[None, None] + n, 0, 1); a = np.dstack([a, np.ones((px, px))])
    img = bpy.data.images.new(name, px, px, alpha=True); img.pixels.foreach_set(a.astype('float32').ravel()); img.pack()
    return img

def obj_from_bm(bm, name, material):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(material)
    for p in me.polygons: p.use_smooth = True
    return o

def make_blob(loc, scale=1.0):
    """cartoonish low-poly brown 'soft-serve' blob, ~9 cm wide (PS1 style, comedic)."""
    import random
    rnd = random.Random(7)
    img = noise_image('blob_tex', (0.30, 0.17, 0.07), 0.04, 16, 3)
    m = mat('blob_brown', (0.32, 0.18, 0.07), rough=0.35, spec=0.5, img=img)
    bm = bmesh.new()
    for i, (r, z) in enumerate(((0.045, 0.02), (0.034, 0.05), (0.023, 0.072), (0.013, 0.084))):
        g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        vs = g['verts']
        for v in vs:
            v.co.z *= 0.65; v.co += Vector((rnd.uniform(-1, 1) * r * 0.12, rnd.uniform(-1, 1) * r * 0.12, rnd.uniform(-1, 1) * r * 0.1))
            v.co += Vector((0.006 * math.sin(i * 1.7), 0.006 * math.cos(i * 1.7), z))
    bmesh.ops.scale(bm, vec=(scale,) * 3, verts=bm.verts)
    o = obj_from_bm(bm, 'BLOB', m); o.location = loc
    for p in o.data.polygons: p.use_smooth = False   # faceted PS1 look
    return o

def make_toothbrush(name='TOOTHBRUSH'):
    """19 cm toothbrush: tapered rounded handle, neck, head with bristle tufts. Origin at handle end, along +X."""
    white = mat('tb_handle', (0.08, 0.35, 0.75), rough=0.35, spec=0.5)
    brist = mat('tb_bristle', (0.92, 0.92, 0.95), rough=0.8, spec=0.2)
    bm = bmesh.new()
    # handle as a lofted rounded profile
    prof = [(0.0, 0.0065, 0.0045), (0.03, 0.0075, 0.005), (0.10, 0.006, 0.0042), (0.135, 0.0028, 0.0028), (0.155, 0.003, 0.003), (0.165, 0.005, 0.0028), (0.19, 0.005, 0.0028)]
    rings = []
    for x, ry, rz in prof:
        ring = [bm.verts.new((x, ry * math.cos(a), rz * math.sin(a))) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(10): bm.faces.new((a[k], a[(k + 1) % 10], b[(k + 1) % 10], b[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    o = obj_from_bm(bm, name, white)
    bm = bmesh.new()
    for i in range(5):
        for j in range(3):
            g = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0012, radius2=0.0012, depth=0.011)
            bmesh.ops.translate(bm, vec=(0.168 + i * 0.0045, (j - 1) * 0.0032, 0.0028 + 0.0055), verts=g['verts'])
    b = obj_from_bm(bm, name + '_bristles', brist); b.parent = o
    return o

def make_cup(name='CUP', loc=(0, 0, 0)):
    """ceramic toothbrush cup, 10 cm tall, lathe profile"""
    m = mat('cup_ceramic', (0.85, 0.87, 0.9), rough=0.25, spec=0.5)
    bm = bmesh.new()
    prof = [(0.0, 0.0), (0.03, 0.0), (0.033, 0.004), (0.036, 0.1), (0.032, 0.1), (0.029, 0.006), (0.0, 0.006)]
    verts = [bm.verts.new((r, 0, z)) for r, z in prof]
    for a, b2 in zip(verts, verts[1:]): bm.edges.new((a, b2))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=16, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    o = obj_from_bm(bm, name, m); o.location = loc
    return o

# ---------------- lighting / render ----------------
def world(color=(0.55, 0.62, 0.75), strength=0.6):
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (*color, 1); bg.inputs[1].default_value = strength

def sun(rot, energy=3.0, color=(1.0, 0.92, 0.8)):
    L = bpy.data.objects.new('SUN', bpy.data.lights.new('SUN', 'SUN')); bpy.context.scene.collection.objects.link(L)
    L.data.energy = energy; L.data.color = color; L.rotation_euler = [math.radians(a) for a in rot]; L.data.angle = math.radians(3)
    return L

def area(loc, rot, size, energy, color=(1, 1, 1)):
    L = bpy.data.objects.new('AREA', bpy.data.lights.new('AREA', 'AREA')); bpy.context.scene.collection.objects.link(L)
    L.location = loc; L.rotation_euler = [math.radians(a) for a in rot]; L.data.size = size; L.data.energy = energy; L.data.color = color
    return L

def camera(loc, look, lens=24):
    c = bpy.data.objects.get('CAM') or bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM'))
    if c.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(c)
    c.location = loc; c.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    c.data.lens = lens; c.data.clip_start = 0.02; bpy.context.scene.camera = c
    return c

def render(path, w, h, samples=16):
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = samples
    sc.eevee.use_shadows = True; sc.eevee.use_gtao = True
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100
    sc.render.use_motion_blur = False; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = path; bpy.ops.render.render(write_still=True)

def ps1_apply(set_objs, tex_px=128, dec=0.5):
    ps1.textures(set_objs, tex_px); ps1.decimate(set_objs, dec); ps1.wobble(set_objs)

def upright(arm, frames, chain=None, max_deg=25):
    """Owner rule (2026-11-29): straight posture, head level - remove the sideways lean of
    the spine/neck/head on every frame (forward/back lean stays)."""
    import mocap
    can = {b.name: mocap.canonical(b.name) for b in arm.pose.bones}
    names = chain or [n for n, c in can.items() if c in ('Spine', 'Spine1', 'Spine2', 'Neck', 'Head')]
    L = [n for n, c in can.items() if c == 'LeftUpLeg'][0]; Rr = [n for n, c in can.items() if c == 'RightUpLeg'][0]
    sc = bpy.context.scene; W = arm.matrix_world
    for f in frames:
        sc.frame_set(f)
        for n in names:
            bpy.context.view_layer.update()
            side = (W @ arm.pose.bones[L].head) - (W @ arm.pose.bones[Rr].head); side.z = 0; side.normalize()
            fwd = Vector((0, 0, 1)).cross(side).normalized()
            pb = arm.pose.bones[n]; h, t = W @ pb.head, W @ pb.tail
            d = (t - h).normalized(); ang = math.asin(max(-1, min(1, d.dot(side))))
            if abs(ang) < 1e-4 or abs(math.degrees(ang)) > max_deg: continue
            best = None
            for a in (ang, -ang):
                R = Matrix.Translation(h) @ Matrix.Rotation(a, 4, fwd) @ Matrix.Translation(-h)
                lat = abs((R.to_3x3() @ d).dot(side))
                if best is None or lat < best[0]: best = (lat, R)
            M = W @ pb.matrix
            pb.matrix = W.inverted() @ (best[1] @ M)
            pb.keyframe_insert('rotation_quaternion', frame=f)

SEG = {'0': 'abcdef', '1': 'bc', '2': 'abdeg', '3': 'abcdg', '4': 'bcfg', '5': 'acdfg', '6': 'acdefg', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg'}
def make_digital_clock(name='CLOCK', time_str='07:00', digits=True):
    """Electric alarm clock shaped like a phone: 15 x 7.5 x 1.6 cm black slab with rounded
    edges, standing on a small rear kick-stand, glossy screen with red 7-segment digits.
    Origin at the bottom centre of the front edge; faces -Y."""
    W, H, D = 0.15, 0.075, 0.016
    body_m = mat('clock_body', (0.03, 0.03, 0.035), rough=0.35, spec=0.6)
    glass_m = mat('clock_glass', (0.01, 0.01, 0.012), rough=0.3, spec=0.25)
    seg_m = mat('clock_seg', (1.0, 0.08, 0.04), rough=0.4, spec=0.2)
    b = seg_m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1.0, 0.08, 0.03, 1); b.inputs['Emission Strength'].default_value = 2.2
    btn_m = mat('clock_btn', (0.12, 0.12, 0.13), rough=0.5, spec=0.3)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(W, D, H), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.006, segments=4, affect='EDGES', profile=0.5)
    body = obj_from_bm(bm, name, body_m)
    # glass screen inset on the front face
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(W - 0.012, 0.001, H - 0.014), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0004, segments=2, affect='EDGES')
    bmesh.ops.translate(bm, vec=(0, -D / 2 - 0.0002, 0), verts=bm.verts)
    g = obj_from_bm(bm, name + '_screen', glass_m); g.parent = body
    if digits:
        bm = bmesh.new(); dw, dh, t = 0.018, 0.036, 0.0048
        segs = {'a': (0, dh / 2, dw, t), 'g': (0, 0, dw, t), 'd': (0, -dh / 2, dw, t),
                'f': (-dw / 2, dh / 4, t, dh / 2), 'b': (dw / 2, dh / 4, t, dh / 2),
                'e': (-dw / 2, -dh / 4, t, dh / 2), 'c': (dw / 2, -dh / 4, t, dh / 2)}
        xs = [-0.045, -0.019, 0.019, 0.045]; ch = [c for c in time_str if c != ':']
        def bar(x, z, sx, sz):
            r = bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(sx * 0.86, 0.0008, sz * 0.86), verts=r['verts'])
            bmesh.ops.translate(bm, vec=(x, -D / 2 - 0.0009, z), verts=r['verts'])
        for x, c in zip(xs, ch):
            for s in SEG[c]:
                sx, sz, w_, h_ = segs[s]; bar(x + sx, sz, w_, h_)
        bar(0, 0.008, 0.004, 0.004); bar(0, -0.008, 0.004, 0.004)
        sg = obj_from_bm(bm, name + '_digits', seg_m); sg.parent = body
    # snooze bar on top + kick-stand at the back
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(0.06, 0.008, 0.004), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0015, segments=2, affect='EDGES'); bmesh.ops.translate(bm, vec=(0, 0, H / 2 + 0.0015), verts=bm.verts)
    s2 = obj_from_bm(bm, name + '_snooze', btn_m); s2.parent = body
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(0.05, 0.004, 0.05), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0015, segments=2, affect='EDGES')
    st = obj_from_bm(bm, name + '_stand', body_m); st.parent = body
    st.rotation_euler.x = math.radians(-35); st.location = (0, D / 2 + 0.012, -H / 2 + 0.018)
    # stand the slab slightly tilted back on its bottom edge, origin at the bottom front
    body.rotation_euler.x = math.radians(-10)
    bpy.context.view_layer.update()
    parts = [body] + list(body.children)
    lo, hi = bbox(parts)
    root = bpy.data.objects.new(name + '_root', None); bpy.context.scene.collection.objects.link(root)
    body.parent = root; body.location = (-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)
    for p in body.data.polygons: p.use_smooth = True
    return root, parts
