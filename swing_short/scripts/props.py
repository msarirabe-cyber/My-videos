"""swing_short props (built in code where no model exists; real size, bevelled,
real materials). Poly Haven files come from scripts/fetch_ph.sh (~/work/ph).

    import props
    rig = props.swing_set(at=(0,0,0))        # A-frame (Deshan model) + chains + bucket seat
    jug = props.detergent()                  # Poly Haven jug, label painted out
    bill = props.bill()
    cut = props.bolt_cutter()                # Poly Haven bolt_cutters_01
    stool = props.step_stool()               # Poly Haven folding_wooden_stool
    gurney = props.gurney()
"""
import os, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
PH = os.path.expanduser('~/work/ph')
SWINGS = os.path.join(REPO, 'assets/props/playground_swings/scene.gltf')
CLIMBER = os.path.join(REPO, 'assets/props/playground_climber/scene.gltf')
AMBULANCE = os.path.join(REPO, 'assets/vehicles/ambulance/scene.gltf')


# ---------------------------------------------------------------- helpers
def _mat(name, color, rough=0.5, metal=0.0, spec=0.5, noise=0.0, nscale=200.0, bump=0.0):
    import bpy
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    if noise or bump:
        tx = N.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = nscale; tx.inputs['Detail'].default_value = 6
        if noise:
            mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 1 - noise; mr.inputs['To Max'].default_value = 1 + noise
            L.new(tx.outputs['Fac'], mr.inputs['Value'])
            mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
            mx.inputs['A'].default_value = (*color, 1); L.new(mr.outputs['Result'], mx.inputs['B'])
            L.new(mx.outputs['Result'], b.inputs['Base Color'])
        if bump:
            bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
            L.new(tx.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def _link(objs, coll=None):
    import bpy
    c = coll or bpy.context.scene.collection
    for o in objs:
        if o.name not in c.objects:
            c.objects.link(o)


def import_gltf(path, name=None):
    """import a glTF, return (root empty, [meshes]) with everything parented to one empty"""
    import bpy
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name or os.path.basename(path), None)
    bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    return root, [o for o in new if o.type == 'MESH']


def _world_pts(o):
    mw = np.array(o.matrix_world)
    co = np.array([v.co for v in o.data.vertices])
    return co @ mw[:3, :3].T + mw[:3, 3]


def _components(me):
    par = list(range(len(me.vertices)))
    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for e in me.edges:
        a, b = f(e.vertices[0]), f(e.vertices[1])
        if a != b:
            par[a] = b
    return [f(i) for i in range(len(me.vertices))]


# ---------------------------------------------------------------- chain
def chain(p_top, p_bot, name='Chain', wire=0.0045, pitch=0.030, width=0.016, mat=None):
    """straight steel chain of real oval links between two points (world).
    Returns one mesh object whose origin is at p_top, local -Z toward p_bot."""
    import bpy, bmesh
    from mathutils import Vector, Matrix
    p_top = Vector(p_top); p_bot = Vector(p_bot)
    L = (p_bot - p_top).length
    n = max(2, int(L / pitch))
    bm = bmesh.new()
    inner_len = pitch + wire * 1.2            # each link overlaps the next
    for i in range(n):
        # one oval link = torus stretched along Z, alternate 90 deg turns
        r_major = width / 2
        ret = bmesh.ops.create_circle(bm, cap_ends=False, segments=8, radius=wire / 2)
        # sweep the small circle around an oval path (stadium) by hand
        bm_link = bmesh.new()
        segs = 20
        path = []
        straight = max(inner_len - width, 0.001)
        for k in range(segs):
            t = 2 * math.pi * k / segs
            x = r_major * math.cos(t); z = r_major * math.sin(t)
            z += straight / 2 if math.sin(t) >= 0 else -straight / 2
            path.append(Vector((x, 0, z)))
        for v in ret['verts']:
            bm.verts.remove(v)
        rings = []
        for k in range(segs):
            p = path[k]; tng = (path[(k + 1) % segs] - path[k - 1]).normalized()
            nrm = Vector((0, 1, 0)); bin_ = tng.cross(nrm).normalized()
            ring = []
            for j in range(6):
                a = 2 * math.pi * j / 6
                q = p + (nrm * math.cos(a) + bin_ * math.sin(a)) * wire / 2
                ring.append(q)
            rings.append(ring)
        rot = Matrix.Rotation(math.pi / 2 if i % 2 else 0, 3, 'Z')
        off = Vector((0, 0, -(i + 0.5) * pitch))
        vs = [[bm.verts.new(rot @ q + off) for q in ring] for ring in rings]
        for k in range(segs):
            a, b = vs[k], vs[(k + 1) % segs]
            for j in range(6):
                bm.faces.new((a[j], a[(j + 1) % 6], b[(j + 1) % 6], b[j]))
        bm_link.free()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for f in me.polygons:
        f.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    # scale to exact length, align local -Z to the chain direction
    me.transform(Matrix.Scale(L / (n * pitch), 4, Vector((0, 0, 1))))
    d = (p_bot - p_top).normalized()
    ob.matrix_world = Matrix.Translation(p_top) @ Vector((0, 0, -1)).rotation_difference(d).to_matrix().to_4x4()
    ob.data.materials.append(mat or _mat('ChainSteel', (0.55, 0.56, 0.58), 0.35, metal=1.0))
    return ob


# ---------------------------------------------------------------- toddler bucket seat
BUCKET = dict(w=0.44, d=0.36, h_back=0.40, h_front=0.24, leg_r=0.065, wall=0.014)


def bucket_seat(name='BucketSeat', color=(0.55, 0.03, 0.02), w=None, d=None, holes=None, leg_r=None):
    """molded rubber toddler bucket: rounded tub, high back, low front with two
    leg holes, 1.4 cm walls. Origin = centre of the bottom, front = -Y."""
    import bpy, bmesh
    from mathutils import Vector
    from mathutils import Matrix
    B = BUCKET
    w = w or B['w']; d = d or B['d']; hb, hf = B['h_back'], B['h_front']
    leg_r = leg_r or B['leg_r']
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= w; v.co.y *= d; v.co.z = (v.co.z + 0.5) * hb
    # open top
    top = [f for f in bm.faces if f.normal.z > 0.9]
    bmesh.ops.delete(bm, geom=top, context='FACES')
    # subdivide so the front can be lowered smoothly and the tub rounded
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True)
    for v in bm.verts:
        # front top lower than the back (curved sweep)
        fy = min(max((v.co.y + d / 2) / d, 0.0), 1.0)   # 0 = front, 1 = back
        top_h = hf + (hb - hf) * (fy ** 1.6)
        v.co.z = v.co.z * (top_h / hb)
        # tapered tub: narrower at the bottom
        k = 0.85 + 0.15 * (v.co.z / hb)
        v.co.x *= k; v.co.y *= 0.9 + 0.1 * (v.co.z / hb)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    sub = ob.modifiers.new('round', 'SUBSURF'); sub.levels = 2; sub.render_levels = 2
    sol = ob.modifiers.new('wall', 'SOLIDIFY'); sol.thickness = B['wall']; sol.offset = -1
    # leg holes through the front wall + floor edge
    cutters = []
    if holes is None:   # default toddler holes: (x, z, tilt-from-vertical deg)
        holes = [(sx * w * 0.20, 0.09, 70.0) for sx in (-1, 1)]
    for hx, hz, tilt in holes:
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=leg_r, depth=0.30,
                                            location=(hx, -d * 0.42, hz),
                                            rotation=(math.radians(tilt), 0, 0))
        c = bpy.context.object; c.name = f'{name}_legcut'; c.hide_render = True; c.display_type = 'WIRE'
        cutters.append(c)
        bo = ob.modifiers.new(f'leg{len(cutters)}', 'BOOLEAN'); bo.object = c; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
    bev = ob.modifiers.new('bev', 'BEVEL'); bev.width = 0.003; bev.segments = 2; bev.limit_method = 'ANGLE'
    for f in me.polygons:
        f.use_smooth = True
    # apply modifiers so the seat is a clean, final mesh
    bpy.context.view_layer.objects.active = ob
    dg = bpy.context.evaluated_depsgraph_get()
    me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); ob.data = me2
    for c in cutters:
        bpy.data.objects.remove(c, do_unlink=True)
    ob.data.materials.clear()
    ob.data.materials.append(_mat('BucketRubber', color, 0.62, spec=0.35, noise=0.06, nscale=60, bump=0.02))
    # four eye-bolts on the rim corners where the chains clip in
    eyes = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            fy = min(max((sy * 0.38 * d + d / 2) / d, 0.0), 1.0)
            z = (hf + (hb - hf) * (fy ** 1.6)) - 0.02
            ex = sx * (w * 0.5 + 0.055)          # eye on an outside lug, clear of a big rider's hips/jacket
            bpy.ops.mesh.primitive_cube_add(size=1, location=(sx * (w * 0.5 + 0.025), sy * d * 0.38, z - 0.005))
            lug = bpy.context.object; lug.name = f'{name}_lug'
            lug.data.transform(Matrix.Diagonal((0.07, 0.03, 0.025, 1.0)))   # baked: uniform object scale (BVH distances stay metric)
            lug.parent = ob
            bv = lug.modifiers.new('b', 'BEVEL'); bv.width = 0.006; bv.segments = 3
            lug.data.materials.append(ob.data.materials[0])
            bpy.ops.mesh.primitive_torus_add(major_radius=0.012, minor_radius=0.0035,
                                             location=(ex, sy * d * 0.38, z + 0.012),
                                             rotation=(0, math.pi / 2, 0))
            e = bpy.context.object; e.name = f'{name}_eye'; e.parent = ob
            e.data.materials.append(_mat('ChainSteel', (0.55, 0.56, 0.58), 0.35, metal=1.0))
            eyes.append(e)
    ob['eyes'] = [list(e.location) for e in eyes]
    return ob


# ---------------------------------------------------------------- swing set
def swing_set(at=(0, 0, 0), seat_color=(0.55, 0.03, 0.02)):
    """Deshan 'Playground' A-frame (flat seats/rods removed) + real chains +
    toddler bucket. The bucket hangs under the beam at local x=0.
    Returns dict: root, frame meshes, pivot (empty at beam height; rotate X to swing),
    seat, chains (4), extras (seesaw/bin part of the model)."""
    import bpy, bmesh
    from mathutils import Vector, Matrix
    root, meshes = import_gltf(SWINGS, 'SwingSet')
    bpy.context.view_layer.update()
    # model frame: legs at x=-3.43/-0.65, beam y=-0.70 z~2.1; move swing bay centre to origin
    keep = []
    for o in meshes:
        P = _world_pts(o)
        comp = _components(o.data)
        groups = {}
        for i, c in enumerate(comp):
            groups.setdefault(c, []).append(i)
        kill = []
        for c, vs in groups.items():
            p = P[vs]; mn, mx = p.min(0), p.max(0)
            inside_bay = mn[0] > -3.30 and mx[0] < -0.80 and mn[1] > -1.0 and mx[1] < -0.4
            if inside_bay and mn[2] < 1.95:          # flat seats + rods + their ends
                kill += vs
            elif (mx[2] - mn[2]) < 0.05 and (mx[0] - mn[0]) > 3.0:   # grey ground pad
                kill += vs
        if kill:
            bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.verts[i] for i in kill], context='VERTS')
            bm.to_mesh(o.data); bm.free()
        keep.append(o)
    bay_x = (-1.05 + -1.79) / 2                     # first bay (hangers at -1.05 / -1.79)
    beam_y, hang_z = -0.695, 2.03
    root.location = Vector(at) - Vector((bay_x, beam_y, 0)) + Vector((0, 0, 0.15))  # model ground at z=-0.15
    bpy.context.view_layer.update()
    top = Vector(at) + Vector((0, 0, hang_z + 0.15))
    pivot = bpy.data.objects.new('SwingPivot', None); bpy.context.scene.collection.objects.link(pivot)
    pivot.location = top
    sw = dict(root=root, frame=keep, pivot=pivot, top=top, seat=None, chains=[], color=seat_color)
    hang_seat(sw, bucket_seat(color=seat_color), Vector(at).z + 0.42)
    return sw


def hang_seat(sw, seat, bottom_z):
    """(re)hang a bucket seat under the beam: removes the old seat/chains"""
    import bpy
    from mathutils import Vector
    for o in ([sw['seat']] if sw.get('seat') else []) + sw.get('chains', []):
        for ch in list(o.children):
            bpy.data.objects.remove(ch, do_unlink=True)
        bpy.data.objects.remove(o, do_unlink=True)
    top = sw['top']; pivot = sw['pivot']
    seat.location = (top.x, top.y, bottom_z)
    bpy.context.view_layer.update()
    chains = []
    eyes = [seat.matrix_world @ Vector(e) for e in seat['eyes']]
    HW = sw.get("hang_half", 0.62)            # wide hang points: an adult wedged in the bucket - chains pass OUTSIDE his shoulders/arms
    hang_l = top + Vector((-HW, 0, 0)); hang_r = top + Vector((HW, 0, 0))
    steel = _mat('ChainSteel', (0.55, 0.56, 0.58), 0.35, metal=1.0)
    for h in (hang_l, hang_r):                   # swing hanger: clamp round the beam + shackle
        bpy.ops.mesh.primitive_torus_add(major_radius=0.052, minor_radius=0.008, location=h + Vector((0, 0, 0.085)),
                                         rotation=(0, math.pi / 2, 0))
        cl = bpy.context.object; cl.name = 'SwingHangerClamp'; cl.data.materials.append(steel)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.016, minor_radius=0.005, location=h + Vector((0, 0, 0.022)),
                                         rotation=(math.pi / 2, 0, 0))
        sh = bpy.context.object; sh.name = 'SwingHangerShackle'; sh.data.materials.append(steel)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.006, depth=0.04, location=h + Vector((0, 0, 0.05)))
        rod = bpy.context.object; rod.name = 'SwingHangerRod'; rod.data.materials.append(steel)
    for e in eyes:
        h = hang_l if e.x < top.x else hang_r
        chains.append(chain(h, e + Vector((0, 0, 0.012)), name='SwingChain'))
    for o in [seat] + chains:
        mw = o.matrix_world.copy(); o.parent = pivot; o.matrix_world = mw
    sw['seat'] = seat; sw['chains'] = chains
    return sw


# ---------------------------------------------------------------- Poly Haven props
def ph(name):
    p = os.path.join(PH, name, f'{name}.gltf')
    return import_gltf(p, name)


def detergent():
    """Poly Haven 'multi_cleaner_5_litre' jug (30 cm, handle, cap). Both labels
    (brand + warning text) are painted over with the jug's own blue plastic,
    so no text shows."""
    import bpy
    root, ms = ph('multi_cleaner_5_litre')
    src = os.path.join(PH, 'multi_cleaner_5_litre', 'textures', 'multi_cleaner_5_litre_diff_1k.jpg')
    dst = src.replace('.jpg', '_nolabel.png')
    if not os.path.exists(dst):
        _paint_labels(src, dst)
    for o in ms:
        for m in o.data.materials:
            if not m or not m.use_nodes:
                continue
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and 'diff' in n.image.name.lower():
                    n.image = bpy.data.images.load(dst, check_existing=True)
    root['liquid'] = (0.05, 0.25, 0.85)
    return root, ms


def _paint_labels(src, dst):
    """fill the label rectangles (UV fractions measured on the 1k texture) with
    blue plastic sampled right next to them + a little grain"""
    from PIL import Image
    im = np.array(Image.open(src).convert('RGB')).astype(float)
    H, Wd = im.shape[:2]
    rng = np.random.default_rng(3)
    for x0, x1, y0, y1 in ((0.050, 0.300, 0.625, 0.925), (0.430, 0.685, 0.725, 0.925), (0.785, 0.845, 0.805, 0.865)):
        X0, X1, Y0, Y1 = int(x0 * Wd), int(x1 * Wd), int(y0 * H), int(y1 * H)
        ref = np.concatenate([im[Y0 - 12:Y0 - 4, X0:X1].reshape(-1, 3), im[Y0:Y1, X1 + 4:X1 + 12].reshape(-1, 3)])
        ref = ref[ref[:, 2] > ref[:, 0] + 40]          # only blue plastic pixels
        col = np.median(ref, 0) if len(ref) else np.array([40, 70, 170.0])
        n = rng.normal(0, 3.0, (Y1 - Y0, X1 - X0, 1))
        im[Y0:Y1, X0:X1] = col + n
    Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(dst)


def bolt_cutter():
    root, ms = ph('bolt_cutters_01')
    return root, ms


def step_stool():
    return ph('folding_wooden_stool')


# ---------------------------------------------------------------- bill (generic, not real money)
def bill(name='Bill'):
    """15.6 x 6.6 cm paper note, generic green guilloche-like pattern, no text,
    no portrait, slightly bent like real paper"""
    import bpy, bmesh
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=16, y_subdivisions=6, size=1)
    ob = bpy.context.object; ob.name = name
    for v in ob.data.vertices:
        v.co.x *= 0.156; v.co.y *= 0.066
        v.co.z = 0.004 * math.sin(v.co.x / 0.156 * math.pi) ** 2 * 0
        v.co.z = 0.006 * (1 - math.cos((v.co.x / 0.078) * math.pi / 2))   # gentle curl
    sol = ob.modifiers.new('paper', 'SOLIDIFY'); sol.thickness = 0.0002
    m = bpy.data.materials.new('BillPaper'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord')
    wave = N.new('ShaderNodeTexWave'); wave.inputs['Scale'].default_value = 18; wave.inputs['Distortion'].default_value = 3
    wave.wave_type = 'RINGS'
    L.new(tc.outputs['Generated'], wave.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); L.new(wave.outputs['Fac'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].color = (0.30, 0.42, 0.28, 1); ramp.color_ramp.elements[1].color = (0.58, 0.66, 0.50, 1)
    # lighter border frame
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs['Vector'])
    L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.8
    ob.data.materials.append(m)
    for f in ob.data.polygons:
        f.use_smooth = True
    return ob


# ---------------------------------------------------------------- gurney (ambulance stretcher)
def gurney(name='Gurney'):
    """ambulance stretcher ~2.0 x 0.58 m: aluminium tube frame, black padded
    mattress (raised back rest), X-legs, 4 castor wheels; deck at 0.72 m.
    Origin = floor under the centre, head end = +Y."""
    import bpy
    from mathutils import Vector
    alu = _mat('GurneyAlu', (0.78, 0.79, 0.80), 0.3, metal=1.0)
    pad = _mat('GurneyPad', (0.03, 0.035, 0.05), 0.55, spec=0.4, noise=0.05, nscale=80, bump=0.03)
    rub = _mat('GurneyWheel', (0.02, 0.02, 0.02), 0.7)
    objs = []
    L, Wd, deck = 1.95, 0.56, 0.72

    def tube(p1, p2, r=0.0145):
        p1 = Vector(p1); p2 = Vector(p2)
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=r, depth=(p2 - p1).length, location=(p1 + p2) / 2)
        o = bpy.context.object
        o.rotation_euler = Vector((0, 0, 1)).rotation_difference(p2 - p1).to_euler()
        o.data.materials.append(alu); objs.append(o)
        for f in o.data.polygons:
            f.use_smooth = True
        return o
    # deck frame
    for sx in (-1, 1):
        tube((sx * Wd / 2, -L / 2, deck), (sx * Wd / 2, L / 2, deck))
    for sy in (-1, 1):
        tube((-Wd / 2, sy * L / 2, deck), (Wd / 2, sy * L / 2, deck))
    # X legs
    for sx in (-1, 1):
        tube((sx * 0.22, -0.65, 0.12), (sx * 0.22, 0.65, deck - 0.03))
        tube((sx * 0.22, 0.65, 0.12), (sx * 0.22, -0.65, deck - 0.03))
    for sy in (-1, 1):
        tube((-0.24, sy * 0.65, 0.12), (0.24, sy * 0.65, 0.12))
    # wheels
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube((sx * 0.22, sy * 0.65, 0.12), (sx * 0.22, sy * 0.65, 0.075), r=0.008)
            bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.05, depth=0.035,
                                                location=(sx * 0.22, sy * 0.65, 0.05), rotation=(0, math.pi / 2, 0))
            w = bpy.context.object; w.data.materials.append(rub); objs.append(w)
            bv = w.modifiers.new('b', 'BEVEL'); bv.width = 0.008; bv.segments = 3
    # mattress: bevelled pad, foot section flat, back rest raised 35 deg
    def padbox(c, size, rx=0.0):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c)
        o = bpy.context.object; o.scale = size; o.rotation_euler.x = rx
        bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.03; bv.segments = 5
        o.data.materials.append(pad); objs.append(o)
        for f in o.data.polygons:
            f.use_smooth = True
        return o
    padbox((0, -0.30, deck + 0.05), (Wd - 0.02, 1.30, 0.075))
    padbox((0, 0.62 + 0.0, deck + 0.05 + 0.18), (Wd - 0.02, 0.70, 0.075), rx=math.radians(35))
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for o in objs:
        o.parent = root
    root['deck'] = deck + 0.09
    return root, objs
