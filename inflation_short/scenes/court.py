"""Castle courtyard + bakery stall scenes:
 s06 (384-435) "so everyone felt rich"            FOCUS townspeople cheering with handfuls of coins (gentle crane up)
 s07 (435-486) "But the baker wasn't stupid"      FOCUS the baker biting a coin (push-in)
 s08 (486-546) "More coins were getting the same bread"  FOCUS coins piling up by the same few loaves (slide)
 s09 (546-594) "Now a loaf cost two coins"         FOCUS two coins by one loaf (macro, slow push)
 s10 (594-639) "so nobody got richer"              FOCUS the townswoman's double handful buys one loaf (pull-back over the baker's shoulder)
 s11 (639-690) "The money just became less valuable"  FOCUS one coin dulling (pull-back from close-up)
 s12 (690-819) "That's inflation. Prices don't really go up. Your money goes down."  FOCUS loaf steady, coin stack sinking
 s18 (1134-1275) "Subscribe if you want to understand money in simple words."  FOCUS baker flips a coin; slow push-in on his face"""
import sys; sys.path.insert(0, '/home/user/My-videos/inflation_short/scripts')
from sets import *
from cast import *
from anim import *
import random

RANGES = {'s06': (381, 438), 's07': (432, 489), 's08': (483, 549), 's09': (543, 597), 's10': (591, 642),
          's11': (636, 693), 's12': (687, 822), 's18': (1131, 1275)}


def tips(c, side, f):
    bpy.context.scene.frame_set(f)
    acc = Vector()
    for k in ('Index', 'Middle', 'Thumb'):
        h2 = bone_head(c, side + 'Hand%s2' % k)[0]; h3 = bone_head(c, side + 'Hand%s3' % k)[0]
        acc += h3 + (h3 - h2) * 1.1
    return acc / 3


def carry(o, c, side, frames, offset=None):
    """object rides with a hand from frames[0] (keeps the offset it has to the hand bone then)"""
    follow_bone(o, c, side + 'Hand', frames)


def handful(name, c, side, f0, f1, n=6, seed=1):
    """a small heap of coins lying in the cupped palm (coins follow the hand)"""
    rnd = random.Random(seed); objs = []
    bpy.context.scene.frame_set(f0)
    hp = hand_point(c, side, f0); pn = palm_normal(c, side, f0)
    for i in range(n):
        o = coin('%s%d' % (name, i))
        o.location = hp + pn * (0.012 + 0.003 * i) + Vector((rnd.uniform(-0.012, 0.012), rnd.uniform(-0.012, 0.012), 0))
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = pn.to_track_quat('Z', 'Y') @ Quaternion((0, 0, 1), rnd.uniform(0, 6))
        bpy.context.view_layer.update()
        follow_bone(o, c, side + 'Hand', (f0, f1)); objs.append(o)
    return objs


def dull_coin(name, loc, f0, f1):
    o = coin(name, loc)
    m = bpy.data.materials.new('coin_dulling'); m.use_nodes = True
    nt = m.node_tree; out = nt.nodes['Material Output']
    s1 = nt.nodes.new('ShaderNodeGroup') if False else None
    a = coin_mat(0.0); b = coin_mat(1.0)
    # rebuild as a mix of the two coin materials' BSDFs
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    def copy_bsdf(src, tag):
        sb = src.node_tree.nodes['Principled BSDF']
        nb = nt.nodes.new('ShaderNodeBsdfPrincipled'); nb.label = tag
        for k in ('Base Color', 'Roughness', 'Metallic'):
            nb.inputs[k].default_value = sb.inputs[k].default_value
        if tag == 'dull':
            nb.inputs['Base Color'].default_value = (0.2, 0.19, 0.17, 1); nb.inputs['Roughness'].default_value = 0.75
            nb.inputs['Metallic'].default_value = 0.5
        return nb
    ba = copy_bsdf(a, 'shiny'); bb = copy_bsdf(b, 'dull')
    # stamp bump shared
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / 0.0244, 1 / 0.0244, 1); mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(VID + '/tex/coin_stamp.png', check_existing=True)
    im.image.colorspace_settings.name = 'Non-Color'; im.extension = 'CLIP'; nt.links.new(mp.outputs[0], im.inputs[0])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.9; bp.inputs['Distance'].default_value = 0.0004
    nt.links.new(im.outputs[0], bp.inputs['Height'])
    nt.links.new(bp.outputs[0], ba.inputs['Normal']); nt.links.new(bp.outputs[0], bb.inputs['Normal'])
    mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(ba.outputs[0], mx.inputs[1]); nt.links.new(bb.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    mx.inputs[0].default_value = 0.0; mx.inputs[0].keyframe_insert('default_value', frame=f0)
    mx.inputs[0].default_value = 1.0; mx.inputs[0].keyframe_insert('default_value', frame=f1)
    o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m
    return o


def build(shot, samples=16):
    reset(); scn = render_setup((540, 960), samples)
    F0, F1 = RANGES[shot]; scn.frame_start, scn.frame_end = F0, F1
    daylight(strength=1.0, sun_rot=(math.radians(50), 0, math.radians(30)), sun_energy=4.0)
    g, objs = castle()
    f = ray_down(objs, -0.3, 8.1, 300)
    fl = [ray_down(objs, f.x + dx, f.y + dy, 300).z for dx in (-3, 0, 3) for dy in (-3, 0, 3, 5)]
    z0 = max(fl) + 0.02
    cobble_ground(30, (f.x, f.y, z0))
    S = Vector((f.x, f.y + 1.5, z0))
    st, info = bakery(at=S, loaves=3)
    top = z0 + info['top']
    cam = camera(lens=35)
    area('rim', (S.x - 1.4, S.y + 2.6, z0 + 2.6), (S.x, S.y + 0.6, z0 + 1.4), 800, 1.5, (1, 0.88, 0.7))
    area('rim2', (S.x + 1.5, S.y - 2.6, z0 + 2.4), (S.x, S.y - 0.6, z0 + 1.4), 400, 1.5, (1, 0.92, 0.8))
    chars = []

    def make_baker(clip, start, f0=F0, back=0.55):
        bk = baker(at=(S.x - 0.1, S.y + back, z0))
        sq = mocap.Sequence(fps=FPS); sq.add(clip, start=start, end=start + (F1 - f0 + 12) / FPS)
        r = mocap.apply(bk['arm'], sq, start_frame=f0, at=(S.x - 0.1, S.y + back), heading=0, floor_z=z0)
        bk['res'] = r; chars.append(bk); return bk

    if shot == 's06':
        P = Vector((f.x, f.y - 2.2, z0))
        spots = [(P.x - 1.3, P.y + 0.4), (P.x - 0.35, P.y + 0.9), (P.x + 0.6, P.y + 0.3), (P.x + 1.5, P.y + 1.0)]
        people = [(townsman(0, (*spots[0], z0)), 0.45, -15), (townswoman((*spots[1], z0)), 0.6, 5),
                  (townsman(1, (*spots[2], z0)), 0.5, 10), (townsman(2, (*spots[3], z0)), 0.7, 20)]
        for i, (c, st_, hd) in enumerate(people):
            sq = mocap.Sequence(fps=FPS); sq.add('cheer', start=st_, end=st_ + 3.0)
            r = mocap.apply(c['arm'], sq, start_frame=F0, at=spots[i], heading=hd, floor_z=z0)
            c['res'] = r; chars.append(c)
            for side in ('Left', 'Right'):
                grip(c['arm'], r, side, (F0 - 5, F0 - 4), deg=28)
                handful('hf%d%s' % (i, side), c, side, F0, F1 + 12, n=5, seed=i * 2 + (side == 'Left'))
        cam_path(cam, [
            (F0, P + Vector((0.2, -3.6, 1.5)), P + Vector((0, 0.6, 1.35)), 28),
            (F1, P + Vector((0.2, -4.2, 3.2)), P + Vector((0, 0.7, 1.3)), 26),
        ], F0, F1 + 12)

    elif shot == 's07':
        bk = make_baker('drink_coffee', 1.15)
        # coin to the teeth: arm IK on the wrist so the fingertips (and coin) reach the mouth
        def mouth(fr):
            bpy.context.scene.frame_set(fr)
            h = bone_head(bk, 'Head')[0]; t = bone_head(bk, 'HeadTop_End')[0]
            fwd = Vector((0, -1, 0))
            return h + (t - h) * 0.02 + fwd * 0.095
        tg = {}
        for fr in range(452, 476):
            tg[fr] = bone_head(bk, 'RightHand')[0] + (mouth(fr) - tips(bk, 'Right', fr))
        ik_wrist(bk['arm'], bk['res'], 'Right', tg, ramp=8)
        c0 = coin('bite_coin')
        for fr in range(F0, F1 + 13):
            key_obj(c0, fr, tips(bk, 'Right', fr) + Vector((0, 0, 0.004)), (1.57, 0, 0))
        grip(bk['arm'], bk['res'], 'Right', (F0 - 5, F0 - 4), deg=30)
        hd = lambda fr: (bpy.context.scene.frame_set(fr), bone_head(bk, 'Head')[0])[1]
        cam_path(cam, [
            (F0, Vector((S.x + 0.25, S.y - 1.55, z0 + 1.62)), hd(F0) + Vector((0, 0, -0.1)), 45),
            (F1, Vector((S.x + 0.18, S.y - 1.05, z0 + 1.66)), hd(F1) + Vector((0, 0, -0.06)), 55),
        ], F0, F1 + 12)

    elif shot == 's08':
        make_baker('idle_still', 2.0, back=0.62)
        A = townsman(0, (S.x - 0.45, S.y - 0.6, z0)); B = townsman(2, (S.x + 0.45, S.y - 0.6, z0))
        for i, (c, x, stt) in enumerate(((A, S.x - 0.45, 2.45), (B, S.x + 0.45, 2.6))):
            sq = mocap.Sequence(fps=FPS); sq.add('buy_handover', start=stt, end=stt + (F1 - F0 + 12) / FPS)
            r = mocap.apply(c['arm'], sq, start_frame=F0, at=(x, S.y - 0.6), heading=180, floor_z=z0)
            c['res'] = r; chars.append(c)
            # coins drop out of the reaching hand onto the counter, one after another
            hx = x + 0.12
            rnd = random.Random(i)
            for k in range(10):
                o = coin('drop%d_%d' % (i, k))
                fd = F0 + 8 + 2 * k + 6 * i
                land = Vector((hx + rnd.uniform(-0.03, 0.03), S.y - 0.12 + rnd.uniform(-0.03, 0.03), top + 0.0011 + 0.0022 * (k // 3)))
                p0 = tips(c, 'Right', fd) - Vector((0, 0, 0.01))
                for fr in range(F0, fd): key_obj(o, fr, tips(c, 'Right', fr) - Vector((0, 0, 0.01)), (0, 0, 0))
                ballistic(o, p0, land, fd, fd + 6, spin=(rnd.uniform(-3, 3), rnd.uniform(-3, 3), 0))
            grip(c['arm'], r, 'Right', (F0 - 5, F0 - 4), deg=35, release=(F0 + 6, F0 + 12 + 6 * i))
        cam_path(cam, [
            (F0, Vector((S.x + 0.95, S.y - 0.05, top + 1.05)), Vector((S.x - 0.25, S.y - 0.08, top + 0.0)), 30),
            (F1, Vector((S.x + 0.85, S.y + 0.1, top + 1.0)), Vector((S.x + 0.05, S.y + 0.0, top + 0.02)), 30),
        ], F0, F1 + 12)

    elif shot == 's09':
        lp = info['loaves'][2].matrix_world.translation
        a = Vector((lp.x - 0.06, S.y - 0.12, top + 0.0011)); b = a + Vector((0.035, -0.012, 0))
        coin('two_a', a, (0, 0, 0.3))
        o = coin('two_b')
        for fr in range(F0, 564): key_obj(o, fr, b + Vector((0, 0, 0.3)), (0.4, 0, 0))
        o.hide_render = True; o.keyframe_insert('hide_render', frame=F0)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=563)
        ballistic(o, b + Vector((0, 0, 0.18)), b, 563, 570, spin=(-2, 0, 0), rot0=(0.4, 0, 0))
        for fr in range(571, F1 + 13): key_obj(o, fr, b, (0, 0, 0))
        mid = (a + b) / 2
        cam_path(cam, [
            (F0, mid + Vector((0.12, -0.38, 0.2)), mid.lerp(lp, 0.35), 50),
            (F1, mid + Vector((0.08, -0.3, 0.15)), mid.lerp(lp, 0.3), 55),
        ], F0, F1 + 12)

    elif shot == 's10':
        make_baker('idle_still', 5.0, back=0.62)
        w = townswoman((S.x + 0.05, S.y - 0.72, z0))
        sq = mocap.Sequence(fps=FPS); sq.add('look_at_device', start=1.6, end=1.6 + (F1 - F0 + 12) / FPS)
        r = mocap.apply(w['arm'], sq, start_frame=F0, at=(S.x + 0.05, S.y - 0.72), heading=180, floor_z=z0)
        w['res'] = r; chars.append(w)
        for side in ('Left', 'Right'):
            grip(w['arm'], r, side, (F0 - 5, F0 - 4), deg=25)
            handful('wf' + side, w, side, F0, F1 + 12, n=6, seed=3 + (side == 'Left'))
        mocap.nod(w['arm'], r, 606, count=1, deg=14.0)
        lp = info['loaves'][2].matrix_world.translation
        hdw = lambda fr: (bpy.context.scene.frame_set(fr), bone_head(w, 'Head')[0])[1]
        cam_path(cam, [
            (F0, Vector((S.x - 1.05, S.y + 1.35, z0 + 2.0)), hdw(F0).lerp(lp, 0.5), 36),
            (F1, Vector((S.x - 1.25, S.y + 1.7, z0 + 2.15)), hdw(F1).lerp(lp, 0.5), 32),
        ], F0, F1 + 12)

    elif shot == 's11':
        cp = Vector((S.x + 0.1, S.y - 0.15, top + 0.0011))
        dull_coin('dulling', cp, 648, 676)
        cam_path(cam, [
            (F0, cp + Vector((0.02, -0.06, 0.1)), cp, 55),
            (F1, cp + Vector((0.03, -0.1, 0.15)), cp + Vector((0, 0.01, 0)), 52),
        ], F0, F1 + 12)

    elif shot == 's12':
        lp = info['loaves'][2].matrix_world.translation
        sp = Vector((lp.x + 0.22, lp.y - 0.08, top))
        stk = coin_stack('stack', 30, sp)
        kids = sorted(stk.children, key=lambda o: o.location.z, reverse=True)
        for i, o in enumerate(kids):            # top coins vanish one by one: the stack goes DOWN
            fr = 766 + int(i * 1.8)
            if i >= 26: break
            o.hide_render = False; o.keyframe_insert('hide_render', frame=fr - 1)
            o.hide_render = True; o.keyframe_insert('hide_render', frame=fr)
        mid = (lp + sp) / 2
        cam_path(cam, [
            (F0, Vector((lp.x - 0.15, lp.y - 0.62, top + 0.16)), lp + Vector((0.05, 0, 0.04)), 45),
            (765, Vector((mid.x, mid.y - 0.62, top + 0.14)), mid + Vector((0, 0, 0.035)), 45),
            (F1, Vector((mid.x + 0.03, mid.y - 0.5, top + 0.06)), mid + Vector((0.02, 0, 0.015)), 50),
        ], F0, F1 + 12)

    elif shot == 's18':
        bk = make_baker('look_at_device', 1.6, back=0.72)
        roll = loaf('roll18', (0, 0, 0), kind='round', seed=11); roll.scale = (0.6, 0.6, 0.62)
        for fr in range(F0, F1 + 13): key_obj(roll, fr, tips(bk, 'Left', fr) - Vector((0, 0, 0.037)), (0, 0, 0.3))
        grip(bk['arm'], bk['res'], 'Left', (F0 - 5, F0 - 4), deg=40)
        o = coin('flip')
        up, dn = 1144, 1170                       # flip: up from the right hand, back into it
        for fr in range(F0, up): key_obj(o, fr, hand_point(bk, 'Right', fr) + palm_normal(bk, 'Right', fr) * 0.012, (1.57, 0, 0))
        ballistic(o, hand_point(bk, 'Right', up) + palm_normal(bk, 'Right', up) * 0.012,
                  hand_point(bk, 'Right', dn) + palm_normal(bk, 'Right', dn) * 0.012, up, dn, spin=(40, 0, 0), rot0=(1.57, 0, 0))
        for fr in range(dn + 1, F1 + 13): key_obj(o, fr, hand_point(bk, 'Right', fr) + palm_normal(bk, 'Right', fr) * 0.012, (1.57, 0, 0))
        grip(bk['arm'], bk['res'], 'Right', (dn - 1, dn + 4), deg=45)
        hd = lambda fr: (bpy.context.scene.frame_set(fr), bone_head(bk, 'Head')[0])[1]
        cam_path(cam, [
            (F0, Vector((S.x + 0.3, S.y - 1.55, z0 + 1.25)), hd(F0) + Vector((0, 0, 0.05)), 36),
            (1180, Vector((S.x + 0.2, S.y - 1.2, z0 + 1.3)), hd(1180) + Vector((0, 0, 0.02)), 45),
            (F1, Vector((S.x + 0.12, S.y - 0.85, z0 + 1.35)), hd(F1) + Vector((0, 0, 0.02)), 55),
        ], F0, F1 + 12)
    return dict(cam=cam, chars=chars, top=top, S=S)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    shot = args[0]
    if args[1] in ('test', 'testhq'):
        R = build(shot, samples=8 if args[1] == 'test' else 16)
        bpy.context.scene.render.resolution_percentage = 50 if args[1] == 'test' else 100
        for fr in [int(a) for a in args[2:]]:
            bpy.context.scene.frame_set(fr); render(VID + '/work/test_%s_%03d.png' % (shot, fr))
    else:
        res = args[1]
        R = build(shot, samples=6 if res == 'check' else 12)
        scn = bpy.context.scene
        scn.render.resolution_x, scn.render.resolution_y = (360, 640) if res == 'check' else (720, 1280)
        a, b = RANGES[shot]
        render_frames(VID + '/work/%s_%s' % (res, shot), int(args[2]) if len(args) > 2 else a, int(args[3]) if len(args) > 3 else b)
