"""snakebite_short - shared scene code (Blender 4.2 bpy).
Reuses the 30 IQ scene-2 code as built (iq30_build.py = iq30_video/scripts/build.py, ps1.py unchanged,
bathroom set-up as iq30_video/scripts/scene_bath.py).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, bmesh, math, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion
import iq30_build as B
from iq30_build import mat, obj_from_bm, bbox, area, world, camera, render, noise_image
import ps1, faces, mocap

VID = os.path.abspath(os.path.join(HERE, '..'))
FPS = 24
WORDS = json.load(open(os.path.join(VID, 'snakebite_words.json')))

def fr(t): return int(round(t * FPS)) + 1
def ss(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def ease_out(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3

# ---------------------------------------------------------------- set
TOILET_DROP = 0.0   # set by setup_set (bowl lowered so the rim = mocap seat height)
BOWL = 'Material2.571'; LID = 'Material2.572'

def down(x, y, z=1.5, ignore=()):
    dg = bpy.context.evaluated_depsgraph_get(); o = Vector((x, y, z))
    while True:
        hit, loc, n, i, ob, m = bpy.context.scene.ray_cast(dg, o, Vector((0, 0, -1)))
        if not hit: return None
        if ob.name in ignore: o = loc - Vector((0, 0, 0.001)); continue
        return loc.z

def setup_set(rim_z=0.43):
    """30 IQ bathroom; lid opened like scene_bath.py; wall-hung bowl lowered so the rim = rim_z."""
    global TOILET_DROP
    root, setm = B.load_set('bath')
    bowl = bpy.data.objects[BOWL]; lid = bpy.data.objects[LID]
    lo, hi = bbox([bowl]); TOILET_DROP = hi.z - rim_z
    for o in (bowl, lid):
        o.matrix_world = Matrix.Translation((0, 0, -TOILET_DROP)) @ o.matrix_world
    piv = Vector((2.722, 3.53, 0.579 - TOILET_DROP))
    lid.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-100), 4, 'Y') @ Matrix.Translation(-piv) @ lid.matrix_world
    bpy.context.view_layer.update()
    floor_z = down(3.7, 3.1)
    return dict(root=root, set=setm, bowl=bowl, lid=lid, floor_z=floor_z, rim_z=rim_z)

def bowl_geom():
    """centre / inner radii of the bowl opening, water level (measured on the lowered bowl)"""
    return dict(c=Vector((2.95, 3.53)), water_z=0.40 - TOILET_DROP)

def make_water():
    g = bowl_geom()
    wm = mat('toilet_water', (0.42, 0.58, 0.66), rough=0.05, spec=0.8)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=16, radius=0.1)
    w = obj_from_bm(bm, 'WATER', wm); w.location = (g['c'].x, g['c'].y, g['water_z']); w.scale = (1.2, 0.95, 1)
    return w

def lights():
    """bright morning bathroom + rim light behind him (he sits with his back to the -X wall)"""
    world((0.85, 0.85, 0.85), 0.15)
    area((3.7, 3.7, 2.6), (0, 0, 0), 1.6, 70, (1.0, 0.95, 0.88))          # ceiling key
    area((4.6, 3.2, 1.6), (0, -65, 0), 1.2, 60, (1.0, 0.93, 0.82))         # warm morning fill from the room side
    area((2.62, 3.2, 1.75), (0, 55, -20), 0.6, 45, (0.9, 0.95, 1.0))       # rim from behind / above him
    area((2.62, 3.9, 1.75), (0, 55, 20), 0.6, 30, (0.9, 0.95, 1.0))

# ---------------------------------------------------------------- man
def load_man():
    arm, meshes, objs = B.load_char('you')
    return arm, meshes, objs

def bone(arm, canon):
    return [b.name for b in arm.pose.bones if mocap.canonical(b.name) == canon][0]

def wpos(arm, canon, tail=False):
    pb = arm.pose.bones[bone(arm, canon)]
    return arm.matrix_world @ (pb.tail if tail else pb.head)

# ---------------------------------------------------------------- snake
class Snake:
    """ffish.asia / floraZia CC0 rat snake rig: body chain head.001 (neck) .. head.098 (tail tip), each bone's Y toward the
    tail, Z toward the belly; separate root 'head' at the neck joint pointing forward (snout), 'jaw' its child.
    pose(frame, curve): curve(s) -> (pos, up, scale) in world space for arc length s from the NECK JOINT (s=0) toward the
    tail (s = length at the tip); s < 0 is in front of the neck (the snout is at s = -self.snout).
    scale < 1 collapses that bone (hidden parts: under the water, inside the mouth)."""
    def __init__(self, scale=2.4):
        objs = B._new_objs(lambda: bpy.ops.import_scene.gltf(filepath=VID + '/snake/src/source/Q10983-3-1_animation_9_0_8.glb'))
        for o in [o for o in objs if o.name.startswith('Icosphere')]:
            objs.remove(o); bpy.data.objects.remove(o)
        self.arm = [o for o in objs if o.type == 'ARMATURE'][0]
        self.mesh = [o for o in objs if o.name.startswith('Result_mod')][0]
        self.mesh.name = 'SNAKE'; self.arm.name = 'SNAKE_RIG'
        if self.arm.animation_data:
            self.arm.animation_data.action = None
            for t in list(self.arm.animation_data.nla_tracks): self.arm.animation_data.nla_tracks.remove(t)
        self.arm.scale = (scale,) * 3; bpy.context.view_layer.update()
        for p in self.mesh.data.polygons: p.use_smooth = True
        self.scale = scale
        bones = self.arm.data.bones
        self.chain = ['head.%03d' % i for i in range(1, 99)]
        self.rest = {b.name: b.matrix_local.copy() for b in bones}
        W = self.arm.matrix_world
        hs = [W @ bones[n].head_local for n in self.chain] + [W @ bones[self.chain[-1]].tail_local]
        L = [0.0]
        for a_, b_ in zip(hs, hs[1:]): L.append(L[-1] + (b_ - a_).length)
        self.s_bone = L[:-1]; self.length = L[-1]
        # snout: furthest mesh point ahead of the neck joint along the head bone
        hb = bones['head']; j = W @ hb.head_local; fwd = ((W @ hb.tail_local) - j).normalized()
        V = [W @ v.co for v in self.mesh.data.vertices]
        self.snout = max((v - j).dot(fwd) for v in V)
        mid = W @ bones['head.050'].head_local
        self.radius = max((v - mid).length for v in V if (v - mid).length < 0.06)
        print('SNAKE length', round(self.length, 3), 'snout', round(self.snout, 3), 'radius', round(self.radius, 4))
        for pb in self.arm.pose.bones: pb.rotation_mode = 'QUATERNION'

    def _frame(self, p, y, up, sc_):
        z = -(up - y * up.dot(y)).normalized(); x = y.cross(z)
        Mw = Matrix((x, y, z)).transposed().to_4x4(); Mw.translation = p
        loc, rot, _ = (self.arm.matrix_world.inverted() @ Mw).decompose()
        return Matrix.LocRotScale(loc, rot, Vector((sc_,) * 3))

    def pose(self, frame, curve, jaw_deg=0.0, head_pitch=0.0, head_roll=0.0, key=True):
        pbs = self.arm.pose.bones; mats = []; last_y = None
        for i, n in enumerate(self.chain):
            s = self.s_bone[i]; p, up, sc_ = curve(s); p2, _, _ = curve(s + 0.012)
            y = p2 - p
            if y.length < 1e-6: y = last_y if last_y is not None else Vector((1, 0, 0))
            y = y.normalized(); last_y = y
            mats.append(self._frame(p, y, up, max(0.001, sc_)))
        for i, n in enumerate(self.chain):
            R = self.rest[n]
            if i == 0: basis = R.inverted() @ mats[0]
            else:
                Rp = self.rest[self.chain[i - 1]]
                basis = (Rp.inverted() @ R).inverted() @ (mats[i - 1].inverted() @ mats[i])
            loc, rot, sca = basis.decompose()
            pb = pbs[n]; pb.location = loc; pb.rotation_quaternion = rot; pb.scale = sca
            if key:
                for k in ('location', 'rotation_quaternion', 'scale'): pb.keyframe_insert(k, frame=frame)
        # head: at the neck joint, facing forward (= minus the body tangent at s=0), optional pitch / roll (goofy tilt)
        p0, up0, sc0 = curve(0.0); p1, _, _ = curve(0.012)
        f = (p0 - p1).normalized()
        upv = up0
        if head_pitch: upv = Matrix.Rotation(math.radians(head_pitch), 3, f.cross(up0).normalized()) @ upv; f = Matrix.Rotation(math.radians(head_pitch), 3, f.cross(up0).normalized()) @ f
        if head_roll: upv = Matrix.Rotation(math.radians(head_roll), 3, f) @ upv
        Mh = self._frame(p0, f, upv, max(0.001, sc0))
        basis = self.rest['head'].inverted() @ Mh
        loc, rot, sca = basis.decompose(); pb = pbs['head']
        pb.location = loc; pb.rotation_quaternion = rot; pb.scale = sca
        j = pbs['jaw']; j.rotation_quaternion = Quaternion((1, 0, 0), math.radians(jaw_deg))
        if key:
            for k in ('location', 'rotation_quaternion', 'scale'): pb.keyframe_insert(k, frame=frame)
            j.keyframe_insert('rotation_quaternion', frame=frame)

    def head_point(self, frame=None):
        if frame is not None: bpy.context.scene.frame_set(frame)
        pb = self.arm.pose.bones['head']; W = self.arm.matrix_world
        j = W @ pb.head; f = ((W @ pb.tail) - j).normalized()
        return j, f, j + f * self.snout

# ---------------------------------------------------------------- built props
def make_phone(name='PHONE'):
    """15 x 7.2 x 0.8 cm smartphone: rounded aluminium body, black glass front with a blank (dark grey) screen,
    camera bump on the back.  Origin at the centre, screen faces +Z, long side along Y."""
    body_m = mat('phone_body', (0.18, 0.19, 0.21), rough=0.3, spec=0.6)
    glass_m = mat('phone_glass', (0.02, 0.02, 0.025), rough=0.08, spec=0.7)
    scr_m = mat('phone_screen', (0.10, 0.12, 0.15), rough=0.15, spec=0.5)
    W, H, D = 0.072, 0.150, 0.008
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(W, H, D), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6], offset=0.009, segments=4, affect='EDGES')
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6], offset=0.0015, segments=2, affect='EDGES')
    body = obj_from_bm(bm, name, body_m)
    def slab(w, h, d, z, m, nm, r):
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0); bmesh.ops.scale(b, vec=(w, h, d), verts=b.verts)
        bmesh.ops.bevel(b, geom=[e for e in b.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6], offset=r, segments=3, affect='EDGES')
        bmesh.ops.translate(b, vec=(0, 0, z), verts=b.verts); o = obj_from_bm(b, nm, m); o.parent = body; return o
    slab(W - 0.002, H - 0.002, 0.0006, D / 2 + 0.0002, glass_m, name + '_glass', 0.008)
    slab(W - 0.008, H - 0.016, 0.0004, D / 2 + 0.0006, scr_m, name + '_screen', 0.004)
    slab(0.022, 0.03, 0.0016, -D / 2 - 0.0007, body_m, name + '_cam', 0.005).location = (-0.018, 0.05, 0)
    for o in [body] + list(body.children):
        for p in o.data.polygons: p.use_smooth = False
    return body

def make_towel(name='TOWEL', waist=0.46, height=0.42, color=(0.92, 0.9, 0.84)):
    """terry bath towel wrapped around the waist: an open tube with a front overlap fold and a soft hem,
    terry noise texture. Origin at the waist centre; height hangs downward."""
    img = noise_image('terry_tex', color, 0.05, 32, 11)
    m = mat('towel_terry', color, rough=0.95, spec=0.05, img=img)
    bm = bmesh.new(); seg = 28; rows = 7
    rx, ry = waist / 2, waist / 2 * 0.72
    rings = []
    for j in range(rows + 1):
        z = -height * j / rows; flare = 1.0 + 0.10 * (j / rows) ** 1.5
        ring = []
        for k in range(seg + 1):
            a = -math.pi * 0.55 + (2 * math.pi + 0.35) * k / seg     # wraps past 360 deg -> overlap at the front
            ov = 0.012 * max(0.0, (a - math.pi * 1.45))               # overlapping flap sits on top
            ring.append(bm.verts.new(((rx * flare + ov) * math.cos(a), (ry * flare + ov) * math.sin(a), z)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.006)
    o = obj_from_bm(bm, name, m)
    for p in o.data.polygons: p.use_smooth = False
    return o

def ps1_props(objs):
    ps1.textures(objs, 32)

# ---------------------------------------------------------------- built clothing (modesty) on the PSX man
TEX = os.path.join(B.A, 'characters/psx/psx_walk_cycle_man/textures/Vitalik_edit_2.png')

def _rest(arm):
    """clear any animation -> rest pose (call before mocap.apply)"""
    if arm.animation_data: arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

def _body_pts(meshes):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world
        out += [M @ v.co for v in me.vertices]; e.to_mesh_clear()
    return np.array([tuple(p) for p in out])

def _body_bvh(meshes):
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); vs, fs = [], []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world; n0 = len(vs)
        vs += [M @ v.co for v in me.vertices]; fs += [[n0 + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs)

def _ray_radius(bvh, cx, cy, z, d, far=0.6):
    """distance from the axis (cx,cy) to the outermost body surface in direction d at height z"""
    o = Vector((cx + d[0] * far, cy + d[1] * far, z)); hit = bvh.ray_cast(o, Vector((-d[0], -d[1], 0)), far)
    if hit[0] is None: return 0.06
    return max(0.06, far - hit[3])

def _weights(meshes, group):
    out = []
    for o in meshes:
        gi = o.vertex_groups.get(group)
        for v in o.data.vertices:
            w = 0.0
            if gi is not None:
                for g in v.groups:
                    if g.group == gi.index: w = g.weight
            out.append(w)
    return np.array(out)

def _cloth_mat(name, uv_tex=True, color=None, noise=None):
    m = bpy.data.materials.get(name)
    if m: return m
    if uv_tex:
        img = bpy.data.images.load(TEX, check_existing=True)
        m = mat(name, (1, 1, 1), rough=1.0, spec=0.0, img=img)
    else:
        m = mat(name, color, rough=0.95, spec=0.05, img=noise)
    return m

def _skin_to(obj, arm, groups_fn):
    """armature-deform a built garment: groups_fn(local_point) -> {bone: weight}"""
    mw = obj.matrix_world.copy()
    obj.parent = arm; obj.matrix_parent_inverse = arm.matrix_world.inverted(); obj.matrix_world = mw
    vg = {}
    for v in obj.data.vertices:
        p = mw @ v.co
        for b, w in groups_fn(p).items():
            if w <= 0: continue
            if b not in vg: vg[b] = obj.vertex_groups.new(name=b)
            vg[b].add([v.index], w, 'REPLACE')
    md = obj.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    return obj

TOWEL_MARGIN = [0.05]     # 0.065 when he kneels (shot 6): the folded thighs need more room

def make_hem(arm, meshes, kind='sweater'):
    """kind='sweater': long knit hem from the sweater down over the lap (front/sides to just above the knee,
    back stops at the hips so it never goes under him on the seat). kind='towel': terry towel round the waist.
    Built in the rest pose, skinned to Stomach + Thigh_L/R (front centre 50/50 -> it bridges the lap)."""
    _rest(arm)
    P = _body_pts(meshes)
    lo = P.min(0); hi = P.max(0); H = hi[2] - lo[2]
    st = arm.matrix_world @ arm.pose.bones['Stomach'].head; cx, cy = st.x, st.y
    P = P[np.abs(P[:, 0] - cx) < 0.30]          # torso + legs only (arms are out to the sides in the rest pose)
    hipsz = (arm.matrix_world @ arm.pose.bones['Stomach'].head).z
    thl = arm.matrix_world @ arm.pose.bones['Thigh_L'].head; thr = arm.matrix_world @ arm.pose.bones['Thigh_R'].head
    kl = arm.matrix_world @ arm.pose.bones['Calf_L'].head
    if kind == 'sweater': z_top, z_bot, z_back, margin = hipsz + 0.02, kl.z + 0.42 * (hipsz - kl.z), hipsz + 0.005, 0.02   # back edge at the hip, never down on the seat; owner: long shirt to mid-thigh, bare thighs below
    else: z_top, z_bot, z_back, margin = hipsz + 0.02, kl.z + 0.18, kl.z + 0.18, TOWEL_MARGIN[0]   # towel: loose and a bit shorter, so bending/kneeling never pushes skin through it
    seg, rows = 32, 10
    bvh = _body_bvh(meshes)
    bm = bmesh.new(); rings = []; uvs = []
    for j in range(rows + 1):
        t = j / rows; z = z_top + (z_bot - z_top) * t
        band = P[np.abs(P[:, 2] - z) < 0.08]
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg; d = np.array([math.sin(a), -math.cos(a)])      # a=0 -> front (-Y)
            zz = z
            back = max(0.0, math.cos(a + math.pi))       # 1 at the back
            if kind == 'sweater': zz = z_top + (min(z_bot + (z_back - z_bot) * back ** 0.7, z_top) - z_top) * t if True else z
            r = _ray_radius(bvh, cx, cy, zz, d) + margin
            ring.append(bm.verts.new((cx + d[0] * r, cy + d[1] * r, zz)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.005)
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops:
            v = l.vert.co; a = math.atan2(v.x - cx, -(v.y - cy)); u = (a / (2 * math.pi)) % 1.0
            t = (z_top - v.z) / max(0.01, (z_top - z_bot))
            if kind == 'sweater':   # brown knit body -> white stripe band at the hem (texture px 1205-1570 x 420-690)
                l[uv].uv = ((1205 + 365 * ((u * 2) % 1.0)) / 2048, 1 - (420 + 270 * t) / 2048)
            else: l[uv].uv = (u * 2, t)
    name = 'HEM' if kind == 'sweater' else 'TOWEL'
    if kind == 'sweater': m = _cloth_mat('hem_knit')
    else: m = _cloth_mat('towel_terry', False, (0.92, 0.9, 0.84), noise_image('terry_tex', (0.92, 0.9, 0.84), 0.05, 32, 11))
    o = obj_from_bm(bm, name, m)
    for p in o.data.polygons: p.use_smooth = False
    zt, zb = z_top, z_bot
    def gw(p):
        t = max(0.0, min(1.0, (zt - p.z) / (zt - zb)))
        w_th = ss((t - 0.15) / 0.6)
        side = (p.x - cx) / 0.09                          # character's left = +X in rest (faces -Y)
        wl = max(0.0, min(1.0, 0.5 + side * 0.5))
        return {'Stomach': 1 - w_th, 'Thigh_L': w_th * wl, 'Thigh_R': w_th * (1 - wl)}
    if kind == 'towel' and False:     # (tried: nearest-skin weights - the bridge between the thighs then tore through them)
        # the towel moves exactly like the skin under it: each towel vertex takes the bone weights of the nearest skin
        # (6 nearest rest-pose skin vertices, inverse-distance), so bending / kneeling never pulls the skin through it
        from mathutils.kdtree import KDTree
        sk = []
        for b in meshes:
            if b.type != 'MESH': continue
            gn = {g.index: g.name for g in b.vertex_groups}
            for v in b.data.vertices: sk.append((b.matrix_world @ v.co, {gn[g.group]: g.weight for g in v.groups if g.group in gn}))
        kd = KDTree(len(sk))
        for i, (p, _) in enumerate(sk): kd.insert(p, i)
        kd.balance()
        def gw(p):
            acc = {}
            for (q, i, d) in kd.find_n(p, 6):
                w0 = 1.0 / max(d, 0.01)
                for g, w in sk[i][1].items(): acc[g] = acc.get(g, 0.0) + w * w0
            tot = sum(acc.values()) or 1.0
            return {g: w / tot for g, w in acc.items() if w / tot > 0.02}
    _skin_to(o, arm, gw)
    keep_outside(o, meshes)
    return o

def keep_outside(o, meshes, offset=0.004):
    """cloth never inside the skin: after the armature, every cloth vertex that ends up inside a body mesh is pushed
    back out to the skin + 4 mm (shrinkwrap 'OUTSIDE'; vertices already outside are left alone)"""
    for b in meshes:
        if b.type != 'MESH': continue
        md = o.modifiers.new('outside_' + b.name, 'SHRINKWRAP'); md.target = b
        md.wrap_method = 'NEAREST_SURFACEPOINT'; md.wrap_mode = 'OUTSIDE'; md.offset = offset

def make_pants_down(arm, meshes):
    """jeans bunched around the ankles: a fat folded denim ring round each lower shin (above the shoe) + the seat of the
    pants sagging in front between them. Denim from his own texture. Skinned to Calf_L / Calf_R."""
    _rest(arm)
    P = _body_pts(meshes)
    m = bpy.data.materials.get('pants_denim') or mat('pants_denim', (1, 1, 1), rough=1.0, spec=0.0, img=bpy.data.images.load(TEX, check_existing=True))
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    rings_info = []
    bvh = _body_bvh(meshes)
    for side in ('L', 'R'):
        c0 = arm.matrix_world @ arm.pose.bones['Foot_' + side].head
        k0 = arm.matrix_world @ arm.pose.bones['Calf_' + side].head
        zc = c0.z + 0.10; u = (zc - c0.z) / (k0.z - c0.z); ax = c0.lerp(k0, u)
        cx, cy = ax.x, ax.y
        r = max(_ray_radius(bvh, cx, cy, zc, (math.cos(a), math.sin(a)), far=0.09) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)) + 0.03   # bunched denim: loose round the shin
        seg, rows = 20, 6; rings = []
        for j in range(rows + 1):
            t = j / rows; z = c0.z + 0.04 + 0.10 * t
            bulge = 0.022 * math.sin(math.pi * t) + 0.008 * math.sin(t * 9)     # folds
            ring = []
            for k in range(seg):
                a = 2 * math.pi * k / seg; rr = r + bulge + 0.004 * math.sin(a * 3 + j)
                ring.append(bm.verts.new((cx + rr * math.cos(a), cy + rr * math.sin(a), z)))
            rings.append(ring)
        for a_, b_ in zip(rings, rings[1:]):
            for k in range(seg):
                f = bm.faces.new((a_[k], a_[(k + 1) % seg], b_[(k + 1) % seg], b_[k]))
        rings_info.append((cx, cy, r, c0.z))
    # sagging seat panel between the shins, in front
    (xl, yl, rl, zl), (xr, yr, rr_, zr) = rings_info
    cols = []
    dist_ = math.hypot(xr - xl, yr - yl); t0 = min(0.45, (max(rl, rr_) + 0.035) / max(dist_, 1e-6))   # start OUTSIDE each ring, not on the shin axis
    for i in range(9):
        t = t0 + (1 - 2 * t0) * i / 8; x = xl + (xr - xl) * t; yy_ = yl + (yr - yl) * t
        y = yy_ - 0.02 * (1 - math.sin(math.pi * t)) - 0.035 * math.sin(math.pi * t)
        col = []
        for j in range(4):
            top = zl + 0.10 - 0.05 * math.sin(math.pi * t)
            bot = zl - 0.025 - 0.01 * math.sin(math.pi * t)          # the seat of the pants rests on the floor between the feet
            z = top + (bot - top) * (j / 3) ** 0.8
            col.append(bm.verts.new((x, y - 0.012 * j * math.sin(math.pi * t) - 0.004 * j, z)))
        cols.append(col)
    for a_, b_ in zip(cols, cols[1:]):
        for j in range(3): bm.faces.new((a_[j], b_[j], b_[j + 1], a_[j + 1]))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.006)
    for f in bm.faces:
        for l in f.loops:
            v = l.vert.co; l[uv].uv = ((60 + (v.x * 900) % 420) / 2048, 1 - (1050 + (v.z * 1400) % 330) / 2048)
    o = obj_from_bm(bm, 'PANTS_DOWN', m)
    for p in o.data.polygons: p.use_smooth = False
    def gw(p):
        wl = max(0.0, min(1.0, (p.x - xr) / max(1e-3, xl - xr)))
        return {'Calf_L': wl, 'Calf_R': 1 - wl}
    _skin_to(o, arm, gw)
    return o

def bare_legs(arm, meshes):
    """owner 2026-12-04: jeans are down -> the legs are bare from the shoes up to where the long shirt starts.
    Faces mostly weighted to Thigh_L/R + Calf_L/R (not the feet, not the hip/crotch faces, which stay under the
    shirt) get a skin material sampled from his own forearm skin."""
    img = bpy.data.images.load(TEX, check_existing=True)
    px = np.array(img.pixels[:], np.float32).reshape(img.size[1], img.size[0], img.channels)
    skin = px[2048 - 860:2048 - 820, 160:240, :3].reshape(-1, 3).mean(0)      # forearm skin patch
    sm = mat('leg_skin', tuple(skin), rough=0.8, spec=0.1, img=noise_image('leg_tex', tuple(skin), 0.02, 16, 5))
    for o in meshes:
        w = {g: _weights([o], g) for g in ('Calf_L', 'Calf_R', 'Thigh_L', 'Thigh_R', 'Foot_L', 'Foot_R', 'Stomach')}
        legs = w['Calf_L'] + w['Calf_R'] + w['Thigh_L'] + w['Thigh_R']; feet = w['Foot_L'] + w['Foot_R']
        o.data.materials.append(sm); si = len(o.data.materials) - 1
        st0 = (arm.matrix_world @ arm.pose.bones['Stomach'].head).z; rest0 = _body_pts([o])
        for p in o.data.polygons:
            vs = list(p.vertices); z = rest0[vs, 2].mean()
            if np.mean(feet[vs]) < 0.2 and ((np.mean(legs[vs]) > 0.45 and np.mean(w['Stomach'][vs]) < 0.55) or
                                             (np.mean(legs[vs]) > 0.2 and z < st0 - 0.13)): p.material_index = si
        # the crotch/hip faces below the sweater (still jeans in the texture) = the long shirt's fabric hanging between the legs
        st = (arm.matrix_world @ arm.pose.bones['Stomach'].head).z
        km = mat('shirt_under', (0.21, 0.10, 0.07), rough=1.0, spec=0.0, img=noise_image('knit_tex', (0.21, 0.10, 0.07), 0.03, 16, 9))
        o.data.materials.append(km); ki = len(o.data.materials) - 1
        rest = _body_pts([o])
        for p in o.data.polygons:
            vs = list(p.vertices)
            kz = (arm.matrix_world @ arm.pose.bones['Calf_L'].head).z
            if p.material_index == 0 and np.mean(feet[vs]) < 0.2 and kz + 0.05 < rest[vs, 2].mean() < st + 0.02:
                p.material_index = ki
    return sm


# ---------------------------------------------------------------- masked mocap layering (UPDATES 2026-11-29: clip drives only the bones that need it)
ARM_BONES = {'L': ['Arm_L', 'Forearm_L', 'Wrist_L', 'Lower_Fingers_L', 'Upper_Fingers_L'],
             'R': ['Arm_R', 'Forearm_R', 'Wrist_R', 'Lower_Fingers_R', 'Upper_Fingers_R']}

def layer_clip(dst, seq_fn, bones, frames, weight_fn, src_at=(30.0, 30.0)):
    """apply seq_fn() to a hidden copy of the man (far away), then copy the LOCAL rotations of `bones`
    onto dst for every frame in frames, blended by weight_fn(f) (0..1, eased). Returns the copy (removed)."""
    tmp, tm, tobj = load_man()
    mocap.apply(tmp, seq_fn(), start_frame=frames[0], at=src_at, heading=0)
    sc = bpy.context.scene; src = {}
    for f in frames:
        sc.frame_set(f); src[f] = {b: tmp.pose.bones[b].rotation_quaternion.copy() for b in bones}
    for f in frames:
        sc.frame_set(f); w = weight_fn(f)
        for b in bones:
            pb = dst.pose.bones[b]; q0 = pb.rotation_quaternion.copy()
            pb.rotation_quaternion = q0.slerp(src[f][b], w) if w < 1 else src[f][b]
            pb.keyframe_insert('rotation_quaternion', frame=f)
    for o in tobj: bpy.data.objects.remove(o, do_unlink=True)

# ---------------------------------------------------------------- snake curves
def _bezier(P, n=200):
    pts = []
    for i in range(n + 1):
        t = i / n; a = (1 - t)
        pts.append(P[0] * a ** 3 + P[1] * 3 * a * a * t + P[2] * 3 * a * t * t + P[3] * t ** 3)
    L = [0.0]
    for a_, b_ in zip(pts, pts[1:]): L.append(L[-1] + (b_ - a_).length)
    return pts, L

def _sample(pts, L, s):
    if s <= 0: d = (pts[1] - pts[0]).normalized(); return pts[0] + d * s
    if s >= L[-1]: d = (pts[-1] - pts[-2]).normalized(); return pts[-1] + d * (s - L[-1])
    i = int(np.searchsorted(L, s)) - 1; i = max(0, min(i, len(pts) - 2))
    u = (s - L[i]) / max(1e-9, L[i + 1] - L[i]); return pts[i].lerp(pts[i + 1], u)

def rise_curve(base, top, look, k_back=0.07, sink=0.05, hide_below=None):
    """snake rising out of the water: neck joint at `top`, head looking along `look` (horizontal-ish),
    body curving back and down into the water at `base`; below the water the body goes straight down `sink` m
    and the rest is collapsed (hidden under the water, inside the bowl)."""
    look = Vector(look).normalized(); up = Vector((0, 0, 1))
    P = [Vector(top), Vector(top) - look * k_back, Vector(base) + up * max(0.04, (Vector(top).z - Vector(base).z) * 0.5), Vector(base)]
    pts, L = _bezier(P)
    hz = Vector(base).z if hide_below is None else hide_below
    side = look.cross(up).normalized()
    def c(s):
        if s <= L[-1]: p = _sample(pts, L, s)
        else: p = Vector(base) - up * min(sink, s - L[-1])
        sc_ = 1.0 if p.z > hz - 0.035 else 0.001
        if s > L[-1] + sink: p = Vector(base) - up * sink
        # dorsal up: world-up blended with 'away from the look direction' (cobra-like stance), made perpendicular to the path
        t_ = (_sample(pts, L, min(s, L[-1]) + 0.01) - _sample(pts, L, min(s, L[-1]))) if s < L[-1] - 0.01 else -up
        t_ = t_.normalized() if t_.length > 1e-6 else -up
        r = up * 0.6 - look * 0.8
        u_ = (r - t_ * r.dot(t_)).normalized()
        return p, u_, sc_
    return c, L[-1]

def ring_curve(center, R, start_ang, snout, inside=0.02, lvis=None, up=Vector((0, 0, 1))):
    """closed ring lying flat: the mouth (snout tip) at start_ang, the body going round counter-clockwise and the tail
    ending `inside` m inside the mouth; parts beyond lvis are collapsed inside the head."""
    C = Vector(center)
    def c(s):
        se = s if lvis is None else min(s, lvis)
        th = start_ang + (se + snout - inside * 0 ) / R if R > 1e-4 else start_ang
        p = C + Vector((math.cos(th), math.sin(th), 0)) * R
        sc_ = 1.0 if (lvis is None or s <= lvis) else 0.001
        return p, up, sc_
    return c

def cloth_sim(o, meshes, f0, f1, pin_frac=0.3):
    """real cloth for the towel / long shirt (folds when he bends, kneels or sits): the top rows stay pinned to the
    waist (follow the armature), the rest is simulated with collision against his skin (5 mm), then baked so every
    frame (render and scan) gets the same result. The keep-outside shrinkwrap stays as the last step."""
    sc = bpy.context.scene
    zs = [v.co.z for v in o.data.vertices]; ztop, zbot = max(zs), min(zs)
    pg = o.vertex_groups.new(name='pin')
    for v in o.data.vertices:
        t = (ztop - v.co.z) / max(1e-6, ztop - zbot)
        w = 1.0 if t <= pin_frac else max(0.0, 1.0 - (t - pin_frac) / 0.2)
        if w > 0: pg.add([v.index], w, 'REPLACE')
    for md in [m for m in o.modifiers if m.type == 'SHRINKWRAP']: o.modifiers.remove(md)
    cm = o.modifiers.new('cloth', 'CLOTH'); s = cm.settings
    s.quality = 6; s.mass = 0.25; s.tension_stiffness = 25; s.compression_stiffness = 25; s.shear_stiffness = 12
    s.bending_stiffness = 0.8; s.vertex_group_mass = 'pin'; s.pin_stiffness = 1.0; s.air_damping = 2.0
    c = cm.collision_settings; c.use_collision = True; c.distance_min = 0.006; c.use_self_collision = False; c.collision_quality = 4
    cm.point_cache.frame_start = f0 - 12; cm.point_cache.frame_end = f1
    for b in meshes:
        if b.type == 'MESH' and not any(m.type == 'COLLISION' for m in b.modifiers):
            b.modifiers.new('collision', 'COLLISION'); b.collision.thickness_outer = 0.004; b.collision.cloth_friction = 5.0
    keep_outside(o, meshes)
    f_ = sc.frame_current
    for f in range(f0 - 12, f1 + 1): sc.frame_set(f)       # step through in order: the cache fills frame by frame
    sc.frame_set(f_)
    return cm
