"""iq30 scene 2, shot 4 (6.70-10.60): the clock lands on a trash-can lid next to the roommate; he picks it up,
holds it to his ear like a phone and talks to it (nods, smile).  usage: ... -- OUT MODE F0 F1 [--check]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, json
import numpy as np
from build import *
import mocap
args = sys.argv[sys.argv.index('--') + 1:]; OUT, MODE, F0, F1 = args[0], args[1], int(args[2]), int(args[3])
FPS = 24
def fr(t): return int(round(t * FPS)) + 1
S, E = fr(6.70), fr(10.60)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = S; sc.frame_end = E
root, setm = load_set('street')
def down(x, y): return sc.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x, y, 30)), Vector((0, 0, -1)))[1].z
gz = down(0, -8.0)
rm, rmm, robj = load_char('roommate')
HANDS = {s: [b.name for b in rm.pose.bones if mocap.canonical(b.name) == s + 'Hand'][0] for s in ('Left', 'Right')}
def seq():
    s = mocap.Sequence(fps=FPS); s.add('phone_answer', start=0.55, end=3.0, hold=1.75); return s
CLIP0 = 0.55; T0 = 6.70
res = mocap.apply(rm, seq(), start_frame=S, at=(0.0, -8.0), heading=0.0, floor_z=gz)
# which hand reaches, and where (farthest from the hips between clip 1.2 and 1.6 s)
best = None
for s_, n in HANDS.items():
    for c in np.arange(1.2, 1.65, 1 / FPS):
        f = fr(T0 + c - CLIP0); sc.frame_set(f)
        hp = rm.matrix_world @ rm.pose.bones[n].head; hip = rm.matrix_world @ rm.pose.bones[0].head
        d = (Vector((hp.x, hp.y)) - Vector((hip.x, hip.y))).length
        if best is None or d > best[0]: best = (d, s_, f, hp.copy())
_, SIDE, GRAB, GP = best; HAND = HANDS[SIDE]; print('GRAB', SIDE, GRAB, (GRAB - 1) / FPS, GP)
upright(rm, range(S, E + 1))
# nods while talking into it
for at_t in (8.6, 9.5):
    try: mocap.nod(rm, res, fr(at_t), count=2, deg=8.0, fps=FPS)
    except Exception as e: print('NOD skipped', repr(e))
# phone-to-ear fix: IK puts the wrist beside the ear (the retarget puts the hand across the face)
FORE = [b.name for b in rm.pose.bones if mocap.canonical(b.name) == SIDE + 'ForeArm'][0]
HEADB = [b.name for b in rm.pose.bones if mocap.canonical(b.name) == 'Head'][0]
sgn = 1 if SIDE == 'Right' else -1
tgt = bpy.data.objects.new('EAR_T', None); sc.collection.objects.link(tgt)
tgt.parent = rm; tgt.parent_type = 'BONE'; tgt.parent_bone = HEADB
pole = bpy.data.objects.new('EAR_P', None); sc.collection.objects.link(pole)
sc.frame_set(S); bpy.context.view_layer.update()
hm = rm.matrix_world @ rm.pose.bones[HEADB].matrix
hd = rm.matrix_world @ rm.pose.bones[HEADB].head
# character side axis = from left to right hip, forward = -Y rotated by heading
L_ = rm.matrix_world @ [b for b in rm.pose.bones if mocap.canonical(b.name) == 'LeftUpLeg'][0].head
R_ = rm.matrix_world @ [b for b in rm.pose.bones if mocap.canonical(b.name) == 'RightUpLeg'][0].head
sideax = (R_ - L_); sideax.z = 0; sideax.normalize(); fwd = Vector((0, 0, 1)).cross(sideax).normalized()
ear_w = hd + sideax * 0.085 * sgn + Vector((0, 0, -0.06)) + fwd * 0.03
tgt.matrix_world = Matrix.Translation(ear_w)
pole.location = hd + sideax * 0.6 * sgn + Vector((0, 0, -0.5)) - fwd * 0.2
con = rm.pose.bones[FORE].constraints.new('IK'); con.target = tgt; con.pole_target = pole; con.chain_count = 2
con.pole_angle = math.radians(-90)
def infl(t):
    a, b = T0 + 1.55 - CLIP0, T0 + 1.95 - CLIP0
    u = max(0.0, min(1.0, (t - a) / (b - a))); return u * u * (3 - 2 * u)
for f in range(S, E + 1):
    con.influence = infl((f - 1) / FPS); con.keyframe_insert('influence', frame=f)
# keep the pole beside him as he moves
for f in range(S, E + 1):
    sc.frame_set(f); hd = rm.matrix_world @ rm.pose.bones[HEADB].head
    pole.location = hd + sideax * 0.6 * sgn + Vector((0, 0, -0.5)) - fwd * 0.25; pole.keyframe_insert('location', frame=f)
side = 'R' if SIDE == 'Right' else 'L'
fingers = [b.name for b in rm.pose.bones if 'Fingers' in b.name and b.name.endswith(side) or (('Fingers' in b.name or 'finger' in b.name.lower()) and side in b.name and not b.name.endswith('_end'))]
fingers = [f for f in fingers if not f.endswith('_end')] or [HAND]
print('FINGERS', fingers)
# trash can: lid top just under the grab point, beside him
can, canparts, lidz = make_trash_can('TRASHCAN', (GP.x, GP.y, gz))
can.location.z = GP.z - 0.035 - lidz; can.location.x += 0.0; bpy.context.view_layer.update()
LID = can.location.z + lidz
# clock: falls in from above, lands flat on the lid at 7.0 s, small bounce, picked up at GRAB
cr, cl = make_digital_clock('SCLOCK')
cr.rotation_mode = 'QUATERNION'
land = fr(7.0); rest = Matrix.Translation((GP.x, GP.y, LID + 0.008)) @ Matrix.Rotation(math.radians(-90), 4, 'X') @ Matrix.Rotation(math.radians(30), 4, 'Z')
mats = {}
for f in range(S, E + 1):
    t = (f - 1) / FPS
    if f < land:
        dt = (land - f) / FPS; z = LID + 0.008 + 4.9 * dt * dt + 2.0 * dt
        M = Matrix.Translation((GP.x, GP.y, z)) @ Matrix.Rotation(-dt * 9.0, 4, 'X') @ rest.to_3x3().to_4x4()
    elif f < GRAB:
        b = max(0.0, 0.03 * math.sin(math.pi * (f - land) / 4)) if f - land < 4 else 0.0
        M = Matrix.Translation((0, 0, b)) @ rest
    else:
        sc.frame_set(f); M = hand_hold_matrix(rm, HAND, fingers, 0.02)
        if f < GRAB + 3:   # ease from the lid into the hand
            w = (f - GRAB + 1) / 4; M = rest.lerp(M, w) if hasattr(rest, 'lerp') else M
    mats[f] = M
def ear_matrix(f):
    sc.frame_set(f); bpy.context.view_layer.update()
    hb = rm.pose.bones[HEADB]; hd_ = rm.matrix_world @ (hb.head + (hb.tail - hb.head) * 0.4)
    out = sideax * sgn; down_fwd = (Vector((0, 0, -0.75)) + fwd * 0.65).normalized()
    x = down_fwd; y = -out; z = x.cross(y).normalized(); y = z.cross(x)
    R = Matrix((x, y, z)).transposed().to_4x4()
    centre = hd_ + out * 0.1 + Vector((0, 0, -0.03)) + fwd * 0.03
    cr.matrix_world = R; bpy.context.view_layer.update()
    lo, hi = bbox(cl); c = (lo + hi) / 2
    return Matrix.Translation(centre - c) @ R
for f in range(GRAB, E + 1):
    w = infl((f - 1) / FPS)
    if w > 0:
        A = mats[f]; B = ear_matrix(f)
        mats[f] = A.lerp(B, w) if w < 1 else B
tgt.parent = None
for f in range(S, E + 1):
    if f >= GRAB and infl((f - 1) / FPS) > 0:
        B = ear_matrix(f); cr.matrix_world = B; bpy.context.view_layer.update(); lo, hi = bbox(cl); c = (lo + hi) / 2
        out = sideax * sgn; dfw = (Vector((0, 0, -0.75)) + fwd * 0.65).normalized()
        tgt.location = c + dfw * 0.13 + out * 0.03
    else:
        tgt.location = ear_w
    tgt.keyframe_insert('location', frame=f)
for f, M in mats.items():
    cr.matrix_world = M; cr.keyframe_insert('location', frame=f); cr.keyframe_insert('rotation_quaternion', frame=f)
for f in range(S, E + 1):
    sc.frame_set(f)
    for n in fingers:
        if n == HAND: continue
        b = rm.pose.bones[n]; b.rotation_mode = 'XYZ'; b.rotation_euler = (math.radians(50 if f >= GRAB else 8), 0, 0); b.keyframe_insert('rotation_euler', frame=f)
# faces: looks at the landing clock, then smiles while "talking"
faces.key(rmm, S, 'neutral'); faces.key(rmm, fr(7.05), 'shocked'); faces.key(rmm, fr(7.6), 'neutral')
faces.key(rmm, fr(8.3), 'smile'); faces.key(rmm, fr(9.2), 'big grin'); faces.key(rmm, fr(9.55), 'smile')
faces.key(rmm, fr(10.0), 'blink'); faces.key(rmm, fr(10.0) + 4, 'smile')
# light + camera: daylight, medium-wide on him and the can, slow push-in to medium-close
world((0.62, 0.72, 0.9), 0.9); sun((48, 0, 160), 3.0, (1.0, 0.93, 0.82))
area((0.0, -6.0, 3.0), (-70, 0, 0), 3, 200, (0.85, 0.9, 1.0))     # rim light from behind
cam = camera((0, 0, 0), (0, 1, 0), 30)
def ease(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3
sc.frame_set(S); head = rm.matrix_world @ [b for b in rm.pose.bones if mocap.canonical(b.name) == 'Head'][0].head
mid = (head + Vector((GP.x, GP.y, LID))) / 2
for f in range(S, E + 1):
    u = ease((f - S) / (E - S))
    a = Vector((mid.x + 1.1, mid.y - 3.3, 1.25)); b = head + fwd * 1.25 + sideax * sgn * 0.85 + Vector((0, 0, -0.08))
    look = mid.lerp(head + Vector((0, 0, -0.12)), u)
    cam.location = a.lerp(b, u); cam.rotation_euler = (look - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 32 + 8 * u
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam.data.keyframe_insert('lens', frame=f)
sc.frame_set(fr(9.0)); hb = rm.pose.bones[HEADB]; print('HEADBONE', rm.matrix_world @ hb.head, rm.matrix_world @ hb.tail, 'clockbox', bbox(cl))
for f in (GRAB - 2, GRAB, GRAB + 6, fr(9.0)):
    sc.frame_set(f); print('CLK', f, cr.matrix_world.translation, 'hand', rm.matrix_world @ rm.pose.bones[HAND].head, 'infl', con.influence)
json.dump({'grab_frame': GRAB, 'land_frame': land}, open(OUT + '/street_info.json', 'w'))
if '--check' in sys.argv:
    for f in (S, fr(6.9), land, fr(7.3), GRAB, GRAB + 6, fr(8.4), fr(9.2), fr(10.0), E):
        sc.frame_set(f); render(f'{OUT}/schk_{f:03d}.png', 480, 270, 8)
    cam.animation_data_clear(); cam.data.animation_data_clear()
    for f, k in ((fr(9.0), 'a'), (fr(9.0), 'b')):
        sc.frame_set(f); lo, hi = bbox(cl); c = (lo + hi) / 2; out = sideax * sgn
        loc = c + out * 0.45 + fwd * (0.3 if k == 'a' else -0.3) + Vector((0, 0, 0.05))
        camera(loc, c, 50); render(f'{OUT}/grip_{k}.png', 480, 270, 8)
    os._exit(0)
if MODE == 'ps1':
    vis = [o for o in setm if not o.hide_render]; ps1_apply(vis, 128, 0.5); ps1.textures(canparts, 32); ps1.wobble(canparts)
for f in range(F0, F1 + 1):
    sc.frame_set(f)
    if MODE == 'raw': render(f'{OUT}/raw_{f:04d}.png', 960, 540, 16)
    else:
        render(f'{OUT}/lo_{f:04d}.png', 480, 270, 16); ps1.post(f'{OUT}/lo_{f:04d}.png', f'{OUT}/ps1_{f:04d}.png', (960, 540))
os._exit(0)
