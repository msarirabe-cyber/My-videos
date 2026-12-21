"""Segment E (89.6-105.5 s, beats 12-13): the hospital room, then the push into the photo that becomes Bokito behind
his glass. usage:  python seg_E.py -- stills [RES=960x540] | frames f0 f1 outdir | scan"""
import bpy, sys, os, math, json
from mathutils import Vector, Matrix
R = '/home/user/My-videos/'
sys.path[:0] = [R + 'bokito_video/scripts', R + 'bokito_video/scripts/sets', R + 'bokito_video/facecap', R + 'mocap']
import bk_cast as C, bk_cam, bk_poses, mocap, apply_face as AF
FPS = 30
def fr(t): return 1 + int(round(t * FPS))
T0, T1 = 89.6, 105.5
FC = '/mnt/project-files/bokito_video/facecap_json/20261220_%s.json'
OUT = '/mnt/project-files/bokito_video/'


def tint_patient_top(c, col=(0.55, 0.68, 0.80)):
    """her brown leather jacket becomes a pale hospital-blue top: brown, dark texels of the BODY texture are recoloured
    (keeping their light/dark so folds stay); skin, hair, jeans untouched"""
    for o in c['ms']:
        for sl in o.material_slots:
            m = sl.material
            if not m or not m.use_nodes or 'body' not in m.name.lower(): continue
            nt = m.node_tree; bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not bs or not bs.inputs['Base Color'].links: continue
            src = bs.inputs['Base Color'].links[0].from_socket
            hsv = nt.nodes.new('ShaderNodeSeparateColor'); hsv.mode = 'HSV'; nt.links.new(src, hsv.inputs[0])
            def mth(op, a, b=None, clamp=True):
                n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
                for k, v in enumerate((a, b)):
                    if v is None: continue
                    if isinstance(v, (int, float)): n.inputs[k].default_value = v
                    else: nt.links.new(v, n.inputs[k])
                return n.outputs[0]
            hue_ok = mth('MULTIPLY', mth('GREATER_THAN', hsv.outputs[0], 0.015), mth('LESS_THAN', hsv.outputs[0], 0.12))
            sat_ok = mth('GREATER_THAN', hsv.outputs[1], 0.22)
            val_ok = mth('LESS_THAN', hsv.outputs[2], 0.42)
            mask = mth('MULTIPLY', mth('MULTIPLY', hue_ok, sat_ok), val_ok)
            shade = mth('MULTIPLY', mth('POWER', hsv.outputs[2], 0.6, False), 2.2)
            tintc = nt.nodes.new('ShaderNodeMix'); tintc.data_type = 'RGBA'; tintc.blend_type = 'MULTIPLY'
            tintc.inputs[0].default_value = 1.0; tintc.inputs[6].default_value = (*col, 1)
            nt.links.new(shade, tintc.inputs[7])
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
            nt.links.new(mask, mx.inputs[0]); nt.links.new(src, mx.inputs[6]); nt.links.new(tintc.outputs[2], mx.inputs[7])
            nt.links.new(mx.outputs[2], bs.inputs['Base Color'])
            if bs.inputs.get('Roughness') and not bs.inputs['Roughness'].links: bs.inputs['Roughness'].default_value = 0.8


def arm_cast(c, side='Right'):
    """white plaster cast on her forearm (wrist to just below the elbow), parented to the forearm bone"""
    import bmesh
    arm = c['arm']; pb = next(b for b in arm.pose.bones if b.name.split(':')[-1] == side + 'ForeArm')
    L = pb.bone.length * 0.78
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.042, radius2=0.034, depth=L)
    me = bpy.data.meshes.new('arm_cast'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('arm_cast', me); bpy.context.scene.collection.objects.link(o)
    # cone is along Z centred; bone's Y axis runs head->tail: rotate Z->Y and move to the middle of the forearm
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = pb.name
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = Matrix.Translation((0, -pb.bone.length + 0.12 * pb.bone.length + L / 2, 0)) @ Matrix.Rotation(math.radians(-90), 4, 'X')
    sub = o.modifiers.new('s', 'SUBSURF'); sub.levels = 1
    for p in me.polygons: p.use_smooth = True
    m = bpy.data.materials.new('plaster_cast'); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0.86, 0.86, 0.84, 1); bs.inputs['Roughness'].default_value = 0.9
    me.materials.append(m)
    return o


def microphone(name):
    """a handheld news microphone: black handle, dark mesh grille ball, coloured cube flag (no text)"""
    import bmesh
    parts = []
    def add(bmfun, mat, nm):
        bm = bmesh.new(); bmfun(bm); me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
        for p in me.polygons: p.use_smooth = True
        parts.append(o); return o
    def mt(nm, col, rough, metal=0.0):
        m = bpy.data.materials.new(nm); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal
        return m
    handle = add(lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.016, radius2=0.021, depth=0.19), mt(name + '_h', (0.02, 0.02, 0.02), 0.45), name + '_handle')
    ball = add(lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.03), mt(name + '_g', (0.12, 0.12, 0.13), 0.35, 0.9), name + '_grille')
    ball.location = (0, 0, 0.095 + 0.024); ball.parent = handle
    flag = add(lambda bm: bmesh.ops.create_cube(bm, size=0.05), mt(name + '_f', (0.75, 0.10, 0.08), 0.5), name + '_flag')
    flag.location = (0, 0, 0.05); flag.parent = handle
    return handle


def hold_mic(c, mic, frame, side='Right', r_h=0.019):
    """mic in the fist (one_in_a_million grip method): the handle lies across the palm (pinky -> index, the head out on
    the index side), each finger joint curls until it touches the handle, a Child Of constraint keeps it in the hand"""
    sys.path.insert(0, R + 'one_in_a_million_short/scripts')
    import om_phone as OP
    arm = c['arm']; sc = bpy.context.scene; W = arm.matrix_world
    OP.straighten(arm, side)
    sc.frame_set(frame); bpy.context.view_layer.update()
    h, fwd, across, nrm = OP._hand_frame(arm, side)
    palm_sign = OP.PALM_SIGN * (1 if side == 'Left' else -1) * (-1 if os.environ.get('PALM_FLIP') else 1)
    curl_sign = OP.CURL_SIGN * (1 if side == 'Left' else -1) * (-1 if os.environ.get('CURL_FLIP') else 1)
    nrm = nrm * palm_sign
    ctr = h + fwd * 0.062 + nrm * (r_h + 0.012)
    zax = across.normalized(); xax = nrm.cross(zax).normalized(); yax = zax.cross(xax)
    M = Matrix((xax, yax, zax)).transposed().to_4x4(); M.translation = ctr - zax * 0.035
    mic.matrix_world = M
    def touch(p):
        q = mic.matrix_world.inverted() @ p
        return (q.x * q.x + q.y * q.y) ** 0.5 < r_h + 0.010 and -0.11 < q.z < 0.11
    pb = arm.pose.bones
    for f in ('Index', 'Middle', 'Ring', 'Pinky'):
        for j in (1, 2, 3):
            b = pb[f'{side}Hand{f}{j}']; b.rotation_mode = 'QUATERNION'; ang = 0
            while ang < 95:
                bm = W @ b.matrix; hw = bm.translation; Rr = Matrix.Rotation(math.radians(3), 4, across * curl_sign)
                b.matrix = W.inverted() @ (Matrix.Translation(hw) @ Rr @ Matrix.Translation(-hw) @ bm); bpy.context.view_layer.update()
                chain = [pb[f'{side}Hand{f}{k}'] for k in range(j, 4)]
                if any(touch(W @ x.tail) for x in chain) or any(touch(W @ x.head) for x in chain[1:]):
                    bm = W @ b.matrix; hw = bm.translation; Rr = Matrix.Rotation(math.radians(-3), 4, across * curl_sign)
                    b.matrix = W.inverted() @ (Matrix.Translation(hw) @ Rr @ Matrix.Translation(-hw) @ bm); bpy.context.view_layer.update(); break
                ang += 3
    OP.curl(arm, side, 'Thumb', (15, 30, 25), curl_sign)
    OP.key_fingers(arm, (fr(T0), fr(T1)), side)
    con = mic.constraints.new('CHILD_OF'); con.target = arm; con.subtarget = f'{side}Hand'
    bpy.context.view_layer.update()
    con.inverse_matrix = (W @ pb[f'{side}Hand'].matrix).inverted(); mic.matrix_world = M


def blur_text(mat_names=('material_23', 'material_24', 'material_25', 'material_26', 'material_28', 'material_29'), radius=7):
    """the headwall's gas/electric panels carry printed labels ('AMMETER'...): no readable text on screen, so their
    colour textures are blurred in memory (shapes and colours stay)"""
    import numpy as np
    from PIL import Image, ImageFilter
    done = set()
    for mn in mat_names:
        m = bpy.data.materials.get(mn)
        if not m or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            im = getattr(n, 'image', None)
            if n.type != 'TEX_IMAGE' or not im or im.name in done or 'normal' in im.name.lower(): continue
            w, h = im.size
            if w * h == 0: continue
            a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)
            pi = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA').filter(ImageFilter.GaussianBlur(radius * w / 1024))
            im.pixels[:] = (np.asarray(pi, np.float32) / 255.0).ravel(); im.update(); done.add(im.name)
    print('BLUR_TEXT', sorted(done), flush=True)


def build():
    import hospital
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    H = hospital.build((0, 0, 0)); hospital.look(sc); blur_text()
    f0, f1 = fr(T0), fr(T1)
    # --- Yvonne in bed
    y = C.yvonne(); sc.render.fps = FPS
    look_spot = H['reporter_spots'][1]
    res = bk_poses.bed_recline(y, H, frames=(f0, f1), look_at=(look_spot.x, look_spot.y, 1.5))
    bk_poses.bed_pillows(H, res); bk_poses.bed_blanket(H, res, y['ms'][0])
    tint_patient_top(y); arm_cast(y, 'Right')
    # face: calm (blinks) -> answering (talking) -> the smile on "smiled" 97.1 -> held soft smile
    AF.apply(y, FC % '163040', f0, 0.5, 4.0, neutral=(0.0, 0.4))
    AF.apply(y, FC % '163200', fr(94.4), 0.5, 2.6, neutral=(0.0, 0.4))
    AF.apply(y, FC % '163339', fr(96.9), 1.1, 4.2, neutral=(0.0, 0.4))
    AF.apply(y, FC % '163339', fr(100.3), 2.5, 7.0, neutral=(0.0, 0.4))
    # --- reporters at the foot / side of the bed, facing her, mics out
    import be_cast
    face_pt = Vector((-1.45, 1.35, 1.2))
    reps = []
    for k, (spot, who) in enumerate(zip(H['reporter_spots'], ('11', '03', '12'))):
        if who == '11': c = C.reporter('Reporter0')
        else:
            rig, ms = be_cast.load_rb(C.RB + 'female_adult_%s/source/Female_Adult_%s_facial.fbx' % (who, who), C.RB + 'female_adult_%s/source/textures/' % who, height=1.64 + 0.03 * k, name='Reporter%d' % k)
            c = dict(arm=rig, ms=ms, face=C.ak_face, kind='rb')
        sc.render.fps = FPS
        d = face_pt - spot; hd = math.degrees(math.atan2(d.x, -d.y))
        seq = mocap.Sequence()        # Solo: the Mixamo idle for standing; the first reporter asks her question (Mixamo talking)
        if k == 0: seq.add('mx_idle', start=1.0, end=5.0); seq.add('mx_talking', start=0.0, end=5.9, blend=0.5); seq.add('mx_idle', start=6.0, end=6.0 + (T1 - T0), blend=0.5)
        else: seq.add('mx_idle', start=1.5 + 3.0 * k, end=1.5 + 3.0 * k + (T1 - T0) + 1.0)
        rr = mocap.apply(c['arm'], seq, f0, at=(spot.x, spot.y), heading=hd)
        # the mic arm reaches toward her face (held from just before "reporters")
        T_, M_ = rr.T, rr.M.copy(); P = mocap.target_fk(T_, M_, rr.hips); n = len(M_)
        import numpy as np
        sh = P[:, T_.map['RightArm']]; tgt = sh + (np.array(face_pt) - sh) * 0.0
        dirv = np.array(face_pt) - sh; dirv /= np.linalg.norm(dirv, axis=1, keepdims=True)
        reach = sh + dirv * 0.44; reach[:, 2] -= 0.12
        tt = (np.arange(n) / FPS + T0)
        w = np.clip((tt - 93.5) / 1.0, 0, 1); w = w * w * (3 - 2 * w)
        cur = P[:, T_.map['RightHand']]; goal = cur * (1 - w[:, None]) + reach * w[:, None]
        M_ = mocap.arm_ik(T_, M_, rr.hips, 'Right', goal)
        # turn the hand about its own length so the thumb side (where the mic head comes out of the fist) points at her
        P = mocap.target_fk(T_, M_, rr.hips)
        ih = T_.map['RightHand']; it = T_.map.get('RightHandIndex1'); ip_ = T_.map.get('RightHandPinky1'); im = T_.map.get('RightHandMiddle1')
        if it is not None and im is not None and ip_ is not None:
            sub = [i for i in T_.order if i == ih or ih in bk_poses._anc(T_, i)]
            for f in range(n):
                if w[f] <= 0: continue
                fd = P[f, im] - P[f, ih]; fd /= np.linalg.norm(fd)
                td = P[f, it] - P[f, ip_]; td -= fd * (td @ fd); td /= np.linalg.norm(td)
                gd = np.array(face_pt) - P[f, ih]; gd -= fd * (gd @ fd); gd /= np.linalg.norm(gd)
                ang = math.atan2(np.cross(td, gd) @ fd, td @ gd) * w[f]
                Rr = mocap.rot_axis(fd, ang); M_[f, sub] = np.einsum('ij,bjk->bik', Rr, M_[f, sub])
        mocap.write_action(T_, M_, rr.hips, f0, rr.action.name)
        import bk_motion_scan   # Solo Dec 21 scan: the reach and the idle/talking joins popped the arms
        bk_motion_scan.smooth_bones(c['arm'], ('Shoulder', 'Arm', 'Hand', 'Spine', 'Neck', 'Head'), f0, f1, 2.5)
        mic = microphone('mic%d' % k); hold_mic(c, mic, fr(95.0))
        AF.apply(c, FC % ('163901' if k == 0 else '163040'), f0, 0.3 + k, 8.0 + k, neutral=(0.0, 0.4))
        reps.append(c)
    # --- the photo of Bokito on the bedside table
    img = OUT + 'stills/segE_photo_bokito_glass.png'
    if os.path.exists(img):
        nt = H['photo_plane'].active_material.node_tree; tex = nt.nodes.get('photo')
        if tex:
            tex.image = bpy.data.images.load(img, check_existing=True)
            bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            # the print shows the shot it turns into: lit by the room it went dark or milky depending on where the
            # camera was, so it carries its own light (emission = the picture), base colour a little of it for shading
            nt.links.new(tex.outputs['Color'], bs.inputs['Base Color'])
            nt.links.new(tex.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = float(os.environ.get('PHOTO_EMIT', 0.55))
            # a matte photo print: no milky sheen from the room lights when the camera is right on it
            bs.inputs['Roughness'].default_value = 0.65
            if 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value = 0.08
            if 'Coat Weight' in bs.inputs: bs.inputs['Coat Weight'].default_value = 0.0
    # --- camera (one continuous move; dissolve in from seg D's high wide view)
    sc.frame_set(fr(97.2)); bpy.context.view_layer.update()
    hb = next(b for b in y['arm'].pose.bones if b.name.split(':')[-1] == 'Head')
    yf = y['arm'].matrix_world @ hb.head + Vector((0, 0, 0.07))
    body = y['ms'][0]; gi = body.vertex_groups['Bip01 MNose']
    nix = [v.index for v in body.data.vertices if any(g.group == gi.index and g.weight > 0.5 for g in v.groups)][:40]
    dg = bpy.context.evaluated_depsgraph_get(); oe = body.evaluated_get(dg); mm = oe.to_mesh()
    nose = sum((body.matrix_world @ mm.vertices[i].co for i in nix), Vector()) / len(nix); oe.to_mesh_clear()
    fdir = nose - (y['arm'].matrix_world @ hb.head); fdir.z = 0; fdir.normalize()
    side = Vector((-fdir.y, fdir.x, 0))
    sm0 = yf + fdir * 1.15 + side * 0.35 + Vector((0, 0, 0.12)); sm1 = yf + fdir * 1.0 + side * 0.30 + Vector((0, 0, 0.10))
    print('SEG_E face', tuple(round(v, 2) for v in yf), flush=True)
    ph = H['bedside_table_top'] + Vector((0, 0, 0.11))
    pp = H['photo_plane']; bpy.context.view_layer.update()
    pc = sum((pp.matrix_world @ v.co for v in pp.data.vertices), Vector()) / len(pp.data.vertices)
    pn = (pp.matrix_world.to_3x3() @ pp.data.polygons[0].normal).normalized()
    to_bed = (yf - pc); to_bed.z = 0
    if pn.dot(to_bed) < 0: pn = -pn                                  # the picture's front faces the room
    print('SEG_E photo', tuple(round(v, 2) for v in pc), tuple(round(v, 2) for v in pn), flush=True)
    keys = [
        (89.6, (-8.6, -2.6, 3.2), (-1.4, 0.6, 1.0), 26),
        (91.4, (-5.3, -0.55, 1.78), (-1.4, 0.9, 1.0), 28, 'eio'),     # nearing the window, pane centre
        (92.6, (-3.4, -0.9, 1.62), (-1.45, 1.1, 1.05), 28, 'lin'),     # through the glass ("hospital" 92.0)
        (94.6, (-2.95, -2.05, 1.72), (-0.95, 0.25, 1.15), 24, 'eio'),  # reporters by the bed ("reporters" 95.0)
        (96.0, (-2.75, -1.75, 1.66), (-1.05, 0.45, 1.15), 24, 'lin'),  # creep
        (97.2, tuple(sm0), yf, 40, 'eo'),  # her smile ("smiled" 97.1)
        (98.6, tuple(sm1), yf, 42, 'lin'), # creep in
        (99.5, (-1.75, 0.95, 0.98), ph, 50, 'eo'),                      # the photo ("darling" 99.4)
        (100.6, tuple(pc + pn * 0.165), pc, 50, 'eio'),                 # push: the photo fills the frame
    ]
    cam = bk_cam.build(keys, FPS, f0, fr(100.6))
    sc.camera = cam
    return dict(H=H, y=y, res=res, reps=reps, cam=cam, keys=keys)


T_END = 100.6     # the photo has filled the frame: dissolve to the real Bokito behind his glass


def build_end():
    """beat 13: Bokito sits behind the Rotterdam glass, staring out; the camera keeps creeping in (to the last frame)"""
    import zoo_rotterdam, bk_gorilla
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    Z = zoo_rotterdam.build((0, 0, 0)); zoo_rotterdam.look(sc)
    g = C.gorilla(1.0); sc.render.fps = FPS
    gs = Z['gorilla_spot']
    # the window mirrored the path's brick wall as a hard band across him: soften the reflection (it stays glass)
    for sl in Z['glass'].material_slots:
        m = sl.material
        if not m or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            # the hand-print/smudge layer covers the lower part with a visible edge across his body: off for this
            # close shot (the glass itself stays)
            if n.type == 'MIX_SHADER' and n.inputs[2].links and n.inputs[2].links[0].from_node.type == 'BSDF_PRINCIPLED' \
                    and abs(n.inputs[2].links[0].from_node.inputs['Transmission Weight'].default_value - 0.85) < 1e-3:
                for l in list(n.inputs[0].links): m.node_tree.links.remove(l)
                n.inputs[0].default_value = 0.0
            if n.type == 'BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].default_value > 0.5:
                n.inputs['IOR'].default_value = float(os.environ.get('GLASS_IOR', 1.12))   # flat 5 cm pane: no visible refraction change
    seq = mocap.Sequence(); seq.add('ape_crouch', start=1.0, end=1.0 + (T1 - T_END) + 0.6)
    bk_gorilla.animate(g, seq, at=(gs.x, gs.y), heading=0.0, fps=FPS, down=0.35, reach=0.5, floor=gs.z)
    # the action starts at frame 1: shift it to the segment's frames
    act = g['arm'].animation_data.action; off = fr(T_END) - 1
    for fc in act.fcurves:
        for kp in fc.keyframe_points: kp.co.x += off; kp.handle_left.x += off; kp.handle_right.x += off
    import bk_motion_scan   # Solo Dec 21 scan: the fist re-plants popped his arms
    bk_motion_scan.smooth_bones(g['arm'], ('Shoulder', 'Arm', 'Hand'), fr(T_END), fr(T1), 2.5)
    sc.frame_set(fr(T_END)); dg = bpy.context.evaluated_depsgraph_get()
    me = g['ms'][0]; oe = me.evaluated_get(dg); mm = oe.to_mesh()
    pts = [me.matrix_world @ v.co for v in mm.vertices]; oe.to_mesh_clear()
    top = max(p.z for p in pts); fy = min(p.y for p in pts if p.z > top - 0.45)
    face = Vector((gs.x, fy + 0.10, top - 0.28))
    keys = [(T_END, (face.x + 0.35, -12.35, face.z + 0.05), face, 40),
            (T1, (face.x + 0.12, -11.15, face.z + 0.02), face, 40, 'lin')]
    cam = bk_cam.build(keys, FPS, fr(T_END), fr(T1)); sc.camera = cam
    # the sun comes from behind the island: a big soft fill from the visitors' side so his face reads (as daylight
    # bouncing off the pale path would)
    L = bpy.data.lights.new('end_fill', 'AREA'); L.energy = float(os.environ.get('END_FILL', 260)); L.size = 3.0; L.color = (1.0, 0.97, 0.92)
    lo = bpy.data.objects.new('end_fill', L); sc.collection.objects.link(lo)
    lo.visible_glossy = False; lo.visible_camera = False; lo.visible_transmission = False
    import g_gorilla; g_gorilla.key_jaw(g['arm'], [(0, float(os.environ.get('END_JAW', -4))), (30, float(os.environ.get('END_JAW', -4)))])
    lo.location = face + Vector((0.8, -3.6, 1.4)); lo.rotation_euler = (face - lo.location).to_track_quat('-Z', 'Y').to_euler()
    if os.environ.get('GLIGHT', '1') == '1': bk_gorilla.light_rig(g, cam, 'segE2_bokito')   # Solo Dec 21: he must read as a gorilla
    print('END face', tuple(round(x, 2) for x in face), flush=True)
    return dict(Z=Z, g=g, cam=cam, keys=keys, face=face)


def render_setup(res_xy=(1920, 1080), samples=64):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res_xy; sc.render.fps = FPS
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.use_motion_blur = False
    # speed without visible loss: adaptive sampling, sane bounce limits, keep the scene between frames
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(os.environ.get('NOISE', 0.02))
    sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 8; sc.cycles.transparent_max_bounces = 8; sc.cycles.volume_bounces = 0
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    sc.render.use_persistent_data = True


def face_fill(cam):
    """soft fill near the camera so faces and open mouths aren't dark in close-ups"""
    L = bpy.data.lights.new('cam_fill', 'AREA'); L.energy = 18; L.size = 0.6; L.color = (1.0, 0.97, 0.93)
    o = bpy.data.objects.new('cam_fill', L); bpy.context.scene.collection.objects.link(o)
    o.parent = cam; o.location = (0.25, 0.15, 0.0)
    o.visible_glossy = False


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['stills']
    mode = a[0]
    if mode in ('photo', 'frames_end'):
        S = None
    else:
        S = build(); sc = bpy.context.scene
    rx, ry = (int(v) for v in os.environ.get('RES', '1920x1080').split('x'))
    if S: render_setup((rx, ry), int(os.environ.get('SAMPLES', 64))); face_fill(S['cam'])
    if mode == 'photo':
        # the framed photo = the first frame of the ending, portrait crop (it becomes the ending when the push-in lands)
        S = build_end(); sc = bpy.context.scene; render_setup((1080, 1350), 96)
        sc.frame_set(fr(T_END)); sc.render.filepath = OUT + 'stills/segE_photo_bokito_glass.png'; bpy.ops.render.render(write_still=True)
        sys.stdout.flush(); os._exit(0)
    if mode == 'frames_end':
        S = build_end(); sc = bpy.context.scene; render_setup((rx, ry), int(os.environ.get('SAMPLES', 64)))
        f0, f1, od = int(a[1]), int(a[2]), a[3]; os.makedirs(od, exist_ok=True)
        for f in range(f0, f1 + 1):
            p = os.path.join(od, '%05d.png' % f)
            if os.path.exists(p): continue
            sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        sys.stdout.flush(); os._exit(0)
    if mode == 'stills':
        os.makedirs(OUT + 'stills', exist_ok=True)
        from PIL import Image
        def shoot(t, what):
            sc = bpy.context.scene; sc.frame_set(fr(t)); p = OUT + 'stills/segE_%05.1fs_%s.png' % (t, what)
            sc.render.filepath = p; bpy.ops.render.render(write_still=True)
            Image.open(p).convert('RGB').save(OUT + 'wip/segE_%05.1fs_%s.jpg' % (t, what), quality=88)
            print('STILL', p, flush=True)
        only = os.environ.get('STILLS', '').split(',') if os.environ.get('STILLS') else None
        for t, what in ((90.6, 'window'), (95.0, 'reporters'), (97.3, 'smile'), (99.5, 'photo_frame'), (100.55, 'photo_fills')):
            if only is None or what in only: shoot(t, what)
        if only is None or 'end' in only:
            S2 = build_end(); render_setup((rx, ry), int(os.environ.get('SAMPLES', 64)))
            shoot(103.2, 'bokito_behind_glass_end')
    elif mode == 'scan':
        # Solo Dec 21: every frame, every character: smooth clip joins, no shaking, no snapping out of a hold
        import bk_motion_scan
        bk_motion_scan.scan(fr(T0), fr(100.6) - 1)
        build_end(); bk_motion_scan.scan(fr(100.6), fr(T1))
    elif mode == 'debug':
        sc.frame_set(fr(95.5)); cam = S['cam']; cam.animation_data_clear(); cam.constraints.clear()
        for nm, loc, tgt, lens in (('reps', (-0.55, 1.75, 1.55), (-0.85, -0.3, 1.1), 26), ('face', (-0.75, 0.2, 1.35), (-1.45, 1.33, 1.2), 40)):
            cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
            sc.render.filepath = '/tmp/bk/segE_dbg_%s.png' % nm; bpy.ops.render.render(write_still=True)
        for c in S['reps']:
            for b in c['arm'].pose.bones:
                if b.name.split(':')[-1] == 'RightHand': print('HAND', c['arm'].name, tuple(round(x, 2) for x in c['arm'].matrix_world @ b.tail), flush=True)
    elif mode == 'frames':
        f0, f1, od = int(a[1]), int(a[2]), a[3]; os.makedirs(od, exist_ok=True)
        for f in range(f0, f1 + 1):
            p = os.path.join(od, '%05d.png' % f)
            if os.path.exists(p): continue
            sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    sys.stdout.flush(); os._exit(0)
