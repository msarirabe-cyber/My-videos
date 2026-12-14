"""The red-haired woman's phone (a prop: a rounded slab, fine to build in code) held in her LEFT hand, screen toward her
face; her left fingers curl round its edge until they touch it (no finger goes into the phone), and her left thumb
taps the big red button on "subscribed", which then turns grey. Screen pictures: om_phone_screens.py (no words)."""
import bpy, math, bmesh
from mathutils import Vector, Matrix
import om_common as C

PW, PH, PD = 0.072, 0.150, 0.0085          # phone width, height, depth (m)
BUTTON_UV = (0.5, 1 - 935 / 1500)          # centre of the button on the screen picture
TEX = C.REPO + 'one_in_a_million_short/textures/'


def make_phone(name='phone'):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(PW, PH, PD), verts=bm.verts)
    bm.to_mesh(me); bm.free()
    ob = C.link(bpy.data.objects.new(name, me))
    bv = ob.modifiers.new('round', 'BEVEL'); bv.width = 0.0035; bv.segments = 4; bv.limit_method = 'ANGLE'
    body = bpy.data.materials.new('phone_body'); body.use_nodes = True
    b = body.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.02, 0.02, 0.025, 1)
    b.inputs['Roughness'].default_value = 0.3; b.inputs['Metallic'].default_value = 0.6
    ob.data.materials.append(body)
    # the screen: a thin plane just above the front face (+Z), inset from the edges
    sm = bpy.data.meshes.new(name + '_screen'); w, h = PW / 2 - 0.0035, PH / 2 - 0.006
    sm.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)])
    uv = sm.uv_layers.new()
    for i, (u, v) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = (u, v)
    scr = C.link(bpy.data.objects.new(name + '_screen', sm)); scr.parent = ob; scr.location = (0, 0, PD / 2 + 0.0004)
    m = bpy.data.materials.new('phone_screen'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    t1 = N.new('ShaderNodeTexImage'); t1.image = bpy.data.images.load(TEX + 'phone_screen_red.png', check_existing=True)
    t2 = N.new('ShaderNodeTexImage'); t2.image = bpy.data.images.load(TEX + 'phone_screen_grey.png', check_existing=True)
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.name = 'tapped'
    L.new(t1.outputs['Color'], mix.inputs['A']); L.new(t2.outputs['Color'], mix.inputs['B'])
    L.new(mix.outputs['Result'], em.inputs['Color']); L.new(em.outputs[0], out.inputs[0])
    scr.data.materials.append(m)
    return ob, scr, m


def button_world(phone):
    u, v = BUTTON_UV; w, h = PW / 2 - 0.0035, PH / 2 - 0.006
    return phone.matrix_world @ Vector(((u * 2 - 1) * w, (v * 2 - 1) * h, PD / 2 + 0.001))


def _hand_frame(arm, side='Left'):
    pb = arm.pose.bones; W = arm.matrix_world
    h = W @ pb[f'{side}Hand'].head
    mid = W @ pb[f'{side}HandMiddle1'].head; ind = W @ pb[f'{side}HandIndex1'].head; pin = W @ pb[f'{side}HandPinky1'].head
    fwd = (mid - h).normalized()                     # wrist -> knuckles
    across = (ind - pin).normalized()                # pinky -> index
    nrm = fwd.cross(across).normalized()             # palm normal (sign checked by test render: PALM_SIGN)
    return h, fwd, across, nrm


PALM_SIGN = 1.0
CURL_SIGN = -1.0


def _palm_skin(arm, side, frame, fwd_range=(0.0, 0.2)):
    """how far the hand's skin reaches out along the palm normal, over the part of the hand under the phone"""
    h, fwd, across, nrm = _hand_frame(arm, side); nrm = nrm * PALM_SIGN
    best = 0.0
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in arm.children:
        if ob.type != 'MESH' or ob.hide_render: continue
        gi = {g.index for g in ob.vertex_groups if g.name.startswith(f'{side}Hand') and 'Thumb' not in g.name}
        if not gi: continue
        mine = {v.index for v in ob.data.vertices if sum(g.weight for g in v.groups if g.group in gi) > 0.5}
        ev = ob.evaluated_get(dg); me = ev.to_mesh(); M = ob.matrix_world
        for v in me.vertices:
            if v.index not in mine: continue
            p = M @ v.co; d = p - h
            a = d.dot(fwd); c = d.dot(across)
            if fwd_range[0] < a < fwd_range[1] and abs(c) < PW / 2 + 0.01 and abs(d.dot(nrm)) < 0.06:
                best = max(best, d.dot(nrm))
        ev.to_mesh_clear()
    return best


def attach(arm, phone, frame, side='Left', along=0.095):
    """portrait phone lying in the palm: its long side along the hand (wrist -> fingers), screen facing out of the palm,
    its back just touching the highest skin of the palm and fingers under it; kept there with Child Of on the hand"""
    sc = bpy.context.scene; sc.frame_set(frame)
    h, fwd, across, nrm = _hand_frame(arm, side); nrm = nrm * PALM_SIGN
    lift = _palm_skin(arm, side, frame, (along - PH / 2, along + PH / 2))
    ctr = h + fwd * along + nrm * (lift + PD / 2 + 0.0015) - across * 0.006
    Yp = fwd - nrm * fwd.dot(nrm); Yp.normalize(); Xp = Yp.cross(nrm).normalized()
    M = Matrix((Xp, Yp, nrm)).transposed().to_4x4(); M.translation = ctr
    phone.matrix_world = M
    c = phone.constraints.new('CHILD_OF'); c.target = arm; c.subtarget = f'{side}Hand'
    bpy.context.view_layer.update()
    c.inverse_matrix = (arm.matrix_world @ arm.pose.bones[f'{side}Hand'].matrix).inverted()
    phone.matrix_world = M
    print('PHONE lift', round(lift, 4))
    return c


def _inside(phone, p, r):
    """within r of the phone, or anywhere in front of its screen (a finger must never lie over the screen)"""
    q = phone.matrix_world.inverted() @ p
    over = abs(q.x) < PW / 2 + r and abs(q.y) < PH / 2 + r
    return over and (abs(q.z) < PD / 2 + r or q.z > 0)


def grip(arm, phone, frame, side='Left', fingers=('Index', 'Middle', 'Ring', 'Pinky'), r=0.009, step=2.0, maxdeg=80):
    """curl each finger joint (base first) until the next joint or the tip would touch the phone; key the result.
    Fingers bend about the axis across the palm."""
    sc = bpy.context.scene; sc.frame_set(frame)
    pb = arm.pose.bones; W = arm.matrix_world
    _, fwd, across, nrm = _hand_frame(arm, side); nrm = nrm * PALM_SIGN
    done = {}
    for f in fingers:
        for j in (1, 2, 3):
            b = pb[f'{side}Hand{f}{j}']; b.rotation_mode = 'QUATERNION'
            ang = 0.0
            while ang < maxdeg:
                ax_w = across.normalized() * CURL_SIGN
                bm = W @ b.matrix
                # rotate this bone about its head by `step` degrees around the world axis that curls toward the palm side
                R = Matrix.Rotation(math.radians(step), 4, ax_w)
                hw = bm.translation
                new = Matrix.Translation(hw) @ R @ Matrix.Translation(-hw) @ bm
                b.matrix = W.inverted() @ new; bpy.context.view_layer.update()
                chain = [pb[f'{side}Hand{f}{k}'] for k in range(j, 4)]
                pts = [W @ c.tail for c in chain] + [W @ c.head for c in chain[1:]]
                if any(_inside(phone, p, r) for p in pts):
                    R = Matrix.Rotation(math.radians(-step), 4, ax_w)
                    bm = W @ b.matrix; hw = bm.translation
                    b.matrix = W.inverted() @ (Matrix.Translation(hw) @ R @ Matrix.Translation(-hw) @ bm)
                    bpy.context.view_layer.update(); break
                ang += step
            done[b.name] = ang
    return done


def key_fingers(arm, frames, side='Left', names=('Index', 'Middle', 'Ring', 'Pinky', 'Thumb')):
    q = {}
    for f in names:
        for j in (1, 2, 3):
            b = arm.pose.bones[f'{side}Hand{f}{j}']; q[b.name] = b.rotation_quaternion.copy()
    for fr in frames:
        for n, v in q.items():
            b = arm.pose.bones[n]; b.rotation_quaternion = v; b.keyframe_insert('rotation_quaternion', frame=fr)


def thumb_tap(arm, phone, t_frames, side='Left'):
    """thumb tip to the button and back: IK on the last thumb bone to an empty on the button, influence keyed.
    t_frames = (start, press, hold_end, back)"""
    tgt = C.link(bpy.data.objects.new('phone_button', None)); tgt.empty_display_size = 0.01
    tgt.parent = phone; tgt.matrix_parent_inverse = phone.matrix_world.inverted()
    bpy.context.view_layer.update()
    tgt.matrix_world = Matrix.Translation(button_world(phone) + phone.matrix_world.to_3x3() @ Vector((0, 0, 0.006)))
    ik = arm.pose.bones[f'{side}HandThumb3'].constraints.new('IK'); ik.target = tgt; ik.chain_count = 3; ik.use_tail = True
    ik.name = 'thumb_tap'
    a, b, c, d = t_frames
    for fr, v in ((a, 0.0), (b, 1.0), (c, 1.0), (d, 0.0)):
        ik.influence = v; ik.keyframe_insert('influence', frame=fr)
    return tgt, ik


def screen_switch(mat, frame):
    m = mat.node_tree.nodes['tapped']
    for fr, v in ((frame - 1, 0.0), (frame, 1.0)):
        m.inputs['Factor'].default_value = v; m.inputs['Factor'].keyframe_insert('default_value', frame=fr)


def straighten(arm, side, fingers=('Index', 'Middle', 'Ring', 'Pinky', 'Thumb')):
    """fingers back to rest, and the clip's finger keys removed so the grip set here is the one that plays"""
    act = arm.animation_data.action if arm.animation_data else None
    if act:
        for fc in list(act.fcurves):
            if any(f'"{side}Hand{f}' in fc.data_path for f in fingers): act.fcurves.remove(fc)
    for f in fingers:
        for j in (1, 2, 3):
            b = arm.pose.bones[f'{side}Hand{f}{j}']; b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()


def curl(arm, side, finger, degs, sign):
    """bend each joint of a finger by degs[j] about the world axis across the palm (toward the palm)"""
    W = arm.matrix_world
    for j, d in zip((1, 2, 3), degs):
        _, fwd, across, nrm = _hand_frame(arm, side)
        b = arm.pose.bones[f'{side}Hand{finger}{j}']; b.rotation_mode = 'QUATERNION'
        bm = W @ b.matrix; hw = bm.translation
        R = Matrix.Rotation(math.radians(d), 4, across * sign)
        b.matrix = W.inverted() @ (Matrix.Translation(hw) @ R @ Matrix.Translation(-hw) @ bm)
        bpy.context.view_layer.update()


def point_pose(arm, side='Right', sign=1.0):
    """index out (a little bent), the other fingers curled, thumb tucked: a hand about to tap"""
    straighten(arm, side)
    curl(arm, side, 'Index', (8, 12, 8), sign)
    for f in ('Middle', 'Ring', 'Pinky'):
        curl(arm, side, f, (70, 85, 50), sign)
    curl(arm, side, 'Thumb', (10, 25, 20), sign)


def index_tap(arm, phone, t_frames, side='Right'):
    """index fingertip onto the button and off again: IK (index, hand, forearm, upper arm) to an empty that hovers
    3 cm over the button and moves down onto it. t_frames = (reach, press, release, away)"""
    tgt = C.link(bpy.data.objects.new('phone_button', None)); tgt.empty_display_size = 0.01
    tgt.parent = phone; bpy.context.view_layer.update()
    u, v = BUTTON_UV; w, h = PW / 2 - 0.0035, PH / 2 - 0.006
    base = Vector(((u * 2 - 1) * w, (v * 2 - 1) * h, PD / 2))
    ik = arm.pose.bones[f'{side}HandIndex3'].constraints.new('IK'); ik.target = tgt; ik.chain_count = 6; ik.use_tail = True
    ik.name = 'index_tap'
    a, b, c, d = t_frames
    for fr, z in ((a, 0.035), (b - 3, 0.02), (b, 0.007), (c, 0.007), (c + 4, 0.03)):
        tgt.location = base + Vector((0, 0, z)); tgt.keyframe_insert('location', frame=fr)
    for fr, val in ((a - 8, 0.0), (a, 1.0), (c + 4, 1.0), (d, 0.0)):
        ik.influence = val; ik.keyframe_insert('influence', frame=fr)
    return tgt, ik
