"""iq30 scenes 12-15 animals (all from assets/animals, CC BY):
  dog    = animals/german_shepherd/German_Shepherd.usdz. The USD importer of Blender 4.2 recovers the skinned
           skeleton (39 bones) that the asset note says is missing - we keep it, rename the bones to dog anatomy,
           and re-attach the 3 unskinned mouth parts (teeth/tongue) to the head/jaw bones (they import in another
           frame and float next to the dog). Legs get IK (paws planted), so poses are posed like a real dog:
           stand, sit, ears up, head turn, slow blink (eyelid = head mesh scale is not possible -> blink skipped).
  crow   = animals/low_poly_crow (static mesh) -> we build a 6-bone rig (body, head, tail, wing L/R, legs) with
           weights by region; wings fold for perching, flap for flight.
  raccoon= animals/low_poly_raccoon_run (62-bone rig + run clip) -> run clip for travel, hand poses for standing
           up on the hind legs and using the front paws (real raccoons stand and use their hands).
  cow    = animals/cow (static OBJ) -> 11-bone rig (spine, neck, head, tail, 4 legs) for a slow walk.
  horse  = animals/horse (rigged glb, own clip) -> standing idle part of its clip.
"""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
A = REPO + '/assets/animals/'

def _new(fn):
    b = set(bpy.data.objects); fn(); return [o for o in bpy.data.objects if o not in b]

def _tex_mat(name, img_path, rough=0.9, normal=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(img_path, check_existing=True); t.interpolation = 'Closest'
    nt.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = 0.15
    return m

def _bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get(); P = []
    for o in objs:
        if o.type != 'MESH': continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
        M = np.array(e.matrix_world); P.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); e.to_mesh_clear()
    P = np.concatenate(P); return P.min(0), P.max(0)

# ------------------------------------------------------------------ pose helpers (any rig)
def rot_bone(arm, name, axis, deg):
    """rotate pose bone `name` by deg about an ARMATURE-space axis (through its head); keeps children attached."""
    pb = arm.pose.bones[name]; bpy.context.view_layer.update()
    M = pb.matrix.copy(); R = Matrix.Rotation(math.radians(deg), 4, Vector(axis).normalized())
    h = M.translation.copy(); N = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ M
    pb.matrix = N; bpy.context.view_layer.update()

def key_pose(arm, f, bones=None):
    for pb in arm.pose.bones:
        if bones and pb.name not in bones: continue
        pb.rotation_mode = 'QUATERNION'
        pb.keyframe_insert('rotation_quaternion', frame=f); pb.keyframe_insert('location', frame=f)

def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

# ------------------------------------------------------------------ German shepherd
DOG_BONES = {'n16': 'pelvis', 'n17': 'tail1', 'n18': 'tail2', 'n19': 'tail3', 'n20': 'tail4',
             'n21': 'spine1', 'n22': 'spine2', 'n23': 'spine3', 'n24': 'chest', 'n25': 'neck1', 'n26': 'neck2',
             'n27': 'head', 'n32': 'ear_L', 'n33': 'ear_L2', 'n34': 'ear_R', 'n35': 'ear_R2', 'n36': 'jaw',
             'n41': 'scap_R', 'n42': 'humerus_R', 'n43': 'forearm_R', 'n44': 'fpaw_R', 'n45': 'ftoe_R',
             'n46': 'scap_L', 'n47': 'humerus_L', 'n48': 'forearm_L', 'n49': 'fpaw_L', 'n50': 'ftoe_L',
             'n51': 'breast_R', 'n52': 'breast_L', 'n53': 'belly1', 'n54': 'belly2',
             'n55': 'thigh_R', 'n56': 'shin_R', 'n57': 'hock_R', 'n58': 'hpaw_R',
             'n59': 'thigh_L', 'n60': 'shin_L', 'n61': 'hock_L', 'n62': 'hpaw_L'}
DOG_SCALE = 0.0088          # import units -> metres: withers ~0.62 m, head top ~0.88 m (adult male GSD)

def load_dog(name='DOG', loc=(0, 0, 0), heading=0.0, hair=True):
    """returns (root, arm, meshes). Dog faces root -Y... no: faces +Y of the root, heading rotates about Z (deg)."""
    objs = _new(lambda: bpy.ops.wm.usd_import(filepath=A + 'german_shepherd/German_Shepherd.usdz'))
    arm = [o for o in objs if o.type == 'ARMATURE'][0]; arm.name = name + '_rig'
    for b in arm.data.bones:
        if b.name in DOG_BONES: b.name = DOG_BONES[b.name]
    bpy.context.view_layer.update()
    # mouth parts: empties frame -> skeleton frame (rot +90 deg about Z, then offset), then bone-parent
    fix = Matrix.Translation((9.0, -0.7, -6.45)) @ Matrix.Rotation(math.radians(90), 4, 'Z')
    parts = {'Object_5': 'head', 'Object_6': 'head', 'Object_7': 'jaw'}
    meshes = []
    for o in objs:
        if o.type != 'MESH': continue
        if o.name in parts:
            W = fix @ o.matrix_world.copy(); o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = parts[o.name]
            bpy.context.view_layer.update(); o.matrix_world = W
        o.name = name + '_' + o.name; meshes.append(o)
        for s in o.material_slots:
            m = s.material
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'TEX_IMAGE': n.interpolation = 'Closest'
                    if n.type == 'UVMAP': n.uv_map = o.data.uv_layers[0].name if o.data.uv_layers else ''
    if not hair:
        for o in meshes:
            if any('hair' in (s.material.name if s.material else '') for s in o.material_slots): o.hide_render = True
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    tops = [o for o in objs if o.parent is None]
    for o in tops: o.parent = root
    bpy.context.view_layer.update()
    lo, hi = _bbox([m for m in meshes if not m.name.endswith(('Object_5', 'Object_6', 'Object_7'))])
    # centre the body over the root origin, paws on z=0, dog faces +Y
    root.scale = (DOG_SCALE,) * 3
    root.location = Vector((-8.6 * DOG_SCALE, -10.0 * DOG_SCALE, -lo[2] * DOG_SCALE))
    bpy.context.view_layer.update()
    holder = bpy.data.objects.new(name + '_place', None); bpy.context.scene.collection.objects.link(holder)
    root.parent = holder; holder.location = loc; holder.rotation_euler.z = math.radians(heading)
    bpy.context.view_layer.update()
    arm['kind'] = 'dog'
    return holder, arm, meshes

def dog_ik(arm):
    """IK on the 4 legs (paws planted at their rest spots in world space). Returns {leg: target empty}."""
    bpy.context.view_layer.update(); tg = {}
    for leg, bone, n in (('fR', 'fpaw_R', 3), ('fL', 'fpaw_L', 3), ('hR', 'hock_R', 3), ('hL', 'hock_L', 3)):
        pb = arm.pose.bones[bone]
        e = bpy.data.objects.new(arm.name + '_ik_' + leg, None); bpy.context.scene.collection.objects.link(e)
        e.empty_display_size = 0.03; e.location = arm.matrix_world @ pb.tail
        c = pb.constraints.new('IK'); c.target = e; c.chain_count = n; c.use_tail = True
        tg[leg] = e
    bpy.context.view_layer.update()
    return tg

def dog_axes(arm):
    """armature-space unit axes of the dog: X = to the dog's left, Y = forward, Z = up (from the rest bones)."""
    b = arm.data.bones; fwd = (b['head'].head_local - b['pelvis'].head_local); fwd.z = 0
    up = (b['chest'].head_local - b['fpaw_L'].tail_local)
    f = fwd.normalized(); u = (up - f * up.dot(f)).normalized(); l = u.cross(f).normalized()
    return l, f, u

def dog_rot(arm, bone, axis, deg):
    """rotate about a dog axis: 'pitch' (nose up = +), 'yaw' (turn left = +), 'roll'."""
    l, f, u = dog_axes(arm); ax = {'pitch': -l, 'yaw': u, 'roll': f}[axis]
    rot_bone(arm, bone, ax, deg)

def dog_sit(arm, amt=1.0):
    """sit (reference: a sitting GSD): front legs straight and vertical, chest up, torso ~40 deg nose-up, rump down
    on the haunches, hind legs folded (hind IK keeps the hind paws planted), head level.
    The body pitches about the SHOULDER joint; the shoulder blades counter-rotate so the front legs stay vertical."""
    for bn in ('fpaw_R', 'fpaw_L'):
        for c in arm.pose.bones[bn].constraints:
            if c.type == 'IK': c.mute = True
    bpy.context.view_layer.update(); c0 = arm.pose.bones['scap_L'].head.copy()
    dog_rot(arm, 'pelvis', 'pitch', 46 * amt)
    c1 = arm.pose.bones['scap_L'].head.copy(); pb = arm.pose.bones['pelvis']
    M = pb.matrix.copy(); M.translation += (c0 - c1); pb.matrix = M
    bpy.context.view_layer.update()
    for sd in ('L', 'R'): dog_rot(arm, 'scap_' + sd, 'pitch', -46 * amt)
    dog_rot(arm, 'neck1', 'pitch', -30 * amt); dog_rot(arm, 'head', 'pitch', -16 * amt)
    dog_rot(arm, 'tail1', 'pitch', -35 * amt)
    # hind paws tuck forward under the haunches (they slide only while sitting down)
    l, f, u = dog_axes(arm); fw = (arm.matrix_world.to_3x3() @ f); fw.z = 0; fw.normalize()
    for leg in ('hR', 'hL'):
        e = bpy.data.objects.get(arm.name + '_ik_' + leg)
        if e is not None:
            if '_rest' not in e: e['_rest'] = list(e.location)
            e.location = Vector(e['_rest']) + fw * 0.2 * amt
    bpy.context.view_layer.update()

# ------------------------------------------------------------------ crow (static mesh -> built rig)
CROW_SCALE = 0.058

def load_crow(name='CROW', loc=(0, 0, 0), heading=0.0):
    objs = _new(lambda: bpy.ops.import_scene.fbx(filepath=A + 'low_poly_crow/source/crowlow.fbx'))
    me = [o for o in objs if o.type == 'MESH'][0]; me.name = name
    me.data.materials.clear(); me.data.materials.append(_tex_mat('crow_mat', A + 'low_poly_crow/textures/crowlow_crow_AlbedoTransparency.png', 0.7))
    bpy.ops.object.select_all(action='DESELECT')
    # armature in the mesh's own (identity) frame; crow faces -Y, up +Z
    ad = bpy.data.armatures.new(name + '_arm'); arm = bpy.data.objects.new(name + '_rig', ad)
    bpy.context.scene.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    def eb(n, h, t, par=None):
        b = ad.edit_bones.new(n); b.head = h; b.tail = t
        if par: b.parent = ad.edit_bones[par]
        return b
    eb('body', (0, 0.6, -0.6), (0, -0.9, 0.7))
    eb('head', (0, -1.3, 1.0), (0, -3.0, 1.7), 'body')
    eb('tail', (0, 1.4, -0.3), (0, 4.6, -0.9), 'body')
    eb('wing_L', (0.62, -0.6, 1.1), (2.7, 1.6, -0.6), 'body')
    eb('wing_R', (-0.62, -0.6, 1.1), (-2.7, 1.6, -0.6), 'body')
    eb('legs', (0, -0.4, -1.1), (0, -0.4, -2.3), 'body')
    bpy.ops.object.mode_set(mode='OBJECT')
    co = np.array([v.co[:] for v in me.data.vertices])
    def ramp(x, a, b): return np.clip((x - a) / (b - a), 0, 1)
    wL = ramp(co[:, 0], 0.5, 0.75); wR = ramp(-co[:, 0], 0.5, 0.75)
    core = 1 - np.maximum(wL, wR)
    wh = ramp(-co[:, 1], 1.2, 1.7) * core; wt = ramp(co[:, 1], 1.0, 1.6) * core
    wl = ramp(-co[:, 2], 1.5, 1.8) * core * (1 - wh) * (1 - wt)
    wb = np.clip(core - wh - wt - wl, 0, 1)
    for n, w in (('body', wb), ('head', wh), ('tail', wt), ('wing_L', wL), ('wing_R', wR), ('legs', wl)):
        g = me.vertex_groups.new(name=n)
        for i, x in enumerate(w):
            if x > 0.001: g.add([i], float(x), 'REPLACE')
    me.parent = arm; md = me.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    for p in me.data.polygons: p.use_smooth = False
    arm.scale = (CROW_SCALE,) * 3
    bpy.context.view_layer.update()
    # feet on z=0 of the holder
    holder = bpy.data.objects.new(name + '_place', None); bpy.context.scene.collection.objects.link(holder)
    arm.parent = holder; arm.location = (0, 0, 2.26 * CROW_SCALE)
    holder.location = loc; holder.rotation_euler.z = math.radians(heading)
    bpy.context.view_layer.update()
    arm['kind'] = 'crow'
    return holder, arm, [me]

def crow_wings(arm, fold):
    """fold 1 = wings tucked against the body (perched); 0 = model pose (half open); -1 = fully spread up
    (top of a flap). Rotation about the body's long axis (Y) + sweep back."""
    for s, sg in (('wing_L', 1), ('wing_R', -1)):
        pb = arm.pose.bones[s]; pb.rotation_mode = 'XYZ'
        if fold >= 0:
            pb.rotation_euler = (0.0, math.radians(-sg * 10 * fold), math.radians(sg * 38 * fold))
        else:
            pb.rotation_euler = (0.0, math.radians(sg * 55 * -fold), 0.0)
    bpy.context.view_layer.update()

# ------------------------------------------------------------------ raccoon
RACC_SCALE = 1.0      # model already in metres: 0.46 m tall at the shoulder in the run pose, ~1.2 m with tail

def load_raccoon(name='RACCOON', loc=(0, 0, 0), heading=0.0):
    objs = _new(lambda: bpy.ops.import_scene.fbx(filepath=A + 'low_poly_raccoon_run/source/Lowpoly_Racoon_Animated_01.fbx'))
    me = [o for o in objs if o.type == 'MESH'][0]; arm = [o for o in objs if o.type == 'ARMATURE'][0]
    me.name = name; arm.name = name + '_rig'
    me.data.materials.clear(); me.data.materials.append(_tex_mat('racc_mat', A + 'low_poly_raccoon_run/textures/LowpolyRacoon_Albedo.png', 0.85))
    for p in me.data.polygons: p.use_smooth = False
    holder = bpy.data.objects.new(name + '_place', None); bpy.context.scene.collection.objects.link(holder)
    arm.parent = holder; holder.location = loc; holder.rotation_euler.z = math.radians(heading)
    arm['kind'] = 'raccoon'; arm['run_action'] = arm.animation_data.action.name if arm.animation_data and arm.animation_data.action else ''
    bpy.context.view_layer.update()
    return holder, arm, [me]

def racc_static(arm):
    """drop the run clip so the rig can be posed by hand (reference: raccoons rear up on their hind legs,
    body near vertical, hind legs crouched, front paws held up in front of the chest like hands)."""
    if arm.animation_data: arm.animation_data.action = None
    reset_pose(arm)

def racc_ground(arm, holder_z=0.0):
    """lift/lower the Root so the lowest foot vertex touches z=holder_z."""
    me = [c for c in arm.children if c.type == 'MESH']
    lo, hi = _bbox(me); pb = arm.pose.bones['Root']; M = pb.matrix.copy()
    M.translation.z -= (lo[2] - holder_z) / max(arm.matrix_world.to_scale()[2], 1e-6); pb.matrix = M
    bpy.context.view_layer.update()

def racc_stand(arm, amt=1.0, paws_up=0.0):
    """rear up: spine tips back ~70 deg about the hips, hind legs fold into a crouch (feet flat),
    front legs hang/hold in front of the chest; paws_up 0..1 raises the front paws (lifting a lid / pushing a door)."""
    X = Vector((1, 0, 0))
    rot_bone(arm, 'spine_00', X, -68 * amt)
    for sd in ('L', 'R'):
        rot_bone(arm, 'thigh_' + sd, X, 68 * amt - 25 * amt)     # thighs forward (crouch)
        rot_bone(arm, 'shin_' + sd, X, 40 * amt)
        rot_bone(arm, 'foot_00_' + sd, X, -15 * amt)
        rot_bone(arm, 'front_thigh_' + sd, X, (55 - 80 * paws_up) * amt)
        rot_bone(arm, 'front_shin_' + sd, X, (-35 + 20 * paws_up) * amt)
    rot_bone(arm, 'neck', X, 45 * amt); rot_bone(arm, 'head', X, 15 * amt)
    rot_bone(arm, 'tail_00', X, 50 * amt); rot_bone(arm, 'tail_02', X, 20 * amt)
    racc_ground(arm)

# ------------------------------------------------------------------ cow
COW_H = 1.45    # m at the withers

def load_cow(name='COW', loc=(0, 0, 0), heading=0.0):
    objs = _new(lambda: bpy.ops.wm.obj_import(filepath=A + 'cow/source/cow/cow.obj'))
    me = [o for o in objs if o.type == 'MESH'][0]; me.name = name
    me.data.materials.clear(); me.data.materials.append(_tex_mat('cow_mat', A + 'cow/textures/Cow_tornado_cow_material_BaseColor.png', 0.85))
    bpy.context.view_layer.objects.active = me; me.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    co = np.array([v.co[:] for v in me.data.vertices]); lo, hi = co.min(0), co.max(0)
    print('COW bbox', lo.round(2), hi.round(2))
    holder = bpy.data.objects.new(name + '_place', None); bpy.context.scene.collection.objects.link(holder)
    s = 1.55 / (hi[2] - lo[2])                       # top of the head ~1.55 m
    me.parent = holder; me.scale = (s,) * 3; me.location = (0, 0, -lo[2] * s)
    holder.location = loc; holder.rotation_euler.z = math.radians(heading)
    bpy.context.view_layer.update()
    return holder, None, [me]

# ------------------------------------------------------------------ horse
def load_horse(name='HORSE', loc=(0, 0, 0), heading=0.0, frame=0):
    objs = _new(lambda: bpy.ops.import_scene.gltf(filepath=A + 'horse/source/horse.glb'))
    arm = [o for o in objs if o.type == 'ARMATURE'][0]; arm.name = name + '_rig'
    ms = [o for o in objs if o.type == 'MESH' and o.name != 'Icosphere']
    for o in objs:
        if o.name.startswith('Icosphere'): o.hide_render = True; o.hide_viewport = True
    for o in ms:
        o.name = name + '_' + o.name
        for s in o.material_slots:
            for n in s.material.node_tree.nodes:
                if n.type == 'TEX_IMAGE': n.interpolation = 'Closest'
    top = [o for o in objs if o.parent is None]
    holder = bpy.data.objects.new(name + '_place', None); bpy.context.scene.collection.objects.link(holder)
    for o in top: o.parent = holder
    bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
    lo, hi = _bbox(ms)
    for o in top: o.location.z -= lo[2]
    holder.location = loc; holder.rotation_euler.z = math.radians(heading)
    bpy.context.view_layer.update()
    return holder, arm, ms
