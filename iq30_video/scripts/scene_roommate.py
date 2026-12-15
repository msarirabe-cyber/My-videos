"""iq30 scene 2, shot 4 (6.70-10.60), owner 2026-12-02: in the SAME bedroom the roommate sits up in his own bed,
picks his identical clock up off the duvet, holds it to his ear like a phone and talks (nods, smiles).
Body = lie_back_get_up (sit-up) ; right arm = phone_answer arm bones layered on (masked mocap) ; ear IK fix.
usage: ... -- OUT MODE F0 F1 [--check]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, json
from build import *
import mocap
args = sys.argv[sys.argv.index('--') + 1:]; OUT, MODE, F0, F1 = args[0], args[1], int(args[2]), int(args[3])
FPS = 24
def fr(t): return int(round(t * FPS)) + 1
S, E = fr(6.70), fr(10.60)
def ss(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = S; sc.frame_end = E
B = build_bedroom()
for o in B['clock'] + [B['clock_root']]: o.hide_render = True        # the main guy's clock is gone (thrown)
blo, bhi = B['bed_box']; fz = B['floor_z']
bed2_r, bed2 = load_prop('GothicBed_01'); bed2_r.rotation_euler.z = math.radians(90); bpy.context.view_layer.update()
lo, hi = bbox(bed2); bed2_r.location += Vector((-2.38 - lo.x, (B['ns_box'][1].y + 0.12) - lo.y, fz - lo.z)); bpy.context.view_layer.update()
b2lo, b2hi = bbox(bed2); cy = (b2lo.y + b2hi.y) / 2
mat2 = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((-1.4, cy, 1.4)), Vector((0, 0, -1)))[1].z
print('BED2', b2lo, b2hi, 'mattress', mat2)
rm, rmm, robj = load_char('roommate')
HEAD = [b.name for b in rm.pose.bones if mocap.canonical(b.name) == 'Head'][0]
HIPS = [b.name for b in rm.pose.bones if mocap.canonical(b.name) == 'Hips'][0]
def body_seq():
    s = mocap.Sequence(fps=FPS); s.add('get_up_from_chair', start=0.0, end=1.95, speed=0.55, hold=0.6); return s
EDGE = b2hi.y - 0.02
at = (-1.25, EDGE); hd = 180.0
for it in range(3):
    res = mocap.apply(rm, body_seq(), start_frame=S, at=at, heading=hd, floor_z=fz)
    sc.frame_set(S + 10); p = rm.matrix_world @ rm.pose.bones[HIPS].head
    at = (at[0], at[1] + ((EDGE - 0.14) - p.y))
sc.frame_set(S + 10); p = rm.matrix_world @ rm.pose.bones[HIPS].head
dg = bpy.context.evaluated_depsgraph_get()
vs = [rm.matrix_world.inverted() @ Vector() for _ in ()]
pts = []
for o in rmm:
    me = o.evaluated_get(dg).to_mesh(); pts += [o.matrix_world @ v.co for v in me.vertices]
seat = [q for q in pts if q.y < EDGE and abs(q.x - p.x) < 0.25]
print('SEAT hips', p, 'lowest over mattress', min(q.z for q in seat) if seat else None, 'mattress', mat2, 'feet', min(q.z for q in pts), 'floor', fz)
rm.location.z += 0.108; bpy.context.view_layer.update()   # seat sinks ~6 cm into the soft duvet edge, feet on the floor
for t_ in (8.8, 9.7):
    try: mocap.nod(rm, res, fr(t_), count=2, deg=7.0, fps=FPS)
    except Exception as e: print('NOD skipped', repr(e))
upright(rm, range(S, E + 1))
level_head(rm, range(S, E + 1), lambda f: 1.0, share=(0.5, 0.5))
_HB = [b.name for b in rm.pose.bones if mocap.canonical(b.name) == 'Head'][0]
for f in range(S, E + 1):     # chin down a little: he looks ahead, not at the ceiling
    sc.frame_set(f); bpy.context.view_layer.update()
    L0 = rm.matrix_world @ [b for b in rm.pose.bones if mocap.canonical(b.name) == 'LeftUpLeg'][0].head
    R0 = rm.matrix_world @ [b for b in rm.pose.bones if mocap.canonical(b.name) == 'RightUpLeg'][0].head
    ax = R0 - L0; ax.z = 0; ax.normalize()
    pb = rm.pose.bones[_HB]; h = rm.matrix_world @ pb.head
    Rr = Matrix.Translation(h) @ Matrix.Rotation(math.radians(-12), 4, ax) @ Matrix.Translation(-h)
    pb.matrix = rm.matrix_world.inverted() @ (Rr @ (rm.matrix_world @ pb.matrix)); pb.keyframe_insert('rotation_quaternion', frame=f)
# ---- masked mocap layer: right arm from phone_answer (reach -> raise to the ear) ----
tmp, tmm, tobj = load_char('roommate')
for o in tobj: o.hide_render = True; o.hide_viewport = True
GRAB = fr(7.95); G0 = GRAB + 4
aseq = mocap.Sequence(fps=FPS); aseq.add('phone_answer', start=1.6, end=3.1, hold=2.2)
mocap.apply(tmp, aseq, start_frame=G0, at=(6.0, 6.0), heading=0.0, floor_z=0.0)
ARM = [b.name for b in rm.pose.bones if mocap.canonical(b.name) in ('RightShoulder', 'RightArm', 'RightForeArm', 'RightHand')]
base = {}
for f in range(G0 - 6, E + 1):
    sc.frame_set(f); base[f] = {n: rm.pose.bones[n].rotation_quaternion.copy() for n in ARM}
for f in range(G0 - 6, E + 1):
    w = ss((f - (G0 - 6)) / 6)
    sc.frame_set(max(f, G0)); q = {n: tmp.pose.bones[n].rotation_quaternion.copy() for n in ARM}
    for n in ARM:
        pb = rm.pose.bones[n]; pb.rotation_quaternion = base[f][n].slerp(q[n], w); pb.keyframe_insert('rotation_quaternion', frame=f)
HAND = [b.name for b in rm.pose.bones if mocap.canonical(b.name) == 'RightHand'][0]
FORE = [b.name for b in rm.pose.bones if mocap.canonical(b.name) == 'RightForeArm'][0]
sc.frame_set(GRAB)
L_ = rm.matrix_world @ [b for b in rm.pose.bones if mocap.canonical(b.name) == 'LeftUpLeg'][0].head
R_ = rm.matrix_world @ [b for b in rm.pose.bones if mocap.canonical(b.name) == 'RightUpLeg'][0].head
sideax = R_ - L_; sideax.z = 0; sideax.normalize(); fwd = Vector((0, 0, 1)).cross(sideax).normalized()
hip = (L_ + R_) / 2
# his own clock lies on the duvet beside his right hip, screen up
CP = hip + sideax * 0.28 - fwd * 0.05; CP.z = mat2
cr, cl = make_digital_clock('RCLOCK'); cr.rotation_mode = 'QUATERNION'
rest = Matrix.Translation((CP.x, CP.y, mat2 + 0.006)) @ Matrix.Rotation(math.atan2(fwd.y, fwd.x), 4, 'Z') @ Matrix.Rotation(math.radians(-90), 4, 'X')
cr.matrix_world = rest; bpy.context.view_layer.update(); lo, hi = bbox(cl); rest = Matrix.Translation((CP.x - (lo.x + hi.x) / 2, CP.y - (lo.y + hi.y) / 2, mat2 + 0.002 - lo.z)) @ rest
cr.matrix_world = rest; bpy.context.view_layer.update(); clo, chi = bbox(cl); ctop = (clo + chi) / 2; ctop.z = chi.z
print('CLOCK on duvet', ctop, 'side', sideax, 'fwd', fwd, 'hip', hip)
HEAD = [b.name for b in rm.pose.bones if mocap.canonical(b.name) == 'Head'][0]
tgt = bpy.data.objects.new('IK_T', None); sc.collection.objects.link(tgt)
pole = bpy.data.objects.new('IK_P', None); sc.collection.objects.link(pole)
con = rm.pose.bones[FORE].constraints.new('IK'); con.target = tgt; con.pole_target = pole; con.chain_count = 2; con.pole_angle = math.radians(-90)
UP0, UP1 = GRAB + 14, GRAB + 22
def infl(f):
    if f <= GRAB + 3: return ss((f - (GRAB - 9)) / 9)          # hand down onto the clock (hand-on-prop fix)
    if f < UP0: return 1 - ss((f - (GRAB + 3)) / 7)            # the mocap raise takes over
    return ss((f - UP0) / (UP1 - UP0))                         # settle the wrist at the ear
def ear_matrix(f):
    sc.frame_set(f); hb = rm.pose.bones[HEAD]; hd_ = rm.matrix_world @ (hb.head + (hb.tail - hb.head) * 0.4)
    x = (Vector((0, 0, -0.75)) + fwd * 0.65).normalized(); y = -(sideax * 0.75 + fwd * 0.65).normalized(); z = x.cross(y).normalized(); y = z.cross(x)
    R = Matrix((x, y, z)).transposed().to_4x4(); cr.matrix_world = R; bpy.context.view_layer.update()
    lo, hi = bbox(cl); c = (lo + hi) / 2
    return Matrix.Translation(hd_ + sideax * 0.1 + Vector((0, 0, -0.03)) + fwd * 0.03 - c) @ R
dfw = (Vector((0, 0, -0.75)) + fwd * 0.65).normalized()
for f in range(S, E + 1):
    con.influence = infl(f); con.keyframe_insert('influence', frame=f)
    sc.frame_set(f); hb = rm.matrix_world @ rm.pose.bones[HEAD].head
    pole.location = hb + sideax * 0.6 + Vector((0, 0, -0.5)) - fwd * 0.25; pole.keyframe_insert('location', frame=f)
    if f < UP0 - 2:
        tgt.location = ctop + Vector((0, 0, 0.03)) - fwd * 0.06      # wrist just behind the clock, palm on it
    else:
        Bm = ear_matrix(f); cr.matrix_world = Bm; bpy.context.view_layer.update(); lo, hi = bbox(cl); c = (lo + hi) / 2
        tgt.location = c + Vector((0, 0, -0.11)) + sideax * 0.05 - fwd * 0.02
    tgt.keyframe_insert('location', frame=f)
mats = {}
for f in range(S, E + 1):
    if f < GRAB: M = rest
    else:
        sc.frame_set(f); M = hand_hold_matrix(rm, HAND, [HAND], 0.02)
        if f < GRAB + 3: M = rest.lerp(M, (f - GRAB + 1) / 4)
        if f >= UP1 - 5:
            w = ss((f - (UP1 - 5)) / 5); Bm = ear_matrix(f); M = M.lerp(Bm, w) if w < 1 else Bm
    mats[f] = M
for f, M in mats.items():
    cr.matrix_world = M; cr.keyframe_insert('location', frame=f); cr.keyframe_insert('rotation_quaternion', frame=f)
faces.key(rmm, S, 'neutral'); faces.key(rmm, fr(7.3), 'shocked'); faces.key(rmm, fr(7.75), 'neutral')
faces.key(rmm, fr(8.6), 'smile'); faces.key(rmm, fr(9.25), 'big grin'); faces.key(rmm, fr(9.65), 'smile')
faces.key(rmm, fr(10.15), 'blink'); faces.key(rmm, fr(10.15) + 4, 'smile')
area((-1.2, -0.2, 2.1), (40, 0, 180), 1.5, 120, (0.85, 0.9, 1.0))     # rim from behind him
cam = camera((0, 0, 0), (0, 1, 0), 24)
sc.frame_set(E); hE = rm.matrix_world @ rm.pose.bones[HEAD].head; print('HE', hE)
for f in range(S, E + 1):
    u = 1 - (1 - (f - S) / (E - S)) ** 2
    look = (hE + Vector((0, 0, -0.35)) + sideax * 0.1).lerp(hE + Vector((0, 0, 0.0)) + fwd * 0.08, u)
    loc = (hE + fwd * 0.7 + sideax * 1.6 + Vector((0, 0, -0.05))).lerp(hE + fwd * 0.76 + sideax * 0.3 + Vector((0, 0, -0.04)), u)
    cam.location = loc; cam.rotation_euler = (look - loc).to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
if '--check' in sys.argv:
    for f in (S, fr(7.3), G0 - 3, GRAB, GRAB + 5, UP0 + 4, UP1, fr(9.25), fr(9.9), E):
        sc.frame_set(f); render(f'{OUT}/rchk_{f:03d}.png', 480, 270, 8)
    os._exit(0)
if MODE == 'ps1':
    ps1.textures(B['vis'], 128); ps1.decimate(B['vis'], 0.5); ps1.wobble(B['vis'] + B['bed'] + B['ns'] + bed2)
    ps1.textures(cl, 128)
    ps1.textures(B['bed'] + B['ns'] + bed2, 128)
STEP = int(os.environ.get('STEP', 1))
IW = int(os.environ.get('IW', 480)); OW = int(os.environ.get('OW', 960))
for f in ([int(x) for x in os.environ['FRAMES'].split(',')] if os.environ.get('FRAMES') else range(F0, F1 + 1, STEP)):
    if os.path.exists(f'{OUT}/ps1_{f:04d}.png'): continue
    sc.frame_set(f)
    if MODE == 'raw': render(f'{OUT}/raw_{f:04d}.png', 960, 540, 16)
    else:
        render(f'{OUT}/lo_{f:04d}.png', IW, IW * 9 // 16, 8); ps1.post(f'{OUT}/lo_{f:04d}.png', f'{OUT}/ps1_{f:04d}.png', (OW, OW * 9 // 16))
os._exit(0)
