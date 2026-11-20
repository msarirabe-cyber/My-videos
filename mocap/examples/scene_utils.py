"""helpers for test scenes: import a character, scale it, simple lights/camera"""
import bpy, numpy as np
from mathutils import Vector


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def import_character(path, height=1.8, at=(0, 0, 0), name=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    root = arm
    while root.parent is not None:
        root = root.parent
    for o in new:          # glTF bone-shape helper spheres: never render
        if o.type == 'MESH' and not o.modifiers and o.parent is None:
            o.hide_render = True; o.hide_viewport = True
    if name:
        root.name = name
    for o in new:          # drop the rig's own clips; mocap replaces them
        if o.animation_data:
            o.animation_data.action = None
    bpy.context.view_layer.update()
    # measure the real mesh height in rest pose and scale to `height`
    meshes = [o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    zs = mesh_bounds(meshes)
    s = height / (zs[1][2] - zs[0][2])
    root.scale = [v * s for v in root.scale]
    bpy.context.view_layer.update()
    zs = mesh_bounds(meshes)
    c = (zs[0] + zs[1]) / 2
    root.location = root.location + Vector((at[0] - c[0], at[1] - c[1], at[2] - zs[0][2]))
    bpy.context.view_layer.update()
    return root, arm, meshes


def mesh_bounds(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world)
        pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    p = np.concatenate(pts)
    return p.min(0), p.max(0)


def mat(name, color, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    return m


def box(name, center, size, material=None, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if material: o.data.materials.append(material)
    if parent: o.parent = parent
    return o


def stage(res=(480, 640), samples=24):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'CPU'
    scn.cycles.samples = samples
    scn.cycles.use_denoising = True
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.fps = 30
    w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.8, 0.9, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
    bpy.ops.object.light_add(type='SUN', rotation=(0.8, 0.2, 0.6)); bpy.context.object.data.energy = 3.5
    bpy.ops.mesh.primitive_plane_add(size=60); fl = bpy.context.object; fl.name = 'Floor'
    fl.data.materials.append(mat('floor', (0.35, 0.33, 0.3), 0.9))
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam)
    scn.camera = cam
    return cam


def aim(cam, target, dist, yaw_deg, pitch_deg=8, lens=40):
    import math
    cam.data.lens = lens
    t = Vector(target)
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    cam.location = t + Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))) * dist
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
