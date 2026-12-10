"""mirror_short - the whole video as ONE continuous camera (PLAN.txt), Cycles low-res + PS1 post.
usage: python anim.py -- blend            -> save /tmp/claude-0/x/mir/mirror.blend
       python anim.py -- render A B [STEP] -> render frames A..B into /tmp/claude-0/x/mir/lo + PS1 frames (540x960)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mr import *
from PIL import Image
ARGS = sys.argv[sys.argv.index('--') + 1:]; MODE = ARGS[0]
X = '/tmp/claude-0/x/mir'; os.makedirs(X + '/lo', exist_ok=True); os.makedirs(X + '/frames', exist_ok=True)
DUR = 14.5; N = int(round(DUR * FPS))                                 # 348 frames
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N
def T(f): return (f - 1) / FPS

# ---------------- set, light, props
S = setup_set()
bulb, BULB = make_bulb()
BL = lights(BULB)
CLOCK_C = Vector((2.745, 2.025, 2.2))
croot, cobjs, hh, mh = make_wall_clock(CLOCK_C)
for o in S['set']:                                                   # the set's own ceiling LED strip off (dim room)
    for s_ in o.material_slots:
        m = s_.material
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED' and n.inputs['Emission Strength'].default_value > 0.5 and o.matrix_world.translation.z > 2.4:
                    n.inputs['Emission Strength'].default_value = 0.15
# bulb flicker on "dimly lit" (~2.0 s): 3 frames dip
for f, e in ((fr(1.55), 22), (fr(1.6), 5), (fr(1.65), 16), (fr(1.7), 4), (fr(1.75), 22)):
    BL.data.energy = e; BL.data.keyframe_insert('energy', frame=f)
# clock hands: still, then spin fast through "for 3 minutes straight" (time passing), then still
for f, mrot, hrot in ((fr(2.35), 0.0, 0.0), (fr(3.5), -3 * 2 * math.pi, -math.pi / 2)):
    mh.rotation_euler.y = mrot + math.radians(-60); hh.rotation_euler.y = hrot + math.radians(-200)
    mh.keyframe_insert('rotation_euler', frame=f); hh.keyframe_insert('rotation_euler', frame=f)

# ---------------- the man (mocap) + his reflection
arm, meshes, objs = load_man()
IDLE = os.environ.get('IDLE', 'idle_standing')
def seq():
    q = mocap.Sequence(fps=FPS)
    q.add(IDLE, start=0.5, end=5.6)                          # staring, calm idle
    q.add('surprised', start=4.45, end=5.05, blend=0.25)            # flinch at the creepy reflection (~5.2 s)
    q.add(IDLE, start=5.6, end=15.5, blend=0.4)
    return q
B.apply_facing(arm, seq, 1, MAN_AT, (0, -1, 0), 0.0)
def tilt_report(tag):
    out=[]
    for f in range(1, N + 1, 12):
        sc.frame_set(f); bpy.context.view_layer.update()
        nb=[b for b in arm.pose.bones if mocap.canonical(b.name)=='Neck'][0]; hb=[b for b in arm.pose.bones if mocap.canonical(b.name)=='Head'][0]
        W=arm.matrix_world; d=(W@hb.tail-W@nb.head).normalized(); out.append('%d:%.0f'%(f,math.degrees(d.angle(Vector((0,0,1))))))
    print(tag,' '.join(out))
if MODE == 'dbg': tilt_report('before')
B.level_head(arm, range(1, N + 1))                                   # keep the head level (the idle clip tilts it)
if MODE == 'dbg': tilt_report('after'); print(arm.pose.bones[0].rotation_mode, [b.rotation_mode for b in arm.pose.bones if 'ead' in b.name]); os._exit(0)
# head turns away at the very end (allowed head turn) - the reflection does NOT turn
B.look_at(arm, range(fr(13.2), N + 1), lambda f: Vector((5.0, 2.9, 1.6)), lambda f: ss((T(f) - 13.35) / 0.45))
arm2, meshes2, objs2 = reflection_of(arm, meshes)
for pb in arm2.pose.bones:
    if mocap.canonical(pb.name) in ('Neck', 'Head'):
        k = pb.constraints[-1]
        for f, v in ((fr(13.3), 1.0), (fr(13.55), 0.0)): k.influence = v; k.keyframe_insert('influence', frame=f)
# real man's face: neutral stare, shocked flinch, offended at "ugly face"
for f, n in ((1, 'neutral'), (fr(5.15), 'shocked'), (fr(6.3), 'neutral'), (fr(9.5), 'angry'), (fr(10.9), 'neutral')):
    faces.key(meshes, f, n)
# reflection's face: per-frame texture sequence (reflection_faces.py)
RDIR = X + '/refl'
img = bpy.data.images.load(RDIR + '/refl_0001.png'); img.source = 'SEQUENCE'
for o in meshes2:
    for s_ in o.material_slots:
        m = s_.material
        if not m or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image is not None:
                n.image = img; n.image_user.frame_duration = N; n.image_user.frame_start = 1; n.image_user.frame_offset = 0
                n.image_user.use_auto_refresh = True; n.interpolation = 'Closest'

sc.frame_set(1); bpy.context.view_layer.update()
HB = bone(arm, 'Head')
def head_pt(f=None):
    if f is not None: sc.frame_set(f)
    return wpos(arm, 'Head') + Vector((0, 0, 0.08))

# ---------------- X-ray of the real man (dive into the brain): ghost blend driven by object prop 'xray'
ghost_done = set()
for o in meshes:
    o['xray'] = 0.0
    for s_ in o.material_slots:
        m = s_.material
        if not m or m.name in ghost_done: continue
        ghost_done.add(m.name); nt = m.node_tree
        out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]; l = out.inputs['Surface'].links[0]; src = l.from_socket
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'xray'
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
        em.inputs[0].default_value = (0.35, 0.75, 1.0, 1); em.inputs[1].default_value = 0.6
        gm = nt.nodes.new('ShaderNodeMixShader'); gm.inputs[0].default_value = 0.18
        nt.links.new(tr.outputs[0], gm.inputs[1]); nt.links.new(em.outputs[0], gm.inputs[2])
        mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(at.outputs['Fac'], mx.inputs[0])
        nt.links.new(src, mx.inputs[1]); nt.links.new(gm.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
        m.blend_method = 'BLEND'
for f, v in ((fr(6.75), 0.0), (fr(7.15), 1.0), (fr(8.45), 1.0), (fr(8.95), 0.0)):
    for o in meshes: o['xray'] = v; o.keyframe_insert('["xray"]', frame=f)

# ---------------- brain (built in code: two wrinkled hemispheres + stem), parented to his head bone
def parent_to_head(o):
    M = o.matrix_world.copy(); o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = HB; bpy.context.view_layer.update(); o.matrix_world = M
sc.frame_set(fr(7.3)); bpy.context.view_layer.update()
Hc = wpos(arm, 'Head') + Vector((0, -0.005, 0.09))
bm_ = mat('brain', (0.86, 0.5, 0.52), rough=0.45, spec=0.5)
tex = bpy.data.textures.new('gyri', 'VORONOI'); tex.noise_scale = 0.022; tex.distance_metric = 'DISTANCE'
brain = []
for side in (-1, 1):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=1.0)
    for v in bm.verts:
        v.co.x *= 0.036; v.co.y *= 0.085; v.co.z *= 0.06
        if v.co.z < 0: v.co.z *= 0.75
    o = obj_from_bm(bm, 'BRAIN_%d' % side, bm_); o.location = Hc + Vector((side * 0.039, 0, 0))
    sd = o.modifiers.new('sub', 'SUBSURF'); sd.levels = 2; sd.render_levels = 2
    dp = o.modifiers.new('gyri', 'DISPLACE'); dp.texture = tex; dp.strength = -0.006; dp.mid_level = 0.6; dp.texture_coords = 'GLOBAL'
    for p in o.data.polygons: p.use_smooth = True
    brain.append(o)
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.012, radius2=0.017, depth=0.06)
o = obj_from_bm(bm, 'BRAIN_STEM', bm_); o.location = Hc + Vector((0, 0.025, -0.07)); brain.append(o)
# optic nerves: eyes -> brain, glowing, then dimming on "stops paying attention"
nerve_m = bpy.data.materials.new('nerve'); nerve_m.use_nodes = True; nn = nerve_m.node_tree; nn.nodes.clear()
ne = nn.nodes.new('ShaderNodeEmission'); ne.inputs[0].default_value = (0.4, 0.85, 1.0, 1); no = nn.nodes.new('ShaderNodeOutputMaterial')
nn.links.new(ne.outputs[0], no.inputs[0])
for side in (-1, 1):
    eye = Hc + Vector((side * 0.032, -0.11, -0.012)); end = Hc + Vector((side * 0.012, -0.06, -0.02))
    cu = bpy.data.curves.new('NERVE', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0025; cu.bevel_resolution = 2
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(1)
    for bp, p in zip(sp.bezier_points, (eye, end)): bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('NERVE_%d' % side, cu); sc.collection.objects.link(o); o.data.materials.append(nerve_m); brain.append(o)
for f, e in ((fr(6.9), 4.0), (fr(7.35), 4.0), (fr(8.1), 0.25)):
    ne.inputs[1].default_value = e; ne.inputs[1].keyframe_insert('default_value', frame=f)
for o in brain:
    parent_to_head(o)
    for f, h in ((1, True), (fr(6.85), False), (fr(8.6), True)): o.hide_render = h; o.keyframe_insert('hide_render', frame=f)

# ---------------- "ugly face": warp the real face (big nose, droopy jaw, one eye higher) on "like your ugly face"
sc.frame_set(fr(9.8)); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
hp = head_pt()
def face_hit(dz, dx=0.0):
    o = Vector((hp.x + dx, 2.3, hp.z + dz))
    while True:
        h, loc, n, i, ob, mtx = sc.ray_cast(dg, o, Vector((0, 1, 0)))
        if not h: return None
        if ob in meshes: return loc
        o = loc + Vector((0, 1e-4, 0))
best = None
for dz in np.arange(-0.13, 0.03, 0.004):                           # nose tip = the face point nearest the mirror
    p = face_hit(dz)
    if p is not None and p.y > hp.y - 0.2 and (best is None or p.y < best.y): best = p
NOSE_P = best; print('NOSE', NOSE_P, 'HEAD', hp)
hgroup = HB if HB in meshes[0].vertex_groups else None
warps = []
for nm, frm, to, rad in (('nose', NOSE_P, NOSE_P + Vector((0, -0.045, -0.01)), 0.045),
                          ('jaw', NOSE_P + Vector((0, 0.03, -0.085)), NOSE_P + Vector((0, 0.02, -0.115)), 0.06),
                          ('eye', NOSE_P + Vector((0.032, 0.03, 0.035)), NOSE_P + Vector((0.032, 0.03, 0.05)), 0.025)):
    a = bpy.data.objects.new('WARP_%s_from' % nm, None); b = bpy.data.objects.new('WARP_%s_to' % nm, None)
    for e_, p in ((a, frm), (b, to)): sc.collection.objects.link(e_); e_.location = p; parent_to_head(e_)
    for o in meshes:
        w = o.modifiers.new('ugly_' + nm, 'WARP'); w.object_from = a; w.object_to = b; w.falloff_radius = rad
        w.falloff_type = 'SMOOTH'; w.use_volume_preserve = True
        if hgroup: w.vertex_group = hgroup
        for f, s_ in ((fr(9.45), 0.0), (fr(9.75), 1.0), (fr(10.5), 1.0), (fr(10.8), 0.0)):
            w.strength = s_; w.keyframe_insert('strength', frame=f)

ld = bpy.data.lights.new('FACE_FILL', 'AREA'); ld.size = 0.6; ld.color = (1.0, 0.85, 0.7)
fl = bpy.data.objects.new('FACE_FILL', ld); sc.collection.objects.link(fl)
fl.location = hp + Vector((0.15, -0.55, -0.25)); fl.rotation_mode = 'QUATERNION'; fl.rotation_quaternion = (hp - fl.location).to_track_quat('-Z', 'Y')
for f, e in ((fr(8.7), 0.0), (fr(9.2), 6.0), (fr(10.6), 6.0), (fr(11.0), 0.0)): ld.energy = e; ld.keyframe_insert('energy', frame=f)
# ---------------- camera: one continuous move (PLAN.txt framings), eased
REFLv = lambda p: REFL @ p
hp_s = {}
for f in range(1, N + 1): hp_s[f] = head_pt(f)
def H(f):                                                           # smoothed head point (no idle jitter in the camera)
    ks = [hp_s[min(N, max(1, f + k))] for k in range(-6, 7)]; return sum(ks, Vector()) / len(ks)
def HR(f): return REFL @ H(f)
# (time, position fn, look fn, lens)
K = [
 (0.00, lambda f: H(f) + Vector((0.32, 1.35, 0.32)), lambda f: HR(f), 24),       # far behind him (fast rush in)
 (0.75, lambda f: H(f) + Vector((0.20, 0.45, 0.10)), lambda f: HR(f), 32),       # over his shoulder ("mirror")
 (1.35, lambda f: BULB + Vector((0.06, 0.42, 0.24)), lambda f: H(f) + Vector((0, -0.35, -0.45)), 20),   # up behind the bulb on "dimly lit"
 (2.35, lambda f: BULB + Vector((0.10, 0.36, 0.20)), lambda f: H(f) + Vector((0.04, -0.40, -0.45)), 22),  # slow creep at the bulb
 (2.95, lambda f: CLOCK_C + Vector((0.28, 0.62, -0.05)), lambda f: CLOCK_C + Vector((0.0, 0.02, 0)), 34),   # the clock
 (3.45, lambda f: CLOCK_C + Vector((0.24, 0.52, -0.04)), lambda f: CLOCK_C + Vector((0.0, 0.02, 0)), 36),
 (3.95, lambda f: H(f) + Vector((0.21, 0.24, 0.05)), lambda f: HR(f) + Vector((0, 0, 0.0)), 50),   # into the mirror: creepy face
 (5.00, lambda f: H(f) + Vector((0.23, 0.24, 0.05)), lambda f: HR(f), 46),          # pull back a little: him + the creepy reflection
 (6.10, lambda f: H(f) + Vector((0.25, 0.32, 0.07)), lambda f: HR(f), 42),
 (6.85, lambda f: H(f) + Vector((0.56, 0.06, 0.04)), lambda f: H(f) + Vector((0, -0.02, 0)), 35),   # wrap round to his side: X-ray profile
 (7.40, lambda f: H(f) + Vector((0.36, 0.0, 0.03)), lambda f: H(f) + Vector((0, -0.02, 0.0)), 35),   # push in: the brain
 (8.25, lambda f: H(f) + Vector((0.31, 0.0, 0.03)), lambda f: H(f) + Vector((0, -0.02, 0.0)), 37),
 (8.85, lambda f: H(f) + Vector((0.40, -0.30, 0.02)), lambda f: H(f), 32),       # orbit to his front: the unchanging stare
 (9.35, lambda f: H(f) + Vector((0.26, -0.34, -0.02)), lambda f: H(f), 30),
 (9.85, lambda f: H(f) + Vector((0.05, -0.24, -0.13)), lambda f: H(f) + Vector((0, 0, -0.02)), 18),   # ugly face: close, low, wide
 (10.55, lambda f: H(f) + Vector((0.03, -0.21, -0.14)), lambda f: H(f) + Vector((0, 0, -0.02)), 18),
 (10.80, lambda f: H(f) + Vector((0.32, -0.02, 0.03)), lambda f: (H(f) + HR(f)) / 2, 40),
 (11.15, lambda f: H(f) + Vector((0.14, 0.17, 0.04)), lambda f: HR(f) + Vector((0, 0, -0.01)), 56),  # reflection close: parts dissolve
 (12.00, lambda f: H(f) + Vector((0.13, 0.13, 0.035)), lambda f: HR(f) + Vector((0, 0, -0.01)), 58),
 (13.30, lambda f: H(f) + Vector((0.12, 0.10, 0.03)), lambda f: HR(f) + Vector((0, 0, -0.01)), 72),  # slow push: the strange face
 (14.50, lambda f: H(f) + Vector((0.30, 0.85, 0.24)), lambda f: HR(f), 30),      # ending: slow pull back
]
def ease_out(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3
cam = camera((0, 0, 0), (0, 1, 0), 30); cam.data.clip_start = 0.005; cam.rotation_mode = 'QUATERNION'; qprev = None
for f in range(1, N + 1):
    t = T(f)
    i = max(j for j in range(len(K)) if K[j][0] <= t) if t < K[-1][0] else len(K) - 2
    a, b = K[i], K[i + 1]; u = (t - a[0]) / (b[0] - a[0])
    # travel segments (new framing) start fast and land soft; holds creep linearly-eased
    e = ease_out(u) if (b[0] - a[0]) < 1.0 or i == 0 else ss(u)
    p = a[1](f).lerp(b[1](f), e); l = a[2](f).lerp(b[2](f), e); lens = a[3] + (b[3] - a[3]) * e
    q = (l - p).to_track_quat('-Z', 'Y')
    if qprev is not None and q.dot(qprev) < 0: q.negate()
    qprev = q
    cam.location = p; cam.rotation_quaternion = q; cam.data.lens = lens
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); cam.data.keyframe_insert('lens', frame=f)
bpy.context.view_layer.update()

# ---------------- PS1 pass + render settings
B.ps1_apply(S['set'], 128, 0.5); ps1.textures(S['mset'], 128); ps1.decimate(S['mset'], 0.5); ps1.wobble(S['mset'])
ps1.textures(bulb + cobjs, 32); ps1.wobble(bulb + cobjs)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 12; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3; sc.cycles.transparent_max_bounces = 12; sc.render.use_motion_blur = False
sc.render.resolution_x, sc.render.resolution_y = 270, 480; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'
if MODE == 'proj':                                                   # screen positions for the red circles (circles.py)
    import json
    from bpy_extras.object_utils import world_to_camera_view
    def scr(p, r):
        c = world_to_camera_view(sc, cam, p); right = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
        e = world_to_camera_view(sc, cam, p + right * r)
        return [c.x, 1 - c.y, abs(e.x - c.x), c.z]
    out = {}
    pbH = arm.pose.bones[HB]; sc.frame_set(fr(7.3)); bpy.context.view_layer.update()
    Lc = (arm.matrix_world @ pbH.matrix).inverted() @ Hc
    for f in range(1, N + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        bc = arm.matrix_world @ pbH.matrix @ Lc
        out[f] = {'bulb': scr(BULB, 0.06), 'brain': scr(bc, 0.11),
                  'face': scr(wpos(arm2, 'Head') + Vector((0, 0, 0.09)), 0.15)}
    json.dump(out, open(X + '/proj.json', 'w')); print('proj done')
    os._exit(0)
if MODE == 'blend':
    bpy.ops.wm.save_as_mainfile(filepath=X + '/mirror.blend')
else:
    a, b = int(ARGS[1]), int(ARGS[2]); st = int(ARGS[3]) if len(ARGS) > 3 else 1
    FR = [int(x) for x in os.environ['FRAMES'].split(',')] if os.environ.get('FRAMES') else range(a, b + 1, st)
    for f in FR:
        sc.frame_set(f); p = X + '/lo/%04d.png' % f; sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        Image.fromarray(ps1.post_array(np.array(Image.open(p).convert('RGB')), (540, 960))).save(X + '/frames/%04d.png' % f)
os._exit(0)
