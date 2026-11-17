"""Shared helpers: materials, primitives, asset import and a small pose/IK engine.

The pose engine works on all three downloaded rigs (Wolf3D boy, Wolf3D 'Dave',
CC-style 'Man Player' from USD). Poses are built in *character space*
(the actor's root empty: character faces -Y, +X is its left, Z up, metres,
floor at z=0) by rotating bones about their current joint positions, and are
written out as regular bone keyframes.
"""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
A = os.path.join(REPO, '.assets')
BOY = A + '/3d-character-young-boy/source/saeedd.glb'
DORM = A + '/dorm-room/source/sketchfab_color.fbx'
DORM_TEX = A + '/dorm-room/textures/scene_end_DefaultMaterial_'
DAVE = A + '/soldier/soldier_short/dave/source/e6ac2dc2-58a1-4f85-96ee-4a76c6e9dc0d.fbx'
DAVE_TEX = A + '/soldier/soldier_short/dave/textures/Wolf3D_Avatar_DIFFUSE.jpeg'
MAN = A + '/soldier/soldier_short/Man_Player.usdz'
BUILDING = A + '/reeser_bundle/reeser_short/Old_Apartment_Building.usdz'
SKY_NIGHT = A + '/soldier/soldier_short/qwantani_night_puresky_4k.hdr'
SKY_DAWN = A + '/soldier/soldier_short/evening_road_01_puresky_4k.hdr'
FPS = 24

V = Vector
def v(x, y, z): return Vector((x, y, z))

# ---------------------------------------------------------------- scene basics
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = FPS
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'; s.cycles.samples = 8; s.cycles.use_denoising = True
    s.cycles.use_adaptive_sampling = True
    s.cycles.max_bounces = 4; s.cycles.diffuse_bounces = 2; s.cycles.glossy_bounces = 1
    s.cycles.transparent_max_bounces = 6; s.cycles.transmission_bounces = 2
    s.render.use_persistent_data = True
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    return s

def coll():
    return bpy.context.scene.collection

def link(o):
    coll().objects.link(o)
    return o

def empty(name, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.location = loc
    return link(o)

# ---------------------------------------------------------------- materials
_mcache = {}
def mat(name, col=(0.8, 0.8, 0.8), rough=0.6, metal=0.0, emit=None, estr=0.0, alpha=1.0, spec=0.5):
    key = name
    try: _ok = key in _mcache and _mcache[key].name in bpy.data.materials
    except ReferenceError: _ok = False
    if _ok:
        return _mcache[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    try: b.inputs['Specular IOR Level'].default_value = spec
    except Exception: pass
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = estr
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    _mcache[key] = m
    return m

def emission_mat(name, col, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    return m

def tex_mat(name, path, rough=0.6, scale=(1, 1), tint=None, nonrepeat=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    mp.inputs['Scale'].default_value = (scale[0], scale[1], 1)
    nt.links.new(tc.outputs['UV'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
    out = t.outputs[0]
    if tint:
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs[0].default_value = 1.0; mx.inputs[7].default_value = (*tint, 1)
        nt.links.new(out, mx.inputs[6]); out = mx.outputs[2]
    nt.links.new(out, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    return m

def wood_mat(name, col=(0.25, 0.12, 0.05), scale=6.0, rough=0.45, planks=False):
    """Procedural wood: subtle stretched-noise grain; optional floor planks (brick texture)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 18.0, 1.0)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6
    nz.inputs['Distortion'].default_value = 0.6
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.3; ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[0].color = (col[0] * 0.7, col[1] * 0.68, col[2] * 0.66, 1)
    ramp.color_ramp.elements[1].color = (col[0] * 1.08, col[1] * 1.06, col[2] * 1.05, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], nz.inputs[0])
    nt.links.new(nz.outputs['Fac'], ramp.inputs[0])
    out = ramp.outputs[0]
    if planks:
        br = nt.nodes.new('ShaderNodeTexBrick')
        br.inputs['Scale'].default_value = 1.0
        br.inputs['Mortar Size'].default_value = 0.004
        br.inputs['Brick Width'].default_value = 1.2; br.inputs['Row Height'].default_value = 0.16
        br.offset = 0.37; br.squash_frequency = 1
        br.inputs['Mortar'].default_value = (0.05, 0.03, 0.015, 1)
        br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0.8, 0.78, 0.76, 1)
        mp2 = nt.nodes.new('ShaderNodeMapping'); mp2.inputs['Rotation'].default_value = (0, 0, math.pi / 2)
        nt.links.new(tc.outputs['Object'], mp2.inputs[0]); nt.links.new(mp2.outputs[0], br.inputs[0])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
        nt.links.new(out, mx.inputs[6]); nt.links.new(br.outputs['Color'], mx.inputs[7]); out = mx.outputs[2]
    nt.links.new(out, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    return m

# ---------------------------------------------------------------- primitives
def mesh_obj(name, bm, m=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    if m: me.materials.append(m)
    return link(o)

def box(name, size, loc, m=None, rot=(0, 0, 0), bevel=0.0):
    """Axis box; `loc` is the centre of the box."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for vv in bm.verts:
        vv.co = Vector((vv.co.x * size[0], vv.co.y * size[1], vv.co.z * size[2]))
    o = mesh_obj(name, bm, m)
    o.location = loc; o.rotation_euler = rot
    if bevel > 0:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 2
    return o

def box_mm(name, mn, mx, m=None, bevel=0.0):
    """Box from min / max corners."""
    mn = Vector(mn); mx = Vector(mx)
    return box(name, mx - mn, (mn + mx) / 2, m, bevel=bevel)

def cyl(name, r, h, loc, m=None, seg=24, rot=(0, 0, 0), r2=None):
    """Cylinder whose BASE sits at loc (local z from 0 to h)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h / 2))
    o = mesh_obj(name, bm, m, smooth=True)
    o.location = loc; o.rotation_euler = rot
    return o

def sphere(name, r, loc, m=None, seg=24, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    o = mesh_obj(name, bm, m, smooth=True)
    o.location = loc; o.scale = scale
    return o

def plane(name, w, h, loc, m=None, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    for vv in bm.verts: vv.co.x *= w; vv.co.y *= h
    o = mesh_obj(name, bm, m)
    o.location = loc; o.rotation_euler = rot
    return o

def text_obj(name, body, size, loc, m, rot=(math.pi / 2, 0, 0), font=None, align='CENTER', extrude=0.0):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size
    cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = extrude
    if font: cu.font = bpy.data.fonts.load(font, check_existing=True)
    o = bpy.data.objects.new(name, cu); o.data.materials.append(m)
    o.location = loc; o.rotation_euler = rot
    return link(o)

def parent_keep(child, parent):
    bpy.context.view_layer.update()
    mw = child.matrix_world.copy()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    child.matrix_world = mw

def bone_parent(o, arm, bone):
    """Parent object `o` to a bone, keeping its current world transform (current pose)."""
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = mw

def key_loc(o, f, loc):
    o.location = loc; o.keyframe_insert('location', frame=f)

def key_rot(o, f, rot):
    o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)

def linear_keys(o):
    ad = o.animation_data
    if ad and ad.action:
        for fc in all_fcurves(ad.action):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'

def all_fcurves(action):
    try:
        return list(action.fcurves)
    except Exception:
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags: out += list(cb.fcurves)
        return out

# ---------------------------------------------------------------- import
def _import(path):
    before = set(bpy.data.objects)
    if path.endswith('.glb'): bpy.ops.import_scene.gltf(filepath=path)
    elif path.endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=path)
    else: bpy.ops.wm.usd_import(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o)
    return [o for o in bpy.data.objects if o not in before]

W3D_FING = ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']
def w3d_map():
    m = dict(hips='Hips', spine='Spine', spine1='Spine1', chest='Spine2', neck='Neck', head='Head', head_end='HeadTop_End')
    for s, S in (('L', 'Left'), ('R', 'Right')):
        m.update({s + 'clav': S + 'Shoulder', s + 'arm': S + 'Arm', s + 'fore': S + 'ForeArm', s + 'hand': S + 'Hand',
                  s + 'thigh': S + 'UpLeg', s + 'shin': S + 'Leg', s + 'foot': S + 'Foot', s + 'toe': S + 'ToeBase'})
        for f in W3D_FING:
            for i in (1, 2, 3, 4):
                m[s + f.lower() + str(i)] = S + 'Hand' + f + str(i)
    return m

def man_map():
    m = dict(hips='n32', spine='n95', spine1='n97', chest='n99', neck='n101', head='n105', head_end=None)
    L = dict(clav='n117', arm='n119', fore='n121', hand='n129', thigh='n35', shin='n37', foot='n39', toe='n41',
             thumb=('n155', 'n157', 'n159'), index=('n137', 'n139', 'n141'), middle=('n131', 'n133', 'n135'),
             ring=('n143', 'n145', 'n147'), pinky=('n149', 'n151', 'n153'))
    R = dict(clav='n165', arm='n167', fore='n173', hand='n181', thigh='n65', shin='n71', foot='n73', toe='n75',
             thumb=('n195', 'n197', 'n199'), index=('n201', 'n203', 'n205'), middle=('n183', 'n185', 'n187'),
             ring=('n189', 'n191', 'n193'), pinky=('n207', 'n209', 'n211'))
    for s, d in (('L', L), ('R', R)):
        for k, val in d.items():
            if isinstance(val, tuple):
                for i, b in enumerate(val): m[s + k + str(i + 1)] = b
            else:
                m[s + k] = val
    return m


class Actor:
    """An imported rigged character under a root empty, with an FK/IK pose engine."""

    def __init__(self, name, path, kind, height, drop=()):
        self.name, self.kind = name, kind
        objs = _import(path)
        for o in list(objs):
            if any(d in o.name for d in drop):
                bpy.data.objects.remove(o); objs.remove(o)
        self.objs = objs
        self.arm = [o for o in objs if o.type == 'ARMATURE'][0]
        self.meshes = [o for o in objs if o.type == 'MESH']
        for o in objs: o.name = f'{name}_{o.name}'
        bpy.context.view_layer.update()
        # normalise: feet on z=0, centred, requested height
        dg = bpy.context.evaluated_depsgraph_get(); pts = []
        for o in self.meshes:
            oe = o.evaluated_get(dg); me = oe.to_mesh()
            pts += [o.matrix_world @ vv.co for vv in me.vertices]; oe.to_mesh_clear()
        mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
        s = height / (mx.z - mn.z)
        self.root = empty(name + '_ROOT')
        fix = Matrix.Scale(s, 4) @ Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)))
        for o in objs:
            if o.parent is None:
                o.matrix_world = fix @ o.matrix_world
                o.parent = self.root
        bpy.context.view_layer.update()
        self.map = w3d_map() if kind == 'w3d' else man_map()
        arm = self.arm
        arm.data.pose_position = 'POSE'
        for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
        self.C = self.root.matrix_world.inverted() @ arm.matrix_world  # armature -> character space
        self.Ci = self.C.inverted()
        self.rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}
        self.base = {pb.name: pb.matrix.copy() for pb in arm.pose.bones}  # pose at import (USD rig keeps its bind pose here)
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in arm.data.bones}
        self.children = {b.name: [c.name for c in b.children] for b in arm.data.bones}
        self.order = [b.name for b in arm.data.bones]  # parents before children
        depth = {}
        for n in self.order:
            p = self.parent[n]; depth[n] = 0 if p is None else depth[p] + 1
        self.order.sort(key=lambda n: depth[n])
        self.frames = {}
        self.animated = set()
        self.reset()
        if self.map['head_end'] is None: self.P('head_end')   # cache the rest head axis
        # rest metrics (character space)
        self.ankle_h = {s: self.P(s + 'foot').z for s in 'LR'}
        self.foot_vec = {s: self.P(s + 'toe') - self.P(s + 'foot') for s in 'LR'}
        self.hip_h = self.P('hips').z
        self.leg_len = {s: (self.P(s + 'shin') - self.P(s + 'thigh')).length + (self.P(s + 'foot') - self.P(s + 'shin')).length for s in 'LR'}
        self.palm_rest = {}
        for s, sg in (('L', 1), ('R', -1)):
            f = (self.P(s + 'middle1') - self.P(s + 'hand')).normalized()
            lat = (self.P(s + 'index1') - self.P(s + 'pinky1')).normalized()
            self.palm_rest[s] = (sg * f.cross(lat)).normalized()
        self.head_top = self._head_top()

    # ---- basic queries
    def B(self, logical):
        return self.map[logical]

    def reset(self):
        self.M = {n: Matrix.Identity(4) for n in self.order}
        self.palm = None

    def _subtree(self, n):
        out = [n]; st = [n]
        while st:
            x = st.pop()
            for c in self.children[x]: out.append(c); st.append(c)
        return out

    def P(self, logical):
        """Current joint (bone head) position in character space."""
        if logical == 'head_end' and self.map['head_end'] is None:
            if not hasattr(self, '_he_rest'):   # rest-pose head axis (rig has no head-top bone)
                self._he_rest = (self.P('head') - self.P('neck')).normalized() * 0.2
            return self.P('head') + self.bone_rot('head') @ self._he_rest
        if logical.endswith('4') and logical not in self.map or (logical in self.map and self.map[logical] is None):
            pass
        if logical not in self.map:  # finger tip for rigs without tip bones
            base = logical[:-1]
            p3, p2 = self.P(base + '3'), self.P(base + '2')
            return p3 + (p3 - p2) * 0.85
        n = self.map[logical]
        return self.C @ (self.M[n] @ self.base[n].translation)

    def _head_top(self):
        hm = [o for o in self.meshes]
        best = 0
        return best

    # ---- operations
    def rot(self, logical, q, pivot=None):
        """Rotate bone (and its subtree) by quaternion q (char space) about its joint."""
        n = self.map[logical]
        p = self.P(logical) if pivot is None else pivot
        R = self.Ci @ Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Translation(-p) @ self.C
        for x in self._subtree(n):
            self.M[x] = R @ self.M[x]
        self.animated.add(n)

    def move(self, logical, delta):
        n = self.map[logical]
        R = self.Ci @ Matrix.Translation(delta) @ self.C
        for x in self._subtree(n):
            self.M[x] = R @ self.M[x]
        self.animated.add(n)

    def aim(self, logical, child, d):
        """Rotate `logical` so the direction to joint `child` (or a position) points along d."""
        h = self.P(logical)
        c = self.P(child) if isinstance(child, str) else child
        cur = (c - h)
        if cur.length < 1e-6 or Vector(d).length < 1e-6: return
        q = cur.normalized().rotation_difference(Vector(d).normalized())
        self.rot(logical, q)

    def twist(self, logical, child, ang):
        h = self.P(logical); c = self.P(child)
        self.rot(logical, Quaternion((c - h).normalized(), ang))

    def place(self, pos, yaw=0.0, pitch=0.0, roll=0.0):
        """Put the hips joint at `pos` with body heading yaw (0 = facing -Y)."""
        q = Euler((pitch, roll, yaw), 'ZXY').to_quaternion() if False else (
            Quaternion((0, 0, 1), yaw) @ Quaternion((1, 0, 0), pitch) @ Quaternion((0, 1, 0), roll))
        self.rot('hips', q)
        self.move('hips', Vector(pos) - self.P('hips'))

    def ik2(self, a, b, c, target, pole):
        """Two-bone IK: joints a (hip/shoulder) -> b (knee/elbow) -> c (ankle/wrist)."""
        A = self.P(a); la = (self.P(b) - A).length; lb = (self.P(c) - self.P(b)).length
        T = Vector(target); d = T - A; dist = min(d.length, (la + lb) * 0.9995); u = d.normalized()
        cosA = max(-1, min(1, (la * la + dist * dist - lb * lb) / (2 * la * dist)))
        pole = Vector(pole); w = (pole - u * pole.dot(u))
        if w.length < 1e-6: w = Vector((0, -1, 0)) - u * (-u.y)
        w.normalize()
        K = A + la * (u * cosA + w * math.sqrt(max(0, 1 - cosA * cosA)))
        self.aim(a, b, K - A)
        self.aim(b, c, (A + u * dist) - K)

    def leg(self, s, ankle, fwd, knee_dir=None):
        """Place a foot: ankle target position, foot pointing along fwd (horizontal), sole flat."""
        fwd = Vector(fwd); fwd.z = 0; fwd.normalize()
        self.ik2(s + 'thigh', s + 'shin', s + 'foot', ankle, knee_dir if knee_dir is not None else fwd)
        fr = self.foot_vec[s]
        yaw = math.atan2(fwd.y, fwd.x) - math.atan2(-1, 0)
        q = Quaternion((0, 0, 1), yaw)
        self.aim(s + 'foot', s + 'toe', q @ fr)

    def foot_dir(self, s, d):
        self.aim(s + 'foot', s + 'toe', d)

    def arm_ik(self, s, wrist, pole):
        self.ik2(s + 'arm', s + 'fore', s + 'hand', wrist, pole)

    def hand(self, s, fdir, palm):
        """Orient hand: fingers along fdir, palm facing `palm`."""
        self.aim(s + 'hand', s + 'middle1', fdir)
        f = (self.P(s + 'middle1') - self.P(s + 'hand')).normalized()
        cur = self.cur_palm(s)
        want = Vector(palm) - f * Vector(palm).dot(f)
        if want.length < 1e-6: return
        want.normalize()
        ang = cur.angle(want)
        sgn = 1 if cur.cross(want).dot(f) > 0 else -1
        self.rot(s + 'hand', Quaternion(f, sgn * ang))

    def cur_palm(self, s):
        sg = 1 if s == 'L' else -1
        f = (self.P(s + 'middle1') - self.P(s + 'hand')).normalized()
        lat = (self.P(s + 'index1') - self.P(s + 'pinky1')).normalized()
        return (sg * f.cross(lat)).normalized()

    def curl(self, s, amt, thumb=None, spread=0.0):
        """Curl fingers toward the palm. amt in radians per joint (or list per finger)."""
        n = self.cur_palm(s)
        for fi, f in enumerate(['index', 'middle', 'ring', 'pinky']):
            a = amt[fi] if isinstance(amt, (list, tuple)) else amt
            for j in (1, 2, 3):
                lg = f'{s}{f}{j}'
                nxt = f'{s}{f}{j + 1}'
                d = (self.P(nxt) - self.P(lg)).normalized()
                ax = d.cross(n).normalized()
                k = (0.8, 1.1, 0.8)[j - 1]
                self.rot(lg, Quaternion(ax, a * k))
        t = amt if thumb is None else thumb
        if isinstance(t, (list, tuple)): t = t[0]
        # thumb: swing toward palm then curl
        h = self.P(s + 'hand'); fwd = (self.P(s + 'middle1') - h).normalized()
        d1 = (self.P(s + 'thumb2') - self.P(s + 'thumb1')).normalized()
        ax = d1.cross(n).normalized()
        self.rot(s + 'thumb1', Quaternion(ax, t * 0.5))
        for j in (2, 3):
            d = (self.P(f'{s}thumb{j + 1}') - self.P(f'{s}thumb{j}')).normalized()
            ax = d.cross(n).normalized()
            self.rot(f'{s}thumb{j}', Quaternion(ax, t * 0.6))

    def bend(self, logical, ang, axis=Vector((1, 0, 0))):
        self.rot(logical, Quaternion(Vector(axis), ang))

    def look(self, d, w_neck=0.4):
        """Aim head along direction d (char space), shared between neck and head."""
        h = self.P('head'); top = self.P('head_end')
        cur = (top - h).normalized()
        # face forward vector: rotate so that the head's 'up' tilts toward d's elevation and yaw
        d = Vector(d).normalized()
        fwd_cur = self.face_dir()
        q = fwd_cur.rotation_difference(d)
        qn = Quaternion().slerp(q, w_neck)
        self.rot('neck', qn)
        fwd_cur = self.face_dir()
        self.rot('head', fwd_cur.rotation_difference(d))

    def bone_rot(self, logical):
        """Accumulated rotation of a bone (character space)."""
        n = self.map[logical]
        return (self.C @ self.M[n] @ self.Ci).to_3x3().normalized()

    def face_dir(self):
        """Forward direction of the face: the head's rest forward (-Y) carried by its rotation."""
        return (self.bone_rot('head') @ Vector((0, -1, 0))).normalized()

    def sync(self, frame):
        """Load the stored pose nearest to (at or before) `frame` into the working state."""
        if not self.frames: return
        ks = sorted(self.frames)
        k = max([x for x in ks if x <= frame] or [ks[0]])
        self.M = {n: m.copy() for n, m in self.frames[k].items()}

    def commit(self, frame):
        """Store the current pose for `frame` (written by finalize)."""
        self.frames[frame] = {n: self.M[n].copy() for n in self.order}

    def finalize(self, step_interp='BEZIER'):
        arm = self.arm
        names = [n for n in self.order if n in self.animated]
        prev = {}
        for f in sorted(self.frames):
            M = self.frames[f]
            for n in names:
                pb = arm.pose.bones[n]
                rb = self.rest[n]; p = self.parent[n]
                pose = M[n] @ self.base[n]
                if p is None:
                    basis = rb.inverted() @ pose
                else:
                    rp = self.rest[p]
                    basis = (rp.inverted() @ rb).inverted() @ (M[p] @ self.base[p]).inverted() @ pose
                loc, q, sc = basis.decompose()
                pb.scale = sc
                if abs(sc.x - 1) > 1e-4 or abs(sc.y - 1) > 1e-4 or abs(sc.z - 1) > 1e-4:
                    pb.keyframe_insert('scale', frame=f)
                if n in prev and prev[n].dot(q) < 0: q = -q
                prev[n] = q
                pb.rotation_quaternion = q
                pb.location = loc
                pb.keyframe_insert('rotation_quaternion', frame=f)
                pb.keyframe_insert('location', frame=f)
        if step_interp != 'BEZIER' and arm.animation_data and arm.animation_data.action:
            for fc in all_fcurves(arm.animation_data.action):
                for k in fc.keyframe_points: k.interpolation = step_interp

    # ---- appearance helpers
    def shape(self, frame, **vals):
        for o in self.meshes:
            sk = o.data.shape_keys
            if not sk: continue
            for k, val in vals.items():
                if k in sk.key_blocks:
                    kb = sk.key_blocks[k]; kb.value = val
                    if frame is not None: kb.keyframe_insert('value', frame=frame)

    def mesh_named(self, part):
        for o in self.meshes:
            if part in o.name: return o
        return None


def head_surface_point(actor, offset_xy=(0.0, 0.0), up=Vector((0, 0, 1))):
    """Ray-cast down onto the evaluated head/hair meshes (world space); returns (point, normal)."""
    actor.sync(bpy.context.scene.frame_current)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    top = actor.root.matrix_world @ actor.P('head_end')
    origin = top + Vector((offset_xy[0], offset_xy[1], 0.0)) + up * 0.4
    best = None
    for o in actor.meshes:
        oe = o.evaluated_get(dg)
        mi = o.matrix_world.inverted()
        ok, loc, nor, idx = oe.ray_cast(mi @ origin, (mi.to_3x3() @ -up).normalized())
        if ok:
            w = o.matrix_world @ loc
            if best is None or w.z > best[0].z:
                best = (w, (o.matrix_world.to_3x3() @ nor).normalized())
    return best


# ---------------------------------------------------------------- recolours
def recolor_flat(m, col, keep_shading=0.55, rough=None):
    """Replace a material's base colour by `col`, keeping a little of the texture's shading."""
    nt = m.node_tree
    b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
    rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = (*col, 1)
    if src is not None and keep_shading > 0:
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, bw.inputs[0])
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 0.35
        mr.inputs['To Min'].default_value = 1 - keep_shading; mr.inputs['To Max'].default_value = 1.0
        nt.links.new(bw.outputs[0], mr.inputs[0])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
        nt.links.new(rgb.outputs[0], mx.inputs[6]); nt.links.new(mr.outputs[0], mx.inputs[7])
        nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    else:
        nt.links.new(rgb.outputs[0], b.inputs['Base Color'])
    if rough is not None:
        for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
        b.inputs['Roughness'].default_value = rough
    try:
        for l in list(b.inputs['Metallic'].links): nt.links.remove(l)
        b.inputs['Metallic'].default_value = 0
    except Exception: pass


_dave_tex_cache = {}
def dave_texture(role):
    """Recoloured copy of Dave's texture atlas. role: 'counselor' | 'police' | 'shul' | 'black'."""
    if role in _dave_tex_cache: return _dave_tex_cache[role]
    import numpy as np
    from PIL import Image
    from scipy import ndimage
    out = os.path.join(REPO, 'build', f'dave_{role}.png')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if not os.path.exists(out):
        im = np.asarray(Image.open(DAVE_TEX).convert('RGB')).astype(np.float32) / 255
        mx = im.max(2); mn = im.min(2); sat = (mx - mn) / np.maximum(mx, 1e-3)
        H = im.shape[0]
        shirt = (sat < 0.12) & (mx > 0.45)
        lab, n = ndimage.label(shirt)
        sizes = ndimage.sum(shirt, lab, range(1, n + 1))
        big = np.isin(lab, 1 + np.where(sizes > (H * H) * 0.004)[0])
        big = ndimage.binary_closing(big, iterations=3)
        tie = (im[..., 0] > 0.35) & (im[..., 1] < 0.25) & (im[..., 2] < 0.25) & (sat > 0.5)
        pants = (mx < 0.2) & (sat < 0.35)
        shade = np.clip(mx / 0.85, 0.55, 1.1)[..., None]
        res = im.copy()
        if role == 'counselor':
            res[big] = (np.array([0.075, 0.075, 0.085]) * shade[big] * 1.2)
            res[tie] = np.array([0.05, 0.05, 0.07])
        elif role == 'police':
            res[big] = (np.array([0.06, 0.09, 0.2]) * shade[big] * 1.2)
            res[tie] = np.array([0.03, 0.03, 0.05])
            res[pants] = res[pants] * np.array([0.7, 0.8, 1.3])
        elif role == 'shul':
            res[tie] = np.array([0.06, 0.06, 0.08])
        elif role == 'black':
            res[:] = 0.0
        Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8)).save(out)
    _dave_tex_cache[role] = out
    return out


def set_base_image(m, path):
    nt = m.node_tree
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE' and n.outputs[0].links and any(l.to_socket.name == 'Base Color' for l in n.outputs[0].links):
            n.image = bpy.data.images.load(path, check_existing=True)
            return True
    return False


def make_boy(name='chaim', pajamas=True, kippah=False):
    a = Actor(name, BOY, 'w3d', 1.68, drop=('Icosphere', 'Glasses'))
    for o in a.meshes:
        for m in o.data.materials:
            if m is None: continue
            if pajamas and 'Outfit_Top' in m.name: recolor_flat(m, (0.22, 0.33, 0.55), 0.5, rough=0.85)
            if pajamas and 'Outfit_Bottom' in m.name: recolor_flat(m, (0.2, 0.3, 0.5), 0.5, rough=0.85)
            if pajamas and 'Footwear' in m.name: recolor_flat(m, (0.16, 0.17, 0.2), 0.3, rough=0.97)
            if not pajamas and 'Outfit_Top' in m.name: recolor_flat(m, (0.86, 0.86, 0.84), 0.45, rough=0.7)
            if not pajamas and 'Outfit_Bottom' in m.name: recolor_flat(m, (0.05, 0.05, 0.06), 0.4, rough=0.7)
    return a


def make_dave(name, role, height=1.8):
    a = Actor(name, DAVE, 'w3d', height)
    m = a.meshes[0].data.materials[0].copy()
    a.meshes[0].data.materials[0] = m
    set_base_image(m, dave_texture(role))
    if role == 'black':
        b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
        b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = 1
        try: b.inputs['Specular IOR Level'].default_value = 0
        except Exception: pass
    return a


def make_man(name, role, height=1.78):
    a = Actor(name, MAN, 'man', height)
    cols = {'police': dict(shirt=(0.05, 0.08, 0.19), legs=(0.04, 0.05, 0.1), boots=(0.02, 0.02, 0.02)),
            'shul': dict(shirt=(0.85, 0.85, 0.83), legs=(0.03, 0.03, 0.035), boots=(0.02, 0.02, 0.02)),
            'partner': dict(shirt=(0.88, 0.88, 0.86), legs=(0.04, 0.04, 0.05), boots=(0.03, 0.03, 0.03))}[role]
    done = {}
    for o in a.meshes:
        for i, m in enumerate(o.data.materials):
            if m is None: continue
            key = None
            if 'T_shirt' in m.name: key = 'shirt'
            elif 'Shorts' in m.name or 'Skin_Leg' in m.name: key = 'legs'
            elif 'Boots' in m.name: key = 'boots'
            if key:
                if m.name not in done:
                    mc = m.copy(); recolor_flat(mc, cols[key], 0.45, rough=0.8); done[m.name] = mc
                o.data.materials[i] = done[m.name]
    return a


KIPPOT = []   # (kippah object, actor) for the automatic check

def kippah(actor, col=(0.012, 0.012, 0.014), r=0.068, back=None, frames=None):
    """Round domed kippah resting on the crown, parented to the head bone.
    The hair directly under it is pressed down beneath the dome (as a real kippah flattens hair), so
    nothing passes through it and its rim lies on the hair all the way round (never hovering)."""
    actor.sync(bpy.context.scene.frame_current)
    bpy.context.view_layer.update()
    hw = actor.root.matrix_world
    up = (hw.to_3x3() @ (actor.P('head_end') - actor.P('head'))).normalized()
    fw = (hw.to_3x3() @ actor.face_dir()).normalized()
    side = fw.cross(up).normalized(); fw = up.cross(side).normalized()
    top = hw @ actor.P('head_end')
    hlen = (top - (hw @ actor.P('head'))).length
    back = 0.15 * hlen if back is None else back
    c0 = top - fw * back
    dg = bpy.context.evaluated_depsgraph_get()
    def cast(p):
        best = None
        for o in actor.meshes:
            oe = o.evaluated_get(dg); mi = o.matrix_world.inverted()
            ok, loc, nor, idx = oe.ray_cast(mi @ (p + up * 0.3), (mi.to_3x3() @ -up).normalized())
            if ok:
                d = ((o.matrix_world @ loc) - p).dot(up)
                if best is None or d > best: best = d
        if best is None or best < -0.06: return None
        return best
    nseg = 36
    for _ in range(10):
        rim = [cast(c0 + (side * math.cos(2 * math.pi * i / nseg) + fw * math.sin(2 * math.pi * i / nseg)) * r) for i in range(nseg)]
        if all(x is not None for x in rim): break
        r *= 0.93
    if any(x is None for x in rim): return None
    hc = cast(c0)
    rim_s = sorted(rim)
    base = rim_s[len(rim_s) // 3]                 # rim plane
    H = min(0.62 * r, max(0.45 * r, hc - base + 0.004))
    def zc(rho, th=None):
        z = base + H * math.sqrt(max(0.0, 1 - rho * rho))
        if th is not None:   # rim follows the hair height all the way round (blended smoothly into the dome)
            fi = (th % (2 * math.pi)) / (2 * math.pi) * nseg
            i0 = int(fi) % nseg; t = fi - int(fi)
            rz = rim[i0] * (1 - t) + rim[(i0 + 1) % nseg] * t
            z += (min(rz, base + 0.004) - base) * rho ** 2 if rz < base else 0.0
        return z
    # --- the dome (open cap)
    nring = 10
    bm = bmesh.new()
    pole = bm.verts.new((0, 0, zc(0)))
    rings = [[bm.verts.new((r * (j / nring) * math.cos(2 * math.pi * i / nseg), r * (j / nring) * math.sin(2 * math.pi * i / nseg), zc(j / nring, 2 * math.pi * i / nseg)))
              for i in range(nseg)] for j in range(1, nring + 1)]
    for i in range(nseg): bm.faces.new((pole, rings[0][i], rings[0][(i + 1) % nseg]))
    for j in range(nring - 1):
        for i in range(nseg):
            i2 = (i + 1) % nseg
            bm.faces.new((rings[j][i], rings[j + 1][i], rings[j + 1][i2], rings[j][i2]))
    k = mesh_obj(actor.name + '_kippah', bm, mat('kippah%.2f' % col[0], col, 1.0, spec=0.05), smooth=True)
    sol = k.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.002; sol.offset = 1.0
    R = Matrix((side, fw, up)).transposed()
    k.matrix_world = Matrix.Translation(c0) @ R.to_4x4()
    k['kippah_of'] = actor.name
    KIPPOT.append((k, actor))
    # --- press the hair under the dome down to just beneath it (re-measured until it holds)
    Ri = R.transposed()
    arm = actor.arm; pb = arm.pose.bones[actor.B('head')]
    D3 = (arm.matrix_world @ pb.matrix @ arm.data.bones[pb.name].matrix_local.inverted() @ arm.matrix_world.inverted()).to_3x3()
    # refine the hair/head meshes around the kippah so large hair strands can bend under it
    for rnd_ in range(5):
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        for o in actor.meshes:
            oe = o.evaluated_get(dg); me = oe.to_mesh()
            if len(me.vertices) != len(o.data.vertices): oe.to_mesh_clear(); continue
            qs = [Ri @ ((o.matrix_world @ vv.co) - c0) for vv in me.vertices]
            oe.to_mesh_clear()
            bm2 = bmesh.new(); bm2.from_mesh(o.data); bm2.verts.ensure_lookup_table()
            sel = []
            for e in bm2.edges:
                a_, b_ = qs[e.verts[0].index], qs[e.verts[1].index]
                if max(a_.z, b_.z) < base - 0.04: continue
                L = (a_ - b_).length
                if L < 0.006: continue
                # closest approach of the edge to the kippah axis (in the kippah's plane)
                d = Vector((b_.x - a_.x, b_.y - a_.y)); p = Vector((a_.x, a_.y))
                t = 0.0 if d.length_squared < 1e-12 else max(0.0, min(1.0, -p.dot(d) / d.length_squared))
                if (p + d * t).length < 1.4 * r: sel.append(e)
            if sel:
                bmesh.ops.subdivide_edges(bm2, edges=sel, cuts=1, use_grid_fill=True)
                bmesh.ops.triangulate(bm2, faces=[f for f in bm2.faces if len(f.verts) > 4])
                bm2.to_mesh(o.data); o.data.update()
            bm2.free()
    for it in range(6):
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        moved = 0
        for o in actor.meshes:
            oe = o.evaluated_get(dg); me = oe.to_mesh()
            wpos = [o.matrix_world @ vv.co for vv in me.vertices]
            oe.to_mesh_clear()
            if len(wpos) != len(o.data.vertices): continue
            inv = (D3 @ o.matrix_world.to_3x3()).inverted()
            deltas = {}
            for idx, w in enumerate(wpos):
                q = Ri @ (w - c0)
                rho = Vector((q.x, q.y)).length / r
                if rho > 1.15 or q.z < base - 0.06: continue
                th = math.atan2(q.y, q.x)
                if rho <= 1.0:
                    tgt = zc(rho, th) - 0.003
                else:          # soft fall-off just outside the rim: no step in the hair
                    t = (rho - 1.0) / 0.15
                    edge = zc(1.0, th) - 0.003
                    tgt = edge + t * (q.z - edge) if q.z > edge else q.z
                if q.z > tgt + 1e-4:
                    deltas[idx] = inv @ (R @ Vector((0, 0, (tgt - q.z) * 1.05)))
            if not deltas: continue
            moved += len(deltas)
            for idx, d in deltas.items(): o.data.vertices[idx].co += d
            if o.data.shape_keys:
                for kb in o.data.shape_keys.key_blocks:
                    for idx, d in deltas.items(): kb.data[idx].co += d
            o.data.update()
        if moved == 0: break
    # final safety pass: any kippah point that still has hair above it is lifted just clear of it
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    mw = k.matrix_world
    for vv in k.data.vertices:
        s = cast(mw @ vv.co)
        if s is not None and s > -0.0025:
            vv.co.z += s + 0.0025
    mw = k.matrix_world
    # rim settles onto the hair everywhere (no hovering spots)
    for vv in list(k.data.vertices)[-nseg:]:
        s = cast(mw @ vv.co)
        if s is not None and s < -0.003:
            vv.co.z += s + 0.0025
    k.data.update()
    from mathutils.bvhtree import BVHTree
    def exact_press():
        for it in range(20):
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            ke = k.evaluated_get(dg); kme = ke.to_mesh()
            kb = BVHTree.FromPolygons([k.matrix_world @ vv.co for vv in kme.vertices], [tuple(p.vertices) for p in kme.polygons])
            ke.to_mesh_clear()
            hits = 0
            for o in actor.meshes:
                oe = o.evaluated_get(dg); me = oe.to_mesh()
                wpos = [o.matrix_world @ vv.co for vv in me.vertices]
                polys = [tuple(p.vertices) for p in me.polygons]
                oe.to_mesh_clear()
                if len(wpos) != len(o.data.vertices): continue
                ov = BVHTree.FromPolygons(wpos, polys).overlap(kb)
                if not ov: continue
                idxs = set(i for pi, _ in ov for i in polys[pi])
                tri_sets = [polys[pi] for pi, _ in ov]
                inv = (D3 @ o.matrix_world.to_3x3()).inverted()
                deltas = {}
                for idx in idxs:
                    p = wpos[idx]
                    down = None
                    loc, nor, fi, dist = kb.ray_cast(p - up * 0.0005, up, 0.2)       # kippah above this point?
                    if loc is not None:
                        gap = dist
                        down = max(0.0, 0.003 - gap) + 0.001 * it
                    else:
                        loc, nor, fi, dist = kb.ray_cast(p + up * 0.2, -up, 0.4)      # point is above / inside the shell
                        if loc is not None:
                            down = (p - loc).dot(up) + 0.003 + 0.001 * it
                        else:
                            down = 0.003 + 0.001 * it                                  # just outside the rim
                    if down > 1e-5:
                        deltas[idx] = inv @ (-up * down)
                for tri in tri_sets:   # a crossing triangle none of whose corners is inside: push it all down
                    if not any(i in deltas for i in tri):
                        for i in tri: deltas[i] = inv @ (-up * (0.003 + 0.002 * it))
                hits += len(deltas)
                for idx, d in deltas.items(): o.data.vertices[idx].co += d
                if o.data.shape_keys:
                    for kbk in o.data.shape_keys.key_blocks:
                        for idx, d in deltas.items(): kbk.data[idx].co += d
                o.data.update()
            if hits == 0: break
    def settle_rim():
        bpy.context.view_layer.update()
        mw_ = k.matrix_world
        for vv in list(k.data.vertices)[-nseg:]:
            s_ = cast(mw_ @ vv.co)
            if s_ is not None and s_ < -0.003: vv.co.z += s_ + 0.0025
        k.data.update()
    # exact passes: hair/head triangles still intersecting the (solidified) kippah are pressed beneath it,
    # alternating with re-settling the rim onto the hair (never hovering)
    exact_press(); settle_rim(); exact_press(); settle_rim(); exact_press()
    if frames:   # the head moves (swaying): keep the hair clear of the kippah in every one of these poses
        f_rest = bpy.context.scene.frame_current
        bone_parent(k, actor.arm, actor.B('head'))
        up0 = up
        for _rep in range(4):
            for fr in frames:
                bpy.context.scene.frame_set(fr); bpy.context.view_layer.update()
                Kw = k.matrix_world
                up = (Kw.to_3x3() @ Vector((0, 0, 1))).normalized()
                D3 = (arm.matrix_world @ pb.matrix @ arm.data.bones[pb.name].matrix_local.inverted() @ arm.matrix_world.inverted()).to_3x3()
                exact_press()
            # re-settle the rim at the rest pose so it stays on the (pressed) hair
            bpy.context.scene.frame_set(f_rest); bpy.context.view_layer.update()
            up = up0
            mwk = k.matrix_world; worst = 0.0
            for vv in list(k.data.vertices)[-nseg:]:
                s_ = cast(mwk @ vv.co)
                if s_ is not None: worst = max(worst, -s_)
            if worst <= 0.0042: break
            mi = mwk.inverted().to_3x3()
            for vv in list(k.data.vertices)[-nseg:]:
                s_ = cast(mwk @ vv.co)
                if s_ is not None and s_ < -0.003: vv.co += mi @ (up * (s_ + 0.0025))
            k.data.update()
        bpy.context.scene.frame_set(f_rest); bpy.context.view_layer.update()
        return k
    bone_parent(k, actor.arm, actor.B('head'))
    return k


def check_kippah(k, actor, frames):
    """Scripted check: at each frame, cast from every kippah vertex down the head axis onto the head/hair.
    Returns (max_rim_gap, min_clearance): rim gap > 5 mm = floating, clearance < 0 = passes through."""
    scn = bpy.context.scene
    worst_gap, worst_clear = 0.0, 1.0
    for f in frames:
        scn.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        mw = k.matrix_world
        up = (mw.to_3x3() @ Vector((0, 0, 1))).normalized()
        verts = [mw @ vv.co for vv in k.data.vertices]
        rim = verts[-36:]
        def surf(p):
            best = None
            for o in actor.meshes:
                oe = o.evaluated_get(dg); mi = o.matrix_world.inverted()
                ok, loc, nor, idx = oe.ray_cast(mi @ (p + up * 0.3), (mi.to_3x3() @ -up).normalized())
                if ok:
                    d = ((o.matrix_world @ loc) - p).dot(up)
                    if best is None or d > best: best = d
            if best is not None and best < -0.06: return None
            return best
        for p in verts:
            s = surf(p)
            if s is not None: worst_clear = min(worst_clear, -s)   # distance of vertex above the surface
        for p in rim:
            s = surf(p)
            worst_gap = max(worst_gap, 1.0 if s is None else -s)   # rim over empty air counts as floating
        # exact test: any hair/head triangle intersecting the (solidified) kippah = passes through
        from mathutils.bvhtree import BVHTree
        ke = k.evaluated_get(dg); kme = ke.to_mesh()
        kb = BVHTree.FromPolygons([mw @ vv.co for vv in kme.vertices], [tuple(p.vertices) for p in kme.polygons]); ke.to_mesh_clear()
        for o in actor.meshes:
            oe = o.evaluated_get(dg); me = oe.to_mesh()
            ob = BVHTree.FromPolygons([o.matrix_world @ vv.co for vv in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear()
            if ob.overlap(kb): worst_clear = min(worst_clear, -0.001)
    return worst_gap, worst_clear


def actor_world_min_z(actor, frame=None):
    if frame is not None: bpy.context.scene.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    z = 1e9
    for o in actor.meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        mw = o.matrix_world
        for vv in me.vertices:
            zz = (mw @ vv.co).z
            if zz < z: z = zz
        oe.to_mesh_clear()
    return z


# ---------------------------------------------------------------- dorm furniture from the downloaded model
def dorm_parts():
    """Import the dorm-room model and return {bed, table, chair, nightstand} objects,
    each re-centred so its footprint centre is at the origin and its base on z=0.
    Everything else of the model is deleted (second bed, shelves, walls, stray bits)."""
    objs = _import(DORM)
    src = [o for o in objs if o.type == 'MESH'][0]
    me = src.data; me.transform(src.matrix_world); src.matrix_world = Matrix()
    m = me.materials[0]
    nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    for k, inp, cs in [('BaseColor', 'Base Color', 'sRGB'), ('Roughness', 'Roughness', 'Non-Color')]:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(DORM_TEX + k + '.png', check_existing=True)
        t.image.colorspace_settings.name = cs; nt.links.new(t.outputs[0], b.inputs[inp])
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    seen = set(); comps = []
    for vv in bm.verts:
        if vv.index in seen: continue
        st = [vv]; c = []; seen.add(vv.index)
        while st:
            x = st.pop(); c.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        comps.append(c)
    regions = {'bed': ((-3.62, 1.40, 0.2), (-0.88, 3.0, 1.7)),
               'table': ((-0.12, -2.97, 0.2), (1.36, -1.50, 1.56)),
               'chair': ((1.20, -2.70, 0.2), (2.25, -1.74, 1.6)),
               'nightstand': ((-2.96, -1.20, 0.2), (-2.08, -0.34, 1.2))}
    out = {}
    S = 0.78
    for key, (lo, hi) in regions.items():
        keep = set()
        for c in comps:
            cs = [bm.verts[i].co for i in c]
            if all(lo[k] <= min(p[k] for p in cs) and max(p[k] for p in cs) <= hi[k] for k in range(3)):
                # drop the table's under-rails (apron): they would cut into seated legs
                if key == 'table' and min(p.z for p in cs) > 1.0 and max(p.z for p in cs) < 1.465: continue
                keep.update(c)
        nb = bm.copy(); nb.verts.ensure_lookup_table()
        bmesh.ops.delete(nb, geom=[nb.verts[i] for i in range(len(nb.verts)) if i not in keep], context='VERTS')
        cs = [vv.co for vv in nb.verts]
        mn = Vector([min(p[k] for p in cs) for k in range(3)]); mx = Vector([max(p[k] for p in cs) for k in range(3)])
        ctr = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
        bmesh.ops.translate(nb, verts=nb.verts, vec=-ctr)
        bmesh.ops.scale(nb, verts=nb.verts, vec=(S, S, S))
        o = mesh_obj('dorm_' + key, nb, m)
        out[key] = o
    bm.free()
    for o in objs:
        if o.name in bpy.data.objects: bpy.data.objects.remove(o)
    return out


def bbox_world(o):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)]))


# ---------------------------------------------------------------- camera helpers
def camera(name='Cam', lens=24):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.02; cd.clip_end = 400
    c = bpy.data.objects.new(name, cd); link(c)
    bpy.context.scene.camera = c
    return c

def look_rot(eye, target, roll=0.0):
    d = (Vector(target) - Vector(eye))
    q = d.to_track_quat('-Z', 'Y')
    if roll: q = q @ Quaternion((0, 0, 1), roll)
    return q.to_euler()

def smooth(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def ease_out(t):
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3

def lerp(a, b, t):
    return a + (b - a) * t

def catmull(pts, t):
    """Catmull-Rom through points (Vectors), t in [0,1]."""
    n = len(pts) - 1
    x = max(0.0, min(0.99999, t)) * n
    i = int(x); u = x - i
    p0 = pts[max(i - 1, 0)]; p1 = pts[i]; p2 = pts[min(i + 1, n)]; p3 = pts[min(i + 2, n)]
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u * u * u)

def animate_camera(cam, f0, f1, eye_fn, tgt_fn, roll_fn=None, lens_fn=None):
    """Keyframe camera every frame from functions of normalised time u in [0,1]."""
    prev = None
    for f in range(f0, f1 + 1):
        u = (f - f0) / max(1, (f1 - f0))
        e = eye_fn(u, f); t = tgt_fn(u, f)
        cam.location = e
        r = look_rot(e, t, roll_fn(u, f) if roll_fn else 0.0)
        if prev is not None: r.make_compatible(prev)
        prev = r
        cam.rotation_euler = r
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        if lens_fn:
            cam.data.lens = lens_fn(u, f); cam.data.keyframe_insert('lens', frame=f)

def handheld(f, amp=0.006, seed=0):
    r = random.Random(seed)
    ph = [r.random() * 10 for _ in range(6)]
    t = f / FPS
    return Vector((amp * (math.sin(t * 1.3 + ph[0]) + 0.5 * math.sin(t * 3.1 + ph[1])),
                   amp * (math.sin(t * 1.1 + ph[2]) + 0.5 * math.sin(t * 2.7 + ph[3])),
                   amp * 0.7 * (math.sin(t * 1.7 + ph[4]) + 0.5 * math.sin(t * 3.7 + ph[5]))))

def world_color(col, strength=1.0):
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (*col, 1); bg.inputs[1].default_value = strength
    return w

def world_hdr(path, strength=1.0, rot_z=0.0):
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    t = nt.nodes.new('ShaderNodeTexEnvironment'); t.image = bpy.data.images.load(path, check_existing=True)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, 0, rot_z)
    nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
    nt.links.new(t.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    return w

def light(name, kind, loc, energy, col=(1, 1, 1), rot=(0, 0, 0), size=0.1, spot=None, blend=0.3, shadow=True):
    L = bpy.data.lights.new(name, kind); L.energy = energy; L.color = col
    if hasattr(L, 'shadow_soft_size'): L.shadow_soft_size = size
    if kind == 'SPOT' and spot: L.spot_size = spot; L.spot_blend = blend
    if kind == 'AREA': L.size = size
    L.use_shadow = shadow
    o = bpy.data.objects.new(name, L); o.location = loc; o.rotation_euler = rot
    return link(o)

def aim_obj(o, target):
    d = Vector(target) - o.location
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
