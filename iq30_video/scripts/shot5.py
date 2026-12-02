"""iq30 scene 5 shots. usage: shot5.py -- SHOT OUTDIR [f0 f1 [step]] [--still F] [--raw]
SHOT in 1 2a 2b 3 4. Renders 480x270 Cycles -> ps1.post 960x540 PNGs named f%04d.png (global frame numbers, 24 fps)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, json
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
from s5lib import *
import mocap

FPS = 24
SHOTS = {'1': (1, 79), '2a': (80, 143), '2b': (144, 212), '3': (213, 282), '4': (283, 406)}
def T(sec): return int(round(sec * FPS)) + 1          # voice second -> frame

argv = sys.argv[sys.argv.index('--') + 1:]
SHOT, OUT = argv[0], argv[1]
RAW = '--raw' in argv
nums = [a for a in argv[2:] if a.lstrip('-').isdigit()]
F0, F1 = SHOTS[SHOT]
if '--still' in argv: R0 = R1 = int(argv[argv.index('--still') + 1]); STEP = 1
elif len(nums) >= 2: R0, R1 = int(nums[0]), int(nums[1]); STEP = int(nums[2]) if len(nums) > 2 else 1
else: R0, R1, STEP = F0, F1, 1
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = F0, F1
CHARS = []          # (arm, meshes, extra)
PS1_SET = []        # set meshes for the PS1 texture pass

def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def ease_out(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 2.2

def cam_path(keys, lens):
    """keys: list of (frame, loc, look). Eased (start fast, land soft) between keys; keyed every frame."""
    c = camera(keys[0][1], keys[0][2], lens)
    for f in range(F0, F1 + 1):
        for (fa, la, ka), (fb, lb, kb) in zip(keys, keys[1:]):
            if fa <= f <= fb:
                t = ease_out((f - fa) / max(1, fb - fa)); break
        else:
            (fa, la, ka), (fb, lb, kb), t = keys[-2], keys[-1], 1.0
        loc = Vector(la).lerp(Vector(lb), t); look = Vector(ka).lerp(Vector(kb), t)
        c.location = loc; c.rotation_euler = (look - loc).to_track_quat('-Z', 'Y').to_euler()
        c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_euler', frame=f)
    return c

def person(role, at, heading, seq, floor_z=0.0, start=None, **kw):
    arm, ms, ex = load_role5(role)
    arm.location = (at[0], at[1], floor_z); bpy.context.view_layer.update()
    res = mocap.apply(arm, seq, start_frame=start or F0 - 12, at=at, heading=heading, floor_z=floor_z, **kw)
    CHARS.append((arm, ms, ex, res))
    return arm, ms, ex, res

def unlock_knees(res, drop=0.03, min_bend=8.0):
    """CMU standing clips lock the knees a little past straight on these rigs: lower the hips by `drop` where a knee is
    straighter than min_bend and re-solve both legs (ankles stay planted) with the knee pole pointing FORWARD."""
    T_ = res.T; M = res.M; H = res.hips.copy()
    P = mocap.target_fk(T_, M, H)
    def bend(side):
        u, l, a = P[:, T_.map[side + 'UpLeg']], P[:, T_.map[side + 'Leg']], P[:, T_.map[side + 'Foot']]
        v1 = l - u; v2 = a - l
        c = (v1 * v2).sum(-1) / (np.linalg.norm(v1, axis=-1) * np.linalg.norm(v2, axis=-1) + 1e-9)
        return np.degrees(np.arccos(np.clip(c, -1, 1)))
    need = np.minimum(bend('Left'), bend('Right')) < min_bend
    if not need.any(): return res
    w = np.convolve(need.astype(float), np.ones(9) / 9, 'same'); w = np.clip(w * 2, 0, 1)
    H2 = H - np.array([0, 0, 1.0]) * (drop * w)[:, None]
    P2 = mocap.target_fk(T_, M, H2)
    for side in ('Left', 'Right'):
        iu, il, ia = T_.map[side + 'UpLeg'], T_.map[side + 'Leg'], T_.map[side + 'Foot']
        hp, kn, an = P2[:, iu], P2[:, il], P2[:, ia]
        tgt = P[:, ia]
        fwd = np.cross(P[:, T_.map['LeftUpLeg']] - P[:, T_.map['RightUpLeg']], np.array([0, 0, 1.0]))
        fwd /= np.linalg.norm(fwd, axis=-1, keepdims=True) + 1e-9
        pole = (hp + tgt) / 2 + fwd * 0.6
        nk, na = mocap.two_bone_ik(hp, kn, an, tgt, pole)
        R1 = mocap.swing(kn - hp, nk - hp); kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp); an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
        R2 = mocap.swing(an1 - kn1, na - kn1)
        M = M.copy(); M[:, iu] = R1 @ M[:, iu]; M[:, il] = R2 @ R1 @ M[:, il]
        P2 = mocap.target_fk(T_, M, H2)
    res.M, res.hips = M, H2
    mocap.write_action(T_, res.M, res.hips, res.frames[0], res.action.name)
    return res

def polish(arm, res, sigma=1.3):
    """owner: no shaking - Gaussian-smooth every bone curve of this character over the shot"""
    smooth_action(arm, F0, F1, lambda f: sigma)

def seq(*items):
    s = mocap.Sequence(fps=FPS)
    for it in items: s.add(**it)
    return s

def bone(arm, canon):
    return [b.name for b in arm.pose.bones if mocap.canonical(b.name) == canon][0]

def attach(obj, arm, canon, frame):
    """Child Of the bone, keeping obj's current world transform at `frame`."""
    sc.frame_set(frame); bpy.context.view_layer.update()
    mw = obj.matrix_world.copy()
    c = obj.constraints.new('CHILD_OF'); c.target = arm; c.subtarget = bone(arm, canon)
    bpy.context.view_layer.update()
    pb = arm.pose.bones[c.subtarget]; c.inverse_matrix = (arm.matrix_world @ pb.matrix).inverted()
    bpy.context.view_layer.update()
    err = (obj.matrix_world.translation - mw.translation).length
    if err > 1e-3: print('ATTACH WARN', obj.name, err, obj.matrix_world.to_scale())
    return c

def hand_frame(arm, side, f):
    """world (palm centre, along = wrist->fingers, palm normal) for a hand at frame f."""
    sc.frame_set(f); bpy.context.view_layer.update(); W = arm.matrix_world
    pb = arm.pose.bones[bone(arm, side + 'Hand')]
    h, t = W @ pb.head, W @ pb.tail; along = (t - h).normalized()
    M3 = (W @ pb.matrix).to_3x3(); x = M3.col[0].normalized(); z = M3.col[2].normalized()
    return h + (t - h) * 0.55, along, x, z

def curl_fingers(arm, side, frames, amount=1.0, thumb=0.6):
    """grip pose: curl every finger joint toward the palm (within limits), keyed on frames."""
    names = [b for b in arm.pose.bones if b.name.split(':')[-1].startswith(side + 'Hand') and b.name[-1].isdigit() and not b.name.endswith(side + 'Hand')]
    for f in frames:
        for pb in names:
            k = int(pb.name[-1])
            if k > 3: continue
            th = 'Thumb' in pb.name
            ang = math.radians((30 if th else 70) * (thumb if th else amount) * (0.8 if k == 1 else 1.0))
            pb.rotation_mode = 'QUATERNION'
            ax = 'Z' if th else 'X'
            q = Euler((ang, 0, 0) if ax == 'X' else (0, 0, ang * (1 if side == 'Left' else -1))).to_quaternion()
            pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=f)

def qa():
    """scripted scans on every frame of this shot (UPDATES 2026-11-29): mocap.check (joints, self-intersection, floor,
    body inside set/props), bone jitter (2nd difference), character-vs-character mesh overlap."""
    from mathutils.bvhtree import BVHTree
    def wbvh(objs, dg):
        vs, ps = [], []
        for o in objs:
            e = o.evaluated_get(dg); me = e.to_mesh(); mw = o.matrix_world; off = len(vs)
            vs += [mw @ v.co for v in me.vertices]; ps += [[off + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
        return BVHTree.FromPolygons(vs, ps) if ps else None
    out = {'shot': SHOT, 'frames': [F0, F1], 'chars': {}}
    def near(ms, objs, pad=0.6):
        lo, hi = eval_bbox(ms); r = []
        for o in objs:
            if o.type != 'MESH' or o.hide_render: continue
            a, b = bbox([o])
            if all(a[i] < hi[i] + pad and b[i] > lo[i] - pad for i in range(3)): r.append(o)
        return r
    sc.frame_set((F0 + F1) // 2)
    for arm, ms, ex, res in CHARS:
        obst = [o for o in near(ms, PS1_SET) if o.name.startswith(('Main_', 'B_', 'HOSP', 'AMB', 'ROAD', 'WALK', 'GROUND', 'OR_LAMP', 'MONITOR'))]
        f0, f1 = res.frames; res.frames = (max(f0, F0), min(f1, F1)); res.M = res.M[res.frames[0] - f0: res.frames[1] - f0 + 1]; res.hips = res.hips[res.frames[0] - f0: res.frames[1] - f0 + 1]
        rep = mocap.check(arm, res, obstacles=[], every=1, verbose=False)
        # body vs set/props: real triangle intersections (world space)
        dg = bpy.context.evaluated_depsgraph_get()
        props = [o for o in near(ms, PS1_SET) if o.type == 'MESH' and o not in ms and o not in ex and not o.name.startswith(('Main_4m', 'Main_3m', 'Main_17m', 'GROUND', 'WALK', 'ROAD'))]
        stat = {o.name: wbvh([o], dg) for o in props if not o.constraints and not o.parent}
        hits = {}
        for f in range(F0, F1 + 1):
            sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); tb = wbvh(ms, dg)
            for o in props:
                to = stat.get(o.name) or wbvh([o], dg)
                if to is None: continue
                n = len(tb.overlap(to))
                if n: hits.setdefault(o.name, []).append((f, n))
        rep['props'] = hits
        # jitter: world rotation 2nd difference of head / spine / shoulders / hands
        names = [b.name for b in arm.pose.bones if mocap.canonical(b.name) in ('Head', 'Neck', 'Spine1', 'Spine2', 'LeftArm', 'RightArm', 'LeftHand', 'RightHand')]
        Q = {n: [] for n in names}
        for f in range(F0, F1 + 1):
            sc.frame_set(f)
            for n in names: Q[n].append((arm.matrix_world @ arm.pose.bones[n].matrix).to_quaternion())
        jit = {}
        for n, qs in Q.items():
            for i in range(1, len(qs) - 1):
                a = qs[i - 1].rotation_difference(qs[i]); b = qs[i].rotation_difference(qs[i + 1])
                acc = abs(math.degrees(b.angle) - math.degrees(a.angle))
                if acc > 2.0: jit.setdefault(n.split(':')[-1], []).append((F0 + i, round(acc, 1)))
        out['chars'][arm.name] = {'floor': rep['floor'], 'props': rep['props'], 'self': rep['self'], 'joints': rep['joints'], 'slide_cm': rep['slide_cm'], 'jitter': jit}
    # character vs character
    cc = {}
    for i in range(len(CHARS)):
        for j in range(i + 1, len(CHARS)):
            bad = []
            for f in range(F0, F1 + 1):
                sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
                n = len(wbvh(CHARS[i][1], dg).overlap(wbvh(CHARS[j][1], dg)))
                if n: bad.append((f, n))
            cc[CHARS[i][0].name + ' x ' + CHARS[j][0].name] = bad
    out['char_vs_char'] = cc
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(f'{OUT}/qa_{SHOT}.json', 'w'), indent=1, default=str)
    print('QA written', SHOT)

def finish(objs_ps1_chars):
    if '--qa' in argv:
        qa(); return
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4; sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'Standard'
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    if not RAW:
        ps1.textures(PS1_SET, 128); ps1.wobble(objs_ps1_chars)
    sc.render.resolution_x, sc.render.resolution_y = (960, 540) if RAW else (480, 270)
    sc.render.image_settings.file_format = 'PNG'
    if '--who' in argv:
        sc.frame_set(R0); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        cam = sc.camera
        for dx in (-0.4, 0, 0.4):
            for dz in (-0.2, 0.2):
                d = (cam.matrix_world.to_3x3() @ Vector((dx, dz, -1))).normalized()
                h = sc.ray_cast(dg, cam.matrix_world.translation, d); print('WHO', dx, dz, h[4].name if h[0] else None, h[1] if h[0] else '')
    if '--top' in argv:
        c = sc.camera; c.animation_data_clear(); c.location = (0.3, -1.0, 2.6); c.rotation_euler = (0, 0, 0); c.data.lens = 12
        for o in bpy.data.objects:
            if o.name.startswith(('Main_1m', 'Main_61m', 'Main_Light', 'Main_9m', 'Main_Lights')): o.hide_render = True
    if '--view' in argv:
        v = [float(x) for x in argv[argv.index('--view') + 1].split(',')]
        c = sc.camera; c.animation_data_clear(); c.location = v[:3]; c.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = v[6]
    for f in range(R0, R1 + 1, STEP):
        sc.frame_set(f); p = f'{OUT}/f{f:04d}.png'; sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        if not RAW: ps1.post(p, p, (960, 540))
        print('RENDERED', f, flush=True)

# =====================================================================================
def exterior():
    st = []
    hosp, hm = load_hospital((0, 0, 0.15), -90.0, 11.27 * 1.5)
    lo, hi = bbox(hm); print('HOSP', lo, hi)
    fy = lo.y                                   # front of the entrance block
    RW = 7.0; road_y = fy - 9.0 - RW / 2
    st.append(sets34.road_strip('ROAD', 'dashed', (0, road_y), 90, 160, RW))
    st.append(sets34.sidewalk('WALK_N', (0, (road_y + RW / 2 + fy) / 2 + 1), 90, 160, fy - road_y - RW / 2 + 2, 0.15))
    st.append(sets34.sidewalk('WALK_S', (0, road_y - RW / 2 - 2.0), 90, 160, 4.0, 0.15))
    st.append(sets34.ground_plane((0, 0), 400, -0.02))
    # rows of buildings: beside the hospital (both sides) and across the street (owner: no bare roads)
    half = (hi.x - lo.x) / 2 + 1.5; bf = fy + 2.0
    b = sets34.building_row((-half, bf), (-1, 0), 55, 0, seed=51) + sets34.building_row((half, bf), (1, 0), 55, 0, seed=52)
    b += sets34.building_row((-80, road_y - RW / 2 - 4.0), (1, 0), 160, 180, seed=53)
    # ambulance parked crooked across the front walk in front of the doors, rear wheels on the road edge
    van = load_van('AMBULANCE', ambulance=True, loc=(-0.6, fy - 4.6, 0.15), heading=math.radians(-28))
    world((0.62, 0.72, 0.9), 0.9); sun((50, 0, -35), 3.2, (1.0, 0.94, 0.84))
    PS1_SET.extend(hm + st + b + [van] + list(van.children))
    return fy, van, road_y

if SHOT == '1':
    fy, van, road_y = exterior()
    cam_path([(F0, (6.5, road_y - 1.0, 0.45), (0.0, fy, 6.5)), (F1, (3.2, fy - 11.0, 0.7), (-0.3, fy, 3.0))], 18)
    finish([van] + list(van.children))
    os._exit(0)

# =====================================================================================
BED_A = (-1.62, -1.05)     # room bed by the left wall: mattress top ~0.62, head end at -Y (pillow y -1.8)
BED_B = (1.62, -1.05)
MATTRESS = 0.62

def lay_down(arm, ms, center, head_dir, top_z, frame):
    """turn/move a lying character (lie_back_get_up start) so the head points along head_dir and the back rests on top_z."""
    sc.frame_set(frame); bpy.context.view_layer.update(); W = arm.matrix_world
    hd = W @ arm.pose.bones[bone(arm, 'Head')].head; hp = W @ arm.pose.bones[bone(arm, 'Hips')].head
    d = hd - hp; d.z = 0; ang = math.atan2(head_dir[1], head_dir[0]) - math.atan2(d.y, d.x)
    top = arm
    while top.parent: top = top.parent
    piv = Matrix.Translation(hp)
    top.matrix_world = piv @ Matrix.Rotation(ang, 4, 'Z') @ piv.inverted() @ top.matrix_world; bpy.context.view_layer.update()
    hd = W @ arm.pose.bones[bone(arm, 'Head')].head; hp = arm.matrix_world @ arm.pose.bones[bone(arm, 'Hips')].head
    mid = (hd + hp) / 2
    top.location += Vector((center[0] - mid.x, center[1] - mid.y, 0)); bpy.context.view_layer.update()
    lo, hi = eval_bbox(ms); top.location.z += top_z - lo.z + 0.004; bpy.context.view_layer.update()

def drape_sheet(name, under, x0, x1, y0, y1, edge_z, res=0.03, lift=0.018, color=(0.85, 0.9, 0.88)):
    """sheet over a lying body: grid raycast down onto `under` (body + mattress); beyond the mattress it hangs down."""
    img = noise_image(name + '_tex', color, 0.025, 32, 91)
    m = mat(name + '_m', color, rough=0.95, spec=0.05, img=img)
    nx, ny = int((x1 - x0) / res) + 1, int((y1 - y0) / res) + 1
    dg = bpy.context.evaluated_depsgraph_get()
    from mathutils.bvhtree import BVHTree
    trees = [BVHTree.FromObject(o, dg) for o in under]; mws = [o.matrix_world for o in under]
    Z = np.full((ny, nx), -1.0)
    for j in range(ny):
        for i in range(nx):
            p = Vector((x0 + i * res, y0 + j * res, 3.0)); best = None
            for t, mw in zip(trees, mws):
                mi = mw.inverted(); lp = mi @ p; ld = (mi.to_3x3() @ Vector((0, 0, -1))).normalized()
                hit = t.ray_cast(lp, ld)
                if hit[0] is not None:
                    z = (mw @ hit[0]).z
                    if best is None or z > best: best = z
            Z[j, i] = best if best is not None else -1
    # smooth (cloth bridges gaps), never below the surface
    from scipy.ndimage import maximum_filter, gaussian_filter
    base = Z.copy(); Zs = gaussian_filter(maximum_filter(Z, 5), 1.5); Z = np.maximum(Zs, base) + lift
    Z = np.where(Z < edge_z - 0.05, edge_z - 0.22, Z)
    bm = bmesh.new(); vs = [[bm.verts.new((x0 + i * res, y0 + j * res, Z[j, i])) for i in range(nx)] for j in range(ny)]
    uv = bm.loops.layers.uv.new('UVMap')
    for j in range(ny - 1):
        for i in range(nx - 1):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            for l in f.loops: l[uv].uv = (l.vert.co.x * 2, l.vert.co.y * 2)
    o = obj_from_bm(bm, name, m)
    for p_ in o.data.polygons: p_.use_smooth = True
    return o

def or_set():
    root, rm, by = load_room(); room_lights()
    PS1_SET.extend(rm)
    lamp = make_surgery_lamp(loc=(BED_A[0] + 0.25, BED_A[1] + 0.2), lamp_z=1.95, ceiling_z=2.8)
    mon, mp = make_monitor(loc=(-0.55, -2.0, 0.02), heading=math.radians(200))
    PS1_SET.extend(lamp + mp)
    return rm

def or_cast():
    # patient lying still on the bed, head toward -Y, under a sheet up to the chin; nervous
    pat, pm, pe, pres = person('or_patient', (BED_A[0], BED_A[1]), 0, seq(dict(clip='lie_back_get_up', start=0.1, end=0.8, hold=14)), floor_z=0.0, start=F0 - 12, plant_feet=False)
    lay_down(pat, pm, (BED_A[0], -1.42), (0, -1), MATTRESS, F0)
    # surgeon in the aisle facing the bed (-X): holds the fork (right) and banana (left), raises them on "fork"
    s = seq(dict(clip='look_at_device', start=0.0, end=6.4))
    sur, sm, se, sres = person('surgeon', (-0.5, -0.95), -90, s, start=T(4.2) - T(1.25) + 1, floor_z=0.02)
    unlock_knees(sres, min_bend=999)
    upright(sur, range(F0, F1 + 1))
    hold_still(sur, T(4.85), keep=('Neck', 'Head'))     # owner: hands rock-steady while he holds the fork and banana
    return (pat, pm), (sur, sm, se, sres)

def hold_still(arm, f_hold, keep=(), ease_f=5):
    """from f_hold on, every bone except `keep` holds its pose at f_hold (eased in over ease_f frames), so the hands
    and what they hold stay perfectly still; only the kept bones (head turns) and the face move."""
    act = arm.animation_data.action
    for fc in act.fcurves:
        if not fc.data_path.startswith('pose.bones'): continue
        bn = fc.data_path.split('"')[1]
        if mocap.canonical(bn) in keep: continue
        v0 = fc.evaluate(f_hold)
        for k in fc.keyframe_points:
            f = k.co[0]
            if f <= f_hold - ease_f: continue
            w = ease((f - (f_hold - ease_f)) / ease_f)
            nv = k.co[1] * (1 - w) + v0 * w; d = nv - k.co[1]
            k.co[1] = nv; k.handle_left[1] += d; k.handle_right[1] += d
        fc.update()

def hold_props(sur):
    """fork in the right fist, banana in the left, fixed in the palm (Child Of the hand bone)."""
    f = T(5.0)
    fork = make_fork(); ban = make_banana()
    for obj, side, flip in ((fork, 'Right', 1), (ban, 'Left', -1)):
        c, along, x, z = hand_frame(sur, side, f)
        up = Vector((0, 0, 1)); fwd = along.cross(up).normalized() if abs(along.dot(up)) < 0.95 else x
        # object length axis (+X) points up out of the top of the fist, slightly forward
        ax = (up * 0.9 + along * 0.35).normalized(); y = fwd.cross(ax).normalized(); zz = ax.cross(y)
        obj.matrix_world = Matrix.Translation(c - ax * 0.05) @ Matrix((ax, y, zz)).transposed().to_4x4()
        attach(obj, sur, side + 'Hand', f)
        curl_fingers(sur, side, range(F0, F1 + 1), 1.0, 0.7)
    PS1_SET.extend([fork, ban] + list(ban.children))
    return fork, ban

if SHOT in ('2a', '2b'):
    rm = or_set()
    (pat, pm), (sur, sm, se, sres) = or_cast()
    fork, ban = hold_props(sur)
    sc.frame_set(F0); bpy.context.view_layer.update()
    chin_y = (pat.matrix_world @ pat.pose.bones[bone(pat, 'Head')].head).y + 0.07
    sheet = drape_sheet('OR_SHEET', pm + [o for o in rm if o.name.startswith(('Main_45', 'Main_43', 'Main_46', 'Main_8m'))],
                        BED_A[0] - 0.62, BED_A[0] + 0.62, chin_y, 0.25, MATTRESS, color=(0.55, 0.72, 0.66))
    PS1_SET.append(sheet)
    faces.blinks(pm, F0, F1); faces.key(pm, F0, 'scared')
    faces.blinks(sm, F0, F1); faces.key(sm, F0, 'neutral'); faces.key(sm, T(6.45), 'shocked')
    fk = lambda f: (fork.matrix_world.translation.copy())
    # eyes lead, then head: fork (6.5) -> banana (6.95) -> fork (7.35) -> banana (7.8), back to centre for the shrug
    sc.frame_set(T(6.5)); bpy.context.view_layer.update(); FP = fork.matrix_world @ Vector((0.17, 0, 0)); BP = ban.matrix_world @ Vector((0.1, 0, 0))
    def tgt(f):
        t = (f - 1) / FPS
        return FP if t < 6.75 or 7.15 < t < 7.6 or t > 8.1 else BP
    def wgt(f):
        t = (f - 1) / FPS
        return ease((t - 6.3) / 0.25)
    look_at(sur, range(F0, F1 + 1), tgt, wgt, max_yaw=35, max_pitch=0)
    look_at(pat, range(F0, F1 + 1), lambda f: sur.matrix_world @ sur.pose.bones[bone(sur, 'Head')].head, lambda f: 0.6, max_yaw=40, max_pitch=30)
    polish(sur, sres); polish(pat, None)
    if '--handcheck' in argv:
        pts = []
        for f in range(max(F0, T(4.9)), F1 + 1):
            sc.frame_set(f); bpy.context.view_layer.update(); pts.append(fork.matrix_world.translation.copy())
        mv = max((a - b).length for a, b in zip(pts, pts[1:])) if len(pts) > 1 else 0
        print('HANDCHECK max fork move per frame (mm):', round(mv * 1000, 2), 'total drift (mm):', round((pts[-1] - pts[0]).length * 1000, 2) if pts else 0)
    chars = sm + se + pm
    if '--debug' in argv:
        sc.frame_set(T(5.0)); bpy.context.view_layer.update()
        for nm, a in (('PAT', pat), ('SUR', sur)):
            W = a.matrix_world; print(nm, 'head', W @ a.pose.bones[bone(a, 'Head')].head, 'hips', W @ a.pose.bones[bone(a, 'Hips')].head)
        print('SHEET', bbox([sheet])); print('FORK', fork.matrix_world.translation, 'BAN', ban.matrix_world.translation)
        c = camera((-0.8, -1.0, 6), (-0.8, -0.999, 0), 18); sc.camera = c
        if c.animation_data: c.animation_data_clear()
        c.location = (-0.8, -1.0, 6); c.rotation_euler = (0, 0, 0)
        for o in rm:
            if o.name.startswith(('Main_1m', 'Main_61m', 'Main_Light')): o.hide_render = True
    if SHOT == '2a':
        # push in from the surgeon (medium) to his raised hands: fork, then slide to the banana
        sc.frame_set(T(5.0)); bpy.context.view_layer.update()
        H = (fork.matrix_world.translation + ban.matrix_world.translation) / 2
        cam_path([(F0, (-2.25, 0.05, 1.3), (-0.6, -0.95, 1.2)),
                  (T(4.9), (-1.85, -0.55, 1.38), fork.matrix_world.translation + Vector((0, 0, 0.04))),
                  (F1, (-1.7, -0.85, 1.36), ban.matrix_world.translation + Vector((0, 0, 0.04)))], 28)
    else:
        # over the patient's shoulder: his head in the foreground, the surgeon deciding; slow sideways drift
        cam_path([(F0, (-2.4, -1.96, 1.13), (-0.68, -1.0, 1.12)), (F1, (-2.3, -1.76, 1.15), (-0.62, -0.95, 1.18))], 33)
    finish(chars)
    os._exit(0)

# =====================================================================================
WARD_C = (1.56, -1.05)

def ward_set():
    root, rm, by = load_room(); room_lights()
    for o in rm:
        if o.name.startswith('Main_9m'): o.hide_render = True; o.hide_viewport = True     # ceiling curtain track + curtains (block the camera)
    PS1_SET.extend(rm)
    hb = None
    for s_ in []:      # its blanket texture is missing in the download: plain pale-blue hospital blanket
        m = s_.material
        if m and any(n.type == 'TEX_IMAGE' and 'Fabric' in (n.image.name if n.image else '') for n in m.node_tree.nodes):
            s_.material = mat('blanket', (0.62, 0.72, 0.82), rough=0.9, img=noise_image('blanket_tex', (0.62, 0.72, 0.82), 0.03, 32, 95))
    return rm

def ward_patient(shot_start):
    """lying still on bed B, head toward -Y; on 'wrong legs' he lifts his head and shoulders to look at his legs."""
    t_up = 10.45
    hold = (t_up - (shot_start - 1) / FPS) + 0.5
    s = seq(dict(clip='lie_back_get_up_2', start=0.05, end=0.6, hold=hold), dict(clip='lie_back_get_up_2', start=1.2, end=2.3, blend=0.35, speed=1.0, hold=3))
    pat, pm, pe, res = person('ward_patient', WARD_C, 0, s, start=shot_start - 12, plant_feet=False)
    lay_down(pat, pm, (WARD_C[0], -1.6), (0, -1), MATTRESS, shot_start)
    return pat, pm, res

def leg_axis(arm, side, f):
    sc.frame_set(f); bpy.context.view_layer.update(); W = arm.matrix_world
    pb = arm.pose.bones[bone(arm, side + 'Leg')]
    return W @ pb.head, W @ pb.tail     # knee, ankle

def fit_cast(arm, meshes, side, f, name):
    knee, ankle = leg_axis(arm, side, f)
    ax = (knee - ankle).normalized(); L = (knee - ankle).length
    import numpy as np
    dg = bpy.context.evaluated_depsgraph_get(); rmax = [0.0, 0.0]
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.array([o.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear()
        d = co - np.array(ankle); t = d @ np.array(ax); rad = np.linalg.norm(d - np.outer(t, ax), axis=1)
        for k, (a, b) in enumerate(((0.02, 0.2), (0.7, 0.85))):
            sel = (t > a * L) & (t < b * L) & (rad < 0.12)
            if sel.any(): rmax[k] = max(rmax[k], float(rad[sel].max()))
    c = make_cast(name, L * 0.84, rmax[0] + 0.016, rmax[1] + 0.016)
    up = Vector((0, 0, 1)); x = ax.cross(up).normalized(); z = x.cross(ax)
    c.matrix_world = Matrix.Translation(ankle + ax * 0.02) @ Matrix((x, ax, z)).transposed().to_4x4()
    attach(c, arm, side + 'Leg', f)
    return c, (ankle, ax, L, rmax)

if SHOT == '3':
    rm = ward_set()
    pat, pm, pres = ward_patient(F0)
    # his LEFT leg is on the aisle side (head toward -Y): the healthy left leg gets the cast, the hurt right knee has the ice pack
    cast, (ankle, lax, L, rr) = fit_cast(pat, pm, 'Left', F0, 'CAST')
    knee_r, ankle_r = leg_axis(pat, 'Right', F0)
    dg = bpy.context.evaluated_depsgraph_get()
    hit = sc.ray_cast(dg, knee_r + Vector((0, 0, 0.5)), Vector((0, 0, -1)))
    ice = make_ice_pack(); rax = (knee_r - ankle_r).normalized(); xx = rax.cross(Vector((0, 0, 1))).normalized()
    ice.matrix_world = Matrix.Translation(hit[1] + Vector((0, 0, 0.002))) @ Matrix((rax, xx, Vector((0, 0, 1)))).transposed().to_4x4()
    attach(ice, pat, 'RightLeg', F0)
    # cast is wrapped on from the ankle up between 'Nurses' (9.0) and 'wrong legs' (10.75)
    for f in range(F0, F1 + 1):
        t = (f - 1) / FPS; k = 0.06 + 0.94 * ease((t - 9.0) / 1.75)
        cast.scale.y = k; cast.keyframe_insert('scale', index=1, frame=f)
    # nurse kneels at the bedside (CMU kneel clip, already down at the cut), hands on the leg by arm IK
    ks = seq(dict(clip='kneel', start=1.6, end=3.9, speed=0.85, hold=2))
    nur, nm, ne, nres = person('nurse', (0.55, ankle.y + lax.y * L * 0.45), 90, ks, start=F0 - 6, floor_z=0.02)
    Tn = nres.T; P = mocap.target_fk(Tn, nres.M, nres.hips)
    side_v = Vector((-1, 0, 0))     # toward the nurse
    tgtR = np.array(P[:, Tn.map['RightHand']]); tgtL = np.array(P[:, Tn.map['LeftHand']]); w = np.zeros(len(P))
    for i in range(len(P)):
        f = nres.frames[0] + i; t = (f - 1) / FPS
        s_ = 0.06 + 0.94 * ease((t - 9.0) / 1.75)
        front = ankle + lax * (L * 0.88 * s_)
        r = rr[0] + (rr[1] - rr[0]) * s_ + 0.012
        a = math.radians(30) * math.sin(2 * math.pi * 1.6 * t)
        for arr, back, ph in ((tgtR, 0.0, 0.0), (tgtL, 0.09, math.pi)):
            ang = a if ph == 0 else -a
            n = (Vector((0, 0, 1)) * math.cos(ang) + side_v * math.sin(ang)).normalized()
            p = front - lax * back + n * (r + 0.03) + side_v * 0.03
            arr[i] = np.array(p)
        w[i] = ease((t - 8.7) / 0.2) * (1 - ease((t - 10.85) / 0.4))
    base = P.copy()
    for side_, tg in (('Right', tgtR), ('Left', tgtL)):
        cur = base[:, Tn.map[side_ + 'Hand']]
        nres.M = mocap.arm_ik(Tn, nres.M, nres.hips, side_, cur + (tg - cur) * w[:, None], mocap.target_fk(Tn, nres.M, nres.hips))
    mocap.write_action(Tn, nres.M, nres.hips, nres.frames[0], nres.action.name)
    mocap.fix_floor(nur, nres)
    Pchk = mocap.target_fk(Tn, nres.M, nres.hips); ii = T(10.3) - nres.frames[0]
    print('DBGIK', 'R', Pchk[ii, Tn.map['RightHand']], tgtR[ii], 'L', Pchk[ii, Tn.map['LeftHand']], tgtL[ii], 'w', w[ii], 'sh', Pchk[ii, Tn.map['RightArm']])
    upright(nur, range(F0, F1 + 1))
    look_at(nur, range(F0, F1 + 1), lambda f: cast.matrix_world.translation + lax * 0.15, lambda f: 0.8, max_yaw=50, max_pitch=35)
    look_at(pat, range(F0, F1 + 1), lambda f: (nur.matrix_world @ nur.pose.bones[bone(nur, 'Head')].head) if (f - 1) / FPS < 10.5 else cast.matrix_world.translation + lax * 0.2,
            lambda f: 0.5, max_yaw=45, max_pitch=40)
    faces.blinks(pm, F0, F1); faces.key(pm, F0, 'neutral'); faces.key(pm, T(10.9), 'shocked')
    faces.blinks(nm, F0, F1); faces.key(nm, F0, 'neutral'); faces.key(nm, T(10.95), 'smile')
    PS1_SET.extend([cast, ice])
    polish(nur, nres); polish(pat, pres)
    # palms flat on the cast: turn each hand to point along the leg toward the knee and slightly down (weighted like the IK)
    for f in range(F0, F1 + 1):
        i = f - nres.frames[0]
        if i < 0 or i >= len(w) or w[i] <= 0: continue
        sc.frame_set(f); bpy.context.view_layer.update(); Wn = nur.matrix_world
        for side_ in ('Right', 'Left'):
            pb = nur.pose.bones[bone(nur, side_ + 'Hand')]
            M_ = Wn @ pb.matrix; cur_d = M_.to_3x3().col[1].normalized()
            want = (lax * 0.75 + Vector((0, 0, -0.55)) + Vector((1, 0, 0)) * 0.25).normalized()
            q = cur_d.rotation_difference(want); q = Quaternion().slerp(q, w[i])
            hpos = M_.translation.copy()
            R_ = Matrix.Translation(hpos) @ q.to_matrix().to_4x4() @ Matrix.Translation(-hpos)
            pb.matrix = Wn.inverted() @ (R_ @ M_); bpy.context.view_layer.update()
            pb.keyframe_insert('rotation_quaternion', frame=f)
    print('DBG ankle', ankle, 'knee', ankle + lax * L, 'nurse', nur.matrix_world @ nur.pose.bones[bone(nur, 'Hips')].head, 'pathead', pat.matrix_world @ pat.pose.bones[bone(pat, 'Head')].head, 'ice', ice.matrix_world.translation, ice.dimensions)
    # side dolly along the bed from the foot end: legs + cast in front, nurse in profile, his face at the far end
    cam_path([(F0, (0.15, 0.95, 1.38), (1.3, -0.45, 0.78)), (F1, (0.75, 1.05, 1.42), (1.45, -0.6, 0.8))], 24)
    finish(nm + ne + pm)
    os._exit(0)

# =====================================================================================
def crutch_rig(arm, side, tip_fn, frames, name):
    """underarm crutch: tip planted on the floor at tip_fn(f) (keyed empty), top in the armpit (empty on the upper arm)."""
    sc.frame_set(frames[0]); bpy.context.view_layer.update(); W = arm.matrix_world
    pb = arm.pose.bones[bone(arm, side + 'Arm')]
    sh = W @ pb.head
    tip0 = Vector(tip_fn(frames[0])); length = (sh - Vector((0, 0, 0.13)) - tip0).length
    base, parts = make_crutch(name, length)
    # one mesh, long axis on +Y (Stretch To aims the Y axis)
    bm = bmesh.new()
    for o in parts:
        me = o.data.copy(); me.transform(o.matrix_local if o is not base else Matrix())
        bm2 = bmesh.new(); bm2.from_mesh(me)
        off = len(bm.verts)
        for v in bm2.verts: bm.verts.new(v.co)
        bm.verts.ensure_lookup_table()
        mi0 = [base.data.materials.find(m.name) if m.name in base.data.materials else -1 for m in o.data.materials]
        for f in bm2.faces:
            nf = bm.faces.new([bm.verts[off + v.index] for v in f.verts])
            mname = o.data.materials[f.material_index].name
            if mname not in base.data.materials: base.data.materials.append(bpy.data.materials[mname])
            nf.material_index = base.data.materials.find(mname)
        bm2.free()
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-90), 3, 'X'))
    bm.to_mesh(base.data); bm.free()
    for o in parts:
        if o is not base: bpy.data.objects.remove(o)
    parts = [base]
    pit = bpy.data.objects.new(name + '_pit', None); sc.collection.objects.link(pit)
    side_out = (sh - (W @ arm.pose.bones[bone(arm, 'Spine2')].head)); side_out.z = 0; side_out.normalize()
    pit.location = sh - Vector((0, 0, 0.13)) + side_out * 0.075
    c = pit.constraints.new('CHILD_OF'); c.target = arm; c.subtarget = bone(arm, side + 'Shoulder') if any(mocap.canonical(b.name) == side + 'Shoulder' for b in arm.pose.bones) else pb.name
    bpy.context.view_layer.update(); c.inverse_matrix = (arm.matrix_world @ arm.pose.bones[c.subtarget].matrix).inverted()
    tip = bpy.data.objects.new(name + '_tip', None); sc.collection.objects.link(tip)
    for f in frames:
        tip.location = tip_fn(f); tip.keyframe_insert('location', frame=f)
    base.location = (0, 0, 0)
    cl = base.constraints.new('COPY_LOCATION'); cl.target = tip
    st = base.constraints.new('STRETCH_TO'); st.target = pit; st.rest_length = length; st.volume = 'NO_VOLUME'; st.keep_axis = 'PLANE_X'
    bpy.context.view_layer.update(); print('DBG crutch', name, 'pit', pit.matrix_world.translation, 'tip', tip.matrix_world.translation, 'len', length)
    return base, parts, length

if SHOT == '4':
    fy, van, road_y = exterior()
    Z = 0.15                                   # sidewalk top
    DX, PY, DY = 3.2, fy - 1.6, fy - 0.98     # patient (faces +Y, toward the doctor at the doors), doctor (faces -Y)
    t_give, t_pat, t_go = 14.35, 15.2, 15.62
    # patient: stands on crutches, reaches out with his LEFT hand for the lollipop, then turns left and hobbles off (-X)
    ps = seq(dict(clip='idle_still', start=0.5, end=2.9), dict(clip='idle_still', start=0.6, end=0.6 + (t_go - 11.25) + 0.95 - 2.4, blend=0.5),
             dict(clip='walk_sad', start=1.0, end=4.0, blend=0.45, turn=-90, speed=0.9))
    pat, pm, pe, pres = person('ward_patient', (DX, PY), 180, ps, floor_z=Z, start=T(11.25))

    # doctor: holds the lollipop out (buy_handover), then raises his right hand onto the patient's head for the pat
    ds = seq(dict(clip='idle_still', start=0.5, end=2.9), dict(clip='idle_still', start=0.6, end=2.9, blend=0.5), dict(clip='idle_still', start=0.6, end=2.9, blend=0.5))
    doc, dm, de, dres = person('doctor', (DX, DY), 0, ds, floor_z=Z, start=T(11.25))
    # no upright()/unlock_knees() here: on these two rigs they tipped the body backwards (checked: knees stay within limits)
    # --- doctor's right hand: onto the top of the patient's head for the pat (arm IK, eased in/out, two small pats)
    Td = dres.T; Pd = mocap.target_fk(Td, dres.M, dres.hips)
    Tp = pres.T; Pp = mocap.target_fk(Tp, pres.M, pres.hips)
    MEET = Vector((DX + 0.2, (PY + DY) / 2, 1.12))           # where the two hands meet (patient's right side)
    # doctor's left hand (holding the lollipop at his chest) reaches out to MEET for the hand-over
    curL = mocap.target_fk(Td, dres.M, dres.hips)[:, Td.map['LeftHand']].copy(); tgL = curL.copy()
    for i in range(len(curL)):
        t = (dres.frames[0] + i - 1) / FPS
        k = ease((t - (t_give - 0.5)) / 0.45) * (1 - ease((t - (t_give + 0.2)) / 0.45))
        tgL[i] = curL[i] + (np.array(MEET + Vector((0, 0.07, 0))) - curL[i]) * k
    dres.M = mocap.arm_ik(Td, dres.M, dres.hips, 'Left', tgL)
    mocap.write_action(Td, dres.M, dres.hips, dres.frames[0], dres.action.name)
    Pd = mocap.target_fk(Td, dres.M, dres.hips)
    hp = Tp.map['Head']; top = Pp[:, hp] + np.array([0, 0, 0.0])
    def idx(T_, res_, f): return max(0, min(len(res_.M) - 1, f - res_.frames[0]))
    cur = Pd[:, Td.map['RightHand']].copy(); tgt = cur.copy()
    for i in range(len(cur)):
        f = dres.frames[0] + i; t = (f - 1) / FPS
        w = ease((t - (t_pat - 0.45)) / 0.4) * (1 - ease((t - (t_pat + 0.45)) / 0.35))
        if w <= 0: continue
        j = idx(Tp, pres, f); head = Pp[j, hp]
        bob = 0.03 * max(0.0, math.sin(2 * math.pi * 3.2 * (t - t_pat)))
        goal = head + np.array([0, 0, 0.26 + bob]) + np.array([0, 0.08, 0])     # wrist above the crown, palm down on the hair
        tgt[i] = cur[i] + (goal - cur[i]) * w
    if '--nopat' not in argv: dres.M = mocap.arm_ik(Td, dres.M, dres.hips, 'Right', tgt, Pd)
    mocap.write_action(Td, dres.M, dres.hips, dres.frames[0], dres.action.name)
    # --- crutch tips: planted ~25 cm out from each foot and a bit forward; they step with the opposite foot when he walks
    def foot(arm, side, f):
        sc.frame_set(f); bpy.context.view_layer.update(); return arm.matrix_world @ arm.pose.bones[bone(arm, side + 'Foot')].head
    frames = list(range(F0, F1 + 1))
    feet = {s_: {f: foot(pat, s_, f) for f in frames} for s_ in ('Left', 'Right')}
    def mk_tip(side):
        opp = 'Right' if side == 'Left' else 'Left'
        def fn(f):
            side_v, fwd, _ = body_axes(pat, f)
            out = side_v if side == 'Right' else -side_v
            mid = (feet['Left'][f] + feet['Right'][f]) / 2
            base_ = mid + out * 0.3 + fwd * 0.12
            lift = max(0.0, feet[opp][f].z - fmin[opp]) * 0.8
            return (base_.x, base_.y, Z + lift)
        return fn
    fmin = {s_: min(v.z for v in feet[s_].values()) for s_ in feet}
    tips = {}
    for s_ in ('Left', 'Right'):
        cache = {f: mk_tip(s_)(f) for f in frames}
        tips[s_] = cache
    print('DBG tipsL', tips['Left'][F0], tips['Left'][F1])
    cr = [crutch_rig(pat, s_, (lambda c: (lambda f: c[f]))(tips[s_]), frames, 'CRUTCH_' + s_[0]) for s_ in ('Left', 'Right')]
    # --- patient's hands on the crutch grips (IK), except the left hand while it takes the lollipop
    Pp = mocap.target_fk(Tp, pres.M, pres.hips)
    for s_, (base, parts, length) in zip(('Left', 'Right'), cr):
        cur = Pp[:, Tp.map[s_ + 'Hand']].copy(); tgt = cur.copy()
        for i in range(len(cur)):
            f = pres.frames[0] + i
            if f < F0 or f > F1: continue
            t = (f - 1) / FPS
            tp = Vector(tips[s_][f]); pit = Vector(Pp[i, Tp.map[s_ + 'Arm']]) - Vector((0, 0, 0.09))
            grip = tp + (pit - tp) * (0.80 / 1.32) + Vector((0, 0, 0.03))
            w = 1.0
            tgt[i] = cur[i] + (np.array(grip) - cur[i])
            if s_ == 'Right':
                k = ease((t - (t_give - 0.45)) / 0.4) * (1 - ease((t - (t_give + 0.35)) / 0.4))
                tgt[i] = tgt[i] + (np.array(MEET) - tgt[i]) * k
        pres.M = mocap.arm_ik(Tp, pres.M, pres.hips, s_, tgt, Pp); Pp = mocap.target_fk(Tp, pres.M, pres.hips)
    mocap.write_action(Tp, pres.M, pres.hips, pres.frames[0], pres.action.name)
    curl_fingers(pat, 'Right', frames, 0.9, 0.7); curl_fingers(pat, 'Left', frames, 0.9, 0.7)
    # --- lollipop: in the doctor's right hand, handed into the patient's left hand at t_give
    cast4, _ = fit_cast(pat, pm, 'Left', F0, 'CAST4'); PS1_SET.append(cast4)
    fg = T(t_give)
    la = make_lollipop('LOLLY_DOC'); la.scale = (1.4,) * 3; c_, along, x_, z_ = hand_frame(doc, 'Left', fg)
    up = Vector((0, 0, 1)); y_ = up.cross(along).normalized() if abs(along.dot(up)) < 0.95 else x_
    la.matrix_world = Matrix.Translation(c_ - up * 0.03) @ Matrix((up, y_, up.cross(y_))).transposed().to_4x4()
    attach(la, doc, 'LeftHand', fg)
    la.scale = (1.4,) * 3; bpy.context.view_layer.update()
    lb = make_lollipop('LOLLY_PAT'); lb.scale = (1.4,) * 3; lb.matrix_world = la.matrix_world.copy(); attach(lb, pat, 'RightHand', fg)
    for o, a, b_ in ((la, 0, 1), (lb, 1, 0)):
        for ch in [o] + list(o.children):
            ch.hide_render = bool(a); ch.keyframe_insert('hide_render', frame=F0)
            ch.hide_render = bool(b_); ch.keyframe_insert('hide_render', frame=fg)
    look_at(pat, frames, lambda f: (doc.matrix_world @ doc.pose.bones[bone(doc, 'Head')].head) if (f - 1) / FPS < t_go else Vector((DX + 6, PY, 1.5)),
            lambda f: 0.7, max_yaw=60, max_pitch=0)
    if '--nolook' not in argv: look_at(doc, frames, lambda f: pat.matrix_world @ pat.pose.bones[bone(pat, 'Head')].head, lambda f: 0.8, max_yaw=60, max_pitch=10)
    faces.blinks(pm, F0, F1); faces.key(pm, F0, 'neutral'); faces.key(pm, T(14.6), 'big grin')
    faces.blinks(dm, F0, F1); faces.key(dm, F0, 'smile')
    PS1_SET.extend([la, lb] + list(la.children) + list(lb.children))
    for base, parts, L_ in cr: PS1_SET.extend(parts)
    if '--nopolish' not in argv: polish(pat, pres); polish(doc, dres)
    # slow pull-back that keeps moving to the last frame; ends wide as he hobbles off toward the camera side
    cam_path([(F0, (DX + 3.3, DY - 0.45, 1.42), (DX, (PY + DY) / 2 - 0.05, 1.36)), (T(15.6), (DX + 3.7, DY - 0.9, 1.44), (DX, (PY + DY) / 2, 1.34)),
              (F1, (DX + 4.6, PY - 2.4, 1.5), (DX + 0.9, PY, 1.15))], 36)
    finish(pm + dm + pe + de)
    os._exit(0)
