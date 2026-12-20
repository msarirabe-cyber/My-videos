"""Full-body sample + expression close-ups of one cast member (Solo, Dec 20).
usage: python bk_samples.py -- <who> <outdir>     who = yvonne | husband | keeper | reporter | bokito | baby"""
import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bk_cast as C
import mocap
who, outd = sys.argv[sys.argv.index('--') + 1:][:2]
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; FPS = 30; sc.render.fps = FPS
EX = {'yvonne': ['neutral', 'blink', 'loving_stare', 'warm_smile', 'toothy_grin', 'shock', 'scream', 'wince', 'dreamy_smile', 'talking'],
      'husband': ['neutral', 'blink', 'small_smile', 'startled', 'shout'],
      'keeper': ['neutral', 'blink', 'stern_warning', 'alarmed'],
      'reporter': ['neutral', 'blink', 'talking', 'surprised']}
if who == 'yvonne': c = C.yvonne()
elif who == 'reporter': c = C.reporter()
elif who == 'husband': c = C.husband()
elif who == 'keeper': c = C.keeper(0)
elif who == 'bokito': c = C.gorilla(1.0)
else: c = C.gorilla(0.42, name='BabyBokito')
arm, ms = c['arm'], c['ms']

# natural pose: real mocap (standing idle for people, the hunched ape crouch for the gorillas)
seq = mocap.Sequence(fps=FPS)
if c['kind'] == 'gorilla': seq.add('ape_crouch', start=1.0, end=4.0)
else: seq.add('idle_still', start=1.0, end=4.0)
res = mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=0.0)
mocap.fix_floor(arm, res, tol=0.004)
if c['kind'] == 'gorilla':
    act = arm.animation_data.action
    for fc in list(act.fcurves):
        if any(fc.data_path.startswith('pose.bones["mixamorig:%s"]' % n) for n in ('Neck', 'Head')) and 'rotation' in fc.data_path:
            act.fcurves.remove(fc)
F = 40
act = arm.animation_data.action
for fc in list(act.fcurves):
    if 'JawRoot' in fc.data_path: act.fcurves.remove(fc)
sc.frame_set(F)

def level_head(arm, f, keep_pitch=0.0):
    """chin level: the head keeps only the yaw it has relative to its rest pose (rest = facing -Y, level),
    pitch/roll from the idle clip are taken out. Works for any rig (bone axes don't matter). Keyed at f."""
    from mathutils import Matrix
    hb = next((b for b in arm.pose.bones if b.name.split(':')[-1] in ('Head', 'CC_Base_Head')), None)
    if hb is None: return
    bpy.context.view_layer.update()
    Rw = arm.matrix_world.to_quaternion().to_matrix()
    Rr = Rw @ hb.bone.matrix_local.to_3x3().normalized(); Rp = Rw @ hb.matrix.to_3x3().normalized()
    D = Rp @ Rr.inverted()
    fw = D @ Vector((0, -1, 0)); yaw = math.atan2(fw.x, -fw.y)
    N = Rw.inverted() @ Matrix.Rotation(yaw, 3, 'Z') @ Rr
    sc_ = hb.matrix.to_scale(); m = N.to_4x4() @ Matrix.Diagonal((*sc_, 1)); m.translation = hb.matrix.translation; hb.matrix = m
    bpy.context.view_layer.update()
    for dp in ('rotation_quaternion', 'rotation_euler'):
        try: hb.keyframe_insert(dp, frame=f)
        except Exception: pass
if c['kind'] != 'gorilla': level_head(arm, F); sc.frame_set(F)

def bounds(objs):
    dg = bpy.context.evaluated_depsgraph_get(); lo = Vector((1e9,) * 3); hi = -lo
    for o in objs:
        if o.type != 'MESH' or o.hide_render: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        for v in me.vertices:
            w = o.matrix_world @ v.co; lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
        oe.to_mesh_clear()
    return lo, hi
lo, hi = bounds(ms); H = hi.z - lo.z; ctr = (lo + hi) / 2
print('HEIGHT', who, round(H, 3), 'size', [round(v, 2) for v in (hi - lo)])

# studio
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
def area(name, loc, energy, size, tgt):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (tgt - o.location).to_track_quat('-Z', 'Y').to_euler(); return o
k = 0.7 if c['kind'] != 'gorilla' else 0.9
L = [area('key', ctr + Vector((-3.0, -2.4, 1.4)), 900 * k, 2.5, ctr), area('fill', ctr + Vector((2.8, -2.2, 0.2)), 200 * k, 3.0, ctr),
     area('rim', ctr + Vector((1.2, 3.0, 1.6)), 700 * k, 2.0, ctr)]
pl = bpy.data.meshes.new('floor'); fl = bpy.data.objects.new('floor', pl); sc.collection.objects.link(fl)
import bmesh; bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30); bm.to_mesh(pl)
fm = bpy.data.materials.new('floor'); fm.use_nodes = True; fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.18, 0.19, 0.2, 1)
fm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.8; pl.materials.append(fm)
w = bpy.data.worlds.new('w'); w.use_nodes = True; sc.world = w
w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.57, 0.6, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.25
sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
if c['kind'] == 'gorilla': sc.view_settings.exposure = -1.0

def shoot(path, loc, tgt, lens, rx, ry):
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cam_d.lens = lens
    sc.render.resolution_x = rx; sc.render.resolution_y = ry; sc.render.filepath = path
    bpy.ops.render.render(write_still=True); print('WROTE', path, flush=True)

# full body: front and 3/4 (a portrait frame, 2:3)
fb = os.path.join(outd, 'fullbody'); os.makedirs(fb, exist_ok=True)
d = max(H, (hi.x - lo.x) * 1.2) * 2.9
if os.environ.get('SKIPFB') != '1':
  shoot(os.path.join(fb, f'{who}_front.png'), Vector((ctr.x, ctr.y - d, ctr.z)), ctr, 50, 800, 1200)
  a = math.radians(35)
  shoot(os.path.join(fb, f'{who}_3q.png'), Vector((ctr.x - d * math.sin(a), ctr.y - d * math.cos(a), ctr.z + 0.1)), ctr, 50, 800, 1200)

# expressions: head close-ups with the character's own face shapes
exd = os.path.join(outd, 'expressions', who); os.makedirs(exd, exist_ok=True)
if c['kind'] == 'gorilla':
    import g_gorilla
    # the face: the front-most skin in the top third of the (hunched) body
    dg = bpy.context.evaluated_depsgraph_get(); oe = ms[0].evaluated_get(dg); mm = oe.to_mesh()
    pts = [ms[0].matrix_world @ v.co for v in mm.vertices]; oe.to_mesh_clear()
    band = [p for p in pts if p.z > lo.z + 0.55 * H and abs(p.x - ctr.x) < 0.25 * (hi.x - lo.x)]
    fy = min(p.y for p in band); front = [p for p in band if p.y < fy + 0.06 * H]
    tgt = Vector((sum(p.x for p in front) / len(front), fy + 0.05 * H, sum(p.z for p in front) / len(front) + 0.04 * H))
    print('GORILLA face', tgt, flush=True)
    for name, deg in (('neutral', 0), ('jaw_half', 14), ('roar', 28)):
        arm.pose.bones['Jaw'].rotation_mode = 'XYZ'; arm.pose.bones['Jaw'].rotation_euler = (math.radians(deg), 0, 0)
        if arm.animation_data and arm.animation_data.action:
            for fc in list(arm.animation_data.action.fcurves):
                if 'Jaw' in fc.data_path: arm.animation_data.action.fcurves.remove(fc)
        bpy.context.view_layer.update()
        shoot(os.path.join(exd, f'{name}.png'), tgt + Vector((-0.3 * H, -1.3 * H, 0.05 * H)), tgt, 85, 900, 900)
else:
    hb = next(b for b in arm.pose.bones if b.name.endswith('Head') or b.name == 'Head')
    hp = arm.matrix_world @ hb.head
    tgt = Vector((hp.x, hp.y - 0.03, hp.z + 0.085))
    for name in EX[who]:
        c['face'](ms, C.EXPR[name])
        bpy.context.view_layer.update()
        shoot(os.path.join(exd, f'{name}.png'), tgt + Vector((-0.28, -1.05, 0.04)), tgt, 85, 900, 900)
sys.stdout.flush(); os._exit(0)
