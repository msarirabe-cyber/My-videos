"""Scene "dusk": shots 20-22 (frames 1294-1725). Timed to ../words.json (Whisper). Run through run.py.

SHOT LIST (frame = round(t*30)+1; move names from CLAUDE.md 13.3)
 20a 1294-1342 (1.6 s) line-follow down      FOCUS the power lines ("right into some power lines", "power" 43.78 s = f1314):
                                             starts already moving down past the balloons, follows the tether ropes to where they snag
                                             under the wire (spark f1313), then on down the ropes to Larry hanging over the street.
 20b 1343-1418 (2.5 s) crane-up to aerial    FOCUS the neighbourhood lights ("knocking out" f1351, "electricity" f1368): big zap f1344, then the
                                             window / street lights die block by block, spreading out from the pole.
     1373-1418          arc (lateral) high   FOCUS the whole neighbourhood going dark ("for a whole neighborhood" f1402). -> dive
 21a 1419-1470 (1.7 s) dive + over-the-shoulder push   FOCUS the police, then the handcuffs ("The police" f1438, "arrested him" f1446):
                                             the camera dives back to the street and pushes past the officer's shoulder onto the cuffs
                                             on Larry's wrists (still holding half a sandwich); the chair is still 25 cm in the air.
 21b 1471-1503 (1.1 s) travel down the legs  FOCUS his shoes touching the street ("the moment he landed", "landed" f1494 = touchdown). -> cut (time jump)
 22a 1504-1549 (1.5 s) side tracking         FOCUS the police car driving off, lawn chair strapped on its roof ("If you ever had an encounter").
 22b 1550-1600 (1.7 s) push to the window    FOCUS Larry on the back seat ("with an idiot" f1570).
 22c 1601-1650 (1.7 s) crane-up              FOCUS the chair on the roof, balloons bobbing ("post it in the comments").
 22d 1651-1725 (2.5 s) object-follow / rise  FOCUS the last balloon: it slips loose (f1648) and the camera rises with it over the dark
                                             neighbourhood, still moving on the last frame.
SFX cue frames: spark crackle 1313, big zap 1344, power-down hum 1350-1425, siren chirp / idle beacon 1431, handcuff clicks 1452 + 1458,
                chair touchdown 1494, car door / engine start 1504, car driving off 1504-1725 (fading), balloon string twang 1648.
"""
import sys, os; sys.path.insert(0, '.')
from lib import *; import chars, sets, props, mocap, anim, random
FPS = 30; FRAMES = (1294, 1725)
HX, HY = 13.0, -3.3            # where the chair hangs / lands (edge of the road, street 0)
PW = Vector((13.0, -5.52, 9.697))   # where the ropes snag under the outer power line (mid-span between the poles at x=0.16 and 28.16)
HANG = 1.6                     # chair height above the street while hanging (shot 20)
CAR0 = (5.5, -1.6); T22 = 1504  # police car parked (heading +X), frame it drives off


def car_x(f):
    t = (f - T22) / FPS; a, vm, v0 = 3.0, 11.0, 3.0; tm = (vm - v0) / a      # the cut lands on the car already rolling away
    if t < 0: return CAR0[0]
    return CAR0[0] + (v0 * t + .5 * a * t * t if t < tm else v0 * tm + .5 * a * tm * tm + vm * (t - tm))

def car_v(f): return 0.0 if f < T22 else min(11.0, 3.0 + 3.0 * (f - T22) / FPS)


def power_group():
    """node group -> 1 while the block the object stands in still has power, 0 after the blackout wave (radius R, animated) passed it"""
    g = bpy.data.node_groups.new('grid_power', 'ShaderNodeTree'); g.interface.new_socket('On', in_out='OUTPUT', socket_type='NodeSocketFloat')
    out = g.nodes.new('NodeGroupOutput'); oi = g.nodes.new('ShaderNodeObjectInfo')
    ad = g.nodes.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; ad.inputs[1].default_value = (40, 37, 0)
    sn = g.nodes.new('ShaderNodeVectorMath'); sn.operation = 'SNAP'; sn.inputs[1].default_value = (80, 74, 100000)
    ln = g.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    wn = g.nodes.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'
    jm = g.nodes.new('ShaderNodeMath'); jm.operation = 'MULTIPLY_ADD'; jm.inputs[1].default_value = 110
    R = g.nodes.new('ShaderNodeValue'); R.name = 'R'; R.outputs[0].default_value = -500
    sb = g.nodes.new('ShaderNodeMath'); sb.operation = 'SUBTRACT'
    mr = g.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0; mr.inputs[2].default_value = 18
    L = g.links.new
    L(oi.outputs['Location'], ad.inputs[0]); L(ad.outputs[0], sn.inputs[0]); L(sn.outputs[0], ln.inputs[0]); L(sn.outputs[0], wn.inputs['Vector'])
    L(wn.outputs['Value'], jm.inputs[0]); L(ln.outputs['Value'], jm.inputs[2]); L(jm.outputs[0], sb.inputs[0]); L(R.outputs[0], sb.inputs[1])
    L(sb.outputs[0], mr.inputs[0]); L(mr.outputs[0], out.inputs[0])
    return g, R

def emit(m, color, strength, G=None):
    b = bsdf(m); nt = m.node_tree; b.inputs['Emission Color'].default_value = (*color, 1)
    for l in list(b.inputs['Emission Color'].links): nt.links.remove(l)
    if G is None: b.inputs['Emission Strength'].default_value = strength; return
    gn = nt.nodes.new('ShaderNodeGroup'); gn.node_tree = G; mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = strength
    nt.links.new(gn.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], b.inputs['Emission Strength'])

def vis(objs, first=None, last=None):
    """render-visible only for first <= frame <= last"""
    allo = []
    for o in objs:
        for q in [o] + list(descendants(o)):
            if q not in allo: allo.append(q)
    for o in allo:
        for f, h in ((FRAMES[0] - 1, first is not None), (first, False), ((last + 1) if last else None, True)):
            if f is None: continue
            o.hide_render = h; o.keyframe_insert('hide_render', frame=f)

def pbone(arm, canon): return [pb for pb in arm.pose.bones if mocap.canonical(pb.name) == canon][0]
def bw(arm, canon, tail=False):
    pb = pbone(arm, canon); return arm.matrix_world @ (pb.tail if tail else pb.head)
def top_of(arm):
    t = arm
    while t.parent: t = t.parent
    return t
def keep_parent(o, p):
    bpy.context.view_layer.update(); mw = o.matrix_world.copy(); o.parent = p; o.matrix_world = mw

def in_car(arm, upper, n, start, xy, hipz, lean=.3):
    """seated car passenger: legs-forward seated mocap pose (CMU sit clip), upper body from `upper`; hips put at height hipz"""
    S = bpy.context.scene; res = anim.seated_mix(arm, upper, n, start_frame=start, at=(xy[0], xy[1], 0), sit_clip='sit_ground', sit_t=6.0, lean=lean)
    S.frame_set(start); bpy.context.view_layer.update(); t = top_of(arm); t.location.z += hipz - bw(arm, 'Hips').z; bpy.context.view_layer.update(); return res

def report(tag, arm, res, obstacles=()):
    try:
        rep = mocap.check(arm, res, obstacles=list(obstacles), every=3, verbose=False)
        print('CHECK', tag, {k: (len(v) if hasattr(v, '__len__') else v) for k, v in rep.items()})
    except Exception as e: print('CHECK', tag, 'failed:', e)

def upright_head(arm, frame, turn=0.0):
    """small head / neck correction on top of the mocap: head upright (not thrown back), turned `turn` degrees (+ = to his left)"""
    from mathutils import Quaternion
    S = bpy.context.scene
    for canon, share in (('Neck', .5), ('Head', 1.0)):
        S.frame_set(frame); bpy.context.view_layer.update(); pbn = pbone(arm, canon); hb = pbone(arm, 'Head'); A = arm.matrix_world.to_quaternion()
        d = (A @ (hb.tail - hb.head)).normalized(); qw = Quaternion().slerp(d.rotation_difference(Vector((0, -.10, 1)).normalized()), share)
        if canon == 'Head': qw = Quaternion((0, 0, 1), math.radians(turn)) @ qw
        qa = A.inverted() @ qw @ A; loc, rot, scl = pbn.matrix.decompose(); q_old = pbn.rotation_quaternion.copy()
        pbn.matrix = Matrix.Translation(loc) @ (qa @ rot).to_matrix().to_4x4(); bpy.context.view_layer.update(); dq = q_old.inverted() @ pbn.rotation_quaternion
        fcs = [arm.animation_data.action.fcurves.find(f'pose.bones["{pbn.name}"].rotation_quaternion', index=i) for i in range(4)]
        for i in range(len(fcs[0].keyframe_points)):
            q = Quaternion([fc.keyframe_points[i].co.y for fc in fcs]) @ dq
            for fc, v in zip(fcs, q): fc.keyframe_points[i].co.y = v; fc.keyframe_points[i].handle_left.y = v; fc.keyframe_points[i].handle_right.y = v
        for fc in fcs: fc.update()

def upright_head_all(arm, first, last, turn=0.0):
    """upright_head applied frame by frame (each frame's own correction goes into that frame's key only)"""
    from mathutils import Quaternion
    S = bpy.context.scene
    for f in range(first, last + 1):
        for canon, share in (('Neck', .5), ('Head', 1.0)):
            S.frame_set(f); bpy.context.view_layer.update(); pbn = pbone(arm, canon); hb = pbone(arm, 'Head'); A = arm.matrix_world.to_quaternion()
            d = (A @ (hb.tail - hb.head)).normalized(); qw = Quaternion().slerp(d.rotation_difference(Vector((0, -.10, 1)).normalized()), share)
            if canon == 'Head': qw = Quaternion((0, 0, 1), math.radians(turn)) @ qw
            qa = A.inverted() @ qw @ A; loc, rot, scl = pbn.matrix.decompose(); q_old = pbn.rotation_quaternion.copy()
            pbn.matrix = Matrix.Translation(loc) @ (qa @ rot).to_matrix().to_4x4(); bpy.context.view_layer.update(); dq = q_old.inverted() @ pbn.rotation_quaternion
            fcs = [arm.animation_data.action.fcurves.find(f'pose.bones["{pbn.name}"].rotation_quaternion', index=i) for i in range(4)]
            ks = [k for k in fcs[0].keyframe_points if abs(k.co.x - f) < .5]
            if not ks: continue
            i = list(fcs[0].keyframe_points).index(ks[0]); q = Quaternion([fc.keyframe_points[i].co.y for fc in fcs]) @ dq
            for fc, v in zip(fcs, q): fc.keyframe_points[i].co.y = v; fc.keyframe_points[i].handle_left.y = v; fc.keyframe_points[i].handle_right.y = v
            for fc in fcs: fc.update()

def spin_wheels(pc):
    """the cruiser's wheels are one mesh: split it into the four wheels and roll each one with the distance driven"""
    import bmesh
    from mathutils import Quaternion
    w = [o for o in meshes(pc) if o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('Wheels')][0]
    bpy.context.view_layer.update(); mw = w.matrix_world.copy(); co = np.array([mw @ v.co for v in w.data.vertices]); ymid = (co[:, 1].min() + co[:, 1].max()) / 2
    ax = (mw.to_3x3().inverted() @ Vector((1, 0, 0))).normalized()
    for sx in (-1, 1):
        for sy in (-1, 1):
            o = w.copy(); o.data = w.data.copy(); o.name = 'wheel'
            for c in w.users_collection: c.objects.link(o)
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not ((mw @ v.co).x * sx > 0 and ((mw @ v.co).y - ymid) * sy > 0)], context='VERTS')
            p = np.array([v.co[:] for v in bm.verts]); cl = Vector((p.min(0) + p.max(0)) / 2); R = float((np.array([(mw @ v.co).z for v in bm.verts]).max()) / 2)
            for v in bm.verts: v.co -= cl
            bm.to_mesh(o.data); bm.free(); o.rotation_mode = 'QUATERNION'; bpy.context.view_layer.update(); o.matrix_world = mw @ Matrix.Translation(cl); bpy.context.view_layer.update()
            q0 = o.rotation_quaternion.copy()
            for f in range(T22 - 1, FRAMES[1] + 2):
                o.rotation_quaternion = q0 @ Quaternion(ax, (car_x(f) - CAR0[0]) / R); o.keyframe_insert('rotation_quaternion', frame=f)
    w.hide_render = True; w.hide_viewport = True

def settle(root, obstacles, step=.004):
    """lower `root` (with its meshes) straight down until it touches `obstacles`, then back off one step: resting, not intersecting"""
    bpy.context.view_layer.update(); tree = sets._bvh(obstacles)
    def hits():
        bpy.context.view_layer.update(); return len(sets._bvh(meshes(root)).overlap(tree))
    n = 0
    while not hits() and n < 400: root.location.z -= step; n += 1
    while hits(): root.location.z += step / 2
    return hits()

def handcuffs(arm):
    """two steel cuffs (double bow + lock housing) round Larry's wrists, joined by a short chain"""
    steel = new_mat('cuff_steel', (.62, .63, .66), rough=.22, metal=1); rings = []
    for side in ('Left', 'Right'):
        w = bw(arm, side + 'Hand'); e = bw(arm, side + 'ForeArm'); ax = (e - w).normalized(); c = w + ax * .035
        bpy.ops.mesh.primitive_torus_add(major_radius=.043, minor_radius=.0055, major_segments=36, minor_segments=10, location=c); r = bpy.context.object
        r.rotation_euler = Vector((0, 0, 1)).rotation_difference(ax).to_euler(); assign(r, steel)
        bpy.ops.object.shade_smooth(); bpy.context.view_layer.update()
        lk = props.rbox('cuff_lock', (.034, .016, .026), steel, .004, 2); lk.parent = r; lk.location = (0, -.05, 0)
        r.name = 'cuff_' + side; chars.to_bone(r, arm, side + 'ForeArm'); rings.append(r)
    bpy.context.view_layer.update()
    a = bpy.data.objects.new('cuff_a', None); b = bpy.data.objects.new('cuff_b', None)
    for o, r in ((a, rings[0]), (b, rings[1])): bpy.context.scene.collection.objects.link(o); o.parent = r; o.location = (0, -.058, 0)
    ch = props.cyl('cuff_chain', .0035, 1.0, steel, seg=8); bpy.context.view_layer.objects.active = ch
    for v in ch.data.vertices: v.co = (v.co.x, v.co.z + .5, v.co.y)          # unit length along +Y from the origin
    ch.parent = a; ch.location = (0, 0, 0); ch.rotation_euler = (0, 0, 0)
    st = ch.constraints.new('STRETCH_TO'); st.target = b; st.rest_length = 1.0; st.volume = 'NO_VOLUME'
    return rings + [ch, a, b]


def build():
    clear(); S = bpy.context.scene; S.frame_start, S.frame_end = FRAMES; rnd = random.Random(11)
    sets.hdri('belfast_sunset_puresky', strength=.17, rot=2.2)
    G, R = power_group()
    # ---- the suburb at dusk: lit windows (house a), porch lamps (house b), street lamps with light pools - all wired to the power group
    orig_house = sets.house
    def lit_house(kind='a', name='house', color=None, yaw=0.0):
        w = orig_house(kind, name, color, yaw)
        for o in meshes(w):
            for m in o.data.materials:
                if m and m.name.startswith('Window_Glass') and not m.get('lit'):
                    emit(m, (1, .62, .28), 5.0, G); bsdf(m).inputs['Alpha'].default_value = 1; m['lit'] = 1
        bm = bpy.data.materials.get('porch_bulb')
        if not bm: bm = new_mat('porch_bulb', (1, .8, .5)); emit(bm, (1, .7, .35), 40, G)
        px, py = ((-2.2, -5.9) if kind == 'a' else (1.3, -5.2))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.11, segments=12, ring_count=8, location=(px, py, 2.55)); b = bpy.context.object; b.name = 'porch'; assign(b, bm); b.parent = w
        return w
    sets.house = lit_house
    before = set(bpy.data.objects)
    try: N = sets.neighborhood()
    finally: sets.house = orig_house
    lamp, _ = imp(f'{WORK}/ph/street_lamp_01/street_lamp_01.gltf', 'street_lamp'); lamp.scale = (1.45, 1.45, 1.45)
    for o in meshes(lamp):
        for i, m in enumerate(o.data.materials):
            if m and m.name.endswith(('_bulb', '_glass')): emit(m, (1, .74, .4), 30 if m.name.endswith('_bulb') else 6, G)
    pm = new_mat('lamp_pool', (0, 0, 0), rough=1); nt = pm.node_tree; emit(pm, (1, .66, .33), .9, G)
    tc = nt.nodes.new('ShaderNodeTexCoord'); ds = nt.nodes.new('ShaderNodeVectorMath'); ds.operation = 'DISTANCE'; ds.inputs[1].default_value = (.5, .5, 0)
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHERSTEP'; mr.inputs[1].default_value = .04; mr.inputs[2].default_value = .5; mr.inputs[3].default_value = .8; mr.inputs[4].default_value = 0
    nt.links.new(tc.outputs['Generated'], ds.inputs[0]); nt.links.new(ds.outputs['Value'], mr.inputs[0]); nt.links.new(mr.outputs[0], bsdf(pm).inputs['Alpha'])
    pool = sets.plane('lamp_pool', (17, 17), (0, 0, .03), pm); pool.visible_shadow = False
    LAMPS = []
    for sidx in (-2, -1, 0, 1, 2):
        for k, x in enumerate(range(-170, 171, 40)):
            sy = 1 if (k + sidx) % 2 == 0 else -1; p = (x, sidx * 74 + sy * 5.55, .012)
            l = dup(lamp, 'lamp'); l.location = p; pl = pool.copy(); S.collection.objects.link(pl); pl.location = (p[0], p[1] - sy * 2.5, .03); LAMPS.append(p)
    lamp.location = (0, 0, -500); pool.location = (0, 0, -500)
    hood = bpy.data.collections.new('hood'); skip = ('ground', 'ocean', 'beach', 'pole', 'wire')
    for o in [o for o in bpy.data.objects if o not in before and not o.name.startswith(skip)]:
        for c in list(o.users_collection): c.objects.unlink(o)
        hood.objects.link(o)
    S.collection.children.link(hood)
    for dx in (-920, -460, 0, 460, 920):
        for dy in (0, 372, 744, 1116):
            if dx == 0 and dy == 0: continue
            inst = bpy.data.objects.new('hood_inst', None); inst.instance_type = 'COLLECTION'; inst.instance_collection = hood; inst.location = (dx, dy, 0); S.collection.objects.link(inst)
    for o in bpy.data.objects:
        if o.name == 'ground': o.scale = (2.2, 2.2, 1); o.location = (0, 520, -.03)
    # blackout wave: starts with the big zap (f1344), spreads over the whole suburb by f1426
    for f, v in ((1293, -500), (1346, -500), (1347, -2), (1372, 200), (1426, 1350)):
        R.outputs[0].default_value = v; R.outputs[0].keyframe_insert('default_value', frame=f)
    for fc in G.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    # real light from the two street lamps next to the hero spot (dies with the grid), dusk rim light
    for p in LAMPS:
        if abs(p[1]) < 10 and abs(p[0] - HX) < 45:
            ld = bpy.data.lights.new('lamp_light', 'POINT'); ld.color = (1, .7, .38); ld.shadow_soft_size = .25; lo = bpy.data.objects.new('lamp_light', ld); S.collection.objects.link(lo)
            lo.location = (p[0], p[1], 5.1)
            for f, e in ((1293, 900), (1346, 900), (1349, 0)): ld.energy = e; ld.keyframe_insert('energy', frame=f)
    rim = area((HX - 5, 9, 6.5), (HX, HY, 1.6), 5, 420, (1, .55, .3))

    # ---- Larry + lawn chair hanging from the snagged ropes (20), cuffed (21a), touching down (21b)
    at = (HX, HY, 0); r, arm, ms = chars.make_larry(at); ch = sets.lawn_chair()
    seq = mocap.Sequence(fps=30); seq.add('scared', start=12.0, end=16.37); seq.add('look_at_device', start=3.6, end=6.25, blend=.5)
    NL = 1503 - 1294 + 1; resL = anim.seated_mix(arm, seq, NL, start_frame=1294, at=at); s = anim.fit_chair(arm, ch, 1294, at)
    report('larry_chair', arm, resL, meshes(ch))
    anc = [Vector((ch.location.x + ax * s, ch.location.y + ay * s, az * s)) for ax, ay, az in ((-.36, -.06, .70), (.36, -.06, .70), (-.25, .3, .9), (.25, .3, .9))]
    hang = bpy.data.objects.new('hang', None); S.collection.objects.link(hang); hang.location = PW - Vector((0, 0, HANG))
    DX = (-.12, -.04, .04, .12); low = []; rm = new_mat('main_rope', (.72, .62, .42), rough=.9)
    top_l = [Vector((PW.x + d, PW.y, PW.z - .017 - HANG)) for d in DX]          # rope tops, in the on-the-ground layout (shifted up by HANG below)
    for a_, t_ in zip(anc, top_l):
        mid = (a_ + t_) / 2; low.append(props.rope('hang_rope', [tuple(a_), tuple(mid), tuple(t_)], .008, rm))
    for o in [top_of(arm), ch] + low: keep_parent(o, hang)
    hang.location = PW; cuffs = None
    def key_hang(hov):
        if hang.animation_data and hang.animation_data.action:
            for fc in [fc for fc in hang.animation_data.action.fcurves if fc.data_path == 'location']: hang.animation_data.action.fcurves.remove(fc)
        for f, dz in ((1293, 0), (1430, 0), (1431, -(HANG - hov)), (1474, -(HANG - hov)), (1494, -HANG), (1503, -HANG)):
            hang.location = (PW.x, PW.y, PW.z + dz); hang.keyframe_insert('location', frame=f)
        for fc in hang.animation_data.action.fcurves:
            if fc.data_path != 'location': continue
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT' if k.co.x == 1430 else ('SINE' if k.co.x == 1474 else 'LINEAR'); k.easing = 'EASE_IN_OUT'
    key_hang(.25)
    for f in range(1288, 1431, 6):                                           # pendulum swing about the snag point
        t = (f - 1294) / FPS; hang.rotation_euler = (math.radians(1.6) * math.sin(t * 2.1), math.radians(1.3) * math.sin(t * 1.7 + 1), math.radians(5) * math.sin(t * .8))
        hang.keyframe_insert('rotation_euler', frame=f)
    hang.rotation_euler = (0, 0, 0); hang.keyframe_insert('rotation_euler', frame=1431)
    # the balloons that are left, above the wires; ropes from the snag point up to their collector knots
    cl, bl, rp = props.balloon_cluster(26, anchors=[(-.36 * s, -.06 * s, .70 * s), (.36 * s, -.06 * s, .70 * s), (-.25 * s, .3 * s, .9 * s), (.25 * s, .3 * s, .9 * s)])
    for o in rp[:4]: bpy.data.objects.remove(o)
    rp = rp[4:]; cl.location = (PW.x, PW.y - 1.0, PW.z + .75 - 2.05); bpy.context.view_layer.update()
    up = []
    for d, (ax, ay, az) in zip(DX, ((-.36, -.06, .70), (.36, -.06, .70), (-.25, .3, .9), (.25, .3, .9))):
        k = Vector(cl.location) + Vector((ax * s * 2.2, ay * s * 2.0 + .1, 2.05)); a_ = Vector((PW.x + d, PW.y, PW.z - .017))
        up.append(props.rope('snag_rope', [tuple(a_), tuple((a_ + k) / 2 + Vector((0, .05, -.03))), tuple(k)], .008, rm))
    bob = bpy.data.objects.new('bob', None); S.collection.objects.link(bob); bob.location = PW
    for o in [cl] + up: keep_parent(o, bob)
    for f in range(1288, 1740, 8):
        t = (f - 1294) / FPS; bob.rotation_euler = (math.radians(2.0) * math.sin(t * 1.3 + .5), math.radians(2.4) * math.sin(t * 1.1), 0); bob.keyframe_insert('rotation_euler', frame=f)
    # sparks where the ropes touch the line: a small one (f1313) and the big zap that trips the grid (f1344)
    sm = new_mat('spark', (1, .9, .6)); emit(sm, (1, .85, .5), 25)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.12, location=PW); sp = bpy.context.object; sp.name = 'spark_core'; assign(sp, sm)
    dm = sp.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('spk', 'VORONOI'); tx.noise_scale = .05; dm.texture = tx; dm.strength = .35
    sld = bpy.data.lights.new('spark_light', 'POINT'); sld.color = (1, .85, .6); sl = bpy.data.objects.new('spark_light', sld); S.collection.objects.link(sl); sl.location = PW + Vector((0, -.6, -.5)); sld.shadow_soft_size = .15
    for f, sc, e in ((1293, 0, 0), (1312, 0, 0), (1313, .8, 500), (1315, .5, 250), (1316, .9, 450), (1319, 0, 0), (1343, 0, 0), (1344, 1.4, 1200), (1346, 1.9, 1800), (1348, 1.0, 800), (1351, 0, 0)):
        sp.scale = (sc, sc, sc); sp.keyframe_insert('scale', frame=f); sp.rotation_euler = (f * .7, f * 1.3, f * .4); sp.keyframe_insert('rotation_euler', frame=f); sld.energy = e; sld.keyframe_insert('energy', frame=f)
    for i in range(16):                                                      # falling sparks from the big zap
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.022, segments=6, ring_count=4, location=PW); q = bpy.context.object; q.name = 'spark_bit'; assign(q, sm)
        v = Vector((rnd.uniform(-2.2, 2.2), rnd.uniform(-2.2, 2.2), rnd.uniform(.5, 3.5))); f0 = 1344 + rnd.randrange(3)
        for f in range(f0, f0 + 22):
            t = (f - f0) / FPS; q.location = PW + v * t + Vector((0, 0, -4.9 * t * t)); q.keyframe_insert('location', frame=f)
        vis([q], f0, f0 + 20)

    # ---- police: officer A waits under Larry and cuffs him, officer B stands by the cruiser
    OFF_HEAD = float(os.environ.get('OFF_HEAD', 145))       # officer stands at Larry's side (not in front, where Larry's feet land)
    a_ = math.radians(OFF_HEAD - 180); fa = (HX + .86 * math.sin(a_) + .15, HY - .86 * math.cos(a_), .012); ra, arma, msa = chars.make_extra('police_a', fa)
    def officer_a(at_):
        for pb in arma.pose.bones: pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
        if arma.animation_data: arma.animation_data.action = None
        bpy.context.view_layer.update()
        sq = mocap.Sequence(fps=30); sq.add('idle_still', start=5.0, end=9.37); sq.add('two_hand_work', start=2.0, end=4.7, blend=.45)
        return mocap.apply(arma, sq, start_frame=1294, at=(at_[0], at_[1]), heading=OFF_HEAD, floor_z=at_[2])
    def hands():
        d = []
        for f in range(1446, 1471, 4):
            S.frame_set(f); bpy.context.view_layer.update()
            d.append((bw(arm, 'LeftHand'), bw(arm, 'RightHand'), bw(arma, 'LeftHand', True), bw(arma, 'RightHand', True)))
        return d
    resA = officer_a(fa); d = hands(); n = len(d)
    wl = sum(((a_ + b_) / 2 for a_, b_, _, _ in d), Vector()) / n; ho = sum(((c_ + e_) / 2 for _, _, c_, e_ in d), Vector()) / n
    hov = max(.12, min(.6, .25 + (ho.z - .02) - wl.z)); key_hang(hov)          # hover height that puts his wrists at the officer's hands
    def gap_xy():
        wl_ = sum(((a_ + b_) / 2 for a_, b_, _, _ in d), Vector()) / n; ho_ = sum(((c_ + e_) / 2 for _, _, c_, e_ in d), Vector()) / n
        hp = bw(arma, 'Hips'); dv = Vector((hp.x - wl_.x, hp.y - wl_.y, 0)).normalized() * .08       # hands stop 8 cm short of his wrists, on the cuffs
        return np.array([wl_.x + dv.x - ho_.x, wl_.y + dv.y - ho_.y])
    # find how `at` moves his hands (numerical 2x2 Jacobian), then Newton steps until his hands meet Larry's wrists
    g0 = gap_xy(); Jm = np.zeros((2, 2))
    for k in range(2):
        fa2 = list(fa); fa2[k] += .1; resA = officer_a(tuple(fa2)); d = hands(); Jm[:, k] = (g0 - gap_xy()) / .1
    resA = officer_a(fa); d = hands()
    for it in range(4):
        step = np.linalg.solve(Jm, gap_xy()); fa = (fa[0] + step[0], fa[1] + step[1], fa[2]); resA = officer_a(fa); d = hands()
        print('CUFF iter', it, 'gap', round(float(np.linalg.norm(gap_xy())), 3))
    # his body must not touch Larry anywhere while Larry comes down and lands (officer's shoes vs Larry's boots)
    bodyL = mocap.body_meshes(arm); bodyA = mocap.body_meshes(arma); hits = []
    for f in range(1440, 1504, 3):
        S.frame_set(f); bpy.context.view_layer.update(); k = sets.intersections(bodyA, bodyL)
        if k: hits.append((f, k))
    print('CUFF officer x Larry body intersections', OFF_HEAD, hits)
    print('CUFF hover', round(hov, 3), 'officer at', [round(v, 3) for v in fa])
    for a_, b_, c_, e_ in d: print('CUFF officer L hand -> Larry R wrist', round((c_ - b_).length, 3), ' officer R hand -> Larry L wrist', round((e_ - a_).length, 3), ' dz', round(((c_ + e_) / 2 - (a_ + b_) / 2).z, 3))
    S.frame_set(1455); bpy.context.view_layer.update()
    cuffs = handcuffs(arm)
    sw = props.sandwich(half=True); hd = bw(arm, 'RightHand'); ht = bw(arm, 'RightHand', True); sw.location = hd + (ht - hd).normalized() * .10 + Vector((0, 0, .035))
    bpy.context.view_layer.update(); swm = [o for o in [sw] + meshes(sw) if o.type == 'MESH']; body = mocap.body_meshes(arm); n0 = sets.intersections(swm, body); k = 0
    while sets.intersections(swm, body) and k < 16: sw.location.z += .004; bpy.context.view_layer.update(); k += 1      # lift it out of the fingers: it rests on the hand
    print('SANDWICH triangles touching the hand before', n0, 'after', sets.intersections(swm, body), 'lifted', round(k * .004, 3))
    chars.to_bone(sw, arm, 'RightHand')
    fb = (9.6, -3.9, 0); rb, armb, msb = chars.make_extra('police_b', fb)
    sq = mocap.Sequence(fps=30); sq.add('idle_still', start=1.0, end=8.2)
    resB = mocap.apply(armb, sq, start_frame=1294, at=fb[:2], heading=80, floor_z=0)
    report('officer_a', arma, resA, mocap.body_meshes(arm)); report('officer_b', armb, resB)
    hero = list(ms) + meshes(ch) + low + cuffs[:3] + meshes(sw) + [sw]
    vis(hero, FRAMES[0], 1503); vis(list(msa) + list(msb), FRAMES[0], 1503)

    # ---- the cruiser: parked with its beacon on, then driving off with Larry in the back and the chair strapped on the roof
    pc = sets.police_car(); bpy.context.view_layer.update(); carm = meshes(pc)
    def lamp_(name, kind, loc, col, energy, **kw):
        d = bpy.data.lights.new(name, kind); d.color = col; d.energy = energy
        for k, v in kw.items(): setattr(d, k, v)
        o = bpy.data.objects.new(name, d); S.collection.objects.link(o); o.parent = pc; o.location = loc; return o
    bc = lamp_('beacon', 'POINT', (0, -.22, 1.95), (.15, .3, 1), 120, shadow_soft_size=.08)
    for f in range(1290, 1730, 5):
        bc.data.energy = 90 + 70 * math.sin((f - 1294) / FPS * 2 * math.pi * 1.1); bc.data.keyframe_insert('energy', frame=f)
    for sx in (-.72, .72):
        h = lamp_('headlight', 'SPOT', (sx, -2.78, .74), (1, .9, .7), 2500, spot_size=math.radians(70), spot_blend=.5, shadow_soft_size=.06); h.rotation_euler = (math.radians(84), 0, 0)
        lamp_('taillight', 'POINT', (sx * 1.1, 2.9, .78), (1, .05, .03), 14, shadow_soft_size=.05)
    # passengers (only from f1504): Larry back right, officers in front
    n22 = FRAMES[1] - T22 + 1
    r2, arm2, ms2 = chars.make_larry((-.42, .62, 0), name='Larry_car'); sq = mocap.Sequence(fps=30); sq.add('idle_still', start=.5, end=.5 + n22 / 30 + .2)
    res2 = in_car(arm2, sq, n22, T22, (-.42, .62), .62)
    r3, arm3, ms3 = chars.make_extra('police_a', (.40, -.22, 0), name='police_a_car'); sq = mocap.Sequence(fps=30); sq.add('drive', start=2.0, end=2.0 + n22 / 30 + .2)
    res3 = in_car(arm3, sq, n22, T22, (.40, -.28), .58)
    r4, arm4, ms4 = chars.make_extra('police_b', (-.40, -.22, 0), name='police_b_car'); sq = mocap.Sequence(fps=30); sq.add('idle_still', start=2.0, end=2.0 + n22 / 30 + .2)
    res4 = in_car(arm4, sq, n22, T22, (-.40, -.28), .58)
    ch2 = sets.lawn_chair('lawn_chair_roof'); ch2.scale = (s, s, s); best = None
    for y in (.5, .6, .7, .8, .9):
        ch2.location = (0, y, 1.9); left = settle(ch2, carm); print('ROOF try y', y, 'z', round(ch2.location.z, 3))
        if best is None or ch2.location.z < best[1] - .02: best = (y, ch2.location.z)
    ch2.location = (0, best[0], 1.9); left = settle(ch2, carm); lo_, hi_ = wbounds(meshes(ch2)); print('ROOF chair bounds', lo_, hi_); print('ROOF chair z', round(ch2.location.z, 3), 'touching', left)
    web = new_mat('strap', (.05, .05, .06), rough=.8); straps = []; cz = ch2.location.z
    for y in (ch2.location.y - .16 * s, ch2.location.y + .12 * s):
        pts = [(-.66, y, 1.37), (-.42 * s, y, cz + .40 * s), (-.37 * s, y, cz + .665 * s), (0, y, cz + .675 * s), (.37 * s, y, cz + .665 * s), (.42 * s, y, cz + .40 * s), (.66, y, 1.37)]
        st = props.rope('roof_strap', pts, .011, web); st.data.splines[0].order_u = 2; st.scale = (1, 1, 1); straps.append(st)
    # balloons still tied to the chair: lean back with the speed, bob
    bal = []; lm = new_mat('tether', (.86, .84, .78), rough=.8); A0 = Vector((0, ch2.location.y + .28 * s, cz + .9 * s))
    for i, (dxa, Ln, col) in enumerate(((-.2, 1.5, (.9, .25, .2)), (.2, 1.25, (.95, .8, .25)), (0, 1.75, (.93, .9, .82)))):
        e = bpy.data.objects.new('roof_balloon', None); S.collection.objects.link(e); e.location = A0 + Vector((dxa * s, 0, 0)); e.parent = pc
        b = props.balloon(.42, col, f'roof_balloon_{i}'); b.parent = e; b.location = (0, 0, Ln); ln = props.rope('roof_line', [(0, 0, 0), (0, 0, Ln / 2), (0, 0, Ln)], .004, lm); ln.parent = e
        for f in range(1500, 1730, 4):
            t = (f - 1294) / FPS; lean = min(48, car_v(f) * 5.0); e.rotation_euler = (math.radians(-lean + 5 * math.sin(t * 5 + i * 2)), math.radians(8 * math.sin(t * 3.3 + i) + dxa * 60), 0); e.keyframe_insert('rotation_euler', frame=f)
        bal += [b, ln]
    for o in [top_of(arm2), top_of(arm3), top_of(arm4), ch2] + straps: keep_parent(o, pc)
    incar = list(ms2) + list(ms3) + list(ms4) + meshes(ch2) + straps + bal
    vis(incar, T22, None)
    S.frame_set(T22); bpy.context.view_layer.update(); hl = bw(arm2, 'Head', True)
    lamp_('dome', 'POINT', (-.15, .25, 1.27), (1, .8, .55), 16, shadow_soft_size=.1); upright_head_all(arm2, T22, FRAMES[1], turn=-28)
    S.frame_set(T22); bpy.context.view_layer.update(); hl = bw(arm2, 'Head', True)
    for nm_, mm_ in (('larry', ms2), ('driver', ms3), ('passenger', ms4)):
        lo_, hi_ = wbounds([o for o in mm_ if o.type == 'MESH']); print('INCAR', nm_, 'bounds', lo_.round(2), hi_.round(2), '(roof 1.43)')
    report('larry_car', arm2, res2); report('driver', arm3, res3); report('passenger', arm4, res4)
    try: spin_wheels(pc)
    except Exception as e: print('WHEELS not split:', e)
    pc.rotation_euler = (0, 0, math.pi / 2)
    for f in range(FRAMES[0] - 1, FRAMES[1] + 2):
        pc.location = (car_x(f), CAR0[1], 0); pc.keyframe_insert('location', frame=f)
    for fc in pc.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    # the last balloon: tied to the chair until f1648, then slips loose and climbs away
    REL = 1648; Ln = 2.0; lb = props.balloon(.45, (.35, .6, .95), 'last_balloon'); tail = bpy.data.objects.new('last_tail', None); S.collection.objects.link(tail)
    ln = props.cyl('last_line', .004, 1.0, lm, seg=6)
    for v in ln.data.vertices: v.co = (v.co.x, v.co.z + .5, v.co.y)
    ln.parent = lb; ln.location = (0, 0, 0); st = ln.constraints.new('STRETCH_TO'); st.target = tail; st.rest_length = 1.0; st.volume = 'NO_VOLUME'
    def anchor_w(f): return Vector((car_x(f) - A0.y, CAR0[1] + .08, A0.z))       # car-local (x, y) -> world after the 90 deg turn
    prel = None
    for f in range(T22 - 1, FRAMES[1] + 40):
        if f <= REL:
            lean = math.radians(min(48, car_v(f) * 5.0) + 4 * math.sin(f * .21)); a_ = anchor_w(f)
            p = a_ + Vector((-math.sin(lean) * Ln, .25 * math.sin(f * .13), math.cos(lean) * Ln)); tl = a_; prel = (p.copy(), a_.copy())
        else:
            t = (f - REL) / FPS; p0, a0 = prel; vx = car_v(REL) * .55
            p = p0 + Vector((vx * (1 - math.exp(-t * 1.6)) / 1.6, -.9 * t, 1.2 * t + 1.9 * t * t if t < 1.5 else 1.2 * 1.5 + 1.9 * 2.25 + (1.2 + 5.7) * (t - 1.5)))
            w = min(1, t / .5); w = w * w * (3 - 2 * w); tl = a0.lerp(p + Vector((-.25, 0, -Ln)), w) if t < .5 else p + Vector((-.25 * math.cos(t * 2), .1 * math.sin(t * 3), -Ln))
            if t < .5: tl = anchor_w(f).lerp(p + Vector((-.25, 0, -Ln)), w)
        lb.location = p; lb.keyframe_insert('location', frame=f); tail.location = tl; tail.keyframe_insert('location', frame=f)
        if f == FRAMES[1]: LASTP = p.copy()
        if f == 1690: MIDP = p.copy()
        if f == REL: RELP = p.copy()
    vis([lb, ln], T22, None)

    # ---- camera: two eased paths (shots 20-21, shot 22) baked onto one camera; a cut (time jump) at f1504
    cam = camera((0, -1, 5), (0, 0, 5), 30); tgt = bpy.data.objects.new('cam_target', None); S.collection.objects.link(tgt); cam.rotation_euler = (0, 0, 0)
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    S.frame_set(1455); bpy.context.view_layer.update(); wr = (bw(arm, 'LeftHand') + bw(arm, 'RightHand')) / 2; sh = bw(arma, 'RightShoulder')
    S.frame_set(1494); bpy.context.view_layer.update(); ft = (bw(arm, 'LeftFoot') + bw(arm, 'RightFoot')) / 2
    fl = bpy.data.lights.new('shoe_fill', 'AREA'); fl.size = .6; fl.color = (1, .85, .65); flo = bpy.data.objects.new('shoe_fill', fl); S.collection.objects.link(flo)
    flo.location = (ft.x + .9, ft.y - .6, .9); flo.rotation_euler = (math.radians(55), 0, math.radians(55))      # soft street-lamp fill so the shoes read in the landing shot
    for f, e in ((1470, 0), (1472, 40), (1503, 40), (1504, 0)): fl.energy = e; fl.keyframe_insert('energy', frame=f)
    area((ft.x + 1.0, ft.y + .9, 1.0), (ft.x, ft.y, .1), .7, 30, (1, .85, .65))      # a little light on the shoes (headlight spill)
    K1 = [
        (1278, (18.6, -13.6, 17.8), (13, -6.3, 13.4)),
        (1294, (18.0, -13.0, 15.6), (13, -6.5, 12.6)),                      # 20a moving down past the balloons
        (1313, (16.9, -10.6, 8.9), tuple(PW)),                              #     FOCUS the ropes snagged on the power line + spark
        (1327, (16.2, -10.2, 6.6), (13.1, -4.9, 6.0)),                       #     down the ropes
        (1342, (15.4, -9.4, 3.1), (HX, HY, 2.5)),                           #     Larry hanging over the street
        (1352, (17, -11, 16), (8, 25, 1)),                                  #     climb clear of the roofs before travelling back
        (1372, (34, -72, 78), (6, 30, 0)),                                  # 20b crane-up: FOCUS the lights dying block by block
        (1418, (-38, -118, 124), (0, 20, 0)),    #     (looking down enough that the horizon - and the gaps between the repeated blocks - stay out of frame)                              #     arc: the whole neighbourhood going dark
        (1438, (sh.x + .75, sh.y - 1.45, sh.z + .32), (wr.x, wr.y + .1, wr.z + .12)),   # 21a dive to the officer's shoulder: FOCUS the police
        (1470, (sh.x + .80, sh.y - .30, sh.z + .30), (wr.x, wr.y, wr.z - .03)),   #     push: FOCUS the handcuffs
        (1482, (ft.x + 2.7, ft.y + .40, .62), (ft.x, ft.y - .10, .30)),         # 21b low push-in: FOCUS the shoes coming down and touching the street (f1494)
        (1494, (ft.x + 1.15, ft.y - .30, .24), (ft.x, ft.y - .12, .12)),         # 21b arcing round the shoes: FOCUS the shoes touching the street (f1494)
        (1503, (ft.x + .62, ft.y - .80, .17), (ft.x, ft.y - .12, .10)),
        (1516, (ft.x + .30, ft.y - 1.2, .14), (ft.x, ft.y - .12, .09)),
    ]
    def cw(f, dx, y, z): return (car_x(f) + dx, y, z)
    K2 = [
        (1490, cw(1504, 2.6, -6.9, 1.0), cw(1504, -.3, -1.6, 1.45)),
        (1504, cw(1504, 1.7, -6.5, 1.1), cw(1504, -.3, -1.6, 1.5)),      # 22a side tracking: FOCUS the cruiser pulling away, chair on the roof
        (1549, cw(1549, -.2, -5.6, 1.5), cw(1549, -.55, -1.6, 1.6)),
        (1572, cw(1572, -hl.y + 1.25, -4.55, hl.z - .30), cw(1572, -hl.y, CAR0[1] + hl.x, hl.z - .14)),    # 22b push to the rear window: FOCUS Larry on the back seat ("idiot")
        (1600, cw(1600, -hl.y + .85, -4.0, hl.z - .32), cw(1600, -hl.y, CAR0[1] + hl.x, hl.z - .14)),
        (1626, cw(1626, -4.2, -5.2, 5.6), cw(1626, -.4, -1.6, 2.3)),        # 22c crane-up: FOCUS the chair strapped on the roof, balloons bobbing
        (1650, cw(1650, -5.6, -3.4, 6.4), tuple(RELP)),
        (1690, (MIDP.x - 6.5, MIDP.y + 2.0, MIDP.z + 2.2), tuple(MIDP)),        # 22d rise with the last balloon over the dark neighbourhood
        (1725, (LASTP.x - 6.5, LASTP.y + 2.8, LASTP.z + 3.4), (LASTP.x + 1.5, LASTP.y, LASTP.z - .5)),
        (1765, (LASTP.x - 9, LASTP.y + 6, LASTP.z + 16), (LASTP.x + 6, LASTP.y - 1, LASTP.z + 9)),
    ]
    def path(keys):
        a = bpy.data.objects.new('pa', None); b = bpy.data.objects.new('pb', None)
        for f, cl_, tl_ in keys:
            a.location = cl_; a.keyframe_insert('location', frame=f); b.location = tl_; b.keyframe_insert('location', frame=f)
        for o in (a, b):
            for fc in o.animation_data.action.fcurves:
                for k in fc.keyframe_points: k.interpolation = 'BEZIER'; k.handle_left_type = 'AUTO_CLAMPED'; k.handle_right_type = 'AUTO_CLAMPED'
        return [[o.animation_data.action.fcurves.find('location', index=i) for i in range(3)] for o in (a, b)]
    P1, P2 = path(K1), path(K2)
    LENS = [(1278, 26), (1313, 30), (1342, 28), (1372, 24), (1418, 24), (1438, 35), (1470, 42), (1482, 32), (1503, 40), (1503.5, 28), (1549, 28), (1572, 50), (1600, 55), (1626, 28), (1690, 24), (1765, 22)]
    for f in range(FRAMES[0], FRAMES[1] + 1):
        P = P1 if f < T22 else P2
        cam.location = [fc.evaluate(f) for fc in P[0]]; cam.keyframe_insert('location', frame=f); tgt.location = [fc.evaluate(f) for fc in P[1]]; tgt.keyframe_insert('location', frame=f)
        cam.data.lens = float(np.interp(f, [k[0] for k in LENS], [k[1] for k in LENS])); cam.data.keyframe_insert('lens', frame=f)
    for o in (cam, tgt, cam.data):
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    cam.data.clip_start = .05; cam.data.clip_end = 6000
    S.frame_start, S.frame_end = FRAMES; S.render.fps = FPS          # importers (FBX/glTF) overwrite the frame range - set it last
    return S
