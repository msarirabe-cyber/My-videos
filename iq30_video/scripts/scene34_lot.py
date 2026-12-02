"""iq30 scenes 3-4, the empty lot: shots 10a, 10b, 11, 12.
usage: python scene34_lot.py -- OUT SHOT F0 F1 [MODE] [STEP]
10a (37.40-38.60) FOCUS the attacker: knife in his right hand (fingers wrapped round the handle), he lunges toward a
    dark figure standing in the tall grass; HARD CUT before he reaches it (no contact shown).
10b (38.60-43.50) FOCUS the attacker on the stretcher: two medics run him on the stretcher to the ambulance (backed up
    to the curb), 40.0 close on his confused face, 41.0 the stretcher goes in (legs fold), 42.2 the doors shut.
11  (43.50-47.30) FOCUS the scarecrow: reveal from the trampled grass up to the scarecrow, knife stuck in its chest,
    straw poking out at 46.5. No blood.
12  (47.30-49.90) FOCUS the scarecrow's face: slow push-in on its stitched smile; one straw drifts down; still moving
    on the last frame. (Bird dropped: no bird model in assets.)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shot34 import *
from build34 import _mesh_bounds
import grip34, random
args = sys.argv[sys.argv.index('--') + 1:]
OUT, SHOT, F0, F1 = args[0], args[1], int(args[2]), int(args[3]); MODE = args[4] if len(args) > 4 else 'ps1'; STEP = int(args[5]) if len(args) > 5 else 1
A0, A1 = shot_frames(SHOT); NF = A1 - A0 + 1
sc = new_scene(A0, A1)
st = build_street(); setm = st['ground'] + st['buildings'] + st['apt']; props = dress_street(st)
light_day()
FX = st['front_x']; others, chars = [], []
LX = FX + 10.0                                   # scarecrow position in the lot
# lot ground: a dirt slab at sidewalk height (so nobody steps up or down), tall grass, back row of buildings
dm = mat('lot_dirt', (0.36, 0.29, 0.2), rough=0.95, img=noise_image('dirt_tex', (0.36, 0.29, 0.2), 0.05, 32, 31))
bm = build34._bev_box((20.2, LOT_W, CURB_H), 0.0, 1); bmesh.ops.translate(bm, vec=(FX + 10.1, LOT_Y, CURB_H / 2), verts=bm.verts)
uv = bm.loops.layers.uv.new('UVMap')
for f_ in bm.faces:
    for l in f_.loops: l[uv].uv = (l.vert.co.x / 3, l.vert.co.y / 3)
others.append(obj_from_bm(bm, 'LOT_SLAB', dm))
setm += building_row((FX + 21, LOT_Y - 20), (0, 1), 40, -90, seed=77)
SC_HD = -90                                       # scarecrow's face (jack-o-lantern side) looks -X, at the street
scare = load_scarecrow(2.6, (LX, LOT_Y, CURB_H), math.radians(SC_HD)); setm.append(scare)   # 128 px texture keeps its face
if SHOT == '10a': scare.hide_render = True        # owner: the scarecrow is first seen in shot 11
trampled = SHOT in ('11', '12')
g = make_grass('GRASS', (19, LOT_W - 1), 4, (0.45, 1.0), 2, clear=(-4.0, 0.0, 1.6) if trampled else None); g.location = (FX + 10, LOT_Y, CURB_H); others.append(g)
if trampled:                                      # flattened blades where he ran in
    tg = make_grass('TRAMPLED', (3.0, 1.4), 6, (0.05, 0.12), 9); tg.location = (LX - 2.2, LOT_Y, CURB_H); others.append(tg)
bpy.context.view_layer.update()
# chest point of the scarecrow (front, facing -X)
slo, shi = bbox([scare]); _cz = CURB_H + 2.6 * 0.48     # robe below the scarf
_h = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((LX - 3, LOT_Y - 0.15, _cz)), Vector((1, 0, 0)))   # beside the pole, camera side
CHEST = _h[1] if _h[0] else Vector((LX - 0.15, LOT_Y - 0.15, _cz)); print('CHEST', CHEST, _h[4].name if _h[0] else None)

def knife_in_hand(a, ms):
    k, kp = make_knife('KNIFE'); others.extend(kp)
    hb = [b.name for b in a.pose.bones if mocap.canonical(b.name) == 'RightHand'][0]
    con = k.constraints.new('CHILD_OF'); con.target = a; con.subtarget = hb
    sc.frame_set(A0); bpy.context.view_layer.update(); Mh = a.matrix_world @ a.pose.bones[hb].matrix
    Mn = Matrix.LocRotScale(Mh.translation, Mh.to_quaternion(), None)      # metres, no armature scale
    # handle across the palm (hand bone Y = toward the fingers; handle axis ~ hand X), 7 cm from the wrist
    k.matrix_world = Mn @ Matrix.Translation((0.0, 0.07, -0.025)) @ Matrix.Rotation(math.radians(90), 4, 'Z')
    con.inverse_matrix = Mh.inverted()
    return k, kp

if SHOT == '10a':
    # owner change 2026-12-02: SIDE VIEW (profile, camera level with him). He stands at the left of frame, raises the
    # kitchen knife high in his right hand, leaning forward toward the RIGHT edge; what he is about to stab is off
    # frame (nothing there). Slow push-in on the raised arm; hard cut at the top of the swing. Clip: throw 113_24
    # wind-up (arm swings up high), slowed so the top of the raise lands on the cut.
    start = (LX - 6.0, LOT_Y + 0.3)
    a, ms, ex, res = person('attacker', [dict(clip='throw', start=1.9, end=2.95, speed=0.9)], A0, start, 90, CURB_H)
    faces.key(ms, A0, 'angry'); chars += ms + ex
    k, kp = knife_in_hand(a, ms)
    grip34.autogrip(a, 'Right', kp, list(range(A0, A1 + 1, 2)) + [A1])
    set_qa(grips=[[a.name, 'Right', [o.name for o in kp], A0, A1]], contacts=[[a.name, o.name] for o in kp])
    hb = [b.name for b in a.pose.bones if mocap.canonical(b.name) == 'RightHand'][0]
    def camfn(f, u):
        e = ease(u); sc.frame_set(f); p = a.matrix_world @ a.pose.bones[0].head; hnd = a.matrix_world @ a.pose.bones[hb].head
        look = Vector((p.x + 0.55, p.y, p.z + 0.35)).lerp(Vector((hnd.x + 0.2, hnd.y, hnd.z)), 0.45 * e)
        return Vector((p.x + 0.55 - 0.1 * e, p.y - 3.4 + 0.9 * e, p.z + 0.35)), look, 30 + 8 * e
    make_cam(camfn, A0, A1)

if SHOT == '10b':
    t_face, t_in, t_shut = fr(40.0), fr(40.9), fr(42.2)
    # ambulance backed up to the curb, rear doors toward the sidewalk (+X)
    van = load_van('AMBULANCE', True); amb_parts = [van] + list(van.children)
    VX = ROAD_W / 2 - 2.7 - 0.25; VY = LOT_Y
    # split the rear face (local -X) into two door leaves hinged at the sides
    me = van.data; rear = [p for p in me.polygons if p.normal.x < -0.9 and p.area > 1.0][0]
    vs = [me.vertices[i].co.copy() for i in rear.vertices]; uvs = [me.uv_layers.active.data[li].uv.copy() for li in rear.loop_indices]
    import bmesh as _bm
    bmv = _bm.new(); bmv.from_mesh(me); bmv.faces.ensure_lookup_table(); _bm.ops.delete(bmv, geom=[bmv.faces[rear.index]], context='FACES_ONLY'); bmv.to_mesh(me); bmv.free()
    from car34 import _dark_inside
    _dark_inside(me.materials[0])
    ylo, yhi = min(v.y for v in vs), max(v.y for v in vs); zlo, zhi = min(v.z for v in vs), max(v.z for v in vs); xr = vs[0].x
    def uv_at(y, z):           # bilinear from the rear face's own corners
        best = sorted(zip(vs, uvs), key=lambda t: (t[0].y - y) ** 2 + (t[0].z - z) ** 2)[0]
        uy = [u for v, u in zip(vs, uvs)]
        # corners: (ylo,zlo) (yhi,zlo) (yhi,zhi) (ylo,zhi)
        def c(yy, zz): return [u for v, u in zip(vs, uvs) if abs(v.y - yy) < 1e-3 and abs(v.z - zz) < 1e-3][0]
        a_, b_, c_, d_ = c(ylo, zlo), c(yhi, zlo), c(yhi, zhi), c(ylo, zhi)
        s, t = (y - ylo) / (yhi - ylo), (z - zlo) / (zhi - zlo)
        return a_.lerp(b_, s).lerp(d_.lerp(c_, s), t)
    doors = []
    for k, (y0_, y1_, hy) in enumerate(((ylo, 0.0, ylo), (0.0, yhi, yhi))):
        bmd = _bm.new(); uvl = bmd.loops.layers.uv.new('UVMap')
        corners = [(y0_, zlo), (y1_, zlo), (y1_, zhi), (y0_, zhi)]
        vv = [bmd.verts.new((-0.005, y - hy, z)) for y, z in corners]; f_ = bmd.faces.new(vv)
        for l, (y, z) in zip(f_.loops, corners): l[uvl].uv = uv_at(y, z)
        _bm.ops.solidify(bmd, geom=bmd.faces[:], thickness=0.03)
        dmesh = bpy.data.meshes.new('AMB_DOOR_%d' % k); bmd.to_mesh(dmesh); bmd.free(); dmesh.materials.append(me.materials[0])
        d = bpy.data.objects.new(dmesh.name, dmesh); sc.collection.objects.link(d)
        hg = bpy.data.objects.new('AMB_HINGE_%d' % k, None); sc.collection.objects.link(hg); hg.parent = van; hg.location = (xr, hy, 0); d.parent = hg
        doors.append(hg); amb_parts.append(d)
    # cargo floor inside
    fm = mat('amb_floor', (0.55, 0.57, 0.6), rough=0.6); bmf = build34._bev_box((4.2, 1.9, 0.04), 0.0, 1); _bm.ops.translate(bmf, vec=(-0.55, 0, 0.62), verts=bmf.verts)
    fl = obj_from_bm(bmf, 'AMB_FLOOR', fm); fl.parent = van; amb_parts.append(fl)
    van.location = (VX, VY, 0); van.rotation_euler.z = math.radians(180)        # front -X (road), rear +X (curb)
    for o in amb_parts: others.append(o)
    for k, hg in enumerate(doors):           # open wide, shut at 42.2
        sgn = -1 if k == 0 else 1
        hg.rotation_euler.z = math.radians(sgn * 105); hg.keyframe_insert('rotation_euler', frame=A0); hg.keyframe_insert('rotation_euler', frame=t_shut - 7)
        hg.rotation_euler.z = 0.0; hg.keyframe_insert('rotation_euler', frame=t_shut)
    bpy.context.view_layer.update()
    rear_x = (van.matrix_world @ Vector((xr, 0, 0))).x
    # medics run alongside the stretcher (one each side, inner hand on the side rail); the stretcher goes where
    # THEY go (its x follows their hips), then slides into the van (legs fold, frame settles on the cargo floor)
    stre, sparts = make_stretcher('STRETCHER'); others += sparts
    legs = [o for o in sparts if o.name.endswith('_legs') or o.name.endswith('_wheels')]
    x_stop = rear_x + 1.05 + 0.2
    medics = []
    for r, side, seed in (('medic_1', -1, 1), ('medic_2', 1, 2)):
        items = [dict(clip='run_jog', start=1.0, end=1.0 + (t_in - A0) / FPS), dict(clip='idle_still', start=1.0, end=1.0 + (A1 - t_in) / FPS, blend=0.4)]
        a2, ms2, ex2, res2 = person(r, items, A0, (LX - 3.0, VY + side * (0.66 if side < 0 else 0.78)), -90, CURB_H, fix_upright=False)
        dx = (x_stop + 0.15) - res2.hips[t_in - A0, 0]
        res2.hips = res2.hips + np.array([dx, 0, 0]); mocap.write_action(res2.T, res2.M, res2.hips, A0, res2.action.name)
        upright(a2, range(A0, A1 + 1)); medics.append((r, side, seed, a2, ms2, ex2, res2))
    hx = (medics[0][6].hips[:, 0] + medics[1][6].hips[:, 0]) / 2 - 0.15
    def sx(f):
        if f <= t_in: return float(hx[f - A0])
        u = ease((f - t_in) / (t_shut - 9 - t_in)); return x_stop - 2.45 * u
    for f in range(A0, A1 + 1):
        u = ease((f - t_in) / (t_shut - 9 - t_in)) if f > t_in else 0.0
        z = CURB_H + u * (0.66 + 0.01 - 0.76 - CURB_H)
        key_obj(stre, f, (sx(f), VY, z), (0, 0, 0))
        for lg in legs:
            lg.scale = (1, 1, max(0.05, 1 - u)); lg.keyframe_insert('scale', frame=f)
    for r, side, seed, a2, ms2, ex2, res2 in medics:
        T = res2.T; P = mocap.target_fk(T, res2.M, res2.hips)
        hand = 'Right' if side < 0 else 'Left'          # facing -X: the +Y side is the right hand
        shx = P[:, T.map[hand + 'Arm'], 0]
        tgt = np.array([[min(max(shx[i] - 0.18, sx(A0 + i) - 0.68), sx(A0 + i) - 0.05), VY + side * 0.38, CURB_H + 0.78 + 0.16 + 0.06] for i in range(len(res2.M))])
        w = np.clip((np.arange(len(res2.M)) - (t_in + 4 - A0)) / 6.0, 0, 1)[:, None]        # let go as it slides in
        tgt = tgt * (1 - w) + P[:, T.map[hand + 'Hand']] * w
        res2.M = mocap.arm_ik(T, res2.M, res2.hips, hand, tgt, P)
        # palm down on the rail, fingers pointing across it toward the stretcher (they curl round it below)
        res2.M = grip34.orient_hand(T, res2.M, hand, np.array([-0.35, -side * 1.0, -0.25]), np.array([0, 0, -1.0]), (1 - w[:, 0]))
        from shot34 import clamp_wrists; clamp_wrists(res2); mocap.write_action(T, res2.M, res2.hips, A0, res2.action.name)
        rails = [o for o in sparts if '_rail' in o.name]
        grip34.autogrip(a2, hand, rails, list(range(A0, t_in + 4, 3)) + [t_in + 4])
        sc.frame_set(A0 + 10); print('GRIPCHK', r, a2.matrix_world @ a2.pose.bones[[b.name for b in a2.pose.bones if mocap.canonical(b.name) == hand + 'Hand'][0]].head, tgt[10])
        upright(a2, range(A0, A1 + 1))
        set_qa(grips=[[a2.name, hand, [o.name for o in sparts if '_rail' in o.name], A0, t_in + 3]], contacts=[[a2.name, o.name] for o in sparts])
        faces.key(ms2, A0, 'neutral'); faces.blinks(ms2, A0, A1, FPS, seed=seed); chars += ms2 + ex2
    # attacker sits up on the mattress, confused, hands empty, resting on the mattress; rides with the stretcher
    mat_top = 0.78 + 0.07 + 0.05
    sc.frame_set(A0)
    a, ms, ex, res = person('attacker', [dict(clip='sit_ground', start=3.0, end=3.0 + NF / FPS * 0.5, speed=0.5)], A0, (sx(A0) + 0.2, VY), -90, CURB_H + mat_top)
    sc.frame_set(A0); lo_, hi_ = eval_bbox(ms)          # put his seat ON the mattress (sit clip: lowest point = buttocks/heels)
    res.hips = res.hips + np.array([0, 0, CURB_H + mat_top + 0.002 - lo_.z]); mocap.write_action(res.T, res.M, res.hips, A0, res.action.name)
    upright(a, range(A0, A1 + 1))
    sc.frame_set(A0); bpy.context.view_layer.update()
    a.parent = stre; a.matrix_parent_inverse = stre.matrix_world.inverted()
    set_qa(contacts=[[a.name, o.name] for o in sparts + amb_parts])
    faces.key(ms, A0, 'neutral'); faces.key(ms, t_face - 3, 'shocked'); faces.blinks(ms, A0, t_face - 6, FPS, seed=9)
    faces.key(ms, t_face + 18, 'blink'); faces.key(ms, t_face + 22, 'shocked'); chars += ms + ex
    def camfn(f, u):
        sc.frame_set(f); p = stre.matrix_world.translation.copy()
        tight = ease((f - t_face + 6) / 10.0)
        pos1 = Vector((p.x - 1.5 + 0.3 * tight, VY - 3.4 + 0.6 * tight, 1.75)); look1 = Vector((p.x + 0.3, VY, CURB_H + 1.35)); l1 = 26 + 12 * tight
        e2 = ease((f - t_in) / (A1 - t_in))
        pos2 = Vector((rear_x + 3.2 - 0.9 * e2, VY - 3.0 + 1.6 * e2, 1.55)); look2 = Vector((rear_x, VY, 1.25)); l2 = 30 + 8 * e2
        w = ease((f - t_in - 2) / 16.0)
        return pos1.lerp(pos2, w), look1.lerp(look2, w), l1 + (l2 - l1) * w
    make_cam(camfn, A0, A1)

if SHOT in ('11', '12'):
    t_straw = fr(46.5)
    k, kp = make_knife('KNIFE_STUCK'); others += kp
    # owner: the knife must be VERY clear in the scarecrow. Blade buried in the robe below the scarf (only ~4 cm of
    # steel + the whole black handle show), handle sticking out toward the street, turned toward the camera, tilted
    # (stabbed in from above); 1.25x so it reads at PS1 resolution; soft glowing outline (CLAUDE.md 13.3 move 7).
    k.scale = (1.6,) * 3
    k.rotation_euler = (math.radians(90), math.radians(16), math.radians(18))     # blade INTO the robe (+X), handle out toward the street; camera sees it from the side
    bpy.context.view_layer.update()
    blade_root = k.matrix_world @ Vector((0.065 + 0.035, 0, 0))
    k.location += CHEST - blade_root; bpy.context.view_layer.update()
    glow = bpy.data.materials.new('knife_glow'); glow.use_nodes = True; nt = glow.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (1.0, 0.93, 0.7, 1); em.inputs[1].default_value = 3.0
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0]); glow.use_backface_culling = True
    for o in kp:
        o.data.materials.append(glow)
        md = o.modifiers.new('outline', 'SOLIDIFY'); md.thickness = 0.008; md.offset = 1.0; md.use_flip_normals = True
        md.use_rim = False; md.material_offset = len(o.data.materials) - 1
    # straw bits poking out round the knife (appear at 46.5 in shot 11, stay in 12)
    sm = mat('straw', (0.85, 0.72, 0.35), rough=0.8); rnd = random.Random(3)
    straws = []
    for i in range(9):
        bm = bmesh.new(); g = bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=0.004, radius2=0.002, depth=rnd.uniform(0.08, 0.16))
        bmesh.ops.translate(bm, vec=(0, 0, g['verts'][0].co.z * -1 + 0.0), verts=bm.verts)
        o = obj_from_bm(bm, 'STRAW_%d' % i, sm); a_ = rnd.uniform(0, 2 * math.pi)
        o.location = CHEST + Vector((-0.06, 0.06 * math.cos(a_), 0.06 * math.sin(a_)))
        o.rotation_euler = (rnd.uniform(-0.6, 0.6), math.radians(-90) + rnd.uniform(-0.5, 0.5), 0); straws.append(o); others.append(o)
        if SHOT == '11':
            o.scale = (1, 1, 0.01); o.keyframe_insert('scale', frame=t_straw - 1); o.scale = (1, 1, 1); o.keyframe_insert('scale', frame=t_straw + 4 + i % 3)
    if SHOT == '11':
        def camfn(f, u):
            e = ease(u)
            pos = Vector((LX - 3.8 + 2.8 * e, LOT_Y - 1.6 + 0.2 * e, CURB_H + 0.5 + (CHEST.z - CURB_H - 0.35) * e))
            look = Vector((LX - 2.0, LOT_Y, CURB_H + 0.1)).lerp(CHEST + Vector((-0.1, 0, 0.05)), e)
            return pos, look, 24 + 20 * e
    else:
        # one straw drifts down from the chest, swaying
        dr = straws[0].copy(); dr.data = straws[0].data; sc.collection.objects.link(dr); others.append(dr)
        for f in range(A0, A1 + 1):
            u = (f - A0) / FPS
            dr.location = CHEST + Vector((-0.22 - 0.05 * u, 0.12 * math.sin(u * 3.0), -0.35 * u)); dr.rotation_euler = (math.sin(u * 4) * 0.8, 1.2 + u * 0.5, 0)
            dr.keyframe_insert('location', frame=f); dr.keyframe_insert('rotation_euler', frame=f)
        FACE = Vector((slo.x + 0.05, LOT_Y, shi.z - 0.42))
        def camfn(f, u):
            # starts on the chest with the knife big in frame, tilts/pushes up to the face; keeps moving to the end
            e = ease(u)
            look = (CHEST + Vector((-0.1, 0, 0.1))).lerp(FACE + Vector((0, 0, -0.03)), e)
            pos = Vector((LX - 1.25 - 0.85 * e, LOT_Y - 1.55 + 0.85 * e, CHEST.z - 0.05 + (FACE.z - CHEST.z) * e))
            return pos, look, 40 + 6 * e
    make_cam(camfn, A0, A1)

finish(OUT, F0, F1, MODE, setm + props, others, chars, STEP)
