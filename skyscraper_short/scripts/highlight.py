"""Red-highlight images for scan findings: projects each flagged 3D point with the frame's camera onto the
rendered contact-sheet frame and circles it. usage (bpy): highlight.py SCAN_JSON FRAMES_DIR OUT_DIR [max_per_kind]"""
import sys, os, json
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from PIL import Image, ImageDraw

a = [x for x in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else sys.argv[1:]
a = [x for x in a if not x.endswith('.py')]
scan, frames, out = a[0], a[1], a[2]
mx = int(a[3]) if len(a) > 3 else 6
os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scene.blend'))
sc = bpy.context.scene
R = json.load(open(scan))
made = []
for kind, items in R.items():
    if not isinstance(items, list) or kind.endswith('_info') or kind == 'height':
        continue
    n = 0
    for it in items:
        if not isinstance(it, dict) or it.get('point') is None or it['frame'] <= 0:
            continue
        f = it['frame']; p = os.path.join(frames, f'{f:04d}.png')
        if not os.path.exists(p):
            continue
        sc.frame_set(f)
        cam = sc.camera
        for m in sorted(sc.timeline_markers, key=lambda m: m.frame):
            if m.frame <= f and m.camera:
                cam = m.camera
        co = world_to_camera_view(sc, cam, Vector(it['point']))
        im = Image.open(p).convert('RGB'); W, H = im.size
        x, y = co.x * W, (1 - co.y) * H
        d = ImageDraw.Draw(im)
        r = max(14, W // 12)
        for k in range(3):
            d.ellipse([x - r - k, y - r - k, x + r + k, y + r + k], outline=(255, 0, 0))
        d.rectangle([0, 0, W, 34], fill=(0, 0, 0))
        d.text((4, 4), f'{kind} f{f}: {it["msg"][:58]}', fill=(255, 80, 80))
        fn = os.path.join(out, f'{kind}_{f:04d}.png'); im.save(fn); made.append(fn)
        n += 1
        if n >= mx:
            break
print('HIGHLIGHTS', len(made))
