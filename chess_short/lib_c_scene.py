"""Shared scene builders for the shot scripts."""
import sys
sys.path.insert(0, '/home/user/chess_work'); sys.path.insert(0, '/home/user/My-videos/mocap')
import bpy, math, random
from mathutils import Vector, Matrix
import lib_c_sets as S, lib_c_people as CP, lib_c_props as PR, lib_c_anim as AN, lib_c_shot as SH
import lib_people as P, lib_char as C, mocap

SGN = {'Left': 1, 'Right': -1}


def args():
    a = [x for x in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else []
    quality = a[0] if a else 'preview'
    only = [int(x) for x in a[1].split(',')] if len(a) > 1 and a[1] != 'all' else None
    return quality, only


def new_scene(quality, f0, f1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    AN.render_setup(sc, quality); sc.frame_start = f0; sc.frame_end = f1
    return sc, sc.collection


def room(sc, coll, treasure=True, pieces=True):
    S.world(sc, 0.7, sun_dir=(0.85, 0, 2.6), sun_energy=5); R = S.throne_room(coll); S.room_lights(sc, coll)
    cs = S.chess_set(coll, (0, 6.6, 0.15), 0)
    if not pieces:
        for o in cs['pieces']: o.hide_render = True; o.hide_viewport = True
    if treasure:
        for side in (-1, 1):
            S.treasure2(coll, Vector((side * 1.45, 10.35, 0.687)), seed=3 + side, height=0.68)
        for k, (x, y) in enumerate([(2.5, 10.2), (-2.5, 10.2), (2.4, 11.3), (-2.4, 11.3), (1.6, 11.35), (-1.6, 11.35)]):
            S.gltf_prop(coll, f'Vase{k}', S.PH + ('brass_vase_02/brass_vase_02.gltf' if k % 2 else 'brass_pot_01/brass_pot_01.gltf'), (x, y, 0.687), k, 1.6)
    return R, cs


def seated_king(coll, seq, f_seat=20, rug_frames=None):
    """King on the throne running `seq` (first clip must start seated). Adds the raised rug."""
    import numpy as np, bmesh
    king = CP.make_king(coll)
    rk = AN.apply_at(king, seq, at=(0, 13.1), heading=0, floor_z=0.687)
    AN.seat_on(king['arm'], rk, f_seat, 1.13, (0, 13.12), back_y=13.37)
    karm = king['arm']; fz = []; fxy = []
    for f in (rug_frames or range(rk.frames[0], rk.frames[1], 1)):
        pts = AN.part_points(karm, {'foot'}, f); fz.append(pts[:, 2].min()); fxy.append(pts[:, :2])
    gap = min(fz) - 0.687
    allxy = np.concatenate(fxy); lo_, hi_ = allxy.min(0), allxy.max(0)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    rug = P.new_obj('KingRug', bm, CP.brocade('RugMat', (0.35, 0.02, 0.03), (1, 0.75, 0.3), 25, 0.4), coll)
    rug.scale = (hi_[0] - lo_[0] + 0.35, hi_[1] - lo_[1] + 0.35, max(0.004, gap - 0.002))
    rug.location = ((lo_[0] + hi_[0]) / 2, (lo_[1] + hi_[1]) / 2, 0.687 + rug.scale.z / 2)
    return king, rk, rug


def head(ch):
    return P.wpos(ch['arm'], C.pb(ch['arm'], 'Head'))


def align_hand(ch, frame, side, goal_xy, face=Vector((0, 1, 0)), back=0.06):
    """Turn/move the whole character so that at `frame` it faces `face` and the wrist of `side` is
    at goal_xy (minus `back` metres along the facing)."""
    arm = ch['arm']; top = AN.top_of(arm)
    bpy.context.scene.frame_set(frame)
    L, Fw = P.body_frame(arm)
    ang = math.atan2(Fw.cross(face).z, Fw.dot(face))
    wr = P.wpos(arm, C.pb(arm, f'{side}Hand'))
    top.matrix_world = Matrix.Translation(wr) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation(-wr) @ top.matrix_world
    bpy.context.view_layer.update()
    wr = P.wpos(arm, C.pb(arm, f'{side}Hand')); L, Fw = P.body_frame(arm)
    g = Vector((goal_xy[0], goal_xy[1], wr.z)) - Fw * back
    top.location += Vector((g.x - wr.x, g.y - wr.y, 0)); bpy.context.view_layer.update()


def pinch_at(arm, side, tgt_fn, f):
    """IK so the pinch point (index + thumb tips) reaches tgt_fn(f)."""
    L, Fw = P.body_frame(arm); Z = Vector((0, 0, 1))
    tgt = tgt_fn(f)
    up, lo, hd = C.pb(arm, f'{side}Arm'), C.pb(arm, f'{side}ForeArm'), C.pb(arm, f'{side}Hand')
    s = 1 if side == 'Left' else -1
    fd = (Fw * 0.85 - Z * 0.5).normalized(); pd = (-Z * 0.85 - Fw * 0.5).normalized()
    pole = P.wpos(arm, up) + L * (0.35 * s) - Fw * 0.15 - Z * 0.25
    wt = tgt - fd * 0.10 + Z * 0.02
    for _ in range(5):
        P.two_bone_ik(arm, up, lo, hd, wt, pole)
        P.orient_hand(arm, side, fd, pd, SGN[side], fixed_roll=0.0)
        AN.pinch_pose(arm, side, SGN[side])
        pp = (AN.finger_tip(arm, side, 'Index') + AN.finger_tip(arm, side, 'Thumb')) / 2
        corr = tgt - pp
        if corr.length > 0.08: corr = corr.normalized() * 0.08
        wt = wt + corr * 0.9


def pinch_point(arm, side):
    return (AN.finger_tip(arm, side, 'Index') + AN.finger_tip(arm, side, 'Thumb')) / 2


FLOORISH = ('Object_', 'Floor', 'Pave', 'Land', 'KingRug', 'Rug', 'RiceFill', 'ChestMound', 'GrainPatch', 'RiceMount', 'Flood', 'Court', 'Castle')
NOT_OBST = ('Land', 'Sky', 'Stars', 'Earth')


def tol_for(o, part):
    # intended contacts: seat/backrest/armrests for the seated king, rice the king is buried in
    if o.name.startswith(('RiceFill', 'ChestMound', 'GrainPatch')): return 9.0
    if part in ('hand',): return 0.02
    return 0.025


def scripted_checks(sc, shot, frames, skip_feet=False):
    """feet resting on a surface (0-1 cm gap, no sinking), knees / elbows bending the right way.
    Results -> full/check/data/check_<shot>.json"""
    import json, numpy as np
    from mathutils.bvhtree import BVHTree
    arms = [o for o in bpy.data.objects if o.type == 'ARMATURE' and any(m.visible_get() for m in o.children_recursive if m.type == 'MESH')]
    statics = [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and not o.hide_render
               and not any(m.type in ('ARMATURE', 'PARTICLE_SYSTEM') for m in o.modifiers) and o.parent_type != 'BONE'
               and not o.name.startswith(('G', 'C', 'Spill', 'M', 'Over', 'In', 'Drop', 'Page', 'Stream', 'Load', 'Grain', 'Coin'))]
    obst = [o for o in statics if not o.name.startswith(NOT_OBST) and max(o.dimensions) < 40]
    print('OBSTACLES', [o.name for o in obst])
    out = []
    for f in frames:
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        vs, fs, owner = [], [], []
        for o in statics:
            e = o.evaluated_get(dg); me = e.to_mesh(); off = len(vs); owner += [o.name] * len(me.polygons)
            vs += [e.matrix_world @ v.co for v in me.vertices]; fs += [tuple(i + off for i in p.vertices) for p in me.polygons]; e.to_mesh_clear()
        tree = BVHTree.FromPolygons(vs, fs) if fs else None
        rec = {'f': f, 'FAIL': []}
        for a in arms:
            nm = a.name.split('_')[0]
            if not skip_feet and tree:
                pts = AN.part_points(a, {'foot'}, f)
                for side_pts in (pts[pts[:, 0] < np.median(pts[:, 0])], pts[pts[:, 0] >= np.median(pts[:, 0])]):
                    if not len(side_pts): continue
                    lo = side_pts[np.argmin(side_pts[:, 2])]
                    hit = tree.ray_cast(Vector((lo[0], lo[1], lo[2] + 0.04)), Vector((0, 0, -1)), 2.0)
                    if hit[0] is None: continue
                    gap = lo[2] - hit[0].z
                    rec.setdefault('feet', []).append(round(gap, 3))
                    gaps_ch = rec.setdefault('_g', {}).setdefault(nm, []); gaps_ch.append((gap, owner[hit[2]], round(float(lo[0]), 2), round(float(lo[1]), 2), round(float(lo[2]), 3)))
                    if gap < -0.012: rec['FAIL'].append(f'{nm} foot sinks {gap * 100:.1f}cm into {owner[hit[2]]} at {lo[0]:.2f},{lo[1]:.2f},{lo[2]:.3f}')
            for side in ('Left', 'Right'):
                try:
                    th = P.wpos(a, C.pb(a, f'{side}Leg')) - P.wpos(a, C.pb(a, f'{side}UpLeg'))
                    sh = P.wpos(a, C.pb(a, f'{side}Foot')) - P.wpos(a, C.pb(a, f'{side}Leg'))
                    ua = P.wpos(a, C.pb(a, f'{side}ForeArm')) - P.wpos(a, C.pb(a, f'{side}Arm'))
                    fa = P.wpos(a, C.pb(a, f'{side}Hand')) - P.wpos(a, C.pb(a, f'{side}ForeArm'))
                except KeyError:
                    continue
                # knee = hinge about the Leg bone's local X (normal bend is negative on both rigs)
                up_b, lg_b = C.pb(a, f'{side}UpLeg'), C.pb(a, f'{side}Leg')
                rest_rel = up_b.bone.matrix_local.inverted() @ lg_b.bone.matrix_local
                q = (rest_rel.inverted() @ up_b.matrix.inverted() @ lg_b.matrix).to_quaternion(); ax, an = q.to_axis_angle()   # final pose, after constraints
                kx, kz = math.degrees(an) * ax.x, math.degrees(an) * ax.z
                elbow = math.degrees(ua.angle(fa))
                if kx > 6: rec['FAIL'].append(f'{nm} {side} knee bends backward {kx:.0f}')
                if abs(kz) > 25: rec['FAIL'].append(f'{nm} {side} knee bends sideways {kz:.0f}')
                if elbow > 150: rec['FAIL'].append(f'{nm} {side} elbow {elbow:.0f}')
        for nm, gl in rec.pop('_g', {}).items():
            if len(gl) >= 2 and min(g[0] for g in gl) > 0.025: rec['FAIL'].append(f'{nm} both feet float {min(g[0] for g in gl) * 100:.1f}cm over {min(gl)[1:]}')
        # body inside props / scenery / other characters (feet on the scan floor are contact)
        pts_by = {}
        for a in arms:
            ms = mocap.body_meshes(a); labs = mocap.vertex_parts(ms, step=3)
            pts_by[a] = (mocap._eval_points(ms, dg, step=3), [mocap._part_group(l) for l in labs])
        trees = [(o, BVHTree.FromObject(o, dg)) for o in obst]
        for a in arms:
            others = [m for b in arms if b is not a for m in mocap.body_meshes(b)]
            for o, tr in trees + [(m, BVHTree.FromObject(m, dg)) for m in others]:
                mwi = np.linalg.inv(np.array(o.matrix_world)); pts, labs = pts_by[a]
                lp = pts @ mwi[:3, :3].T + mwi[:3, 3]
                bb = np.array(o.bound_box); lo_, hi_ = bb.min(0) - 0.01, bb.max(0) + 0.01
                idx = np.nonzero(np.all((lp > lo_) & (lp < hi_), axis=1))[0]
                scl = float(np.linalg.norm(np.array(o.matrix_world)[:3, 0])); worst = {}
                for k in idx:
                    part = labs[k]
                    if part == 'foot' and o.name.startswith(FLOORISH): continue
                    loc, nrm, _, dist = tr.find_nearest(Vector(lp[k]))
                    if loc is None or (Vector(lp[k]) - loc).dot(nrm) >= 0: continue
                    if tol_for(o, part) < dist * scl < 0.25: worst[part] = max(worst.get(part, 0), dist * scl)
                for part, dd in worst.items():
                    rec['FAIL'].append(f'{a.name.split("_")[0]} {part} inside {o.name.split("_")[0] if o.parent_type == "BONE" or any(md.type == "ARMATURE" for md in o.modifiers) else o.name} {dd * 100:.1f}cm')
        out.append(rec)
    d = SH.out_dir('check'); json.dump(out, open(f'{d}/data/check_{shot}.json', 'w'))
    fails = [r for r in out if r['FAIL']]
    print(f'CHECK {shot}: {len(out)} frames, {len(fails)} failing')
    for r in fails[:10]: print('  FAIL', r['f'], r['FAIL'])
    return fails


def render_shots(sc, names, quality, only, cap=None, skip_feet=False):
    for shot in names:
        a, b = SH.SHOTS[shot]
        fr = [f for f in (only or range(a, b)) if a <= f < b]
        if cap is not None: fr = [f for f in fr if f <= cap]
        import os
        co = os.environ.get('CHECKONLY')
        if fr and not co: SH.render_range(sc, shot, quality, frames=fr, skip_existing=not only)
        if (quality == 'check' and not only) or co:
            try: scripted_checks(sc, shot, list(range(a, b, int(co) if co else 3)), skip_feet=skip_feet)
            except Exception as e: print('CHECK_ERROR', shot, e)


def clear_of(ch, objs, frames, parts=('shin', 'thigh', 'foot', 'hips', 'torso'), dirv=None, step=0.03, max_back=0.4, tol=0.005):
    """Move the whole character along -dirv (default: backward) until no body point of `parts` is inside
    any of `objs` on `frames`. Returns the distance moved."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    arm = ch['arm']; top = AN.top_of(arm); sc = bpy.context.scene
    ms = mocap.body_meshes(arm); labs = [mocap._part_group(l) for l in mocap.vertex_parts(ms, step=2)]
    sel = np.array([l in parts for l in labs])
    if dirv is None:
        sc.frame_set(frames[0]); dirv = P.body_frame(arm)[1]
    dirv = Vector((dirv.x, dirv.y, 0)).normalized()
    moved = 0.0
    while moved <= max_back:
        worst = 0.0
        for f in frames:
            sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            pts = mocap._eval_points(ms, dg, step=2)[sel]
            for o in objs:
                tr = BVHTree.FromObject(o, dg); mwi = o.matrix_world.inverted()
                bb = [Vector(c) for c in o.bound_box]
                lo_ = Vector([min(c[i] for c in bb) for i in range(3)]); hi_ = Vector([max(c[i] for c in bb) for i in range(3)])
                for p in pts:
                    lp = mwi @ Vector(p)
                    if not all(lo_[i] - 0.01 < lp[i] < hi_[i] + 0.01 for i in range(3)): continue
                    loc, nrm, _, d = tr.find_nearest(lp)
                    if loc is not None and (lp - loc).dot(nrm) < 0: worst = max(worst, d)
        print('CLEAR', ch['arm'].name, round(moved, 3), round(worst, 3))
        if worst <= tol: break
        top.location -= dirv * step; moved += step; bpy.context.view_layer.update()
    return moved


def ground_fix(ch, f_a, f_b, max_fix=0.25, exclude=()):
    """Move the whole character up or down per frame so that its lowest foot rests on the surface under it
    (mocap clips are not planted on raised floors, and scanned floors are uneven). Smoothed; never leaves a
    foot sunk more than a few mm. Returns the largest correction."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; arm = ch['arm']; top = AN.top_of(arm)
    statics = [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and not o.hide_render
               and not any(m.type in ('ARMATURE', 'PARTICLE_SYSTEM') for m in o.modifiers) and o.parent_type != 'BONE'
               and o.name not in exclude and not o.name.startswith(('G', 'Coin', 'Spill', 'Stream', 'Drop', 'Page', 'Sack', 'Spoon'))]
    dg = bpy.context.evaluated_depsgraph_get(); vs, fs = [], []
    for o in statics:
        e = o.evaluated_get(dg); me = e.to_mesh(); off = len(vs)
        vs += [e.matrix_world @ v.co for v in me.vertices]; fs += [tuple(i + off for i in p.vertices) for p in me.polygons]; e.to_mesh_clear()
    tree = BVHTree.FromPolygons(vs, fs)
    base_z = top.location.z; raw = []
    frames = list(range(f_a, f_b + 1))
    for f in frames:
        pts = AN.part_points(arm, {'foot'}, f); best = None
        med = np.median(pts[:, 0])
        for sp in (pts[pts[:, 0] < med], pts[pts[:, 0] >= med]):
            if not len(sp): continue
            lo = sp[np.argmin(sp[:, 2])]
            hit = tree.ray_cast(Vector((lo[0], lo[1], lo[2] + 0.10)), Vector((0, 0, -1)), 0.6)
            if hit[0] is None: continue
            gap = lo[2] - hit[0].z
            best = gap if best is None else min(best, gap)
        raw.append(0.0 if best is None else max(-max_fix, min(max_fix, 0.002 - best)))
    raw = np.array(raw)
    k = np.exp(-np.linspace(-2, 2, 9) ** 2); k /= k.sum()
    sm = np.convolve(np.pad(raw, 4, mode='edge'), k, mode='valid')
    sm = np.maximum(sm, raw - 0.004)          # never leave a foot more than ~4 mm in the floor
    if np.abs(sm).max() < 0.003:
        return 0.0
    for f, dz in zip(frames, sm):
        top.location.z = base_z + float(dz); top.keyframe_insert('location', index=2, frame=f)
    bpy.context.view_layer.update()
    print('GROUND_FIX', arm.name, 'range cm', round(float(sm.min()) * 100, 1), round(float(sm.max()) * 100, 1))
    return float(np.abs(sm).max())
