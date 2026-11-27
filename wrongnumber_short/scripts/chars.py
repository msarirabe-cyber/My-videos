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
    if kind.startswith('officer'):
        b = badge(name + '_badge')
        place_on_body(c, b, 'Spine2', side=0.09, up=0.10)
    else:
        b = badge(name + '_badge', 0.8)
        place_on_body(c, b, 'Hips', side=0.10, up=0.02)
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
