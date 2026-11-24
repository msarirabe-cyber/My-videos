"""shared render settings + per-frame baking helpers for the shot scenes"""
from sets import *
import campath as CP
OUTF = WORK + "/frames"

def render_setup(scn, quality):
    if quality in ('final', 'ftest'):
        scn.render.engine = 'CYCLES'; c = scn.cycles
        c.device = 'CPU'; c.samples = 10; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.05
        c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
        c.max_bounces = 3; c.diffuse_bounces = 2; c.glossy_bounces = 1; c.transmission_bounces = 2; c.transparent_max_bounces = 4
        c.caustics_reflective = False; c.caustics_refractive = False; c.blur_glossy = 1.0
        scn.render.use_persistent_data = True
        scn.render.resolution_x, scn.render.resolution_y = 720, 1280
    else:   # quick look
        scn.render.engine = 'BLENDER_EEVEE_NEXT'; scn.eevee.taa_render_samples = 4
        for o in bpy.data.objects:
            if o.type == 'LIGHT' and o.data.type != 'SUN': o.data.use_shadow = False
        scn.render.resolution_x, scn.render.resolution_y = 360, 640
    scn.render.use_motion_blur = False
    scn.render.image_settings.file_format = 'PNG'

def hand_matrix(ch, side):
    return bone_world(ch, side + 'Hand')

def bake_follow(obj, frames, fn):
    """fn(f) -> world Matrix; keys obj every frame"""
    obj.animation_data_clear(); obj.parent = None
    for f in frames:
        bpy.context.scene.frame_set(f)
        obj.matrix_world = fn(f)
        obj.keyframe_insert('location', frame=f); obj.keyframe_insert('rotation_euler', frame=f); obj.keyframe_insert('scale', frame=f)

def run(scn, cam, F, fa, fb, quality, name, frames=None, obstacles=()):
    if quality == 'check':
        import json
        out = {}
        for ch in CHARS:
            res = ch['res']
            try:
                rep = mocap.check(ch['arm'], res, obstacles=list(obstacles), every=3, verbose=False)
            except Exception as ex:
                rep = {'error': str(ex)}
            out[ch['arm'].name] = rep
            print('CHECK', name, ch['arm'].name, json.dumps(rep, default=str)[:600])
        json.dump(out, open(f"{WORK}/check_{name}.json", 'w'), default=str, indent=1)
        return
    CP.apply(cam, F, fa, fb)
    render_setup(scn, quality)
    os.makedirs(f"{OUTF}/{quality}", exist_ok=True)
    for f in (frames or range(fa, fb + 1)):
        scn.frame_set(f)
        scn.render.filepath = f"{OUTF}/{quality}/{name}_{f:04d}.png"
        if quality == 'final' and os.path.exists(scn.render.filepath): continue
        bpy.ops.render.render(write_still=True)

def track_face(scn, ch, f0, f1, smooth=4):
    """smoothed face point + forward per frame (for a camera that follows a moving head without shake)"""
    pts, fws = {}, {}
    for f in range(f0 - smooth, f1 + smooth + 1):
        scn.frame_set(f); m = bone_world(ch, 'Head'); R = m.to_3x3().normalized()
        pts[f] = m.translation + R.col[1] * 0.09 + R.col[2] * 0.06; fws[f] = R.col[2].normalized()
    P, W = {}, {}
    for f in range(f0, f1 + 1):
        ks = range(f - smooth, f + smooth + 1)
        P[f] = sum((pts[k] for k in ks), Vector()) / len(ks); W[f] = sum((fws[k] for k in ks), Vector()).normalized()
    return P, W

def track_obj(scn, obj, f0, f1, smooth=3, normal=(0, -1, 0)):
    pts, ns = {}, {}
    for f in range(f0 - smooth, f1 + smooth + 1):
        scn.frame_set(f); m = obj.matrix_world; pts[f] = m.translation.copy(); ns[f] = (m.to_3x3() @ Vector(normal)).normalized()
    P, N = {}, {}
    for f in range(f0, f1 + 1):
        ks = range(f - smooth, f + smooth + 1)
        P[f] = sum((pts[k] for k in ks), Vector()) / len(ks); N[f] = sum((ns[k] for k in ks), Vector()).normalized()
    return P, N
