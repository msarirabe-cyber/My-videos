import bpy, math
from mathutils import Vector

def import_char(path, height, name):
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
    new=[o for o in bpy.data.objects if o not in before]
    for o in list(new):
        if o.name.startswith("Icosphere"): bpy.data.objects.remove(o); new.remove(o)
    root=[o for o in new if o.parent is None][0]; root.name=name+"_root"
    arm=[o for o in new if o.type=='ARMATURE'][0]; arm.name=name+"_rig"
    meshes=[o for o in new if o.type=='MESH']
    for m in meshes: m.name=name+"_"+m.name
    bpy.context.view_layer.update()
    zs=[(o.matrix_world@Vector(c)).z for o in meshes for c in o.bound_box]
    k=height/(max(zs)-min(zs)); root.scale=root.scale*k
    return dict(root=root, arm=arm, meshes=meshes, name=name)

def eval_verts(o):
    dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); m=e.to_mesh()
    ws=[e.matrix_world@v.co for v in m.vertices]; e.to_mesh_clear(); return ws

def lowest_z(ch, exclude=()):
    bpy.context.view_layer.update()
    return min(min(w.z for w in eval_verts(o)) for o in ch["meshes"] if o.visible_get() and o not in exclude)

def place_on(ch, x, y, floor_z, rot_z=0.0, clearance=0.002):
    """Stand the character on a surface: lowest visible vertex = floor_z + clearance (2 mm)."""
    from mathutils import Matrix
    r = ch["root"]
    if "basis0" not in ch:
        b0 = r.matrix_world.copy(); b0.translation = (0, 0, 0); ch["basis0"] = b0
    r.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rot_z, 4, 'Z') @ ch["basis0"]
    bpy.context.view_layer.update()
    lz = lowest_z(ch); r.location.z += floor_z + clearance - lz
    bpy.context.view_layer.update()
    return lowest_z(ch) - floor_z


def set_action(arm, name, frame):
    a=bpy.data.actions[name]
    if arm.animation_data is None: arm.animation_data_create()
    ad=arm.animation_data
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    ad.action=a
    try:
        if a.slots and ad.action_slot is None: ad.action_slot=a.slots[0]
    except Exception: pass
    bpy.context.scene.frame_set(frame)

def clear_anim(arm):
    if arm.animation_data:
        for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
        arm.animation_data.action=None
    for pb in arm.pose.bones:
        pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=(1,0,0,0); pb.location=(0,0,0); pb.scale=(1,1,1)

def pb(arm, key):
    for p in arm.pose.bones:
        if p.name.split(":")[-1].rsplit("_",1)[0]==key: return p
    raise KeyError(key)
