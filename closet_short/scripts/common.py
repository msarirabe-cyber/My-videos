"""shared scene setup for all segments"""
from lib import *
import house, props, chars, sets, mocap, anim
OUTF = '/home/user/work/frames'

def setup(res=(540, 960), samples=16):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4; sc.cycles.transparent_max_bounces = 6
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.fps = 30; sc.render.use_motion_blur = False     # NO motion blur
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = 'PNG'
    world_hdri('kloofendal_48d_partly_cloudy_puresky', 1.0, 0)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_start = 0.02; cam.data.sensor_width = 36
    return sc, cam

def house_day(c=None, extra_lights=True):
    c = c or coll('house')
    H = house.build(c)
    L = []
    if extra_lights:
        for p in [(-1.0, 0.2, 2.25), (2.6, -0.3, 2.25), (2.6, 1.4, 2.25), (0.7, 3.3, 2.0), (0.7, -1.9, 2.25)]:
            ld = bpy.data.lights.new('room', 'AREA'); ld.energy = 160; ld.size = 1.0; ld.color = (1, 0.93, 0.82)
            o = bpy.data.objects.new('room', ld); c.objects.link(o); o.location = p; L.append(o)
    H['lights'] = L
    return H

def render_range(f0, f1, cam=None, out=OUTF, prefix='f'):
    if os.environ.get('CHECK'):
        run_checks(os.environ['CHECK']); return
    sc = bpy.context.scene; os.makedirs(out, exist_ok=True)
    if cam: sc.camera = cam
    only = [int(x) for x in os.environ.get('ONLYF', '').split(',') if x]
    if os.environ.get('TESTDIR'): out = os.environ['TESTDIR']; os.makedirs(out, exist_ok=True)
    for f in range(f0, f1 + 1):
        if only and f not in only: continue
        p = f'{out}/{prefix}{f:04d}.png'
        if os.path.exists(p) and not os.environ.get('FORCE'): continue
        sc.frame_set(f); sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print('FRAME', prefix, f, flush=True)

# ---- scripted checks (CLAUDE.md 8 / 10.11): every mocap.apply is registered; CHECK=1 runs mocap.check on all
REG = []
_apply = mocap.apply
def _apply_reg(arm, seq, *a, **k):
    r = _apply(arm, seq, *a, **k)
    mocap.fix_floor(arm, r)          # no vertex below the floor (stool / tatami / genkan) on any frame
    REG.append((arm, r)); return r
mocap.apply = _apply_reg

def run_checks(out_json):
    import json
    rep = {}
    for o in bpy.data.objects:       # checks need every character evaluated on every frame
        if o.animation_data and o.animation_data.action:
            for fc in anim._fcurves(o):
                if fc.data_path in ('hide_render', 'hide_viewport'): o.animation_data.action.fcurves.remove(fc) if hasattr(o.animation_data.action, 'fcurves') else None
        if o.type in ('MESH', 'ARMATURE', 'EMPTY'): o.hide_viewport = False
    for arm, r in REG:
        top = arm
        while top.parent: top = top.parent
        print('== CHECK', top.name, r.frames)
        try:
            rr = mocap.check(arm, r, obstacles=[], every=2)
        except Exception as e:
            rr = {'error': str(e)}
        rep[f'{top.name} {r.frames}'] = rr
    def clean(o):
        if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)): return [clean(v) for v in o]
        if isinstance(o, (np.floating, np.integer)): return o.item()
        return o
    json.dump(clean(rep), open(out_json, 'w'), indent=1)
