"""nyshark_short shared library (Blender 4.2 bpy). Reuses the iq30 PS1 pipeline (iq30_video/scripts: ps1.py, build*.py,
cast34/shot34 person(), sets34 street) + assets/characters/psx faces + mocap/."""
import sys, os, math, json
REPO = '/home/user/My-videos'
for p in (REPO + '/iq30_video/scripts', REPO + '/mocap', REPO + '/assets/characters/psx', os.path.dirname(os.path.abspath(__file__))):
    if p not in sys.path: sys.path.insert(0, p)
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix, Euler
import build, build34, cast34, faces, mocap, ps1
from build import mat, obj_from_bm, noise_image
P = build34.P
VID = REPO + '/nyshark_short'
X = '/tmp/claude-0/x'
FPS = 24
def fr(t): return int(round(t * FPS)) + 1
def ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
def ease_out(u, k=2.4): u = min(1.0, max(0.0, u)); return 1 - (1 - u) ** k
def lerp(a, b, u): return Vector(a).lerp(Vector(b), u) if hasattr(a, '__len__') else a + (b - a) * u

# timing (Whisper small.en on nyshark_voice_final.wav, audio/whisper_words.json)
SHOTS = {1: (1, 78), 2: (79, 101), 3: (102, 159), 4: (160, 186), 5: (187, 227), 6: (228, 273)}
F_NEWYORKER = fr(1.72); F_SUBSCRI = fr(8.90); F_CUT = 228

# ---------------- characters ----------------
faces.FACES.append('evil grin') if 'evil grin' not in faces.FACES else None
build34.EXTRA_SRC['girl'] = (P + 'psx_soviet_schoolgirl/source/pioner_anim.blend', P + 'psx_soviet_schoolgirl/textures/color_pionerka.png', 'psx_soviet_schoolgirl')
cast34.FOLDER['girl'] = 'psx_soviet_schoolgirl'
cast34.CAST['newyorker'] = ('male02', 'newyorker', 1.77, False, 'The New Yorker - psx_male_02 (roommate face) + approved evil grin, white tee with heart-skyline print')
cast34.CAST['blond'] = ('girl', 'suit', 1.80, False, 'The subscribe guy - blond man (approved sheet_blond_man faces on psx_soviet_schoolgirl), charcoal suit + tie')
import shot34

def clean_rig(arm, meshes):
    """drop the blend's IK/target constraints and helper bones' influence, the briefcase, old actions."""
    for pb in arm.pose.bones:
        for c in list(pb.constraints): pb.constraints.remove(c)
    if arm.animation_data: arm.animation_data.action = None
    ren = {'spine': 'Hips', 'spine.001': 'Spine', 'spine.002': 'Spine1', 'spine.003': 'Spine2', 'spine.004': 'Neck', 'spine.006': 'Head'}
    for b in arm.data.bones:
        if b.name in ren: b.name = ren[b.name]
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones; eb['thigh.R'].use_connect = False; eb['thigh.R'].parent = eb['Hips']
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
    for o in list(meshes):
        if len(o.data.vertices) < 60:          # briefcase plate
            meshes.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    return meshes

def person(role, items, start_frame, at, heading, floor_z=0.0, smooth=1.5):
    if role == 'blond':
        orig = cast34.load_role
        def lr(r):
            arm, ms, ex = orig(r); clean_rig(arm, ms); return arm, ms, ex
        shot34.load_role = lr
        try: return shot34.person(role, items, start_frame, at, heading, floor_z, smooth)
        finally: shot34.load_role = orig
    return shot34.person(role, items, start_frame, at, heading, floor_z, smooth)

def face_key(ms, f, name):
    faces.key(ms, f, name)

# ---------------- shark ----------------
SHARK_FBX = X + '/shark/source/Shark_GreatWhite.fbx'; SHARK_TEX = X + '/shark/textures/Body.002-color.png'
def shark_tex():
    """great-white colours: the stylized texture's pink back -> slate grey, belly stays white (luminance kept)."""
    out = X + '/shark/body_grey.png'
    if os.path.exists(out): return out
    from PIL import Image
    a = np.array(Image.open(SHARK_TEX).convert('RGB')).astype(np.float32)
    lum = a.mean(2, keepdims=True); belly = (a[..., 2:3] > a[..., 0:1] + 4)
    grey = lum / 255.0 * np.array([150, 160, 172]) * 0.95
    a = np.where(belly, a, grey)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out); return out

def load_shark(name='SHARK', length=6.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=SHARK_FBX)
    objs = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in objs if o.type == 'ARMATURE'][0]; ms = [o for o in objs if o.type == 'MESH']
    arm.name = name
    for o in ms: o.name = name + '_' + o.name
    img = bpy.data.images.load(shark_tex(), check_existing=True)
    for o in ms:
        for s in o.material_slots:
            m = s.material; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
            if m.name.startswith('Body'):
                ti = [n for n in nt.nodes if n.type == 'TEX_IMAGE']
                ti = ti[0] if ti else nt.nodes.new('ShaderNodeTexImage')
                ti.image = img; nt.links.new(ti.outputs[0], b.inputs['Base Color'])
            for n in list(nt.nodes):
                if n.type == 'NORMAL_MAP': nt.nodes.remove(n)
            b.inputs['Roughness'].default_value = 0.75; b.inputs['Specular IOR Level'].default_value = 0.25
            for n in nt.nodes:
                if n.type == 'TEX_IMAGE': n.interpolation = 'Closest'
        for p in o.data.polygons: p.use_smooth = False
    # scale: model is ~6.7 m nose-to-tail
    lo, hi = build34.eval_bbox(ms); L = max(hi.x - lo.x, hi.y - lo.y)
    arm.scale = arm.scale * (length / L); bpy.context.view_layer.update()
    ps1.textures(ms, 128); ps1.wobble(ms, 0.006)
    if arm.animation_data is None: arm.animation_data_create()
    arm.animation_data.action = None
    return arm, ms

def masked_action(an, drop=('Tail', 'Spine 1', 'Main Control')):
    """copy of a shark action without the fcurves of the dropped bones (keeps the body straight, only jaw/head move)."""
    src = bpy.data.actions['Shark Rig|' + an]; nm = src.name + '_mask_' + '_'.join(d[:4] for d in drop)
    if nm in bpy.data.actions: return bpy.data.actions[nm]
    a = src.copy(); a.name = nm
    for fc in list(a.fcurves):
        if any('pose.bones["%s' % d in fc.data_path for d in drop): a.fcurves.remove(fc)
    return a

def shark_clips(arm, clips):
    """clips: [(action short name, scene_frame_start, act_start, act_end, speed, blend_in)] -> NLA strips"""
    ad = arm.animation_data or arm.animation_data_create(); ad.action = None
    for i, (an, f0, a0, a1, sp, bi) in enumerate(clips):
        act = bpy.data.actions['Shark Rig|' + an] if ('Shark Rig|' + an) in bpy.data.actions else bpy.data.actions[an]
        tr = ad.nla_tracks.new(); tr.name = 'T%d' % i
        st = tr.strips.new('S%d' % i, int(f0), act)
        st.action_frame_start = a0; st.action_frame_end = a1; st.scale = 1.0 / sp
        st.blend_type = 'REPLACE'; st.extrapolation = 'HOLD_FORWARD' if i == 0 else 'HOLD_FORWARD'
        st.blend_in = bi; st.use_auto_blend = False
    return ad

def shark_root_keys(arm, keys):
    """keys: [(frame, loc, rot_euler_deg)] for the rig object (world placement)."""
    for f, loc, rot in keys:
        arm.location = loc; arm.rotation_euler = [math.radians(a) for a in rot]
        arm.keyframe_insert('location', frame=f); arm.keyframe_insert('rotation_euler', frame=f)

def bone_world(arm, bone, f=None):
    if f is not None: bpy.context.scene.frame_set(f)
    pb = arm.pose.bones[bone]; return arm.matrix_world @ pb.head, arm.matrix_world @ pb.tail

# ---------------- snail ----------------
SNAIL_GLB = X + '/snail/source/basical_snail.glb'
def repair_snail_texture():
    """the uploaded zip is damaged (zeroed blocks): the colour texture decodes only for its top 200 rows.
    Rows below are rebuilt from the readable rows' shell/skin palette (bands + noise), see CREDITS.md."""
    out = X + '/snail/Image_0_repaired.png'
    if os.path.exists(out): return out
    from PIL import Image
    a = np.array(Image.open(X + '/snail/partial_color.png').convert('RGB')).astype(np.float32)
    good = a[:200]
    rng = np.random.default_rng(3)
    H, W = 1024, 1024; yy, xx = np.mgrid[0:H, 0:W]
    shell_a = np.array([122, 84, 52]); shell_b = np.array([176, 132, 84]); shell_c = np.array([88, 60, 38])
    band = 0.5 + 0.5 * np.sin(yy / 9.0 + np.sin(xx / 37.0) * 2.0)
    stripe = (np.sin(xx / 14.0 + yy / 40.0) > 0.75).astype(np.float32)
    col = shell_a * (1 - band[..., None]) + shell_b * band[..., None]
    col = col * (1 - 0.6 * stripe[..., None]) + shell_c * 0.6 * stripe[..., None]
    col += rng.normal(0, 7, (H, W, 1))
    col[:200] = good
    Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).save(out)
    return out

def load_snail(name='SNAIL', length=0.03):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=SNAIL_GLB)
    objs = [o for o in bpy.data.objects if o not in before]
    ms = [o for o in objs if o.type == 'MESH']
    img = bpy.data.images.load(repair_snail_texture(), check_existing=True)
    for o in ms:
        o.name = name
        for s in o.material_slots:
            m = s.material; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
            for n in list(nt.nodes):
                if n.type in ('NORMAL_MAP',) or (n.type == 'TEX_IMAGE' and n.image and n.image.name != 'Image_0'): pass
            texs = [n for n in nt.nodes if n.type == 'TEX_IMAGE']
            ti = None
            for n in texs:
                if b.inputs['Base Color'].is_linked and b.inputs['Base Color'].links[0].from_node == n: ti = n
            if ti is None:
                ti = nt.nodes.new('ShaderNodeTexImage'); nt.links.new(ti.outputs[0], b.inputs['Base Color'])
            ti.image = img; ti.interpolation = 'Closest'
            for n in texs:
                if n is not ti: nt.nodes.remove(n)
            for l in list(b.inputs['Normal'].links): nt.links.remove(l)
            for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
            b.inputs['Roughness'].default_value = 0.35; b.inputs['Specular IOR Level'].default_value = 0.6
        if o.data.shape_keys:
            for kb in o.data.shape_keys.key_blocks: kb.value = 0.0
            if o.data.shape_keys.animation_data: o.data.shape_keys.animation_data_clear()
    root = objs[0] if len(objs) == 1 else [o for o in objs if o.parent is None][0]
    lo, hi = build34.eval_bbox(ms); L = max(hi.x - lo.x, hi.y - lo.y)
    root.scale = root.scale * (length / L); bpy.context.view_layer.update()
    ps1.textures(ms, 128); ps1.wobble(ms, 0.0004)
    return root, ms

# ---------------- look / render ----------------
def new_scene(f0, f1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = f0; sc.frame_end = f1
    return sc

def make_cam(fn, f0, f1, name='CAM'):
    sc = bpy.context.scene
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name)); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_start = 0.01; cam.data.clip_end = 2000; cam.data.sensor_width = 36
    for f in range(f0, f1 + 1):
        pos, look, lens = fn(f)[:3]; roll = fn(f)[3] if len(fn(f)) > 3 else 0.0
        shot34.key_cam(cam, f, pos, look, lens, roll)
    for fc in cam.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    for fc in cam.data.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    return cam

def underwater_comp(fog=(0.05, 0.32, 0.36), start=1.0, depth=26.0):
    sc = bpy.context.scene; vl = sc.view_layers[0]; vl.use_pass_mist = True
    w = sc.world; w.mist_settings.start = start; w.mist_settings.depth = depth; w.mist_settings.falloff = 'QUADRATIC'
    sc.use_nodes = True; nt = sc.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers'); co = nt.nodes.new('CompositorNodeComposite')
    mx = nt.nodes.new('CompositorNodeMixRGB'); mx.inputs[2].default_value = (*fog, 1)
    nt.links.new(rl.outputs['Mist'], mx.inputs[0]); nt.links.new(rl.outputs['Image'], mx.inputs[1]); nt.links.new(mx.outputs[0], co.inputs[0])

def render_frames(OUT, F0, F1, samples=16, step=1, frames=None, W=270, H=480, post=(540, 960)):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 3; sc.cycles.use_adaptive_sampling = True
    sc.render.use_motion_blur = False; sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'
    sc.render.filter_size = 0.01; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100
    sc.render.threads_mode = 'FIXED'; sc.render.threads = 4
    os.makedirs(OUT + '/lo', exist_ok=True); os.makedirs(OUT + '/frames', exist_ok=True)
    for f in (frames or range(F0, F1 + 1, step)):
        sc.frame_set(f); p = OUT + '/lo/%04d.png' % f; sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        ps1.post(p, OUT + '/frames/%04d.png' % f, post)

def sun(rot, energy, color=(1, 0.96, 0.9)): return build.sun(rot, energy, color)
def world(color, strength=1.0): return build.world(color, strength)

# ---------------- underwater set ----------------
def underwater_set(center=(0, 10, 0), seed=5, n_part=220, rays=9, floor_z=-22.0, surf_z=14.0):
    """open ocean: blue-green world, bright surface above, sandy floor far below, light rays (soft emissive
    shafts), floating particles. Fog = mist pass mixed in the compositor (underwater_comp)."""
    rng = np.random.default_rng(seed); objs = []
    w = bpy.data.worlds.new('SEA'); bpy.context.scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.30, 0.34, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.2
    # sun from above (through the surface)
    sn = build.sun((12, 6, 20), 4.0, (0.75, 0.95, 1.0))
    c = Vector(center)
    # sandy floor
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=40, y_segments=40, size=120)
    for v in bm.verts: v.co.z = 0.6 * math.sin(v.co.x * 0.15) * math.cos(v.co.y * 0.11)
    fl = obj_from_bm(bm, 'SEAFLOOR', mat('sand', (0.55, 0.5, 0.36), rough=1.0, img=noise_image('sandn', (0.55, 0.5, 0.36), 0.06, 32, 7)))
    fl.location = (c.x, c.y, floor_z); objs.append(fl)
    # surface (seen from below): bright, slightly wavy
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=30, y_segments=30, size=150)
    for v in bm.verts: v.co.z = 0.3 * math.sin(v.co.x * 0.4) * math.cos(v.co.y * 0.33)
    sm = mat('seasurf', (0.5, 0.85, 0.9), rough=0.3, emit=1.6)
    su = obj_from_bm(bm, 'SURFACE', sm); su.location = (c.x, c.y, surf_z); objs.append(su)
    # light rays: long thin quads from the surface down, emission fading with depth (transparent mix)
    rm = bpy.data.materials.new('ray'); rm.use_nodes = True; nt = rm.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); mix = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (0.7, 1.0, 0.95, 1); em.inputs[1].default_value = 1.0
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['UV'], sep.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0.0; mr.inputs[2].default_value = 1.0; mr.inputs[3].default_value = 0.0; mr.inputs[4].default_value = 0.22
    nt.links.new(sep.outputs['Y'], mr.inputs[0])
    edge = nt.nodes.new('ShaderNodeMath'); edge.operation = 'MULTIPLY'
    sx = nt.nodes.new('ShaderNodeMath'); sx.operation = 'SINE'; mxp = nt.nodes.new('ShaderNodeMath'); mxp.operation = 'MULTIPLY'; mxp.inputs[1].default_value = math.pi
    nt.links.new(sep.outputs['X'], mxp.inputs[0]); nt.links.new(mxp.outputs[0], sx.inputs[0])
    nt.links.new(sx.outputs[0], edge.inputs[0]); nt.links.new(mr.outputs[0], edge.inputs[1])
    nt.links.new(edge.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], o_.inputs[0])
    rm.blend_method = 'BLEND' if hasattr(rm, 'blend_method') else None
    for i in range(rays):
        bm = bmesh.new(); L = 30.0; wdt = rng.uniform(0.6, 1.6)
        vs = [bm.verts.new(p) for p in ((-wdt / 2, 0, 0), (wdt / 2, 0, 0), (wdt / 2 * 1.8, 0, -L), (-wdt / 2 * 1.8, 0, -L))]
        f = bm.faces.new(vs); uv = bm.loops.layers.uv.new()
        for l, (u, v) in zip(f.loops, ((0, 1), (1, 1), (1, 0), (0, 0))): l[uv].uv = (u, v)
        r = obj_from_bm(bm, 'RAY%d' % i, rm)
        r.location = (c.x + rng.uniform(-14, 14), c.y + rng.uniform(-6, 16), surf_z)
        r.rotation_euler = (math.radians(rng.uniform(-14, -6)), math.radians(rng.uniform(-10, 10)), math.radians(rng.uniform(-30, 30)))
        r.visible_shadow = False; objs.append(r)
    # particles: tiny bright flecks drifting slowly
    pm = mat('fleck', (0.85, 0.95, 0.9), rough=0.5, emit=0.6)
    for i in range(n_part):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=0, radius=rng.uniform(0.012, 0.03))
        p = obj_from_bm(bm, 'FLECK%d' % i, pm)
        p0 = c + Vector((rng.uniform(-9, 9), rng.uniform(-10, 18), rng.uniform(-6, 6)))
        dv = Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), rng.uniform(-0.05, 0.12)))
        p.location = p0; p.keyframe_insert('location', frame=1); p.location = p0 + dv * 12; p.keyframe_insert('location', frame=289)
        for fc in p.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        p.visible_shadow = False; objs.append(p)
    return objs

# ---------------- beach / sea ----------------
SEA_Z = 0.98          # water level (waist-deep on the 1.80 m man standing on the sea floor at z=0)
def beach_set(seed=1):
    """open sea with a horizon, gentle animated waves (ocean modifier, low-res for the PS1 look), sea floor at z=0,
    bright daylight sky."""
    objs = []
    w = bpy.data.worlds.new('SKY'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.75, 0.86, 0.95, 1); cr.color_ramp.elements[1].color = (0.22, 0.48, 0.92, 1)
    cr.color_ramp.elements[1].position = 0.45
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 1.0
    build.sun((52, 0, -25), 3.6, (1.0, 0.96, 0.88))
    # sea floor (sand) - hidden under the opaque water, keeps feet ON a surface
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=4, y_segments=4, size=60)
    fl = obj_from_bm(bm, 'SEAFLOOR', mat('sandfloor', (0.5, 0.45, 0.32), rough=1.0)); objs.append(fl)
    # sea: ocean-modified grid
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=1)
    sea = obj_from_bm(bm, 'SEA', None)
    m = bpy.data.materials.new('sea'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.03, 0.2, 0.26, 1); b.inputs['Roughness'].default_value = 0.28; b.inputs['Specular IOR Level'].default_value = 0.12
    sea.data.materials.clear(); sea.data.materials.append(m)
    om = sea.modifiers.new('ocean', 'OCEAN'); om.geometry_mode = 'GENERATE'; om.resolution = 6; om.spatial_size = 40; om.size = 1.0
    om.repeat_x = 10; om.repeat_y = 10; om.wave_scale = 0.35; om.choppiness = 0.6; om.wind_velocity = 6; om.random_seed = seed
    om.time = 1.0; om.keyframe_insert('time', frame=1); om.time = 1.0 + 300 / 24.0; om.keyframe_insert('time', frame=301)
    for fc in sea.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    sea.location = (-200, -150, SEA_Z)
    objs.append(sea)
    # far horizon plane so the sea reaches the sky
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=6000)
    far = obj_from_bm(bm, 'FARSEA', m); far.location = (0, 0, SEA_Z - 0.25); objs.append(far)
    return objs

def drops(name, specs, mat_=None, g=9.81):
    """water droplets/splash: specs = [(f0, p0, v0, radius, life_frames)] ballistic; hidden before f0 and after
    landing back in the water (z < SEA_Z) or life end. Returns objects."""
    mat_ = mat_ or mat('splash', (0.88, 0.95, 0.98), rough=0.2, emit=0.8)
    out = []
    for i, (f0, p0, v0, r, life) in enumerate(specs):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        o = obj_from_bm(bm, '%s%d' % (name, i), mat_); o.visible_shadow = False
        p0 = Vector(p0); v0 = Vector(v0)
        def key_vis(f, vis):
            o.hide_render = not vis; o.keyframe_insert('hide_render', frame=f)
        key_vis(1, False); key_vis(f0, True)
        end = f0 + life
        for f in range(f0, f0 + life + 1):
            t = (f - f0) / FPS; p = p0 + v0 * t + Vector((0, 0, -0.5 * g * t * t))
            o.location = p; o.keyframe_insert('location', frame=f)
            if f > f0 + 2 and p.z < SEA_Z - 0.05: end = f; break
        key_vis(end, False)
        out.append(o)
    return out

def foam_ring(name, f0, center, r0, r1, life, height=0.12):
    """white foam ring spreading on the water surface (flattened torus), fades by shrinking its thickness."""
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=False, radius=1.0, segments=20)
    o = obj_from_bm(bm, name, mat('foam', (0.92, 0.95, 0.96), rough=0.6, emit=0.15))
    o.modifiers.new('sol', 'SOLIDIFY').thickness = 0.25
    o.hide_render = True; o.keyframe_insert('hide_render', frame=1); o.hide_render = False; o.keyframe_insert('hide_render', frame=f0)
    for f in range(f0, f0 + life + 1):
        u = ease_out((f - f0) / life, 2.0); r = r0 + (r1 - r0) * u
        o.location = (center[0], center[1], SEA_Z + 0.02); o.scale = (r, r, height * (1 - 0.7 * u) / 0.25 * 0.25 + 0.02)
        o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
    return o

def subscribe_button_texture(path):
    """pixel-art button face (160x40 px, retro 16-bit look): red with dark border, highlight/shade rows,
    pixel bell icon and the word SUBSCRIBE in the built 5x7 bitmap font (owner 2026-12-09: retro style)."""
    from PIL import Image
    import retrofont
    W, H = 160, 40
    a = np.zeros((H, W, 3), np.uint8); a[:] = (205, 22, 18)
    a[:3, :] = a[-3:, :] = (85, 0, 0); a[:, :3] = a[:, -3:] = (85, 0, 0)
    a[3:6, 3:-3] = (255, 92, 70); a[-6:-3, 3:-3] = (140, 6, 6)
    a[3:-3, 3:5] = (240, 70, 55); a[3:-3, -5:-3] = (150, 8, 8)
    bell = ["0000110000", "0001111000", "0011111100", "0111111110", "0111111110", "0111111110",
            "0111111110", "1111111111", "1111111111", "0000000000", "0000110000"]
    bm_ = np.array([[c == '1' for c in r] for r in bell]).repeat(2, 0).repeat(2, 1)
    def stamp(m, x, y, col, sh=(95, 0, 0)):
        h, w = m.shape
        sl = a[y + 2:y + 2 + h, x + 2:x + 2 + w]; sl[m] = sh
        sl = a[y:y + h, x:x + w]; sl[m] = col
    stamp(bm_, 12, 9, (255, 255, 255))
    tm = retrofont.mask('SUBSCRIBE').repeat(2, 0).repeat(2, 1)
    stamp(tm, 40, 13, (255, 255, 255))
    Image.fromarray(a).save(path)
    return path

def subscribe_button(name='SUB'):
    """retro SUBSCRIBE button (owner 2026-12-09): chunky low-poly red block, pixel-art face texture (nearest filtering,
    pixel bell + 5x7 pixel letters), no YouTube logo (owner override 5)."""
    tex = subscribe_button_texture('/tmp/claude-0/x/subscribe_retro.png')
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(1.28, 0.10, 0.32), verts=bm.verts[:])
    # chunky 1-segment chamfer on the edges (blocky, PS1 style)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.025, segments=1, affect='EDGES')
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        front = f.normal.y < -0.9
        f.material_index = 0 if front else 1
        for l in f.loops:
            x, _, z = l.vert.co
            l[uv].uv = ((x / 1.28 + 0.5), (z / 0.32 + 0.5)) if front else (0.5, 0.5)
    face = bpy.data.materials.new(name + '_face'); face.use_nodes = True; nt = face.node_tree
    bs = nt.nodes['Principled BSDF']; im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(tex)
    im.interpolation = 'Closest'; nt.links.new(im.outputs['Color'], bs.inputs['Base Color'])
    nt.links.new(im.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 0.35
    bs.inputs['Roughness'].default_value = 0.7
    side = mat('subred_side', (0.45, 0.01, 0.01), rough=0.7, emit=0.1)
    body = obj_from_bm(bm, name + '_body', face); body.data.materials.append(side)
    for p in body.data.polygons: p.use_smooth = False
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    body.parent = root
    return root, [body]

def tie_on_chest(arm, ms, f, color=(0.45, 0.03, 0.05)):
    """built necktie (knot + blade) lying ON the shirt front, Child Of the chest bone (Spine2)."""
    sc = bpy.context.scene; sc.frame_set(f); bpy.context.view_layer.update()
    ch = [b for b in arm.pose.bones if mocap.canonical(b.name) == 'Spine2'][0]
    nk = [b for b in arm.pose.bones if mocap.canonical(b.name) == 'Neck'][0]
    W = arm.matrix_world; top = W @ nk.head
    side, fwd, _ = build.body_axes(arm)
    dg = bpy.context.evaluated_depsgraph_get()
    def surf(z_off):
        p = top + Vector((0, 0, z_off)) + fwd * 0.5
        best = None
        for o in ms:
            e = o.evaluated_get(dg); mi = e.matrix_world.inverted()
            ok, loc, nrm, _ = e.ray_cast(mi @ p, (mi.to_3x3() @ (-fwd)).normalized())
            if ok:
                wl = e.matrix_world @ loc
                if best is None or (wl - p).length < (best - p).length: best = wl
        return best
    pts = [surf(z) for z in (-0.06, -0.11, -0.2, -0.3)]
    pts = [p for p in pts if p is not None]
    m = mat('tie', color, rough=0.5)
    bm = bmesh.new(); prof = []
    widths = [0.018, 0.022, 0.028, 0.032]
    for i, p in enumerate(pts):
        w = widths[min(i, 3)]; q = p + fwd * 0.008
        prof.append((bm.verts.new(q - side * w), bm.verts.new(q + side * w)))
    tip = pts[-1] + fwd * 0.008 + Vector((0, 0, -0.035)); vt = bm.verts.new(tip)
    for a, b in zip(prof[:-1], prof[1:]): bm.faces.new((a[0], a[1], b[1], b[0]))
    bm.faces.new((prof[-1][0], prof[-1][1], vt))
    tie = obj_from_bm(bm, 'TIE', m); so = tie.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.006; so.offset = 1.0
    c = tie.constraints.new('CHILD_OF'); c.target = arm; c.subtarget = ch.name
    c.inverse_matrix = (arm.matrix_world @ ch.matrix).inverted()
    return tie


def splash_crown(name, f0, center, r0, r1, hmax, life, seg=64):
    """white splash crown (open, jagged-rim cylinder flaring outward) that shoots up and collapses back into the sea."""
    rng = np.random.default_rng(len(name) * 31 + f0)
    bm = bmesh.new(); rings = []
    for k in range(5):
        t = k / 4.0; ring = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            flare = 1.0 + 0.55 * t * t + (0.12 * rng.uniform(-1, 1) * t)
            z = t * (1.0 + ((0.28 if j % 2 else -0.08) + 0.18 * rng.uniform(-1, 1) if k == 4 else 0.0))
            ring.append(bm.verts.new((math.cos(a) * flare, math.sin(a) * flare, z)))
        rings.append(ring)
    for k in range(4):
        for j in range(seg):
            bm.faces.new((rings[k][j], rings[k][(j + 1) % seg], rings[k + 1][(j + 1) % seg], rings[k + 1][j]))
    m = bpy.data.materials.get('crown_water') or mat('crown_water', (0.86, 0.94, 0.98), rough=0.2, emit=0.25)
    if 'mixed' not in m:   # see-through spray sheet: 45% transparent
        nt = m.node_tree; out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]; src = out.inputs['Surface'].links[0].from_socket
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.55
        nt.links.new(src, mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface']); m['mixed'] = 1
    o = obj_from_bm(bm, name, m); o.visible_shadow = False
    o.modifiers.new('sol', 'SOLIDIFY').thickness = 0.03
    o.hide_render = True; o.keyframe_insert('hide_render', frame=1); o.hide_render = False; o.keyframe_insert('hide_render', frame=f0)
    for f in range(f0, f0 + life + 1):
        u = (f - f0) / life
        h = hmax * math.sin(math.pi * min(1.0, u * 1.15)) if u < 0.87 else 0.0
        r = r0 + (r1 - r0) * (1 - (1 - u) ** 2)
        o.location = (center[0], center[1], SEA_Z - 0.05); o.scale = (r, r, max(h, 0.001))
        o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
    o.hide_render = True; o.keyframe_insert('hide_render', frame=f0 + life)
    return o


ARM_CHAIN = ('Hips', 'Spine', 'Spine1', 'Spine2', 'LeftShoulder', 'RightShoulder', 'LeftArm', 'RightArm', 'LeftForeArm', 'RightForeArm', 'LeftHand', 'RightHand')
def smooth_arm(arm, sigma=2.0, strong=3.5):
    """gaussian-filter every bone's quaternion curve (removes mocap frame-to-frame jitter, keeps the motion);
    the root..hand chain (where the hand position jitter adds up) gets the stronger filter, root location too."""
    act = arm.animation_data.action
    for pb in arm.pose.bones:
        if mocap.canonical(pb.name) == 'Hips':
            for i in range(3):
                fc = act.fcurves.find('pose.bones["%s"].location' % pb.name, index=i)
                if fc is None or len(fc.keyframe_points) < 8: continue
                f0 = int(fc.keyframe_points[0].co[0]); f1 = int(fc.keyframe_points[-1].co[0])
                x = np.array([fc.evaluate(f) for f in range(f0, f1 + 1)]); r = int(3 * strong) + 1
                if len(x) <= r + 2: continue
                pad = np.concatenate([2 * x[:1] - x[r:0:-1], x, 2 * x[-1:] - x[-2:-r - 2:-1]]); xs = mocap.smooth(pad, strong)[r:r + len(x)]
                fc.keyframe_points.clear(); fc.keyframe_points.add(len(xs))
                fc.keyframe_points.foreach_set('co', np.stack([np.arange(f0, f1 + 1, dtype=float), xs], 1).ravel()); fc.update()
    for pb in arm.pose.bones:
        sg = strong if mocap.canonical(pb.name) in ARM_CHAIN else sigma
        fcs = [act.fcurves.find('pose.bones["%s"].rotation_quaternion' % pb.name, index=i) for i in range(4)]
        if any(fc is None for fc in fcs) or len(fcs[0].keyframe_points) < 8: continue
        f0 = int(min(fc.keyframe_points[0].co[0] for fc in fcs)); f1 = int(max(fc.keyframe_points[-1].co[0] for fc in fcs))
        q = np.array([[fc.evaluate(f) for fc in fcs] for f in range(f0, f1 + 1)])
        for t in range(1, len(q)):
            if (q[t] * q[t - 1]).sum() < 0: q[t] *= -1
        r = int(3 * sg) + 1
        if len(q) <= r + 2: continue
        pad = np.concatenate([2 * q[:1] - q[r:0:-1], q, 2 * q[-1:] - q[-2:-r - 2:-1]])
        qs = mocap.smooth(pad, sg)[r:r + len(q)]; qs /= np.linalg.norm(qs, axis=1, keepdims=True)
        for i, fc in enumerate(fcs):
            fc.keyframe_points.clear(); fc.keyframe_points.add(len(qs))
            fc.keyframe_points.foreach_set('co', np.stack([np.arange(f0, f1 + 1, dtype=float), qs[:, i]], 1).ravel())
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
            fc.update()


def build_rifle(name='RIFLE', length=1.0):
    """hunting rifle prop (built in code, no model available - CLAUDE.md 2: small props): shaped walnut stock with butt,
    comb, pistol grip and forend (extruded profile, bevelled), steel receiver, round barrel with muzzle, bolt handle,
    trigger + guard, scope with bells and two rings. Butt at z=0, muzzle at z=length, top (sights) toward +Y, width X."""
    wood = mat('walnut', (0.30, 0.13, 0.05), rough=0.45, img=noise_image('walnut', (0.30, 0.13, 0.05), 0.07, 64, 3))
    steel = mat('gunsteel', (0.05, 0.05, 0.055), rough=0.3, spec=0.7)
    for m in (steel,):
        b = m.node_tree.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = 0.85
    parts = []
    # stock profile in (y, z): butt plate -> comb -> wrist/grip -> receiver gap -> forend
    prof = [(-0.075, 0.0), (0.045, 0.0), (0.05, 0.06), (0.04, 0.24), (0.03, 0.30), (0.025, 0.33),
            (0.0, 0.48), (0.005, 0.50), (0.012, 0.76), (-0.012, 0.77), (-0.02, 0.50), (-0.035, 0.47),
            (-0.045, 0.40), (-0.06, 0.36), (-0.045, 0.33), (-0.03, 0.30), (-0.05, 0.12), (-0.075, 0.02)]
    bm = bmesh.new(); vs = [bm.verts.new((-0.018, y, z)) for y, z in prof]; f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f]); 
    for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]: v.co.x += 0.036
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-6], offset=0.008, segments=2, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    stock = obj_from_bm(bm, name + '_stock', wood); parts.append(stock)
    def cyl(r1, r2, z0, z1, y, nm, m, seg=12, x=0.0):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=z1 - z0)
        o = obj_from_bm(bm, nm, m); o.location = (x, y, (z0 + z1) / 2); parts.append(o); return o
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(0.032, 0.045, 0.17), verts=bm.verts[:])
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.004, segments=2, affect='EDGES')
    rec = obj_from_bm(bm, name + '_receiver', steel); rec.location = (0, 0.028, 0.405); parts.append(rec)
    cyl(0.013, 0.011, 0.47, 1.0, 0.032, name + '_barrel', steel)
    cyl(0.0135, 0.0135, 0.975, 1.0, 0.032, name + '_muzzle', steel)
    cyl(0.017, 0.017, 0.38, 0.58, 0.088, name + '_scope', steel)
    cyl(0.017, 0.026, 0.58, 0.63, 0.088, name + '_bellF', steel)
    cyl(0.024, 0.017, 0.33, 0.38, 0.088, name + '_bellR', steel)
    for zz in (0.40, 0.56):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(0.02, 0.04, 0.014), verts=bm.verts[:])
        o = obj_from_bm(bm, name + '_ring', steel); o.location = (0, 0.06, zz); parts.append(o)
    bolt = cyl(0.005, 0.005, -0.03, 0.03, 0.03, name + '_bolt', steel); bolt.rotation_euler = (0, math.radians(90), 0)
    bolt.location = (0.03, 0.03, 0.36)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.009)
    knob = obj_from_bm(bm, name + '_knob', steel); knob.location = (0.06, 0.03, 0.36); parts.append(knob)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, segments=14, radius=0.024)
    guard = obj_from_bm(bm, name + '_guard', steel); guard.modifiers.new('s', 'SKIN')
    guard.rotation_euler = (0, math.radians(90), 0); guard.location = (0, -0.03, 0.40); guard.scale = (1.3, 0.9, 1); parts.append(guard)
    for v in guard.data.skin_vertices[0].data: v.radius = (0.003, 0.003)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(0.006, 0.02, 0.008), verts=bm.verts[:])
    trig = obj_from_bm(bm, name + '_trigger', steel); trig.location = (0, -0.022, 0.405); parts.append(trig)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for p in parts:
        p.parent = root
        for pl in p.data.polygons: pl.use_smooth = p is not stock
    root.scale = (length, length, length)
    return root, parts


def evil_grin_decal(sn, center, width, frames, name='GRIN'):
    """evil cartoon grin on the snail's head front: dark mouth crescent with a row of white pointed teeth, projected
    onto the head surface (raycast along +Y in the snail's local space), vertex-parented (3 head verts) so it rides
    the head's shape-key motion. center/width in snail-local units."""
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(sn, dg)        # local space of the evaluated (rest) mesh
    cx, cz = center; n = 14
    def surf(x, z, off):
        hit = bvh.ray_cast(Vector((x, -1.5, z)), Vector((0, 1, 0)))
        if hit[0] is None or hit[0].y > -0.45: return None          # only the head front (not an eye stalk)
        return hit[0] + Vector((0, -off, 0))
    bm = bmesh.new()
    up, lo = [], []
    for i in range(n + 1):
        u = i / n; x = cx + (u - 0.5) * width; s = (2 * u - 1)
        zu = cz + 0.045 * s * s * 1.2 - 0.005          # upper lip line: corners curl up
        zl = cz - 0.075 * (1 - s * s) + 0.045 * s * s  # lower lip: deep in the middle, meets the corners
        up.append(surf(x, zu, 0.002)); lo.append(surf(x, zl, 0.002))
    ok = [i for i in range(n + 1) if up[i] is not None and lo[i] is not None]
    vu = {i: bm.verts.new(up[i]) for i in ok}; vl = {i: bm.verts.new(lo[i]) for i in ok}
    for a, b in zip(ok[:-1], ok[1:]):
        if b == a + 1: bm.faces.new((vu[a], vu[b], vl[b], vl[a]))
    mouth = obj_from_bm(bm, name + '_mouth', mat('grinmouth', (0.12, 0.01, 0.02), rough=0.6))
    bm = bmesh.new()
    for i in ok[1:-1]:                                  # pointed teeth hanging from the upper lip
        x = cx + (i / n - 0.5) * width; s = 2 * i / n - 1; zu = cz + 0.045 * s * s * 1.2 - 0.005
        a = surf(x - width / n * 0.45, zu, 0.0035); b_ = surf(x + width / n * 0.45, zu, 0.0035); c = surf(x, zu - 0.042 * (1 - 0.5 * abs(s)), 0.0035)
        if a and b_ and c: bm.faces.new((bm.verts.new(a), bm.verts.new(b_), bm.verts.new(c)))
    teeth = obj_from_bm(bm, name + '_teeth', mat('grinteeth', (0.95, 0.93, 0.85), rough=0.4, emit=0.2))
    # ride the head's shape-key motion exactly: each decal vertex is anchored to its nearest head triangle
    # (barycentric coords + offset along the triangle normal); one shape key per frame rebuilds it on the deformed head
    from mathutils.geometry import closest_point_on_tri, barycentric_transform
    def tris(e_me):
        e_me.calc_loop_triangles(); V = e_me.vertices
        return [(tuple(t.vertices), V[t.vertices[0]].co.copy(), V[t.vertices[1]].co.copy(), V[t.vertices[2]].co.copy()) for t in e_me.loop_triangles]
    e = sn.evaluated_get(dg); me0 = e.to_mesh(); T0 = tris(me0); e.to_mesh_clear()

    cent = np.array([tuple((t[1] + t[2] + t[3]) / 3) for t in T0])
    out = []
    for o in (mouth, teeth):
        for p in o.data.polygons: p.use_smooth = False
        o.parent = sn; o.matrix_parent_inverse.identity(); out.append(o)
        anc = []
        for v in o.data.vertices:
            cand = np.argsort(np.linalg.norm(cent - np.array(tuple(v.co)), axis=1))[:12]; best = None
            for ti in cand:
                _, a_, b_, c_ = T0[ti]
                if (b_ - a_).cross(c_ - a_).length < 1e-7: continue        # skip degenerate triangles
                cp = closest_point_on_tri(v.co, a_, b_, c_); d = (cp - v.co).length
                if best is None or d < best[0]: best = (d, ti, cp)
            _, ti, cp = best; _, a_, b_, c_ = T0[ti]; nrm = (b_ - a_).cross(c_ - a_).normalized()
            cr = (b_ - a_).cross(c_ - a_); ar = cr.length
            w0 = (c_ - b_).cross(cp - b_).dot(cr) / ar ** 2; w1 = (a_ - c_).cross(cp - c_).dot(cr) / ar ** 2
            anc.append((ti, (w0, w1, 1 - w0 - w1), (v.co - cp).dot(nrm), nrm))

        o_anc = anc
        o.shape_key_add(name='Basis')
        f0, f1 = frames; keys = []
        for f in range(f0, f1 + 1):
            sc.frame_set(f); dgf = bpy.context.evaluated_depsgraph_get(); ef = sn.evaluated_get(dgf); mf = ef.to_mesh()
            Vf = mf.vertices; kb = o.shape_key_add(name='F%d' % f, from_mix=False)
            for vi, (ti, w, off, n0) in enumerate(o_anc):
                idx = T0[ti][0]; A2, B2, C2 = Vf[idx[0]].co, Vf[idx[1]].co, Vf[idx[2]].co
                p2 = A2 * w[0] + B2 * w[1] + C2 * w[2]; cr2 = (B2 - A2).cross(C2 - A2)
                n2 = cr2.normalized() if cr2.length > 1e-9 else n0
                kb.data[vi].co = p2 + n2 * off
            ef.to_mesh_clear(); keys.append((f, kb))
        for f, kb in keys:
            for g in (f - 1, f, f + 1):
                if f0 <= g <= f1: kb.value = 1.0 if g == f else 0.0; kb.keyframe_insert('value', frame=g)
        for fc in o.data.shape_keys.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    bpy.context.view_layer.update()
    return out


SG553_FBX = X + '/sg553/source/sg553.fbx'; SG553_TEX = X + '/sg553/textures/'
def load_sg553(name='SG553', length=1.0):
    """'SG553 Assault Rifle' by wburton (CC BY 4.0, owner upload). Muzzle at +Y, up +Z, magazine down. Textures
    (base colour / metalness / roughness) wired up, normal map dropped (PS1), its own action removed (the bolt bone is
    keyed per shot instead). Scaled so its length along Y = length. Returns (armature, meshes, muzzle_local_point)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=SG553_FBX)
    objs = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in objs if o.type == 'ARMATURE'][0]; ms = [o for o in objs if o.type == 'MESH']
    if arm.animation_data: arm.animation_data_clear()
    for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
    m = bpy.data.materials.new(name + '_mat'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    for key, inp, cs in (('BaseColor', 'Base Color', 'sRGB'), ('Metalness', 'Metallic', 'Non-Color'), ('Roughness', 'Roughness', 'Non-Color')):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(SG553_TEX + 'sg553_%s.tga.png' % key, check_existing=True)
        n.image.colorspace_settings.name = cs; n.interpolation = 'Closest'; nt.links.new(n.outputs['Color'], b.inputs[inp])
    for o in ms:
        o.data.materials.clear(); o.data.materials.append(m); o.name = name + '_mesh'
        for p in o.data.polygons: p.use_smooth = False
    arm.name = name
    bpy.context.view_layer.update()
    W = np.concatenate([np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices]) for o in ms])
    L = W[:, 1].max() - W[:, 1].min()
    s = length / L; arm.scale = arm.scale * s; bpy.context.view_layer.update()
    ps1.textures(ms, 128); ps1.wobble(ms, 0.0003)
    # muzzle point in the armature's local frame: front-most vertices' centre
    W = np.concatenate([np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices]) for o in ms])
    tip = W[W[:, 1] > W[:, 1].max() - 0.01 * length].mean(0)
    muz = arm.matrix_world.inverted() @ Vector(tip.tolist())
    arm['barrel_local'] = list((arm.matrix_world.inverted().to_3x3() @ Vector((0, 1, 0))).normalized())
    arm['up_local'] = list((arm.matrix_world.inverted().to_3x3() @ Vector((0, 0, 1))).normalized())
    return arm, ms, muz
