"""burj_short scene: side-on cross-section of the desert, the Burj build.
~/bvenv/bin/python scene.py --still            -> key-frame test stills
~/bvenv/bin/python scene.py --render S E [res] -> PNGs S..E into burj_short/frames/
~/bvenv/bin/python scene.py --save out.blend
"""
import bpy, sys, os, math, bmesh
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
BURJ = os.path.join(REPO, 'assets/buildings/burj_khalifa/Burj_Khalifa_Dubai.usdz')
FPS = 30
NF = 1278                       # 42.6 s
SC = 2.75                       # model raw units -> metres (828 m tall)
TY = 60.0                       # tower axis y
SLAB_TOP = -14.0
HOLE_X, HOLE_Y, HOLE_D = 88.0, 170.0, 18.0
ZOVEN = 300.0
SPIRE_RAW = 262.0
ZSPIRE = SPIRE_RAW * SC + SLAB_TOP - 0.98 * SC   # world z where the spire starts


def F(t):           # seconds -> frame
    return int(round(t * FPS)) + 1


# beat times (Whisper, PLAN.txt)
B = dict(b1=0.0, hole=1.94, b2=2.70, b3=5.44, b4=8.60, b5=10.96, b6=13.28, b7=15.40, ice=16.50,
         b8=17.58, pump=19.36, b9=20.56, b10=24.12, wind=25.32, b11=26.74, b12=28.80, b13=30.90,
         glass=32.94, b14=34.96, spire=35.82, b15=39.40, sub=40.62, end=42.6)


# ------------------------------------------------------------------ helpers
def key(obj, path, pairs, interp='BEZIER', index=-1):
    """pairs: [(time_s, value)]"""
    for t, v in pairs:
        if index >= 0:
            getattr(obj, path)[index] = v
            obj.keyframe_insert(path, index=index, frame=F(t))
        else:
            setattr(obj, path, v) if not hasattr(getattr(obj, path), '__len__') else setattr(obj, path, v)
            obj.keyframe_insert(path, frame=F(t))
    ad = obj.animation_data if hasattr(obj, 'animation_data') else None
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    kp.interpolation = interp


def keyval(sock, pairs, interp='BEZIER'):
    for t, v in pairs:
        sock.default_value = v
        sock.keyframe_insert('default_value', frame=F(t))
    nt = sock.id_data
    if nt.animation_data and nt.animation_data.action:
        for fc in nt.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                if interp != 'BEZIER':
                    kp.interpolation = interp


def vis(objs, ranges):
    """visible only inside [(t0,t1),...]"""
    for o in objs:
        o.hide_render = True; o.keyframe_insert('hide_render', frame=0)
        for t0, t1 in ranges:
            o.hide_render = False; o.keyframe_insert('hide_render', frame=F(t0))
            o.hide_render = True; o.keyframe_insert('hide_render', frame=F(t1) + 1)
        o.hide_viewport = False


def mat(name, color, rough=0.6, metal=0.0, emit=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = estr
    return m


def box(name, x0, x1, y0, y1, z0, z1, m=None, bevel=0.0):
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    o.scale = (x1 - x0, y1 - y0, z1 - z0); o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    if m: me.materials.append(m)
    if bevel:
        bv = o.modifiers.new('bev', 'BEVEL'); bv.width = bevel; bv.segments = 2
    return o


def cyl(name, r, z0, z1, x, y, m=None, verts=32, r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r if r2 is None else r2,
                                    depth=z1 - z0, location=(x, y, (z0 + z1) / 2))
    o = bpy.context.object; o.name = name
    if m: o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    o.data.shade_auto_smooth() if hasattr(o.data, 'shade_auto_smooth') else None
    return o


def world_z_clip(m, val_name, keep_below=True):
    """make material transparent above (or below) an animated world-z value; returns the Value node"""
    nt = m.node_tree; N = nt.nodes; L = nt.links
    out = N['Material Output']; sh = out.inputs['Surface'].links[0].from_socket
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ')
    L.new(geo.outputs['Position'], sep.inputs['Vector'])
    val = N.new('ShaderNodeValue'); val.name = val_name
    cmp = N.new('ShaderNodeMath'); cmp.operation = 'GREATER_THAN' if keep_below else 'LESS_THAN'
    L.new(sep.outputs['Z'], cmp.inputs[0]); L.new(val.outputs[0], cmp.inputs[1])
    tr = N.new('ShaderNodeBsdfTransparent'); mix = N.new('ShaderNodeMixShader')
    L.new(cmp.outputs[0], mix.inputs['Fac']); L.new(sh, mix.inputs[1]); L.new(tr.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs['Surface'])
    return val


# ------------------------------------------------------------------ scene setup
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 8; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 64
    sc.render.use_motion_blur = False
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    return sc


def ground_mat():
    m = bpy.data.materials.new('Ground'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = 0.95
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Object'] if False else tc.outputs['Generated'], sep.inputs['Vector'])
    geo = N.new('ShaderNodeNewGeometry'); sepw = N.new('ShaderNodeSeparateXYZ')
    L.new(geo.outputs['Position'], sepw.inputs['Vector'])
    noise = N.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 0.08; noise.inputs['Detail'].default_value = 6
    L.new(geo.outputs['Position'], noise.inputs['Vector'])
    warp = N.new('ShaderNodeMath'); warp.operation = 'MULTIPLY_ADD'
    L.new(noise.outputs['Fac'], warp.inputs[0]); warp.inputs[1].default_value = 6.0
    L.new(sepw.outputs['Z'], warp.inputs[2])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -95; mr.inputs['From Max'].default_value = 3
    L.new(warp.outputs[0], mr.inputs['Value']); L.new(mr.outputs['Result'], ramp.inputs['Fac'])
    cols = [(0.0, (0.20, 0.16, 0.14)), (0.40, (0.27, 0.21, 0.17)), (0.47, (0.40, 0.27, 0.16)),
            (0.66, (0.50, 0.33, 0.18)), (0.70, (0.62, 0.43, 0.24)), (0.86, (0.70, 0.50, 0.29)),
            (0.93, (0.80, 0.60, 0.36)), (1.0, (0.86, 0.68, 0.43))]
    cr.elements[0].position, cr.elements[0].color = cols[0][0], (*cols[0][1], 1)
    cr.elements[1].position, cr.elements[1].color = cols[-1][0], (*cols[-1][1], 1)
    for p, c in cols[1:-1]:
        e = cr.elements.new(p); e.color = (*c, 1)
    cr.interpolation = 'CONSTANT'
    mr.inputs['From Min'].default_value = -95
    # fine grain
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 3.0; n2.inputs['Detail'].default_value = 8
    L.new(geo.outputs['Position'], n2.inputs['Vector'])
    mr2 = N.new('ShaderNodeMapRange'); mr2.inputs['To Min'].default_value = 0.82; mr2.inputs['To Max'].default_value = 1.12
    L.new(n2.outputs['Fac'], mr2.inputs['Value'])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
    L.new(ramp.outputs['Color'], mul.inputs['A']); L.new(mr2.outputs['Result'], mul.inputs['B'])
    # groundwater tint in the band z -45..-28 (animated "Water" value 0..1)
    wv = N.new('ShaderNodeValue'); wv.name = 'Water'
    band = N.new('ShaderNodeMapRange'); band.inputs['From Min'].default_value = -46; band.inputs['From Max'].default_value = -27
    band.inputs['To Min'].default_value = 0; band.inputs['To Max'].default_value = 1
    L.new(warp.outputs[0], band.inputs['Value'])
    tri = N.new('ShaderNodeMath'); tri.operation = 'PINGPONG'; tri.inputs[1].default_value = 0.5
    L.new(band.outputs['Result'], tri.inputs[0])
    gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.08
    L.new(tri.outputs[0], gt.inputs[0])
    f = N.new('ShaderNodeMath'); f.operation = 'MULTIPLY'
    L.new(gt.outputs[0], f.inputs[0]); L.new(wv.outputs[0], f.inputs[1])
    wmix = N.new('ShaderNodeMix'); wmix.data_type = 'RGBA'
    L.new(f.outputs[0], wmix.inputs['Factor']); L.new(mul.outputs['Result'], wmix.inputs['A'])
    wmix.inputs['B'].default_value = (0.06, 0.28, 0.30, 1)
    L.new(wmix.outputs['Result'], b.inputs['Base Color'])
    rmix = N.new('ShaderNodeMath'); rmix.operation = 'MULTIPLY_ADD'; rmix.inputs[1].default_value = -0.75; rmix.inputs[2].default_value = 0.95
    L.new(f.outputs[0], rmix.inputs[0]); L.new(rmix.outputs[0], b.inputs['Roughness'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.25
    L.new(n2.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def build_set(sc):
    gm = ground_mat()
    D = 600.0
    # ground blocks around the hole, cut face at y=0
    parts = [box('GroundL', -900, -HOLE_X, 0, 1500, -D, 0, gm), box('GroundR', HOLE_X, 900, 0, 1500, -D, 0, gm),
             box('GroundBack', -HOLE_X, HOLE_X, HOLE_Y, 1500, -D, 0, gm),
             box('GroundUnder', -HOLE_X, HOLE_X, 0, HOLE_Y, -D, -HOLE_D, gm)]
    plug = box('HolePlug', -HOLE_X, HOLE_X, 0, HOLE_Y, -HOLE_D, 0, gm)
    # plug drops: the hole opens at 'hole'
    plug.data.transform(Matrix.Translation((0, 0, 0.5)))          # origin at the plug's bottom
    plug.location.z = -HOLE_D
    key(plug, 'scale', [(B['hole'] - 0.35, Vector((2 * HOLE_X, HOLE_Y, HOLE_D))),
                        (B['hole'] + 0.55, Vector((2 * HOLE_X, HOLE_Y, 0.001)))])
    vis([plug], [(0, B['hole'] + 0.6)])
    # desert floor far away + dunes
    sand = mat('Sand', (0.80, 0.60, 0.37), 0.95)
    n = sand.node_tree.nodes; nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.4
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15
    sand.node_tree.links.new(nz.outputs['Fac'], bp.inputs['Height']); sand.node_tree.links.new(bp.outputs['Normal'], n['Principled BSDF'].inputs['Normal'])
    for i, (x, y, r, h) in enumerate([(-1400, 2600, 900, 120), (900, 3400, 1200, 160), (2600, 2200, 800, 90),
                                      (-3200, 3000, 1300, 200), (300, 5200, 2000, 260)]):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=(x, y, -h * 0.25))
        d = bpy.context.object; d.scale = (r, r * 0.6, h); d.data.materials.append(sand)
        for p in d.data.polygons: p.use_smooth = True
    far = box('FarSand', -9000, 9000, 1500, 12000, -2, 0, sand)
    # sky
    w = bpy.data.worlds.new('Sky'); sc.world = w; w.use_nodes = True
    sky = w.node_tree.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(50); sky.sun_rotation = math.radians(200); sky.altitude = 100
    sky.sun_disc = False
    bg = w.node_tree.nodes['Background']
    WN = w.node_tree.nodes; WL = w.node_tree.links
    tcw = WN.new('ShaderNodeTexCoord'); spw = WN.new('ShaderNodeSeparateXYZ'); WL.new(tcw.outputs['Generated'], spw.inputs[0])
    gtw = WN.new('ShaderNodeMath'); gtw.operation = 'LESS_THAN'; gtw.inputs[1].default_value = 0.0; WL.new(spw.outputs['Z'], gtw.inputs[0])
    mxw = WN.new('ShaderNodeMix'); mxw.data_type = 'RGBA'; WL.new(gtw.outputs[0], mxw.inputs['Factor'])
    WL.new(sky.outputs[0], mxw.inputs['A']); mxw.inputs['B'].default_value = (0.55, 0.42, 0.28, 1)
    WL.new(mxw.outputs['Result'], bg.inputs[0])
    # sun light
    sl = bpy.data.lights.new('Sun', 'SUN'); sl.angle = math.radians(1.5)
    sun = bpy.data.objects.new('Sun', sl); sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(42), 0, math.radians(-35))
    return dict(gm=gm, sky=sky, bg=bg, sun=sun, sl=sl, sand=sand)


# ------------------------------------------------------------------ tower
def import_burj():
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=BURJ)
    new = [o for o in bpy.data.objects if o not in before]
    ms = [o for o in new if o.type == 'MESH']
    for o in ms:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        o.data.transform(o.matrix_world); o.matrix_world = Matrix()
        for p in o.data.polygons: p.use_smooth = False
    for o in new:
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True)
    return ms


def tower_mats():
    led = mat('BurjSteel', (0.42, 0.45, 0.50), 0.4, 0.2)
    glass = mat('BurjGlass', (0.16, 0.24, 0.34), 0.15, 0.1)
    return led, glass


def build_tower(sc):
    ms = import_burj()
    led, glass = tower_mats()
    root = bpy.data.objects.new('BurjRoot', None); sc.collection.objects.link(root)
    for o in ms:
        o.data.materials.clear()
        o.data.materials.append(glass if o.name == 'Object_0' else led)
        o.parent = root
    root.scale = (SC,) * 3
    root.location = (0, TY, SLAB_TOP - 0.98 * SC)
    # ---- plain tower: a 4-unit slice of the real model, stacked
    plain_parts = []
    for o in ms:
        me = o.data.copy(); bm = bmesh.new(); bm.from_mesh(me)
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, 22), plane_no=(0, 0, 1), clear_inner=True)
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, 26), plane_no=(0, 0, 1), clear_outer=True)
        if len(bm.verts) == 0:
            bm.free(); continue
        bm.to_mesh(me); bm.free()
        p = bpy.data.objects.new('Plain_' + o.name, me); sc.collection.objects.link(p)
        plain_parts.append(p)
    # join + array
    bpy.ops.object.select_all(action='DESELECT')
    for p in plain_parts: p.select_set(True)
    bpy.context.view_layer.objects.active = plain_parts[0]; bpy.ops.object.join()
    plain = bpy.context.object; plain.name = 'PlainTower'
    plain.data.transform(Matrix.Translation((0, 0, -22)))
    # roof cap: fill the top by a copy of the slice outline? use a flat slab of the footprint
    arr = plain.modifiers.new('arr', 'ARRAY'); arr.use_relative_offset = False; arr.use_constant_offset = True
    arr.constant_offset_displace = (0, 0, 4.0); arr.count = 1
    plain.parent = None; plain.scale = (SC,) * 3
    pivot = bpy.data.objects.new('PlainPivot', None); sc.collection.objects.link(pivot)
    pivot.location = (0, TY, SLAB_TOP)
    plain.parent = pivot; plain.location = (0, 0, 0)
    pmats = []
    for i, m in enumerate(list(plain.data.materials)):
        mc = m.copy(); mc.name = 'Plain_' + m.name; plain.data.materials[i] = mc; pmats.append(mc)
    return dict(ms=ms, root=root, plain=plain, arr=arr, pivot=pivot, led=led, glass=glass, pmats=pmats)


def floors_for(h):
    return max(1, int(round(h / (4 * SC))))


def animate_tower(T, S):
    plain, arr, pivot = T['plain'], T['arr'], T['pivot']
    # floor counts: beat 2 short tower (6 slices ~66 m)
    cnt = [(0, 0), (B['b2'] - 0.05, 0), (B['b2'] + 0.05, 2), (B['b2'] + 0.3, 4), (B['b2'] + 0.55, 6),
           (B['b8'] + 0.2, 6), (B['b8'] + 1.6, 15), (B['b9'] + 0.4, 15), (B['b10'] - 0.2, 55),
           (B['b10'] + 1.2, 72)]
    for t, c in cnt:
        arr.count = max(1, c); arr.keyframe_insert('count', frame=F(t))
    for fc in plain.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    vis([plain], [(B['b2'], B['b11'] + 1.9)])
    # sinking (beat 2) / lift + set down (beat 3) / sway (beat 10)
    z0 = SLAB_TOP - (HOLE_D + SLAB_TOP)   # on the hole floor (-18) before the slab exists
    zf = -HOLE_D
    key(pivot, 'location', [(B['b2'], Vector((0, TY, zf))), (B['b2'] + 0.9, Vector((0, TY, zf))),
                            (B['b3'] - 0.2, Vector((0, TY, zf - 4.5))), (B['b3'] + 0.35, Vector((0, TY, zf - 4.5))),
                            (B['b3'] + 0.9, Vector((0, TY, 40))), (B['b3'] + 2.5, Vector((0, TY, 40))),
                            (B['b3'] + 3.0, Vector((0, TY, SLAB_TOP)))])
    key(pivot, 'rotation_euler', [(B['b2'] + 0.9, Vector((0, 0, 0))), (B['b3'] - 0.2, Vector((0, math.radians(-4), 0))),
                                  (B['b3'] + 0.35, Vector((0, math.radians(-4), 0))), (B['b3'] + 0.9, Vector((0, 0, 0))),
                                  (B['wind'] - 0.1, Vector((0, 0, 0))), (B['wind'] + 0.35, Vector((0, math.radians(1.6), 0))),
                                  (B['wind'] + 0.8, Vector((0, math.radians(-1.2), 0))), (B['wind'] + 1.2, Vector((0, math.radians(1.0), 0))),
                                  (B['b11'] + 0.1, Vector((0, math.radians(-0.4), 0))), (B['b11'] + 0.6, Vector((0, 0, 0)))])
    # reshape (beat 11): plain hidden below Zr, real model visible below Zr
    zr_pairs = [(0, -100), (B['b11'] + 0.15, -100), (B['b11'] + 1.8, 860)]
    for m in T['pmats']:
        v = world_z_clip(m, 'Reshape', keep_below=False)   # plain: transparent BELOW value
        keyval(v.outputs[0], zr_pairs)
    real_pairs = [(0, 900), (1.6, 900), (1.65, -100)] + zr_pairs[1:]
    for m in (T['led'], T['glass']):
        v = world_z_clip(m, 'Reshape', keep_below=True)    # real: transparent ABOVE value
        keyval(v.outputs[0], real_pairs)
        v2 = world_z_clip(m, 'SpireCut', keep_below=True)  # hide the model's own spire (after the opening)
        keyval(v2.outputs[0], [(0, 900), (1.6, 900), (1.65, ZSPIRE)])
        # opening fade (dissolve as the camera reaches the ground)
        nt = m.node_tree; N = nt.nodes; L = nt.links; out = N['Material Output']
        sh = out.inputs['Surface'].links[0].from_socket
        fv = N.new('ShaderNodeValue'); fv.name = 'Fade'
        tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
        L.new(fv.outputs[0], mx.inputs['Fac']); L.new(sh, mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs['Surface'])
        keyval(fv.outputs[0], [(0, 0.0), (1.15, 0.0), (1.45, 1.0), (1.6, 1.0), (1.65, 0.0)])
        # step glow: soft white/light-blue rim glow just below the reshape front, fades ~0.6 s behind it
        b = N['Principled BSDF']; rv = N['Reshape']
        geo = N.new('ShaderNodeNewGeometry'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sp.inputs['Vector'])
        sub = N.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; L.new(rv.outputs[0], sub.inputs[0]); L.new(sp.outputs['Z'], sub.inputs[1])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0; mr.inputs['From Max'].default_value = 330
        mr.inputs['To Min'].default_value = 1; mr.inputs['To Max'].default_value = 0; L.new(sub.outputs[0], mr.inputs['Value'])
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
        m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; L.new(mr.outputs['Result'], m1.inputs[0]); L.new(lw.outputs['Facing'], m1.inputs[1])
        gv = N.new('ShaderNodeValue'); gv.name = 'GlowOn'
        m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(m1.outputs[0], m2.inputs[0]); L.new(gv.outputs[0], m2.inputs[1])
        L.new(m2.outputs[0], b.inputs['Emission Strength'])
        b.inputs['Emission Color'].default_value = (0.75, 0.88, 1.0, 1)
        keyval(gv.outputs[0], [(0, 0.0), (B['b11'] + 0.1, 0.0), (B['b11'] + 0.3, 7.0), (B['b11'] + 2.2, 7.0), (B['b11'] + 2.6, 0.0)])
    vis(T['ms'], [(0, 1.6), (B['b11'], B['end'] + 1)])
    # mirror glass (beat 13): base colour / metallic / roughness bottom->top by a stepped threshold
    g = T['glass']; nt = g.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs['Vector'])
    snap = N.new('ShaderNodeMath'); snap.operation = 'SNAP'; snap.inputs[1].default_value = 11.0
    L.new(sep.outputs['Z'], snap.inputs[0])
    mv = N.new('ShaderNodeValue'); mv.name = 'Mirror'
    lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; L.new(snap.outputs[0], lt.inputs[0]); L.new(mv.outputs[0], lt.inputs[1])
    keyval(mv.outputs[0], [(0, -100), (B['b13'] + 0.1, -100), (B['glass'], 860)])
    for k, a, c in [('Base Color', (0.10, 0.16, 0.24, 1), (0.30, 0.45, 0.68, 1))]:
        mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; L.new(lt.outputs[0], mix.inputs['Factor'])
        mix.inputs['A'].default_value = a; mix.inputs['B'].default_value = c; L.new(mix.outputs['Result'], b.inputs[k])
    for k, a, c in [('Metallic', 0.1, 0.5), ('Roughness', 0.15, 0.1)]:
        mr = N.new('ShaderNodeMapRange'); L.new(lt.outputs[0], mr.inputs['Value'])
        mr.inputs['To Min'].default_value = a; mr.inputs['To Max'].default_value = c; L.new(mr.outputs['Result'], b.inputs[k])


# ------------------------------------------------------------------ foundation
def build_foundation(S):
    conc = mat('Concrete', (0.55, 0.55, 0.53), 0.8)
    nt = conc.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 8
    L.new(geo.outputs['Position'], nz.inputs['Vector'])
    # Damage (salt) inside the water band, Fresh (dense) after, Cracks
    dmg = N.new('ShaderNodeValue'); dmg.name = 'Damage'
    fresh = N.new('ShaderNodeValue'); fresh.name = 'Fresh'
    crk = N.new('ShaderNodeValue'); crk.name = 'Cracks'
    band = N.new('ShaderNodeMapRange'); band.inputs['From Min'].default_value = -47; band.inputs['From Max'].default_value = -26
    L.new(sep.outputs['Z'], band.inputs['Value'])
    pp = N.new('ShaderNodeMath'); pp.operation = 'PINGPONG'; pp.inputs[1].default_value = 0.5; L.new(band.outputs['Result'], pp.inputs[0])
    inb = N.new('ShaderNodeMath'); inb.operation = 'GREATER_THAN'; inb.inputs[1].default_value = 0.05; L.new(pp.outputs[0], inb.inputs[0])
    blot = N.new('ShaderNodeMath'); blot.operation = 'GREATER_THAN'; blot.inputs[1].default_value = 0.47; L.new(nz.outputs['Fac'], blot.inputs[0])
    d1 = N.new('ShaderNodeMath'); d1.operation = 'MULTIPLY'; L.new(inb.outputs[0], d1.inputs[0]); L.new(dmg.outputs[0], d1.inputs[1])
    d2 = N.new('ShaderNodeMath'); d2.operation = 'MULTIPLY'; L.new(d1.outputs[0], d2.inputs[0]); L.new(blot.outputs[0], d2.inputs[1])
    vor = N.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE'; vor.inputs['Scale'].default_value = 0.35
    L.new(geo.outputs['Position'], vor.inputs['Vector'])
    cl = N.new('ShaderNodeMath'); cl.operation = 'LESS_THAN'; cl.inputs[1].default_value = 0.035; L.new(vor.outputs['Distance'], cl.inputs[0])
    top = N.new('ShaderNodeMath'); top.operation = 'GREATER_THAN'; top.inputs[1].default_value = -24; L.new(sep.outputs['Z'], top.inputs[0])
    c1 = N.new('ShaderNodeMath'); c1.operation = 'MULTIPLY'; L.new(cl.outputs[0], c1.inputs[0]); L.new(top.outputs[0], c1.inputs[1])
    c2 = N.new('ShaderNodeMath'); c2.operation = 'MULTIPLY'; L.new(c1.outputs[0], c2.inputs[0]); L.new(crk.outputs[0], c2.inputs[1])
    base = N.new('ShaderNodeMix'); base.data_type = 'RGBA'; L.new(fresh.outputs[0], base.inputs['Factor'])
    base.inputs['A'].default_value = (0.55, 0.55, 0.53, 1); base.inputs['B'].default_value = (0.66, 0.67, 0.68, 1)
    m1 = N.new('ShaderNodeMix'); m1.data_type = 'RGBA'; L.new(d2.outputs[0], m1.inputs['Factor'])
    L.new(base.outputs['Result'], m1.inputs['A']); m1.inputs['B'].default_value = (0.22, 0.25, 0.20, 1)
    m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; L.new(c2.outputs[0], m2.inputs['Factor'])
    L.new(m1.outputs['Result'], m2.inputs['A']); m2.inputs['B'].default_value = (0.26, 0.24, 0.22, 1)
    L.new(m2.outputs['Result'], b.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); L.new(fresh.outputs[0], rr.inputs['Value']); rr.inputs['To Min'].default_value = 0.85; rr.inputs['To Max'].default_value = 0.3
    L.new(rr.outputs['Result'], b.inputs['Roughness'])
    bh = N.new('ShaderNodeMath'); bh.operation = 'MULTIPLY_ADD'; L.new(d2.outputs[0], bh.inputs[0]); bh.inputs[1].default_value = -0.6
    L.new(nz.outputs['Fac'], bh.inputs[2])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.4
    L.new(bh.outputs[0], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    keyval(dmg.outputs[0], [(0, 0), (B['b4'] + 0.3, 0), (B['b4'] + 1.6, 1), (B['b5'] + 0.1, 1), (B['b5'] + 0.8, 0)])
    keyval(fresh.outputs[0], [(0, 0), (B['b5'] + 0.1, 0), (B['b5'] + 0.8, 1)])
    keyval(crk.outputs[0], [(0, 0), (B['b6'] + 0.5, 0), (B['b6'] + 0.55, 1), (B['b7'] + 0.9, 1), (B['b7'] + 0.95, 0)])
    # crack growth: threshold animated
    keyval(cl.inputs[1], [(0, 0.0), (B['b6'] + 0.5, 0.0), (B['b6'] + 1.6, 0.03), (B['b7'] + 0.6, 0.03), (B['b7'] + 1.2, 0.0)])
    # pillars: front row on the cut face (half in front of the face, sectioned look)
    pillars = []
    xs = np.linspace(-80, 80, 17)
    for i, x in enumerate(xs):
        p = cyl(f'Pillar{i}', 0.75, -68, -HOLE_D, float(x), 0.0, conc, 40)
        p.data.transform(Matrix.Translation((0, 0, 0)))
        pillars.append(p)
        t0 = B['b3'] + 0.25 + i * 0.09
        zf = p.location.z
        key(p, 'location', [(t0, Vector((x, 0, zf + 60))), (t0 + 0.45, Vector((x, 0, zf)))])
        for fc in p.animation_data.action.fcurves:
            fc.keyframe_points[0].interpolation = 'QUAD'; fc.keyframe_points[0].easing = 'EASE_IN'
        vis([p], [(t0, B['b8'] + 0.6)])   # covered by the cut-face view afterwards
    # slab pours over the tops (beat 3 end)
    slab = box('Slab', -HOLE_X + 0.5, HOLE_X - 0.5, -0.0, HOLE_Y - 0.5, -HOLE_D, SLAB_TOP, conc, 0.08)
    slab.data.transform(Matrix.Translation((0, 0, 0.5))); slab.location.z = -HOLE_D
    key(slab, 'scale', [(B['b3'] + 1.9, Vector((slab.scale.x, slab.scale.y, 0.001))), (B['b3'] + 2.45, Vector((slab.scale.x, slab.scale.y, -(HOLE_D - abs(SLAB_TOP)) * -1)))])
    slab.location.z = -HOLE_D
    vis([slab], [(B['b3'] + 1.9, B['end'] + 1)])
    # groundwater: animated value on the ground material
    wv = S['gm'].node_tree.nodes['Water']
    keyval(wv.outputs[0], [(0, 0), (B['b4'] - 0.05, 0), (B['b4'] + 0.9, 1), (B['b6'], 1), (B['b6'] + 0.6, 0)])
    return dict(conc=conc, pillars=pillars, slab=slab)


# ------------------------------------------------------------------ props: chute, ice, pumps, pipe, wind, spire, oven
def build_props(S, T, Fd):
    sc = bpy.context.scene
    steel = mat('Steel', (0.55, 0.56, 0.58), 0.35, 0.9)
    orange = mat('PumpPaint', (0.85, 0.32, 0.05), 0.4)
    yellow = mat('MachineYellow', (0.95, 0.68, 0.06), 0.4)
    rubber = mat('Rubber', (0.02, 0.02, 0.02), 0.7)
    wet = mat('WetConcrete', (0.42, 0.42, 0.40), 0.25)
    ice = mat('Ice', (0.85, 0.95, 1.0), 0.05)
    ib = ice.node_tree.nodes['Principled BSDF']; ib.inputs['Transmission Weight'].default_value = 0.85; ib.inputs['IOR'].default_value = 1.31
    out = {}
    # ---- chute (beat 7): stand at the hole's left edge, chute angled down into the hole
    t0, t1 = B['b7'], B['b8'] + 0.1
    ch = []
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.6, depth=9, location=(0, 0, 0))
    c = bpy.context.object; c.name = 'Chute'
    bm = bmesh.new(); bm.from_mesh(c.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.05], context='VERTS'); bm.to_mesh(c.data); bm.free()
    sol = c.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.05
    c.data.materials.append(steel)
    c.rotation_euler = (0, math.radians(90 - 28), 0); c.rotation_euler.rotate_axis('X', math.radians(180))
    c.location = (-HOLE_X + 2.5, 6, 2.5)
    ch.append(c)
    for dx in (-4.2, -0.8):
        for dy in (4.6, 7.4):
            ch.append(cyl('ChuteLeg', 0.08, 0, 4.6 + (0 if dx < -2 else -1.6), -HOLE_X - 2.5 + dx + 2.8, dy, steel, 12))
    hopper = cyl('Hopper', 1.6, 4.2, 6.0, -HOLE_X - 3.6, 6, yellow, 32, r2=2.4)
    ch.append(hopper)
    lip = Vector((-HOLE_X + 2.5 + 4.5 * math.cos(math.radians(28)), 6, 2.5 - 4.5 * math.sin(math.radians(28))))
    stream = cyl('PourStream', 0.45, SLAB_TOP, lip.z, lip.x + 0.6, 6, wet, 24, r2=0.35)
    ch.append(stream)
    vis(ch, [(t0, t1)])
    key(stream, 'scale', [(t0 + 0.2, Vector((1, 1, 0.01))), (t0 + 0.6, Vector((1, 1, 1)))])
    # ice cubes tumbling down the chute into the stream
    cubes = []
    rng = np.random.default_rng(3)
    for i in range(9):
        bpy.ops.mesh.primitive_cube_add(size=0.35)
        q = bpy.context.object; q.name = f'Ice{i}'; q.data.materials.append(ice)
        bv = q.modifiers.new('b', 'BEVEL'); bv.width = 0.06; bv.segments = 3
        ts = B['ice'] + i * 0.11
        p0 = Vector((-HOLE_X - 1.5, 6 + rng.uniform(-0.2, 0.2), 3.0))
        p1 = lip + Vector((0, rng.uniform(-0.2, 0.2), 0.3))
        p2 = Vector((lip.x + 0.6 + rng.uniform(-0.3, 0.3), 6 + rng.uniform(-0.3, 0.3), SLAB_TOP + 0.2))
        key(q, 'location', [(ts, p0), (ts + 0.35, p1), (ts + 0.8, p2)])
        key(q, 'rotation_euler', [(ts, Vector((0, 0, 0))), (ts + 0.8, Vector(rng.uniform(-6, 6, 3)))])
        vis([q], [(ts, ts + 0.8)])
        cubes.append(q)
    # ---- pumps on the surface left of the hole
    def pump(name, x, s, paint):
        objs = []
        y = 7.0
        objs.append(box(name + 'Chassis', x - 3.2 * s, x + 3.2 * s, y - 1.1 * s, y + 1.1 * s, 0.75 * s, 1.0 * s, steel, 0.03))
        objs.append(box(name + 'Body', x - 2.9 * s, x + 1.2 * s, y - 1.0 * s, y + 1.0 * s, 1.0 * s, 2.5 * s, paint, 0.08 * s))
        objs.append(box(name + 'Grille', x - 2.95 * s, x - 2.9 * s, y - 0.8 * s, y + 0.8 * s, 1.3 * s, 2.2 * s, rubber, 0.0))
        for k in range(6):
            objs.append(box(name + f'Slat{k}', x - 2.98 * s, x - 2.9 * s, y - 0.8 * s, y + 0.8 * s,
                            (1.36 + k * 0.14) * s, (1.40 + k * 0.14) * s, steel))
        hop = cyl(name + 'Hopper', 0.9 * s, 1.0 * s, 2.3 * s, x + 2.2 * s, y, paint, 32, r2=1.4 * s); objs.append(hop)
        objs.append(cyl(name + 'Valve', 0.28 * s, 2.3 * s, 2.9 * s, x + 1.5 * s, y, steel, 24))
        for wx in (-1.9, 1.9):
            for wy in (-1.2, 1.2):
                bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.5 * s, depth=0.35 * s,
                                                    location=(x + wx * s, y + wy * s, 0.5 * s), rotation=(math.pi / 2, 0, 0))
                wh = bpy.context.object; wh.data.materials.append(rubber); objs.append(wh)
                for p in wh.data.polygons: p.use_smooth = True
                bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.25 * s, depth=0.37 * s,
                                                    location=(x + wx * s, y + wy * s, 0.5 * s), rotation=(math.pi / 2, 0, 0))
                hb = bpy.context.object; hb.data.materials.append(steel); objs.append(hb)
        # tow bar + legs
        objs.append(box(name + 'Tow', x + 3.2 * s, x + 4.6 * s, y - 0.08 * s, y + 0.08 * s, 0.8 * s, 0.9 * s, steel))
        objs.append(cyl(name + 'Jack', 0.07 * s, 0, 0.85 * s, x + 4.4 * s, y, steel, 12))
        return objs, Vector((x + 1.5 * s, y, 2.9 * s))
    p1, out1 = pump('Pump1', -HOLE_X - 14, 1.0, yellow)
    p2, out2 = pump('Pump2', -HOLE_X - 22, 2.0, orange)
    # vertical run on the tower's left wing tip
    xs, ys = -45.6 - 1.4, TY - 11.0 * SC * 0.0 + 1.0
    # find the plain tower's left-most point
    me = T['plain'].data
    co = np.array([v.co[:] for v in me.vertices]); i = int(np.argmin(co[:, 0]))
    xs = float(co[i, 0] * SC) - 1.4; ys = float(TY + co[i, 1] * SC)
    global PIPE
    PIPE = (xs, ys)
    def hose(name, start, r, ztop, m_out):
        objs = []
        z = start.z
        objs.append(cyl(name + 'Up0', r, z, z + 1.5, start.x, start.y, m_out, 20))
        objs.append(box(name + 'Run', start.x, xs, start.y - r, start.y + r, z + 1.5 - r, z + 1.5 + r, m_out))
        objs.append(box(name + 'Over', xs - r, xs + r, start.y, ys, z + 1.5 - r, z + 1.5 + r, m_out))
        v = cyl(name + 'Up', r, z + 1.5, ztop, xs, ys, m_out, 20); objs.append(v)
        # clamps every 8 m
        for zz in np.arange(z + 6, ztop, 8.0):
            objs.append(box(name + 'Clamp', xs - r - 0.15, xs + 1.45, ys - r - 0.1, ys + r + 0.1, zz, zz + 0.3, steel))
        return objs, v
    hosem = mat('Hose', (0.55, 0.22, 0.06), 0.5)
    h1, v1 = hose('Hose1', out1, 0.35, 0.5 * 15 * 4 * SC, hosem)
    vis(p1 + h1, [(B['b8'], B['b9'] + 0.5)])
    # concrete inside hose 1: a slug rising on the camera side (cut-open look)
    fill1 = cyl('Fill1', 0.37, 3.0, 0.5 * 15 * 4 * SC, xs, ys - 0.05, wet, 20)
    fill1.data.transform(Matrix.Translation((0, 0, -fill1.location.z + 3.0))); fill1.location.z = 0
    fill1.location = (xs, ys - 0.12, 0); fill1.data.transform(Matrix.Translation((-xs, -ys + 0.05, 0)))
    key(fill1, 'scale', [(B['b8'] + 1.0, Vector((1.02, 1.02, 0.02))), (B['pump'] - 0.05, Vector((1.02, 1.02, 1.0)))])
    vis([fill1], [(B['b8'] + 1.0, B['b9'] + 0.5)])
    # spurt: blobs out of the hose end, straight down into a hopper on the slab
    hz = 0.5 * 15 * 4 * SC
    bin_ = cyl('CatchHopper', 2.2, SLAB_TOP, SLAB_TOP + 2.4, xs - 3.2, ys, yellow, 32, r2=3.0)
    vis([bin_], [(B['b8'], B['b9'] + 0.5)])
    blobs = []
    for i in range(10):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.45 - 0.02 * i, segments=16, ring_count=8)
        bl = bpy.context.object; bl.data.materials.append(wet); bl.scale.z = 1.4
        ts = B['pump'] + i * 0.08
        key(bl, 'location', [(ts, Vector((xs, ys, hz + 0.6))), (ts + 0.25, Vector((xs - 3.0, ys, hz - 2))),
                             (ts + 1.25, Vector((xs - 3.2, ys, SLAB_TOP + 1.8)))])
        for fc in bl.animation_data.action.fcurves:
            fc.keyframe_points[1].interpolation = 'QUAD'; fc.keyframe_points[1].easing = 'EASE_IN'
        vis([bl], [(ts, ts + 1.25)])
        blobs.append(bl)
    # big pump pipe, grows with the tower (beat 9)
    h2, v2 = hose('Pipe2', out2, 0.6, 15 * 4 * SC, steel)
    top_pairs = [(B['b9'] + 0.4, 15 * 4 * SC), (B['b10'] - 0.2, 55 * 4 * SC)]
    v2.data.transform(Matrix.Translation((0, 0, -v2.location.z + out2.z + 1.5))); v2.location.z = out2.z + 1.5
    h0 = 15 * 4 * SC - (out2.z + 1.5)
    v2.data.transform(Matrix.Scale(1.0 / h0, 4, (0, 0, 1)))
    for t, ztop in top_pairs:
        v2.scale.z = ztop - (out2.z + 1.5); v2.keyframe_insert('scale', index=2, frame=F(t))
    vis(p2 + h2, [(B['b9'], B['b10'] + 1.2)])
    fill2 = cyl('Fill2', 0.62, 0.0, 1.0, xs, ys - 0.15, wet, 20)
    fill2.data.transform(Matrix.Translation((0, 0, -fill2.location.z + 0.5))); fill2.location.z = out2.z + 1.5
    for t, sz in [(B['b9'] + 0.3, 0.01), (B['b9'] + 1.3, 15 * 4 * SC - out2.z - 1.5), (B['b10'] - 0.2, 55 * 4 * SC - out2.z - 1.5)]:
        fill2.scale.z = sz; fill2.keyframe_insert('scale', index=2, frame=F(t))
    vis([fill2], [(B['b9'] + 0.3, B['b10'] + 1.2)])
    # ---- wind streaks (beat 10-11)
    wm = mat('Wind', (1, 1, 1), 0.5, emit=(1, 1, 1), estr=2.0)
    streaks = []
    for i in range(9):
        cu = bpy.data.curves.new(f'Wind{i}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.9; cu.bevel_resolution = 2
        sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
        zz = 330 + i * 55; L = 160
        for k, (dx, dz) in enumerate([(0, 0), (L * 0.5, 9), (L, 0)]):
            bp = sp.bezier_points[k]; bp.co = (dx, 0, dz); bp.handle_left_type = bp.handle_right_type = 'AUTO'
        o = bpy.data.objects.new(f'Wind{i}', cu); sc.collection.objects.link(o); cu.materials.append(wm)
        ts = B['wind'] - 0.2 + i * 0.12
        key(o, 'location', [(ts, Vector((-420, TY - 70, zz))), (ts + 1.4, Vector((-60, TY - 70, zz))),
                            (B['b11'] + 0.4 + 0.1 * i, Vector((-60, TY - 70, zz))), (B['b11'] + 1.9, Vector((260, TY - 70, zz + 30 * (1 if i % 2 else -1))))])
        key(o, 'scale', [(B['b11'] + 0.4 + 0.1 * i, Vector((1, 1, 1))), (B['b11'] + 1.9, Vector((0.25, 1, 1)))])
        vis([o], [(ts, B['b11'] + 1.9)])
        streaks.append(o)
    out.update(steel=steel, wet=wet)
    return out


def build_spire(S, T):
    steel = bpy.data.materials['Steel']
    root = T['root']
    # telescoping spire: 4 sections, start inside the top, pushed up one by one (beat 14)
    ztop = 828 + SLAB_TOP - 0.98 * SC
    secs = []
    L = (ztop - ZSPIRE) / 4
    r0 = 2.2
    for i in range(4):
        r1 = r0 * (1 - 0.22 * (i + 1)); rb = r0 * (1 - 0.22 * i)
        c = cyl(f'Spire{i}', rb, 0, L + 3, 0, TY, steel, 24, r2=r1)
        c.data.transform(Matrix.Translation((0, 0, (L + 3) / 2)))
        secs.append(c)
    for i, c in enumerate(secs):
        z = ZSPIRE - L
        pairs = [(0, z)]
        for k in range(4):
            t0 = B['spire'] - 0.25 + k * 0.8
            if i >= k:
                pairs.append((t0, z)); z += L; pairs.append((t0 + 0.55, z))
        key(c, 'location', [(t, Vector((0, TY, v))) for t, v in pairs])
    # cut-open top: a dark slot in the tower top on the camera side (beat 14), shows the spire inside
    vis(secs, [(B['b11'], B['end'] + 1)])
    return secs


def build_oven(S, T):
    """cut-open floor at ZOVEN: a box cutter removes the facade there; a room fills it."""
    sc = bpy.context.scene
    # facade y at x=0, z=ZOVEN: ray from the camera side
    dg = bpy.context.evaluated_depsgraph_get()
    hit = sc.ray_cast(dg, Vector((0, -500, ZOVEN + 2)), Vector((0, 1, 0)))
    yf = hit[1].y if hit[0] else TY - 15
    W, H, Dp = 16.0, 4.6, 7.0
    cutter = box('OvenCutter', -W / 2, W / 2, yf - 6, yf + Dp, ZOVEN - 0.4, ZOVEN + H + 0.4)
    cutter.display_type = 'WIRE'; cutter.hide_render = True
    for o in T['ms']:
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if min(v.z for v in bb) < ZOVEN + H and max(v.z for v in bb) > ZOVEN:
            m = o.modifiers.new('oven', 'BOOLEAN'); m.object = cutter; m.solver = 'FAST'
            for fr, on in ((0, False), (F(B['b12'] - 0.7), True), (F(B['b14'] - 0.3), False)):
                m.show_render = on; m.show_viewport = on
                m.keyframe_insert('show_render', frame=fr); m.keyframe_insert('show_viewport', frame=fr)
    key(cutter, 'location', [(0, Vector((0, -3000, 0)) + cutter.location), (B['b12'] - 0.6, cutter.location.copy() + Vector((0, -3000, 0)))], interp='CONSTANT')
    loc = cutter.location.copy() + Vector((0, 3000, 0)) if False else None
    cutter.location = Vector((0, (yf - 6 + yf + Dp) / 2, ZOVEN + H / 2)); base = cutter.location.copy()
    cutter.animation_data_clear()
    cutter.location = base + Vector((0, -3000, 0)); cutter.keyframe_insert('location', frame=0)
    cutter.location = base; cutter.keyframe_insert('location', frame=F(B['b12'] - 0.7))
    cutter.location = base + Vector((0, -3000, 0)); cutter.keyframe_insert('location', frame=F(B['b14'] - 0.3))
    for fc in cutter.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    slabm = mat('FloorSlab', (0.6, 0.6, 0.58), 0.7)
    wall = mat('OfficeWall', (0.82, 0.80, 0.76), 0.8)
    room = [box('OvenFloor', -W / 2, W / 2, yf - 0.3, yf + Dp, ZOVEN - 0.4, ZOVEN, slabm),
            box('OvenCeil', -W / 2, W / 2, yf - 0.3, yf + Dp, ZOVEN + H, ZOVEN + H + 0.4, slabm),
            box('OvenBack', -W / 2, W / 2, yf + Dp, yf + Dp + 0.3, ZOVEN, ZOVEN + H, wall),
            box('OvenL', -W / 2 - 0.3, -W / 2, yf - 0.3, yf + Dp, ZOVEN - 0.4, ZOVEN + H + 0.4, slabm),
            box('OvenR', W / 2, W / 2 + 0.3, yf - 0.3, yf + Dp, ZOVEN - 0.4, ZOVEN + H + 0.4, slabm)]
    # hot light
    hl = bpy.data.lights.new('OvenLight', 'AREA'); hl.size = 10; hl.color = (1.0, 0.42, 0.12)
    ho = bpy.data.objects.new('OvenLight', hl); sc.collection.objects.link(ho)
    ho.location = (0, yf + Dp / 2, ZOVEN + H - 0.2)
    for t, e in [(0, 0), (B['b12'], 0), (B['b12'] + 0.5, 9000), (B['b13'] + 0.6, 9000), (B['b13'] + 1.6, 1500)]:
        hl.energy = e; hl.keyframe_insert('energy', frame=F(t))
    for t, c in [(B['b13'] + 0.6, (1.0, 0.42, 0.12)), (B['b13'] + 1.6, (1.0, 0.95, 0.9))]:
        hl.color = c; hl.keyframe_insert('color', frame=F(t))
    vis(room + [ho], [(B['b12'] - 0.7, B['b14'] - 0.3)])
    return dict(yf=yf, room=room, W=W, D=Dp, H=H)


def ghost_tower(T):
    """pale see-through outline of the tower (beat 1)"""
    gm = bpy.data.materials.new('Ghost'); gm.use_nodes = True
    N = gm.node_tree.nodes; L = gm.node_tree.links
    out = N['Material Output']; N.remove(N['Principled BSDF'])
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.85, 0.93, 1, 1); em.inputs['Strength'].default_value = 1.4
    tr = N.new('ShaderNodeBsdfTransparent'); mix = N.new('ShaderNodeMixShader')
    fr = N.new('ShaderNodeLayerWeight'); fr.inputs['Blend'].default_value = 0.3
    a = N.new('ShaderNodeValue'); a.name = 'GhostA'
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    L.new(fr.outputs['Facing'], mul.inputs[0]); L.new(a.outputs[0], mul.inputs[1])
    L.new(mul.outputs[0], mix.inputs['Fac']); L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs['Surface'])
    keyval(a.outputs[0], [(0, 0.6), (1.0, 0.6), (1.6, 0.0)])
    ghosts = []
    for o in T['ms']:
        g = o.copy(); g.data = o.data; g.name = 'Ghost_' + o.name
        g.animation_data_clear()            # own visibility keys (do not share the real tower's action)
        bpy.context.scene.collection.objects.link(g)
        g.material_slots[0].link = 'OBJECT'; g.material_slots[0].material = gm
        g.modifiers.clear()
        ghosts.append(g)
    vis(ghosts, [(0, B['b2'] + 0.35)])
    return ghosts


# ------------------------------------------------------------------ light changes
def animate_light(S):
    sky, bg, sun, sl = S['sky'], S['bg'], S['sun'], S['sl']
    day = dict(sky=0.45, sun=2.4, col=(1, 0.96, 0.9), el=50)
    pts = [(0, day), (B['b6'] - 0.1, day),
           (B['b6'] + 0.5, dict(sky=0.55, sun=3.4, col=(1, 0.93, 0.8), el=72)),       # harsh midday
           (B['b7'] - 0.05, dict(sky=0.55, sun=3.4, col=(1, 0.93, 0.8), el=72)),
           (B['b7'] + 0.5, dict(sky=0.03, sun=0.6, col=(0.55, 0.68, 1.0), el=35)),       # night
           (B['b8'] - 0.05, dict(sky=0.03, sun=0.6, col=(0.55, 0.68, 1.0), el=35)),
           (B['b8'] + 0.5, day), (B['b15'] - 0.05, day),
           (B['b15'] + 0.5, dict(sky=0.3, sun=2.0, col=(1, 0.62, 0.36), el=6)),          # dawn
           (B['end'], dict(sky=0.32, sun=2.1, col=(1, 0.65, 0.38), el=8))]
    for t, d in pts:
        bg.inputs['Strength'].default_value = d['sky']; bg.inputs['Strength'].keyframe_insert('default_value', frame=F(t))
        sl.energy = d['sun']; sl.keyframe_insert('energy', frame=F(t))
        sl.color = d['col']; sl.keyframe_insert('color', frame=F(t))
        sky.sun_elevation = math.radians(max(d['el'], 3)); sky.keyframe_insert('sun_elevation', frame=F(t))
        sun.rotation_euler = (math.radians(90 - d['el']), 0, math.radians(-35)); sun.keyframe_insert('rotation_euler', frame=F(t))
    # warm work lights at night (beat 7)
    sc = bpy.context.scene
    for i, x in enumerate((-70, 0, 70)):
        l = bpy.data.lights.new(f'Work{i}', 'SPOT'); l.color = (1.0, 0.72, 0.4); l.spot_size = math.radians(80)
        o = bpy.data.objects.new(f'Work{i}', l); sc.collection.objects.link(o)
        o.location = (x, -25, 30); o.rotation_euler = (math.radians(50), 0, 0)
        for t, e in [(0, 0), (B['b7'], 0), (B['b7'] + 0.5, 4.0e5), (B['b8'] - 0.05, 4.0e5), (B['b8'] + 0.4, 0)]:
            l.energy = e; l.keyframe_insert('energy', frame=F(t))


# ------------------------------------------------------------------ camera
PITCH = math.radians(13)


def camera(sc, oven):
    cd = bpy.data.cameras.new('Cam'); cd.lens = 30; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
    cd.clip_start = 0.1; cd.clip_end = 20000
    cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    tgt = bpy.data.objects.new('CamTarget', None); sc.collection.objects.link(tgt)
    yo = oven['yf']
    # (time, x, z, dist, roll_deg) ; target on the cut-face plane (y=0) unless noted
    px, py = PIPE
    ztop = 828 + SLAB_TOP - 0.98 * SC
    # (time, x, z, dist, roll_deg[, target_y]) ; target on the cut-face plane (y=0) unless given
    K = [(0.00, 0, 410, 820, 0), (0.3, 0, 395, 790, 0),                  # the real Burj, whole and centred
         (1.40, -55, 10, 160, 0),                                       # straight down it to the sand; it dissolves
         (B['b2'] - 0.05, -70, -4, 110, 0),                             # slow push in: builder digs, hole opens
         (B['b2'] + 0.6, 0, -10, 230, 0),                               # tower centred in the hole
         (B['b3'] - 0.1, 0, -12, 215, 0),                               # side drift (creep)
         (B['b3'] + 1.0, 0, -30, 235, 0), (B['b4'] - 0.15, 0, -38, 240, 0),   # ease down (pillar depth)
         (B['b4'] + 0.85, 0, -40, 55, 0), (B['b5'] - 0.1, 0, -40, 46, 0),     # push in on the centre pillar
         (B['b5'] + 0.9, 0, -36, 150, 0), (B['b6'] - 0.1, 0, -33, 170, 0),    # pull back
         (B['b6'] + 0.85, 0, -17, 52, 0), (B['b7'] - 0.1, 0, -17, 42, 0),     # push in on the cracks
         (B['b7'] + 0.85, 0, -10, 150, 0), (B['b8'] - 0.1, 0, -8, 175, 0),    # pull back on the pour
         (B['b8'] + 0.7, px, 8, 34, 0, py), (B['pump'] - 0.15, px, 76, 34, 0, py),   # close on the pipe, rise with it
         (B['b9'] - 0.1, px, 72, 40, 0, py),                                         # concrete falls short
         (B['b9'] + 0.7, px - 6, 6, 45, 0, py), (B['b9'] + 1.4, px, 150, 55, 0, py),  # down to the big pump, follow the concrete up
         (B['b10'] - 0.25, px, 595, 70, 0, py),                                      # ...all the way to the top
         (B['b10'] + 1.1, 0, 430, 900, 0), (B['wind'] + 0.3, 0, 440, 930, 8), (B['b11'] - 0.1, 0, 430, 900, 6),  # sway + roll
         (B['b11'] + 0.5, 0, 415, 820, 0), (B['b12'] - 0.1, 0, 415, 790, 0),    # WHOLE tower, steps glow
         (B['b12'] + 0.8, 0, ZOVEN + 2.3, 40, 0), (B['b13'] - 0.1, 0, ZOVEN + 2.3, 30, 0),  # creep to the oven floor
         (B['b13'] + 1.0, 0, 380, 560, 0), (B['b14'] - 0.1, 0, 410, 800, 0),   # pull back
         (B['spire'] - 0.1, 0, 610, 330, 0), (B['b15'] - 0.3, 0, 700, 330, 0),     # solid tower centred, rise with the spire tip
         (B['b15'] + 0.8, 0, 520, 620, 0), (B['end'], 0, 180, 1120, 0), (B['end'] + 1.0, 0, 120, 1350, 0)]
    for k in K:
        t, x, z, d, roll = k[:5]; ty = k[5] if len(k) > 5 else 0.0
        tgt.location = (x, ty, z); tgt.keyframe_insert('location', frame=F(t))
        cam.location = (x, ty - d * math.cos(PITCH), z + d * math.sin(PITCH)); cam.keyframe_insert('location', frame=F(t))
        cam.rotation_euler = (math.pi / 2 - PITCH, math.radians(roll), 0); cam.keyframe_insert('rotation_euler', frame=F(t))
    for fc in cam.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
    return cam


# ------------------------------------------------------------------ builder (helper module)
def add_builder():
    try:
        sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, 'mocap'))
        sys.path.insert(0, os.path.join(REPO, 'walmart_short', 'scripts'))
        import builder
    except Exception as e:
        print('NO BUILDER MODULE', e); return False
    builder.beat_dig((-100.0, 3.0, 0.0), 90.0, F(0), F(B['b2'] + 0.6), F(B['b3'] + 0.5))
    builder.beat_oven((0.0, OVEN['yf'] + 3.4, ZOVEN), 0.0, F(B['b12'] - 0.7), F(B['b14'] - 0.3))
    builder.beat_sad((-100.0, 3.0, 0.0), 0.0, F(B['b15']), F(B['b15'] + 0.2), F(B['sub'] - 0.3), F(B['end']) + 1)
    return True


OVEN = None
PIPE = (-48.0, 40.0)


def build():
    global OVEN
    sc = reset()
    S = build_set(sc)
    T = build_tower(sc)
    animate_tower(T, S)
    Fd = build_foundation(S)
    P = build_props(S, T, Fd)
    build_spire(S, T)
    bpy.context.view_layer.update()
    OVEN = build_oven(S, T)
    animate_light(S)
    camera(sc, OVEN)
    add_builder()
    return sc


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    sc = build()
    if '--save' in argv:
        bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index('--save') + 1])
    if '--still' in argv:
        outd = os.path.join(REPO, 'burj_short', 'stills'); os.makedirs(outd, exist_ok=True)
        sc.render.resolution_percentage = 40; sc.cycles.samples = 6
        ts = [float(x) for x in argv[argv.index('--still') + 1].split(',')]
        for t in ts:
            sc.frame_set(F(t)); sc.render.filepath = os.path.join(outd, f'test_{t:05.2f}.png')
            bpy.ops.render.render(write_still=True)
    if '--render' in argv:
        i = argv.index('--render'); s, e = int(argv[i + 1]), int(argv[i + 2])
        sc.render.resolution_x, sc.render.resolution_y = 540, 960; sc.cycles.samples = 6
        sc.cycles.use_adaptive_sampling = True
        outd = os.path.join(REPO, 'burj_short', 'frames'); os.makedirs(outd, exist_ok=True)
        for f in range(s, e + 1):
            sc.frame_set(f); sc.render.filepath = os.path.join(outd, f'{f:04d}.png')
            bpy.ops.render.render(write_still=True)
