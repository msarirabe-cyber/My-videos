"""Shared toolkit for the bullet and plane Shorts.

Builds on chaim_short/lib.py (scene setup, materials, primitives, the Actor pose engine,
camera helpers) and adds: clothes by bone region, fitted hats, a moustache, auto-rigging a
static T-pose model onto a Wolf3D armature, rigid re-posing of the skeleton model, a fast
camera-path helper with shake, and motion blur settings."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.append(os.path.join(REPO, 'chaim_short'))
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion, Euler
from mathutils.bvhtree import BVHTree
import lib
from lib import *          # noqa: F401,F403  (mat, box, cyl, Actor, camera, ...)

A = os.path.join(REPO, '.assets')
CATH = A + '/bullet/catherine-fun/source/e6ac2dc2-58a1-4f85-96ee-4a76c6e9dc0d.fbx'
CATH_TEX = A + '/bullet/catherine-fun/textures/Wolf3D_Avatar_DIFFUSE.jpeg'
IWI = A + '/bullet/iwi-male-character-04/source/inner/IWI-Character-04/IWI-Character-04.obj'
PINE = A + '/bullet/pine-forest/source/pine.glb'
SKEL = A + '/plane/skeleton/source/Skeleton Rig.blend'
DC3 = os.path.join(REPO, 'plane_short', 'Douglas_Dc_3.usdz')
MAN_B = os.path.join(REPO, 'bullet_short', 'Man_Player.usdz')
SKY_EVENING = A + '/soldier/soldier_short/evening_road_01_puresky_4k.hdr'
FPS = 24

def setup_render(motion_blur=True, shutter=0.5):
    s = reset_scene()
    s.render.use_motion_blur = motion_blur
    s.render.motion_blur_shutter = shutter
    try: s.render.motion_blur_position = 'CENTER'
    except Exception: pass
    s.render.film_transparent = False
    s.cycles.volume_step_rate = 2.0; s.cycles.volume_max_steps = 128
    return s

def sun_sky(elev=35.0, rot=0.0, strength=0.08, sun=True, sun_energy=3.5, warm=(1.0, 0.9, 0.75), haze=1.0, below=None):
    """Physical sky (Nishita-style) plus a matching sun lamp."""
    w = bpy.data.worlds.new('Sky'); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    sk = nt.nodes.new('ShaderNodeTexSky')
    for t in ('MULTIPLE_SCATTERING', 'NISHITA', 'SINGLE_SCATTERING', 'HOSEK_WILKIE'):
        try: sk.sky_type = t; break
        except Exception: continue
    try:
        sk.sun_elevation = math.radians(elev); sk.sun_rotation = math.radians(rot)
        sk.air_density = 1.0 * haze; sk.aerosol_density = 1.0 * haze
    except Exception: pass
    try: sk.sun_disc = False
    except Exception: pass
    if below is None:
        nt.links.new(sk.outputs[0], bg.inputs[0])
    else:
        # replace the dark ground below the horizon by a colour (e.g. an endless sea of clouds)
        tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Generated'], sep.inputs[0])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = -0.04
        nt.links.new(sep.outputs[2], mr.inputs[0])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[7].default_value = (*below, 1)
        nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(sk.outputs[0], mx.inputs[6])
        nt.links.new(mx.outputs[2], bg.inputs[0])
    bg.inputs[1].default_value = strength
    lamp = None
    if sun:
        d = Vector((math.cos(math.radians(elev)) * math.sin(math.radians(rot)), -math.cos(math.radians(elev)) * math.cos(math.radians(rot)), math.sin(math.radians(elev))))
        lamp = light('Sun', 'SUN', (0, 0, 10), sun_energy, col=warm)
        lamp.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        lamp.data.angle = math.radians(1.2)
    return w, lamp

# ---------------------------------------------------------------- materials by bone region
def bone_weights_of_face(o, poly):
    acc = {}
    for vi in poly.vertices:
        for g in o.data.vertices[vi].groups:
            n = o.vertex_groups[g.group].name
            acc[n] = acc.get(n, 0.0) + g.weight
    return acc

class EvalFace:
    """A face's centre / normal in WORLD space after the modifiers (armature) are applied."""
    __slots__ = ('center', 'normal', 'index', 'vertices')

def eval_faces(o):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    out = []
    mw = o.matrix_world; n3 = mw.to_3x3()
    for p in me.polygons:
        f = EvalFace(); f.center = mw @ p.center; f.normal = (n3 @ p.normal).normalized(); f.index = p.index
        f.vertices = tuple(p.vertices); out.append(f)
    oe.to_mesh_clear()
    return out

def eval_verts(o):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    out = [o.matrix_world @ v.co for v in me.vertices]
    oe.to_mesh_clear()
    return out

def assign_faces(o, m, pred):
    """Give faces for which pred(o, face, weights) is True the material m (appended to the mesh).
    face.center / face.normal are in world space, taken from the deformed (evaluated) mesh."""
    if m.name not in [x.name for x in o.data.materials if x]: o.data.materials.append(m)
    idx = [x.name if x else None for x in o.data.materials].index(m.name)
    n = 0
    ef = eval_faces(o)
    for p, f in zip(o.data.polygons, ef):
        if pred(o, f, bone_weights_of_face(o, p)):
            p.material_index = idx; n += 1
    return n

def fabric(name, col, rough=0.85, sheen=0.1, noise=0.12, scale=80.0):
    """Plain cloth: base colour with a fine weave noise and a little sheen."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 4
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 1 - noise; mr.inputs['To Max'].default_value = 1 + noise * 0.5
    nt.links.new(nz.outputs['Fac'], mr.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
    mx.inputs[6].default_value = (*col, 1)
    cv = nt.nodes.new('ShaderNodeCombineColor')
    for i in range(3): nt.links.new(mr.outputs[0], cv.inputs[i])
    nt.links.new(cv.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    try: b.inputs['Sheen Weight'].default_value = sheen
    except Exception: pass
    try: b.inputs['Specular IOR Level'].default_value = 0.25
    except Exception: pass
    bmp = nt.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.08
    nt.links.new(nz.outputs['Fac'], bmp.inputs['Height']); nt.links.new(bmp.outputs[0], b.inputs['Normal'])
    return m

# ---------------------------------------------------------------- points of an actor in character space
def part_match(o, parts):
    names = [o.name] + [m.name for m in o.data.materials if m]
    return any(p in n for p in parts for n in names)

def actor_points(actor, parts=None, frame=None, dense=0.0):
    """Evaluated vertices (character space) of the actor's meshes whose name contains any of `parts`."""
    if frame is not None: bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    Ri = actor.root.matrix_world.inverted()
    pts = []
    for o in actor.meshes:
        if parts and not part_match(o, parts): continue
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        mw = Ri @ o.matrix_world
        vs = [mw @ vv.co for vv in me.vertices]
        pts += vs
        if dense > 0:
            me.calc_loop_triangles()
            for tri in me.loop_triangles:
                a_, b_, c_ = (vs[i] for i in tri.vertices)
                n = int(max((b_ - a_).length, (c_ - a_).length, (c_ - b_).length) / dense)
                if n < 1: continue
                for i in range(n + 1):
                    for j in range(n + 1 - i):
                        u, v_ = i / n, j / n
                        pts.append(a_ + (b_ - a_) * u + (c_ - a_) * v_)
        oe.to_mesh_clear()
    return pts

def head_frame(actor):
    """(origin, x, y, z) of the head in character space in the current working pose: z = up axis of the skull,
    y = back (face looks along -y)."""
    h = actor.P('head'); top = actor.P('head_end')
    z = (top - h).normalized()
    f = actor.face_dir()
    y = -(f - z * f.dot(z)).normalized()
    x = y.cross(z).normalized()
    return h, x, y, z

def _bone_name_for(actor, logical):
    return actor.map[logical]

def attach_to_head(actor, o):
    """Parent an object (built in character space at the rest pose, already placed under the root) to the head bone."""
    o.parent = actor.root
    bpy.context.view_layer.update()
    lib.bone_parent(o, actor.arm, actor.map['head'])

# ---------------------------------------------------------------- fitted hats
HATS = []   # (hat object, actor) for checks

def fitted_hat(actor, name, kind='cowboy', col=(0.18, 0.12, 0.07), band_col=(0.05, 0.04, 0.03), parts=('Hair', 'Head', 'hair', 'Avatar', 'IWI', 'Skin_Head'),
               tilt=0.0, extra_gap=0.008):
    """Hat that rests on the head: the crown's inner wall touches the widest part of the head/hair at the band
    height and every head/hair point above the band is inside the crown (nothing pokes through); the brim is
    above every point that lies outside the crown. Built at the rest pose and parented to the head bone.
    kind: 'cowboy' | 'fedora' | 'pilot' | 'bowler'."""
    # must be called before the actor is animated: the armature is then in its base pose (= Actor M identity)
    saved = None
    bpy.context.view_layer.update()
    pts = actor_points(actor, parts, dense=0.004)
    actor.reset()
    O, X, Y, Z = head_frame(actor)
    # head-local coords
    loc = [Vector(((p - O).dot(X), (p - O).dot(Y), (p - O).dot(Z))) for p in pts]
    top = max(q.z for q in loc)
    # keep only the cranium region (above the eyes) for the fit
    near = [q for q in loc if q.z > top - 0.16]
    cx = sum(q.x for q in near) / len(near); cy = sum(q.y for q in near) / len(near)
    depth = {'cowboy': 0.1, 'fedora': 0.09, 'pilot': 0.08, 'bowler': 0.09, 'tophat': 0.085}[kind]
    zb = top - depth
    def fit(zb):
        above = [q for q in loc if q.z > zb - 0.006]
        rx = max(abs(q.x - cx) for q in above) + extra_gap
        ry = max(abs(q.y - cy) for q in above) + extra_gap
        # make sure every point above is inside the ellipse (grow uniformly)
        k = max(((q.x - cx) / rx) ** 2 + ((q.y - cy) / ry) ** 2 for q in above)
        if k > 1: rx *= math.sqrt(k) * 1.002; ry *= math.sqrt(k) * 1.002
        return rx, ry
    rx, ry = fit(zb)
    # points outside the crown must stay below the brim
    outside = [q for q in loc if ((q.x - cx) / rx) ** 2 + ((q.y - cy) / ry) ** 2 > 1.0]
    hi_out = max([q.z for q in outside] or [zb - 1])
    if hi_out > zb - 0.004:
        zb = hi_out + 0.004; rx, ry = fit(zb)
    def need_scale(z):
        """smallest scale of the band ellipse that still contains every head point above height z"""
        above = [q for q in loc if q.z > z - 0.008]
        if not above: return 0.0
        return math.sqrt(max(((q.x - cx) / rx) ** 2 + ((q.y - cy) / ry) ** 2 for q in above))
    crown_h = top - zb + {'cowboy': 0.05, 'fedora': 0.035, 'pilot': 0.012, 'bowler': 0.025, 'tophat': 0.11}[kind]
    brim = {'cowboy': 0.078, 'fedora': 0.052, 'pilot': 0.0, 'bowler': 0.035, 'tophat': 0.04}[kind]
    th = 0.006
    bm = bmesh.new(); seg = 64
    def ring(r_add_x, r_add_y, z, scale=1.0, dx=0.0, dy=0.0, zfn=None):
        out = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            zz = z + (zfn(a) if zfn else 0.0)
            out.append(bm.verts.new((cx + dx + (rx + r_add_x) * scale * math.cos(a), cy + dy + (ry + r_add_y) * scale * math.sin(a), zz)))
        return out
    rings = []
    if kind == 'pilot':
        # soft-top service cap: band, wide flat top that overhangs to the front, visor
        rings.append(ring(0, 0, zb)); rings.append(ring(th, th, zb))
        rings.append(ring(th, th, zb + 0.035)); rings.append(ring(0.02, 0.02, zb + crown_h, dy=-0.01))
        rings.append(ring(0.02, 0.02, zb + crown_h + 0.006, dy=-0.01)); rings.append(ring(-rx * 0.6, -ry * 0.6, zb + crown_h + 0.01))
    else:
        if brim > 0:
            # brim: underside inner -> outer, then top outer -> inner. Cowboy brim curls up at the sides,
            # fedora brim dips slightly at the front.
            def curl(fr):
                if kind == 'cowboy': return lambda a: 0.03 * fr ** 2.2 * abs(math.cos(a)) ** 1.5
                if kind == 'fedora': return lambda a: -0.008 * fr * max(0.0, -math.sin(a))
                return None
            rings.append(ring(0, 0, zb))
            for fr in (0.25, 0.5, 0.75, 1.0):
                rings.append(ring(brim * fr, brim * fr * 0.88, zb, zfn=curl(fr)))
            rings.append(ring(brim + 0.002, brim * 0.88 + 0.002, zb + th * 0.5, zfn=curl(1.0)))
            for fr in (1.0, 0.75, 0.5, 0.25):
                rings.append(ring(brim * fr, brim * fr * 0.88, zb + th, zfn=curl(fr)))
        rings.append(ring(th, th, zb + th))
        if kind == 'tophat':
            # tall straight stovepipe crown, slightly wider at the top, flat top
            for u in (0.25, 0.5, 0.75, 0.97):
                zz = zb + th + (crown_h - th) * u
                rings.append(ring(th, th, zz, scale=max(1.0 + 0.04 * u, need_scale(zz) + 0.012)))
            rings.append(ring(th - 0.003, th - 0.003, zb + crown_h, scale=1.04))
            rings.append(ring(-rx * 0.5, -ry * 0.5, zb + crown_h))
            rings.append(ring(-rx * 0.97, -ry * 0.97, zb + crown_h))
        elif kind == 'bowler':
            for k in range(1, 7):
                u = k / 6; zz = zb + th + crown_h * u
                sc = max(math.sqrt(max(0.02, 1 - (max(0, u - 0.35) / 0.65) ** 2)), need_scale(zz) + 0.01)
                rings.append(ring(th, th, zz, scale=sc))
        else:
            # tapered crown with a rounded top edge and a centre crease
            for u in (0.3, 0.6, 0.85, 0.95, 1.0):
                zz = zb + th + (crown_h - th) * u
                taper = 1.0 - 0.08 * u - (0.06 if u >= 0.95 else 0.0) - (0.05 if u >= 1.0 else 0.0)
                sc = max(taper, need_scale(zz) + 0.012)
                rings.append(ring(th, th, zz - (0.004 if u >= 1.0 else 0.0), scale=sc))
            crease = lambda a: -0.016 * (0.5 + 0.5 * math.cos(2 * a)) ** 2 - 0.006
            rings.append(ring(-rx * 0.45, -ry * 0.2, zb + crown_h, zfn=crease))
            rings.append(ring(-rx * 0.85, -ry * 0.7, zb + crown_h - 0.004))
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(rings[-1])))
    # inner crown wall (closes the hat) from band up
    inner_b = ring(0, 0, zb); inner_t = ring(0, 0, top + 0.004)
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((inner_b[j], inner_b[i], inner_t[i], inner_t[j]))
    bm.faces.new(inner_t)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # to character space
    Mh = Matrix(((X.x, Y.x, Z.x, O.x), (X.y, Y.y, Z.y, O.y), (X.z, Y.z, Z.z, O.z), (0, 0, 0, 1)))
    if tilt: Mh = Mh @ Matrix.Rotation(tilt, 4, 'X')
    bmesh.ops.transform(bm, matrix=Mh, verts=bm.verts)
    m = fabric(name + '_felt', col, rough=0.9, sheen=0.0 if kind == 'tophat' else 0.2, noise=0.08, scale=140)   # sheen greys a black silk hat
    o = mesh_obj(name, bm, m, smooth=True)
    o.data.materials.append(fabric(name + '_band', band_col, rough=0.7))
    # band ring material: faces whose centre is within 1.2 cm above the brim
    for p in o.data.polygons:
        c = Mh.inverted() @ p.center
        if kind != 'pilot' and zb + th + 0.001 < c.z < zb + 0.022 and p.normal.z < 0.7: p.material_index = 1
        if kind == 'pilot' and c.z < zb + 0.04: p.material_index = 1
    if kind == 'pilot':
        # visor
        vb = bmesh.new(); vs = []
        for i in range(13):
            a = math.pi * (1.15 + 0.7 * i / 12)
            vs.append((cx + (rx + 0.004) * math.cos(a), cy + (ry + 0.004) * math.sin(a)))
        rowA = [vb.verts.new((x, y, zb + 0.004)) for x, y in vs]
        rowB = [vb.verts.new((cx + (x - cx) * 1.0 + (x - cx) * 0.0, y - 0.055 * math.sin(math.pi * k / 12) ** 0.6, zb - 0.012)) for k, (x, y) in enumerate(vs)]
        for i in range(12): vb.faces.new((rowA[i], rowA[i + 1], rowB[i + 1], rowB[i]))
        bmesh.ops.transform(vb, matrix=Mh, verts=vb.verts)
        v = mesh_obj(name + '_visor', vb, mat('visor_black', (0.01, 0.01, 0.012), 0.25), smooth=True)
        sol = v.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.004
        v.parent = actor.root; lib.bone_parent(v, actor.arm, actor.map['head'])
    o.parent = actor.root
    bpy.context.view_layer.update()
    lib.bone_parent(o, actor.arm, actor.map['head'])
    bpy.context.view_layer.update()
    o['band_z'] = zb; o['top_z'] = zb + crown_h
    o['frame'] = [list(r) for r in Mh]
    HATS.append((o, actor))
    return o

def check_hat(hat, actor, frames, parts=('Hair', 'Head', 'hair', 'Avatar', 'IWI', 'Skin_Head')):
    """Max depth (m) by which head/hair points enter the hat volume over the given frames."""
    worst = 0.0
    for f in frames:
        bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        he = hat.evaluated_get(dg); me = he.to_mesh()
        vs = [hat.matrix_world @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
        he.to_mesh_clear()
        bvh = BVHTree.FromPolygons(vs, ps)
        for o in actor.meshes:
            if not part_match(o, parts): continue
            oe = o.evaluated_get(dg); m2 = oe.to_mesh()
            vs2 = [o.matrix_world @ v.co for v in m2.vertices]; ps2 = [tuple(p.vertices) for p in m2.polygons]
            oe.to_mesh_clear()
            b2 = BVHTree.FromPolygons(vs2, ps2)
            if bvh.overlap(b2): worst = max(worst, 0.001)
    return worst

# ---------------------------------------------------------------- moustache
def moustache(actor, name, col=(0.55, 0.53, 0.5), parts=('Skin_Head', 'Head', 'Avatar', 'IWI')):
    """Moustache resting on the upper lip (found by casting rays at the rest pose), parented to the head bone."""
    actor.reset()
    pts = actor_points(actor, parts)
    O, X, Y, Z = head_frame(actor)
    loc = [Vector(((p - O).dot(X), (p - O).dot(Y), (p - O).dot(Z))) for p in pts]
    mid = [q for q in loc if abs(q.x) < 0.012]
    nose = min(mid, key=lambda q: q.y)                  # most forward point = nose tip
    # build a BVH of the head in head-local space and cast from the front
    dg = bpy.context.evaluated_depsgraph_get(); Ri = actor.root.matrix_world.inverted()
    vs, ps = [], []
    for o in actor.meshes:
        if not part_match(o, parts): continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = Ri @ o.matrix_world
        off = len(vs)
        for vv in me.vertices:
            p = mw @ vv.co; vs.append(Vector(((p - O).dot(X), (p - O).dot(Y), (p - O).dot(Z))))
        ps += [tuple(i + off for i in p.vertices) for p in me.polygons]
        oe.to_mesh_clear()
    bvh = BVHTree.FromPolygons(vs, ps)
    def surf(x, z):
        hit = bvh.ray_cast(Vector((x, nose.y - 0.1, z)), Vector((0, 1, 0)), 0.3)
        return hit[0]
    zl = nose.z - 0.024
    bm = bmesh.new(); prof = []
    n = 17
    for i in range(n):
        u = -1 + 2 * i / (n - 1)
        x = u * 0.03
        droop = 0.01 * abs(u) ** 1.6
        p = surf(x, zl - droop)
        if p is None: continue
        prof.append((p, u))
    rows = []
    for p, u in prof:
        thick = 0.0055 * (1 - 0.75 * abs(u) ** 2)
        h = 0.009 * (1 - 0.6 * abs(u) ** 1.5)
        base = p + Vector((0, -0.0012, 0))
        rows.append([bm.verts.new(base + Vector((0, 0, h * 0.5))), bm.verts.new(base + Vector((0, -thick, h * 0.25))),
                     bm.verts.new(base + Vector((0, -thick * 0.9, -h * 0.5))), bm.verts.new(base + Vector((0, 0, -h * 0.5)))])
    for r0, r1 in zip(rows[:-1], rows[1:]):
        for k in range(4):
            bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    Mh = Matrix(((X.x, Y.x, Z.x, O.x), (X.y, Y.y, Z.y, O.y), (X.z, Y.z, Z.z, O.z), (0, 0, 0, 1)))
    bmesh.ops.transform(bm, matrix=Mh, verts=bm.verts)
    m = bpy.data.materials.new(name + '_hair'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.75
    nz = m.node_tree.nodes.new('ShaderNodeTexWave'); nz.inputs['Scale'].default_value = 220; nz.inputs['Distortion'].default_value = 6
    bp = m.node_tree.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.4
    m.node_tree.links.new(nz.outputs['Fac'], bp.inputs['Height']); m.node_tree.links.new(bp.outputs[0], b.inputs['Normal'])
    o = mesh_obj(name, bm, m, smooth=True)
    o.parent = actor.root; bpy.context.view_layer.update()
    lib.bone_parent(o, actor.arm, actor.map['head'])
    return o

# ---------------------------------------------------------------- texture recolour helpers
def recolor_image(src, out, rules):
    """rules: list of (mask_fn(im, hsv) -> bool array, colour or fn(im)->array). Saves to `out`."""
    import numpy as np
    from PIL import Image
    if os.path.exists(out): return out
    im = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
    mx = im.max(2); mn = im.min(2); sat = (mx - mn) / np.maximum(mx, 1e-3)
    res = im.copy()
    for mask_fn, col in rules:
        msk = mask_fn(im, mx, sat)
        shade = np.clip(mx / max(1e-3, float(np.percentile(mx[msk], 80)) if msk.any() else 1), 0.5, 1.15)[..., None]
        res[msk] = (np.array(col)[None, :] * shade[msk])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8)).save(out)
    return out

def uv_region_mask(o, pred, size):
    """Boolean texture mask (H x W) of the UV islands of faces for which pred(face) is True."""
    import numpy as np
    from PIL import Image, ImageDraw
    W, H = size
    img = Image.new('L', (W, H), 0); d = ImageDraw.Draw(img)
    uv = o.data.uv_layers.active.data
    for p in o.data.polygons:
        if not pred(p): continue
        pts = [(uv[li].uv.x * W, (1 - uv[li].uv.y) * H) for li in p.loop_indices]
        d.polygon(pts, fill=255)
    return np.asarray(img) > 0

# ---------------------------------------------------------------- auto-rig a T-pose OBJ onto the Wolf3D armature
def opaque_materials(o):
    for m in o.data.materials:
        if not m or not m.use_nodes: continue
        for b in m.node_tree.nodes:
            if b.type == 'BSDF_PRINCIPLED':
                for l in list(b.inputs['Alpha'].links): m.node_tree.links.remove(l)
                b.inputs['Alpha'].default_value = 1.0
                for k in ('Transmission Weight', 'Coat Weight', 'Subsurface Weight'):
                    try: b.inputs[k].default_value = 0.0
                    except Exception: pass
        try: m.surface_render_method = 'DITHERED'
        except Exception: pass
        try: m.blend_method = 'OPAQUE'
        except Exception: pass

def distance_weights(body, arm, sigma=0.018, skip=('End', 'Eye', '4')):
    """Skin weights from distance to bone segments: each vertex binds to its nearest bone and blends only
    with that bone's parent / children (no bleeding between limbs)."""
    bones = [b for b in arm.data.bones if not any(b.name.endswith(s) or s in b.name and s != '4' for s in skip)
             and not b.name[-1:] == '4']
    segs = {b.name: (arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local) for b in bones}
    nb = {b.name: ({b.parent.name} if b.parent and b.parent.name in segs else set()) | {c.name for c in b.children if c.name in segs} for b in bones}
    def dseg(p, a, b):
        ab = b - a; L2 = ab.dot(ab)
        u = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, (p - a).dot(ab) / L2))
        return (p - (a + ab * u)).length
    for g in list(body.vertex_groups): body.vertex_groups.remove(g)
    groups = {n: body.vertex_groups.new(name=n) for n in segs}
    mw = body.matrix_world
    names = list(segs)
    for v in body.data.vertices:
        p = mw @ v.co
        ds = {n: dseg(p, *segs[n]) for n in names}
        b0 = min(ds, key=ds.get)
        cand = {b0} | nb[b0]
        w = {n: math.exp(-(ds[n] - ds[b0]) / sigma) for n in cand}
        s = sum(w.values())
        for n, x in w.items():
            if x / s > 0.02: groups[n].add([v.index], x / s, 'REPLACE')
    md = body.modifiers.new('Armature', 'ARMATURE'); md.object = arm

def dense_mesh_points(me, spacing):
    vs = [v.co.copy() for v in me.vertices]
    me.calc_loop_triangles()
    out = list(vs)
    for tri in me.loop_triangles:
        a_, b_, c_ = (vs[i] for i in tri.vertices)
        n = int(max((b_ - a_).length, (c_ - a_).length, (c_ - b_).length) / spacing)
        if n < 1: continue
        for i in range(n + 1):
            for j in range(n + 1 - i):
                out.append(a_ + (b_ - a_) * (i / n) + (c_ - a_) * (j / n))
    return out

def hand_weights(body, arm, hands):
    """Anatomical weights in the hands: palm -> hand bone, fingers -> the finger whose line is nearest (joint by
    distance along the finger), thumb -> thumb chain."""
    bones = arm.data.bones
    def seg_d(p, n):
        b = bones[n]; a_ = arm.matrix_world @ b.head_local; c_ = arm.matrix_world @ b.tail_local
        ab = c_ - a_; L2 = ab.dot(ab); u = 0 if L2 < 1e-12 else max(0, min(1, (p - a_).dot(ab) / L2))
        return (p - (a_ + ab * u)).length
    G = {g.name: g for g in body.vertex_groups}
    mw = body.matrix_world
    for S_, h in hands.items():
        sg, wx, kx = h['sg'], h['wx'], h['kx']
        fing = [f'{S_}Hand{F_}{j}' for F_ in ('Index', 'Middle', 'Ring', 'Pinky') for j in (1, 2, 3)]
        thumb = [f'{S_}HandThumb{j}' for j in (1, 2, 3)]
        for v in body.data.vertices:
            p = mw @ v.co
            if p.x * sg < wx - 0.005 or abs(p.z - h['zc']) > 0.09: continue
            for g in list(v.groups):
                n = body.vertex_groups[g.group].name
                if n.startswith(S_) and ('Hand' in n or 'ForeArm' in n): body.vertex_groups[g.group].remove([v.index])
            dt = min(seg_d(p, n) for n in thumb if n in G)
            df = min(seg_d(p, n) for n in fing if n in G)
            if dt < df and dt < 0.03:
                best = min((n for n in thumb if n in G), key=lambda n: seg_d(p, n)); G[best].add([v.index], 1.0, 'REPLACE')
            elif p.x * sg < kx - 0.004:
                u = max(0.0, min(1.0, (p.x * sg - wx) / 0.02))
                G[S_ + 'Hand'].add([v.index], u, 'REPLACE')
                if u < 1: G[S_ + 'ForeArm'].add([v.index], 1 - u, 'REPLACE')
            else:
                best = min((n for n in fing if n in G), key=lambda n: seg_d(p, n)); G[best].add([v.index], 1.0, 'REPLACE')

HANDS = {}

def rig_tpose_obj(name, obj_path, height, ref_fbx=CATH, flip=True):
    """Import a static T-pose model, fit a Wolf3D armature (imported from ref_fbx) to it and bind it with
    automatic (heat) weights. Returns an Actor (kind 'w3d')."""
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=obj_path)
    body = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
    me = body.data; me.transform(body.matrix_world); body.matrix_world = Matrix()
    opaque_materials(body)
    if flip: me.transform(Matrix.Rotation(math.pi, 4, 'Z'))       # model faces +Y: turn it to face -Y
    vs = [v.co for v in me.vertices]
    mn = Vector([min(p[i] for p in vs) for i in range(3)]); mx = Vector([max(p[i] for p in vs) for i in range(3)])
    s = height / (mx.z - mn.z)
    me.transform(Matrix.Scale(s, 4) @ Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))))
    me.update()
    vs = dense_mesh_points(me, 0.008)
    span = max(p.x for p in vs) - min(p.x for p in vs)
    # reference armature
    b2 = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=ref_fbx)
    new = [o for o in bpy.data.objects if o not in b2]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    refm = [o for o in new if o.type == 'MESH'][0]
    bpy.context.view_layer.update()
    rv = [refm.matrix_world @ v.co for v in refm.data.vertices]
    rmn = Vector([min(p[i] for p in rv) for i in range(3)]); rmx = Vector([max(p[i] for p in rv) for i in range(3)])
    rspan = rmx.x - rmn.x; rh = rmx.z - rmn.z
    for o in new:
        if o is not arm: bpy.data.objects.remove(o)
    # fit the armature in edit mode
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.view_layer.objects: o.select_set(False)
    arm.select_set(True)
    M = arm.matrix_world.copy()
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    k = height / rh
    def to_new(p):
        p = M @ p
        q = Vector(((p.x - (rmn.x + rmx.x) / 2) * k, (p.y - (rmn.y + rmx.y) / 2) * k, (p.z - rmn.z) * k))
        return q
    heads = {b.name: to_new(b.head) for b in eb}; tails = {b.name: to_new(b.tail) for b in eb}
    H = height
    def centroid(sel):
        c = [p for p in vs if sel(p)]
        if len(c) < 6: return None
        return sum(c, Vector()) / len(c)
    def subtree(n):
        out = [n]; st = [n]
        while st:
            x = st.pop()
            for c in eb[x].children: out.append(c.name); st.append(c.name)
        return out
    tgt = {n: heads[n].copy() for n in heads}
    # ---- legs from the crotch height
    thigh_z = 0.52 * H; ankle_z = 0.047 * H; knee_z = 0.285 * H      # standard proportions (legs touch: no crotch gap)
    crotch = thigh_z - 0.06
    for S_, sg in (('Left', 1), ('Right', -1)):
        lc = centroid(lambda q: abs(q.z - (crotch - 0.03)) < 0.012 and q.x * sg > 0.01 and abs(q.x) < 0.3)
        for bn, z in ((S_ + 'UpLeg', thigh_z), (S_ + 'Leg', knee_z), (S_ + 'Foot', ankle_z)):
            c = centroid(lambda q: abs(q.z - z) < 0.012 and q.x * sg > 0.01 and abs(q.x) < 0.35)
            if bn.endswith('UpLeg'): c = Vector((lc.x, lc.y, z))
            if bn.endswith('Foot'):
                c = centroid(lambda q: abs(q.z - z) < 0.015 and q.x * sg > 0.01 and abs(q.x) < 0.35 and q.y > (c.y if c else 0) - 0.02) or c
            tgt[bn] = Vector((c.x, c.y, z))
        d = tgt[S_ + 'Foot'] - heads[S_ + 'Foot']
        for n in subtree(S_ + 'Foot')[1:]: tgt[n] = Vector((heads[n].x + d.x, heads[n].y + d.y, heads[n].z))
    # ---- spine: hips just above the hip joints, chain rescaled up to the neck
    hz = thigh_z + 0.06
    h0 = heads['Hips'].z; n0 = heads['Neck'].z
    for n in ('Hips', 'Spine', 'Spine1', 'Spine2'):
        z = hz + (heads[n].z - h0) * (n0 - hz) / (n0 - h0)
        c = centroid(lambda q: abs(q.z - z) < 0.012 and abs(q.x) < 0.13)
        tgt[n] = Vector((0.0, c.y if c else heads[n].y, z))
    for n in ('Neck', 'Head'):
        c = centroid(lambda q: abs(q.z - heads[n].z) < 0.012 and abs(q.x) < 0.1)
        tgt[n] = Vector((0.0, c.y if c else heads[n].y, heads[n].z))
    # ---- arms: wrist from the fingertip reach, elbow halfway, hand subtree scaled to the real hand
    tip = max(p.x for p in vs)
    ref_tip = rspan * k / 2
    for S_, sg in (('Left', 1), ('Right', -1)):
        sh = heads[S_ + 'Arm']
        wx = tip - 0.104 * H; ex = abs(sh.x) + (wx - abs(sh.x)) * 0.5
        for bn, x in ((S_ + 'Arm', abs(sh.x)), (S_ + 'ForeArm', ex), (S_ + 'Hand', wx)):
            c = centroid(lambda q: abs(q.x - sg * x) < 0.012 and abs(q.z - sh.z) < 0.15 and abs(q.y - sh.y) < 0.15)
            tgt[bn] = Vector((sg * x, c.y if c else sh.y, c.z if c else sh.z))
        # fingers and thumb rebuilt from the model's own T-pose hand (palm down, thumb toward -Y)
        w1 = tgt[S_ + 'Hand']; L = tip - wx
        kx = wx + 0.47 * L                                   # knuckle line
        sl = [q for q in vs if abs(q.x * sg - (kx + 0.12 * L)) < 0.006 and abs(q.z - w1.z) < 0.08 and abs(q.y - w1.y) < 0.12]
        ys = sorted(q.y for q in sl)
        if len(ys) > 8:
            gaps = sorted(((ys[i + 1] - ys[i], i) for i in range(len(ys) - 1)), reverse=True)[:3]
            cuts = sorted(i for g, i in gaps if g > 0.003)
            groups = []; st_ = 0
            for c_ in cuts + [len(ys) - 1]:
                groups.append(ys[st_:c_ + 1]); st_ = c_ + 1
            if len(groups) == 4:
                fy = [sum(g) / len(g) for g in groups]
            else:
                y0_, y1_ = ys[0], ys[-1]; fy = [y0_ + (k + 0.5) * (y1_ - y0_) / 4 for k in range(4)]
        else:
            fy = [w1.y - 0.03 + 0.02 * k for k in range(4)]
        zc = sum(q.z for q in sl) / len(sl) if sl else w1.z
        flen = {'Index': 0.5, 'Middle': 0.53, 'Ring': 0.5, 'Pinky': 0.42}
        for k, F_ in enumerate(('Index', 'Middle', 'Ring', 'Pinky')):
            seg_ = [0.0, 0.42, 0.72, 1.0]
            ln = L * flen[F_]
            for j in range(4):
                x_ = kx + ln * seg_[j]
                tgt[f'{S_}Hand{F_}{j + 1}'] = Vector((sg * x_, fy[k], zc + 0.004))
        # thumb: from the wrist toward the front (-Y), slightly down and outward
        HANDS[S_] = dict(sg=sg, wx=wx, kx=kx, L=L, fy=fy, zc=zc)
        th0 = Vector((sg * (wx + 0.12 * L), fy[0] + 0.004, zc - 0.012))
        tdir = Vector((sg * 0.55, -0.75, -0.25)).normalized()
        for j, d_ in enumerate((0.0, 0.2, 0.37, 0.52)):
            tgt[f'{S_}HandThumb{j + 1}'] = th0 + tdir * (L * d_)
    for b in eb:
        b.head = tgt[b.name]
    for b in eb:   # tails follow the fitted child heads where there is a single child
        ch = [c for c in b.children]
        if b.name.endswith('Hand') and (b.name.replace('Hand', 'HandMiddle1')) in eb:
            b.tail = eb[b.name.replace('Hand', 'HandMiddle1')].head
        elif len(ch) == 1: b.tail = ch[0].head
        else: b.tail = b.head + (tails[b.name] - heads[b.name])
        if (b.tail - b.head).length < 1e-3: b.tail = b.head + Vector((0, 0, 0.02))
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.matrix_world = Matrix()
    for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)    # pose = the fitted rest (T-pose)
    # bind with distance-based weights (heat weighting fails on this multi-piece model)
    bpy.context.view_layer.update()
    distance_weights(body, arm)
    hand_weights(body, arm, HANDS)
    body.name = name + '_body'; arm.name = name + '_Armature'
    return body, arm

class RiggedActor(Actor):
    """Actor built from an already-imported (body, armature) pair (used for the auto-rigged model)."""
    def __init__(self, name, body, arm, kind='w3d'):
        # mimic Actor.__init__ without importing
        self.name, self.kind = name, kind
        self.objs = [body, arm]; self.arm = arm; self.meshes = [body]
        self.root = empty(name + '_ROOT')
        arm.parent = self.root; body.parent = arm; body.matrix_parent_inverse = Matrix()
        bpy.context.view_layer.update()
        self.map = lib.w3d_map()
        arm.data.pose_position = 'POSE'
        for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
        self.C = self.root.matrix_world.inverted() @ arm.matrix_world; self.Ci = self.C.inverted()
        self.rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}
        self.base = {pb.name: pb.matrix.copy() for pb in arm.pose.bones}
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in arm.data.bones}
        self.children = {b.name: [c.name for c in b.children] for b in arm.data.bones}
        self.order = [b.name for b in arm.data.bones]
        depth = {}
        for n in self.order:
            p = self.parent[n]; depth[n] = 0 if p is None else depth[p] + 1
        self.order.sort(key=lambda n: depth[n])
        self.frames = {}; self.animated = set(); self.reset()
        self.ankle_h = {s: self.P(s + 'foot').z for s in 'LR'}
        self.foot_vec = {s: self.P(s + 'toe') - self.P(s + 'foot') for s in 'LR'}
        self.hip_h = self.P('hips').z
        self.leg_len = {s: (self.P(s + 'shin') - self.P(s + 'thigh')).length + (self.P(s + 'foot') - self.P(s + 'shin')).length for s in 'LR'}
        self.palm_rest = {}
        self.head_top = 0
        self.sole = 0.012
        # the shoe soles sit below what the ankle height suggests: measure the lowest foot point
        vs = eval_verts(body); low = min(v.z for v in vs)
        self.sole = 0.012 + max(0.0, -low) if False else 0.012

# ---------------------------------------------------------------- camera paths
def cam_keys(cam, f0, f1, keys, shake=None, seed=1):
    """keys: list of (frame, eye, target, roll_deg, lens). Smooth Catmull-Rom through eyes/targets,
    linear-smooth roll and lens. shake: fn(frame) -> amplitude (m) of handheld shake."""
    fr = [k[0] for k in keys]
    E = [Vector(k[1]) for k in keys]; T = [Vector(k[2]) for k in keys]
    R = [k[3] for k in keys]; Ls = [k[4] for k in keys]
    rng = random.Random(seed)
    ph = [rng.random() * 50 for _ in range(9)]
    prev = None
    for f in range(f0, f1 + 1):
        # segment
        i = 0
        while i < len(fr) - 2 and f >= fr[i + 1]: i += 1
        u = (f - fr[i]) / max(1e-6, fr[i + 1] - fr[i]); u = max(0.0, min(1.0, u))
        p0, p1, p2, p3 = E[max(i - 1, 0)], E[i], E[i + 1], E[min(i + 2, len(E) - 1)]
        def cr(a, b, c, d, t):
            return 0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3)
        e = cr(p0, p1, p2, p3, u)
        t = cr(T[max(i - 1, 0)], T[i], T[i + 1], T[min(i + 2, len(T) - 1)], u)
        su = u * u * (3 - 2 * u)
        roll = math.radians(R[i] + (R[i + 1] - R[i]) * su)
        lens = Ls[i] + (Ls[i + 1] - Ls[i]) * su
        if shake:
            a = shake(f)
            if a > 0:
                tt = f / FPS
                d = Vector((math.sin(tt * 37 + ph[0]) + 0.6 * math.sin(tt * 61 + ph[1]),
                            math.sin(tt * 41 + ph[2]) + 0.6 * math.sin(tt * 67 + ph[3]),
                            math.sin(tt * 43 + ph[4]) + 0.6 * math.sin(tt * 71 + ph[5])))
                e = e + d * a
                t = t + d * a * 0.6
                roll += math.radians(a * 60 * math.sin(tt * 29 + ph[6]))
        cam.location = e
        r = look_rot(e, t, roll)
        if prev is not None: r.make_compatible(prev)
        prev = r
        cam.rotation_euler = r
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)

def beat_shake(beats, amp=0.05, decay=6.0):
    """Shake amplitude function: sharp decaying shake after each beat frame."""
    def fn(f):
        a = 0.0
        for b, s in beats:
            if f >= b: a = max(a, amp * s * math.exp(-(f - b) / decay))
        return a
    return fn

def keyed_visibility(o, ranges, total=(0, 2000)):
    """Show object only inside the given frame ranges (list of (a, b))."""
    def setv(f, vis):
        o.hide_render = not vis; o.hide_viewport = not vis
        o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
    setv(total[0], False)
    for a, b in ranges:
        setv(a, True); setv(b + 1, False)
    ad = o.animation_data
    if ad and ad.action:
        for fc in lib.all_fcurves(ad.action):
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

# ---------------------------------------------------------------- simple poses
def fwd(yaw): return Vector((math.sin(yaw), -math.cos(yaw), 0))
def left(yaw): return Vector((math.cos(yaw), math.sin(yaw), 0))

def arms_hang(a, yaw, swingL=0.0, swingR=0.0, curl=0.35, elbow=0.3, spread=0.12):
    F, Lt = fwd(yaw), left(yaw)
    for s, sg, sw in (('L', 1, swingL), ('R', -1, swingR)):
        d = Vector((0, 0, -1)) * math.cos(sw) + F * math.sin(sw) + Lt * sg * spread
        a.aim(s + 'arm', s + 'fore', d)
        e = sw + elbow
        d2 = Vector((0, 0, -1)) * math.cos(e) + F * math.sin(e) + Lt * sg * 0.05
        a.aim(s + 'fore', s + 'hand', d2)
        a.hand(s, d2, -Lt * sg + F * 0.2)
        a.curl(s, curl, thumb=curl * 0.8)

def stand(a, pos, yaw, stance=0.11, pitch=0.0, hip_drop=0.02, foot_fwd=(0.0, 0.0)):
    a.reset()
    F, Lt = fwd(yaw), left(yaw)
    a.place(Vector(pos) + Vector((0, 0, a.hip_h - hip_drop + 0.012)), yaw, pitch)
    for s, sg, ff in (('L', 1, foot_fwd[0]), ('R', -1, foot_fwd[1])):
        ank = Vector(pos) + Lt * sg * stance + F * ff
        ank.z = Vector(pos).z + a.ankle_h[s] + getattr(a, 'sole', 0.012)
        a.leg(s, ank, F)

def hand_frame(a, s):
    """(palm centre, fingers dir, lateral (toward index), palm normal) in character space."""
    h = a.P(s + 'hand'); m1 = a.P(s + 'middle1')
    f = (m1 - h).normalized()
    l = (a.P(s + 'index1') - a.P(s + 'pinky1')).normalized()
    n = a.cur_palm(s)
    c = h + (m1 - h) * 0.75
    return c, f, l, n

def place_in_hand(a, s, obj, grip_axis_local=Vector((0, 0, 1)), aim_local=Vector((0, -1, 0)), palm_off=0.024, along=0.0):
    """Put `obj` (whose local origin is the centre of its handle) in the hand: handle axis along the palm's
    index->pinky line, `aim_local` along the fingers' direction, handle centre `palm_off` in front of the
    palm. Uses the actor's current working pose; the object is parented to the hand bone."""
    c, f, l, n = hand_frame(a, s)
    W = a.root.matrix_world
    X3 = W.to_3x3()
    ga = (X3 @ l).normalized()                     # grip axis (toward the index side)
    am = (X3 @ f); am = (am - ga * am.dot(ga)).normalized()
    third = am.cross(ga)
    gl = Vector(grip_axis_local).normalized(); al = Vector(aim_local).normalized(); tl = al.cross(gl)
    Mw = Matrix((ga, am, third)).transposed(); Ml = Matrix((gl, al, tl)).transposed()
    R = Mw @ Ml.inverted()
    p = W @ (c + n * palm_off + f * along)
    sc = obj.scale.copy()
    obj.matrix_world = Matrix.Translation(p) @ R.to_4x4() @ Matrix.Diagonal((*sc, 1))
    bpy.context.view_layer.update()
    lib.bone_parent(obj, a.arm, a.map[s + 'hand'])


# ---------------------------------------------------------------- footstep gait (from the Chaim short)
def smooth(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def gait(a, plants, f0, f1, swing=7, lift=0.09, yaw_fn=None, pitch=0.12, bob=0.025, arm_amp=0.45,
         hip_extra=None, upper=None, sound=None, look=None):
    """Footstep-driven walk. plants: list of (side, ankle point on the surface, frame landed); the first entry
    of each side is its starting plant. Feet never slide; hips are kept low enough for both legs to reach."""
    by = {'L': [], 'R': []}
    for s, p, fl in plants: by[s].append((fl, Vector(p)))
    for s in by: by[s].sort(key=lambda x: x[0])
    def foot_at(s, f):
        lst = by[s]; prev = lst[0]
        for k, (fl, p) in enumerate(lst):
            if fl <= f: prev = (fl, p); continue
            lo = fl - swing
            if f <= lo: return prev[1].copy(), 0.0
            u = (f - lo) / swing
            dz = p.z - prev[1].z
            q = prev[1].lerp(p, smooth(u))
            q.z = prev[1].z + dz * smooth(min(1.0, u * 2.2)) + lift * math.sin(math.pi * u)
            return q, u
        return prev[1].copy(), 0.0
    a.reset(); hip_above_thigh = a.hip_h - (a.P('Lthigh').z + a.P('Rthigh').z) / 2     # hips joint sits above the thigh joints
    for f in range(f0, f1 + 1):
        fl_, ul = foot_at('L', f); fr_, ur = foot_at('R', f)
        yaw = yaw_fn(f) if yaw_fn else 0.0
        F, Lt = fwd(yaw), left(yaw)
        mid = (fl_ + fr_) / 2
        hx = mid + F * 0.03
        want = (fl_.z + fr_.z) / 2 + a.hip_h * 0.965 - bob * (0.5 - 0.5 * math.cos(2 * math.pi * (ul + ur)))
        lim = 1e9
        for s, sg, fp in (('L', 1, fl_), ('R', -1, fr_)):
            hipj = hx + Lt * sg * 0.09
            dxy = (Vector((fp.x, fp.y, 0)) - Vector((hipj.x, hipj.y, 0))).length
            L = a.leg_len[s] * 0.985
            lim = min(lim, fp.z + a.ankle_h[s] + math.sqrt(max(0.0, L * L - dxy * dxy)) + hip_above_thigh)
        hz = min(want, lim - 0.01)
        hips = Vector((hx.x, hx.y, hz))
        if hip_extra: hips += hip_extra(f)
        a.reset()
        a.place(hips, yaw, pitch)
        for s, fp in (('L', fl_), ('R', fr_)):
            ank = fp.copy(); ank.z += a.ankle_h[s] + getattr(a, 'sole', 0.012)
            a.leg(s, ank, F)
        rel = (fl_ - fr_).dot(F)
        sw = max(-1, min(1, rel / 0.5)) * arm_amp
        if upper: upper(a, f, yaw, sw)
        else: arms_hang(a, yaw, swingL=-sw, swingR=sw, curl=0.4)
        if look: a.look(look(f))
        else: a.look(F + Vector((0, 0, -0.1)))
        a.commit(f)
    if sound is not None:
        for s in by:
            for fl, p in by[s][1:]:
                if f0 <= fl <= f1: sound.append(fl)

def steps_line(start, direction, n, stride, f_start, f_step, stance=0.11, first='L', z=0.0):
    """Plants for walking n steps along `direction` from `start` (feet start side by side)."""
    d = Vector(direction).normalized(); lat = Vector((-d.y, d.x, 0))
    pl = [('L', Vector(start) + lat * stance + Vector((0, 0, z)), f_start - 100), ('R', Vector(start) - lat * stance + Vector((0, 0, z)), f_start - 100)]
    side = first
    for i in range(n):
        k = i + 1
        dist = stride * k if i < n - 1 else stride * (k - 0.5)
        sg = 1 if side == 'L' else -1
        pl.append((side, Vector(start) + d * dist + lat * sg * stance + Vector((0, 0, z)), f_start + f_step * k))
        side = 'R' if side == 'L' else 'L'
    # closing step: the trailing foot comes alongside
    last = pl[-1]; other = 'R' if last[0] == 'L' else 'L'; sg = 1 if other == 'L' else -1
    end = Vector(start) + d * stride * (n - 0.5) + lat * sg * stance + Vector((0, 0, z))
    pl.append((other, end, f_start + f_step * (n + 1)))
    return pl

def emissive_fade_mat(name, col, strength=6.0, axis=2, invert=False, power=1.6):
    """Emission that fades along an object-space axis (0..1 over the generated coordinate), via alpha mix."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = strength
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    g = sep.outputs[axis]
    if invert:
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
        nt.links.new(g, inv.inputs[1]); g = inv.outputs[0]
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = power
    nt.links.new(g, pw.inputs[0]); nt.links.new(pw.outputs[0], mul.inputs[0]); nt.links.new(oi.outputs['Alpha'], mul.inputs[1])
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mul.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m

def key_alpha(o, f, alpha):
    o.color = (o.color[0], o.color[1], o.color[2], alpha); o.keyframe_insert('color', frame=f)

def detach(o):
    """Unparent `o` keeping its world placement, and move its origin to the centre of its mesh (so it can fly
    and tumble about itself). Returns the new world centre."""
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = None; o.matrix_world = mw
    me = o.data
    me.transform(mw); o.matrix_world = Matrix()
    vs = [v.co for v in me.vertices]
    c = Vector(((min(v.x for v in vs) + max(v.x for v in vs)) / 2, (min(v.y for v in vs) + max(v.y for v in vs)) / 2,
                (min(v.z for v in vs) + max(v.z for v in vs)) / 2))
    me.transform(Matrix.Translation(-c)); o.location = c
    for ch in o.children:
        ch.matrix_parent_inverse = Matrix.Translation(-c) @ ch.matrix_parent_inverse
    bpy.context.view_layer.update()
    return c

def ground_fix(actor, frames, floor=0.0, clearance=0.004):
    """Keyframe the actor's root height so its lowest evaluated point sits `clearance` above the floor on
    the given frames (for falls / lying poses where the pose engine can't see the mesh)."""
    sc = bpy.context.scene
    base = actor.root.location.copy()
    for f in frames:
        actor.root.location = base; actor.root.keyframe_insert('location', frame=f)
    for f in frames:
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); z = 1e9
        for o in actor.meshes:
            me = o.evaluated_get(dg).to_mesh()
            z = min(z, min((o.matrix_world @ v.co).z for v in me.vertices)); o.evaluated_get(dg).to_mesh_clear()
        actor.root.location = base + Vector((0, 0, floor + clearance - z)); actor.root.keyframe_insert('location', frame=f)

def swap_to_free_copy(o, at_frame):
    """Hide a bone-parented object from `at_frame` on and return a free (detached, re-centred) copy that
    takes over from that frame: the original stays exactly on the head until then."""
    sc = bpy.context.scene; sc.frame_set(at_frame); bpy.context.view_layer.update()
    c = o.copy(); c.data = o.data.copy(); link(c)
    c.parent = o.parent; c.parent_type = o.parent_type; c.parent_bone = o.parent_bone; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    c.matrix_world = o.matrix_world.copy()
    detach(c)
    keyed_visibility(o, [(-100000, at_frame - 1)])
    keyed_visibility(c, [(at_frame, 100000)])
    return c


# ---------------------------------------------------------------- facial hair, uniform parts
def _head_bvh(actor, parts):
    O, X, Y, Z = head_frame(actor)
    dg = bpy.context.evaluated_depsgraph_get(); Ri = actor.root.matrix_world.inverted()
    vs, ps = [], []
    for o in actor.meshes:
        if not part_match(o, parts): continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = Ri @ o.matrix_world
        off = len(vs)
        for vv in me.vertices:
            p = mw @ vv.co; vs.append(Vector(((p - O).dot(X), (p - O).dot(Y), (p - O).dot(Z))))
        ps += [tuple(i + off for i in p.vertices) for p in me.polygons]
        oe.to_mesh_clear()
    Mh = Matrix(((X.x, Y.x, Z.x, O.x), (X.y, Y.y, Z.y, O.y), (X.z, Y.z, Z.z, O.z), (0, 0, 0, 1)))
    return BVHTree.FromPolygons(vs, ps), vs, Mh

def hair_mat(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.8
    nz = m.node_tree.nodes.new('ShaderNodeTexWave'); nz.inputs['Scale'].default_value = 160; nz.inputs['Distortion'].default_value = 8
    nz.bands_direction = 'Z' if hasattr(nz, 'bands_direction') else nz.bands_direction
    bp = m.node_tree.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6
    m.node_tree.links.new(nz.outputs['Fac'], bp.inputs['Height']); m.node_tree.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

def beard(actor, name, col=(0.12, 0.08, 0.05), parts=('Avatar', 'Head', 'Skin_Head'), side_whiskers=True):
    """Full beard + side whiskers: a shell over the jaw, chin and cheeks (rays toward the head axis), thicker
    at the chin, leaving the mouth free; parented to the head bone."""
    actor.reset()
    bvh, vs, Mh = _head_bvh(actor, parts)
    top = max(v.z for v in vs if abs(v.x) < 0.03 and v.y < 0.05)
    mid = [v for v in vs if abs(v.x) < 0.01 and v.z > top - 0.2]
    nose = min(mid, key=lambda v: v.y)
    z_mouth = nose.z - 0.026; z_chin = nose.z - 0.068; z_ear = nose.z + 0.035
    cy = sum(v.y for v in vs if v.z > top - 0.15) / max(1, len([v for v in vs if v.z > top - 0.15]))
    na, nz = 37, 16
    angs = [math.radians(-110 + 220 * i / (na - 1)) for i in range(na)]       # 0 = front (-y)
    zs = [z_chin - 0.012 + (z_ear - (z_chin - 0.012)) * k / (nz - 1) for k in range(nz)]
    grid = {}
    for i, a in enumerate(angs):
        d = Vector((math.sin(a), -math.cos(a), 0))
        for k, z in enumerate(zs):
            front = abs(a) < math.radians(55)
            inc = (z < z_mouth - 0.008) if front else (side_whiskers and z < z_ear and abs(a) < math.radians(105))
            if not inc: continue
            org = Vector((0, cy, z)) + d * 0.3
            hit = bvh.ray_cast(org, -d, 0.3)
            if hit[0] is None: continue
            chin = max(0.0, 1 - abs(a) / math.radians(70)) * max(0.0, 1 - (z - (z_chin - 0.012)) / 0.06)
            th = 0.009 + 0.02 * chin
            grid[(i, k)] = (hit[0] + d * th, hit[0] - d * 0.003)           # outward = back along the ray
    bm = bmesh.new(); outv = {}; inv = {}
    for key, (po, pi) in grid.items():
        outv[key] = bm.verts.new(po); inv[key] = bm.verts.new(pi)
    for i in range(na - 1):
        for k in range(nz - 1):
            q = [(i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)]
            if all(x in outv for x in q):
                bm.faces.new([outv[x] for x in q]); bm.faces.new([inv[x] for x in reversed(q)])
    # close the open edges (outer shell to inner shell)
    bm.edges.ensure_lookup_table()
    def boundary(vmap):
        return {e for e in bm.edges if len(e.link_faces) == 1 and e.verts[0] in vmap.values()}
    rev_o = {v: k for k, v in outv.items()}
    for e in list(bm.edges):
        if len(e.link_faces) == 1 and e.verts[0] in rev_o and e.verts[1] in rev_o:
            a_, b_ = rev_o[e.verts[0]], rev_o[e.verts[1]]
            try: bm.faces.new((e.verts[1], e.verts[0], inv[a_], inv[b_]))
            except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.transform(bm, matrix=Mh, verts=bm.verts)
    o = mesh_obj(name, bm, hair_mat(name + '_m', col), smooth=True)
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    o.parent = actor.root; bpy.context.view_layer.update(); lib.bone_parent(o, actor.arm, actor.map['head'])
    return o

def surface_point(actor, origin, direction, parts=None):
    """Ray from origin (character space) along direction onto the actor's evaluated meshes; returns (point, normal)."""
    dg = bpy.context.evaluated_depsgraph_get(); Ri = actor.root.matrix_world.inverted(); best = None
    for o in actor.meshes:
        if parts and not part_match(o, parts): continue
        oe = o.evaluated_get(dg); M = Ri @ o.matrix_world; Mi = M.inverted()
        ok, loc, nor, idx = oe.ray_cast(Mi @ origin, (Mi.to_3x3() @ direction).normalized())
        if ok:
            p = M @ loc
            if best is None or (p - origin).length < (best[0] - origin).length:
                best = (p, (M.to_3x3() @ nor).normalized())
    return best

def attach(actor, o, logical):
    o.parent = actor.root; bpy.context.view_layer.update(); lib.bone_parent(o, actor.arm, actor.map[logical])

def epaulets(actor, name, gold=None):
    """Gold epaulets lying on top of each shoulder (between the neck and the shoulder joint), with a short
    fringe on the outer edge; attached to the upper arm so they follow it."""
    gold = gold or mat('gold', (0.85, 0.62, 0.18), 0.3, metal=1.0)
    out = []
    for s, sg in (('L', 1), ('R', -1)):
        sh = actor.P(s + 'arm'); nk = actor.P('neck')
        c = sh.lerp(nk, 0.35); c.y = sh.y
        hit = surface_point(actor, c + Vector((0, 0, 0.4)), Vector((0, 0, -1)))
        if hit is None: continue
        p, n = hit
        pad = cyl(f'{name}_{s}_pad', 0.045, 0.01, (0, 0, 0), gold, seg=24); pad.scale = (1.35, 0.85, 1)
        pad.location = p + Vector((0, 0, 0.001))
        pad.rotation_euler = (0, sg * 0.3, 0)
        parts = [pad]
        for i in range(9):          # fringe hanging on the outer shoulder, touching the sleeve
            yy = p.y - 0.035 + 0.07 * i / 8
            hit2 = surface_point(actor, Vector((sg * 0.6, yy, p.z - 0.03)), Vector((-sg, 0, 0)))
            if hit2 is None: continue
            q = hit2[0] + Vector((sg * 0.004, 0, 0))
            parts.append(cyl(f'{name}_{s}_fr{i}', 0.004, 0.035, q + Vector((0, 0, -0.015)), gold, seg=6))
        for o in parts:
            attach(actor, o, s + 'arm'); out.append(o)
    return out

def buttons(actor, name, rows=(-0.055, 0.055), n=6, brass=None):
    brass = brass or mat('brass_btn', (0.8, 0.6, 0.2), 0.25, metal=1.0)
    out = []
    chest = actor.P('chest'); hips = actor.P('hips')
    for k in range(n):
        z = hips.z + 0.12 + (chest.z + 0.12 - hips.z - 0.12) * k / (n - 1)
        for x in rows:
            hit = surface_point(actor, Vector((x, -0.5, z)), Vector((0, 1, 0)))
            if hit is None: continue
            p, nrm = hit
            b = sphere(f'{name}_{k}_{x}', 0.008, p + nrm * 0.004, brass, seg=10); b.scale = (1, 1, 0.6)
            b.rotation_euler = nrm.to_track_quat('Z', 'Y').to_euler()
            attach(actor, b, 'chest' if z > (hips.z + chest.z) / 2 else 'spine'); out.append(b)
    return out

def sword(actor, name, side='L'):
    """Ceremonial sword in a scabbard at the hip, hanging back and out (clear of the leg)."""
    steel = mat('sword_steel', (0.7, 0.7, 0.72), 0.2, metal=1.0); sc = mat('scabbard', (0.05, 0.05, 0.06), 0.4, metal=0.3)
    gold = mat('gold', (0.85, 0.62, 0.18), 0.3, metal=1.0)
    sg = 1 if side == 'L' else -1
    hip = actor.P('hips')
    hit = surface_point(actor, hip + Vector((sg * 0.5, 0.0, -0.02)), Vector((-sg, 0, 0)))
    p = hit[0] if hit else hip + Vector((sg * 0.18, 0, 0))
    root = empty(name, p + Vector((sg * 0.035, 0.02, 0)))
    blade = box(f'{name}_scabbard', (0.022, 0.012, 0.7), (0, 0, -0.35), sc, bevel=0.004); blade.parent = root
    tip = cyl(f'{name}_tip', 0.012, 0.03, (0, 0, -0.73), gold, seg=10); tip.parent = root
    grip = cyl(f'{name}_grip', 0.011, 0.11, (0, 0, 0.02), mat('grip', (0.9, 0.88, 0.8), 0.5), seg=10); grip.parent = root
    guard = box(f'{name}_guard', (0.09, 0.012, 0.012), (0, 0, 0.02), gold); guard.parent = root
    pommel = sphere(f'{name}_pommel', 0.016, (0, 0, 0.135), gold, seg=10); pommel.parent = root
    root.rotation_euler = (math.radians(-38), math.radians(sg * 12), 0)        # hangs back and out
    attach(actor, root, 'hips')
    return root

def plume(actor, hat, name, col=(0.95, 0.95, 0.95)):
    """White feather plume: a flat, tapering, curved feather rising from the front of the crown and arching back."""
    top = hat['top_z']; Mh = Matrix(hat['frame'])
    bm = bmesh.new(); n = 16; rows = []
    for k in range(n + 1):
        u = k / n
        ang = math.radians(10 + 95 * u)                      # rises then arches back
        c = Vector((0.0, -0.05 + 0.13 * (1 - math.cos(ang)) * 0.9, top - 0.03 + 0.15 * math.sin(ang) * 0.9))
        w = 0.035 * math.sin(math.pi * min(1.0, u * 1.05)) + 0.003
        rows.append([bm.verts.new(c + Vector((-w, 0, 0))), bm.verts.new(c + Vector((0, 0, 0.006))), bm.verts.new(c + Vector((w, 0, 0)))])
    for r0, r1 in zip(rows[:-1], rows[1:]):
        bm.faces.new((r0[0], r0[1], r1[1], r1[0])); bm.faces.new((r0[1], r0[2], r1[2], r1[1]))
    bmesh.ops.transform(bm, matrix=Mh, verts=bm.verts)
    m = fabric(name + '_m', col, rough=0.95, noise=0.25, scale=400)
    o = mesh_obj(name, bm, m, smooth=True)
    so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.003
    o.parent = actor.root; bpy.context.view_layer.update(); lib.bone_parent(o, actor.arm, actor.map['head'])
    return o
