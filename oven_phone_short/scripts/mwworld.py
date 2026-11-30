"""Set layout for the microwave short (world metres, apartment floor z = 0).
Desk = the apartment's dark dining table (x 1.97..3.94, y -1.83..-0.67, top z 0.766)
Kitchen = the back counter under the cabinets (top 0.869); he stands in the aisle between it and the island."""
from props import *

TABLE_TOP = 0.7715                  # measured (ray cast)
ISLAND_TOP = 0.8495                 # measured (ray cast): counter top surface
DESK_X = 3.315
BACK_TOP = 0.869                    # measured: back kitchen counter (x 2.20..4.79, front 2.16, wall 2.703)
MW_LOC = (3.60, 2.473, BACK_TOP)    # back against the tiled wall (3 cm gap), under the upper cabinets
REEL = VID + '/build/reel_screen.png'


def separate_chairs():
    """the two dining chairs are one mesh; split them so the one he uses can move"""
    o = bpy.data.objects['Material2.002']
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    before = set(bpy.data.objects)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
    parts = [o] + [x for x in bpy.data.objects if x not in before]
    near, far = [], []
    for p in parts:
        c = sum((p.matrix_world @ Vector(b) for b in p.bound_box), Vector()) / 8
        (near if c.y < -1.25 else far).append(p)
    # join the near chair's parts back into one object
    bpy.ops.object.select_all(action='DESELECT')
    for p in near:
        p.select_set(True)
    bpy.context.view_layer.objects.active = near[0]
    bpy.ops.object.join()
    ch = bpy.context.view_layer.objects.active; ch.name = 'DeskChair'
    mw = ch.matrix_world.copy(); ch.parent = None; ch.matrix_world = mw
    # origin at the chair's floor centre so it can be moved simply
    bb = [ch.matrix_world @ Vector(b) for b in ch.bound_box]
    c = Vector(((min(v.x for v in bb) + max(v.x for v in bb)) / 2, (min(v.y for v in bb) + max(v.y for v in bb)) / 2, 0))
    bpy.context.scene.cursor.location = c
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return ch


def floor_on(o, z=0.0):
    """rest an object's lowest point exactly on height z"""
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg); me = e.to_mesh()
    low = min((e.matrix_world @ v.co).z for v in me.vertices); e.to_mesh_clear()
    o.location.z += z - low + 0.0005
    bpy.context.view_layer.update()


def seat_top(chair):
    """height of the seat surface (ray straight down at the chair centre)"""
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, n, i, o, m = bpy.context.scene.ray_cast(dg, chair.location + Vector((0, 0.05, 1.5)), Vector((0, 0, -1)))
    return loc.z if hit else None


def table_top():
    """the dining table's top face was only in the broken shell mesh we removed: rebuild it from the
    table's own outline (its underside 'Material3.018' flattened to the real top height, facing up)"""
    src = bpy.data.objects['Material3.018']
    me = src.data.copy(); top = bpy.data.objects.new('TableTop', me); link(top)
    top.matrix_world = src.matrix_world.copy()
    bpy.context.view_layer.update()
    mwi = top.matrix_world.inverted()
    for v in me.vertices:
        w = top.matrix_world @ v.co
        w.z = TABLE_TOP
        v.co = mwi @ w
    for p in me.polygons:
        p.flip() if (top.matrix_world.to_3x3() @ p.normal).z < 0 else None
    return top


def build_world(res=(720, 1280), samples=32):
    su.clear()
    render_setup(res, samples)
    load_apartment()
    table_top()
    chair = separate_chairs()
    floor_on(chair)
    keep = chair.location.copy(); chair.location = (0, 30, 0); bpy.context.view_layer.update()
    seat = seat_top(chair); chair.location = keep
    mon = build_monitor((DESK_X, -1.02, TABLE_TOP), 0.0, REEL)
    kb = build_keyboard((DESK_X, -1.42, TABLE_TOP + 0.0038), 0.0)   # case is tilted 3 deg: lift so its low edge rests on the top
    mouse = build_mouse((DESK_X + 0.33, -1.44, TABLE_TOP), 0.05)
    mw = build_microwave(MW_LOC, 0.0)
    lights = {}
    # evening: warm ceiling lights (recessed spots) + cool night through the windows
    for i, (x, y) in enumerate([(3.0, -1.2), (4.4, 0.6), (1.2, -0.6), (2.6, 0.9)]):
        lights[f'ceil{i}'] = area(f'Ceil{i}', (x, y, 2.30), (0, 0, 0), 0.5, 160, (1.0, 0.70, 0.42), 'DISK')
    # screen glow (blue) on his face: area light just in front of the monitor screen, facing -Y
    sc = mon['root'].matrix_world @ Vector(mon['center_local'])
    lights['screen'] = area('ScreenGlow', (sc.x, sc.y - 0.03, sc.z), (math.radians(-90), 0, 0), 0.6, 25, (0.40, 0.60, 1.0), size_y=0.34)
    return dict(seat=seat, chair=chair, mon=mon, kb=kb, mouse=mouse, mw=mw, lights=lights)


def body_points(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    return mocap._eval_points(meshes, dg, step=1)


import os
SEAT_Y = float(os.environ.get('SEAT_Y', '-2.09'))     # hips; table edge at -1.83 (chest must clear it)
CHAIR_DY = float(os.environ.get('CHAIR_DY', '0.03'))  # chair centre relative to the hips (shins clear the seat front)


def seated_man(W, start_frame=1, length_s=4.3):
    """the Fool seated on the desk chair (CMU sit-down clip, seated part, slowed = calm idle);
    the chair is moved under him and its height fitted so he sits ON the seat"""
    arm, _, meshes = load_man(at=(DESK_X, SEAT_Y, 0))
    seq = mocap.Sequence(30)
    sp = 0.85 / length_s
    seq.add('sit_down_get_up', start=1.55, end=2.4, speed=sp)
    res = mocap.apply(arm, seq, start_frame=start_frame, at=(DESK_X, SEAT_Y), heading=180)
    T = res.T; P = mocap.target_fk(T, res.M, res.hips)
    hip = P[:, T.map['Hips']].mean(0)
    ch = W['chair']
    ch.location = (hip[0], hip[1] + CHAIR_DY, 0)
    bpy.context.view_layer.update()
    st = W['seat']
    # lowest point of buttocks/thighs over the clip
    low = 9
    for f in range(0, len(P), 2):
        bpy.context.scene.frame_set(start_frame + f)
        pts = body_points(meshes)
        sel = (np.abs(pts[:, 0] - hip[0]) < 0.2) & (pts[:, 1] < hip[1] + 0.25) & (pts[:, 1] > hip[1] - 0.2) & (pts[:, 2] < hip[2])
        low = min(low, pts[sel, 2].min())
    k = (low - 0.006) / st
    ch.scale = (1.08, 1.04, k)          # the bucket seat's curved sides: a little wider so the hips sit in it
    bpy.context.view_layer.update()
    floor_on(ch)
    lifted = mocap.fix_hands(arm, res, [ch])   # fingers resting on the seat edge, not in it
    print(f'hands lifted out of the chair by up to {lifted * 100:.1f} cm')
    print(f'chair seat {st:.3f} -> {st * k:.3f} (buttocks low {low:.3f}, z-scale {k:.3f})')
    return arm, meshes, res
