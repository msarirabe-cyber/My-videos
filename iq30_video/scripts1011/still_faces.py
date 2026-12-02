"""face close-ups of the scenes 10-11 roles that act: neutral, blink, the expressions their beats use, and the
lip-sync mouths (talk half, talk, smile talk) built from the approved face sheets (tools/talk_faces.py)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from cast1011 import *
from PIL import Image, ImageDraw
from compose34 import font
OUT = sys.argv[sys.argv.index('--') + 1]
ROWS = [('talker_red', ['neutral', 'talk half', 'talk', 'smile talk', 'smile', 'blink']),
        ('talker_green', ['neutral', 'talk half', 'talk', 'shocked', 'smile', 'blink']),
        ('cashier_a', ['neutral', 'smile', 'big grin', 'talk', 'blink']),
        ('gum_customer', ['neutral', 'shocked', 'big grin', 'blink']),
        ('shopper_blue', ['neutral', 'scared', 'sad', 'blink']),
        ('shopper_dark', ['neutral', 'shocked', 'talk', 'smile talk', 'blink'])]
LABEL = {'shocked': 'confused/jaw drop', 'scared': 'confused', 'talk half': 'mouth half', 'talk': 'mouth open', 'smile talk': 'smile + open'}
bpy.ops.wm.read_factory_settings(use_empty=True)
world((0.6, 0.65, 0.72), 0.8); sun((50, 0, 20), 2.5); area((0, -2, 2.2), (60, 0, 0), 2, 120)
tiles = []
for r, exprs in ROWS:
    for o in list(bpy.data.objects):
        if o.type in ('MESH', 'ARMATURE'): bpy.data.objects.remove(o)
    arm, ms, ex = load_role(r); pose_idle(arm, (0, 0), 0); upright(arm, [20]); bpy.context.scene.frame_set(20)
    lo, hi = eval_bbox(ms); hb = [b for b in arm.pose.bones if b.name.endswith('Head')][0]
    h = arm.matrix_world @ hb.head; c = Vector((h.x, h.y, (h.z + hi.z) / 2))
    camera((c.x + 0.1, c.y - 0.75, c.z + 0.02), c, 60)
    row = []
    for e in exprs:
        for o in ms: o['face'] = faces.FACES.index(e); o.update_tag()
        p = f'{OUT}/_face_{r}_{e.replace(" ", "_")}.png'; render(p, 260, 260, 8); row.append((p, LABEL.get(e, e)))
    tiles.append((r, row))
W = Image.new('RGB', (170 + 260 * 6, 300 * len(tiles)), (24, 24, 24)); d = ImageDraw.Draw(W)
for i, (r, row) in enumerate(tiles):
    d.text((8, 300 * i + 120), r, fill='white', font=font(18))
    for j, (p, lab) in enumerate(row):
        W.paste(Image.open(p), (170 + 260 * j, 300 * i)); d.text((176 + 260 * j, 300 * i + 266), lab, fill=(220, 220, 220), font=font(17, False)); os.remove(p)
W.save(f'{OUT}/faces_sheet.jpg', quality=90)
os._exit(0)
