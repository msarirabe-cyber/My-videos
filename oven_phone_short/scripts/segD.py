"""Segment D - oven, explosion, fire, ending (global frames 291-516, beats 7-9).
He turns from the island to the oven behind him, bends, his right hand pulls the door down by the handle,
his left hand sets the phone on the rack, the right hand lifts the door shut; elements glow, heat shimmer.
At "exploded" (418): white flash, the door bursts open, sparks, the scorched phone tumbles out onto the floor;
he jumps back (surprised clip, shock face). Flames + smoke spread over the back counters and cabinets;
camera cranes up to a high tilted view, then pulls back slowly.
    python segD.py [--save out.blend]"""
from common import *
import cast, grip, motion
import oven as OV
from world_bits import apt_basics, BACK_TOP

F0, F_END = 291, 516
EXPL = 418                        # "exploded" 13.90 s
HIPS0 = (3.33, 1.40)
RACK_XY = (3.33, 2.13)
HANDLE = Vector((3.33, 2.02, 0.608))


def door_keys(ov):
    """door angle schedule (deg): opened by the right hand, shut by it, burst open by the blast"""
    K = [(F0, 0), (D_OPEN0, 0), (D_OPEN1, 84), (D_CLOSE0, 84), (D_CLOSE1, 0), (EXPL, 0),
         (EXPL + 2, 70), (EXPL + 4, 96), (EXPL + 7, 86), (EXPL + 10, 91), (EXPL + 14, 89), (F_END, 89)]
    for f, a in K:
        OV.door_angle(ov, a, f)
    fcs = ov['hinge'].animation_data.action.fcurves
    for fc in fcs:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
        fc.update()


# hand / door timing (global frames) - set from the clip marks (bend reaches its low point ~342)
R_IN0, R_IN1 = 326, 338          # right hand travels to the handle
D_OPEN0, D_OPEN1 = 338, 350      # door pulled down
R_OUT0, R_OUT1 = 350, 357        # right hand lets go
L_IN0, L_IN1 = 344, 357          # left hand carries the phone into the oven
PLACE = 357                      # phone rests on the rack
L_OUT0, L_OUT1 = 359, 368
R2_IN0, R2_IN1 = 358, 366        # right hand back on the handle
D_CLOSE0, D_CLOSE1 = 366, 377    # door lifted shut
R2_OUT0, R2_OUT1 = 377, 385
OVEN_ON = 379


def build(res_xy=(720, 1280), samples=16):
    su.clear(); render_setup(res_xy, samples)
    scn = bpy.context.scene; scn.frame_start, scn.frame_end = F0, F_END
    scn.cycles.volume_step_rate = 4.0; scn.cycles.volume_max_steps = 48
    load_apartment()
    W = apt_basics()
    ov = OV.load_oven(); OV.cut_counter(ov)
    door_keys(ov)

    # ---- light: warm interior night + rim from behind him (the oven side) + cool fill from the window side
    area('KitRim', (2.4, 2.45, 2.05), (math.radians(-55), 0, math.radians(210)), 0.7, 90, (1.0, 0.84, 0.66))
    area('KitFill', (3.3, -0.4, 1.9), (math.radians(60), 0, 0), 1.2, 55, (0.78, 0.86, 1.0))

    # ---- character + mocap (all body motion from clips)
    rig = cast.load('idiot_home')
    body = bpy.data.objects['Idiot']
    seq = mocap.Sequence(30)
    seq.add('look_at_device', start=3.0, end=3.3)                 # hand-off pose (C ends here)
    seq.add('walk', start=3.0, end=4.0, blend=0.3)                # 180 deg turn to the oven
    seq.add('place_object', start=2.45, end=3.3, blend=0.4, hold=0.9)   # bend, reach low (held while the hands work)
    seq.add('place_object', start=3.3, end=3.9, blend=0.15)       # straighten up
    seq.add('idle_standing', start=0.0, end=1.5, blend=0.4)
    seq.add('surprised', start=4.0, end=4.9, blend=0.3)          # startled jump back, hands up
    seq.add('walk', start=0.6, end=2.05, blend=0.45, turn=WALK_TURN, speed=0.95)   # walks away out of the aisle
    seq.add('idle_standing', start=1.0, end=4.0, blend=0.45)
    res = cast.mocap_apply(rig, seq, start_frame=F0, at=HIPS0, heading=0)
    print('MARKS', [(F0 + a, F0 + b) for a, b in res.info['marks']])
    n = len(res.hips)
    # face the oven squarely after the turn (the clip turn is ~150 deg + the bend clip's own heading)
    motion.yaw_fix(res, 300, 330, YAW, start_frame=F0)
    # shallower bend (QA: head went into the oven): blend toward his upright pose after the turn by ~45%
    iref = 322 - F0
    wb = 0.40 * motion.ramp(n, 316, 328, 368, 382, F0)
    res.M = mocap.slerp_mats(res.M, np.broadcast_to(res.M[iref], res.M.shape), np.broadcast_to(wb[:, None], res.M.shape[:2]))
    res.hips = res.hips.copy(); res.hips[:, 2] += (res.hips[iref, 2] - res.hips[:, 2]) * wb
    motion.warp(res, [(F0, HIPS0), (300, HIPS0), (322, (3.33, 1.08)), (342, (3.33, 1.05)), (366, (3.33, 1.06)), (385, (3.33, 1.30)),
                      (408, (3.33, 1.32)), (418, (3.33, 1.26)), (428, (3.30, 1.40)), (440, (2.37, 1.42)), (452, (1.57, 1.32))], start_frame=F0)
    cast.rewrite(rig, res)

    # ---- handle path (door keyed) and its rotation
    door = ov['door']
    scn.frame_set(F0); bpy.context.view_layer.update()
    D0 = door.matrix_world.copy()
    h_loc = D0.inverted() @ HANDLE
    R0 = D0.to_3x3().normalized()
    hp, hR = {}, {}
    for f in range(F0, F_END + 1):
        scn.frame_set(f)
        hp[f] = door.matrix_world @ h_loc
        hR[f] = door.matrix_world.to_3x3().normalized() @ R0.inverted()

    fr = np.arange(n) + F0
    # right hand: overhand grip on the bar (palm toward the door, fingers down over it)
    wr = np.zeros((n, 3))
    for i, f in enumerate(fr):
        f2 = min(max(f, F0), F_END)
        wr[i] = hp[f2] + hR[f2] @ Vector((0.0, -0.035, 0.075))
    wR = motion.ramp(n, R_IN0, R_IN1, R_OUT0, R_OUT1, F0) + motion.ramp(n, R2_IN0, R2_IN1, R2_OUT0, R2_OUT1, F0)
    motion.reach(res, 'Right', wr, np.clip(wR, 0, 1))
    # left hand: carries the phone onto the front of the rack
    tgtL = np.tile(np.array((RACK_XY[0] + 0.02, RACK_XY[1] - 0.075, ov['rack_z'] + 0.05)), (n, 1))
    wL = motion.ramp(n, L_IN0, L_IN1, L_OUT0, L_OUT1, F0)
    M_keep = res.M.copy()
    for it in range(3):
        res.M = M_keep.copy()
        motion.reach(res, 'Left', tgtL, wL)
        cast.rewrite(rig, res)
        scn.frame_set(PLACE)
        p, x, y = palm_point(rig, 'Left', body, along=0.072)
        c = p + x * 0.0015 - y * 0.01                     # phone origin on the palm (as held_matrix)
        d = np.array(Vector((RACK_XY[0], RACK_XY[1], ov['rack_z'] + 0.009)) - c)
        print('LEFT place error', it, np.round(d, 3))
        if np.linalg.norm(d) < 0.015:
            break
        tgtL = tgtL + d
    cast.smooth_action(rig, sigma=1.4)
    local_smooth(rig.animation_data.action, 398, 424, 3.0, prefix='pose.bones')     # QA: left-foot pop 407-412

    # hand orientations while in contact
    frames = list(range(F0, F_END + 1))
    wRf = [float(np.clip(wR[f - F0], 0, 1)) for f in frames]
    motion.hand_pose(rig, 'Right', frames, lambda f: hR[f] @ Vector((0, 0.25, -1.0)), lambda f: hR[f] @ Vector((0, 1, 0)), wRf)
    wLf = [float(wL[f - F0]) for f in frames]
    motion.hand_pose(rig, 'Left', frames, lambda f: Vector((0, 1.0, -0.35)), lambda f: Vector((0, 0.15, -1)), wLf)

    # ---- phone in the left hand (as in segA/C), then on the rack
    phone = build_phone('Phone')
    def held_matrix(f):
        scn.frame_set(f)
        p, x, y = palm_point(rig, 'Left', body, along=0.072)
        z = -x
        X = y.cross(z).normalized()
        R = Matrix((X, y, z)).transposed().to_4x4()
        R.translation = p + x * 0.0015 - y * 0.01
        return R
    phone.matrix_world = held_matrix(F0); bpy.context.view_layer.update()
    pobjs = [c for c in phone.children if c.type == 'MESH']
    grip.autogrip(rig, 'Left', pobjs, frame=F0)
    grip.key_hand_pose(rig, 'Left', [F0, PLACE - 1], F0)
    Hrel = held_matrix(PLACE)
    q = Hrel.to_quaternion()
    yv = (Hrel.to_3x3() @ Vector((0, 1, 0))); yv.z = 0; yv.normalize()
    zdown = (Hrel.to_3x3() @ Vector((0, 0, 1))).z < 0
    zv = Vector((0, 0, -1 if zdown else 1))
    xv = yv.cross(zv).normalized()
    Rr = Matrix((xv, yv, zv)).transposed().to_4x4()
    Rr.translation = Vector((RACK_XY[0], RACK_XY[1], ov['rack_z'] + (0.009 if zdown else 0.0005)))
    print('PHONE hand->rack gap', (Hrel.translation - Rr.translation).length)
    for f in range(F0, PLACE - 3):
        key_world(phone, f, held_matrix(f))
    for f in range(PLACE - 3, PLACE + 1):
        u = ease((f - (PLACE - 4)) / 4)
        Hf = held_matrix(f)
        key_world(phone, f, Matrix.LocRotScale(Hf.translation.lerp(Rr.translation, u),
                                              Hf.to_quaternion().slerp(Rr.to_quaternion(), u), None))
    key_world(phone, EXPL - 1, Rr)
    key_vis([phone] + pobjs, [(F0, EXPL - 1)], F0, F_END)
    # fingers open as he lets go, relaxed afterwards
    for f in (PLACE + 2,):
        for pb in rig.pose.bones:
            if pb.name.startswith('LeftHand') and pb.name[-1] in '123':
                pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(8))
                pb.keyframe_insert('rotation_quaternion', frame=f, group='grip')
    # right hand: grip the bar while pulling / lifting
    for (a, b) in ((D_OPEN0, D_OPEN1), (D_CLOSE0, D_CLOSE1)):
        scn.frame_set(a); bpy.context.view_layer.update()
        grip.autogrip(rig, 'Right', [door], frame=a)
        grip.key_hand_pose(rig, 'Right', [a, b], a)
        for f in (a - 5, b + 5):
            for pb in rig.pose.bones:
                if pb.name.startswith('RightHand') and pb.name[-1] in '123':
                    k = int(pb.name[-1]); base = pose_cast_relax(pb.name)
                    pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(base))
                    pb.keyframe_insert('rotation_quaternion', frame=f, group='grip')
    for fc in rig.animation_data.action.fcurves:
        fc.update()
    S = dict(rig=rig, res=res, phone=phone, body=body, ov=ov, Rr=Rr)
    oven_fx(S)
    blast(S)
    fire(S)
    return S


def local_smooth(act, f0, f1, sigma, prefix=''):
    """gaussian-smooth dense per-frame curves only inside [f0, f1], feathered so frames outside stay identical"""
    from scipy.ndimage import gaussian_filter1d
    for fc in act.fcurves:
        if not fc.data_path.startswith(prefix) or len(fc.keyframe_points) < 20:
            continue
        kp = fc.keyframe_points
        co = np.empty(len(kp) * 2); kp.foreach_get('co', co); co = co.reshape(-1, 2)
        if np.max(np.diff(co[:, 0])) > 1.01:
            continue
        sm = gaussian_filter1d(co[:, 1], sigma, mode='nearest')
        fr = co[:, 0]
        w = np.clip(np.minimum(fr - f0, f1 - fr) / 6.0, 0, 1)
        co[:, 1] = co[:, 1] + (sm - co[:, 1]) * w
        kp.foreach_set('co', co.ravel()); fc.update()


def pose_cast_relax(bn):
    import pose_cast
    for Fn, angs in pose_cast.RELAX.items():
        if Fn in bn:
            return angs[int(bn[-1]) - 1]
    return 10


# --------------------------------------------------------------------------------------------- materials
def emis(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0])
    return m, e


def flame_mat(name, seed):
    """cartoon flame sheet: teardrop mask (Generated coords) eaten by rising noise; yellow core -> orange -> red tips"""
    m = bpy.data.materials.new(name); m.use_nodes = True; m.blend_method = 'HASHED'
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sep.inputs[0])
    # width falloff 1-|2x-1|^1.5 and height falloff (1-z)
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; mx.inputs[1].default_value = 2; mx.inputs[2].default_value = -1
    L(sep.outputs[0], mx.inputs[0])
    ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L(mx.outputs[0], ab.inputs[0])
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6; L(ab.outputs[0], pw.inputs[0])
    wd = nt.nodes.new('ShaderNodeMath'); wd.operation = 'SUBTRACT'; wd.inputs[0].default_value = 1; L(pw.outputs[0], wd.inputs[1])
    hz = nt.nodes.new('ShaderNodeMath'); hz.operation = 'SUBTRACT'; hz.inputs[0].default_value = 1.05; L(sep.outputs[2], hz.inputs[1])
    sh = nt.nodes.new('ShaderNodeMath'); sh.operation = 'MULTIPLY'; L(wd.outputs[0], sh.inputs[0]); L(hz.outputs[0], sh.inputs[1])
    # rising noise (W animated, Z offset animated)
    mp = nt.nodes.new('ShaderNodeMapping'); L(tc.outputs['Generated'], mp.inputs[0])
    mp.inputs['Scale'].default_value = (2.2, 2.2, 1.3)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = 2.6; nz.inputs['Detail'].default_value = 3; nz.inputs['Roughness'].default_value = 0.5
    L(mp.outputs[0], nz.inputs['Vector'])
    for f in (1, 600):
        mp.inputs['Location'].default_value = (seed * 1.7, seed * 0.9, -0.055 * f)
        mp.inputs['Location'].keyframe_insert('default_value', frame=f)
        nz.inputs['W'].default_value = seed + 0.03 * f
        nz.inputs['W'].keyframe_insert('default_value', frame=f)
    for fc in m.node_tree.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    v = nt.nodes.new('ShaderNodeMath'); v.operation = 'MULTIPLY_ADD'; v.inputs[1].default_value = 1.25
    L(sh.outputs[0], v.inputs[0]); L(nz.outputs['Fac'], v.inputs[2])
    v2 = nt.nodes.new('ShaderNodeMath'); v2.operation = 'SUBTRACT'; v2.inputs[1].default_value = 0.95; L(v.outputs[0], v2.inputs[0])
    al = nt.nodes.new('ShaderNodeMapRange'); al.inputs['From Min'].default_value = 0.0; al.inputs['From Max'].default_value = 0.06
    L(v2.outputs[0], al.inputs['Value'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); L(v2.outputs[0], cr.inputs[0])
    els = cr.color_ramp.elements
    els[0].position = 0.0; els[0].color = (0.85, 0.10, 0.005, 1)
    els[1].position = 0.6; els[1].color = (1.0, 0.72, 0.18, 1)
    e2 = els.new(0.22); e2.color = (1.0, 0.36, 0.015, 1)
    em = nt.nodes.new('ShaderNodeEmission'); L(cr.outputs[0], em.inputs[0]); em.inputs[1].default_value = 1.7
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader'); L(al.outputs[0], mix.inputs[0]); L(tr.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs[0])
    return m


def smoke_mat(name, seed, dens):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); L(tc.outputs['Generated'], mp.inputs[0]); mp.inputs['Scale'].default_value = (2.5, 2.5, 2.0)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 4.5; nz.inputs['Detail'].default_value = 3
    L(mp.outputs[0], nz.inputs['Vector'])
    for f in (1, 600):
        mp.inputs['Location'].default_value = (seed, seed * 0.5, -0.012 * f); mp.inputs['Location'].keyframe_insert('default_value', frame=f)
        nz.inputs['W'].default_value = seed + 0.01 * f; nz.inputs['W'].keyframe_insert('default_value', frame=f)
    for fc in m.node_tree.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    # soft edges: spherical falloff from the box centre
    sub = nt.nodes.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    L(tc.outputs['Generated'], sub.inputs[0])
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L(sub.outputs[0], ln.inputs[0])
    fo = nt.nodes.new('ShaderNodeMapRange'); fo.inputs['From Min'].default_value = 0.5; fo.inputs['From Max'].default_value = 0.2
    L(ln.outputs['Value'], fo.inputs['Value'])
    cut = nt.nodes.new('ShaderNodeMapRange'); cut.inputs['From Min'].default_value = 0.45; cut.inputs['From Max'].default_value = 0.62
    L(nz.outputs['Fac'], cut.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L(fo.outputs['Result'], mul.inputs[0]); L(cut.outputs['Result'], mul.inputs[1])
    dn = nt.nodes.new('ShaderNodeMath'); dn.operation = 'MULTIPLY'; L(mul.outputs[0], dn.inputs[0])
    vol = nt.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Color'].default_value = (0.03, 0.028, 0.026, 1)
    L(dn.outputs[0], vol.inputs['Density'])
    L(vol.outputs[0], out.inputs['Volume'])
    return m, dn


def key_val(sock, pts):
    for f, v in pts:
        sock.default_value = v; sock.keyframe_insert('default_value', frame=f)


# --------------------------------------------------------------------------------------------- oven on
def oven_fx(S):
    ov = S['ov']; root = ov['root']
    s = ov['s']
    em, eN = emis('element_glow', (1.0, 0.32, 0.04), 0.0)
    key_val(eN.inputs[1], [(OVEN_ON, 0.0), (OVEN_ON + 12, 6.0), (EXPL - 14, 6.0), (EXPL - 1, 11.0)])
    rod_m = pmat('element_metal', (0.05, 0.05, 0.05), 0.4, 1.0)
    for zi, z in enumerate((0.555, 0.305)):
        for k, y in enumerate((2.20, 2.34, 2.48)):
            r = cyl(f'Element{zi}{k}', 0.0045, 0.42, (3.33, y, z), em, None, 12, rot=(0, math.pi / 2, 0))
    lamp = point('OvenLamp', (3.33, 2.35, 0.53), 0.0, (1.0, 0.62, 0.32), 0.03)
    lamp.data.energy = 0; lamp.data.keyframe_insert('energy', frame=OVEN_ON - 1)
    lamp.data.energy = 9; lamp.data.keyframe_insert('energy', frame=OVEN_ON + 2)
    lamp.data.energy = 14; lamp.data.keyframe_insert('energy', frame=EXPL - 12)
    lamp.data.energy = 26; lamp.data.keyframe_insert('energy', frame=EXPL - 1)
    lamp.data.energy = 0; lamp.data.keyframe_insert('energy', frame=EXPL + 6)
    # heat shimmer in front of the window (refractive wobble, colourless)
    sh = bpy.data.meshes.new('shimmer'); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5); bm.to_mesh(sh); bm.free()
    so = bpy.data.objects.new('HeatShimmer', sh); link(so)
    so.location = (3.33, 2.012, 0.435); so.rotation_euler = (math.pi / 2, 0, 0); so.scale = (0.52, 0.30, 1)
    m = bpy.data.materials.new('shimmer'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    gl = nt.nodes.new('ShaderNodeBsdfRefraction'); gl.inputs['IOR'].default_value = 1.012; gl.inputs['Roughness'].default_value = 0.0
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = 14; L(tc.outputs['Object'], nz.inputs['Vector'])
    for f in (1, 600):
        nz.inputs['W'].default_value = 0.06 * f; nz.inputs['W'].keyframe_insert('default_value', frame=f)
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.0; L(nz.outputs['Fac'], bp.inputs['Height'])
    key_val(bp.inputs['Strength'], [(OVEN_ON + 4, 0.0), (OVEN_ON + 20, 0.35), (EXPL - 1, 0.5)])
    L(bp.outputs[0], gl.inputs['Normal'])
    mix = nt.nodes.new('ShaderNodeMixShader'); mix.inputs[0].default_value = 0.7
    L(tr.outputs[0], mix.inputs[1]); L(gl.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs[0])
    so.data.materials.append(m)
    so.visible_shadow = False
    key_vis([so], [(OVEN_ON + 4, EXPL - 1)], F0, F_END)


# --------------------------------------------------------------------------------------------- explosion
def spark_burst(name, f0, origin, n, rng):
    m, e = emis('spark', (1.0, 0.72, 0.30), 30.0)
    out = []
    for i in range(n):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=6, v_segments=4, radius=0.006)
        for v in bm.verts: v.co.y *= 3.0
        o = mesh_obj(f'{name}{i}', bm, m); o.visible_shadow = False
        a = rng.uniform(-1.2, 1.2); el = rng.uniform(-0.2, 0.9); sp = rng.uniform(2.0, 4.0)
        vel = Vector((math.sin(a) * sp * 0.8, -math.cos(a) * sp * 0.9, el * sp))
        life = int(rng.uniform(9, 17))
        o.hide_render = True; o.keyframe_insert('hide_render', frame=F0)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=f0)
        for k in range(life + 1):
            t = k / FPS
            p = origin + vel * t + Vector((0, 0, -4.9 * t * t))
            if p.z < 0.01: p.z = 0.01
            vv = vel + Vector((0, 0, -9.8 * t))
            o.location = p; o.rotation_euler = vv.to_track_quat('Y', 'Z').to_euler()
            o.keyframe_insert('location', frame=f0 + k); o.keyframe_insert('rotation_euler', frame=f0 + k)
            sc = 1.0 - 0.6 * k / life
            o.scale = (sc, sc, sc); o.keyframe_insert('scale', frame=f0 + k)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=f0 + life + 1)
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT' if fc.data_path == 'hide_render' else 'LINEAR'
        out.append(o)
    return out


def puff(name, center, size, f0, f1, dens, seed, rise=0.0):
    """a soft smoke volume that fades in f0->f1 (and rises by `rise` metres up to F_END)"""
    o = rbox(name, size, center, 0.0)
    m, dn = smoke_mat(name + '_m', seed, dens)
    o.data.materials.clear(); o.data.materials.append(m)
    key_val(dn.inputs[1], [(f0, 0.0), (f1, dens)])
    if rise:
        o.keyframe_insert('location', frame=f0)
        o.location.z += rise; o.keyframe_insert('location', frame=F_END)
    o.visible_shadow = False
    return o


def blast(S):
    ov = S['ov']; rng = np.random.default_rng(7)
    scn = bpy.context.scene
    origin = Vector((3.33, 2.05, 0.45))
    # flash: a big white burst light + a white sheet over the lens (3 frames)
    fl = point('BlastLight', (3.33, 1.95, 0.55), 0.0, (1.0, 0.93, 0.82), 0.3)
    for f, e in ((EXPL - 1, 0), (EXPL, 9000), (EXPL + 2, 3500), (EXPL + 5, 600), (EXPL + 9, 0)):
        fl.data.energy = e; fl.data.keyframe_insert('energy', frame=f)
    S['flash_frames'] = (EXPL, EXPL + 2)
    # sparks out of the door
    spark_burst('Spark', EXPL, origin, 34, rng)
    # the scorched phone tumbles out and lands on the floor beside the door, smoking
    sp = build_phone('PhoneBurnt', scorched=True)
    Rr = S['Rr']
    p0 = Rr.translation.copy() + Vector((0, 0, 0.01)); v0 = Vector((1.25, -1.05, 1.25))
    e0 = Rr.to_euler()
    f = EXPL; land = None
    while True:
        t = (f - EXPL) / FPS
        p = p0 + v0 * t + Vector((0, 0, -4.9 * t * t))
        e = e0.copy(); e.x += 9.0 * t; e.y += 4.0 * t; e.z += 2.0 * t
        if p.z <= 0.03 and t > 0.1:
            land = f; break
        M = e.to_matrix().to_4x4(); M.translation = p; key_world(sp, f, M); f += 1
    # small bounce + settle flat, screen up (cracked glass visible)
    pl = p0 + v0 * ((land - EXPL) / FPS); pl.z = 0
    rest = Euler((0, 0, e0.z + 0.9))
    for k, (dx, dz, rx) in enumerate(((0.0, 0.05, 0.9), (0.05, 0.09, 0.4), (0.09, 0.05, 0.15), (0.12, 0.0, 0.0))):
        e = rest.copy(); e.x += rx
        M = e.to_matrix().to_4x4(); M.translation = Vector((pl.x + dx, pl.y - dx * 0.5, 0.0005 + dz))
        key_world(sp, land + 2 * k, M)
    Mrest = rest.to_matrix().to_4x4(); Mrest.translation = Vector((pl.x + 0.12, pl.y - 0.06, 0.0005))
    key_world(sp, F_END, Mrest)
    kids = [c for c in sp.children if c.type == 'MESH']
    key_vis([sp] + kids, [(EXPL, F_END)], F0, F_END)
    S['phone_land'] = land
    S['phone_rest'] = Mrest.translation.copy()
    print('PHONE LANDS', land, Mrest.translation)
    # smoke wisp off the phone
    puff('PhoneSmoke', Mrest.translation + Vector((0, 0, 0.22)), (0.22, 0.22, 0.42), land, land + 20, 6.0, 3.0, rise=0.25)
    # door burst smoke
    puff('BlastSmoke', Vector((3.33, 1.85, 0.75)), (0.9, 0.7, 0.8), EXPL + 1, EXPL + 8, 5.0, 11.0, rise=0.6)


# --------------------------------------------------------------------------------------------- fire
def flame(name, base, w, h, f0, grow, seed, yaw=0.0):
    """two crossed flame sheets standing on `base` (bottom centre), growing in from f0 over `grow` frames"""
    m = flame_mat(name + '_m', seed)
    root = bpy.data.objects.new(name, None); link(root)
    root.location = base; root.rotation_euler = (0, 0, yaw)
    for k, rz in enumerate((0.0, math.pi / 2)):
        me = bpy.data.meshes.new(name + f'_s{k}'); bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
        for v in bm.verts:
            v.co = Vector((v.co.x * w, 0, (v.co.y + 0.5) * h))
        bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name + f'_s{k}', me); link(o); o.parent = root
        o.rotation_euler = (0, 0, rz); o.data.materials.append(m)
        o.visible_shadow = False
        o.visible_diffuse = False; o.visible_glossy = True
    root.scale = (0.05, 0.05, 0.05); root.keyframe_insert('scale', frame=f0)
    root.scale = (0.9, 0.9, 1.15); root.keyframe_insert('scale', frame=f0 + grow)
    root.scale = (1.0, 1.0, 1.0); root.keyframe_insert('scale', frame=f0 + grow + 10)
    kids = list(root.children)
    key_vis(kids, [(f0, F_END)], F0, F_END)
    return root


def fire(S):
    rng = np.random.default_rng(21)
    top = BACK_TOP
    F1 = EXPL + 6                     # first flames at the oven mouth
    spots = []
    # oven mouth + door
    spots.append(((3.33, 2.06, 0.30), 0.40, 0.75, F1, 8))
    # counter tops either side of the oven, spreading outward
    for i, x in enumerate((2.95, 2.60, 2.30)):
        spots.append(((x, 2.40, top), 0.45, 0.70 - 0.05 * i, F1 + 6 + 8 * i, 10))
    for i, x in enumerate((3.75, 4.10, 4.45)):
        spots.append(((x, 2.40, top), 0.45, 0.70 - 0.05 * i, F1 + 4 + 8 * i, 10))
    # hob top
    spots.append(((3.33, 2.38, 0.875), 0.55, 0.65, F1 + 3, 8))
    # cabinet fronts (lower cabinets, flames licking up their doors)
    for i, x in enumerate((2.55, 4.20)):
        spots.append(((x, 2.15, 0.05), 0.36, 0.85, F1 + 18 + 6 * i, 12))
    # tall flames climbing the wall from the counter top + smaller ones in front (depth variety)
    for i, (x, h) in enumerate(((2.78, 1.15), (3.92, 1.05), (4.62, 0.9), (2.42, 0.95))):
        spots.append(((x, 2.55, top), 0.6, h, F1 + 20 + 6 * i, 14))
    for i, x in enumerate((3.05, 3.62, 4.30)):
        spots.append(((x, 2.25, top), 0.28, 0.42, F1 + 14 + 5 * i, 8))
    flames = []
    for k, (b, w, h, f0, g) in enumerate(spots):
        flames.append(flame(f'Flame{k}', b, w, h, f0, g, 3.0 + 2.7 * k, yaw=float(rng.uniform(-0.3, 0.3))))
    # warm fire lights (smooth flicker, no colour change)
    for k, (x, y, z, f0) in enumerate(((3.33, 1.95, 0.7, F1), (2.6, 2.2, 1.3, F1 + 14), (4.1, 2.2, 1.3, F1 + 12))):
        L = point(f'FireLight{k}', (x, y, z), 0.0, (1.0, 0.47, 0.14), 0.25)
        L.data.energy = 0; L.data.keyframe_insert('energy', frame=f0)
        for f in range(f0 + 4, F_END + 1, 4):
            L.data.energy = 220 * min(1, (f - f0) / 20) * (1 + 0.18 * math.sin(f * 0.9 + k) + 0.1 * math.sin(f * 2.3 + 2 * k))
            L.data.keyframe_insert('energy', frame=f)
    # dark smoke rolling along the ceiling over the back counter
    puff('CeilSmoke', Vector((3.45, 2.25, 2.0)), (3.2, 0.9, 0.9), F1 + 12, F1 + 55, 22.0, 5.0)
    puff('CeilSmoke2', Vector((3.3, 1.55, 2.25)), (2.6, 1.0, 0.4), F1 + 30, F_END, 10.0, 8.0)
    S['fire_start'] = F1


# --------------------------------------------------------------------------------------------- face + camera
def faces(rig):
    cast.expr(rig, 'disappointed', F0)
    cast.expr(rig, 'disappointed', 300)
    cast.expr(rig, 'neutral', 318)
    cast.expr(rig, 'neutral', EXPL)
    cast.expr(rig, 'shock', EXPL + 5, 0.8)
    cast.expr(rig, 'shock', 465, 0.8)
    cast.expr(rig, 'shock', 480, 0.55)
    for f in (305, 352, 398, 470, 502):
        cast.blink(rig, f)


def camera(S):
    cam = make_cam('CamD')
    rig = S['rig']; scn = bpy.context.scene
    def head(f):
        scn.frame_set(f); return bone_matrix(rig, 'Head').translation.copy()
    Hd = {f: head(f) for f in range(F0, 332)}
    oven_mid = Vector((3.33, 2.0, 0.62))
    C = CamPath(cam)
    # 1 (291-330) wrap pull-back: from his face (hand-off framing) around to his left, revealing the oven he turns to
    C.add(F0, 330, (3.22, 0.55, 1.62), (2.42, 0.92, 1.48), lambda f: Hd[min(f, 331)],
          lambda f: Hd[min(f, 331)].lerp(oven_mid, 0.75), 50, 30, fn=lambda x: 1 - (1 - min(max(x, 0), 1)) ** 1.6)
    tA = lambda f: Hd[330].lerp(oven_mid, 0.75)
    # 2 (330-381) slow descending slide following his hands at the door
    C.add(330, 381, (2.42, 0.92, 1.48), (2.58, 1.22, 1.20), tA(330), Vector((3.33, 2.02, 0.50)), 30, 31, fn=ease)
    # 3 (381-417) push toward the oven window (lamp on, phone on the rack)
    C.add(381, EXPL - 1, (2.58, 1.22, 1.20), (2.66, 1.74, 0.86), Vector((3.33, 2.02, 0.50)), Vector((3.33, 2.04, 0.44)), 31, 36, fn=ease)
    # 4 (417-477) crane up to a high tilted view of the whole kitchen on fire
    def crane(f):        # rises first (clears his head before he walks off), then travels back
        u = (f - (EXPL - 1)) / (477 - (EXPL - 1))
        a, b = Vector((2.66, 1.74, 0.86)), Vector((2.40, 0.55, 2.18))
        xy = a.lerp(b, ease(u)); xy.z = a.z + (b.z - a.z) * ease_out(min(1.0, u * 1.8))
        return xy
    C.add(EXPL - 1, 477, crane, crane, Vector((3.33, 2.04, 0.44)), Vector((3.40, 2.15, 1.0)),
          36, 20, fn=ease_out, roll0=0.0, roll1=14.0)
    # 5 (477-516) slow pull-back, still moving on the last frame
    C.add(477, F_END, (2.40, 0.55, 2.18), (2.25, 0.10, 2.24), Vector((3.40, 2.15, 1.0)), Vector((3.42, 2.15, 1.05)),
          20, 19, fn=lambda x: x, roll0=14.0, roll1=12.0)
    C.bake()
    local_smooth(cam.animation_data.action, 404, 432, 3.5)       # QA: no jolt where the push hands over to the crane
    # 3-frame white flash on the lens
    m, e = emis('flash', (1, 1, 1), 0.0)
    fl = bpy.data.objects.new('FlashCard', bpy.data.meshes.new('flashcard')); link(fl)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.2); bm.to_mesh(fl.data); bm.free()
    fl.parent = cam; fl.location = (0, 0, -0.05)
    nt = m.node_tree; out = nt.nodes['Material Output']; tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(e.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0]); e.inputs[1].default_value = 1.0
    key_val(mix.inputs[0], [(EXPL - 1, 0.0), (EXPL, 1.0), (EXPL + 1, 0.75), (EXPL + 2, 0.35), (EXPL + 3, 0.0)])
    fl.data.materials.append(m); fl.visible_shadow = False
    fl.visible_diffuse = fl.visible_glossy = fl.visible_transmission = False
    return cam


def events(S):
    ev = [(D_OPEN0, 'oven door opens (creak)'), (PLACE, 'phone set on the metal rack (clink)'),
          (D_CLOSE1, 'oven door closes (clunk)'), (OVEN_ON, 'oven on: beep + element hum starts'),
          (EXPL, 'EXPLOSION (pop/bang) + door bursts open + sparks'), (S['fire_start'], 'fire starts (whoosh, crackle loop to end)'),
          (S['phone_land'], 'scorched phone hits the floor (clatter)'), (EXPL + 2, 'he jumps back (startled gasp optional)')]
    os.makedirs(VID + '/parts', exist_ok=True)
    with open(VID + '/parts/segD_events.txt', 'w') as fh:
        fh.write('segD sound events (GLOBAL frames @30 fps, time = (frame-1)/30)\n')
        for f, t in sorted(ev):
            fh.write(f'{f}\t{(f - 1) / 30:.2f}s\t{t}\n')


def fire_clearance(S):
    """min distance from his body (evaluated mesh, every 2nd vertex) to any visible flame sheet, per frame"""
    from safebvh import world_bvh
    scn = bpy.context.scene; body = S['body']
    sheets = [o for o in bpy.data.objects if o.name.startswith('Flame') and o.type == 'MESH']
    worst = (9, None)
    for f in range(EXPL, F_END + 1, 3):
        scn.frame_set(f)
        vis = [o for o in sheets if not o.hide_render and o.parent.scale.z > 0.2]
        if not vis:
            continue
        tree = world_bvh(vis)
        dg = bpy.context.evaluated_depsgraph_get(); e = body.evaluated_get(dg); me = e.to_mesh()
        mw = e.matrix_world; d = 9
        for v in list(me.vertices)[::7]:
            h = tree.find_nearest(mw @ v.co)
            if h[0] is not None: d = min(d, h[3])
        e.to_mesh_clear()
        hp = bone_matrix(S['rig'], 'Hips').translation
        if f % 9 == 0: print('CLEAR', f, round(d, 2), 'hips', [round(c, 2) for c in hp])
        if d < worst[0]: worst = (d, f)
    print('FIRE CLEARANCE min', round(worst[0], 3), 'at frame', worst[1])


YAW = float(os.environ.get('YAW', '55'))
WALK_TURN = float(os.environ.get('WALK_TURN', '90'))

if __name__ == '__main__':
    S = build()
    fire_clearance(S)
    faces(S['rig'])
    camera(S)
    events(S)
    out = sys.argv[sys.argv.index('--save') + 1] if '--save' in sys.argv else VID + '/build/segD.blend'
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('SAVED', out)
