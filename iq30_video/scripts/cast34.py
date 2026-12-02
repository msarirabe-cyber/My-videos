"""iq30 scenes 3-4 cast: every role -> which PSX model + outfit variant (assets/characters/psx/<char>/faces_<variant>).
load_role(role) returns (arm, meshes, extra_objs). Heights are set BEFORE mocap (UPDATES 2026-11-29 scan 2)."""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build34 import *        # noqa
import build34

P = build34.P
CAST = {
    # role:        (src,     variant,   height, mask,  label)
    'you':         ('you',   None,      None,   False, 'You - psx_walk_cycle_man (scene 2 model + approved faces)'),
    'driver_red':  ('hs',    None,      1.76,   False, 'Driver 1 - psx_high_school, original red jacket'),
    'driver_blue': ('male02', 'driver', 1.80,   False, 'Driver 2 - psx_male_02, blue jacket + red tee'),
    'driver_brown': ('man',  'driver',  1.78,   False, 'Driver 3 - psx_man, brown trousers'),
    'driver_teal': ('hs',    'driver',  1.74,   False, 'Driver 4 - psx_high_school, teal jacket, black jeans'),
    'walker_yellow': ('hs',  'walker',  1.75,   False, 'Highway walker 1 - psx_high_school, yellow jacket, khaki trousers'),
    'walker_green': ('male02', 'walker', 1.79,  False, 'Highway walker 2 - psx_male_02, green jacket, cream tee'),
    'biz_navy':    ('hs',    'suit',    1.77,   False, 'Businessman 1 - psx_high_school, navy suit'),
    'biz_grey':    ('male02', 'suit',   1.81,   False, 'Businessman 2 - psx_male_02, grey suit'),
    'biz_black':   ('man',   'suit',    1.79,   False, 'Businessman 3 - psx_man, black jacket + charcoal trousers'),
    'car_thief':   ('man',   None,      1.78,   True,  'Car thief - psx_man, original dark clothes + black ski mask'),
    'bank_thief':  ('hs',    'thief',   1.76,   True,  'Bank thief - psx_high_school, black/grey + black ski mask'),
    'attacker':    ('male02', 'attacker', 1.80, False, 'Attacker - psx_male_02, maroon jacket, grey tee'),
    'medic_1':     ('hs',    'medic',   1.76,   False, 'Medic 1 - psx_high_school, blue uniform'),
    'medic_2':     ('male02', 'medic',  1.81,   False, 'Medic 2 - psx_male_02, blue uniform'),
}
FOLDER = {'hs': 'psx_high_school', 'male02': 'psx_male_02', 'man': 'psx_man'}
RLP_COLORS = {'teal': {'Material.001': (0.85, 0.66, 0.52), 'Material.003': (0.10, 0.42, 0.42), 'Material.004': (0.22, 0.22, 0.25), 'Material.008': (0.12, 0.1, 0.09)}}

def load_role(role):
    src, var, h, mask, _ = CAST[role]
    if src == 'you':
        arm, meshes, _ = load_char('you'); return arm, meshes, []
    if src == 'rlp':
        arm, meshes = load_extra('rlp', role, height=h)
        _recolor_rlp(meshes, RLP_COLORS[var])
        return arm, meshes, []
    tex = None
    if var: tex = f'{P}{FOLDER[src]}/faces_{var}/face_neutral.png'
    arm, meshes = load_extra(src, role, tex_img=tex, variant=var, height=h)
    extra = [make_head_mask(arm, meshes, role)] if mask else []
    return arm, meshes, extra

def _recolor_rlp(meshes, cols):
    done = {}
    for o in meshes:
        for s in o.material_slots:
            m = s.material
            if not m: continue
            base = m.name if m.name in cols else None
            if base is None: continue
            if base not in done:
                nm = m.copy(); nm.use_nodes = True
                b = [n for n in nm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
                if b: b[0].inputs['Base Color'].default_value = (*cols[base], 1); b[0].inputs['Roughness'].default_value = 0.9
                nm.diffuse_color = (*cols[base], 1); done[base] = nm
            s.material = done[base]

def make_head_mask(arm, meshes, name):
    """ski mask that CAN'T clip: a copy of the character's own head/neck skin (Head-weighted faces), pushed
    6 mm outward along the normals, black knit, with an eye slot cut out. Same armature weights -> follows every move."""
    src = max(meshes, key=lambda o: len(o.data.vertices))
    hg = [g for g in src.vertex_groups if g.name.endswith('Head') or g.name.endswith('HeadTop_End')]
    ng = [g for g in src.vertex_groups if g.name.endswith('Neck')]
    if not hg: raise RuntimeError('no head group on ' + src.name)
    hidx = {g.index for g in hg}; nidx = {g.index for g in ng}
    def w(v, idx): return sum(g.weight for g in v.groups if g.group in idx)
    me = src.data
    keep_v = {v.index for v in me.vertices if w(v, hidx) > 0.5 or w(v, nidx) > 0.6}
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    dl = bm.verts.layers.deform.verify()
    kill = [f for f in bm.faces if not all(v.index in keep_v for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    # eye slot: in the rest pose the model faces -Y (FBX import); find the crown and the front
    M = src.matrix_world
    pts = [(M @ v.co) for v in bm.verts]
    top = max(p.z for p in pts); front = min(p.y for p in pts); H = top - min(p.z for p in pts)
    S = M.to_scale()[0] if M.to_scale()[0] else 1
    # eyes ~ 11 cm below the crown on a 1.78 m man, slot 3.4 cm tall, 10 cm wide (world units -> scaled)
    scl = (arm.matrix_world.to_scale()[0])
    eye_z = top - 0.115 * _height_scale(meshes); half = 0.019 * _height_scale(meshes); wid = 0.05 * _height_scale(meshes)
    cx = sum(p.x for p in pts) / len(pts)
    eye = []
    for f in bm.faces:
        c = M @ f.calc_center_median()
        n = (M.to_3x3() @ f.normal).normalized()
        if abs(c.z - eye_z) < half and abs(c.x - cx) < wid and n.y < -0.3: eye.append(f)
    bmesh.ops.delete(bm, geom=eye, context='FACES')
    for v in bm.verts: v.co += v.normal * (0.006 / max(1e-6, (M.to_scale()[0])))
    nm = bpy.data.meshes.new(name + '_skimask'); bm.to_mesh(nm); bm.free()
    o = bpy.data.objects.new(name + '_skimask', nm); bpy.context.scene.collection.objects.link(o)
    o.parent = src.parent; o.matrix_parent_inverse = src.matrix_parent_inverse.copy(); o.matrix_world = src.matrix_world.copy()
    for g in src.vertex_groups: o.vertex_groups.new(name=g.name)
    md = o.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    nm.materials.clear()
    img = noise_image('knit_tex', (0.05, 0.05, 0.055), 0.025, 32, 11)
    nm.materials.append(mat('knit_black', (0.05, 0.05, 0.055), rough=0.95, spec=0.05, img=img))
    for p in nm.polygons: p.use_smooth = False
    return o

def _height_scale(meshes):
    lo, hi = eval_bbox(meshes); return (hi.z - lo.z) / 1.78

def fit_watch(arm, meshes, side='Left', name='WATCH'):
    """wristwatch on the wrist: ring centred 3.5 cm up the forearm from the wrist joint, axis along the forearm,
    radius = the arm's own radius there + 2.5 mm (never inside the skin). Child Of the forearm bone."""
    import numpy as np
    bpy.context.view_layer.update()
    fa = [b for b in arm.pose.bones if b.name.endswith(side + 'ForeArm')][0]
    W = arm.matrix_world; wrist = W @ fa.tail; elbow = W @ fa.head
    ax = (wrist - elbow).normalized(); c = wrist - ax * 0.035
    lo_, hi_ = eval_bbox(meshes)
    dg = bpy.context.evaluated_depsgraph_get(); rad = 0.0
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        Mw = np.array(o.matrix_world); P_ = co @ Mw[:3, :3].T + Mw[:3, 3]
        d = P_ - np.array(c); t = d @ np.array(ax); radial = np.linalg.norm(d - np.outer(t, ax), axis=1)
        gi = {g.index for g in o.vertex_groups if g.name.endswith((side + 'ForeArm', side + 'Hand'))}
        arm_v = np.zeros(n, bool)
        for v in o.data.vertices:
            if sum(g.weight for g in v.groups if g.group in gi) > 0.5: arm_v[v.index] = True
        sel = (np.abs(t) < 0.04) & (radial < 0.07) & arm_v     # low-poly arms: few vertices, use a 8 cm slab
        if sel.any(): rad = max(rad, float(radial[sel].max()))
        e.to_mesh_clear()
    w, parts = make_watch(name)
    s = (rad + 0.0025) / 0.032 if rad > 0 else 1.0
    w.scale = (1, s, s)
    # ring axis = local X -> forearm axis; dial (local +Z) faces up/back of the wrist
    up = Vector((0, 0, 1)); y = up.cross(ax).normalized(); z = ax.cross(y)
    R = Matrix((ax, y, z)).transposed().to_4x4()
    w.matrix_world = Matrix.Translation(c) @ R @ Matrix.Diagonal((1, s, s, 1))
    con = w.constraints.new('CHILD_OF'); con.target = arm; con.subtarget = fa.name
    bpy.context.view_layer.update(); con.inverse_matrix = (W @ fa.matrix).inverted()
    return w, parts, rad
