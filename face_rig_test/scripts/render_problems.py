"""Macro close-ups to look for face-rig problems: eyelids vs eyes (blink, shocked), mouth/teeth (shocked, laughing, sad)."""
import bpy, sys, os, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look
from mathutils import Vector
CH = os.environ.get('CHAR', 'char_a'); ch = importlib.import_module(CH)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'outputs', {'char_a': 'A_makehuman', 'char_b': 'B_coolman'}[CH], 'problem_check')
os.makedirs(OUT, exist_ok=True)
ch.load(); ch.apply_mocap()
sc = bpy.context.scene
look.render_settings(640, 480, 24); look.stage(); look.lights((0, 0, 1.45))
SH = [('eyes', 'blink'), ('eyes', 'shocked'), ('eyes', 'laughing'), ('mouth', 'shocked'), ('mouth', 'laughing'), ('mouth', 'sad')]
for i, (part, ex) in enumerate(SH): ch.key_expr(ex, 30 + i)
cam = look.camera((0, -1, 1.6), (0, 0, 1.6), lens=50)
for i, (part, ex) in enumerate(SH):
    sc.frame_set(30 + i); e, fw, up, side = ch.face_frame()
    if part == 'eyes':
        t = e + side * 0.03; look.aim(cam, t + fw * 0.16 + side * 0.06 + up * 0.03, t)
    else:
        t = e - up * 0.075; look.aim(cam, t + fw * 0.17 + side * 0.07 - up * 0.03, t)
    sc.render.filepath = os.path.join(OUT, f'{part}_{ex}.png'); bpy.ops.render.render(write_still=True)
from PIL import Image
S = Image.new('RGB', (640 * 3, 480 * 2))
for i, (part, ex) in enumerate(SH): S.paste(Image.open(os.path.join(OUT, f'{part}_{ex}.png')), ((i % 3) * 640, (i // 3) * 480))
S.save(os.path.join(OUT, 'problem_check_sheet.png')); print('DONE')
