"""Throne-room scenes:
 shot 3  (157-237) "But the king wanted more money, so he made more coins"  FOCUS king's greedy face -> coin press stamping
 shot 4  (237-333) "with the same amount of gold, mixing in cheaper metal"  FOCUS small gold pool -> grey metal poured in
 shot 5  (333-384) "Now there were twice as many coins"                      FOCUS one pile -> two equal piles
 shot 13 (819-888) "And today, instead of governments mixing metal"          FOCUS crucible swirl (push-in)"""
import sys; sys.path.insert(0, '/home/user/My-videos/inflation_short/scripts')
from sets import *
from cast import *
from anim import *
import random

RANGES = {'s03': (154, 240), 's04': (234, 336), 's05': (330, 387), 's13': (816, 891)}


def molten_anim(name, keys):
    """molten metal whose colour mixes from gold to dull grey-gold; keys {frame: grey 0..1};
    a slowly turning noise swirl"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 14; n.inputs['Detail'].default_value = 6
    n.inputs['Distortion'].default_value = 2.5
    nt.links.new(mp.outputs[0], n.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs['A'].default_value = (0.9, 0.38, 0.04, 1); mx.inputs['B'].default_value = (0.35, 0.33, 0.32, 1)
    # factor = grey amount, streaked by the swirl
    ml = nt.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'
    vg = nt.nodes.new('ShaderNodeValue'); vg.name = 'grey'
    sw = nt.nodes.new('ShaderNodeMapRange'); sw.inputs['To Min'].default_value = 0.4; sw.inputs['To Max'].default_value = 1.6
    nt.links.new(n.outputs['Fac'], sw.inputs['Value'])
    nt.links.new(vg.outputs[0], ml.inputs[0]); nt.links.new(sw.outputs[0], ml.inputs[1])
    cl = nt.nodes.new('ShaderNodeClamp'); nt.links.new(ml.outputs[0], cl.inputs['Value'])
    nt.links.new(cl.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 0.2; b.inputs['Roughness'].default_value = 0.35
    em = nt.nodes.new('ShaderNodeMix'); em.data_type = 'RGBA'
    em.inputs['A'].default_value = (1.0, 0.35, 0.03, 1); em.inputs['B'].default_value = (0.45, 0.22, 0.08, 1)
    nt.links.new(cl.outputs[0], em.inputs['Factor']); nt.links.new(em.outputs[2], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 0.7
    for f, gv in sorted(keys.items()):
        vg.outputs[0].default_value = gv; vg.outputs[0].keyframe_insert('default_value', frame=f)
    mp.inputs['Rotation'].default_value = (0, 0, 0); mp.inputs['Rotation'].keyframe_insert('default_value', frame=200)
    mp.inputs['Rotation'].default_value = (0, 0, 9.0); mp.inputs['Rotation'].keyframe_insert('default_value', frame=900)
    fc = m.node_tree.animation_data.action.fcurves
    for c in fc:
        if 'Rotation' in c.data_path or 'inputs[2]' in c.data_path:
            for k in c.keyframe_points: k.interpolation = 'LINEAR'
    return m


def build(samples=16, shot='s03'):
    reset(); scn = render_setup((540, 960), samples)
    F0, F1 = RANGES[shot]
    scn.frame_start, scn.frame_end = F0, F1
    daylight(strength=1.0, sun_rot=(math.radians(30), 0, math.radians(160)), sun_energy=4.0)
    g, objs = throne_room()
    meshes = [o for o in objs if o.type == 'MESH' and not o.hide_render]
    def floor(x, y): return ray_down(meshes, x, y, 3.0).z
    area('fill', (0, 5, 8), (0, 10, 1), 2500, 6, (1, 0.94, 0.84))
    kx, ky = 0.07, 11.0
    fz = floor(kx, ky)
    K = king(at=(kx, ky, fz))
    seq = mocap.Sequence(fps=FPS); seq.add('two_hand_work', start=1.6, end=1.6 + 9.5)
    rk = mocap.apply(K['arm'], seq, start_frame=154, at=(kx, ky), heading=0, floor_z=fz)
    tg, to = phmodel('WoodenTable_01', (kx, ky - 0.78, fz))
    for o in to:      # less glossy table top (no glare on the coins)
        for sl in getattr(o, 'material_slots', []):
            b = sl.material.node_tree.nodes.get('Principled BSDF') if sl.material and sl.material.use_nodes else None
            if b:
                b.inputs['Coat Weight'].default_value = 0.0
                if b.inputs['Roughness'].links:
                    mr = sl.material.node_tree.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.55
                    sl.material.node_tree.links.new(b.inputs['Roughness'].links[0].from_socket, mr.inputs['Value'])
                    sl.material.node_tree.links.new(mr.outputs[0], b.inputs['Roughness'])
                else:
                    b.inputs['Roughness'].default_value = max(0.55, b.inputs['Roughness'].default_value)
    ttop = fz + 0.5488
    pA = Vector((kx - 0.3, ky - 0.76, ttop)); pB = Vector((kx + 0.32, ky - 0.76, ttop))
    pileA = coin_pile('PileA', 260, 0.13, 1, loc=pA)
    # pile B: the same pile, poured in coin by coin (lowest coins first) during shot 5
    pileB = coin_pile('PileB', 260, 0.13, 1, loc=pB)
    kids = sorted(pileB.children, key=lambda o: o.location.z)
    rnd = random.Random(9)
    for i, o in enumerate(kids):
        fin = o.location.copy(); q = o.rotation_quaternion.copy()
        t_land = 345 + int(28 * i / len(kids)) + rnd.randint(0, 2)
        t0 = t_land - 9
        o.location = fin + Vector((rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03), 0.42))
        o.keyframe_insert('location', frame=t0)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=t0 - 1)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=t0)
        for f in range(t0, t_land + 1):
            t = (f - t0) / (t_land - t0)
            o.location = (fin + Vector((0, 0, 0.42))).lerp(fin, t * t)   # falling (gravity-like)
            o.keyframe_insert('location', frame=f)
        o.location = fin; o.keyframe_insert('location', frame=t_land)
    phmodel('treasure_chest', (kx - 1.25, ky + 0.1, fz), rz=10)
    # ---- coin press beside the king, stamping
    px, py = kx + 1.45, ky + 0.15
    press = coin_press('press', (px, py, fz), rz=-0.4)
    bpy.context.view_layer.update()
    mover = bpy.data.objects.new('press_mover', None); scn.collection.objects.link(mover)
    mover.parent = press
    for o in press.children:
        if any(o.name.startswith('press' + s) for s in ('_screw', '_core', '_hub', '_core2', '_arm', '_ball', '_ram', '_die_u')):
            o.parent = mover
    blank = bpy.data.objects.get('press_blank')
    stroke = 0.0067
    heap = coin_pile('PressHeap', 120, 0.08, 4, loc=(px + 0.42, py - 0.05, fz + 0.16))
    cyc = [(196 + 12 * k) for k in range(4)]
    mover.location = (0, 0, 0); mover.rotation_euler = (0, 0, 0)
    for k, c0 in enumerate(cyc):
        for f, z, a in ((c0, 0, k * 1.2), (c0 + 5, -stroke, k * 1.2 + 0.7), (c0 + 7, -stroke, k * 1.2 + 0.8), (c0 + 12, 0, k * 1.2 + 1.2)):
            mover.location = (0, 0, z); mover.rotation_euler = (0, 0, a)
            mover.keyframe_insert('location', frame=f); mover.keyframe_insert('rotation_euler', frame=f)
    # stamped coins hop from the die onto the heap; a new blank slides in from the side
    die_w = press.matrix_world @ Vector((0, 0, 0.4411))
    heap_top = Vector((px + 0.42, py - 0.05, fz + 0.16 + 0.016))
    for k, c0 in enumerate(cyc):
        o = coin('stamped%d' % k)
        o.location = press.matrix_world @ Vector((0.25, 0, 0.4411)); o.keyframe_insert('location', frame=c0 - 8)
        o.location = die_w; o.keyframe_insert('location', frame=c0 - 2)
        o.keyframe_insert('location', frame=c0 + 8)
        ballistic(o, die_w, heap_top + Vector((0.01 * k, -0.01 * k, 0.003 * k)), c0 + 8, c0 + 16, spin=(8, 2, 0))
        o.hide_render = True; o.keyframe_insert('hide_render', frame=c0 - 9)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=c0 - 8)
    if blank: blank.hide_render = True
    # ---- furnace, crucible with a small pool of gold, ladle of grey metal
    fx, fy = kx - 2.1, ky - 0.25
    fur = furnace('furnace', (fx, fy, fz))
    bpy.context.view_layer.update()
    cru = crucible('cru', (fx, fy, fz + 0.4), fill=0.3)
    melt = [o for o in cru.children if o.name.startswith('cru_melt')][0]
    mm = molten_anim('melt_mix', {200: 0.0, 290: 0.0, 318: 0.55, 820: 0.55, 845: 0.55, 875: 0.85})
    melt.data.materials[0] = mm
    ctop = fz + 0.4 + 0.21
    mcen = Vector((fx, fy, fz + 0.4 + 0.02 + 0.3 * 0.17))
    # ladle pivot at its bowl, held out over the crucible from the right (handle runs out of frame)
    lad = ladle('ladle', (0, 0, 0), (0, 0, 0))
    piv = bpy.data.objects.new('ladle_pivot', None); scn.collection.objects.link(piv)
    lad.parent = piv
    piv.location = (fx + 0.15, fy, ctop + 0.06); piv.rotation_euler = (0, 0, 0)
    for (f, tilt) in ((260, 0.0), (288, 0.0), (300, -1.05), (316, -1.15), (330, 0.0), (840, 0.0), (852, -1.05), (872, -1.15), (884, 0.0)):
        piv.rotation_euler = (0, tilt, 0); piv.keyframe_insert('rotation_euler', frame=f)
    # pour stream from the lip to the melt
    def stream(name, f_on, f_off):
        p0 = Vector((fx + 0.15 - 0.06, fy, ctop + 0.06)); p1 = mcen + Vector((0.03, 0, 0))
        bpy.ops.curve.primitive_bezier_curve_add()
        cv = bpy.context.object; cv.name = name
        sp = cv.data.splines[0]
        sp.bezier_points[0].co = cv.matrix_world.inverted() @ p0; sp.bezier_points[1].co = cv.matrix_world.inverted() @ p1
        for bp in sp.bezier_points: bp.handle_left_type = bp.handle_right_type = 'AUTO'
        cv.data.bevel_depth = 0.006; cv.data.bevel_resolution = 4
        cv.data.materials.append(cached('molten_grey', lambda: molten_mat('molten_grey', (0.5, 0.52, 0.55), (0.8, 0.45, 0.2), 0.6)))
        cv.data.bevel_factor_end = 0.0; cv.data.keyframe_insert('bevel_factor_end', frame=f_on)
        cv.data.bevel_factor_end = 1.0; cv.data.keyframe_insert('bevel_factor_end', frame=f_on + 5)
        cv.data.bevel_factor_start = 0.0; cv.data.keyframe_insert('bevel_factor_start', frame=f_off)
        cv.data.bevel_factor_start = 1.0; cv.data.keyframe_insert('bevel_factor_start', frame=f_off + 5)
        return cv
    stream('pour1', 298, 314); stream('pour2', 850, 870)
    # ---- lights
    area('rim_king', (kx + 0.4, ky + 2.0, fz + 2.6), (kx, ky, fz + 1.5), 1400, 1.5, (1, 0.85, 0.6))
    area('key', (kx + 1.2, ky - 1.8, fz + 1.4), (kx, ky - 0.6, fz + 1.0), 300, 1.0, (1, 0.9, 0.75))
    area('key_fur', (fx + 0.8, fy - 1.0, fz + 1.8), (fx, fy, ctop), 60, 1.0, (1, 0.92, 0.8))
    # ---- camera
    cam = camera(lens=30)
    def head(f):
        bpy.context.scene.frame_set(f); return bone_head(K, 'Head')[0]
    pc = Vector((kx, ky - 0.74, ttop + 0.02))
    die = die_w + Vector((0, 0, 0.01))
    keys = [
        (154, Vector((kx + 0.35, ky - 2.25, ttop + 0.42)), pc.lerp(head(154), 0.5), 30),
        (196, Vector((kx + 0.25, ky - 1.85, ttop + 0.45)), pc.lerp(head(196), 0.55), 32),
        (206, die + press.matrix_world.to_3x3() @ Vector((0.0, -1.7, 0.45)), die + Vector((0, 0, 0.1)), 34),
        # glide to the press (6.9 s "so he made more coins")
        (218, die + press.matrix_world.to_3x3() @ Vector((0.0, -0.95, 0.12)), die + Vector((0, 0, 0.03)), 55),
        (236, die + press.matrix_world.to_3x3() @ Vector((0.0, -0.82, 0.1)), die + Vector((0, 0, 0.02)), 58),
        (247, Vector((kx - 0.6, ky - 2.8, fz + 3.0)), mcen.lerp(die, 0.3), 30),
        # glide to the crucible, top-down (7.9 s)
        (258, mcen + Vector((0.02, -0.12, 0.85)), mcen, 36),
        (294, mcen + Vector((0.02, -0.11, 0.7)), mcen, 37),
        (330, mcen + Vector((0.02, -0.1, 0.55)), mcen, 38),
        (340, mcen.lerp((pA + pB) / 2, 0.5) + Vector((0, -0.6, 1.6)), (pA + pB) / 2, 30),
        # glide to the piles (11.1 s), then pull back as the second pile pours in
        (352, (pA + pB) / 2 + Vector((0.0, -0.45, 0.62)), (pA + pB) / 2 + Vector((0, 0.02, 0.0)), 26),
        (386, (pA + pB) / 2 + Vector((0.0, -0.7, 0.85)), (pA + pB) / 2 + Vector((0, 0.03, 0.0)), 24),
    ]
    if shot == 's13':
        keys = [(816, mcen + Vector((0.02, -0.12, 0.7)), mcen, 34), (891, mcen + Vector((0.01, -0.06, 0.38)), mcen, 40)]
        cam_path(cam, keys, 816, 891)
    else:
        cam_path(cam, keys, 154, 387)
    return dict(king=K, rk=rk, cam=cam, chars=[K], table=to)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    shot = args[0]
    if args[1] in ('test', 'testhq'):
        S = build(samples=8 if args[1] == 'test' else 16, shot=shot)
        bpy.context.scene.render.resolution_percentage = 50 if args[1] == 'test' else 100
        for fr in [int(a) for a in args[2:]]:
            bpy.context.scene.frame_set(fr); render(VID + '/work/test_%s_%03d.png' % (shot, fr))
    else:
        res = args[1]                     # 'check' (360x640) or 'final' (720x1280)
        S = build(samples=6 if res == 'check' else 12, shot=shot)
        scn = bpy.context.scene
        scn.render.resolution_x, scn.render.resolution_y = (360, 640) if res == 'check' else (720, 1280)
        a, b = RANGES[shot]
        render_frames(VID + '/work/%s_%s' % (res, shot), int(args[2]) if len(args) > 2 else a, int(args[3]) if len(args) > 3 else b)
