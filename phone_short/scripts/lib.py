"""phone_short helpers: timing, keying, meshes, materials."""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix, Quaternion

FPS = 30
END = 51.4
NF = int(round(END * FPS))          # 1542
PH = os.path.expanduser('~/work/ph')


def F(t):
    return int(round(t * FPS)) + 1


# Whisper word times (PLAN.txt)
T = dict(smart=0.86, so_you=1.78, b2=2.60, chip=2.72, nail=3.66, b3=4.42, billions=5.00, switches=6.16,
         b4=7.04, carve=7.38, light=8.02, thousands=8.84, hair=10.6, b5=10.78, chip2=11.12, hot=11.78,
         b6=13.30, sub=13.60, b7=15.40, copper=15.62, water=16.42, b8=18.92, screen=19.60, shatter=20.52,
         b9=22.40, bathe=22.76, salt=23.92, tough=26.42, b10=26.78, feel=28.12, b11=29.80, grid=29.92,
         wires=30.62, elec=31.90, b12=33.72, battery=34.34, fire=36.02, b13=36.86, plastic=38.34,
         computer=40.72, b14=42.40, blocks=43.20, b15=44.56, cut=44.88, antennas=47.36, b16=48.42,
         smartphone=49.74, end=END)


def ease(u):                      # smootherstep
    u = min(1.0, max(0.0, u)); return u * u * u * (u * (u * 6 - 15) + 10)


def ease_out(u):                  # fast start, soft landing
    u = min(1.0, max(0.0, u)); return 1 - (1 - u) ** 3


def set_interp(idblock, interp='BEZIER', path=None):
    ad = idblock.animation_data
    if not ad or not ad.action: return
    for fc in ad.action.fcurves:
        if path and fc.data_path != path: continue
        for kp in fc.keyframe_points:
            kp.interpolation = interp
            if interp == 'BEZIER':
                kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'


def key(obj, path, pairs, interp='BEZIER'):
    """pairs: [(time_s, value)]"""
    for t, v in pairs:
        setattr(obj, path, v)
        obj.keyframe_insert(path, frame=F(t))
    set_interp(obj, interp, path)


def keyv(sock, pairs, interp='BEZIER'):
    """key a node socket default_value / a Value node output"""
    for t, v in pairs:
        sock.default_value = v
        sock.keyframe_insert('default_value', frame=F(t))
    nt = sock.id_data
    if nt.animation_data and nt.animation_data.action:
        for fc in nt.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = interp
                if interp == 'BEZIER': kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'


def key_frames(obj, frames_mats):
    """bake world matrices per frame: [(frame, Matrix)]"""
    for f, M in frames_mats:
        obj.matrix_world = M
        obj.keyframe_insert('location', frame=f); obj.keyframe_insert('rotation_euler', frame=f)
        obj.keyframe_insert('scale', frame=f)
    set_interp(obj, 'LINEAR')


def vis(objs, ranges):
    """visible (render) only inside [(t0,t1),...]"""
    for o in objs:
        o.hide_render = True; o.keyframe_insert('hide_render', frame=0)
        for t0, t1 in ranges:
            o.hide_render = False; o.keyframe_insert('hide_render', frame=F(t0))
            o.hide_render = True; o.keyframe_insert('hide_render', frame=F(t1) + 1)
        o.hide_viewport = False


def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o


# ------------------------------------------------------------------ meshes
def rrect(w, l, r, n=8):
    """rounded rectangle polygon points (centered at 0)"""
    pts = []
    cs = [(w / 2 - r, l / 2 - r, 0), (-w / 2 + r, l / 2 - r, 90), (-w / 2 + r, -l / 2 + r, 180), (w / 2 - r, -l / 2 + r, 270)]
    for cx, cy, a0 in cs:
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def prism(name, pts, z0, z1, m=None, bevel=0.0, bseg=3, coll=None):
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in pts]
    top = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me), coll)
    if m: me.materials.append(m)
    if bevel:
        bv = o.modifiers.new('bev', 'BEVEL'); bv.width = bevel; bv.segments = bseg
        bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40); bv.harden_normals = False
    smooth_by_angle(o)
    return o


def rbox(name, w, l, h, r, m=None, bevel=0.0, z0=0.0, coll=None, n=6):
    return prism(name, rrect(w, l, r, n), z0, z0 + h, m, bevel, coll=coll)


def smooth_by_angle(o, ang=35):
    for p in o.data.polygons: p.use_smooth = True
    try:
        mod = o.modifiers.new('as', 'NODES')
        o.modifiers.remove(mod)
    except Exception:
        pass
    if hasattr(o.data, 'set_sharp_from_angle'):
        o.data.set_sharp_from_angle(angle=math.radians(ang))


def apply_mods(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


def boolean(o, cutter, op='DIFFERENCE', apply=True):
    md = o.modifiers.new('bool', 'BOOLEAN'); md.object = cutter; md.operation = op; md.solver = 'EXACT'
    if apply:
        apply_mods(o)
    return md


def uv_sphere(name, r, loc=(0, 0, 0), m=None, seg=24, rings=12, coll=None):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = link(bpy.data.objects.new(name, me), coll); o.location = loc
    if m: me.materials.append(m)
    return o


def cylinder(name, r, h, m=None, verts=32, coll=None, caps=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, segments=verts, radius1=r, radius2=r, depth=h)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me), coll)
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    if m: me.materials.append(m)
    return o


# ------------------------------------------------------------------ materials
def mat(name, color, rough=0.5, metal=0.0, emit=None, estr=0.0, coat=0.0, trans=0.0, ior=1.45, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['IOR'].default_value = ior
    b.inputs['Alpha'].default_value = alpha
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = estr
    return m


def node_val(m, name, v=0.0):
    n = m.node_tree.nodes.new('ShaderNodeValue'); n.name = name; n.label = name
    n.outputs[0].default_value = v
    return n


def add_fade(m, val_name='Fade'):
    """mix the surface with Transparent by an animated Value (1 = solid, 0 = gone)"""
    nt = m.node_tree; N = nt.nodes; L = nt.links
    out = N['Material Output']; sh = out.inputs['Surface'].links[0].from_socket
    v = node_val(m, val_name, 1.0)
    tr = N.new('ShaderNodeBsdfTransparent'); mix = N.new('ShaderNodeMixShader')
    L.new(v.outputs[0], mix.inputs['Fac']); L.new(tr.outputs[0], mix.inputs[1]); L.new(sh, mix.inputs[2])
    L.new(mix.outputs[0], out.inputs['Surface'])
    return v


def emission_mat(name, color, strength, alpha=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N['Principled BSDF'])
    e = N.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
    out = N['Material Output']
    if alpha is None:
        L.new(e.outputs[0], out.inputs['Surface'])
    else:
        tr = N.new('ShaderNodeBsdfTransparent'); mix = N.new('ShaderNodeMixShader'); mix.inputs['Fac'].default_value = alpha
        L.new(tr.outputs[0], mix.inputs[1]); L.new(e.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs['Surface'])
    return m


def tex_mat(name, base, scale=1.0, rough_mul=1.0, tint=(1, 1, 1)):
    """Poly Haven texture set (diff/nor_gl/rough jpgs in ~/work/ph)"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])

    def img(suffix, color=True):
        n = N.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(os.path.join(PH, f'{base}_{suffix}.jpg'))
        if not color: n.image.colorspace_settings.name = 'Non-Color'
        L.new(mp.outputs[0], n.inputs['Vector']); return n
    d = img('diff'); r = img('rough', False); nm = img('nor_gl', False)
    if tint != (1, 1, 1):
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
        mx.inputs['B'].default_value = (*tint, 1); L.new(d.outputs['Color'], mx.inputs['A']); L.new(mx.outputs['Result'], b.inputs['Base Color'])
    else:
        L.new(d.outputs['Color'], b.inputs['Base Color'])
    mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = rough_mul
    L.new(r.outputs['Color'], mm.inputs[0]); L.new(mm.outputs[0], b.inputs['Roughness'])
    nmap = N.new('ShaderNodeNormalMap'); L.new(nm.outputs['Color'], nmap.inputs['Color']); L.new(nmap.outputs[0], b.inputs['Normal'])
    return m


def import_gltf(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]
