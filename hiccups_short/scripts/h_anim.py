"""hiccups_short: build the animated scene (one .blend-free script; render loop imports this).
build() -> dict of handles. Timeline 24 fps, video 14.5 s (348 frames) at voice speed (final plays at 1.1x)."""
import bpy, bmesh, sys, os, math, json
sys.path[:0] = ['/home/user/My-videos/hiccups_short/scripts', '/home/user/My-videos/mocap', '/home/user/My-videos/assets/characters/cc_cast']
import h_set as S, hmocap as H, mocap, load_cc
from mathutils import Vector, Matrix
FPS = 24
NF = 348
CC = '/home/user/My-videos/assets/characters/cc_cast'
SEAT_A = Vector((-4.16, -6.88, 0.465))     # Jake's chair (cut out), squarely facing the table centre
SEAT_B = Vector((-3.49, -7.78, 0.465))     # MJ's chair: straight across the table from Jake (cut out, faces the centre)
SEAT_C = Vector((-3.30, -6.98, 0.465))     # third chair: cut out and removed (only two people at the date)
_TC = Vector((-84 * 0.0455, -160 * 0.0455, 0))
def _hd(a, b): d = b - a; return math.degrees(math.atan2(d.x, -d.y))
JAKE_H = float(os.environ.get('JH', _hd(SEAT_A, _TC)))   # degrees; 0 faces -Y, +90 faces +X. Faces MJ across the table
JAKE_T = float(os.environ.get('JT', 105))   # he turns left (away from the table, to the open floor) as he gets up
JAKE_D = float(os.environ.get('JD', 0.72)) # chair distance from the table centre
MJ_D = float(os.environ.get('MD', 0.74))   # MJ's chair distance from the table centre
MJ_H = _hd(SEAT_B, _TC)
W = json.load(open('/home/user/My-videos/hiccups_short/hiccups_words.json'))
HIC = (0.20, [x for x in W if x['word'].strip(',.').lower() == 'hiccups'][0]['start'] - 0.02)   # = the hiccup sounds (audio/make_audio.py)
HIC_LIFT = 0.045   # the jolt lifts him off the seat (owner: jolt higher)


def word(w, n=0):
    hits = [x for x in W if x['word'].strip(',.').lower() == w]
    return hits[n]['start']


def heading_vec(h):
    r = math.radians(h); return Vector((math.sin(r), -math.cos(r), 0))


def cut_chair(center, half=0.30, name='chair'):
    """split a chair out of the restaurant mesh (faces whose centre is in a box around the seat) into its own object"""
    src = next(o for o in bpy.data.objects if o.name.startswith('Object_3'))
    mw = src.matrix_world; inv = mw.inverted()
    bm = bmesh.new(); bm.from_mesh(src.data)
    sel = [f for f in bm.faces if (lambda c: abs(c.x - center.x) < half and abs(c.y - center.y) < half and c.z < 1.05)(mw @ f.calc_center_median())]
    keep = bmesh.new()
    me_new = bpy.data.meshes.new(name)
    # copy selected faces into a new mesh (world space)
    vmap = {}
    for f in sel:
        vs = []
        for v in f.verts:
            if v not in vmap: vmap[v] = keep.verts.new(mw @ v.co)
            vs.append(vmap[v])
        try:
            nf = keep.faces.new(vs); nf.material_index = f.material_index; nf.smooth = f.smooth
        except ValueError:
            pass
    uv_src = bm.loops.layers.uv.active
    if uv_src:
        uv_dst = keep.loops.layers.uv.new()
        for f, nf in zip(sel, [ff for ff in keep.faces]):
            for la, lb in zip(f.loops, nf.loops): lb[uv_dst].uv = la[uv_src].uv
    keep.to_mesh(me_new); keep.free()
    bmesh.ops.delete(bm, geom=sel, context='FACES'); bm.to_mesh(src.data); bm.free()
    for m in src.data.materials: me_new.materials.append(m)
    o = bpy.data.objects.new(name, me_new); S.link(o)
    # pivot at the seat centre on the floor
    off = Vector((center.x, center.y, 0)); me_new.transform(Matrix.Translation(-off)); o.location = off
    return o


CLEAR = [((-3.62, -4.52), 1.3), ((-3.45, -5.35), 0.95), ((-1.62, -6.96), 0.95)]   # the long table + chairs and the round table + chairs next to the date


def clear_area(zones=CLEAR, zmin=0.003, zmax=1.3):
    """take the furniture of the two neighbouring tables out (faces fully inside the zone, between floor and 1.3 m)"""
    n = 0
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Object_') and not o.name.startswith(('Object_2', 'Object_12'))]:
        mw = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data)
        dead = []
        for f in bm.faces:
            ps = [mw @ v.co for v in f.verts]
            if all(zmin < p.z < zmax for p in ps) and any(all((p.x - cx) ** 2 + (p.y - cy) ** 2 < r * r for p in ps) for (cx, cy), r in zones):
                dead.append(f)
        if dead:
            bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(o.data); n += len(dead)
        bm.free()
    print('CLEARED faces', n)


def jake_seq(g):
    """Jake: seated (CMU 111_09) -> rises -> bends over (CMU 14_20) -> holds -> rises -> idle (CMU 113_21).
    Right arm: CMU 79_41 sipping coffee (reach, hold, to the mouth, lower). Hiccups: CMU startle (surprised) on the torso, additive."""
    s = H.OSeq(FPS)
    s.add('get_up_from_chair', start=0.35, end=1.75, speed=0.45)                 # seated 0 .. 3.1
    s.add('get_up_from_chair', start=2.7, end=3.8, speed=1.3, blend=0.35, turn=JAKE_T)  # feet back + turn to the open floor, rise
    s.add('bend_over', start=1.3, end=1.8, speed=0.62, blend=0.35)        # deep bend reached at ~upside(4.38)
    s.add('bend_over', start=1.8, end=1.95, speed=0.026, blend=0.25)      # held bent while drinking (tiny live motion)
    s.add('bend_over', start=1.95, end=2.5, speed=0.7, blend=0.2)         # straightens up
    s.add('idle_still', start=0.0, end=2.0, speed=0.5, blend=1.2, turn=float(os.environ.get('IDT', -115)))   # calm standing (CMU 113_21), pivots back round to face MJ
    grab = word('grab') + 0.12
    tm = os.environ.get('ARMTM')
    s.replace(H.ARM['Right'], 'drink_coffee',
              timemap=json.loads(tm) if tm else [(0, 1.56), (grab - 0.3, 1.58), (grab, 1.62), (2.85, 2.0), (3.6, 2.0), (word('upside'), 2.15), (8.6, 7.0), (9.9, 8.3), (20, 8.3)],
              weights=[(0, 1), (20, 1)])
    h1, h2 = HIC
    tmap = [(0, 3.9)]; wts = [(0, 0)]
    for h in (h1, h2):          # startle on the torso, sharp attack on the 'hic' sound, held, eased off
        tmap += [(h - 0.03, 3.9), (h + 0.42, 4.4)]
        wts += [(h - 0.03, 0), (h + 0.05, 1), (h + 0.30, 1), (h + 0.62, 0)]
    s.additive(H.TORSO, 'surprised', 3.9, timemap=tmap + [(20, 4.4)], weights=wts + [(20, 0)], gain=1.25)
    return s


def mj_seq():
    """MJ: seated the whole time (CMU 111_09 seated section, slowed = calm seated idle)."""
    s = H.OSeq(FPS)
    s.add('get_up_from_chair', start=0.0, end=1.2, speed=0.085)
    body = ['LowerBack', 'Spine', 'Spine1']          # her reactions (real CMU data, torso only; the head turns are separate)
    tmap = [(0, 3.9)]; wts = [(0, 0)]
    for h in HIC:            # a small startle a beat (0.2 s) after each of his hiccups
        a = h + 0.2; tmap += [(a - 0.03, 3.9), (a + 0.42, 4.4)]; wts += [(a - 0.03, 0), (a + 0.08, 0.55), (a + 0.3, 0.55), (a + 0.65, 0)]
    s.additive(body, 'surprised', 3.9, timemap=tmap + [(20, 4.4)], weights=wts + [(20, 0)])
    # giggles: after the first hiccup, while he drinks upside down, and the big laugh at the end
    s.additive(body, 'laugh_2', 0.0, timemap=[(0, 0.0), (7.5, 7.5), (11.0, 0.4), (20, 7.7)],   # clip is 7.8 s: restart it (weight 0 there)
               weights=[(0, 0), (0.6, 0), (0.85, 0.6), (1.2, 0.6), (1.4, 0), (5.4, 0), (5.8, 0.55), (7.0, 0.55), (7.4, 0),
                        (11.1, 0), (11.5, 0.8), (20, 0.8)])
    return s


def apply_facing(arm, seq_fn, at, want, measure='knees', **kw):
    """mocap.apply with the heading checked on frame 1 (seated clips: knees-minus-hips direction)
    and corrected once (the seated pelvis yaw of CMU 111_09 is not a reliable heading)."""
    sc = bpy.context.scene
    def place(h):
        if arm.animation_data: arm.animation_data.action = None
        for pb in arm.pose.bones:
            pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
        bpy.context.view_layer.update()
        hp = arm.matrix_world @ arm.pose.bones['CC_Base_Hip'].head
        arm.location.x += at[0] - hp.x; arm.location.y += at[1] - hp.y; bpy.context.view_layer.update()
        return mocap.apply(arm, seq_fn(), start_frame=1, at=(at[0], at[1]), heading=h, **kw)
    def facing():
        sc.frame_set(1); mw = arm.matrix_world; pb = arm.pose.bones
        hip = mw @ pb['CC_Base_Hip'].head
        kn = (mw @ pb['CC_Base_L_Calf'].head + mw @ pb['CC_Base_R_Calf'].head) / 2
        d = kn - hip
        return math.degrees(math.atan2(d.x, -d.y))
    res = place(want); err = (facing() - want + 180) % 360 - 180
    if abs(err) > 3:
        res = place(want - err)
    print('FACING', arm.name, 'want', want, 'err', round(err, 1), 'now', round(facing(), 1))
    return res


def lock_root(arm, f_switch=None, nf=NF, sigma=2.0, ank0=None):
    """Placement only (no limb change): object-level xy offset per frame.
    Before f_switch (seated) the hips stay on the seat; from f_switch on the feet stay planted
    (the hips then travel over the feet exactly as in the capture = rising forward off the chair)."""
    import numpy as np
    sc = bpy.context.scene; pb = arm.pose.bones
    base = arm.location.copy()
    hips, feet = [], []
    for f in range(1, nf + 1):
        sc.frame_set(f); mw = arm.matrix_world
        hips.append((mw @ pb['CC_Base_Hip'].head).xy.to_tuple())
        feet.append((((mw @ pb['CC_Base_L_Foot'].head) + (mw @ pb['CC_Base_R_Foot'].head)) / 2).xy.to_tuple())
    hips, feet = np.array(hips), np.array(feet)
    hz, fz = [], []
    for f in range(1, nf + 1):
        sc.frame_set(f); mw = arm.matrix_world
        hz.append((mw @ pb['CC_Base_Hip'].head).z)
        fz.append(min((mw @ pb['CC_Base_L_Foot'].head).z, (mw @ pb['CC_Base_R_Foot'].head).z))
    hz, fz = np.array(hz), np.array(fz)
    if f_switch is None:   # first frame the hips leave the seat (12 cm up), minus 4 frames
        up = np.nonzero(hz > hz[0] + 0.12)[0]
        f_switch = int(up[0]) - 3 if len(up) else nf
    off = np.zeros((nf, 3)); i0 = f_switch - 1
    off[:i0 + 1, :2] = hips[0] - hips[:i0 + 1]
    off[i0:, :2] = off[i0, :2] + (feet[i0] - feet[i0:])
    if ank0 is not None and i0 < nf - 1:   # standing: lowest ankle at its rest height (no floating / sinking)
        ramp = np.clip((np.arange(nf) - i0) / 8.0, 0, 1)
        # lowest ankle over a +-8 frame window (a lifted stepping foot must not pull the body up and down)
        fzm = np.array([fz[max(0, i - 8):i + 9].min() for i in range(nf)])
        off[:, 2] = ramp * (ank0 - fzm)
    def gsm(a, sg):
        r = int(3 * sg); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sg) ** 2); k /= k.sum()
        pad = np.pad(a, ((r, r), (0, 0)), mode='edge')
        return np.stack([np.convolve(pad[:, j], k, mode='valid') for j in range(a.shape[1])], 1)
    off = np.concatenate([gsm(off[:, :2], max(sigma, 3.0)), gsm(off[:, 2:], 4.0)], 1)
    pinv = arm.parent.matrix_world.to_3x3().inverted() if arm.parent else None
    for f in range(1, nf + 1):
        d = Vector((off[f - 1][0], off[f - 1][1], off[f - 1][2]))
        if pinv: d = pinv @ d
        arm.location = base + d; arm.keyframe_insert('location', frame=f)
    for fc in arm.animation_data.action.fcurves:
        if fc.data_path == 'location':
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    print('LOCK', arm.name, 'switch', f_switch)
    return f_switch


def hic_lift(arm):
    """the hiccup jolt pops him up off the seat: object z offset, up in 0.08 s on the sound, down over 0.35 s"""
    fc = next(c for c in arm.animation_data.action.fcurves if c.data_path == 'location' and c.array_index == 2)
    def bump(t):
        v = 0.0
        for h in HIC:
            a = (t - h) / 0.08; b = (t - h - 0.16) / 0.35
            if 0 <= a < 1: v = max(v, a * a * (3 - 2 * a))
            elif a >= 1 and b < 0: v = max(v, 1.0)
            elif 0 <= b < 1: v = max(v, 1 - b * b * (3 - 2 * b))
        return v
    for kp in fc.keyframe_points:
        kp.co[1] += HIC_LIFT * bump((kp.co[0] - 1) / FPS); kp.handle_left[1] = kp.handle_right[1] = kp.co[1]
    fc.update()


def rest_ankle(arm):
    if arm.animation_data: arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update(); mw = arm.matrix_world
    return min((mw @ arm.pose.bones[b].head).z for b in ('CC_Base_L_Foot', 'CC_Base_R_Foot'))


def thin_table(r=0.66):
    """Date table fixes so seated legs fit under it (nothing passes through it):
    the 10 cm slab top is thinned to ~3.5 cm (underside 0.62 -> 0.69; the top surface does not move), and the
    splayed 4-leg base (its legs and floor bars sat between the diners' knees and feet) is replaced by a
    restaurant pedestal base: one column on a low round foot, in the old base's material."""
    tc = S.TABLE; n6 = 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith('Object_6'): continue
        mw = o.matrix_world; inv = mw.inverted()
        for v in o.data.vertices:
            p = mw @ v.co
            if (p.x - tc.x) ** 2 + (p.y - tc.y) ** 2 < r * r and 0.55 < p.z < 0.70:
                p.z = 0.69 + (p.z - 0.62) * 0.3; v.co = inv @ p; n6 += 1
        o.data.update()
    o8 = next(o for o in bpy.data.objects if o.name.startswith('Object_8'))
    mw = o8.matrix_world; bm = bmesh.new(); bm.from_mesh(o8.data)
    near = lambda p: (p.x - tc.x) ** 2 + (p.y - tc.y) ** 2 < 0.36 and 0.004 < max(p.z, 0.005) and p.z < 0.70
    dead = [f for f in bm.faces if all(near(mw @ v.co) for v in f.verts) and max((mw @ v.co).z for v in f.verts) > 0.006]
    mi = max(set(f.material_index for f in dead), key=[f.material_index for f in dead].count) if dead else 0
    bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(o8.data); bm.free()
    # pedestal: lathe profile (radius, height) in metres
    prof = [(0.0, 0.0), (0.235, 0.0), (0.245, 0.006), (0.243, 0.016), (0.225, 0.024), (0.12, 0.036), (0.06, 0.048),
            (0.042, 0.075), (0.040, 0.62), (0.046, 0.645), (0.085, 0.672), (0.15, 0.684), (0.155, 0.69), (0.0, 0.69)]
    pb = bmesh.new(); seg = 48; rings = []
    axis = {i: pb.verts.new((tc.x, tc.y, z)) for i, (rr, z) in enumerate(prof) if rr == 0}
    for k in range(seg):
        a = 2 * math.pi * k / seg
        rings.append([axis.get(i) or pb.verts.new((tc.x + rr * math.cos(a), tc.y + rr * math.sin(a), z)) for i, (rr, z) in enumerate(prof)])
    for k in range(seg):
        r0, r1 = rings[k], rings[(k + 1) % seg]
        for i in range(len(prof) - 1):
            vs = [r0[i], r1[i], r1[i + 1], r0[i + 1]]
            uniq = []
            for v in vs:
                if v not in uniq: uniq.append(v)
            if len(uniq) >= 3: pb.faces.new(uniq)
    bmesh.ops.remove_doubles(pb, verts=pb.verts, dist=1e-5); bmesh.ops.recalc_face_normals(pb, faces=pb.faces)
    me = bpy.data.meshes.new('table_pedestal'); pb.to_mesh(me); pb.free()
    for pl in me.polygons: pl.use_smooth = True
    me.materials.append(o8.data.materials[mi] if o8.data.materials else None)
    ped = bpy.data.objects.new('table_pedestal', me); S.link(ped)
    print('THIN_TABLE', n6, 'base faces removed', len(dead))
    return ped


def clear_chair_bits(r=0.95):
    """chair fragments of the restaurant mesh left around/under the date table after the chairs are cut out"""
    tc = S.TABLE; n = 0
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Object_3')]:
        mw = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data)
        dead = [f for f in bm.faces if all((p.x - tc.x) ** 2 + (p.y - tc.y) ** 2 < r * r and p.z < 1.05 for p in [mw @ v.co for v in f.verts])]
        if dead: bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(o.data); n += len(dead)
        bm.free()
    print('CHAIR_BITS', n)


def lift_arms_off_table(arm, meshes, f0=1, f1=80, clear=0.004, passes=3):
    """Contact correction (allowed on top of mocap): where a resting forearm/hand sinks into the table top,
    swing that upper arm up about the shoulder just enough that it rests ON the table (smoothed over frames)."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; tc = S.TABLE; dg = bpy.context.evaluated_depsgraph_get()
    t6 = next(o for o in bpy.data.objects if o.name.startswith('Object_6'))
    oe = t6.evaluated_get(dg); me = oe.to_mesh(); mw = t6.matrix_world
    T = BVHTree.FromPolygons([mw @ v.co for v in me.vertices],
                             [tuple(p.vertices) for p in me.polygons if ((mw @ p.center).xy - tc.xy).length < 0.7])
    oe.to_mesh_clear()
    parts = ('Forearm', 'Hand', 'Elbow', 'Thumb', 'Index', 'Mid', 'Ring', 'Pinky')
    for it in range(passes):
        need = {s: np.zeros(f1 - f0 + 1) for s in 'LR'}
        for f in range(f0, f1 + 1):
            sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            for ms in meshes:
                e = ms.evaluated_get(dg); m = e.to_mesh(); w = ms.matrix_world
                gname = {g.index: g.name for g in ms.vertex_groups}
                for v in m.vertices:
                    p = w @ v.co
                    if p.z < 0.6 or p.z > 0.80 or (p.xy - tc.xy).length > 0.62 or not len(v.groups): continue
                    loc, nrm, _, dd = T.find_nearest(p, 0.05)
                    if loc is None: continue
                    pen = dd if (p - loc).dot(nrm) < 0 else -dd
                    if pen + clear <= 0: continue
                    gn = gname.get(max(v.groups, key=lambda g: g.weight).group, '')
                    for sd in 'LR':
                        if f'_{sd}_' in gn and any(k in gn for k in parts):
                            need[sd][f - f0] = max(need[sd][f - f0], pen + clear)
                e.to_mesh_clear()
        tot = 0
        for sd in 'LR':
            n = need[sd]
            if n.max() <= 0.0005: continue
            n = np.array([n[max(0, i - 3):i + 4].max() for i in range(len(n))])           # lift a little early / late
            k = np.exp(-0.5 * (np.arange(-6, 7) / 2.5) ** 2); k /= k.sum()
            n = np.convolve(np.pad(n, 6, mode='edge'), k, mode='valid')
            pb = arm.pose.bones[f'CC_Base_{sd}_Upperarm']
            for f in range(f0, f1 + 1):
                d = float(n[f - f0])
                if d <= 0.0003: continue
                sc.frame_set(f); amw = arm.matrix_world
                sh = amw @ pb.head; hand = amw @ arm.pose.bones[f'CC_Base_{sd}_Hand'].head
                dirv = hand - sh; dirv.z = 0; L = max(dirv.length, 0.15); dirv.normalize()
                ax = dirv.cross(Vector((0, 0, 1))).normalized()
                ang = math.atan2(d, L)
                R = Matrix.Translation(sh) @ Matrix.Rotation(ang, 4, ax) @ Matrix.Translation(-sh)
                pb.matrix = amw.inverted() @ (R @ (amw @ pb.matrix))
                pb.keyframe_insert('rotation_quaternion', frame=f); tot += 1
        print('LIFT_ARMS pass', it, {sd: round(float(need[sd].max()) * 1000, 1) for sd in 'LR'}, 'mm keys', tot)
        if tot == 0: break


def steer_legs_off_pedestal(arm, meshes, f0=60, f1=90, clear=0.045, passes=6):
    """Contact correction (allowed on top of mocap): where a swinging leg (shoe/calf) would pass through the table's
    pedestal column, swing that thigh about the hip just enough that it passes beside the column (smoothed)."""
    import numpy as np
    sc = bpy.context.scene; tc = S.TABLE; FIXED_SIDE = {}
    PR = [(0.0, 0.245), (0.016, 0.243), (0.024, 0.225), (0.036, 0.12), (0.048, 0.06), (0.075, 0.042), (0.62, 0.040), (0.69, 0.16)]
    def RCz(z):
        for (z0, r0), (z1, r1) in zip(PR, PR[1:]):
            if z <= z1: return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
        return 0.16
    def pts(m, w):     # vertices + face centres (big sole faces can straddle the thin column with no vertex inside)
        for v in m.vertices: yield v, w @ v.co
        for pl in m.polygons: yield m.vertices[pl.vertices[0]], w @ pl.center
    for it in range(passes):
        need = {s_: np.zeros(f1 - f0 + 1) for s_ in 'LR'}; dirs = {s_: {} for s_ in 'LR'}
        for f in range(f0, f1 + 1):
            sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            for ms in meshes:
                e = ms.evaluated_get(dg); m = e.to_mesh(); w = ms.matrix_world
                gname = {g.index: g.name for g in ms.vertex_groups}
                for v, p in pts(m, w):
                    if p.z < 0.0 or p.z > 0.62 or not len(v.groups): continue
                    r = (p.xy - tc.xy).length
                    pen = RCz(p.z) + clear - r
                    if pen <= 0: continue
                    gn = gname.get(max(v.groups, key=lambda g: g.weight).group, '')
                    for sd in 'LR':
                        if f'_{sd}_' in gn and any(k in gn for k in ('Thigh', 'Calf', 'Foot', 'Toe', 'Knee')) or (
                                sd == 'R' and 'shoe' in ms.name.lower() and p.x > -99 and False):
                            if pen > need[sd][f - f0]:
                                need[sd][f - f0] = pen; dirs[sd][f] = (p.xy - tc.xy)
                e.to_mesh_clear()
            # shoes carry no side in their groups: give them to the nearer foot
            for ms in meshes:
                if 'shoe' not in ms.name.lower(): continue
                e = ms.evaluated_get(dg); m = e.to_mesh(); w = ms.matrix_world
                lf = arm.matrix_world @ arm.pose.bones['CC_Base_L_Foot'].head; rf = arm.matrix_world @ arm.pose.bones['CC_Base_R_Foot'].head
                for v, p in pts(m, w):
                    if p.z < 0.0 or p.z > 0.62: continue
                    pen = RCz(p.z) + clear - (p.xy - tc.xy).length
                    if pen <= 0: continue
                    sd = 'L' if (p - lf).length < (p - rf).length else 'R'
                    if pen > need[sd][f - f0]:
                        need[sd][f - f0] = pen; dirs[sd][f] = (p.xy - tc.xy)
                e.to_mesh_clear()
        tot = 0
        for sd in 'LR':
            n = need[sd]
            if n.max() <= 0.0005: continue
            fs = sorted(dirs[sd]); n = np.array([n[max(0, i - 4):i + 5].max() for i in range(len(n))])
            k = np.exp(-0.5 * (np.arange(-6, 7) / 2.5) ** 2); k /= k.sum()
            n = np.convolve(np.pad(n, 6, mode='edge'), k, mode='valid')
            pb = arm.pose.bones[f'CC_Base_{sd}_Thigh']
            if sd not in FIXED_SIDE:     # pass on the side the foot is heading to (where it ends after the move)
                sc.frame_set(f1); fe = arm.matrix_world @ arm.pose.bones[f'CC_Base_{sd}_Foot'].head
                FIXED_SIDE[sd] = Vector((fe.x - tc.x, fe.y - tc.y, 0)).normalized(); print('STEER side', sd, tuple(round(x, 2) for x in FIXED_SIDE[sd]))
            side_push = FIXED_SIDE
            for f in range(f0, f1 + 1):
                d = float(n[f - f0])
                if d <= 0.0003: continue
                sc.frame_set(f); amw = arm.matrix_world
                hip = amw @ pb.head
                push = side_push[sd]          # one side for the whole pass: the side most of the leg already passes on; ft = amw @ arm.pose.bones[f'CC_Base_{sd}_Foot'].head
                ft = amw @ arm.pose.bones[f"CC_Base_{sd}_Foot"].head; leg = ft - hip; leg.z = 0
                # yaw the leg about a vertical axis through the hip: the foot moves sideways only, keeping its height
                sgn = 1.0 if leg.cross(push).z > 0 else -1.0; ax = Vector((0, 0, sgn))
                ang = min(0.6, d / max(0.15, leg.length) * 1.1)
                R = Matrix.Translation(hip) @ Matrix.Rotation(ang, 4, ax) @ Matrix.Translation(-hip)
                pb.matrix = amw.inverted() @ (R @ (amw @ pb.matrix))
                pb.keyframe_insert('rotation_quaternion', frame=f); tot += 1
        print('STEER_LEGS pass', it, {sd: round(float(need[sd].max()) * 1000, 1) for sd in 'LR'}, 'mm keys', tot, flush=True)
        if tot == 0: break


def build(glass_on_hand=True):
    sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
    S.world(0.06); S.restaurant(); S.lights(); clear_area()
    tc = S.TABLE
    chA = cut_chair(SEAT_A, name='chair_jake'); chC = cut_chair(SEAT_C, name='chair_spare')
    bpy.data.objects.remove(chC)
    chB = cut_chair(SEAT_B, name='chair_mj')
    clear_chair_bits(); ped = thin_table()
    dB = (SEAT_B - tc); dB.z = 0; dB.normalize(); mseat = Vector((tc.x, tc.y, 0)) + dB * MJ_D
    faceB = math.degrees(math.atan2((tc - SEAT_B).x, -(tc - SEAT_B).y))
    chB.location = mseat; chB.rotation_euler.z = math.radians(MJ_H - faceB)
    # Jake's chair: pulled back from the table and turned to his heading (it faced the table centre)
    face0 = math.degrees(math.atan2((tc - SEAT_A).x, -(tc - SEAT_A).y))
    dA = (SEAT_A - tc); dA.z = 0; dA.normalize()
    jseat = Vector((tc.x, tc.y, 0)) + dA * JAKE_D
    chA.location = jseat
    chA.rotation_euler.z = math.radians(JAKE_H - face0)
    tz = S.table_top_z(tc.x, tc.y) or 0.726
    for dd in (dA, dB):      # one plate in front of each of them
        S.plate(Vector((tc.x, tc.y, tz)) + dd * 0.22)
    out = dict(tz=tz, chair=chA, chair_mj=chB, pedestal=ped)
    # characters
    jf = heading_vec(JAKE_H); mf = heading_vec(MJ_H)
    jat = jseat + jf * 0.04; mat = mseat + mf * 0.02
    _, jake, jms = load_cc.load(f'{CC}/jake/source/Jake.fbx', 1.78, (jat.x, jat.y, 0), name='Jake')
    _, mj, mms = load_cc.load(f'{CC}/mj/source/MJ.fbx', 1.66, (mat.x, mat.y, 0), name='MJ')
    jank = rest_ankle(jake)
    jres = apply_facing(jake, lambda: jake_seq(None), jat, JAKE_H)
    mres = apply_facing(mj, mj_seq, mat, MJ_H, fix_arm_collisions=False)
    rise = lock_root(jake, ank0=jank); lock_root(mj, NF)
    hic_lift(jake)
    # his legs push the chair back as he stands (chair scrape at 3.05 s) - so his calves clear its seat edge
    chA.keyframe_insert('location', frame=74)
    chA.location = jseat - jf * 0.40; chA.keyframe_insert('location', frame=84)   # pushed well clear of his legs as he steps out
    out.update(rise=rise, jake=jake, jms=jms, mj=mj, mms=mms, jres=jres, mres=mres)
    # glass: placed on the table exactly where Jake's right hand closes on it, then held (Child Of the hand)
    gf = int(round((word('grab') + 0.12) * FPS)) + 1
    sc.frame_set(gf)
    hb = jake.pose.bones['CC_Base_R_Hand']
    hand = jake.matrix_world @ hb.head; palm = jake.matrix_world @ (hb.head + (hb.tail - hb.head) * 0.55)
    g = S.glass(Vector((palm.x, palm.y, tz)))
    out.update(glass=g, grab_frame=gf, hand_at_grab=palm)
    return out


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    o = build()
    sc = bpy.context.scene
    j, m = o['jake'], o['mj']
    for f in (1, o['grab_frame'], 82, 106, 160, 260, 280, 340):
        sc.frame_set(f)
        hp = j.matrix_world @ j.pose.bones['CC_Base_Hip'].head; hd = j.matrix_world @ j.pose.bones['CC_Base_Head'].head
        rh = j.matrix_world @ j.pose.bones['CC_Base_R_Hand'].head
        print('F', f, 'hip', [round(x, 2) for x in hp], 'head', [round(x, 2) for x in hd], 'Rhand', [round(x, 2) for x in rh])
    print('GLASS', [round(x, 3) for x in o['glass'].location], 'dist to table centre', round((o['glass'].location.xy - S.TABLE.xy).length, 3))
    os._exit(0)
