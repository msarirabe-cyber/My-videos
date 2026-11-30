"""Segment B - desk (dining table), beats 3-4, global frames 90-195.
3: seated at the laptop typing, frowns at "do" (camera pulls back from the screen to his face)
4: the screen changes to the video page with the red button (camera pushes in on the screen)"""
from common import *
import cast, grip, motion
import world_bits as WB
from mwworld import separate_chairs, floor_on, seat_top

F0, F1 = 90, 196
SEAT_Y = -2.06
SWITCH = F(5.40)                       # screen -> video page with the red button


def build(res_xy=(720, 1280), samples=24):
    su.clear(); render_setup(res_xy, samples)
    scn = bpy.context.scene; scn.frame_start, scn.frame_end = F0, F1
    load_apartment()
    W = WB.apt_basics('browser')
    lap = W['laptop']
    # second screen image (subscribe page): swap the image at SWITCH by keying a mix
    nt = lap['screen_mat'].node_tree; b = nt.nodes['Principled BSDF']
    t2 = nt.nodes.new('ShaderNodeTexImage'); t2.image = bpy.data.images.load(VID + '/build/browser_sub.png')
    for l in list(b.inputs['Emission Color'].links): nt.links.remove(l)
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(lap['screen_tex'].outputs['Color'], mix.inputs[6]); nt.links.new(t2.outputs['Color'], mix.inputs[7])
    uvn = nt.nodes.new('ShaderNodeUVMap'); nt.links.new(uvn.outputs[0], t2.inputs[0])
    nt.links.new(mix.outputs[2], b.inputs['Emission Color'])
    fac = mix.inputs['Factor']
    fac.default_value = 0.0; fac.keyframe_insert('default_value', frame=SWITCH - 3)
    fac.default_value = 1.0; fac.keyframe_insert('default_value', frame=SWITCH + 3)
    # screen glow on his face
    area('LapGlow', (WB.DESK_X, WB.LAP_Y - 0.08, 0.93), (math.radians(-80), 0, 0), 0.25, 12, (0.75, 0.85, 1.0))
    area('Rim', (2.4, -2.9, 2.0), (math.radians(60), 0, math.radians(-140)), 0.8, 140, (1.0, 0.85, 0.7))

    chair = separate_chairs(); floor_on(chair)
    keep = chair.location.copy(); chair.location = (0, 30, 0); bpy.context.view_layer.update()
    st = seat_top(chair); chair.location = keep

    rig = cast.load('idiot_home'); body = bpy.data.objects['Idiot']
    seq = mocap.Sequence(30)
    seq.add('sit_down_get_up', start=1.55, end=2.4, speed=0.85 / 3.6)          # seated (CMU), slowed = calm seated body
    res = cast.mocap_apply(rig, seq, start_frame=F0, at=(WB.DESK_X, SEAT_Y), heading=180)
    # seat him 8 cm higher (normal chair height for this table) with the feet kept on the floor (leg IK)
    T = res.T; n = len(res.hips)
    P = mocap.target_fk(T, res.M, res.hips)
    ank = {sd: P[:, T.map[sd + 'Foot']].copy() for sd in ('Left', 'Right')}
    res.hips = res.hips.copy(); res.hips[:, 2] += 0.08
    for sd in ('Left', 'Right'):
        res.M = mocap.leg_ik(T, res.M, res.hips, sd, ank[sd])
    P = mocap.target_fk(T, res.M, res.hips)
    kb_y = WB.LAP_Y - 0.055; kz = WB.TABLE_TOP + 0.03
    for side, dx in (('Left', -0.125), ('Right', 0.125)):
        tg = np.tile([WB.DESK_X + dx, kb_y - 0.035, kz + 0.05], (n, 1))
        w = np.array([ease((i - 10) / 14) for i in range(n)])
        motion.reach(res, side, tg, w)
    cast.rewrite(rig, res)
    cast.smooth_action(rig, sigma=2.0)
    for sd in ('Left', 'Right'):
        print('wrist max before', sd, fix_wrists(rig, sd, F0, F1))
    # chair under him, seat height fitted to the buttocks
    P = mocap.target_fk(T, res.M, res.hips)
    hip = P[:, T.map['Hips']].mean(0)
    chair.location = (hip[0], hip[1] + 0.03, 0); bpy.context.view_layer.update()
    low = 9
    for f in range(F0 + 10, F1, 12):
        scn.frame_set(f)
        hb = bone_matrix(rig, 'Hips').translation
        pts = mocap._eval_points([body], bpy.context.evaluated_depsgraph_get(), step=1)
        sel = (np.abs(pts[:, 0] - hb.x) < 0.18) & (np.abs(pts[:, 1] - hb.y) < 0.2) & (pts[:, 2] < hb.z)
        if sel.any():
            low = min(low, pts[sel, 2].min())
        chair.location = (hb.x, hb.y - 0.10, 0)
    if low > 5:
        low = hb.z - 0.085          # MakeHuman hip joint sits ~8.5 cm above the seat surface
    print('buttocks low', low)
    k = (low - 0.004) / st
    chair.scale = (1.08, 1.04, k); bpy.context.view_layer.update(); floor_on(chair)
    print('chair seat', st, '->', st * k)
    # typing: fingers curved over the keys, index/middle fingers tap in turn (finger keys only)
    base = {'Index': (12, 16, 10), 'Middle': (14, 18, 10), 'Ring': (16, 20, 12), 'Pinky': (18, 22, 12), 'Thumb': (0, 8, 8)}
    rngt = np.random.default_rng(7)
    for f in range(F0, F1 + 1, 2):
        typing = f < F(5.0)
        for s in ('Left', 'Right'):
            tap = rngt.choice(['Index', 'Middle', 'Ring']) if typing else None
            for Fn, angs in base.items():
                for k_, a in zip((1, 2, 3), angs):
                    pb = rig.pose.bones.get(f'{s}Hand{Fn}{k_}')
                    if pb:
                        extra = 10 if (Fn == tap and (f // 2) % 2 == 0) else 0
                        pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(a + extra * (k_ == 1)))
                        pb.keyframe_insert('rotation_quaternion', frame=f)
    cast.expr(rig, 'neutral', F0)
    cast.expr(rig, 'neutral', F(4.6))
    cast.expr(rig, 'disappointed', F(4.95))
    cast.blink(rig, F(4.0))
    # screen centre / normal (world)
    scn.frame_set(F0)
    scr = lap['screen']
    c = scr.matrix_world @ Vector((0, 0, 0))
    nrm = (scr.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    return dict(rig=rig, lap=lap, screen_c=c, screen_n=nrm, body=body)


def camera(S):
    cam = make_cam('CamB')
    scn = bpy.context.scene
    rig = S['rig']; c = S['screen_c']; nrm = S['screen_n']
    def head(f):
        scn.frame_set(f); return bone_matrix(rig, 'Head').translation.copy()
    Hd = head(F(4.9))
    C = CamPath(cam)
    tight = c + nrm * 0.40 + Vector((0.16, 0, 0.08))
    # 3: pull back from the screen, rising to the side so his face (frowning) and the screen are both seen
    side = Vector((3.85, -1.12, 1.32))
    mid = c * 0.45 + Hd * 0.55
    C.add(F0, F(5.30), tight, side, c, mid, 30, 32)
    # 4: push in on the screen (red button)
    end = Vector((3.55, -1.70, 1.08))
    C.add(F(5.30) + 1, F1, side, end, mid, Vector((3.315, -1.405, 0.89)), 32, 32, fn=ease)
    C.bake()
    return cam


if __name__ == '__main__':
    S = build()
    camera(S)
    out = VID + '/build/segB.blend'
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('SAVED', out, 'screen', tuple(S['screen_c']), tuple(S['screen_n']))
