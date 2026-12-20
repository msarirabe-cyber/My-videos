"""Bokito video - SET hospital (2007: Yvonne in a hospital bed, reporters around her).

build(origin=(0, 0, 0)) builds into a new collection 'hospital', offset by origin, and returns a dict of world-space
anchors (mathutils.Vector) and objects:
  bed_pillow         top centre of the pillow, where the back of her head rests
  bed_hip            mattress top under her hips (lying on her back, head toward +Y)
  bed_axis           (head_end, foot_end) points on the mattress top centre line
  bedside_table_top  top centre of the bedside cabinet (the framed photo stands here)
  photo_frame        the frame object (root of the frame parts); photo_plane: the empty picture plane in it
                     (material 'hs_photo' has an Image Texture node named 'photo' - set its .image)
  reporter_spots     3 floor points (z = floor) where reporters can stand: foot of the bed, foot-corner, bed side
  door               floor point in the middle of the doorway (the door leaf is the object 'door_leaf' if separate)
  window_center      centre of the window glass; monitor: the patient monitor root; bed: the bed objects
Room: bed head against the +Y wall, the window on the -X wall, the door on the +X wall; the open side of the room
(where the camera works) is -Y. Floor at z = 0. Units metres, Z up. look(scene) sets the world (sky outside the
window), the sun through the window and colour management.

Models: "Kidman Room" (https://skfb.ly/oRNPN) by Veterock, CC BY 4.0 - the hospital room itself (walls, ceiling,
  window, door, headwall, the hospital bed, bedside cabinets, sofa, TV, sink, cupboards). Owner OKed this room for the
  hospital in the 30 IQ video. Modified: the second bed removed (private room), window blinds removed so daylight
  comes in, sign text blanked, clear window glass.
  "Pine Forest" (https://skfb.ly/6Rpur) by fangzhangmnm, CC BY 4.0 - trees seen through the window.
Built in code: patient monitor on a rolling stand (screen shows one green line only), photo frame (empty picture
  plane), lawn outside the window, ceiling-panel area lights.
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix

ROOT = '/home/user/My-videos'
AS = f'{ROOT}/assets'
S = 0.0175                 # file units -> m (bed 117 units long -> 2.05 m, door 113.6 -> 1.99 m, mattress top 0.61 m)
SUN_ELEV, SUN_AZ = 32.0, 200.0   # morning sun low through the window on the -X wall (azimuth CCW from +X)

# file-space boxes (before the 180 deg turn): things to delete
DEL_BOXES = [
    ((-116.0, -119.5, -2.0), (-44.0, 5.0, 62.0)),       # the second bed (x < 0 in the file) with its mattress, pillow, sheet
]


# ---------------------------------------------------------------- helpers (same as road_truck.py)
def _link(o, coll):
    coll.objects.link(o); return o

def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes['Principled BSDF']

def _empty(name, coll, loc=(0, 0, 0), parent=None, size=0.3):
    e = bpy.data.objects.new(name, None); e.empty_display_size = size; coll.objects.link(e)
    if parent: e.parent = parent
    e.location = loc
    return e

def _find_lc(coll):
    def find(lc):
        if lc.collection == coll: return lc
        for ch in lc.children:
            r = find(ch)
            if r: return r
    return find(bpy.context.view_layer.layer_collection)

def _sub_coll(parent, name, hidden=False):
    c = bpy.data.collections.new(name); parent.children.link(c)
    if hidden:
        lc = _find_lc(c)
        if lc: lc.exclude = True
    return c

def _import(op, path, coll):
    vl = bpy.context.view_layer
    old = vl.active_layer_collection; vl.active_layer_collection = _find_lc(coll)
    before = set(bpy.data.objects)
    op(filepath=path)
    vl.active_layer_collection = old
    new = [o for o in bpy.data.objects if o not in before]
    vl.update(); return new

def _bake(objs, M):
    meshes = [o for o in objs if o.type == 'MESH']
    mws = {o: o.matrix_world.copy() for o in meshes}
    for o in meshes:
        if o.data.users > 1: o.data = o.data.copy()
        o.parent = None
        o.data.transform(M @ mws[o]); o.matrix_world = Matrix.Identity(4)
    for o in objs:
        if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
    return meshes

def _loose_parts(me):
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); seen = set(); parts = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen.add(v.index); comp = []
        while st:
            x = st.pop(); comp.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        parts.append(comp)
    bm.free(); return parts

def _delete_verts(me, idx):
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in idx], context='VERTS'); bm.to_mesh(me); bm.free()

def _box(bm, x0, x1, y0, y1, z0, z1):
    vs = [bm.verts.new((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[i] for i in f])

def _cyl(bm, p0, p1, r, n=16, cap=True):
    p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).normalized()
    a = d.orthogonal().normalized(); b = d.cross(a)
    r0 = [bm.verts.new(p0 + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r) for k in range(n)]
    r1 = [bm.verts.new(p1 + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r) for k in range(n)]
    for k in range(n): bm.faces.new((r0[k], r0[(k + 1) % n], r1[(k + 1) % n], r1[k]))
    if cap: bm.faces.new(list(reversed(r0))); bm.faces.new(r1)

def _obj(name, bm, mat, coll, parent=None, bevel=0.0, smooth=False):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = _link(bpy.data.objects.new(name, me), coll)
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
        if m: me.materials.append(m)
    if bevel:
        b = o.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
    if parent: o.parent = parent
    return o

def _thin_glass(name, tint=(0.95, 0.97, 0.97)):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tint, 1)
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.02
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.1
    mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lw.outputs['Fresnel'], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m


# ---------------------------------------------------------------- the room
def _room(coll):
    objs = _import(bpy.ops.wm.usd_import, f'{AS}/buildings/kidman_room/Kidman_Room.usdz', coll)
    # 1) delete the second bed in file space
    meshes = _bake(objs, Matrix.Identity(4))
    deleted = 0
    for o in meshes:
        me = o.data; kill = []
        for part in _loose_parts(me):
            ok = True
            for i in part:
                c = me.vertices[i].co
                if not any(a[0] <= c.x <= b[0] and a[1] <= c.y <= b[1] and a[2] <= c.z <= b[2] for a, b in DEL_BOXES): ok = False; break
            if ok: kill += part
        if kill: _delete_verts(me, kill); deleted += len(kill)
    # 2) window blinds (vertical slats just inside the window, file x 226..230) and the corridor-side sign
    blinds = [o for o in meshes if o.data.materials and o.data.materials[0] and o.data.materials[0].name == 'material_63']
    for o in blinds: bpy.data.objects.remove(o, do_unlink=True)
    meshes = [o for o in meshes if o not in blinds]
    for o in meshes:
        for m in o.data.materials:
            if m and m.name in ('material_59', 'material_69', 'material_27') and m.node_tree:   # signs / lit sign panels: plain, no text
                b = m.node_tree.nodes.get('Principled BSDF')
                for l in list(m.node_tree.links):
                    if l.to_node == b and l.to_socket.name in ('Base Color', 'Emission Color', 'Normal'): m.node_tree.links.remove(l)
                if b:
                    b.inputs['Base Color'].default_value = (0.75, 0.75, 0.73, 1); b.inputs['Emission Strength'].default_value = 0.0
    # 3) clear glass, empty meshes away
    for o in meshes:
        for i, m in enumerate(o.data.materials):
            if m and m.name.startswith('GLASS_MATERIAL'):
                o.data.materials[i] = _thin_glass('hs_glass_' + m.name)
    meshes = [o for o in meshes if len(o.data.vertices)]
    # 4) scale to metres and turn 180 deg (bed head to +Y), floor top to z = 0
    M = Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Scale(S, 4)
    for o in meshes: o.data.transform(M)
    floor_z = 0.95 * S
    for o in meshes: o.data.transform(Matrix.Translation((0, 0, -floor_z)))
    print('hospital: room deleted verts', deleted, 'blinds removed', len(blinds))
    return meshes


def P(x, y, z):
    """file point -> set point (before origin)"""
    return Vector((-x * S, -y * S, z * S - 0.95 * S))


def _monitor(coll, at, face_dir):
    """patient monitor (0.34 x 0.28 x 0.11) on a rolling stand: 5-leg base with castors, 1.15 m pole, tilt bracket.
    Screen: dark glass with one green heartbeat line (no numbers, no text)."""
    root = _empty('monitor', coll, at, size=0.3)
    root.rotation_euler = (0, 0, math.atan2(face_dir.y, face_dir.x) + math.pi / 2)   # local -Y = screen normal
    m_plastic, nt, b = new_mat('hs_monitor_plastic'); b.inputs['Base Color'].default_value = (0.78, 0.79, 0.80, 1); b.inputs['Roughness'].default_value = 0.35
    m_dark, nt, b = new_mat('hs_monitor_dark'); b.inputs['Base Color'].default_value = (0.05, 0.055, 0.06, 1); b.inputs['Roughness'].default_value = 0.4
    m_chrome, nt, b = new_mat('hs_chrome'); b.inputs['Base Color'].default_value = (0.75, 0.75, 0.76, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.18
    m_screen, nt, b = new_mat('hs_screen'); b.inputs['Base Color'].default_value = (0.004, 0.006, 0.008, 1); b.inputs['Roughness'].default_value = 0.08
    b.inputs['Coat Weight'].default_value = 1.0
    m_line, nt, b = new_mat('hs_screen_line'); b.inputs['Base Color'].default_value = (0.05, 0.9, 0.25, 1)
    b.inputs['Emission Color'].default_value = (0.1, 1.0, 0.3, 1); b.inputs['Emission Strength'].default_value = 4.0
    # base: 5 legs with castors (castors touch the floor)
    bm = bmesh.new(); bc = bmesh.new()
    for k in range(5):
        a = 2 * math.pi * k / 5; d = Vector((math.cos(a), math.sin(a), 0))
        _cyl(bm, Vector((0, 0, 0.085)), d * 0.30 + Vector((0, 0, 0.075)), 0.016, 10)
        c = d * 0.30
        _cyl(bc, c + Vector((-0.02 * d.y, 0.02 * d.x, 0.025)), c + Vector((0.02 * d.y, -0.02 * d.x, 0.025)), 0.025, 14)   # wheel (r 2.5 cm, on z = 0)
        _box(bc, c.x - 0.012, c.x + 0.012, c.y - 0.012, c.y + 0.012, 0.045, 0.075)                                         # fork
    _cyl(bm, (0, 0, 0.06), (0, 0, 0.11), 0.045, 20)                    # hub
    _cyl(bm, (0, 0, 0.11), (0, 0, 1.16), 0.019, 16)                    # pole
    _cyl(bm, (0, 0, 0.78), (0, 0, 0.82), 0.026, 16)                    # height clamp
    _obj('monitor_stand', bm, m_chrome, coll, parent=root, smooth=True)
    _obj('monitor_castors', bc, m_dark, coll, parent=root, smooth=True)
    # head: housing + bezel + handle, screen, line
    zc = 1.36; W, H, D = 0.34, 0.28, 0.11
    bm = bmesh.new()
    _box(bm, -W / 2, W / 2, -D / 2 + 0.01, D / 2, zc - H / 2, zc + H / 2)                 # housing (back at +Y)
    _box(bm, -0.06, 0.06, D / 2, D / 2 + 0.05, zc - 0.10, zc - 0.04)                       # VESA bracket
    _cyl(bm, (0, D / 2 + 0.05, zc - 0.07), (0, D / 2 + 0.05, 1.16), 0.016, 12)             # bracket down to the pole top
    _cyl(bm, (-0.12, -0.02, zc + H / 2 + 0.03), (0.12, -0.02, zc + H / 2 + 0.03), 0.011, 10)   # carry handle
    for hx in (-0.12, 0.12): _box(bm, hx - 0.012, hx + 0.012, -0.03, -0.01, zc + H / 2, zc + H / 2 + 0.035)
    _obj('monitor_housing', bm, m_plastic, coll, parent=root, bevel=0.012)
    bm = bmesh.new(); ys = -D / 2 + 0.008
    _box(bm, -W / 2 + 0.025, W / 2 - 0.025, ys - 0.004, ys, zc - H / 2 + 0.04, zc + H / 2 - 0.025)   # screen glass
    _obj('monitor_screen', bm, m_screen, coll, parent=root)
    # heartbeat line: flat baseline with one PQRST spike, as a thin emissive ribbon just in front of the glass
    pts = []; x0, x1 = -W / 2 + 0.04, W / 2 - 0.04; zb = zc + 0.01
    shape = [(0.0, 0), (0.30, 0), (0.33, 0.012), (0.36, 0), (0.40, 0), (0.42, -0.012), (0.45, 0.07), (0.48, -0.025), (0.51, 0),
             (0.60, 0), (0.66, 0.02), (0.72, 0), (1.0, 0)]
    for t, h in shape: pts.append(Vector((x0 + (x1 - x0) * t, ys - 0.0045, zb + h)))
    bm = bmesh.new(); prev = None; w = 0.0022
    for p in pts:
        a = bm.verts.new(p + Vector((0, 0, -w))); b_ = bm.verts.new(p + Vector((0, 0, w)))
        if prev: bm.faces.new((prev[0], a, b_, prev[1]))
        prev = (a, b_)
    _obj('monitor_line', bm, m_line, coll, parent=root)
    return root


def _photo_frame(coll, at, face_dir):
    """framed photo 13 x 18 cm (portrait), dark wood frame with a fold-out back stand; empty picture plane 'photo_plane'"""
    root = _empty('photo_frame', coll, at, size=0.1)
    root.rotation_euler = (0, 0, math.atan2(face_dir.y, face_dir.x) + math.pi / 2)    # picture faces local -Y
    tilt = math.radians(12.0)
    m_wood, nt, b = new_mat('hs_frame_wood'); b.inputs['Base Color'].default_value = (0.09, 0.055, 0.03, 1); b.inputs['Roughness'].default_value = 0.35
    m_back, nt, b = new_mat('hs_frame_back'); b.inputs['Base Color'].default_value = (0.12, 0.10, 0.08, 1); b.inputs['Roughness'].default_value = 0.8
    m_photo, nt, b = new_mat('hs_photo'); b.inputs['Roughness'].default_value = 0.25
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.name = 'photo'; ti.label = 'photo'
    b.inputs['Base Color'].default_value = (0.55, 0.55, 0.55, 1)      # neutral grey until the main scene sets the image
    W, H, F, T = 0.13, 0.18, 0.022, 0.016                               # picture size, frame width, frame depth
    R = Matrix.Rotation(tilt, 4, 'X')                                     # lean back 12 deg (top toward +Y)
    # frame: four bars around the picture, built upright (bottom edge on z = 0) then leaned back about the bottom front edge
    bm = bmesh.new()
    _box(bm, -W / 2 - F, W / 2 + F, 0, T, 0, F); _box(bm, -W / 2 - F, W / 2 + F, 0, T, H + F, H + 2 * F)
    _box(bm, -W / 2 - F, -W / 2, 0, T, F, H + F); _box(bm, W / 2, W / 2 + F, 0, T, F, H + F)
    fr = _obj('photo_frame_wood', bm, m_wood, coll, parent=root, bevel=0.003)
    fr.data.transform(R)
    bm = bmesh.new(); _box(bm, -W / 2, W / 2, T - 0.004, T, F, H + F)       # backing board
    bk = _obj('photo_frame_back', bm, m_back, coll, parent=root); bk.data.transform(R)
    # picture plane (with UVs) 2 mm behind the front of the frame
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new((x, 0.006, z)) for (x, z) in ((-W / 2, F), (W / 2, F), (W / 2, H + F), (-W / 2, H + F))]
    f = bm.faces.new(vs)
    for lp, u in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uv].uv = u
    ph = _obj('photo_plane', bm, m_photo, coll, parent=root); ph.data.transform(R)
    # fold-out stand: from the back, near the top, down to the table behind the frame
    top = R @ Vector((0, T, H * 0.75))
    foot_y = top.y + math.tan(math.radians(28)) * top.z
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((-0.02, top.y, top.z), (0.02, top.y, top.z), (0.025, foot_y, 0.003), (-0.025, foot_y, 0.003))]
    bm.faces.new(v)
    st = _obj('photo_frame_stand', bm, m_back, coll, parent=root)
    sol = st.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.003; sol.offset = 0.0
    return root, ph


def _outside(coll):
    """what the window looks onto: a lawn two storeys down and pine woods further away"""
    m, nt, b = new_mat('hs_lawn'); tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.4; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(nz.outputs['Fac'], mx.inputs[0])
    mx.inputs[6].default_value = (0.05, 0.11, 0.02, 1); mx.inputs[7].default_value = (0.09, 0.15, 0.03, 1)
    nt.links.new(mx.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.9
    bm = bmesh.new(); R = 600.0
    bm.faces.new([bm.verts.new((x, y, -7.0)) for (x, y) in ((-R, -R), (R, -R), (R, R), (-R, R))])
    lawn = _obj('hs_lawn', bm, m, coll)
    lib = _sub_coll(coll, 'hs_lib', hidden=True)
    new = _import(bpy.ops.import_scene.gltf, f'{AS}/nature/pine_forest/source/pine.glb', lib)
    keep = [o for o in new if not o.name.startswith(('obj1', 'obj2'))]
    for o in new:
        if o not in keep: bpy.data.objects.remove(o, do_unlink=True)
    out = [lawn]
    for i, (x, y, r) in enumerate(((-130, -40, 0.5), (-170, 70, 2.0), (-220, -150, 4.1), (-150, 180, 1.0), (-260, 20, 3.0))):
        e = bpy.data.objects.new(f'hs_woods_{i}', None); e.instance_type = 'COLLECTION'; e.instance_collection = lib
        e.location = (x, y, -7.0); e.rotation_euler = (0, 0, r); coll.objects.link(e); out.append(e)
    return out


def _lights(coll, window_c):
    """ceiling panel lights (the room's two lit panels) as area lights + a portal in the window for the daylight"""
    out = []
    for i, (x, y) in enumerate(((-0.25, 0.25), (-0.25, -1.6))):
        L = bpy.data.lights.new(f'hs_ceiling_{i}', 'AREA'); L.shape = 'RECTANGLE'; L.size = 1.0; L.size_y = 1.0
        L.energy = 220.0; L.color = (1.0, 0.95, 0.88)
        o = _link(bpy.data.objects.new(f'hs_ceiling_{i}', L), coll); o.location = (x, y, 3.52); out.append(o)
    L = bpy.data.lights.new('hs_window_portal', 'AREA'); L.shape = 'RECTANGLE'; L.size = 2.0; L.size_y = 3.6; L.cycles.is_portal = True
    o = _link(bpy.data.objects.new('hs_window_portal', L), coll)
    o.location = window_c + Vector((0.05, 0, 0)); o.rotation_euler = (0, math.radians(-90), 0); out.append(o)   # faces +X (into the room)
    return out


def build(origin=(0, 0, 0)):
    O = Vector(origin)
    sc = bpy.context.scene
    coll = bpy.data.collections.new('hospital'); sc.collection.children.link(coll)
    room = _room(coll)
    # anchors from the file (see hospital.md): kept bed x 49..114, y -117..3, mattress top 35.1, pillow (64..102, -104..-81) top 40.7
    pillow = P(83.0, -92.7, 40.7)
    hip = P(81.5, -38.0, 35.1)
    head_end, foot_end = P(81.5, -110.0, 35.1), P(81.5, -8.0, 35.1)
    table_top = Vector((-2.26, 1.84, 0.5))             # bedside cabinet (file x 124..161, y -123..-98), free corner beside its lamp (lamp at x -2.58..-2.37)
    window_c = P(247.8, 0.0, 93.0)
    door = P(-218.6, 74.1, 0.95)
    # check the real tops with ray casts (the anchors must sit ON the surfaces)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    def top_at(p, start=0.95):
        ok, loc, n, i, ob, m = sc.ray_cast(dg, Vector((p.x, p.y, start)), Vector((0, 0, -1)))
        return (loc.z, ob.name) if ok else (None, None)
    for name, p in (('pillow', pillow), ('hip', hip), ('head_end', head_end), ('foot_end', foot_end), ('table', table_top)):
        z, ob = top_at(p)
        if z is not None: p.z = z
        print('hospital: %s top z=%.3f on %s' % (name, p.z, ob))
    # props
    frame, photo = _photo_frame(coll, table_top + Vector((0.0, -0.02, 0.0005)), Vector((1.0, -0.9, 0.0)).normalized())   # toward the bed and the room
    mon_at = Vector((head_end.x + 1.35, head_end.y - 0.6, 0.0))   # clear of the room's IV stand (x -0.65..-0.28, y 1.65..1.92)
    monitor = _monitor(coll, mon_at, Vector((-0.6, -1.0, 0)).normalized())   # turned toward the bed and the room
    outside = _outside(coll)
    lights = _lights(coll, window_c)
    # reporters: at the foot of the bed, the foot corner (room side), the bed side (room side, the second bed's old spot)
    reporter_spots = [Vector((foot_end.x, foot_end.y - 0.75, 0.0)), Vector((foot_end.x + 1.05, foot_end.y - 0.45, 0.0)),
                      Vector((head_end.x + 1.15, hip.y - 0.1, 0.0))]
    # move everything by the origin
    for o in coll.objects:
        if o.parent is None: o.location = o.location + O
    bpy.context.view_layer.update()
    return dict(bed_pillow=pillow + O, bed_hip=hip + O, bed_axis=(head_end + O, foot_end + O),
                bedside_table_top=table_top + O, photo_frame=frame, photo_plane=photo,
                reporter_spots=[p + O for p in reporter_spots], door=door + O, window_center=window_c + O,
                monitor=monitor, room=room, collection=coll, lights=lights)


def look(scene):
    """bright daylight outside (Nishita sky + sun shining in through the window), AgX Medium High Contrast"""
    w = bpy.data.worlds.new('hs_sky'); w.use_nodes = True; nt = w.node_tree
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'; sky.sun_disc = False
    sky.sun_elevation = math.radians(SUN_ELEV); sky.sun_rotation = math.radians(SUN_AZ - 90.0)
    bg = nt.nodes['Background']; bg.inputs['Strength'].default_value = 0.35
    nt.links.new(sky.outputs[0], bg.inputs[0]); scene.world = w
    sun = bpy.data.objects.new('hs_sun', bpy.data.lights.new('hs_sun', 'SUN')); scene.collection.objects.link(sun)
    sun.data.energy = 4.0; sun.data.angle = math.radians(0.8); sun.data.color = (1.0, 0.95, 0.88)
    el, az = math.radians(SUN_ELEV), math.radians(SUN_AZ)
    to_sun = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    sun.rotation_euler = (-to_sun).to_track_quat('-Z', 'Y').to_euler()
    scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.3
    return sun
