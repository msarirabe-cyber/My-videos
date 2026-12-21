"""Bokito video - shared building kit for the zoo sets (zoo_berlin, zoo_rotterdam).

Re-uses the gorilla-burp set code (gorilla_burp_short/scripts/bz_set.py) for concrete, paving, steel, Poly Haven
props, grass and trees, and adds: a capture helper that puts everything a set builds into its own collection under a
root empty at `origin`, the thick laminated zoo glass (RESEARCH.md "glass"), logs, straw, murky moat water and
wet stone. Nothing scene-wide is set here.
"""
import bpy, bmesh, math, random, os, sys
import numpy as np
from mathutils import Vector, Matrix, noise

REPO = '/home/user/My-videos'
sys.path.insert(0, f'{REPO}/gorilla_burp_short/scripts')
import bz_set as B          # noqa: E402  (helpers: new_mat, node, mixc, math_, ramp, bevel_box, tube, materials, PH libs)

PH = f'{REPO}/panther_short/set/ph'
link, node, mixc, math_, ramp, new_mat, img = B.link, B.node, B.mixc, B.math_, B.ramp, B.new_mat, B.img
smoothstep = B.smoothstep


# ---------------------------------------------------------------- capture: everything into one collection, offset by origin
class Capture:
    """with Capture('zoo_berlin', origin) as cap: ... build at local coords ...
    Afterwards every new object is moved into collection `name` and every new parentless object is parented to the
    root empty `<name>_root` at `origin`, so the whole set moves together. cap.w(p) gives the world point of a local p."""
    def __init__(self, name, origin):
        self.name = name; self.origin = Vector(origin)

    def __enter__(self):
        sc = bpy.context.scene
        self.coll = bpy.data.collections.new(self.name); sc.collection.children.link(self.coll)
        self.before = set(bpy.data.objects); self.before_colls = set(bpy.data.collections)
        return self

    def w(self, p):
        return self.origin + Vector(p)

    def __exit__(self, *a):
        if a[0] is not None: return False
        root = bpy.data.objects.new(self.name + '_root', None); self.coll.objects.link(root)
        root.location = self.origin; self.root = root
        new = [o for o in bpy.data.objects if o not in self.before and o is not root]
        libs = [c for c in bpy.data.collections if c not in self.before_colls and c is not self.coll]
        lib_objs = set(o for c in libs for o in c.objects)
        for o in new:
            if o in lib_objs: continue                      # instance libraries stay in their hidden collections
            for c in list(o.users_collection): c.objects.unlink(o)
            self.coll.objects.link(o)
            if o.parent is None: o.parent = root
        # hidden instance libraries: keep them out of the render but owned by the set (child collections, excluded)
        for c in libs:
            for p in list(bpy.data.collections) + [bpy.context.scene.collection]:
                if c.name in p.children: p.children.unlink(c)
            self.coll.children.link(c)
        bpy.context.view_layer.update()
        lc = _find_lc(bpy.context.view_layer.layer_collection, self.coll.name)
        for ch in lc.children:
            if ch.collection in libs: ch.exclude = True
        return False


def _find_lc(lc, name):
    if lc.name == name: return lc
    for ch in lc.children:
        r = _find_lc(ch, name)
        if r: return r


# ---------------------------------------------------------------- generic meshes
def mesh_obj(name, verts, faces, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = smooth
    return link(bpy.data.objects.new(name, me))


def box(name, x0, x1, y0, y1, z0, z1, mat=None, bev=0.01, segs=2):
    o = B.bevel_box(name, x0, x1, y0, y1, z0, z1, bev=bev, segs=segs)
    if mat: o.data.materials.append(mat)
    return o


def tube(name, p0, p1, r, mat=None, verts=20):
    o = B.tube(name, p0, p1, r, verts=verts)
    if mat: o.data.materials.append(mat)
    return o


# ---------------------------------------------------------------- thick laminated zoo glass (RESEARCH.md section 2)
def handprint_image(name='zoo_handprints', size=1024, prints=((0.30, 0.42, 0.9, 0.0), (0.62, 0.55, 1.0, 0.3), (0.47, 0.18, 0.7, -0.2),
                                                             (0.80, 0.30, 0.85, 0.15)), seed=4):
    """a soft grey smudge mask with a few hand prints (palm + 5 fingers, greasy, broken up by noise), packed in the .blend.
    prints = (u, v, size, rotation) in 0..1 image space."""
    if name in bpy.data.images: return bpy.data.images[name]
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size] / size
    m = np.zeros((size, size), np.float32)
    def blob(cx, cy, rx, ry, ang, w):
        ca, sa = math.cos(ang), math.sin(ang)
        dx, dy = xx - cx, yy - cy
        u = (dx * ca + dy * sa) / rx; v = (-dx * sa + dy * ca) / ry
        return w * np.clip(1.0 - (u * u + v * v), 0, 1) ** 0.6
    for (cx, cy, s, rot) in prints:
        S = 0.06 * s
        m = np.maximum(m, blob(cx, cy, 0.55 * S, 0.62 * S, rot, 0.8))                 # palm
        fingers = ((-0.42, 0.95, 0.15, 0.55, 0.35), (-0.15, 1.15, 0.15, 0.62, 0.08), (0.12, 1.18, 0.15, 0.64, -0.04),
                   (0.38, 1.05, 0.14, 0.55, -0.18), (-0.75, 0.15, 0.15, 0.48, 1.0))      # 4 fingers + thumb (x, y, w, h, tilt)
        ca, sa = math.cos(rot), math.sin(rot)
        for fx, fy, fw, fh, tilt in fingers:
            px, py = fx * S, fy * S
            m = np.maximum(m, blob(cx + px * ca - py * sa, cy + px * sa + py * ca, fw * S, fh * S, rot + tilt, 0.75))
    # greasy streaks/noise: break the prints up and add a faint general haze
    n = rng.random((size // 16, size // 16)).astype(np.float32)
    n = np.kron(n, np.ones((16, 16), np.float32))
    k = np.ones(31, np.float32) / 31
    n = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 0, n); n = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, n)
    fine = rng.random((size, size)).astype(np.float32)
    m = m * (0.55 + 0.45 * n) * (0.7 + 0.3 * fine) + 0.05 * n
    m = np.clip(m, 0, 1)
    im = bpy.data.images.new(name, size, size, alpha=False, float_buffer=False)
    px = np.ones((size, size, 4), np.float32); px[..., 0] = px[..., 1] = px[..., 2] = m
    im.pixels.foreach_set(px.ravel()); im.colorspace_settings.name = 'Non-Color'; im.pack()
    return im


def glass_material(name='zoo_glass', smudge=0.15, tint=(0.92, 1.0, 0.95)):
    """Principled glass (rough 0, transmission 1, IOR 1.5, faint green tint so only the 5 cm edges look green) +
    sparse greasy hand prints at child/adult height (10-20 %) + the shadow-ray fix so the glass doesn't cast a dark shadow."""
    m, nt, b = new_mat(name)
    b.inputs['Base Color'].default_value = (*tint, 1); b.inputs['Roughness'].default_value = 0.0
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.15   # 1.5 mirrored the brick path as a hard band over dark fur (Dec 20); a flat 5 cm pane shows no refraction anyway
    b.inputs['Specular IOR Level'].default_value = 0.3      # faint reflections (anti-reflective zoo glass), not a mirror
    out = nt.nodes['Material Output']
    # smudge layer (greasy film: rougher, slightly milky)
    tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping')
    nt.links.new(tc.outputs['UV'], mp.inputs[0])
    it = nt.nodes.new('ShaderNodeTexImage'); it.image = handprint_image(); it.extension = 'REPEAT'
    nt.links.new(mp.outputs[0], it.inputs[0])
    fac = math_(nt, 'MULTIPLY', it.outputs['Color'], smudge, clamp=True)
    dirt = nt.nodes.new('ShaderNodeBsdfPrincipled')
    dirt.inputs['Base Color'].default_value = (0.8, 0.8, 0.78, 1); dirt.inputs['Roughness'].default_value = 0.45
    dirt.inputs['Transmission Weight'].default_value = 0.85; dirt.inputs['IOR'].default_value = 1.5
    mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(fac, mx.inputs[0])
    nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(dirt.outputs[0], mx.inputs[2])
    # shadow rays pass (lightly grey) so the room behind the glass isn't darkened
    lp = nt.nodes.new('ShaderNodeLightPath'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    tr.inputs['Color'].default_value = (0.9, 0.95, 0.92, 1)
    mx2 = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lp.outputs['Is Shadow Ray'], mx2.inputs[0])
    nt.links.new(mx.outputs[0], mx2.inputs[1]); nt.links.new(tr.outputs[0], mx2.inputs[2])
    nt.links.new(mx2.outputs[0], out.inputs['Surface'])
    return m, mp


def glass_panel(name, cx, y_front, z0, W, H, T=0.05, mat=None, mapping=None):
    """a real 4-5 cm laminated panel: a bevelled box (front face at y_front, back at y_front+T), UVs on the front so the
    hand prints are in real size (1 UV unit = 1.6 m)."""
    o = B.bevel_box(name, cx - W / 2, cx + W / 2, y_front, y_front + T, z0, z0 + H, bev=0.0025, segs=3)
    me = o.data; uvl = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = ((v.x - cx + W / 2) / 1.6, (v.z - z0) / 1.6)
    if mat: me.materials.append(mat)
    o.visible_shadow = True
    return o


# ---------------------------------------------------------------- logs (built prop: bark from Poly Haven pachira_aquatica_01)
def wood_material(name='zoo_log_wood', peeled=0.5):
    """weathered peeled log (the barkless pine/oak trunks zoos use for climbing frames): grey-brown sun-bleached wood
    with long grain, dark drying cracks along the length, darker dirty patches, and leftover strips of dark bark.
    Procedural (UV: u around the log, v = metres along it), so no texture repeats show."""
    m, nt, b = new_mat(name)
    tc = node(nt, 'ShaderNodeTexCoord'); uv = tc.outputs['UV']; P = tc.outputs['Object']
    def stretched(sx, sy, scale, detail, rough=0.6, dist=0.0):
        mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (sx, sy, 1.0); nt.links.new(uv, mp.inputs[0])
        n = node(nt, 'ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=rough, Distortion=dist); nt.links.new(mp.outputs[0], n.inputs['Vector'])
        return n
    grain = stretched(14.0, 0.6, 4.0, 12.0, 0.7)                     # long fibres
    blot = stretched(2.0, 0.5, 2.5, 6.0, 0.55)                       # big colour variation along the log
    crack_n = stretched(9.0, 0.35, 3.0, 3.0, 0.4, 0.4)
    wood = mixc(nt, (0.21, 0.17, 0.125), (0.36, 0.30, 0.23), grain.outputs['Fac'])
    wood = mixc(nt, wood, (0.15, 0.12, 0.085), math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', blot.outputs['Fac'], 0.45), 2.0, clamp=True))
    # drying cracks: thin dark lines along the length
    cr = math_(nt, 'LESS_THAN', math_(nt, 'ABSOLUTE', math_(nt, 'SUBTRACT', crack_n.outputs['Fac'], 0.5)), 0.012)
    wood = mixc(nt, wood, (0.04, 0.03, 0.022), math_(nt, 'MULTIPLY', cr, 0.9))
    # leftover bark strips
    bk = stretched(3.0, 0.8, 2.0, 5.0, 0.6)
    bark_f = math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', bk.outputs['Fac'], 0.30 + 0.4 * peeled), 12.0, clamp=True)
    bark_t = stretched(22.0, 2.0, 5.0, 8.0, 0.7)
    bark = mixc(nt, (0.06, 0.045, 0.03), (0.13, 0.10, 0.07), bark_t.outputs['Fac'])
    col = mixc(nt, wood, bark, bark_f)
    # grime from hands/feet and floor
    dirt = node(nt, 'ShaderNodeTexNoise', Scale=5.0, Detail=8.0); nt.links.new(P, dirt.inputs['Vector'])
    col = mixc(nt, col, (0.09, 0.07, 0.05), math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', dirt.outputs['Fac'], 0.55), 2.0, clamp=True))
    nt.links.new(col, b.inputs['Base Color'])
    hgt = math_(nt, 'ADD', math_(nt, 'MULTIPLY', grain.outputs['Fac'], 0.5), math_(nt, 'MULTIPLY', cr, -1.0))
    hgt = math_(nt, 'ADD', hgt, math_(nt, 'MULTIPLY', bark_f, 0.6))
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; bp.inputs['Distance'].default_value = 0.004
    nt.links.new(hgt, bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.88; b.inputs['Specular IOR Level'].default_value = 0.3
    return m


def log_between(name, p0, p1, r, mat, seed=1, taper=0.12, ring=20, end_cut=True):
    """a natural log from p0 to p1 (radius r at p0, tapering), slightly wobbly, with sawn end caps showing growth rings
    (the end faces are inset a little). Cylindrical UVs: u around, v along (1 unit per metre)."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
    rnd = random.Random(seed); ph = rnd.uniform(0, 10)
    seg = max(6, int(L / 0.12))
    bm = bmesh.new(); rings = []
    for i in range(seg + 1):
        t = i / seg; rr = r * (1.0 - taper * t) * (1 + 0.035 * math.sin(t * 7 + ph))
        bend = Vector((0.025 * L * math.sin(t * math.pi) * math.cos(ph), 0.0, 0.0))
        rg = []
        for k in range(ring):
            a = 2 * math.pi * k / ring
            wob = 1 + 0.045 * noise.noise(Vector((t * L * 2.0 + ph, math.cos(a) * 1.4, math.sin(a) * 1.4)))
            rg.append(bm.verts.new((bend.x + rr * wob * math.cos(a), rr * wob * math.sin(a), t * L)))
        rings.append(rg)
    for i in range(seg):
        for k in range(ring):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % ring], rings[i + 1][(k + 1) % ring], rings[i + 1][k]))
    ends = [bm.faces.new(list(reversed(rings[0]))), bm.faces.new(rings[-1])]
    if end_cut: bmesh.ops.inset_region(bm, faces=ends, thickness=0.012, depth=-0.004)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    uvl = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        p.use_smooth = len(p.vertices) == 4
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = (math.atan2(v.y, v.x - 0.0) / (2 * math.pi) * 1.4, v.z)
    o = link(bpy.data.objects.new(name, me))
    o.location = p0; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    me.materials.append(mat)
    return o


# ---------------------------------------------------------------- straw (instanced stalks, geometry nodes)
def straw_material():
    m, nt, b = new_mat('zoo_straw')
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    col = ramp(nt, oi.outputs['Random'], [(0.0, (0.30, 0.20, 0.07)), (0.3, (0.46, 0.33, 0.11)), (0.65, (0.58, 0.44, 0.17)),
                                         (0.85, (0.40, 0.31, 0.15)), (1.0, (0.24, 0.20, 0.14))])
    uvn = nt.nodes.new('ShaderNodeUVMap'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uvn.outputs[0], sep.inputs[0])
    st = node(nt, 'ShaderNodeTexNoise', Scale=40.0, Detail=4.0); nt.links.new(uvn.outputs[0], st.inputs['Vector'])
    c = mixc(nt, col.outputs[0], (0.85, 0.82, 0.75), math_(nt, 'MULTIPLY', st.outputs['Fac'], 0.5), 'MULTIPLY')
    nt.links.new(c, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.5; b.inputs['Specular IOR Level'].default_value = 0.45
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(c, tr.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.18
    nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    return m


def straw_stalk(name, seed, mat):
    """one hollow-looking straw stalk lying almost flat: 12-35 cm long, 3-5 mm wide, gently bent, a few kinks;
    flattened tube (6 sides) so it shades round. Origin at its middle, lying in XY."""
    rnd = random.Random(seed); L = rnd.uniform(0.12, 0.35); R = rnd.uniform(0.0016, 0.0026)
    n = max(5, int(L / 0.035)); bend = rnd.uniform(-0.25, 0.25); kink = rnd.uniform(0.3, 0.7); kang = rnd.uniform(-0.5, 0.5)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); rings = []
    pos = Vector((-L / 2, 0, 0)); dirv = Vector((1, 0, 0))
    pts = []
    for i in range(n + 1):
        t = i / n; pts.append(pos.copy())
        ang = bend / n + (kang if abs(t - kink) < 0.5 / n else 0.0)
        dirv.rotate(Matrix.Rotation(ang, 3, 'Z')); dirv.z = 0.06 * math.sin(t * 6 + seed); dirv.normalize()
        pos = pos + dirv * (L / n)
    S = 6
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized(); side = Vector((-d.y, d.x, 0)).normalized(); up = d.cross(side)
        rg = []
        for k in range(S):
            a = 2 * math.pi * k / S
            rg.append(bm.verts.new(p + side * (R * math.cos(a)) + up * (0.55 * R * math.sin(a))))
        rings.append(rg)
    for i in range(n):
        for k in range(S):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % S], rings[i + 1][(k + 1) % S], rings[i + 1][k]))
            for lp, uvv in zip(f.loops, ((k / S, i / n), ((k + 1) / S, i / n), ((k + 1) / S, (i + 1) / n), (k / S, (i + 1) / n))):
                lp[uv].uv = uvv
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    return bpy.data.objects.new(name, me)


def straw_scatter(target, density=2600.0, layers=((0.0, 1.0), (0.012, 0.8), (0.024, 0.55)), weight_attr=None, seed=1):
    """cover `target` (a mesh object) with straw: several layers of instanced stalks lying almost flat at random angles,
    each layer lifted a little along the normal so stalks rest ON each other (not through the floor). `weight_attr`:
    optional point float attribute (0..1) that scales the density."""
    lib = B.hidden_coll('zoo_straw_lib'); mat = straw_material()
    for i in range(10): lib.objects.link(straw_stalk(f'straw_stalk_{i}', 100 + i, mat))
    ng = bpy.data.node_groups.new('zoo_straw_scatter', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; Lk = ng.links.new
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    j = N.new('GeometryNodeJoinGeometry'); Lk(gi.outputs[0], j.inputs[0])
    ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = lib
    ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    for li, (lift, dens) in enumerate(layers):
        dist = N.new('GeometryNodeDistributePointsOnFaces'); dist.inputs['Seed'].default_value = seed * 17 + li
        Lk(gi.outputs[0], dist.inputs['Mesh'])
        if weight_attr:
            aw = N.new('GeometryNodeInputNamedAttribute'); aw.data_type = 'FLOAT'; aw.inputs['Name'].default_value = weight_attr
            mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = density * dens
            Lk(aw.outputs['Attribute'], mul.inputs[0]); Lk(mul.outputs[0], dist.inputs['Density'])
        else:
            dist.inputs['Density'].default_value = density * dens
        # lift along the surface normal
        sp = N.new('GeometryNodeSetPosition'); Lk(dist.outputs['Points'], sp.inputs['Geometry'])
        sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; Lk(dist.outputs['Normal'], sc.inputs[0])
        sc.inputs['Scale'].default_value = 0.0025 + lift
        Lk(sc.outputs[0], sp.inputs['Offset'])
        # rotation: align Z to the normal, random spin round it, small tilt
        al = N.new('FunctionNodeAlignEulerToVector'); al.axis = 'Z'; Lk(dist.outputs['Normal'], al.inputs['Vector'])
        spin = N.new('FunctionNodeRandomValue'); spin.data_type = 'FLOAT'; spin.inputs[2].default_value = 0.0; spin.inputs[3].default_value = 6.283
        spin.inputs['Seed'].default_value = li + 3
        rot = N.new('FunctionNodeRotateEuler'); rot.space = 'LOCAL'
        Lk(al.outputs[0], rot.inputs['Rotation'])
        cmb = N.new('ShaderNodeCombineXYZ'); Lk(spin.outputs[1], cmb.inputs['Z'])
        tilt = N.new('FunctionNodeRandomValue'); tilt.data_type = 'FLOAT'; tilt.inputs[2].default_value = -0.12; tilt.inputs[3].default_value = 0.12
        tilt.inputs['Seed'].default_value = li + 9
        Lk(tilt.outputs[1], cmb.inputs['X'])
        Lk(cmb.outputs[0], rot.inputs['Rotate By'])
        iop = N.new('GeometryNodeInstanceOnPoints'); iop.inputs['Pick Instance'].default_value = True
        ri = N.new('FunctionNodeRandomValue'); ri.data_type = 'INT'; ri.inputs['Min'].default_value = 0; ri.inputs['Max'].default_value = 9
        ri.inputs['Seed'].default_value = li + 21
        rs = N.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'; rs.inputs[2].default_value = 0.8; rs.inputs[3].default_value = 1.2
        Lk(sp.outputs[0], iop.inputs['Points']); Lk(ci.outputs[0], iop.inputs['Instance'])
        Lk(ri.outputs[2], iop.inputs['Instance Index']); Lk(rot.outputs[0], iop.inputs['Rotation']); Lk(rs.outputs[1], iop.inputs['Scale'])
        Lk(iop.outputs[0], j.inputs[0])
    Lk(j.outputs[0], go.inputs[0])
    md = target.modifiers.new('straw', 'NODES'); md.node_group = ng
    return lib


# ---------------------------------------------------------------- water + wet stone
def water_material(name='zoo_moat_water'):
    """murky moat water: dark green-brown body, mirror-like surface (rough 0.02), gentle wind ripples (two scales of
    noise bump), a little transmission so the near bank shows faintly under the surface"""
    m, nt, b = new_mat(name)
    tc = node(nt, 'ShaderNodeTexCoord'); P = tc.outputs['Object']
    mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 2.2, 1.0); nt.links.new(P, mp.inputs[0])
    big = node(nt, 'ShaderNodeTexNoise', Scale=1.4, Detail=3.0, Roughness=0.5); nt.links.new(mp.outputs[0], big.inputs['Vector'])
    sm = node(nt, 'ShaderNodeTexNoise', Scale=9.0, Detail=4.0, Roughness=0.55); nt.links.new(mp.outputs[0], sm.inputs['Vector'])
    hgt = math_(nt, 'ADD', big.outputs['Fac'], math_(nt, 'MULTIPLY', sm.outputs['Fac'], 0.35))
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.18; bp.inputs['Distance'].default_value = 0.02
    nt.links.new(hgt, bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    cn = node(nt, 'ShaderNodeTexNoise', Scale=0.25, Detail=2.0); nt.links.new(P, cn.inputs['Vector'])
    nt.links.new(mixc(nt, (0.018, 0.032, 0.016), (0.035, 0.045, 0.02), cn.outputs['Fac']), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.03; b.inputs['IOR'].default_value = 1.33
    b.inputs['Specular IOR Level'].default_value = 0.5; b.inputs['Transmission Weight'].default_value = 0.0
    return m


def stone_material(name='zoo_stone', wet_below=None):
    """rough natural stone from the Poly Haven boulder_01 textures (triplanar-ish via box projection), darker and
    glossier below `wet_below` (z in object space) where the water wets it, with a thin green algae line"""
    m, nt, b = new_mat(name)
    T = f'{PH}/boulder_01/textures/boulder_01'
    tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.7, 0.7, 0.7)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    d = nt.nodes.new('ShaderNodeTexImage'); d.image = img(T + '_diff_1k.jpg'); d.projection = 'BOX'; d.projection_blend = 0.3
    n_ = nt.nodes.new('ShaderNodeTexImage'); n_.image = img(T + '_nor_gl_1k.jpg', True); n_.projection = 'BOX'; n_.projection_blend = 0.3
    nt.links.new(mp.outputs[0], d.inputs[0]); nt.links.new(mp.outputs[0], n_.inputs[0])
    col = mixc(nt, d.outputs[0], (0.85, 0.83, 0.78), 1.0, 'MULTIPLY')
    rough = 0.85
    if wet_below is not None:
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
        nz = node(nt, 'ShaderNodeTexNoise', Scale=6.0, Detail=4.0); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        zz = math_(nt, 'ADD', sep.outputs['Z'], math_(nt, 'MULTIPLY', nz.outputs['Fac'], 0.06))
        wet = math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', wet_below + 0.12, zz), 8.0, clamp=True)
        alg = math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', 0.08, math_(nt, 'ABSOLUTE', math_(nt, 'SUBTRACT', zz, wet_below + 0.03))), 14.0, clamp=True)
        col = mixc(nt, col, mixc(nt, col, (0.25, 0.25, 0.22), 1.0, 'MULTIPLY'), wet)
        col = mixc(nt, col, (0.04, 0.06, 0.02), math_(nt, 'MULTIPLY', alg, 0.8))
        nt.links.new(math_(nt, 'SUBTRACT', 0.85, math_(nt, 'MULTIPLY', wet, 0.55)), b.inputs['Roughness'])
    else:
        b.inputs['Roughness'].default_value = rough
    nt.links.new(col, b.inputs['Base Color'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0
    nt.links.new(n_.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m


# ---------------------------------------------------------------- common scene look (only used by the sets' look())
def daylight_look(scene, sun_elev=55.0, sun_az=125.0, sun_strength=4.0, sky_strength=0.2, exposure=0.0):
    w = bpy.data.worlds.new('zoo_sky'); w.use_nodes = True; nt = w.node_tree
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    sky.sun_disc = False; sky.sun_elevation = math.radians(sun_elev); sky.sun_rotation = math.radians(sun_az - 90.0)
    sky.altitude = 200.0; sky.air_density = 1.0; sky.dust_density = 0.6; sky.ozone_density = 1.0
    bg = nt.nodes['Background']; bg.inputs['Strength'].default_value = sky_strength
    nt.links.new(sky.outputs[0], bg.inputs[0]); scene.world = w
    sun = bpy.data.objects.new('zoo_sun', bpy.data.lights.new('zoo_sun', 'SUN')); scene.collection.objects.link(sun)
    sun.data.energy = sun_strength; sun.data.angle = math.radians(0.8); sun.data.color = (1.0, 0.955, 0.89)
    el, az = math.radians(sun_elev), math.radians(sun_az)
    to_sun = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    sun.rotation_euler = (-to_sun).to_track_quat('-Z', 'Y').to_euler(); sun.location = (0, 0, 20)
    vs = scene.view_settings; vs.view_transform = 'AgX'; vs.look = 'AgX - Medium High Contrast'; vs.exposure = exposure
    return sun, w


def render_settings(scene, w=1920, h=1080, samples=32):
    scene.render.engine = 'CYCLES'; cy = scene.cycles
    cy.device = 'CPU'; cy.samples = samples; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
    cy.max_bounces = 6; cy.diffuse_bounces = 2; cy.glossy_bounces = 3; cy.transmission_bounces = 6; cy.transparent_max_bounces = 8
    cy.volume_bounces = 0; cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.sample_clamp_indirect = 8.0; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.04
    scene.render.use_motion_blur = False
    scene.render.resolution_x, scene.render.resolution_y = w, h; scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
