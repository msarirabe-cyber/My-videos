"""Checkpoint 1 stills: Robert (normal / drunk / prisoner / mugshot), the judge, courtroom, cell, house door."""
import bpy, sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
from sued_common import *
from sued_chars import *
from sued_anim import *
from sued_env import *
import sued_hold as HD

OUT, which = sys.argv[-2], sys.argv[-1]
SPP = int(os.environ.get('SPP', '48')); RES = (540, 960)
render_setup(RES, SPP); sc = bpy.context.scene; cam = cam_obj(35)
os.makedirs(OUT, exist_ok=True)


def shot(name, loc, tgt, lens):
    aim(cam, Vector(loc), Vector(tgt)); cam.data.lens = lens
    sc.render.filepath = os.path.join(OUT, name + '.jpg'); bpy.ops.render.render(write_still=True)


def judge_at_bench(S, gavel_up=True):
    arm, meshes, P = load_judge(); B = Body(arm, meshes, P, mp=JUDGE_MAP); N = B.N
    def upper(pose, ctx):
        if gavel_up:
            w = Vector((-0.4, 3.05, 1.72))
            reach(P, pose, 'R', w, Vector((-0.6, 0.3, -0.6)), nz((0.15, -0.6, 0.6)), names=(N('upper_arm.R'), N('forearm.R'), N('hand.R')))
        w2 = Vector((0.25, 2.8, 1.36))
        reach(P, pose, 'L', w2, Vector((0.5, 0.2, -1)), nz((0.3, -1, -0.2)), names=(N('upper_arm.L'), N('forearm.L'), N('hand.L')))
        pose['local'].update({N(k): v for k, v in finger_curl('R', 1.3, 0.9).items()})
        pose['local'].update({N(k): v for k, v in finger_curl('L', 0.35, 0.3).items()})
    seat = S['judge_seat']
    seat_pose(B, seat, 0.0, floor_z=S['PZ'], feet_fwd=0.4, upper=upper, look=(0.0, -0.05))
    return arm, meshes, P, B


if which == 'normal':
    S = street_set(night=False)
    arm, meshes, P, F = load_robert('flannel'); B = Body(arm, meshes, P)
    path = lambda s: Vector((S['sidewalk_x'], -6 + 8 * s, 0))
    st = plan_walk(path, 0.0, 6.0, h_fn=lambda x, y: S['curb'] if x > 4.1 else 0.0)
    pose_frame(B, st, 2.1, look=(0.1, 0.0)); set_face(meshes, brows=0.3)
    hp = B.track[-1][0]
    shot('robert_normal', hp + Vector((-1.4, 2.6, 0.35)), hp + Vector((0, 0, -0.05)), 30)
elif which == 'drunk':
    S = street_set(night=True)
    arm, meshes, P, F = load_robert('flannel'); B = Body(arm, meshes, P)
    lp = S['lamp_post']; curb = S['curb']
    bt = beer_bottle()
    yaw = math.radians(150)                                   # walking toward +Y, turned a little toward the pole
    pos = lp + Vector((0.42, -0.1, 0))
    plants = [(0.0, 'L', pos + side_of(yaw) * 0.16 + fwd_of(yaw) * 0.12, yaw + 0.3), (0.0, 'R', pos - side_of(yaw) * 0.2 - fwd_of(yaw) * 0.1, yaw - 0.2)]
    st = Steps(plants, h_fn=lambda x, y: curb)
    def upper(pose, ctx):
        # left hand grabs the lamp post, right hand holds the bottle low
        pole_pt = Vector((lp.x, lp.y, curb + 1.32)); to = (pole_pt - ctx['hip']); to.z = 0; to.normalize()
        fing = to.cross(Vector((0, 0, 1))).normalized()
        w = pole_pt - to * 0.075 - fing * 0.045
        reach(P, pose, 'L', w, Vector((0.3, 0.6, -0.8)), (fing * 0.8 + to * 0.6).normalized())
        pose['wup']['hand.L'] = -to
        HD.grip_fingers('pole', 'L', pose)
        pose['dirs']['upper_arm.R'] = nz((-0.3, -0.25, -1)); pose['dirs']['forearm.R'] = nz((-0.1, -1, -0.25)); pose['dirs']['hand.R'] = nz((0, -1, -0.1))
        pose['up'] = {'hand.R': (-1, 0, 0.2)}
        HD.grip_fingers('bottle', 'R', pose)
    pose_frame(B, st, 0.5, drunk=1.0, upper=upper, look=(0.2, -0.1), lean=math.radians(6), sway_seed=1.0)
    HD.hold(bt, arm, 'R', 'bottle')
    set_face(meshes, jaw=0.25, smile=0.6, cross=0.25, brows=0.6)
    hp = B.track[-1][0]
    area('DrunkFill', hp + Vector((1.6, 2.4, 1.2)), hp + Vector((0, 0, 0.3)), 220, 2.0, (0.75, 0.82, 1.0))
    shot('robert_drunk', hp + Vector((1.5, 2.2, 0.25)), hp + Vector((-0.15, 0, 0.05)), 32)
elif which == 'prisoner':
    S = cell_set()
    arm, meshes, P, F = load_robert('prison'); B = Body(arm, meshes, P)
    seat = Vector((0.5, 0.25, 0.53))
    def upper(pose, ctx):
        for s_, sx in (('L', 1), ('R', -1)):
            pose['dirs'][f'upper_arm.{s_}'] = nz((sx * 0.15, -0.35, -1)); pose['dirs'][f'forearm.{s_}'] = nz((-sx * 0.25, -1, -0.55)); pose['dirs'][f'hand.{s_}'] = nz((-sx * 0.2, -1, -0.6))
        pose['local'].update(finger_curl('L', 0.35, 0.3)); pose['local'].update(finger_curl('R', 0.35, 0.3))
    seat_pose(B, seat, -math.pi / 2, upper=upper, look=(0.0, 0.05), slouch=math.radians(10))
    set_face(meshes, up=1.0, jaw=0.35)
    shot('robert_prisoner', (-0.5, -0.9, 1.25), seat + Vector((0, 0, 0.45)), 30)
    shot('cell', (0.35, -3.4, 1.6), (0.05, 0.3, 0.95), 18)
elif which == 'mug':
    S = mugshot_set(); world_color((0.5, 0.5, 0.5), 0.06)
    area('MugKey', (0.3, -2.6, 2.0), (0, 0, 1.5), 120, 1.2); area('MugFill', (-2, -2, 2.5), (0, 0, 1.5), 40, 3)
    arm, meshes, P, F = load_robert('flannel'); B = Body(arm, meshes, P)
    st = Steps(stand_plants(0.0, Vector((0, 0.05, 0)), 0.0))
    plac = S['placard']
    def upper(pose, ctx):
        c = Vector((0, -0.2, 1.22))
        for s_, sx in (('L', 1), ('R', -1)):
            w = c + Vector((sx * 0.25, 0.03, -0.01))
            reach(P, pose, s_, w, Vector((sx * 0.8, 0.3, -0.6)), nz((-sx * 0.55, -0.35, 0.5)))
            pose['wup'][f'hand.{s_}'] = Vector((sx * 0.6, 0.0, 0.3))
            HD.grip_fingers('paper', s_, pose)
    pose_frame(B, st, 0.0, upper=upper, look=(0.0, 0.0))
    plac.location = (0, -0.235, 1.2)
    set_face(meshes, cross=1.0, jaw=1.0, tongue=1.0, brows=1.0)
    shot('robert_mugshot', (0.0, -2.3, 1.45), (0, 0, 1.42), 40)
    shot('robert_mugshot_face', (0.0, -1.2, 1.6), (0, 0, 1.52), 50)
elif which == 'court':
    S = courtroom_set()
    BLK = Vector((-0.32, 3.0, 1.29)); S['block'].location = BLK
    blk_top = BLK + Vector((0, 0, 0.03))
    arm_j, meshes_j, Pj, Bj = judge_at_bench(S)
    Nj = lambda n: JUDGE_MAP.get(n, n)
    def strike(grip, hdir):
        def upper(pose, ctx):
            pose['local'].update(rpm_fingers('R', 1.3, 0.9, c1=1.15))
            reach(Pj, pose, 'L', Vector((0.2, 3.0, 1.33)), Vector((0.5, 0.2, -1)), nz((0.1, -1, -0.15)), names=(Nj('upper_arm.L'), Nj('forearm.L'), Nj('hand.L')))
            pose['local'].update(rpm_fingers('L', 0.35, 0.2))
            HD.fist_on_handle(Pj, arm_j, pose, 'R', grip, hdir, Vector((0.6, 0, -0.4)), Vector((-0.8, 0.4, -0.6)), N=Nj)
        seat_pose(Bj, S['judge_seat'], 0.0, floor_z=S['PZ'], feet_fwd=0.4, upper=upper, look=(0.15, -0.2))
        HD.place_handle(S['gavel'], grip, hdir, up_hint=Vector((0, 0, 1)))
        hf = HD.hand_frame(arm_j, 'R', Nj); print('GRIPERR', round((hf['c'] - grip).length, 4))
    bpy.context.view_layer.update(); sh = Pj.bone_world_head('RightArm'); print('SHOULDER', sh)
    head_hit = blk_top + Vector((0, 0, 0.031))
    for name, hdir, grip in (('judge_up', nz((0.0, -0.25, 1.0)), sh + Vector((-0.12, -0.3, 0.22))),
                             ('judge_mid', nz((0.0, -1.0, 0.55)), sh + Vector((-0.12, -0.4, 0.0))),
                             ('judge_hit', None, None)):
        if name == 'judge_hit':
            hdir = nz((-0.1, -1.0, -0.15)); grip = head_hit - hdir * 0.2
        strike(grip, hdir)
        shot(name, (0.55, 1.75, 1.62), (-0.3, 3.3, 1.55), 36)
    shot('courtroom', (1.4, -4.2, 2.0), (0.0, 3.0, 1.5), 18)
elif which == 'door':
    S = house_front_set(True)
    shot('house_door', (2.2, -4.6, 1.5), (0, 0, 1.25), 26)
