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
    if folder in faces.BASE_TEX: faces.setup(meshes, folder, base_image=img, variant='iq30' if key == 'roommate' else None)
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
            dg_ = abs(math.degrees(ang))
            if dg_ < 1e-3 or dg_ > max_deg + 10: continue
            k_ = 1.0 if dg_ <= max_deg else 1.0 - (dg_ - max_deg) / 10.0     # fade out (no on/off switch -> no pop)
            vz = min(1.0, abs(d.z) / 0.2); k_ *= vz * vz * (3 - 2 * vz)          # a bone lying near horizontal (head over the
            # bowl): a twist about fwd barely changes its side lean and the correction's sign is unstable -> fade to 0
            # rotate about fwd in the direction that REDUCES the lateral part (fixed by geometry, so it never flips
            # sign from one frame to the next - that flip made a 30 deg head pop)
            a = -ang * k_ if fwd.cross(d).dot(side) > 0 else ang * k_
            best = (0, Matrix.Translation(h) @ Matrix.Rotation(a, 4, fwd) @ Matrix.Translation(-h))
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

def cut_faces(objs, box):
    """delete faces whose vertices all lie inside box ((x0,x1),(y0,y1),(z0,z1)) - for furniture baked into a set shell"""
    (x0, x1), (y0, y1), (z0, z1) = box; n = 0
    for o in objs:
        if o.type != 'MESH' or o.hide_render: continue
        mw = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data)
        dead = [f for f in bm.faces if all(x0 < (mw @ v.co).x < x1 and y0 < (mw @ v.co).y < y1 and z0 < (mw @ v.co).z < z1 for v in f.verts)]
        if dead: bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(o.data); n += len(dead)
        bm.free()
    return n

def build_bedroom():
    """Modern apartment living area turned into the bedroom corner (stills OK'd by the owner 2026-12-01)."""
    root, setm = load_set('apt')
    for o in setm:
        lo, hi = bbox([o]); c = (lo + hi) / 2; d = hi - lo
        if o.name != 'Material3.009' and -2.2 < c.x < 1.0 and -1.9 < c.y < 2.2 and hi.z < 1.25 and max(d.x, d.y) < 4.5 and lo.z > -0.5:
            o.hide_render = True
    cut_faces(setm, ((-2.35, 1.6), (-2.55, 2.0), (0.17, 1.3)))      # sofa/table baked into the shell
    cut_faces(setm, ((-2.4, 1.65), (-2.8, -2.5), (0.2, 2.45)))      # blinds + glass -> open window
    for o in setm:
        if o.name in ('Material3.034', 'Material3.002', 'Material3.036', 'Material3.025', 'Material3.023', 'Material3.003', 'Material3.030', 'Material3.037'): o.hide_render = True
        lo_, hi_ = bbox([o]); c_ = (lo_ + hi_) / 2
        if -2.3 < c_.x < 1.6 and -2.55 < c_.y < 2.2 and hi_.z < 1.3 and max((hi_ - lo_).x, (hi_ - lo_).y) < 3: o.hide_render = True
    vis = [o for o in setm if not o.hide_render]
    for o in setm:   # hidden objects must not catch rays either
        if o.hide_render: o.hide_viewport = True
    dg = bpy.context.evaluated_depsgraph_get()
    fz = bpy.context.scene.ray_cast(dg, Vector((-1.4, -1.75, 2.5)), Vector((0, 0, -1)))[1].z
    bed_r, bed = load_prop('GothicBed_01'); ns_r, ns = load_prop('ClassicNightstand_01'); cl_r, cl = make_digital_clock()
    bed_r.rotation_euler.z = math.radians(90); bed_r.location = (-1.38, -1.72, 0); bpy.context.view_layer.update()
    lo, hi = bbox(bed); bed_r.location.x += (-2.38 - lo.x); bed_r.location.z += fz - lo.z; bpy.context.view_layer.update()
    blo, bhi = bbox(bed)
    ns_r.rotation_euler.z = math.radians(-90); ns_r.location = (0, 0, 0); bpy.context.view_layer.update()
    l2, h2 = bbox(ns); ns_r.location = (-2.36 - l2.x, bhi.y + 0.08 - l2.y, fz - l2.z); bpy.context.view_layer.update()
    l2, h2 = bbox(ns)
    cl_r.rotation_euler.z = math.radians(115); bpy.context.view_layer.update(); l3, h3 = bbox(cl)
    cl_r.location = ((l2.x + h2.x) / 2 - (l3.x + h3.x) / 2, (l2.y + h2.y) / 2 - (l3.y + h3.y) / 2, h2.z - l3.z); bpy.context.view_layer.update()
    world((0.6, 0.7, 0.85), 0.3)
    area((-0.4, -2.45, 1.4), (90, 0, 0), 3.5, 700, (1.0, 0.88, 0.75))
    area((-0.8, -0.6, 2.05), (0, 0, 0), 2.0, 220, (1.0, 0.95, 0.9))
    outside = outside_view()
    return dict(outside=outside, set=setm, vis=vis, bed=bed, bed_box=(blo, bhi), ns=ns, ns_box=(l2, h2), clock_root=cl_r, clock=cl, floor_z=fz)

def level_head(arm, frames, weight=lambda f: 1.0, bones=('Neck', 'Head'), share=(0.4, 0.6)):
    """Small head raise on top of mocap (allowed: head turns): tilt neck/head back toward vertical so the
    face looks ahead instead of down. weight(f) in 0..1 blends it in/out."""
    import mocap
    names = [[b.name for b in arm.pose.bones if mocap.canonical(b.name) == c] for c in bones]
    W = arm.matrix_world; sc = bpy.context.scene
    for f in frames:
        w = weight(f)
        sc.frame_set(f)
        for (n,), k in zip([x for x in names if x], share):
            bpy.context.view_layer.update()
            pb = arm.pose.bones[n]; h, t = W @ pb.head, W @ pb.tail
            hd_ = (W @ arm.pose.bones[names[-1][0]].tail - W @ arm.pose.bones[names[0][0]].head).normalized()
            up = Vector((0, 0, 1)); ax = hd_.cross(up)
            if ax.length < 1e-5: continue
            ang = hd_.angle(up) * k * w
            R = Matrix.Translation(h) @ Matrix.Rotation(ang, 4, ax.normalized()) @ Matrix.Translation(-h)
            pb.matrix = W.inverted() @ (R @ (W @ pb.matrix))
            pb.keyframe_insert('rotation_quaternion', frame=f)

def make_trash_can(name='TRASHCAN', loc=(0, 0, 0)):
    """Galvanised steel street trash can, 0.92 m tall, 0.56 m wide: ribbed body, rim, domed lid with a handle."""
    img = noise_image('galv_tex', (0.55, 0.57, 0.58), 0.05, 32, 5)
    m = mat('galvanised', (0.55, 0.57, 0.58), rough=0.45, spec=0.6, img=img)
    bm = bmesh.new()
    prof = [(0.0, 0.0), (0.23, 0.0), (0.245, 0.02)]
    for i in range(4):  # ribbed sides
        z0 = 0.05 + i * 0.2; prof += [(0.255, z0), (0.262, z0 + 0.03), (0.255, z0 + 0.06)]
    prof += [(0.262, 0.86), (0.275, 0.88), (0.275, 0.895), (0.25, 0.895), (0.24, 0.05), (0.0, 0.05)]
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for a, b in zip(vs, vs[1:]): bm.edges.new((a, b))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=24, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    body = obj_from_bm(bm, name, m); body.location = loc
    bm = bmesh.new()
    lid = [(0.0, 0.94), (0.12, 0.935), (0.24, 0.915), (0.285, 0.9), (0.285, 0.885), (0.0, 0.885)]
    vs = [bm.verts.new((r, 0, z)) for r, z in lid]
    for a, b in zip(vs, vs[1:]): bm.edges.new((a, b))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=24, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    lo = obj_from_bm(bm, name + '_lid', m); lo.parent = body
    bm = bmesh.new(); g = bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(0.12, 0.025, 0.03), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.008, segments=3, affect='EDGES'); bmesh.ops.translate(bm, vec=(0, 0, 0.955), verts=bm.verts)
    h = obj_from_bm(bm, name + '_handle', m); h.parent = body
    return body, [body, lo, h], 0.94   # lid top height (centre)

def hand_hold_matrix(arm, hand, fingers, offset=0.02):
    """world matrix for a flat object (local X long side, -Y face out) lying across the palm of `hand`."""
    W = arm.matrix_world; pb = arm.pose.bones[hand]
    w = W @ pb.head; f0 = W @ arm.pose.bones[fingers[0]].head; f1 = W @ arm.pose.bones[fingers[-1]].tail
    along = (f1 - w).normalized(); side_ax = (W @ pb.matrix).col[0].xyz.normalized()
    nrm = along.cross(side_ax).normalized()
    x = along; z = -nrm; y = z.cross(x)
    M = Matrix((x, y, z)).transposed().to_4x4()
    return Matrix.Translation((w + f0) / 2 - nrm * offset) @ M @ Matrix.Rotation(math.radians(90), 4, 'X')

def look_at(arm, frames, target_fn, weight_fn, max_yaw=70, max_pitch=30, share=(0.35, 0.65)):
    """Head turn (allowed on top of mocap): neck+head yaw/pitch toward target_fn(f) by weight_fn(f), clamped."""
    import mocap
    nb = [[b.name for b in arm.pose.bones if mocap.canonical(b.name) == c] for c in ('Neck', 'Head')]
    chain = [x[0] for x in nb if x]
    L = [b.name for b in arm.pose.bones if mocap.canonical(b.name) == 'LeftUpLeg'][0]
    R = [b.name for b in arm.pose.bones if mocap.canonical(b.name) == 'RightUpLeg'][0]
    W = arm.matrix_world; sc = bpy.context.scene
    for f in frames:
        w = weight_fn(f)
        sc.frame_set(f); bpy.context.view_layer.update()
        side, fwd, _ = body_axes(arm)
        hd = W @ arm.pose.bones[chain[-1]].head
        d = Vector(target_fn(f)) - hd
        yaw = math.atan2(d.dot(side), d.dot(fwd)) * -1
        pitch = math.atan2(d.z, Vector((d.x, d.y)).length)
        yaw = max(-math.radians(max_yaw), min(math.radians(max_yaw), yaw)) * w
        pitch = max(-math.radians(max_pitch), min(math.radians(max_pitch), pitch)) * w
        for n, k in zip(chain, share[-len(chain):]):
            bpy.context.view_layer.update()
            pb = arm.pose.bones[n]; h = W @ pb.head
            Rm = Matrix.Translation(h) @ Matrix.Rotation(yaw * k, 4, 'Z') @ Matrix.Rotation(pitch * k, 4, side) @ Matrix.Translation(-h)
            pb.matrix = W.inverted() @ (Rm @ (W @ pb.matrix)); pb.keyframe_insert('rotation_quaternion', frame=f)

def body_axes(arm, f=None):
    import mocap
    if f is not None: bpy.context.scene.frame_set(f)
    bpy.context.view_layer.update(); W = arm.matrix_world
    L = W @ [b for b in arm.pose.bones if mocap.canonical(b.name) == 'LeftUpLeg'][0].head
    R = W @ [b for b in arm.pose.bones if mocap.canonical(b.name) == 'RightUpLeg'][0].head
    fwd = Vector()
    for c in ('LeftFoot', 'RightFoot'):     # heel -> toe = forward, independent of L/R naming
        pb = [b for b in arm.pose.bones if mocap.canonical(b.name) == c][0]; fwd += (W @ pb.tail) - (W @ pb.head)
    fwd.z = 0; fwd.normalize(); side = fwd.cross(Vector((0, 0, 1))).normalized()   # character's right
    return side, fwd, (L + R) / 2

def apply_facing(arm, seq_fn, start_frame, at, want_fwd, floor_z, iters=2, **kw):
    """mocap.apply, then re-apply with a corrected heading so the hips face want_fwd at the first frame."""
    import mocap
    hd = math.degrees(math.atan2(-want_fwd[0], -want_fwd[1])) * -1   # heading 0 = facing -Y
    for _ in range(iters):
        res = mocap.apply(arm, seq_fn(), start_frame=start_frame, at=at, heading=hd, floor_z=floor_z, **kw)
        side, fwd, _ = body_axes(arm, start_frame + 1)
        err = math.degrees(math.atan2(fwd.cross(Vector(want_fwd)).z, fwd.dot(Vector(want_fwd))))
        print('FACING', start_frame, 'fwd', fwd, 'want', want_fwd, 'err', round(err, 1), 'hd', round(hd, 1))
        hd += err
        if abs(err) < 2: break
    return res

def chin_down(arm, frames, deg):
    import mocap
    hb = [b.name for b in arm.pose.bones if mocap.canonical(b.name) == 'Head'][0]
    for f in frames:
        side, fwd, _ = body_axes(arm, f)
        pb = arm.pose.bones[hb]; h = arm.matrix_world @ pb.head
        R = Matrix.Translation(h) @ Matrix.Rotation(math.radians(-deg), 4, side) @ Matrix.Translation(-h)
        pb.matrix = arm.matrix_world.inverted() @ (R @ (arm.matrix_world @ pb.matrix)); pb.keyframe_insert('rotation_quaternion', frame=f)

def smooth_action(arm, f0, f1, sigma_fn, paths=('rotation_quaternion', 'location')):
    """Gaussian-smooth every pose-bone curve between f0..f1 (owner: no shaking). sigma_fn(frame) -> sigma in frames."""
    import numpy as np
    act = arm.animation_data.action
    # quaternion keys must be sign-continuous first (q and -q are the same rotation, but averaging across a sign
    # flip gives a wrong rotation: that was a 30 deg head pop where the clip goes into its hold)
    groups = {}
    for fc in act.fcurves:
        if fc.data_path.startswith('pose.bones') and fc.data_path.endswith('rotation_quaternion'): groups.setdefault(fc.data_path, {})[fc.array_index] = fc
    for dp, g in groups.items():
        if len(g) != 4 or len({len(g[i].keyframe_points) for i in range(4)}) != 1: continue
        n_ = len(g[0].keyframe_points); prev = None
        for k in range(n_):
            q = np.array([g[i].keyframe_points[k].co[1] for i in range(4)])
            if prev is not None and float(q @ prev) < 0:
                for i in range(4):
                    kp = g[i].keyframe_points[k]; v = -kp.co[1]; d = v - kp.co[1]; kp.co[1] = v; kp.handle_left[1] += d; kp.handle_right[1] += d
                q = -q
            prev = q
        for i in range(4): g[i].update()
    for fc in act.fcurves:
        if not fc.data_path.startswith('pose.bones') or not fc.data_path.endswith(paths): continue
        kp = [k for k in fc.keyframe_points if f0 - 12 <= k.co[0] <= f1 + 12]
        if len(kp) < 5: continue
        xs = np.array([k.co[0] for k in kp]); ys = np.array([k.co[1] for k in kp])
        out = ys.copy()
        for i, x in enumerate(xs):
            if not (f0 <= x <= f1): continue
            s = max(0.01, sigma_fn(x))
            w = np.exp(-0.5 * ((xs - x) / s) ** 2); out[i] = (w * ys).sum() / w.sum()
        for k, v in zip(kp, out):
            d = v - k.co[1]; k.co[1] = v; k.handle_left[1] += d; k.handle_right[1] += d
        fc.update()

def outside_view(sky_strength=1.0, light_world=(0.6, 0.7, 0.85), light_strength=0.3):
    """Owner 2026-12-02: bright sky + trees outside the bedroom window. Poly Haven alps_field HDRI (CC0) seen by
    the camera only (the room keeps its own lighting), island_tree_01 (CC0) copies and a grass ground below."""
    sc = bpy.context.scene; w = sc.world; w.use_nodes = True; nt = w.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld'); env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(A + '/hdri/alps_field_2k.hdr', check_existing=True)
    mapn = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    mapn.inputs['Rotation'].default_value = (0, 0, math.radians(200))
    nt.links.new(tc.outputs['Generated'], mapn.inputs[0]); nt.links.new(mapn.outputs[0], env.inputs[0])
    bsky = nt.nodes.new('ShaderNodeBackground'); bsky.inputs[1].default_value = sky_strength; nt.links.new(env.outputs[0], bsky.inputs[0])
    blit = nt.nodes.new('ShaderNodeBackground'); blit.inputs[0].default_value = (*light_world, 1); blit.inputs[1].default_value = light_strength
    lp = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); nt.links.new(blit.outputs[0], mix.inputs[1]); nt.links.new(bsky.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    # ground (well below the window) + trees
    gimg = bpy.data.images.load(A + '/textures/grass/aerial_grass_rock_diff_1k.jpg', check_existing=True)
    gm = mat('grass_ground', (0.3, 0.45, 0.2), rough=0.9, spec=0.1)
    gm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.0
    nt2 = gm.node_tree; t = nt2.nodes.new('ShaderNodeTexImage'); t.image = gimg; tc2 = nt2.nodes.new('ShaderNodeTexCoord'); mp = nt2.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.15, 0.15, 0.15); nt2.links.new(tc2.outputs['Object'], mp.inputs[0]); nt2.links.new(mp.outputs[0], t.inputs[0])
    nt2.links.new(t.outputs[0], nt2.nodes['Principled BSDF'].inputs['Base Color'])
    GZ = -4.0
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, -30, GZ)); g = bpy.context.object; g.data.materials.append(gm)
    # trees: billboard cards of Poly Haven island_tree_01 (rendered once; the PS1 way - full model is 1.6M faces)
    img = bpy.data.images.load(A + '/props/island_tree_01/billboard.png', check_existing=True)
    tmat = bpy.data.materials.get('tree_card') or bpy.data.materials.new('tree_card'); tmat.use_nodes = True
    tn = tmat.node_tree; bs = tn.nodes['Principled BSDF']; ti = tn.nodes.new('ShaderNodeTexImage'); ti.image = img
    tn.links.new(ti.outputs['Color'], bs.inputs['Base Color']); tn.links.new(ti.outputs['Alpha'], bs.inputs['Alpha'])
    bs.inputs['Roughness'].default_value = 0.9; bs.inputs['Specular IOR Level'].default_value = 0.1
    tn.links.new(ti.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 0.9   # sunlit like the sky
    tmat.blend_method = 'CLIP'; tmat.shadow_method = 'CLIP'
    trees = []
    for (x, y, hgt, flip) in ((-3.2, -11.0, 9.0, False), (3.6, -13.5, 10.5, True), (-9.5, -16.0, 11.0, True), (8.5, -18.0, 10.0, False), (0.5, -21.0, 12.0, False)):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x, y, GZ + hgt / 2), rotation=(math.radians(90), 0, 0))
        c = bpy.context.object; c.scale = (hgt * (-1 if flip else 1), hgt, 1); c.data.materials.append(tmat); trees.append(c)
    bpy.context.view_layer.update()
    return [g] + trees
