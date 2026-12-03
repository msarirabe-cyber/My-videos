"""iq30 scenes 3-4, shots 4a + 4b (9.55-16.50 s): the wrecks, then a new crash.
usage: python scene34_crash.py -- OUT SHOT F0 F1 [MODE] [STEP]     SHOT 4a | 4b
4a FOCUS the crashes: side dolly along a road full of wrecks (crumpled fronts, a car on its roof, one around a pole,
   glass, bumper, steam/smoke); drivers stand beside them unhurt.
4b FOCUS a new crash: at the junction a red wagon T-bones a grey coupe HARD at 13.3 s (the coupe spins away), at
   14.4 s a yellow coupe slams into the back of them (hood crumples, bumper flies off and skids); at ~15.6 s two
   drivers step out from behind the cars, fine, and look around. Scripted rigid-body motion: momentum, friction
   deceleration, no slow motion. Low wide camera, eases in after the impacts."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shot34 import *
from car34 import make_drive_car, spin_wheels
import random
args = sys.argv[sys.argv.index('--') + 1:]
OUT, SHOT, F0, F1 = args[0], args[1], int(args[2]), int(args[3]); MODE = args[4] if len(args) > 4 else 'ps1'; STEP = int(args[5]) if len(args) > 5 else 1
A0, A1 = shot_frames(SHOT)
sc = new_scene(A0, A1)
st = build_street(); setm = st['ground'] + st['buildings'] + st['apt']; props = dress_street(st)
light_day()
others, chars = [], []
L = 2.82; Wd = 1.04             # half length / half width of a car at CAR_SCALE 1.7

def car_at(kind, name, col, x, y, hd, flip=False):
    c = make_drive_car(kind, name, col); r = c['root']; r.location = (x, y, 0); r.rotation_euler = (0, 0, math.radians(hd))
    if flip:
        r.rotation_euler = (0, math.radians(180), math.radians(hd)); bpy.context.view_layer.update()
        lo = min((o.matrix_world @ Vector(cn)).z for o in c['parts'] for cn in o.bound_box); r.location.z -= lo
    others.extend(c['parts']); return c

def dent(c, local_pt, depth=0.45, radius=1.1, at_frame=None):
    b = c['body']; bpy.context.view_layer.update()
    k = crumple(b, b.matrix_world @ Vector(local_pt), radius, depth, seed=len(b.name))
    if at_frame is not None:
        k.value = 0.0; k.keyframe_insert('value', frame=at_frame - 1); k.value = 1.0; k.keyframe_insert('value', frame=at_frame + 1)
    return k

def steam(name, loc, f_start, f_end, grey=False):
    o = make_steam(name, (0, 0, 0)); o.location = loc
    if grey:
        m = o.material_slots[0].material.copy(); [n for n in m.node_tree.nodes if n.type == 'EMISSION'][0].inputs[0].default_value = (0.42, 0.42, 0.43, 1); o.material_slots[0].material = m
    for f in range(f_start, f_end + 1, 4):
        u = (f - f_start) / max(1, f_end - f_start)
        o.location = (loc[0] + 0.3 * u, loc[1], loc[2] + 0.6 * u); s = 0.6 + 0.8 * u; o.scale = (s, s, s)
        o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
    others.append(o); return o

def shards(name, origin, vel, f_hit, n=36, seed=1):
    """glass chips burst from the impact point: ballistic, land and stay on the road (2 mm thick chips, never below it)."""
    rnd = random.Random(seed); g = mat('glass_chip', (0.75, 0.85, 0.9), rough=0.05, spec=0.9)
    for i in range(n):
        bm = bmesh.new(); s = rnd.uniform(0.015, 0.04)
        vs = [bm.verts.new((s * math.cos(a) * rnd.uniform(0.6, 1), s * math.sin(a) * rnd.uniform(0.6, 1), 0)) for a in [k / 4 * 2 * math.pi + rnd.uniform(-.3, .3) for k in range(4)]]
        bm.faces.new(vs); bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.002)
        o = obj_from_bm(bm, '%s_%d' % (name, i), g)
        v = Vector(vel) + Vector((rnd.gauss(0, 2.0), rnd.gauss(0, 2.0), rnd.uniform(1.0, 3.5)))
        p = Vector(origin); spin = Vector((rnd.uniform(-20, 20), rnd.uniform(-20, 20), rnd.uniform(-10, 10)))
        o.location = p; o.scale = (0, 0, 0); o.keyframe_insert('location', frame=f_hit - 1); o.keyframe_insert('scale', frame=f_hit - 1)
        o.scale = (1, 1, 1); rest = False; rot = Vector((0, 0, 0))
        for f in range(f_hit, A1 + 1):
            if not rest:
                v.z -= 9.81 / FPS; p += v / FPS; rot += spin / FPS
                if p.z <= 0.002:
                    p.z = 0.002; v = Vector((v.x * 0.3, v.y * 0.3, 0)); rot = Vector((0, 0, rot.z)); spin = Vector((0, 0, 0))
                    if v.length < 0.2: rest = True
            o.location = p; o.rotation_euler = rot; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); o.keyframe_insert('scale', frame=f)
        others.append(o)

if SHOT == '4a':
    Y = 30.0
    wa = car_at('wagon', 'WRECK_A', (0.75, 0.7, 0.2), -1.5, Y, 20); dent(wa, (0, -1.6, 0.55))
    wb = car_at('coupe2', 'WRECK_B', (0.2, 0.3, 0.7), -0.9, Y - 5.2, 200); dent(wb, (0, -1.6, 0.5))
    wc = car_at('coupe66', 'WRECK_C', (0.8, 0.8, 0.8), 1.8, Y + 7.5, 90); dent(wc, (0.55, 0.0, 0.5), 0.35, 1.1)
    wd = car_at('wagon', 'WRECK_D', (0.6, 0.15, 0.1), -1.6, Y + 7.8, 270); dent(wd, (0, -1.6, 0.55))
    we = car_at('coupe2', 'WRECK_E', (0.3, 0.6, 0.3), 1.9, Y - 10.5, 160, flip=True); dent(we, (0, 0.0, 0.85), 0.2, 1.4)
    pole_x, pole_y = ROAD_W / 2 + 0.35, Y + 16.0
    bmp = bmesh.new(); g = bmesh.ops.create_cone(bmp, cap_ends=True, segments=12, radius1=0.12, radius2=0.09, depth=7.0)
    bmesh.ops.translate(bmp, vec=(0, 0, 3.5), verts=g['verts']); pole = obj_from_bm(bmp, 'LAMP_POLE', mat('pole_metal', (0.55, 0.56, 0.58), rough=0.35, spec=0.6))
    pole.location = (pole_x, pole_y, CURB_H); others.append(pole)
    wf = car_at('coupe66', 'WRECK_F', (0.55, 0.1, 0.45), pole_x - 0.45, pole_y - L - 0.12, 180 - 8)
    bpy.context.view_layer.update(); dent(wf, (0, -1.62, 0.5), 0.6, 0.9)
    for i, (x, y) in enumerate(((-1.2, Y - 2.6), (0.4, Y + 7.6), (2.2, pole_y - 0.5))):
        gl = make_glass_shards('GLASS_%d' % i, 70, (1.6, 1.2), i); gl.location = (x, y, 0.0); others.append(gl)
    bu = make_bumper('BUMPER'); bu.location = (0.6, Y + 2.2, 0.07); bu.rotation_euler.z = math.radians(35); others.append(bu)
    steam('STEAM_A', (-1.4, Y - 2.6, 0.9), A0, A1); steam('STEAM_F', (pole_x - 0.4, pole_y - 1.2, 0.9), A0, A1)
    steam('SMOKE_E', (1.9, Y - 10.5, 0.6), A0, A1, grey=True)
    for r, x, y, hd, clip in (('driver_red', -4.4, Y - 1.5, 70, 'idle_still'), ('driver_brown', 4.3, Y - 7.0, 115, 'look_around'),
                              ('driver_teal', 6.3, pole_y - 3.0, 145, 'idle_still')):
        a, ms, ex, res = person(r, [dict(clip=clip, start=0.5, end=0.5 + (A1 - A0 + 1) / FPS)], A0, (x, y), hd)
        faces.key(ms, A0, 'neutral'); faces.blinks(ms, A0, A1, FPS, seed=len(r)); chars += ms + ex
    def camfn(f, u):
        e = ease(u); y = 15.0 + 12.0 * e
        return Vector((-5.6, y, 2.5)), Vector((1.5, y + 7.5, 0.4)), 22
    make_cam(camfn, A0, A1)

if SHOT == '4b':
    J = CROSS_Y; t_hit1, t_hit2 = fr(13.3), fr(14.4)
    # grey coupe B rolls down the main street (-Y) at 4 m/s through the junction
    B = car_at('coupe2', 'CRASH_B', (0.72, 0.72, 0.74), -1.75, J + 12, 0)
    A = car_at('wagon', 'CRASH_A', (0.62, 0.12, 0.1), -40, J, 90)
    C = car_at('coupe66', 'CRASH_C', (0.85, 0.7, 0.15), 1.75, J + 60, 0)
    # --- motion, frame by frame ---
    def sim():
        out = {}
        bx, by, bh = -1.75, J + (t_hit1 - A0) / FPS * 4.0, 0.0
        ax = -1.75 - Wd - L - (t_hit1 - A0) / FPS * 15.0
        vbx, vby, wb = 0.0, -4.0, 0.0; vax = 15.0
        cy = None
        for f in range(A0, A1 + 1):
            if f == t_hit1:                       # T-bone: momentum into B (+X), B starts spinning
                vbx, vby, wb = 7.5, -2.5, 420.0; vax = 3.0
            if f == t_hit2:                       # rear-end hit from C: B shoved -Y
                vby -= 3.5; wb += 60.0
            if f >= t_hit1:
                k = 7.5 / FPS                     # tyre friction deceleration (m/s per frame)
                sp = math.hypot(vbx, vby)
                if sp > 1e-3: s2 = max(0.0, sp - k); vbx, vby = vbx * s2 / sp, vby * s2 / sp
                wb = max(0.0, wb - 520.0 / FPS) if wb > 0 else 0.0
                vax = max(0.0, vax - 9.0 / FPS)
            bx += vbx / FPS; by += vby / FPS; bh += wb / FPS; ax += vax / FPS
            out[f] = dict(B=(bx, by, bh), A=(ax, J, 90.0))
        return out
    S = sim()
    # C arrives at 12 m/s and stops on contact with B's rear at t_hit2
    def ext_y(h): h = math.radians(h); return L * abs(math.cos(h)) + Wd * abs(math.sin(h))
    by2 = S[t_hit2]['B'][1]; cy_hit = by2 + ext_y(S[t_hit2]['B'][2]) + L + 0.06
    for f in range(A0, A1 + 1):
        if f < t_hit2: cy = cy_hit + (t_hit2 - f) / FPS * 12.0
        else: cy = max(S[f]['B'][1] + ext_y(S[f]['B'][2]) + L + 0.06, cy_hit - 0.0)
        S[f]['C'] = (1.75 - 0.6 * ease((f - t_hit2 + 20) / 20.0) * 0, cy, 0.0)
    for f, d in S.items():
        for c, key in ((A, 'A'), (B, 'B'), (C, 'C')):
            x, y, h = d[key]; key_obj(c['root'], f, (x, y, 0), (0, 0, math.radians(h)))
    for c in (A, B, C): spin_wheels(c, A0, A1)
    dent(A, (0, -1.62, 0.5), 0.55, 1.0, t_hit1)          # A's nose
    dent(B, (-0.6, 0.0, 0.45), 0.5, 1.1, t_hit1)         # B's left side
    dent(C, (0, -1.62, 0.5), 0.6, 1.0, t_hit2)           # C's hood
    # glass bursts at both impacts
    bpy.context.scene.frame_set(t_hit1); p1 = B['root'].matrix_world @ Vector((-Wd, 0, 1.0)); shards('SHARD1', p1, (4.0, -1.0, 0), t_hit1, 40, 1)
    bpy.context.scene.frame_set(t_hit2); p2 = C['root'].matrix_world @ Vector((0, -L, 0.8)); shards('SHARD2', p2, (0, -5.0, 0), t_hit2, 36, 2)
    # C's bumper flies off and skids along the road
    bu = make_bumper('C_BUMPER', (0.75, 0.75, 0.77)); others.append(bu)
    for f in range(A0, A1 + 1):
        bpy.context.scene.frame_set(f); M = C['root'].matrix_world
        if f < t_hit2: bu.matrix_world = M @ Matrix.Translation((0, -L - 0.1, 0.42)); bu.keyframe_insert('location', frame=f); bu.keyframe_insert('rotation_euler', frame=f)
    bpy.context.scene.frame_set(t_hit2); p = C['root'].matrix_world @ Vector((0, -L - 0.1, 0.42)); v = Vector((1.5, -7.5, 2.0)); rz = 0.0
    rest = False
    for f in range(t_hit2, A1 + 1):
        if not rest:
            v.z -= 9.81 / FPS; p += v / FPS; rz += math.radians(380) / FPS * (v.length / 8)
            if p.z <= 0.07: p.z = 0.07; v = Vector((v.x * 0.85, v.y * 0.85, abs(v.z) * 0.25 if abs(v.z) > 1.0 else 0));
            sp = Vector((v.x, v.y)).length
            if p.z <= 0.071 and sp > 0: s2 = max(0, sp - 6.0 / FPS); v.x *= s2 / sp; v.y *= s2 / sp
            if p.z <= 0.071 and v.length < 0.05: rest = True
        bu.location = p; bu.rotation_euler = (0, 0, rz); bu.keyframe_insert('location', frame=f); bu.keyframe_insert('rotation_euler', frame=f)
    steam('STEAM_C', (0, 0, 0), t_hit2 + 4, A1); bpy.context.scene.frame_set(A1)
    others[-1].location = C['root'].matrix_world @ Vector((0, -L + 0.9, 1.0))
    for f in range(t_hit2 + 4, A1 + 1, 4):
        bpy.context.scene.frame_set(f); u = (f - t_hit2) / max(1, A1 - t_hit2)
        others[-1].location = C['root'].matrix_world @ Vector((0, -L + 0.9, 1.0 + 0.6 * u)); others[-1].keyframe_insert('location', frame=f)
    # drivers step out from behind the cars (far side, hidden before) at ~15.6 s, fine, and look around
    bpy.context.scene.frame_set(A1)
    pa = A['root'].matrix_world @ Vector((Wd + 0.8, -0.6, 0)); pc = C['root'].matrix_world @ Vector((-Wd - 0.9, 0.4, 0))
    for r, p, hd in (('driver_teal', pa, 200), ('driver_blue', pc, 230)):
        st_ = fr(15.4)
        a, ms, ex, res = person(r, [dict(clip='idle_still', start=0.5, end=0.5 + (st_ - A0) / FPS),
                                    dict(clip='walk', start=1.0, end=2.0, blend=0.3), dict(clip='look_around', start=0.5, end=3.0, blend=0.4)],
                                A0, (p.x, p.y), hd)
        faces.key(ms, A0, 'neutral'); faces.key(ms, fr(15.9), 'shocked'); faces.blinks(ms, A0, fr(15.8), FPS, seed=len(r)); chars += ms + ex
        for o in ms + ex:                 # not there while the cars are still moving (they stand up behind the far door)
            o.hide_render = True; o.keyframe_insert('hide_render', frame=A0); o.keyframe_insert('hide_render', frame=st_ - 1)
            o.hide_render = False; o.keyframe_insert('hide_render', frame=st_)
    def camfn(f, u):
        e = ease_out(max(0.0, (f - t_hit1) / (A1 - t_hit1)))
        pos = Vector((-5.0 + 1.6 * e, J - 8.5 + 2.6 * e + 0.4 * u, 0.75 + 0.25 * e))
        look = Vector((-0.2 + 0.8 * e, J + 0.8 - 0.4 * e, 0.8))
        return pos, look, 22 + 6 * e
    make_cam(camfn, A0, A1)

finish(OUT, F0, F1, MODE, setm + props, others, chars, STEP)
