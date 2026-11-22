"""Scene "high": shots 15-19 (frames 840-1293), 16,000 ft up. Timed to ../words.json (Whisper). Run through run.py.

SHOT LIST (frame = round(t*30)+1)
15  f840-906   "16,000 feet"                     FOCUS the height.   Object-follow rise past his feet (840-862), then steady crane pull-back high above (862-906):
                                                  chair small under its balloons, the city tiny below.  -> dive back in to Larry (travel 906-918)
16  f907-1007  "right into the airspace of       FOCUS the jets + airport.  Wrap-around orbit from in front of Larry to behind him (918-960) revealing the jets lined up
                Los Angeles International         on approach to the airport far below, then an over-the-shoulder push toward the airport (960-1007) while one jet
                Airport"                          crosses in the distance.  -> whip to the jet coming up beside him (travel 1008-1022)
17  f1008-1076 "and pilots reported him to       FOCUS the pilot.  Outside the jet: line-follow glide along the nose (1022-1040) to the cockpit window, slow push on the
                the tower"                        pilot leaning forward, staring at the lawn chair, pressing his headset mic and talking.  -> travel back to Larry (1076-1090)
18  f1077-1174 "After about 45 minutes,          FOCUS time passing, then his frozen face.  Slow lateral orbit of the chair while the sun swings round and the clouds race
                frozen and terrified"             below (1090-1128), then push in to his face: frost on moustache + sunglasses, huddled and shivering (1130-1174).
19  f1175-1293 "he finally started shooting      FOCUS the gun popping balloons, then the chair descending.  Low angle past his shoulder as he aims up with both hands,
                balloons, and slowly floated      balloons burst (1207/1216/1226/1235); pull back + crane down as the chair sinks toward the clouds, light warming.
                down"                             -> next scene (dusk, power lines): quick dissolve.
"""
import sys, random; sys.path.insert(0, '.')
from lib import *; import chars, sets, props, mocap, anim
import scene_sky as SK
FPS = 30; FRAMES = (840, 1293); Z = 4800.0; F0, F1 = FRAMES; NF = F1 - F0 + 1
POPS = [(1207, 0), (1216, 1), (1226, 2), (1235, 3)]          # (frame, which chosen balloon)
ARM_DROP = 28.0; AIRPORT_Y = -6200.0; JET_X = -38.0; JET_V = 45.0; JET_Y0 = 69.6   # hero jet: cockpit abeam Larry at f1044


def sstep(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def ramp(f, a, b): return sstep((f - a) / float(b - a))


def seated(arm, seq, frames, start_frame, at, pitch=None, yaw=None, grip=None, lean=.35, name='seated', arm_pitch=None, seat_arms=None):
    """anim.seated_mix (legs = real seated mocap pose, upper body = mocap clip relative to the hips) plus, on top of the mocap:
    pitch[f] (rad, + = lean forward) spread over spine/neck/arms (aiming up, leaning to the window), yaw[f] = small head turn,
    grip[f] 0..1 = extra finger curl for holding the gun."""
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    if arm.animation_data: arm.animation_data.action = None
    bpy.context.view_layer.update(); T = mocap.Target(arm)
    sa = mocap.Sequence(fps=30); sa.add('sit_down_get_up', start=2.0, end=2.0 + 2 / 30)
    src, local, root, _ = sa.build(); MA, hA, sc = mocap.retarget(T, src, local, root)
    src, local, root, _ = seq.build(); MB, hB, sc = mocap.retarget(T, src, local, root)
    F = frames; idx = np.minimum(np.arange(F), MB.shape[0] - 1)
    M = np.repeat(MA[:1], F, axis=0).copy(); hips = np.repeat(hA[:1], F, axis=0).copy()
    ih = T.map['Hips']; Rh = MA[0, ih] @ T.R[ih].T
    Rl = mocap.slerp_mats(np.eye(3)[None], Rh[None], np.array([lean]))[0] if lean > 0 else np.eye(3)
    can = [mocap.canonical(n) for n in T.bnames]
    def wp(c):      # share of the pitch each bone gets (spine stays inside its 25 deg back / 80 deg forward limit)
        if c == 'Spine': return .12
        if c == 'Spine1': return .24
        if c == 'Spine2': return .36
        if c == 'Neck': return .58
        if c in ('Head', 'HeadTop_End'): return .80
        if 'Shoulder' in c: return .55
        return 1.0
    def wy(c): return {'Neck': .45, 'Head': 1.0, 'HeadTop_End': 1.0}.get(c, 0.0)
    for f in range(F):
        DB = MB[idx[f], ih] @ T.R[ih].T; rel = Rl @ mocap.rot_axis('Z', -mocap.yaw_of(DB))
        for i, n in enumerate(T.bnames):
            if anim._is_upper(n):
                R = rel @ MB[idx[f], i]
                if yaw is not None and wy(can[i]): R = mocap.rot_axis('Z', yaw[f] * wy(can[i])) @ R
                if pitch is not None and pitch[f]: R = mocap.rot_axis('X', pitch[f] * wp(can[i])) @ R
                if arm_pitch is not None and arm_pitch[f] and ('Arm' in can[i] or 'Hand' in can[i]): R = mocap.rot_axis('X', arm_pitch[f]) @ R   # arms a little lower (hugging the chest, not the chin)
                if seat_arms is not None and seat_arms[f] > 0 and ('Arm' in can[i] or 'Hand' in can[i] or 'Shoulder' in can[i]):
                    R = mocap.slerp_mats(R[None], MA[0, i][None], np.array([seat_arms[f]]))[0]      # arms from the real seated take: hands rest on the thighs
                M[f, i] = R
    if grip is not None:                   # fingers wrap round the stock / fore-end
        for side, sgn in (('Left', 1), ('Right', -1)):
            h = T.j(side + 'Hand'); i1 = T.j(side + 'HandIndex1'); p1 = T.j(side + 'HandPinky1')
            if h is None or i1 is None or p1 is None: continue
            n = sgn * np.cross(T.H[i1] - T.H[h], T.H[p1] - T.H[h]); n /= np.linalg.norm(n) + 1e-9
            for fg, angs in (('Index', (38, 42, 25)), ('Middle', (40, 44, 25)), ('Ring', (40, 44, 25)), ('Pinky', (40, 42, 25)), ('Thumb', (8, 14, 10))):
                tot = 0.0
                for k in (1, 2, 3):
                    b = T.j(f'{side}Hand{fg}{k}'); c = T.j(f'{side}Hand{fg}{k + 1}')
                    if b is None or c is None: continue
                    d = T.H[c] - T.H[b]
                    if np.linalg.norm(d) < 1e-6: continue
                    ax = np.cross(n, d); ax /= np.linalg.norm(ax) + 1e-9; tot += angs[k - 1]
                    for f in range(F):
                        if grip[f] <= 0: continue
                        axg = (M[f, h] @ T.R[h].T) @ ax
                        M[f, b] = mocap.rot_axis(axg, math.radians(tot * grip[f])) @ M[f, b]
    hips[:, 0] = at[0]; hips[:, 1] = at[1]; hips[:, 2] = hA[0, 2]
    act = mocap.write_action(T, M, hips, start_frame, name)
    r = mocap.Result(); r.action, r.M, r.hips, r.T, r.info, r.rad = act, M, hips, T, {}, None
    r.frames = (start_frame, start_frame + F - 1); r.floor_z = at[2]
    return r


def bone(arm, canon): return [pb for pb in arm.pose.bones if mocap.canonical(pb.name) == canon][0]


def mkjet(name, loc=(0, 0, 0), yaw=0.0):
    """sets.jet with the cheat-line baked to the jet's own coordinates (sets.jet paints it from world Z, which only works on the ground)"""
    j = sets.jet(name, gear=False)
    for m in {o.data.materials[0] for o in meshes(j) if o.data.materials}:
        if not m.name.startswith('jet_fuselage'): continue
        nt = m.node_tree; sx = [n for n in nt.nodes if n.type == 'SEPXYZ'][0]
        tc = nt.nodes.new('ShaderNodeTexCoord'); tc.object = j; nt.links.new(tc.outputs['Object'], sx.inputs[0])
    j.location = loc; j.rotation_euler = (0, 0, yaw); return j


def cockpit(j):
    """hero jet: the model has real windscreen openings hidden under painted covers - remove the covers, tinted reflective glass
    in the panes, a dark flight deck (floor / bulkhead / glareshield) and two seats behind it"""
    bpy.context.view_layer.update(); S = bpy.context.scene
    def zc(o): return sum(((o.matrix_world @ p.center).z for p in o.data.polygons)) / len(o.data.polygons)
    small = [o for o in meshes(j) if len(o.data.polygons) == 24 and o.data.materials and 4.0 < zc(o) < 4.5]      # the 6 window panes + their painted covers
    dark = new_mat('flightdeck', (.03, .03, .035), rough=.9)
    glass = new_mat('cockpit_glass', (.16, .22, .25), rough=.03, spec=1, coat=1, alpha=.20)
    for o in small:
        if o.data.materials[0].name.startswith('jet_glass'): o.data = o.data.copy(); o.data.materials[0] = glass; o.visible_shadow = False
        else: o.hide_render = True
    parts = [props.rbox('deck_back', (2.1, .06, 1.6), dark, .02, 2, (0, -14.1, 3.75)), props.rbox('deck_floor', (2.3, 2.6, .06), dark, .02, 2, (0, -15.2, 3.05)),
             props.rbox('glareshield', (1.9, .45, .08), dark, .03, 3, (0, -16.0, 3.96), (math.radians(-10), 0, 0))]
    seat_m = new_mat('pilot_seat', (.16, .13, .10), rough=.7)
    for sx in (-.55, .55):
        parts += [props.rbox('seat_pan', (.50, .50, .12), seat_m, .05, 4, (sx, -15.42, 3.36)),
                  props.rbox('seat_back', (.48, .12, .78), seat_m, .05, 4, (sx, -15.08, 3.80), (math.radians(-10), 0, 0)),
                  props.rbox('seat_head', (.30, .10, .22), seat_m, .045, 4, (sx, -14.98, 4.36), (math.radians(-10), 0, 0))]
    for p in parts: p.parent = j
    return parts


def make_crew(S, hero):
    """pilot (captain, +X seat = Larry's side) and co-pilot behind the glass, parented to the jet (jet must still be at the origin)"""
    S.frame_set(F0); bpy.context.view_layer.update(); crew = {}
    for kind, sx in (('pilot', .55), ('copilot', -.55)):
        pr, parm, pms = chars.make_extra(kind, at=(sx, -15.50, 0))
        ps = mocap.Sequence(fps=30)
        if kind == 'pilot':
            ps.add('look_around', start=1.5, end=1.5 + (1026 - F0) / FPS)             # scanning ahead
            ps.add('phone_answer', start=1.25, end=2.9, blend=.35, hold=12.0)          # hand up to the headset mic, holds it and talks
            py = np.array([math.radians(58) * ramp(f, 1012, 1030) for f in range(F0, F1 + 1)])     # head turns to the lawn chair (+ shoulders a little)
            pp = np.array([math.radians(13) * ramp(f, 1018, 1038) for f in range(F0, F1 + 1)])     # leans toward the glass
        else:
            ps.add('look_around', start=3.0, end=8.9); ps.add('idle_still', start=1.0, end=9.0, blend=.5, hold=6.0)
            py = np.array([math.radians(40) * ramp(f, 1024, 1044) for f in range(F0, F1 + 1)]); pp = None
        pres = seated(parm, ps, NF, F0, (sx, -15.50, 0), pitch=pp, yaw=py, lean=0.0, name=kind + '_high')
        pres.rad = mocap.capsule_radii(pres.T)                 # measured here, before he rides off with the jet
        ptop = parm
        while ptop.parent: ptop = ptop.parent
        # drop him onto the seat pan (seat top 3.42): hips height comes from the seated mocap pose
        S.frame_set(F0); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); lowz = 1e9; hb = bone(parm, 'Hips'); Hh = parm.matrix_world @ hb.head
        for o in mocap.body_meshes(parm):
            e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
            mw = np.array(e.matrix_world); p = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]; e.to_mesh_clear()
            near = p[(np.linalg.norm(p[:, :2] - np.array(Hh)[:2], axis=1) < .13) & (p[:, 2] > Hh.z - .25)]
            if len(near): lowz = min(lowz, near[:, 2].min())
        ptop.location.z += 3.42 - lowz + .01; bpy.context.view_layer.update()
        mw = ptop.matrix_world.copy(); ptop.parent = hero; ptop.matrix_world = mw; crew[kind] = (parm, pres, pms)
    # soft light on the flight deck so the faces read behind the tinted glass
    for sx in (.55, -.55):
        ld = bpy.data.lights.new('deck_light', 'AREA'); ld.energy = 170; ld.size = .7; ld.color = (1, .95, .88); lo = bpy.data.objects.new('deck_light', ld); S.collection.objects.link(lo)
        lo.location = (sx * 1.0, -16.05, 4.08); lo.rotation_euler = (math.radians(-78), 0, 0); lo.parent = hero
    return crew


def city_land(shore):
    """the city far below: street grid (avenues + lots), parks and bare hills as texture only; the ocean beyond the shore line"""
    m = new_mat('city', (.3, .3, .28), rough=1); nt = m.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord')
    def brick(scale, w, h, mortar, c1, c2, cm):
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale); nt.links.new(tc.outputs['Object'], mp.inputs[0])
        br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1; br.inputs['Mortar Size'].default_value = mortar; br.offset = 0; br.inputs['Bias'].default_value = 0
        br.inputs['Brick Width'].default_value = w; br.inputs['Row Height'].default_value = h
        br.inputs['Color1'].default_value = (*c1, 1); br.inputs['Color2'].default_value = (*c2, 1); br.inputs['Mortar'].default_value = (*cm, 1)
        nt.links.new(mp.outputs[0], br.inputs[0]); return br
    big = brick(1 / 700.0, 1.0, .5, .03, (.25, .24, .21), (.19, .21, .17), (.30, .30, .29))
    lot = brick(1 / 95.0, 1.0, .5, .09, (1.0, .96, .9), (.66, .72, .62), (1.15, 1.15, 1.15))
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    nt.links.new(big.outputs[0], mx.inputs[6]); nt.links.new(lot.outputs[0], mx.inputs[7])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1 / 2600.0; nz.inputs['Detail'].default_value = 5; nt.links.new(tc.outputs['Object'], nz.inputs[0])
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .50; rp.color_ramp.elements[1].position = .64; nt.links.new(nz.outputs[0], rp.inputs[0])
    gm = nt.nodes.new('ShaderNodeMix'); gm.data_type = 'RGBA'; gm.inputs[7].default_value = (.15, .19, .10, 1)
    nt.links.new(rp.outputs[0], gm.inputs[0]); nt.links.new(mx.outputs[2], gm.inputs[6]); nt.links.new(gm.outputs[2], bsdf(m).inputs['Base Color'])
    sets.plane('land', (160000, 80000), (0, 40000 + shore, -.6), m)
    sea = new_mat('ocean_far', (.02, .13, .25), rough=.45, spec=.5); sets.plane('ocean_far', (160000, 80000), (0, -40000 + shore, -.06), sea)
    sand = new_mat('sand', (.72, .63, .46), rough=1); sets.plane('beach_strip', (160000, 120), (0, shore + 60, -.01), sand)


def airport():
    """far below: generic two-pair runway layout with taxiways + apron and parked white jets (no names, no logos)"""
    asp = new_mat('runway', (.07, .07, .075), rough=.9); con = new_mat('apron', (.30, .30, .29), rough=.95); wh = new_mat('rw_paint', (.9, .9, .88), rough=.8)
    gr = new_mat('airfield', (.20, .26, .12), rough=1)
    sets.plane('airfield', (3400, 5200), (0, AIRPORT_Y, .3), gr)
    for x in (-1250, -900, 900, 1250):
        sets.plane('runway', (90, 4200), (x, AIRPORT_Y, .6), asp)
        for e in (-1, 1):
            sets.plane('rw_thresh', (70, 60), (x, AIRPORT_Y + e * 2030, .8), wh)
            sets.plane('rw_aim', (50, 110), (x, AIRPORT_Y + e * 1650, .8), wh)
        for k in range(-18, 19): sets.plane('rw_dash', (6, 55), (x, AIRPORT_Y + k * 100, .8), wh)
    for x in (-1075, 1075): sets.plane('taxi', (45, 4200), (x, AIRPORT_Y, .5), con)
    for y in (-1900, -700, 700, 1900): sets.plane('taxi_x', (2500, 40), (0, AIRPORT_Y + y, .5), con)
    sets.plane('apron', (1300, 2600), (0, AIRPORT_Y, .45), con)
    rnd = random.Random(4)
    for k in range(8):
        mkjet(f'parked_{k}', ((-1 if k % 2 else 1) * (220 + 60 * rnd.random()), AIRPORT_Y - 1000 + (k // 2) * 620, .6), math.pi / 2 * (1 if k % 2 else -1))


def build():
    clear(); S = bpy.context.scene; S.frame_start, S.frame_end = FRAMES
    sets.hdri(strength=1.1, rot=1.0)
    # world: sun swings round during the "45 minutes" time-lapse, then the light warms as he comes down
    nt = S.world.node_tree; mp = [n for n in nt.nodes if n.type == 'MAPPING'][0]; bg = [n for n in nt.nodes if n.type == 'BACKGROUND'][0]
    env = [n for n in nt.nodes if n.type == 'TEX_ENVIRONMENT'][0]
    for f, r in ((1088, 1.0), (1134, 2.5)):
        mp.inputs['Rotation'].default_value = (0, 0, r); mp.inputs['Rotation'].keyframe_insert('default_value', frame=f)
    warm = nt.nodes.new('ShaderNodeMix'); warm.data_type = 'RGBA'; warm.blend_type = 'MULTIPLY'; warm.inputs[7].default_value = (1.0, .74, .52, 1)
    nt.links.new(env.outputs[0], warm.inputs[6]); nt.links.new(warm.outputs[2], bg.inputs[0])
    for f, v in ((1090, 0.0), (1134, .25), (1236, .30), (1293, .70)):
        warm.inputs[0].default_value = v; warm.inputs[0].keyframe_insert('default_value', frame=f)
    SK.SHORE = -9800.0; SK.land(); airport()        # same land / ocean look as the sky scene
    cd = sets.cloud_layer(z=2300); cd.visible_shadow = False
    cr = [n for n in cd.data.materials[0].node_tree.nodes if n.type == 'VALTORGB'][0]          # scattered deck: the city / airport show through
    cr.color_ramp.elements[0].position = .41; cr.color_ramp.elements[1].position = .53
    cm = cd.data.materials[0].node_tree; hole = bpy.data.objects.new('cloud_gap', None); S.collection.objects.link(hole); hole.location = (-120, -3300, 2300)
    tcg = cm.nodes.new('ShaderNodeTexCoord'); tcg.object = hole; mpg = cm.nodes.new('ShaderNodeMapping'); mpg.inputs['Scale'].default_value = (1 / 4200.0,) * 3
    gr = cm.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'; cm.links.new(tcg.outputs['Object'], mpg.inputs[0]); cm.links.new(mpg.outputs[0], gr.inputs[0])
    inv = cm.nodes.new('ShaderNodeMapRange'); inv.inputs[1].default_value = .30; inv.inputs[2].default_value = .62; inv.inputs[3].default_value = 1; inv.inputs[4].default_value = 0
    mu = cm.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; cm.links.new(gr.outputs['Fac'], inv.inputs[0]); cm.links.new(cr.outputs[0], mu.inputs[0]); cm.links.new(inv.outputs[0], mu.inputs[1])
    cm.links.new(mu.outputs[0], bsdf(cd.data.materials[0]).inputs['Alpha'])                  # a clear gap over the approach path / airport
    for f, x in ((1086, 0.0), (1134, 2600.0), (1293, 2900.0)):                                   # clouds race during the time-lapse
        cd.location.x = x; cd.keyframe_insert('location', frame=f)

    ct = sets.cloud_layer(z=Z - 900, size=9000, name='cloud_tops'); ct.visible_shadow = False       # shot 19: the cloud tops come up to meet him
    ctm = ct.data.materials[0]; cn = ctm.node_tree; cr2 = [n for n in cn.nodes if n.type == 'VALTORGB'][0]; cr2.color_ramp.elements[0].position = .30; cr2.color_ramp.elements[1].position = .44
    fa = cn.nodes.new('ShaderNodeMath'); fa.operation = 'MULTIPLY'; cn.links.new(cr2.outputs[0], fa.inputs[0]); cn.links.new(fa.outputs[0], bsdf(ctm).inputs['Alpha'])
    for f, v in ((1178, 0.0), (1206, 1.0)):
        fa.inputs[1].default_value = v; fa.inputs[1].keyframe_insert('default_value', frame=f)
    for f, zz in ((1178, Z - 900), (1236, Z - 420), (1293, Z - 62)):
        ct.location.z = zz; ct.keyframe_insert('location', frame=f)

    # ---------------------------------------------------------------- Larry, chair, balloons, cooler, gun on one swaying rig
    at = (0, 0, Z); r, arm, ms = chars.make_larry(at); ch = sets.lawn_chair()
    seq = mocap.Sequence(fps=30)
    seq.add('scared', start=9.0, end=11.3)                                   # 840-908  just shot up: scared
    seq.add('look_around', start=1.0, end=7.2, blend=.4)                      # -1076    looks round at the jets
    seq.add('cold', start=1.7, end=5.37, blend=.5)                             # 1077-1171 huddled, shivering
    seq.add('shoot_gun', start=0.9, end=2.0, blend=.3)                        # 1172-1204 raises the gun
    seq.add('shoot_gun', start=2.0, end=3.25, blend=.0, speed=.75)            # -1254    aims + fires
    seq.add('shoot_gun', start=3.25, end=4.1, blend=.0, hold=3.0)             # lowers it, watches the clouds come up
    FG = 1172                                                                  # frame the gun clip starts
    pitch = np.array([-math.radians(46) * (ramp(f, FG + 8, FG + 34) - ramp(f, 1250, 1272)) for f in range(F0, F1 + 1)])
    grip = np.array([max(.55 * (ramp(f, 1070, 1084) - ramp(f, FG, FG + 5)), ramp(f, FG + 4, FG + 12) * .6) for f in range(F0, F1 + 1)])   # hugging himself, then on the gun
    armp = np.array([math.radians(ARM_DROP) * (ramp(f, 1068, 1082) - ramp(f, FG - 2, FG + 6)) for f in range(F0, F1 + 1)])
    res = seated(arm, seq, NF, F0, at, pitch=pitch, grip=grip, name='larry_high', arm_pitch=armp,
                 seat_arms=np.array([1 - ramp(f, 1062, 1078) for f in range(F0, F1 + 1)]))      # shots 15-17: hands on his thighs (standing clips would hang them through the chair)
    s = anim.fit_chair(arm, ch, F0, at)
    cl, bl, rp = props.balloon_cluster(45, anchors=[(-.36 * s, -.06 * s, .70 * s), (.36 * s, -.06 * s, .70 * s), (-.25 * s, .3 * s, .9 * s), (.25 * s, .3 * s, .9 * s)])
    cl.location = (ch.location.x, ch.location.y, Z)
    c, l = props.cooler(); c.scale = (.8, .8, .8); c.rotation_euler = (0, 0, math.pi / 2); c.location = (ch.location.x + .345, ch.location.y - .19, Z + .72 * s - .41)
    S.frame_set(1100); bpy.context.view_layer.update()                        # huddled pose: lay the gun across the armrests clear of his body
    gun_lap = props.pellet_gun('gun_lap'); obst = mocap.body_meshes(arm) + [o for o in [ch] + descendants(ch) if o.type == 'MESH'] + rp[:4]; bestg = None
    for dy in (-.34, -.40, -.46, -.52, -.28):
        S.frame_set(1100); gun_lap.location = (ch.location.x, ch.location.y + dy, Z + .9); sets.rest_on(gun_lap, obst); zz = gun_lap.location.z
        n = 0
        for f in (860, 960, 1040, 1100, 1160):
            S.frame_set(f); n += sets.intersections([gun_lap], mocap.body_meshes(arm))
        if bestg is None or n < bestg[0]: bestg = (n, dy, zz)
        if n == 0: break
    gun_lap.location = (ch.location.x, ch.location.y + bestg[1], bestg[2]); S['lap_gun_fit'] = [int(bestg[0]), float(bestg[1])]; print('LAP GUN overlaps, dy:', bestg[:2])
    rig = bpy.data.objects.new('rig', None); S.collection.objects.link(rig); rig.location = (0, 0, Z + 2.0)
    top = arm
    while top.parent: top = top.parent
    bpy.context.view_layer.update()
    for o in (top, ch, cl, c, gun_lap):
        mw = o.matrix_world.copy(); o.parent = rig; o.matrix_world = mw
    for f in range(F0 - 6, F1 + 7, 6):
        t = (f - 1) / FPS; rig.rotation_euler = (math.radians(2.2) * math.sin(t * 1.9), math.radians(1.8) * math.sin(t * 1.5 + 1), math.radians(4) * math.sin(t * .7))
        rig.keyframe_insert('rotation_euler', frame=f)
    DROP = 46.0                                                                # shot 19: the chair sinks once balloons are gone
    def rig_z(f): return Z + 2.0 - DROP * ((max(0, f - 1228) / (F1 - 1228.0)) ** 1.7)
    for f in range(1226, F1 + 1, 3):
        rig.location = (0, 0, rig_z(f)); rig.keyframe_insert('location', frame=f)
    rig.location = (0, 0, Z + 2.0); rig.keyframe_insert('location', frame=F0)
    def chair_z(f): return rig_z(f) - 2.0

    # frost on the moustache + sunglasses (shot 18 on)
    for o in ms:
        if not o.data.materials: continue
        nm = o.name.lower()
        if 'moustache' in nm or 'aviator' in nm:
            for m in {m for m in o.data.materials if m}:
                b = bsdf(m); n2 = m.node_tree; col = tuple(b.inputs['Base Color'].default_value)
                nz = n2.nodes.new('ShaderNodeTexNoise'); nz.inputs['Detail'].default_value = 8
                tcn = n2.nodes.new('ShaderNodeTexCoord'); n2.links.new(tcn.outputs['Object'], nz.inputs[0])
                amt = n2.nodes.new('ShaderNodeMath'); amt.operation = 'MULTIPLY'
                if m.name.startswith('av_lens'):          # frost creeps in from the rim of each lens: soft white edge, clear centre
                    nz.inputs['Scale'].default_value = 55
                    idx = [v for p in o.data.polygons if o.data.materials[p.material_index] == m for v in p.vertices]; co = np.array([o.data.vertices[i].co[:] for i in idx])
                    dist = None
                    for sgn in (-1, 1):
                        part = co[co[:, 0] * sgn > np.median(co[:, 0]) * sgn] if len(co) else co
                        part = co[(co[:, 0] > co[:, 0].mean()) == (sgn > 0)]; cen = part.mean(0); rad = float(np.linalg.norm(part - cen, axis=1).max())
                        vd = n2.nodes.new('ShaderNodeVectorMath'); vd.operation = 'DISTANCE'; vd.inputs[1].default_value = tuple(cen); n2.links.new(tcn.outputs['Object'], vd.inputs[0])
                        dv = n2.nodes.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = rad; n2.links.new(vd.outputs['Value'], dv.inputs[0])
                        if dist is None: dist = dv
                        else:
                            mn = n2.nodes.new('ShaderNodeMath'); mn.operation = 'MINIMUM'; n2.links.new(dist.outputs[0], mn.inputs[0]); n2.links.new(dv.outputs[0], mn.inputs[1]); dist = mn
                    ad = n2.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = .35; n2.links.new(nz.outputs[0], ad.inputs[0]); n2.links.new(dist.outputs[0], ad.inputs[2])
                    rmp = n2.nodes.new('ShaderNodeMapRange'); rmp.interpolation_type = 'SMOOTHSTEP'; rmp.inputs[1].default_value = .62; rmp.inputs[2].default_value = 1.05
                    n2.links.new(ad.outputs[0], rmp.inputs[0]); n2.links.new(rmp.outputs[0], amt.inputs[0])
                else:
                    nz.inputs['Scale'].default_value = 70
                    rmp = n2.nodes.new('ShaderNodeValToRGB'); rmp.color_ramp.elements[0].position = .38; rmp.color_ramp.elements[1].position = .58
                    n2.links.new(nz.outputs[0], rmp.inputs[0]); n2.links.new(rmp.outputs[0], amt.inputs[0])
                mx = n2.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = col; mx.inputs[7].default_value = (.90, .95, 1.0, 1)
                old = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
                if old: n2.links.new(old, mx.inputs[6])
                n2.links.new(amt.outputs[0], mx.inputs[0]); n2.links.new(mx.outputs[2], b.inputs['Base Color'])
                rr = n2.nodes.new('ShaderNodeMix'); rr.data_type = 'FLOAT'; rr.inputs[2].default_value = b.inputs['Roughness'].default_value; rr.inputs[3].default_value = .75
                n2.links.new(amt.outputs[0], rr.inputs[0]); n2.links.new(rr.outputs[0], b.inputs['Roughness'])
                if b.inputs['Alpha'].default_value < 1 or b.inputs['Transmission Weight'].default_value > 0:
                    tr = n2.nodes.new('ShaderNodeMix'); tr.data_type = 'FLOAT'; tr.inputs[2].default_value = b.inputs['Transmission Weight'].default_value; tr.inputs[3].default_value = 0
                    n2.links.new(amt.outputs[0], tr.inputs[0]); n2.links.new(tr.outputs[0], b.inputs['Transmission Weight'])
                    al = n2.nodes.new('ShaderNodeMix'); al.data_type = 'FLOAT'; al.inputs[2].default_value = b.inputs['Alpha'].default_value; al.inputs[3].default_value = 1
                    n2.links.new(amt.outputs[0], al.inputs[0]); n2.links.new(al.outputs[0], b.inputs['Alpha'])
                for f, v in ((1092, 0.0), (1136, 1.0 if m.name.startswith('av_lens') else 1.25)):
                    amt.inputs[1].default_value = v; amt.inputs[1].keyframe_insert('default_value', frame=f)

    # the gun in his hands (shot 19): baked every frame from the two palms, so both hands stay on it
    gun = props.pellet_gun('gun_hand'); gun.rotation_mode = 'QUATERNION'
    hR, hL = bone(arm, 'RightHand'), bone(arm, 'LeftHand'); SW = FG + 5; BL = 7
    S.frame_set(SW); bpy.context.view_layer.update(); lap_m = gun_lap.matrix_world.copy()
    GX = -.43                                                    # right hand holds the stock just ahead of the butt, left hand the fore-end
    def gun_mat(f, h=0.0, w=0.0):
        mwA = arm.matrix_world
        def palm(pb):
            a, b = mwA @ pb.head, mwA @ pb.tail; return a + (b - a) * .8
        pR, pL = palm(hR), palm(hL)
        X = (pL - pR).normalized(); up = Vector((0, 0, 1)); Zv = (up - X * up.dot(X)).normalized(); Yv = Zv.cross(X)
        org = pR - X * GX + Zv * (h + .02) + Yv * w                       # gun-local (GX, 0, -.02) sits h above the right palm; the fore-end the same above the left
        m = Matrix.Identity(4); m.col[0][:3] = X; m.col[1][:3] = Yv; m.col[2][:3] = Zv; m.col[3][:3] = org; return m
    # mesh fit: slide the gun off the palms until it touches the hands but is inside neither them nor the shoulder
    body = mocap.body_meshes(arm); best = None
    for h in [x * .012 for x in range(-6, 7)]:
        for w in [x * .012 for x in range(-5, 6)]:
            n = 0
            for f in (1212, 1240):
                S.frame_set(f); bpy.context.view_layer.update(); gun.matrix_world = gun_mat(f, h, w); n += sets.intersections([gun], body)
            n += 40 * (abs(h) + abs(w))                      # prefer the fit closest to the palms
            if best is None or n < best[0]: best = (n, h, w)
    GH, GW = best[1], best[2]; S['gun_fit'] = [float(best[0]), float(GH), float(GW)]; print('GUN FIT score, h, w:', best)
    for f in range(SW, F1 + 1):
        S.frame_set(f); bpy.context.view_layer.update(); m = gun_mat(f, GH, GW); k = ramp(f, SW, SW + BL)
        if k < 1:
            lm = gun_lap.matrix_world; loc = lm.to_translation().lerp(m.to_translation(), k); q = lm.to_quaternion().slerp(m.to_quaternion(), k)
        else: loc, q = m.to_translation(), m.to_quaternion()
        gun.location = loc; gun.rotation_quaternion = q; gun.keyframe_insert('location', frame=f); gun.keyframe_insert('rotation_quaternion', frame=f)
    for o, a, b in ((gun, True, False), (gun_lap, False, True)):
        o.hide_render = a; o.keyframe_insert('hide_render', frame=SW - 1); o.hide_render = b; o.keyframe_insert('hide_render', frame=SW)

    # balloons burst: the lowest ones on his gun side; each leaves a few rubber shreds
    S.frame_set(1210); bpy.context.view_layer.update()
    muz = gun.matrix_world @ Vector((.66, 0, .058)); aim = (gun.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    def off_axis(b):
        v = b.matrix_world.translation + Vector((0, 0, .6)) - muz; return (v - aim * v.dot(aim)).length + .15 * v.length
    targets = sorted(bl, key=off_axis)[:len(POPS)]; rnd = random.Random(7); S['pop_frames'] = [p[0] for p in POPS]
    for (pf, k) in POPS:
        b = targets[k]; line = bpy.data.objects.get(b.name.replace('balloons_', 'balloons_line_'))
        for o in [b] + ([line] if line else []):
            o.hide_render = False; o.keyframe_insert('hide_render', frame=pf - 1); o.hide_render = True; o.keyframe_insert('hide_render', frame=pf)
        S.frame_set(pf); bpy.context.view_layer.update(); cen = b.matrix_world.translation + Vector((0, 0, .75)); mat = b.data.materials[0]
        for i in range(9):
            bpy.ops.mesh.primitive_grid_add(x_subdivisions=3, y_subdivisions=2, size=1); sh = bpy.context.object; sh.name = f'shred_{pf}_{i}'
            sh.scale = (.10 + .12 * rnd.random(), .04 + .05 * rnd.random(), 1); bpy.ops.object.transform_apply(scale=True)
            for v in sh.data.vertices: v.co.z = .03 * math.sin(v.co.x * 14) + .02 * rnd.random()
            assign(sh, mat); d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-.6, 1))).normalized()
            for j in range(0, 13, 2):
                t = j / 30.0; sh.location = cen + d * (.55 + 3.2 * t - 2.2 * t * t) + Vector((0, 0, -4.9 * t * t - (chair_z(pf + j) - chair_z(pf))))
                sh.rotation_euler = (rnd.uniform(0, 6) + 9 * t, rnd.uniform(0, 6) + 7 * t, rnd.uniform(0, 6)); sh.keyframe_insert('location', frame=pf + j); sh.keyframe_insert('rotation_euler', frame=pf + j)
            sh.hide_render = True; sh.keyframe_insert('hide_render', frame=pf - 1); sh.hide_render = False; sh.keyframe_insert('hide_render', frame=pf)
            sh.hide_render = True; sh.keyframe_insert('hide_render', frame=pf + 12)

    # ---------------------------------------------------------------- jets
    def jet_y(f): return JET_Y0 - JET_V * (f - 1008) / FPS
    hero = mkjet('jet_hero'); cockpit(hero); JZ = Z - 3.2
    # approach line ahead of Larry, stepping down toward the airport; one more crossing in the distance
    line = [(-70, -330, -175), (25, -580, -310), (-150, -900, -470), (-20, -1450, -770), (-260, -2200, -1150), (-120, -3300, -1750)]
    for k, (x, y, dz) in enumerate(line):
        j = mkjet(f'jet_line_{k}', (x, y, Z + dz)); j.keyframe_insert('location', frame=F0)
        j.location = (x - 2, y - 16 * NF / FPS, Z + dz - 8 * NF / FPS); j.keyframe_insert('location', frame=F1)
    jc = mkjet('jet_cross', (-900, -1500, Z - 420), -math.pi / 2); jc.keyframe_insert('location', frame=940)
    jc.location = (-900 + 115 * (1010 - 940) / FPS, -1500, Z - 420); jc.keyframe_insert('location', frame=1010)
    crew = make_crew(S, hero)
    for f in (F0 - 1, F1 + 1):
        hero.location = (JET_X, jet_y(f), JZ); hero.keyframe_insert('location', frame=f)
    for o in bpy.data.objects:
        if o.animation_data and o.animation_data.action and (o.name.startswith('jet') or o.name == 'rig' and False):
            for fc in o.animation_data.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

    # ---------------------------------------------------------------- one flying camera
    cam = camera((0, -1, Z), (0, 0, Z), 30); tgt = bpy.data.objects.new('cam_target', None); S.collection.objects.link(tgt); cam.rotation_euler = (0, 0, 0)
    cam.data.clip_end = 200000; cam.data.clip_start = .05
    def face(f):
        S.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); pts = []
        for o in chars.by_mat(ms, 'Eye'):
            e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); mw = np.array(e.matrix_world)
            pts.append((co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]).mean(0)); e.to_mesh_clear()
        eyes = Vector((pts[0] + pts[1]) / 2); side = Vector(pts[0] - pts[1]).normalized(); hb = bone(arm, 'Head')
        up = ((arm.matrix_world @ hb.tail) - (arm.matrix_world @ hb.head)).normalized(); fwd = side.cross(up).normalized()
        if fwd.dot(eyes - arm.matrix_world @ hb.head) < 0: fwd = -fwd
        return eyes, fwd
    def V(*a): return Vector(a)
    def J(f, *a): return Vector((JET_X + a[0], jet_y(f) + a[1], JZ + a[2]))      # a point that rides with the hero jet
    def C(f, *a): return Vector((a[0], a[1], chair_z(f) + a[2]))                 # a point that rides with the chair
    e918, f918 = face(918); e1146, f1146 = face(1146); e1174, f1174 = face(1174); fm = (f1146 + f1174).normalized()
    keys = [
        # 15 FOCUS the height ("16,000 feet")
        (840,  V(1.4, -4.4, Z + 2.1), V(0, -.2, Z + .5)),             # still rising with him, looking down past his feet at the land
        (862,  V(6, -15, Z + 11), V(0, 0, Z + 1.5)),
        (884,  V(13, -27, Z + 24), V(0, 0, Z - 1)),                   # crane pull-back: chair small under its balloons, city tiny below
        (906,  V(-12, -33, Z + 31), V(0, 0, Z - 3)),                  #   ... swinging round so the land keeps sliding underneath (never a still frame)
        # 16 FOCUS the jets and the airport ("right into the airspace of ... Airport")
        (918,  e918 + f918 * 3.6 + V(.9, 0, .5), e918 + V(0, 0, .2)),  # travel: dive back in front of him
        (932,  V(4.6, -1.2, Z + 1.9), V(0, -.3, Z + 1.3)),            # wrap-around: round his left side ...
        (946,  V(3.9, 4.2, Z + 2.0), V(-4, -30, Z - 14)),
        (960,  V(1.0, 6.8, Z + 1.8), V(-30, -260, Z - 150)),          # ... to behind him: jets stepping down toward the airport far below
        (1007, V(.41, 3.9, Z + 1.6), V(-95, -900, Z - 520)),           #   (directly behind him: he stays in the upper frame, the airport below)        # over-the-shoulder push toward the airport
    ]
    # 17 FOCUS the pilot ("and pilots reported him to the tower"): outside the jet, riding with it
    j17 = [(1022, (11.5, -27.5, 3.3), (0, -17.6, 3.3)), (1040, (6.0, -21.0, 5.0), (.6, -15.9, 4.25)), (1076, (3.3, -18.9, 4.72), (.56, -15.75, 4.26))]
    for (fa, ca, ta), (fb, cb, tb) in zip(j17[:-1], j17[1:]):
        for f in range(fa, fb + (1 if fb == 1076 else 0), 3 if fb == 1040 else 6):
            k = sstep((f - fa) / float(fb - fa)) if fb == 1040 else 1 - (1 - (f - fa) / float(fb - fa)) ** 1.6
            keys.append((f, J(f, *(Vector(ca).lerp(Vector(cb), k))), J(f, *(Vector(ta).lerp(Vector(tb), k)))))
    keys += [
        # 18 FOCUS time passing, then his frozen face ("After about 45 minutes, frozen and terrified")
        (1082, J(1082, 13, -17, 9), V(0, 0, Z + 2.4)),               # travel: lift up and away from the jet's side (no grazing the fuselage) ...
        (1090, V(-9.5, -7.5, Z + 2.8), V(0, 0, Z + 2.2)),             # travel back to the chair
        (1109, V(-1.0, -12.5, Z + 2.2), V(0, 0, Z + 2.3)),            # slow lateral orbit while the sun and clouds race
        (1128, V(7.2, -9.0, Z + 1.7), V(0, 0, Z + 1.9)),
        (1146, e1146 + fm * .78 + V(0, 0, .05), e1146 + V(0, 0, .0)),  # push in: frost on moustache + glasses
        (1174, e1174 + fm * .50 + V(0, 0, .03), e1174 + V(0, 0, .015)),
        # 19 FOCUS the gun popping balloons, then the chair descending
        (1181, V(-1.45, -.35, Z + 1.15), V(0, -.2, Z + 3.2)),            # travel: swing round his right side looking up at the balloons (his hands take the gun off-frame)
        (1188, V(-1.5, 1.1, Z + 1.05), V(.1, -.5, Z + 2.3)),         # low angle past his right shoulder, up the barrel to the balloons
        (1210, V(-1.8, 1.3, Z + .90), V(.1, -.5, Z + 2.5)),
        (1236, C(1236, -2.7, 1.8, 1.0), C(1236, .1, -.4, 2.6)),
        (1250, C(1250, -8.0, -4.0, 3.0) + V(0, 0, 2), C(1250, 0, 0, 2.2)),        # pull back as they burst
        (1264, C(1264, -15, -17, 5.0) + V(0, 0, 8), C(1264, 0, 0, 2.5)),  # crane out above: the chair sinks away toward the clouds
        (1293, C(1293, -23, -30, 6.0) + V(0, 0, 26), C(1293, 0, 0, 2.5)),
    ]
    anim.key_cam(cam, tgt, [(f, tuple(a), tuple(b)) for f, a, b in sorted(keys, key=lambda k: k[0])],
                 lens_keys=[(840, 22), (906, 26), (918, 30), (946, 28), (960, 30), (1007, 42), (1022, 30), (1040, 48), (1076, 66), (1082, 34), (1090, 28), (1128, 30), (1146, 36), (1174, 44), (1188, 19), (1236, 21), (1264, 36), (1293, 58)])
    S.frame_start, S.frame_end = FRAMES; S.render.fps = FPS
    S['larry'] = arm.name; build.res = dict(larry=(arm, res, [ch, gun_lap, c]), **{k: (v[0], v[1], []) for k, v in crew.items()})
    return S


def check():
    """python -c "import scene_high as H; H.build(); H.check()"  -> mocap.check for every character"""
    out = {}
    for k, (arm, res, obs) in build.res.items():
        obs = [m for o in obs for m in ([o] + descendants(o)) if m.type == 'MESH']
        print('==', k); rep = mocap.check(arm, res, obstacles=obs, every=3, verbose=True); out[k] = {a: (len(b) if hasattr(b, '__len__') else b) for a, b in rep.items()}; print(k, out[k])
    return out
