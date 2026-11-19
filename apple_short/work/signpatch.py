"""Swap the welcome sign's text in already-rendered frames (no re-render).
python signpatch.py SRC_ROOT DST_ROOT SHOT [W H]
Builds the shot's scene (no render), projects the sign face per frame (3 sub-frames across the shutter
for motion blur), ray-casts visibility, warps a new sign face over it, and matches the lighting with a
per-channel linear fit of the ORIGINAL face texture against the rendered pixels."""
import sys, os, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
src, dst, shot = sys.argv[1:4]
import bpy, shots, props
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

TW, TH = 1400, 700


def face(line2):
    img = Image.new('RGB', (TW, TH), (12, 92, 52)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([18, 18, TW - 18, TH - 18], radius=40, outline=(245, 245, 245), width=14)
    d.text((TW / 2, TH * 0.3), 'WELCOME TO', font=ImageFont.truetype(props.FONT, 120), fill=(245, 245, 245), anchor='mm')
    d.text((TW / 2, TH * 0.62), line2, font=ImageFont.truetype(props.FONT, 175), fill=(245, 245, 245), anchor='mm')
    d.rectangle([0, 0, TW, 24], fill=(240, 244, 250))
    return img


OLD, NEW = face('MINNEAPOLIS'), face('MINNESOTA')

S = shots.build_version(shot); s = S['scene']
sign = bpy.data.objects['welcome_sign']
for o in list(bpy.data.objects):
    if o.name.startswith('snowfall'): bpy.data.objects.remove(o, do_unlink=True)
me = sign.data; uvl = me.uv_layers.active.data
corner = {}  # uv corner -> local vertex position
for poly in me.polygons:
    for li in poly.loop_indices:
        u, v = uvl[li].uv; corner[(round(u), round(v))] = me.vertices[me.loops[li].vertex_index].co.copy()


def local_at(u, v):  # bilinear over the quad
    a, b, c, d = corner[(0, 0)], corner[(1, 0)], corner[(0, 1)], corner[(1, 1)]
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


def homography(srcp, dstp):  # maps dst -> src (PIL wants output->input)
    A = []; B = []
    for (x, y), (X, Y) in zip(dstp, srcp):
        A += [[x, y, 1, 0, 0, 0, -X * x, -X * y], [0, 0, 0, x, y, 1, -Y * x, -Y * y]]; B += [X, Y]
    return np.linalg.solve(np.array(A, float), np.array(B, float))


f0, f1 = shots.SHOTS[shot]
sd = os.path.join(src, shot); dd = os.path.join(dst, shot); os.makedirs(dd, exist_ok=True)
for fn in os.listdir(sd):
    if not os.path.exists(os.path.join(dd, fn)): shutil.copy(os.path.join(sd, fn), os.path.join(dd, fn))
GU, GV = 28, 14
stats = []
for f in range(f0, f1 + 1):
    fp = os.path.join(sd, f'{f:04d}.png'); im = Image.open(fp).convert('RGB'); W, H = im.size
    SS = 2; WW, HH = W * SS, H * SS
    acc_old = np.zeros((HH, WW, 3)); acc_new = np.zeros((HH, WW, 3)); acc_a = np.zeros((HH, WW))
    nsub = 0
    for sub in (-0.25, 0.0, 0.25):
        ff = f + sub; fi = int(np.floor(ff)); s.frame_set(fi, subframe=ff - fi)
        dg = bpy.context.evaluated_depsgraph_get(); cam = s.camera; M = sign.matrix_world
        cpos = cam.matrix_world.translation
        pts = {}; ok = True
        for k in ((0, 0), (1, 0), (0, 1), (1, 1)):
            v = world_to_camera_view(s, cam, M @ corner[k])
            if v.z <= 0.05: ok = False
            pts[k] = (v.x * WW, (1 - v.y) * HH)
        if not ok: continue
        xs = [p[0] for p in pts.values()]; ys = [p[1] for p in pts.values()]
        if max(xs) < 0 or min(xs) > WW or max(ys) < 0 or min(ys) > HH: continue
        vis = np.zeros((GV, GU))
        for j in range(GV):
            for i in range(GU):
                wp = M @ local_at((i + 0.5) / GU, (j + 0.5) / GV); dvec = wp - cpos; dist = dvec.length
                hit, loc, nrm, idx, obj, _ = s.ray_cast(dg, cpos, dvec.normalized(), distance=dist + 0.01)
                vis[GV - 1 - j, i] = 1.0 if (not hit or obj.name == 'welcome_sign' or (loc - cpos).length > dist - 0.02) else 0.0
        visimg = Image.fromarray((vis * 255).astype(np.uint8)).resize((TW, TH), Image.BILINEAR)
        srcp = [(0, TH), (TW, TH), (0, 0), (TW, 0)]  # uv (0,0),(1,0),(0,1),(1,1) in image px
        dstp = [pts[(0, 0)], pts[(1, 0)], pts[(0, 1)], pts[(1, 1)]]
        try: h = tuple(homography(srcp, dstp))
        except np.linalg.LinAlgError: continue
        wa = np.asarray(visimg.transform((WW, HH), Image.PERSPECTIVE, h, Image.BILINEAR, fillcolor=0), float) / 255
        wo = np.asarray(OLD.transform((WW, HH), Image.PERSPECTIVE, h, Image.BILINEAR), float) / 255
        wn = np.asarray(NEW.transform((WW, HH), Image.PERSPECTIVE, h, Image.BILINEAR), float) / 255
        acc_old += wo * wa[..., None]; acc_new += wn * wa[..., None]; acc_a += wa; nsub += 1
    if nsub == 0 or acc_a.max() == 0: continue
    def down(x): return np.asarray(Image.fromarray(x.astype(np.float32)).resize((W, H), Image.BOX)) if x.ndim == 2 else \
        np.stack([down(x[..., c]) for c in range(3)], -1)
    A = down(acc_a / 3.0); den = np.maximum(down(acc_a), 1e-6)[..., None]
    Wo = down(acc_old) / den; Wn = down(acc_new) / den
    fr = np.asarray(im, float) / 255
    m = A > 0.97
    if m.sum() < 250: continue  # sign too small for the text to be readable: leave as rendered
    out = fr.copy(); res = []
    newc = np.zeros_like(fr)
    for c in range(3):
        X = np.stack([Wo[..., c][m], np.ones(m.sum())], 1); y = fr[..., c][m]
        (a_, b_), *_ = np.linalg.lstsq(X, y, rcond=None)
        res.append(float(np.sqrt(np.mean((X @ np.array([a_, b_]) - y) ** 2))))
        newc[..., c] = a_ * Wn[..., c] + b_
    newimg = Image.fromarray((np.clip(newc, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    newc = np.asarray(newimg, float) / 255
    A3 = A[..., None]
    out = fr * (1 - A3) + newc * A3
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(dd, f'{f:04d}.png'))
    stats.append((f, int(m.sum()), [round(r, 3) for r in res]))
    print('PATCH', shot, f, int(m.sum()), [round(r, 3) for r in res], flush=True)
print('DONE', shot, len(stats), 'frames patched')
