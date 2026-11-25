"""Characters + worn props for the bag Short.
Jamie / friend / detective / officer = copies of assets/characters/cool_man (CC BY)
cashier = assets/characters/dancer_girl (CC BY)
"""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix

REPO = '/home/user/My-videos'
sys.path.insert(0, REPO + '/mocap'); sys.path.insert(0, REPO + '/mocap/examples')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mocap, toon
import scene_utils as su


def _new_objs(fn):
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def coll(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c


def move_to(objs, c):
    for o in objs:
        for oc in list(o.users_collection):
            oc.objects.unlink(o)
        c.objects.link(o)


def mat_of(objs, key):
    for o in objs:
        for s in o.material_slots:
            if s.material and key in s.material.name:
                return o, s.material
    return None, None


def unique_mats(objs, suffix):
    for o in objs:
        for s in o.material_slots:
            if s.material:
                s.material = s.material.copy(); s.material.name = s.material.name.split('.')[0] + suffix


def tint_material(m, tint, sat=0.0, value=1.0):
    """Recolour a textured material: desaturate the texture then multiply by `tint`."""
    nt = m.node_tree
    b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    s = b.inputs['Base Color']
    hsv = nt.nodes.new('ShaderNodeHueSaturation')
    hsv.inputs['Saturation'].default_value = sat; hsv.inputs['Value'].default_value = value
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    mx.inputs['Factor'].default_value = 1.0; mx.inputs['B'].default_value = (*tint, 1)
    if s.is_linked:
        nt.links.new(s.links[0].from_socket, hsv.inputs['Color'])
    else:
        hsv.inputs['Color'].default_value = s.default_value
    nt.links.new(hsv.outputs[0], mx.inputs['A']); nt.links.new(mx.outputs['Result'], s)


def cool_man(name, height, at=(0, 0, 0)):
    before = set(bpy.data.objects)
    root, arm, meshes = su.import_character(REPO + '/assets/characters/cool_man/scene.gltf', height, at, name)
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        if o.type == 'MESH' and o not in meshes:
            o.hide_render = True
    unique_mats(objs, '_' + name)
    c = coll(name); move_to(objs, c)
    return dict(root=root, arm=arm, meshes=meshes, objs=objs, coll=c, name=name)


_seen = set()


def mark_seen():
    for o in bpy.data.objects:
        _seen.add(o.name)


def hide_part(ch, key):
    for o in ch['meshes']:
        if any(key in s.material.name for s in o.material_slots if s.material):
            o.hide_render = True; o.hide_viewport = True


def bone(ch, key):
    for b in ch['arm'].pose.bones:
        if key in b.name:
            return b
    raise KeyError(key)


def head_points(ch, zmin_rel=-0.05):
    """world-space vertices of skin+hair that belong to the head (rest/current pose)"""
    dg = bpy.context.evaluated_depsgraph_get()
    hb = bone(ch, 'Head_'); arm = ch['arm']
    hz = (arm.matrix_world @ hb.head).z
    pts = []
    for o in ch['meshes']:
        if o.hide_render:
            continue
        nm = ' '.join(s.material.name for s in o.material_slots if s.material)
        if not any(k in nm for k in ('Skin', 'Hair', 'Eye', 'Teeth', 'Glasses')):
            continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world)
        p = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        pts.append(p[p[:, 2] > hz + zmin_rel]); e.to_mesh_clear()
    return np.concatenate(pts)


def wrap_mesh(name, pts, center, z0, z1, rings, segs, offset, noise=0.0, close_top=False,
              flare=None, seed=0):
    """A shell around the point cloud between heights z0..z1 (world): for every ring and
    angle the radius = max radial extent of nearby points + offset (never inside)."""
    rng = np.random.default_rng(seed)
    c = np.array(center)
    d = pts[:, :2] - c[:2]
    ang = np.arctan2(d[:, 1], d[:, 0]); rad = np.linalg.norm(d, axis=1)
    bm = bmesh.new()
    rows = []
    for i in range(rings):
        t = i / (rings - 1)
        z = z0 + (z1 - z0) * t
        sel = np.abs(pts[:, 2] - z) < max(0.02, (z1 - z0) / rings * 1.5)
        row = []
        for j in range(segs):
            a = -math.pi + 2 * math.pi * j / segs
            if sel.sum() > 0:
                da = np.abs((ang[sel] - a + math.pi) % (2 * math.pi) - math.pi)
                near = da < 0.35
                r = rad[sel][near].max() if near.sum() else rad[sel].max()
            else:
                r = 0.08
            off = offset(t) if callable(offset) else offset
            if flare:
                off += flare(t)
            r = r + off + noise * rng.uniform(-1, 1) * (0.5 + 0.5 * t)
            row.append(bm.verts.new((c[0] + r * math.cos(a), c[1] + r * math.sin(a), z)))
        rows.append(row)
    for i in range(rings - 1):
        for j in range(segs):
            bm.faces.new((rows[i][j], rows[i][(j + 1) % segs], rows[i + 1][(j + 1) % segs], rows[i + 1][j]))
    if close_top:
        top = bm.verts.new((c[0], c[1], z1 + 0.02))
        for j in range(segs):
            bm.faces.new((rows[-1][j], rows[-1][(j + 1) % segs], top))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    return ob


def parent_to_bone(ob, ch, key):
    arm = ch['arm']; b = bone(ch, key)
    mw = ob.matrix_world.copy()
    ob.parent = arm; ob.parent_type = 'BONE'; ob.parent_bone = b.name
    bpy.context.view_layer.update()
    ob.matrix_world = mw


def plastic_material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    # fresnel-ish: more visible at grazing angles (like real thin plastic)
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'MULTIPLY_ADD'
    pw.inputs[1].default_value = 0.55; pw.inputs[2].default_value = 0.06
    nt.links.new(lw.outputs['Facing'], pw.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.92, 0.96, 1.0, 1)
    em.inputs['Strength'].default_value = 1.0
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(pw.outputs[0], mx.inputs['Fac'])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        m.blend_method = 'BLEND'
    m.use_backface_culling = False
    m['no_toon'] = True
    try:
        m.lineart.use_material_mask = False
        m.lineart.mat_occlusion = 0          # the face lines show THROUGH the bag
    except Exception:
        pass
    return m


def clear_bag(ch, crumple=0.007):
    """See-through plastic carrier bag over the whole head, gathered at the neck,
    two handle loops sticking up at the top."""
    bpy.context.view_layer.update()
    P = head_points(ch, zmin_rel=-0.09)
    hb = bone(ch, 'Head_'); arm = ch['arm']
    hz = (arm.matrix_world @ hb.head).z
    top = P[:, 2].max()
    c = P.mean(0); c[2] = hz
    z0 = hz - 0.065
    def off(t):     # tight-ish at the neck, loose around the skull
        return 0.008 + 0.03 * math.sin(math.pi * min(1, t * 1.25)) ** 0.7
    bag = wrap_mesh(ch['name'] + '_bag', P, c, z0, top + 0.03, 16, 40, off, noise=crumple,
                    close_top=True, seed=3)
    # handles: two flat loops on top
    for k, sx in enumerate((-1, 1)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.034, minor_radius=0.006, major_segments=24, minor_segments=6,
                                         location=(c[0] + sx * 0.06, c[1], top + 0.045),
                                         rotation=(math.radians(90), math.radians(sx * 35), math.radians(sx * 12)))
        h = bpy.context.object; h.name = f"{ch['name']}_bag_handle{k}"; h.scale = (1, 1.4, 0.35)
        h.data.materials.append(None)
        h.parent = bag; h.matrix_parent_inverse = bag.matrix_world.inverted()
    # crinkle detail
    sub = bag.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    tex = bpy.data.textures.new(ch['name'] + '_crinkle', 'VORONOI'); tex.noise_scale = 0.035
    dsp = bag.modifiers.new('crinkle', 'DISPLACE'); dsp.texture = tex; dsp.strength = 0.006; dsp.mid_level = 0.3
    dsp.texture_coords = 'LOCAL'
    m = plastic_material(ch['name'] + '_plastic')
    bag.data.materials.append(m)
    for h in bag.children:
        h.data.materials[0] = m
    parent_to_bone(bag, ch, 'Head_')
    ch['bag'] = bag
    return bag


def knit_material(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1)
    return m


def scarf(ch, col=(0.45, 0.07, 0.08)):
    """Thick wool scarf wrapped over nose + mouth (only the eyes show) and around the neck."""
    bpy.context.view_layer.update()
    P = head_points(ch, zmin_rel=-0.12)
    arm = ch['arm']; hb = bone(ch, 'Head_')
    hz = (arm.matrix_world @ hb.head).z
    # find eye height from the eye meshes
    ez = None
    for o in ch['meshes']:
        if any('Eye' in s.material.name for s in o.material_slots if s.material):
            dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg)
            ez = (e.matrix_world @ Vector(np.array([v.co for v in e.data.vertices]).mean(0))).z
            break
    ztop = (ez - 0.028) if ez else hz + 0.06
    c = P.mean(0); c[2] = hz
    sc = wrap_mesh(ch['name'] + '_scarf', P, c, hz - 0.11, ztop, 10, 48,
                   lambda t: 0.010 + 0.008 * math.sin(math.pi * t), noise=0.0025, seed=5)
    so = sc.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.008; so.offset = 1
    sub = sc.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
    tex = bpy.data.textures.new(ch['name'] + '_folds', 'WOOD'); tex.wood_type = 'BANDNOISE'; tex.noise_scale = 0.4
    tex.turbulence = 8
    dsp = sc.modifiers.new('folds', 'DISPLACE'); dsp.texture = tex; dsp.strength = 0.004; dsp.texture_coords = 'LOCAL'
    m = knit_material(ch['name'] + '_wool', col); sc.data.materials.append(m)
    # knot + two short ends at the side-back of the neck, resting on the collar
    side = P[:, 0].max() - c[0]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.032, segments=16, ring_count=10,
                                         location=(c[0] + side + 0.005, c[1] + 0.035, hz - 0.085))
    knot = bpy.context.object; knot.name = ch['name'] + '_scarf_knot'; knot.scale = (0.75, 1.0, 0.85)
    knot.data.materials.append(m)
    for o in knot.data.polygons: o.use_smooth = True
    ends = []
    for k, (dx, dy, rot) in enumerate(((0.01, 0.05, 12), (0.025, 0.02, -8))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(c[0] + side + dx, c[1] + dy, hz - 0.15))
        e = bpy.context.object; e.name = f"{ch['name']}_scarf_end{k}"; e.scale = (0.016, 0.065, 0.13)
        e.rotation_euler = (math.radians(rot), math.radians(-10), 0)
        bv = e.modifiers.new('bev', 'BEVEL'); bv.width = 0.006; bv.segments = 3
        e.data.materials.append(m); ends.append(e)
    tail = knot
    parent_to_bone(sc, ch, 'Head_')
    parent_to_bone(knot, ch, 'Neck')
    for e in ends:
        parent_to_bone(e, ch, 'Neck')
    ch['scarf'] = (sc, knot, *ends)
    return sc


def import_cashier(name='cashier', height=1.66, at=(0, 0, 0)):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=REPO + '/assets/characters/dancer_girl/source/Wave Hip Hop Dance (1).fbx')
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    if arm.animation_data:
        arm.animation_data.action = None
    meshes = [o for o in new if o.type == 'MESH']
    tex = REPO + '/assets/characters/dancer_girl/textures/'
    m = bpy.data.materials.new('cashier_body'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(REPO + '/bag_short/tex/uniform_basecolor.png')
    nt.links.new(im.outputs[0], b.inputs['Base Color'])
    for o in meshes:
        o.data.materials.clear(); o.data.materials.append(m)
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    lo, hi = su.mesh_bounds(meshes)
    s = height / (hi[2] - lo[2]); arm.scale = [v * s for v in arm.scale]
    bpy.context.view_layer.update()
    lo, hi = su.mesh_bounds(meshes); cc = (lo + hi) / 2
    arm.location = arm.location + Vector((at[0] - cc[0], at[1] - cc[1], at[2] - lo[2]))
    bpy.context.view_layer.update()
    c = coll(name); move_to(new, c)
    for o in new:
        _seen.add(o.name)
    return dict(root=arm, arm=arm, meshes=meshes, objs=new, coll=c, name=name)


def pose_idle(ch, clip='idle_still', t0=1.0, t1=4.0, at=None, heading=0, start_frame=1):
    seq = mocap.Sequence(30); seq.add(clip, start=t0, end=t1)
    res = mocap.apply(ch['arm'], seq, start_frame=start_frame, at=at, heading=heading)
    ch['res'] = res
    return res


def clean_face(ch):
    """No marks on faces: smooth the low-poly skin (no jagged shadow islands), no ink
    crease strokes on skin (contours only), hair doesn't cast blotches on the forehead."""
    import math as _m
    for o in ch['meshes']:
        names = ' '.join(sl.material.name for sl in o.material_slots if sl.material)
        if 'Skin' in names:
            if not any(md.type == 'SUBSURF' for md in o.modifiers):
                sub = o.modifiers.new('smooth', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
            for p in o.data.polygons:
                p.use_smooth = True
            o.lineart.use_crease_override = True
            o.lineart.crease_threshold = _m.radians(180)
        if 'Hair' in names or 'Glasses' in names:
            o.visible_shadow = False
        if 'Teeth' in names:          # mouth stays closed: teeth never show
            o.hide_render = True
