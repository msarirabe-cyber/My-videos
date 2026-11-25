"""The house set for asleep_short.
Real models: assets/buildings/living_room (room, couch, armchair, lamp, TV stand, rug, pillows)
             assets/buildings/suburban_house (the house across the street)
             assets/vehicles/police_car_modern (police car, lettering painted out)
Added in code (detailed, bevelled): the missing wall with a window, the ceiling, a wooden staircase,
the street outside.  Real-brand posters and the branded TV screen are replaced with generic art."""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
A = os.path.join(REPO, 'assets')

# room coordinates (metres): main room x[-1.01, 4.49], y[-5.25, 0.19], floor z=0.02, ceiling 3.02
WIN_Y = (-3.05, -1.85)      # window opening on the right wall (x = 4.49)
WIN_Z = (0.06, 2.62)
WALL_X = 4.49
STAIR_X = (-2.18, -1.12)
STAIR_BOTTOM_Y = -1.05
N_RISE = 15
RISE = (3.02 - 0.02) / N_RISE
TREAD = 0.255
LEFT_X = -2.26


def mat(name, color, rough=0.6, metal=0.0, **kw):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m


def noisy(m, scale=40, amt=0.15, bump=0.1, col2=None):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    c = b.inputs['Base Color'].default_value[:]
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs[6].default_value = c
    mx.inputs[7].default_value = col2 or (c[0] * (1 - amt * 2), c[1] * (1 - amt * 2), c[2] * (1 - amt * 2), 1)
    nt.links.new(n.outputs['Fac'], mx.inputs['Factor']); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    if bump:
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
        nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def wood(name, c1, c2, scale=3.0, rough=0.45):
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, c1, rough)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 12, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'RINGS'; w.inputs['Scale'].default_value = scale
    w.inputs['Distortion'].default_value = 6; w.inputs['Detail'].default_value = 4
    nt.links.new(mp.outputs[0], w.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs[6].default_value = (*c1, 1); mx.inputs[7].default_value = (*c2, 1)
    nt.links.new(w.outputs['Fac'], mx.inputs['Factor']); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    return m


def block(name, lo, hi, m, bevel=0.004, coll=None, segs=2):
    lo, hi = Vector(lo), Vector(hi)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(lo + hi) / 2)
    o = bpy.context.object; o.name = name
    o.scale = hi - lo
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = bevel; bv.segments = segs; bv.limit_method = 'ANGLE'
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def wall_with_hole(name, axis_x, y0, y1, z0, z1, hole, m, thick=0.14):
    """a wall in the plane x = axis_x with a rectangular hole (ya, yb, za, zb)"""
    ya, yb, za, zb = hole
    parts = [
        ((y0, ya), (z0, z1)), ((yb, y1), (z0, z1)),
        ((ya, yb), (z0, za)), ((ya, yb), (zb, z1)),
    ]
    out = []
    for i, ((a, b), (c, d)) in enumerate(parts):
        out.append(block(f'{name}_{i}', (axis_x, a, c), (axis_x + thick, b, d), m, bevel=0))
    return out


# ---------------------------------------------------------------- generic art (replaces branded posters)
def art_image(name, w, h, seed, palette):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w] / max(w, h)
    c0, c1, c2, c3 = [np.array(p) for p in palette]
    t = (yy * 0.8 + xx * 0.4)
    img = c0[None, None] * (1 - t[..., None]) + c1[None, None] * t[..., None]
    for k in range(5):
        cx, cy, r = rng.uniform(0.1, 0.9) * w / max(w, h), rng.uniform(0.1, 0.9) * h / max(w, h), rng.uniform(0.08, 0.3)
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        col = c2 if k % 2 == 0 else c3
        a = np.clip((r - d) * 60, 0, 1)[..., None] * 0.85
        img = img * (1 - a) + col[None, None] * a
    # a horizon band
    hz = rng.uniform(0.55, 0.75) * h / max(w, h)
    a = np.clip((yy - hz) * 40, 0, 1)[..., None] * 0.6
    img = img * (1 - a) + (c0 * 0.4)[None, None] * a
    rgba = np.concatenate([img, np.ones((h, w, 1))], -1)[::-1].astype(np.float32)
    im = bpy.data.images.new(name, w, h)
    im.pixels.foreach_set(rgba.ravel())
    im.pack()
    return im


def retexture(obj, im):
    for m in obj.data.materials:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE':
                n.image = im


# ---------------------------------------------------------------- build
def build_room():
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=os.path.join(A, 'buildings', 'living_room', 'Living_Room.usdz'), scale=0.01)
    room = {o.name: o for o in bpy.data.objects if o not in before}
    R = {}
    for k, o in room.items():
        R[k] = o
    # balcony furniture + railing go away (the area becomes the stair hall)
    # coffee table + book moved 70 cm toward the TV (room to kneel between couch and table)
    for k in ('Object_12', 'Object_2'):
        if k in R:
            R[k].matrix_world = Matrix.Translation((0, -0.70, 0)) @ R[k].matrix_world
    for k in ('Object_9', 'Object_11', 'Object_15', 'Object_3'):
        if k in R:
            R[k].hide_render = True; R[k].hide_viewport = True
    # generic art instead of the branded posters / painting
    pals = [((0.85, 0.45, 0.2), (0.25, 0.1, 0.3), (0.95, 0.8, 0.4), (0.1, 0.3, 0.5)),
            ((0.15, 0.35, 0.55), (0.05, 0.08, 0.15), (0.9, 0.6, 0.3), (0.6, 0.8, 0.9)),
            ((0.6, 0.75, 0.55), (0.15, 0.25, 0.2), (0.95, 0.9, 0.7), (0.4, 0.2, 0.2)),
            ((0.9, 0.7, 0.6), (0.4, 0.2, 0.35), (0.2, 0.15, 0.4), (0.95, 0.95, 0.85)),
            ((0.3, 0.45, 0.7), (0.9, 0.55, 0.35), (0.98, 0.85, 0.55), (0.15, 0.15, 0.3))]
    for i, (k, wh) in enumerate((('Object_26', (256, 360)), ('Object_27', (256, 360)), ('Object_28', (256, 360)),
                                 ('Object_29', (256, 360)), ('Object_17', (640, 360)))):
        if k in R:
            retexture(R[k], art_image('art_' + k, wh[0], wh[1], 10 + i, pals[i]))
    return R


def build_walls():
    plaster = noisy(mat('plaster', (0.62, 0.6, 0.57), 0.85), scale=25, amt=0.05, bump=0.03)
    # right wall with the window
    wall_with_hole('wall_R', WALL_X, -5.25, 0.19, 0.0, 3.02, (WIN_Y[0], WIN_Y[1], WIN_Z[0], WIN_Z[1]), plaster)
    # left wall of the stair hall + upper parts of the balcony ends
    block('wall_L', (LEFT_X - 0.14, -5.25, 0.0), (LEFT_X, 0.19, 5.6), plaster, bevel=0)
    block('wall_B_up', (LEFT_X, 0.08, 1.30), (-1.01, 0.19, 3.02), plaster, bevel=0)
    block('wall_F_up', (LEFT_X, -5.25, 1.30), (-1.01, -5.15, 3.02), plaster, bevel=0)
    # ceiling with the stair opening
    ceil = mat('ceiling', (0.75, 0.74, 0.72), 0.9)
    block('ceil_main', (-1.01, -5.25, 3.02), (WALL_X + 0.14, 0.19, 3.18), ceil, bevel=0)
    block('ceil_hall', (LEFT_X, -1.0, 3.02), (-1.01, 0.19, 3.18), ceil, bevel=0)
    # upstairs hall (seen through the opening): floor edge, walls, ceiling
    block('up_wall_R', (-1.01, -5.25, 3.18), (-0.87, -0.9, 5.6), plaster, bevel=0)
    block('up_ceil', (LEFT_X - 0.14, -5.4, 5.6), (-0.87, 0.19, 5.75), ceil, bevel=0)
    block('up_wall_F', (LEFT_X, -5.4, 3.0), (-0.87, -5.25, 5.6), plaster, bevel=0)
    block('up_wall_B', (LEFT_X, -1.0, 3.18), (-0.87, 0.19, 5.6), plaster, bevel=0)
    # outside the window: the house's outer skin (siding) so the wall has thickness outside
    siding = noisy(mat('siding', (0.82, 0.8, 0.74), 0.7), scale=6, amt=0.04, bump=0.05)
    wall_with_hole('ext_R', WALL_X + 0.14, -6.5, 1.4, -0.3, 3.4, (WIN_Y[0], WIN_Y[1], WIN_Z[0], WIN_Z[1]), siding, thick=0.03)


def build_window():
    paint = mat('window_paint', (0.9, 0.9, 0.87), 0.35)
    glass = bpy.data.materials.new('glass'); glass.use_nodes = True
    nt = glass.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.02
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.1
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    x0, x1 = WALL_X - 0.01, WALL_X + 0.17
    ya, yb = WIN_Y; za, zb = WIN_Z
    f = 0.06
    parts = []
    # casing (jambs, head, sill with nose)
    parts.append(block('win_jamb_a', (x0, ya - f, za), (x1, ya, zb + f), paint, 0.006))
    parts.append(block('win_jamb_b', (x0, yb, za), (x1, yb + f, zb + f), paint, 0.006))
    parts.append(block('win_head', (x0, ya - f, zb), (x1, yb + f, zb + f), paint, 0.006))
    parts.append(block('win_sill', (x0 - 0.06, ya - f - 0.04, za - 0.035), (x1 + 0.03, yb + f + 0.04, za), paint, 0.008))
    parts.append(block('win_apron', (x0 - 0.02, ya - f, za - 0.12), (x0, yb + f, za - 0.035), paint, 0.004))
    # sashes: the lower one is pushed up (open), the upper one fixed
    def sash(name, z0, z1, xc):
        s = 0.045
        o = [block(name + '_b', (xc - 0.02, ya, z0), (xc + 0.02, yb, z0 + s), paint, 0.004),
             block(name + '_t', (xc - 0.02, ya, z1 - s), (xc + 0.02, yb, z1), paint, 0.004),
             block(name + '_l', (xc - 0.02, ya, z0), (xc + 0.02, ya + s, z1), paint, 0.004),
             block(name + '_r', (xc - 0.02, yb - s, z0), (xc + 0.02, yb, z1), paint, 0.004),
             block(name + '_m', (xc - 0.012, (ya + yb) / 2 - 0.012, z0), (xc + 0.012, (ya + yb) / 2 + 0.012, z1), paint, 0.003)]
        g = block(name + '_glass', (xc - 0.003, ya + s, z0 + s), (xc + 0.003, yb - s, z1 - s), glass, 0)
        o.append(g)
        return o
    mid = zb - 1.0
    parts += sash('sash_up', mid, zb, WALL_X + 0.11)
    parts += sash('sash_lo', mid + 0.02, zb - 0.02, WALL_X + 0.05)    # lower sash pushed all the way up (open)
    # curtains: soft folded panels on both sides
    cloth = mat('curtain', (0.55, 0.6, 0.66), 0.9, **{'Sheen Weight': 0.5})
    for side, (c0, c1) in (('a', (ya - 0.55, ya - 0.02)), ('b', (yb + 0.02, yb + 0.5))):
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=4, size=1)
        cu = bpy.context.object; cu.name = 'curtain_' + side
        me = cu.data
        for v in me.vertices:
            u = v.co.x + 0.5; t = v.co.y + 0.5
            y = c0 + (c1 - c0) * u
            z = 0.05 + (min(zb + 0.25, 2.95) - 0.05) * t
            x = WALL_X - 0.09 - 0.035 * math.sin(u * math.pi * 9) * (0.6 + 0.4 * (1 - t))
            v.co = (x, y, z)
        me.materials.append(cloth)
        so = cu.modifiers.new('t', 'SOLIDIFY'); so.thickness = 0.006
        for p in me.polygons: p.use_smooth = True
    # curtain rod
    steel = mat('rod', (0.3, 0.3, 0.3), 0.3, 1.0)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=(yb - ya) + 1.3, location=(WALL_X - 0.09, (ya + yb) / 2, min(zb + 0.27, 2.96)), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(steel); bpy.context.object.name = 'curtain_rod'
    return parts


def build_stairs():
    oak = wood('stair_oak', (0.42, 0.26, 0.14), (0.3, 0.17, 0.08), scale=4)
    white = mat('stair_white', (0.88, 0.87, 0.84), 0.4)
    xa, xb = STAIR_X
    objs = []
    for i in range(N_RISE):
        z_top = 0.02 + RISE * (i + 1)
        y_front = STAIR_BOTTOM_Y - TREAD * i
        if i < N_RISE - 1:
            # tread with a rounded nose overhang
            objs.append(block(f'tread_{i}', (xa, y_front - TREAD, z_top - 0.035), (xb, y_front + 0.025, z_top), oak, 0.008, segs=3))
        objs.append(block(f'riser_{i}', (xa + 0.01, y_front - 0.02, z_top - RISE), (xb - 0.01, y_front, z_top - 0.035), white, 0.002))
    # landing on top (upstairs floor)
    top_y = STAIR_BOTTOM_Y - TREAD * (N_RISE - 1)
    objs.append(block('landing', (LEFT_X, -5.25, 3.02 - 0.16), (-0.87, top_y + 0.02, 3.02), oak, 0.006))
    # stringer on the open (room) side, white, sloped
    L = math.hypot(TREAD * (N_RISE - 1), RISE * N_RISE)
    ang = math.atan2(RISE * N_RISE, TREAD * (N_RISE - 1))
    bpy.ops.mesh.primitive_cube_add(size=1)
    st = bpy.context.object; st.name = 'stringer'
    st.scale = (0.05, L, 0.28); bpy.ops.object.transform_apply(scale=True)
    st.rotation_euler = (-ang, 0, 0)
    st.location = (xb + 0.025, STAIR_BOTTOM_Y - TREAD * (N_RISE - 1) / 2 + 0.02, 0.02 + RISE * N_RISE / 2 - 0.12)
    st.data.materials.append(white); bv = st.modifiers.new('b', 'BEVEL'); bv.width = 0.006; bv.segments = 2
    # balusters + handrail
    for i in range(N_RISE - 1):
        y = STAIR_BOTTOM_Y - TREAD * i - TREAD * 0.5
        z0 = 0.02 + RISE * (i + 1)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.014, depth=0.9, location=(xb - 0.04, y, z0 + 0.45))
        b = bpy.context.object; b.name = f'baluster_{i}'; b.data.materials.append(white)
    # newel post at the bottom
    objs.append(block('newel', (xb - 0.09, STAIR_BOTTOM_Y - 0.06, 0.02), (xb + 0.01, STAIR_BOTTOM_Y + 0.04, 1.12), white, 0.01))
    objs.append(block('newel_cap', (xb - 0.105, STAIR_BOTTOM_Y - 0.075, 1.12), (xb + 0.025, STAIR_BOTTOM_Y + 0.055, 1.16), oak, 0.01))
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.03, depth=L + 0.1)
    hr = bpy.context.object; hr.name = 'handrail'
    hr.rotation_euler = (math.pi / 2 - ang, 0, 0)
    hr.location = (xb - 0.04, STAIR_BOTTOM_Y - TREAD * (N_RISE - 1) / 2 - 0.05, 0.02 + RISE * N_RISE / 2 + 0.95)
    hr.data.materials.append(oak)
    return objs


def stair_height(y):
    """floor height of the stairs under a point at y (for foot placement)"""
    k = (STAIR_BOTTOM_Y - y) / TREAD
    if k <= 0: return 0.02
    i = min(N_RISE - 1, int(math.floor(k)) + 1)
    return 0.02 + RISE * i


def build_outside():
    """front yard, sidewalk, street, a house across the street (suburban_house), police car slot"""
    grass = noisy(mat('grass', (0.045, 0.10, 0.03), 0.95), scale=60, amt=0.25, bump=0.25, col2=(0.08, 0.13, 0.035, 1))
    asphalt = noisy(mat('asphalt', (0.06, 0.06, 0.065), 0.8), scale=120, amt=0.3, bump=0.1)
    conc = noisy(mat('concrete', (0.45, 0.44, 0.42), 0.8), scale=40, amt=0.1, bump=0.05)
    block('yard', (WALL_X + 0.17, -40, -0.25), (14.0, 40, 0.02), grass, 0)
    block('sidewalk', (14.0, -40, -0.25), (15.8, 40, 0.02), conc, 0.01)
    block('curb', (15.8, -40, -0.25), (16.0, 40, -0.02), conc, 0.01)
    block('street', (16.0, -40, -0.35), (24.0, 40, -0.16), asphalt, 0)
    block('curb2', (24.0, -40, -0.25), (24.2, 40, -0.02), conc, 0.01)
    block('sidewalk2', (24.2, -40, -0.25), (26.0, 40, 0.0), conc, 0.01)
    block('yard2', (26.0, -40, -0.25), (60, 40, -0.05), grass, 0)
    # walkway from the street to the front door (door is south of the window, off screen)
    block('walkway', (WALL_X + 0.17, -6.4, -0.25), (14.0, -5.2, 0.03), conc, 0.01)
    # lane markings: plain dashes (no text)
    paint = mat('lane', (0.85, 0.75, 0.3), 0.6)
    for k in range(-12, 13):
        block(f'dash_{k}', (19.95, k * 3.0, -0.16), (20.05, k * 3.0 + 1.5, -0.155), paint, 0)
    # house across the street
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=os.path.join(A, 'buildings', 'suburban_house', 'Suburban_House.usdz'), scale=0.01)
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None]
    piv = bpy.data.objects.new('house_across', None); bpy.context.scene.collection.objects.link(piv)
    for o in roots: o.parent = piv
    piv.rotation_euler = (0, 0, math.radians(90))     # its front (-Y) turns to face the street (-X)
    piv.location = (33.0, 0.0, 1.0)
    return piv


def place_police_car():
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=os.path.join(A, 'vehicles', 'police_car_modern', 'Police_car.usdz'), scale=0.01)
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None]
    piv = bpy.data.objects.new('police_car', None); bpy.context.scene.collection.objects.link(piv)
    for o in roots: o.parent = piv
    # paint out the lettering: every image texture on the body gets its dark text pixels filled
    for o in new:
        if o.type != 'MESH': continue
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and not n.image.get('cleaned'):
                    clean_lettering(n.image)
    piv.location = (17.1, -3.0, -0.16)
    return piv, new


def clean_lettering(im):
    """remove printed lettering/numbers from the livery texture (no text on screen):
    black letters inside the white door panels -> white; small white text on black -> black"""
    from scipy import ndimage
    w, h = im.size
    if w * h == 0 or im.get('cleaned'): return
    px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px)
    a = px.reshape(h, w, 4)
    lum = a[..., :3].mean(-1)
    light = lum > 0.5
    sc = w / 2048.0
    # 1. dark blobs fully enclosed by white, letter sized
    lab, n = ndimage.label(~light)
    sl = ndimage.find_objects(lab)
    filled = np.zeros(lum.shape, bool)
    areas = ndimage.sum(np.ones_like(lum), lab, range(1, n + 1))
    for i, s_ in enumerate(sl):
        if s_ is None: continue
        hh, ww = s_[0].stop - s_[0].start, s_[1].stop - s_[1].start
        if areas[i] < 16000 * sc * sc and hh < 260 * sc and ww < 260 * sc:
            ring = ndimage.binary_dilation(lab[s_] == i + 1, iterations=4) & ~(lab[s_] == i + 1)
            sub = light[s_]
            if ring.sum() and sub[ring].mean() > 0.9:
                m = lab[s_] == i + 1
                region = a[s_]
                region[m, :3] = np.median(region[ring][:, :3], axis=0)
                filled[s_] |= m
    # anti-aliased letter outlines
    edge = ndimage.binary_dilation(filled, iterations=3) & ~filled
    if edge.any():
        good = (a[..., :3].mean(-1) > 0.8) & ~filled
        if good.any():
            a[edge, :3] = np.median(a[good][:, :3], axis=0)
    # 2. small white text on black
    light = a[..., :3].mean(-1) > 0.5
    lab, n = ndimage.label(light)
    sl = ndimage.find_objects(lab)
    for i, s_ in enumerate(sl):
        if s_ is None: continue
        hh, ww = s_[0].stop - s_[0].start, s_[1].stop - s_[1].start
        if 14 * sc < hh < 70 * sc and ww < 90 * sc:
            ring = ndimage.binary_dilation(lab[s_] == i + 1, iterations=6) & ~(lab[s_] == i + 1)
            sub = light[s_]
            if ring.sum() and sub[ring].mean() < 0.2:
                m = ndimage.binary_dilation(lab[s_] == i + 1, iterations=2)
                region = a[s_]
                region[m, :3] = np.median(region[ring][:, :3], axis=0)
    im.pixels.foreach_set(a.ravel()); im['cleaned'] = 1
    im.pack()


# ---------------------------------------------------------------- lighting
def lights_night(scn):
    w = bpy.data.worlds.new('night'); scn.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.012, 0.02, 0.05, 1); bg.inputs[1].default_value = 1.0
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(62), 0, math.radians(75)))
    moon = bpy.context.object; moon.name = 'moon'; moon.data.energy = 0.7; moon.data.color = (0.55, 0.68, 1.0); moon.data.angle = math.radians(1.5)
    # moonlight spilling through the window (soft fill)
    bpy.ops.object.light_add(type='AREA', location=(WALL_X + 0.4, sum(WIN_Y) / 2, sum(WIN_Z) / 2))
    wl = bpy.context.object; wl.name = 'window_fill'; wl.data.shape = 'RECTANGLE'
    wl.data.size, wl.data.size_y = (WIN_Y[1] - WIN_Y[0]), (WIN_Z[1] - WIN_Z[0])
    wl.rotation_euler = (0, math.radians(-90), 0); wl.data.energy = 30; wl.data.color = (0.45, 0.6, 1.0)
    # the warm lamp next to the couch (inside the shade)
    bpy.ops.object.light_add(type='POINT', location=(0.04, -1.24, 1.08))
    lp = bpy.context.object; lp.name = 'lamp_bulb'; lp.data.energy = 70; lp.data.color = (1.0, 0.68, 0.38); lp.data.shadow_soft_size = 0.05
    # very low blue ambient so shadows are not pure black
    bpy.ops.object.light_add(type='AREA', location=(1.7, -2.6, 2.95))
    amb = bpy.context.object; amb.name = 'ambient'; amb.data.size = 5; amb.data.energy = 6; amb.data.color = (0.4, 0.5, 0.95)
    return dict(moon=moon, fill=wl, lamp=lp, amb=amb, world=bg)


def lights_day(scn, inside=True):
    w = bpy.data.worlds.new('day'); scn.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(18); sky.sun_rotation = math.radians(75); sky.sun_intensity = 0.35
    nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.35
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(68), 0, math.radians(75)))
    sun = bpy.context.object; sun.name = 'sun'; sun.data.energy = 4.0; sun.data.color = (1.0, 0.9, 0.75); sun.data.angle = math.radians(2)
    L = dict(sun=sun, world=bg)
    if inside:
        bpy.ops.object.light_add(type='AREA', location=(WALL_X + 0.4, sum(WIN_Y) / 2, sum(WIN_Z) / 2))
        wl = bpy.context.object; wl.name = 'window_fill'; wl.data.shape = 'RECTANGLE'
        wl.data.size, wl.data.size_y = (WIN_Y[1] - WIN_Y[0]) * 1.4, (WIN_Z[1] - WIN_Z[0]) * 1.2
        wl.rotation_euler = (0, math.radians(-90), 0); wl.data.energy = 400; wl.data.color = (1.0, 0.9, 0.78)
        bpy.ops.object.light_add(type='AREA', location=(1.7, -2.6, 2.95))
        amb = bpy.context.object; amb.name = 'ambient'; amb.data.size = 5; amb.data.energy = 220; amb.data.color = (1.0, 0.96, 0.9)
        bpy.ops.object.light_add(type='AREA', location=(-1.65, -3.0, 2.9))
        hall = bpy.context.object; hall.name = 'hall'; hall.data.size = 1.5; hall.data.energy = 90; hall.data.color = (1.0, 0.95, 0.88)
        L.update(fill=wl, amb=amb, hall=hall)
    return L


def surface_z(x, y, top=2.5, ignore=()):
    """height of the first surface below (x, y) - to rest props ON things"""
    scn = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    o = Vector((x, y, top))
    for _ in range(10):
        hit, loc, nrm, idx, ob, mtx = scn.ray_cast(dg, o, Vector((0, 0, -1)))
        if not hit: return 0.02
        if ob.name in ignore or ob.hide_render:
            o = loc - Vector((0, 0, 0.001)); continue
        return loc.z
    return 0.02
