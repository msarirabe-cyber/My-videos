"""one_in_six_million_short - the big man (Solo's realistic man, v7 demo file in project files: MPFB base + our own skin,
beard, brows, lashes, teeth, tunic and belt). Loaded with his bones renamed to plain Mixamo names so the repo's mocap and
phone code drive him; his cloth sim (baked to the demo walk) is taken off so the tunic follows his body."""
import bpy, os
BLEND = '/mnt/project-files/realistic_character_test/demo/realistic_man_demo.blend'
SKIP = {'Cam', 'Fill', 'Key', 'RimL', 'RimR', 'LightRig', 'Plane'}
REN = {'root': 'Hips', 'spine05': 'Spine', 'spine03': 'Spine1', 'spine01': 'Spine2', 'neck01': 'Neck', 'head': 'Head'}
for s, S in (('L', 'Left'), ('R', 'Right')):
    REN.update({f'clavicle.{s}': S + 'Shoulder', f'upperarm01.{s}': S + 'Arm', f'lowerarm01.{s}': S + 'ForeArm',
                f'wrist.{s}': S + 'Hand', f'upperleg01.{s}': S + 'UpLeg', f'lowerleg01.{s}': S + 'Leg',
                f'foot.{s}': S + 'Foot', f'toe3-1.{s}': S + 'ToeBase'})
    for k, f in enumerate(('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')):
        for j in (1, 2, 3): REN[f'finger{k + 1}-{j}.{s}'] = f'{S}Hand{f}{j}'


def load(height=1.96, name='BigMan'):
    with bpy.data.libraries.load(BLEND, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n not in SKIP]
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    obs = []
    for o in dst.objects:
        if o is None: continue
        bpy.context.scene.collection.objects.link(o); obs.append(o)
    arm = next(o for o in obs if o.type == 'ARMATURE')
    for o in obs:
        if o.parent is None:
            mw = o.matrix_world.copy(); o.parent = root; o.matrix_world = mw
        for m in list(getattr(o, 'modifiers', [])):
            if m.type in ('CLOTH', 'COLLISION'): o.modifiers.remove(m)
        if o.name.startswith(('BodyProxy', 'Lashes')): o.hide_render = True; o.hide_viewport = True
    if arm.animation_data: arm.animation_data.action = None
    for o in obs:
        if o.animation_data and o is not arm: o.animation_data.action = None
        k = getattr(getattr(o, 'data', None), 'shape_keys', None)
        if k:
            if k.animation_data: print('SHAPEKEY anim cleared', o.name, k.animation_data.action and k.animation_data.action.name); k.animation_data_clear()
            for kb in k.key_blocks[1:]: kb.value = 0.0
    for b in arm.data.bones:
        if b.name in REN: b.name = REN[b.name]
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    body = next(o for o in obs if o.name.startswith('Body') and not o.name.startswith('BodyProxy'))
    dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
    zs = [(ev.matrix_world @ v.co).z for v in me.vertices]; h0 = max(zs) - min(zs); ev.to_mesh_clear()
    root.scale = (height / h0,) * 3
    root.location.z = -min(zs) * height / h0          # soles on the ground (z 0) in the rest pose
    bpy.context.view_layer.update()
    missing = [i.filepath for i in bpy.data.images if i.source == 'FILE' and not i.packed_file and not os.path.exists(bpy.path.abspath(i.filepath))]
    print('BIGMAN height', round(h0, 3), '->', height, 'missing images', missing, flush=True)
    return dict(root=root, arm=arm, ms=[o for o in obs if o.type in ('MESH', 'CURVES') and not o.hide_render], body=body)
