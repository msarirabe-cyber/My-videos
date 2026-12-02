"""iq30_video scene 2B ("30 IQ") - city street, bathroom-in-the-building, front door, brain cutaway, built props.
Builds on build.py / build34.py (same PS1 pass, same faces, same cast)."""
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build34 import *        # noqa  (build.* helpers, load_car, eval_bbox ...)
import build, build34

# ---------------- world layout (metres) ----------------
# His building (old_apartment_building) at the origin, front facade at y ~ -3.5, its yard pad to y = -10.56.
SIDEWALK_N = (-14.5, -10.5)     # near sidewalk (his side)
ROAD = (-22.5, -14.5)           # 2 lanes, traffic along X
SIDEWALK_S = (-26.5, -22.5)     # far sidewalk
STREET_X = (-90.0, 90.0)
# bathroom placed behind the 2nd-floor window right above the front door
BATH_ROT = 90.0
BATH_T = Vector((2.65, -5.63, 3.9))
WIN_LOCAL = dict(x=2.38, y=(3.10, 3.96), z=(1.35, 2.45), depth=0.42)   # window cut in the bath's toilet wall (bath model coords)


def _road_tiles():
    root, rm = load_road()
    tiles = {}
    for o in rm:
        for key, nm in (('road', 'Plane_001'), ('pavers', 'Plane_005'), ('asphalt', 'Plane_006')):
            if o.name.startswith(nm + '_'): tiles[key] = o
    for o in rm:
        if o not in tiles.values(): bpy.data.objects.remove(o, do_unlink=True)
    for o in tiles.values():   # bake to world, centre the plane on its origin
        mw = o.matrix_world.copy(); o.parent = None; o.data.transform(mw); o.matrix_world = Matrix()
        vs = [v.co for v in o.data.vertices]
        lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)]); c = (lo + hi) / 2
        o.data.transform(Matrix.Translation(-Vector((c.x, c.y, lo.z)))); o.data.update()
        o.hide_render = True; o.hide_viewport = True
    return tiles


def _tile(src, name, x0, x1, y0, y1, z, along_x=True, tile_len=None):
    """lay copies of a 4x6 tile plane to fill the rectangle; long side (6 m) along X when along_x."""
    vs = [v.co for v in src.data.vertices]; w = max(v.x for v in vs) - min(v.x for v in vs); l = max(v.y for v in vs) - min(v.y for v in vs)   # 4, 6
    W = y1 - y0; L = tile_len or l * W / w
    out = []; n = max(1, int(round((x1 - x0) / L)))
    L = (x1 - x0) / n
    for i in range(n):
        o = src.copy(); o.name = f'{name}_{i}'; bpy.context.scene.collection.objects.link(o)
        o.hide_render = False; o.hide_viewport = False
        o.rotation_euler.z = math.radians(90) if along_x else 0
        o.scale = (W / w, L / l, 1)
        o.location = (x0 + (i + 0.5) * L, (y0 + y1) / 2, z); out.append(o)
    return out


def blank_signs(img, frac=0.38):
    """Owner rule: no readable text. Shop textures have the sign board in the bottom rows of the image data:
    replace that band with a very heavy blur (a plain coloured board) and soften window posters."""
    w, h = img.size
    if w == 0: return
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, img.channels)
    from scipy.ndimage import gaussian_filter, zoom
    band = int(h * frac)
    for c in range(min(3, img.channels)):
        sig = max(4, w // 8)
        px[:band, :, c] = gaussian_filter(px[:band, :, c], sigma=(band / 3, sig), mode='nearest')
        px[band:, :, c] = gaussian_filter(px[band:, :, c], sigma=1.6, mode='nearest')   # posters in windows -> unreadable
    img.pixels.foreach_set(px.ravel()); img.pack()


def load_buildings():
    """Elbolillo 'Buildings' (CC BY) -> 10 prototype collections (hidden) for instancing."""
    objs = build._new_objs(lambda: bpy.ops.wm.usd_import(filepath=A + '/buildings/elbolillo_buildings/Buildings.usdz', import_textures_mode='IMPORT_PACK'))
    root = build._root(objs, 'BLD_import', 0.05)
    bpy.context.view_layer.update()
    groups = {}
    for o in objs:
        if o.type != 'MESH': continue
        g = o.name.rsplit('_', 2)[0] if o.name.startswith('Building_0') else 'Building'
        g = '_'.join(o.name.split('_')[:2]) if o.name.startswith('Building_0') else 'Building'
        groups.setdefault(g, []).append(o)
    done = set(); protos = []
    for g, ms in sorted(groups.items()):
        lo, hi = bbox(ms)
        col = bpy.data.collections.new('PROTO_' + g)
        for o in ms:
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
            for c in o.users_collection: c.objects.unlink(o)
            col.objects.link(o)
            for s in o.material_slots:
                m = s.material
                if not m or not m.use_nodes: continue
                for n in m.node_tree.nodes:
                    if n.type == 'TEX_IMAGE':
                        n.interpolation = 'Closest'
                        if 'Shops' in m.name and n.image and n.image.name not in done:
                            blank_signs(n.image); done.add(n.image.name)
                _add_tint(m)
        # pivot: bottom, centre in x, the shop-front side (min y)
        col.instance_offset = (((lo.x + hi.x) / 2), lo.y, lo.z)
        protos.append(dict(name=g, col=col, w=hi.x - lo.x, d=hi.y - lo.y, h=hi.z - lo.z, meshes=ms))
    for o in objs:
        if o.type != 'MESH' and o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)
    return protos


def _add_tint(m):
    """multiply base colour by the instancer's 'tint' (so repeated buildings get different colours)."""
    nt = m.node_tree
    if any(n.name == 'TINT_MUL' for n in nt.nodes): return
    b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
    if not b: return
    b = b[0]; inp = b.inputs['Base Color']
    att = nt.nodes.new('ShaderNodeAttribute'); att.attribute_type = 'INSTANCER'; att.attribute_name = 'tint'
    has = nt.nodes.new('ShaderNodeAttribute'); has.attribute_type = 'INSTANCER'; has.attribute_name = 'has_tint'
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.name = 'TINT_MUL'
    nt.links.new(has.outputs['Fac'], mul.inputs['Factor'])
    if inp.is_linked:
        nt.links.new(inp.links[0].from_socket, mul.inputs[6])
    else:
        mul.inputs[6].default_value = inp.default_value
    nt.links.new(att.outputs['Color'], mul.inputs[7]); nt.links.new(mul.outputs[2], inp)


def place_building(proto, x, front_y, facing_south=True, tint=(1, 1, 1), name=None):
    e = bpy.data.objects.new(name or ('BLD_' + proto['name']), None); e.instance_type = 'COLLECTION'; e.instance_collection = proto['col']
    bpy.context.scene.collection.objects.link(e)
    e.location = (x, front_y, 0.0); e.rotation_euler.z = 0.0 if facing_south else math.pi
    e['tint'] = tint; e['has_tint'] = 1.0
    return e


def build_city(seed=4):
    """His building + street + both sides lined with buildings (owner: no bare roads)."""
    rnd = random.Random(seed)
    sroot, smeshes = load_set('street')            # old apartment building at the origin
    tiles = _road_tiles()
    road = _tile(tiles['road'], 'ROAD', *STREET_X, *ROAD, 0.012)
    swn = _tile(tiles['asphalt'], 'SIDEWALK_N', *STREET_X, *SIDEWALK_N, 0.035, tile_len=4.0)
    sws = _tile(tiles['asphalt'], 'SIDEWALK_S', *STREET_X, *SIDEWALK_S, 0.035, tile_len=4.0)
    kerb_m = mat('kerb', (0.55, 0.55, 0.53), rough=0.8, spec=0.1)
    kerbs = []
    for y in (SIDEWALK_N[0], SIDEWALK_S[1]):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(STREET_X[1] - STREET_X[0], 0.18, 0.15), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.015, segments=2, affect='EDGES')
        k = obj_from_bm(bm, 'KERB', kerb_m); k.location = (0, y, 0.06); kerbs.append(k)
    gnd = tiles['asphalt'].copy(); bpy.context.scene.collection.objects.link(gnd); gnd.name = 'GROUND'
    gnd.hide_render = gnd.hide_viewport = False; gnd.scale = (60, 40, 1); gnd.location = (0, -20, -0.02)
    protos = load_buildings()
    tints = [(1, 1, 1), (1.0, 0.9, 0.82), (0.85, 0.9, 1.0), (1.0, 1.0, 0.88), (0.9, 0.82, 0.78), (0.92, 1.0, 0.92)]
    blds = []
    # far side (fronts facing +Y onto the far sidewalk)
    x = STREET_X[0]; i = 0
    order = protos[:]; rnd.shuffle(order)
    while x < STREET_X[1]:
        p = order[i % len(order)]; i += 1
        blds.append(place_building(p, x + p['w'] / 2, SIDEWALK_S[0], facing_south=False, tint=rnd.choice(tints)))
        x += p['w'] + rnd.uniform(0.0, 0.4)
    # his side, left and right of his building (fronts facing -Y onto the near sidewalk)
    for x0, x1, sgn in ((-17.5, STREET_X[0], -1), (15.8, STREET_X[1], 1)):
        x = x0; rnd.shuffle(order)
        k = 0
        while (x - x1) * sgn < 0:
            p = order[k % len(order)]; k += 1
            cx = x + sgn * p['w'] / 2
            blds.append(place_building(p, cx, SIDEWALK_N[1], facing_south=True, tint=rnd.choice(tints)))
            x += sgn * (p['w'] + rnd.uniform(0.0, 0.4))
    return dict(set=smeshes, street_root=sroot, road=road, sidewalks=swn + sws, kerbs=kerbs, ground=gnd, protos=protos, buildings=blds)


def city_ps1(city, tex_px=128):
    done = {}
    ps1.textures(city['set'], 512, done)        # his building: one texture atlas for the whole house -> keep 512 so close shots don't turn to mosaic
    allm = city['road'] + city['sidewalks'] + city['kerbs'] + [city['ground']]
    for p in city['protos']: allm += p['meshes']
    ps1.textures(allm, 256, done); ps1.decimate(city['set'], 0.5); ps1.wobble(city['set'] + [m for p in city['protos'] for m in p['meshes']])


# ---------------- bathroom inside his building ----------------
def bath_in_building(window_frame=True):
    root, bm_ = load_set('bath')
    root.rotation_euler.z = math.radians(BATH_ROT); root.location = BATH_T; bpy.context.view_layer.update()
    R = Matrix.Translation(BATH_T) @ Matrix.Rotation(math.radians(BATH_ROT), 4, 'Z')
    def W(p): return R @ Vector(p)
    a = W((WIN_LOCAL['x'] - 0.08, WIN_LOCAL['y'][0], WIN_LOCAL['z'][0])); b = W((WIN_LOCAL['x'] + WIN_LOCAL['depth'], WIN_LOCAL['y'][1], WIN_LOCAL['z'][1]))
    box = ((min(a.x, b.x), max(a.x, b.x)), (min(a.y, b.y), max(a.y, b.y)), (min(a.z, b.z), max(a.z, b.z)))
    n = _cut_split(bm_, box)
    info = dict(set=bm_, root=root, R=R, win_box=box, cut=n)
    if window_frame: info['frame'] = make_open_window(box)
    return info


def _cut_split(objs, box):
    """cut a rectangular hole: faces fully inside go; faces crossing the box are bisected first."""
    (x0, x1), (y0, y1), (z0, z1) = box; n = 0
    for o in objs:
        mw = o.matrix_world; inv = mw.inverted()
        lo, hi = bbox([o])
        if hi.x < x0 or lo.x > x1 or hi.y < y0 or lo.y > y1 or hi.z < z0 or lo.z > z1: continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0)), ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))):
            p = inv @ Vector(co); nn = (inv.to_3x3().transposed().inverted() @ Vector(no)).normalized()
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=p, plane_no=nn)
        e = 1e-4
        dead = [f for f in bm.faces if all(x0 - e <= (mw @ v.co).x <= x1 + e and y0 - e <= (mw @ v.co).y <= y1 + e and z0 - e <= (mw @ v.co).z <= z1 + e for v in f.verts)]
        if dead: bmesh.ops.delete(bm, geom=dead, context='FACES'); n += len(dead)
        bm.to_mesh(o.data); bm.free()
    return n


def make_open_window(box):
    """white PVC window frame lining the hole + one casement sash swung open inward (no glass in the path)."""
    (x0, x1), (y0, y1), (z0, z1) = box
    fm = mat('pvc_white', (0.88, 0.88, 0.86), rough=0.45, spec=0.4)
    gm = mat('win_glass', (0.55, 0.65, 0.72), rough=0.05, spec=0.8, alpha=0.25)
    parts = []
    t = 0.06; dy = y1 - y0
    def bar(cx, cy, cz, sx, sy, sz, m=fm, name='WINFRAME'):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(sx, sy, sz) * 0.2, segments=2, affect='EDGES')
        o = obj_from_bm(bm, name, m); o.location = (cx, cy, cz); parts.append(o); return o
    cx = (x0 + x1) / 2; W_ = x1 - x0; H = z1 - z0
    # the hole is in a wall whose normal is world -Y (bath rotated); frame lies in the XZ plane
    yc = (y0 + y1) / 2; dep = y1 - y0
    bar(x0 + t / 2, yc, (z0 + z1) / 2, t, dep, H); bar(x1 - t / 2, yc, (z0 + z1) / 2, t, dep, H)
    bar(cx, yc, z0 + t / 2, W_, dep, t); bar(cx, yc, z1 - t / 2, W_, dep, t)
    # sill inside
    bar(cx, y1 + 0.06, z0 + 0.015, W_ + 0.08, 0.16, 0.03)
    # open sash, hinged on the left jamb, swung 100 deg into the room
    sw = W_ - 2 * t
    sash = bpy.data.objects.new('SASH', None); bpy.context.scene.collection.objects.link(sash)
    sash.location = (x0 + t, y1, z0 + t)
    s_parts = []
    for (px, pz, sx, sz) in ((0.025, (H - 2 * t) / 2, 0.05, H - 2 * t), (sw - 0.025, (H - 2 * t) / 2, 0.05, H - 2 * t),
                             (sw / 2, 0.025, sw, 0.05), (sw / 2, H - 2 * t - 0.025, sw, 0.05)):
        o = bar(px, 0.0, pz, sx, 0.05, sz); o.parent = sash; s_parts.append(o)
    g = bar(sw / 2, 0.0, (H - 2 * t) / 2, sw - 0.08, 0.008, H - 2 * t - 0.08, gm, 'SASH_GLASS'); g.parent = sash
    sash.rotation_euler.z = math.radians(-100)
    parts.append(sash)
    return parts


def facade_window_glass(city_set, box):
    """remove the facade's glass pane in front of the bathroom window (camera flies out through it)."""
    (x0, x1), (y0, y1), (z0, z1) = box
    return _cut_split([o for o in city_set if o.name.endswith('.001') or 'glass' in ''.join(s.material.name for s in o.material_slots if s.material)],
                      ((x0 - 0.3, x1 + 0.3), (y0 - 1.6, y1), (z0 - 0.5, z1 + 0.5)))


# ---------------- front door (double door split into two hinged leaves) ----------------
DOOR_BOX = ((-2.222, 0.461), (-2.56, -2.50), (0.025, 2.898))
def _keep_box(o, box):
    """bisect o's mesh on the box planes and keep only the faces inside the box."""
    (x0, x1), (y0, y1), (z0, z1) = box; mw = o.matrix_world; inv = mw.inverted()
    bm = bmesh.new(); bm.from_mesh(o.data)
    for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, 0, z1), (0, 0, 1))):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=inv @ Vector(co), plane_no=(inv.to_3x3().transposed().inverted() @ Vector(no)).normalized())
    e = 1e-4
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(x0 - e <= (mw @ v.co).x <= x1 + e and y0 - e <= (mw @ v.co).y <= y1 + e and z0 - e <= (mw @ v.co).z <= z1 + e for v in f.verts)], context='FACES')
    bm.to_mesh(o.data); bm.free()

def split_front_door(city_set):
    """the old building's green double door is part of its single mesh. Cut it out and replace it with two
    hinged leaves (bevelled 5 cm slabs) that carry the model's OWN door texture: the UVs are taken from the
    original door faces (affine fit x,z -> u,v), so the door looks exactly as before, but can swing open."""
    main = [o for o in city_set if o.name == 'Material2'][0]
    mw = main.matrix_world; (x0, x1), (y0, y1), (z0, z1) = DOOR_BOX; xm = (x0 + x1) / 2
    uvl = main.data.uv_layers[0].data; rows, uvs = [], []
    for p in main.data.polygons:
        if (mw.to_3x3() @ p.normal).y < 0 and all(x0 <= (mw @ main.data.vertices[i].co).x <= x1 and abs((mw @ main.data.vertices[i].co).y + 2.53) < 0.03 and (mw @ main.data.vertices[i].co).z < 2.9 for i in p.vertices):
            for li, vi in zip(p.loop_indices, p.vertices):
                w = mw @ main.data.vertices[vi].co; rows.append((w.x, w.z, 1.0)); uvs.append(tuple(uvl[li].uv))
    M, *_ = np.linalg.lstsq(np.array(rows), np.array(uvs), rcond=None)
    mat_ = main.material_slots[0].material
    dark = mat('door_edge', (0.12, 0.13, 0.08), rough=0.7, spec=0.2)
    yc = -2.53; T = 0.05; leaves = []
    for side, (a, b, hx) in (('L', (x0 + 0.01, xm - 0.004, x0)), ('R', (xm + 0.004, x1 - 0.01, x1))):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(b - a, T, z1 - z0 - 0.02), verts=bm.verts)
        bmesh.ops.translate(bm, vec=((a + b) / 2, yc + T / 2 - 0.005, (z0 + z1) / 2), verts=bm.verts)
        uv = bm.loops.layers.uv.new(main.data.uv_layers[0].name)
        for f in bm.faces:
            f.material_index = 0 if abs(f.normal.y) > 0.9 else 1
            for l in f.loops:
                X, Z = l.vert.co.x, l.vert.co.z; l[uv].uv = tuple(np.array((X, Z, 1.0)) @ M)
        me = bpy.data.meshes.new('DOOR_' + side); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new('DOOR_' + side, me); bpy.context.scene.collection.objects.link(o)
        me.materials.append(mat_); me.materials.append(dark)
        hinge = bpy.data.objects.new('HINGE_' + side, None); bpy.context.scene.collection.objects.link(hinge)
        hinge.location = (hx, yc, 0.0); o.parent = hinge; o.location = (-hx, -yc, 0.0)
        # door handle (dark metal pull bar) on the inner edge of each leaf
        hm = mat('door_handle', (0.2, 0.2, 0.2), rough=0.3, spec=0.7)
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.012, radius2=0.012, depth=0.3)
        hd = obj_from_bm(bm, 'HANDLE_' + side, hm); hd.parent = o
        hd.location = ((b - 0.08) if side == 'L' else (a + 0.08), yc - 0.05, 1.05)
        leaves.append((hinge, o))
    _cut_split([main], DOOR_BOX)
    # lobby floor behind the door (the model is a hollow shell with no ground under it)
    fl = mat('lobby_floor', (0.42, 0.4, 0.37), rough=0.6, spec=0.3, img=noise_image('lobby_tex', (0.42, 0.4, 0.37), 0.05, 32, 5))
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    lob = obj_from_bm(bm, 'LOBBY_FLOOR', fl); lob.scale = (20.0, 7.4, 1); lob.location = (-0.9, 1.0, 0.03)
    return leaves


# ---------------- built props ----------------
def make_lamp_post(name='LAMPPOST', loc=(0, 0, 0), heading=0.0, height=5.2):
    """cast-iron street lamp: fluted base, tapered pole, curved arm, lantern head. Origin at the base centre."""
    metal = mat('lamp_metal', (0.08, 0.1, 0.09), rough=0.45, spec=0.5)
    glass = mat('lamp_glass', (1.0, 0.95, 0.8), rough=0.2, spec=0.5)
    bm = bmesh.new()
    prof = [(0.0, 0.0), (0.11, 0.0), (0.11, 0.05), (0.095, 0.08), (0.09, 0.3), (0.075, 0.4), (0.07, 0.5), (0.065, 0.7), (0.06, height * 0.9), (0.05, height)]
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for p, q in zip(vs, vs[1:]): bm.edges.new((p, q))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=12, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    pole = obj_from_bm(bm, name, metal)
    # curved arm: a swept tube
    bm = bmesh.new(); pts = [Vector((0, 0, height - 0.05)), Vector((0.25, 0, height + 0.18)), Vector((0.6, 0, height + 0.22)), Vector((0.9, 0, height + 0.12))]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, 3)] - pts[max(i - 1, 0)]).normalized(); q = d.to_track_quat('Z', 'Y')
        rings.append([bm.verts.new(p + q @ Vector((0.03 * math.cos(a), 0.03 * math.sin(a), 0))) for a in [k * math.pi / 4 for k in range(8)]])
    for r1, r2 in zip(rings, rings[1:]):
        for k in range(8): bm.faces.new((r1[k], r1[(k + 1) % 8], r2[(k + 1) % 8], r2[k]))
    arm = obj_from_bm(bm, name + '_arm', metal); arm.parent = pole
    # lantern head
    bm = bmesh.new(); prof = [(0.0, 0.32), (0.06, 0.32), (0.22, 0.2), (0.24, 0.17), (0.16, 0.0), (0.0, 0.0)]
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for p, q in zip(vs, vs[1:]): bm.edges.new((p, q))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=10, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    head = obj_from_bm(bm, name + '_head', metal); head.parent = pole; head.location = (0.9, 0, height - 0.2)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.13); bmesh.ops.scale(bm, vec=(1, 1, 0.6), verts=bm.verts)
    bulb = obj_from_bm(bm, name + '_glass', glass); bulb.parent = pole; bulb.location = (0.9, 0, height - 0.2)
    pole.location = loc; pole.rotation_euler.z = heading
    return pole, [pole, arm, head, bulb]


def make_cone(name='CONE', h=0.7):
    """traffic cone (70 cm): square rubber base, orange PVC cone, two white reflective bands, hollow inside."""
    org = mat('cone_orange', (1.0, 0.25, 0.02), rough=0.5, spec=0.3)
    wht = mat('cone_white', (0.95, 0.95, 0.95), rough=0.35, spec=0.4)
    blk = mat('cone_base', (0.05, 0.05, 0.05), rough=0.8, spec=0.1)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(0.38, 0.38, 0.03), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.02, segments=3, affect='EDGES'); bmesh.ops.translate(bm, vec=(0, 0, 0.015), verts=bm.verts)
    base = obj_from_bm(bm, name + '_base', blk)
    def ring(z0, z1, m, nm):
        r0 = 0.14 * (1 - z0 / h) + 0.025; r1 = 0.14 * (1 - z1 / h) + 0.025
        bm = bmesh.new(); prof = [(r0 - 0.008, z0), (r0, z0), (r1, z1), (r1 - 0.008, z1)]
        vs = [bm.verts.new((r, 0, z)) for r, z in prof]
        for p, q in zip(vs, vs[1:]): bm.edges.new((p, q))
        bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=20, axis=(0, 0, 1), cent=(0, 0, 0))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        o = obj_from_bm(bm, nm, m); o.parent = base; return o
    zs = [0.03, 0.34, 0.44, 0.52, 0.6, h]
    parts = [base]
    for i, (a, b) in enumerate(zip(zs, zs[1:])):
        parts.append(ring(a, b, wht if i in (1, 3) else org, f'{name}_{i}'))
    return base, parts


def make_hose(name='HOSE', pts=None, radius=0.012):
    """green garden hose along a path (list of world points) + brass spray nozzle at the end."""
    gm = mat('hose_green', (0.08, 0.45, 0.12), rough=0.4, spec=0.4)
    br = mat('brass', (0.75, 0.55, 0.2), rough=0.3, spec=0.7)
    pts = [Vector(p) for p in pts]
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 2
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    sp.use_endpoint_u = True; sp.order_u = 3; cu.resolution_u = 6
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(gm)
    # nozzle: pistol-grip spray nozzle body
    bm = bmesh.new(); prof = [(0.0, 0.0), (0.016, 0.0), (0.016, 0.06), (0.012, 0.1), (0.01, 0.13), (0.0, 0.13)]
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for p, q in zip(vs, vs[1:]): bm.edges.new((p, q))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=12, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    nz = obj_from_bm(bm, name + '_nozzle', br)
    d = (pts[-1] - pts[-2]).normalized(); nz.location = pts[-1]; nz.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return o, nz


def make_water_stream(name, start, direction, speed=5.0, n=26, seed=1):
    """arc of water drops (a ballistic path) from start along direction."""
    wm = mat('water', (0.6, 0.75, 0.9), rough=0.05, spec=0.9, alpha=0.6)
    rnd = random.Random(seed); bm = bmesh.new(); d = Vector(direction).normalized() * speed; g = Vector((0, 0, -9.81))
    for i in range(n):
        t = i * 0.018; p = Vector(start) + d * t + 0.5 * g * t * t
        r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.012 + 0.006 * rnd.random())
        bmesh.ops.translate(bm, vec=p + Vector((rnd.gauss(0, 0.01), rnd.gauss(0, 0.01), rnd.gauss(0, 0.01))) * (1 + i * 0.08), verts=r['verts'])
    return obj_from_bm(bm, name, wm)


# ---------------- brain cutaway (built in code, PS1 X-ray look) ----------------
def make_brain(name='BRAIN', size=0.16, seed=2):
    """pink brain ~16 cm long: two hemispheres with a fissure, folded surface (gyri), cerebellum + stem."""
    pink = mat('brain_pink', (0.86, 0.4, 0.47), rough=0.45, spec=0.4)
    rnd = random.Random(seed)
    parts = []
    for side in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
        for v in bm.verts:
            x, y, z = v.co
            v.co = Vector((x * 0.34, y * 0.55, z * 0.42 * (1 if z > 0 else 0.7)))
            n = math.sin(14 * x + 5 * z) * math.sin(16 * y + 3 * x) + 0.7 * math.sin(22 * z + 17 * y)
            v.co += v.co.normalized() * 0.03 * n
        bmesh.ops.scale(bm, vec=(size,) * 3, verts=bm.verts)
        o = obj_from_bm(bm, f'{name}_{"L" if side < 0 else "R"}', pink); o.location = (side * size * 0.19, 0, 0)
        for p in o.data.polygons: p.use_smooth = False
        parts.append(o)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=size * 0.18)
    for v in bm.verts: v.co.y *= 0.8; v.co.z *= 0.6; v.co += v.co.normalized() * size * 0.01 * math.sin(30 * v.co.z / size)
    cb = obj_from_bm(bm, name + '_cerebellum', pink); cb.location = (0, -size * 0.36, -size * 0.2); parts.append(cb)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=size * 0.05, radius2=size * 0.08, depth=size * 0.35)
    st = obj_from_bm(bm, name + '_stem', pink); st.location = (0, -size * 0.18, -size * 0.32); st.rotation_euler.x = math.radians(15); parts.append(st)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for p in parts: p.parent = root
    return root, parts


def xray_head(meshes, color=(0.55, 0.8, 1.0), alpha=0.18):
    """turn the character's head see-through (simple PS1 X-ray): skin/hair -> pale blue transparent glass."""
    m = mat('xray_skin', color, rough=0.2, spec=0.3)
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Alpha'].default_value = alpha
    b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = 0.4
    m.blend_method = 'BLEND'; m.surface_render_method = 'BLENDED'; m.use_backface_culling = False
    for o in meshes:
        for s in o.material_slots: s.material = m
    return m


def make_skull(name='SKULL', w=0.15):
    """simple low-poly skull shell (cranium + jaw), white-ish, semi transparent so the brain shows."""
    bone = mat('skull_bone', (0.85, 0.9, 1.0), rough=0.5, spec=0.2)
    b = bone.node_tree.nodes['Principled BSDF']; b.inputs['Alpha'].default_value = 0.12
    bone.blend_method = 'BLEND'; bone.surface_render_method = 'BLENDED'; bone.use_backface_culling = False
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    dead = []
    for v in bm.verts:
        x, y, z = v.co
        if z < -0.55 and y > -0.2: dead.append(v)
        v.co = Vector((x * w * 0.5, y * w * 0.66, z * w * 0.6))
    bmesh.ops.delete(bm, geom=dead, context='VERTS')
    sk = obj_from_bm(bm, name, bone)
    for p in sk.data.polygons: p.use_smooth = False
    return sk


def make_hydrant(name='HYDRANT'):
    """red cast-iron fire hydrant (~75 cm): flange base, barrel, bonnet with nut, two side nozzles with caps."""
    red = mat('hydrant_red', (0.75, 0.06, 0.04), rough=0.5, spec=0.35)
    dark = mat('hydrant_dark', (0.35, 0.05, 0.04), rough=0.6, spec=0.3)
    bm = bmesh.new()
    prof = [(0.0, 0.0), (0.16, 0.0), (0.16, 0.04), (0.12, 0.06), (0.11, 0.08), (0.11, 0.52), (0.13, 0.54), (0.13, 0.58),
            (0.115, 0.6), (0.09, 0.68), (0.045, 0.72), (0.045, 0.76), (0.0, 0.76)]
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for p, q in zip(vs, vs[1:]): bm.edges.new((p, q))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=16, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    body = obj_from_bm(bm, name, red)
    parts = [body]
    for i, a in enumerate((0.0, math.pi)):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.045, radius2=0.045, depth=0.12)
        o = obj_from_bm(bm, f'{name}_nozzle{i}', red); o.parent = body
        o.location = (math.cos(a) * 0.14, math.sin(a) * 0.14, 0.4); o.rotation_euler = (0, math.radians(90), a)
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.05, radius2=0.05, depth=0.03)
        c = obj_from_bm(bm, f'{name}_cap{i}', dark); c.parent = body
        c.location = (math.cos(a) * 0.205, math.sin(a) * 0.205, 0.4); c.rotation_euler = (0, math.radians(90), a)
        parts += [o, c]
    for p in body.data.polygons: p.use_smooth = True
    return body, parts


def fit_cone_on_head(cone, meshes, h, frame=None):
    """lower the (hollow) cone over the head until its inner wall touches the skull: rests ON the head, never inside.
    Returns the base height above the crown point."""
    import numpy as np
    if frame is not None: bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        M = np.array(o.matrix_world); pts.append(co @ M[:3, :3].T + M[:3, 3]); e.to_mesh_clear()
    P = np.concatenate(pts); top = P[:, 2].max(); P = P[P[:, 2] > top - 0.3]
    cx, cy = cone.location.x, cone.location.y
    r_xy = np.hypot(P[:, 0] - cx, P[:, 1] - cy)
    def inner(z, zb): return 0.14 * (1 - (z - zb) / h) + 0.025 - 0.008 - 0.003
    zb = top
    for k in range(400):
        z2 = zb - 0.002; sel = P[:, 2] > z2
        if (r_xy[sel] > inner(P[sel, 2], z2)).any(): break
        zb = z2
    cone.location.z = zb
    return zb


def stick(name, radius, m):
    """unit-length thin cylinder along +Z from the origin (leash, stream) - set its matrix per frame with set_between()."""
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=radius, radius2=radius, depth=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, 0.5), verts=bm.verts)
    return obj_from_bm(bm, name, m)


def set_between(o, a, b, f=None):
    a = Vector(a); b = Vector(b); d = b - a
    o.matrix_world = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, max(d.length, 1e-4), 1))
    if f is not None:
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); o.keyframe_insert('scale', frame=f)
