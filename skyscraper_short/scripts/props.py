"""skyscraper_short props built in code (real sizes, bevelled, real materials):
    button(loc)        giant red push button, 1.2 m wide, cap object 'ButtonCap' moves down 6 cm when pressed
    backdrop(loc)      premiere photo backdrop (pattern only, no words) + short red carpet + stand
    phone_tripod(loc)  phone on a small tabletop tripod (no logos), screen shows a recording view
"""
import math
import os
import numpy as np
import bpy
from mathutils import Vector


def _mat(name, color, rough=0.5, metal=0.0, coat=0.0, spec=0.5):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.03
    return m


def _brushed(name, color=(0.62, 0.62, 0.63)):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = _mat(name, color, 0.28, 1.0)
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 300
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 60)
    tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], n.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.2; mr.inputs['To Max'].default_value = 0.38
    L.new(n.outputs['Fac'], mr.inputs['Value']); L.new(mr.outputs['Result'], b.inputs['Roughness'])
    return m


def _cyl(name, r, h, z0, verts=96, bevel=0.0, bev_seg=4, mat=None, parent=None, sub=0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=(0, 0, z0 + h / 2))
    o = bpy.context.object; o.name = name
    if bevel:
        bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = bevel; bv.segments = bev_seg
        bv.limit_method = 'ANGLE'; bv.harden_normals = False
    if sub:
        s = o.modifiers.new('sub', 'SUBSURF'); s.levels = sub; s.render_levels = sub
    for p in o.data.polygons:
        p.use_smooth = True
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts', 'Inter-Bold.otf')


def _rounded_slab(name, w, d, h, r, z0, mat, parent):
    """rounded-rectangle (pill when r = d/2) slab, w along X, d along Y, h tall, bevelled top edge"""
    import bmesh
    bm = bmesh.new()
    n = 24
    pts = []
    corners = [(w / 2 - r, -(d / 2 - r), -90), (w / 2 - r, d / 2 - r, 0), (-(w / 2 - r), d / 2 - r, 90), (-(w / 2 - r), -(d / 2 - r), 180)]
    for cx, cy, a0 in corners:
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    ded = []
    for q in pts:
        if not ded or (abs(q[0] - ded[-1][0]) + abs(q[1] - ded[-1][1])) > 1e-6:
            ded.append(q)
    if (abs(ded[0][0] - ded[-1][0]) + abs(ded[0][1] - ded[-1][1])) < 1e-6:
        ded.pop()
    bot = [bm.verts.new((x, y, z0)) for x, y in ded]
    face = bm.faces.new(bot)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    top = [v for v in ext['geom'] if isinstance(v, bmesh.types.BMVert)]
    for v in top:
        v.co.z = z0 + h
    bmesh.ops.reverse_faces(bm, faces=[face])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = min(h * 0.45, r * 0.5); bv.segments = 6
    bv.limit_method = 'ANGLE'
    o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    for p in me.polygons:
        p.use_smooth = True
    o.data.materials.append(mat); o.parent = parent
    return o


def _press_mat(name, up_color, down_color, rough=0.12, coat=1.0):
    """material with a 'pressed' value (0 = up colour, 1 = down colour) keyed on the node"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.name = 'Pressed'
    mx.inputs['Factor'].default_value = 0.0
    mx.inputs['A'].default_value = (*up_color, 1); mx.inputs['B'].default_value = (*down_color, 1)
    L.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.03
    b.inputs['Specular IOR Level'].default_value = 0.6
    return m


def button(loc=(0, 0, 0), name='Button', width=2.5, height=1.2, centre_z=0.95):
    """giant red SUBSCRIBE button STANDING UPRIGHT (owner's request, PROMPT.md): glossy red pill
    (#FF0000, `width` x `height`) with the white bold word SUBSCRIBE, its face toward -Y with the
    face centre at hip height `centre_z`. The pill sits in a black housing on a concrete plinth with
    steel feet. `loc` = middle of the BACK of the housing at ground level.
    Returns (root, cap); press(cap, f0) keys the click (pill goes 7 cm into the housing, red -> grey)."""
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    steel = _brushed('BtnSteel')
    tray = _mat('BtnTray', (0.012, 0.012, 0.013), 0.5, 0.0, coat=0.3)
    conc = _mat('BtnPlinth', (0.30, 0.30, 0.29), 0.8)
    hw, hh, hd = width + 0.14, height + 0.14, 0.30          # housing
    bottom = centre_z - hh / 2
    # plinth: bevelled concrete block under the housing, a little wider and deeper
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.22, bottom / 2))
    pl = bpy.context.object; pl.name = 'BtnPlinth'; pl.scale = (width * 0.92, 0.62, bottom)
    bpy.ops.object.transform_apply(scale=True)
    bv = pl.modifiers.new('b', 'BEVEL'); bv.width = 0.025; bv.segments = 3
    pl.data.materials.append(conc); pl.parent = root
    # steel bracket plates bolted to the plinth, holding the housing (both ends)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx * (width * 0.36), -0.15, bottom + 0.12))
        br = bpy.context.object; br.name = 'BtnBracket'; br.scale = (0.12, 0.34, 0.28)
        bpy.ops.object.transform_apply(scale=True)
        b2 = br.modifiers.new('b', 'BEVEL'); b2.width = 0.01; b2.segments = 2
        br.data.materials.append(steel); br.parent = root
    # the face assembly lives in a frame rotated so local +Z points to -Y (toward the viewer)
    face = bpy.data.objects.new('BtnFace', None); bpy.context.scene.collection.objects.link(face)
    face.parent = root; face.rotation_euler = (math.radians(90), 0, 0); face.location = (0, 0, centre_z)
    _rounded_slab('BtnHousing', hw, hh, hd, min(hh / 2, 0.32), 0.0, tray, face)
    red = _press_mat('BtnRed', (0.85, 0.0, 0.0), (0.42, 0.42, 0.42))
    capr = bpy.data.objects.new('ButtonCap', None); bpy.context.scene.collection.objects.link(capr)
    capr.parent = face
    _rounded_slab('ButtonPill', width, height, 0.16, min(height / 2, 0.28), hd - 0.08, red, capr)
    cu = bpy.data.curves.new('SubscribeText', 'FONT')
    cu.body = 'SUBSCRIBE'
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.size = height * 0.4; cu.extrude = 0.006; cu.resolution_u = 6
    tx = bpy.data.objects.new('SubscribeText', cu); bpy.context.scene.collection.objects.link(tx)
    tx.location = (0, 0, hd - 0.08 + 0.16 + 0.006)
    tx.data.materials.append(_press_mat('BtnWhite', (0.95, 0.95, 0.95), (0.025, 0.025, 0.025), rough=0.3))
    tx.parent = capr
    bpy.context.view_layer.update()
    tw = tx.dimensions.x
    if tw > 0:
        cu.size *= (width - 0.5) * 0.9 / tw      # word fills the face like the real button
    root.location = loc
    bpy.context.view_layer.update()
    return root, capr


def press(cap, frame0, frames=4, depth=0.07):
    """key the click: the cap goes down `depth` over `frames` frames and the red turns grey"""
    nodes = [bpy.data.materials[n].node_tree.nodes['Pressed'] for n in ('BtnRed', 'BtnWhite')]
    for f, v in ((frame0, 0.0), (frame0 + frames, 1.0)):
        cap.location.z = -depth * v
        cap.keyframe_insert('location', index=2, frame=f)
        for node in nodes:
            node.inputs['Factor'].default_value = v
            node.inputs['Factor'].keyframe_insert('default_value', frame=f)


def _pattern_mat():
    """step-and-repeat style backdrop: repeating abstract rings/stars, NO words or logos"""
    m = bpy.data.materials.new('BackdropPattern'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.55
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (2.2, 2.2, 2.2)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    # checker-offset grid of rings: use voronoi distance-to-point at a regular grid via brick + gradient
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(mp.outputs['Vector'], sep.inputs['Vector'])
    # u = x, v = z  (backdrop faces -Y)
    fx = N.new('ShaderNodeMath'); fx.operation = 'FRACT'; L.new(sep.outputs['X'], fx.inputs[0])
    # shift every other row by 0.5
    rowf = N.new('ShaderNodeMath'); rowf.operation = 'FLOOR'; L.new(sep.outputs['Z'], rowf.inputs[0])
    half = N.new('ShaderNodeMath'); half.operation = 'MULTIPLY'; half.inputs[1].default_value = 0.5
    L.new(rowf.outputs['Value'], half.inputs[0])
    shx = N.new('ShaderNodeMath'); shx.operation = 'ADD'; L.new(sep.outputs['X'], shx.inputs[0]); L.new(half.outputs['Value'], shx.inputs[1])
    fx2 = N.new('ShaderNodeMath'); fx2.operation = 'FRACT'; L.new(shx.outputs['Value'], fx2.inputs[0])
    fz = N.new('ShaderNodeMath'); fz.operation = 'FRACT'; L.new(sep.outputs['Z'], fz.inputs[0])
    cx = N.new('ShaderNodeMath'); cx.operation = 'SUBTRACT'; cx.inputs[1].default_value = 0.5; L.new(fx2.outputs['Value'], cx.inputs[0])
    cz = N.new('ShaderNodeMath'); cz.operation = 'SUBTRACT'; cz.inputs[1].default_value = 0.5; L.new(fz.outputs['Value'], cz.inputs[0])
    comb = N.new('ShaderNodeCombineXYZ'); L.new(cx.outputs['Value'], comb.inputs['X']); L.new(cz.outputs['Value'], comb.inputs['Y'])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(comb.outputs['Vector'], ln.inputs[0])
    # ring: |r - 0.28| < 0.045 ; dot: r < 0.07
    ring_d = N.new('ShaderNodeMath'); ring_d.operation = 'SUBTRACT'; ring_d.inputs[1].default_value = 0.28
    L.new(ln.outputs['Value'], ring_d.inputs[0])
    ring_a = N.new('ShaderNodeMath'); ring_a.operation = 'ABSOLUTE'; L.new(ring_d.outputs['Value'], ring_a.inputs[0])
    ring = N.new('ShaderNodeMath'); ring.operation = 'LESS_THAN'; ring.inputs[1].default_value = 0.04
    L.new(ring_a.outputs['Value'], ring.inputs[0])
    dot = N.new('ShaderNodeMath'); dot.operation = 'LESS_THAN'; dot.inputs[1].default_value = 0.075
    L.new(ln.outputs['Value'], dot.inputs[0])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs['A'].default_value = (0.92, 0.92, 0.93, 1)     # white vinyl
    mx.inputs['B'].default_value = (0.02, 0.05, 0.16, 1)     # navy rings
    L.new(ring.outputs['Value'], mx.inputs['Factor'])
    mx2 = N.new('ShaderNodeMix'); mx2.data_type = 'RGBA'
    L.new(mx.outputs['Result'], mx2.inputs['A'])
    mx2.inputs['B'].default_value = (0.75, 0.52, 0.12, 1)    # gold dots
    L.new(dot.outputs['Value'], mx2.inputs['Factor'])
    L.new(mx2.outputs['Result'], b.inputs['Base Color'])
    return m


def _carpet_mat():
    m = bpy.data.materials.new('RedCarpet'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.95
    b.inputs['Sheen Weight'].default_value = 0.6
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1500; n.inputs['Detail'].default_value = 6
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.75; mr.inputs['To Max'].default_value = 1.15
    L.new(n.outputs['Fac'], mr.inputs['Value'])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
    mul.inputs['A'].default_value = (0.20, 0.006, 0.010, 1)
    L.new(mr.outputs['Result'], mul.inputs['B']); L.new(mul.outputs['Result'], b.inputs['Base Color'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.25
    L.new(n.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def backdrop(loc=(0, 0, 0), width=4.0, height=2.6):
    """banner stretched on a frame with two stands, faces -Y; carpet in front; dark floor"""
    root = bpy.data.objects.new('Backdrop', None); bpy.context.scene.collection.objects.link(root)
    steel = _brushed('StandSteel', (0.15, 0.15, 0.16))
    # banner: thin slab with slight bevel
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.02, 0.15 + height / 2))
    ban = bpy.context.object; ban.name = 'Banner'; ban.scale = (width, 0.012, height)
    bpy.ops.object.transform_apply(scale=True)
    bv = ban.modifiers.new('b', 'BEVEL'); bv.width = 0.004; bv.segments = 2
    ban.data.materials.append(_pattern_mat()); ban.parent = root
    # frame tubes (top bar + two uprights) behind the banner
    def tube(p0, p1, r=0.016):
        p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=d.length, location=(p0 + p1) / 2)
        t = bpy.context.object; t.name = 'StandTube'
        t.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        for p in t.data.polygons:
            p.use_smooth = True
        t.data.materials.append(steel); t.parent = root
        return t
    hw = width / 2 + 0.03
    tube((-hw, 0.05, 0.0), (-hw, 0.05, 0.15 + height + 0.02))
    tube((hw, 0.05, 0.0), (hw, 0.05, 0.15 + height + 0.02))
    tube((-hw, 0.05, 0.15 + height + 0.02), (hw, 0.05, 0.15 + height + 0.02))
    for sx in (-hw, hw):          # tripod feet of the stands
        for a in (90, 210, 330):
            ar = math.radians(a)
            tube((sx, 0.05, 0.35), (sx + 0.35 * math.cos(ar), 0.05 + 0.35 * math.sin(ar), 0.012), r=0.011)
    # carpet: 1.6 m wide, 3.2 m long, 1 cm thick with rounded edges
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -1.55, 0.005))
    c = bpy.context.object; c.name = 'Carpet'; c.scale = (1.6, 3.2, 0.01)
    bpy.ops.object.transform_apply(scale=True)
    bv = c.modifiers.new('b', 'BEVEL'); bv.width = 0.004; bv.segments = 2
    c.data.materials.append(_carpet_mat()); c.parent = root
    # floor: dark polished
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -3, 0))
    f = bpy.context.object; f.name = 'EventFloor'; f.scale = (14, 14, 1)
    f.data.materials.append(_mat('EventFloor', (0.03, 0.03, 0.035), 0.25)); f.parent = root
    # back wall (dark drape) so the frame never shows empty space
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 1.5, 3), rotation=(math.radians(90), 0, 0))
    w = bpy.context.object; w.name = 'EventWall'; w.scale = (14, 6, 1)
    w.data.materials.append(_mat('Drape', (0.01, 0.01, 0.012), 0.9)); w.parent = root
    root.location = loc
    bpy.context.view_layer.update()
    return root


def _screen_mat():
    """phone screen showing the camera view: dark sky/rooftop picture + red record dot (no text)"""
    m = bpy.data.materials.new('PhoneScreen'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1)
    b.inputs['Roughness'].default_value = 0.05
    b.inputs['Specular IOR Level'].default_value = 0.7
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Generated'], sep.inputs['Vector'])
    # picture: vertical gradient sky -> grey roof
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (0.10, 0.10, 0.11, 1)
    ramp.color_ramp.elements[1].position = 0.55; ramp.color_ramp.elements[1].color = (0.25, 0.45, 0.75, 1)
    L.new(sep.outputs['Y'], ramp.inputs['Fac'])
    # red record dot near the top
    cmb = N.new('ShaderNodeCombineXYZ'); sub = N.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'
    sub.inputs[1].default_value = (0.5, 0.9, 0.0)
    L.new(sep.outputs['X'], cmb.inputs['X']); L.new(sep.outputs['Y'], cmb.inputs['Y'])
    L.new(cmb.outputs['Vector'], sub.inputs[0])
    sc = N.new('ShaderNodeVectorMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = (1.0, 2.1, 1.0)
    L.new(sub.outputs['Vector'], sc.inputs[0])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(sc.outputs['Vector'], ln.inputs[0])
    lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.06
    L.new(ln.outputs['Value'], lt.inputs[0])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    L.new(ramp.outputs['Color'], mx.inputs['A']); mx.inputs['B'].default_value = (1.0, 0.03, 0.02, 1)
    L.new(lt.outputs['Value'], mx.inputs['Factor'])
    L.new(mx.outputs['Result'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.2
    return m


def phone_tripod(loc=(0, 0, 0), rot_z=0.0):
    """small tabletop tripod (legs 16 cm) + phone clamp + phone in portrait, screen faces -Y
    (toward the subject the phone records is +Y... the lens faces +Y)."""
    root = bpy.data.objects.new('PhoneRig', None); bpy.context.scene.collection.objects.link(root)
    black = _mat('TripodPlastic', (0.02, 0.02, 0.022), 0.45)
    alu = _brushed('TripodAlu', (0.3, 0.3, 0.31))
    rubber = _mat('TripodRubber', (0.01, 0.01, 0.01), 0.9)
    hub_z = 0.13

    def tube(p0, p1, r, mat, name='TripodLeg'):
        p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=r, depth=d.length, location=(p0 + p1) / 2)
        t = bpy.context.object; t.name = name
        t.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        bv = t.modifiers.new('b', 'BEVEL'); bv.width = r * 0.3; bv.segments = 2
        for p in t.data.polygons:
            p.use_smooth = True
        t.data.materials.append(mat); t.parent = root
        return t
    for a in (90, 210, 330):
        ar = math.radians(a)
        foot = (0.11 * math.cos(ar), 0.11 * math.sin(ar), 0.006)
        tube((0, 0, hub_z), foot, 0.0055, alu)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.009, location=foot)
        f = bpy.context.object; f.name = 'TripodFoot'; f.scale = (1, 1, 0.65); f.parent = root
        f.data.materials.append(rubber)
        for p in f.data.polygons:
            p.use_smooth = True
    # hub + centre column + ball head
    _c = _cyl('TripodHub', 0.017, 0.03, hub_z - 0.015, verts=32, bevel=0.004, mat=black, parent=root)
    _c = _cyl('TripodColumn', 0.008, 0.06, hub_z + 0.01, verts=24, mat=alu, parent=root)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.014, location=(0, 0, hub_z + 0.08))
    ball = bpy.context.object; ball.name = 'TripodBall'; ball.parent = root; ball.data.materials.append(black)
    for p in ball.data.polygons:
        p.use_smooth = True
    # phone: 7.2 x 0.8 x 15 cm, rounded; screen faces -Y, lens +Y
    pz = hub_z + 0.10 + 0.075
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, pz))
    ph = bpy.context.object; ph.name = 'Phone'; ph.scale = (0.072, 0.008, 0.150)
    bpy.ops.object.transform_apply(scale=True)
    bv = ph.modifiers.new('b', 'BEVEL'); bv.width = 0.0035; bv.segments = 4
    ph.data.materials.append(_mat('PhoneBody', (0.05, 0.055, 0.06), 0.3, 0.6))
    ph.parent = root
    for p in ph.data.polygons:
        p.use_smooth = True
    # screen glass
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -0.0041, pz), rotation=(math.radians(90), 0, 0))
    sc = bpy.context.object; sc.name = 'PhoneScreen'; sc.scale = (0.066, 0.143, 1)
    bpy.ops.object.transform_apply(scale=True)
    sc.data.materials.append(_screen_mat()); sc.parent = root
    # camera bump with 2 lenses on the back (+Y), top-left
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.016, 0.0048, pz + 0.052))
    bump = bpy.context.object; bump.name = 'PhoneBump'; bump.scale = (0.03, 0.0018, 0.03)
    bpy.ops.object.transform_apply(scale=True)
    b2 = bump.modifiers.new('b', 'BEVEL'); b2.width = 0.006; b2.segments = 4
    bump.data.materials.append(_mat('PhoneBodyDark', (0.02, 0.02, 0.025), 0.25, 0.5)); bump.parent = root
    for dz in (0.007, -0.007):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.0045, depth=0.002,
                                            location=(0.016, 0.0062, pz + 0.052 + dz), rotation=(math.radians(90), 0, 0))
        ln = bpy.context.object; ln.name = 'PhoneLens'; ln.parent = root
        ln.data.materials.append(_mat('Lens', (0.0, 0.0, 0.01), 0.02, 0.0, spec=1.0))
    # spring clamp around the phone's middle (top + bottom jaws)
    for zz, nm in ((pz + 0.077, 'ClampTop'), (pz - 0.077, 'ClampBot')):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.002, zz + (0.004 if zz > pz else -0.004)))
        j = bpy.context.object; j.name = nm; j.scale = (0.03, 0.016, 0.008)
        bpy.ops.object.transform_apply(scale=True)
        bj = j.modifiers.new('b', 'BEVEL'); bj.width = 0.003; bj.segments = 3
        j.data.materials.append(black); j.parent = root
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.0105, pz))
    sp = bpy.context.object; sp.name = 'ClampSpine'; sp.scale = (0.022, 0.006, 0.17)
    bpy.ops.object.transform_apply(scale=True)
    bs = sp.modifiers.new('b', 'BEVEL'); bs.width = 0.002; bs.segments = 2
    sp.data.materials.append(black); sp.parent = root
    tube((0, 0.0105, pz - 0.075), (0, 0.004, hub_z + 0.08), 0.006, black, 'ClampStem')
    root.location = loc; root.rotation_euler[2] = rot_z
    bpy.context.view_layer.update()
    return root
