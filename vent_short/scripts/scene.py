"""Stuck in the Vent - full scene build. Usage: python scene.py -- <f_start> <f_end> <outdir> [res_w res_h samples]"""
import sys, os, math, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import world as W, roles, props as P, mocap, anim
from camera_path import bake
import numpy as np
FPS = 30
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
F0, F1 = (int(args[0].split(',')[0]), int(args[1])) if len(args) >= 2 else (1, 180)
FLIST = [int(x) for x in args[0].split(',')] if args and ',' in args[0] else None
OUTDIR = args[2] if len(args) >= 3 else '/tmp/claude-0/frames'
RW, RH, SPP = (int(args[3]), int(args[4]), int(args[5])) if len(args) >= 6 else (540, 960, 16)
WORDS = json.load(open(REPO + '/vent_short/words.json'))
def T(word_idx): return WORDS[word_idx]['s']
def fr(t): return int(round(t * FPS)) + 1

t0 = time.time()
clear(); setup_render((RW, RH), SPP)
scn = bpy.context.scene
W.store(); lamps = W.street(); W.interior(); W.neighbors()
RZ = W.STORE['roof_z']; FZ = W.STORE['floor_z']; CZ = W.STORE['ceil_z']; SW = 0.34
moon = W.night(0.12)
moon.data.energy = 0.6
# visible moon disc low over the roof, behind the ladder side
md = P.uv_sphere('moon_disc', 4.0, 48, 24); md.location = (60.0, 140.0, 75.0)
mm = mat('moon_disc', (1, 1, 1), 1.0, emit=(0.85, 0.9, 1.0), estr=6.0); md.data.materials.append(mm)
md.visible_shadow = False
# ---------------------------------------------------------------- ladder side props
LAD_Y = -1.8; RUNG_X = 5.27
sec, _ = W.ph_model('security_light', 'sec_light', 1.0, (4.98, -0.6, 4.3), rot_z=-90, floor=False)
secl = light('SPOT', (5.1, -0.6, 4.05), 900, (1.0, 0.7, 0.4), size=0.08, name='sec_spot')
secl.data.spot_size = math.radians(120); aim_light(secl, (6.2, -2.5, 0.3))
alley = light('AREA', (8.5, -1.0, 6.0), 120, (0.55, 0.68, 1.0), size=4.0, name='alley_moon_fill'); aim_light(alley, (5.5, -2.5, 2.0))

# ---------------------------------------------------------------- the idiot: A (rub + sneak), B (bottom of climb), C (top of climb)
def vis(objs, ranges):
    """key hide_render so objects show only inside the given frame ranges"""
    for o in objs:
        if o.hide_render: continue          # stays hidden (glasses, boolean cutters ...)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
        for a, b in ranges:
            o.hide_render = False; o.keyframe_insert('hide_render', frame=a)
            o.hide_render = True; o.keyframe_insert('hide_render', frame=b + 1)
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

def char_objs(root):
    return [root] + list(root.children_recursive)

A_root, A_arm, A_M = roles.idiot('idiotA')
seqA = mocap.Sequence(FPS)
seqA.add('two_hand_work', 2.6, 4.25)
seqA.add('walk_sneak', 1.0, 4.4, blend=0.4, turn=-90, speed=0.95)
seqA.add('climb_ladder', 0.0, 2.2, blend=0.35)
CLIMB_M = seqA.build()[3][2][0]

class _Sub:  # the climbing part of a Result, so fit_ladder sees a clip that starts at the ladder
    pass
def fit_climb(arm, res, m):
    sub = _Sub(); sub.T = res.T; sub.M = res.M[m:]; sub.hips = res.hips[m:]; sub.floor_z = res.floor_z
    sub.info = {'contacts': {k: v[m:] for k, v in res.info['contacts'].items()}}
    sub.frames = (res.frames[0] + m, res.frames[1])
    parts = mocap.fit_ladder(arm, sub)
    rungs = sorted([p_ for p_ in parts if 'rung' in p_.name], key=lambda o: o.location.z)
    info = (rungs[0].location.x, rungs[0].location.y, [o.location.z + 0.0175 for o in rungs])
    for p_ in parts: bpy.data.objects.remove(p_, do_unlink=True)
    return info
def run_A(arm, at, start_frame=1):
    anim.lift_to(arm, SW)
    return mocap.apply(arm, seqA, start_frame=start_frame, at=at, heading=0, floor_z=SW)
atA = (6.35, -4.65)
resA = run_A(A_arm, atA); rx, ry, rz_list = fit_climb(A_arm, resA, CLIMB_M)
atA = (atA[0] + RUNG_X - rx, atA[1] + LAD_Y - ry)
resA = run_A(A_arm, atA); rx, ry, rz_list = fit_climb(A_arm, resA, CLIMB_M)
spacing = float(np.median(np.diff(rz_list)))
print('ladder', round(rx, 3), round(ry, 3), 'spacing', round(spacing, 3), [round(z, 2) for z in rz_list], 'A start', atA)
lad_parts, lad_z = W.wall_ladder(rx + 0.0175, ry, SW, RZ + 0.25, wall_x=4.95, rung_z=rz_list, spacing=spacing)
# C: the same motion K rungs higher and DC frames ahead, shown only once the crane has left A below frame
SWAP_AB = 10 ** 6
SWAP_BC = fr(5.15); DC = 6
K = int((RZ - 2.6 - SW) / spacing)
C_root, C_arm, C_M = roles.idiot('idiotC')
resC = run_A(C_arm, atA, start_frame=1 - DC)
C_root.location.z += K * spacing
print('K', K, 'lift', round(K * spacing, 2))
B_arm = A_arm; resB = resA; CB0 = 1
for res, arm, nm in ((resA, A_arm, 'A'),):
    rep = mocap.check(arm, res, obstacles=[o for o in lad_parts if 'rung' in o.name or 'rail' in o.name][:40], every=6, verbose=False)
    print('check', nm, {k: (str(v)[:200]) for k, v in rep.items()})

def hips_at(arm, f):
    scn.frame_set(f); b = [p for p in arm.pose.bones if 'Hips' in p.name][0]
    return arm.matrix_world @ b.head
def head_at(arm, f):
    scn.frame_set(f); b = [p for p in arm.pose.bones if p.name.split(':')[-1].startswith('Head') and 'Top' not in p.name][0]
    return arm.matrix_world @ b.head

# ---------------------------------------------------------------- camera (FOCUS per framing, see shot list)
cam = camera('Cam', 30)
hA = head_at(A_arm, 1); hipA = hips_at(A_arm, 1)
keys = [
    # F1 0.00-1.64  FOCUS: the idiot rubbing his hands at the dark store. Opening 13.2a: tight on face -> fast pull back -> creep in
    (0.00, hA + Vector((-0.12, -0.55, 0.02)), hA + Vector((0, 0, -0.04)), 40, 0),
    (0.15, hA + Vector((-0.16, -0.75, 0.02)), hA + Vector((0, 0, -0.05)), 38, 0, 'lin'),
    (1.15, hipA + Vector((-2.6, -5.0, 0.55)), hipA + Vector((-1.3, 0, 0.9)), 26, 0, 'out'),
    (1.64, hipA + Vector((-2.2, -4.4, 0.55)), hipA + Vector((-1.1, 0, 0.85)), 26, 0, 'lin'),
]
# F2 1.64-4.30  FOCUS: him sneaking along the alley wall. Side tracking: camera runs alongside (east of him),
# following a smoothed copy of his hips path so he stays framed while the ladder comes into view ahead of him
PA = mocap.target_fk(resA.T, resA.M, resA.hips)[:, resA.T.map['Hips']]
def hips_s(t, w=0.35):
    i0 = max(0, int((t - w) * FPS)); i1 = min(len(PA) - 1, int((t + w) * FPS))
    return Vector(PA[i0:i1 + 1].mean(0))
for t in (2.05, 2.4, 2.75, 3.1, 3.45, 3.8, 4.1):
    h = hips_s(t); u = (t - 2.05) / 2.05
    keys.append((t, h + Vector((2.5 - 0.3 * u, -1.5 + 0.3 * u, 0.35)), h + Vector((-0.3, 0.55 + 0.1 * u, 0.15 + 0.1 * u)), 30, 0, 'soft' if t == 2.05 else 'lin'))
# F3 4.30-6.40  FOCUS: him climbing. Crane-up along the ladder to the roof edge and the moon
top = Vector((rx, ry, RZ))
keys += [
    (4.55, Vector((rx + 1.6, ry - 1.5, 1.0)), Vector((rx - 0.1, ry, 1.55)), 24, 0, 'soft'),
    (4.95, Vector((rx + 1.7, ry - 1.45, 1.6)), Vector((rx - 0.1, ry, 2.4)), 24, 0, 'lin'),
    (5.25, Vector((rx + 1.9, ry - 1.4, 4.2)), Vector((rx - 0.1, ry, 5.6)), 24, 3, 'inout'),
    (5.75, Vector((rx + 2.3, ry - 1.9, RZ - 1.2)), Vector((rx - 0.2, ry + 0.3, RZ + 0.1)), 24, 8, 'out'),
    (6.40, Vector((rx + 2.1, ry - 1.6, RZ - 1.05)), Vector((rx - 0.2, ry + 0.3, RZ + 0.25)), 26, 10, 'lin'),
]
bake(cam, keys, 1, fr(6.4), FPS)
# moon disc placed in the direction of the crane's final view (upper part of frame)
cl = Vector(keys[-1][1]); ct = Vector(keys[-1][2]); dv = (ct - cl).normalized()
md.location = cl + (dv + Vector((0.12, 0.0, 0.32))).normalized() * 160
# rim light on the idiot's back in F1 (store glow side) and one high in the alley for F2/F3
r1 = light('AREA', tuple(hipA + Vector((1.2, 1.4, 1.4))), 180, (0.6, 0.75, 1.0), size=1.2, name='rimA'); aim_light(r1, hipA + Vector((0, 0, 0.5)))
r2 = light('AREA', (5.6, 1.5, RZ + 1.5), 400, (0.6, 0.75, 1.0), size=2.0, name='rim_top'); aim_light(r2, (rx, ry, RZ - 1.0))
key1 = light('AREA', tuple(hipA + Vector((-1.5, -3.0, 1.2))), 60, (1.0, 0.72, 0.45), size=2.0, name='keyA'); aim_light(key1, hipA + Vector((0, 0, 0.6)))
# swap A (bottom) -> C (top) on the first frame where A is fully below the frame and C is still above it
from bpy_extras.object_utils import world_to_camera_view as w2c
def scr_pts(arm, f):
    scn.frame_set(f)
    return [w2c(scn, cam, arm.matrix_world @ b.head) for b in arm.pose.bones if any(k in b.name for k in ('Head', 'Hips', 'Foot', 'Hand'))]
SWAP_BC = None
for f in range(140, 185):
    out = lambda v: v.z <= 0 or v.y < -0.02 or v.y > 1.02 or v.x < -0.02 or v.x > 1.02
    a_out = all(out(v) for v in scr_pts(A_arm, f)); c_out = min(v.y for v in scr_pts(C_arm, f)) > 0.9
    if a_out and c_out: SWAP_BC = f; break
for f in range(140, 186, 3):
    a = scr_pts(A_arm, f); c = scr_pts(C_arm, f); print('scr', f, round(max(v.y for v in a), 2), round(min(v.y for v in c), 2), round(max(v.y for v in c), 2))
if SWAP_BC is None:
    SWAP_BC = next(f for f in range(140, 190) if all(v.y < -0.02 for v in scr_pts(A_arm, f)))
print('SWAP_BC', SWAP_BC)
vis(char_objs(A_root), [(1, SWAP_BC - 1)])
vis(char_objs(C_root), [(SWAP_BC, 400)])
from bpy_extras.object_utils import world_to_camera_view
head_scr = []
for f in range(1, 46):
    v = world_to_camera_view(scn, cam, head_at(A_arm, f) + Vector((0, 0, 0.12)))
    head_scr.append([round(v.x, 4), round(1 - v.y, 4)])
json.dump({'headA_screen': head_scr, 'ladder': [rx, ry, spacing, K], 'swap': [SWAP_BC, SWAP_BC], 'swap_note': 'A->C', 'contactsA': {s: [int(x) for x in np.nonzero(np.diff(np.r_[0, resA.info['contacts'][s].astype(int)]) == 1)[0]] for s in ('Left', 'Right')},
           'climb_start': CLIMB_M + 1,
           'contactsC': {s: [int(x) - DC for x in np.nonzero(np.diff(np.r_[0, resC.info['contacts'][s].astype(int)]) == 1)[0]] for s in ('Left', 'Right')}},
          open(REPO + '/vent_short/build/intro_events.json', 'w'))
print('build', round(time.time() - t0), 's')
# ---------------------------------------------------------------- render
os.makedirs(OUTDIR, exist_ok=True)
scn.render.image_settings.file_format = 'JPEG'; scn.render.image_settings.quality = 92
for f in (FLIST or range(F0, F1 + 1)):
    scn.frame_set(f); scn.render.filepath = f'{OUTDIR}/f{f:04d}.jpg'
    if os.path.exists(scn.render.filepath) and '--force' not in args: continue
    bpy.ops.render.render(write_still=True)
    print('frame', f, round(time.time() - t0), flush=True)
