"""iq30 scenes 3-4: drivable cars. make_drive_car() turns a lowpoly car into: body (with see-through tinted glass
and a dark interior side), 4 wheel objects that spin about their own axle, and for his car a built interior
(bench seat, dashboard, steering column + wheel) - all parented to one root that the animation moves.
Car root frame: nose along -Y at heading 0 (the model's front), origin on the ground at the body centre."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build34 import *        # noqa

CAR_SCALE = 1.7

def _glass_mat():
    m = bpy.data.materials.get('car_glass')
    if m: return m
    m = bpy.data.materials.new('car_glass'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.25, 0.32, 0.35, 1); b.inputs['Roughness'].default_value = 0.05
    b.inputs['Alpha'].default_value = 0.12; b.inputs['Specular IOR Level'].default_value = 0.8
    if hasattr(m, 'surface_render_method'): m.surface_render_method = 'BLENDED'
    m.use_backface_culling = False
    return m

def _dark_inside(m):
    """faces seen from inside the shell (backfacing) render as a dark interior trim instead of the paint."""
    nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].is_linked else None
    geo = nt.nodes.new('ShaderNodeNewGeometry'); mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(geo.outputs['Backfacing'], mix.inputs[0])
    if src: nt.links.new(src, mix.inputs[6])
    else: mix.inputs[6].default_value = b.inputs['Base Color'].default_value
    mix.inputs[7].default_value = (0.09, 0.085, 0.08, 1)
    nt.links.new(mix.outputs[2], b.inputs['Base Color'])

def _islands(bm):
    seen = set(); out = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []
        while st:
            x = st.pop()
            if x.index in seen: continue
            seen.add(x.index); comp.append(x)
            for e in x.link_edges: st.append(e.other_vert(x))
        out.append(comp)
    return out

def make_drive_car(kind, name, color=None, interior=False, scale=CAR_SCALE):
    body = load_car(kind, name + '_body', color); bpy.context.view_layer.update()
    me = body.data
    # 1) glass faces -> transparent tinted glass (windshield, side windows, rear window)
    lo = Vector(np.array([v.co for v in me.vertices]).min(0)); hi = Vector(np.array([v.co for v in me.vertices]).max(0))
    H = hi.z; me.materials.append(_glass_mat()); gi = len(me.materials) - 1
    for p in me.polygons:
        n, c = p.normal, p.center
        if c.z > 0.64 * H and ((n.z > 0.3 and abs(n.y) > 0.3) or (abs(n.x) > 0.6 and lo.y * 0.4 < c.y < hi.y * 0.45)):
            p.material_index = gi
    _dark_inside(me.materials[0])
    # 2) wheels: the 4 small islands touching the ground -> own objects, origin at the axle
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    wheels = []
    for comp in _islands(bm):
        co = np.array([v.co for v in comp])
        if co[:, 2].min() < 0.02 and len(comp) < 120:
            wheels.append(co)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    wobjs = []
    if wheels:
        for k, co in enumerate(wheels):
            cen = Vector(((co[:, 0].min() + co[:, 0].max()) / 2, (co[:, 1].min() + co[:, 1].max()) / 2, (co[:, 2].min() + co[:, 2].max()) / 2))
            bm2 = bmesh.new(); bm2.from_mesh(me); bm2.verts.ensure_lookup_table()
            keep = set()
            for v in bm2.verts:
                if (abs(v.co.x - cen.x) <= (co[:, 0].max() - co[:, 0].min()) / 2 + 1e-4 and abs(v.co.y - cen.y) <= (co[:, 1].max() - co[:, 1].min()) / 2 + 1e-4
                        and v.co.z <= co[:, 2].max() + 1e-4): keep.add(v.index)
            bmesh.ops.delete(bm2, geom=[v for v in bm2.verts if v.index not in keep], context='VERTS')
            bmesh.ops.translate(bm2, vec=-cen, verts=bm2.verts)
            wm = bpy.data.meshes.new('%s_wheel%d' % (name, k)); bm2.to_mesh(wm); bm2.free()
            for m_ in me.materials: wm.materials.append(m_)
            w = bpy.data.objects.new(wm.name, wm); bpy.context.scene.collection.objects.link(w)
            w.location = cen; w.parent = body; w['axle_r'] = float(cen.z); wobjs.append(w)
        # remove the wheel islands from the body
        bmesh.ops.delete(bm, geom=[v for comp in _islands(bm) if len(comp) < 120 and min(x.co.z for x in comp) < 0.02 for v in comp], context='VERTS')
        bm.to_mesh(me); me.update()
    bm.free()
    body.parent = root; body.scale = (scale,) * 3
    parts = [body] + wobjs
    if interior: parts += build_interior(root, body, scale)
    root['scale'] = scale
    return {'root': root, 'body': body, 'wheels': wobjs, 'parts': parts, 'scale': scale}

# his car: interior in ROOT space (nose -Y, left-hand drive => driver on +X)
DRIVER_X = 0.44
def build_interior(root, body, s):
    floor = 0.209 / 1.65 * s; roof = 1.372 / 1.65 * s
    seat_m = mat('seat_vinyl', (0.32, 0.12, 0.09), rough=0.5, spec=0.3, img=noise_image('vinyl_tex', (0.32, 0.12, 0.09), 0.03, 16, 41))
    dash_m = mat('dash_black', (0.06, 0.06, 0.065), rough=0.55)
    wheel_m = mat('wheel_black', (0.03, 0.03, 0.03), rough=0.4, spec=0.4)
    chrome = mat('chrome', (0.8, 0.8, 0.82), rough=0.2, spec=0.9)
    out = []
    def add(bm, nm, m_):
        o = obj_from_bm(bm, nm, m_); o.parent = root; out.append(o); return o
    seat_top = floor + 0.27
    # bench seat: cushion + slightly reclined backrest, full width
    bm = build34_box((1.55, 0.55, 0.12), 0.04); bmesh.ops.translate(bm, vec=(0, 0.22, seat_top - 0.06), verts=bm.verts)
    b2 = build34_box((1.55, 0.14, 0.62), 0.05)
    bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-18), 3, 'X'), verts=b2.verts)
    bmesh.ops.translate(b2, vec=(0, 0.56, seat_top + 0.26), verts=b2.verts)
    _merge(bm, b2)
    b3 = build34_box((1.5, 0.5, seat_top - floor - 0.12), 0.02); bmesh.ops.translate(b3, vec=(0, 0.22, floor + (seat_top - floor - 0.12) / 2), verts=b3.verts); _merge(bm, b3)
    add(bm, root.name + '_seat', seat_m)
    # dashboard under the windshield
    bm = build34_box((1.7, 0.38, 0.22), 0.05); bmesh.ops.translate(bm, vec=(0, -0.86, floor + 0.62), verts=bm.verts)
    b2 = build34_box((1.7, 0.1, 0.5), 0.02); bmesh.ops.translate(b2, vec=(0, -1.0, floor + 0.3), verts=b2.verts); _merge(bm, b2)
    add(bm, root.name + '_dash', dash_m)
    # steering column + wheel (rim radius 19 cm, 2.2 cm thick), tilted toward the driver
    hub = Vector((DRIVER_X, -0.12, floor + 0.64)); tilt = math.radians(30)
    R = Matrix.Rotation(-math.pi / 2 + tilt, 3, 'X')            # wheel plane normal -> toward the driver (+Y, up)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=False, segments=28, radius=0.19)
    ring = [v.co.copy() for v in bm.verts]; bm.free(); bm = bmesh.new()
    rings = []
    for k, c in enumerate(ring):
        t = c.normalized(); loopv = []
        for j in range(8):
            a = j / 8 * 2 * math.pi
            off = t * (0.011 * math.cos(a)) + Vector((0, 0, 1)) * (0.011 * math.sin(a))
            loopv.append(bm.verts.new(c + off))
        rings.append(loopv)
    for k in range(len(rings)):
        A_, B_ = rings[k], rings[(k + 1) % len(rings)]
        for j in range(8): bm.faces.new((A_[j], A_[(j + 1) % 8], B_[(j + 1) % 8], B_[j]))
    for ang in (90, 210, 330):                                   # 3 spokes + hub
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.008, radius2=0.008, depth=0.18)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'), verts=g['verts'])
        bmesh.ops.translate(bm, vec=(0.09, 0, 0), verts=g['verts'])
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(ang), 3, 'Z'), verts=g['verts'])
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.04, radius2=0.035, depth=0.04)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=R.to_4x4(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=hub, verts=bm.verts)
    w = add(bm, root.name + '_steer', wheel_m)
    for p in w.data.polygons: p.use_smooth = True
    colm = bmesh.new(); L = 0.62
    g = bmesh.ops.create_cone(colm, cap_ends=True, segments=10, radius1=0.025, radius2=0.03, depth=L)
    bmesh.ops.translate(colm, vec=(0, 0, -L / 2 - 0.02), verts=colm.verts)
    bmesh.ops.rotate(colm, cent=(0, 0, 0), matrix=R.to_4x4(), verts=colm.verts)
    bmesh.ops.translate(colm, vec=hub, verts=colm.verts)
    add(colm, root.name + '_column', chrome)
    root['seat_top'] = seat_top; root['floor'] = floor; root['roof'] = roof; root['hub'] = tuple(hub); root['tilt'] = tilt
    return out

def build34_box(size, bev):
    import build34
    return build34._bev_box(size, bev, 2)

def _merge(bm, other):
    me = bpy.data.meshes.new('tmp'); other.to_mesh(me); other.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)

def wheel_rim_points(root, n=28):
    """world positions on the steering-wheel rim centre line (for hand targets)."""
    hub = Vector(root['hub']); R = Matrix.Rotation(-math.pi / 2 + root['tilt'], 3, 'X'); M = root.matrix_world
    return [M @ (hub + R @ Vector((0.19 * math.cos(a), 0.19 * math.sin(a), 0))) for a in [k / n * 2 * math.pi for k in range(n)]]

def rim_point(root, clock_deg):
    """rim point at a clock angle seen by the driver (0 = top/12 o'clock, +90 = 3 o'clock)."""
    hub = Vector(root['hub']); R = Matrix.Rotation(-math.pi / 2 + root['tilt'], 3, 'X')
    a = math.radians(90 + clock_deg)   # wheel-local: +Y(local) is up after R; driver looks along -Y so +X is the driver's left
    p = Vector((0.19 * math.cos(a), -0.19 * math.sin(a), 0))     # wheel-local -Y = up, +X = driver's left
    return root.matrix_world @ (hub + R @ p)

def drive_path(car, keys, wheel_r=None):
    """keys: [(frame, (x, y), heading_deg)] -> keyframes on the root (Bezier, eased) and wheel spin from the distance."""
    root = car['root']
    for f, (x, y), hd in keys:
        root.location = (x, y, 0); root.rotation_euler = (0, 0, math.radians(hd))
        root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_euler', frame=f)
    spin_wheels(car, keys[0][0], keys[-1][0])

def spin_wheels(car, f0, f1):
    root = car['root']; sc = bpy.context.scene; dist = 0.0; prev = None
    for f in range(f0, f1 + 1):
        sc.frame_set(f); p = root.matrix_world.translation.copy()
        if prev is not None:
            fwd = root.matrix_world.to_3x3() @ Vector((0, -1, 0)); dist += (p - prev).dot(fwd)
        prev = p
        for w in car['wheels']:
            r = w['axle_r'] * car['scale']; w.rotation_euler.x = -dist / max(r, 0.05); w.keyframe_insert('rotation_euler', index=0, frame=f)
