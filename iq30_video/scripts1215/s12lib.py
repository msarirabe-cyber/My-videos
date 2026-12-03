"""scene 12 helpers: animal pose keying (snapshots + eased blends, no mocap exists for animals), raccoon run-clip
sampling, a 2-bone-leg rig for the static cow (IK feet planted), the living-room dressing, street dressing."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../scripts1011')
from s10lib import *          # noqa  (bpy, math, np, Vector, Matrix, mocap, fr, ease, Actor, ...)
import s10lib
import cast1215               # noqa  registers the scene 12-15 roles
import sets1215 as S
import animals1215 as AN
import props1215 as PR
from build import mat

# ------------------------------------------------------------------ pose snapshots (any rig)
def quat_mode(arm):
    for pb in arm.pose.bones:
        if pb.rotation_mode != 'QUATERNION':
            q = pb.matrix_basis.to_quaternion(); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = q

def snap(arm):
    bpy.context.view_layer.update(); quat_mode(arm)
    return {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy()) for pb in arm.pose.bones}

def put(arm, s):
    for n, (l, q) in s.items():
        pb = arm.pose.bones[n]; pb.location = l; pb.rotation_quaternion = q
    bpy.context.view_layer.update()

def mix(a, b, w):
    out = {}
    for n in a:
        la, qa = a[n]; lb, qb = b[n]
        if qa.dot(qb) < 0: qb = -qb
        out[n] = (la.lerp(lb, w), qa.slerp(qb, w))
    return out

def with_ops(arm, base, ops):
    """base snapshot + armature-space rotations [(bone, axis, deg)] applied in order -> new snapshot."""
    put(arm, base)
    for b, ax, d in ops:
        if abs(d) > 1e-4: AN.rot_bone(arm, b, ax, d)
    return snap(arm)

def key_snap(arm, f, s, bones=None):
    put(arm, s)
    for pb in arm.pose.bones:
        if bones and pb.name not in bones: continue
        pb.keyframe_insert('location', frame=f); pb.keyframe_insert('rotation_quaternion', frame=f)

def key_track(arm, f0, f1, fn, bones=None, step=1):
    """fn(f) -> snapshot; keys every `step` frames (linear interpolation, poses are already eased in fn)."""
    for f in list(range(f0, f1 + 1, step)) + ([f1] if (f1 - f0) % step else []): key_snap(arm, f, fn(f), bones)
    if arm.animation_data and arm.animation_data.action:
        for fc in arm.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

def ramp(f, a, b):
    """0 before frame a, eased 0->1 between a and b, 1 after."""
    return ease((f - a) / max(1e-6, b - a))

def key_obj_path(o, f0, f1, fn, step=1):
    """fn(f) -> (loc, rot_z_deg)."""
    for f in range(f0, f1 + 1, step):
        l, rz = fn(f); o.location = l; o.rotation_euler.z = math.radians(rz)
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    if o.animation_data:
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ------------------------------------------------------------------ dog
def dog(name, loc, heading, sit=True):
    h, arm, ms = AN.load_dog(name, loc, heading)
    AN.dog_ik(arm)
    if sit: AN.dog_sit(arm)
    for o in ms: o.hide_render = False
    return h, arm, ms

def dog_ops(arm, yaw=0.0, pitch=0.0, ears=0.0, tilt=0.0):
    """head turn (yaw + = to the dog's left), nod (pitch + = nose up), ears (- = laid back, 0 = erect)."""
    ops = []
    if yaw: ops += [('neck1', 'yaw', yaw * 0.35), ('neck2', 'yaw', yaw * 0.25), ('head', 'yaw', yaw * 0.4)]
    if pitch: ops += [('neck2', 'pitch', pitch * 0.4), ('head', 'pitch', pitch * 0.6)]
    if tilt: ops += [('head', 'roll', tilt)]
    if ears: ops += [('ear_L', 'pitch', ears), ('ear_R', 'pitch', ears)]
    return ops

def dog_pose(arm, base, **kw):
    put(arm, base)
    for b, ax, d in dog_ops(arm, **kw):
        if abs(d) > 1e-4: AN.dog_rot(arm, b, ax, d)
    return snap(arm)

DOG_HEAD = ['neck1', 'neck2', 'head', 'ear_L', 'ear_L2', 'ear_R', 'ear_R2', 'jaw']

def dog_eye(arm):
    """world point between the eyes (front of the head bone, ~5 cm above its axis)."""
    bpy.context.view_layer.update(); pb = arm.pose.bones['head']; mw = arm.matrix_world
    h = mw @ pb.head; t = mw @ pb.tail; d = (t - h)
    return h + d * 0.55 + Vector((0, 0, 0.03))

# ------------------------------------------------------------------ crow (built rig, euler bones)
def crow(name, loc, heading, perched=True):
    h, arm, ms = AN.load_crow(name, loc, heading)
    AN.crow_wings(arm, 1.0 if perched else 0.0); quat_mode(arm)
    return h, arm, ms

def crow_pose(arm, fold=1.0, flap=None, head_yaw=0.0, head_pitch=0.0, body_pitch=0.0, legs=0.0):
    """fold 1 tucked; flap angle (deg, + up / - down) overrides fold for the wings; head yaw + = to its left."""
    for pb in arm.pose.bones: pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0, 0, 0)
    if flap is None: AN.crow_wings(arm, fold)
    else:
        for s, sg in (('wing_L', 1), ('wing_R', -1)):
            arm.pose.bones[s].rotation_euler = (0.0, math.radians(sg * flap), math.radians(sg * 18))
    bpy.context.view_layer.update()
    if body_pitch: AN.rot_bone(arm, 'body', (1, 0, 0), body_pitch)
    if head_yaw: AN.rot_bone(arm, 'head', (0, 0, 1), head_yaw)
    if head_pitch: AN.rot_bone(arm, 'head', (1, 0, 0), head_pitch)
    if legs: AN.rot_bone(arm, 'legs', (1, 0, 0), legs)
    return snap(arm)

# ------------------------------------------------------------------ raccoon
def racc(name, loc, heading):
    h, arm, ms = AN.load_raccoon(name, loc, heading)
    act = arm.animation_data.action
    cache = {}
    def run_at(t):
        """run-clip pose at clip frame t (cyclic over 1..19)."""
        t = 1.0 + (t - 1.0) % 19.0; k = round(t, 2)
        if k in cache: return cache[k]
        s = {}
        for pb in arm.pose.bones:
            l = Vector([act.fcurves.find('pose.bones["%s"].location' % pb.name, index=i).evaluate(t) if act.fcurves.find('pose.bones["%s"].location' % pb.name, index=i) else 0.0 for i in range(3)])
            qs = [act.fcurves.find('pose.bones["%s"].rotation_quaternion' % pb.name, index=i) for i in range(4)]
            q = Quaternion([fc.evaluate(t) if fc else (1.0 if i == 0 else 0.0) for i, fc in enumerate(qs)]); q.normalize()
            s[pb.name] = (l, q)
        cache[k] = s; return s
    arm.animation_data.action = None; AN.reset_pose(arm)
    rest = snap(arm)
    AN.racc_stand(arm); stand = snap(arm)
    AN.racc_static(arm); AN.racc_stand(arm, paws_up=1.0); up = snap(arm)
    AN.racc_static(arm); AN.racc_stand(arm, 0.55); crouch = snap(arm)       # sitting on the haunches, chest up
    put(arm, rest)
    return h, arm, ms, dict(run=run_at, rest=rest, stand=stand, up=up, sit=crouch)

RACC_SPEED = 0.032     # m per frame at clip speed 1 (front-foot stance measured in the clip): ~0.77 m/s trot

def racc_head(arm, base, yaw=0.0, pitch=0.0):
    put(arm, base)
    if yaw: AN.rot_bone(arm, 'neck', (0, 0, 1), yaw * 0.4); AN.rot_bone(arm, 'head', (0, 0, 1), yaw * 0.6)
    if pitch: AN.rot_bone(arm, 'head', (1, 0, 0), pitch)
    return snap(arm)

# ------------------------------------------------------------------ cow: 2-bone legs + IK
def cow(name, loc, heading):
    """the cow model is a static mesh (head toward -Y, legs: front y~-0.3, hind y~1.25, x +-0.18). Builds a body
    bone + 4 legs (upper 0.80->0.42 m, lower 0.42->0 m) + neck, weights by region, IK on each hoof."""
    import bmesh
    h, _, ms = AN.load_cow(name, (0, 0, 0), 0.0); me = ms[0]
    bpy.context.view_layer.update()
    W = me.matrix_world.copy(); me.parent = None; me.matrix_world = W
    bpy.context.view_layer.objects.active = me; me.select_set(True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ad = bpy.data.armatures.new(name + '_arm'); arm = bpy.data.objects.new(name + '_rig', ad); bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
    def eb(n, a, b, par=None, con=False):
        e = ad.edit_bones.new(n); e.head = a; e.tail = b
        if par: e.parent = ad.edit_bones[par]; e.use_connect = con
        return e
    eb('body', (0, 1.0, 0.95), (0, -0.2, 0.95))
    eb('neck', (0, -0.35, 1.05), (0, -0.85, 1.15), 'body')
    LEGS = {'FL': (0.17, -0.28, 'f'), 'FR': (-0.17, -0.28, 'f'), 'HL': (0.17, 1.22, 'h'), 'HR': (-0.17, 1.22, 'h')}
    for k, (x, y, t) in LEGS.items():
        kb = 0.015 if t == 'f' else -0.03                 # front knee (carpus) slightly forward, hock slightly back
        eb(k + '_up', (x, y, 0.82), (x, y + kb * (-1 if t == 'f' else 1), 0.42), 'body')
        eb(k + '_lo', (x, y + kb * (-1 if t == 'f' else 1), 0.42), (x, y, 0.04), k + '_up', True)
    bpy.ops.object.mode_set(mode='OBJECT')
    co = np.array([v.co[:] for v in me.data.vertices])
    def rp(x, a, b): return np.clip((x - a) / (b - a), 0, 1)
    rest = np.ones(len(co))
    for k, (x, y, t) in LEGS.items():
        inleg = (np.sign(co[:, 0]) == np.sign(x)) & (np.abs(co[:, 1] - y) < 0.32)
        up = inleg * rp(0.85 - co[:, 2], 0.0, 0.12) * (co[:, 2] >= 0.42) ; lo = inleg * (co[:, 2] < 0.42) * 1.0
        # blend across the joint
        jb = inleg * np.clip(1 - np.abs(co[:, 2] - 0.42) / 0.06, 0, 1) * 0.5
        gu = me.vertex_groups.new(name=k + '_up'); gl = me.vertex_groups.new(name=k + '_lo')
        for i in np.nonzero(up + lo)[0]:
            wu = float(up[i] if co[i, 2] >= 0.42 else jb[i]); wl = float(lo[i] if co[i, 2] < 0.42 else 0.0) * (1 - jb[i]) + (jb[i] if co[i, 2] >= 0.42 else 0)
            if co[i, 2] < 0.42: wl, wu = 1 - jb[i], jb[i]
            if wu > 1e-3: gu.add([int(i)], wu, 'REPLACE')
            if wl > 1e-3: gl.add([int(i)], wl, 'REPLACE')
            rest[i] -= max(wu, 0) + max(wl, 0)
    neck = rp(-co[:, 1], 0.3, 0.55)
    gn = me.vertex_groups.new(name='neck'); gb = me.vertex_groups.new(name='body')
    for i in range(len(co)):
        r = max(0.0, rest[i])
        if r <= 1e-3: continue
        if neck[i] > 1e-3: gn.add([i], float(r * neck[i]), 'REPLACE')
        if r * (1 - neck[i]) > 1e-3: gb.add([i], float(r * (1 - neck[i])), 'REPLACE')
    me.parent = arm; md = me.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    holder = bpy.data.objects.new(name + '_place', None); bpy.context.scene.collection.objects.link(holder)
    arm.parent = holder; holder.location = loc; holder.rotation_euler.z = math.radians(heading)
    bpy.data.objects.remove(h)
    bpy.context.view_layer.update()
    tg = {}
    for k, (x, y, t) in LEGS.items():
        e = bpy.data.objects.new(name + '_hoof_' + k, None); bpy.context.scene.collection.objects.link(e)
        e.location = holder.matrix_world @ Vector((x, y, 0.04)); tg[k] = e
        pole = bpy.data.objects.new(name + '_pole_' + k, None); bpy.context.scene.collection.objects.link(pole)
        pole.parent = holder; pole.location = (x, y + (-1.0 if t == 'f' else 1.0), 0.42)
        c = arm.pose.bones[k + '_lo'].constraints.new('IK'); c.target = e; c.chain_count = 2; c.pole_target = pole; c.pole_angle = math.radians(-90)
    return holder, arm, [me], tg, LEGS

def cow_walk(holder, arm, tg, LEGS, f0, f1, start, direction, speed=0.55, cycle=1.5, lift=0.10):
    """slow walk in a straight line: lateral-sequence footfalls (LH, LF, RH, RF a quarter cycle apart); each hoof
    is planted (fixed in the world) during stance and swings forward on a low arc, body bob 1.5 cm."""
    d = Vector((direction[0], direction[1], 0)).normalized(); hd = math.degrees(math.atan2(-d.x, d.y)) + 180.0   # head = -Y local
    stride = speed * cycle * FPS / FPS
    phase = {'HL': 0.0, 'FL': 0.25, 'HR': 0.5, 'FR': 0.75}; duty = 0.7
    def body(f):
        t = (f - f0) / FPS; return Vector(start) + d * speed * t
    Rh = Matrix.Rotation(math.radians(hd), 4, 'Z')
    for f in range(f0, f1 + 1):
        t = (f - f0) / FPS; b = body(f)
        holder.location = b + Vector((0, 0, 0.015 * math.cos(4 * math.pi * t / cycle))); holder.rotation_euler.z = math.radians(hd)
        holder.keyframe_insert('location', frame=f); holder.keyframe_insert('rotation_euler', frame=f)
        for k, (x, y, _) in LEGS.items():
            ph = ((t / cycle) + phase[k]) % 1.0
            home = (Rh @ Vector((x, y, 0.04)))
            # foot world x along the line: stance = planted at the position reached at stance start
            n = math.floor(t / cycle + phase[k])
            if ph < duty:                        # stance
                tc = (n - phase[k]) * cycle      # stance start time (foot lands)
                land = Vector(start) + d * speed * (tc + duty * cycle / 2)
                p = land + home; z = 0.04
            else:                                # swing
                u = (ph - duty) / (1 - duty)
                tc0 = (n - phase[k]) * cycle; tc1 = tc0 + cycle
                a = Vector(start) + d * speed * (tc0 + duty * cycle / 2); bb = Vector(start) + d * speed * (tc1 + duty * cycle / 2)
                p = a.lerp(bb, ease(u)) + home; z = 0.04 + lift * math.sin(math.pi * u)
            tg[k].location = Vector((p.x, p.y, z)); tg[k].keyframe_insert('location', frame=f)

# ------------------------------------------------------------------ living room (scene 12 shots 1-2b)
def living():
    h, ms = S.load_living_room()
    # TV screen + wall posters carry text/logos in their textures -> plain (screen off, plain abstract prints)
    for o in ms:
        if o.name == 'Object_3':
            scr = mat('tv_off', (0.02, 0.02, 0.025), rough=0.15, spec=0.6)
            o.data.materials.clear(); o.data.materials.append(scr)
        if o.name == 'Object_17':      # the big triptych over the sofa is film-poster art -> a plain abstract print
            o.data.materials.clear(); o.data.materials.append(mat('print_sofa', (0.36, 0.44, 0.42), rough=0.85))
        if o.name in ('Object_26', 'Object_27', 'Object_28', 'Object_29'):
            col = {'Object_26': (0.55, 0.42, 0.3), 'Object_27': (0.3, 0.42, 0.5), 'Object_28': (0.6, 0.55, 0.45), 'Object_29': (0.4, 0.45, 0.35)}[o.name]
            o.data.materials.clear(); o.data.materials.append(mat('print_' + o.name, col, rough=0.8))
    for o in bpy.data.objects:
        if o.name.startswith('Object_'): o.name = 'LR_' + o.name   # free the 'Object_N' names: load_dog finds its mouth parts by name
    return ms

# ------------------------------------------------------------------ street (shots 3-5)
def street():
    from sets34 import road_strip
    st, bld = build_street11()
    z = road_strip('ZEBRA12', 'crosswalk', (0, 6.0), 90, ROAD_W, 3.0, z=0.003, tile_len=ROAD_W)
    return st + [z], bld
from build import area as _area

LEDGE_X = 4.47
def glass_wall(x=LEDGE_X, y0=-5.2, y1=0.15, h=3.0):
    """the living room model is open on its +X side: close it with a floor-to-ceiling window (clear glass, dark
    aluminium frame + 3 mullions) and a concrete ledge outside (the animals sit on it in shot 1)."""
    import bmesh
    alu = mat('win_alu', (0.08, 0.085, 0.09), rough=0.35, spec=0.5)
    g = bpy.data.materials.new('win_glass'); g.use_nodes = True; b = g.node_tree.nodes['Principled BSDF']
    # EEVEE: a transmission glass hides the objects behind it (only the world shows through) -> alpha glass
    b.inputs['Base Color'].default_value = (0.85, 0.92, 1.0, 1); b.inputs['Roughness'].default_value = 0.05
    b.inputs['Alpha'].default_value = 0.05
    for k in ('Specular IOR Level', 'Specular'):
        if k in b.inputs: b.inputs[k].default_value = 0.15
    if hasattr(g, 'surface_render_method'): g.surface_render_method = 'BLENDED'
    if hasattr(g, 'blend_method'): g.blend_method = 'BLEND'
    g.use_backface_culling = False
    out = []
    def box(nm, c, sz, m):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=sz, verts=bm.verts)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(sz) * 0.15, segments=2, affect='EDGES')
        me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o)
        o.location = c; me.materials.append(m); out.append(o); return o
    L = y1 - y0; yc = (y0 + y1) / 2
    me = bpy.data.meshes.new('WIN_glass'); me.from_pydata([(0, -L / 2, -h / 2), (0, L / 2, -h / 2), (0, L / 2, h / 2), (0, -L / 2, h / 2)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new('WIN_glass', me); bpy.context.scene.collection.objects.link(o); o.location = (x, yc, h / 2); me.materials.append(g); out.append(o)   # one plane: no double haze
    box('WIN_sill', (x, yc, 0.04), (0.08, L, 0.08), alu); box('WIN_head', (x, yc, h - 0.04), (0.08, L, 0.08), alu)
    for k in range(5): box('WIN_mull%d' % k, (x, y0 + k * L / 4, h / 2), (0.08, 0.07, h), alu)
    con = mat('ledge_con', (0.55, 0.54, 0.5), rough=0.85, img=noise_image('ledgec', (0.55, 0.54, 0.5), 0.05, 32, 4))
    box('LEDGE', (x + 0.45, yc, -0.06), (0.85, L, 0.12), con)
    return out
from build import noise_image

# ------------------------------------------------------------------ shots 3-5 helpers
def bone_parent(o, arm, bone):
    """parent o to an armature bone keeping its current world matrix."""
    bpy.context.view_layer.update(); W = o.matrix_world.copy()
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = bone
    bpy.context.view_layer.update(); o.matrix_world = W

def crow_flap_angle(f, f_take, period=6.0):
    """wing angle: + up / - down, ~4 Hz full flaps (crows beat ~3-4 Hz), starting at take-off."""
    return 45.0 * math.cos(2 * math.pi * (f - f_take) / period) - 5.0

def make_back_door(name='BACKDOOR', w=0.95, h=2.1):
    """restaurant back door: steel frame proud of the wall, painted steel panel (hinge on its left = local -X edge,
    pivot object name+'_pivot', +Z rotation opens it outward toward -Y), push bar handle, dark interior recess.
    Origin = floor centre of the frame, the door faces -Y."""
    import props1215 as PR_
    red = mat('bd_paint', (0.22, 0.32, 0.28), rough=0.55, img=noise_image('bdp', (0.22, 0.32, 0.28), 0.02, 32, 9))
    frm = mat('bd_frame', (0.18, 0.18, 0.19), rough=0.45, spec=0.5); dark = mat('bd_dark', (0.012, 0.012, 0.014), rough=0.95)
    chrome = mat('bd_chrome', (0.75, 0.76, 0.78), rough=0.2, spec=0.8)
    root = PR_._root(name)
    PR_._box(name + '_frL', (0.07, 0.1, h + 0.07), (-w / 2 - 0.035, 0, (h + 0.07) / 2), frm, 0.01, root)
    PR_._box(name + '_frR', (0.07, 0.1, h + 0.07), (w / 2 + 0.035, 0, (h + 0.07) / 2), frm, 0.01, root)
    PR_._box(name + '_frT', (w + 0.14, 0.1, 0.07), (0, 0, h + 0.035), frm, 0.01, root)
    PR_._box(name + '_recess', (w, 0.02, h), (0, 0.04, h / 2), dark, 0.002, root)
    piv = bpy.data.objects.new(name + '_pivot', None); bpy.context.scene.collection.objects.link(piv); piv.parent = root
    piv.location = (-w / 2 + 0.01, -0.02, 0)
    PR_._box(name + '_panel', (w - 0.02, 0.045, h - 0.02), (w / 2 - 0.01, 0, h / 2), red, 0.008, piv, 2)
    PR_._box(name + '_bar', (0.5, 0.03, 0.03), (w / 2 + 0.1, -0.06, 0.95), chrome, 0.008, piv)
    for x in (w / 2 - 0.15, w / 2 + 0.35): PR_._box(name + '_barpost%g' % x, (0.03, 0.04, 0.05), (x, -0.035, 0.95), chrome, 0.006, piv)
    return root, piv

def make_crate(name='CRATE', size=(0.45, 0.4, 0.5)):
    """wooden fruit crate stood on end (the raccoon's seat behind the counter): slatted sides, bevelled boards."""
    import props1215 as PR_
    wood = mat('crate_wood', (0.62, 0.47, 0.3), rough=0.8, img=noise_image('crw', (0.62, 0.47, 0.3), 0.04, 32, 14))
    root = PR_._root(name); x, y, z = size
    PR_._box(name + '_top', (x, y, 0.025), (0, 0, z - 0.0125), wood, 0.005, root)
    PR_._box(name + '_bot', (x, y, 0.025), (0, 0, 0.0125), wood, 0.005, root)
    for i in range(3):
        zz = 0.08 + i * (z - 0.16) / 2
        for sy in (-1, 1): PR_._box(name + '_sl%d%d' % (i, sy), (x, 0.02, 0.07), (0, sy * (y / 2 - 0.01), zz), wood, 0.004, root)
    for sx in (-1, 1):
        for sy in (-1, 1): PR_._box(name + '_post%d%d' % (sx, sy), (0.04, 0.04, z), (sx * (x / 2 - 0.02), sy * (y / 2 - 0.02), z / 2), wood, 0.005, root)
    return root

# ps1.wobble divides the grid by the object's mean world scale; a mirrored child (snack bag back half, scale.y -1)
# gives a NEGATIVE mean -> grid 1e9 -> vertices thrown kilometres away. Use the absolute scale.
import ps1 as _ps1
from build import ps1_apply
def _wobble_abs(objs, grid=0.006):
    for o in objs:
        if o.type == 'MESH':
            sc = max(1e-9, sum(abs(x) for x in o.matrix_world.to_scale()) / 3)
            md = o.modifiers.new('ps1_wobble', 'NODES'); md.node_group = _ps1._snap_group(round(grid / sc, 6))
_ps1.wobble = _wobble_abs

# ------------------------------------------------------------------ render: shot34.finish with a Cycles option
# (EEVEE on this container's software GL is slow; S12_ENGINE=CYCLES renders the same frames with Cycles CPU,
#  12 samples + OpenImageDenoise, Standard view transform, no motion blur)
def finish(OUT, F0, F1, MODE, set_objs, other_objs, char_meshes, STEP=1, samples=1):
    import shot34 as _s
    eng = os.environ.get('S12_ENGINE', 'EEVEE')
    if eng != 'CYCLES' or MODE == 'blend': return _s.finish(OUT, F0, F1, MODE, set_objs, other_objs, char_meshes, STEP, samples)
    sc = bpy.context.scene
    if MODE in ('ps1', 'final'):
        ps1_apply([o for o in set_objs if o.type == 'MESH'], 128, 0.5)
        oo = [o for o in other_objs if o.type == 'MESH']
        _ps1.textures(oo, 64); _ps1.wobble(oo + char_meshes)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('S12_SAMPLES', 12)); sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.render.use_motion_blur = False; sc.cycles.max_bounces = 4
    sc.render.film_transparent = False; sc.render.filter_size = 0.01 if MODE == 'final' else 1.5   # final: no AA blur
    sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'
    W, H = (480, 270) if MODE == 'ps1' else (960, 540)
    sc.render.resolution_x, sc.render.resolution_y = W, H
    os.makedirs(os.path.join(OUT, 'lo'), exist_ok=True); os.makedirs(os.path.join(OUT, 'frames'), exist_ok=True)
    for f in range(F0, F1 + 1, STEP):
        sc.frame_set(f); p = os.path.join(OUT, 'lo', '%04d.png' % f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        if MODE in ('ps1', 'final'): _ps1.post(p, os.path.join(OUT, 'frames', '%04d.png' % f), (960, 540))
    os._exit(0)

# ------------------------------------------------------------------ seated owner (2a): sit clip legs + any upper-body clip
def person_sit_masked(role, items, start_frame, at, heading, floor_z=0.0, lower='get_up_from_chair', lower_t=(0.2, 2.4), smooth=1.5):
    """like s10lib.person_masked, but the hips + legs are held in the clip `lower`'s most seated frame (lowest
    hips inside lower_t) - so an upper-body clip (eating_dinner ...) plays on a person sitting on a seat."""
    import shot34
    arm, ms, ex = s10lib.load_role(role)
    arm.location = (at[0], at[1], floor_z); bpy.context.view_layer.update()
    sU = mocap.Sequence(fps=FPS)
    for it in items: sU.add(**it)
    rU = mocap.apply(arm, sU, start_frame=start_frame, at=at, heading=heading, floor_z=floor_z)
    n = len(rU.M)
    sL = mocap.Sequence(fps=FPS); sL.add(lower, start=lower_t[0], end=lower_t[1])
    res = mocap.apply(arm, sL, start_frame=start_frame, at=at, heading=heading, floor_z=floor_z)
    T = res.T; m = len(res.M)
    ks = int(np.argmin(res.hips[:, 2]))
    low = {T.map['Hips']}
    for side in ('Left', 'Right'):
        d = {T.map[side + 'UpLeg']}
        for j in T.order:
            if T.parent[j] in d: d.add(j)
        low |= d
    up = [j for j in range(rU.M.shape[1]) if j not in low]
    M = rU.M[:n].copy(); lo_i = sorted(low)
    M[:, lo_i] = res.M[ks, lo_i][None]
    hips = np.repeat(res.hips[ks][None], n, axis=0)
    if smooth:
        Ms = mocap.smooth(M[:, up], smooth)
        for k in range(len(Ms)):
            for j in range(Ms.shape[1]):
                u_, _, vt = np.linalg.svd(Ms[k, j]); Ms[k, j] = u_ @ vt
        M[:, up] = Ms
    rU.M = M; rU.hips = hips; rU.frames = (start_frame, start_frame + n - 1)
    shot34.clamp_wrists(rU); mocap.write_action(T, rU.M, rU.hips, start_frame, rU.action.name)
    rU.floor_z = floor_z; mocap.fix_floor(arm, rU, tol=0.002)
    s10lib.upright(arm, range(rU.frames[0], rU.frames[1] + 1))
    return arm, ms, ex, rU

class SitActor(Actor):
    def __init__(self, role, items, f0, at, heading, floor_z=0.0, **kw):
        self.a, self.ms, self.ex, self.res = person_sit_masked(role, items, f0, at, heading, floor_z, **kw)
        print('SITACTOR', role, 'frames', self.res.frames)
        self.f0 = f0; self.reqs = []; self.role = role; self.nods = []; self._P = None

COUCH = ('LR_Object_7', 'LR_Object_30', 'LR_Object_19')     # sofa frame, cushions, pillows (back wall, faces -Y, seat top ~0.65)
def lower_couch(dz):
    for nm in COUCH:
        o = bpy.data.objects.get(nm)
        if o:                                   # world-space (the set's holder is scaled)
            bpy.context.view_layer.update(); M = o.matrix_world.copy(); M.translation.z -= dz; o.matrix_world = M
