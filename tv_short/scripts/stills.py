"""Checkpoint 1 stills. Usage: python stills.py <name> <outdir>"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import shots, scene as sc
from mathutils import Vector
name, out = sys.argv[-2], sys.argv[-1]
RES = (720, 1280); SAMP = 48


def shoot(cam, fn):
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = RES
    bpy.context.scene.cycles.samples = SAMP
    bpy.context.scene.render.filepath = os.path.join(out, fn); bpy.ops.render.render(write_still=True)


def head(arm):
    return arm.matrix_world @ arm.pose.bones['Head'].head


if name == 'sit':
    d, arm, res = shots.shot1()
    cam = sc.camera(lens=28)
    bpy.context.scene.frame_set(20)
    hp = head(arm)
    sc.rim(hp, (0.6, 1.2, 0.6), 80)
    sc.look(cam, (1.75, -2.9, 1.25), (1.5, -0.7, 0.75)); shoot(cam, '02_shot1_sitting.png')
    cam.data.lens = 60; sc.look(cam, hp + Vector((0.05, -0.55, 0.02)), hp + Vector((0, 0, 0.02))); shoot(cam, '03_shot1_face.png')
elif name == 'slap':
    d, arm, res, fc = shots.shot2()
    cam = sc.camera(lens=28)
    bpy.context.scene.frame_set(fc)
    hp = head(arm)
    sc.rim(hp, (-0.8, -0.3, 0.6), 60)
    sc.look(cam, hp + Vector((0.35, 0.95, 0.15)), Vector((sc.TV_X[0] + 0.35, -4.35, 1.15))); shoot(cam, '04_shot2_slap.png')
    pr = shots._palm_R(arm)
    cam.data.lens = 50; sc.look(cam, pr + Vector((-0.25, 0.55, 0.15)), pr); shoot(cam, '05_shot2_palm_on_tv.png')
elif name == 'hammer':
    d, arm, res, h = shots.shot3()
    cam = sc.camera(lens=24)
    n0, n1 = res.frames
    zs = []
    for f in range(n0, n1 + 1):
        bpy.context.scene.frame_set(f); zs.append(((h.matrix_world @ Vector((0, 0, 0.3))).z, f))
    top = max(zs)[1]
    bpy.context.scene.frame_set(top)
    hp = head(arm); hh = h.matrix_world @ Vector((0, 0, 0.3))
    sc.rim(hp, (0.0, 1.0, 0.8), 80)
    feet = arm.matrix_world @ arm.pose.bones['foot.L'].head
    cam.data.lens = 18; sc.look(cam, (hp.x - 0.85, -3.98, 0.80), hh * 0.6 + hp * 0.4); shoot(cam, '06_shot3_hammer_raised.png')
    g0 = h.matrix_world @ Vector((0, 0, 0.0)); g1 = h.matrix_world @ Vector((0, 0, 0.30))
    sc.fit(cam, [g0, g1], (-0.8, -0.3, -0.2), lens=45, margin=1.05); shoot(cam, '07_grip_closeup_a.png')
    sc.fit(cam, [g0, g1], (0.7, 0.5, -0.3), lens=45, margin=1.05); shoot(cam, '08_grip_closeup_b.png')
    bpy.context.scene.frame_set(n1)
    g = shots.hammer_face(h)
    sc.fit(cam, [g, hp, g + Vector((0, 0, -0.5))], (0.75, -0.55, -0.15), lens=28); shoot(cam, '09_shot3_hammer_hits_screen.png')
elif name == 'crack':
    d = sc.build(); shots.crack()
    cam = sc.camera(lens=30)
    sc.look(cam, shots.HIT + Vector((0.0, 1.35, 0.0)), shots.HIT); shoot(cam, '10_shot4_cracked_screen.png')
elif name == 'power':
    d = sc.build()
    cam = sc.camera(lens=30)
    p = sc.PLUG_POS
    sc.look(cam, (2.78, -4.33, 1.75), (2.30, -4.66, 0.40)); shoot(cam, '11_shot5_cable_behind_tv.png')
    sc.look(cam, p + Vector((0.30, 0.60, 0.30)), p + Vector((0.02, -0.12, 0.08))); shoot(cam, '12_shot5_plug_and_outlet.png')
elif name == 'room':
    d = sc.build()
    cam = sc.camera(lens=20)
    sc.look(cam, (1.75, -0.9, 1.45), (1.78, -4.3, 0.95)); shoot(cam, '13_set_tv_wall.png')
    sc.look(cam, (1.75, -3.6, 1.35), (1.75, -0.5, 0.6)); shoot(cam, '14_set_couch.png')
elif name == 'props':
    import props
    sc.clear(); sc.render_settings(RES, SAMP)
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.5, 0.52, 1)
    bpy.ops.mesh.primitive_plane_add(size=4); fl = bpy.context.object
    fl.data.materials.append(props._mat('studio', (0.35, 0.33, 0.31), 0.7))
    L = bpy.data.lights.new('k', 'AREA'); L.energy = 60; L.size = 1; lo = bpy.data.objects.new('k', L); bpy.context.scene.collection.objects.link(lo)
    lo.location = (0.3, -0.4, 0.8); lo.rotation_euler = (Vector((0, 0, 0)) - lo.location).to_track_quat('-Z', 'Y').to_euler()
    h = props.hammer(); h.rotation_euler = (math.radians(-90), 0, math.radians(-90)); h.location = (-0.15, 0, 0.0122)
    bpy.context.view_layer.update()
    cam = sc.camera(lens=50)
    sc.fit(cam, [h.matrix_world @ Vector((0, 0, 0)), h.matrix_world @ Vector((0.08, 0, 0.30)), h.matrix_world @ Vector((-0.07, 0, 0.30))], (0.1, 0.6, -0.8), lens=50, margin=0.6); shoot(cam, '15_hammer_prop.png')
elif name == 'turn':
    import actor
    d = sc.build()
    arm, meshes, lp = actor.make(at=(1.78, -2.4 * 0.92 - 1.2, sc.FLOOR))
    import mocap
    seq = mocap.Sequence(); seq.add('idle_still', start=0.5, end=1.5)
    res = mocap.apply(arm, seq, at=(0.30, -3.30), heading=0, floor_z=sc.FLOOR)
    mocap.fix_floor(arm, res)
    shots.relax_hands(arm, res)
    bpy.context.scene.frame_set(10)
    cam = sc.camera(lens=24)
    hp = head(arm)
    sc.rim(hp, (0, 1.2, 0.5), 60)
    for i, yaw in enumerate((0, 90, 180)):
        a = math.radians(yaw); c = Vector((0.30, -3.30, 0.92))
        sc.look(cam, c + Vector((math.sin(a) * 1.4, -math.cos(a) * 1.4, 0.15)), c)
        shoot(cam, f'01_fool_{"front side back".split()[i]}.png')
