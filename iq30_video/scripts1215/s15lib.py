"""scene 15 helpers (the next morning): street dressing (cars on sidewalks, a car half through a hedge), the bathroom
behind a cut window, salad bowls, the waker in bed (lower body from the sit-up clip, upper body from stretch_yawn),
toothbrush in the fist (scene 2 staging)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, HERE + '/../scripts1011'); sys.path.insert(0, HERE + '/../scripts')
import cast1215, cast34               # noqa - scene 12-15 roles
from s10lib import *                  # noqa
import s10lib
import sets1215 as S
import bmesh, random
from build import load_set, make_blob, make_toothbrush, mat, noise_image, obj_from_bm, bbox, build_bedroom, cut_faces, body_axes
from build34 import load_car, tint, eval_bbox

EXTRA = {
    'walker_a':  ('hs', 'cashier', 1.78, False, 'Morning commuter - psx_high_school, cashier outfit'),
    'walker_b':  ('male02', 'cashier', 1.77, False, 'Morning commuter - psx_male_02, brick-red jacket'),
    'walker_c':  ('man', 'suit', 1.79, False, 'Morning commuter - psx_man, black jacket'),
    'walker_d':  ('hs', 'thief', 1.79, False, 'Morning commuter - psx_high_school, black jacket'),
    'walker_e':  ('male02', 'mustard', 1.77, False, 'Morning commuter - psx_male_02, mustard jacket'),
    'diner_a':   ('male02', 'attacker', 1.77, False, 'Cafe diner (disgust) - psx_male_02, maroon jacket'),
    'diner_b':   ('hs', 'walker', 1.78, False, 'Cafe diner (disgust) - psx_high_school, yellow jacket'),
    'diner_c':   ('man', 'driver', 1.77, False, 'Cafe diner (disgust) - psx_man, brown trousers'),
    'diner_d':   ('hs', 'medic', 1.78, False, 'Cafe diner (disgust) - psx_high_school, blue uniform'),
    'think_a':   ('hs', 'driver', 1.78, False, 'Realisation (hand on forehead) - psx_high_school, teal jacket'),
    'think_b':   ('male02', 'suit', 1.77, False, 'Realisation - psx_male_02, grey suit'),
    'think_c':   ('man', None, 1.78, False, 'Realisation - psx_man, own dark clothes'),
    'think_d':   ('male02', 'walker', 1.77, False, 'Realisation - psx_male_02, green jacket'),
}
cast34.CAST.update(EXTRA)

Z = CURB_H
RX = ROAD_W / 2            # right sidewalk starts at x = 3.5 (to 9.5, shop fronts at 9.5)
LX = -ROAD_W / 2           # left sidewalk x -7.1 .. -3.5

def heading_to(p, q):
    d = Vector(q) - Vector(p); return math.degrees(math.atan2(d.x, -d.y))

# ---------------------------------------------------------------- street dressing
def make_hedge(name, center, length, depth=0.9, height=1.15, seed=3):
    """privet hedge: rounded block (bevelled, subdivided, noise-displaced) with a leafy green noise texture."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(depth, length, height), verts=bm.verts); bmesh.ops.translate(bm, vec=(0, 0, height / 2), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.22, segments=3, affect='EDGES')
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True)
    rnd = random.Random(seed)
    for v in bm.verts:
        if v.co.z > 0.02: v.co += v.normal * rnd.uniform(-0.07, 0.08)
    uvl = bm.loops.layers.uv.new()
    for f in bm.faces:                                   # box-projected UVs, ~0.6 m per texture tile -> leafy speckle
        ax = max(range(3), key=lambda i: abs(f.normal[i]))
        for l in f.loops:
            c = l.vert.co; u, v = [c[i] for i in range(3) if i != ax]; l[uvl].uv = (u / 0.6, v / 0.6)
    img = noise_image(name + '_tex', (0.13, 0.3, 0.08), 0.12, 64, seed)
    m = mat(name + '_m', (0.13, 0.3, 0.08), rough=0.9, img=img)
    o = obj_from_bm(bm, name, m); o.location = center
    for p in o.data.polygons: p.use_smooth = False
    return o

def street_cars():
    """parked badly: two on the left sidewalk, one up on the right curb, one nose-deep in a hedge (left side)."""
    cars = []
    spec = [('wagon', (-5.3, 6.0), 8, (0.55, 0.12, 0.1)), ('coupe2', (-5.4, -3.0), -12, (0.15, 0.3, 0.6)),
            ('coupe66', (5.0, 12.0), 175, (0.85, 0.75, 0.35))]
    for i, (k, (x, y), hd, col) in enumerate(spec):
        c = load_car(k, 'CAR_%d' % i, col); c.scale = (1.7,) * 3; c.location = (x, y, Z); c.rotation_euler.z = math.radians(hd); cars.append(c)
    hedge = make_hedge('HEDGE', (-6.35, 16.5, Z), 8.0, depth=1.1, height=1.35)
    c = load_car('coupe2', 'CAR_HEDGE', (0.85, 0.85, 0.88)); c.scale = (1.7,) * 3
    c.location = (-5.35, 15.5, Z); c.rotation_euler.z = math.radians(242)   # nose (-Y local) points to -X: front half buried in the hedge
    cars.append(c)
    bpy.context.view_layer.update()
    return cars, [hedge]

def bath_behind_window(street_bld, y=-6.0, floor=3.6):
    """2nd-floor bathroom window in the right-side building: a window hole is cut through the facade (outer face at
    x ~10.27) with a boolean, a bevelled window frame is set in it, and the scene 2 bathroom
    (assets/buildings/bathroom_interior) sits right behind it (its window-side wall hidden), so "You" stands at the
    window inside his real bathroom. Returns (bath meshes + frame, dict with window centre / floor / bath->world)."""
    X0, X1, Z0, Z1, HW = 9.4, 10.7, floor + 0.85, floor + 2.05, 0.55
    root, bm_ = load_set('bath')
    # bath local: its -X wall inner face at x 2.55 -> world 10.45 (just behind the facade)
    off = Vector((10.45 - 2.55, y - 3.55, floor))
    root.location += off; bpy.context.view_layer.update()
    blo, bhi = off + Vector((2.3, 1.7, -0.1)), off + Vector((5.1, 5.65, 3.15))       # the room (bath local 2.38..4.97 etc.)
    for o in bm_:                                     # a few kit pieces (a plant pot) sit far outside the room: hide them
        lo, hi = bbox([o])
        anc, q = [], o
        while q: anc.append(q.name); q = q.parent
        if any('CACHEPOT' in n for n in anc) or any(lo[i] < blo[i] - 0.1 or hi[i] > bhi[i] + 0.1 for i in range(3)):
            o.hide_render = True; o.hide_viewport = True; print('BATH hide', o.name, tuple(lo), tuple(hi))
    print('BATH wall faces cut', cut_faces(bm_, ((blo.x - 0.5, 10.5), (blo.y - 0.5, bhi.y + 0.5), (blo.z - 0.5, bhi.z + 0.5))))   # window-side wall
    # street-building parts inside the bathroom volume (floor slabs, inner walls) would cut through it: hide them
    for o in street_bld:
        if o.type != 'MESH': continue
        lo, hi = bbox([o])
        if lo.x > 10.35 and lo.x >= blo.x - 0.05 and hi.x <= bhi.x + 0.05 and lo.y >= blo.y - 0.05 and hi.y <= bhi.y + 0.05 and lo.z >= blo.z - 0.05 and hi.z <= bhi.z + 0.05:
            o.hide_render = True; o.hide_viewport = True
    # the hole + the room: boolean DIFFERENCE with boxes, applied, on every building mesh they touch (mesh data copied
    # first): the window opening through the facade, and the building's own fake interior where the bathroom stands
    for (cx0, cx1), (cy0, cy1), (cz0, cz1) in [((X0, X1), (y - HW, y + HW), (Z0, Z1)),
                                                ((10.4, bhi.x + 0.3), (blo.y - 0.3, bhi.y + 0.3), (blo.z - 0.02, bhi.z + 0.3))]:
        cut = bpy.data.objects.new('WINCUT', bpy.data.meshes.new('WINCUT'))
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(cut.data); bm.free()
        bpy.context.scene.collection.objects.link(cut)
        cut.location = ((cx0 + cx1) / 2, (cy0 + cy1) / 2, (cz0 + cz1) / 2); cut.scale = (cx1 - cx0, cy1 - cy0, cz1 - cz0)
        bpy.context.view_layer.update()
        for o in street_bld:
            if o.type != 'MESH' or o.hide_render: continue
            lo, hi = bbox([o])
            if hi.x < cx0 or lo.x > cx1 or hi.y < cy0 or lo.y > cy1 or hi.z < cz0 or lo.z > cz1: continue
            if o.data.users > 1: o.data = o.data.copy()
            md = o.modifiers.new('hole', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut; md.solver = 'EXACT'
            bpy.context.view_layer.objects.active = o
            try: bpy.ops.object.modifier_apply(modifier=md.name); print('HOLE cut', o.name)
            except Exception as ex: print('HOLE fail', o.name, ex); o.modifiers.remove(md)
        bpy.data.objects.remove(cut)
    # window frame: four bevelled painted-wood bars around the hole + a sill
    fm = mat('WINFRAME_m', (0.86, 0.85, 0.8), rough=0.6); fr_ = []
    for nm, c, sz in [('T', (10.22, y, Z1 + 0.04), (0.16, 2 * HW + 0.16, 0.08)), ('B', (10.2, y, Z0 - 0.05), (0.26, 2 * HW + 0.26, 0.1)),
                      ('L', (10.22, y - HW - 0.04, (Z0 + Z1) / 2), (0.16, 0.08, Z1 - Z0)), ('R', (10.22, y + HW + 0.04, (Z0 + Z1) / 2), (0.16, 0.08, Z1 - Z0))]:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=sz, verts=bm.verts)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.015, segments=2, affect='EDGES')
        o = obj_from_bm(bm, 'WINFRAME_' + nm, fm); o.location = c; fr_.append(o)
    return bm_ + fr_, dict(win=Vector((10.27, y, (Z0 + Z1) / 2)), floor=floor, off=off, inner=10.45)

def salad_bowl(name, loc):
    p = os.path.join(HERE, '..', 'props1215', 'salad_bowl.blend')
    with bpy.data.libraries.load(p) as (a, b): b.objects = list(a.objects)
    objs = [o for o in b.objects if o is not None]
    for o in objs: bpy.context.scene.collection.objects.link(o); o.name = name + '_' + o.name
    root = [o for o in objs if o.type == 'EMPTY'][0]; root.location = loc
    bpy.context.view_layer.update()
    return root, [o for o in objs if o.type == 'MESH']

def morning(strength=1.0):
    S.look_morning()
    r = S.sun_light((70, 0, -40), 1.2, (1.0, 0.95, 0.88), 'RIM')
    return r

# ---------------------------------------------------------------- toothbrush in "You"'s fist (scene 2)
def you_bones(a):
    HAND = [b.name for b in a.pose.bones if mocap.canonical(b.name) == 'RightHand'][0]
    HEAD = [b.name for b in a.pose.bones if mocap.canonical(b.name) == 'Head'][0]
    fingers = [b.name for b in a.pose.bones if 'Fingers_R' in b.name and not b.name.endswith('_end')]
    return HAND, HEAD, fingers

def you_fist(a, f0, f1):
    HAND, HEAD, fingers = you_bones(a)
    for f in range(f0, f1 + 1, 4):
        for n in fingers:
            b_ = a.pose.bones[n]; b_.rotation_mode = 'XYZ'; b_.rotation_euler = (math.radians(70 if 'Lower' in n else 60), 0, 0); b_.keyframe_insert('rotation_euler', frame=f)

def fist_matrix(a):
    HAND, HEAD, fingers = you_bones(a)
    W = a.matrix_world; pb = a.pose.bones[HAND]; w = W @ pb.head; t = W @ pb.tail
    along = (t - w).normalized(); side_ax = (W @ pb.matrix).col[0].xyz.normalized(); nrm = along.cross(side_ax).normalized()
    x = -side_ax; z = nrm; y = z.cross(x)
    R = Matrix((x, y, z)).transposed().to_4x4()
    c = w + along * 0.05 - nrm * 0.015
    return Matrix.Translation(c - x * 0.07) @ R

# ---------------------------------------------------------------- the waker in bed
def bed_actor(role, f0, n_frames, bed_cy, mattress, head_x=-1.92, sit_at=1.30, stretch=(0.55, 2.0)):
    """lower body (hips+legs) + timing from lie_back_get_up (lying -> sits up, then held), upper body from the same
    clip until he is up, then stretch_yawn (arms up, back down) blended in. Head points to -X (headboard)."""
    arm, ms, ex = load_role(role)
    def seqs():
        A = mocap.Sequence(fps=FPS); A.add('lie_back_get_up', start=sit_at, end=2.6, hold=(n_frames / FPS) + 0.5)
        B = mocap.Sequence(fps=FPS); B.add('lie_back_get_up', start=sit_at, end=2.45)
        B.add('stretch_yawn', start=stretch[0], end=stretch[1], blend=0.35)
        B.add('stretch_yawn', start=2.55, end=3.1, blend=0.3, hold=n_frames / FPS)
        return A, B
    at = (-1.25, bed_cy); hd = 0.0
    HEADB = [b.name for b in arm.pose.bones if mocap.canonical(b.name) == 'Head'][0]
    HIPB = [b.name for b in arm.pose.bones if mocap.canonical(b.name) == 'Hips'][0]
    sc = bpy.context.scene
    for it in range(3):
        A, B = seqs()
        res = mocap.apply(arm, A, start_frame=f0, at=at, heading=hd, floor_z=mattress, plant_feet=False)
        sc.frame_set(f0); h = arm.matrix_world @ arm.pose.bones[HEADB].head; p = arm.matrix_world @ arm.pose.bones[HIPB].head
        ang = math.degrees(math.atan2(h.y - p.y, h.x - p.x))
        if it == 0: hd += 180.0 - ang
        else: at = (at[0] + (head_x - h.x), at[1] + (bed_cy - 0.2 - (h.y + p.y) / 2))
    rB = mocap.apply(arm, B, start_frame=f0, at=at, heading=hd, floor_z=mattress, plant_feet=False)
    res = mocap.apply(arm, A, start_frame=f0, at=at, heading=hd, floor_z=mattress, plant_feet=False)
    T = res.T; n = min(len(res.M), len(rB.M), n_frames)
    low = {T.map['Hips']}
    for side in ('Left', 'Right'):
        d = {T.map[side + 'UpLeg']}
        for j in T.order:
            if T.parent[j] in d: d.add(j)
        low |= d
    up = [j for j in range(res.M.shape[1]) if j not in low]
    M = res.M[:n].copy(); M[:, up] = rB.M[:n, up]; res.M = M; res.hips = res.hips[:n].copy()
    Ms = mocap.smooth(res.M[:, up], 1.5)
    for k in range(len(Ms)):
        for j in range(Ms.shape[1]):
            u_, _, vt = np.linalg.svd(Ms[k, j]); Ms[k, j] = u_ @ vt
    res.M[:, up] = Ms; res.frames = (f0, f0 + n - 1)
    shot34.clamp_wrists(res); mocap.write_action(T, res.M, res.hips, f0, res.action.name)
    return arm, ms, ex, res

# ---------------------------------------------------------------- render: Cycles (EEVEE on this container's software GL is ~19 s/frame)
def finish(OUT, F0, F1, MODE, set_objs, other_objs, char_meshes, STEP=1, samples=None):
    """same as shot34.finish (PS1 pass: texture shrink, decimate, vertex wobble, 15-bit dither) but renders in Cycles
    CPU, few samples + denoise, no motion blur. MODE ps1 = 480x270 -> 960x540 post; final = 960x540 + post."""
    sc = bpy.context.scene
    if os.environ.get('S15_ENGINE', 'eevee') == 'eevee': return shot34.finish(OUT, F0, F1, MODE, set_objs, other_objs, char_meshes, STEP)
    if MODE in ('ps1', 'blend', 'final'):
        shot34.ps1_apply([o for o in set_objs if o.type == 'MESH'], 128, 0.5)
        oo = [o for o in other_objs if o.type == 'MESH']
        ps1.textures(oo, 64); ps1.wobble(oo + char_meshes)
    if MODE == 'blend':
        sc.frame_start, sc.frame_end = F0, F1; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'shot.blend')); os._exit(0)
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = samples or int(os.environ.get('S15_SAMPLES', 12)); sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transmission_bounces = 2
    sc.render.use_motion_blur = False; sc.render.filter_size = 0.01 if MODE == 'final' else 1.5   # final: no anti-aliasing
    sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'
    W, H = (480, 270) if MODE == 'ps1' else (960, 540)
    sc.render.resolution_x, sc.render.resolution_y = W, H
    os.makedirs(os.path.join(OUT, 'lo'), exist_ok=True); os.makedirs(os.path.join(OUT, 'frames'), exist_ok=True)
    for f in range(F0, F1 + 1, STEP):
        sc.frame_set(f); p = os.path.join(OUT, 'lo', '%04d.png' % f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        ps1.post(p, os.path.join(OUT, 'frames', '%04d.png' % f), (960, 540))
    os._exit(0)

# ---------------------------------------------------------------- debug: S15_DBGCAM="px,py,pz,lx,ly,lz,lens" fixes the camera (tests only)
_make_cam0 = make_cam
def make_cam(fn, f0, f1):
    v = os.environ.get('S15_DBGCAM')
    if v:
        p = [float(x) for x in v.split(',')]
        return _make_cam0(lambda f, u: (Vector(p[0:3]), Vector(p[3:6]), p[6]), f0, f1)
    return _make_cam0(fn, f0, f1)

def prune_far(objs, R=80.0, ZMAX=60.0):
    """the street kit has a few stray giant triangles (verts kilometres away) that slice through the air above the
    street; normally unseen from street level, they show in a high camera. Delete faces with any vertex far out."""
    n = 0
    for o in objs:
        if o.type != 'MESH': continue
        mw = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data)
        dead = [f for f in bm.faces if any(abs((mw @ v.co).x) > R or abs((mw @ v.co).y) > R or (mw @ v.co).z > ZMAX for v in f.verts)]
        if dead:
            if o.data.users > 1: o.data = o.data.copy()
            bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(o.data); n += len(dead)
        bm.free()
    print('PRUNE far faces', n); return n

def pin_feet(arm, segments, blend=3):
    """keep standing feet still: for each (f0, f1) segment, an IK on each shin (chain 2, no pole: solves from the
    mocap pose, so the knee keeps its natural bend) pulls the ankle to its mean position over the segment.
    Influence eases in/out over `blend` frames at the segment ends."""
    import mocap
    sc = bpy.context.scene
    for side in ('Left', 'Right'):
        foot = [b.name for b in arm.pose.bones if mocap.canonical(b.name) == side + 'Foot'][0]
        shin = [b.name for b in arm.pose.bones if mocap.canonical(b.name) == side + 'Leg'][0]
        for k, (f0, f1) in enumerate(segments):
            pts = []
            for f in range(f0, f1 + 1):
                sc.frame_set(f); pts.append(arm.matrix_world @ arm.pose.bones[foot].head)
            m = sum(pts, Vector()) / len(pts)
            e = bpy.data.objects.new('PIN_%s_%d' % (side, k), None); sc.collection.objects.link(e); e.location = m
            c = arm.pose.bones[shin].constraints.new('IK'); c.target = e; c.chain_count = 2; c.use_tail = True
            for f in range(f0 - blend, f1 + blend + 1):
                c.influence = 1.0 if f0 <= f <= f1 else max(0.0, 1.0 - (f0 - f if f < f0 else f - f1) / (blend + 1))
                c.keyframe_insert('influence', frame=f)
            print('PIN', side, k, f0, f1, tuple(round(v, 3) for v in m), 'drift max', round(max((p - m).length for p in pts), 3))

# ---------------------------------------------------------------- PS1 snap fix (monkeypatch, shared ps1.py untouched)
# ps1.wobble averages the object's scale; the bathroom kit has NEGATIVE scale (-0.029), so the average clamps to 1e-9,
# the snap grid becomes 6,000 km and those meshes explode into giant planes (grey walls in shot 6, the white
# triangles over the bathroom in 7a/7b). Same snap, but with the absolute scale.
import ps1 as _ps1
def _wobble_abs(objs, grid=0.006):
    for o in objs:
        if o.type == 'MESH':
            s = o.matrix_world.to_scale(); scl = max(1e-9, (abs(s.x) + abs(s.y) + abs(s.z)) / 3)
            md = o.modifiers.new('ps1_wobble', 'NODES'); md.node_group = _ps1._snap_group(round(grid / scl, 6))
_ps1.wobble = _wobble_abs
