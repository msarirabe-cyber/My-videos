import bpy, sys, os, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look
ch = importlib.import_module(os.environ.get('CHAR', 'char_a'))
ch.load(); mocap, res = ch.apply_mocap()
sc = bpy.context.scene; sc.frame_set(40)
look.render_settings(400, 500, 16); look.stage(); look.lights((0, 0, 1.5))
e = ch.eye_pos(); from mathutils import Vector
cam = look.camera(e + Vector((0.12, -0.42, -0.02)), e + Vector((0, 0, -0.04)), lens=26)
for i, n in enumerate(ch.EXPR):
    ch.key_expr(n, 40 + i * 10)
for i, n in enumerate(ch.EXPR):
    sc.frame_set(40 + i * 10)
    sc.render.filepath = f'/tmp/claude-0/qe_{os.environ.get("CHAR","char_a")}_{n}.png'; bpy.ops.render.render(write_still=True)
sc.frame_set(40); ch.key_expr('neutral', 40)
look.aim(cam, (0.0, -3.6, 1.0), (0, 0, 0.95)); cam.data.lens = 40
sc.render.filepath = f'/tmp/claude-0/qe_{os.environ.get("CHAR","char_a")}_body.png'; bpy.ops.render.render(write_still=True)
