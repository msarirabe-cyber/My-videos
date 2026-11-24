"""posted_short: shared helpers - characters, materials, props, lighting, camera"""
import bpy, math, os, sys, numpy as np
from mathutils import Vector, Matrix, Euler
REPO = "/home/user/My-videos"
sys.path.insert(0, REPO + "/mocap"); sys.path.insert(0, REPO + "/mocap/examples")
import mocap, scene_utils as su
WORK = REPO + "/posted_short/work"
PH = WORK + "/ph"
A = REPO + "/assets/"

# ---------------------------------------------------------------- materials
def pbr(name, color, rough=0.5, metal=0.0, spec=0.5, emit=None, emit_str=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_str
    return m

def tex_mat(name, base, scale=1.0, rough_default=0.6, tint=None):
    """Poly Haven texture set PH/tex/<base>_Diffuse/_Rough/_nor_gl"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    def img(suffix, noncolor=False):
        p = f"{PH}/tex/{base}_{suffix}.jpg"
        if not os.path.exists(p): return None
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(p, check_existing=True)
        if noncolor: n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector']); return n
    d = img('Diffuse')
    if tint is not None:
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = 1.0; mx.inputs['B'].default_value = (*tint, 1)
        nt.links.new(d.outputs['Color'], mx.inputs['A']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    else:
        nt.links.new(d.outputs['Color'], b.inputs['Base Color'])
    r = img('Rough', True)
    if r: nt.links.new(r.outputs['Color'], b.inputs['Roughness'])
    n = img('nor_gl', True)
    if n:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6
        nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m

def recolor(mat, color=None, sat=None, val=1.0, mix=1.0):
    """recolor an imported textured material: desaturate the texture and multiply by `color`"""
    nt = mat.node_tree; b = nt.nodes.get('Principled BSDF')
    link = [l for l in nt.links if l.to_socket == b.inputs['Base Color']]
    if not link: return
    src = link[0].from_socket
    hsv = nt.nodes.new('ShaderNodeHueSaturation')
    hsv.inputs['Saturation'].default_value = 0.0 if sat is None else sat
    hsv.inputs['Value'].default_value = val
    nt.links.new(src, hsv.inputs['Color'])
    out = hsv.outputs['Color']
    if color is not None:
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = mix; mx.inputs['B'].default_value = (*color, 1)
        nt.links.new(out, mx.inputs['A']); out = mx.outputs['Result']
    nt.links.new(out, b.inputs['Base Color'])

# ---------------------------------------------------------------- characters
LOOKS = {
    # coat (Outfit_Top), pants (Outfit_Bottom), shoes, hair tint, skin tone mult
    'idiot': dict(top=((0.035, 0.035, 0.04), 0.0, 1.0), bottom=((0.25, 0.42, 0.85), 0.0, 4.0),
                  shoes=((0.9, 0.9, 0.9), 0.0, 2.2), hair=None, height=1.78),
    'clerk': dict(top=((0.10, 0.36, 0.22), 0.0, 1.6), bottom=((0.42, 0.36, 0.26), 0.0, 2.4),
                  shoes=((0.25, 0.2, 0.15), 0.0, 1.0), hair=((0.75, 0.52, 0.28), 0.0, 5.0), height=1.74),
    'cop':   dict(top=((0.03, 0.045, 0.12), 0.0, 1.2), bottom=((0.03, 0.045, 0.12), 0.0, 2.0),
                  shoes=((0.05, 0.05, 0.05), 0.0, 1.0), hair=((0.12, 0.09, 0.07), 0.0, 1.0), height=1.83),
    'cop2':  dict(top=((0.05, 0.08, 0.20), 0.0, 1.3), bottom=((0.05, 0.08, 0.20), 0.0, 2.0),
                  shoes=((0.05, 0.05, 0.05), 0.0, 1.0), hair=((0.4, 0.4, 0.4), 0.0, 1.4), height=1.80),
}

def character(look, at=(0, 0, 0), name=None):
    """import a Cool Man copy dressed as `look`; returns dict(root, arm, meshes, look)"""
    L = LOOKS[look]
    before_m = set(bpy.data.materials)
    root, arm, meshes = su.import_character(A + "characters/cool_man/scene.gltf", L['height'], at, name or look)
    newm = [m for m in bpy.data.materials if m not in before_m]
    for m in newm:
        n = m.name
        if 'Outfit_Top' in n and L['top']:
            recolor(m, *L['top'])
            b = m.node_tree.nodes['Principled BSDF']
            for l in list(m.node_tree.links):
                if l.to_socket in (b.inputs['Roughness'], b.inputs['Metallic']): m.node_tree.links.remove(l)
            b.inputs['Roughness'].default_value = 0.82; b.inputs['Metallic'].default_value = 0.0
        elif 'Outfit_Bottom' in n and L['bottom']: recolor(m, *L['bottom'])
        elif 'Footwear' in n and L['shoes']: recolor(m, *L['shoes'])
        elif 'Hair' in n and L['hair']: recolor(m, *L['hair'])
        m.name = f"{look}_{n}"
    for o in meshes: o.name = f"{look}_{o.name}"
    arm.name = f"{look}_rig"
    return dict(root=root, arm=arm, meshes=meshes, look=look)

def bone(ch, key):
    for b in ch['arm'].pose.bones:
        if mocap.canonical(b.name) == key: return b
    raise KeyError(key)

def attach(obj, ch, key, world_matrix=None):
    """parent obj to a bone keeping its current world transform"""
    arm = ch['arm']; pb = bone(ch, key)
    bpy.context.view_layer.update()
    mw = obj.matrix_world.copy() if world_matrix is None else world_matrix
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = pb.name
    bpy.context.view_layer.update()
    obj.matrix_world = mw

def bone_world(ch, key):
    pb = bone(ch, key); arm = ch['arm']
    return arm.matrix_world @ pb.matrix

# ---------------------------------------------------------------- import helpers
def import_gltf(path, scale=1.0, loc=(0, 0, 0), rot_z=0.0, name=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    e = bpy.data.objects.new(name or os.path.basename(path), None); bpy.context.scene.collection.objects.link(e)
    for o in new:
        if o.parent is None: o.parent = e
    e.scale = (scale,) * 3; e.location = loc; e.rotation_euler = (0, 0, math.radians(rot_z))
    bpy.context.view_layer.update()
    return e, new

def import_usd(path, scale=0.01, loc=(0, 0, 0), rot_z=0.0, name=None):
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    e = bpy.data.objects.new(name or os.path.basename(path), None); bpy.context.scene.collection.objects.link(e)
    for o in new:
        if o.parent is None: o.parent = e
    e.scale = (scale,) * 3; e.location = loc; e.rotation_euler = (0, 0, math.radians(rot_z))
    bpy.context.view_layer.update()
    return e, new

def ph(name, **kw):
    return import_gltf(f"{PH}/{name}/{name}.gltf", name=name, **kw)

def bounds(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    p = np.array(pts); return p.min(0), p.max(0)

# ---------------------------------------------------------------- scene setup
def setup(res=(720, 1280), engine='BLENDER_EEVEE_NEXT'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = engine
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.fps = 30
    scn.render.use_motion_blur = False
    scn.view_settings.view_transform = 'AgX'
    scn.view_settings.look = 'AgX - Medium High Contrast'
    if engine == 'BLENDER_EEVEE_NEXT':
        e = scn.eevee
        e.taa_render_samples = 32
        e.use_shadows = True
        e.use_raytracing = False
    w = bpy.data.worlds.new('sky'); scn.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(f"{PH}/tex/kloofendal_48d_partly_cloudy_puresky.hdr", check_existing=True)
    nt.links.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam)
    scn.camera = cam; cam.data.sensor_width = 36; cam.data.clip_start = 0.02
    return scn, cam

def sun(energy=3.5, rot=(math.radians(50), 0, math.radians(30)), color=(1, 0.96, 0.9)):
    d = bpy.data.lights.new('Sun', 'SUN'); d.energy = energy; d.color = color; d.angle = math.radians(2)
    o = bpy.data.objects.new('Sun', d); bpy.context.scene.collection.objects.link(o); o.rotation_euler = rot
    return o

def area(name, loc, target, energy=200, size=1.0, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size; d.color = color
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

def point(name, loc, energy=100, color=(1, 0.85, 0.7), radius=0.1):
    d = bpy.data.lights.new(name, 'POINT'); d.energy = energy; d.color = color; d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o); o.location = loc
    return o

def look(cam, eye, target, lens=35, roll=0.0):
    cam.location = Vector(eye); cam.data.lens = lens
    q = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y')
    cam.rotation_euler = (q @ Euler((0, 0, math.radians(roll))).to_quaternion()).to_euler() if roll else q.to_euler()

def render(path, frame=1):
    scn = bpy.context.scene; scn.frame_set(frame)
    scn.render.filepath = path; bpy.ops.render.render(write_still=True)

def fix_house_materials(objs):
    for o in objs:
        if o.type != 'MESH': continue
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            b = m.node_tree.nodes.get('Principled BSDF')
            for l in list(m.node_tree.links):
                if l.to_socket == b.inputs['Metallic']: m.node_tree.links.remove(l)
            b.inputs['Metallic'].default_value = 0.0
            if o.name != 'Object_0':
                for l in list(m.node_tree.links):
                    if l.to_socket == b.inputs['Alpha']: m.node_tree.links.remove(l)


def mesh_pts(objs):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); out.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    return np.concatenate(out)

def dress(ch, front_bag=False):
    """accessories, attached in the rest pose (character faces -Y). Call BEFORE mocap.apply."""
    import props as P
    lk = ch['look']; arm = ch['arm']
    top = [o for o in ch['meshes'] if 'Outfit_Top' in o.data.materials[0].name]
    hair = [o for o in ch['meshes'] if 'Hair' in o.data.materials[0].name]
    pts = mesh_pts(top); hp = mesh_pts(hair)
    cx = (pts[:, 0].min() + pts[:, 0].max()) / 2
    if lk == 'idiot' and front_bag:
        # open backpack worn on the chest (straps over the shoulders), opening up, lid folded down the front
        z0, z1 = 1.0, 1.4
        band = pts[(pts[:, 2] > z0) & (pts[:, 2] < z1) & (np.abs(pts[:, 0] - cx) < 0.15)]
        yf = band[:, 1].min()
        bp = P.backpack('backpack', open_top=True); bp.scale = (0.95, 0.95, 0.95)
        bp.rotation_euler = (math.radians(4), 0, math.radians(180))
        bp.location = (cx, yf - 0.16 * 0.95 / 2 - 0.035, 0.97)
        bpy.context.view_layer.update()
        ch['loot'] = P.fill_bag(bp)
        for it in ch['loot']:
            mw = it.matrix_world.copy(); it.parent = bp; it.matrix_world = mw
        attach(bp, ch, 'Spine2'); ch['backpack'] = bp
        return ch
    if lk == 'idiot':
        z0, z1 = 1.02, 1.42
        band = pts[(pts[:, 2] > z0) & (pts[:, 2] < z1) & (np.abs(pts[:, 0] - cx) < 0.15)]
        yb = band[:, 1].max()
        bp = P.backpack('backpack'); ch['bp_root'] = bp; bp.scale = (0.95, 0.95, 0.95)
        bp.rotation_euler = (math.radians(-6), 0, 0)
        bp.location = (cx, yb + 0.16 * 0.95 / 2 + 0.035, z0 - 0.05)
        bpy.context.view_layer.update()
        attach(bp, ch, 'Spine2'); ch['backpack'] = bp
        trim = bpy.data.materials.get('backpack_trim')
        coat = top[0]
        for s in (-1, 1):
            xs = cx + s * 0.1
            col = pts[np.abs(pts[:, 0] - xs) < 0.02]
            sh = col[(col[:, 2] > 1.3) & (col[:, 2] < 1.5)]
            ztop = sh[:, 2].max(); ytop = sh[sh[:, 2] > ztop - 0.02][:, 1].mean()
            fr = col[(col[:, 2] > 1.25) & (col[:, 2] < 1.33)]; yfr = fr[:, 1].min()
            path = [(cx + s * 0.08, yb + 0.02, 1.36), (xs, ytop + 0.06, ztop - 0.02), (xs, ytop, ztop + 0.01),
                    (cx + s * 0.11, yfr - 0.01, 1.3), (cx + s * 0.125, yfr - 0.0, 1.17)]
            # flat strap strip, shrink-wrapped onto the coat so it rides on the body every frame
            cd = bpy.data.curves.new(f'bpstrap{s}', 'CURVE'); cd.dimensions = '3D'
            sp = cd.splines.new('BEZIER'); sp.bezier_points.add(len(path) - 1)
            for bpnt, p in zip(sp.bezier_points, path): bpnt.co = p; bpnt.handle_left_type = bpnt.handle_right_type = 'AUTO'
            cd.extrude = 0.022; cd.twist_mode = 'MINIMUM'; cd.resolution_u = 24
            so = bpy.data.objects.new(f'bp_strap{s}', cd); bpy.context.scene.collection.objects.link(so)
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(so.evaluated_get(dg))
            bpy.data.objects.remove(so); so = bpy.data.objects.new(f'bp_strap{s}', me); bpy.context.scene.collection.objects.link(so)
            me.materials.append(trim)
            sw = so.modifiers.new('wrap', 'SHRINKWRAP'); sw.target = coat; sw.wrap_method = 'NEAREST_SURFACEPOINT'
            sw.wrap_mode = 'OUTSIDE_SURFACE'; sw.offset = 0.007
            sol = so.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.006
            bpy.context.view_layer.update(); attach(so, ch, 'Spine2')
    if lk in ('cop', 'cop2'):
        top_z = hp[:, 2].max(); hc = (hp.min(0) + hp.max(0)) / 2
        cap = P.police_cap('pcap_' + lk)
        cap.location = (hc[0], hc[1] + 0.012, top_z - 0.06); cap.scale = (1.1, 1.07, 1.06); cap.rotation_euler = (math.radians(7), 0, 0)
        bpy.context.view_layer.update()
        attach(cap, ch, 'Head'); ch['cap'] = cap
        # remove hair that is inside the cap (it pokes through otherwise)
        import bmesh
        for h in hair:
            bm = bmesh.new(); bm.from_mesh(h.data); mw = h.matrix_world
            cut = top_z - 0.058
            kill = [v for v in bm.verts if (mw @ v.co).z > cut]
            bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(h.data); bm.free()
    return ch


def seat_chair(arm, res, chair_name='SchoolChair_01', frames=None, floor_z=0.0):
    """measure where the seated body is (pants vertices under the pelvis) and put a real chair model there"""
    meshes = [o for o in mocap.body_meshes(arm) if 'Bottom' in o.data.materials[0].name]
    T = res.T
    f0, f1 = res.frames
    frames = frames or range(f0, f1 + 1, 6)
    seat = np.inf; hx = []; fw = []
    for f in frames:
        bpy.context.scene.frame_set(f)
        P = mesh_pts(meshes)
        hips = res.world_hips[f - f0]
        rel = P[:, :2] - hips[:2]
        sel = (np.linalg.norm(rel, axis=1) < 0.16) & (P[:, 2] < hips[2]) & (P[:, 2] > hips[2] - 0.3)
        if sel.any(): seat = min(seat, P[sel, 2].min())
        hx.append(hips)
    hips = np.mean(hx, 0)
    e, new = ph(chair_name)
    zs = []; ys = []
    for o in new:
        if o.type != 'MESH': continue
        for p in o.data.polygons:
            n = (o.matrix_world.to_3x3() @ p.normal).normalized(); c = o.matrix_world @ p.center
            if n.z > 0.9 and 0.3 < c.z < 0.6: zs.append(c.z); ys.append(c.y)
    s_top = max(zs)
    # chair stands on the floor; its height is matched to the measured seat (small z-scale)
    e.scale = (1, 1, (seat - 0.004 - floor_z) / s_top)
    e.location = (hips[0], hips[1], floor_z)
    bpy.context.view_layer.update()
    return e, new, seat, hips

CHARS = []

def animate(ch, items, at=(0, 0), heading=0.0, floor_z=0.0, start_frame=1):
    """mocap.apply at the origin facing -Y (the library double-rotates this glTF rig when
    given a heading), then move + turn the whole character. items: [(clip, start, end, blend, speed, hold), ...]"""
    seq = mocap.Sequence(30)
    for it in items:
        it = list(it) + [None] * (6 - len(it))
        clip, a, b, bl, sp, hold = it
        seq.add(clip, start=a, end=b, blend=0.3 if bl is None else bl, speed=1.0 if sp is None else sp, hold=0.0 if hold is None else hold)
    res = mocap.apply(ch['arm'], seq, start_frame=start_frame, at=(0, 0), heading=0)
    top = ch['arm']
    while top.parent is not None: top = top.parent
    Mx = Matrix.Translation((at[0], at[1], floor_z)) @ Matrix.Rotation(math.radians(heading), 4, 'Z')
    top.matrix_world = Mx @ top.matrix_world
    bpy.context.view_layer.update()
    R = np.array(Mx)[:3, :3]; t = np.array(Mx)[:3, 3]
    res.world_hips = res.hips @ R.T + t
    res.Mx = Mx
    res.floor_z = floor_z
    ch['res'] = res
    CHARS.append(ch)
    return res

def ground_z(x, y, z_from=5.0, ignore=()):
    """height of the first surface below (x, y, z_from)"""
    dg = bpy.context.evaluated_depsgraph_get()
    o = Vector((x, y, z_from))
    for _ in range(10):
        hit, loc, n, i, ob, m = bpy.context.scene.ray_cast(dg, o, Vector((0, 0, -1)))
        if not hit: return None
        if ob.name in ignore or not ob.visible_get():
            o = loc - Vector((0, 0, 0.001)); continue
        return loc.z
    return None
