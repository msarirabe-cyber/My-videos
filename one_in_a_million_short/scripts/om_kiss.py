"""Shot 9-10: Jake kisses his own elbow by twisting his arm in a way no human can (owner, Dec 14:
"Actually use human and twist his arm and put x not human").
Body: the owner's phone video (my_elbow_kiss) drives spine, neck, head and arms (UPPER mask) over a standing idle.
The right arm is then bent past what a person can do: the shoulder rolls forward and up, the upper arm swings across
so the ELBOW lands on his lips (one-bone IK to a marker that rides on the head), the forearm points up and out beside
his head, and the forearm and hand are twisted round so the palm faces out (the "twisted arm" look).
Constraint influences ramp in and out with the phone clip's timing. Lips pucker (Mouth_Pucker) while the elbow is there.
Nothing passes through: om_kiss.arm_face_gap() counts arm vertices inside the head. Skin under the shirt is hidden
(hide_under_shirt) so the hard bend can't push skin out through the sleeve. Measures the gap between the arm and the face every frame."""
import bpy, sys, math
from mathutils import Vector, Matrix
sys.path[:0] = ['/home/user/My-videos/one_in_a_million_short/scripts', '/home/user/My-videos/gorilla_short/scripts']
import mocap, mixseq

B = 'CC_Base_'
# rest-pose numbers for Jake at 1.78 m standing at the origin facing -Y (his right = -X)
LIPS = Vector((0.0, -0.052, 1.546))       # front of the lips
ELBOW_OFF = Vector((0.012, -0.050, -0.010))   # elbow joint sits this far in front of the lips (skin + sleeve thickness)
HAND_AT = Vector((-0.42, 0.02, 1.80))     # forearm points up and out to his right, in front of his right cheek and away
SHRUG_AT = Vector((-0.13, -0.05, 1.50))   # where the right shoulder rolls to (forward and up)
TWIST_DEG = 150.0                         # forearm roll: palm turned out


def KISS_BODY(name):
    """chest and both arms from the phone clip; the head stays from the standing idle (the clip's head rolls far onto
    the shoulder, which hides the face and the joke)"""
    return mixseq.UPPER(name) and name not in ('Neck', 'Head')


def _empty(name, size=0.03):
    e = bpy.data.objects.new(name, None); e.empty_display_size = size; bpy.context.scene.collection.objects.link(e); return e


def _bone_child(e, arm, bone):
    mw = e.matrix_world.copy(); e.parent = arm; e.parent_type = 'BONE'; e.parent_bone = bone
    bpy.context.view_layer.update(); e.matrix_world = mw


def markers(arm):
    """call with the armature in its REST pose at its final place"""
    bpy.context.view_layer.update()
    T = arm.matrix_world.translation.copy(); T.z = 0
    def W(p): return T + _yaw(arm) @ p
    lips = _empty(arm.name + '_lips'); lips.location = W(LIPS)
    el = _empty(arm.name + '_elbow_target'); el.location = W(LIPS + ELBOW_OFF)
    hd = _empty(arm.name + '_hand_target'); hd.location = W(HAND_AT)
    sh = _empty(arm.name + '_shrug_target'); sh.location = W(SHRUG_AT)
    bpy.context.view_layer.update()
    for e in (lips, el, hd): _bone_child(e, arm, B + 'Head')
    _bone_child(sh, arm, B + 'Spine02')
    return lips, el, hd, sh


def _yaw(arm):
    e = arm.matrix_world.to_euler(); return Matrix.Rotation(e.z, 3, 'Z')


def animate(arm, fps, pre, dur, kiss=(0.45, 1.0, 9.0, 9.5), meshes=()):
    """pre: seconds of standing before the clip starts (the shot's start, in the action's time); dur: clip seconds used.
    kiss: (start rise, elbow at lips, start lower, down) in clip time. Returns the mocap result."""
    A = mocap.Sequence(fps=fps); Bq = mocap.Sequence(fps=fps)
    items = []
    if pre > 0.05: items.append(('idle_still', dict(start=0.0, end=pre)))
    items.append(('my_elbow_kiss', dict(start=0.0, end=min(2.9, dur), blend=0.25 if pre > 0.05 else 0.0,
                                         hold=max(0.0, dur - 2.9))))    # the phone clip is 2.93 s long
    for clip, kw in items:      # same item timing on both (MixSeq needs it); the base is a standing idle throughout
        Bq.add(clip, **kw); kb = dict(kw); s0 = kb.pop('start'); e0 = kb.pop('end')
        A.add('idle_still', start=0.2 + s0, end=0.2 + e0, **kb)
    res = mocap.apply(arm, mixseq.MixSeq(A, Bq, KISS_BODY), start_frame=1, at=None, heading=None)
    mocap.fix_floor(arm, res, tol=0.008)
    return res


def rig(arm, fps, pre, kiss=(0.45, 1.0, 9.0, 9.5), meshes=()):
    """add the impossible-arm constraints (call after the armature is placed and animated; markers use the rest pose)"""
    act = arm.animation_data.action; arm.animation_data.action = None
    for pb in arm.pose.bones: pb.matrix_basis = Matrix()
    lips, el, hd, sh = markers(arm)
    arm.animation_data.action = act
    pb = arm.pose.bones
    cl = pb[B + 'R_Clavicle'].constraints.new('DAMPED_TRACK'); cl.target = sh; cl.name = 'kiss_shrug'
    # The lips are closer to his shoulder than his upper arm is long, so the elbow would go through his face. Instead the
    # upper arm squashes shorter and aims at the lips (Stretch To). The CC upper arm bone ends half way down the arm, so it
    # aims at the point half way between the shoulder joint and the elbow target.
    mid = _empty(arm.name + '_kiss_mid', 0.02)
    c1 = mid.constraints.new('COPY_LOCATION'); c1.target = arm; c1.subtarget = B + 'R_Clavicle'; c1.head_tail = 1.0
    c2 = mid.constraints.new('COPY_LOCATION'); c2.target = el; c2.influence = 0.5
    arm.data.bones[B + 'R_Forearm'].inherit_scale = 'NONE'     # only the upper arm squashes; forearm and hand keep size
    ik = pb[B + 'R_Upperarm'].constraints.new('STRETCH_TO'); ik.target = mid; ik.name = 'kiss_ik'
    ik.volume = 'NO_VOLUME'; ik.keep_axis = 'PLANE_X'
    ik.rest_length = arm.data.bones[B + 'R_Upperarm'].length
    fd = pb[B + 'R_Forearm'].constraints.new('DAMPED_TRACK'); fd.target = hd; fd.name = 'kiss_fold'
    tw = []
    for n, share in ((B + 'R_ForearmTwist01', 0.55), (B + 'R_Hand', 0.45)):
        if n in pb:
            c = pb[n].constraints.new('TRANSFORM'); c.name = 'kiss_twist'
            c.target = arm; c.subtarget = B + 'Hip'; c.map_from = 'LOCATION'; c.owner_space = 'LOCAL'; c.target_space = 'LOCAL'
            c.from_min_x = -1; c.from_max_x = 1
            c.map_to = 'ROTATION'; c.map_to_y_from = 'X'; c.mix_mode_rot = 'AFTER'
            c.to_min_y_rot = math.radians(TWIST_DEG * share); c.to_max_y_rot = math.radians(TWIST_DEG * share)
            c.from_min_x = -100; c.from_max_x = 100
            tw.append(c)
    def F(t): return int(round((pre + t) * fps)) + 1
    k0, k1, k2, k3 = kiss
    for c, sc in ((cl, 0.55), (ik, 1.0), (fd, 1.0)) + tuple((c, 1.0) for c in tw):
        for t, v in ((k0, 0.0), (k1, sc), (k2, sc), (k3, 0.0)):
            c.influence = v; c.keyframe_insert('influence', frame=F(t))
    for fc in arm.animation_data.action.fcurves:
        if 'constraints' in fc.data_path:
            for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'
    # pucker while the elbow is on the lips
    body = [m for m in meshes if m.data.shape_keys and 'Mouth_Pucker' in m.data.shape_keys.key_blocks]
    for m in body:
        kb = m.data.shape_keys.key_blocks
        for name, peak in (('Mouth_Pucker', 0.85), ('Eye_Squint_L', 0.5), ('Eye_Squint_R', 0.5)):
            if name not in kb: continue
            for t, v in ((k0 + 0.25, 0.0), (k1, peak), (k2, peak), (k3, 0.0)):
                kb[name].value = v; kb[name].keyframe_insert('value', frame=F(t))
    return dict(lips=lips, elbow=el, hand=hd, shrug=sh, mid=mid)


def hide_under_shirt(meshes, tol=0.03):
    """hide body skin that the shirt covers (so a hard bend can't push skin out through the sleeve or shoulder)"""
    import bmesh
    from mathutils.bvhtree import BVHTree
    body = next(m for m in meshes if m.name.startswith(B + 'Body'))
    shirt = next((m for m in meshes if 'Shirt' in m.name), None)
    if shirt is None: return 0
    dg = bpy.context.evaluated_depsgraph_get()
    se = shirt.evaluated_get(dg); sm = se.to_mesh(); bm = bmesh.new(); bm.from_mesh(sm); bm.transform(se.matrix_world)
    bvh = BVHTree.FromBMesh(bm); bm.free(); se.to_mesh_clear()
    g = {vg.index: vg.name for vg in body.vertex_groups}
    keep = ('Hand', 'Finger', 'Thumb', 'Index', 'Mid', 'Ring', 'Pinky', 'Head', 'Neck', 'Jaw', 'Eye', 'Tongue', 'Teeth',
            'Thigh', 'Calf', 'Foot', 'Toe', 'Knee')
    mw = body.matrix_world; hid = []
    arm = next((md.object for md in body.modifiers if md.type == 'ARMATURE' and md.object), None)
    nb = arm.data.bones.get(B + 'NeckTwist01') if arm else None
    neck = (arm.matrix_world @ nb.head_local) if nb else None
    for v in body.data.vertices:
        top = max(v.groups, key=lambda ge: ge.weight, default=None)
        if top is None or any(k in g.get(top.group, '') for k in keep): continue
        p = mw @ v.co
        # the chest in the open collar stays (hiding it left a black hole inside the collar)
        if neck is not None and 'Spine' in g.get(top.group, '') and (p - neck).length < 0.24 and p.z > neck.z - 0.24: continue
        loc, nrm, _, d = bvh.find_nearest(p, tol)
        if loc is not None and (p - loc).dot(nrm) < 0.002: hid.append(v.index)
    vg = body.vertex_groups.get('OM_under_shirt') or body.vertex_groups.new(name='OM_under_shirt')
    vg.add(hid, 1.0, 'REPLACE')
    md = body.modifiers.new('OM_hide_under_shirt', 'MASK'); md.vertex_group = vg.name; md.invert_vertex_group = True
    md.threshold = 0.5
    while body.modifiers[0] != md and body.modifiers.find(md.name) > body.modifiers.find('Armature') + 1:
        bpy.ops.object.modifier_move_up({'object': body}, modifier=md.name)
    return len(hid)


def arm_face_gap(arm, meshes, frame):
    """smallest distance (m) from the right arm (skin or sleeve) to the head, and how many arm vertices are INSIDE the head
    (inside = odd number of hits on rays in 5 directions, for at least 4 of them)"""
    from mathutils.bvhtree import BVHTree
    bpy.context.scene.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    body = next(m for m in meshes if m.name.startswith(B + 'Body'))
    HEADG = {B + n for n in ('Head', 'JawRoot', 'NeckTwist01', 'NeckTwist02', 'FacialBone', 'L_Eye', 'R_Eye')}
    ARMG = {B + n for n in ('R_Upperarm', 'R_Forearm', 'R_ElbowShareBone', 'R_UpperarmTwist01', 'R_ForearmTwist01',
                            'R_Hand')}
    def parts(ob, groups):
        g = {vg.index: vg.name for vg in ob.vertex_groups}
        out = set()
        for v in ob.data.vertices:
            top = max(v.groups, key=lambda ge: ge.weight, default=None)
            if top is not None and g.get(top.group, '') in groups: out.add(v.index)
        return out
    def world_verts(ob):
        e = ob.evaluated_get(dg); me = e.to_mesh()
        co = [e.matrix_world @ v.co for v in me.vertices]; polys = [tuple(p.vertices) for p in me.polygons]
        e.to_mesh_clear(); return co, polys
    bco, bpolys = world_verts(body)
    hv = parts(body, HEADG)
    hp = [f for f in bpolys if all(i in hv for i in f)]
    bvh = BVHTree.FromPolygons(bco, hp, all_triangles=False)
    pts = [bco[i] for i in parts(body, ARMG)]
    shirt = next((m for m in meshes if 'Shirt' in m.name), None)
    if shirt is not None:
        sco, _ = world_verts(shirt); pts += [sco[i] for i in parts(shirt, ARMG)]
    dirs = [Vector(d) for d in ((0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))]
    gap, inside = 9.0, 0
    for p in pts:
        loc, _, _, d = bvh.find_nearest(p, 0.3)
        if loc is not None: gap = min(gap, d)
        if loc is None or d > 0.15: continue
        odd = 0
        for dv in dirs:
            n, o = 0, p.copy()
            for _ in range(12):
                hit = bvh.ray_cast(o, dv, 0.5)
                if hit[0] is None: break
                n += 1; o = hit[0] + dv * 1e-4
            odd += n % 2
        if odd >= 4: inside += 1
    return gap, inside
