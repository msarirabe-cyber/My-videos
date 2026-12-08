"""Project the owner's expression cells (aligned to the front head render) onto the PSX woman's UV atlas.
usage: blender-python woman_faces.py  -> crush_short/faces/woman_atlas_<name>.png (256 px, nearest PS1)"""
import bpy, os, sys, math
import numpy as np
from PIL import Image
from mathutils import Vector
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = f'{REPO}/crush_short/faces'
NAMES = ['flirty', 'side_glance', 'blush', 'happy', 'surprised', 'disgust', 'love', 'wink', 'neutral']
bpy.ops.wm.open_mainfile(filepath=f'{REPO}/assets/characters/psx_low_poly_woman/source/WOMAN 128 FINAL.blend')
arm = bpy.data.objects['Armature']; me_o = bpy.data.objects['Cylinder']
arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
M = me_o.matrix_world; me = me_o.data; uv = me.uv_layers[0].data
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from woman_fix import fix_normals; fix_normals(me_o, arm)
vs = [M @ v.co for v in me.vertices]
zmax = max(v.z for v in vs); zmin = min(v.z for v in vs)
head = [v for v in vs if v.z > zmax - 0.16 * (zmax - zmin)]; c = sum(head, Vector()) / len(head)
camy = c.y - 3.2; f = 85 / 36 * 1024
def proj(p):
    d = p.y - camy; x = 512 + (p.x - c.x) / d * f; y = 512 - (p.z - c.z) / d * f
    return ((x - 230) * 1024 / 560, (y - 270) * 1024 / 560)
hg = {g.index for g in me_o.vertex_groups if g.name == 'head'}
def head_vert(v): return bool(v.groups) and max(v.groups, key=lambda g: g.weight).group in hg
A = 256
base = Image.open(f'{REPO}/assets/characters/psx_low_poly_woman/textures/WOMAN_2048.jpg').convert('RGB').resize((A, A), Image.LANCZOS)
polys = []; NZ = []; UVX = []
for p in me.polygons:
    if len(p.vertices) < 3 or not all(head_vert(me.vertices[i]) for i in p.vertices): continue
    nz = (M.to_3x3() @ p.normal).normalized().y
    NZ.append(nz)
    if nz > -0.25: continue
    pts = [proj(vs[i]) for i in p.vertices]; uu = [uv[li].uv.x for li in p.loop_indices]; sh = -math.floor(sum(uu) / len(uu)); UVX.append(min(uu)); uvs = [((uv[li].uv.x + sh) * A, (1 - uv[li].uv.y) * A) for li in p.loop_indices]
    for k in range(1, len(pts) - 1): polys.append(((uvs[0], uvs[k], uvs[k + 1]), (pts[0], pts[k], pts[k + 1])))
print('UVX min', min(UVX), 'max', max(UVX)); print('FACE TRIS', len(polys), 'headpolys', len(NZ), 'ny range', (min(NZ), max(NZ)) if NZ else None)
yy, xx = np.mgrid[0:A, 0:A]
for nm in NAMES:
    cell = np.array(Image.open(f'{REPO}/crush_short/faces/cells/cell{NAMES.index(nm)}.png').convert('RGB')).astype(float)
    out = np.array(base).astype(float)
    for (u0, u1, u2), (s0, s1, s2) in polys:
        x0, x1 = int(min(u0[0], u1[0], u2[0])), int(max(u0[0], u1[0], u2[0])) + 1; y0, y1 = int(min(u0[1], u1[1], u2[1])), int(max(u0[1], u1[1], u2[1])) + 1
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, A), min(y1, A)
        if x1 <= x0 or y1 <= y0: continue
        px = xx[y0:y1, x0:x1] + 0.5; py = yy[y0:y1, x0:x1] + 0.5
        d = (u1[1] - u2[1]) * (u0[0] - u2[0]) + (u2[0] - u1[0]) * (u0[1] - u2[1])
        if abs(d) < 1e-9: continue
        a = ((u1[1] - u2[1]) * (px - u2[0]) + (u2[0] - u1[0]) * (py - u2[1])) / d; b = ((u2[1] - u0[1]) * (px - u2[0]) + (u0[0] - u2[0]) * (py - u2[1])) / d; g = 1 - a - b
        ins = (a >= -0.02) & (b >= -0.02) & (g >= -0.02)
        sx = a * s0[0] + b * s1[0] + g * s2[0]; sy = a * s0[1] + b * s1[1] + g * s2[1]
        sxi = np.clip(sx.astype(int), 0, 1023); syi = np.clip(sy.astype(int), 0, 1023); col = cell[syi, sxi]
        bg = (col.max(2) - col.min(2) < 12) & (col.mean(2) > 150)         # grey background of the sheet: keep the base texel
        sel = ins & ~bg & (col.max(2) > 45) & (sy > 118)
        reg = out[y0:y1, x0:x1]; reg[sel] = col[sel]
    Image.fromarray(out.astype(np.uint8)).save(f'{OUT}/woman_atlas_{nm}.png'); print('saved', nm)
os._exit(0)
