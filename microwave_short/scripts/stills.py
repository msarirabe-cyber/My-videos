"""Checkpoint 1 stills: character, desk set, kitchen set, props."""
import sys; sys.path.insert(0, '/home/user/My-videos/microwave_short/scripts')
from world import *
OUT = VID + '/stills/'
os.makedirs(OUT, exist_ok=True)
which = sys.argv[-1]



def shot(name, loc, tgt, lens):
    sc = bpy.context.scene
    aim(cam, loc, tgt, lens); sc.render.filepath = OUT + name + '.png'; bpy.ops.render.render(write_still=True)


if which == 'char':
    su.clear(); render_setup((720, 1280), 48); sc = bpy.context.scene
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.35, 0.36, 0.38, 1)
    arm, _, meshes = load_man()
    area('k', (1.6, -2.4, 2.6), (0.9, 0, 0.55), 2, 300, (1, 0.93, 0.85))
    area('r', (-1.5, 2.0, 2.2), (-1.0, 0, 3.6), 1.5, 200, (0.7, 0.8, 1.0))
    cam = make_cam()
    for y in (0, 45, 180):
        shot(f'char_{y}', (math.sin(math.radians(y)) * 3.4, -math.cos(math.radians(y)) * 3.4, 1.0), (0, 0, 0.9), 40)
    shot('char_face', (0.25, -0.85, 1.6), (0, 0, 1.58), 60)
else:
    W = build_world((720, 1280), 48); sc = bpy.context.scene
    sc.view_settings.exposure = -0.4
    # cool night fill from the windows side + rim lights
    area('Moon', (0.2, -1.5, 2.2), (0, math.radians(-60), 0), 2.0, 60, (0.45, 0.6, 1.0))
    cam = make_cam()
    mw = W['mw']; mx, my, mz = MW_LOC
    if which == 'desk':
        arm, meshes, res = seated_man(W)
        area('Rim', (DESK_X - 0.9, -2.6, 1.9), (0, 0, 0), 0.6, 80, (1.0, 0.8, 0.6))
        bpy.data.objects['Rim'].rotation_euler = (Vector((DESK_X, -1.95, 1.1)) - Vector((DESK_X - 0.9, -2.6, 1.9))).to_track_quat('-Z', 'Y').to_euler()
        sc.frame_set(40)
        shot('desk_face', (DESK_X + 0.05, -1.48, 1.13), (DESK_X, -1.95, 1.08), 45)
        shot('desk_wide', (DESK_X + 0.55, -0.45, 1.35), (DESK_X, -1.7, 0.85), 22)
        shot('desk_ots', (DESK_X + 0.32, -2.55, 1.35), (DESK_X, -1.0, 1.02), 26)
    elif which == 'kitchen':
        arm, _, meshes = load_man(at=(mx - 0.05, my - 0.62, 0))
        seq = mocap.Sequence(30); seq.add('idle_still', start=1.0, end=3.0)
        res = mocap.apply(arm, seq, at=(mx - 0.05, my - 0.62), heading=180)
        P = mocap.target_fk(res.T, res.M, res.hips); print('KHIPS', P[0, res.T.map['Hips']], P[19, res.T.map['Hips']], arm.location, arm.rotation_euler)
        mw['hinge'].rotation_euler = (0, 0, math.radians(-95))
        ph = build_phone(); ph.parent = mw['plate_pivot']; ph.location = (0, 0, 0.0065); ph.rotation_euler = (0, 0, 0.4)
        mw['lamp'].data.energy = 2.0; mw['lampmat'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 3
        sc.frame_set(20)
        import check_overlap; check_overlap.report(); check_overlap.gaps()
        shot('kitchen_wide', (mx + 0.95, my - 1.55, 1.45), (mx - 0.1, my - 0.25, 1.0), 22)
        shot('kitchen_mw', (mx + 0.75, my - 0.75, 1.25), (mx - 0.05, my, BACK_TOP + 0.12), 28)
    elif which == 'props':
        ph = build_phone(); ph.parent = mw['plate_pivot']; ph.location = (0, 0, 0.0065); ph.rotation_euler = (0, 0, 0.4)
        mw['lamp'].data.energy = 6.0; mw['lampmat'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 3
        shot('mw_closed_light', (mx + 0.05, my - 1.0, BACK_TOP + 0.22), (mx - 0.06, my, BACK_TOP + 0.13), 40)
        burnt = build_phone('Burnt', True); burnt.location = (mx + 0.55, my - 0.08, BACK_TOP + 0.001); burnt.rotation_euler = (0, 0, 0.35)
        shot('burnt_phone', (mx + 0.72, my - 0.42, BACK_TOP + 0.32), (mx + 0.55, my - 0.08, BACK_TOP + 0.005), 45)
        burnt.rotation_euler = (math.pi, 0, 0.35); burnt.location = (mx + 0.55, my - 0.08, BACK_TOP + 0.0112)
        shot('burnt_phone_back', (mx + 0.72, my - 0.42, BACK_TOP + 0.32), (mx + 0.55, my - 0.08, BACK_TOP + 0.005), 45)
        import check_overlap; check_overlap.report(); check_overlap.gaps()
        shot('pc_screen', (DESK_X + 0.1, -1.75, 1.15), (DESK_X, -1.0, 1.0), 35)
