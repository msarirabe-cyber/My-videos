"""Bokito video - effects (no text anywhere).

heart_eyes(eyes, frame_in, frame_out, ...)    glossy red hearts pop in over each eye (0 -> 110% -> 100% in 15 frames,
                                              RESEARCH.md "pop timing"), sized to the iris, 2.5 mm in front of the
                                              cornea, parented to the head bone so they ride with the head; they pop
                                              out (100% -> 110% -> 0 in 8 frames) at frame_out. A gentle wobble keeps them alive.
    eyes: a list of items, each one of
      - (centre, forward)  world eye-ball centre + the direction the face looks (Vectors)
      - an object (its world location = eye centre, forward = -Y of the object)
    or use rb_eyes(rig, body) for the Rocketbox rigs (Yvonne, reporter): finds eye.L / eye.R and the cornea.
heart_stream(p_from, p_to, frame0, frame1, n=5, size=0.045, barrier=None)
                                              a few hearts float from one face toward the other (popping in 7 frames
                                              apart, swaying, rising a little), each shrinking away before it reaches
                                              the other face - or before a barrier plane (point, normal), e.g. the zoo glass.
dream_bubble(image, center, radius, frame_in, frame_hold_end, camera, tail_to=None)
                                              a round cloud-edged bubble (white rim, soft shadow) that always faces the
                                              camera, the image inside; grows in over 5 frames (0 -> 108% -> 100%), holds,
                                              pops out over 4 frames; with tail_to, 3 small round bubbles lead to the head.
water_splash(point, frame, size=1.0, water=None)
                                              a big body landing in water: crown sheet rising round the impact, ~700
                                              droplets thrown up and out (gravity), fine spray, a white foam ring that
                                              spreads and fades, and a slow expanding ripple ring. water = the water object
                                              (droplets die when they fall back into it).
white_flash(frame)                            -> [frame, frame + 1, frame + 2]  (done in post)
check_clear(objs, body, frames)              -> smallest gap (m) between effect meshes and a body, and any frame where
                                              an effect vertex is inside the body (for the 'nothing through anything' scan).
Every function returns the objects it made. All objects go in the collection 'effects'."""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

HEART_RED = (0.50, 0.0, 0.012)


# ------------------------------------------------------------------ helpers
def _coll():
    c = bpy.data.collections.get('effects')
    if not c:
        c = bpy.data.collections.new('effects'); bpy.context.scene.collection.children.link(c)
    return c


def _link(o):
    _coll().objects.link(o); return o


def heart_material():
    m = bpy.data.materials.get('fx_heart')
    if m: return m
    m = bpy.data.materials.new('fx_heart'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*HEART_RED, 1); b.inputs['Roughness'].default_value = 0.28
    b.inputs['Coat Weight'].default_value = 0.5; b.inputs['Coat Roughness'].default_value = 0.08
    b.inputs['Emission Color'].default_value = (*HEART_RED, 1); b.inputs['Emission Strength'].default_value = 0.0
    return m


def heart_mesh(name='fx_heart_mesh'):
    """a puffy, rounded 3D heart, 1 unit wide, front facing -Y (lies in the XZ plane), centred on its middle,
    depth ~0.32 (pillow shaped: thick in the middle, thin round edge)."""
    me = bpy.data.meshes.get(name)
    if me: return me
    N = 96
    pts = []
    for i in range(N):
        t = 2 * math.pi * i / N
        x = 16 * math.sin(t) ** 3
        z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append(Vector((x, z)))
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts)))
    w = hi.x - lo.x; c = (lo + hi) / 2
    pts = [(p - c) / w for p in pts]
    # rings shrinking toward the centre; depth = pillow profile
    R = 10
    bm = bmesh.new(); rings_f = []; rings_b = []
    centre = Vector((0.0, 0.03))
    for r in range(R):
        k = 1 - r / R                          # 1 at the edge
        bulge = math.sqrt(max(0.0, 1 - k * k))  # 0 at the edge, 1 in the middle (round pillow)
        d = 0.02 + 0.14 * bulge
        ring_f, ring_b = [], []
        for p in pts:
            q = centre + (p - centre) * k
            ring_f.append(bm.verts.new((q.x, -d, q.y))); ring_b.append(bm.verts.new((q.x, d, q.y)))
        rings_f.append(ring_f); rings_b.append(ring_b)
    cf = bm.verts.new((centre.x, -0.16, centre.y)); cb = bm.verts.new((centre.x, 0.16, centre.y))
    for i in range(N):
        j = (i + 1) % N
        bm.faces.new([rings_f[0][i], rings_b[0][i], rings_b[0][j], rings_f[0][j]])     # edge band
        for r in range(R - 1):
            bm.faces.new([rings_f[r][i], rings_f[r][j], rings_f[r + 1][j], rings_f[r + 1][i]])
            bm.faces.new([rings_b[r][j], rings_b[r][i], rings_b[r + 1][i], rings_b[r + 1][j]])
        bm.faces.new([rings_f[R - 1][i], rings_f[R - 1][j], cf]); bm.faces.new([rings_b[R - 1][j], rings_b[R - 1][i], cb])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(heart_material())
    return me


def _heart(name, size):
    o = _link(bpy.data.objects.new(name, heart_mesh()))
    m = o.modifiers.new('sub', 'SUBSURF'); m.levels = 1; m.render_levels = 2
    o['size'] = size
    return o


def _key_scale(o, f, s):
    sz = o['size'] * s; o.scale = (sz, sz, sz); o.keyframe_insert('scale', frame=f)


def _pop_in(o, f0, s_end=1.0):
    _key_scale(o, f0 - 1, 0.0); _key_scale(o, f0, 0.0)
    _key_scale(o, f0 + 8, 1.10 * s_end); _key_scale(o, f0 + 15, s_end)


def _pop_out(o, f1, s_from=1.0, frames=8):
    _key_scale(o, f1, s_from); _key_scale(o, f1 + frames * 3 // 8, 1.10 * s_from); _key_scale(o, f1 + frames, 0.0)


def _ease(o):
    if not o.animation_data or not o.animation_data.action: return
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'


def _wobble(o, f0, f1, amp_deg=6.0, period=35, axis=1, phase=0.0, base=None):
    base = base or o.rotation_euler.copy()
    f = f0; i = 0
    while f <= f1:
        e = base.copy(); e[axis] = base[axis] + math.radians(amp_deg * math.sin(phase + i * math.pi / 2))
        o.rotation_euler = e; o.keyframe_insert('rotation_euler', frame=f)
        f += period / 4; i += 1


# ------------------------------------------------------------------ hearts in the eyes
def rb_eyes(rig, body):
    """Rocketbox (Yvonne, reporter): [(eye centre, forward), x2] from eye.L / eye.R and the nose, in world space"""
    bpy.context.view_layer.update()
    hd = rig.matrix_world @ rig.data.bones['Head'].head_local
    ns = rig.matrix_world @ rig.data.bones['Bip01 MNose'].head_local
    fw = ns - hd; fw.z = 0; fw.normalize()
    out = []
    for n in ('eye.R', 'eye.L'):
        pb = rig.pose.bones[n]
        out.append(((rig.matrix_world @ pb.head).copy(), fw.copy()))
    return out


def _bvh(body, skip_mats=('opacity',)):
    """BVH of the evaluated body; faces whose material name contains a skip word (eyelash / hair cards) are left out"""
    dg = bpy.context.evaluated_depsgraph_get(); oe = body.evaluated_get(dg); me = oe.to_mesh()
    mw = body.matrix_world; mats = [m.name if m else '' for m in body.data.materials]
    verts = [mw @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons if not any(k in (mats[p.material_index] if p.material_index < len(mats) else '') for k in skip_mats)]
    oe.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def cornea_point(centre, forward, body, reach=0.04):
    """front of the eye: cast a ray from in front of the face back toward the eye centre; first hit = cornea/eye surface"""
    t = _bvh(body)
    start = centre + forward * reach
    hit = t.ray_cast(start, -forward, reach * 1.5)
    return hit[0] if hit[0] is not None else centre + forward * 0.012


def heart_eyes(eyes, frame_in, frame_out=None, iris=0.0115, size_k=1.0, gap=0.0025, body=None, rig=None, bone='Head',
               stagger=2):
    """hearts over each eye. Pass body (the face mesh) to find the cornea; rig + bone to parent the hearts to the head."""
    hs = []
    for i, it in enumerate(eyes):
        if isinstance(it, bpy.types.Object):
            centre = it.matrix_world.translation.copy(); forward = (it.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
        else:
            centre, forward = Vector(it[0]), Vector(it[1]).normalized()
        front = cornea_point(centre, forward, body) if body else centre + forward * 0.012
        size = iris * size_k
        h = _heart(f'fx_heart_eye_{i}', size)
        # the heart's back face is at depth 0.16*size behind its centre -> put the centre gap + that in front of the cornea
        h.location = front + forward * (gap + 0.16 * size * 1.10)
        h.rotation_euler = forward.to_track_quat('-Y', 'Z').to_euler()
        f_in = frame_in + i * stagger
        _pop_in(h, f_in)
        if frame_out: _pop_out(h, frame_out + i * stagger)
        _ease(h)
        _wobble(h, f_in, (frame_out or f_in + 240) + 8, amp_deg=5.0, axis=1, phase=i * 0.9)
        if rig is not None:
            bpy.context.view_layer.update()
            mw = h.matrix_world.copy()
            h.parent = rig; h.parent_type = 'BONE'; h.parent_bone = bone
            bpy.context.view_layer.update()
            # keep the world placement: re-express the keyed location/rotation in the bone's space
            pm = (rig.matrix_world @ rig.pose.bones[bone].matrix @ Matrix.Translation(Vector((0, rig.data.bones[bone].length, 0))))
            loc_local = pm.inverted() @ mw.translation
            h.location = loc_local
            rq = (pm.to_quaternion().inverted() @ mw.to_quaternion()).to_euler()
            h.rotation_euler = rq
            # rotation keys were set in world terms: rebuild the wobble in bone space
            if h.animation_data and h.animation_data.action:
                for fc in list(h.animation_data.action.fcurves):
                    if fc.data_path == 'rotation_euler': h.animation_data.action.fcurves.remove(fc)
            _wobble(h, f_in, (frame_out or f_in + 240) + 8, amp_deg=5.0, axis=2, phase=i * 0.9, base=rq)
        hs.append(h)
    return hs


# ------------------------------------------------------------------ hearts floating between two faces
def heart_stream(p_from, p_to, frame0, frame1, n=5, size=0.045, gap_frames=7, barrier=None, stop_short=0.18, seed=3):
    """hearts float from p_from toward p_to. Each heart travels ~45 frames along a gentle upward arc with a
    sideways sway, popping in at the start and shrinking away (8 frames) before it gets within stop_short of p_to,
    or before the barrier plane (point, normal) if given. Hearts face the direction they travel sideways-on."""
    rnd = random.Random(seed)
    A, B = Vector(p_from), Vector(p_to)
    end = B + (A - B).normalized() * stop_short
    if barrier:
        bp, bn = Vector(barrier[0]), Vector(barrier[1]).normalized()
        d0 = (A - bp).dot(bn); d1 = (end - bp).dot(bn)
        if d0 * d1 < 0:      # crosses the plane: stop 4 cm before it
            t = d0 / (d0 - d1); end = A + (end - A) * t - (end - A).normalized() * 0.04
    hs = []
    travel = 45
    side = (B - A).cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    f = frame0
    i = 0
    while i < n and f + travel <= frame1 + travel:
        s = size * rnd.uniform(0.8, 1.15)
        h = _heart(f'fx_heart_stream_{i}', s)
        start = A + (B - A).normalized() * 0.08          # leave from just in front of the face, never inside it
        lift = rnd.uniform(0.06, 0.12); sway = rnd.uniform(0.015, 0.025)
        steps = 9
        for k in range(steps + 1):
            u = k / steps
            p = start.lerp(end, u) + Vector((0, 0, lift * math.sin(u * math.pi) + 0.04 * u)) + side * sway * math.sin(u * 2 * math.pi * 1.5 + i)
            h.location = p; h.keyframe_insert('location', frame=f + u * travel)
        look = (B - A); look.z = 0
        h.rotation_euler = (look.normalized().cross(Vector((0, 0, 1)))).to_track_quat('-Y', 'Z').to_euler() if look.length > 1e-6 else (0, 0, 0)
        _pop_in(h, int(f)); _pop_out(h, int(f + travel - 8))
        _ease(h)
        _wobble(h, f, f + travel, amp_deg=10.0, axis=1, phase=i)
        hs.append(h)
        f += gap_frames; i += 1
    return hs


# ------------------------------------------------------------------ dream bubble
def _cloud_outline(radius, bumps=11, depth=0.075, N=264):
    """cloud edge: a circle made of overlapping round scallops"""
    pts = []
    for i in range(N):
        a = 2 * math.pi * i / N
        ph = (a * bumps / (2 * math.pi)) % 1.0
        r = radius * (1 + depth * (math.sqrt(max(0.0, 1 - (2 * ph - 1) ** 2)) - 0.5))
        pts.append(Vector((r * math.cos(a), r * math.sin(a))))
    return pts


def _disc(name, pts, z=0.0, uv_radius=None):
    """flat filled shape in the XZ plane facing -Y, UV mapped by position (centre 0.5, 0.5)"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    c = bm.verts.new((0, z, 0)); ring = [bm.verts.new((p.x, z, p.y)) for p in pts]
    R = uv_radius or max(p.length for p in pts)
    for i in range(len(ring)):
        f = bm.faces.new([c, ring[(i + 1) % len(ring)], ring[i]])
        for l in f.loops:
            l[uv].uv = (0.5 + l.vert.co.x / (2 * R), 0.5 + l.vert.co.z / (2 * R))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return _link(bpy.data.objects.new(name, me))


def _bubble_mats(image):
    # image: unlit (emission), so the picture keeps its colours; soft round fade at the edge into the white rim
    mi = bpy.data.materials.new('fx_bubble_image'); mi.use_nodes = True; nt = mi.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.name = 'image'
    if image: tex.image = bpy.data.images.load(image, check_existing=True) if isinstance(image, str) else image
    tex.extension = 'EXTEND'
    uvn = nt.nodes.new('ShaderNodeUVMap')
    nt.links.new(uvn.outputs['UV'], tex.inputs['Vector']); nt.links.new(tex.outputs['Color'], em.inputs['Color'])
    # soft round edge: the picture fades out (transparent) over its outer 16% so the white cloud behind shows through
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uvn.outputs['UV'], sep.inputs[0])
    vx = nt.nodes.new('ShaderNodeMath'); vx.operation = 'SUBTRACT'; nt.links.new(sep.outputs[0], vx.inputs[0]); vx.inputs[1].default_value = 0.5
    vy = nt.nodes.new('ShaderNodeMath'); vy.operation = 'SUBTRACT'; nt.links.new(sep.outputs[1], vy.inputs[0]); vy.inputs[1].default_value = 0.5
    cx = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(vx.outputs[0], cx.inputs[0]); nt.links.new(vy.outputs[0], cx.inputs[1])
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(cx.outputs[0], ln.inputs[0])
    rp = nt.nodes.new('ShaderNodeMapRange'); rp.inputs['From Min'].default_value = 0.42; rp.inputs['From Max'].default_value = 0.5
    nt.links.new(ln.outputs['Value'], rp.inputs['Value'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(rp.outputs['Result'], mix.inputs['Fac']); nt.links.new(em.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    # white rim: slightly lit so it sits in the scene
    mw = bpy.data.materials.new('fx_bubble_rim'); mw.use_nodes = True; nt = mw.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeBsdfPrincipled')
    em.inputs['Base Color'].default_value = (0.9, 0.9, 0.9, 1); em.inputs['Roughness'].default_value = 0.8
    em.inputs['Emission Color'].default_value = (1.0, 1.0, 1.0, 1); em.inputs['Emission Strength'].default_value = 1.4
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    # soft shadow: black with a radial alpha falloff
    ms = bpy.data.materials.new('fx_bubble_shadow'); ms.use_nodes = True; nt = ms.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (0, 0, 0, 1)
    uvn = nt.nodes.new('ShaderNodeUVMap'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uvn.outputs['UV'], sep.inputs[0])
    vx = nt.nodes.new('ShaderNodeMath'); vx.operation = 'SUBTRACT'; nt.links.new(sep.outputs[0], vx.inputs[0]); vx.inputs[1].default_value = 0.5
    vy = nt.nodes.new('ShaderNodeMath'); vy.operation = 'SUBTRACT'; nt.links.new(sep.outputs[1], vy.inputs[0]); vy.inputs[1].default_value = 0.5
    cx = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(vx.outputs[0], cx.inputs[0]); nt.links.new(vy.outputs[0], cx.inputs[1])
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(cx.outputs[0], ln.inputs[0])
    rp = nt.nodes.new('ShaderNodeMapRange'); rp.inputs['From Min'].default_value = 0.36; rp.inputs['From Max'].default_value = 0.5
    rp.inputs['To Min'].default_value = 0.45; rp.inputs['To Max'].default_value = 0.0
    nt.links.new(ln.outputs['Value'], rp.inputs['Value'])
    mix = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(rp.outputs['Result'], mix.inputs['Fac'])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs['Surface'])
    for m in (mi, mw, ms):
        m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    return mi, mw, ms


def dream_bubble(image, center, radius, frame_in, frame_hold_end, camera, tail_to=None, grow=5, pop=4):
    """the bubble always faces the camera (Damped Track to it); returns [root, parts...]. Scale keys:
    frame_in: 0, +3: 1.08, +grow: 1.0, hold to frame_hold_end, then 1.05 / 0 over `pop` frames."""
    mi, mw, ms = _bubble_mats(image)
    root = _link(bpy.data.objects.new('fx_dream_bubble', None)); root.location = Vector(center)
    con = root.constraints.new('DAMPED_TRACK'); con.target = camera; con.track_axis = 'TRACK_NEGATIVE_Y'
    rim_pts = _cloud_outline(radius)
    rim = _disc('fx_bubble_rim', rim_pts, 0.0); rim.data.materials.append(mw); rim.parent = root
    img = _disc('fx_bubble_image', [Vector((math.cos(2 * math.pi * i / 128), math.sin(2 * math.pi * i / 128))) * radius * 0.86 for i in range(128)], -0.002)
    img.data.materials.append(mi); img.parent = root
    sh = _disc('fx_bubble_shadow', [p * 1.06 for p in rim_pts], 0.004); sh.data.materials.append(ms); sh.parent = root
    sh.location = (radius * 0.04, 0.0, -radius * 0.05)
    parts = [rim, img, sh]
    # trailing small bubbles toward the dreamer's head (in the bubble's own plane, down and to one side)
    if tail_to is not None:
        tail_to = Vector(tail_to)
        dirv = (tail_to - Vector(center)); dist = dirv.length; dirv.normalize()
        start = Vector(center) + dirv * radius * 1.22          # just outside the cloud edge
        for k, (u, r) in enumerate(((0.0, 0.13), (0.42, 0.09), (0.78, 0.055))):
            p = start.lerp(tail_to, u)
            sb = _link(bpy.data.objects.new(f'fx_bubble_tail_{k}', None)); sb.location = p
            c2 = sb.constraints.new('DAMPED_TRACK'); c2.target = camera; c2.track_axis = 'TRACK_NEGATIVE_Y'
            circ = [Vector((math.cos(2 * math.pi * i / 48), math.sin(2 * math.pi * i / 48))) * radius * r for i in range(48)]
            d = _disc(f'fx_bubble_tail_disc_{k}', circ); d.data.materials.append(mw); d.parent = sb
            sd = _disc(f'fx_bubble_tail_shadow_{k}', [q * 1.12 for q in circ], 0.003); sd.data.materials.append(ms); sd.parent = sb
            sd.location = (radius * r * 0.1, 0, -radius * r * 0.12)
            parts += [d, sd]
            # tail bubbles pop in just before the main bubble, one after another
            fi = frame_in - 6 + k * -2 + 0
            for f, s in ((fi - 1, 0), (fi, 0), (fi + 2, 1.15), (fi + 4, 1.0), (frame_hold_end + 2, 1.0), (frame_hold_end + 4, 0.0)):
                sb.scale = (s, s, s); sb.keyframe_insert('scale', frame=f)
            _ease(sb); parts.append(sb)
    for f, s in ((frame_in - 1, 0.0), (frame_in, 0.0), (frame_in + 3, 1.08), (frame_in + grow, 1.0),
                 (frame_hold_end, 1.0), (frame_hold_end + 1, 1.05), (frame_hold_end + pop, 0.0)):
        root.scale = (s, s, s); root.keyframe_insert('scale', frame=f)
    _ease(root)
    return [root] + parts


# ------------------------------------------------------------------ water splash
def _water_mat(name='fx_splash_water'):
    """clear water (droplets)"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.85, 0.92, 0.88, 1); b.inputs['Roughness'].default_value = 0.05
    b.inputs['Transmission Weight'].default_value = 0.85; b.inputs['IOR'].default_value = 1.33
    return m


def _whitewater_mat(name='fx_splash_whitewater'):
    """aerated water: churned water full of air is white and cloudy, with clear streaks (noise mix)"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    clear = nt.nodes.new('ShaderNodeBsdfPrincipled'); clear.inputs['Base Color'].default_value = (0.8, 0.9, 0.86, 1)
    clear.inputs['Roughness'].default_value = 0.05; clear.inputs['Transmission Weight'].default_value = 0.9; clear.inputs['IOR'].default_value = 1.33
    white = nt.nodes.new('ShaderNodeBsdfPrincipled'); white.inputs['Base Color'].default_value = (0.82, 0.85, 0.85, 1)
    white.inputs['Roughness'].default_value = 0.45
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6.0
    nz.inputs['Detail'].default_value = 8; nz.inputs['Distortion'].default_value = 0.8
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = 0.25; rp.color_ramp.elements[1].position = 0.45
    nt.links.new(nz.outputs['Fac'], rp.inputs['Fac'])
    mix = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(rp.outputs['Color'], mix.inputs['Fac'])
    nt.links.new(clear.outputs[0], mix.inputs[1]); nt.links.new(white.outputs[0], mix.inputs[2])
    # the sheet's ragged top breaks into spray: fade out over the top 40% of its height (object 'top' = local top z;
    # objects without it (droplets, mound) are not faded)
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'top'
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    dv = nt.nodes.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; nt.links.new(sep.outputs[2], dv.inputs[0]); nt.links.new(at.outputs['Fac'], dv.inputs[1])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value = 0.55; rr.inputs['From Max'].default_value = 0.95
    rr.inputs['To Min'].default_value = 1.0; rr.inputs['To Max'].default_value = 0.0; nt.links.new(dv.outputs[0], rr.inputs['Value'])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.0; nt.links.new(at.outputs['Fac'], gt.inputs[0])
    sel = nt.nodes.new('ShaderNodeMix'); sel.data_type = 'FLOAT'; nt.links.new(gt.outputs[0], sel.inputs['Factor'])
    sel.inputs[2].default_value = 1.0; nt.links.new(rr.outputs['Result'], sel.inputs[3])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); m2 = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(sel.outputs[0], m2.inputs['Fac']); nt.links.new(tr.outputs[0], m2.inputs[1]); nt.links.new(mix.outputs[0], m2.inputs[2])
    nt.links.new(m2.outputs[0], out.inputs['Surface'])
    return m


def _foam_mat(name='fx_splash_foam'):
    """surface foam: bubbly white patches (voronoi + noise) that thin out toward the ring's outer edge;
    overall strength = the object's keyed 'fade' property"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.9, 0.93, 0.92, 1); b.inputs['Roughness'].default_value = 0.5
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 26.0
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    vr = nt.nodes.new('ShaderNodeMapRange'); vr.inputs['From Min'].default_value = 0.0; vr.inputs['From Max'].default_value = 0.12
    vr.inputs['To Min'].default_value = 1.0; vr.inputs['To Max'].default_value = 0.55
    nt.links.new(vo.outputs['Distance'], vr.inputs['Value'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nr = nt.nodes.new('ShaderNodeMapRange'); nr.inputs['From Min'].default_value = 0.32; nr.inputs['From Max'].default_value = 0.52
    nt.links.new(nz.outputs['Fac'], nr.inputs['Value'])
    # radial falloff (object space radius: ring is 0.15 .. 1.0)
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(tc.outputs['Object'], ln.inputs[0])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value = 0.45; rr.inputs['From Max'].default_value = 1.0
    rr.inputs['To Min'].default_value = 1.0; rr.inputs['To Max'].default_value = 0.0
    nt.links.new(ln.outputs['Value'], rr.inputs['Value'])
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'fade'
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; nt.links.new(vr.outputs['Result'], m1.inputs[0]); nt.links.new(nr.outputs['Result'], m1.inputs[1])
    m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(rr.outputs['Result'], m2.inputs[1])
    m3 = nt.nodes.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; nt.links.new(m2.outputs[0], m3.inputs[0]); nt.links.new(at.outputs['Fac'], m3.inputs[1])
    nt.links.new(m3.outputs[0], b.inputs['Alpha'])
    return m


def _ring_mesh(name, r_in, r_out, n=96, rings=4):
    bm = bmesh.new()
    rows = [[bm.verts.new(((r_in + (r_out - r_in) * j / rings) * math.cos(2 * math.pi * i / n),
                           (r_in + (r_out - r_in) * j / rings) * math.sin(2 * math.pi * i / n), 0)) for i in range(n)] for j in range(rings + 1)]
    for j in range(rings):
        for i in range(n):
            bm.faces.new([rows[j][i], rows[j][(i + 1) % n], rows[j + 1][(i + 1) % n], rows[j + 1][i]])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return _link(bpy.data.objects.new(name, me))


def _crown_mesh(name, r, h, n=72, rows=10, seed=7):
    """the splash sheet thrown up round the body: an open, flaring, ragged wall of water with uneven fingers on top"""
    rnd = random.Random(seed)
    jag = [rnd.uniform(0.25, 1.0) for _ in range(n)]
    jag = [max(jag[i], 0.5 * (jag[i - 1] + jag[(i + 1) % n])) for i in range(n)]
    wob = [rnd.uniform(-0.15, 0.15) for _ in range(n)]
    bm = bmesh.new(); grid = []
    for j in range(rows + 1):
        v = j / rows; row = []
        for i in range(n):
            a = 2 * math.pi * i / n
            rr = r * (1 + (0.9 + wob[i]) * v ** 1.4)
            z = h * v * jag[i]
            row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        grid.append(row)
    for j in range(rows):
        for i in range(n):
            bm.faces.new([grid[j][i], grid[j][(i + 1) % n], grid[j + 1][(i + 1) % n], grid[j + 1][i]])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = _link(bpy.data.objects.new(name, me))
    sd = o.modifiers.new('thick', 'SOLIDIFY'); sd.thickness = 0.025 * r; sd.offset = 0
    dp = o.modifiers.new('wob', 'DISPLACE'); tx = bpy.data.textures.new(name + '_n', 'CLOUDS'); tx.noise_scale = 0.12
    dp.texture = tx; dp.strength = 0.3 * r; dp.texture_coords = 'LOCAL'
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    return o


def _blob_obj(name, mat, seed):
    o = bpy.data.objects.get(name)
    if o: return o
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
    o = bpy.context.active_object; o.name = name
    for c in o.users_collection: c.objects.unlink(o)
    _coll().objects.link(o); o.hide_render = True; o.hide_viewport = True
    rnd = random.Random(seed)
    for v in o.data.vertices: v.co *= rnd.uniform(0.8, 1.15)
    o.scale = (1, 1, 1.3)
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(mat)
    return o


def _emitter(name, p, r, frame, count, vel, rand, lifetime, size, size_rand, inst, normal_up=0.0, frames=4, mass_drag=0.0):
    # a low cone ring: its side faces point outward and up, so drops are thrown up AND out (a crown, not a column)
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r, radius2=r * 0.55, depth=0.35 * r, end_fill_type='NOTHING', location=p)
    em = bpy.context.active_object; em.name = name
    for c in em.users_collection: c.objects.unlink(em)
    _coll().objects.link(em)
    em.show_instancer_for_render = False; em.show_instancer_for_viewport = False
    ps = em.modifiers.new(name + '_ps', 'PARTICLE_SYSTEM').particle_system; st = ps.settings
    st.count = count; st.frame_start = frame; st.frame_end = frame + frames; st.lifetime = lifetime; st.lifetime_random = 0.4
    st.emit_from = 'FACE'; st.use_emit_random = True; st.physics_type = 'NEWTON'
    st.normal_factor = vel; st.factor_random = rand; st.object_align_factor = (0, 0, normal_up)
    st.drag_factor = mass_drag
    st.render_type = 'OBJECT'; st.instance_object = inst; st.particle_size = size; st.size_random = size_rand
    st.use_rotations = True; st.rotation_mode = 'VEL'
    st.use_die_on_collision = True
    ps.seed = sum(map(ord, name)) % 1000
    return em, ps


def _hide_outside(o, f0, f1):
    o.hide_render = True; o.keyframe_insert('hide_render', frame=f0 - 1)
    o.hide_render = False; o.keyframe_insert('hide_render', frame=f0)
    o.hide_render = True; o.keyframe_insert('hide_render', frame=f1)
    for fc in o.animation_data.action.fcurves:
        if fc.data_path == 'hide_render':
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'


def water_splash(point, frame, size=1.0, water=None, seed=7):
    """splash for a big (200 kg) body landing in water at `point` (on the water surface) at `frame`.
    size 1.0: white-water sheet ~1.6 m high round a ~0.7 m hole, droplets up to ~2.5 m, foam ~5 m across after 2 s.
    Returns the objects. Put the body's landing at `frame`; the sheet opens AROUND the body (inner radius 0.6 m)."""
    P = Vector(point); objs = []
    if water is not None and not any(m.type == 'COLLISION' for m in water.modifiers):
        water.modifiers.new('fx_collision', 'COLLISION')
        water.collision.use_particle_kill = True
    ww = _whitewater_mat()
    # 1) splash sheet: shoots up 1.6 m in 5 frames, flares open, then falls back over 14 frames
    cr = _crown_mesh('fx_splash_sheet', 0.6 * size, 1.6 * size, seed=seed); cr.location = P + Vector((0, 0, -0.05))
    cr.data.materials.append(ww); cr['top'] = 1.6 * size
    # rises, then falls back down INTO the water (sinks below the surface) instead of squashing flat
    z0 = cr.location.z
    for f, sxy, sz, dz in ((frame - 1, 0.6, 0.0001, 0.0), (frame, 0.7, 0.08, 0.0), (frame + 2, 0.85, 0.55, 0.0), (frame + 5, 1.0, 1.0, 0.0),
                           (frame + 9, 1.15, 0.95, -0.25), (frame + 13, 1.22, 0.8, -1.0), (frame + 17, 1.28, 0.6, -1.7)):
        cr.scale = (sxy, sxy, sz); cr.keyframe_insert('scale', frame=f)
        cr.location.z = z0 + dz * size; cr.keyframe_insert('location', index=2, frame=f)
    _hide_outside(cr, frame, frame + 17)
    _ease(cr); objs.append(cr)
    # 2) white-water mound where the body went in (churned water heaving up, then settling)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0, location=P)
    mo = bpy.context.active_object; mo.name = 'fx_splash_mound'
    for c in mo.users_collection: c.objects.unlink(mo)
    _coll().objects.link(mo); mo.data.materials.append(ww)
    for p in mo.data.polygons: p.use_smooth = True
    dp = mo.modifiers.new('n', 'DISPLACE'); tx = bpy.data.textures.new('fx_mound_n', 'CLOUDS'); tx.noise_scale = 0.35
    dp.texture = tx; dp.strength = 0.25
    for f, sxy, sz in ((frame + 1, 0.3, 0.0001), (frame + 4, 0.75, 0.25), (frame + 10, 0.95, 0.3), (frame + 18, 1.1, 0.08),
                       (frame + 26, 1.2, 0.0001)):
        mo.scale = (sxy * size, sxy * size, sz * size); mo.keyframe_insert('scale', frame=f)
    _hide_outside(mo, frame + 1, frame + 26)
    _ease(mo); objs.append(mo)
    # 3) droplets (clear, mixed sizes), 4) white spray chunks, 5) fine mist droplets
    drop = _blob_obj('fx_drop', _water_mat(), 1); chunk = _blob_obj('fx_chunk', ww, 2)
    e1, _ = _emitter('fx_splash_drops', P + Vector((0, 0, 0.05)), 0.9 * size, frame - 1, int(2600 * size), 2.6 * size, 1.2,
                     45, 0.014 * size, 0.85, drop, normal_up=2.9 * size)
    e2, _ = _emitter('fx_splash_chunks', P + Vector((0, 0, 0.05)), 0.85 * size, frame - 1, int(700 * size), 2.0 * size, 1.0,
                     40, 0.04 * size, 0.6, chunk, normal_up=2.6 * size, frames=5)
    e3, _ = _emitter('fx_splash_mist', P + Vector((0, 0, 0.05)), 0.6 * size, frame + 1, int(1800 * size), 3.0 * size, 1.5,
                     35, 0.005 * size, 0.6, drop, normal_up=3.2 * size, mass_drag=0.3)
    objs += [e1, e2, e3]
    # 6) foam: spreads from the hole and fades over ~2.5 s
    foam = _ring_mesh('fx_splash_foam', 0.02, 1.0, rings=8); foam.location = P + Vector((0, 0, 0.008))
    foam.data.materials.append(_foam_mat()); foam['fade'] = 0.0
    for f, s, fd in ((frame - 1, 0.6, 0.0), (frame + 2, 0.8, 0.0), (frame + 8, 1.2, 1.0), (frame + 24, 1.9, 0.9),
                     (frame + 48, 2.4, 0.5), (frame + 70, 2.6, 0.0)):
        foam.scale = (s * size, s * size, 1); foam.keyframe_insert('scale', frame=f)
        foam['fade'] = fd; foam.keyframe_insert('["fade"]', frame=f)
    _ease(foam); objs.append(foam)
    # 7) ripple ring: a low raised ring of water spreading out, sinking flat as it goes
    rp = _ring_mesh('fx_splash_ripple', 0.94, 1.0, rings=2); rp.location = P
    sd = rp.modifiers.new('thick', 'SOLIDIFY'); sd.thickness = 0.012
    rp.data.materials.append(_water_mat())
    for f, s, z in ((frame + 4, 0.9, 0.0), (frame + 30, 2.6, -0.006), (frame + 50, 3.4, -0.02)):
        rp.scale = (s * size, s * size, 1); rp.location.z = P.z + z
        rp.keyframe_insert('scale', frame=f); rp.keyframe_insert('location', frame=f)
    _ease(rp); objs.append(rp)
    return objs


def white_flash(frame):
    """3-frame white flash, done in the editor/compositor: the frames to turn white"""
    return [frame, frame + 1, frame + 2]


# ------------------------------------------------------------------ check
def check_clear(objs, body, frames, forward=None):
    """smallest distance (m) from any vertex of objs to the body surface (eyelash/hair cards left out), and the frames
    where a vertex is hidden behind the body surface. With `forward` (the way the face looks) a vertex counts as
    'behind the skin' when a ray from it toward the viewer hits the body; without, by the nearest face's normal."""
    sc = bpy.context.scene; worst = 1e9; inside = []
    for f in frames:
        sc.frame_set(f); t = _bvh(body); dg = bpy.context.evaluated_depsgraph_get()
        for o in objs:
            if o.scale.length < 1e-6: continue
            oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
            for v in me.vertices:
                p = mw @ v.co
                loc, nrm, idx, d = t.find_nearest(p)
                if loc is None: continue
                worst = min(worst, d)
                if forward is not None:
                    hit = t.ray_cast(p + Vector(forward) * 1e-4, Vector(forward), 0.05)
                    if hit[0] is not None: inside.append((f, o.name)); break
                elif (p - loc).dot(nrm) < 0 and d < 0.01: inside.append((f, o.name)); break
            oe.to_mesh_clear()
    return worst, inside
