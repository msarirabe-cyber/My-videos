"""The Fool + a working face rig (Rigify-named face bones under his Head bone), saved as
assets/characters/the_fool/the_fool_face_rig.blend (the original FBX is untouched).

The Fool is a cartoon head: closed skin, big ball eyes on the surface (no lids), one teeth ball poking
through the skin as a fixed grin. What this script does:
  1. mouth: skin faces inside the teeth ball are removed -> a real mouth opening (the lips are its edge);
     the teeth ball is cut at its gap line into upper (Head) and lower (jaw) teeth; a dark mouth
     cavity sits inside, so the jaw can open (yawn) with a dark mouth inside.
  2. eyelids: upper + lower lid shells (skin) around each eyeball on pivot bones lid.T.L/R, lid.B.L/R
     at the eye centres (blink, squint, sleepy).
  3. brows: dark cartoon brows on the forehead, two bones each (brow.T.L.inner/outer ...) pivoting
     at the skull centre so they slide along the forehead.
  4. lips: corner bones lips.L / lips.R (skin within ~3 cm follows, smooth falloff).
  5. jaw: his own Jaw bone (skin + lower teeth already follow it).
Expressions: EXPR / set_expr / key_expr.  Build: ~/bvenv/bin/python fool_face.py"""
import bpy, bmesh, os, sys, math, numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(REPO, 'assets/characters/the_fool/the_fool_face_rig.blend')
FACE_BONES = ['jaw_ctl', 'lid.T.L', 'lid.B.L', 'lid.T.R', 'lid.B.R', 'brow.T.L.inner', 'brow.T.L.outer',
              'brow.T.R.inner', 'brow.T.R.outer', 'lips.L', 'lips.R']

# ---------------------------------------------------------------- expressions
# lid.T: + deg = close (rotates down over the eye); lid.B: + deg = up. brow: + deg = raise.
# lips: (up mm, out mm). jaw: deg open.
EXPR = {
    'neutral': dict(lidT=0, lidB=0, brow=(0, 0, 0, 0), lips=((0, 0), (0, 0)), jaw=0),
    'proud':   dict(lidT=10, lidB=6, brow=(6, 8, 6, 8), lips=((3, 1), (3, 1)), jaw=0),
    'yawn':    dict(lidT=44, lidB=10, brow=(12, 4, 12, 4), lips=((-2, 3), (-2, 3)), jaw=24),
    'bored':   dict(lidT=22, lidB=2, brow=(-1, -2, -1, -2), lips=((-4, 0), (-4, 0)), jaw=0),
    'think':   dict(lidT=18, lidB=14, brow=(-9, -7, 6, 11), lips=((4, 2), (-3, -1)), jaw=0),
    'grin':    dict(lidT=12, lidB=10, brow=(8, 10, 8, 10), lips=((6, 3), (6, 3)), jaw=4),
    'sad':     dict(lidT=26, lidB=0, brow=(15, -8, 15, -8), lips=((-8, -1), (-8, -1)), jaw=0),
    'blink':   dict(lidT=52, lidB=8, brow=(0, 0, 0, 0), lips=((0, 0), (0, 0)), jaw=0),
}


def mix(a, b, t):
    A, B = EXPR[a] if isinstance(a, str) else a, EXPR[b] if isinstance(b, str) else b
    L = lambda x, y: x + (y - x) * t
    return dict(lidT=L(A['lidT'], B['lidT']), lidB=L(A['lidB'], B['lidB']),
                brow=tuple(L(x, y) for x, y in zip(A['brow'], B['brow'])),
                lips=tuple((L(p[0], q[0]), L(p[1], q[1])) for p, q in zip(A['lips'], B['lips'])), jaw=L(A['jaw'], B['jaw']))


def set_expr(rig, e, add_lid=0.0):
    e = EXPR[e] if isinstance(e, str) else e
    pb = rig.pose.bones
    for s in 'LR':
        pb[f'lid.T.{s}'].rotation_mode = 'XYZ'; pb[f'lid.T.{s}'].rotation_euler = (0, math.radians(e['lidT'] + add_lid), 0)
        pb[f'lid.B.{s}'].rotation_mode = 'XYZ'; pb[f'lid.B.{s}'].rotation_euler = (0, -math.radians(e['lidB']), 0)
    bi, bo, ci, co = e['brow']
    for s, (i, o) in (('L', (bi, bo)), ('R', (ci, co))):
        for nm, d in (('inner', i), ('outer', o)):
            b = pb[f'brow.T.{s}.{nm}']; b.rotation_mode = 'XYZ'; b.rotation_euler = (0, -math.radians(d * 0.9), 0)
    for s, (u, o) in zip('LR', e['lips']):
        b = pb[f'lips.{s}']; sg = 1 if s == 'L' else -1
        b.location = (0, 0, 0)
        # bone local axes: x = world X, y = world Z(up), z = -Y (out of the face) - see build
        b.location = (sg * o / 1000.0, u / 1000.0, 0)
    j = pb['Jaw']; j.rotation_mode = 'XYZ'; j.rotation_euler = (math.radians(e['jaw']), 0, 0)


def key_expr(rig, e, frame, add_lid=0.0):
    set_expr(rig, e, add_lid)
    pb = rig.pose.bones
    for n in FACE_BONES + ['Jaw']:
        if n not in pb: continue
        b = pb[n]
        b.keyframe_insert('rotation_euler', frame=frame, group='face')
        if n.startswith('lips'): b.keyframe_insert('location', frame=frame, group='face')


# ---------------------------------------------------------------- build
def _mesh_world(o):
    return np.array([o.matrix_world @ v.co for v in o.data.vertices])


def _bone_parent(o, arm, bone):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy(); pb = arm.pose.bones[bone]
    P = arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = bone
    o.matrix_parent_inverse = P.inverted(); o.matrix_basis = mw


def _skin_mat(lp):
    return bpy.data.materials.get('Fool_skin')


def build(save=True):
    import fool, fingers
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm, _, meshes = fool.load(height=1.78, at=(0, 0, 0), name='Fool')
    meshes = [o for o in meshes if o.type == 'MESH']
    fool.humanize(meshes, arm)
    lp = [o for o in meshes if o.name.startswith('LP')][0]; lp.name = 'Fool.body'
    fingers.add(arm, lp)
    eyes = {}
    for o in meshes:
        if o.parent_bone.startswith('Eyeball'):
            s = o.parent_bone[-1]; o.name = f'Fool.eye.{s}'; eyes[s] = o
        elif o.parent_bone == 'Jaw':
            o.name = 'Fool.teeth.B'; teeth = o
    bpy.context.view_layer.update()
    skin = _skin_mat(lp)
    hair_m = bpy.data.materials.get('Fool_hair')
    # ---------- 1. mouth
    TV = _mesh_world(teeth); tc = (TV.max(0) + TV.min(0)) / 2; tr = (TV.max(0) - TV.min(0)) / 2
    V = _mesh_world(lp)
    inside = (((V - tc) / (tr * 1.0)) ** 2).sum(1) < 1.0
    bm = bmesh.new(); bm.from_mesh(lp.data); bm.verts.ensure_lookup_table()
    kill = [f for f in bm.faces if sum(inside[v.index] for v in f.verts) >= len(f.verts) - 1]
    bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(lp.data); bm.free()
    print('MOUTH: removed', len(kill), 'skin faces inside the teeth')
    # teeth: bisect at the gap line, upper half -> Head bone
    split_z = 1.557 * (1.78 / 1.78)
    tmw = teeth.matrix_world; tinv = tmw.inverted()
    bm = bmesh.new(); bm.from_mesh(teeth.data)
    co = tinv @ Vector((0, 0, split_z)); no = (tinv.to_3x3() @ Vector((0, 0, 1))).normalized()
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
    bm.to_mesh(teeth.data); bm.free()
    up = teeth.copy(); up.data = teeth.data.copy(); bpy.context.scene.collection.objects.link(up); up.name = 'Fool.teeth.T'
    for o, keep_up in ((teeth, False), (up, True)):
        bm = bmesh.new(); bm.from_mesh(o.data); mw = o.matrix_world
        dl = [f for f in bm.faces if ((mw @ f.calc_center_median()).z > split_z) != keep_up]
        bmesh.ops.delete(bm, geom=dl, context='FACES'); bm.to_mesh(o.data); bm.free()
    _bone_parent(up, arm, 'Head')
    # cavity: dark inner mouth, fixed to the head
    cav_m = bpy.data.materials.new('Fool_mouth'); cav_m.use_nodes = True
    cb = cav_m.node_tree.nodes['Principled BSDF']; cb.inputs['Base Color'].default_value = (0.09, 0.012, 0.012, 1); cb.inputs['Roughness'].default_value = 0.6
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0)
    cav = bpy.context.object; cav.name = 'Fool.mouth'
    cav.scale = tuple(tr * 0.9); cav.location = Vector(tc) + Vector((0, 0.006, 0)); cav.data.materials.append(cav_m)
    bpy.ops.object.transform_apply(scale=True)
    for p in cav.data.polygons: p.use_smooth = True
    _bone_parent(cav, arm, 'Head')
    # lower teeth sit on the jaw already (object parent bone 'Jaw')
    # ---------- face bones
    head_c = np.array(arm.matrix_world @ arm.data.bones['Head'].head_local)
    EV = {s: _mesh_world(o) for s, o in eyes.items()}
    EC = {s: (v.max(0) + v.min(0)) / 2 for s, v in EV.items()}
    ER = {s: float(((v.max(0) - v.min(0)) / 2).mean()) for s, v in EV.items()}
    print('EYES', {s: (EC[s].round(4), round(ER[s], 4)) for s in EC})
    skull = np.array([0.0, (EC['L'][1] + EC['R'][1]) / 2 + 0.075, (EC['L'][2] + EC['R'][2]) / 2 - 0.01])
    V = _mesh_world(lp)
    # mouth corners = extreme x of the new hole boundary
    bm = bmesh.new(); bm.from_mesh(lp.data)
    bnd = np.array([lp.matrix_world @ v.co for v in bm.verts if v.is_boundary and (lp.matrix_world @ v.co).z > 1.45])
    bm.free()
    cL = bnd[np.argmax(bnd[:, 0])]; cR = bnd[np.argmin(bnd[:, 0])]
    print('MOUTH corners', cL.round(3), cR.round(3), 'hole verts', len(bnd))
    Ainv = arm.matrix_world.inverted()
    A = lambda p: Ainv @ Vector(p)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones; hb = eb['Head']
    def nb(name, h, t, par=hb, roll_up=None):
        b = eb.new(name); b.head = A(h); b.tail = A(t); b.parent = par; b.use_deform = False
        if roll_up is not None: b.align_roll(Vector(roll_up))
        return b
    for s in 'LR':
        c = EC[s]
        nb(f'lid.T.{s}', c, c + np.array([0.04, 0, 0]), roll_up=(0, 0, 1))      # x-axis along world X -> rotate about X
        nb(f'lid.B.{s}', c, c + np.array([0.04, 0, 0]), roll_up=(0, 0, 1))
        for nm in ('inner', 'outer'):
            nb(f'brow.T.{s}.{nm}', skull, skull + np.array([0.04, 0, 0]), roll_up=(0, 0, 1)).use_deform = True
    for s, c in (('L', cL), ('R', cR)):
        b = nb(f'lips.{s}', c, c + np.array([0, 0, 0.02]), roll_up=(0, -1, 0)); b.use_deform = True
    jc = nb('jaw_ctl', head_c, head_c + np.array([0, 0, 0.02]))
    bpy.ops.object.mode_set(mode='OBJECT')
    # lips weights: skin around each corner, smooth falloff, taken from Head/Jaw
    names = [g.name for g in lp.vertex_groups]
    for s, c in (('L', cL), ('R', cR)):
        g = lp.vertex_groups.new(name=f'lips.{s}')
        d = np.linalg.norm((V - c) * np.array([1.0, 1.4, 1.2]), axis=1)
        w = np.clip(1 - d / 0.032, 0, 1); w = w * w * (3 - 2 * w)
        front = V[:, 1] < c[1] + 0.03
        for i in np.nonzero((w > 0.01) & front)[0]:
            i = int(i)
            for gg in lp.data.vertices[i].groups: gg.weight *= (1 - w[i])
            g.add([i], float(w[i]), 'REPLACE')
    # ---------- 2. eyelids (shells around the eyeballs, 2 mm off the eye, 1.5 mm thick)
    def shell(name, c, r, lat0, lat1, lon=80, nlat=8, nlon=28):
        bm = bmesh.new(); rows = []
        for i in range(nlat + 1):
            la = math.radians(lat0 + (lat1 - lat0) * i / nlat); row = []
            for j in range(nlon + 1):
                lo = math.radians(-lon + 2 * lon * j / nlon)
                # forward = -Y
                row.append(bm.verts.new((c[0] + r * math.cos(la) * math.sin(lo), c[1] - r * math.cos(la) * math.cos(lo), c[2] + r * math.sin(la))))
            rows.append(row)
        for i in range(nlat):
            for j in range(nlon):
                bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        me.materials.append(skin)
        for p in me.polygons: p.use_smooth = True
        sd = o.modifiers.new('thick', 'SOLIDIFY'); sd.thickness = 0.0016; sd.offset = 1.0
        return o
    for s in 'LR':
        c, r = EC[s], ER[s] + 0.0022
        up_l = shell(f'Fool.lid.T.{s}', c, r, 40, 96)
        lo_l = shell(f'Fool.lid.B.{s}', c, r, -96, -46)
        _bone_parent(up_l, arm, f'lid.T.{s}'); _bone_parent(lo_l, arm, f'lid.B.{s}')
    # ---------- 3. brows (dark cartoon brows following the forehead)
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    e = lp.evaluated_get(dg); me = e.to_mesh()
    si = [i for i, m in enumerate(lp.data.materials) if m and m.name == 'Fool_skin']
    bvh = BVHTree.FromPolygons([tuple(e.matrix_world @ v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons if p.material_index in si])
    e.to_mesh_clear()
    bmat = bpy.data.materials.new('Fool_brow'); bmat.use_nodes = True
    bb = bmat.node_tree.nodes['Principled BSDF']; bb.inputs['Base Color'].default_value = (0.02, 0.011, 0.006, 1); bb.inputs['Roughness'].default_value = 0.8
    for s in 'LR':
        sg = 1 if s == 'L' else -1
        c, r = EC[s], ER[s]
        bm = bmesh.new(); n = 14; rows = []
        for j in range(n + 1):
            t = j / n                                     # 0 inner -> 1 outer
            x = c[0] + sg * (-0.55 * r + 1.45 * r * t)
            z = c[2] + r + 0.0045 + 0.006 * math.sin(math.pi * t) - 0.004 * t
            hw = 0.0055 * (1.0 - 0.4 * t) + 0.0012        # thicker at the inner end
            row = []
            for dz in (-hw, hw):
                p = Vector((x, c[1] - 0.08, z + dz))
                hit = bvh.ray_cast(p, Vector((0, 1, 0)))
                q = hit[0] if hit[0] is not None else p
                row.append(bm.verts.new(q + hit[1] * 0.0012 if hit[1] is not None else q))
            rows.append(row)
        for j in range(n):
            bm.faces.new((rows[j][0], rows[j + 1][0], rows[j + 1][1], rows[j][1]))
        me = bpy.data.meshes.new(f'Fool.brow.{s}'); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(f'Fool.brow.{s}', me); bpy.context.scene.collection.objects.link(o); me.materials.append(bmat)
        sd = o.modifiers.new('thick', 'SOLIDIFY'); sd.thickness = 0.0015; sd.offset = 1.0
        gi = o.vertex_groups.new(name=f'brow.T.{s}.inner'); go = o.vertex_groups.new(name=f'brow.T.{s}.outer')
        for v in o.data.vertices:
            t = (sg * (v.co.x - c[0]) + 0.55 * r) / (1.45 * r); t = min(1, max(0, t))
            gi.add([v.index], 1 - t, 'REPLACE'); go.add([v.index], t, 'REPLACE')
        o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted()
        md = o.modifiers.new('arm', 'ARMATURE'); md.object = arm
        o.modifiers.move(1, 0)
    # forehead skin follows the brows a little (so they never lift off)
    for s in 'LR':
        c, r = EC[s], ER[s]
        for nm, xo in (('inner', -0.2), ('outer', 0.6)):
            sg = 1 if s == 'L' else -1
            p = np.array([c[0] + sg * xo * r, c[1] - r * 0.6, c[2] + r * 1.1])
            g = lp.vertex_groups.get(f'brow.T.{s}.{nm}') or lp.vertex_groups.new(name=f'brow.T.{s}.{nm}')
            d = np.linalg.norm((V - p) * np.array([1.2, 0.6, 1.6]), axis=1)
            w = np.clip(1 - d / 0.022, 0, 1); w = 0.85 * w * w * (3 - 2 * w)
            for i in np.nonzero(w > 0.01)[0]:
                i = int(i)
                if V[i, 1] > c[1] + 0.02: continue
                for gg in lp.data.vertices[i].groups: gg.weight *= (1 - w[i])
                g.add([i], float(w[i]), 'REPLACE')
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('Fool.'):
            for p in o.data.polygons: p.use_smooth = True
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=OUT)
        print('SAVED', OUT)
    return arm


if __name__ == '__main__':
    build()
