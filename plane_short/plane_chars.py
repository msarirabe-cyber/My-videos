"""Characters of the plane Short: seated skeleton passengers in faded 1950s clothes and hats, the skeleton
captain, airport workers (orange vests, ear defenders) and the tower controller."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
from kit import *          # noqa
import kit, lib

SKEL_MAP = dict(hips='PELVIS', spine='VERTEBRAE_L3', spine1='VERTEBRAE_T12', chest='VERTEBRAE_T6', neck='VERTEBRAE_C7',
                head='HEAD', head_end=None)
for s, S in (('L', '.L'), ('R', '.R')):
    SKEL_MAP.update({s + 'clav': 'CLAVICLE' + S, s + 'arm': 'HUMERUS' + S, s + 'fore': 'MCH_forearm' + S, s + 'hand': 'HAND' + S,
                     s + 'thigh': 'MCH_femur' + S, s + 'shin': 'TIBIA' + S, s + 'foot': 'FOOT' + S, s + 'toe': 'MCH_toes' + S})
    for f, F in (('index', 'INDEX'), ('middle', 'MID'), ('ring', 'RING'), ('pinky', 'PINKY')):
        for i, L in enumerate('ABC'):
            SKEL_MAP[f'{s}{f}{i + 1}'] = f'FING_{F}_{L}{S}'
    SKEL_MAP[s + 'thumb1'] = 'THUMB_PALM' + S
    SKEL_MAP[s + 'thumb2'] = 'FING_THUMB_A' + S
    SKEL_MAP[s + 'thumb3'] = 'FING_THUMB_B' + S

class SkelActor(Actor):
    """The rigged skeleton model with its IK/constraint rig stripped to a plain FK hierarchy."""
    def __init__(self, name, height=1.64):
        self.name, self.kind = name, 'skel'
        with bpy.data.libraries.load(kit.SKEL) as (src, dst):
            dst.objects = [n for n in src.objects]
        objs = [o for o in dst.objects if o is not None and o.type in ('ARMATURE', 'MESH')]
        for o in dst.objects:
            if o is not None and o.type not in ('ARMATURE', 'MESH'): bpy.data.objects.remove(o)
        for o in objs: lib.link(o)
        arm = [o for o in objs if o.type == 'ARMATURE'][0]
        # strip constraints and drivers; make a clean FK chain
        for pb in arm.pose.bones:
            for c in list(pb.constraints): pb.constraints.remove(c)
        if arm.animation_data: arm.animation_data_clear()
        for o in bpy.context.view_layer.objects: o.select_set(False)
        bpy.context.view_layer.objects.active = arm; arm.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        eb = arm.data.edit_bones
        def rp(child, parent):
            if child in eb and parent in eb: eb[child].use_connect = False; eb[child].parent = eb[parent]
        rp('HEAD', 'VERTEBRAE_C1(atlas)')
        for S in ('.L', '.R'):
            rp('MCH_forearm' + S, 'HUMERUS' + S)
            for b in ('RADIUS', 'ULNA', 'HAND'): rp(b + S, 'MCH_forearm' + S)
            rp('TIBIA' + S, 'MCH_femur' + S); rp('FEMUR' + S, 'MCH_femur' + S); rp('FOOT' + S, 'TIBIA' + S)
            rp('MCH_toes' + S, 'FOOT' + S)
        rp('PELVIS', None) if False else None
        # PELVIS becomes the root
        eb['PELVIS'].parent = None
        bpy.ops.object.mode_set(mode='OBJECT')
        for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
        self.objs = objs; self.arm = arm; self.meshes = [o for o in objs if o.type == 'MESH']
        for o in objs: o.name = f'{name}_{o.name}'
        bpy.context.view_layer.update()
        # normalise height / feet on the floor
        dg = bpy.context.evaluated_depsgraph_get(); pts = []
        for o in self.meshes:
            oe = o.evaluated_get(dg); me = oe.to_mesh()
            pts += [o.matrix_world @ v.co for v in me.vertices]; oe.to_mesh_clear()
        mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
        s = height / (mx.z - mn.z)
        self.root = empty(name + '_ROOT')
        fix = Matrix.Scale(s, 4) @ Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)))
        for o in objs:
            if o.parent is None:
                o.matrix_world = fix @ o.matrix_world; o.parent = self.root
        # the bone meshes must follow the armature (they are not parented in the file)
        bpy.context.view_layer.update()
        self.map = dict(SKEL_MAP)
        arm.data.pose_position = 'POSE'
        for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
        self.C = self.root.matrix_world.inverted() @ arm.matrix_world; self.Ci = self.C.inverted()
        self.rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}
        self.base = {pb.name: pb.matrix.copy() for pb in arm.pose.bones}
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in arm.data.bones}
        self.children = {b.name: [c.name for c in b.children] for b in arm.data.bones}
        self.order = [b.name for b in arm.data.bones]
        depth = {}
        for n in self.order:
            p = self.parent[n]; depth[n] = 0 if p is None else depth[p] + 1
        self.order.sort(key=lambda n: depth[n])
        self.frames = {}; self.animated = set(); self.reset()
        self.P('head_end')
        self.ankle_h = {s_: self.P(s_ + 'foot').z for s_ in 'LR'}
        self.foot_vec = {s_: self.P(s_ + 'toe') - self.P(s_ + 'foot') for s_ in 'LR'}
        self.hip_h = self.P('hips').z
        self.leg_len = {s_: (self.P(s_ + 'shin') - self.P(s_ + 'thigh')).length + (self.P(s_ + 'foot') - self.P(s_ + 'shin')).length for s_ in 'LR'}
        self.palm_rest = {}
        self.head_top = 0
        for o in self.meshes:     # bone material: clean, dusty bone-white
            for i, m in enumerate(o.data.materials):
                if m is None: continue
                mc = m.copy(); o.data.materials[i] = mc
                try: lib.recolor_flat(mc, (0.78, 0.74, 0.64), 0.45, rough=0.75)
                except Exception: pass

    def face_dir(self):
        # skull faces -Y in the rest pose
        return (self.bone_rot('head') @ Vector((0, -1, 0))).normalized()

# ---------------------------------------------------------------- seated pose
def seat_pose(a, seat_top, seat_front_y, yaw, head_tilt=(0.0, 0.0), hands='lap', slump=0.0, rnd=None):
    """Pose the skeleton seated in character space (facing -Y), then place it.
    seat_top: z of the cushion top; the pelvis sits on it. Returns nothing (pose stored at frame 0)."""
    rnd = rnd or random.Random(0)
    a.reset()
    F = Vector((0, -1, 0))
    hip_z = seat_top + 0.1
    a.place(Vector((0, 0.0, hip_z)), 0.0, pitch=-0.12 - slump)
    # feet flat on the floor in front of the seat, knees bent (two-bone IK)
    for s, sg in (('L', 1), ('R', -1)):
        th = a.P(s + 'thigh')
        ank = Vector((th.x + sg * 0.03, th.y - 0.42, a.ankle_h[s] + 0.004))
        a.leg(s, ank, Vector((sg * 0.05, -1, 0)), knee_dir=Vector((0, -1, 0.6)))
    # spine slight slump, head tilt
    a.bend('spine1', 0.08 + slump * 0.5, Vector((1, 0, 0)))
    a.bend('chest', 0.05, Vector((1, 0, 0)))
    a.bend('neck', head_tilt[0] * 0.5, Vector((1, 0, 0)))
    a.rot('head', Quaternion(Vector((0, 1, 0)), head_tilt[1]) @ Quaternion(Vector((1, 0, 0)), head_tilt[0] * 0.5))
    # arms: hands resting on the thighs (lap) or on the armrests
    for s, sg in (('L', 1), ('R', -1)):
        sh = a.P(s + 'arm')
        if hands == 'lap':
            wrist = a.P(s + 'thigh') + Vector((-sg * 0.03, -0.2 - rnd.uniform(0, 0.05), 0.07))
            a.arm_ik(s, wrist, Vector((sg * 0.15, 0.6, -0.4)))
            a.hand(s, Vector((-sg * 0.25, -1, -0.25)), Vector((0, 0, -1)))
            a.curl(s, 0.35, thumb=0.2)
        else:
            wrist = a.P(s + 'thigh') + Vector((sg * 0.06, -0.12, 0.09))
            a.arm_ik(s, wrist, Vector((sg * 0.2, 0.6, -0.4)))
            a.hand(s, Vector((0, -1, -0.15)), Vector((0, 0, -1)))
            a.curl(s, 0.6, thumb=0.4)
    a.commit(0)
    a.finalize()

# ---------------------------------------------------------------- 1950s clothes over the posed bones
def suit_for(a, name, col=(0.25, 0.22, 0.18), trousers_col=None, open_front=True):
    """Jacket + trousers built from metaball capsules along the posed bones; the jacket is open at the
    front (ribs visible) and the sleeves end above the wrists. Returns a mesh object in world space."""
    bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
    W = a.root.matrix_world
    def P(k): a.sync(0); return W @ a.P(k)
    mb = bpy.data.metaballs.new(name + '_mb'); mb.resolution = 0.025; mb.render_resolution = 0.018; mb.threshold = 0.6
    ob = bpy.data.objects.new(name + '_mbo', mb); lib.link(ob)
    def capsule(p, q, r):
        e = mb.elements.new(); e.type = 'CAPSULE'
        d = q - p; L = d.length
        e.co = (p + q) / 2; e.radius = r; e.size_x = L / 2
        e.rotation = Vector((1, 0, 0)).rotation_difference(d.normalized())
    def ball(p, r):
        e = mb.elements.new(); e.type = 'BALL'; e.co = p; e.radius = r
    hips, chest, neck = P('hips'), P('chest'), P('neck')
    # torso: shoulders wide, a little chest
    capsule(hips + Vector((0, 0, 0.02)), chest, 0.165)
    capsule(P('Larm'), P('Rarm'), 0.11)
    capsule(chest, neck - (neck - chest) * 0.25, 0.14)
    for s in 'LR':
        e_ = P(s + 'fore'); w_ = P(s + 'hand')
        capsule(P(s + 'arm'), e_, 0.068)
        capsule(e_, e_ + (w_ - e_) * 0.82, 0.058)
        k_ = P(s + 'shin'); an = P(s + 'foot')
        capsule(P(s + 'thigh'), k_, 0.088)
        capsule(k_, k_ + (an - k_) * 0.9, 0.066)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); bpy.data.metaballs.remove(mb)
    o = bpy.data.objects.new(name, me); lib.link(o)
    # cut the jacket open at the front of the chest and remove the collar band over the neck
    bm = bmesh.new(); bm.from_mesh(me)
    fwd = (a.root.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
    up = (neck - hips).normalized()
    side = up.cross(fwd).normalized()
    dele = []
    for f in bm.faces:
        c = f.calc_center_median()
        rel = c - hips
        h = rel.dot(up); lat = abs(rel.dot(side)); fr = rel.dot(fwd)
        n = f.normal
        if open_front and n.dot(fwd) > 0.35 and (neck - hips).length * 0.3 < h < (neck - hips).length * 1.05 and lat < 0.11 + 0.08 * (h / (neck - hips).length):
            dele.append(f)
        elif h > (neck - hips).length * 0.97 and lat < 0.09:
            dele.append(f)
    bmesh.ops.delete(bm, geom=dele, context='FACES')
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    jm = kit.fabric(name + '_cloth', col, rough=0.9, noise=0.2, scale=90)
    me.materials.append(jm)
    if trousers_col:
        tm = kit.fabric(name + '_trou', trousers_col, rough=0.9, noise=0.2, scale=90); me.materials.append(tm)
        for p in me.polygons:
            c = p.center; rel = c - hips
            if rel.dot(up) < 0.05: p.material_index = 1
    sol = o.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.006; sol.offset = 1.0
    return o

def bake_static(a, extra=(), name='baked'):
    """Evaluate the posed skeleton (frame 0) + extra objects into one static mesh object."""
    bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    parts = []
    for o in list(a.meshes) + list(extra):
        if o is None: continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.transform(o.matrix_world)
        parts.append(me)
    bm = bmesh.new()
    mats = []
    for me in parts:
        offset = len(mats)
        for m in me.materials: mats.append(m)
        for p in me.polygons: p.material_index += offset
        bm.from_mesh(me)
    out = bpy.data.meshes.new(name); bm.to_mesh(out); bm.free()
    for m in mats: out.materials.append(m)
    for me in parts: bpy.data.meshes.remove(me)
    o = bpy.data.objects.new(name, out); lib.link(o)
    return o

def remove_actor(a, extra=()):
    for o in list(a.objs) + [a.root] + list(extra):
        if o and o.name in bpy.data.objects: bpy.data.objects.remove(o)

# ---------------------------------------------------------------- fitting into the DC-3 seats
def world_bvh(objs):
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    vs, ps = [], []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        off = len(vs); vs += [o.matrix_world @ v.co for v in me.vertices]
        ps += [tuple(i + off for i in p.vertices) for p in me.polygons]
        oe.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps), vs

def settle(obj, env_bvh, down=Vector((0, 0, -1)), back=None, step=0.002, max_d=0.3):
    """Move obj along `down` until it touches env (first overlap), then back off one step; then (optionally)
    along `back` the same way. Returns the total offset applied."""
    from mathutils.bvhtree import BVHTree
    total = Vector()
    def overl():
        b, _ = world_bvh([obj]); return bool(b.overlap(env_bvh))
    for d in ([down] + ([back] if back is not None else [])):
        # first make sure we start free
        k = 0
        while overl() and k < 12:
            obj.location -= d * step * 4; total -= d * step * 4; bpy.context.view_layer.update(); k += 1
        moved = 0.0
        while moved < max_d:
            obj.location += d * step; bpy.context.view_layer.update()
            if overl():
                obj.location -= d * step; bpy.context.view_layer.update(); break
            moved += step; total += d * step
    return total

def seat_frame(P, seat):
    """Cushion top height and backrest position of one DC-3 seat (seats face -X)."""
    from mathutils.bvhtree import BVHTree
    vs = seat['verts']; lo, hi = seat['lo'], seat['hi']
    c = (lo + hi) / 2
    # cushion top: highest point within the front 60% of the seat footprint
    cush = [v for v in vs if v.x < lo.x + (hi.x - lo.x) * 0.55 and abs(v.y - c.y) < (hi.y - lo.y) * 0.3]
    top = max(v.z for v in cush if v.z < lo.z + (hi.z - lo.z) * 0.6)
    return dict(center=Vector((lo.x + (hi.x - lo.x) * 0.35, c.y, top)), top=top, back_x=hi.x, lo=lo, hi=hi)

PALETTE = [((0.32, 0.27, 0.2), (0.2, 0.18, 0.16), (0.24, 0.2, 0.16)), ((0.2, 0.22, 0.25), (0.16, 0.16, 0.17), (0.18, 0.17, 0.16)),
           ((0.3, 0.26, 0.22), (0.22, 0.2, 0.18), (0.12, 0.11, 0.1)), ((0.26, 0.24, 0.17), (0.18, 0.17, 0.14), (0.3, 0.26, 0.2)),
           ((0.22, 0.18, 0.17), (0.15, 0.14, 0.13), (0.2, 0.17, 0.13))]

def make_passenger(i, seat_info, P, rnd, hat_kind='fedora', seat_h=0.36):
    """Build one seated skeleton passenger (static, baked) in its seat. Returns the baked object."""
    a = SkelActor(f'pax{i}')
    jacket, trou, hatc = PALETTE[i % len(PALETTE)]
    hat = kit.fitted_hat(a, f'pax{i}_hat', hat_kind, col=hatc, band_col=(0.05, 0.04, 0.035), parts=('BONES_HEAD',)) if hat_kind else None
    tilt = (rnd.uniform(0.05, 0.45), rnd.uniform(-0.3, 0.3))
    seat_pose(a, seat_h, 0.0, 0.0, head_tilt=tilt, hands='lap' if rnd.random() < 0.7 else 'arm', slump=rnd.uniform(0.0, 0.12), rnd=rnd)
    suit = suit_for(a, f'pax{i}_suit', jacket, trou)
    o = bake_static(a, [hat, suit] if hat else [suit], name=f'pax{i}')
    remove_actor(a, [hat, suit] if hat else [suit])
    hv = [m for m in bpy.data.objects if m.name.startswith(f'pax{i}_hat_visor')]
    for m in hv: bpy.data.objects.remove(m)
    # turn to face -X (the cockpit); origin = floor point under the hip joint
    o.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'Z'))
    return o

def fill_cabin(P, n_variants=5, seed=5):
    """Seat a skeleton passenger in every passenger seat: n_variants baked variants (different clothes, hats,
    head tilts, hands) fitted on the first seat (posed for the real seat height, pelvis on the cushion, back
    against the backrest, checked by collision tests), then linked copies in the other seats."""
    rnd = random.Random(seed)
    seats = P.seats()
    seat_obj = bpy.data.objects['Object_0']
    env, _ = world_bvh([seat_obj])
    allb, _ = world_bvh([o for o in P.meshes if o.name in ('Object_41', 'Object_26', 'Object_25', 'Object_21', 'Object_22', 'Object_24', 'Object_0')])
    st0 = seats[0]; lo, hi = st0['lo'], st0['hi']; yc = (lo.y + hi.y) / 2
    xm = lo.x + (hi.x - lo.x) * 0.4
    cz = env.ray_cast(Vector((xm, yc, hi.z + 0.2)), Vector((0, 0, -1)), 3.0)[0].z          # cushion top
    floor_z = allb.ray_cast(Vector((xm, -0.3, cz + 0.2)), Vector((0, 0, -1)), 3.0)[0].z    # aisle floor
    bx = env.ray_cast(Vector((lo.x - 0.1, yc, cz + 0.3)), Vector((1, 0, 0)), 2.0)[0].x       # backrest face
    seat_h = cz - floor_z
    print('SEAT cz', round(cz, 3), 'floor', round(floor_z, 3), 'back', round(bx, 3), 'lo', lo, 'hi', hi, flush=True)
    variants = []
    for k in range(n_variants):
        o = make_passenger(k, None, P, rnd, hat_kind=('fedora', 'fedora', None, 'bowler', 'fedora')[k % 5], seat_h=seat_h)
        o.location = Vector((bx - 0.2, yc, floor_z + 0.004))
        bpy.context.view_layer.update()
        # small corrections only: back against the backrest, then down onto the cushion
        settle(o, env, down=Vector((1, 0, 0)), step=0.004, max_d=0.12)
        settle(o, env, down=Vector((0, 0, -1)), step=0.002, max_d=0.03)
        b_, _ = world_bvh([o])
        ov = b_.overlap(env)
        print('PAX', k, 'offset', tuple(round(x, 3) for x in (o.location - Vector((bx, yc, floor_z)))), 'overlaps', len(ov), flush=True)
        variants.append((o, o.location - Vector((lo.x, lo.y, 0))))
    out = []
    for i, st in enumerate(seats):
        v, off = variants[i % n_variants]
        o = v if i < n_variants else bpy.data.objects.new(f'pax_seat{i}', v.data)
        if i >= n_variants: lib.link(o)
        o.location = Vector((st['lo'].x, st['lo'].y, 0)) + off
        out.append(o)
    return out, floor_z

# ---------------------------------------------------------------- the captain
YOKE_L = dict(center=Vector((-8.261, -0.38, 3.585)), outer=Vector((-8.261, -0.535, 3.575)), inner=Vector((-8.261, -0.225, 3.575)))

def make_captain(P, palm_gap=0.038, curl=0.95, back=0.06, height=1.5, fwd_feet=0.42):
    """Skeleton captain in the left pilot seat, pilot cap, navy uniform, bony fingers wrapped around the
    horns of the control yoke. Built at the plane's current placement (plane root at its build location)."""
    a = SkelActor('captain', height=height)
    hat = kit.fitted_hat(a, 'captain_cap', 'pilot', col=(0.04, 0.05, 0.1), band_col=(0.6, 0.48, 0.15), parts=('BONES_HEAD',))
    seat = bpy.data.objects['Object_53']
    env, _ = world_bvh([seat])
    allb, _ = world_bvh([o for o in P.meshes])
    sy = -0.5
    cz = env.ray_cast(Vector((-7.98, sy, 4.2)), Vector((0, 0, -1)), 3.0)[0].z
    bx = env.ray_cast(Vector((-8.4, sy, cz + 0.3)), Vector((1, 0, 0)), 2.0)[0]
    bx = bx.x if bx is not None else -7.72
    fl = allb.ray_cast(Vector((-8.0, sy, cz - 0.05)), Vector((0, 0, -1)), 3.0)[0]
    floor_z = fl.z if fl is not None else cz - 0.42
    O = Vector((bx - 0.17, sy, floor_z + 0.004))
    a.root.location = O; a.root.rotation_euler = (0, 0, -math.pi / 2)
    bpy.context.view_layer.update()
    Ri = a.root.matrix_world.inverted()
    seat_h = cz - floor_z
    a.reset()
    a.place(Vector((0, 0, seat_h + 0.1)), 0.0, pitch=-0.06)
    for s, sg in (('L', 1), ('R', -1)):
        th = a.P(s + 'thigh')
        # legs fit in the 27 cm gap between the yoke column (left) and the throttle pedestal (right)
        ank = Vector((-0.125 if s == 'L' else -0.262, th.y - fwd_feet, a.ankle_h[s] + 0.004))
        a.leg(s, ank, Vector((-0.05, -1, 0)), knee_dir=Vector(((-0.125 if s == 'L' else -0.262) - th.x, -0.45, -0.1)))
    a.bend('spine1', 0.24, Vector((1, 0, 0)))
    a.rot('head', Quaternion(Vector((1, 0, 0)), 0.25) @ Quaternion(Vector((0, 1, 0)), 0.12))
    fdir = Ri.to_3x3() @ Vector((-1, 0, 0))                 # forward (toward the panel) in character space
    for s, key, palm_w in (('L', 'outer', Vector((0, 1, 0))), ('R', 'inner', Vector((0, -1, 0)))):
        g = Ri @ YOKE_L[key]
        palm = (Ri.to_3x3() @ palm_w).normalized()          # palm faces the wheel centre
        f = (fdir - palm * fdir.dot(palm)).normalized()
        f = (f + Vector((0, 0, 0.25))).normalized()
        wrist = g - palm * palm_gap - f * back
        a.arm_ik(s, wrist, Vector((-palm.x * 0.6, 0.3, -0.6)))
        a.hand(s, f, palm)
        a.curl(s, curl, thumb=0.9 * curl / 1.25)
    a.commit(0); a.finalize()
    suit = suit_for(a, 'captain_suit', (0.045, 0.05, 0.1), (0.04, 0.045, 0.09))
    o = bake_static(a, [hat, suit], name='captain')
    visor = [m for m in bpy.data.objects if m.name.startswith('captain_cap_visor')]
    o2 = bake_static(a, visor, name='captain_visor') if visor else None
    remove_actor(a, [hat, suit] + visor)
    # report contact between fingertips and the yoke horns
    yoke = bpy.data.objects['Object_36']
    yb, _ = world_bvh([yoke]); cb, cvs = world_bvh([o])
    # fingertip contact: distance from the finger-bone meshes to the yoke
    depth = 0.0
    for v in cvs:
        loc, nor, idx, dist = yb.find_nearest(v)
        if loc is not None and dist < 0.03 and (v - loc).dot(nor) < 0: depth = max(depth, dist)
    print('CAPTAIN max finger depth inside the yoke (mm)', round(depth * 1000, 1), flush=True)
    near = [yb.find_nearest(v)[3] for v in cvs]
    close = sum(1 for d in near if d is not None and d < 0.012)
    print('CAPTAIN yoke overlaps', len(cb.overlap(yb)), 'seat overlaps', len(cb.overlap(env)), 'verts within 12mm of yoke', close, flush=True)
    return o, o2

# ---------------------------------------------------------------- airport people (1989)
def hivis_mat():
    m = bpy.data.materials.new('hivis'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = 1.2
    wv.wave_profile = 'SAW'
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'GREATER_THAN'; st.inputs[1].default_value = 0.86
    nt.links.new(wv.outputs['Fac'], st.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs[6].default_value = (1.0, 0.28, 0.02, 1); mx.inputs[7].default_value = (0.75, 0.75, 0.72, 1)
    nt.links.new(st.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.7
    return m

def ear_defenders(a, name):
    """Red ear-muff cups on the ears joined by a headband over the crown, parented to the head bone."""
    a.reset()
    pts = kit.actor_points(a, ('Head', 'Skin_Head', 'Hair', 'hair', 'Avatar', 'body'), dense=0.006)
    O, X, Y, Z = kit.head_frame(a)
    loc = [Vector(((p - O).dot(X), (p - O).dot(Y), (p - O).dot(Z))) for p in pts]
    top = max(q.z for q in loc)
    ez = top - 0.13                                   # ear height
    band = [q for q in loc if abs(q.z - ez) < 0.012]
    xl = max(q.x for q in band); xr = min(q.x for q in band)
    cy = sum(q.y for q in band) / len(band)
    red = mat('muff_red', (0.6, 0.05, 0.04), 0.4); blk = mat('muff_black', (0.02, 0.02, 0.02), 0.6)
    Mh = Matrix(((X.x, Y.x, Z.x, O.x), (X.y, Y.y, Z.y, O.y), (X.z, Y.z, Z.z, O.z), (0, 0, 0, 1)))
    parts = []
    for sg, xx in ((1, xl), (-1, xr)):
        c = cyl(f'{name}_cup{sg}', 0.045, 0.035, (0, 0, 0), red, seg=24)
        c.data.transform(Matrix.Rotation(sg * math.pi / 2, 4, 'Y'))
        c.data.transform(Matrix.Translation((xx + sg * 0.003, cy + 0.005, ez)))
        c.data.transform(Mh)
        parts.append(c)
    # headband: arc over the crown, just above the hair
    bm = bmesh.new(); prev = None; ring = []
    for i in range(25):
        u = i / 24; ang = math.pi * u
        xx = (xl + 0.01) * math.cos(ang) if math.cos(ang) >= 0 else (-xr + 0.01) * math.cos(ang)
        sec = [q for q in loc if abs(q.x - xx) < 0.01 and abs(q.y - cy) < 0.03]
        zz = (max(q.z for q in sec) + 0.008) if sec else ez + 0.05
        zz = max(zz, ez + 0.03 + (top + 0.01 - ez - 0.03) * math.sin(ang))
        ring.append((xx, cy, zz))
    for i, (x_, y_, z_) in enumerate(ring):
        vs = [bm.verts.new((x_, y_ - 0.012, z_)), bm.verts.new((x_, y_ + 0.012, z_)), bm.verts.new((x_, y_ + 0.012, z_ + 0.008)), bm.verts.new((x_, y_ - 0.012, z_ + 0.008))]
        if prev:
            for k in range(4): bm.faces.new((prev[k], prev[(k + 1) % 4], vs[(k + 1) % 4], vs[k]))
        prev = vs
    bmesh.ops.transform(bm, matrix=Mh, verts=bm.verts)
    parts.append(mesh_obj(name + '_band', bm, blk))
    for p_ in parts:
        p_.parent = a.root; bpy.context.view_layer.update(); lib.bone_parent(p_, a.arm, a.map['head'])
    return parts

def make_worker(i, kind='man'):
    """1989 ground worker: dark work clothes, orange hi-vis vest with reflective bands, ear defenders."""
    if kind == 'man':
        a = Actor(f'worker{i}', kit.MAN_B, 'man', 1.78)
        vest = hivis_mat(); work = kit.fabric(f'worker{i}_work', (0.08, 0.1, 0.16), rough=0.85)
        Ri = a.root.matrix_world.inverted()
        for o in a.meshes:
            nm = o.data.materials[0].name if o.data.materials else ''
            if 'T_shirt' in nm:
                o.data.materials[0] = work
                def torso(o_, f, w):
                    c = Ri @ f.center; s = 'L' if c.x > 0 else 'R'
                    return abs(c.x) < abs(a.P(s + 'arm').x) - 0.01
                kit.assign_faces(o, vest, torso)
            elif 'Skin_Arm' in nm:
                pass
            elif 'Classic_Shorts' in nm or 'Skin_Leg' in nm:
                o.data.materials[0] = work
    else:
        sys.path.insert(0, os.path.join(REPO, 'bullet_short'))
        body, arm = kit.rig_tpose_obj(f'worker{i}', kit.IWI, 1.8, flip=False)
        a = kit.RiggedActor(f'worker{i}', body, arm)
        vest = hivis_mat()
        mats = [m.name if m else '' for m in body.data.materials]
        for k, m in enumerate(body.data.materials):
            if m is None: continue
            mc = m.copy(); body.data.materials[k] = mc
            if 'Bottom' in m.name: lib.recolor_flat(mc, (0.08, 0.1, 0.15), 0.5, rough=0.85)
            if 'Top' in m.name: body.data.materials[k] = vest
        a.sole = 0.045          # IWI shoes: the sole reaches lower than the fitted ankle height suggests
    ear_defenders(a, f'worker{i}_muffs')
    return a

def make_controller():
    a = lib.make_dave('controller', 'shul', 1.78)
    return a
