"""Gorilla burp Short (how-to): assemble set + Jake + gorillas + red X + one continuous camera.
usage (bpy): import bz_scene; S = bz_scene.build()"""
import bpy, sys, math, os
sys.path[:0] = ['/tmp/work/burp/scripts']
import bz_layout as L, bz_set, bz_jake, bz_gorillas
from mathutils import Vector, Euler, Matrix
fr = L.fr

def _link(o):
    bpy.context.scene.collection.objects.link(o); return o

def world_of(obj, bone=None, f=None):
    sc = bpy.context.scene
    if f is not None: sc.frame_set(f)
    if bone: return obj.matrix_world @ obj.pose.bones[bone].head
    return obj.matrix_world.translation.copy()

def red_x(cam):
    """big red X over him on "don't" (CLAUDE.md allows no text; this is a graphic, like the six-million red X):
    two bevelled red bars, parented to the camera, pops in over 3 frames, holds, pops out"""
    mat = bpy.data.materials.new('redx'); mat.use_nodes = True; nt = mat.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.55, 0.0, 0.0, 1)
    b.inputs['Emission Color'].default_value = (0.8, 0.0, 0.0, 1); b.inputs['Emission Strength'].default_value = 0.35
    b.inputs['Roughness'].default_value = 0.35
    root = _link(bpy.data.objects.new('RedX', None))
    for ang in (45, -45):
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object
        o.scale = (0.11, 0.62, 0.03); bpy.ops.object.transform_apply(scale=True)
        m = o.modifiers.new('b', 'BEVEL'); m.width = 0.02; m.segments = 4
        o.rotation_euler = (0, 0, math.radians(ang)); o.data.materials.append(mat); o.parent = root
        o.visible_shadow = False
    root.parent = cam; root.location = (0, 0.02, -1.3); root.rotation_euler = (0, 0, 0)
    for t, s in ((0, 0.0), (2.43, 0.0), (2.50, 1.15), (2.56, 1.0), (3.15, 1.0), (3.25, 0.0)):
        root.scale = (s, s, s); root.keyframe_insert('scale', frame=fr(t))
    return root

def key_cam(cam, tgt, keys, lens_keys):
    for t, p, q in keys:
        cam.location = p; cam.keyframe_insert('location', frame=fr(t))
        tgt.location = q; tgt.keyframe_insert('location', frame=fr(t))
    for t, l in lens_keys:
        cam.data.lens = l; cam.data.keyframe_insert('lens', frame=fr(t))
    for o in (cam, tgt):
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'

def camera(S):
    sc = bpy.context.scene; J = S['arm']; ph = S['phone']
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); _link(cam); sc.camera = cam
    cam.data.sensor_fit = 'AUTO'; cam.data.sensor_width = 36; cam.data.clip_start = 0.02
    tgt = _link(bpy.data.objects.new('CamTarget', None))
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    head = lambda t: world_of(J, 'CC_Base_Head', fr(t))
    hip = lambda t: world_of(J, 'CC_Base_Hip', fr(t))
    php = lambda t: (sc.frame_set(fr(t)), ph.matrix_world.translation.copy())[1]
    phn = lambda t: (sc.frame_set(fr(t)), (ph.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized())[1]
    G = {g['name']: g for g in S['gorillas']}
    g3h = lambda t: world_of(G['G3']['arm'], 'mixamorig:Head', fr(t))
    K = []
    # 1 "If you fall into a gorilla enclosure": above him, in front of his face, dropping with him (already falling at frame 1)
    h0 = head(0.0); K.append((0.0, h0 + Vector((-0.15, -1.0, 1.15)), h0 + Vector((0.05, 0.3, -1.3))))
    h1 = head(0.36); K.append((0.36, h1 + Vector((-0.2, -1.1, 1.8)), h1 + Vector((0, 0.2, -0.3))))
    # lands on his back: camera pulls up and back a little, then glides down behind his head (gorillas past his feet)
    #   (swings round his left side, never straight over him: no roll flip, he stays in frame)
    h2 = head(0.7); K.append((0.72, h2 + Vector((-1.15, -0.55, 1.65)), h2 + Vector((0.15, -0.45, 0.0))))
    h3 = head(0.92); K.append((0.92, h3 + Vector((-1.0, 0.35, 1.3)), h3 + Vector((0.0, -0.2, 0.0))))
    h3 = head(1.33); K.append((1.33, h3 + Vector((-0.25, 1.35, 0.85)), h3.lerp(Vector((-0.9, -8.0, 0.7)), 0.12)))
    # get-up: creeps forward and rises with him, over his shoulder at the gorillas
    h4 = head(2.15); K.append((2.15, h4 + Vector((-0.5, 1.4, 0.6)), h4.lerp(Vector((-1.2, -7.0, 0.8)), 0.12)))
    # 2 "don't run": he spins and bolts toward the far end, straight at us; camera backs away in front of him (front retreat)
    h5 = head(2.6); h6 = head(3.25); dr = (h6 - h5); dr.z = 0; dr.normalize()
    K.append((2.6, h5 + dr * 1.9 + Vector((0, 0, -0.1)), h5 + Vector((0, 0, -0.15))))
    K.append((3.25, h6 + dr * 2.1 + Vector((0, 0, -0.1)), h6 + Vector((0, 0, -0.2))))
    # 3 "rather pull out your phone and watch this video": swings to over his right shoulder, then pushes into the screen
    p7 = php(4.45); hh = head(4.45); bk = (hh - p7); bk.z = 0; bk.normalize(); rt = Vector((bk.y, -bk.x, 0))
    # swings round his right side at head height first (never over his head, never through him)
    h7 = head(3.85); K.append((3.85, Vector((min((h7 - bk * 0.15 - rt * 1.25).x, 0.72), (h7 - bk * 0.15 - rt * 1.25).y, h7.z + 0.05)), h7 + Vector((0, 0, -0.35)) - bk * 0.15))
    K.append((4.45, hh + bk * 0.25 - rt * 0.7 + Vector((0, 0, 0.02)), p7))   # v2: lower and wider past his right shoulder, so the phone shows
    pu = lambda t: (sc.frame_set(fr(t)), (ph.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized())[1]
    scr = S['screen']
    scp = lambda t: (sc.frame_set(fr(t)), scr.matrix_world.translation.copy())[1]
    # v2: the screen is watched from just beside his right eye (over his right cheek): the shot shows the phone in his
    #   hand with this video playing on it. Keyed densely (follows his head and hand), aimed at the screen centre.
    def side_eye(t):
        sc.frame_set(fr(t)); bpy.context.view_layer.update()
        ER = J.matrix_world @ J.pose.bones['CC_Base_R_Eye'].head; S0 = scr.matrix_world.translation.copy()
        dv = (S0 - ER).normalized()
        return ER - rt * float(os.environ.get('BZ_SCR_SIDE', 0.08)) + dv * float(os.environ.get('BZ_SCR_FWD', 0.08)) + Vector((0, 0, 0.02)), S0
    p0, s0 = side_eye(5.1); K.append((5.1, p0 - rt * 0.12 + Vector((0, 0, 0.03)), s0))   # v2: outside his cheek, clear of his hair
    t = 5.5
    while t < 6.86:
        p, s_ = side_eye(t); K.append((round(t, 2), p, s_)); t += 0.15
    # pulls back up and away over the top of the phone as he starts to crouch
    # v2: off the phone past his right cheek, then round in front of him as he crouches (was bz_camfix3 on v1's scene)
    c172 = Vector((-0.62, 5.0, 1.5)); p172 = scp(7.125); K.append((7.125, c172, p172 + (p172 - c172).normalized() * 0.4))
    K.append((7.375, Vector((-0.55, 5.7, 1.2)), head(7.375)))
    K.append((7.708, Vector((-0.9, 6.05, 0.9)), head(7.708) + Vector((0, 0, -0.1))))
    # 4 "...crouch down and make a burping sound": pulls back out of the screen as he crouches: low, in front of his
    #   face (slightly to the side), his burping face and the phone; G3 watching far behind him
    h10 = head(8.1); hp10 = hip(8.1); fd = (h10 - hp10); fd.z = 0; fd.normalize(); sd = Vector((fd.y, -fd.x, 0))
    K.append((8.1, h10 + fd * 0.85 - sd * 0.35 + Vector((0, 0, -0.42)), h10 + Vector((0, 0, -0.08))))
    # 5 "do it for about one minute": drifts round to his side, low; him in front, the gorillas watching beyond him
    h11 = head(9.8); gc = Vector((-2.4, 1.6, 0.6)); K.append((9.8, h11 + Vector((1.1, 1.9, 0.05)), h11.lerp(gc, 0.5)))
    # 6 "and when they burp back": eases onto G3's face, low, looking up
    g = g3h(11.3); d = (Vector(L.ARC_C + (0,)) - g); d.z = 0; d.normalize(); lo = lambda v: Vector((v.x, v.y, 0.5))
    K.append((10.75, lo(g + d * 1.7), g + Vector((0, 0, -0.3))))
    K.append((11.65, lo(g + d * 1.25) + Vector((0, 0, -0.05)), g + Vector((0, 0, -0.28))))
    # 7 "you casually leave the scene": rises slowly behind him as he strolls to the open keepers' door and out
    h12 = hip(12.6); K.append((12.6, h12 + Vector((-1.0, -1.6, 0.75)), h12 + Vector((0.5, 1.2, 0.35))))
    K.append((L.LAST / L.FPS, Vector((-2.2, 3.4, 2.6)), Vector((0.8, 6.0, 0.9))))
    K = [(t, Vector((min(p.x, 0.72), p.y, max(p.z, 0.25))), q) for t, p, q in K]   # never inside the wall or the ground
    lens = ((0, 24), (1.0, 24), (2.2, 26), (2.6, 26), (3.3, 28), (4.4, 30), (5.4, 35), (6.9, 35), (7.3, 32), (8.1, 32), (9.8, 26), (10.7, 30), (11.6, 32), (12.4, 28), (L.LAST / L.FPS, 28))
    key_cam(cam, tgt, K, lens)
    # on the screen the camera is locked square onto the phone (it follows his hand exactly): an anchor parented to
    # the phone, 15.5 cm in front of the screen; the camera copies it, eased in/out
    # v2: soft fill light riding with the camera (up and to the right of the lens) so every face reads clearly
    fl = bpy.data.lights.new('cam_fill', 'AREA'); fl.shape = 'DISK'; fl.size = float(os.environ.get('BZ_FILL_SIZE', 1.6))
    fl.energy = float(os.environ.get('BZ_FILL', 45)); fl.color = (1.0, 0.97, 0.93)
    fo = _link(bpy.data.objects.new('cam_fill', fl)); fo.parent = cam; fo.location = (0.55, 0.6, 0.25)
    fo.rotation_euler = (math.radians(-12), math.radians(14), 0)   # aims slightly down/left, roughly along the lens
    try: fl.cycles.cast_shadow = True
    except Exception: pass
    sc.frame_set(1)
    return cam, tgt

def build(samples=32, dense_grass=True, gorillas=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.render.fps = 24; sc.frame_start, sc.frame_end = 1, L.LAST
    S = {}
    S.update(bz_set.build_set(dense_grass=dense_grass))
    bz_jake.build_jake(S)
    S['gorillas'] = bz_gorillas.build(S) if gorillas else []
    cam, tgt = camera(S); S['cam'] = cam
    S['redx'] = red_x(cam)
    sc.cycles.samples = samples
    sc.render.use_motion_blur = False
    return S
