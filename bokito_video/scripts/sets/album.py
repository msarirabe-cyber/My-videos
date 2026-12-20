"""Bokito video - set: the photo album on a wooden table (opens by itself, pages flip).

build(origin=(x, y, z)) -> dict   builds into a new collection 'album', table top surface at origin z.
  The album lies with its spine along Y (camera at -Y looking down sees it open left to right):
  closed: back board on the table, cover on top, on the +X side of the spine.
  open_cover(f0, f1)       the cover swings over the spine to the -X side and lies flat on the table (opens by itself:
                           a small 2 deg lift first, then the turn, landing soft)
  flip_page(i, f0, f1)     leaf i (1 or 2) turns over onto the left stack
  Spreads: 1 = cover inside (photo 1) | leaf 1 front (photo 2)
           2 = leaf 1 back  (photo 3) | leaf 2 front (photo 4)
           3 = leaf 2 back  (photo 5) | leaf 3 front (photo 6)
Returned keys: album_center (centre of the open album, on its pages), album_center_closed, cover (the cover's turning
empty), cover_mesh, leaves (turning empties of leaf 1-3), page_photo_planes (6 planes, in photo order; each has one
material whose 'photo' Image Texture node can be swapped), table, lamp, spine, open_cover, flip_page (the functions).

How it never goes through itself: every board and leaf turns about ONE hinge line (x = -G, z = half the album height),
so the left stack lands as the exact mirror of the right stack (cover outer face lands on the table at z = 0); the
leaves keep 1.1 mm between them (photos 0.2 mm + photo corners 0.25 mm on each side); the round cloth spine is a
cylinder on the hinge line with radius < G, and every board/leaf point is >= G from the hinge, so nothing can cut it.
Bending: Simple Deform (Bend) on every leaf part, all driven by one 'bend' property on the leaf's turning empty
(RESEARCH.md "page flip", 5 Minutes Blender).

Assets: table wood = 'R4371-Mountain-Oak' texture from "Bathroom Interior" by Oguz Kaya (CC BY 4.0,
https://skfb.ly/6tLK9, assets/buildings/bathroom_interior), lightened and warmed. Everything else built in code.
Photos: /mnt/project-files/bokito_video/album_photos/photo_1..6.png (album_photos.py)."""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

REPO = '/home/user/My-videos/'
PHOTOS = os.environ.get('ALBUM_PHOTOS', '/mnt/project-files/bokito_video/album_photos')
OAK = REPO + 'assets/buildings/bathroom_interior/textures/R4371-Mountain-Oak-dunkel-b_diffuse.jpeg'

# sizes (metres)
WB, DB, TB = 0.308, 0.245, 0.0032        # boards (cover / back cover)
WL, DL, TL = 0.300, 0.235, 0.0012        # leaves (thick card)
GAP = 0.0011                             # between leaves: photo (0.2 mm) + corners (0.25 mm) on both faces fit inside
N_FLIP = 3                               # leaves with photos (1, 2 turn; 3 stays)
N_EXTRA = 2                              # blank leaves under leaf 3 (album thickness), never move
PW, PH = 0.198, 0.132                    # photo print (3:2, white border is in the print image)
CORNER = 0.016                           # photo-corner leg

_R = {}                                  # registry filled by build()


def _coll(name):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c


def _link(o, c=None):
    (c or _R['coll']).objects.link(o); return o


def _mat_cloth(name, col, sheen=0.4):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.78
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Tint'].default_value = (*[min(1, c * 2.2) for c in col], 1)
    # book-cloth weave: two fine wave textures crossed -> bump
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    w1 = nt.nodes.new('ShaderNodeTexWave'); w1.wave_type = 'BANDS'; w1.bands_direction = 'X'; w1.inputs['Scale'].default_value = 900
    w2 = nt.nodes.new('ShaderNodeTexWave'); w2.wave_type = 'BANDS'; w2.bands_direction = 'Y'; w2.inputs['Scale'].default_value = 900
    for w in (w1, w2): nt.links.new(mp.outputs[0], w.inputs[0]); w.inputs['Distortion'].default_value = 1.5
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60; nt.links.new(mp.outputs[0], nz.inputs[0])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'
    nt.links.new(w1.outputs['Fac'], mx.inputs[0]); nt.links.new(w2.outputs['Fac'], mx.inputs[1])
    ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'; nt.links.new(mx.outputs[0], ad.inputs[0]); nt.links.new(nz.outputs['Fac'], ad.inputs[1])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12; bp.inputs['Distance'].default_value = 0.0003
    nt.links.new(ad.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    # slight colour variation (wear)
    nz2 = nt.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 8; nt.links.new(mp.outputs[0], nz2.inputs[0])
    mc = nt.nodes.new('ShaderNodeMix'); mc.data_type = 'RGBA'; mc.blend_type = 'MULTIPLY'
    mc.inputs['Factor'].default_value = 0.25
    mc.inputs[6].default_value = (*col, 1); nt.links.new(nz2.outputs['Color'], mc.inputs[7]); nt.links.new(mc.outputs[2], b.inputs['Base Color'])
    return m


def _mat_card(name, col=(0.80, 0.76, 0.66)):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.85
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 400; nz.inputs['Detail'].default_value = 8
    tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], nz.inputs[0])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.05
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def _mat_photo(name, path):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    im = nt.nodes.new('ShaderNodeTexImage'); im.name = 'photo'; im.label = 'photo'
    if os.path.exists(path): im.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(im.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.22          # glossy print
    b.inputs['Coat Weight'].default_value = 0.15
    return m


def _mat_simple(name, col, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m


def _mat_wood():
    m = bpy.data.materials.new('album_table_oak'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.6 / 0.55, 1.0 / 0.55, 0.04 / 0.55)
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(90))     # grain along the table's length
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(OAK, check_existing=True)
    im.projection = 'BOX'; im.projection_blend = 0.2
    nt.links.new(mp.outputs[0], im.inputs[0])
    hsv = nt.nodes.new('ShaderNodeHueSaturation')     # dark grey-brown oak -> warm medium walnut
    hsv.inputs['Hue'].default_value = 0.53; hsv.inputs['Saturation'].default_value = 1.9; hsv.inputs['Value'].default_value = 2.6
    nt.links.new(im.outputs['Color'], hsv.inputs['Color'])
    tint = nt.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs['Factor'].default_value = 0.6
    nt.links.new(hsv.outputs['Color'], tint.inputs[6]); tint.inputs[7].default_value = (0.75, 0.42, 0.20, 1)
    nt.links.new(tint.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.38; b.inputs['Coat Weight'].default_value = 0.35; b.inputs['Coat Roughness'].default_value = 0.12
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(im.outputs['Color'], bw.inputs[0])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.04
    nt.links.new(bw.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def _grid(name, x0, x1, y0, y1, nx, ny, z=0.0, flip_u=False, down=False):
    """plane grid in XY, UV 0..1 (u along +X, or -X with flip_u), normal +Z (or -Z with down)"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    vs = [[bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, z)) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny):
            q = [vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]]
            if down: q = q[::-1]
            f = bm.faces.new(q)
            for l in f.loops:
                u = (l.vert.co.x - x0) / (x1 - x0); v = (l.vert.co.y - y0) / (y1 - y0)
                l[uv].uv = (1 - u if flip_u else u, v)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return _link(bpy.data.objects.new(name, me))


def _corner_mesh(name, cx, cy, sx, sy, z, leg=CORNER, t=0.00025, over=0.0012, down=False):
    """photo corner: a thin right-triangle pocket over a print corner at (cx, cy); sx, sy = +-1 point outward"""
    p0 = Vector((cx + sx * over, cy + sy * over)); a = Vector((cx - sx * (leg - over), cy + sy * over)); b = Vector((cx + sx * over, cy - sy * (leg - over)))
    s = -1 if down else 1
    bm = bmesh.new()
    bot = [bm.verts.new((p.x, p.y, z)) for p in (p0, a, b)]
    top = [bm.verts.new((p.x, p.y, z + s * t)) for p in (p0, a, b)]
    bm.faces.new(bot); bm.faces.new(top[::-1])
    for i in range(3):
        j = (i + 1) % 3; bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-9], cuts=4, use_grid_fill=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return _link(bpy.data.objects.new(name, me))


def _bend(o, origin_empty, drive_obj, limit=None):
    md = o.modifiers.new('bend', 'SIMPLE_DEFORM'); md.deform_method = 'BEND'; md.deform_axis = 'Z'; md.origin = origin_empty
    md.angle = 0.0
    if limit: md.limits = limit
    fc = md.driver_add('angle'); d = fc.driver; d.type = 'SUM'
    v = d.variables.new(); v.name = 'b'; v.type = 'SINGLE_PROP'
    v.targets[0].id_type = 'OBJECT'; v.targets[0].id = drive_obj; v.targets[0].data_path = '["bend"]'
    # put the bend first in the stack (before solidify) so thickness stays even
    i = o.modifiers.find('bend')
    if i > 0: o.modifiers.move(i, 0)
    return md


def _pad(o, x0, x1):
    """Simple Deform's bend is spread over each mesh's OWN extent along the bend axis, so a small part (a photo
    corner) would curl its full angle in 16 mm. Two loose vertices (no faces, never rendered) at the page's two ends
    give every part of a leaf the same extent, so they all bend exactly like the page they sit on."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    z = sum(v.co.z for v in bm.verts) / max(1, len(bm.verts))
    bm.verts.new((x0, 0.0, z)); bm.verts.new((x1, 0.0, z))
    bm.to_mesh(o.data); bm.free()


def _turner(name, hinge):
    e = _link(bpy.data.objects.new(name, None)); e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.03
    e.location = hinge; e['bend'] = 0.0
    e.rotation_mode = 'XYZ'
    be = _link(bpy.data.objects.new(name + '_bendorigin', None)); be.parent = e
    be.rotation_euler = (math.radians(90), 0, 0); be.empty_display_size = 0.02
    return e, be


def _parent_keep(o, p):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy(); o.parent = p; o.matrix_parent_inverse = p.matrix_world.inverted(); o.matrix_world = mw


def build(origin=(0.0, 0.0, 0.0)):
    T = Vector(origin)                     # table top
    O = T + Vector((0, 0, 0.0002))         # the album rests on the table (0.2 mm so the scan never reads it as 'inside')
    _R.clear(); _R['coll'] = _coll('album')
    m_cover = _mat_cloth('album_cover_cloth', (0.035, 0.10, 0.065))         # deep green book cloth
    m_spine = _mat_cloth('album_spine_cloth', (0.11, 0.045, 0.025), 0.3)     # dark brown spine cloth
    m_card = _mat_card('album_page_card')
    m_board_edge = _mat_card('album_board_edge', (0.30, 0.27, 0.22))
    m_corner = _mat_simple('album_photo_corner', (0.035, 0.025, 0.02), 0.35)
    # --- the stack, bottom to top (z of each part's TOP surface; solidify grows down)
    z = 0.0
    z_back_top = TB; z = TB + 0.0003
    leaf_tops = []
    for k in range(N_FLIP + N_EXTRA):     # filled bottom-up: extras first, then leaf 3, 2, 1
        leaf_tops.append(z + TL); z += TL + GAP
    z_cover_bot = leaf_tops[-1] + GAP; z_cover_top = z_cover_bot + TB
    H = z_cover_top
    C = H / 2.0                            # hinge height: the cover's outer face lands exactly on the table
    G = C + 0.0008                         # hinge x = -G; spine cylinder radius C - 0.0004 < G
    hinge = O + Vector((-G, 0, C))
    _R.update(O=O, H=H, C=C, G=G)
    # --- table top (oak, bevelled), its top at O.z
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    tbl = bpy.context.active_object; tbl.name = 'album_table'
    for c in tbl.users_collection: c.objects.unlink(tbl)
    _R['coll'].objects.link(tbl)
    tbl.scale = (1.6, 1.0, 0.04); tbl.location = T + Vector((-0.05, 0.12, -0.02))
    bv = tbl.modifiers.new('bev', 'BEVEL'); bv.width = 0.006; bv.segments = 4
    tbl.data.materials.append(_mat_wood())
    # --- back board (static)
    back = _grid('album_back_board', 0.0, WB, -DB / 2, DB / 2, 2, 2, z_back_top)
    sd = back.modifiers.new('thick', 'SOLIDIFY'); sd.thickness = TB; sd.offset = -1; sd.material_offset = 1; sd.material_offset_rim = 2
    for m in (m_cover, m_card, m_board_edge): back.data.materials.append(m)
    back.location = O
    # --- spine: a half-round cloth spine on the hinge line (radius < G). Closed it faces -X (the book's back);
    #     it turns half as far as the cover, so with the cover open it lies under the gutter (like a real spine)
    R = C - 0.0004
    bm = bmesh.new(); ring = []
    for j in (0, 1):
        y = -DB / 2 + j * DB; row = []
        for i in range(25):
            a = math.radians(90 + 180 * i / 24); row.append(bm.verts.new((R * math.cos(a), y, R * math.sin(a))))
        ring.append(row)
    for i in range(24): bm.faces.new([ring[0][i], ring[0][i + 1], ring[1][i + 1], ring[1][i]])
    bm.faces.new(ring[0][::-1]); bm.faces.new(ring[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('album_spine'); bm.to_mesh(me); bm.free()
    sp = _link(bpy.data.objects.new('album_spine', me)); sp.data.materials.append(m_spine)
    for p in sp.data.polygons: p.use_smooth = len(p.vertices) == 4
    sp_t = _link(bpy.data.objects.new('album_spine_turn', None)); sp_t.location = hinge; sp_t['zero'] = 0.0
    sp.parent = sp_t
    # --- cover (turns): board + endpaper side + photo 1 underneath
    cov_t, cov_b = _turner('album_cover_turn', hinge)
    cover = _grid('album_cover', 0.0, WB, -DB / 2, DB / 2, 40, 2, z_cover_top)
    sd = cover.modifiers.new('thick', 'SOLIDIFY'); sd.thickness = TB; sd.offset = -1; sd.material_offset = 1; sd.material_offset_rim = 2
    for m in (m_cover, m_card, m_board_edge): cover.data.materials.append(m)
    cover.location = O
    # cloth spine strip over the cover / back board near the spine (quarter binding look)
    strips = []
    for nm, zt, down in (('album_cover_strip', z_cover_top + 0.00012, False), ('album_back_strip', -0.00012, True)):
        st = _grid(nm, -0.0002, 0.034, -DB / 2 - 0.0002, DB / 2 + 0.0002, 8, 1, zt, down=down)
        st.data.materials.append(m_spine); st.location = O; strips.append(st)
    planes = {}
    corners = []

    def photo(n, cx, zf, down, parent_parts):
        x0, x1 = cx - PW / 2, cx + PW / 2
        pz = zf - 0.0002 if down else zf + 0.0002
        pl = _grid(f'album_photo_{n}', x0, x1, -PH / 2, PH / 2, 24, 2, pz, flip_u=down, down=down)
        pl.data.materials.append(_mat_photo(f'album_photo_{n}_mat', f'{PHOTOS}/print_{n}.png'))
        pl.location = O; planes[n] = pl; parent_parts.append(pl)
        for sx in (-1, 1):
            for sy in (-1, 1):
                cn = _corner_mesh(f'album_corner_{n}', cx + sx * PW / 2, sy * PH / 2, sx, sy, pz, down=down)
                cn.data.materials.append(m_corner); cn.location = O; parent_parts.append(cn); corners.append(cn)

    # spine turns with half the cover's angle (driver: average of the cover's Y rotation and 0)
    fc = sp_t.driver_add('rotation_euler', 1); d = fc.driver; d.type = 'AVERAGE'
    for nm, ob, path in (('c', cov_t, 'rotation_euler[1]'), ('z', sp_t, '["zero"]')):
        v = d.variables.new(); v.name = nm; v.type = 'SINGLE_PROP'
        v.targets[0].id_type = 'OBJECT'; v.targets[0].id = ob; v.targets[0].data_path = path
    cover_parts = [cover, strips[0]]
    photo(1, WB * 0.52, z_cover_bot, True, cover_parts)
    for o in cover_parts: _parent_keep(o, cov_t)
    for o in cover_parts: _pad(o, -0.0002, WB); _bend(o, cov_b, cov_t)
    # --- leaves
    leaves = []
    order = list(range(N_FLIP + N_EXTRA))       # index 0 = bottom-most
    for k in order:
        zt = leaf_tops[k]
        num = N_FLIP + N_EXTRA - k              # 1 = top leaf
        lf = _grid(f'album_leaf_{num}', 0.0, WL, -DL / 2, DL / 2, 40 if num <= N_FLIP else 2, 2, zt)
        sd = lf.modifiers.new('thick', 'SOLIDIFY'); sd.thickness = TL; sd.offset = -1
        lf.data.materials.append(m_card); lf.location = O
        if num > N_FLIP: continue
        t, b = _turner(f'album_leaf_{num}_turn', hinge)
        parts = [lf]
        photo(2 * num, WL * 0.52, zt, False, parts)                    # front: photo 2, 4, 6
        if num < N_FLIP: photo(2 * num + 1, WL * 0.52, zt - TL, True, parts)   # back: photo 3, 5
        for o in parts: _parent_keep(o, t)
        for o in parts: _pad(o, 0.0, WL); _bend(o, b, t)
        leaves.append((num, t))
    leaves = [t for num, t in sorted(leaves)]
    # --- soft lamp: warm area light above-left + bounce
    ld = bpy.data.lights.new('album_lamp', 'AREA'); ld.energy = 22; ld.size = 0.6; ld.color = (1.0, 0.82, 0.62)
    lamp = _link(bpy.data.objects.new('album_lamp', ld)); lamp.location = O + Vector((-0.55, -0.35, 0.85))
    lamp.rotation_euler = (O + Vector((0.0, 0.0, 0.0)) - lamp.location).to_track_quat('-Z', 'Y').to_euler()
    fd = bpy.data.lights.new('album_fill', 'AREA'); fd.energy = 6; fd.size = 1.2; fd.color = (0.85, 0.9, 1.0)
    fill = _link(bpy.data.objects.new('album_fill', fd)); fill.location = O + Vector((0.6, -0.5, 0.6))
    fill.rotation_euler = (O - fill.location).to_track_quat('-Z', 'Y').to_euler()
    _R.update(cover=cov_t, leaves=leaves, planes=planes)
    return dict(album_center=O + Vector((-G, 0, TB + 0.006)), album_center_closed=O + Vector((WB / 2, 0, H)),
                cover=cov_t, cover_mesh=cover, leaves=leaves, page_photo_planes=[planes[n] for n in range(1, 7)],
                table=tbl, lamp=lamp, spine=sp, hinge=hinge, open_cover=open_cover, flip_page=flip_page)


def _turn(t_obj, f0, f1, max_bend, lift=False):
    """rotate a turner from flat-right (0) to flat-left (-180 deg about Y) between f0 and f1, with a bend that rises fast
    and relaxes before landing. Eased in/out; lands soft."""
    L = f1 - f0
    keys = [(0.0, 0.0, 0.0)]
    if lift: keys += [(0.10, -2.0, 0.0), (0.16, -1.2, 0.0)]          # a small lift as if a breeze catches it
    s = 0.16 if lift else 0.0
    def at(u): return s + (1 - s) * u
    keys += [(at(0.12), -10, -0.35 * max_bend), (at(0.28), -45, -max_bend), (at(0.55), -110, -0.65 * max_bend),
             (at(0.80), -162, -0.2 * max_bend), (at(0.93), -178.5, 0.0), (1.0, -180.0, 0.0)]
    for u, rot, bend in keys:
        f = f0 + u * L
        t_obj.rotation_euler[1] = math.radians(rot); t_obj.keyframe_insert('rotation_euler', index=1, frame=f)
        t_obj['bend'] = math.radians(bend); t_obj.keyframe_insert('["bend"]', frame=f)
    for fc in t_obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'


def open_cover(frame0, frame1):
    _turn(_R['cover'], frame0, frame1, 6.0, lift=True)


def flip_page(i, frame0, frame1):
    _turn(_R['leaves'][i - 1], frame0, frame1, 34.0)


def make_prints(src=PHOTOS):
    """photo_n.png -> print_n.png: a glossy print with a thin white border (what sits in the album)"""
    from PIL import Image, ImageOps
    for n in range(1, 7):
        p = f'{src}/photo_{n}.png'
        if not os.path.exists(p): continue
        im = Image.open(p).convert('RGB'); im = im.resize((1200, 800), Image.LANCZOS)
        b = int(1200 * 0.045)
        out = ImageOps.expand(im, border=b, fill=(244, 241, 234))
        out = out.resize((1200, 800), Image.LANCZOS)
        out.save(f'{src}/print_{n}.png')


def look(scene):
    w = bpy.data.worlds.new('album_world'); w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.34, 0.27, 0.21, 1); bg.inputs[1].default_value = 0.25
    scene.world = w
    scene.render.engine = 'CYCLES'; cy = scene.cycles; cy.device = 'CPU'; cy.samples = 32; cy.use_denoising = True
    scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.use_motion_blur = False
