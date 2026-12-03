"""iq30 scenes 3-4, street shots 5, 7a, 7b, 8, 9.
usage: python scene34_town.py -- OUT SHOT F0 F1 [MODE] [STEP]
5  (16.50-18.60) FOCUS the car on the sidewalk: a car rolls along the sidewalk past the shop fronts; a pedestrian
   steps into a shop doorway to let it pass. Side tracking alongside the car.
7a (22.55-26.90) FOCUS the businessmen: three men in suits at the stop-sign corner, impatient, checking watches;
   from 25.9 the shadows sweep and the light turns to evening (two hours). Slow lateral dolly along the three.
7b (26.90-28.70) FOCUS the sign: low angle past their shoulders up to the blank red octagon, slow push-in.
8  (28.70-33.40) FOCUS the criminal: masked guy creeps to a parked car, pulls the fuel flap, at 31.9 the hazard
   lights blink, he flinches back and runs. Slow pull-back.
9  (33.40-37.40) FOCUS the sack: thief bursts out of the bank with a bulging sack over his shoulder; at 36.4 a
   toilet roll falls out and bounces after him. Camera follows the roll."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shot34 import *
from car34 import make_drive_car, spin_wheels
import random
args = sys.argv[sys.argv.index('--') + 1:]
OUT, SHOT, F0, F1 = args[0], args[1], int(args[2]), int(args[3]); MODE = args[4] if len(args) > 4 else 'ps1'; STEP = int(args[5]) if len(args) > 5 else 1
A0, A1 = shot_frames(SHOT); NF = A1 - A0 + 1
sc = new_scene(A0, A1)
st = build_street(); setm = st['ground'] + st['buildings'] + st['apt']; props = dress_street(st)
SUN = light_day()
others, chars = [], []
FX = st['front_x']; L = 2.82; Wd = 1.04

def hand_bone(arm, side):
    return [b.name for b in arm.pose.bones if mocap.canonical(b.name) == side + 'Hand'][0]

if SHOT == '5':
    c = make_drive_car('wagon', 'SIDEWALK_CAR', (0.25, 0.45, 0.25)); others += c['parts']
    x = ROAD_W / 2 + WALK_W / 2; y0 = 40.0; v = 4.0
    for f in range(A0, A1 + 1):
        y = y0 - v * (f - A0) / FPS; key_obj(c['root'], f, (x, y, CURB_H + 0.001), (0, 0, 0))
    spin_wheels(c, A0, A1)
    # pedestrian walks toward the car on the sidewalk (+Y), turns right into a shop doorway at ~17.1 s, waits
    turn_f = fr(17.05)
    a, ms, ex, res = person('driver_red', [dict(clip='walk', start=1.0, end=1.0 + (turn_f - A0) / FPS),
                                           dict(clip='walk', start=2.0, end=2.9, blend=0.3, turn=-90),
                                           dict(clip='idle_still', start=0.5, end=0.5 + 1.6, blend=0.4)],
                            A0, (FX - 1.1, y0 - 6.0), 180, CURB_H)
    faces.key(ms, A0, 'neutral'); faces.blinks(ms, A0, A1, FPS, seed=5); chars += ms + ex
    def camfn(f, u):
        y = y0 - v * (f - A0) / FPS
        return Vector((0.2, y - 3.5 - 1.0 * u, 1.35)), Vector((x + 0.4, y - 1.0 - 1.2 * u, 1.0)), 22
    make_cam(camfn, A0, A1)

if SHOT in ('7a', '7b'):
    sx_, sy_ = ROAD_W / 2 + 0.6, CROSS_Y + ROAD_W / 2 + 0.6
    t_dusk = fr(25.9)
    # light: day -> evening (sun sweeps lower and warmer, sky dims) - story beat: two hours pass
    W_ = bpy.context.scene.world; bg = W_.node_tree.nodes['Background']
    def light_at(f):
        u = ease((f - t_dusk) / (fr(26.9) - t_dusk)) if SHOT == '7a' else 1.0
        SUN.rotation_euler = [math.radians(a) for a in (48 + 30 * u, 0, 150 + 85 * u)]
        SUN.data.energy = 3.2 - 1.4 * u; SUN.data.color = (1.0, 0.94 - 0.22 * u, 0.84 - 0.4 * u)
        bg.inputs[0].default_value = (0.62 + 0.1 * u, 0.72 - 0.1 * u, 0.9 - 0.35 * u, 1); bg.inputs[1].default_value = 0.9 - 0.35 * u
        SUN.keyframe_insert('rotation_euler', frame=f); SUN.data.keyframe_insert('energy', frame=f); SUN.data.keyframe_insert('color', frame=f)
        bg.inputs[0].keyframe_insert('default_value', frame=f); bg.inputs[1].keyframe_insert('default_value', frame=f)
    for f in range(A0, A1 + 1, 2): light_at(f)
    men = []
    for i, (r, dx, dy, hd, chk) in enumerate((('biz_navy', -0.45, 1.7, -10, 0.6), ('biz_grey', 0.75, 1.9, 0, 1.9), ('biz_black', 2.05, 1.6, 12, 3.1))):
        if SHOT == '7a':
            items = [dict(clip='idle_still', start=0.5 + i, end=0.5 + i + chk), dict(clip='look_at_device', start=0.8, end=2.6, blend=0.4),
                     dict(clip='idle_still', start=3.0 + i, end=3.0 + i + NF / FPS, blend=0.4)]
        else:
            items = [dict(clip='idle_still', start=1.0 + i, end=1.0 + i + NF / FPS)]
        a, ms, ex, res = person(r, items, A0, (sx_ + dx, sy_ + dy), hd, CURB_H)
        w, parts, rad = fit_watch(a, ms, 'Left', r + '_watch'); others += parts
        set_qa(contacts=[[a.name, o.name] for o in parts])
        faces.key(ms, A0, 'angry' if SHOT == '7a' else 'neutral'); faces.blinks(ms, A0, A1, FPS, base='angry' if SHOT == '7a' else 'neutral', seed=i + 3)
        if SHOT == '7b':
            hb = [b.name for b in a.pose.bones if mocap.canonical(b.name) == 'Head'][0]
            look_at(a, range(A0, A1 + 1), lambda f: Vector((sx_, sy_, 2.25)), lambda f: 1.0, max_pitch=30)
        chars += ms + ex; men.append(a)
    if SHOT == '7a':
        def camfn(f, u):
            e = ease(u); return Vector((2.0 + 2.4 * e, sy_ - 1.1, 1.5)), Vector((3.6 + 1.6 * e, sy_ + 1.8, 1.35)), 30
    else:
        def camfn(f, u):
            e = ease(u); return Vector((sx_ + 0.5 - 0.2 * e, sy_ + 3.9 - 0.6 * e, 1.05 + 0.05 * e)), Vector((sx_, sy_, 2.15)), 24 + 10 * e
    make_cam(camfn, A0, A1)

if SHOT == '8':
    # owner change 2026-12-02: the masked thief CREEPS along the sidewalk toward a parked car (crouched, tiptoeing,
    # looking left and right), at ~31.9 ("terrible") he trips and falls FLAT ON HIS FACE (arms out), lies there.
    # The car stays untouched. Slow pull-back that keeps drifting through the fall.
    # (no clip has "finger to the lips" - left out, UPDATES 2026-11-29 rule 1)
    c = make_drive_car('coupe2', 'PARKED_THEFT', (0.45, 0.12, 0.12)); others += c['parts']
    cx, cy = -2.55, 16.0; c['root'].location = (cx, cy, 0); c['root'].rotation_euler.z = math.radians(180)
    bpy.context.view_layer.update()
    t_fall = fr(31.0)                                    # fall clip starts here; he hits the ground ~31.9-32.4
    sx0, sy0 = -ROAD_W / 2 - 1.3, cy - 9.5
    items = [dict(clip='walk_sneaky_2', start=6.2, end=6.2 + (t_fall - A0) / FPS * 0.85, speed=0.85),
             dict(clip='fall_on_face', start=1.7, end=6.0, blend=0.3)]
    a, ms, ex, res = person_travel('car_thief', items, A0, (sx0, sy0), (0.0, 1.0), A0 + 6, t_fall - 2, CURB_H)
    # eyes lead: small head turns left / right while creeping (allowed on top of mocap)
    def tgt(f):
        sc.frame_set(f); hp = a.matrix_world @ a.pose.bones[0].head
        side = -1.6 if ((f - A0) // 26) % 2 == 0 else 1.6
        return hp + Vector((side, 2.5, 0.9))
    look_at(a, range(A0, t_fall - 4), tgt, lambda f: 0.7 * (1 - ease((f - t_fall + 14) / 10.0)), max_yaw=45, max_pitch=10)
    faces.key(ms, A0, 'neutral'); chars += ms + ex
    def camfn(f, u):
        sc.frame_set(f); hp = a.matrix_world @ a.pose.bones[0].head
        e = ease(u)
        pos = Vector((sx0 + 3.6 + 1.6 * e, sy0 + 2.2 + 3.2 * e, 1.25 + 0.9 * e))
        look = Vector((hp.x, hp.y + 0.4, 0.75 * (1 - ease((f - t_fall - 12) / 14.0)) + 0.35))
        return pos, look, 28 - 4 * e
    make_cam(camfn, A0, A1)

if SHOT == '9':
    t_out, t_roll = fr(34.3), fr(36.4)
    bank = [o for o in props if o.parent and o.parent.name == 'BANK']
    broot = bpy.data.objects['BANK']
    # the porch sits at sidewalk height so he runs straight out (no stair clip): sink the bank so its floor = sidewalk
    lo = min((o.matrix_world @ Vector(cn)).z for o in bank if o.name.startswith('SERRAMENTI') for cn in o.bound_box)
    door = [o for o in bank if o.name.startswith('VETRI PORTA')][0]
    dlo = Vector([min((door.matrix_world @ Vector(cn))[i] for cn in door.bound_box) for i in range(3)])
    broot.location.z += CURB_H - dlo.z + 0.0; bpy.context.view_layer.update()
    dlo = Vector([min((door.matrix_world @ Vector(cn))[i] for cn in door.bound_box) for i in range(3)])
    dhi = Vector([max((door.matrix_world @ Vector(cn))[i] for cn in door.bound_box) for i in range(3)])
    door.hide_render = True
    gm = mat('bank_glass', (0.25, 0.35, 0.42), rough=0.1, spec=0.6)
    leaves = []
    for k, sgn in enumerate((-1, 1)):            # two glass leaves, hinged at the outer edges, burst open outward (+X)
        hy = dlo.y if sgn < 0 else dhi.y; w = (dhi.y - dlo.y) / 2
        hg = bpy.data.objects.new('LEAF_HINGE_%d' % k, None); sc.collection.objects.link(hg); hg.location = (dhi.x + 0.01, hy, dlo.z)
        bm = build34._bev_box((0.03, w - 0.01, dhi.z - dlo.z), 0.005, 1); bmesh.ops.translate(bm, vec=(0, -sgn * w / 2, (dhi.z - dlo.z) / 2), verts=bm.verts)
        lf = obj_from_bm(bm, 'LEAF_%d' % k, gm); lf.parent = hg; others.append(lf)
        hg.rotation_euler = (0, 0, 0); hg.keyframe_insert('rotation_euler', frame=t_out - 8)
        hg.rotation_euler = (0, 0, math.radians(sgn * -100)); hg.keyframe_insert('rotation_euler', frame=t_out - 2)
        hg.rotation_euler = (0, 0, math.radians(sgn * -88)); hg.keyframe_insert('rotation_euler', frame=t_out + 6)
        leaves.append(hg)
    dc = (dlo + dhi) / 2; print('DOOR', dlo, dhi, 'FX', FX)
    # owner change 2026-12-02: he bursts out of the door and RUNS the whole shot without stopping (straight out across
    # the sidewalk and the street); camera CLOSE in front of him, retreating at his speed (front retreat), slightly low.
    items = [dict(clip='idle_still', start=0.5, end=0.5 + (t_out - 4 - A0) / FPS)] + [dict(clip='run_short', start=0.0, end=None, blend=0.25 if i == 0 else 0.08) for i in range(5)]
    a, ms, ex, res = person_travel('bank_thief', items, A0, (dc.x - 0.7, dc.y), (1.0, 0.0), t_out + 4, A1, CURB_H)
    faces.key(ms, A0, 'neutral')
    chars += ms + ex
    # sack over the RIGHT shoulder: right wrist pinned above the shoulder, sack hangs behind on the back
    T = res.T; P = mocap.target_fk(T, res.M, res.hips)
    sh = P[:, T.map['RightArm']]; nk = P[:, T.map['Neck']] if T.j('Neck') is not None else P[:, T.map['Head']]
    up = np.array([0, 0, 1.0]); fwd = np.cross(up, (sh - nk) / np.linalg.norm(sh - nk, axis=1)[:, None]); tgt = sh + (sh - nk) * 0.3 + up * 0.17 + fwd * 0.05   # fist just above the shoulder (elbow inside its 145 deg limit)
    res.M = mocap.arm_ik(T, res.M, res.hips, 'Right', tgt, P)
    from shot34 import clamp_wrists; clamp_wrists(res); mocap.write_action(T, res.M, res.hips, A0, res.action.name)
    set_qa(contacts=[[a.name, o.name] for o in bank if o.name.startswith(('struttura', 'SERRAMENTI', 'VETRI'))])
    sack, sk = make_sack('SACK'); others += sk
    hb = hand_bone(a, 'Right')
    sb = [b.name for b in a.pose.bones if mocap.canonical(b.name) == 'Spine2'][0]
    con = sack.constraints.new('CHILD_OF'); con.target = a; con.subtarget = sb          # rides on his back; the fist holds its neck
    bpy.context.scene.frame_set(A0); bpy.context.view_layer.update()
    Mh = a.matrix_world @ a.pose.bones[hb].matrix
    # neck of the sack in the palm (5 cm along the hand), body hanging behind the shoulder
    # the gathered neck sits IN the palm (centre of the curled fingers + thumb); the bag hangs down his back
    def bh(n): return a.matrix_world @ a.pose.bones[n].head
    palm = (bh('mixamorig:RightHandIndex1') + bh('mixamorig:RightHandPinky1') + bh('mixamorig:RightHandThumb2') + bh('mixamorig:RightHandMiddle2')) / 4
    hang = Vector((-0.55, 0.0, -0.83)).normalized()          # he faces +X: the bag hangs down his back
    sack.matrix_world = Matrix.Translation(palm) @ hang.to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    con.inverse_matrix = (a.matrix_world @ a.pose.bones[sb].matrix).inverted()
    set_qa(grips=[[a.name, 'Right', [sack.name], A0, A1]], contacts=[[a.name, o.name] for o in sk])
    import grip34
    grip34.autogrip(a, 'Right', sk, list(range(A0, A1 + 1, 3)) + [A1], sign=-1.0)
    # rolls: one falls out at 36.4 and bounces after him
    roll, rp = make_toilet_roll('ROLL'); others += rp
    bpy.context.scene.frame_set(t_roll); p0 = sack.matrix_world @ Vector((0, 0, -0.1))
    roll.location = p0; roll.scale = (0, 0, 0); roll.keyframe_insert('scale', frame=t_roll - 1); roll.keyframe_insert('location', frame=t_roll - 1)
    sc.frame_set(t_roll + 1); hv = (a.matrix_world @ a.pose.bones[0].head); sc.frame_set(t_roll - 1); hv = (hv - a.matrix_world @ a.pose.bones[0].head) * (FPS / 2)
    hv.z = 0; rdir = hv.normalized() if hv.length > 0.1 else Vector((1, 0, 0))
    p0 = p0 - rdir * 0.32
    roll.scale = (1, 1, 1); p = p0.copy(); v = rdir * 1.8 + Vector((0, 0, 0.3)); rx = 0.0; rest = False
    trail = []
    for f in range(t_roll, A1 + 1):
        if not rest:
            v.z -= 9.81 / FPS; p += v / FPS; rx += Vector((v.x, v.y)).length / FPS / 0.0585
            if p.z < CURB_H + 0.0585:
                p.z = CURB_H + 0.0585; v.z = abs(v.z) * 0.45 if abs(v.z) > 0.6 else 0.0; v.x *= 0.9; v.y *= 0.9
            if p.z <= CURB_H + 0.059 and v.z == 0:
                sp = Vector((v.x, v.y)).length; k_ = max(0.0, sp - 1.2 / FPS) / max(sp, 1e-6); v.x *= k_; v.y *= k_
            rx += 0.0
        ground_here = CURB_H if p.x < -ROAD_W / 2 else 0.0
        if p.z < ground_here + 0.0585: p.z = ground_here + 0.0585
        roll.location = p; roll.rotation_euler = (rx, 0, math.atan2(rdir.y, rdir.x)); roll.keyframe_insert('location', frame=f); roll.keyframe_insert('rotation_euler', frame=f); roll.keyframe_insert('scale', frame=f)
        trail.append((f, p.copy(), ground_here))
    # paper unrolling behind the roll: a 10 cm strip lying ON the ground, each piece appears as the roll passes it
    pm = mat('tp_paper', (0.93, 0.93, 0.9), rough=0.85, spec=0.1)
    landed = [t for t in trail if t[1].z <= t[2] + 0.06]
    for (f1, p1, g1), (f2, p2, g2) in zip(landed, landed[1:]):
        if (p2 - p1).length < 0.01: continue
        d = (p2 - p1); d.z = 0; d.normalize(); n = Vector((-d.y, d.x, 0)) * 0.055
        bm = bmesh.new(); vs = [bm.verts.new(v) for v in (Vector((p1.x, p1.y, g1 + 0.002)) - n, Vector((p2.x, p2.y, g2 + 0.002)) - n, Vector((p2.x, p2.y, g2 + 0.002)) + n, Vector((p1.x, p1.y, g1 + 0.002)) + n)]
        bm.faces.new(vs); o = obj_from_bm(bm, 'TP_STRIP_%d' % f1, pm); others.append(o)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=f2 - 1); o.hide_render = False; o.keyframe_insert('hide_render', frame=f2)
    hp_path = []
    for f in range(A0, A1 + 1):
        sc.frame_set(f); hp_path.append(list(a.matrix_world @ a.pose.bones[0].head))
    hp_path = mocap.smooth(np.array(hp_path), 4.0)
    def camfn(f, u):
        hp = Vector(hp_path[f - A0])
        if f < t_out:                     # waiting on the doors, low, close in front of them
            return Vector((dc.x + 5.5, dc.y - 0.9, 1.1)), Vector((dc.x, dc.y, 1.4)), 26
        # in front of him, moving back at his speed; for the last 0.6 s the camera stops and he runs past the lens
        stop = A1 - 14; fc = min(f, stop); hc = Vector(hp_path[fc - A0])
        k = ease((f - t_out) / 10.0)
        pos0 = Vector((dc.x + 5.5, dc.y - 0.9, 1.1)); pos1 = Vector((hc.x + 2.5, hc.y - 0.85, 1.0))
        look = Vector((hp.x, hp.y, hp.z + 0.3))
        if f >= t_roll - 2:               # let the bouncing roll into the bottom edge of the frame behind him
            look = look.lerp(Vector((hp.x - 1.2, hp.y, 0.7)), 0.25 * ease((f - t_roll + 2) / 8.0))
        return pos0.lerp(pos1, k), look, 26 + 6 * k
    make_cam(camfn, A0, A1)

finish(OUT, F0, F1, MODE, setm + props, others, chars, STEP)
