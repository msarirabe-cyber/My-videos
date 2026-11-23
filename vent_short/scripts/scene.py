"""Stuck in the Vent - full scene build. Usage: python scene.py -- <f_start> <f_end> <outdir> [res_w res_h samples]"""
import sys, os, math, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import world as W, roles, props as P, mocap, anim
from camera_path import bake
from bpy_extras.object_utils import world_to_camera_view as w2c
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
# roof vent: grate already off (lying on the roof), opening faces -y
MODE = 'night' if F0 < 300 else ('lapse' if F0 < 600 else 'day')
VX, VY = 1.2, 0.3
VENT = W.roof_vent((VX, VY, RZ), w=0.92, h=0.84, grate_on=False)
if MODE != 'night':
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scene_ext_day.py')).read())
    raise SystemExit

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
print('limitsA', anim.add_joint_limits(A_arm, resA))
spacing = float(np.median(np.diff(rz_list)))
print('ladder', round(rx, 3), round(ry, 3), 'spacing', round(spacing, 3), [round(z, 2) for z in rz_list], 'A start', atA)
lad_parts, lad_z = W.wall_ladder(rx + 0.0175, ry, SW, RZ + 0.25, wall_x=4.95, rung_z=rz_list, spacing=spacing)
# C: the same motion K rungs higher and DC frames ahead, shown only once the crane has left A below frame
SWAP_AB = 10 ** 6
S_CUT = fr(5.2); DC = 10              # soft dissolve (time jump) from the bottom of the climb to the top
C_root, C_arm, C_M = roles.idiot('idiotC')
resC = run_A(C_arm, atA, start_frame=1 - DC)
_hb = [p_ for p_ in C_arm.pose.bones if p_.name.split(':')[-1].startswith('Head') and 'Top' not in p_.name][0]
scn.frame_set(S_CUT); _hz = (C_arm.matrix_world @ _hb.head).z
K = int(round((RZ - 1.5 - _hz) / spacing))
C_root.location.z += K * spacing
anim.add_joint_limits(C_arm, resC)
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

# ---------------------------------------------------------------- camera: calm shot list v2 (SHOTLIST.md)
cam = camera('Cam', 30); cam2 = camera('Cam2', 30); scn.camera = cam
hA = head_at(A_arm, 1); hipA = hips_at(A_arm, 1)
PA = mocap.target_fk(resA.T, resA.M, resA.hips)[:, resA.T.map['Hips']]
def hips_s(t, w=0.4):
    i0 = max(0, int((t - w) * FPS)); i1 = min(len(PA) - 1, int((t + w) * FPS))
    return Vector(PA[i0:i1 + 1].mean(0))
keys = [
    # 1  0.0-2.2  FOCUS: the idiot rubbing his hands at the dark store. Close on his face, smooth pull-back, slow creep in
    (0.00, hA + Vector((-0.15, -0.8, 0.02)), hA + Vector((0, 0, -0.06)), 38, 0),
    (1.40, hipA + Vector((-1.5, -3.3, 0.55)), hipA + Vector((-0.35, 0, 0.7)), 30, 0, 'soft'),
    (2.20, hipA + Vector((-1.3, -2.95, 0.5)), hipA + Vector((-0.3, 0, 0.7)), 30, 0, 'lin'),
]
# 2  2.2-4.4  FOCUS: him sneaking along the side wall. Glide (0.7 s) then a slow slide alongside him, him centred
for t in (2.9, 3.3, 3.7, 4.1, 4.4):
    h = hips_s(t)
    keys.append((t, h + Vector((2.7, -0.9, 0.45)), h + Vector((0, 0.25, 0.25)), 30, 0, 'soft' if t == 2.9 else 'lin'))
# 3a 4.4-5.2  FOCUS: him starting up the ladder. Glide to the ladder foot, slow crane up with him
keys += [
    (5.0, Vector((rx + 2.4, ry - 1.5, 1.3)), Vector((rx, ry, 1.55)), 28, 0, 'soft'),
    (5.4, Vector((rx + 2.35, ry - 1.45, 1.6)), Vector((rx, ry, 1.95)), 28, 0, 'lin'),
]
bake(cam, keys, 1, fr(6.4), FPS)
# 3b 5.2-6.4  (after the dissolve) FOCUS: him near the top. Gentle crane up to the roof edge, moon behind
hC = head_at(C_arm, S_CUT)
keys2 = [
    (5.0, Vector((rx + 2.4, ry - 1.9, hC.z - 0.7)), Vector((rx - 0.1, ry + 0.2, hC.z + 0.2)), 28, 0),
    (6.4, Vector((rx + 2.3, ry - 1.8, RZ - 0.6)), Vector((rx - 0.2, ry + 0.3, RZ + 0.45)), 28, 3, 'inout'),
]
# ---- shot 4 (6.4-8.0): FOCUS the open vent, then his legs going in. Idiot D crawls in (no backpack: it lies on the roof)
D_root, D_arm, D_M = roles.idiot('idiotD', pack=False)
seqD = mocap.Sequence(FPS); seqD.add('crawl', 4.0, 9.6, speed=1.8)
def into_vent(T, M, h):
    h = h.copy(); h[:, 0] = VX
    return anim.keep_heading(T, M, h, 180), h
resD = anim.apply_edit(D_arm, seqD, (VX, VY - 0.55), 180, RZ + 0.02, start_frame=fr(6.25), edit=into_vent)
mocap.fix_floor(D_arm, resD)
anim.add_joint_limits(D_arm, resD)
repD = mocap.check(D_arm, resD, obstacles=[VENT['walls']['bottom'], VENT['walls']['top'], VENT['walls']['near'], VENT['walls']['far']], every=6, verbose=False)
print('checkD', {k: str(v)[:160] for k, v in repD.items()})
pack = P.backpack('pack_roof'); pack.rotation_euler = (math.radians(90), 0, math.radians(-30))
pack.location = (VX - 0.95, VY - 0.95, RZ + 0.2); bpy.context.view_layer.update()
pmn, pmx = bounds([c for c in pack.children_recursive if c.type == 'MESH']); pack.location.z += RZ + 0.02 - pmn.z
sdv, sdo = W.ph_model('flathead_screwdriver', 'screwdriver', 1.0, (0, 0, 0))
sdv.rotation_euler = (math.radians(90), 0, math.radians(35)); bpy.context.view_layer.update()
mn_, mx_ = bounds(sdo); sdv.location += Vector((VX - 0.75 - (mn_.x + mx_.x) / 2, VY - 0.25 - (mn_.y + mx_.y) / 2, RZ + 0.02 - mn_.z))
mouth = Vector((VX, VY + 0.15, RZ + 0.35))
keys2 += [
    (6.85, Vector((rx + 0.6, ry - 0.6, RZ + 1.9)), mouth + Vector((0, 0, 0.2)), 28, 0, 'soft'),
    (7.35, Vector((VX + 1.55, VY - 2.1, RZ + 1.3)), mouth, 28, 0, 'inout'),
    (8.3, Vector((VX + 1.3, VY - 1.75, RZ + 1.15)), mouth, 28, 0, 'lin'),
]
bake(cam2, keys2, fr(5.0), 247, FPS)
rl_roof = light('AREA', (VX + 1.5, VY - 1.5, RZ + 2.2), 120, (1.0, 0.78, 0.5), size=1.2, name='roof_key'); aim_light(rl_roof, mouth)
rim_roof = light('AREA', (VX - 1.0, VY + 2.5, RZ + 1.6), 160, (0.6, 0.75, 1.0), size=1.5, name='roof_rim'); aim_light(rim_roof, mouth)
mk = scn.timeline_markers.new('c1', frame=1); mk.camera = cam
mk = scn.timeline_markers.new('c2', frame=S_CUT); mk.camera = cam2
SWAP_BC = S_CUT
cl = Vector(keys2[1][1]); ct = Vector(keys2[1][2]); dv = (ct - cl).normalized()
md.location = cl + (dv + Vector((0.1, 0.0, 0.3))).normalized() * 160
r1 = light('AREA', tuple(hipA + Vector((1.2, 1.4, 1.4))), 180, (0.6, 0.75, 1.0), size=1.2, name='rimA'); aim_light(r1, hipA + Vector((0, 0, 0.5)))
r2 = light('AREA', (5.6, 1.5, RZ + 1.5), 400, (0.6, 0.75, 1.0), size=2.0, name='rim_top'); aim_light(r2, (rx, ry, RZ - 1.0))
key1 = light('AREA', tuple(hipA + Vector((-1.5, -3.0, 1.2))), 60, (1.0, 0.72, 0.45), size=2.0, name='keyA'); aim_light(key1, hipA + Vector((0, 0, 0.6)))
print('S_CUT', S_CUT, 'K', K)
vis(char_objs(A_root), [(1, S_CUT - 1)])
C_END = 247
for f in range(fr(6.45), 247):
    out = lambda v: v.z <= 0 or v.y < -0.02 or v.y > 1.02 or v.x < -0.02 or v.x > 1.02
    scn.frame_set(f)
    if all(out(w2c(scn, cam2, C_arm.matrix_world @ b.head)) for b in C_arm.pose.bones if any(k in b.name for k in ('Head', 'Hips', 'Foot', 'Hand'))):
        C_END = f - 1; break
print('C hidden from', C_END + 1)
vis(char_objs(C_root), [(S_CUT, C_END)])
vis(char_objs(D_root), [(fr(6.25), 260)])
from bpy_extras.object_utils import world_to_camera_view
head_scr = []
for f in range(1, 46):
    v = world_to_camera_view(scn, cam, head_at(A_arm, f) + Vector((0, 0, 0.12)))
    head_scr.append([round(v.x, 4), round(1 - v.y, 4)])
json.dump({'headA_screen': head_scr, 'ladder': [rx, ry, spacing, K], 'rung_z': rz_list, 'swap': [SWAP_BC, SWAP_BC], 'cut': S_CUT, 'contactsA': {s: [int(x) for x in np.nonzero(np.diff(np.r_[0, resA.info['contacts'][s].astype(int)]) == 1)[0]] for s in ('Left', 'Right')},
           'climb_start': CLIMB_M + 1,
           'contactsC': {s: [int(x) - DC for x in np.nonzero(np.diff(np.r_[0, resC.info['contacts'][s].astype(int)]) == 1)[0]] for s in ('Left', 'Right')}},
          open(REPO + '/vent_short/build/intro_events.json', 'w'))
print('build', round(time.time() - t0), 's')
# ---------------------------------------------------------------- render
os.makedirs(OUTDIR, exist_ok=True)
scn.render.image_settings.file_format = 'JPEG'; scn.render.image_settings.quality = 92
ALT = '--alt' in args
if ALT: scn.timeline_markers.clear()
def set_shown(objs, on):
    for o in objs:
        if o.animation_data and o.animation_data.action and any(fc.data_path == 'hide_render' for fc in o.animation_data.action.fcurves):
            o.hide_render = not on
for f in (FLIST or range(F0, F1 + 1)):
    scn.frame_set(f)
    if ALT:   # the other side of the dissolve
        before = f < S_CUT
        scn.camera = cam2 if before else cam
        set_shown(char_objs(A_root), not before); set_shown(char_objs(C_root), before)
    scn.render.filepath = f'{OUTDIR}/f{f:04d}.jpg'
    if os.path.exists(scn.render.filepath) and '--force' not in args: continue
    bpy.ops.render.render(write_still=True)
    print('frame', f, round(time.time() - t0), flush=True)
