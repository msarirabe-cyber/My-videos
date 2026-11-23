"""Bad Weed - shared scene code: asset import, character restyles, code-built props, lights.
Run inside Blender's python (bpy 4.2)."""
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, Euler

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # weed_short/
REPO = os.path.dirname(R)
A = os.path.join(REPO, 'assets')
PH = os.path.join(R, 'polyhaven')
TEX = os.path.join(R, 'tex')
sys.path.insert(0, os.path.join(REPO, 'mocap')); sys.path.insert(0, os.path.join(REPO, 'mocap', 'examples'))
import mocap, scene_utils as su


# ---------------------------------------------------------------- basics
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def render_setup(res=(540, 960), samples=32):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
    s.cycles.samples = samples; s.cycles.use_denoising = True
    s.cycles.max_bounces = 6; s.cycles.transparent_max_bounces = 8; s.cycles.transmission_bounces = 8
    s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = 100
    s.render.fps = 30
    s.render.use_motion_blur = False                       # CLAUDE.md: never motion blur
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    s.render.image_settings.file_format = 'PNG'
    if not s.camera:
        cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); s.collection.objects.link(cam); s.camera = cam
        cam.data.sensor_width = 36
    return s.camera


def mat(name, color, rough=0.6, metal=0.0, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def aim(cam, loc, target, lens=35, roll=0.0):
    cam.location = Vector(loc); cam.data.lens = lens
    q = (Vector(target) - cam.location).to_track_quat('-Z', 'Y')
    cam.rotation_euler = (q @ Euler((0, 0, math.radians(roll))).to_quaternion()).to_euler()


def still(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def new_objs(fn):
    before = set(bpy.data.objects); fn()
    return [o for o in bpy.data.objects if o not in before]


def roots(objs):
    return [o for o in objs if o.parent is None]


def bounds(objs):
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in objs:
        if o.type != 'MESH': continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    return mn, mx


def group(name, objs, loc=(0, 0, 0), rot_z=0.0, scale=1.0):
    """parent the import's top objects to one empty for easy placement"""
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    for r in roots(objs):
        r.parent = e
    e.location = loc; e.rotation_euler = (0, 0, math.radians(rot_z)); e.scale = (scale,) * 3
    bpy.context.view_layer.update()
    return e


def override_images():
    """swap textures that carried real text/logos for the cleaned copies in tex/"""
    fixed = {os.path.splitext(f)[0]: os.path.join(TEX, f) for f in os.listdir(TEX)}
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type != 'TEX_IMAGE' or not n.image: continue
            img = n.image
            stem = os.path.splitext(os.path.basename(img.filepath or img.name))[0]
            key = {'body_baseColor': 'car_body_baseColor'}.get(stem, stem)
            if key in fixed:
                new = bpy.data.images.load(fixed[key], check_existing=True)
                new.colorspace_settings.name = img.colorspace_settings.name
                n.image = new


# ---------------------------------------------------------------- sets
def import_usd(path, scale=0.01):
    objs = new_objs(lambda: bpy.ops.wm.usd_import(filepath=path))
    for r in roots(objs):
        r.scale = [v * scale for v in r.scale]
    bpy.context.view_layer.update()
    override_images()
    return objs


def import_gltf(path):
    objs = new_objs(lambda: bpy.ops.import_scene.gltf(filepath=path))
    bpy.context.view_layer.update()
    return objs


def living_room():
    objs = import_usd(os.path.join(A, 'buildings/living_room/Living_Room.usdz'))
    return group('LivingRoom', objs), objs


def shabby_house(loc=(0, 0, 0), rot=0.0, scale=0.027):
    objs = import_usd(os.path.join(A, 'buildings/suburban_shabby_house/Suburban_shabby_house.usdz'), 1.0)
    return group('ShabbyHouse', objs, loc, rot, scale), objs


def neighbor_house(loc, rot=0.0, scale=0.01):
    objs = import_usd(os.path.join(A, 'buildings/suburban_house/Suburban_House.usdz'), 1.0)
    return group('NeighborHouse', objs, loc, rot, scale), objs


def police_car(loc=(0, 0, 0), rot=0.0):
    objs = import_usd(os.path.join(A, 'vehicles/police_car_modern/Police_car.usdz'), 1.0)
    g = group('PoliceCar', objs, loc, rot, 0.01)
    return g, objs


def ph_model(name, loc=(0, 0, 0), rot=0.0, scale=1.0):
    objs = import_gltf(os.path.join(PH, name, name + '.gltf'))
    return group(name, objs, loc, rot, scale), objs


def ph_material(name, tex, scale=1.0, tint=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = bsdf(m)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale,) * 3
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(fname, color=True):
        key = {'Diffuse.jpg': '_diff_', 'Rough.jpg': '_rough_', 'Rough.png': '_rough_', 'nor_gl.jpg': '_nor_gl_', 'nor_gl.png': '_nor_gl_'}[fname]
        td = os.path.join(PH, tex, 'textures')
        c = [f for f in os.listdir(td) if key in f]
        if not c: return None
        p = os.path.join(td, c[0])
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(p)
        if not color: n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector']); return n
    d = img('Diffuse.jpg')
    if d:
        if tint:
            mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
            mx.inputs[2].default_value = (*tint, 1)
            nt.links.new(d.outputs[0], mx.inputs[1]); nt.links.new(mx.outputs[0], b.inputs['Base Color'])
        else:
            nt.links.new(d.outputs[0], b.inputs['Base Color'])
    r = img('Rough.jpg', False) or img('Rough.png', False)
    if r: nt.links.new(r.outputs[0], b.inputs['Roughness'])
    n = img('nor_gl.jpg', False) or img('nor_gl.png', False)
    if n:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs[0], nm.inputs['Color'])
        nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m


def plane(name, size_xy, loc, material, rot_z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = (size_xy[0], size_xy[1], 1)
    o.rotation_euler = (0, 0, math.radians(rot_z))
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(material)
    return o


def rounded_box(name, size, loc, material, bevel=0.02, segs=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    m = o.modifiers.new('bev', 'BEVEL'); m.width = bevel; m.segments = segs
    o.data.materials.append(material)
    for p in o.data.polygons: p.use_smooth = True
    return o


# ---------------------------------------------------------------- lights
def daylight(sun_rot=(math.radians(50), 0, math.radians(35)), sun=3.5, sky=1.0, hdr='sky.hdr'):
    s = bpy.context.scene
    w = bpy.data.worlds.new('World'); s.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(os.path.join(R, 'hdri', hdr))
    nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = sky
    sd = bpy.data.lights.new('Sun', 'SUN'); sd.energy = sun; sd.angle = math.radians(2)
    sd.color = (1.0, 0.96, 0.9)
    so = bpy.data.objects.new('Sun', sd); s.collection.objects.link(so); so.rotation_euler = sun_rot
    return so


def area(name, loc, target, energy, size=2.0, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size; l.color = color
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False; o.visible_transmission = False; o.visible_glossy = False   # light only, never a visible panel
    return o


def rim(target, from_dir, dist=2.5, energy=250, height=0.6):
    """rim light behind a character (from_dir = unit xy vector pointing from character to the light)"""
    t = Vector(target); d = Vector((from_dir[0], from_dir[1], 0)).normalized()
    return area('Rim', t + d * dist + Vector((0, 0, height)), t, energy, 1.2, (1.0, 0.97, 0.92))


# ---------------------------------------------------------------- characters
def _swap_base(m, color, noise_scale=180.0, noise_amt=0.10, keep_tex=0.0, bump=0.0, rough=0.88, k=1.0):
    """k = object-space units per metre of the mesh this material is on (noise scales are per metre)"""
    """replace a glTF material's base colour with a fabric colour (optionally mixed with the
    original texture's shading so folds/seams stay)."""
    nt = m.node_tree; b = bsdf(m)
    old = b.inputs['Base Color'].links[0].from_node if b.inputs['Base Color'].links else None
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = noise_scale / k
    nz.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    c0 = tuple(max(0, v * (1 - noise_amt)) for v in color); c1 = tuple(min(1, v * (1 + noise_amt)) for v in color)
    ramp.color_ramp.elements[0].color = (*c0, 1); ramp.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(nz.outputs['Fac'], ramp.inputs[0])
    out = ramp.outputs[0]
    if old is not None and keep_tex > 0:
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(old.outputs[0], bw.inputs[0])
        # shading from the texture's luminance, normalised around 1
        mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'MULTIPLY_ADD'
        mth.inputs[1].default_value = keep_tex * 2.2; mth.inputs[2].default_value = 1 - keep_tex
        nt.links.new(bw.outputs[0], mth.inputs[0])
        mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1
        nt.links.new(out, mul.inputs[1]); nt.links.new(mth.outputs[0], mul.inputs[2]); out = mul.outputs[0]
    nt.links.new(out, b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 0.0
    for l in list(b.inputs['Roughness'].links) + list(b.inputs['Metallic'].links) + list(b.inputs['Specular Tint'].links): nt.links.remove(l)
    b.inputs['Specular Tint'].default_value = (1, 1, 1, 1)
    b.inputs['IOR'].default_value = 1.45          # spec/gloss glTF imports use IOR 1000 (mirror) - fabric is 1.45
    b.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.3
    if bump > 0:
        nz2 = nt.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 14 / k; nz2.inputs['Detail'].default_value = 3
        nz2.inputs['Distortion'].default_value = 1.5
        nt.links.new(tc.outputs['Object'], nz2.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.0015
        nt.links.new(nz2.outputs['Fac'], bp.inputs['Height'])
        if b.inputs['Normal'].links:
            nt.links.new(b.inputs['Normal'].links[0].from_socket, bp.inputs['Normal'])
        nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


def _tint_tex(m, mult, sat=1.0):
    nt = m.node_tree; b = bsdf(m)
    if not b.inputs['Base Color'].links: return
    src = b.inputs['Base Color'].links[0].from_socket
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat
    nt.links.new(src, hs.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
    mx.inputs[2].default_value = (*mult, 1)
    nt.links.new(hs.outputs[0], mx.inputs[1]); nt.links.new(mx.outputs[0], b.inputs['Base Color'])


def obj_k(o):
    return (o.matrix_world.inverted().to_3x3() @ Vector((1, 0, 0))).length


def meshes_by_mat(objs):
    d = {}
    for o in objs:
        if o.type == 'MESH' and o.data.materials and o.data.materials[0]:
            d[o.data.materials[0].name.split('.')[0]] = o
    return d


def _fresh_materials(objs, tag):
    """give this copy its own materials so restyles don't leak between copies"""
    for o in objs:
        if o.type == 'MESH':
            for i, m in enumerate(o.data.materials):
                if m: o.data.materials[i] = m.copy(); o.data.materials[i].name = f'{tag}_{m.name}'


def bone_world(arm, name):
    b = next(b for b in arm.data.bones if b.name.startswith('mixamorig:' + name + '_') or b.name == 'mixamorig:' + name)
    return arm.matrix_world @ b.head_local, b


def parent_to_bone(obj, arm, bname):
    _, b = bone_world(arm, bname)
    mw = obj.matrix_world.copy()
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = b.name
    bpy.context.view_layer.update()
    obj.matrix_world = mw


def mesh_point_cloud(objs):
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    return np.concatenate(pts)


def surface_hit(objs, origin, direction):
    """first hit on the evaluated meshes (rest pose) - used to stick badges onto clothes"""
    dg = bpy.context.evaluated_depsgraph_get(); best = None
    for o in objs:
        e = o.evaluated_get(dg); inv = e.matrix_world.inverted()
        o_l = inv @ Vector(origin); d_l = (inv.to_3x3() @ Vector(direction)).normalized()
        ok, loc, nor, _ = e.ray_cast(o_l, d_l)
        if ok:
            w = e.matrix_world @ loc
            dist = (w - Vector(origin)).length
            if best is None or dist < best[0]:
                best = (dist, w, (e.matrix_world.to_3x3() @ nor).normalized())
    return best


def load_character(kind, height, tag):
    path = os.path.join(A, 'characters', kind, 'scene.gltf')
    root, arm, meshes = su.import_character(path, height, (0, 0, 0), name=tag)
    objs = [o for o in bpy.data.objects if o == root or root in o.children_recursive or o in root.children_recursive]
    objs = [root] + list(root.children_recursive)
    _fresh_materials(objs, tag)
    return root, arm, meshes, objs


def idiot():
    """mr_man_walking restyled: messy hair, wrinkled oversized hoodie, grey sweatpants, socks + slides"""
    root, arm, meshes, objs = load_character('mr_man_walking', 1.78, 'Idiot')
    mm = meshes_by_mat(objs)
    for k in ('Idiot_Eyewearmat', 'Idiot_Moustachemat', 'Idiot_Beardmat'):
        if k in mm: mm[k].hide_render = True; mm[k].hide_viewport = True
    # hoodie: faded mustard-green cotton, the shirt's folds kept, extra wrinkles, a bit oversized
    top = mm['Idiot_Topmat']
    HOOD = (0.17, 0.20, 0.11)
    _swap_base(top.data.materials[0], HOOD, 300, 0.08, keep_tex=0.0, bump=0.5, rough=0.95, k=obj_k(top))
    cut_collar(top, arm)
    tm = top.data.materials[0]; tb = bsdf(tm)
    # drop the dress-shirt normal map (buttons / placket); keep only cotton wrinkles
    for l in list(tb.inputs['Normal'].links):
        if l.from_node.type == 'NORMAL_MAP': tm.node_tree.links.remove(l)
    for n in tm.node_tree.nodes:
        if n.type == 'BUMP' and n.inputs['Normal'].links: tm.node_tree.links.remove(n.inputs['Normal'].links[0])
    hoodie_details(top, arm)
    # keep the displace after the armature so it inflates the posed shirt
    # sweatpants: heather grey fleece
    bot = mm['Idiot_Bottommat']
    _swap_base(bot.data.materials[0], (0.42, 0.42, 0.43), 400, 0.12, keep_tex=0.3, bump=0.3, k=obj_k(bot))
    # socks + slides: white socks, black rubber slide (sole + strap)
    sh = mm['Idiot_Shoesmat']; m = sh.data.materials[0]; nt = m.node_tree; b = bsdf(m)
    for l in list(b.inputs['Base Color'].links): nt.links.remove(l)
    pts = mesh_point_cloud([sh]); zmin, zmax = pts[:, 2].min(), pts[:, 2].max()
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    # Object coords of a skinned mesh = rest pose; normalise height of the shoe
    inv = sh.matrix_world.inverted()
    lz0 = (inv @ Vector((0, 0, zmin))).z; lz1 = (inv @ Vector((0, 0, zmax))).z
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    axis = 'Z' if abs(lz1 - lz0) > 1e-4 else 'Y'
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = min(lz0, lz1)
    mr.inputs['From Max'].default_value = max(lz0, lz1)
    nt.links.new(sep.outputs[axis], mr.inputs['Value'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.02, 0.02, 0.025, 1)
    e[1].position = 0.28; e[1].color = (0.85, 0.85, 0.83, 1)
    nt.links.new(mr.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    # messy hair: lumpy, uneven, a bit bigger
    hair = mm['Idiot_Hairmat']
    tx = bpy.data.textures.new('messy', 'CLOUDS'); tx.noise_scale = 0.035; tx.noise_depth = 2
    bm = bmesh.new(); bm.from_mesh(hair.data)          # real geometry (keeps weights) so mocap checks see the same verts
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True, smooth=0.6)
    bm.to_mesh(hair.data); bm.free()
    d = hair.modifiers.new('messy', 'DISPLACE'); d.texture = tx; d.strength = 0.03; d.mid_level = 0.3
    d.texture_coords = 'LOCAL'
    hm = hair.data.materials[0]; _tint_tex(hm, (0.55, 0.42, 0.30), 0.9)
    # hood (lies on the upper back) + drawstrings
    hood = build_hood(arm, [top], HOOD)
    return dict(root=root, arm=arm, meshes=meshes, objs=objs, hood=hood)


def shirt_patch(top, name, keep, material, push=0.004):
    """copy part of the shirt (deforms with it via the same armature) pushed outward - zipper, pocket"""
    o = top.copy(); o.data = top.data.copy(); o.name = name
    bpy.context.scene.collection.objects.link(o)
    for m in list(o.modifiers):
        if m.type != 'ARMATURE': o.modifiers.remove(m)
    mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(mw @ v.co)], context='VERTS')
    bm.to_mesh(o.data); bm.free()
    o.data.materials.clear(); o.data.materials.append(material)
    d = o.modifiers.new('push', 'DISPLACE'); d.strength = push; d.mid_level = 0
    s = o.modifiers.new('thick', 'SOLIDIFY'); s.thickness = 0.002
    return o


def hoodie_details(top, arm):
    """zipper stripe + kangaroo-pocket seams, painted in the shader in rest-pose (object) space so they
    stay glued to the cloth when it deforms"""
    m = top.data.materials[0]; nt = m.node_tree; b = bsdf(m)
    hips, _ = bone_world(arm, 'Hips'); neck, _ = bone_world(arm, 'Neck')
    inv = top.matrix_world.inverted(); i3 = inv.to_3x3()
    c = inv @ Vector((neck.x, 0, 0))
    ax_x = (i3 @ Vector((1, 0, 0))); ax_f = (i3 @ Vector((0, -1, 0))); ax_z = (i3 @ Vector((0, 0, 1)))
    k = ax_x.length                                     # local units per metre
    tc = nt.nodes.new('ShaderNodeTexCoord')
    def coord(axis, origin):
        sub = nt.nodes.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'
        nt.links.new(tc.outputs['Object'], sub.inputs[0]); sub.inputs[1].default_value = origin
        dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
        nt.links.new(sub.outputs[0], dot.inputs[0]); dot.inputs[1].default_value = axis.normalized() / k
        return dot.outputs['Value']                       # metres along axis
    X = coord(ax_x, c); F = coord(ax_f, c); Z = coord(ax_z, inv @ Vector((0, 0, 0)))
    def rng(v, lo, hi, soft=0.002):
        a1 = nt.nodes.new('ShaderNodeMapRange'); a1.inputs['From Min'].default_value = lo - soft; a1.inputs['From Max'].default_value = lo
        a2 = nt.nodes.new('ShaderNodeMapRange'); a2.inputs['From Min'].default_value = hi + soft; a2.inputs['From Max'].default_value = hi
        nt.links.new(v, a1.inputs['Value']); nt.links.new(v, a2.inputs['Value'])
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
        nt.links.new(a1.outputs[0], mu.inputs[0]); nt.links.new(a2.outputs[0], mu.inputs[1]); return mu.outputs[0]
    def mul(a_, b_):
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(a_, mu.inputs[0]); nt.links.new(b_, mu.inputs[1]); return mu.outputs[0]
    def add(a_, b_):
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MAXIMUM'; nt.links.new(a_, mu.inputs[0]); nt.links.new(b_, mu.inputs[1]); return mu.outputs[0]
    front = rng(F, 0.03, 1.0, 0.01)
    zipm = mul(mul(rng(X, -0.007, 0.007, 0.001), front), rng(Z, hips.z - 0.05, neck.z, 0.002))
    p0, p1 = hips.z + 0.03, hips.z + 0.19
    inside = mul(mul(rng(X, -0.125, 0.125, 0.0), rng(Z, p0, p1, 0.0)), front)
    inner = mul(mul(rng(X, -0.117, 0.117, 0.0), rng(Z, p0 + 0.008, p1 - 0.008, 0.0)), front)
    sub = nt.nodes.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; nt.links.new(inside, sub.inputs[0]); nt.links.new(inner, sub.inputs[1])
    seam = sub.outputs[0]
    col = b.inputs['Base Color'].links[0].from_socket
    m1 = nt.nodes.new('ShaderNodeMixRGB'); m1.inputs[2].default_value = (0.02, 0.02, 0.02, 1)
    nt.links.new(zipm, m1.inputs[0]); nt.links.new(col, m1.inputs[1])
    m2 = nt.nodes.new('ShaderNodeMixRGB'); m2.blend_type = 'MULTIPLY'; m2.inputs[2].default_value = (0.45, 0.45, 0.45, 1)
    nt.links.new(seam, m2.inputs[0]); nt.links.new(m1.outputs[0], m2.inputs[1])
    nt.links.new(m2.outputs[0], b.inputs['Base Color'])
    # seam + zipper teeth relief
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.003
    nt.links.new(add(seam, zipm), bp.inputs['Height'])
    if b.inputs['Normal'].links:
        nt.links.new(b.inputs['Normal'].links[0].from_socket, bp.inputs['Normal'])
    nt.links.new(bp.outputs[0], b.inputs['Normal'])


def cut_collar(top, arm):
    """remove the dress-shirt collar + top of the button placket -> crew neckline of a hoodie"""
    neck, _ = bone_world(arm, 'Neck')
    mw = top.matrix_world; inv = mw.inverted()
    bm = bmesh.new(); bm.from_mesh(top.data)
    kill = [v for v in bm.verts if (mw @ v.co).z > neck.z - 0.005]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    # flatten the shirt buttons on the placket (a hoodie has a zip, not buttons)
    ys = [(mw @ v.co).y for v in bm.verts]; fy = min(ys)
    plk = [v for v in bm.verts if abs((mw @ v.co).x - neck.x - 0.02) < 0.035 and (mw @ v.co).y < fy + 0.05]
    for _ in range(12):
        bmesh.ops.smooth_vert(bm, verts=plk, factor=0.6, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(top.data); bm.free()


def build_hood(arm, cloth, color):
    neck, _ = bone_world(arm, 'Neck'); sp2, _ = bone_world(arm, 'Spine2')
    pts = mesh_point_cloud(cloth)
    # back surface of the shirt just under the neck
    hit = surface_hit(cloth, neck + Vector((0, 0.5, -0.06)), (0, -1, 0))
    back_y = hit[1].y if hit else neck.y + 0.09
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1)
    h = bpy.context.object; h.name = 'Hood'
    bm = bmesh.new(); bm.from_mesh(h.data)
    # keep the back half (open toward the front/top) - a slumped hood
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.15 or v.co.z > 0.55], context='VERTS')
    bm.to_mesh(h.data); bm.free()
    h.scale = (0.17, 0.07, 0.13)
    h.location = (neck.x, back_y + 0.045, neck.z - 0.10)
    h.rotation_euler = (math.radians(-12), 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    s = h.modifiers.new('thick', 'SOLIDIFY'); s.thickness = 0.012; s.offset = 1
    tx = bpy.data.textures.new('hoodfold', 'CLOUDS'); tx.noise_scale = 0.05
    d = h.modifiers.new('folds', 'DISPLACE'); d.texture = tx; d.strength = 0.012
    h.modifiers.new('sub', 'SUBSURF').levels = 1
    m = mat('hood_cotton', color, 0.92); _swap_base(m, color, 300, 0.08, bump=0.35)
    h.data.materials.append(m)
    for p in h.data.polygons: p.use_smooth = True
    parent_to_bone(h, arm, 'Spine2')
    # thick ribbed neckline roll (where the hood is sewn on) covering the cut edge
    body = [o for o in arm.children_recursive if o.type == 'MESH' and o.data.materials and o.data.materials[0]
            and o.data.materials[0].name.endswith('Bodymat_1') or (o.type == 'MESH' and o.name.startswith('Object_11'))]
    bp = mesh_point_cloud(body)
    tp = mesh_point_cloud(cloth); tp = tp[np.abs(tp[:, 0] - neck.x) < 0.12]
    zlow = tp[:, 2].max() - 0.03                       # just under the top of the (cut) shirt
    band = bp[(np.abs(bp[:, 0] - neck.x) < 0.09) & (bp[:, 2] > zlow) & (bp[:, 2] < zlow + 0.03)]
    cx, cy = band[:, 0].mean(), band[:, 1].mean()
    rx = (band[:, 0].max() - band[:, 0].min()) / 2; ry = (band[:, 1].max() - band[:, 1].min()) / 2
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.2, major_segments=48, minor_segments=12,
                                     location=(cx, cy, zlow + 0.012))
    ring = bpy.context.object; ring.name = 'HoodRoll'; ring.scale = (rx + 0.016, ry + 0.016, 0.2)
    ring.rotation_euler = (math.radians(10), 0, 0)
    bpy.ops.object.transform_apply(rotation=True, scale=True)
    ring.data.materials.append(h.data.materials[0]); ring.modifiers.new('sub', 'SUBSURF').levels = 1
    for p in ring.data.polygons: p.use_smooth = True
    parent_to_bone(ring, arm, 'Spine2')
    # drawstrings on the chest
    strings = []
    for sx in (-0.045, 0.045):
        hit = surface_hit(cloth, neck + Vector((sx, -0.5, -0.10)), (0, 1, 0))
        if not hit: continue
        p = hit[1]
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.0035, depth=0.16, location=p + Vector((0, -0.006, -0.08)))
        c = bpy.context.object; c.name = 'Drawstring'
        c.data.materials.append(mat('string', (0.85, 0.84, 0.8), 0.8))
        for q in c.data.polygons: q.use_smooth = True
        parent_to_bone(c, arm, 'Spine2'); strings.append(c)
    return [h, ring] + strings


def officer(kind, tag, height=1.82, skin=None, hair=None):
    """generic police uniform: dark-blue shirt/coat + trousers, black shoes, peaked cap, plain gold badge"""
    root, arm, meshes, objs = load_character(kind, height, tag)
    mm = meshes_by_mat(objs)
    navy = (0.018, 0.026, 0.06)
    for key, keep, bump in (('Topmat', 0.25, 0.15), ('Outfit_Top', 0.45, 0.1), ('Bottommat', 0.25, 0.1), ('Outfit_Bottom', 0.4, 0.1)):
        for n, o in mm.items():
            if n.endswith(key) or n.endswith('Wolf3D_' + key):
                _swap_base(o.data.materials[0], navy, 400, 0.12, keep_tex=keep, bump=bump, k=obj_k(o))
    for n, o in mm.items():
        if n.endswith('Shoesmat') or n.endswith('Outfit_Footwear'):
            _tint_tex(o.data.materials[0], (0.25, 0.25, 0.27), 0.0)
        if n.endswith('Eyewearmat') or n.endswith('Glasses'):
            o.hide_render = True; o.hide_viewport = True
        if n.endswith('Beardmat'):
            o.hide_render = True; o.hide_viewport = True
        if hair and (n.endswith('Hairmat') or n.endswith('Wolf3D_Hair')):
            _tint_tex(o.data.materials[0], hair, 0.8)
        if skin and (n.endswith('Bodymat') or n.endswith('Bodymat_0') or n.endswith('Bodymat_1') or n.endswith('Skin') or n.endswith('Wolf3D_Body')):
            _tint_tex(o.data.materials[0], skin, 1.0)
    cloth = [o for n, o in mm.items() if n.endswith('Topmat') or n.endswith('Outfit_Top')]
    hairm = [o for n, o in mm.items() if n.endswith('Hairmat') or n.endswith('Wolf3D_Hair')]
    cap = build_cap(arm, hairm + [o for o in meshes if o not in cloth])
    badge = build_badge(arm, cloth)
    return dict(root=root, arm=arm, meshes=meshes, objs=objs, cap=cap, badge=badge)


def build_cap(arm, head_objs):
    head, _ = bone_world(arm, 'Head'); top, _ = bone_world(arm, 'HeadTop_End')
    pts = mesh_point_cloud(head_objs)
    sel = pts[pts[:, 2] > head.z + 0.04]
    cx, cy = sel[:, 0].mean(), sel[:, 1].mean()
    zt = sel[:, 2].max()
    hw = (np.percentile(sel[:, 0], 98) - np.percentile(sel[:, 0], 2)) / 2
    hd = (np.percentile(sel[:, 1], 98) - np.percentile(sel[:, 1], 2)) / 2
    r = max(hw, hd) + 0.012
    navy = mat('cap_navy', (0.03, 0.045, 0.1), 0.6)
    black = mat('cap_band', (0.01, 0.01, 0.012), 0.35)
    visor_m = mat('cap_visor', (0.005, 0.005, 0.006), 0.15)
    gold = mat('gold', (0.85, 0.62, 0.22), 0.3, 1.0)
    zb = zt - 0.075                                   # band bottom sits on the head
    parts = []
    # band
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=0.045, location=(cx, cy, zb + 0.0225))
    b = bpy.context.object; b.scale = (1.0, hd / hw if hw > 0 else 1, 1) if False else (1, 1, 1)
    b.data.materials.append(black); parts.append(b)
    # crown: flared top
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r, radius2=r * 1.22, depth=0.05, location=(cx, cy, zb + 0.07))
    c = bpy.context.object; c.data.materials.append(navy); parts.append(c)
    # visor: a curved flat crescent at the front (-Y)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r * 1.02, depth=0.006, location=(cx, cy - r * 0.35, zb + 0.004))
    v = bpy.context.object
    bm = bmesh.new(); bm.from_mesh(v.data)
    bmesh.ops.delete(bm, geom=[q for q in bm.verts if q.co.y > -0.25], context='VERTS')
    bm.to_mesh(v.data); bm.free()
    v.rotation_euler = (math.radians(-14), 0, 0); v.data.materials.append(visor_m); parts.append(v)
    # plain badge on the front of the crown (no text)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.016, depth=0.004, location=(cx, cy - r * 1.08, zb + 0.065),
                                        rotation=(math.radians(90), 0, 0))
    g = bpy.context.object; g.data.materials.append(gold); parts.append(g)
    for p in parts:
        p.modifiers.new('bev', 'BEVEL').width = 0.0015
        for q in p.data.polygons: q.use_smooth = True
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[1]
    bpy.ops.object.join(); cap = bpy.context.object; cap.name = 'Cap'
    parent_to_bone(cap, arm, 'Head')
    return cap


def build_badge(arm, cloth):
    sp2, _ = bone_world(arm, 'Spine2'); neck, _ = bone_world(arm, 'Neck')
    z = neck.z - 0.13
    hit = surface_hit(cloth, Vector((sp2.x + 0.085, sp2.y - 0.6, z)), (0, 1, 0))   # character's left chest (+X)
    if not hit: return None
    p, n = hit[1], hit[2]
    bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=0.028, depth=0.004, location=p + n * 0.003)
    b = bpy.context.object; b.name = 'Badge'
    b.rotation_euler = n.to_track_quat('Z', 'Y').to_euler()
    b.modifiers.new('bev', 'BEVEL').width = 0.001
    b.data.materials.append(mat('badge_gold', (0.85, 0.62, 0.22), 0.3, 1.0))
    parent_to_bone(b, arm, 'Spine2')
    return b


# ---------------------------------------------------------------- props (code-built, realistic)
def _smooth(o):
    for p in o.data.polygons: p.use_smooth = True


def plastic_mat(name='clear_plastic', tint=(0.96, 0.97, 0.98)):
    """thin clear plastic film: transmissive but no lens refraction (IOR ~1), glossy reflections"""
    m = mat(name, tint, 0.15, 0.0, **{'Transmission Weight': 0.97, 'IOR': 1.03, 'Specular IOR Level': 1.0,
                                      'Coat Weight': 0.35, 'Coat Roughness': 0.05})
    return m


def bud_mat():
    m = bpy.data.materials.new('dry_bud'); m.use_nodes = True; nt = m.node_tree; b = bsdf(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeValToRGB'); e = rp.color_ramp.elements
    e[0].position = 0.35; e[0].color = (0.035, 0.045, 0.022, 1)       # dull, dry grey-green
    e[1].position = 0.6; e[1].color = (0.09, 0.10, 0.055, 1)
    el = rp.color_ramp.elements.new(0.78); el.color = (0.24, 0.16, 0.07, 1)   # dry brown bits
    nt.links.new(nz.outputs['Fac'], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.4; bp.inputs['Distance'].default_value = 0.0005
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.95
    return m


def bud(name, length, rnd, material):
    """one small dry bud: a tapered cluster of tiny calyxes + a few curled sugar leaves. Origin at its centre."""
    parts = []
    n = int(60 * length / 0.025) + 20
    for i in range(n):
        t = rnd.random()                                   # 0 = base, 1 = tip
        z = (t - 0.5) * length
        r = length * 0.26 * (1.0 - 0.8 * t ** 1.3) * math.sqrt(rnd.random())
        a = rnd.random() * math.tau
        sz = length * rnd.uniform(0.07, 0.11) * (1.0 - 0.45 * t)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=sz, location=(r * math.cos(a), r * math.sin(a) * 0.8, z))
        c = bpy.context.object; c.scale = (0.75, 0.75, 1.35)
        c.rotation_euler = (rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), a); parts.append(c)
    for i in range(3):                                     # dried, curled sugar leaves
        bpy.ops.mesh.primitive_plane_add(size=1)
        l = bpy.context.object; l.scale = (length * 0.12, length * 0.38, 1)
        bpy.ops.object.transform_apply(scale=True)
        for v in l.data.vertices:
            v.co.x *= max(0.05, 1 - abs(v.co.y) / (length * 0.2)); v.co.z = (v.co.x ** 2) * 60
        l.location = (0, 0, (rnd.random() - 0.6) * length * 0.6)
        l.rotation_euler = (math.radians(rnd.uniform(50, 80)), 0, rnd.random() * math.tau)
        sol = l.modifiers.new('t', 'SOLIDIFY'); sol.thickness = 0.0004; parts.append(l)
    for o in parts:
        o.data.materials.append(material)
        for p in o.data.polygons: p.use_smooth = True
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
    o = bpy.context.object; o.name = name
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    return o


def weed_bag(name='WeedBag'):
    """small clear zip bag (8 x 10 cm) with three sad, dry, crumbly grey-green buds lying at the bottom.
    Origin = bag centre; bag hangs along Z (zip at +Z), faces -Y."""
    hx, hy, hz = 0.04, 0.011, 0.05
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=30, size=1)
    f = bpy.context.object; f.scale = (2 * hx, 2 * hz, 1); bpy.ops.object.transform_apply(scale=True)
    me = f.data; bm = bmesh.new(); bm.from_mesh(me)
    # front + back sheets puffed in the middle, sealed flat along the edges
    back = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])
    bv = [g for g in back['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.reverse_faces(bm, faces=[g for g in back['geom'] if isinstance(g, bmesh.types.BMFace)])
    def puff(x, y):
        u = min(1.0, abs(x) / hx); w = min(1.0, max(0.0, (y + hz) / (2 * hz)))   # w: 0 bottom .. 1 top
        prof = (1 - u ** 4) ** 0.6 * min(1.0, w / 0.15) ** 0.5 * (1.0 if w < 0.8 else max(0.0, (0.9 - w) / 0.1))
        return hy * max(0.0, prof) * (1.25 - 0.5 * w)                # fuller at the bottom (buds sag there)
    bvs = set(bv)
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        d = puff(x, y)
        v.co = Vector((x, (d if v in bvs else -d), y))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bm.to_mesh(me); bm.free()
    f.name = name; bag = f
    tx = bpy.data.textures.new('crinkle', 'VORONOI'); tx.noise_scale = 0.008
    d = bag.modifiers.new('crinkle', 'DISPLACE'); d.texture = tx; d.strength = 0.0006; d.texture_coords = 'LOCAL'
    bag.data.materials.append(plastic_mat()); _smooth(bag)
    # zip seal + the flat welded top strip
    z = rounded_box('Zip', (2 * hx, 0.003, 0.005), (0, 0, hz - 0.011), mat('zip', (0.75, 0.82, 0.9), 0.25, 0.0,
                    **{'Transmission Weight': 0.7, 'IOR': 1.05}), 0.0012, 2)
    z.parent = bag
    # buds resting on the bottom of the bag (bottom inner surface ~ -hz + 0.004)
    bm_ = bud_mat(); rnd = random.Random(11)
    buds = []
    for i, (x, L, ry) in enumerate([(-0.020, 0.028, 1.45), (0.020, 0.025, -1.6), (0.0005, 0.020, 0.25)]):
        b = bud(f'Bud{i}', L, rnd, bm_)
        b.rotation_euler = (rnd.uniform(-0.15, 0.15), ry, 0)
        b.scale = (1, 0.7, 1)                                   # squashed flat by the bag
        b.location = (x, 0, 0); b.parent = bag; buds.append(b)
    bpy.context.view_layer.update()
    inv = bag.matrix_world.inverted()
    def zr(o):
        zs = [(inv @ (o.matrix_world @ Vector(c))).z for c in o.bound_box]; return min(zs), max(zs)
    for b in buds:                                              # all three rest on the bottom seam
        b.location.z += (-hz + 0.0035) - zr(b)[0]
    for i in range(16):                                         # crumbs
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.uniform(0.0008, 0.0018),
                                              location=(rnd.uniform(-0.03, 0.03), rnd.uniform(-0.002, 0.002), -hz + 0.006 + rnd.uniform(0, 0.002)))
        c = bpy.context.object; c.data.materials.append(bm_); c.parent = bag
    return bag


def phone(name='Phone'):
    """generic smartphone 7.2 x 15 x 0.8 cm; screen = plain dial pad (no digits)"""
    bpy.ops.mesh.primitive_cube_add(size=1)
    p = bpy.context.object; p.name = name; p.scale = (0.072, 0.008, 0.150); bpy.ops.object.transform_apply(scale=True)
    b = p.modifiers.new('bev', 'BEVEL'); b.width = 0.0035; b.segments = 5; _smooth(p)
    p.data.materials.append(mat('phone_body', (0.03, 0.03, 0.035), 0.3, 0.6))
    # screen
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -0.00405, 0), rotation=(math.radians(90), 0, 0))
    s = bpy.context.object; s.scale = (0.066, 0.142, 1); bpy.ops.object.transform_apply(scale=True)
    m = bpy.data.materials.new('phone_screen'); m.use_nodes = True; nt = m.node_tree; bb = bsdf(m)
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.join(TEX, 'phone_dialpad.png'))
    nt.links.new(im.outputs[0], bb.inputs['Base Color']); nt.links.new(im.outputs[0], bb.inputs['Emission Color'])
    bb.inputs['Emission Strength'].default_value = 1.2; bb.inputs['Roughness'].default_value = 0.08
    s.data.materials.append(m); s.parent = p
    # UVs of the plane map 0..1 -> fine
    return p


def handcuffs(name='Handcuffs'):
    """chain handcuffs lying flat (origin at the bottom, centre of the chain)"""
    steel = mat('steel', (0.72, 0.73, 0.75), 0.2, 1.0)
    parts = []
    for sx in (-0.058, 0.058):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.033, minor_radius=0.004, major_segments=48, minor_segments=8,
                                         location=(sx, 0, 0.004))
        t = bpy.context.object; t.scale = (1, 1, 1.6); parts.append(t)          # flat-sided steel bow
        hx = sx * 0.53
        h = rounded_box('housing', (0.026, 0.014, 0.012), (hx, 0, 0.006), steel, 0.003, 2); parts.append(h)
    for i, x in enumerate((-0.016, -0.005, 0.005, 0.016)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.0055, minor_radius=0.0014, major_segments=16, minor_segments=6,
                                         location=(x, 0, 0.0055), rotation=(math.radians(90) if i % 2 else 0, 0, 0))
        l = bpy.context.object; l.scale = (1.4, 1, 1) if i % 2 == 0 else (1.4, 1, 1); parts.append(l)
    for o in parts:
        if not o.data.materials: o.data.materials.append(steel)
        _smooth(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
    c = bpy.context.object; c.name = name
    zmin = min(v.co.z for v in c.data.vertices)
    for v in c.data.vertices: v.co.z -= zmin
    return c


def evidence_bag(name='EvidenceBag'):
    """clear plastic evidence pouch 25 x 35 cm (front + back sheets, sealed sides/bottom, open top), plain white
    label panel and red seal strip (no text). Origin = centre; opening at +Z, front faces -Y."""
    hx, hz = 0.125, 0.175
    sheets = []
    for sgn in (-1, 1):
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=32, size=1, rotation=(math.radians(90), 0, 0))
        g = bpy.context.object; g.scale = (2 * hx, 2 * hz, 1); bpy.ops.object.transform_apply(scale=True, rotation=True)
        for v in g.data.vertices:
            w = (v.co.z + hz) / (2 * hz)
            v.co.y = sgn * 0.024 * max(0.0, math.cos(v.co.x / hx * math.pi / 2)) ** 0.5 * min(1.0, w / 0.25) ** 0.5
        sheets.append(g)
    bpy.ops.object.select_all(action='DESELECT')
    for g in sheets: g.select_set(True)
    bpy.context.view_layer.objects.active = sheets[0]; bpy.ops.object.join()
    b = bpy.context.object; b.name = name
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-5)
    bpy.ops.object.mode_set(mode='OBJECT')
    s_ = b.modifiers.new('thick', 'SOLIDIFY'); s_.thickness = 0.0008
    tx = bpy.data.textures.new('ebcrinkle', 'VORONOI'); tx.noise_scale = 0.03
    d = b.modifiers.new('crinkle', 'DISPLACE'); d.texture = tx; d.strength = 0.0008
    # printed-on blank white label (front) and red seal strip: painted in the shader so they sit exactly on the film
    m = plastic_mat('evidence_plastic'); nt = m.node_tree; pb = bsdf(m)
    pb.inputs['Transmission Weight'].default_value = 0.8; pb.inputs['Roughness'].default_value = 0.3   # a bit milkier: the pouch reads
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    def band(src, lo, hi):
        a1 = nt.nodes.new('ShaderNodeMath'); a1.operation = 'GREATER_THAN'; a1.inputs[1].default_value = lo; nt.links.new(src, a1.inputs[0])
        a2 = nt.nodes.new('ShaderNodeMath'); a2.operation = 'LESS_THAN'; a2.inputs[1].default_value = hi; nt.links.new(src, a2.inputs[0])
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(a1.outputs[0], mu.inputs[0]); nt.links.new(a2.outputs[0], mu.inputs[1])
        return mu.outputs[0]
    def mul(a_, b_):
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(a_, mu.inputs[0]); nt.links.new(b_, mu.inputs[1]); return mu.outputs[0]
    label = mul(mul(band(sep.outputs['X'], -0.075, 0.075), band(sep.outputs['Z'], -0.125, -0.045)), band(sep.outputs['Y'], -1, -0.001))
    seal = band(sep.outputs['Z'], 0.142, 0.158)
    sh_l = nt.nodes.new('ShaderNodeBsdfPrincipled'); sh_l.inputs['Base Color'].default_value = (0.92, 0.92, 0.9, 1); sh_l.inputs['Roughness'].default_value = 0.7
    sh_s = nt.nodes.new('ShaderNodeBsdfPrincipled'); sh_s.inputs['Base Color'].default_value = (0.6, 0.05, 0.05, 1); sh_s.inputs['Roughness'].default_value = 0.4
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    m1 = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(label, m1.inputs[0]); nt.links.new(pb.outputs[0], m1.inputs[1]); nt.links.new(sh_l.outputs[0], m1.inputs[2])
    m2 = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(seal, m2.inputs[0]); nt.links.new(m1.outputs[0], m2.inputs[1]); nt.links.new(sh_s.outputs[0], m2.inputs[2])
    nt.links.new(m2.outputs[0], out.inputs['Surface'])
    b.data.materials.append(m); _smooth(b)
    return b


def soda_can(name, color):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.033, depth=0.122)
    c = bpy.context.object; c.name = name
    bm = bmesh.new(); bm.from_mesh(c.data)
    for v in bm.verts:                   # necked top + domed bottom
        if v.co.z > 0.05: v.co.x *= 0.82; v.co.y *= 0.82
        if v.co.z < -0.055: v.co.x *= 0.88; v.co.y *= 0.88
    bm.to_mesh(c.data); bm.free()
    c.modifiers.new('bev', 'BEVEL').width = 0.004; _smooth(c)
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True; nt = m.node_tree; b = bsdf(m)
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.interpolation = 'CONSTANT'
    e = rp.color_ramp.elements; e[0].position = 0; e[0].color = (0.75, 0.76, 0.78, 1)
    e[1].position = 0.12; e[1].color = (*color, 1); e2 = rp.color_ramp.elements.new(0.88); e2.color = (0.75, 0.76, 0.78, 1)
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.061; mr.inputs['From Max'].default_value = 0.061
    nt.links.new(sep.outputs['Z'], mr.inputs['Value']); nt.links.new(mr.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 0.85; b.inputs['Roughness'].default_value = 0.25
    c.data.materials.append(m)
    c.location.z = 0.061
    bpy.ops.object.transform_apply(location=True)   # origin at the bottom
    return c


def crumpled(name, size, color, metal=0.6, seed=1):
    """crumpled foil chip bag / candy wrapper - origin at its bottom"""
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object; o.name = name; o.scale = size; bpy.ops.object.transform_apply(scale=True)
    o.modifiers.new('sub', 'SUBSURF').levels = 3
    tx = bpy.data.textures.new(name + '_c', 'VORONOI'); tx.noise_scale = min(size) * 0.9 + 0.01
    d = o.modifiers.new('crumple', 'DISPLACE'); d.texture = tx; d.strength = min(size) * 0.35
    m = mat(name + '_m', color, 0.3, metal); _smooth(o); o.data.materials.append(m)
    bpy.ops.object.modifier_apply(modifier='sub'); bpy.ops.object.modifier_apply(modifier='crumple')
    zmin = min(v.co.z for v in o.data.vertices)
    for v in o.data.vertices: v.co.z -= zmin
    o.rotation_euler.z = seed
    return o


def drop_to(obj, x, y, z_from=3.0, ignore=()):
    """place obj (origin at its bottom) on whatever surface is below (x, y)"""
    dg = bpy.context.evaluated_depsgraph_get()
    ok, loc, nor, idx, hit, _ = bpy.context.scene.ray_cast(dg, Vector((x, y, z_from)), Vector((0, 0, -1)))
    while ok and (hit == obj or hit in ignore or hit.parent == obj):
        ok, loc, nor, idx, hit, _ = bpy.context.scene.ray_cast(dg, loc + Vector((0, 0, -0.001)), Vector((0, 0, -1)))
    if ok:
        obj.location = loc
    return ok, (hit.name if ok else None)


def mocap_apply(arm, seq, at, heading, **kw):
    """mocap.apply, but puts the hips exactly at `at` for any heading.
    (mocap.apply rotates the start position about the world origin by `heading`; undo that and verify.)"""
    h = math.radians(heading)
    rot = lambda v, a: (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a))
    pre = rot(at, -h)
    hb = next(p for p in arm.pose.bones if p.name.startswith('mixamorig:Hips'))
    for _ in range(3):
        res = mocap.apply(arm, seq, at=pre, heading=heading, **kw)
        bpy.context.scene.frame_set(res.frames[0])
        w = arm.matrix_world @ hb.head
        err = (w.x - at[0], w.y - at[1])
        if math.hypot(*err) < 0.01:
            res.heading_deg = heading          # res.M / res.hips live in a frame rotated by -heading about the origin
            return res
        e = rot(err, -h); pre = (pre[0] - e[0], pre[1] - e[1])
    raise RuntimeError(f'mocap placement off: wanted {at}, got {(round(w.x, 2), round(w.y, 2))}')


# ---------------------------------------------------------------- face expressions (no face rig on these models)
FACE_MR = dict(eye_z=1.667, eye_x=0.027, front_y=-0.10, mouth_z=1.585, corner_x=0.025, brow_z=1.692, nose_z=1.632)


def face_keys(body, F=FACE_MR, height=1.78):
    """sculpt simple expression shape keys on the mr_man body mesh (rest pose, built for a 1.78 m import).
    keys: smile, disgust, angry, sad, blink, cough (mouth open)."""
    s = height / 1.78
    mw = body.matrix_world; inv3 = mw.inverted().to_3x3()
    me = body.data
    if not me.shape_keys: body.shape_key_add(name='Basis', from_mix=False)
    W = np.array([tuple(mw @ v.co) for v in me.vertices])
    front = W[:, 1] < F['front_y'] * s + 0.03 * s
    def key(name, moves, gain=2.2):
        k = body.shape_key_add(name=name, from_mix=False)
        D = np.zeros_like(W)
        for (cx, cy, cz), r, (dx, dy, dz), extra in moves:
            c = np.array([cx, cy, cz]) * s; d = np.linalg.norm(W - c, axis=1)
            w = np.exp(-2.0 * (d / (r * s)) ** 2) * (d < 2 * r * s) * front
            if extra is not None: w = w * extra(W)
            D += w[:, None] * np.array([dx, dy, dz]) * s * gain
        for i in np.nonzero(np.abs(D).sum(1) > 1e-7)[0]:
            k.data[i].co = k.data[i].co + inv3 @ Vector(D[i])
        k.value = 0.0
        return k
    ex, ez, mz, cx, bz, fy = F['eye_x'], F['eye_z'], F['mouth_z'], F['corner_x'], F['brow_z'], F['front_y']
    ks = {}
    ks['smile'] = key('smile', [((sd * cx, fy - 0.012, mz), 0.013, (sd * 0.003, 0.001, 0.005), None) for sd in (-1, 1)] +
                      [((sd * 0.036, fy - 0.006, mz + 0.03), 0.016, (0, -0.001, 0.0025), None) for sd in (-1, 1)])
    ks['disgust'] = key('disgust', [((sd * 0.014, fy - 0.014, bz - 0.004), 0.014, (-sd * 0.0015, 0, -0.0045), None) for sd in (-1, 1)] +
                        [((0, fy - 0.028, F['nose_z']), 0.012, (0, 0, 0.0025), None),
                         ((0, fy - 0.018, mz + 0.008), 0.011, (0, -0.001, 0.0035), None),
                         ((0, fy - 0.016, mz - 0.01), 0.012, (0, -0.0025, -0.001), None)] +
                        [((sd * cx, fy - 0.012, mz), 0.012, (sd * 0.0015, 0, -0.0045), None) for sd in (-1, 1)])
    ks['angry'] = key('angry', [((sd * 0.013, fy - 0.014, bz - 0.003), 0.014, (-sd * 0.002, -0.001, -0.005), None) for sd in (-1, 1)] +
                      [((sd * cx, fy - 0.012, mz), 0.012, (sd * 0.002, 0, -0.003), None) for sd in (-1, 1)])
    ks['sad'] = key('sad', [((sd * 0.012, fy - 0.014, bz - 0.002), 0.012, (0, 0, 0.004), None) for sd in (-1, 1)] +
                    [((sd * 0.04, fy - 0.008, bz - 0.004), 0.012, (0, 0, -0.003), None) for sd in (-1, 1)] +
                    [((sd * cx, fy - 0.012, mz), 0.012, (0, 0.001, -0.005), None) for sd in (-1, 1)])
    upper = lambda Wp: (Wp[:, 2] > ez * s - 0.001 * s).astype(float)
    ks['blink'] = key('blink', [((sd * ex, fy - 0.004, ez + 0.004), 0.011, (0, -0.0015, -0.009), upper) for sd in (-1, 1)], gain=1.25)
    below = lambda Wp: np.clip((mz * s - Wp[:, 2]) / (0.01 * s), 0, 1)
    ks['cough'] = key('cough', [((0, fy - 0.01, mz - 0.03), 0.03, (0, 0.002, -0.008), below)], gain=1.6)
    return ks


def key_shape(body, name, pts):
    """pts: [(frame, value), ...] keyframes for one expression"""
    kb = body.data.shape_keys.key_blocks[name]
    for f, v in pts:
        kb.value = v; kb.keyframe_insert('value', frame=f)


# ---------------------------------------------------------------- layered mocap (seated legs + gesture upper body)
def ramp(F, fps, segs, ease=0.3):
    """per-frame weight 0..1: 1 inside any (t0, t1) segment, eased over `ease` s at both ends"""
    t = np.arange(F) / fps; w = np.zeros(F)
    for t0, t1 in segs:
        a = np.clip((t - t0) / ease + 0.5, 0, 1); b = np.clip((t1 - t) / ease + 0.5, 0, 1)
        x = np.minimum(a, b); w = np.maximum(w, x * x * (3 - 2 * x))
    return w


def _desc(T, root_names):
    out = set()
    for i in T.order:
        n = canon_of(T, i)
        if n in root_names or T.parent[i] in out:
            out.add(i)
    return out


def canon_of(T, i):
    for c, j in T.map.items():
        if j == i: return c
    return None


def grip_basis(T, side, amount):
    """finger curl rotations (bone-local) for a grip; amount 0 = relaxed, 1 = firm grip / pinch"""
    basis = {}
    h = T.j(side + 'Hand'); i1 = T.j(side + 'HandIndex1'); p1 = T.j(side + 'HandPinky1')
    sgn = 1 if side == 'Left' else -1
    n = sgn * np.cross(T.H[i1] - T.H[h], T.H[p1] - T.H[h]); n /= np.linalg.norm(n) + 1e-9
    relaxed = {'Index': (18, 28, 18), 'Middle': (22, 30, 18), 'Ring': (26, 32, 18), 'Pinky': (30, 32, 18), 'Thumb': (5, 12, 10)}
    grip = {'Index': (48, 55, 30), 'Middle': (55, 62, 32), 'Ring': (62, 66, 34), 'Pinky': (66, 68, 34), 'Thumb': (22, 30, 20)}
    for f in relaxed:
        for k in (1, 2, 3):
            b = T.j(f'{side}Hand{f}{k}'); c = T.j(f'{side}Hand{f}{k + 1}')
            if b is None or c is None: continue
            d = T.H[c] - T.H[b]
            if np.linalg.norm(d) < 1e-6: continue
            ang = relaxed[f][k - 1] * (1 - amount) + grip[f][k - 1] * amount
            ax = np.cross(n, d) * (0.6 if f == 'Thumb' else 1.0)
            basis[b] = T.R[b].T @ mocap.rot_axis(ax, math.radians(ang)) @ T.R[b]
    return basis


def layered(arm, base_seq, upper_seq, at, heading, floor_z, wL, wR, wS=None, gripL=None, gripR=None, start_frame=1, left_seq=None, right_seq=None):
    """legs/hips from base_seq; spine/head from upper_seq (weight wS), each arm from upper_seq with its own
    per-frame weight (wL / wR, else from base_seq). Fingers get grip curls (gripL/gripR per-frame 0..1)."""
    resB = mocap_apply(arm, upper_seq, at, heading, start_frame=start_frame, floor_z=floor_z)
    MB = resB.M.copy()
    MC = mocap_apply(arm, left_seq, at, heading, start_frame=start_frame, floor_z=floor_z).M.copy() if left_seq else None
    MD = mocap_apply(arm, right_seq, at, heading, start_frame=start_frame, floor_z=floor_z).M.copy() if right_seq else None
    resA = mocap_apply(arm, base_seq, at, heading, start_frame=start_frame, floor_z=floor_z)
    T = resA.T; MA = resA.M.copy(); F = len(MA)
    if len(MB) < F: MB = np.concatenate([MB, np.repeat(MB[-1:], F - len(MB), 0)])
    MB = MB[:F]
    fit = lambda X: None if X is None else (np.concatenate([X, np.repeat(X[-1:], F - len(X), 0)]) if len(X) < F else X)[:F]
    MC, MD = fit(MC), fit(MD)
    def loc(M):
        L = M.copy()
        for i in range(M.shape[1]):
            p = T.parent[i]
            if p >= 0: L[:, i] = np.swapaxes(M[:, p], -1, -2) @ M[:, i]
        return L
    LA, LB = loc(MA), loc(MB)
    LC = loc(MC) if MC is not None else LB
    LD = loc(MD) if MD is not None else None
    armsL = _desc(T, {'LeftShoulder'} if T.j('LeftShoulder') is not None else {'LeftArm'})
    armsR = _desc(T, {'RightShoulder'} if T.j('RightShoulder') is not None else {'RightArm'})
    spine = _desc(T, {'Spine'}) - armsL - armsR
    pad = lambda w: np.pad(np.asarray(w, float)[:F], (0, max(0, F - len(w))), mode='edge')
    wS = np.ones(F) if wS is None else pad(wS); wL = pad(wL); wR = pad(wR)
    L = LA.copy()
    LBw = LB.copy()
    sp = T.j('Spine')                     # torso keeps the gesture clip's WORLD lean (upright), not tilted with the seated pelvis
    LBw[:, sp] = np.swapaxes(MA[:, T.parent[sp]], -1, -2) @ MB[:, sp]
    for grp, w, src in ((spine, wS, LBw), (armsL, wL, LC), (armsR, wR, LD if LD is not None else LBw)):
        for i in grp:
            L[:, i] = mocap.slerp_mats(LA[:, i], src[:, i], w)
    # finger grips
    for side, g in (('Left', gripL), ('Right', gripR)):
        if g is None: continue
        g = pad(g)
        for f in range(F):
            for b, Bm in grip_basis(T, side, g[f]).items():
                p = T.parent[b]
                L[f, b] = T.R[p].T @ T.R[b] @ Bm
    M = L.copy()
    for i in T.order:
        p = T.parent[i]
        if p >= 0: M[:, i] = M[:, p] @ L[:, i]
    if resA.rad is not None:
        M = mocap.fix_arms(T, M, resA.hips, resA.rad)
    resA.M = M
    mocap.write_action(T, M, resA.hips, resA.frames[0], 'layered')
    resA.action = arm.animation_data.action
    return resA


def bone_track(arm, names, frames):
    """world head positions of pose bones over frames -> {name: array[F,3]}"""
    out = {n: [] for n in names}
    pbs = {n: next(p for p in arm.pose.bones if p.name.startswith('mixamorig:' + n + '_') or p.name == 'mixamorig:' + n) for n in names}
    for f in frames:
        bpy.context.scene.frame_set(f)
        for n in names:
            out[n].append(np.array(arm.matrix_world @ pbs[n].head))
    return {n: np.array(v) for n, v in out.items()}


def hang_from(obj, pinch, top_offset=0.047, fps=30, yaw=None, damping=3.0, L=0.05, anchor=None, frame0=1):
    """key `obj` (origin at its centre, hanging length top_offset above it) so its top follows the
    pinch-point track and the body swings like a pendulum from the hand's motion"""
    g = 9.81; th = np.zeros(2); om = np.zeros(2)
    acc = np.gradient(np.gradient(pinch, axis=0), axis=0) * fps * fps
    acc = np.clip(acc, -25, 25)
    obj.rotation_mode = 'XYZ'
    for f in range(len(pinch)):
        for _ in range(8):
            dt = 1 / fps / 8
            a = -g / L * np.sin(th) - damping * om + np.array([-acc[f, 1], acc[f, 0]]) / L * 0.6
            om += a * dt; th += om * dt
        th = np.clip(th, -0.6, 0.6)
        yz = 0.0 if yaw is None else yaw[f]
        R = Matrix.Rotation(yz, 3, 'Z') @ Matrix.Rotation(th[0], 3, 'X') @ Matrix.Rotation(th[1], 3, 'Y')
        obj.rotation_euler = R.to_euler('XYZ')
        an = Vector((0, 0, top_offset)) if anchor is None else Vector(anchor)
        obj.location = Vector(pinch[f]) - R @ an
        obj.keyframe_insert('location', frame=f + frame0); obj.keyframe_insert('rotation_euler', frame=f + frame0)


def head_turn(arm, res, deg, t_in, t_out=None, fps=30, ease=0.4):
    """small head/neck turn about the body's up axis (allowed on top of mocap): eyes-lead style, eased.
    deg > 0 = to his left. Active from scene time t_in (to t_out)."""
    T = res.T; M = res.M.copy(); n = len(M)
    w = ramp(n, fps, [(t_in - (res.frames[0] - 1) / fps, (t_out if t_out else 999) - (res.frames[0] - 1) / fps)], ease)
    P = mocap.target_fk(T, M, res.hips)
    up = P[:, T.map['Head']] - P[:, T.map['Hips']]
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        ib = T.j(bone)
        if ib is None: continue
        R = mocap.rot_axis(up, np.radians(deg * share) * w)
        desc = {ib}
        for i in T.order:
            if T.parent[i] in desc: desc.add(i)
        for i in desc: M[:, i] = R @ M[:, i]
    res.M = M
    mocap.write_action(T, M, res.hips, res.frames[0], res.action.name)
    return res
