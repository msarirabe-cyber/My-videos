"""Per-shot setup for the TV short (hard cuts -> each shot is its own scene).
Times from Whisper (tv_short/words.json)."""
import bpy, os, sys, math, numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import scene as sc, actor, mocap, props, grip

FPS = 30
# shot boundaries (s): hard cut on the first word of each line
CUTS = [0.0, 1.84, 3.60, 5.54, 7.18, 10.60]
SCREEN = dict(y=-4.305, x0=1.02 + sc.TV_SHIFT_X, x1=2.55 + sc.TV_SHIFT_X, z0=0.84, z1=1.64)
CRACK_UV = (0.47, 0.44)            # crack centre in the crack texture (x, y from top)
HIT = Vector((SCREEN['x0'] + CRACK_UV[0] * (SCREEN['x1'] - SCREEN['x0']), SCREEN['y'],
              SCREEN['z1'] - CRACK_UV[1] * (SCREEN['z1'] - SCREEN['z0'])))
RUG_Z = 0.057 * 0.92


def nframes(i):
    return int(round((CUTS[i + 1] - CUTS[i]) * FPS))


def _palm_R(arm):
    pb = arm.pose.bones['hand.R']; M = arm.matrix_world @ pb.matrix
    return M.translation + (M.to_3x3() @ Vector((0, 1, 0))).normalized() * 0.55 * pb.length * arm.matrix_world.to_scale()[0]


# ---------------------------------------------------------------- shot 1
def shot1():
    d = sc.build()
    seat = 0.36 + RUG_Z + 0.004
    sc.lower_couch(seat)
    arm, meshes, lp = actor.make()
    seq = mocap.Sequence(); seq.add('sit_down_get_up', start=1.95, end=2.55, speed=0.60 / (nframes(0) / FPS))
    res = mocap.apply(arm, seq, at=(1.42, -0.70), heading=0, floor_z=RUG_Z)
    mocap.fix_floor(arm, res)
    relax_hands(arm, res)
    return d, arm, res


def relax_hands(arm, res, deg=(-18, -22, -15)):
    from fingers import curl
    for s, sg in (('R', 1), ('L', -1)):
        fc = {k: tuple(c * sg * (1 + 0.15 * i) for c in deg) for i, k in enumerate(('index', 'middle', 'ring', 'pinky'))}
        fc['thumb'] = tuple(c * sg * 0.5 for c in deg)
        curl(arm, s, fc, frame=res.frames[0])


# ---------------------------------------------------------------- shot 2
SLAP_CLIP = (4.05, 5.80)      # raise 4.45-4.95, forward palm strike lands ~5.05


def slap_seq():
    seq = mocap.Sequence(); seq.add('swat_fly', start=SLAP_CLIP[0], end=SLAP_CLIP[1]); return seq


def slap_contact(arm, res):
    """frame where the palm is furthest forward in the strike (clip ~5.0-5.15 s)"""
    f0 = res.frames[0]
    a = f0 + int((4.95 - SLAP_CLIP[0]) * FPS); b = f0 + int((5.20 - SLAP_CLIP[0]) * FPS)
    best = None
    for f in range(a, b + 1):
        bpy.context.scene.frame_set(f)
        p = _palm_R(arm); h = Vector(res.hips[f - f0]); h.z = p.z
        dist = (p - h).length
        if best is None or dist > best[0]: best = (dist, f, p.copy())
    return best[1], best[2]


def shot2(target=None):
    d = sc.build()
    arm, meshes, lp = actor.make()
    heading = 0.0
    res = mocap.apply(arm, slap_seq(), at=(0, 0), heading=heading, floor_z=sc.FLOOR)
    fix_knees(arm, res)
    fc, pos = slap_contact(arm, res)
    start = Vector(res.hips[0]); start.z = 0
    off = pos - start
    target = target or Vector((sc.TV_X[0] - 0.058, -4.37, 0))     # palm against the TV's left side
    at = (target.x - off.x, target.y - off.y)
    print('slap contact frame', fc, 'palm z', round(pos.z, 2), 'at', at)
    res = mocap.apply(arm, slap_seq(), at=at, heading=heading, floor_z=sc.FLOOR)
    fix_knees(arm, res)
    mocap.fix_floor(arm, res)
    relax_hands(arm, res)
    from fingers import curl
    curl(arm, 'R', {k: (-5, -5, -4) for k in ('index', 'middle', 'ring', 'pinky')} | {'thumb': (-4, -4, -4)}, frame=fc - 4)
    push_hand_out(arm, res, [bpy.data.objects['TV']], passes=5)
    return d, arm, res, fc


# ---------------------------------------------------------------- shot 3
CHOP = [(5.40, 5.62, 0.22), (5.62, 5.98, 0.42), (5.98, 6.08, 0.9)]


def chop_seq(s1=None, n_target=None):
    def mk(sp1):
        seq = mocap.Sequence()
        for i, (a, b, sp) in enumerate(CHOP):
            seq.add('chop_wood', start=a, end=b, speed=(sp1 if (i == 0 and sp1) else sp), blend=0.08 if i else 0.3)
        return seq
    if n_target is None:
        return mk(s1)
    best = None
    for sp1 in np.linspace(0.08, 0.6, 200):
        n = len(mk(sp1).build()[1])
        if best is None or abs(n - n_target) < abs(best[1] - n_target): best = (sp1, n)
    return mk(best[0])


def cock_profile(res):
    n = res.frames[1] - res.frames[0] + 1
    # handle upright at the chest -> cocked back overhead -> stays cocked so the face meets the screen
    key_f = [0, int(0.30 * n), int(0.80 * n), n - 1]
    key_a = [70, 78, 100, 88]
    return lambda f: float(np.interp(f - res.frames[0], key_f, key_a))


def hammer_face(h):
    return h.matrix_world @ Vector((0.0735, 0, 0.300))


def shot3():
    d = sc.build()
    arm, meshes, lp = actor.make()
    heading = 0.0
    res = mocap.apply(arm, chop_seq(n_target=nframes(2)), at=(0, 0), heading=heading, floor_z=sc.FLOOR)
    fix_knees(arm, res)
    h = props.hammer()
    F = list(range(res.frames[0], res.frames[1] + 1))
    grip.solve(arm, h, F, cock_profile(res))
    bpy.context.scene.frame_set(F[-1]); pos = hammer_face(h)
    start = Vector(res.hips[0]); start.z = 0
    off = pos - start
    at = (HIT.x - off.x, HIT.y + 0.004 - off.y)
    # rebuild at the right spot
    for o in list(bpy.data.objects):
        if o.name.startswith('Hammer') or o.name == 'GripL_target': bpy.data.objects.remove(o, do_unlink=True)
    pbf = arm.pose.bones['forearm.L']
    for c in list(pbf.constraints): pbf.constraints.remove(c)
    res = mocap.apply(arm, chop_seq(n_target=nframes(2)), at=at, heading=heading, floor_z=sc.FLOOR)
    fix_knees(arm, res)
    mocap.fix_floor(arm, res)
    h = props.hammer()
    F = list(range(res.frames[0], res.frames[1] + 1))
    grip.solve(arm, h, F, cock_profile(res))
    return d, arm, res, h


# ---------------------------------------------------------------- crack
def crack(c=None):
    c = c or sc.coll('Props')
    W, H = SCREEN['x1'] - SCREEN['x0'], SCREEN['z1'] - SCREEN['z0']
    bpy.ops.mesh.primitive_plane_add(size=1, location=((SCREEN['x0'] + SCREEN['x1']) / 2, SCREEN['y'] + 0.0015, (SCREEN['z0'] + SCREEN['z1']) / 2),
                                     rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object; o.name = 'Crack'; o.scale = (W, H, 1)
    for cc in o.users_collection: cc.objects.unlink(o)
    c.objects.link(o)
    m = bpy.data.materials.new('TV_crack'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(os.path.join(sc.TEX, 'crack_mask.png'), check_existing=True)
    tex.image.colorspace_settings.name = 'Non-Color'
    uv = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1, -1, 1); mp.inputs['Location'].default_value = (0, 1, 0)   # rows from the top
    nt.links.new(uv.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], tex.inputs['Vector'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    gl = nt.nodes.new('ShaderNodeBsdfPrincipled'); gl.inputs['Base Color'].default_value = (0.75, 0.78, 0.82, 1)
    gl.inputs['Roughness'].default_value = 0.25; gl.inputs['Emission Color'].default_value = (0.6, 0.65, 0.75, 1)
    gl.inputs['Emission Strength'].default_value = 0.25
    mix = nt.nodes.new('ShaderNodeMixShader')
    # reveal: only cracks within radius R (animated) of the hit point show
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(mp.outputs['Vector'], sep.inputs['Vector'])
    dx = nt.nodes.new('ShaderNodeMath'); dx.operation = 'SUBTRACT'; dx.inputs[1].default_value = CRACK_UV[0]
    dy = nt.nodes.new('ShaderNodeMath'); dy.operation = 'SUBTRACT'; dy.inputs[1].default_value = CRACK_UV[1]
    nt.links.new(sep.outputs['X'], dx.inputs[0]); nt.links.new(sep.outputs['Y'], dy.inputs[0])
    sx = nt.nodes.new('ShaderNodeMath'); sx.operation = 'MULTIPLY'; sx.inputs[1].default_value = W / H
    nt.links.new(dx.outputs[0], sx.inputs[0])
    cmb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(sx.outputs[0], cmb.inputs['X']); nt.links.new(dy.outputs[0], cmb.inputs['Y'])
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(cmb.outputs[0], ln.inputs[0])
    rad = nt.nodes.new('ShaderNodeValue'); rad.name = 'CrackRadius'; rad.outputs[0].default_value = 5.0
    cmp = nt.nodes.new('ShaderNodeMath'); cmp.operation = 'LESS_THAN'
    nt.links.new(ln.outputs['Value'], cmp.inputs[0]); nt.links.new(rad.outputs[0], cmp.inputs[1])
    mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'
    nt.links.new(tex.outputs['Color'], mm.inputs[0]); nt.links.new(cmp.outputs[0], mm.inputs[1])
    nt.links.new(mm.outputs[0], mix.inputs['Fac']); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    o.data.materials.append(m)
    return o, m


def fix_knees(arm, res, min_flex=4.0):
    """some CMU takes (79_88) stand with knees locked ~25 deg backwards. Re-solve every leg
    whose knee bends backwards: raise the hips just enough (smoothly) for a nearly straight
    leg, then 2-bone IK to the SAME ankle positions with the knee pointing forward."""
    T = res.T; M = res.M.copy(); hips = res.hips.copy()
    P = mocap.target_fk(T, M, hips)
    F = len(M)
    fwd = np.cross(P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']], [0, 0, 1.0]); fwd[:, 2] = 0
    fwd /= np.linalg.norm(fwd, axis=-1, keepdims=True) + 1e-9
    side_ax = np.cross(fwd, [0, 0, 1.0])
    raise_ = np.zeros(F)
    legs = {}
    for s in ('Left', 'Right'):
        iu, il, ia = T.map[s + 'UpLeg'], T.map[s + 'Leg'], T.map[s + 'Foot']
        hp, kn, an = P[:, iu], P[:, il], P[:, ia]
        a = np.linalg.norm(kn - hp, axis=-1); b = np.linalg.norm(an - kn, axis=-1)
        u, v = kn - hp, an - kn
        ang = np.degrees(np.arcsin(np.clip(-(np.cross(u, v) * side_ax).sum(-1) / (a * b + 1e-9), -1, 1)))
        bad = ang < min_flex
        d = np.linalg.norm(an - hp, axis=-1)
        want = np.sqrt(a * a + b * b + 2 * a * b * np.cos(np.radians(min_flex + 2)))
        need = np.where(bad, np.maximum(0, want - d), 0)
        vert = np.clip((hp - an)[:, 2] / (d + 1e-9), 0.5, 1.0)
        raise_ = np.maximum(raise_, need * vert)
        legs[s] = (bad, an.copy())
    if not any(l[0].any() for l in legs.values()):
        return 0.0
    k = 6
    pad = np.concatenate([np.full(k, raise_[0]), raise_, np.full(k, raise_[-1])])
    raise_ = mocap.smooth(np.max([pad[i:i + F] for i in range(2 * k + 1)], axis=0), 2.0)
    hips[:, 2] += raise_
    P = mocap.target_fk(T, M, hips)
    for s in ('Left', 'Right'):
        bad, an_t = legs[s]
        iu, il, ia = T.map[s + 'UpLeg'], T.map[s + 'Leg'], T.map[s + 'Foot']
        hp, kn, an = P[:, iu], P[:, il], P[:, ia]
        pole = (hp + an_t) / 2 + fwd * 1.0
        new_knee, new_ank = mocap.two_bone_ik(hp, kn, an, an_t, pole)
        R1 = mocap.swing(kn - hp, new_knee - hp)
        kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp)
        an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
        R2 = mocap.swing(an1 - kn1, new_ank - kn1)
        M[:, iu] = R1 @ M[:, iu]
        M[:, il] = R2 @ R1 @ M[:, il]
    res.M, res.hips = M, hips
    mocap.write_action(T, M, hips, res.frames[0], res.action.name)
    return float(raise_.max())


def push_hand_out(arm, res, obstacles, side='R', margin=0.003, passes=3):
    """hand/finger verts that sink into an obstacle: move the wrist out along the
    surface normal with arm IK (eased over neighbouring frames)"""
    from mathutils.bvhtree import BVHTree
    lp = [o for o in mocap.body_meshes(arm) if o.name.startswith('LP')][0]
    names = {g.index: g.name for g in lp.vertex_groups}
    fing = ('index', 'middle', 'ring', 'pinky', 'thumb')
    sel = []
    for v in lp.data.vertices:
        w = sum(g.weight for g in v.groups if names[g.group] == f'hand.{side}' or
                (names[g.group].endswith('.' + side) and names[g.group].startswith(fing)))
        if w > 0.5: sel.append(v.index)
    sel = np.array(sel)
    T = res.T; S = 'Right' if side == 'R' else 'Left'
    for _ in range(passes):
        dg = bpy.context.evaluated_depsgraph_get()
        trees = [(o, BVHTree.FromObject(o, dg)) for o in obstacles]
        F = len(res.M); push = np.zeros((F, 3)); any_ = False
        for k in range(F):
            bpy.context.scene.frame_set(res.frames[0] + k)
            dg = bpy.context.evaluated_depsgraph_get()
            e = lp.evaluated_get(dg); me = e.to_mesh()
            co = np.array([tuple(e.matrix_world @ me.vertices[i].co) for i in sel]); e.to_mesh_clear()
            best = np.zeros(3)
            for o, tr in trees:
                mi = o.matrix_world.inverted(); sc_ = o.matrix_world.to_scale()[0]
                for p in co:
                    lp_ = mi @ Vector(p)
                    loc, nrm, _, dist = tr.find_nearest(lp_)
                    if loc is None or dist * sc_ > 0.08: continue
                    if (lp_ - loc).dot(nrm) < 0:
                        n_w = (o.matrix_world.to_3x3() @ nrm).normalized()
                        d = dist * sc_ + margin
                        if d > np.linalg.norm(best): best = np.array(n_w) * d
            push[k] = best
            if np.linalg.norm(best) > 1e-4: any_ = True
        if not any_: return
        # ease in/out: spread each push to +-3 frames
        sm = np.zeros_like(push)
        for k in range(F):
            for j in range(-3, 4):
                if 0 <= k + j < F:
                    w = (1 - abs(j) / 4)
                    cand = push[k + j] * w
                    if np.linalg.norm(cand) > np.linalg.norm(sm[k]): sm[k] = cand
        P = mocap.target_fk(T, res.M, res.hips)
        wr = P[:, T.map[S + 'Hand']]
        res.M = mocap.arm_ik(T, res.M, res.hips, S, wr + sm, P)
        mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name)



def animate_crack(m, f0, f1, rmax=1.6):
    """crack spreads from the hit point between frames f0..f1 (fast start, soft end)"""
    v = m.node_tree.nodes['CrackRadius'].outputs[0]
    for f in range(f0 - 1, f1 + 1):
        t = min(1, max(0, (f - f0) / max(1, f1 - f0)))
        v.default_value = 0.0 if f < f0 else rmax * (1 - (1 - t) ** 3) + 0.02
        v.keyframe_insert('default_value', frame=f)


def sparks(f_start, n=14, seed=5, c=None):
    """small glowing sparks thrown from the crack, falling under gravity (keyed, no blur)"""
    import random
    c = c or sc.coll('FX'); r = random.Random(seed)
    m = bpy.data.materials.new('Spark'); m.use_nodes = True; nt = m.node_tree
    for nd in list(nt.nodes): nt.nodes.remove(nd)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.72, 0.35, 1); em.inputs['Strength'].default_value = 40
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs['Surface'])
    objs = []
    for i in range(n):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0028, segments=8, ring_count=6)
        o = bpy.context.object; o.name = f'Spark{i}'; o.data.materials.append(m)
        for cc in o.users_collection: cc.objects.unlink(o)
        c.objects.link(o)
        p = HIT + Vector((r.uniform(-0.05, 0.05), 0.01, r.uniform(-0.04, 0.04)))
        v = Vector((r.uniform(-0.9, 0.9), r.uniform(0.4, 1.4), r.uniform(-0.2, 1.2)))
        s0 = f_start + r.randint(0, 22); life = r.randint(7, 16)
        o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=s0 - 1)
        for k in range(life + 1):
            t = k / FPS
            o.location = p + v * t + Vector((0, 0, -4.9 * t * t))
            o.keyframe_insert('location', frame=s0 + k)
            sz = 1.0 - 0.6 * k / life
            vel = v + Vector((0, 0, -9.8 * t))
            # a short streak along the travel direction (the spark's real glow trail, not blur)
            o.rotation_euler = vel.to_track_quat('Z', 'Y').to_euler(); o.keyframe_insert('rotation_euler', frame=s0 + k)
            o.scale = (sz, sz, sz * 2.8); o.keyframe_insert('scale', frame=s0 + k)
        o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=s0 + life + 1)
        objs.append(o)
    return objs


def smoke(f_start, f_end, c=None):
    """a thin grey wisp rising from the crack: a few soft transparent sheets that drift up and fade"""
    c = c or sc.coll('FX')
    objs = []
    for i in range(3):
        m = bpy.data.materials.new(f'Smoke{i}'); m.use_nodes = True; nt = m.node_tree; m.blend_method = 'BLEND'
        for nd in list(nt.nodes): nt.nodes.remove(nd)
        tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 6; nz.inputs['Distortion'].default_value = 1.5
        mp = nt.nodes.new('ShaderNodeMapping'); nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
        gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
        mp2 = nt.nodes.new('ShaderNodeMapping'); mp2.inputs['Location'].default_value = (-0.5, -0.5, 0); mp2.inputs['Scale'].default_value = (2, 2, 2)
        nt.links.new(tc.outputs['Generated'], mp2.inputs['Vector']); nt.links.new(mp2.outputs['Vector'], gr.inputs['Vector'])
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
        nt.links.new(nz.outputs['Fac'], mul.inputs[0]); nt.links.new(gr.outputs['Fac'], mul.inputs[1])
        a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; a.name = 'Alpha'; a.inputs[1].default_value = 0.0
        nt.links.new(mul.outputs[0], a.inputs[0])
        rmp = nt.nodes.new('ShaderNodeMapRange'); rmp.inputs['From Min'].default_value = 0.15; rmp.inputs['From Max'].default_value = 0.6
        nt.links.new(a.outputs[0], rmp.inputs['Value'])
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); df = nt.nodes.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (0.55, 0.55, 0.56, 1)
        mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(rmp.outputs['Result'], mx.inputs['Fac'])
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(df.outputs[0], mx.inputs[2])
        out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(mx.outputs[0], out.inputs['Surface'])
        bpy.ops.mesh.primitive_plane_add(size=1, rotation=(math.pi / 2, 0, math.radians(-8 + 9 * i)))
        o = bpy.context.object; o.name = f'Smoke{i}'; o.data.materials.append(m)
        for cc in o.users_collection: cc.objects.unlink(o)
        c.objects.link(o)
        base = HIT + Vector((0.01 * i, 0.03 + 0.012 * i, 0.06))
        av = a.inputs[1]
        for f in range(f_start - 1, f_end + 1):
            t = max(0, f - f_start) / FPS
            o.location = base + Vector((0.03 * math.sin(t * 1.7 + i), 0.02 * t, 0.05 + 0.12 * t))
            sx = 0.07 + 0.05 * t; o.scale = (sx, sx * 1.8, 1)
            o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
            mp.inputs['Location'].default_value = (0.1 * i, -0.25 * t, 0); mp.inputs['Location'].keyframe_insert('default_value', frame=f)
            fade_in = min(1, max(0, (f - f_start - 3 * i) / 10)); fade_out = min(1, max(0, (f_end - f) / 15))
            av.default_value = 0.9 * fade_in * fade_out * (0.75 if i else 1.0); av.keyframe_insert('default_value', frame=f)
        objs.append(o)
    return objs
