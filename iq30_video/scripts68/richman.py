"""THE RICHEST MAN (scene 8): psx_male_02 body re-clothed as a dark suit + dress shoes, the owner's own
face sheet (iq30_video/reference/millionaire_faces.jpg, owner OK 2026-12-02) projected onto the front of
the head (PS1 resolution, nearest). (Owner 2026-12-02: no sunglasses.)"""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix
from common import *

SHEET = REPO + '/iq30_video/reference/millionaire_faces_front.jpg'  # owner's front-view sheet (Gemini), 3x3 tiles
TW, TH = 298, 400
# tile origins in the sheet (pixels) - neutral, smile, big grin, shocked (row 2), sad, angry
TILES = {n: ((i % 3) * 299, (i // 3) * 400) for i, n in enumerate(
    ['neutral', 'blink', 'smile', 'grin', 'shocked', 'scream', 'sad', 'angry', 'closed'])}
# landmarks in the NEUTRAL tile (sheet px): left eye, right eye, mouth centre
PH = [(104.0, 187.5), (190.0, 187.5), (150.0, 287.5)]  # same in every tile
# same landmarks on the model head (world x, z at height 1.80 m)
MO = [(-0.032, 1.7035), (0.032, 1.7035), (0.0, 1.6317)]
MODEL_SKIN = (190, 136, 114)
MIDX = 0.0  # model face midline x  # sRGB cheek colour of psx_male_02's own face texture


def suit_texture():
    """Atlas edits: jeans -> charcoal suit trousers, leather jacket -> dark navy suit jacket,
    sneakers -> black leather shoes; white tee kept as the shirt; face/skin untouched."""
    from PIL import Image
    src = PSX + 'psx_male_02/textures/Male_Jacket.png'
    im = Image.open(src).convert('RGB')
    px = im.load()
    W, H = im.size

    def region(x0, y0, x1, y1, fn):
        for y in range(int(y0 * H), int(y1 * H)):
            for x in range(int(x0 * W), int(x1 * W)):
                r, g, b = px[x, y]
                if r > 245 and g > 245 and b > 245:
                    continue  # atlas background
                px[x, y] = fn(r, g, b)

    lum = lambda r, g, b: (0.3 * r + 0.59 * g + 0.11 * b) / 255
    region(0.0, 0.35, 0.36, 1.0, lambda r, g, b: tuple(int(c * (0.35 + 0.6 * lum(r, g, b))) for c in (48, 50, 56)))  # trousers
    region(0.58, 0.36, 1.0, 1.0, lambda r, g, b: tuple(int(c * (0.6 + 1.4 * lum(r, g, b))) for c in (26, 30, 46)))  # jacket
    region(0.40, 0.0, 0.70, 0.21, lambda r, g, b: tuple(int(c * (0.5 + lum(r, g, b))) for c in (22, 20, 20)))  # shoes
    # darker hair to match the owner's dark hair (hair = darker pixels in the head area)
    def hair(r, g, b):
        if lum(r, g, b) < 0.42:
            return tuple(int(c * 0.45) for c in (r, g, b))
        return (r, g, b)
    region(0.0, 0.0, 0.38, 0.33, hair)
    # remove the model's own beard/stubble on the jaw and neck (the owner's face is clean-shaven)
    region(0.0, 0.262, 0.17, 0.33, lambda r, g, b: (196, 140, 118) if lum(r, g, b) < 0.5 else (r, g, b))
    out = os.path.join(TEXCACHE, 'richman_suit.png')
    im.save(out)
    return out


def face_png(tile='neutral', width=112):
    """Cut one tile out of the sheet, remove the grey background (alpha), shrink to PS1 resolution."""
    from PIL import Image, ImageFilter
    im = Image.open(SHEET).convert('RGB')
    ox, oy = TILES[tile]
    t = im.crop((ox, oy, ox + TW, oy + TH))
    a = Image.new('L', t.size)
    tp, ap = t.load(), a.load()
    for y in range(t.height):
        for x in range(t.width):
            r, g, b = tp[x, y]
            grey = abs(r - 108) < 26 and abs(g - 110) < 26 and abs(b - 122) < 26 and b >= r
            ap[x, y] = 0 if grey else 255
    for y in range(t.height):  # drop the photo's hair: keep from just below the hairline down
        for x in range(t.width):
            pass
    a = a.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(3))
    # colour-match: scale the photo so its cheek colour equals the model's face skin colour
    import numpy as np
    arr = np.asarray(t).astype(float)
    cheek = arr[int(TH * 0.58):int(TH * 0.65), int(TW * 0.25):int(TW * 0.37)].reshape(-1, 3).mean(0)
    target = np.array(MODEL_SKIN)
    arr = np.clip(arr * (target / cheek), 0, 255).astype('uint8')
    t = Image.fromarray(arr)
    t.putalpha(a)
    h = int(width * TH / TW)
    t = t.resize((width, h), Image.BILINEAR)
    out = os.path.join(TEXCACHE, 'face_%s.png' % tile)
    t.save(out)
    return out


def _affine():
    """Solve model (x,z) -> tile px (u,v) affine from the 3 landmark pairs."""
    import numpy as np
    A = np.array([[x, z, 1] for x, z in MO])
    U = np.array([p[0] for p in PH])
    V = np.array([p[1] for p in PH])
    return np.linalg.solve(A, U), np.linalg.solve(A, V)


def bake_face(mesh, base_tex, tile='neutral'):
    """Back-project the photo tile into the model's own texture atlas: for every atlas texel covered by a
    front-of-head triangle, find its 3D point, map it through the landmark affine into the photo and blend
    (oval mask around the face, soft edge). Returns the new atlas path."""
    import numpy as np
    from PIL import Image
    atlas = np.asarray(Image.open(base_tex).convert('RGB')).astype(float)
    H, W = atlas.shape[:2]
    ph = Image.open(face_png(tile, width=TW))
    pha = np.asarray(ph).astype(float)
    pH, pW = pha.shape[:2]
    cu, cv = _affine()
    me = mesh.data
    mw = mesh.matrix_world
    uv = me.uv_layers.active.data
    me.calc_loop_triangles()
    done = np.zeros((H, W), bool)
    for tri in me.loop_triangles:
        P = [mw @ me.vertices[i].co for i in tri.vertices]
        if min(p.z for p in P) < 1.52 or max(p.y for p in P) > 0.0:
            continue
        # the face UVs are mirrored (both halves share one atlas patch): bake from the half that the
        # 3/4 photo shows best (model -x = photo's left side), the other half mirrors it
        if sum(p.x for p in P) / 3 > MIDX + 0.002:
            continue
        T = [uv[l].uv for l in tri.loops]
        xs = [t.x * W for t in T]
        ys = [(1 - t.y) * H for t in T]
        x0, x1 = int(max(0, min(xs))), int(min(W - 1, max(xs) + 1))
        y0, y1 = int(max(0, min(ys))), int(min(H - 1, max(ys) + 1))
        (ax, ay), (bx, by), (qx, qy) = zip(xs, ys)
        den = (by - qy) * (ax - qx) + (qx - bx) * (ay - qy)
        if abs(den) < 1e-9:
            continue
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                l1 = ((by - qy) * (x + 0.5 - qx) + (qx - bx) * (y + 0.5 - qy)) / den
                l2 = ((qy - ay) * (x + 0.5 - qx) + (ax - qx) * (y + 0.5 - qy)) / den
                l3 = 1 - l1 - l2
                if min(l1, l2, l3) < -0.02:
                    continue
                p = P[0] * l1 + P[1] * l2 + P[2] * l3
                # oval face mask (brow-top to chin), soft 25 % edge
                e = ((p.x - 0.0) / 0.085) ** 2 + ((p.z - 1.655) / 0.105) ** 2
                w = max(0.0, min(1.0, (1.0 - e) / 0.25))
                if w <= 0:
                    continue
                u = cu[0] * p.x + cu[1] * p.z + cu[2]
                v = cv[0] * p.x + cv[1] * p.z + cv[2]
                iu, iv = int(u / TW * pW), int(v / TH * pH)
                if not (0 <= iu < pW and 0 <= iv < pH):
                    continue
                c = pha[iv, iu]
                w *= c[3] / 255
                atlas[y, x] = atlas[y, x] * (1 - w) + c[:3] * w
                done[y, x] = True
    out = os.path.join(TEXCACHE, 'richman_%s.png' % tile)
    Image.fromarray(atlas.clip(0, 255).astype('uint8')).save(out)
    print('face texels', done.sum())
    return out


def set_expression(mesh, tile):
    set_tex(mesh, bake_face(mesh, suit_texture(), tile))


def sunglasses(arm, name='Shades', ex=0.03):
    """Black wayfarer-style shades: two rounded lenses + bridge + temples, parented to the head bone,
    sitting ON the nose bridge in front of the eyes (never inside the face)."""
    bm = bmesh.new()
    for sx in (-1, 1):
        cx = sx * ex * 0.72
        ring = []
        for k in range(24):
            a = k / 24 * 2 * math.pi
            x = cx + math.cos(a) * ex * 0.47 * (1 + 0.12 * (math.sin(a) > 0))
            z = math.sin(a) * ex * 0.33 - 0.0015 * (math.sin(a) < 0)
            ring.append(bm.verts.new((x, 0.0, z)))
        f = bm.faces.new(ring)
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        for v in [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]:
            v.co.y += 0.004
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat('Lens', (0.02, 0.02, 0.025), rough=0.05, metal=0.3))
    # frame bridge + temples (thin bevelled bars)
    for nm_, loc, dim in (('Bridge', (0.0, 0.002, 0.008), (ex * 0.6, 0.004, 0.003)),
                          ('TempL', (-0.050, 0.05, 0.006), (0.004, 0.10, 0.004)),
                          ('TempR', (0.070, 0.05, 0.006), (0.004, 0.10, 0.004))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        c = bpy.context.object
        c.name = name + nm_
        c.scale = dim
        bv = c.modifiers.new('b', 'BEVEL')
        bv.width = 0.0012
        bv.segments = 2
        c.data.materials.append(me.materials[0])
        c.parent = ob
    return ob


def texel_world(mesh, px, py, W=512, H=512):
    """World points (deformed, as rendered) of an atlas texel."""
    me = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    uv = me.uv_layers.active.data
    me.calc_loop_triangles()
    out = []
    for tri in me.loop_triangles:
        T = [uv[l].uv for l in tri.loops]
        xs = [t.x * W for t in T]
        ys = [(1 - t.y) * H for t in T]
        (ax, ay), (bx, by), (qx, qy) = zip(xs, ys)
        den = (by - qy) * (ax - qx) + (qx - bx) * (ay - qy)
        if abs(den) < 1e-9:
            continue
        l1 = ((by - qy) * (px - qx) + (qx - bx) * (py - qy)) / den
        l2 = ((qy - ay) * (px - qx) + (ax - qx) * (py - qy)) / den
        l3 = 1 - l1 - l2
        if min(l1, l2, l3) >= -0.01:
            P = [mesh.matrix_world @ me.vertices[i].co for i in tri.vertices]
            out.append(P[0] * l1 + P[1] * l2 + P[2] * l3)
    return out


def build(loc=(0, 0, 0), rot_z=0.0, tile='neutral', shades=False):
    arm, mesh = load_char('m02', 'RichMan', loc=(0, 0, 0), height=1.80, tex=suit_texture())
    set_tex(mesh, bake_face(mesh, suit_texture(), tile))
    # shades: find the face surface in front of the eyes and sit the lenses 3 mm in front of it
    eyes = texel_world(mesh, 22, 79)
    ez = sum(p.z for p in eyes) / len(eyes)
    ex = max(abs(p.x) for p in eyes)
    print('shades: deformed eye z', ez, 'eye x', ex)
    me = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    from mathutils.bvhtree import BVHTree
    bmh = bmesh.new()
    bmh.from_mesh(me)
    bmh.transform(mesh.matrix_world)
    tree = BVHTree.FromBMesh(bmh)
    bmh.free()
    hits = []
    for ix in range(-10, 11):
        for iz in range(-4, 5):
            h = tree.ray_cast(Vector((ix * 0.005, -1.0, ez + iz * 0.004)), Vector((0, 1, 0)))
            if h[0] is not None:
                hits.append(h[0].y)
    front = min(hits)
    print('shades: face front at eye level', front)
    sh = sunglasses(arm, ex=ex)
    sh.location = (0.0, front - 0.004, ez)
    # tie: built later in the stills if needed; parent shades to the head bone (keep world transform)
    # temples just outside the head at eye level
    band = [mesh.matrix_world @ v.co for v in me.vertices if ez - 0.015 < (mesh.matrix_world @ v.co).z < ez + 0.015
            and (mesh.matrix_world @ v.co).y < 0.0]
    xl, xr = min(p.x for p in band) - 0.004, max(p.x for p in band) + 0.004
    for c in sh.children:
        if c.name.endswith('TempL'):
            c.location.x = xl
        elif c.name.endswith('TempR'):
            c.location.x = xr
    bpy.context.view_layer.update()
    hb = arm.pose.bones['mixamorig:Head']
    co = sh.constraints.new('CHILD_OF')
    co.target = arm
    co.subtarget = 'mixamorig:Head'
    co.inverse_matrix = (arm.matrix_world @ hb.matrix).inverted()
    co.set_inverse_pending = False
    bpy.context.view_layer.update()
    arm.location += Vector(loc)
    arm.rotation_euler.z = rot_z
    bpy.context.view_layer.update()
    if not shades:  # owner 2026-12-02: no sunglasses
        for o in [sh] + list(sh.children):
            bpy.data.objects.remove(o)
        sh = None
    return arm, mesh, sh
