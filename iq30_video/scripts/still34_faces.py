"""face close-ups of the scenes 3-4 roles that act (approved face sheets, outfit-recoloured copies)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from cast34 import *
from PIL import Image, ImageDraw
from compose34 import font
OUT = sys.argv[sys.argv.index('--') + 1]
ROWS = [('you', ['neutral', 'blink', 'shocked', 'sad']), ('biz_navy', ['neutral', 'blink', 'angry']), ('biz_grey', ['neutral', 'blink', 'angry']),
        ('biz_black', ['neutral', 'blink', 'angry']), ('attacker', ['neutral', 'blink', 'shocked', 'scared'])]
LABEL = {'shocked': 'confused (shocked)', 'scared': 'confused (scared)', 'angry': 'impatient (angry)', 'sad': 'shrug (sad)'}
bpy.ops.wm.read_factory_settings(use_empty=True)
world((0.6, 0.65, 0.72), 0.8); sun((50, 0, 20), 2.5); area((0, -2, 2.2), (60, 0, 0), 2, 120)
tiles = []
for r, exprs in ROWS:
    for o in list(bpy.data.objects):
        if o.type in ('MESH', 'ARMATURE') : bpy.data.objects.remove(o)
    arm, ms, ex = load_role(r); pose_idle(arm, (0, 0), 0); upright(arm, [20]); bpy.context.scene.frame_set(20)
    lo, hi = eval_bbox(ms); hb = [b for b in arm.pose.bones if b.name.endswith('Head')][0]
    h = arm.matrix_world @ hb.head; top = hi.z; c = Vector((h.x, h.y, (h.z + top) / 2))
    camera((c.x + 0.12, c.y - 0.75, c.z + 0.02), c, 60)
    row = []
    for e in exprs:
        for o in ms: o['face'] = faces.FACES.index(e); o.update_tag()
        p = f'{OUT}/face_{r}_{e.replace(" ", "_")}.png'; render(p, 300, 300, 8); row.append((p, LABEL.get(e, e)))
    tiles.append((r, row))
W = Image.new('RGB', (160 + 300 * 4, 340 * len(tiles)), (24, 24, 24)); d = ImageDraw.Draw(W)
for i, (r, row) in enumerate(tiles):
    d.text((10, 340 * i + 140), r, fill='white', font=font(20))
    for j, (p, lab) in enumerate(row):
        W.paste(Image.open(p), (160 + 300 * j, 340 * i)); d.text((170 + 300 * j, 340 * i + 305), lab, fill=(220, 220, 220), font=font(18, False))
W.save('/home/user/My-videos/iq30_video/stills34/faces_sheet.jpg', quality=90)
os._exit(0)
