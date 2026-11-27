"""The empty room: living area of 'Modern apartment interior' (Katydid, CC BY 4.0),
all furniture removed, re-textured with Poly Haven CC0 (laminate floor, plaster walls).
Room (floor z=0): x in [X0, X1], y in [Y0, Y1]. Window wall at Y0 (daylight), door wall at Y1."""
import os, bpy, bmesh, math
from mathutils import Vector

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APT = REPO + '/assets/buildings/modern_apartment_interior/Modern_apartment_interior.usdz'
TEX = REPO + '/paint_floor_short/tex/'
ZOFF = -0.1388
X0, X1 = -2.955, -0.20      # left wall (model), right wall (closes the open plan at the hallway)
Y0, Y1 = -2.60, 2.065       # window wall, door wall
CEIL = 2.37
DOOR = (-2.67, -0.62)       # the model's double door on the back wall (x range)


def _img(p, nc=False):
    im = bpy.data.images.load(p, check_existing=True)
    if nc: im.colorspace_settings.name = 'Non-Color'
    return im


def tex_nodes(nt, name, scale, tint=(1, 1, 1), rot90=False):
    N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    L.new(tc.outputs['Object'], mp.inputs[0])
    mp.inputs['Scale'].default_value = (1 / scale, 1 / scale, 1 / scale)
    if rot90: mp.inputs['Rotation'].default_value[2] = math.pi / 2
    out = []
    for k, nc in (('diff', False), ('rough', True), ('nor_gl', True)):
        t = N.new('ShaderNodeTexImage'); t.image = _img(f'{TEX}{name}_{k}_1k.jpg', nc)
        t.projection = 'BOX'; t.projection_blend = 0.2
        L.new(mp.outputs[0], t.inputs[0]); out.append(t.outputs[0])
    c = N.new('ShaderNodeMix'); c.data_type = 'RGBA'; c.blend_type = 'MULTIPLY'; c.inputs[0].default_value = 1
    L.new(out[0], c.inputs[6]); c.inputs[7].default_value = (*tint, 1)
    nm = N.new('ShaderNodeNormalMap'); nm.inputs[0].default_value = 0.6; L.new(out[2], nm.inputs[1])
    return c.outputs[2], out[1], nm.outputs[0]


def shell_material():
    """floor = light laminate, walls = warm white plaster, ceiling = white (by face normal)"""
    m = bpy.data.materials.new('room_shell'); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    cf, rf, nf = tex_nodes(nt, 'laminate_floor_02', 1.6, tint=(1.35, 1.25, 1.12), rot90=True)
    cw, rw, nw = tex_nodes(nt, 'painted_plaster_wall', 2.5, tint=(1.45, 1.38, 1.25))
    g = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], sep.inputs[0])
    up = N.new('ShaderNodeMath'); up.operation = 'GREATER_THAN'; up.inputs[1].default_value = 0.7; L.new(sep.outputs[2], up.inputs[0])
    dn = N.new('ShaderNodeMath'); dn.operation = 'LESS_THAN'; dn.inputs[1].default_value = -0.7; L.new(sep.outputs[2], dn.inputs[0])
    def mix(fac, a, c, kind='RGBA'):
        x = N.new('ShaderNodeMix'); x.data_type = kind; L.new(fac, x.inputs['Factor'])
        if kind == 'RGBA':
            L.new(a, x.inputs[6])
            if isinstance(c, tuple): x.inputs[7].default_value = c
            else: L.new(c, x.inputs[7])
            return x.outputs[2]
        L.new(a, x.inputs[2]) if not isinstance(a, float) else None
        if isinstance(c, float): x.inputs[3].default_value = c
        else: L.new(c, x.inputs[3])
        return x.outputs[0]
    col = mix(dn.outputs[0], mix(up.outputs[0], cw, cf), (0.92, 0.92, 0.9, 1))
    L.new(col, b.inputs['Base Color'])
    rgh = N.new('ShaderNodeMix'); rgh.data_type = 'FLOAT'; L.new(up.outputs[0], rgh.inputs['Factor'])
    L.new(rw, rgh.inputs[2]); L.new(rf, rgh.inputs[3])
    rr = N.new('ShaderNodeMapRange'); L.new(rgh.outputs[0], rr.inputs[0]); rr.inputs[3].default_value = 0.35; rr.inputs[4].default_value = 0.85
    L.new(rr.outputs[0], b.inputs['Roughness'])
    nrm = N.new('ShaderNodeMix'); nrm.data_type = 'VECTOR'; L.new(up.outputs[0], nrm.inputs['Factor'])
    L.new(nw, nrm.inputs[4]); L.new(nf, nrm.inputs[5]); L.new(nrm.outputs[1], b.inputs['Normal'])
    return m


def plain(name, color, rough=0.5, metal=0.0, alpha=None, transmission=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if transmission: b.inputs['Transmission Weight'].default_value = transmission
    if alpha is not None: b.inputs['Alpha'].default_value = alpha
    return m


def delete_faces(o, test):
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    mw = o.matrix_world; dead = [f for f in bm.faces if test(mw @ f.calc_center_median())]
    bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(me); bm.free()
    return len(dead)


def setmat(o, m):
    o.data.materials.clear(); o.data.materials.append(m)


def build():
    sc = bpy.context.scene
    col = bpy.data.collections.new('room'); sc.collection.children.link(col)
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=APT, scale=0.01)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in o.users_collection: c.objects.unlink(o)
        col.objects.link(o)
        if o.parent is None: o.location.z += ZOFF
    bpy.context.view_layer.update()
    O = bpy.data.objects
    furniture = ['Material3', 'Material3.001', 'Material3.003', 'Material3.006', 'Material3.008', 'Material3.009',
                 'Material3.010', 'Material3.011', 'Material3.017', 'Material3.020', 'Material3.025', 'Material3.030',
                 'Material3.032', 'Material3.039', 'Material3.026', 'Material3.037', 'Material3.022', 'Material3.023',
                 'Material3.024', 'Material3.018', 'Material2.002', 'Material3.012', 'Material3.028', 'Material3.031',
                 'Material3.033', 'Material3.034',
                 'Material2.001', 'Material3.027', 'Material3.021']
    for n in furniture:
        if n in O: bpy.data.objects.remove(O[n], do_unlink=True)
    meshes = [o for o in col.objects if o.type == 'MESH']
    # anything baked into the shell inside the room (decor panels, shelves) except the walls/floor/ceiling
    for o in meshes:
        k = delete_faces(o, lambda p: X0 + 0.035 < p.x < X1 + 2.0 and Y0 + 0.06 < p.y < Y1 - 0.06 and 0.02 < p.z < 2.0)
        k += delete_faces(o, lambda p: X0 - 0.05 < p.x < X1 + 0.3 and Y0 - 0.3 < p.y < Y1 + 0.02 and -0.06 < p.z < 0.02)
        k += delete_faces(o, lambda p: -0.75 < p.x < X1 + 0.3 and Y0 - 0.3 < p.y < Y0 + 0.3 and 0.0 < p.z < 0.9)
        if k: print('cleared', k, 'faces in', o.name)
    # the model's door faces doubled in the shell mesh (z-fighting) - keep only the door object
    delete_faces(O['Material2'], lambda p: DOOR[0] - 0.02 < p.x < DOOR[1] + 0.02 and Y1 - 0.03 < p.y < Y1 + 0.2 and 0.0 < p.z < 2.12)
    sm = shell_material()
    for o in meshes:
        n = o.name
        if n in ('Material3.002', 'Material3.036'):            # window glass
            setmat(o, plain('glass', (0.9, 0.95, 1.0), rough=0.02, transmission=1.0))
            o.visible_shadow = False
        elif n == 'Material3.005':                               # double door
            setmat(o, plain('door_paint', (0.62, 0.6, 0.56), rough=0.35))
        elif n == 'Material3.029':                               # window sill / frame
            setmat(o, plain('frame_white', (0.85, 0.85, 0.83), rough=0.35))
        else:
            setmat(o, sm)
    # clean surfaces over the holes the removed furniture left (same materials as the shell)
    def quad(name, pts):
        me = bpy.data.meshes.new(name); me.from_pydata(pts, [], [(0, 1, 2, 3)]); me.update()
        o = bpy.data.objects.new(name, me); col.objects.link(o); setmat(o, sm); return o
    e = 0.004
    quad('floor_clean', [(X0, Y0 + 0.02, e * 0.5), (X1, Y0 + 0.02, e * 0.5), (X1, Y1, e * 0.5), (X0, Y1, e * 0.5)])
    quad('wall_left', [(X0 + e, Y1, 0), (X0 + e, Y0, 0), (X0 + e, Y0, CEIL), (X0 + e, Y1, CEIL)])
    yb = Y1 - e
    quad('wall_back_l', [(X0, yb, 0), (DOOR[0], yb, 0), (DOOR[0], yb, CEIL), (X0, yb, CEIL)])
    quad('wall_back_r', [(DOOR[1], yb, 0), (X1, yb, 0), (X1, yb, CEIL), (DOOR[1], yb, CEIL)])
    # window wall: header above the window (the removed blind box left a dark gap) and the strip
    # between the window and the right wall
    yw = Y0 - 0.005
    quad('wall_win_top', [(X0, yw, 1.955), (X1, yw, 1.955), (X1, yw, CEIL + 0.05), (X0, yw, CEIL + 0.05)])
    zc = 2.30
    quad('wall_win_bottom', [(X0, yw + 0.002, 0), (X1, yw + 0.002, 0), (X1, yw + 0.002, 0.24), (X0, yw + 0.002, 0.24)])
    # the shell's window-pocket faces render black (flipped) - replaced by a clean ceiling strip
    delete_faces(O['Material2'], lambda p: X0 - 0.05 < p.x < X1 + 0.1 and Y0 - 0.2 < p.y < Y0 + 0.5 and p.z > 1.97)
    quad('ceil_win_pocket', [(X0, Y0 - 0.15, zc), (X1, Y0 - 0.15, zc), (X1, Y0 + 0.50, zc), (X0, Y0 + 0.50, zc)])
    if 'Material3.015' in O: O['Material3.015'].hide_render = True
    quad('wall_win_right', [(-0.50, yw, 0), (X1, yw, 0), (X1, yw, CEIL), (-0.50, yw, CEIL)])
    # right wall closing the open plan (same plaster as the model's walls), with skirting
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new('wall_right'); bm.to_mesh(me); bm.free()
    w = bpy.data.objects.new('wall_right', me); col.objects.link(w)
    w.scale = (0.12, Y1 - Y0 + 0.3, CEIL + 0.05); w.location = (X1 + 0.06, (Y0 + Y1) / 2, CEIL / 2)
    setmat(w, sm)
    # skirting boards along the walls
    sk = plain('skirting', (0.88, 0.87, 0.84), rough=0.4)
    for nm, loc, sz in (('sk_L', (X0 + 0.006, (Y0 + Y1) / 2, 0.04), (0.012, Y1 - Y0, 0.08)),
                        ('sk_R', (X1 - 0.006, (Y0 + Y1) / 2, 0.04), (0.012, Y1 - Y0, 0.08))):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.003, segments=2)
        me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
        s = bpy.data.objects.new(nm, me); col.objects.link(s); s.location = loc; s.scale = sz; setmat(s, sk)
    return col, [o for o in col.objects if o.type == 'MESH']


def daylight(col):
    """bright daylight through the window (Y0 side): sky + sun + soft fill bounce"""
    sc = bpy.context.scene
    w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(250); sky.sun_intensity = 0.35
    bg = nt.nodes['Background']; nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.35
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); col.objects.link(sun)
    sun.data.energy = 5.0; sun.data.angle = math.radians(1.5); sun.data.color = (1.0, 0.95, 0.86)
    # from outside the window, down into the room (+y, a bit to the left)
    d = Vector((0.35, 1.0, -0.62)).normalized()
    sun.rotation_euler = (-d).to_track_quat('Z', 'Y').to_euler()
    # window light (area light just inside the glass)
    a = bpy.data.objects.new('window_fill', bpy.data.lights.new('window_fill', 'AREA')); col.objects.link(a)
    a.data.shape = 'RECTANGLE'; a.data.size = 2.0; a.data.size_y = 1.6; a.data.energy = 420; a.data.color = (0.92, 0.96, 1.0)
    a.location = (-1.25, Y0 + 0.15, 1.3); a.rotation_euler = (math.radians(-90), 0, 0)
    # ceiling bounce (soft fill so faces read)
    f = bpy.data.objects.new('ceiling_fill', bpy.data.lights.new('ceiling_fill', 'AREA')); col.objects.link(f)
    f.data.size = 2.4; f.data.size_y = 4.0; f.data.shape = 'RECTANGLE'; f.data.energy = 120; f.data.color = (1.0, 0.97, 0.92)
    f.location = ((X0 + X1) / 2, (Y0 + Y1) / 2 + 0.3, 2.02)
    for L in (a, f):
        L.visible_camera = False; L.visible_glossy = True
    return sun, a, f
