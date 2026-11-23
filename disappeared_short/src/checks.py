"""Frame-by-frame scripted checks for every scene (CLAUDE.md 8 + 10.11).
usage: python checks.py <scene> <outdir>   -> <outdir>/<scene>.json"""
import bpy, sys, os, json, math, re, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import mocap, motion
from mocap import target_fk, capsule_radii, seg_ends, _seg_dist, _eval_points, body_meshes
from mathutils.bvhtree import BVHTree

def char_char(chars, f0, f1, tol=0.02):
    """minimum capsule distance between different characters' bones (vectorised over frames)"""
    from mocap import SEGMENTS
    data = []
    for lab, a, r, _ in chars:
        P = target_fk(r.T, r.M, r.hips); rad = r.rad if r.rad is not None else capsule_radii(r.T)
        n0, n1 = f0 - r.frames[0], f1 - r.frames[0] + 1
        P = P[max(0, n0):min(len(P), n1)]
        ends = {}
        for seg in rad:
            try: ends[seg] = seg_ends(r.T, seg, P)
            except Exception: pass
        data.append((lab, ends, rad, len(P)))
    out = {}
    for i in range(len(data)):
        for j in range(i + 1, len(data)):
            li, ei, ri, ni = data[i]; lj, ej, rj, nj = data[j]; n = min(ni, nj)
            worst = np.zeros(n)
            for si, (a0, a1) in ei.items():
                for sj, (b0, b1) in ej.items():
                    d = _seg_dist(a0[:n], a1[:n], b0[:n], b1[:n]) - ri[si] - rj[sj]
                    worst = np.minimum(worst, d)
            bad = np.nonzero(worst < -tol)[0]
            if len(bad): out[f'{li} x {lj}'] = [(int(f + f0), round(float(-worst[f]) * 100, 1)) for f in bad]
    return out

def _ends(T, P, seg):
    try:
        e = seg_ends(T, seg, P[None])
        return np.array(e[0][0]), np.array(e[1][0])
    except Exception:
        return None

def extra_joints(r):
    """neck and wrist angles from 10.2 (world-direction approximation)"""
    T = r.T; P = target_fk(T, r.M, r.hips); out = {}
    def ang(u, v):
        c = (u * v).sum(-1) / (np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1) + 1e-9)
        return np.degrees(np.arccos(np.clip(c, -1, 1)))
    if 'Neck' in T.map and 'Head' in T.map and 'Spine2' in T.map:
        trunk = P[:, T.map['Neck']] - P[:, T.map['Spine2']]
        neck = P[:, T.map['Head']] - P[:, T.map['Neck']]
        a = ang(trunk, neck)
        # calibrate against his own rest pose (the neck is never straight in line with the spine)
        H = T.H; a0 = ang((H[T.map['Neck']] - H[T.map['Spine2']])[None], (H[T.map['Head']] - H[T.map['Neck']])[None])[0]
        flex = a - a0; bad = np.nonzero(flex > 45)[0]
        if len(bad): out['neck_bend>45_from_rest'] = (bad + r.frames[0]).tolist()
    for s in ('Left', 'Right'):
        fa = P[:, T.map[s + 'Hand']] - P[:, T.map[s + 'ForeArm']]
        hj = T.j(s + 'HandMiddle1')
        if hj is None: continue
        hd = P[:, hj] - P[:, T.map[s + 'Hand']]
        a = ang(fa, hd)
        H = T.H; a0 = ang((H[T.map[s + 'Hand']] - H[T.map[s + 'ForeArm']])[None], (H[hj] - H[T.map[s + 'Hand']])[None])[0]
        bad = np.nonzero(a - a0 > 80)[0]
        if len(bad): out[s + '_wrist>85'] = (bad + r.frames[0]).tolist()
    return out

def held_check(phone, arm, f0, f1, tol_in=0.004, tol_touch=0.012):
    meshes = body_meshes(arm); scn = bpy.context.scene; bad_in, bad_gap = [], []
    W, TH, L = 0.071, 0.0078, 0.147
    for f in range(f0, f1 + 1):
        scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        pts = _eval_points(meshes, dg, step=1)
        Mi = np.linalg.inv(np.array(phone.matrix_world))
        lp = pts @ Mi[:3, :3].T + Mi[:3, 3]
        d = np.maximum.reduce([np.abs(lp[:, 0]) - W / 2, np.abs(lp[:, 1]) - TH / 2, np.abs(lp[:, 2]) - L / 2])
        if d.min() < -tol_in: bad_in.append((f, round(-d.min() * 1000, 1)))
        if d.min() > tol_touch: bad_gap.append((f, round(d.min() * 1000, 1)))
    return {'inside_phone_mm': bad_in, 'not_touching_mm': bad_gap}

def hood_check(arm, parts_hair, hood, f0, f1, skin=None):
    """hair pokes through the hood if a ray from the head centre hits the hood before reaching the hair vertex"""
    scn = bpy.context.scene; bad = []
    for f in range(f0, f1 + 1, 2):
        scn.frame_set(f)
        if hood.hide_render: continue
        dg = bpy.context.evaluated_depsgraph_get(); tree = BVHTree.FromObject(hood, dg)
        Mh = hood.matrix_world; Mhi = Mh.inverted()
        sk = _eval_points([skin], dg, step=1); c = Vector(sk.mean(0)); c.z += 0.03
        n = 0
        for p in _eval_points([parts_hair], dg, step=1):
            d = Vector(p) - c; L = d.length
            if L < 1e-6: continue
            hit, nrm, idx, t = tree.ray_cast(Mhi @ c, (Mhi.to_3x3() @ d).normalized(), 1.0)
            if hit is not None and (Mh @ hit - c).length < L - 0.002: n += 1
        if n: bad.append((f, n))
    return bad

def surface_overlap(arm, objs, f0, f1, step=1):
    """exact test: do any body triangles intersect any triangles of these (thin / open) props?"""
    meshes = body_meshes(arm); scn = bpy.context.scene; out = {}
    for f in range(f0, f1 + 1, step):
        scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        btrees = []
        for m in meshes:
            e = m.evaluated_get(dg); me = e.to_mesh()
            vs = [e.matrix_world @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
            btrees.append((m.name, BVHTree.FromPolygons(vs, ps))); e.to_mesh_clear()
        for o in objs:
            e = o.evaluated_get(dg); me = e.to_mesh()
            vs = [e.matrix_world @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
            t = BVHTree.FromPolygons(vs, ps); e.to_mesh_clear()
            for bn, bt in btrees:
                n = len(bt.overlap(t))
                if n: out.setdefault(f'{o.name} x {bn}', []).append((f, n))
    return out

if __name__ == '__main__':
    name, OUT = sys.argv[-2], sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    S = motion.SCENES[name](samples=4, res=(360, 640))
    f0, f1 = S['frames']; rep = {'scene': name, 'frames': [f0, f1], 'chars': {}}
    for lab, a, r, obs in S['chars']:
        cov = r.frames[1] >= f1
        thin = [o for o in obs if o.name.startswith(('old_bed_frame', 'street_lamp', 'modular_chainlink'))]
        solid = [o for o in obs if o not in thin]
        c = mocap.check(a, r, obstacles=solid, every=1, verbose=False)
        c['thin_props_intersect'] = surface_overlap(a, thin, max(f0, r.frames[0]), min(f1, r.frames[1])) if thin else {}
        c['extra_joints'] = extra_joints(r); c['covers_scene'] = bool(cov)
        rep['chars'][lab] = c
    rep['char_vs_char'] = char_char(S['chars'], f0, f1) if len(S['chars']) > 1 else {}
    rep['held'] = {lab: held_check(ph, a, h0, h1) for lab, ph, a, side, h0, h1 in S['held']}
    # hands (skin mesh of the hands) against head skin / hair / hood: exact triangle test
    a0 = S['chars'][0][1]
    named = {o.data.materials[0].name.split('.')[0]: o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0]
             and any(m.type == 'ARMATURE' and m.object == a0 for m in o.modifiers)}
    hands = named.get('Wolf3D_Body')
    others = [named.get(k) for k in ('Wolf3D_Skin', 'Wolf3D_Hair') if named.get(k)]
    if bpy.data.objects.get('HoodUp'): others.append(bpy.data.objects['HoodUp'])
    if hands:
        bad = {}
        scn = bpy.context.scene
        for f in range(f0, f1 + 1):
            scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            def bt(o):
                e = o.evaluated_get(dg); me = e.to_mesh(); vs = [e.matrix_world @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
                t = BVHTree.FromPolygons(vs, ps); e.to_mesh_clear(); return t
            th = bt(hands)
            for o in others:
                if o.hide_render: continue
                n = len(th.overlap(bt(o)))
                if n: bad.setdefault(o.name, []).append((f, n))
        rep['hands_vs_head'] = bad
    hu = bpy.data.objects.get('HoodUp')
    if hu:
        hair = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('Wolf3D_Hair')]
        skin = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('Wolf3D_Skin')][0]
        rep['hood_hair_pokes'] = hood_check(S['chars'][0][1], hair[0], hu, f0, f1, skin) if hair else 'no hair'
    json.dump(rep, open(f'{OUT}/{name}.json', 'w'), indent=1, default=str)
    print('DONE', name)
