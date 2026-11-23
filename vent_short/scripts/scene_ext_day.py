# executed inside scene.py (same namespace) for MODE 'lapse' (15.0-17.5 s) and 'day' (26.1-35.5 s)
import json as _json
from mathutils import Matrix
from shotlib import render_loop, bone_pos, body_points, vis, char_objs
from mathutils.bvhtree import BVHTree
EV = _json.load(open(REPO + '/vent_short/build/intro_events.json'))
rx, ry, spacing, K = EV['ladder']
W.wall_ladder(rx + 0.0175, ry, SW, RZ + 0.25, wall_x=4.95, rung_z=EV['rung_z'], spacing=spacing)
pack = P.backpack('pack_roof'); pack.rotation_euler = (math.radians(90), 0, math.radians(-30))
pack.location = (VX - 0.95, VY - 0.95, RZ + 0.2); bpy.context.view_layer.update()
pmn, pmx = bounds([c for c in pack.children_recursive if c.type == 'MESH']); pack.location.z += RZ + 0.02 - pmn.z
cam = camera('Cam', 30); scn.camera = cam
mouth = Vector((VX, VY + 0.15, RZ + 0.35))

def world_cycle(f_a, f_b):
    """night -> morning: one world with both skies, blend keyed between frames f_a..f_b"""
    w = bpy.data.worlds.new('cycle'); scn.world = w; w.use_nodes = True; nt = w.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_WORLD': nt.nodes.remove(n)
    out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
    e1 = nt.nodes.new('ShaderNodeTexEnvironment'); e1.image = bpy.data.images.load(W.PH + '/hdris/moonlit_golf.hdr', check_existing=True)
    e2 = nt.nodes.new('ShaderNodeTexEnvironment'); e2.image = bpy.data.images.load(W.PH + '/hdris/qwantani_morning_puresky.hdr', check_existing=True)
    tint = nt.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = 1
    tint.inputs[7].default_value = (0.55, 0.7, 1.0, 1); nt.links.new(e1.outputs[0], tint.inputs[6])
    b1 = nt.nodes.new('ShaderNodeBackground'); b1.inputs[1].default_value = 0.12; nt.links.new(tint.outputs[2], b1.inputs[0])
    b2 = nt.nodes.new('ShaderNodeBackground'); b2.inputs[1].default_value = 0.9; nt.links.new(e2.outputs[0], b2.inputs[0])
    sky = nt.nodes.new('ShaderNodeBackground'); tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs['Z'], ramp.inputs[0])
    ramp.color_ramp.elements[0].position = 0.5; ramp.color_ramp.elements[0].color = (0.035, 0.055, 0.12, 1)
    ramp.color_ramp.elements[1].position = 0.85; ramp.color_ramp.elements[1].color = (0.006, 0.01, 0.03, 1)
    nt.links.new(ramp.outputs[0], sky.inputs[0])
    lp = nt.nodes.new('ShaderNodeLightPath'); camN = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], camN.inputs[0]); nt.links.new(b1.outputs[0], camN.inputs[1]); nt.links.new(sky.outputs[0], camN.inputs[2])
    mixS = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(camN.outputs[0], mixS.inputs[1]); nt.links.new(b2.outputs[0], mixS.inputs[2])
    nt.links.new(mixS.outputs[0], out.inputs['Surface'])
    fac = mixS.inputs[0]
    fac.default_value = 0.0; fac.keyframe_insert('default_value', frame=f_a)
    fac.default_value = 1.0; fac.keyframe_insert('default_value', frame=f_b)
    return fac

def key_energy(l, pairs):
    for f, e in pairs:
        l.data.energy = e; l.data.keyframe_insert('energy', frame=f)

if MODE == 'lapse':
    # ---- shot 8 (15.0-17.5): FOCUS the sky over the open vent - moon moves, sky turns to morning. Gentle crane up
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT' and o.name.startswith('moon'): bpy.data.objects.remove(o)
    LA, LB = fr(15.55), fr(17.1)
    world_cycle(LA, LB)
    moonL = light('SUN', (0, 0, 30), 0.6, (0.55, 0.68, 1.0), rot=(math.radians(50), 0, math.radians(-35)), name='moonL')
    key_energy(moonL, [(LA, 0.6), (LB, 0.0)])
    sunL = light('SUN', (0, 0, 30), 0.0, (1.0, 0.85, 0.7), rot=(math.radians(78), 0, math.radians(-60)), name='sunL')
    key_energy(sunL, [(LA, 0.0), (LB, 3.2)])
    sunL.rotation_euler = (math.radians(80), 0, math.radians(-60)); sunL.keyframe_insert('rotation_euler', frame=LA)
    sunL.rotation_euler = (math.radians(62), 0, math.radians(-40)); sunL.keyframe_insert('rotation_euler', frame=LB)
    for l in lamps + [secl]: key_energy(l, [(LA, l.data.energy), (LB, 0.0)])
    camK = [(14.85, Vector((VX + 1.4, VY - 1.9, RZ + 1.3)), mouth, 28, 0),
            (17.6, Vector((VX + 1.0, VY - 2.6, RZ + 3.6)), mouth + Vector((0, 0.1, 0)), 26, 0, 'inout')]
    bake(cam, camK, 445, 530, FPS)
    # moon slides across the sky and fades
    dv = (mouth + Vector((0, 0.3, 1.5)) - camK[0][1]).normalized()
    md.location = camK[0][1] + (dv + Vector((-0.25, 0, 0.12))).normalized() * 160; md.keyframe_insert('location', frame=445)
    md.location = camK[1][1] + (dv + Vector((0.3, 0, -0.02))).normalized() * 160; md.keyframe_insert('location', frame=LB)
    em = mm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    em.default_value = 6.0; em.keyframe_insert('default_value', frame=LA); em.default_value = 0.0; em.keyframe_insert('default_value', frame=LB)
    md.hide_render = False; md.keyframe_insert('hide_render', frame=LB); md.hide_render = True; md.keyframe_insert('hide_render', frame=LB + 1)
    print('build', round(time.time() - t0), 's')
    render_loop(scn, t0)
    raise SystemExit

# ================= DAY (26.1-35.5 s) =================
for o in list(bpy.data.objects):
    if o.type == 'LIGHT' and o.name.startswith('moon'): bpy.data.objects.remove(o)
md.hide_render = True
for l in lamps + [secl, alley]: l.data.energy = 0.0
sun = W.morning(0.9)
D0_, D1_ = 778, 1065
# vehicles
pcar, pobjs = W.police_car((-3.2, -8.25, 0.19), rot_z=90)
ftruck, _ = W.fire_truck((8.0, -11.2, 0.19), rot_z=0)
interior_m = [o for o in pobjs if o.type == 'MESH' and o.name.startswith('interior')][0]
dg = bpy.context.evaluated_depsgraph_get()
bvh = BVHTree.FromObject(interior_m, dg); mwi = interior_m.matrix_world.inverted()
SEAT_X, SEAT_Y = -3.95, -7.88
hit = bvh.ray_cast(mwi @ Vector((SEAT_X, SEAT_Y, 1.3)), (mwi.to_3x3() @ Vector((0, 0, -1))).normalized())
SEAT_Z = 0.745   # rear cushion top (measured profile below)
prof = []
for xx in np.arange(-4.9, -2.1, 0.1):
    hh = bvh.ray_cast(mwi @ Vector((xx, SEAT_Y, 1.35)), (mwi.to_3x3() @ Vector((0, 0, -1))).normalized())
    prof.append((round(float(xx), 1), round((interior_m.matrix_world @ hh[0]).z, 2) if hh[0] is not None else None))
print('seat profile', prof)
print('back seat top', round(SEAT_Z, 3))
if '--probe' in args: raise SystemExit
# --- workers waving bye bye on the sidewalk
wm_root, wm_arm, _ = roles.worker_m('worker_m'); wf_root, wf_arm, _ = roles.worker_f('worker_f')
def stand(arm, at, head, items, start_t, floor):
    seq = mocap.Sequence(FPS)
    for i, it in enumerate(items): seq.add(*it[:3], blend=0.4 if i else 0.3)
    anim.lift_to(arm, floor)
    return mocap.apply(arm, seq, start_frame=fr(start_t), at=at, heading=head, floor_z=floor)
res_wm = stand(wm_arm, (-0.9, -5.85), -48, [('idle_still', 2.0, 3.0), ('wave', 0.6, 5.0), ('idle_still', 3.0, 8.0)], 25.9, SW)
res_wf = stand(wf_arm, (0.1, -5.95), -40, [('idle_still', 4.0, 4.8), ('wave', 1.2, 5.4), ('idle_still', 5.0, 9.0)], 25.9, SW)
anim.add_joint_limits(wm_arm, res_wm); anim.add_joint_limits(wf_arm, res_wf)
# --- the idiot (dusty, cuffed) at the car's back door, the officer holding his arm
h_root, h_arm, _ = roles.idiot('idiotH', dusty=True, pack=False)
res_h = stand(h_arm, (SEAT_X + 0.1, -6.95), 180, [('two_hand_work', 3.0, 6.5)], 25.9, 0.19)
o_root, o_arm, _ = roles.police('officer')
res_o = stand(o_arm, (SEAT_X + 0.75, -6.75), 235, [('idle_still', 1.0, 4.0)], 25.9, 0.19)
# --- in the back seat (27.4 s on): seated capture held, parented to the car
h2_root, h2_arm, _ = roles.idiot('idiotH2', dusty=True, pack=False)
seqS = mocap.Sequence(FPS); seqS.add('get_up_from_chair', 1.6, 2.2, hold=9.0)
anim.lift_to(h2_arm, 0.0)
res_s = mocap.apply(h2_arm, seqS, start_frame=fr(27.0), at=(0, 0), heading=90, floor_z=0.0)
pts = body_points(h2_arm, fr(28.0), 2)
hip = bone_pos(h2_arm, 'Hips', fr(28.0))
under = pts[(np.abs(pts[:, 0] - hip.x) < 0.12) & (np.abs(pts[:, 1] - hip.y) < 0.12)]
butt = float(under[:, 2].min()) if len(under) else hip.z - 0.12
h2_root.location += Vector((SEAT_X - hip.x + 0.05, SEAT_Y - hip.y, SEAT_Z - 0.1 - butt))   # sinks 10 cm into the soft cushion
bpy.context.view_layer.update()
print('seated butt at', round(SEAT_Z, 2))
# cuffs on both copies' wrists
def cuff(arm, f, name):
    from chars import attach as _att, bone as _bn
    steel = mat(name + '_steel', (0.78, 0.78, 0.77), 0.2, 1.0); parts = []
    for side, bn in (('L', 'LeftHand'), ('R', 'RightHand')):
        wpos = bone_pos(arm, bn, f); hd_ = bone_pos(arm, bn, f, tail=True); dh = (hd_ - wpos).normalized()
        ring = P.cyl(f'{name}_{side}', 0.042, 0.022, 32, steel)
        hole = P.cyl(f'{name}_{side}_h', 0.032, 0.05, 32); hole.hide_render = hole.hide_viewport = True
        bo = ring.modifiers.new('h', 'BOOLEAN'); bo.object = hole; bo.operation = 'DIFFERENCE'; hole.parent = ring
        ring.rotation_euler = dh.to_track_quat('Z', 'Y').to_euler(); ring.location = wpos + dh * 0.035
        _att(ring, arm, _bn(arm, bn).name); parts.append(ring)
    return parts
# the officer drives: a second copy seated at the wheel (driving capture), from 27.6 s
o2_root, o2_arm, _ = roles.police('officer2')
seqD2 = mocap.Sequence(FPS); seqD2.add('get_up_from_chair', 1.6, 2.2, hold=9.0)
anim.lift_to(o2_arm, 0.0)
res_d2 = mocap.apply(o2_arm, seqD2, start_frame=fr(27.0), at=(0, 0), heading=90, floor_z=0.0)
pts2 = body_points(o2_arm, fr(28.0), 2); hip2 = bone_pos(o2_arm, 'Hips', fr(28.0))
und2 = pts2[(np.abs(pts2[:, 0] - hip2.x) < 0.12) & (np.abs(pts2[:, 1] - hip2.y) < 0.12)]
butt2 = float(und2[:, 2].min()) if len(und2) else hip2.z - 0.12
o2_root.location += Vector((-2.95 - hip2.x, SEAT_Y - hip2.y, 0.62 - 0.06 - butt2))
bpy.context.view_layer.update()
o2_root.parent = pcar; o2_root.matrix_parent_inverse = pcar.matrix_world.inverted()
cuff(h_arm, fr(26.5), 'cuffH')
cuff(h2_arm, fr(28.0), 'cuffH2')
# officer's hand on his upper arm
To, Th = res_o.T, res_h.T
Po = mocap.target_fk(To, res_o.M, res_o.hips); Ph = mocap.target_fk(Th, res_h.M, res_h.hips)
n_ = min(len(Po), len(Ph))
sd = 'Left' if np.linalg.norm(Po[0, To.map['LeftHand']] - Ph[0, Th.map['RightArm']]) < np.linalg.norm(Po[0, To.map['RightHand']] - Ph[0, Th.map['RightArm']]) else 'Right'
tg_side = 'Right' if np.linalg.norm(Ph[0, Th.map['RightArm']] - Po[0, To.map['Hips']]) < np.linalg.norm(Ph[0, Th.map['LeftArm']] - Po[0, To.map['Hips']]) else 'Left'
grip = Ph[:n_, Th.map[tg_side + 'ForeArm']] + (Ph[:n_, Th.map[tg_side + 'Arm']] - Ph[:n_, Th.map[tg_side + 'ForeArm']]) * 0.35
tow = Po[:n_, To.map['Hips']] - grip; tow[:, 2] = 0; tow /= np.maximum(1e-6, np.linalg.norm(tow, axis=1, keepdims=True))
grip = grip + tow * 0.06
res_o.M = mocap.arm_ik(To, res_o.M, res_o.hips, sd, grip if len(Po) == n_ else np.vstack([grip, np.repeat(grip[-1:], len(Po) - n_, 0)]))
mocap.write_action(To, res_o.M, res_o.hips, res_o.frames[0], res_o.action.name)
for a_, r_ in ((o_arm, res_o), (h_arm, res_h), (h2_arm, res_s), (o2_arm, res_d2)): anim.add_joint_limits(a_, r_)
# car drives off (east) 29.8-31.9 s, he rides in the back
DR0, DR1 = fr(29.8), fr(31.9)
h2_root.parent = pcar; h2_root.matrix_parent_inverse = pcar.matrix_world.inverted()
x0c = pcar.location.x
for f in range(DR0, DR1 + 30):
    u = (f - DR0) / (DR1 - DR0); d = 9.5 * (u * u if u < 1 else 1 + 2 * (u - 1))
    pcar.location.x = x0c + d; pcar.keyframe_insert('location', index=0, frame=f)
wheels = [o for o in pobjs if o.name.startswith('CrownVic_Wheel_') and o.type == 'MESH']
for wo in wheels:
    wo.rotation_mode = 'QUATERNION'
for f in range(DR0 - 1, DR1 + 30):
    scn.frame_set(f)
    u = (f - DR0) / (DR1 - DR0); d = 0.0 if f < DR0 else 9.5 * (u * u if u < 1 else 1 + 2 * (u - 1))
    ang = -d / 0.31
    for wo in wheels:
        if '_m0' not in wo:
            wo['_m0'] = [list(r) for r in (pcar.matrix_world.inverted() @ wo.matrix_world)]
        m0 = Matrix(wo['_m0'])
        c = Vector(np.mean([m0 @ Vector(v) for v in wo.data.vertices[0:1]], 0)) if False else m0 @ (sum((Vector(cc) for cc in wo.bound_box), Vector()) / 8)
        R = Matrix.Translation(c) @ Matrix.Rotation(ang, 4, 'Y') @ Matrix.Translation(-c)
        wo.matrix_world = pcar.matrix_world @ R @ m0
        wo.keyframe_insert('location', frame=f); wo.keyframe_insert('rotation_quaternion', frame=f); wo.keyframe_insert('scale', frame=f)
vis(char_objs(h_root), [(D0_, fr(27.6))]); vis(char_objs(h2_root), [(fr(27.6), D1_)])
vis(char_objs(o_root), [(D0_, fr(27.6))]); vis(char_objs(o2_root), [(fr(27.6), D1_)])
# ---- camera: shots 13-16
wmid = (bone_pos(wm_arm, 'Spine1', fr(26.4)) + bone_pos(wf_arm, 'Spine1', fr(26.4))) / 2
hface = bone_pos(h2_arm, 'Head', fr(28.4))
fl_ = light('AREA', tuple(hface + Vector((0.9, 0.9, 0.3))), 40, (1.0, 0.92, 0.82), size=0.6, name='car_face_fill'); aim_light(fl_, hface)
vis([fl_], [(fr(27.6), fr(29.9))])
carc = Vector((-3.2, -8.25, 1.0))
hseat = bone_pos(h2_arm, 'Head', fr(28.4)); print('seated head', tuple(round(v, 2) for v in hseat))
keys = [
    # 13 FOCUS: the workers waving bye bye, then him at the police car. Slow pull-back
    (25.95, wmid + Vector((-1.3, -2.0, 0.3)), wmid + Vector((0, 0, 0.25)), 34, 0),
    (27.35, wmid + Vector((-1.9, -4.6, 0.55)), (wmid + carc) / 2 + Vector((0, 0, 0.35)), 28, 0, 'out'),
    # 14 FOCUS: his sad face in the back seat. Glide to the window, slow push
    (27.75, Vector((-2.6, -6.2, 2.5)), hface + Vector((0.3, 0, 0)), 34, 0, 'soft'),
    (28.25, hface + Vector((1.0, 1.15, 0.08)), hface, 40, 0, 'out'),
    (29.6, hface + Vector((0.8, 0.9, 0.05)), hface, 40, 0, 'lin'),
    # 15 FOCUS: the police car driving off. Slow slide along with it, then let it go
    (29.95, carc + Vector((0.4, 0.0, 2.6)), carc + Vector((0.9, -1.0, 0.0)), 30, 0, 'soft'),
    (30.45, carc + Vector((0.6, -3.2, 0.5)), carc + Vector((0.9, 0, 0)), 28, 0, 'inout'),
    (31.8, carc + Vector((2.6, -3.4, 0.7)), carc + Vector((6.5, 0, 0.1)), 28, 0, 'lin'),
    # 16 FOCUS: the open vent on the store roof. Gentle crane up, then slow overhead rotate to the end
    (32.6, Vector((2.0, -9.5, 11.2)), Vector((VX, VY - 0.5, RZ)), 26, 0, 'soft'),
    (33.4, Vector((VX + 2.3, VY - 5.2, RZ + 3.4)), mouth, 26, 0, 'inout'),
    (35.6, Vector((VX + 0.8, VY - 1.2, RZ + 4.6)), mouth + Vector((0, 0.2, 0)), 26, 12, 'lin'),
]
bake(cam, keys, D0_, D1_, FPS)
print('build', round(time.time() - t0), 's')
render_loop(scn, t0)
raise SystemExit
