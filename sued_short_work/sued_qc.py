"""Sued Short scripted checks (per frame): feet height above the ground, props resting on surfaces, mesh intersections
(character vs set / props, character vs character), joint rotation limits (knees, elbows, wrists), camera not inside geometry."""
import bpy, math, json, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import reeser_qc as RQ

SET_PREFIX = ('Bench', 'Judge', 'Counsel', 'Gallery', 'Rail', 'Cot', 'Mattress', 'Blanket', 'Pillow', 'Desk', 'Stool', 'Toilet', 'Bar', 'Door',
              'CellDoor', 'Cell', 'Corr', 'Neighbour', 'Facade', 'Hedge', 'Porch', 'Step', 'Lamp', 'SL', 'Payphone', 'Mailbox', 'Sub', 'TV', 'Stolen',
              'Mug', 'Placard', 'Bag', 'FiveMillion', 'Hall', 'Wall', 'House', 'Car', 'Tree', 'Pocket', 'Can', 'Trash')


def char_meshes(objs):
    return [o for o in objs if o.type == 'MESH' and not o.hide_render and len(o.data.vertices) > 300]


def boots(meshes):
    return [o for o in meshes if 'Boots' in o.name] or meshes


def ground_gap(meshes, dg, ignore):
    """lowest foot point vs the surface under it (raycast down, ignoring the character)"""
    lo = None
    for o in meshes:
        V, _ = RQ.world_mesh(o, dg)
        for v in V:
            if lo is None or v.z < lo.z: lo = v
    if lo is None: return None
    hid = [o for o in ignore]
    st = [(o, o.hide_viewport) for o in hid]
    for o in hid: o.hide_viewport = True
    bpy.context.view_layer.update(); dg2 = bpy.context.evaluated_depsgraph_get()
    hit, loc, n, i, ob, M = bpy.context.scene.ray_cast(dg2, lo + Vector((0, 0, 0.3)), Vector((0, 0, -1)))
    for o, v in st: o.hide_viewport = v
    bpy.context.view_layer.update()
    return (lo.z - loc.z) if hit else None


def angle(a, b): return math.degrees(a.angle(b)) if a.length > 1e-9 and b.length > 1e-9 else 0.0


def joints(arm, names):
    """knee / elbow flexion in degrees and bend direction sanity (knees bend backward, elbows forward)"""
    M = arm.matrix_world; pb = arm.pose.bones; out = []
    def hp(n): return M @ pb[names.get(n, n)].head
    def tl(n): return M @ pb[names.get(n, n)].tail
    for s_ in ('L', 'R'):
        try:
            hip, knee, ank = hp(f'thigh.{s_}'), hp(f'shin.{s_}'), hp(f'foot.{s_}')
            toe = tl(f'foot.{s_}')
            flex = 180 - angle(hip - knee, ank - knee)
            fwd = (toe - ank); fwd.z = 0
            # knee must sit in front of the hip-ankle line (toward the toes)
            mid = hip.lerp(ank, 0.5); kdir = (knee - mid); kdir.z = 0
            wrong = flex > 15 and fwd.length > 1e-6 and kdir.length > 0.02 and kdir.normalized().dot(fwd.normalized()) < -0.3
            if flex > 155 or wrong: out.append(('knee', s_, round(flex), bool(wrong)))
            sh, el, wr = hp(f'upper_arm.{s_}'), hp(f'forearm.{s_}'), hp(f'hand.{s_}')
            ef = 180 - angle(sh - el, wr - el)
            if ef > 160: out.append(('elbow', s_, round(ef), False))
            hd = tl(f'hand.{s_}') - wr; fa = wr - el
            wb = angle(fa, hd)
            if wb > 85: out.append(('wrist', s_, round(wb), False))
        except KeyError:
            pass
    return out


def run(info, scene, first, last, out_dir, step=1):
    sc = bpy.context.scene; ob = bpy.data.objects
    chars = []
    if 'rob' in info: chars.append(('Robert', info['rob'][0], info['rob'][1], {}))
    if 'guard' in info: chars.append(('Guard', info['guard'][0], info['guard'][1], {}))
    if 'judge' in info:
        from sued_chars import JUDGE_MAP
        chars.append(('Judge', info['judge'][0], info['judge'][1], JUDGE_MAP))
    char_objs = set()
    for _, a, ms, _ in chars: char_objs.update(ms); char_objs.add(a)
    props = [o for o in info.get('props', []) if o]
    prop_meshes = set()
    for p in props:
        for o in [p] + list(p.children_recursive):
            if o.type == 'MESH': prop_meshes.add(o)
    setm = [o for o in ob if o.type == 'MESH' and o not in char_objs and o not in prop_meshes and o.name.startswith(SET_PREFIX)]
    issues = []; log = []
    for g in range(first, last + 1, step):
        sc.frame_set(g); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        for nm, arm, ms, mp in chars:
            cm = char_meshes(ms)
            # feet
            if nm != 'Judge' or True:
                gap = ground_gap(boots(cm) if nm != 'Judge' else cm, dg, ignore=list(char_objs) + list(prop_meshes))
                if gap is not None and (gap > 0.02 or gap < -0.03): issues.append((g, 'feet_height', nm, round(gap, 3)))
            # joints
            for j in joints(arm, mp): issues.append((g, 'joint', nm) + j)
            # intersections with the set and with props
            body = [o for o in cm if 'Hair' not in o.name][:6]
            for o in body:
                for s_ in setm:
                    if s_.hide_render: continue
                    n_ = RQ.overlap(o, s_, dg)
                    if n_ > 2: issues.append((g, 'intersect', nm, o.name[:14], s_.name, n_))
        # character vs character
        if len(chars) > 1:
            for i in range(len(chars)):
                for k in range(i + 1, len(chars)):
                    for a_ in char_meshes(chars[i][2])[:4]:
                        for b_ in char_meshes(chars[k][2])[:4]:
                            n_ = RQ.overlap(a_, b_, dg)
                            if n_ > 4: issues.append((g, 'char_char', chars[i][0], chars[k][0], n_))
        # props resting (when they are still) every 15 frames
        if g == first or g % 15 == 0:
            for p in props:
                for o in [p] + [c for c in p.children_recursive if c.type == 'MESH']:
                    if o.type != 'MESH' or o.hide_render: continue
                    gap = RQ.lowest_gap(o, dg)
                    if gap is not None: log.append((g, 'rest', o.name, round(gap, 4)))
                    break
        ci = RQ.camera_inside(info['cam'], dg, None)
        if ci: issues.append((g, 'camera_inside_geometry', ci))
    from collections import Counter
    json.dump(dict(scene=scene, frames=[first, last, step], rest=log, issues=issues), open(os.path.join(out_dir, f'qc_{scene}.json'), 'w'), indent=0)
    print('QC', scene, 'issues', len(issues), dict(Counter(i[1] for i in issues)))
