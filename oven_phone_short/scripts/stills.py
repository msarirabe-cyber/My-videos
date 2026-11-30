"""Checkpoint 1 stills: Cool Man (front/side/back/3-4), bathroom toilet, kitchen, desk+laptop, props."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props2 import *
import chars

OUT = VID + '/stills'
os.makedirs(OUT, exist_ok=True); os.makedirs(VID + '/build', exist_ok=True)
which = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'all'
scn = lambda: bpy.context.scene


def shot(name, cam, loc, tgt, lens):
    aim(cam, loc, tgt, lens); scn().render.filepath = f'{OUT}/{name}.png'
    bpy.ops.render.render(write_still=True)


def studio():
    su.clear(); render_setup((540, 960), 32)
    scn().world.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.052, 0.06, 1)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=6)
    mesh_obj('Floor', bm, pmat('studio', (0.10, 0.085, 0.07), 0.55))
    area('Key', (2.0, -2.5, 3.0), (math.radians(45), 0, math.radians(38)), 2.0, 260, (1, 0.95, 0.9))
    area('Fill', (-2.5, -1.5, 2.0), (math.radians(60), 0, math.radians(-60)), 2.0, 80, (0.85, 0.9, 1))
    area('Rim', (0, 2.5, 2.6), (math.radians(-50), 0, 0), 1.5, 260, (1, 0.9, 0.8))
    return make_cam()


def fix_normals(o):
    """broken imported normals (black patches): clear custom normals, recalc outward, smooth"""
    me = o.data
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o]):
        try: bpy.ops.mesh.customdata_custom_splitnormals_clear()
        except Exception: pass
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.update()


def upright(arm):
    """remove sideways lean of spine/neck/head (owner rule)"""
    for pb in arm.pose.bones:
        c = mocap.canonical(pb.name)
        if c in ('Spine', 'Spine1', 'Spine2', 'Neck', 'Head'):
            pb.rotation_mode = 'XYZ'
            pb.rotation_euler.z = 0.0
            pb.rotation_mode = 'QUATERNION'


def idle_man():
    root, arm, meshes = chars.make_cool()
    seq = mocap.Sequence(30); seq.add('idle_still', start=1.0, end=3.0)
    res = mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=0)
    scn().frame_set(20)
    # head level, looking ahead (allowed: small head turns)
    act = arm.animation_data.action
    for fc in list(act.fcurves):
        if any(k in fc.data_path for k in ('Neck', 'Head')) and 'rotation' in fc.data_path:
            act.fcurves.remove(fc)
    for pb in arm.pose.bones:
        if mocap.canonical(pb.name) in ('Neck', 'Head'):
            pb.rotation_quaternion = (1, 0, 0, 0)
    upright(arm)
    bpy.context.view_layer.update()
    return root, arm, meshes


if which in ('all', 'man', 'body'):
    cam = studio()
    root, arm, meshes = idle_man()
    if which == 'body':
        for o in meshes:
            if 'TShirt' in o.data.materials[0].name: o.hide_render = True
        shot('body_front', cam, (0, -3.4, 1.05), (0, 0, 0.92), 40); shot('body_side', cam, (3.4, 0, 1.05), (0, 0, 0.92), 40); raise SystemExit
    for n, ang in (('man_front', 0), ('man_34', 35), ('man_side', 90), ('man_back', 180)):
        a = math.radians(ang)
        shot(n, cam, (3.4 * math.sin(a), -3.4 * math.cos(a), 1.05), (0, 0, 0.92), 40)
    shot('man_face', cam, (0.25, -0.75, 1.66), (0, 0, 1.62), 60)

if which in ('all', 'props'):
    cam = studio()
    scn().render.resolution_x, scn().render.resolution_y = 960, 960
    ph = build_phone('Phone'); ph.location = (-0.30, 0.0, 0.0); ph.rotation_euler = (0, 0, 0.2)
    ph2 = build_phone('PhoneBurnt', scorched=True); ph2.location = (-0.20, 0.06, 0.0); ph2.rotation_euler = (0, 0, -0.15)
    img = browser_image(VID + '/build/browser.png')
    browser_image(VID + '/build/browser_sub.png', subscribe=True)
    lap = build_laptop((0.12, 0.15, 0.0), 0.0, img)
    bag = build_rice_bag((0.40, -0.02, 0.0), -0.4)
    bowl = build_bowl((-0.02, -0.18, 0.0), 0.8)
    shot('props_all', cam, (0.05, -1.25, 0.65), (0.05, 0.02, 0.08), 38)
    shot('props_phone', cam, (-0.25, -0.30, 0.16), (-0.25, 0.03, 0.0), 50)
    shot('props_rice', cam, (0.25, -0.62, 0.32), (0.22, -0.10, 0.08), 45)

if which in ('all', 'bath'):
    su.clear(); render_setup((540, 960), 32)
    bpy.ops.import_scene.gltf(filepath=REPO + '/assets/buildings/bathroom_interior/scene.gltf')
    scn().world.node_tree.nodes['Background'].inputs[1].default_value = 2.0
    area('C', (3.4, 3.5, 2.7), (0, 0, 0), 1.2, 350, (1, 0.9, 0.8))
    cer = pmat('toilet_ceramic', (0.86, 0.86, 0.85), 0.08, coat=0.8)
    for nm in ('Material2.571', 'Material2.572'):
        o = bpy.data.objects[nm]
        for i in range(len(o.material_slots)): o.material_slots[i].material = cer
        fix_normals(o)
    lid = bpy.data.objects['Material2.572']          # toilet lid: open it (hinge at the back, near the wall)
    piv = bpy.data.objects.new('LidHinge', None); link(piv); piv.location = (2.72, 3.535, 0.58)
    mw = lid.matrix_world.copy(); lid.parent = piv; lid.matrix_world = mw
    piv.rotation_euler = (0, math.radians(-95), 0)
    cam = make_cam()
    shot('bath_wide', cam, (4.5, 2.4, 1.7), (2.8, 3.6, 0.6), 18)
    shot('bath_toilet', cam, (3.6, 3.3, 1.35), (2.85, 3.53, 0.45), 30)

if which in ('all', 'apt'):
    su.clear(); render_setup((540, 960), 32)
    load_apartment()
    import world_bits
    W = world_bits.apt_basics()
    cam = make_cam()
    shot('kitchen_wide', cam, (1.2, -0.4, 1.7), (3.8, 2.3, 0.7), 18)
    shot('kitchen_counter', cam, (3.5, 0.6, 1.55), (3.5, 2.6, 0.7), 20)
    shot('desk_laptop', cam, (2.6, -2.6, 1.45), (3.3, -1.25, 0.85), 28)
