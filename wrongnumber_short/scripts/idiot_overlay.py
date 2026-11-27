"""IDIOT pop-up (allowed exception for idiot videos): yellow IDIOT + red arrow at him, first ~1.2 s.
   step 1 (bpy): python idiot_overlay.py proj -> idiot_proj.json (his head on screen per frame)
   step 2 (PIL): python3 idiot_overlay.py draw <W> <H> <outdir>"""
import sys, json, os
mode = sys.argv[1]
if mode == 'proj':
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import block_room, cam, lib
    D = block_room.build(); cam.build(block_room.camera_keys(D), 1, 40)
    lib.render_setup((720, 1280), 4)
    sc = bpy.context.scene; arm = D['c'].arm
    hb = arm.pose.bones['Head']
    res = {}
    for f in range(1, 40):
        sc.frame_set(f)
        p = arm.matrix_world @ ((hb.head + hb.tail) / 2)
        v = world_to_camera_view(sc, sc.camera, p); res[f] = (v.x, 1 - v.y)
    json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'idiot_proj.json'), 'w'))
else:
    from PIL import Image, ImageDraw, ImageFont
    W, H, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    os.makedirs(out, exist_ok=True)
    proj = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'idiot_proj.json')))
    font = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf' if os.path.exists('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf') else '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(W * 0.17))
    for f in range(1, 40):
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        t = (f - 1) / 30.0
        if t <= 1.2:
            pop = min(1.0, t / 0.12); sc = 0.6 + 0.5 * pop - 0.1 * max(0, min(1, (t - 0.12) / 0.1))
            fade = 1.0 if t < 1.05 else max(0, 1 - (t - 1.05) / 0.15)
            hx, hy = proj[str(f)]; hx *= W; hy *= H
            fs = int(W * 0.17 * sc)
            fnt = font.font_variant(size=max(8, fs))
            txt = 'IDIOT'; bb = d.textbbox((0, 0), txt, font=fnt, stroke_width=max(2, fs // 12))
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            tx, ty = W / 2 - tw / 2, H * 0.08
            a = int(255 * fade)
            d.text((tx - bb[0], ty - bb[1]), txt, font=fnt, fill=(255, 214, 0, a), stroke_width=max(2, fs // 12), stroke_fill=(0, 0, 0, a))
            # red arrow from under the word to just above her head
            x0, y0 = W / 2, ty + th + H * 0.02
            x1, y1 = hx, max(y0 + H * 0.06, hy - H * 0.16)
            L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5; ux, uy = (x1 - x0) / L, (y1 - y0) / L
            grow = min(1, t / 0.2)
            xe, ye = x0 + (x1 - x0) * grow, y0 + (y1 - y0) * grow
            wdt = int(W * 0.022)
            d.line((x0, y0, xe, ye), fill=(0, 0, 0, a), width=wdt + 6)
            d.line((x0, y0, xe, ye), fill=(230, 20, 20, a), width=wdt)
            hl = W * 0.07; px, py = -uy, ux
            tri = [(xe + ux * hl * 0.3, ye + uy * hl * 0.3), (xe - ux * hl + px * hl * 0.6, ye - uy * hl + py * hl * 0.6), (xe - ux * hl - px * hl * 0.6, ye - uy * hl - py * hl * 0.6)]
            d.polygon(tri, fill=(230, 20, 20, a), outline=(0, 0, 0, a))
        im.save(f'{out}/o_{f:04d}.png')
