"""wrongnumber_short - the cast.
IDIOT: Cool Man, plain hoodie + jeans.  OFFICER: The Fool in a dark-blue police uniform + badge.
DETECTIVES (x2) and a second OFFICER: re-clothed copies of The Fool, each clearly different."""
import bpy, bmesh, math, sys
import numpy as np
from mathutils import Vector, Matrix
import lib


MH = lib.A + 'characters/makehuman_man/'
sys.path.insert(0, MH + 'scripts')


def idiot(name='Idiot'):
    """THE IDIOT: the MakeHuman man from the face test (working face rig: face bones + 52 ARKit shape keys),
    plain solid-colour tee + jeans, his own look (look.apply_look)."""
    import look, face
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(MH + 'makehuman_man.blend', link=False) as (src, dst):
        dst.objects = list(src.objects)
    for o in dst.objects:
        if o is not None and o.type in ('MESH', 'ARMATURE', 'EMPTY'):
            bpy.context.scene.collection.objects.link(o)
    new = [o for o in bpy.data.objects if o not in before]
    look.apply_look()
    rig = [o for o in new if o.type == 'ARMATURE'][0]
    top = rig
    while top.parent is not None:
        top = top.parent
    c = lib.Char()
    c.name, c.top, c.arm, c.objs = name, top, rig, new
    c.meshes = [o for o in new if o.type == 'MESH']
    # clothes never go inside the skin: (1) skin that lies UNDER the clothes in the rest pose is removed
    # (it is never seen - it could only ever poke through), (2) the tee/jeans keep 1.5 mm outside what is left
    body = [o for o in new if o.name == 'MH_Man'][0]
    hide_under_cloth(body, [o for o in new if o.type == 'MESH' and ('casualsuit' in o.name or 'shoes' in o.name)])
    for o in new:      # the tee/jeans follow the skin surface exactly (bound to the body), 4 mm looser
        if o.type == 'MESH' and 'casualsuit' in o.name:
            dp = o.modifiers.new('Looser', 'DISPLACE'); dp.direction = 'NORMAL'; dp.strength = 0.004; dp.mid_level = 0.0
            hem_group(o, 0.05)
            dh = o.modifiers.new('LooserHems', 'DISPLACE'); dh.direction = 'NORMAL'; dh.strength = 0.018; dh.mid_level = 0.0
            dh.vertex_group = 'Hems'
            bpy.context.view_layer.objects.active = o
            for nm in ('LooserHems', 'Looser'):
                while o.modifiers.find(nm) > 1:
                    bpy.ops.object.modifier_move_up(modifier=nm)
    c.units = face.load_units()
    c.face = face
    return c


def idiot_coolman(name='Idiot'):
    c = lib.load_cool_man(name, 1.80)
    for o in c.meshes:
        for m in o.data.materials:
            if not m:
                continue
            if 'Outfit_Top' in m.name:          # coat -> plain hoodie colour (keeps the cloth folds)
                lib.multiply_color(m, (0.30, 0.36, 0.26))
            if 'Outfit_Bottom' in m.name:       # jeans blue
                lib.multiply_color(m, (0.35, 0.50, 0.85))
    for o in c.objs:
        if o.type == 'MESH' and o.data.materials and 'Glasses' in o.data.materials[0].name:
            o.hide_render = True; o.hide_viewport = True
    return c


LOOKS = {
    # name: top, pants, hair, skin, shoe
    'officer':  ((0.025, 0.045, 0.11), (0.018, 0.022, 0.05), (0.07, 0.045, 0.03), (0.46, 0.29, 0.20), (0.02, 0.02, 0.02)),
    'officer2': ((0.025, 0.045, 0.11), (0.018, 0.022, 0.05), (0.32, 0.31, 0.30), (0.50, 0.33, 0.24), (0.02, 0.02, 0.02)),
    'det1':     ((0.20, 0.21, 0.22), (0.36, 0.30, 0.20), (0.45, 0.33, 0.16), (0.52, 0.35, 0.26), (0.12, 0.07, 0.04)),
    'det2':     ((0.22, 0.12, 0.06), (0.05, 0.06, 0.09), (0.02, 0.02, 0.02), (0.26, 0.15, 0.09), (0.03, 0.03, 0.03)),
}


BELT = (0.505, 0.535)


def fool(kind, name=None, height=1.80):
    c = lib.load_fool(name or kind, height)
    top, pants, hair, skin, shoe = LOOKS[kind]
    o = [m for m in c.meshes if m.name.startswith('LP')][0]
    mats = {'skin': lib.skin_mat(kind + '_skin', skin),
            'top': lib.fabric(kind + '_top', top, 0.8),
            'pants': lib.fabric(kind + '_pants', pants, 0.85, 300, 0.3),
            'hair': lib.fabric(kind + '_hair', hair, 0.7, 600, 0.5),
            'shoe': lib.mat(kind + '_shoe', shoe, 0.45),
            'belt': lib.mat(kind + '_belt', (0.015, 0.012, 0.01), 0.4)}
    zs = np.array([v.co for v in o.data.vertices])
    z0, z1 = zs[:, 2].min(), zs[:, 2].max()

    def rule(g, ctr, i):
        h = (ctr.z - z0) / (z1 - z0)
        if g in ('Head', 'Jaw', 'Neck') or g.startswith('Eyeball') or g.startswith('hand'):
            return 'skin'
        if g.startswith(('foot', 'toe', 'heel')):
            return 'shoe'
        if g.startswith(('shin', 'thigh', 'pelvis', 'Hips', 'Spine')) or h < 0.56:
            if h < BELT[0]:
                return 'pants'
            if h < BELT[1]:
                return 'belt'
        return 'top'
    o.data.materials.clear()
    lib.assign_regions(o, rule, mats)
    me = o.data
    fg = lib.face_groups(o)
    head = [p for i, p in enumerate(me.polygons) if fg[i] == 'Head']
    zc = np.array([p.center.z for p in head]); top_z = zc.max(); lo = np.percentile(zc, 5)
    cut = lo + (top_z - lo) * 0.70
    yc = np.array([p.center.y for p in head]); ymid = (yc.min() + yc.max()) / 2
    hidx = list(me.materials).index(mats['hair'])
    for p in head:
        back = p.center.y > ymid + 0.25 * (yc.max() - ymid)     # back of the head (face looks -Y)
        if p.center.z > cut or (back and p.center.z > lo + (top_z - lo) * 0.45):
            p.material_index = hidx
    new = {'Teeth': lib.mat(kind + '_teeth', (0.80, 0.77, 0.70), 0.35),
           'Eye: White': lib.mat(kind + '_eyewhite', (0.80, 0.78, 0.74), 0.2),
           'Eye: Pupil': lib.mat(kind + '_pupil', (0.01, 0.01, 0.01), 0.1),
           'Eye: Iris': lib.mat(kind + '_iris', (0.16, 0.08, 0.035), 0.2)}
    for ob in c.objs:
        if ob.type == 'MESH' and not ob.name.startswith('LP'):
            for k, mt in enumerate(ob.data.materials):
                if mt and mt.name.split('.')[0] in new:
                    ob.data.materials[k] = new[mt.name.split('.')[0]]
    for p in me.polygons:
        p.use_smooth = True
    if 'sharp_edge' in me.attributes:                 # faceted FBX normals -> smooth shading
        me.attributes.remove(me.attributes['sharp_edge'])
    if me.has_custom_normals:
        bpy.context.view_layer.objects.active = o
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    c.kind = kind
    # badge clipped on the left chest (officers on the uniform, detectives on the jacket)
    b = badge(name + '_badge', 1.0 if kind.startswith('officer') else 0.85)
    place_on_body(c, b, 'Spine2', side=0.09, up=0.10)
    c.badge = b
    return c


def badge(name, s=1.0):
    """generic metal shield badge, no letters: 6.5 x 7.5 cm, 4 mm thick, bevelled, star relief"""
    pts = [(0, 0.037), (0.022, 0.030), (0.032, 0.036), (0.031, 0.005), (0.020, -0.022), (0, -0.038),
           (-0.020, -0.022), (-0.031, 0.005), (-0.032, 0.036), (-0.022, 0.030)]
    bm = bmesh.new()
    vs = [bm.verts.new((x * s, y * s, 0)) for x, y in pts]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z = 0.004 * s
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges], offset=0.0012 * s, segments=2, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = lib._obj(name, me)
    gold = lib.mat(name + '_gold', (1.0, 0.66, 0.22), 0.22, 1.0)
    o.data.materials.append(gold)
    # 5-point star relief in the middle
    bm = bmesh.new()
    star = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5
        r = (0.014 if k % 2 == 0 else 0.006) * s
        star.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r - 0.002 * s, 0)))
    f = bm.faces.new(star)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z = 0.0015 * s
    me2 = bpy.data.meshes.new(name + '_star'); bm.to_mesh(me2); bm.free()
    st = lib._obj(name + '_star', me2)
    st.location.z = 0.004 * s
    st.data.materials.append(lib.mat(name + '_silver', (0.75, 0.76, 0.78), 0.25, 1.0))
    st.parent = o
    return o


def place_on_body(c, o, bone, side, up):
    """stick a flat prop (local +Z = outwards) onto the body surface in front of a bone (rest pose),
    then parent it to that bone. side>0 = character's left."""
    bpy.context.view_layer.update()
    arm = c.arm
    T = __import__('mocap').Target(arm)
    h = Vector(T.head(bone))
    body = [m for m in c.meshes if m.name.startswith('LP')][0]
    dg = bpy.context.evaluated_depsgraph_get()
    start = h + Vector((side, -1.0, up))
    hit, loc, nrm, idx = body.evaluated_get(dg).ray_cast(body.matrix_world.inverted() @ start,
                                                          body.matrix_world.inverted().to_3x3() @ Vector((0, 1, 0)))
    if hit:
        loc = body.matrix_world @ loc
    else:
        loc = h + Vector((side, -0.12, up))
    o.location = loc + Vector((0, -0.003, 0))
    o.rotation_euler = (math.radians(90 - 8), 0, 0)          # face -Y (front), tilted to the chest slope
    lib.attach_to_bone(o, arm, T.bnames[T.map[bone]] if hasattr(T, 'bnames') else bone)



def hide_under_cloth(body, cloths, depth=0.06):
    """vertex group 'UnderCloth' = body verts inside a clothing shell (rest pose, closest point + normal test),
    hidden with a Mask modifier placed before the armature/subdivision"""
    from mathutils.bvhtree import BVHTree
    trees = []
    for cl in cloths:
        me = cl.data
        mw = cl.matrix_world
        trees.append(BVHTree.FromPolygons([tuple(mw @ v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]))
    g = body.vertex_groups.get('UnderCloth') or body.vertex_groups.new(name='UnderCloth')
    mw = body.matrix_world
    idx = []
    nm = mw.to_3x3()
    # only skin that is really inside the clothes can be hidden: never hands, fingers, forearms, head, neck
    gname = {gr.index: gr.name.lower() for gr in body.vertex_groups}
    keep_words = ('hand', 'finger', 'thumb', 'index', 'middle', 'ring', 'pinky', 'metacarpal', 'lowerarm', 'forearm',
                  'head', 'neck', 'jaw', 'eye', 'ear', 'face', 'oris', 'levator', 'risorius', 'oculi', 'orbicularis',
                  'tongue', 'temporalis', 'special', 'nose', 'cheek')
    def protected(v):
        best = None
        for gg in v.groups:
            n = gname.get(gg.group, '')
            if n.startswith(('joint', 'helper', 'body', 'left', 'right', 'mid', 'delete', 'undercloth', 'hems')): continue
            if best is None or gg.weight > best[1]: best = (n, gg.weight)
        return best is not None and any(k in best[0] for k in keep_words)
    for v in body.data.vertices:
        if protected(v): continue
        p = mw @ v.co
        n = (nm @ v.normal).normalized()
        for t in trees:
            # covered = the cloth is right above this bit of skin (a ray out along the skin normal hits it)
            hit = t.ray_cast(p - n * 0.002, n, depth)
            if hit[0] is not None:
                idx.append(v.index); break
    g.add(idx, 1.0, 'REPLACE')
    m = body.modifiers.new('HideUnderCloth', 'MASK'); m.vertex_group = 'UnderCloth'; m.invert_vertex_group = True
    bpy.context.view_layer.objects.active = body
    while body.modifiers.find('HideUnderCloth') > 1:
        bpy.ops.object.modifier_move_up(modifier='HideUnderCloth')
    print('UNDERCLOTH hidden verts', len(idx))


def hem_group(o, falloff=0.05):
    """vertex group 'Hems': 1 at the open edges of a garment (sleeve ends, collar, waist), fading to 0 over `falloff`"""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    edge_vs = set()
    for e in bm.edges:
        if e.is_boundary:
            edge_vs.add(e.verts[0].index); edge_vs.add(e.verts[1].index)
    co = np.array([v.co[:] for v in bm.verts]); bm.free()
    if not edge_vs: return
    B = co[list(edge_vs)]
    g = o.vertex_groups.get('Hems') or o.vertex_groups.new(name='Hems')
    for i in range(len(co)):
        dmin = np.min(np.linalg.norm(B - co[i], axis=1))
        w = max(0.0, 1.0 - dmin / falloff)
        if w > 0: g.add([i], float(w * w * (3 - 2 * w)), 'REPLACE')


def bind_to_body(cloth, body):
    # the body's subdivision must be the SAME in the viewport, the checks and the render (the bind depends on it)
    for m in body.modifiers:
        if m.type == 'SUBSURF':
            m.levels = 1; m.render_levels = 1; m.show_viewport = True; m.show_render = True
    """replace the garment's own armature deform by a Surface Deform bound to the (armature-deformed) body:
    the garment then follows every bit of skin motion at its fitted offset (no poke-through at shoulders)"""
    for m in list(cloth.modifiers):
        if m.type == 'ARMATURE':
            cloth.modifiers.remove(m)
    sd = cloth.modifiers.new('FollowSkin', 'SURFACE_DEFORM'); sd.target = body; sd.falloff = 4.0
    bpy.context.view_layer.objects.active = cloth
    while cloth.modifiers.find('FollowSkin') > 0:
        bpy.ops.object.modifier_move_up(modifier='FollowSkin')
    bpy.context.view_layer.update()
    with bpy.context.temp_override(object=cloth, active_object=cloth):
        bpy.ops.object.surfacedeform_bind(modifier='FollowSkin')
    print('BIND', cloth.name, sd.is_bound)
