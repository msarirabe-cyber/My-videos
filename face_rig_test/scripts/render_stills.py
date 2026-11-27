"""Stills for one character: full body front + 3/4, wide-lens face close-ups for 4 expressions.
CHAR=char_a|char_b  RES=1 (full 1080x1920) or 0.5 (quick)"""
import bpy, sys, os, math, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look
from mathutils import Vector, Matrix
CH = os.environ.get('CHAR', 'char_a'); ch = importlib.import_module(CH)
R = float(os.environ.get('RES', '1')); SAMPLES = int(os.environ.get('SAMPLES', '64'))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'outputs', {'char_a': 'A_makehuman', 'char_b': 'B_coolman'}[CH])
os.makedirs(OUT, exist_ok=True)
ch.load(); mocap, res = ch.apply_mocap()
sc = bpy.context.scene; F = 30
look.render_settings(int(1080 * R), int(1920 * R), SAMPLES); look.stage(); look.lights((0, 0, 1.45))
EXPRS = ['neutral', 'shocked', 'laughing', 'sad']
for i, n in enumerate(EXPRS):
    ch.key_expr(n, F + i)                 # one frame per expression, same body pose
for i in range(len(EXPRS)):
    sc.frame_set(F + i)
    for f in sc.objects: pass
# same body pose on all those frames: hold the mocap pose of frame F
act = ch.rig.animation_data.action
for fc in act.fcurves:
    if fc.data_path.startswith('pose.bones') and any(fc.data_path.startswith(f'pose.bones["{b}"]') for b in ()): pass
def hold_body():
    for fc in act.fcurves:
        bn = fc.data_path.split('"')[1] if '"' in fc.data_path else ''
        if bn in ch.EXPR_BONES: continue
        v = fc.evaluate(F)
        for k in range(1, len(EXPRS)):
            fc.keyframe_points.insert(F + k, v, options={'FAST'})
        fc.update()
ch.EXPR_BONES = {'jaw', 'eye.L', 'eye.R'} | set(k for e in ch.EXPR.values() for k in (e[0] if CH == 'char_b' else []))
hold_body()
cam = look.camera((0, -3, 1), (0, 0, 1), lens=24)
sc.frame_set(F)
# full body: front + three-quarter (character's left side toward camera), camera lens 35
hip = Vector((0, 0, 0.95))
for tag, ang in (('full_front', 0), ('full_34', 38)):
    a = math.radians(ang)
    look.aim(cam, Vector((math.sin(a) * -3.9 * -1, -math.cos(a) * 3.9, 1.05)), hip + Vector((0, 0, -0.02))); cam.data.lens = 35
    sc.render.filepath = os.path.join(OUT, tag + '.png'); bpy.ops.render.render(write_still=True)
# face close-ups, wide lens, slightly from the side, aimed from the face frame of this pose
for i, n in enumerate(EXPRS):
    sc.frame_set(F + i)
    e, fw, up, side = ch.face_frame()
    tgt = e - up * 0.045
    pos = tgt + fw * 0.34 + side * -0.09 + up * 0.03
    look.aim(cam, pos, tgt); cam.data.lens = 24
    sc.render.filepath = os.path.join(OUT, 'face_' + n + '.png'); bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'stills_scene.blend'))
print('DONE', OUT)
