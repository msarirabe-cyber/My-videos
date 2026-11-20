"""Liquidity short - the whole 26.2 s video (frames 1-786 @30fps).
python -I full_video.py <assets dir> <frames out dir> <res_x> <res_y> <samples> [first last]
Shot list (times from Whisper word timings, build/words.json):
  A  0.00- 2.10 "This rich dude owns a mansion,"        sky dive -> rich dude at the door, arms spread
  B1 2.10- 3.80 "but he isn't really rich."             arc + push-in under the portico, pride -> shrug
  B2 3.80- 5.20 "You see, if he walks into a store"     side tracking shot, walks to the pet shop, door opens
  B3 5.20- 6.40 "to buy a pigeon,"                      inside: pigeon cage foreground, he walks in
  B4 6.40- 8.32 "he can't pay with his mansion."        counter: hands the clerk a mansion photo, clerk pushes it back, shakes head
  C1 8.32-10.50 "His mansion is worth millions,"        gold $5,000,000 tag swings down onto the mansion (pull-back)
  C2 10.50-13.05 "but to turn it into cash, he has to sell it,"  agent knocks the FOR SALE sign in, rich dude next to it
  D  13.05-14.60 "and that can take months."            calendar flips JAN->MAY, rich dude waits on a porch bench
  E1 14.60-16.70 "And this is called liquidity,"        gold LIQUIDITY splashes in, camera pulls back fast
  E2 16.70-19.10 "how fast you can turn something into cash."  speed meter: cash = INSTANT, mansion = MONTHS
  F  19.10-21.55 "So although the mansion may be worth more,"  balance scale: mansion side drops heavily
  G  21.55-23.05 "it's only money on paper,"            close-up: he holds up the deed
  H  23.05-26.20 "but not money in your hand."          shop: customer pays $10, walks out with the cage; push-in on rich dude
"""
import sys, os, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, numpy as np
from mathutils import Vector, Quaternion, Matrix
import liq_scene as L, liq_assets as LA
import mocap, scene_utils as su

args = [a for a in sys.argv if not a.endswith('.py')]
A, OUT, RX, RY, SPP = args[-5], args[-4], int(args[-3]), int(args[-2]), int(args[-1])
if os.environ.get('RANGE'):
    FIRST, LAST = map(int, os.environ['RANGE'].split('-'))
else:
    FIRST, LAST = 1, 786
os.makedirs(OUT, exist_ok=True)
FPS = 30
F = lambda t: int(round(t * FPS)) + 1
V = Vector

su.clear()
scn = bpy.context.scene
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = SPP; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = RX, RY
scn.render.fps = FPS; scn.render.use_motion_blur = False
scn.render.use_persistent_data = True
scn.render.use_simplify = True; scn.render.simplify_subdivision_render = 0
scn.cycles.texture_limit_render = '512'
scn.cycles.max_bounces = 4
scn.view_settings.view_transform = 'AgX'; scn.view_settings.look = 'AgX - Medium High Contrast'; scn.view_settings.exposure = -0.35
scn.frame_start, scn.frame_end = 1, 786

LA.set_root(A)
LA.world_hdri(0.9)
L.build_mansion()
sign = L.for_sale_sign(at=(15.5, -15.0, 0), rot_z=math.radians(-25))
shop = L.build_petshop()
S = L.SHOP
DOOR = S + V((2.9, -4.0, 0))
C = shop['counter']; TOPZ = shop['top_z']
marble = LA.tex_mat('marble_01', 0.6)
RES = {}          # name -> (arm, res, obstacles) for mocap.check


def hips_of(arm):
    return arm.pose.bones[L.bone_name(arm, 'Hips')]


def facing_deg(arm):
    l = arm.matrix_world @ arm.pose.bones[L.bone_name(arm, 'LeftUpLeg')].head
    r = arm.matrix_world @ arm.pose.bones[L.bone_name(arm, 'RightUpLeg')].head
    f = (l - r).cross(V((0, 0, 1)))
    return math.degrees(math.atan2(f.x, -f.y))


def place_motion(root, arm, res, target_xy, face_deg):
    """turn the applied motion (about the start hips) so the character faces `face_deg` at its first frame
    (0=-Y, 90=+X, 180=+Y), then move it so the hips start at target_xy."""
    scn.frame_set(res.frames[0]); bpy.context.view_layer.update()
    cur = facing_deg(arm)
    q = Quaternion((0, 0, 1), math.radians(face_deg - cur))
    root.rotation_mode = 'QUATERNION'
    root.rotation_quaternion = q @ root.rotation_quaternion
    root.location = q @ V(root.location)
    bpy.context.view_layer.update()
    h = arm.matrix_world @ hips_of(arm).head
    root.location += V((target_xy[0] - h.x, target_xy[1] - h.y, 0))
    bpy.context.view_layer.update()
    print('FACING', root.name, round(cur, 1), '->', round(facing_deg(arm), 1), flush=True)


def fix_knees(arm, res):
    """re-solve legs whose knee bends backwards (>3 deg) with the knee pointing forward; ankles stay put"""
    T = res.T; M = res.M.copy(); P = mocap.target_fk(T, M, res.hips)
    flags = mocap.joint_limits(T, P, M)
    n_fixed = 0
    for sd in ('Left', 'Right'):
        bad = flags[sd + 'Knee_backwards']
        iu, il, ia = T.map[sd + 'UpLeg'], T.map[sd + 'Leg'], T.map[sd + 'Foot']
        hp, kn, an = P[:, iu], P[:, il], P[:, ia]
        u, v = kn - hp, an - kn
        fwd = np.cross(P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']], np.array([0, 0, 1.0])); fwd[:, 2] = 0
        fwd /= np.linalg.norm(fwd, axis=-1, keepdims=True) + 1e-9
        side = np.cross(fwd, np.array([0, 0, 1.0]))
        cr = -(np.cross(u, v) * side).sum(-1)
        ang = np.degrees(np.arcsin(np.clip(cr / (np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1) + 1e-9), -1, 1)))
        mask = ang < -3.0
        if not mask.any():
            continue
        pole = (hp + an) / 2 + fwd * 1.0
        nk, na = mocap.two_bone_ik(hp, kn, an, an, pole)
        R1 = mocap.swing(kn - hp, nk - hp)
        kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp)
        an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
        R2 = mocap.swing(an1 - kn1, na - kn1)
        M[mask, iu] = (R1 @ M[:, iu])[mask]
        M[mask, il] = (R2 @ R1 @ M[:, il])[mask]
        n_fixed += int(mask.sum())
    res.M = M
    mocap.write_action(T, M, res.hips, res.frames[0], res.action.name)
    return n_fixed


def character(folder, height, name, dress, items, start, target_xy=None, face=0.0, floor_z=0.0):
    root, arm, meshes = L.load_character(os.path.join(A, folder), height, (0, 0, floor_z), name)
    extra = dress(arm, meshes) if dress else None
    seq = mocap.Sequence(FPS)
    for it in items:
        clip, a, b = it[:3]; kw = it[3] if len(it) > 3 else {}
        seq.add(clip, start=a, end=b, **kw)
    res = mocap.apply(arm, seq, start_frame=start, at=(0, 0), heading=0, floor_z=floor_z)
    if target_xy is not None:
        place_motion(root, arm, res, target_xy, face)
    nk = fix_knees(arm, res)
    lift = mocap.fix_floor(arm, res, every=2)
    print('FIX', name, 'knee frames', nk, 'floor lift cm', round(lift * 100, 1), flush=True)
    return root, arm, meshes, res, extra


def shake_head(arm, res, at_frame, count=2, deg=14.0, cycle=0.5):
    """small head turns (allowed on top of mocap): 'no' shake about the vertical axis"""
    T = res.T; M = res.M.copy()
    f0 = at_frame - res.frames[0]; n = int(count * cycle * FPS)
    t = np.arange(len(M)) - f0
    inside = (t >= 0) & (t < n)
    w = np.where(inside, np.sin(np.clip(t, 0, n) / max(n, 1) * math.pi * count * 2) * np.sin(np.clip(t, 0, n) / max(n, 1) * math.pi), 0.0)
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        ib = T.j(bone)
        if ib is None:
            continue
        R = mocap.rot_axis([0, 0, 1.0], np.radians(deg * share) * w)
        desc = {ib}
        for i in T.order:
            if T.parent[i] in desc:
                desc.add(i)
        for i in desc:
            M[:, i] = R @ M[:, i]
    res.M = M
    mocap.write_action(T, M, res.hips, res.frames[0], res.action.name)


def hide_outside(objs, f_on, f_off):
    """visible (render) only for frames f_on..f_off"""
    for o in objs:
        if o.get('keep_hidden'):
            continue
        o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=f_on)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=f_off + 1)
        if o.animation_data:
            for fc in o.animation_data.action.fcurves:
                if fc.data_path == 'hide_render':
                    for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'


def all_parts(root):
    out = [root]
    for c in root.children_recursive:
        out.append(c)
    return out


def ease_keys(obj):
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            if fc.data_path == 'hide_render':
                continue
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'


# ================================================================ A + B1: mansion porch
r1, arm1, m1, res1, _ = character('rich', 1.82, 'RichMansion', L.dress_rich,
                                  [('cheer', 2.7, 3.95, {'speed': 0.5}), ('shrug', 0.15, 1.7, {'blend': 0.4, 'hold': 0.6})],
                                  1, (0, -1.7), 0.0, 1.2)
RES['rich_porch'] = (arm1, res1, [])

# ================================================================ B2 + B3: street walk into the shop
START2 = V((DOOR.x - 2.2, -8.6, 0))
d2 = (DOOR + V((0, 1.0, 0))) - START2
r2, arm2, m2, res2, _ = character('rich', 1.82, 'RichStreet', L.dress_rich,
                                  [('walk_basic', 0.0, 3.9, {'speed': 1.2}), ('walk_basic', 0.3, 3.9, {'blend': 0.4, 'speed': 1.2})],
                                  F(1.4), (START2.x, START2.y), math.degrees(math.atan2(d2.x, -d2.y)) + 0.0)
RES['rich_walk'] = (arm2, res2, [])

# pigeon (repo model) in its cage
cage = shop['cage']
cz = cage.matrix_world.translation + V((0, 0, cage['floor_z']))
prig, pig, PH = L.load_pigeon(os.path.join(A, 'pigeon_rc'), 0.27, cz, heading_deg=-35)
mw = prig.matrix_world.copy(); prig.parent = cage; prig.matrix_parent_inverse = cage.matrix_world.inverted()
hb, nb, bb = prig.pose.bones['head'], prig.pose.bones['neck'], prig.pose.bones['body']
for f in range(1, 787, 3):
    t = (f - 1) / FPS
    bob = 0.18 * max(0.0, math.sin(2 * math.pi * 1.6 * t)) ** 3                         # head bobs
    tilt = math.radians(28) * (min(1, max(0, (t - 5.7) / 0.25)) - min(1, max(0, (t - 6.6) / 0.3))
                               + min(1, max(0, (t - 7.6) / 0.2)) - min(1, max(0, (t - 8.2) / 0.3)))   # tilts on "pigeon" and "mansion"
    nb.rotation_euler = (bob, 0, 0); nb.keyframe_insert('rotation_euler', frame=f)
    hb.rotation_euler = (-bob * 0.5, tilt, math.radians(10) * math.sin(t * 2.3)); hb.keyframe_insert('rotation_euler', frame=f)
    turn = math.radians(25) * min(1, max(0, (t - 24.0) / 0.5))                          # small turn on the spot (feet stay put)
    ruffle = 1 + 0.06 * max(0.0, math.sin(math.pi * min(1, max(0, (t - 7.2) / 0.35))))   # feather ruffle
    bb.rotation_euler = (0, 0, turn); bb.keyframe_insert('rotation_euler', frame=f)
    bb.scale = (ruffle, ruffle, 1 + (ruffle - 1) * 0.5); bb.keyframe_insert('scale', frame=f)

# door + bell
piv = shop['door_pivot']
piv.rotation_euler = (0, 0, 0); piv.keyframe_insert('rotation_euler', frame=F(4.8))
piv.rotation_euler = (0, 0, math.radians(-95)); piv.keyframe_insert('rotation_euler', frame=F(5.25))
piv.rotation_euler = (0, 0, math.radians(-95)); piv.keyframe_insert('rotation_euler', frame=F(6.2))
piv.rotation_euler = (0, 0, 0); piv.keyframe_insert('rotation_euler', frame=F(6.9))
ease_keys(piv)
bell = shop['bell']
for t0 in (4.8, 25.2):
    for k, f in enumerate(range(F(t0), F(t0 + 1.4), 2)):
        a = math.radians(25) * math.exp(-(k * 2) / 18) * (1 if k % 2 == 0 else -1)
        bell.rotation_euler = (a, 0, 0); bell.keyframe_insert('rotation_euler', frame=f)
bell.rotation_euler = (0, 0, 0); bell.keyframe_insert('rotation_euler', frame=F(23.0))

# ================================================================ B4 (6.4-8.3) + H (23.05-26.2): at the counter
CUST_Y = C.y - 0.375 - 0.42          # customer side, ~0.42 m in front of the counter face
r3, arm3, m3, res3, _ = character('rich', 1.82, 'RichCounter', L.dress_rich,
                                  [('idle_still', 0.5, 1.0), ('pass_object', 1.5, 3.4, {'blend': 0.3}),
                                   ('idle_still', 0.5, 9.0, {'blend': 0.5})],
                                  F(6.2), (C.x + 0.55, CUST_Y), 180.0)
# clerk behind the counter: idle -> reaches across to push the photo back -> head shake "no"
r4, arm4, m4, res4, _ = character('clerk', 1.76, 'Clerk', L.dress_clerk,
                                  [('idle_still', 0.5, 1.6), ('pass_object', 1.6, 3.4, {'blend': 0.3}), ('idle_still', 0.5, 2.5, {'blend': 0.4})],
                                  F(6.2), (C.x + 0.45, C.y + 0.375 + 0.45), 0.0)
shake_head(arm4, res4, F(7.55), count=2, deg=16)
# the photo of the mansion: in his right hand, laid on the counter, pushed back
photo_m = bpy.data.materials.new('photo'); photo_m.use_nodes = True
pimg = os.path.join(HERE, '..', 'outputs', 'checkpoint1_v2', '06_mansion.jpg')
nt = photo_m.node_tree; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(pimg)
nt.links.new(tx.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
photo = L.box('MansionPhoto', (0, 0, 0), (0.16, 0.22, 0.003), photo_m)
L.box('MansionPhotoBorder', (0, 0, -0.002), (0.18, 0.24, 0.002), L.M('tag_white', (0.98, 0.98, 0.98), 0.4), photo)
on_counter_far = C + V((0.5, -0.05, TOPZ + 0.002)); on_counter_near = C + V((0.55, -0.32, TOPZ + 0.002))
cpc = photo.constraints.new('CHILD_OF'); cpc.target = arm3; cpc.subtarget = L.bone_name(arm3, 'RightHand')
cpc.set_inverse_pending = False
scn.frame_set(F(6.4)); bpy.context.view_layer.update()
hand_m = arm3.matrix_world @ arm3.pose.bones[L.bone_name(arm3, 'RightHand')].matrix
cpc.inverse_matrix = hand_m.inverted() @ Matrix.Translation(hand_m.translation + V((0, 0.06, -0.02)))
photo.location = (0, 0, 0)
for f, infl in ((F(6.3), 1.0), (F(7.25), 1.0), (F(7.3), 0.0)):
    cpc.influence = infl; cpc.keyframe_insert('influence', frame=f)
photo.location = on_counter_far; photo.keyframe_insert('location', frame=F(7.3))
photo.location = on_counter_far; photo.keyframe_insert('location', frame=F(7.45))
photo.location = on_counter_near; photo.keyframe_insert('location', frame=F(7.85))   # clerk slides it back
hide_outside([photo] + list(photo.children), F(6.3), F(8.32))
RES['rich_counter'] = (arm3, res3, [])
RES['clerk'] = (arm4, res4, [])

# customer (H): pays $10 at the counter, picks up the cage, walks out
r5, arm5, m5, res5, _ = character('customer', 1.74, 'Customer', L.dress_customer,
                                  [('pay_handover', 2.0, 4.4), ('idle_still', 0.5, 1.0, {'blend': 0.3}),
                                   ('walk_basic', 0.0, 3.0, {'blend': 0.4, 'turn': 180})],
                                  F(22.6), (C.x - 0.25, CUST_Y), 180.0)
RES['customer'] = (arm5, res5, [])
bill_m = L.M('bill_green', (0.45, 0.65, 0.4), 0.5)
bill = L.box('TenBill', C + V((-0.3, -0.25, TOPZ + 0.002)), (0.156, 0.066, 0.002), bill_m)
L.text('TenBillText', '$10', C + V((-0.3, -0.25, TOPZ + 0.004)), 0.035, L.M('bill_ink', (0.1, 0.25, 0.1), 0.5), rot=(0, 0, 0), extrude=0.0005).parent = bill
hide_outside([bill] + list(bill.children), F(23.8), 786)
# cage: he lifts it off the counter by its base with both hands and carries it out (baked, stays upright)
PICK = F(24.25)
cage_home = V(cage.location)
lh_n, rh_n = L.bone_name(arm5, 'LeftHand'), L.bone_name(arm5, 'RightHand')
path = []
for f in range(PICK, 787):
    scn.frame_set(f); bpy.context.view_layer.update()
    l = arm5.matrix_world @ arm5.pose.bones[lh_n].head; r = arm5.matrix_world @ arm5.pose.bones[rh_n].head
    path.append((l + r) / 2 + V((0, 0, -0.04)))
sm = []
for i in range(len(path)):   # light smoothing so the cage doesn't jitter with the hands
    w = path[max(0, i - 3):i + 4]; sm.append(sum(w, V((0, 0, 0))) / len(w))
cage.keyframe_insert('location', frame=PICK - 1)
for i, f in enumerate(range(PICK, 787)):
    k = min(1.0, i / 12.0); k = k * k * (3 - 2 * k)          # eases off the counter over 0.4 s
    target = sm[i]
    pos = cage_home.lerp(target, k)
    pos.z = max(pos.z, cage_home.z if k < 1 else 0.0)        # never dips into the counter
    cage.location = pos; cage.keyframe_insert('location', frame=f)
# register drawer opens when the bill lands
for dm in shop['drawer']:
    p0 = dm.location.copy()
    dm.keyframe_insert('location', frame=F(23.3))
    dm.location = p0 + V((0, 0.0, 0)) + (dm.matrix_world.to_3x3().inverted() @ V((0, -0.18, 0)))
    dm.keyframe_insert('location', frame=F(23.6))
# rich dude in H: same counter instance is still there (idle), holding the deed
deed_h = L.deed(V((0, 0, 0)))
dcon = deed_h.constraints.new('CHILD_OF'); dcon.target = arm3; dcon.subtarget = L.bone_name(arm3, 'RightHand')
scn.frame_set(F(23.1)); bpy.context.view_layer.update()
hm3 = arm3.matrix_world @ arm3.pose.bones[L.bone_name(arm3, 'RightHand')].matrix
dcon.inverse_matrix = hm3.inverted() @ Matrix.Translation(hm3.translation + V((0.02, -0.1, 0.05))) @ Matrix.Rotation(math.radians(20), 4, 'X')
hide_outside(all_parts(deed_h), F(23.05), 786)

# ================================================================ C1: giant price tag swings onto the mansion
tag = L.price_tag_big(V((0, -5.6, 25)))
tag.scale = (2.4, 2.4, 2.4)
tag.rotation_euler = (0, math.radians(-70), 0)
for t, z, ry in ((8.32, 34, -70), (9.0, 19.0, 14), (9.35, 19.0, -7), (9.7, 19.0, 3), (10.5, 19.0, 0)):
    tag.location = (0, -5.6, z); tag.rotation_euler = (0, math.radians(ry), 0)
    tag.keyframe_insert('location', frame=F(t)); tag.keyframe_insert('rotation_euler', frame=F(t))
ease_keys(tag)
string = L.cyl('TagString', (0, -5.6, 20), 0.03, 10, L.M('gold', (1.0, 0.62, 0.12), 0.28, 1.0))
string.parent = tag; string.location = (-3.9, 0, 5.0)
hide_outside(all_parts(tag), F(8.32), F(10.5))

# ================================================================ C2: FOR SALE sign hammered in by the agent
SG = V(sign.location)
sign_top = sign.location.z
for t, dz in ((10.5, 0.0), (10.9, 0.0), (10.95, -0.16), (11.3, -0.16), (11.35, -0.32), (11.7, -0.32), (11.75, -0.45)):
    sign.location.z = dz; sign.keyframe_insert('location', index=2, frame=F(t))
for fc in sign.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
fwd = V((math.sin(math.radians(-25)), -math.cos(math.radians(-25)), 0))   # sign faces this way
r6, arm6, m6, res6, clip6 = character('agent', 1.78, 'Agent', L.dress_agent,
                                      [('two_hand_work', 2.0, 5.0)], F(10.35), (SG.x - 0.55 * fwd.x - 0.75, SG.y + 0.0), 70.0)
hammer, hms = LA.ph('cross_pein_hammer', V((0, 0, 0)), 'Hammer', height=0.3)
hcon = hammer.constraints.new('CHILD_OF'); hcon.target = arm6; hcon.subtarget = L.bone_name(arm6, 'RightHand')
scn.frame_set(F(10.5)); bpy.context.view_layer.update()
hm6 = arm6.matrix_world @ arm6.pose.bones[L.bone_name(arm6, 'RightHand')].matrix
hammer.location = hm6.translation + V((0, 0, -0.12)); bpy.context.view_layer.update()
hcon.inverse_matrix = hm6.inverted()
r7, arm7, m7, res7, _ = character('rich', 1.82, 'RichSign', L.dress_rich,
                                  [('idle_still', 0.5, 3.5)], F(10.35), (SG.x + 1.6, SG.y - 0.6), -40.0)
RES['agent'] = (arm6, res6, []); RES['rich_sign'] = (arm7, res7, [])
for ob in [r6, r7, hammer] + list(hms):
    pass
hide_outside(all_parts(r6) + all_parts(r7) + [hammer] + list(hms), F(10.35), F(13.05))
hide_outside(all_parts(sign), F(10.35), F(13.05))

# ================================================================ D: calendar flips while he waits on a porch bench
cals = []
for i, mon in enumerate(['JAN', 'FEB', 'MAR', 'APR', 'MAY']):
    c = L.calendar(V((2.0, -0.08, 3.25)), month=mon); c.name = f'Cal_{mon}'
    cals.append(c)
flip_t = [13.05, 13.35, 13.65, 13.95, 14.25]
for i, c in enumerate(cals):
    end = F(flip_t[i + 1]) - 1 if i + 1 < len(cals) else F(14.6)
    hide_outside(all_parts(c), F(flip_t[i]), end)
clock, cms = LA.ph('wall_clock', V((3.1, -0.06, 3.35)), 'MansionClock', height=0.45)
hide_outside([clock] + list(cms), F(13.05), F(14.6))
r8, arm8, m8, res8, _ = character('rich', 1.82, 'RichWaiting', L.dress_rich,
                                  [('get_up_from_chair', 0.2, 4.2)], F(13.0), (2.0, -2.5), 0.0, 1.2)
# marble porch bench under him: top just below the lowest hips height while seated
hz, hxy = [], []
for f in range(F(13.0), F(14.6) + 1):
    scn.frame_set(f); h = arm8.matrix_world @ hips_of(arm8).head; hz.append(h.z); hxy.append((h.x, h.y))
seat_top = min(hz) - 0.2
bx, by = sum(x for x, _ in hxy) / len(hxy), sum(y for _, y in hxy) / len(hxy)
bench = [L.box('PorchBench', (bx, by + 0.06, (1.2 + seat_top) / 2), (1.3, 0.46, seat_top - 1.2), marble)]
print('BENCH top', round(seat_top, 3), 'hips min', round(min(hz), 3), flush=True)
print('HANDFIX', round(mocap.fix_hands(arm8, res8, bench) * 100, 1), flush=True)
RES['rich_waiting'] = (arm8, res8, bench)
hide_outside(all_parts(r8) + list(bench), F(13.0), F(14.6))
hide_outside(all_parts(r1), 1, F(3.8))

# ================================================================ E1: LIQUIDITY title, E2: speed meter
gold = L.M('gold', (1.0, 0.62, 0.12), 0.28, 1.0)
water = L.M('water', (0.45, 0.75, 0.9), 0.02, 0.0, 0, 1, 0.85)
TT = V((0, -42, 17.0))
title = L.text('LiquidityTitle', 'LIQUIDITY', TT, 2.2, gold, extrude=0.35)
for t, s in ((14.6, 0.01), (14.95, 1.18), (15.15, 0.94), (15.35, 1.0), (16.7, 1.04)):
    title.scale = (s, s, s); title.keyframe_insert('scale', frame=F(t))
ease_keys(title)
drops = []
rng = np.random.default_rng(3)
for k in range(26):
    dv = V((rng.uniform(-1, 1), rng.uniform(-0.6, 0.2), rng.uniform(-0.4, 1))).normalized()
    d = L.sphere(f'Drop{k}', TT, rng.uniform(0.35, 0.8), water, (1, 1, 1.4))
    d.location = TT; d.scale = (0.01,) * 3; d.keyframe_insert('location', frame=F(14.75)); d.keyframe_insert('scale', frame=F(14.75))
    d.location = TT + dv * rng.uniform(3, 7); d.scale = (1,) * 3; d.keyframe_insert('location', frame=F(15.2)); d.keyframe_insert('scale', frame=F(15.2))
    d.location = TT + dv * rng.uniform(5, 9) + V((0, 0, -3)); d.scale = (0.01,) * 3; d.keyframe_insert('location', frame=F(15.9)); d.keyframe_insert('scale', frame=F(15.9))
    drops.append(d)
hide_outside([title] + drops, F(14.6), F(16.7))

M0 = V((-30, -40, 0))   # speed meter on the lawn
meter = []
def mb(name, c, s, m): o = L.box(name, M0 + V(c), s, m); meter.append(o); return o
dial_m = L.M('dial_white', (0.97, 0.97, 0.95), 0.4); green = L.M('meter_green', (0.1, 0.6, 0.25), 0.4); red = L.M('meter_red', (0.85, 0.12, 0.1), 0.4)
mb('MeterBase', (0, 0, 0.6), (5.8, 1.0, 1.2), L.M('meter_dark', (0.08, 0.09, 0.1), 0.4))
for k in range(19):   # dial arc segments, green (left) to red (right)
    a = math.pi * k / 18
    seg = L.box(f'Arc{k}', (0, 0, 0), (0.42, 0.25, 0.22),
                green if k < 7 else (L.M('meter_yel', (0.95, 0.75, 0.1), 0.4) if k < 12 else red))
    seg.location = M0 + V((-2.4 * math.cos(a), -0.1, 1.2 + 2.4 * math.sin(a)))
    seg.rotation_euler = (0, -(math.pi / 2 - a), 0); meter.append(seg)
for txt, x, col in (('INSTANT', -2.6, green), ('MONTHS', 2.6, red)):
    meter.append(L.text(f'Lbl{txt}', txt, M0 + V((x, -0.55, 0.6)), 0.42, L.M('white_text', (1, 1, 1), 0.4), extrude=0.05))
needle_piv = bpy.data.objects.new('NeedlePivot', None); L.link(needle_piv); needle_piv.location = M0 + V((0, -0.3, 1.2)); meter.append(needle_piv)
needle = L.box('Needle', (0, 0, 1.0), (0.12, 0.08, 2.0), L.M('needle', (0.05, 0.05, 0.05), 0.3), needle_piv); meter.append(needle)
hub = L.cyl('Hub', M0 + V((0, -0.35, 1.2)), 0.22, 0.12, gold, 24, rot=(math.radians(90), 0, 0)); meter.append(hub)
for t, ang in ((16.7, 0), (17.1, 0), (17.45, 78), (17.9, 72), (18.25, -80), (18.6, -74), (19.1, -78)):
    needle_piv.rotation_euler = (0, math.radians(-ang), 0); needle_piv.keyframe_insert('rotation_euler', frame=F(t))
ease_keys(needle_piv)
stack = L.cash_stack('MeterCash', M0 + V((-3.6, -1.0, 1.2)), 30); stack.scale = (7, 7, 7); meter += all_parts(stack)


def mini_mansion(name, at, s=1.0):
    root = bpy.data.objects.new(name, None); L.link(root); root.location = at; root.scale = (s, s, s)
    wm = LA.tex_mat('white_stucco', 0.35)
    for nm, c, sz, m in (('b', (0, 0, 0.5), (2.0, 1.0, 1.0), wm), ('r', (0, 0, 1.08), (2.1, 1.1, 0.16), marble),
                         ('p', (0, -0.62, 0.55), (0.8, 0.25, 1.1), marble), ('d', (0, -0.76, 0.3), (0.22, 0.02, 0.45), L.M('door_wood', (0.22, 0.12, 0.07), 0.4))):
        L.box(f'{name}_{nm}', c, sz, m, root)
    for i in range(4):
        L.cyl(f'{name}_c{i}', (-0.33 + i * 0.22, -0.72, 0.5), 0.045, 1.0, marble, 12).parent = root
    for x in (-0.7, -0.45, 0.45, 0.7):
        L.box(f'{name}_w{x}', (x, -0.51, 0.6), (0.16, 0.02, 0.24), L.M('glass', (0.25, 0.42, 0.6)), root)
    return root


mm1 = mini_mansion('MeterMansion', M0 + V((3.7, -0.9, 1.2)), 0.75); meter += all_parts(mm1)
hide_outside(meter, F(16.7), F(19.1))

# ================================================================ F: balance scale
SC = V((32, -40, 0))
scale_root, beam, pans = L.balance_scale(SC)
mmS = mini_mansion('ScaleMansion', V((0, 0, 0)), 1.5)
mmS.parent = pans[0]; mmS.location = (0, 0, -3.25 + 0.075)
cashS = L.cash_stack('ScaleCash', V((0, 0, 0)), 20); cashS.parent = pans[1]; cashS.location = (0, 0, -3.25 + 0.075); cashS.scale = (9, 9, 9)
for t, ang in ((19.1, 6), (19.6, 6), (20.0, -17), (20.15, -14), (20.3, -16), (21.55, -16)):
    beam.rotation_euler = (0, math.radians(ang), 0); beam.keyframe_insert('rotation_euler', frame=F(t))
    for h in pans:
        h.rotation_euler = (0, math.radians(-ang), 0); h.keyframe_insert('rotation_euler', frame=F(t))
ease_keys(beam); [ease_keys(h) for h in pans]
hide_outside(all_parts(scale_root), F(19.1), F(21.55))

# ================================================================ G: holding the deed (close-up), fountain behind
r9, arm9, m9, res9, _ = character('rich', 1.82, 'RichDeed', L.dress_rich,
                                  [('look_at_device', 2.4, 3.6, {'speed': 0.8})], F(21.4), (0.0, -11.0), 0.0)
deed_g = L.deed(V((0, 0, 0)))
gcon = deed_g.constraints.new('CHILD_OF'); gcon.target = arm9; gcon.subtarget = L.bone_name(arm9, 'RightHand')
scn.frame_set(F(22.2)); bpy.context.view_layer.update()
lh = arm9.matrix_world @ arm9.pose.bones[L.bone_name(arm9, 'LeftHand')].head
rh = arm9.matrix_world @ arm9.pose.bones[L.bone_name(arm9, 'RightHand')].head
hmg = arm9.matrix_world @ arm9.pose.bones[L.bone_name(arm9, 'RightHand')].matrix
mid = (lh + rh) / 2
deed_g.location = mid + V((0, -0.05, 0.03)); bpy.context.view_layer.update()
gcon.inverse_matrix = hmg.inverted()
RES['rich_deed'] = (arm9, res9, [])
hide_outside(all_parts(r9) + all_parts(deed_g), F(21.4), F(23.05))

# instances that only belong to their own shots
hide_outside(all_parts(r2), 1, F(6.4))
hide_outside(all_parts(r3) + all_parts(r4), F(6.2), 786)
hide_outside(all_parts(r5), F(22.6), 786)
for m in L.CITY:
    m.hide_render = True; m.keyframe_insert('hide_render', frame=1)
    m.hide_render = False; m.keyframe_insert('hide_render', frame=F(3.8))
    m.hide_render = True; m.keyframe_insert('hide_render', frame=F(8.32))
    m.hide_render = False; m.keyframe_insert('hide_render', frame=F(23.05))


# ================================================================ cameras (eased, never fully still, no repeats back-to-back)
def make_cam(name, keys, lens_keys):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name)); scn.collection.objects.link(cam)
    tgt = bpy.data.objects.new(name + '_tgt', None); scn.collection.objects.link(tgt)
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    cam.data.clip_end = 3000; cam.data.clip_start = 0.05
    for t, loc, look in keys:
        cam.location = loc; cam.keyframe_insert('location', frame=F(t))
        tgt.location = look; tgt.keyframe_insert('location', frame=F(t))
    for t, lens in lens_keys:
        cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=F(t))
    for ob in (cam, tgt, cam.data):
        ease_keys(ob)
    return cam


CAMS = [
    (0.0, make_cam('CamA', [(0.0, V((-14, -72, 46)), V((0, -6, 4))), (0.9, V((-6, -31, 14)), V((0, -15, 1.5))),
                            (1.5, V((-2.4, -17.5, 4.4)), V((0, -2, 2.6))), (2.1, V((0.3, -8.2, 2.75)), V((0, -1.7, 2.45)))],
                   [(0.0, 22), (1.5, 24), (2.1, 30)])),
    (2.1, make_cam('CamB1', [(2.1, V((-0.55, -4.1, 2.55)), V((0, -1.7, 2.7))), (3.8, V((0.45, -3.25, 2.8)), V((0, -1.7, 2.82)))],
                   [(2.1, 32), (3.8, 45)])),
    (3.8, make_cam('CamB2', [(3.8, V((397.9, -7.3, 1.6)), V((401.8, -5.6, 1.15))), (5.2, V((399.4, -6.2, 1.7)), V((402.8, -3.6, 1.2)))],
                   [(3.8, 26), (5.2, 26)])),
    (5.2, make_cam('CamB3', [(5.2, S + V((-1.9, 1.55, 1.5)), S + V((2.9, -4.0, 1.25))), (6.4, S + V((-1.7, 1.25, 1.45)), S + V((2.5, -3.2, 1.2)))],
                   [(5.2, 24), (6.4, 26)])),
    # B4: low side view along the counter, quick pan from the handover to the clerk's face
    (6.4, make_cam('CamB4', [(6.4, C + V((2.4, -1.9, 1.5)), C + V((0.5, -0.2, 1.25))), (7.4, C + V((2.2, -1.5, 1.55)), C + V((0.45, 0.2, 1.4))),
                             (8.32, C + V((2.0, -1.2, 1.6)), C + V((0.4, 0.75, 1.6)))],
                   [(6.4, 26), (8.32, 32)])),
    # C1: fast pull-back from the mansion door to the whole house as the tag drops
    (8.32, make_cam('CamC1', [(8.32, V((2.6, -10, 3.0)), V((0, 0, 7))), (9.2, V((6.0, -32, 7.5)), V((0, -2, 11))), (10.5, V((6.5, -45, 9.0)), V((0, -2, 12)))],
                    [(8.32, 26), (10.5, 26)])),
    # C2: low orbit around the sign
    (10.5, make_cam('CamC2', [(10.5, SG + V((-3.5, -4.2, 1.0)), SG + V((0.2, 0, 1.1))), (13.05, SG + V((1.8, -5.0, 1.4)), SG + V((0.6, 0, 1.15)))],
                    [(10.5, 28), (13.05, 30)])),
    # D: slow creep toward calendar + waiting man (a rise)
    (13.05, make_cam('CamD', [(13.05, V((2.0, -6.8, 1.9)), V((2.0, -1.0, 2.35))), (14.6, V((2.05, -6.0, 2.6)), V((2.0, -1.0, 2.55)))],
                     [(13.05, 30), (14.6, 32)])),
    # E1: fast pull-back from the gold title
    (14.6, make_cam('CamE1', [(14.6, TT + V((0, -19, 0.2)), TT), (15.4, TT + V((0, -27, 0.8)), TT), (16.7, TT + V((-1.5, -31, 1.3)), TT)],
                    [(14.6, 24), (16.7, 26)])),
    # E2: pan across the meter, left (cash) to right (mansion)
    (16.7, make_cam('CamE2', [(16.7, M0 + V((-2.6, -9.5, 2.6)), M0 + V((-1.8, 0, 2.0))), (19.1, M0 + V((2.4, -9.5, 2.5)), M0 + V((1.8, 0, 2.0)))],
                    [(16.7, 28), (19.1, 28)])),
    # F: rise up beside the scale
    (19.1, make_cam('CamF', [(19.1, SC + V((-3, -15, 2.0)), SC + V((0, 0, 4.8))), (21.55, SC + V((-1.5, -14, 5.2)), SC + V((0, 0, 5.2)))],
                    [(19.1, 30), (21.55, 30)])),
    # G: close-up on the deed and his face, slow push
    (21.55, make_cam('CamG', [(21.55, V((0.4, -13.9, 1.45)), V((0, -11.0, 1.45))), (23.05, V((0.25, -13.4, 1.5)), V((0, -11.0, 1.5)))],
                     [(21.55, 40), (23.05, 44)])),
    # H: wide on the counter as the customer pays and leaves, then a slow push to the rich dude's face
    (23.05, make_cam('CamH', [(23.05, C + V((1.5, 1.05, 1.75)), C + V((-0.3, -1.2, 1.3))), (24.6, C + V((1.3, 0.95, 1.72)), C + V((-0.2, -1.9, 1.35))),
                              (26.2, C + V((0.85, 0.7, 1.7)), C + V((0.55, -0.83, 1.62)))],
                     [(23.05, 24), (24.6, 26), (26.2, 40)])),
]
for t, cam in CAMS:
    m = scn.timeline_markers.new(cam.name, frame=F(t)); m.camera = cam
scn.camera = CAMS[0][1]

# ================================================================ mocap checks (section 11)
if os.environ.get('CHECK'):
    import json
    rep = {}
    for k, (arm, res, obs) in RES.items():
        r = mocap.check(arm, res, obstacles=obs, every=3, verbose=False)
        rep[k] = {kk: (v if not hasattr(v, 'tolist') else v.tolist()) for kk, v in r.items()} if isinstance(r, dict) else str(r)
        print('CHECK', k, {kk: (len(v) if isinstance(v, (list, dict)) else v) for kk, v in (r.items() if isinstance(r, dict) else [])}, flush=True)
    json.dump(rep, open(os.path.join(OUT, 'mocap_check.json'), 'w'), indent=1, default=str)

# ================================================================ render
SLOW0 = 1.4   # owner: start closer to his face, slowed down
t0 = time.time()
frames = list(map(int, os.environ['FRAMES'].split(','))) if os.environ.get('FRAMES') else range(FIRST, LAST + 1)
for f in frames:
    p = os.path.join(OUT, f'f{f:04d}.png')
    if os.path.exists(p) and not os.environ.get('FORCE'):
        continue
    if SLOW0 and f <= F(2.1) - 1:   # opening slow-mo: 0-2.1 s shows source 1.4-2.1 s (3x slower)
        src = F(SLOW0) + (f - 1) * (F(2.1) - F(SLOW0)) / (F(2.1) - 1)
        scn.frame_set(int(src), subframe=src - int(src))
    else:
        scn.frame_set(f)
    scn.render.filepath = p; bpy.ops.render.render(write_still=True)
print('RENDER_SECONDS', round(time.time() - t0, 1), flush=True)
